"""Kherad in-place application update. Never provision authentication here."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing

REPO = Path(__file__).resolve().parents[1]
VERSION = '3.21.1-kherad.5'
SECTIONS = ('admin', 'blocks', 'simulator', 'dashboard', 'sharing')
PAGES = ('index.html', 'landing.css', 'VERSION', 'README.md', 'RELEASE_NOTES.md',
         'START_HERE.txt', 'PROJECT_FORMAT.md', 'TEST_BENCH.md', 'AI_IMAGE_DETECTION.md')
ASSETS = ('split-panels.js split-panels.css hardware-timing.js theme.js theme.css '
          'menu-icons.svg tool-navigation.css favicon.ico codynick-logo.png '
          'full-page-controls.js full-page-controls.css codynick-block-icon.png tabler-LICENSE.txt').split()


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def inventory(path):
    if path.is_symlink():
        raise ValueError(f'Unexpected link: {path}')
    if not path.exists():
        return None
    if path.is_file():
        return digest(path)
    if not path.is_dir() or path.is_mount():
        raise ValueError(f'Unexpected file or mount: {path}')
    return {p.name: inventory(p) for p in sorted(path.iterdir())}


def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if os.name == 'posix':
        subprocess.run(['cp', '-a', '--', src, dest], check=True)
    elif src.is_dir():
        shutil.copytree(src, dest)
    else:
        shutil.copy2(src, dest)


def replace(src, dest):
    # Stage beside the destination so a failed copy cannot destroy the live file.
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as work:
        staged = Path(work) / 'new'
        if src.exists():
            copy(src, staged)
        if dest.exists():
            dest.rename(Path(work) / 'old')
        if staged.exists():
            staged.rename(dest)


def check_db(db):
    with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as con:
        if con.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
            raise RuntimeError('Database integrity check failed')
        settings = con.execute('SELECT body,revision FROM auth_settings WHERE id=1').fetchone()
        if not settings:
            raise RuntimeError('Existing authentication settings required')
        secret = con.execute("SELECT value FROM auth_secrets WHERE name='ldap_bind_password'").fetchone()
        return settings, secret


def service(action):
    subprocess.run(['systemctl', action, 'codynick-cas'], check=True)


def health(upgraded):
    endpoints = ['me', 'examples/hello/package']
    if upgraded:
        endpoints += ['features', 'platform/theme', 'examples/learn-01/package']
    for endpoint in endpoints:
        subprocess.run(['curl', '--fail', '--silent', '--show-error', '--max-time', '6',
                        '--retry', '6', '--retry-connrefused', '--retry-delay', '1',
                        '--output', os.devnull, 'http://127.0.0.1:8791/api/' + endpoint], check=True)


class Site:
    def __init__(self, domain, root=Path('/')):
        if not re.fullmatch(r'[a-z0-9][a-z0-9.-]+[a-z0-9]', domain):
            raise ValueError('Invalid domain')
        self.domain = domain
        self.store = root / 'root'
        self.web = root / 'var/www' / domain
        self.backend = root / 'opt/codynick-cas'
        self.config = root / 'etc/codynick-cas/config.json'
        config = json.loads(self.config.read_bytes())
        if config['PUBLIC_ORIGIN'].rstrip('/') != 'https://' + domain:
            raise ValueError('Existing public origin mismatch')
        self.db = Path(config.get('DATABASE', '/var/lib/codynick-cas/projects.sqlite3'))
        if not self.db.is_absolute() or not self.db.is_file() or self.web in self.db.parents:
            raise ValueError('Expected existing private SQLite database')
        self.targets = {'web/' + k: self.web / k for k in (*SECTIONS, *PAGES)}
        self.targets.update({'web/assets/' + k: self.web / 'assets' / k for k in ASSETS})
        self.targets.update({'backend/' + k: self.backend / k for k in ('app.py', 'sharing.py')})
        self.targets['upgrade-codynick'] = root / 'usr/local/bin/upgrade-codynick'
        self.database = {'database' + ext: Path(str(self.db) + ext)
                         for ext in ('', '-wal', '-shm', '-journal')}
        for p in (*self.targets.values(), *self.database.values()):
            if p.resolve() != p:
                raise ValueError(f'Unexpected redirected path: {p}')

    def protected(self):
        return [digest(p) for p in (self.config, self.backend / 'local_auth.py',
                                    self.backend / 'ldap_auth.py')]

    def snapshot(self):
        path = Path(tempfile.mkdtemp(prefix='kherad-recovery-', dir=self.store))
        files = {}
        for key, live in {**self.targets, **self.database}.items():
            files[key] = inventory(live)
            if live.exists():
                copy(live, path / key)
        copy(Path(__file__), path / 'restore.py')
        data = dict(domain=self.domain, database=str(self.db), protected=self.protected(), files=files)
        (path / 'manifest.json').write_text(json.dumps(data, sort_keys=True))
        (path / 'manifest.sha256').write_text(digest(path / 'manifest.json'))
        self.verify(path)
        if hasattr(os, 'sync'):
            os.sync()
        print(f'Application rollback: sudo python3 {path}/restore.py rollback {self.domain}', flush=True)
        return path

    def verify(self, path):
        if digest(path / 'manifest.json') != (path / 'manifest.sha256').read_text():
            raise RuntimeError('Corrupted recovery manifest')
        data = json.loads((path / 'manifest.json').read_bytes())
        if (data['domain'] != self.domain or data['database'] != str(self.db)
                or data['protected'] != self.protected()):
            raise RuntimeError('Site or protected configuration changed. Stop for review.')
        for key in {**self.targets, **self.database}:
            if inventory(path / key) != data['files'][key]:
                raise RuntimeError(f'Backup mismatch: {key}')

    def restore(self, path, exact):
        self.verify(path)
        targets = self.targets.copy()
        if exact:
            targets.update(self.database)
        for key, live in targets.items():
            replace(path / key, live)
            if inventory(live) != inventory(path / key):
                raise RuntimeError(f'Restore verification failed: {key}')

    def deploy(self, repo):
        # Only replace the release's managed paths. No provisioning or package upgrades.
        for key, dest in self.targets.items():
            if key.startswith('web/'):
                src = repo / key[4:]
            elif key.startswith('backend/'):
                src = repo / 'cas' / key
            else:
                src = repo / 'upgrade-codynick.sh'
            if not src.exists():
                raise FileNotFoundError(src)
            replace(src, dest)
            if key.startswith('web/') and os.name == 'posix':
                subprocess.run(['chmod', '-R', 'u+rwX,go+rX', dest], check=True)
            elif key.startswith('backend/'):
                dest.chmod(0o644)
        self.targets['upgrade-codynick'].chmod(0o755)
        subprocess.run([sys.executable, repo / 'cas/patch_frontend.py', self.web], check=True)
        for name in ('accounts.js', 'accounts.css'):
            dest = self.web / 'blocks' / name
            shutil.copyfile(repo / 'cas/frontend' / name, dest)
            dest.chmod(0o644)

    def run(self, action, source):
        upgrading = action == 'upgrade'
        if upgrading:
            if (source / 'VERSION').read_text().strip() != VERSION:
                raise ValueError('Wrong release')
            current = (self.web / 'VERSION').read_text().strip()
            if current not in ('3.21.1-kherad.3', '3.21.1-kherad.4', VERSION):
                raise ValueError('Expected Kherad.3, Kherad.4 or Kherad.5. No configuration changes made.')
            for name in ('ldap_auth.py', 'local_auth.py', 'example_packages.py', 'requirements.txt'):
                if (source / 'cas/backend' / name).read_text(encoding='utf8') != (self.backend / name).read_text(encoding='utf8'):
                    raise ValueError(f'Installed {name} differs. Inspect locally before upgrading.')
        else:
            self.verify(source)
        if upgrading:
            service('is-active')
        before = self.protected()
        backup = None
        service('stop')
        try:
            auth = check_db(self.db)
            if action == 'restore-snapshot':
                # Open a copy: SQLite may update WAL sidecars even on a read.
                with tempfile.TemporaryDirectory(dir=self.store) as temp:
                    for key in self.database:
                        if (source / key).exists():
                            copy(source / key, Path(temp) / key)
                    if check_db(Path(temp) / 'database') != auth:
                        raise RuntimeError('Snapshot authentication differs. Restore refused.')
            backup = self.snapshot()
            try:
                if upgrading:
                    self.deploy(source)
                else:
                    self.restore(source, action == 'restore-snapshot')
                service('start')
                health(upgrading)
                after = check_db(self.db)
                if before != self.protected() or auth != after:
                    raise RuntimeError('Authentication settings changed unexpectedly')
            except BaseException:
                print(f'Operation failed. Recovering from {backup}', file=sys.stderr)
                service('stop')
                self.restore(backup, True)
                service('start')
                health(False)
                raise
        finally:
            # Also restart if the pre-update database check or backup failed.
            if backup is None:
                service('start')
        print('Verified. Keep the private recovery directory:', backup)


if __name__ == '__main__':
    import fcntl
    if os.geteuid() or len(sys.argv) != 3 or sys.argv[1] not in ('upgrade','rollback','restore-snapshot'):
        sys.exit('Run as root: upgrade|rollback|restore-snapshot DOMAIN')
    os.umask(0o022)
    action, domain = sys.argv[1:]
    site = Site(domain)
    if action == 'upgrade':
        # setup.sh already holds the deployment lock.
        subprocess.run(['bash', REPO / 'install.sh', '--validate-only'], check=True,
                       env=dict(os.environ, CODYNICK_DOMAIN=domain))
        subprocess.run([sys.executable, REPO / 'tools/upgrade_storage.py', 'check', domain], check=True)
        site.run(action, REPO)
    else:
        with open('/run/codynick-kherad-upgrade.lock', 'a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            site.run(action, Path(__file__).resolve().parent)

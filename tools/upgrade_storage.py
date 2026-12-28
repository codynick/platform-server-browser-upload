"""Storage checks and retention for the standard CodyNick AI installer."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil

GIB = 1024 ** 3
KEEP = 5


def size(path):
    if path.is_symlink() or not path.exists():
        return 0
    if path.is_file():
        return path.stat().st_size
    return sum(size(child) for child in path.iterdir())


def filesystem(path):
    while not path.exists():
        path = path.parent
    return path


def check_space(budgets):
    totals = {}
    for path, allocation in budgets:
        existing = filesystem(path)
        device = existing.stat().st_dev
        previous = totals.get(device, (existing, 0))
        totals[device] = (previous[0], previous[1] + allocation)
    for path, allocation in totals.values():
        free = shutil.disk_usage(path).free
        required = allocation + GIB
        print(f'{path}: {free/GIB:.2f} GiB available, {required/GIB:.2f} GiB required')
        if free < required:
            raise SystemExit(f'Insufficient disk space on {path}. Free space before upgrading.')


def preflight(repo, domain):
    config = Path('/etc/codynick-cas/config.json')
    settings = json.loads(config.read_text()) if config.exists() else {}
    database = Path(settings.get('DATABASE', '/var/lib/codynick-cas/projects.sqlite3'))
    db_bytes = size(database) + size(Path(str(database) + '-wal'))
    website = Path('/var/www') / domain
    package = sum(size(repo / name) for name in ('blocks','simulator','admin','sharing','dashboard','assets'))
    # Count both the staged portal and the copy made by the CAS installer.
    backups = package + db_bytes + size(Path('/opt/codynick-cas')) + size(website)
    check_space([(website, package), (Path('/root'), backups),
                 (database.parent, db_bytes), (Path('/opt'), 256 * 1024 ** 2)])


def regular(path):
    return not path.is_symlink() and path.is_file()


def backups(root, kind, domain):
    marker = 'domain' if kind == 'cas' else 'deploy-domain'
    matches = []
    for folder in root.glob(f'codynick-{kind}-backup-*'):
        if not re.fullmatch(f'codynick-{kind}-backup-[a-zA-Z0-9]{{8}}', folder.name):
            continue
        if folder.is_symlink() or not folder.is_dir() or folder.is_mount():
            continue
        if not regular(folder / marker) or not regular(folder / 'rollback.sh'):
            continue
        if (folder / marker).read_text().strip().lower() != domain:
            continue
        matches.append(folder)
    return sorted(matches, key=lambda p: (p.stat().st_mtime_ns, p.name), reverse=True)


def preserve_snapshot(folder, archive):
    # Use a separate directory entry on the same filesystem. Unlinking the
    # full backup leaves the original SQLite bytes intact, even on a full disk.
    sources = [p for p in folder.iterdir() if p.name.startswith('database') or '.sqlite' in p.name or p.suffix == '.db']
    if not sources:
        return
    if any(not regular(p) for p in sources):
        raise OSError(f'Unexpected snapshot layout: {folder}')
    for directory in (archive.parent, archive):
        if directory.is_symlink():
            raise OSError(f'Unsafe archive directory: {directory}')
        directory.mkdir(mode=0o700, exist_ok=True)
        if os.name == 'posix' and directory.stat().st_mode & 0o077:
            raise OSError(f'Archive directory must be private: {directory}')
    destination = archive / folder.name
    if destination.is_symlink():
        raise OSError(f'Unsafe snapshot destination: {destination}')
    destination.mkdir(mode=0o700, exist_ok=True)
    for source in sources + [folder / 'domain']:
        saved = destination / source.name
        if not saved.exists():
            os.link(source, saved)
        if not regular(saved) or not saved.samefile(source):
            raise OSError(f'Conflicting snapshot: {saved}')
    print(f'Preserved snapshot files: {destination}')


def retain(root, domain):
    for kind in ('cas', 'portal'):
        candidates = backups(root, kind, domain)
        for folder in candidates[KEEP:]:
            if any(Path(directory).is_mount() for directory, _, _ in os.walk(folder)):
                raise OSError(f'Mounted directory in backup: {folder}')
            if kind == 'cas':
                preserve_snapshot(folder, root / 'codynick-cas-snapshots' / domain)
            shutil.rmtree(folder)
        print(f'{kind}: kept {min(KEEP,len(candidates))}, retired {max(0,len(candidates)-KEEP)} full backups')
    print(f'Free space after upgrade: {shutil.disk_usage(root).free/GIB:.2f} GiB on {root}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['check','retain'])
    parser.add_argument('domain')
    args = parser.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9.-]+', args.domain):
        parser.error('Invalid site domain')
    if args.action == 'check':
        preflight(Path(__file__).resolve().parents[1], args.domain)
    else:
        retain(Path('/root'), args.domain)

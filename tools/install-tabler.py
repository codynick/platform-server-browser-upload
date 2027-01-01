"""Run with sudo python3 codynick-tabler-3.21.1-ai.94.zip on the platform host."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.parse import urlsplit
from zipfile import ZipFile

def prepare(archive, web):
    with ZipFile(archive) as z:
        manifest = json.loads(z.read('manifest.json'))
        files = {}
        for name, checksum in manifest.items():
            data = z.read(name)
            if hashlib.sha256(data).hexdigest() != checksum:
                raise ValueError('Checksum mismatch: '+name)
            files[name] = data
    if (web/'VERSION').read_text().strip() != '3.21.1-ai.93':
        raise ValueError('Requires installed version 3.21.1-ai.93')
    updates = {}
    for name, data in files.items():
        if not name.startswith('payload/'):
            continue
        key = name[len('payload/'):]
        target = web/key
        target.resolve().relative_to(web)
        if target.is_symlink():
            raise ValueError('Unexpected symlink: '+str(target))
        existing = target.read_bytes().replace(b'\r\n',b'\n')
        base = files['base/'+key]
        if key.endswith('.html'):
            # Account scripts and visibility are deployment-specific.
            changes = [(b'/assets/theme.js?v=3.21.1-ai.93', b'/assets/theme.js?v=3.21.1-ai.94')]
            if key == 'blocks/index.html':
                changes.append((b'version.js?v=3.21.1-ai.93', b'version.js?v=3.21.1-ai.94'))
            for old,new in changes:
                if existing.count(old)!=1 or new in existing:
                    raise ValueError('Unexpected page markup: '+key)
                existing = existing.replace(old,new)
                base = base.replace(old,new)
            if base != data:
                raise ValueError('Unapplied HTML change: '+key)
            data = existing
        elif existing != base:
            raise ValueError('Local changes detected: '+str(target))
        updates[target] = data
    return updates


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        tmp.write(data)
    staged = Path(tmp.name)
    try:
        if path.exists():
            shutil.copystat(path, staged)
            if hasattr(os,'chown'):
                os.chown(staged,path.stat().st_uid,path.stat().st_gid)
        else:
            staged.chmod(0o644)
        os.replace(staged,path)
    finally:
        staged.unlink(missing_ok=True)


def deploy(updates, backup):
    originals = {}
    for i,path in enumerate(updates):
        if path.exists():
            originals[path] = backup/str(i)
            shutil.copy2(path, originals[path])
        else:
            originals[path] = None
    (backup/'files.json').write_text(json.dumps({str(k):v.name if v else None for k,v in originals.items()},indent=2))
    print('File backup:',backup,flush=True)
    changed = []
    try:
        for path,data in updates.items():
            write(path,data)
            changed.append(path)
    except BaseException:
        print('Upgrade failed. Restoring previous files.',flush=True)
        for path in reversed(changed):
            if originals[path] is None:
                path.unlink(missing_ok=True)
            else:
                write(path,originals[path].read_bytes())
        raise


def main():
    if os.geteuid()!=0:
        raise SystemExit('Run with sudo python3.')
    config = json.loads(Path('/etc/codynick-cas/config.json').read_text())
    domain = config.get('DOMAIN') or urlsplit(config.get('PUBLIC_ORIGIN','')).hostname
    if not domain or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9.-]+',domain):
        raise ValueError('Invalid domain')
    web = Path('/var/www')/domain
    updates = prepare(sys.argv[0],web)
    backup = Path(tempfile.mkdtemp(prefix='codynick-tabler-ai94-',dir='/root'))
    deploy(updates,backup)
    print('Installed 3.21.1-ai.94. Reload https://'+domain+'/admin/ to see the updated controls.')


if __name__ == '__main__':
    main()

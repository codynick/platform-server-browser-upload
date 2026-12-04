"""Install or roll back the scoped LDAP account-status patch."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
VERSION = '3.21.1-ai.50'

def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()

def command(*args):
    subprocess.run(args, check=True)

def verify_manifest(root):
    manifest = json.loads((root/'PATCH_MANIFEST.json').read_text())
    for name, expected in manifest.items():
        path = (root/name).resolve()
        path.relative_to(root.resolve())
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise RuntimeError('Checksum mismatch: '+name)
    return manifest

def targets(web):
    return {'cas/backend/ldap_auth.py': Path('/opt/codynick-cas/ldap_auth.py'),
            'cas/backend/local_auth.py': Path('/opt/codynick-cas/local_auth.py'),
            **{name: web/name for name in ['admin/superadmin.html','admin/superadmin.js','blocks/version.js','VERSION','README.md','RELEASE_NOTES.md','START_HERE.txt']}}

def replace_file(source, target, metadata=None):
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.codynick-kflag-', dir=target.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(source.read_bytes())
        os.chmod(temporary, metadata['mode'] if metadata else 0o644)
        if metadata and hasattr(os, 'chown'):
            os.chown(temporary, metadata['uid'], metadata['gid'])
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)

def restore_files(backup):
    state = json.loads((backup/'restore.json').read_text())
    for name, info in state['files'].items():
        replace_file(backup/'files'/name, Path(info['target']), info)

def restore(backup):
    command('systemctl','stop','codynick-cas')
    try: restore_files(backup)
    finally: command('systemctl','start','codynick-cas')
    print('Restored files. Authentication settings and account data were not reverted.')

def preflight(web, mapping, root=ROOT):
    if (web/'VERSION').read_text().strip() not in tuple('3.21.1-ai.'+str(n) for n in range(38,51)):
        raise RuntimeError('Requires platform 3.21.1-ai.38 through ai.48. Nothing changed.')
    baseline = json.loads((root/'BASELINE.json').read_text())
    for name, target in mapping.items():
        if not target.is_file() or target.is_symlink():
            raise RuntimeError('Expected regular installed file: '+str(target))
        if name in baseline:
            updated = digest(root/'payload'/name)
            if digest(target) not in (baseline[name], updated, *json.loads((root/'PREVIOUS.json').read_text()).get(name, [])):
                raise RuntimeError('Installed authentication file differs from the reviewed version: '+str(target))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rollback', type=Path)
    args = parser.parse_args()
    if getattr(os,'geteuid',lambda: -1)() != 0: raise SystemExit('Run with sudo.')
    if args.rollback:
        restore(args.rollback.resolve()); return
    verify_manifest(ROOT)
    config = json.loads(Path('/etc/codynick-cas/config.json').read_text())
    domain = config.get('DOMAIN') or urlsplit(config.get('PUBLIC_ORIGIN','')).hostname
    if not domain or '/' in domain or domain in ('.','..'): raise RuntimeError('Invalid configured domain.')
    web = (Path('/var/www')/domain).resolve()
    mapping = targets(web)
    for name, target in mapping.items():
        target.resolve().relative_to(Path('/opt/codynick-cas') if name.startswith('cas/') else web)
    preflight(web, mapping)
    python = '/opt/codynick-cas/venv/bin/python'
    command(python, '-c', 'import flask,ldap3,requests,defusedxml')
    command('systemctl','is-active','--quiet','codynick-cas')
    print('Running isolated authentication checks before deployment...', flush=True)
    subprocess.run([python,'-m','unittest','discover','-s',str(ROOT/'checks/cas/backend'),'-p','test_*.py','-q'], check=True, cwd=ROOT/'checks')
    backup = Path(tempfile.mkdtemp(prefix='codynick-kflag-backup-', dir='/root')); backup.chmod(0o700)
    print('Backup: '+str(backup), flush=True)
    command('systemctl','stop','codynick-cas')
    deployed = False
    try:
        state = {'version':VERSION,'files':{}}
        for name, target in mapping.items():
            stat = target.stat()
            state['files'][name] = dict(target=str(target),mode=stat.st_mode & 0o777,uid=stat.st_uid,gid=stat.st_gid)
            saved=backup/'files'/name;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,saved)
        (backup/'restore.json').write_text(json.dumps(state,indent=2)+'\n')
        shutil.copy2(ROOT/'install-ldap-status.py',backup/'install-ldap-status.py')
        for name, target in mapping.items():
            deployed=True
            replace_file(ROOT/'payload'/name,target,state['files'][name])
            if digest(target)!=digest(ROOT/'payload'/name): raise RuntimeError('Installed checksum mismatch: '+name)
        command('systemctl','start','codynick-cas')
        for attempt in range(15):
            try:
                with urllib.request.urlopen('http://127.0.0.1:8791/api/me',timeout=3) as response:
                    if response.status==200: break
            except Exception:
                if attempt==14: raise
                time.sleep(1)
    except BaseException:
        if deployed:
            command('systemctl','stop','codynick-cas');restore_files(backup)
        command('systemctl','start','codynick-cas')
        print('Patch failed. Previous files restored.' if deployed else 'Deployment did not start; service restarted.')
        raise
    print('Installed '+VERSION+'. Open https://'+domain+'/admin/superadmin.html and refresh with Ctrl+F5.')
    print('Under LDAP account status, enable the check; attribute kflag; allowed value 0; Save.')
    print('The check starts disabled. Only LDAP sign-in is affected; existing sessions are unchanged.')
    print('Rollback: sudo python3 '+str(backup/'install-ldap-status.py')+' --rollback '+str(backup))

if __name__ == '__main__': main()

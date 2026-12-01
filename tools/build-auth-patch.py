"""Build the targeted authentication upgrade ZIP with LF text and checksums."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output', type=Path)
parser.add_argument('--ldap-wheels', type=Path, required=True)
args = parser.parse_args()
files = ['upgrade-auth.sh', 'rollback-auth.sh', 'AUTH_UPGRADE.md']
payload = ['VERSION', 'README.md', 'RELEASE_NOTES.md', 'START_HERE.txt', 'blocks/version.js',
           'cas/backend/ldap_auth.py', 'cas/ldap-requirements.txt', 'cas/backend/app.py', 'cas/backend/local_auth.py', 'cas/backend/sharing.py',
           'cas/backend/example_packages.py', 'cas/manage_auth.py', 'cas/bootstrap_admin.py',
           'cas/frontend/accounts.js', 'admin/index.html', 'admin/admin.js', 'admin/admin.css',
           'admin/superadmin.html', 'admin/superadmin.js']
payload += [p.relative_to(root).as_posix() for p in sorted((root/'cas/backend').glob('test_*.py'))]
entries = {name: (root/name).read_text(encoding='utf-8').replace('\r\n','\n').encode('utf-8') for name in files}
for name in payload:
    entries['payload/'+name] = (root/name).read_text(encoding='utf-8').replace('\r\n','\n').encode('utf-8')
entries['payload/assets/codynick-logo.png'] = (root/'assets/codynick-logo.png').read_bytes()
# Sharing tests need this binary fixture; it is not deployed by the patch.
entries['payload/blocks/examples/sim-dashboard.codynick'] = (root/'blocks/examples/sim-dashboard.codynick').read_bytes()
for wheel in ('ldap3-2.9.1-py2.py3-none-any.whl', 'pyasn1-0.6.5-py3-none-any.whl'):
    entries['wheels/'+wheel] = (args.ldap_wheels/wheel).read_bytes()
manifest = {name: hashlib.sha256(data).hexdigest() for name, data in sorted(entries.items())}
entries['PATCH_MANIFEST.json'] = (json.dumps(manifest, indent=2)+'\n').encode()
args.output.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(args.output, 'w', zipfile.ZIP_DEFLATED) as archive:
    for name, data in sorted(entries.items()): archive.writestr(name, data)
with zipfile.ZipFile(args.output) as archive:
    assert archive.testzip() is None
    for name, expected in manifest.items(): assert hashlib.sha256(archive.read(name)).hexdigest() == expected
digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
args.output.with_suffix('.zip.sha256').write_text(digest+'  '+args.output.name+'\n', encoding='ascii')
print(f'{args.output}\n{args.output.stat().st_size:,} bytes; {len(entries)} files\nSHA256: {digest}')

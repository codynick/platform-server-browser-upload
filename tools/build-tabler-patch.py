"""Build the standalone Tabler ZIP from the release files and the ai.93 base."""
from pathlib import Path
import hashlib
import json
import zipfile

root = Path(__file__).resolve().parents[1]
version = (root/'VERSION').read_text().strip()
output = root/'releases'/f'codynick-tabler-{version}.zip'
pages = ['index.html','blocks/index.html','blocks/stage.html','simulator/index.html',
         'dashboard/index.html','admin/index.html','admin/superadmin.html',
         'sharing/index.html','sharing/manage.html','sharing/gallery.html']
names = ['assets/theme.css','assets/theme.js',*pages,'blocks/version.js',
         'README.md','RELEASE_NOTES.md','START_HERE.txt','VERSION']
entries = {'__main__.py': (root/'tools/install-tabler.py').read_bytes()}
base_zip = root/'releases/codynick-tabler-3.21.1-ai.93.zip'
if version != '3.21.1-ai.94':
    raise SystemExit('This builder targets ai.94')
if hashlib.sha256(base_zip.read_bytes()).hexdigest() != base_zip.with_suffix('.zip.sha256').read_text().split()[0]:
    raise SystemExit('Incorrect ai.93 ZIP checksum')
with zipfile.ZipFile(base_zip) as previous:
    for name in names:
        entries['payload/'+name] = (root/name).read_bytes().replace(b'\r\n',b'\n')
        entries['base/'+name] = previous.read('payload/'+name)
manifest = {key:hashlib.sha256(value).hexdigest() for key,value in entries.items()}
entries['manifest.json'] = json.dumps(manifest,indent=2).encode()
with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
    for key,data in entries.items():
        z.writestr(key,data)
with zipfile.ZipFile(output) as z:
    assert z.testzip() is None
    for key,data in entries.items():
        assert z.read(key)==data
checksum = hashlib.sha256(output.read_bytes()).hexdigest()
output.with_suffix('.zip.sha256').write_text(checksum+'  '+output.name+'\n',encoding='ascii')
print(output,output.stat().st_size,checksum)

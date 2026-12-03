from pathlib import Path
import unittest,tempfile,json,importlib.util,hashlib
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('installer',ROOT/'install-ldap-status.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class InstallerTests(unittest.TestCase):
 def test_manifest_rejects_corruption(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);(r/'payload').mkdir();p=r/'payload/file';p.write_bytes(b'good')
   (r/'PATCH_MANIFEST.json').write_text(json.dumps({'payload/file':hashlib.sha256(b'good').hexdigest()}))
   self.assertIn('payload/file',m.verify_manifest(r));p.write_bytes(b'bad')
   with self.assertRaises(RuntimeError):m.verify_manifest(r)
 def test_manifest_rejects_escape(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);(r/'PATCH_MANIFEST.json').write_text(json.dumps({'../escape':'bad'}))
   with self.assertRaises(ValueError):m.verify_manifest(r)
 def test_file_restore_preserves_content(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);target=r/'installed';target.write_bytes(b'old');source=r/'new';source.write_bytes(b'new')
   backup=r/'backup';(backup/'files').mkdir(parents=True);(backup/'files/file').write_bytes(b'old')
   (backup/'restore.json').write_text(json.dumps({'files':{'file':dict(target=str(target),mode=0o644,uid=0,gid=0)}}))
   m.replace_file(source,target);self.assertEqual(target.read_bytes(),b'new')
   with patch.object(m.os,'chown',create=True):m.restore_files(backup)
   self.assertEqual(target.read_bytes(),b'old')
 def test_preflight_version_and_modified_source(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);(r/'PREVIOUS.json').write_text('{}');web=r/'web';web.mkdir();target=web/'auth.py';target.write_bytes(b'old')
   (r/'payload').mkdir();(r/'payload/auth.py').write_bytes(b'new')
   (r/'BASELINE.json').write_text(json.dumps({'auth.py':m.digest(target)}));(web/'VERSION').write_text('3.21.1-ai.45')
   m.preflight(web,{'auth.py':target},r)
   target.write_bytes(b'custom')
   with self.assertRaises(RuntimeError):m.preflight(web,{'auth.py':target},r)
   (web/'VERSION').write_text('3.21.1-ai.37')
   with self.assertRaises(RuntimeError):m.preflight(web,{'auth.py':target},r)

if __name__=='__main__':unittest.main()

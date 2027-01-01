"""Exercise the actual release ZIP against an isolated platform tree."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import unittest

root = Path(__file__).resolve().parents[1]
archive = root/'releases/codynick-tabler-3.21.1-ai.94.zip'


class TablerPatch(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.web = Path(tmp.name)/'www'
        self.backup = Path(tmp.name)/'backup'
        self.backup.mkdir()
        self.script = {'__name__':'installer'}
        with ZipFile(archive) as z:
            exec(compile(z.read('__main__.py'),'installer','exec'),self.script)
            for name in z.namelist():
                if name.startswith('base/'):
                    key = name[5:]
                    target = self.web/key
                    target.parent.mkdir(parents=True,exist_ok=True)
                    target.write_bytes(z.read(name))
        self.editor = self.web/'blocks/index.html'
        self.editor.write_bytes(self.editor.read_bytes().replace(b'/blocks/accounts.js?v=3.21.0',b'/blocks/accounts.js?v=3.21.1-ai.93'))
        self.updates = self.script['prepare'](archive,self.web)

    def test_base_and_theme_scope(self):
        with ZipFile(root/'releases/codynick-tabler-3.21.1-ai.93.zip') as previous:
            for path in self.updates:
                name = path.relative_to(self.web).as_posix()
                self.assertNotIn(name, ['cas/backend/app.py','cas/backend/config.json'])
                baseline = previous.read('payload/'+name)
                if path != self.editor:
                    self.assertEqual(path.read_bytes(),baseline)
            css = self.web/'assets/theme.css'
            self.assertTrue(self.updates[css].startswith(css.read_bytes()))

    def test_release(self):
        self.script['deploy'](self.updates,self.backup)
        self.assertIn(b'accounts.js?v=3.21.1-ai.93',self.editor.read_bytes())
        for path in self.updates:
            if path==self.editor:
                self.assertIn(b'theme.js?v=3.21.1-ai.94',path.read_bytes())
                continue
            # The archived ai.94 payload is the baseline, not a newer working tree.
            with ZipFile(archive) as z:
                self.assertEqual(z.read('payload/'+path.relative_to(self.web).as_posix()),path.read_bytes())
        self.assertEqual(len(json.loads((self.backup/'files.json').read_text())),len(self.updates))
        with self.assertRaises(ValueError):
            self.script['prepare'](archive,self.web)

    def test_rollback(self):
        previous = {p:p.read_bytes() if p.exists() else None for p in self.updates}
        write = self.script['write']
        def fail_once(path,data):
            if path==self.editor:
                raise RuntimeError('simulated write failure')
            write(path,data)
        self.script['write'] = fail_once
        with self.assertRaises(RuntimeError):
            self.script['deploy'](self.updates,self.backup)
        for path,data in previous.items():
            self.assertEqual(path.read_bytes() if path.exists() else None,data)

    def test_modified_server(self):
        (self.web/'assets/theme.css').write_bytes(b'/* local customization */')
        with self.assertRaises(ValueError):
            self.script['prepare'](archive,self.web)
        self.assertEqual((self.web/'VERSION').read_text().strip(),'3.21.1-ai.93')


if __name__=='__main__':
    unittest.main()

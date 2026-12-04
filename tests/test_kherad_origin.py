"""Exercise the actual setup preflight against isolated Apache fixtures."""
import ast
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

SOURCE = pathlib.Path(__file__).resolve().parents[1]

class OriginTests(unittest.TestCase):
    def test_http_preflight(self):
        setup = (SOURCE / 'setup.sh').read_text(encoding='utf-8')
        blocks = re.findall(r"<<'PY'\n(.*?)\nPY", setup, re.S)
        for code in blocks:
            ast.parse(code)
        check = next(code for code in blocks if 'Remove redirects' in code)
        with tempfile.TemporaryDirectory() as temp:
            sites = pathlib.Path(temp)
            check = check.replace('/etc/apache2/sites-enabled', sites.as_posix())
            site = sites / 'portal.conf'
            for port, domain, redirect, success in [
                (80, 'codynick.kheradedu.ir', '', True),
                (443, 'codynick.kheradedu.ir', '', False),
                (80, 'other.example', '', False),
                (80, 'codynick.kheradedu.ir', ' Redirect / https://codynick.kheradedu.ir/', False),
                (80, 'codynick.kheradedu.ir', ' RewriteRule ^ https://example/ [R]', False),
            ]:
                with self.subTest(port=port, domain=domain, redirect=redirect):
                    site.write_text(f'<VirtualHost *:{port}>\n ServerName {domain}\n{redirect}\n</VirtualHost>\n')
                    result = subprocess.run([sys.executable, '-c', check, 'codynick.kheradedu.ir'], capture_output=True, text=True)
                    self.assertEqual(result.returncode == 0, success, result.stderr)

if __name__ == '__main__':
    unittest.main(verbosity=2)

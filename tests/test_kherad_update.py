"""Exercise the upgrade transaction on a disposable tree, never a live service."""
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from contextlib import closing
from tools import kherad_update as update


class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.repo = root / 'release'
        self.repo.mkdir()
        self.domain = 'school.test'
        db = root / 'private.sqlite'
        with closing(sqlite3.connect(db)) as conn:
            conn.executescript("""
                CREATE TABLE auth_settings(id INTEGER,body TEXT,revision INTEGER);
                INSERT INTO auth_settings VALUES(1,'{"ldap_enabled":true}',7);
                CREATE TABLE auth_secrets(name TEXT,value TEXT);
                INSERT INTO auth_secrets VALUES('ldap_bind_password','test-marker');
                CREATE TABLE projects(id INTEGER);
                INSERT INTO projects VALUES(10);
            """)
        config = root / 'etc/codynick-cas/config.json'
        config.parent.mkdir(parents=True)
        config.write_text(json.dumps({'DATABASE':str(db),'PUBLIC_ORIGIN':'https://'+self.domain}))
        self.site = site = update.Site(self.domain, root)
        site.store.mkdir()
        for key, dest in site.targets.items():
            if key == 'upgrade-codynick':
                continue
            if key[4:] in update.SECTIONS:
                dest = dest / 'fixture'
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text('old')
        for name in ('local_auth.py','ldap_auth.py','requirements.txt','example_packages.py'):
            (site.backend/name).write_text('original')
        (site.web/'VERSION').write_text('3.21.1-kherad.3')
        (self.repo/'VERSION').write_text(update.VERSION)
        shutil.copytree(site.backend,self.repo/'cas/backend')
        self.auth = update.check_db(db)
        self.protected = site.protected()
        self.services = self.mock('service')
        self.health = self.mock('health')
        self.mock('Site.deploy').side_effect = self.deploy

    def mock(self, name):
        p = patch('tools.kherad_update.' + name)
        self.addCleanup(p.stop)
        return p.start()

    def deploy(self, repo):
        (self.site.web/'VERSION').write_text(update.VERSION)
        (self.site.web/'blocks/new').write_text('new')
        (self.site.backend/'app.py').write_text('new')
        cmd = self.site.targets['upgrade-codynick']
        cmd.parent.mkdir(parents=True)
        cmd.write_text('shortcut')
        with closing(sqlite3.connect(self.site.db)) as conn:
            conn.executescript('CREATE TABLE journeys(uid TEXT); INSERT INTO projects VALUES(20);')

    def assert_original(self, count):
        self.assertEqual(self.protected, self.site.protected())
        self.assertEqual(self.auth,update.check_db(self.site.db))
        self.assertEqual((self.site.web/'VERSION').read_text(),'3.21.1-kherad.3')
        self.assertFalse((self.site.web/'blocks/new').exists())
        self.assertFalse(self.site.targets['upgrade-codynick'].exists())
        self.assertEqual((self.site.backend/'app.py').read_text(),'old')
        with closing(sqlite3.connect(self.site.db)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM projects').fetchone()[0],count)

    def test_rollback_preserves_new_work_and_exact_restore(self):
        self.site.run('upgrade',self.repo)
        backup = next(self.site.store.iterdir())
        self.site.run('rollback',backup)
        self.assert_original(2)
        self.site.run('restore-snapshot',backup)
        self.assert_original(1)
        self.assertEqual(len(list(self.site.store.iterdir())),3)

    def test_health_failure(self):
        self.health.side_effect = [RuntimeError('health'),None]
        with self.assertRaisesRegex(RuntimeError,'health'):
            self.site.run('upgrade',self.repo)
        self.assert_original(1)

    def test_refuse_drift(self):
        (self.repo/'cas/backend/ldap_auth.py').write_text('changed')
        with self.assertRaises(ValueError):
            self.site.run('upgrade',self.repo)
        self.services.assert_not_called()
        self.assert_original(1)

    def test_corrupt_backup(self):
        backup = self.site.snapshot()
        (backup/'backend/app.py').write_text('corrupt')
        with self.assertRaises(RuntimeError):
            self.site.run('rollback',backup)
        self.services.assert_not_called()
        self.assert_original(1)

    def test_snapshot_cannot_revert_ldap_changes(self):
        backup = self.site.snapshot()
        with closing(sqlite3.connect(self.site.db)) as db:
            db.executescript("UPDATE auth_secrets SET value='new-marker';")
        changed = update.check_db(self.site.db)
        with self.assertRaisesRegex(RuntimeError, 'authentication differs'):
            self.site.run('restore-snapshot',backup)
        self.assertEqual(update.check_db(self.site.db),changed)
        self.services.assert_called_with('start')

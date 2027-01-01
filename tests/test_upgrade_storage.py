import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from tools import upgrade_storage as storage


class UpgradeStorageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.domain = "code.codynick.com"

    def backup(self, kind, index, domain=None):
        folder = self.root / f"codynick-{kind}-backup-{index:08d}"
        folder.mkdir()
        marker = "domain" if kind == "cas" else "deploy-domain"
        (folder / marker).write_text(domain or self.domain)
        (folder / "rollback.sh").touch()
        if kind == "cas":
            db = sqlite3.connect(folder / "database.sqlite3")
            db.execute("CREATE TABLE projects AS SELECT ? AS id", (index,))
            db.commit()
            db.close()
            (folder / "database-path").write_text("/var/lib/codynick-cas/projects.sqlite3")
        stamp = 1700000000 + index
        os.utime(folder, (stamp, stamp))
        return folder

    def test_retention_and_repeat(self):
        other = self.backup("cas", 0, "other.example")
        incomplete = self.backup("portal", 0)
        (incomplete / "rollback.sh").unlink()
        groups = {kind: [self.backup(kind, i) for i in range(1, 9)]
                  for kind in ("cas", "portal")}
        for _ in range(2):
            storage.retain(self.root, self.domain)
        for kind, folders in groups.items():
            self.assertEqual(storage.backups(self.root, kind, self.domain), list(reversed(folders[-5:])))
            self.assertTrue(all(not p.exists() for p in folders[:3]))
        self.assertTrue(other.exists() and incomplete.exists())
        for index, folder in enumerate(groups["cas"][:3], 1):
            archive = self.root / "codynick-cas-snapshots" / self.domain / folder.name
            self.assertTrue((archive / "database-path").exists())
            db = sqlite3.connect(archive / "database.sqlite3")
            self.assertEqual(db.execute("SELECT id FROM projects").fetchone(), (index,))
            db.close()

    def test_archive_failure_preserves_backup(self):
        folders = [self.backup("cas", i) for i in range(6)]
        with patch.object(os, "link", side_effect=OSError), self.assertRaises(OSError):
            storage.retain(self.root, self.domain)
        self.assertTrue(all((p / "database.sqlite3").exists() for p in folders))

    def test_space_combines_same_device_and_reserve(self):
        with patch.object(storage.shutil, "disk_usage") as usage:
            usage.return_value.free = 2 * storage.GIB
            storage.check_space([(self.root, storage.GIB)])
            with self.assertRaises(SystemExit):
                storage.check_space([(self.root, storage.GIB), (self.root / "missing", 1)])

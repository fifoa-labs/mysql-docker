"""Regression tests for the public command defaults and interrupted archives."""
import contextlib
import gzip
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from test_maintenance import maintenance as m


class SuccessorTests(unittest.TestCase):
    def test_backup_cli(self):
        for flags, modern in (([], True), (["--modern"], True), (["--legacy"], False)):
            with self.subTest(flags=flags), mock.patch("sys.argv", ["backup", *flags]), mock.patch.object(m, "backup") as write:
                self.assertEqual(m.main("mysql", "backup"), 0)
                write.assert_called_once_with("mysql", modern)

    def test_orphan_managed_dump_cannot_be_downgraded(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.dict(os.environ, {
            "BACKUP_DIR": directory, "MYSQL_DATABASE": "example", "MYSQL_ROOT_PASSWORD": "test"
        }, clear=True):
            name = "backup_7fbbe7a82fa1_20261126T151751983605Z_e3b5a385.sql.gz"
            (Path(directory) / name).write_bytes(gzip.compress(b"SELECT 1;"))
            with mock.patch.object(m, "query") as query, self.assertRaisesRegex(m.MaintenanceError, "manifest"):
                m.restore("mysql", name, yes=True, confirm_db="example", legacy=True, legacy_confirm_db="example")
            query.assert_not_called()
            with contextlib.redirect_stdout(io.StringIO()) as output:
                m.list_backups("mysql", True)
            self.assertEqual(output.getvalue().strip(), "[]")

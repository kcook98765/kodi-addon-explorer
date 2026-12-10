import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'script.addonexplorer'))

from addon_origin import installed_origins, source


class OriginTest(unittest.TestCase):
    def test_source_distinction_uses_records_not_names(self):
        self.assertEqual(source('repository.xbmc.org', 'user'), 'official')
        self.assertEqual(source('repository.other', 'user'), 'third_party')
        self.assertEqual(source('b6a50484-93a0-4afb-a01c-8d17e059feda', 'user'), 'stock')
        self.assertEqual(source(None, 'system'), 'stock')
        self.assertEqual(source('', 'user'), 'unknown')
        self.assertEqual(source(None, 'user'), 'unknown')
        self.assertEqual(source('https://example.com', 'user'), 'unknown')
        self.assertEqual(source('repository.xbmc.org.fake', 'user'), 'third_party')

    def test_reads_current_db_without_changing_it(self):
        with tempfile.TemporaryDirectory() as root:
            db = Path(root) / 'Addons33.db'
            with closing(sqlite3.connect(db)) as conn:
                conn.execute('CREATE TABLE installed (addonID TEXT, origin TEXT)')
                conn.execute('INSERT INTO installed VALUES (?, ?)', ('example.addon', 'repository.xbmc.org'))
                conn.commit()
            before = (db.read_bytes(), db.stat().st_mtime_ns)
            self.assertEqual(installed_origins(root, '21.3 (21.3.0)'),
                             {'example.addon':'repository.xbmc.org'})
            self.assertEqual(installed_origins(root, '99.0'), {})
            self.assertEqual((db.read_bytes(), db.stat().st_mtime_ns), before)

    def test_missing_corrupt_and_new_schema_are_safe(self):
        with tempfile.TemporaryDirectory() as root:
            db = Path(root) / 'Addons33.db'
            self.assertEqual(installed_origins(root, '21.3'), {})
            self.assertFalse(db.exists())
            db.write_bytes(b'not sqlite')
            self.assertEqual(installed_origins(root, '21.3'), {})
            db.unlink()
            db.touch()
            self.assertEqual(installed_origins(root, '21.3'), {})

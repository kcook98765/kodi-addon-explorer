import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'script.addonexplorer'))
from inventory import browse, category, location


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {'id': 'k.z', 'name': 'Beta', 'category': 'program', 'enabled': False, 'location': 'user'},
            {'id': 'k.b', 'name': 'Echo', 'category': 'library', 'enabled': True, 'location': 'system'},
            {'id': 'k.a', 'name': 'ECHO', 'category': 'program', 'enabled': False, 'location': 'user'},
            {'id': 'k.x', 'name': 'Echo', 'category': 'program', 'enabled': 0, 'location': 'user'},
        ]

    def ids(self, **options):
        return [r['id'] for r in browse(self.rows, **options)]

    def test_filters_intersect_and_preserve_unknown_state(self):
        self.assertEqual(self.ids(selected_category='program', state='disabled', place='user'), ['k.z', 'k.a'])
        self.assertEqual(self.ids(selected_category='program', state='enabled', place='user'), [])
        self.assertEqual(self.ids(state='unknown'), ['k.x'])
        self.assertEqual(self.ids(), ['k.z', 'k.a', 'k.b', 'k.x'])
        self.assertEqual([r['id'] for r in self.rows], ['k.z', 'k.b', 'k.a', 'k.x'])

    def test_ties_stable_for_reverse_and_all_sort_modes(self):
        for order, expected in {
            'az': ['k.z', 'k.a', 'k.b', 'k.x'],
            'za': ['k.a', 'k.b', 'k.x', 'k.z'],
            'category': ['k.b', 'k.z', 'k.a', 'k.x'],
            'id': ['k.a', 'k.b', 'k.x', 'k.z'],
        }.items():
            self.assertEqual(self.ids(order=order), expected)
            self.assertEqual([r['id'] for r in browse(reversed(self.rows), order=order)], expected)

    def test_type_mapping_uses_metadata_not_id(self):
        self.assertEqual(category('xbmc.python.script'), 'program')
        self.assertEqual(category('xbmc.gui.skin'), 'skin')
        self.assertEqual(category('xbmc.metadata.scraper.library'), 'library')
        self.assertEqual(category('xbmc.metadata.scraper.movies'), 'metadata')
        self.assertEqual(category('xbmc.addon.repository'), 'repository')
        self.assertEqual(category('kodi.inputstream'), 'system')
        self.assertEqual(category('unknown'), 'unknown')
        self.assertEqual(category(None), 'unknown')
        self.assertEqual(category('future.type'), 'other')

    def test_location_is_component_bounded_and_never_guesses(self):
        paths = {'/kodi/system/x': 'system', '/owner/addons/x': 'user',
                 '/owner/addons/': 'unknown', '/owner/addons-backup/x': 'unknown',
                 '/owner/addons/../x': 'unknown', '/elsewhere/x': 'unknown',
                 'special://home/addons/x': 'unknown', 'smb://nas/addons/x': 'unknown',
                 '//nas/addons/x': 'unknown', 'relative/x': 'unknown'}
        for path, expected in paths.items():
            with self.subTest(path=path):
                self.assertEqual(location(path, '/kodi/system', '/owner/addons'), expected)
        self.assertEqual(location('/kodi/system/x/y', '/kodi/system', '/kodi/system/x'), 'unknown')

    def test_windows_drive_case_and_unc(self):
        import ntpath
        with patch('inventory.os.path', ntpath):
            self.assertEqual(location('c:/KODI/addons/a', 'C:/Kodi/addons/', 'D:/user/addons'), 'system')
            self.assertEqual(location('D:/user/addons/a', 'C:/Kodi/addons/', 'D:/user/addons'), 'user')
            self.assertEqual(location('//nas/user/addons/a', 'C:/Kodi/addons/', '//nas/user/addons'), 'unknown')

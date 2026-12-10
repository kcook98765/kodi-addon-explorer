"""Predictable, offline inventory classification and ordering."""
import os

CATEGORIES = {
    'media': 'Media plug-ins',
    'program': 'Programs',
    'skin': 'Skins',
    'service': 'Services',
    'repository': 'Repositories',
    'metadata': 'Scrapers',
    'library': 'Libraries',
    'game': 'Games',
    'resource': 'Resources',
    'system': 'System extensions',
    'other': 'Other',
    'unknown': 'Unknown category',
}
LOCATIONS = {'system': 'Kodi installation', 'user': 'User add-ons folder', 'unknown': 'Unknown location'}
STATES = {'enabled': 'Enabled', 'disabled': 'Disabled', 'unknown': 'Unknown status'}
ORDERS = {'az': 'Name A-Z', 'za': 'Name Z-A', 'category': 'Category', 'id': 'Add-on ID'}


def category(kodi_type):
    if not isinstance(kodi_type, str) or kodi_type in ('', 'unknown'):
        return 'unknown'
    if kodi_type in ('xbmc.addon.video', 'xbmc.addon.audio', 'xbmc.addon.image',
                     'xbmc.python.pluginsource'):
        return 'media'
    if kodi_type in ('xbmc.python.script', 'xbmc.addon.executable', 'kodi.context.item'):
        return 'program'
    if kodi_type == 'xbmc.gui.skin':
        return 'skin'
    if kodi_type == 'xbmc.service':
        return 'service'
    if kodi_type == 'xbmc.addon.repository':
        return 'repository'
    if kodi_type in ('xbmc.python.module', 'xbmc.python.library', 'xbmc.metadata.scraper.library'):
        return 'library'
    if kodi_type.startswith('xbmc.metadata.scraper.'):
        return 'metadata'
    if kodi_type in ('kodi.gameclient', 'kodi.game.controller', 'kodi.addon.game', 'kodi.resource.games'):
        return 'game'
    if kodi_type.startswith('kodi.resource.'):
        return 'resource'
    if kodi_type in ('kodi.pvrclient', 'kodi.inputstream', 'kodi.peripheral', 'kodi.vfs',
                     'kodi.audiodecoder', 'kodi.audioencoder', 'kodi.imagedecoder'):
        return 'system'
    return 'other'


def _local(path):
    if (not isinstance(path, str) or not path or '\x00' in path or '://' in path
            or path.startswith(('//', '\\\\')) or '..' in path.replace('\\', '/').split('/')
            or not os.path.isabs(path)):
        return ''
    return os.path.normcase(os.path.normpath(path))


def location(path, system_root, user_root):
    """Classify the reported path, never infer who installed an add-on."""
    target = _local(path)
    matches = []
    if target:
        for label, root in (('system', system_root), ('user', user_root)):
            root = _local(root)
            if root and root != target:
                try:
                    if os.path.commonpath((root, target)) == root:
                        matches.append(label)
                except ValueError:
                    pass  # Different drives on Windows.
    return matches[0] if len(matches) == 1 else 'unknown'


def _text(value):
    return value.casefold() if isinstance(value, str) else ''


def browse(rows, selected_category='all', state='all', place='all', order='az', selected_source='all'):
    """Compose selections without mutating the caller's inventory."""
    result = []
    for row in rows:
        enabled = row.get('enabled')
        actual_state = 'enabled' if enabled is True else 'disabled' if enabled is False else 'unknown'
        if selected_category != 'all' and row.get('category', 'unknown') != selected_category:
            continue
        if state != 'all' and actual_state != state:
            continue
        if place != 'all' and row.get('location', 'unknown') != place:
            continue
        if selected_source != 'all' and row.get('source', 'unknown') != selected_source:
            continue
        result.append(row)

    def identity(row):
        value = row.get('id')
        return _text(value), value if isinstance(value, str) else ''

    def name(row):
        return _text(row.get('name')) or _text(row.get('id'))

    # Name descending reverses names only, retaining stable ID tie breaks.
    result.sort(key=identity)
    if order == 'id':
        return result
    result.sort(key=name, reverse=order == 'za')
    if order == 'category':
        result.sort(key=lambda row: CATEGORIES.get(row.get('category'), 'Unknown category').casefold())
    return result

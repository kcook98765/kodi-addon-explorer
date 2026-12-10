"""Read Kodi's recorded installation source without updating its database."""
import re
from contextlib import closing
from pathlib import Path

SOURCES = {
    'stock': 'Stock Kodi',
    'official': 'Official Kodi repository',
    'third_party': 'Third-party repository',
    'unknown': 'Manual / unknown',
}
_SYSTEM = 'b6a50484-93a0-4afb-a01c-8d17e059feda'
_REPOSITORY = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z')


def installed_origins(database_dir, build_version):
    # Only use the schema verified for these Kodi versions. Older databases may
    # still exist after upgrades; never guess from the newest file on disk.
    if not database_dir or not re.match(r'^(?:21|22)(?=[.-]|$)', build_version or ''):
        return {}
    try:
        import sqlite3
    except ImportError:
        return {}
    try:
        folder = Path(database_dir)
        if not folder.is_absolute():
            return {}
        path = folder / 'Addons33.db'
        if path.is_symlink() or not path.is_file():
            return {}
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=0.15)) as db:
            return dict(db.execute('SELECT addonID, origin FROM installed'))
    except (OSError, ValueError, sqlite3.Error):
        return {}


def source(origin, install_location):
    if origin == _SYSTEM:
        return 'stock'
    if origin == 'repository.xbmc.org':
        return 'official'
    if isinstance(origin, str) and _REPOSITORY.fullmatch(origin):
        return 'third_party'
    return 'stock' if install_location == 'system' else 'unknown'

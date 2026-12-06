# -*- coding: utf-8 -*-
"""Standalone full-screen Kodi Omega XML window addon (default.py).

Loads installed addons via xbmc.executeJSONRPC only, renders them in a
native xbmcgui.WindowXML full-screen window, and can open the local
README/HELP docs through xbmcgui.Dialog().textviewer.

No network access: no urllib/socket/HTTP/subprocess imports anywhere.
"""

import json
from pathlib import Path

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from explorer_metadata import parse_metadata
from docs_reader import references, sections
from local_media import resolve_image

ROW_FIRST = 510
PAGE_SIZE = 6
DETAIL_TEXT_ID = 200
DETAIL_LABEL_ID = 201
BTN_SEARCH_ID = 300
BTN_CLEAR_ID = 301
BTN_DOCS_ID = 302
BTN_CLOSE_ID = 303

LOCAL_DOC_NAMES = ('README.md', 'README.txt', 'README', 'HELP.md', 'HELP.txt')
MAX_DOC_BYTES = 65536 + 1

# Addon path resolved via the running addon instance (safe even without addon.xml).
try:
    ADDON_PATH = xbmcaddon.Addon().getAddonInfo('path')
except Exception:
    ADDON_PATH = str(Path(__file__).resolve().parent)


def clean(value):
    """Return a sanitized, stripped unicode string; any non-string becomes ''."""
    if value is None:
        return ''
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        return str(value)
    if not isinstance(value, str):
        return ''
    return value.replace('[', '(').replace(']', ')').strip()


def filter_rows(rows, query):
    """Case-insensitive title/ID filter. Invalid rows are dropped."""
    needle = clean(query).casefold()
    result = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        title = clean(row.get('name'))
        ident = clean(row.get('id')).casefold()
        if not title and not ident:
            continue
        if needle and needle not in title.casefold() and needle not in ident:
            continue
        result.append(row)
    return result


def read_local_doc(base_dir, *, raw=False):
    """Read the first existing local doc file under base_dir.

    Searches fixed names in order; verifies each candidate resolves inside
    the resolved base directory (rejects traversal and escaping symlinks);
    reads at most 65536+1 bytes and decodes with replacement.
    Returns (text, truncated) or (None, None) when no readable doc exists.
    """
    if not base_dir:
        return None, None
    try:
        base = Path(str(base_dir)).resolve()
    except (OSError, ValueError, RuntimeError):
        return None, None
    if not base.is_dir():
        return None, None
    for name in LOCAL_DOC_NAMES:
        candidate = base / name
        try:
            resolved = candidate.resolve()
        except Exception:
            continue
        try:
            resolved.relative_to(base)
        except ValueError:
            continue
        if not resolved.is_file():
            continue
        try:
            with resolved.open('rb') as doc:
                data = doc.read(MAX_DOC_BYTES)
        except Exception:
            continue
        truncated = len(data) >= MAX_DOC_BYTES
        text = data[:65536].decode('utf-8', errors='replace')
        return (text if raw else clean(text)), truncated
    return None, None


def _installed_path(row):
    if not row:
        return ""
    path = row.get('path')
    if not path:
        try:
            path = xbmcaddon.Addon(row['id']).getAddonInfo('path')
        except (RuntimeError, KeyError):
            return ""
    if not isinstance(path, str) or ("://" in path and not path.startswith("special://")):
        return ""
    local = xbmcvfs.translatePath(path)
    return local if local and not local.startswith(("//", chr(92)*2)) and Path(local).is_absolute() else ""


def _manifest_info(row):
    path = _installed_path(row)
    if not path:
        return {}
    try:
        base = Path(path).resolve(strict=True)
        manifest = (base / "addon.xml").resolve(strict=True)
        manifest.relative_to(base)
        if not manifest.is_file():
            return {}
        with manifest.open("rb") as handle:
            info = parse_metadata(handle.read(65537), row['id'])
    except (OSError, RuntimeError, ValueError):
        return {}
    return info


def _developer_text(row):
    info = _manifest_info(row)
    rows = []
    for key, label in (("provider", "Developer"), ("license", "License"), ("website", "Website"), ("forum", "Forum"), ("source", "Source"), ("email", "Email")):
        if info.get(key):
            rows.append(label + ": " + info[key])
    if info.get("dependencies"):
        rows.extend(["", "Declared dependencies:"] + info["dependencies"])
    return '\n'.join(rows).strip() or "No declared developer information was found."


def _fetch_installed_addons():
    """Return installed addons via Addons.GetAddons JSON-RPC; no network."""
    params = {
        'installed': True,
        'enabled': 'all',
        'properties': ['name', 'version', 'enabled', 'summary', 'path'],
    }
    try:
        raw = xbmc.executeJSONRPC(
            json.dumps({'jsonrpc': '2.0', 'method': 'Addons.GetAddons',
                        'params': params, 'id': 1}))
        payload = json.loads(raw)
    except Exception:
        return []
    result = payload.get('result') if isinstance(payload, dict) else None
    data = result.get('addons') if isinstance(result, dict) else None
    if not isinstance(data, list):
        return []
    rows = []
    for item in data:
        if not isinstance(item, dict):
            continue
        rows.append({
            'id': clean(item.get('addonid')),
            'name': clean(item.get('name')),
            'version': clean(item.get('version')),
            'enabled': item.get('enabled'),
            'summary': clean(item.get('summary')),
            'path': clean(item.get('path')),
        })
    return sorted(filter_rows(rows, ''), key=lambda row: (row['name'].casefold(), row['id'].casefold()))


class ImagePreview(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        self.image_path = kwargs.get('image_path', '')
        self.image_label = kwargs.get('image_label', 'Local screenshot')

    def onInit(self):
        self.getControl(600).setImage(self.image_path)
        self.getControl(601).setLabel(self.image_label)

    def onClick(self, control_id):
        if control_id == 602:
            self.close()

    def onAction(self, action):
        if action.getId() in (10, 92):
            self.close()


def _read_docs(row, dialog):
    doc, truncated = read_local_doc(_installed_path(row), raw=True)
    if not doc:
        dialog.textviewer('Documentation', 'No local README or HELP was found.')
        return
    inventory = sections(doc)
    title = clean(row.get('name')) or 'Add-on documentation'
    controls = ['Read entire document'] + [name for name, _ in inventory]
    selected = dialog.select(title + ' — Documentation', controls)
    if selected < 0:
        return
    if selected == 0:
        body = '\n\n'.join(name + '\n\n' + contents for name, contents in inventory)
    else:
        heading, body = inventory[selected-1]
        title += ' — ' + heading
    if truncated:
        body += '\n\n… (truncated at 64 KiB)'
    dialog.textviewer(title, body or 'This section is empty.')


def _resources(row, dialog):
    if not row:
        return
    choice = dialog.select('Add-on resources', ['Local screenshots', 'Documentation links', 'Tutorial references'])
    if choice < 0:
        return
    local = _installed_path(row)
    doc, _ = read_local_doc(local, raw=True)
    refs = references(doc or '')
    if choice == 0:
        seen = set()
        previews = []
        declared = [('Screenshot', p) for p in _manifest_info(row).get('screenshots', [])]
        declared += [(label, p) for kind, label, p in refs if kind == 'image']
        for label, ref in declared[:32]:
            resolved = resolve_image(local, ref)
            if resolved and resolved not in seen and len(previews) < 12:
                previews.append((clean(label), resolved))
                seen.add(resolved)
        if not previews:
            dialog.textviewer('Local screenshots', 'No supported local PNG or JPEG screenshots were found.')
            return
        ix = dialog.select('Local screenshots', [f'{i+1}. {label}' for i,(label, _) in enumerate(previews)])
        if ix >= 0:
            label, path = previews[ix]
            ImagePreview('ImagePreview.xml', ADDON_PATH, 'Default', '720p', image_path=path, image_label=label).doModal()
    else:
        lines = []
        for kind, label, ref in refs:
            if kind != 'link':
                continue
            tutorial = ref.lower().split('?',1)[0].endswith(('.mp4','.webm')) or ref.lower().startswith(('https://www.youtube.com/watch?', 'https://youtu.be/'))
            if tutorial != (choice == 2):
                continue
            lines.append(clean(label) + '\n' + clean(ref))
        dialog.textviewer('Tutorial references' if choice == 2 else 'Documentation links',
                          ('View only; links are not opened.\n\n' + '\n\n'.join(lines)) if lines else 'No matching references were found.')


class Explorer(xbmcgui.WindowXML):
    """Full-screen addon list window; items are passed in via kwargs."""

    def __init__(self, *args, **kwargs):
        rows = kwargs.get('items')
        if not isinstance(rows, list):
            rows = []
        self._rows = [r for r in rows if isinstance(r, dict)]
        self._query = ''
        self._view = list(self._rows)
        self._pos = 0
        self._page = 0

    def _refresh_list(self):
        self._pos = self._page * PAGE_SIZE
        for j in range(PAGE_SIZE):
            control = self.getControl(ROW_FIRST+j)
            ix = self._pos+j
            if ix < len(self._view):
                row = self._view[ix]
                label = row['name'] or row['id']
                if row.get('enabled') is False:
                    label += '  (disabled)'
                control.setLabel(label)
                control.setEnabled(True)
                control.setVisible(True)
            else:
                control.setVisible(False)
                control.setEnabled(False)
        self._render_details()

    def _selected(self):
        return self._view[self._pos] if 0 <= self._pos < len(self._view) else None

    def _render_details(self):
        name_box = self.getControl(DETAIL_TEXT_ID)
        label_box = self.getControl(DETAIL_LABEL_ID)
        pages = max(1, (len(self._view)+PAGE_SIZE-1)//PAGE_SIZE)
        label_box.setLabel(f'{len(self._view)} of {len(self._rows)} add-ons   |   Page {self._page+1}/{pages}' + (f'   |   Search: {self._query}' if self._query else ''))
        row = self._selected()
        if not row:
            name_box.setText('No matching add-ons. Clear search to restore the list.' if self._query else 'No installed add-ons were returned by Kodi.')
            return
        title = clean(row.get('name')) or clean(row.get('id')) or 'Unknown'
        state = row.get('enabled')
        status = 'Enabled' if state is True else 'Disabled' if state is False else 'Unknown'
        parts = [title, '', 'ID: ' + (clean(row.get('id')) or 'Unknown'), 'Version: ' + (clean(row.get('version')) or 'Unknown'),
                 'Status: ' + status, '', clean(row.get('summary')) or 'No summary available.']
        name_box.setText('\n'.join(parts))

    def onInit(self):
        self._refresh_list()

    def onClick(self, controlId):
        if ROW_FIRST <= controlId < ROW_FIRST+PAGE_SIZE:
            self.onFocus(controlId)
        elif controlId == BTN_SEARCH_ID:
            dialog = xbmcgui.Dialog()
            query = dialog.input('Search add-ons', self._query, type=xbmcgui.INPUT_ALPHANUM)
            self._query = clean(query)
            self._view = filter_rows(self._rows, self._query)
            self._page = 0
            self._refresh_list()
        elif controlId == BTN_CLEAR_ID:
            self._query = ''
            self._view = list(self._rows)
            self._page = 0
            self._refresh_list()
        elif controlId == BTN_DOCS_ID:
            _read_docs(self._selected(), xbmcgui.Dialog())
        elif controlId == 307:
            _resources(self._selected(), xbmcgui.Dialog())
        elif controlId == 306:
            row = self._selected()
            xbmcgui.Dialog().textviewer('Developer info (declared metadata)', _developer_text(row))
        elif controlId in (304, 305):
            pages = max(1, (len(self._view)+PAGE_SIZE-1)//PAGE_SIZE)
            self._page = max(0,min(pages-1,self._page+(1 if controlId==305 else -1)))
            self._refresh_list()
        elif controlId == BTN_CLOSE_ID:
            self.close()

    def onFocus(self, controlId):
        if ROW_FIRST <= controlId < ROW_FIRST+PAGE_SIZE:
            self._pos = self._page*PAGE_SIZE + controlId-ROW_FIRST
            self._render_details()

    def onAction(self, action):
        if action.getId() in (10, 92):
            self.close()


def main():
    rows = _fetch_installed_addons()
    window = Explorer('Explorer.xml', ADDON_PATH, 'Default', '720p', items=rows)
    window.doModal()
    del window


if __name__ == '__main__':
    main()

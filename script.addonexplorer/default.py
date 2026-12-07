# -*- coding: utf-8 -*-
"""Standalone full-screen Kodi Omega XML window addon (default.py).

Loads installed addons via xbmc.executeJSONRPC only, renders them in a
native xbmcgui.WindowXML full-screen window, and can open the local
README/HELP docs through xbmcgui.Dialog().textviewer.

Inventory and local resources stay offline. Public GitHub lookup is explicit.
"""

import json
from pathlib import Path

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from explorer_metadata import parse_metadata
from inventory import CATEGORIES, LOCATIONS, ORDERS, STATES, browse, category, location
from docs_reader import references, sections
from local_media import resolve_image
from public_targets import github_repo
from remote_readme import ReadmeError, readme_at_version
from tutorials import tutorial_target

ROW_FIRST = 510
PAGE_SIZE = 6
DETAIL_TEXT_ID = 200
DETAIL_LABEL_ID = 201
BTN_SEARCH_ID = 300
BTN_CLEAR_ID = 301
BTN_DOCS_ID = 302
BTN_CLOSE_ID = 303
BTN_PREVIOUS_ID = 304
BTN_NEXT_ID = 305
BTN_DEVELOPER_ID = 306
BTN_RESOURCES_ID = 307
BTN_FILTER_ID = 308
FILTER_SUMMARY_ID = 202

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
    def translate(path):
        if not path.startswith('special://'):
            return path
        try:
            return xbmcvfs.translatePath(path)
        except (RuntimeError, ValueError):
            return ''

    system = translate('special://xbmc/addons')
    user = translate('special://home/addons')
    rows = []
    for item in data:
        if not isinstance(item, dict):
            continue
        path = item.get('path')
        path = path if isinstance(path, str) else ''
        rows.append({
            'id': clean(item.get('addonid')),
            'name': clean(item.get('name')),
            'version': clean(item.get('version')),
            'enabled': item.get('enabled'),
            'summary': clean(item.get('summary')),
            'path': path,
            'category': category(item.get('type')),
            'location': location(translate(path), system, user),
        })
    return browse(filter_rows(rows, ''))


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


def _show_document(doc, title, dialog, truncated=False):
    inventory = sections(doc)
    controls = ['Read entire document'] + [name for name, _ in inventory]
    selected = dialog.select(title, controls)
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


def _read_docs(row, dialog):
    doc, truncated = read_local_doc(_installed_path(row), raw=True)
    if not doc or not row:
        dialog.textviewer('Documentation', 'No local README or HELP was found.')
        return
    _show_document(doc, (clean(row.get('name')) or 'Add-on') + ' — Documentation', dialog, truncated)


def _online_readme(row, dialog):
    # Only the selected add-on’s explicitly declared repository is eligible.
    source = _manifest_info(row).get('source')
    repo = github_repo(source)
    if not repo:
        dialog.ok('GitHub README', 'No supported public GitHub repository was declared by this add-on.')
        return
    name = '/'.join(repo)
    if not dialog.yesno('Look up public README?', 'Contact GitHub for ' + name + '? This only runs when you choose it.'):
        return
    try:
        result = readme_at_version(source, row.get('version'))
        if result is None and dialog.yesno('No matching version tag', 'Read the default branch instead? It may not match the installed add-on.'):
            result = readme_at_version(source, row.get('version'), default=True)
        if result is None:
            dialog.ok('GitHub README', 'No public README was returned for the selected reference.')
            return
        text, ref = result
        qualifier = 'tag/ref ' + ref if ref is not None else 'default branch (version unverified)'
        _show_document(text, 'GitHub: ' + name + ' — ' + qualifier, dialog)
    except ReadmeError as err:
        dialog.ok('GitHub README', str(err))


def _youtube_ready():
    query = {'jsonrpc':'2.0','id':1,'method':'Addons.GetAddonDetails',
             'params':{'addonid':'plugin.video.youtube','properties':['enabled']}}
    try:
        result = json.loads(xbmc.executeJSONRPC(json.dumps(query)))
        return result['result']['addon']['enabled'] is True
    except (KeyError, TypeError, ValueError, RuntimeError):
        return False


def _resources(row, dialog):
    if not row:
        return
    choice = dialog.select('Add-on resources', ['Local screenshots', 'Documentation links', 'Play a tutorial', 'GitHub README (online)'])
    if choice < 0:
        return
    if choice == 3:
        _online_readme(row, dialog)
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
    elif choice == 1:
        lines = [clean(label) + '\n' + clean(ref) for kind, label, ref in refs if kind == 'link']
        dialog.textviewer('Documentation links',
                          ('View only; links are not opened.\n\n' + '\n\n'.join(lines)) if lines else 'No documentation links were found.')
    else:
        candidates = [(clean(label), tutorial_target(local, ref)) for kind, label, ref in refs if kind == 'link']
        playable = [(label, value) for label, value in candidates if value is not None]
        if not playable:
            dialog.ok('Play a tutorial', 'No supported packaged MP4/WebM or YouTube links were found.')
            return
        index = dialog.select('Play a tutorial', [label + '  •  ' + ('YouTube' if value[0]=='youtube' else 'Local') for label, value in playable])
        if index < 0:
            return
        label, (kind, path) = playable[index]
        if kind == 'youtube':
            if not _youtube_ready():
                dialog.ok('YouTube is not enabled', 'Install and configure the Kodi YouTube add-on separately to play this tutorial.')
                return
            if not dialog.yesno('Play using YouTube?', 'Open this video in your existing Kodi YouTube add-on?'):
                return
        return path


class Explorer(xbmcgui.WindowXML):
    """Full-screen addon list window; items are passed in via kwargs."""

    def __init__(self, *args, **kwargs):
        rows = kwargs.get('items')
        if not isinstance(rows, list):
            rows = []
        self._rows = [r for r in rows if isinstance(r, dict)]
        self._query = ''
        self._category = 'all'
        self._state = 'all'
        self._location = 'all'
        self._order = 'az'
        self._view = browse(filter_rows(self._rows, self._query))
        self._pos = 0
        self._page = 0

    def _apply_browser_options(self):
        self._view = browse(filter_rows(self._rows, self._query), self._category,
                            self._state, self._location, self._order)
        self._page = 0
        self._refresh_list()

    def _filters(self):
        dialog = xbmcgui.Dialog()
        groups = (
            ('Category', '_category', {'all': 'All categories', **CATEGORIES}),
            ('Status', '_state', {'all': 'Any status', **STATES}),
            ('Location', '_location', {'all': 'Any location', **LOCATIONS}),
            ('Sort', '_order', ORDERS),
        )
        choice = dialog.select('Filters & sort',
                               [label + ': ' + options[getattr(self, attr)]
                                for label, attr, options in groups] + ['Reset filters and sort'])
        if choice < 0:
            return
        if choice == len(groups):
            self._category = self._state = self._location = 'all'
            self._order = 'az'
        else:
            label, attr, options = groups[choice]
            if attr == '_category':
                active = {row['category'] for row in self._rows}
                options = {key: value for key, value in options.items()
                           if key in active or key in ('all', self._category)}
            keys = list(options)
            new = dialog.select(label, list(options.values()),
                                preselect=keys.index(getattr(self, attr)))
            if new < 0:
                return
            setattr(self, attr, keys[new])
        self._apply_browser_options()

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
        links = self._update_navigation()
        try:
            focus = self.getFocusId()
        except RuntimeError:
            focus = None
        if focus not in links:
            replacement = ROW_FIRST if self._view else BTN_FILTER_ID
            if focus == BTN_PREVIOUS_ID and BTN_NEXT_ID in links:
                replacement = BTN_NEXT_ID
            elif focus == BTN_NEXT_ID and BTN_PREVIOUS_ID in links:
                replacement = BTN_PREVIOUS_ID
            self.setFocusId(replacement)
        self._render_details()

    def _update_navigation(self):
        """Route arrow keys only to visible, actionable controls."""
        visible_count = min(PAGE_SIZE, len(self._view) - self._page * PAGE_SIZE)
        rows = list(range(ROW_FIRST, ROW_FIRST + visible_count))
        selected = ROW_FIRST + self._pos % PAGE_SIZE if rows else BTN_FILTER_ID
        search, clear, filters, docs = BTN_SEARCH_ID, BTN_CLEAR_ID, BTN_FILTER_ID, BTN_DOCS_ID
        close, resources, developer = BTN_CLOSE_ID, BTN_RESOURCES_ID, BTN_DEVELOPER_ID
        previous, next_page = BTN_PREVIOUS_ID, BTN_NEXT_ID
        has_previous = self._page > 0
        has_next = (self._page + 1) * PAGE_SIZE < len(self._view)
        first_page_button = previous if has_previous else next_page if has_next else None
        last_page_button = next_page if has_next else previous if has_previous else None

        # Each tuple is (up, down, left, right). Self-links stop at an edge.
        links = {
            close: (close, selected, close, resources if rows else close),
            search: (selected if rows else close, search, search, clear),
            clear: (selected if rows else close, clear, search, filters),
            filters: (selected if rows else close, filters, clear, docs if rows else filters),
        }
        if rows:
            links.update({
                docs: (selected, docs, filters, first_page_button or resources),
                resources: (resources, first_page_button or resources, selected, developer),
                developer: (developer, last_page_button or developer, resources, developer),
            })
            if has_previous:
                links[previous] = (resources, previous, selected, next_page if has_next else previous)
            if has_next:
                links[next_page] = (developer, next_page, previous if has_previous else selected, next_page)
            for i, row_id in enumerate(rows):
                links[row_id] = (rows[i-1] if i else close,
                                 rows[i+1] if i+1 < len(rows) else filters,
                                 row_id, resources)

        for button in (docs, resources, developer, previous, next_page):
            self.getControl(button).setEnabled(button in links)
        for control_id, neighbors in links.items():
            self.getControl(control_id).setNavigation(
                *(self.getControl(neighbor) for neighbor in neighbors))
        return links

    def _selected(self):
        return self._view[self._pos] if 0 <= self._pos < len(self._view) else None

    def _render_details(self):
        name_box = self.getControl(DETAIL_TEXT_ID)
        label_box = self.getControl(DETAIL_LABEL_ID)
        pages = max(1, (len(self._view)+PAGE_SIZE-1)//PAGE_SIZE)
        filters = [labels[key] for key, labels in ((self._category, CATEGORIES),
                   (self._state, STATES), (self._location, LOCATIONS)) if key != 'all']
        summary = (' • '.join(filters) + '  |  ') if filters else ''
        self.getControl(FILTER_SUMMARY_ID).setLabel(summary + 'Sort: ' + ORDERS[self._order])
        label_box.setLabel(f'{len(self._view)} of {len(self._rows)} add-ons   |   Page {self._page+1}/{pages}' + (f'   |   Search: {self._query[:28]}' if self._query else ''))
        row = self._selected()
        if not row:
            name_box.setText('No matching add-ons. Clear search or reset filters to broaden the list.'
                             if self._rows else 'No installed add-ons were returned by Kodi.')
            return
        title = clean(row.get('name')) or clean(row.get('id')) or 'Unknown'
        state = row.get('enabled')
        status = 'Enabled' if state is True else 'Disabled' if state is False else 'Unknown'
        parts = [title, '', 'ID: ' + (clean(row.get('id')) or 'Unknown'), 'Version: ' + (clean(row.get('version')) or 'Unknown'),
                 'Status: ' + status,
                 'Category: ' + CATEGORIES.get(row.get('category'), 'Unknown'),
                 'Location: ' + LOCATIONS.get(row.get('location'), 'Unknown'),
                 '', clean(row.get('summary')) or 'No summary available.']
        name_box.setText('\n'.join(parts))

    def onInit(self):
        self._refresh_list()

    def onClick(self, controlId):
        if ROW_FIRST <= controlId < ROW_FIRST+PAGE_SIZE:
            self.onFocus(controlId)
        elif controlId == BTN_SEARCH_ID:
            keyboard = xbmc.Keyboard(self._query, 'Search add-ons')
            keyboard.doModal()
            if keyboard.isConfirmed():
                self._query = clean(keyboard.getText())
                self._apply_browser_options()
        elif controlId == BTN_CLEAR_ID:
            self._query = ''
            self._apply_browser_options()
        elif controlId == BTN_FILTER_ID:
            self._filters()
        elif controlId == BTN_DOCS_ID:
            if self._selected():
                _read_docs(self._selected(), xbmcgui.Dialog())
        elif controlId == BTN_RESOURCES_ID:
            playback = _resources(self._selected(), xbmcgui.Dialog())
            if playback:
                self.close()
                xbmc.Player().play(playback)
        elif controlId == BTN_DEVELOPER_ID:
            row = self._selected()
            if row:
                xbmcgui.Dialog().textviewer('Developer info (declared metadata)', _developer_text(row))
        elif controlId in (BTN_PREVIOUS_ID, BTN_NEXT_ID):
            page = self._page + (1 if controlId == BTN_NEXT_ID else -1)
            if 0 <= page and page * PAGE_SIZE < len(self._view):
                self._page = page
                self._refresh_list()
        elif controlId == BTN_CLOSE_ID:
            self.close()

    def onFocus(self, controlId):
        if ROW_FIRST <= controlId < ROW_FIRST+PAGE_SIZE:
            position = self._page * PAGE_SIZE + controlId - ROW_FIRST
            if position < len(self._view) and position != self._pos:
                self._pos = position
                self._update_navigation()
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

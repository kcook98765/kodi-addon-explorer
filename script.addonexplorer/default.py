# -*- coding: utf-8 -*-
"""Standalone full-screen Kodi Omega XML window addon (default.py).

Loads installed addons via xbmc.executeJSONRPC only, renders them in a
native xbmcgui.WindowXML full-screen window, and can open the local
README/HELP docs through xbmcgui.Dialog().textviewer.

Inventory and local resources stay offline. Public GitHub lookup is explicit.
"""

import json
import re
from pathlib import Path

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from addon_origin import SOURCES, installed_origins, source
from explorer_metadata import parse_metadata
from inventory import CATEGORIES, LOCATIONS, ORDERS, STATES, browse, category, location
from docs_reader import references, sections
from local_media import resolve_image
from public_targets import github_repo
from remote_readme import ReadmeError, readme_at_version
from tutorials import tutorial_target

LIST_ID = 510
PANE_TEXT_ID = 213
PANE_SCROLL_ID = 214
PANE_DOCS_ID = 215
PANE_RESOURCES_ID = 216
PANE_ENABLE_ID = 220
PANE_UPDATES_ID = 221
UPDATE_STATUS_ID = 222
ADDON_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
DETAIL_TEXT_ID = 200
DETAIL_LABEL_ID = 201
BTN_SEARCH_ID = 300
BTN_CLEAR_ID = 301
BTN_SOURCE_ID = 302
BTN_FILTER_ID = 308
BTN_STATUS_ID = 309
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


def _developer_text(row, info):
    info = {**info, 'provider': info.get('provider') or clean(row.get('author'))}
    rows = []
    for key, label in (("provider", "Developer"), ("license", "License"), ("website", "Website"), ("forum", "Forum"), ("source", "Source"), ("email", "Email")):
        if info.get(key):
            rows.append(label + ": " + info[key])
    if info.get("dependencies"):
        rows.extend(["", "Declared dependencies:"] + info["dependencies"])
    return '\n'.join(rows).strip() or "No declared developer information was found."


def _dependencies(raw):
    """Normalize Kodi's declared direct imports. None means not reported."""
    if not isinstance(raw, list):
        return None
    entries = {}
    for item in raw:
        if not isinstance(item, dict):
            continue
        ident = clean(item.get('addonid'))
        if ident:
            optional = item.get('optional') is True
            entry = (ident, clean(item.get('version')), optional)
            if ident not in entries or (entries[ident][2] and not optional):
                entries[ident] = entry
    return sorted(entries.values(), key=lambda entry: (entry[2], entry[0].casefold(), entry[0]))


def _dependency_index(rows):
    """Index reverse relationships across the unfiltered inventory."""
    names = {row['id']: row.get('name') or row['id'] for row in rows}
    reverse = {}
    complete = True
    for row in rows:
        imports = row.get('dependencies')
        if imports is None:
            complete = False
            continue
        for ident, _, optional in imports:
            reverse.setdefault(ident, []).append((row['id'], optional))
    for entries in reverse.values():
        entries.sort(key=lambda entry: (entry[1], names[entry[0]].casefold(), entry[0]))
    return names, reverse, complete


def _dependency_text(row, names, used_by, complete, *, preview=False):
    imports = row.get('dependencies')

    def label(ident, optional, version=''):
        name = names.get(ident, ident)
        if preview:
            return (name if len(name) <= 40 else name[:39] + '…') + (' (optional)' if optional else '')
        entry = name if name == ident else f'{name} [{ident}]'
        return entry + (f' · Declared version {version}' if version else '') + (' (optional)' if optional else '')

    declared = [label(ident, optional, version) for ident, version, optional in imports or ()]
    dependents = [label(ident, optional) for ident, optional in used_by]
    if preview:
        def lines(entries, empty):
            if len(entries) <= 2:
                return '\n'.join(entries) if entries else empty
            return entries[0] + f'\n+{len(entries)-1} more in Details'
        return (lines(declared, 'Not reported by Kodi' if imports is None else 'None declared'),
                lines(dependents, 'None found' if complete else 'Not fully known'))
    return ('\n'.join(declared) if declared else ('Not reported by Kodi' if imports is None else 'None declared'),
            ('\n'.join(dependents) or 'None found') + ('' if complete else '\nKodi did not report dependencies for every installed add-on.'))


def _fetch_installed_addons():
    """Return installed addons via Addons.GetAddons JSON-RPC; no network."""
    params = {
        'installed': True,
        'enabled': 'all',
        'properties': ['name', 'version', 'enabled', 'summary', 'description', 'path', 'author', 'broken', 'deprecated', 'disclaimer', 'dependencies'],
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
    try:
        origins = installed_origins(translate('special://database/'), xbmc.getInfoLabel('System.BuildVersion'))
    except (AttributeError, RuntimeError):
        origins = {}
    rows = []
    for item in data:
        if not isinstance(item, dict):
            continue
        path = item.get('path')
        path = path if isinstance(path, str) else ''
        addon_id = clean(item.get('addonid'))
        place = location(translate(path), system, user)
        origin = origins.get(addon_id)
        installed_from = source(origin, place)
        rows.append({
            'id': addon_id,
            'name': clean(item.get('name')),
            'version': clean(item.get('version')),
            'enabled': item.get('enabled'),
            'dependencies': _dependencies(item.get('dependencies')),
            'summary': clean(item.get('summary')),
            'description': clean(item.get('description')),
            'author': clean(item.get('author')),
            'broken': ('Kodi marked this add-on broken.' if item.get('broken') is True
                       else clean(item['broken']) if isinstance(item.get('broken'), str) else ''),
            'deprecated': item.get('deprecated') is True,
            'disclaimer': clean(item.get('disclaimer')),
            'path': path,
            'source': installed_from,
            'origin': clean(origin) if installed_from in ('official', 'third_party') else '',
            'category': category(item.get('type')),
            'location': place,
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


def _local_screenshots(local, info, *, limit=12, refs=None):
    """Resolve packaged screenshots before images referenced by the local README."""
    if not local:
        return []
    seen = set()
    found = []

    def collect(candidates):
        for label, ref in candidates:
            resolved = resolve_image(local, ref)
            if resolved and resolved not in seen:
                found.append((clean(label) or 'Screenshot', resolved))
                seen.add(resolved)
                if len(found) >= limit:
                    break

    collect(('Screenshot', path) for path in info.get('screenshots', ())[:12])
    if len(found) < limit:
        if refs is None:
            doc, _ = read_local_doc(local, raw=True)
            refs = references(doc or '')
        collect((label, path) for kind, label, path in refs[:32] if kind == 'image')
    return found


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
        previews = _local_screenshots(local, _manifest_info(row), refs=refs)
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


def _available_updates():
    """Use Kodi's cached available-update listing without refreshing repositories."""
    try:
        folders, files = xbmcvfs.listdir('addons://outdated/')
    except (AttributeError, RuntimeError, OSError, TypeError, ValueError):
        return None
    if not isinstance(folders, list) or not isinstance(files, list):
        return None
    action_items = {'update_all', 'update_allowed'}
    return {name.rstrip('/').rsplit('/', 1)[-1] for name in folders + files
            if isinstance(name, str) and ADDON_ID_PATTERN.fullmatch(name.rstrip('/').rsplit('/', 1)[-1])
            and name.rstrip('/').rsplit('/', 1)[-1] not in action_items}


def _description(row):
    return clean(row.get('description')) or clean(row.get('summary')) or 'No description available.'


def _icon(row, info):
    local = _installed_path(row)
    return (resolve_image(local, info.get('icon')) or resolve_image(local, 'icon.png')
            or str(Path(ADDON_PATH) / 'resources/skins/Default/media/no-icon.png'))


def _details_text(row, info, dependency_text=None):
    parts = [_description(row)]
    if row.get('broken'):
        parts.append('Known issue: ' + row['broken'])
    if row.get('deprecated'):
        parts.append('Kodi marks this add-on deprecated.')
    if row.get('disclaimer'):
        parts.append('Disclaimer: ' + row['disclaimer'])
    if dependency_text is not None:
        declared, dependents = dependency_text
        parts.extend(['Dependencies\n' + declared, 'Used by installed add-ons\n' + dependents])
        if row.get('dependencies') is not None:
            info = {**info, 'dependencies': []}  # Already shown above.
    parts.append(_developer_text(row, info))
    return '\n\n'.join(parts)


def _pane_text(row, info, dependency_text):
    facts = [
        'ID: ' + row['id'],
        'Version: ' + (clean(row.get('version')) or 'Unknown'),
        'Category: ' + CATEGORIES.get(row.get('category'), 'Unknown category'),
        'Location: ' + LOCATIONS.get(row.get('location'), LOCATIONS['unknown']),
    ]
    if row.get('origin'):
        facts.append('Repository: ' + row['origin'])
    return '\n'.join(facts) + '\n\n' + _details_text(row, info, dependency_text)


class Explorer(xbmcgui.WindowXML):
    """Full-screen addon list window; items are passed in via kwargs."""

    def __init__(self, *args, **kwargs):
        rows = kwargs.get('items')
        if not isinstance(rows, list):
            rows = []
        self._rows = [r for r in rows if isinstance(r, dict)]
        self._names, self._reverse, self._deps_complete = _dependency_index(self._rows)
        self._query = ''
        self._category = 'all'
        self._state = 'all'
        self._location = 'all'
        self._source = 'all'
        self._repository = ''
        self._manifest_cache = {}
        self._screenshot_cache = {}
        self._order = 'az'
        self._view = browse(filter_rows(self._rows, self._query))
        self._pos = -1
        self._update_ids = None
        self._restore_id = ''

    def _apply_browser_options(self, selected_id=''):
        self._view = browse(filter_rows(self._rows, self._query), self._category,
                            self._state, self._location, self._order, self._source)
        if self._repository:
            self._view = [row for row in self._view if row.get('origin') == self._repository]
        self._refresh_list(selected_id=selected_id)

    def _info(self, row):
        key = row['id']
        if key not in self._manifest_cache:
            self._manifest_cache[key] = _manifest_info(row)
        return self._manifest_cache[key]

    def _preview_screenshot(self, row, info):
        key = row['id']
        if key not in self._screenshot_cache:
            hits = _local_screenshots(_installed_path(row), info, limit=1)
            self._screenshot_cache[key] = hits[0][1] if hits else ''
        return self._screenshot_cache[key]

    def _choose_source(self):
        choices = {(key, ''): label for key, label in {'all': 'All sources', **SOURCES}.items()}
        repositories = {row['origin'] for row in self._rows
                        if row.get('source') == 'third_party' and row.get('origin')}
        for ident in sorted(repositories, key=lambda ident: (self._names.get(ident, ident).casefold(), ident)):
            name = self._names.get(ident, ident)
            choices[('third_party', ident)] = f'{name} ({ident})' if name != ident else ident
        keys = list(choices)
        selected = xbmcgui.Dialog().select('Add-on source or repository', list(choices.values()),
                                           preselect=keys.index((self._source, self._repository)))
        if 0 <= selected < len(keys):
            self._source, self._repository = keys[selected]
            self._apply_browser_options()

    def _choose_status(self):
        options = {'all': 'Any status', **STATES}
        keys = list(options)
        result = xbmcgui.Dialog().select('Add-on status', list(options.values()),
                                        preselect=keys.index(self._state))
        if 0 <= result < len(keys):
            self._state = keys[result]
            self._apply_browser_options()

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
            self._category = self._state = self._location = self._source = 'all'
            self._repository = ''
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

    def _refresh_list(self, *, selected_id=''):
        listing = self.getControl(LIST_ID)
        listing.reset()
        listing.setVisible(bool(self._view))
        self._pos = -1
        if self._view:
            items = []
            for row in self._view:
                name = row.get('name') or row['id']
                if row.get('enabled') is False:
                    name += '  (disabled)'
                items.append(xbmcgui.ListItem(label=name, offscreen=True))
            listing.addItems(items)
            position = next((i for i, row in enumerate(self._view) if row['id'] == selected_id), 0)
            listing.selectItem(position)
            self.setFocusId(LIST_ID)
        else:
            self.setFocusId(BTN_SOURCE_ID)
        self._sync_selection(force=True)

    def _sync_selection(self, force=False):
        # Kodi handles the cursor and scroll offset; only refresh the preview
        # when the native selection changes, including rapid remote repeats.
        position = self.getControl(LIST_ID).getSelectedPosition() if self._view else -1
        if force or position != self._pos:
            self._pos = position
            self._render_preview()

    def _selected(self):
        return self._view[self._pos] if 0 <= self._pos < len(self._view) else None

    def _render_preview(self):
        filters = [labels[key] for key, labels in ((self._source, SOURCES), (self._category, CATEGORIES),
                   (self._state, STATES), (self._location, LOCATIONS)) if key != 'all']
        if self._repository:
            filters[0] = self._names.get(self._repository, self._repository)
        summary = '  •  '.join(filters + ([f'Search: {self._query[:28]}'] if self._query else []))
        self.getControl(FILTER_SUMMARY_ID).setLabel(summary or 'All sources  •  ' + ORDERS[self._order])
        count = f'{len(self._view)} of {len(self._rows)} add-ons'
        if 0 <= self._pos < len(self._view):
            count += f'   •   {self._pos+1} / {len(self._view)}'
        self.getControl(DETAIL_LABEL_ID).setLabel(count)
        row = self._selected()
        info = self._info(row) if row else {}
        self.getControl(203).setImage(_icon(row, info) if row else '')
        screenshot = self._preview_screenshot(row, info) if row else ''
        self.getControl(210).setImage(screenshot)

        self.getControl(204).setLabel((row.get("name") or row["id"]) if row else 'No matches')
        state = row.get('enabled') if row else None
        status = 'Enabled' if state is True else 'Disabled' if state is False else 'Status unknown'
        source_label = SOURCES.get(row.get('source'), SOURCES['unknown']) if row else ''
        self.getControl(205).setLabel(f'{status}  •  {source_label}' if row else '')
        update = ''
        if row:
            update = ('Update status unavailable' if self._update_ids is None else
                      'Update available in Kodi' if row['id'] in self._update_ids else 'No update listed by Kodi')
        self.getControl(UPDATE_STATUS_ID).setLabel(update)
        self.getControl(PANE_ENABLE_ID).setLabel('Enable in Kodi' if state is False else 'Kodi add-ons')
        declared, used_by = self._relationships(row, preview=True) if row else ('', '')
        for heading, body, content in ((206, 207, declared), (208, 209, used_by)):
            self.getControl(body).setText(content)
        description = (_description(row) if row else
                       ('Clear search or change filters to see more add-ons.'
                        if self._rows else 'Kodi did not return any installed add-ons.'))
        full, compact = self.getControl(DETAIL_TEXT_ID), self.getControl(212)
        if screenshot:
            compact.setText(clean(row.get('summary')) or description)
        else:
            full.setText(description)

        for control in (206, 207, 208, 209):
            self.getControl(control).setVisible(row is not None)
        for control in (210, 211, 212):
            self.getControl(control).setVisible(bool(screenshot))
        full.setVisible(not screenshot)
        self.getControl(PANE_TEXT_ID).setText(
            _pane_text(row, info, self._relationships(row)) if row else '')

    def _enter_pane(self):
        self._sync_selection()
        if self._selected() is not None:
            self.setFocusId(PANE_SCROLL_ID)

    def _relationships(self, row, *, preview=False):
        return _dependency_text(row, self._names, self._reverse.get(row['id'], ()),
                                self._deps_complete, preview=preview)

    def _reload_inventory(self, selected_id):
        rows = _fetch_installed_addons()
        if rows:
            self._rows = rows
            self._names, self._reverse, self._deps_complete = _dependency_index(rows)
            self._manifest_cache.clear()
            self._screenshot_cache.clear()
            if self._repository and not any(row.get('origin') == self._repository for row in rows):
                self._repository = ''
        self._update_ids = _available_updates()
        self._apply_browser_options(selected_id=selected_id)

    def _manage(self, row, *, updates=False):
        if not row:
            return
        ident = row['id']
        if not updates and row.get('enabled') is False:
            if not ADDON_ID_PATTERN.fullmatch(ident):
                return
            # Kodi owns the confirmation and permission checks. Explorer never
            # calls the installer and does not silently enable anything.
            xbmc.executebuiltin(f'EnableAddon({ident})', True)
            self._reload_inventory(ident)
        else:
            self._restore_id = ident
            location = 'addons://outdated/' if updates else 'addons://user/'
            xbmc.executebuiltin(f'ActivateWindow(AddonBrowser,{location},return)')

    def onInit(self):
        if self._restore_id:
            ident, self._restore_id = self._restore_id, ''
            self._reload_inventory(ident)
        else:
            self._update_ids = _available_updates()
            self._refresh_list()

    def onClick(self, controlId):
        if controlId == LIST_ID:
            self._enter_pane()
        elif controlId in (PANE_DOCS_ID, PANE_RESOURCES_ID):
            row = self._selected()
            if row is None:
                return
            if controlId == PANE_DOCS_ID:
                _read_docs(row, xbmcgui.Dialog())
            else:
                playback = _resources(row, xbmcgui.Dialog())
                if playback:
                    self.close()
                    xbmc.Player().play(playback)
        elif controlId in (PANE_ENABLE_ID, PANE_UPDATES_ID):
            self._manage(self._selected(), updates=controlId == PANE_UPDATES_ID)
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
        elif controlId == BTN_SOURCE_ID:
            self._choose_source()
        elif controlId == BTN_STATUS_ID:
            self._choose_status()

    def onFocus(self, controlId):
        if controlId == LIST_ID:
            self._sync_selection()

    def onAction(self, action):
        if action.getId() in (10, 92):
            try:
                focus = self.getFocusId()
            except RuntimeError:
                focus = None
            if focus in (PANE_SCROLL_ID, PANE_DOCS_ID, PANE_RESOURCES_ID, PANE_ENABLE_ID, PANE_UPDATES_ID):
                self.setFocusId(LIST_ID)
            else:
                self.close()
        else:
            self._sync_selection()


def main():
    rows = _fetch_installed_addons()
    window = Explorer('Explorer.xml', ADDON_PATH, 'Default', '720p', items=rows)
    window.doModal()
    del window


if __name__ == '__main__':
    main()

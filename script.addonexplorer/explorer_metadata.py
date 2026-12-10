"""Pure-Python addon.xml metadata extractor."""
from xml.etree import ElementTree

_MAX_BYTES = 65536
_MAX_LEN = 240
_MAX_DEPS = 20
_METADATA_NS = "xbmc.addon.metadata"


def _clean(text):
    if text is None:
        return None
    s = text.strip()
    if not s:
        return None
    s = " ".join(s.split())
    s = s.replace("[", "(").replace("]", ")")
    return s[:_MAX_LEN]


def parse_metadata(body, expected_id):
    """Read only explicitly declared support metadata and dependencies."""
    if not isinstance(body, bytes) or not 0 < len(body) <= _MAX_BYTES:
        return {}
    try:
        text = body.decode("utf-8-sig")
        low = text.lower()
        if "\x00" in text or "<!doctype" in low or "<!entity" in low:
            return {}
        root = ElementTree.fromstring(text)
    except (UnicodeError, ElementTree.ParseError, ValueError):
        return {}
    if root.tag != "addon" or root.get("id") != expected_id:
        return {}
    result = {"provider": _clean(root.get("provider-name")), "dependencies": []}
    meta = next((x for x in root.findall("extension") if x.get("point") == _METADATA_NS), None)
    if meta is not None:
        for field in ("license", "website", "forum", "source", "email"):
            result[field] = _clean(meta.findtext(field))
        result["icon"] = _clean(meta.findtext("assets/icon"))
        result["screenshots"] = [v for n in meta.findall("assets/screenshot")[:12] if (v := _clean(n.text))]
    for entry in root.findall("requires/import")[:_MAX_DEPS]:
        ident, version = _clean(entry.get("addon")), _clean(entry.get("version"))
        if ident:
            result["dependencies"].append(f"{ident} ({version})" if version else ident)
    return result

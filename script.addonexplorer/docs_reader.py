"""Bounded, inert Markdown presentation for Kodi text viewers."""
import re

MAX_CHARS = 65536
ATX_RE = re.compile(r"^\s{0,3}#{1,4}\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
LINK_RE = re.compile(r"(!?)\[([^\[\]\n]{0,240})\]\(([^()\s]{1,1024})\)")
CTRL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")

def _text(s):
    return CTRL_RE.sub("", s).replace("[", "(").replace("]", ")")

def _inline(s):
    s = LINK_RE.sub(lambda m: m[2] or ("Image" if m[1] else "Link"), s)
    s = re.sub(r"`([^`\n]{1,300})`|\*\*([^*\n]{1,300})\*\*", lambda m: m[1] or m[2], s)
    return _text(s)

def _lines(text):
    fence = None
    for line in text[:MAX_CHARS].split("\n"):
        line = line[:4096]
        m = FENCE_RE.match(line)
        if m:
            run = m[1]
            if fence is None:
                fence = run
                yield True, ""
                continue
            if run.startswith(fence) and not line[m.end():].strip():
                fence = None
                yield True, ""
                continue
        yield fence is not None, line

def sections(text):
    result = []
    name = "Introduction"
    lines = []
    for is_code, line in _lines(text or ""):
        match = None if is_code else ATX_RE.match(line)
        if match and len(result) < 31:
            if lines or name != "Introduction":
                result.append((name, "\n".join(lines).strip()))
            name = _inline(match[1])[:120] or "Section"
            lines = []
        else:
            lines.append(_text(line) if is_code else _inline(line))
    if name == "Introduction" and not result:
        name = "Documentation"
    if lines or name:
        result.append((name, "\n".join(lines).strip()))
    return result[:32]

def references(text):
    out = []
    seen = set()
    for is_code, line in _lines(text or ""):
        if is_code:
            continue
        for m in LINK_RE.finditer(line):
            target = m[3]
            if CTRL_RE.search(target):
                continue
            key = ("image" if m[1] else "link", target)
            if key not in seen:
                seen.add(key)
                out.append((key[0], _inline(m[2]) or "Untitled", target))
                if len(out) == 40:
                    return out
    return out

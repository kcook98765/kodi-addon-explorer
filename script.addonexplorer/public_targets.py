"""Recognize only declared GitHub repositories and canonical YouTube video IDs."""
import re

_REPO = re.compile(r"https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)/([A-Za-z0-9_.-]{1,100})/?\Z", re.IGNORECASE | re.ASCII)
_WATCH = re.compile(r"https://(?:www\.|m\.)?youtube\.com/watch\?([^#]{1,200})\Z", re.IGNORECASE | re.ASCII)
_SHORT = re.compile(r"https://youtu\.be/([A-Za-z0-9_-]{11})(?:\?([^#]{1,200}))?\Z", re.IGNORECASE | re.ASCII)
_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z", re.ASCII)
_OPT = re.compile(r"[A-Za-z0-9_-]{1,64}\Z", re.ASCII)


def github_repo(url):
    if not isinstance(url, str) or len(url) > 220:
        return None
    match = _REPO.fullmatch(url)
    if not match:
        return None
    owner, repo = match.groups()
    if repo.endswith(".git"):
        repo = repo[:-4]
    return (owner, repo) if repo and not repo.startswith(".") and not repo.endswith(".") else None


def _params(query, allow_v):
    values = {}
    for piece in query.split("&") if query else ():
        key, sep, value = piece.partition("=")
        if not sep or key in values or key not in {"si", "t", "feature", *({"v"} if allow_v else set())}:
            return None
        if not _OPT.fullmatch(value):
            return None
        values[key] = value
    return values


def youtube_id(url):
    if not isinstance(url, str) or len(url) > 240:
        return None
    short = _SHORT.fullmatch(url)
    if short:
        return short[1] if _params(short[2],False) is not None else None
    watch = _WATCH.fullmatch(url)
    if not watch:
        return None
    query = _params(watch[1],True)
    vid = query.get("v") if query is not None else None
    return vid if vid and _ID.fullmatch(vid) else None

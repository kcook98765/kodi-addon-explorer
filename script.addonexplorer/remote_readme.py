"""Opt-in public GitHub README lookup. No credentials, proxy, or redirects."""
import base64
import binascii
import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

from public_targets import github_repo

MAX_BODY = 65536
MAX_RESPONSE = 100000
_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+\-]{0,62}\Z")


class ReadmeError(RuntimeError):
    pass


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def version_refs(version):
    if not isinstance(version, str) or not _VERSION.fullmatch(version):
        return ()
    alt = version[1:] if version.startswith("v") else "v" + version
    return tuple(r for r in (version, alt) if r and _VERSION.fullmatch(r))


def _fetch(repo, ref, opener=None):
    owner, name = repo
    url = f"https://api.github.com/repos/{owner}/{name}/readme"
    if ref is not None:
        url += "?" + urlencode({"ref": ref})
    opener = opener or build_opener(ProxyHandler({}), _NoRedirect())
    request = Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "Kodi-Addon-Explorer"})
    deadline = time.monotonic() + 5
    try:
        with opener.open(request, timeout=3) as response:
            if response.geturl() != url:
                raise ReadmeError("GitHub redirected the request; it was not followed.")
            payload = bytearray()
            while len(payload) <= MAX_RESPONSE:
                if time.monotonic() >= deadline:
                    raise ReadmeError("GitHub README timed out.")
                chunk = response.read(min(8192, MAX_RESPONSE + 1 - len(payload)))
                if not chunk:
                    break
                payload.extend(chunk)
            if len(payload) > MAX_RESPONSE:
                raise ReadmeError("GitHub README is too large.")
        obj = json.loads(payload)
        if not isinstance(obj, dict) or obj.get("type") != "file" or obj.get("encoding") != "base64":
            raise ReadmeError("GitHub did not provide a readable README file.")
        size = obj.get("size")
        if type(size) is not int or size < 0 or size > MAX_BODY:
            raise ReadmeError("GitHub README exceeds the 64 KiB safety limit.")
        raw = base64.b64decode("".join(obj["content"].split()), validate=True)
        if len(raw) != size or len(raw) > MAX_BODY or b"\x00" in raw:
            raise ReadmeError("GitHub README did not contain the declared text bytes.")
        return raw.decode("utf-8-sig", errors="replace")
    except HTTPError as error:
        if error.code in (403, 429):
            raise ReadmeError("GitHub lookup was denied or rate limited.") from None
        if error.code == 404:
            return None
        raise ReadmeError(f"GitHub returned HTTP {error.code}.") from None
    except (URLError, TimeoutError, OSError):
        raise ReadmeError("Could not reach GitHub. Local documents are still available.") from None
    except (ValueError, TypeError, KeyError, AttributeError, binascii.Error):
        raise ReadmeError("GitHub returned invalid README data.") from None


def readme_at_version(source, version, *, default=False, opener=None):
    repo = github_repo(source)
    if not repo:
        raise ReadmeError("No supported public GitHub repository was declared by this add-on.")
    for ref in ((None,) if default else version_refs(version)):
        text = _fetch(repo, ref, opener)
        if text is not None:
            return text, ref
    return None

"""Choose only confined, inert local PNG/JPEG resources."""
from pathlib import Path

def resolve_image(base_dir, name):
    if not base_dir or not isinstance(name, str) or not name or len(name) > 240:
        return None
    if ":" in name or chr(92) in name or any(ord(c) < 32 for c in name):
        return None
    raw = Path(name)
    if raw.is_absolute() or ".." in raw.parts or raw.suffix.lower() not in (".png", ".jpg", ".jpeg"):
        return None
    try:
        base = Path(base_dir).resolve(strict=True)
        fp = (base / raw).resolve(strict=True)
        fp.relative_to(base)
        if not fp.is_file() or not 4 < fp.stat().st_size <= 2 * 1024 * 1024:
            return None
        with fp.open('rb') as stream:
            head = stream.read(8)
        if raw.suffix.lower() == ".png":
            return str(fp) if head == b"\x89PNG\r\n\x1a\n" else None
        return str(fp) if head.startswith(b"\xff\xd8\xff") else None
    except (OSError, ValueError, RuntimeError):
        return None

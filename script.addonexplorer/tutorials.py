"""Only local confined videos or canonical YouTube IDs; no arbitrary plugin URLs."""
from pathlib import Path
from public_targets import youtube_id


def tutorial_target(base_dir, raw):
    vid = youtube_id(raw)
    if vid:
        return ("youtube", f"plugin://plugin.video.youtube/play/?video_id={vid}")
    if not base_dir or not isinstance(raw, str) or not raw or len(raw) > 240:
        return None
    if ":" in raw or chr(92) in raw or any(ord(c) < 32 for c in raw):
        return None
    rel = Path(raw)
    if rel.is_absolute() or ".." in rel.parts or rel.suffix.lower() not in (".mp4", ".webm"):
        return None
    try:
        base = Path(base_dir).resolve(strict=True)
        path = (base / rel).resolve(strict=True)
        path.relative_to(base)
        if not path.is_file() or not 12 < path.stat().st_size <= 64 * 1024 * 1024:
            return None
        with path.open("rb") as f:
            header = f.read(12)
        if rel.suffix.lower() == ".mp4" and header[4:8] != b"ftyp":
            return None
        if rel.suffix.lower() == ".webm" and not header.startswith(b"\x1a\x45\xdf\xa3"):
            return None
        return ("local", str(path))
    except (OSError, ValueError, RuntimeError):
        return None

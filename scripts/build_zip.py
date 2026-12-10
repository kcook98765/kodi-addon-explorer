"""Build or check the installable Kodi ZIP tracked in downloads/."""
import argparse
import hashlib
import io
import re
import sys
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
ADDON_ID = "script.addonexplorer"
FILES = (
    "LICENSE", "README.md", "addon.xml", "addon_origin.py", "default.py", "docs_reader.py",
    "explorer_metadata.py", "inventory.py", "local_media.py", "public_targets.py",
    "remote_readme.py", "resources/art/icon.png", "resources/art/screenshot-01.png",
    "resources/art/screenshot-02.png", "resources/skins/Default/720p/Explorer.xml",
    "resources/skins/Default/720p/ImagePreview.xml", "resources/skins/Default/720p/AddonDetails.xml",
    "resources/skins/Default/media/explorer-solid.png", "resources/skins/Default/media/no-icon.png",
    "resources/skins/Default/media/white.png", "tutorials.py",
)


def build(root=ROOT):
    addon = root / ADDON_ID
    payload = {}
    for name in sorted(FILES):
        path = addon / name
        if path.resolve(strict=True) != path.absolute() or not path.is_file():
            raise ValueError(f"Expected a regular, in-tree input: {name}")
        payload[name] = path.read_bytes()
    if payload["LICENSE"] != (root / "LICENSE").read_bytes():
        raise ValueError("Package license and root license do not match")
    manifest = ElementTree.fromstring(payload["addon.xml"])
    version = manifest.get("version", "")
    if manifest.get("id") != ADDON_ID or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Unexpected add-on ID or version")
    if manifest.findtext("extension[@point='xbmc.addon.metadata']/license") != "MIT":
        raise ValueError("Missing MIT declaration")
    assets = manifest.findall("extension[@point='xbmc.addon.metadata']/assets/*")
    if (len([a for a in assets if a.tag == "icon"]) != 1
            or len([a for a in assets if a.tag == "screenshot"]) != 2
            or any(a.text not in payload for a in assets)):
        raise ValueError("Icon and both screenshots must be present in the runtime package")
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name, contents in payload.items():
            info = ZipInfo(f"{ADDON_ID}/{name}", (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, contents, compress_type=ZIP_DEFLATED, compresslevel=9)
    return f"{ADDON_ID}-{version}.zip", buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify committed package and digest")
    args = parser.parse_args()
    name, data = build()
    destination = ROOT / "downloads"
    seal = f"{hashlib.sha256(data).hexdigest()}  {name}\n".encode("ascii")
    for path, content in ((destination / name, data), (destination / (name + ".sha256"), seal)):
        if args.check:
            if not path.is_file() or path.read_bytes() != content:
                sys.exit(f"Missing or stale release file: {path.name}")
        else:
            destination.mkdir(exist_ok=True)
            path.write_bytes(content)
        print(f"{'Verified' if args.check else 'Wrote'} {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

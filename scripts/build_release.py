#!/usr/bin/env python3
"""Validate and package the extension for Chrome Web Store submission.

Uses Python 3 stdlib only. Collects only runtime files referenced by
manifest.json (and local assets referenced by the popup HTML), validates
Chrome Web Store manifest/icon/CSP constraints, and writes a clean zip
archive to dist/.
"""

import json
import os
import re
import struct
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "manifest.json"
DIST_DIR = REPO_ROOT / "dist"
PACKAGE_SLUG = "i-hate-youtube-shorts"

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
VERSION_RE = re.compile(r"^\d+(?:\.\d+){0,3}$")
SCRIPT_TAG_RE = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.IGNORECASE | re.DOTALL)
SRC_ATTR_RE = re.compile(r"""\bsrc\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
LINK_HREF_RE = re.compile(r"""<link\b[^>]*\bhref\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
FORBIDDEN_JS_PATTERNS = [
    (re.compile(r"\beval\s*\("), "eval() is forbidden by Manifest V3 CSP"),
    (re.compile(r"\bnew\s+Function\s*\("), "new Function() is forbidden by Manifest V3 CSP"),
    (re.compile(r"\bconsole\.log\s*\("), "Remove debug console.log() before release"),
]


def read_png_info(path: Path) -> tuple[int, int, int, int]:
    """Return (width, height, bit_depth, color_type) for a PNG file."""
    data = path.read_bytes()
    if len(data) < 29 or data[:8] != PNG_SIGNATURE or data[12:16] != b"IHDR":
        raise ValueError(f"{path.relative_to(REPO_ROOT)} is not a valid PNG file")
    width, height, bit_depth, color_type = struct.unpack(">IIBB", data[16:26])
    return width, height, bit_depth, color_type


def validate_rel_file(rel_path: str, errors: list[str]) -> Path | None:
    if not rel_path or rel_path.startswith("/") or ".." in Path(rel_path).parts:
        errors.append(f"Invalid relative path in manifest: {rel_path!r}")
        return None
    full_path = REPO_ROOT / rel_path
    if not full_path.is_file():
        errors.append(f"Referenced file does not exist: {rel_path}")
        return None
    return full_path


def validate_icon_map(icon_map: dict, label: str, files: set[str], errors: list[str]) -> None:
    if not isinstance(icon_map, dict) or not icon_map:
        errors.append(f"{label} must be a non-empty object")
        return
    for size_str, rel_path in icon_map.items():
        if not str(size_str).isdigit():
            errors.append(f"{label} has non-numeric icon size key: {size_str!r}")
            continue
        expected_size = int(size_str)
        full_path = validate_rel_file(rel_path, errors)
        if not full_path:
            continue
        files.add(rel_path)
        try:
            width, height, _, _ = read_png_info(full_path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if width != expected_size or height != expected_size:
            errors.append(
                f"{label}[{size_str}] ({rel_path}) is {width}x{height}, "
                f"expected {expected_size}x{expected_size}"
            )


def validate_popup_html(rel_path: str, files: set[str], errors: list[str]) -> None:
    full_path = validate_rel_file(rel_path, errors)
    if not full_path:
        return
    files.add(rel_path)
    html = full_path.read_text(encoding="utf-8")

    for attrs, body in SCRIPT_TAG_RE.findall(html):
        src_match = SRC_ATTR_RE.search(attrs)
        if not src_match:
            errors.append(f"{rel_path}: inline <script> tag is disallowed in Manifest V3")
            continue
        src = src_match.group(1)
        if body.strip():
            errors.append(f"{rel_path}: <script src={src!r}> must not contain inline code")
        if src.startswith(("http://", "https://", "//")):
            errors.append(f"{rel_path}: remote script URL is disallowed: {src}")
            continue
        script_rel = os.path.normpath(os.path.join(os.path.dirname(rel_path), src))
        if validate_rel_file(script_rel, errors):
            files.add(script_rel)

    for href in LINK_HREF_RE.findall(html):
        if href.startswith(("http://", "https://", "//")):
            errors.append(f"{rel_path}: remote stylesheet/link URL is disallowed: {href}")
            continue
        link_rel = os.path.normpath(os.path.join(os.path.dirname(rel_path), href))
        if validate_rel_file(link_rel, errors):
            files.add(link_rel)


def validate_js_file(rel_path: str, errors: list[str]) -> None:
    full_path = REPO_ROOT / rel_path
    source = full_path.read_text(encoding="utf-8")
    for pattern, reason in FORBIDDEN_JS_PATTERNS:
        if pattern.search(source):
            errors.append(f"{rel_path}: {reason}")


def collect_and_validate() -> tuple[dict, list[str]]:
    errors: list[str] = []
    if not MANIFEST_PATH.is_file():
        raise SystemExit("ERROR: manifest.json not found")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    if manifest.get("manifest_version") != 3:
        errors.append("manifest_version must be 3")

    name = manifest.get("name", "")
    if not isinstance(name, str) or not name.strip():
        errors.append("name must be a non-empty string")
    elif len(name) > 75:
        errors.append(f"name exceeds Chrome Web Store 75-character limit ({len(name)})")

    description = manifest.get("description", "")
    if not isinstance(description, str) or not description.strip():
        errors.append("description must be a non-empty string")
    elif len(description) > 132:
        errors.append(
            f"description exceeds Chrome Web Store 132-character limit ({len(description)})"
        )

    version = manifest.get("version", "")
    if not isinstance(version, str) or not VERSION_RE.match(version):
        errors.append(f"version {version!r} must be 1 to 4 dot-separated integers")
    else:
        for part in version.split("."):
            if int(part) > 65535:
                errors.append(f"version component {part!r} exceeds 65535")

    files: set[str] = {"manifest.json"}

    icons = manifest.get("icons")
    if isinstance(icons, dict):
        if "128" not in icons:
            errors.append("icons must include a 128x128 icon for Chrome Web Store")
        validate_icon_map(icons, "icons", files, errors)
    else:
        errors.append("icons field is required in manifest.json")

    action = manifest.get("action", {})
    if isinstance(action, dict):
        if "default_icon" in action:
            validate_icon_map(action["default_icon"], "action.default_icon", files, errors)
        if "default_popup" in action:
            validate_popup_html(action["default_popup"], files, errors)

    for idx, cs in enumerate(manifest.get("content_scripts", [])):
        for key in ("js", "css"):
            for rel_path in cs.get(key, []):
                if validate_rel_file(rel_path, errors):
                    files.add(rel_path)
        if not cs.get("matches"):
            errors.append(f"content_scripts[{idx}] has no matches")

    for rel_path in sorted(files):
        if rel_path.endswith(".js"):
            validate_js_file(rel_path, errors)

    if errors:
        print("Validation failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        raise SystemExit(1)

    return manifest, sorted(files)


def build_zip(manifest: dict, files: list[str]) -> Path:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    version = manifest["version"]
    out_path = DIST_DIR / f"{PACKAGE_SLUG}-{version}.zip"

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel_path in files:
            full_path = REPO_ROOT / rel_path
            arcname = Path(rel_path).as_posix()
            info = zipfile.ZipInfo(filename=arcname, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, full_path.read_bytes())

    with zipfile.ZipFile(out_path, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise SystemExit(f"ERROR: Corrupted zip entry: {bad}")

    return out_path


def main() -> int:
    manifest, files = collect_and_validate()
    out_path = build_zip(manifest, files)
    size_kb = out_path.stat().st_size / 1024
    print(f"Built {out_path.relative_to(REPO_ROOT)} ({size_kb:.1f} KiB)")
    print(f"Packaged {len(files)} files:")
    for rel_path in files:
        print(f"  - {rel_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

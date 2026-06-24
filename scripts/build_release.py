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
LOCALES_DIR = REPO_ROOT / "_locales"
DIST_DIR = REPO_ROOT / "dist"
PACKAGE_SLUG = "i-hate-youtube-shorts"

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
VERSION_RE = re.compile(r"^\d+(?:\.\d+){0,3}$")
MSG_REF_RE = re.compile(r"__MSG_([A-Za-z0-9_@]+)__")
DATA_I18N_RE = re.compile(r"""\bdata-i18n\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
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


def validate_popup_html(
    rel_path: str,
    files: set[str],
    errors: list[str],
    default_messages: dict[str, str] | None = None,
) -> None:
    full_path = validate_rel_file(rel_path, errors)
    if not full_path:
        return
    files.add(rel_path)
    html = full_path.read_text(encoding="utf-8")

    if default_messages is not None:
        for key in DATA_I18N_RE.findall(html):
            if key not in default_messages:
                errors.append(f"{rel_path}: unknown data-i18n key {key!r}")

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


def validate_locales(
    manifest: dict, files: set[str], errors: list[str]
) -> dict[str, dict[str, str]]:
    default_locale = manifest.get("default_locale")
    locales: dict[str, dict[str, str]] = {}

    has_locales_dir = LOCALES_DIR.is_dir()
    if default_locale is not None:
        if not isinstance(default_locale, str) or not default_locale.strip():
            errors.append("default_locale must be a non-empty string")
            return locales
        if not has_locales_dir:
            errors.append(f"_locales directory is required when default_locale={default_locale!r} is set")
            return locales
    elif has_locales_dir:
        errors.append("default_locale must be set in manifest.json when _locales/ exists")
        return locales
    else:
        return locales

    for entry in sorted(LOCALES_DIR.iterdir()):
        if not entry.is_dir():
            continue
        locale_name = entry.name
        msg_path = entry / "messages.json"
        rel_path = msg_path.relative_to(REPO_ROOT).as_posix()
        if not msg_path.is_file():
            errors.append(f"Locale directory _locales/{locale_name} is missing messages.json")
            continue
        try:
            raw = json.loads(msg_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{rel_path}: invalid JSON ({exc})")
            continue
        if not isinstance(raw, dict):
            errors.append(f"{rel_path}: root value must be a JSON object")
            continue

        parsed: dict[str, str] = {}
        for key, item in raw.items():
            if not isinstance(item, dict) or not isinstance(item.get("message"), str) or not item["message"].strip():
                errors.append(f"{rel_path}: message {key!r} must have a non-empty 'message' string")
                continue
            parsed[key] = item["message"]
        locales[locale_name] = parsed
        files.add(rel_path)

    if default_locale not in locales:
        errors.append(f"default_locale {default_locale!r} not found under _locales/")
        return locales

    default_keys = set(locales[default_locale])
    for locale_name, messages in locales.items():
        if locale_name == default_locale:
            continue
        missing = sorted(default_keys - set(messages))
        extra = sorted(set(messages) - default_keys)
        if missing:
            errors.append(f"_locales/{locale_name}/messages.json is missing keys: {', '.join(missing)}")
        if extra:
            errors.append(f"_locales/{locale_name}/messages.json has unknown keys: {', '.join(extra)}")

    return locales


def resolve_manifest_string(
    value: str,
    field: str,
    locale_name: str | None,
    messages: dict[str, str] | None,
    errors: list[str],
) -> str:
    if not MSG_REF_RE.search(value):
        return value
    if messages is None:
        errors.append(f"{field} uses __MSG_*__ placeholder but no default_locale is configured")
        return value

    def replace(match: re.Match) -> str:
        key = match.group(1)
        if key not in messages:
            loc = locale_name or "default"
            errors.append(f"{field}: missing i18n message {key!r} in locale {loc!r}")
            return match.group(0)
        return messages[key]

    return MSG_REF_RE.sub(replace, value)


def validate_manifest_string_field(
    value: object,
    field: str,
    max_len: int,
    locales: dict[str, dict[str, str]],
    errors: list[str],
) -> None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field} must be a non-empty string")
        return

    if locales:
        for locale_name, messages in locales.items():
            resolved = resolve_manifest_string(value, field, locale_name, messages, errors)
            if not resolved.strip():
                errors.append(f"{field} resolves to an empty string for locale {locale_name!r}")
            elif len(resolved) > max_len:
                errors.append(
                    f"{field} for locale {locale_name!r} exceeds Chrome Web Store "
                    f"{max_len}-character limit ({len(resolved)})"
                )
    else:
        resolved = resolve_manifest_string(value, field, None, None, errors)
        if len(resolved) > max_len:
            errors.append(f"{field} exceeds Chrome Web Store {max_len}-character limit ({len(resolved)})")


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

    files: set[str] = {"manifest.json"}
    locales = validate_locales(manifest, files, errors)
    default_locale = manifest.get("default_locale")
    default_messages = locales.get(default_locale) if isinstance(default_locale, str) else None

    validate_manifest_string_field(manifest.get("name", ""), "name", 75, locales, errors)
    validate_manifest_string_field(manifest.get("description", ""), "description", 132, locales, errors)

    version = manifest.get("version", "")
    if not isinstance(version, str) or not VERSION_RE.match(version):
        errors.append(f"version {version!r} must be 1 to 4 dot-separated integers")
    else:
        for part in version.split("."):
            if int(part) > 65535:
                errors.append(f"version component {part!r} exceeds 65535")

    icons = manifest.get("icons")
    if isinstance(icons, dict):
        if "128" not in icons:
            errors.append("icons must include a 128x128 icon for Chrome Web Store")
        validate_icon_map(icons, "icons", files, errors)
    else:
        errors.append("icons field is required in manifest.json")

    action = manifest.get("action", {})
    if isinstance(action, dict):
        if "default_title" in action and isinstance(action["default_title"], str):
            for locale_name, messages in locales.items():
                resolve_manifest_string(
                    action["default_title"], "action.default_title", locale_name, messages, errors
                )
            if not locales:
                resolve_manifest_string(action["default_title"], "action.default_title", None, None, errors)
        if "default_icon" in action:
            validate_icon_map(action["default_icon"], "action.default_icon", files, errors)
        if "default_popup" in action:
            validate_popup_html(action["default_popup"], files, errors, default_messages)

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

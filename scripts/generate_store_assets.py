#!/usr/bin/env python3
"""Generate Chrome Web Store graphic assets using headless Chromium.

Uses Python 3 stdlib and a local Chromium binary. Outputs:
  - store/icon-128.png                 (128x128, 32-bit RGBA with 16px transparent margin)
  - store/screenshot-1-popup.png       (1280x800, 24-bit RGB, no alpha)
  - store/screenshot-2-sections.png    (1280x800, 24-bit RGB, no alpha)
  - store/screenshot-3-before-after.png (1280x800, 24-bit RGB, no alpha)
  - store/promo-small-440x280.png      (440x280, 24-bit RGB, no alpha)
  - store/promo-marquee-1400x560.png   (1400x560, 24-bit RGB, no alpha)
"""

import base64
import os
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
STORE_DIR = REPO_ROOT / "store"
ICON_SVG_PATH = REPO_ROOT / "icons" / "icon.svg"
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def find_chromium() -> str:
    env_bin = os.environ.get("CHROME_BIN")
    if env_bin:
        return env_bin
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError("No Chromium/Chrome binary found. Set CHROME_BIN to override.")


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type)
    crc = zlib.crc32(data, crc) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def rgba_png_to_rgb24(png_bytes: bytes) -> bytes:
    """Convert a non-interlaced 8-bit RGB/RGBA PNG to strict 24-bit RGB PNG (no alpha)."""
    if png_bytes[:8] != PNG_SIG:
        raise ValueError("Invalid PNG signature")

    pos = 8
    width = height = bit_depth = color_type = interlace = 0
    idat_parts: list[bytes] = []

    while pos < len(png_bytes):
        length = struct.unpack(">I", png_bytes[pos:pos + 4])[0]
        ctype = png_bytes[pos + 4:pos + 8]
        cdata = png_bytes[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", cdata)
        elif ctype == b"IDAT":
            idat_parts.append(cdata)
        elif ctype == b"IEND":
            break

    if bit_depth != 8 or interlace != 0 or color_type not in (2, 6):
        raise ValueError(
            f"Unsupported PNG format for conversion: depth={bit_depth}, "
            f"color_type={color_type}, interlace={interlace}"
        )

    if color_type == 2:
        return png_bytes

    raw = zlib.decompress(b"".join(idat_parts))
    bpp = 4
    stride = width * bpp
    prev_row = bytearray(stride)
    rgb_rows: list[bytes] = []
    offset = 0

    for _ in range(height):
        ftype = raw[offset]
        offset += 1
        row = bytearray(raw[offset:offset + stride])
        offset += stride

        if ftype == 1:  # Sub
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                row[i] = (row[i] + prev_row[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev_row[i]
                row[i] = (row[i] + ((a + b) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev_row[i]
                c = prev_row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(a, b, c)) & 0xFF
        elif ftype != 0:
            raise ValueError(f"Unknown PNG filter type: {ftype}")

        prev_row = row

        # Strip alpha channel and prepend filter byte 0 (None)
        rgb = bytearray(1 + width * 3)
        rgb[0] = 0
        dst = 1
        for src in range(0, stride, 4):
            rgb[dst] = row[src]
            rgb[dst + 1] = row[src + 1]
            rgb[dst + 2] = row[src + 2]
            dst += 3
        rgb_rows.append(bytes(rgb))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    compressed = zlib.compress(b"".join(rgb_rows), level=9)
    return PNG_SIG + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", compressed) + _png_chunk(b"IEND", b"")


def verify_png(path: Path, expected_w: int, expected_h: int, expected_color_type: int) -> None:
    data = path.read_bytes()
    if data[:8] != PNG_SIG or data[12:16] != b"IHDR":
        raise RuntimeError(f"Invalid PNG output: {path}")
    w, h, depth, ctype = struct.unpack(">IIBB", data[16:26])
    if (w, h, depth, ctype) != (expected_w, expected_h, 8, expected_color_type):
        raise RuntimeError(
            f"{path.name}: got {w}x{h} depth={depth} color_type={ctype}, "
            f"expected {expected_w}x{expected_h} depth=8 color_type={expected_color_type}"
        )


def render_html(
    chromium: str,
    html: str,
    out_path: Path,
    width: int,
    height: int,
    *,
    transparent: bool = False,
) -> None:
    with tempfile.TemporaryDirectory(prefix="ihys-store-") as tmpdir:
        html_path = Path(tmpdir) / "page.html"
        raw_png = Path(tmpdir) / "raw.png"
        html_path.write_text(html, encoding="utf-8")

        cmd = [
            chromium,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--hide-scrollbars",
            "--force-device-scale-factor=1",
            f"--window-size={width},{height}",
            f"--screenshot={raw_png}",
        ]
        if transparent:
            cmd.append("--default-background-color=00000000")
        cmd.append(html_path.as_uri())

        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0 or not raw_png.is_file():
            raise RuntimeError(
                f"Chromium failed rendering {out_path.name} (code {result.returncode}):\n"
                f"{result.stderr}"
            )

        data = raw_png.read_bytes()
        if not transparent:
            data = rgba_png_to_rgb24(data)
        out_path.write_bytes(data)

    verify_png(out_path, width, height, 6 if transparent else 2)


def icon_img_markup(size: int) -> str:
    b64 = base64.b64encode(ICON_SVG_PATH.read_bytes()).decode("ascii")
    return (
        f'<img src="data:image/svg+xml;base64,{b64}" '
        f'width="{size}" height="{size}" alt="" style="display:block;flex-shrink:0;">'
    )


COMMON_CSS = """
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  font-family: "Liberation Sans", Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
}
"""


def build_store_icon_html() -> str:
    # Chrome Web Store 128x128 store icon: 96x96 artwork centered with 16px transparent margin.
    return f"""<!doctype html>
<html>
<head><meta charset="utf-8">
<style>
html, body {{
  margin: 0;
  padding: 0;
  width: 128px;
  height: 128px;
  background: transparent;
  display: flex;
  align-items: center;
  justify-content: center;
}}
.wrap {{
  width: 96px;
  height: 96px;
  display: flex;
  align-items: center;
  justify-content: center;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.22));
}}
</style></head>
<body><div class="wrap">{icon_img_markup(96)}</div></body>
</html>"""


def popup_card_html(scale: float = 1.0, origin: str = "top right") -> str:
    items = [
        ("Subscriptions", True),
        ("Home", True),
        ("Search results", True),
        ("Video pages", True),
        ("Channel pages", True),
        ("Other pages", True),
        ("Shorts menu item", True),
    ]
    rows = "\n".join(
        f"""<div class="p-row p-sub">
          <span class="chk {'on' if checked else ''}">
            <svg viewBox="0 0 12 12" width="11" height="11"><path d="M2.2 6.3 L4.9 9 L9.8 3.2" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
          </span>
          <span>{label}</span>
        </div>"""
        for label, checked in items
    )
    return f"""
    <div class="popup-card" style="transform: scale({scale}); transform-origin: {origin};">
      <div class="p-title">Hide YouTube Shorts</div>
      <div class="p-row p-all">
        <span class="chk on">
          <svg viewBox="0 0 12 12" width="11" height="11"><path d="M2.2 6.3 L4.9 9 L9.8 3.2" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </span>
        <span>Everywhere</span>
      </div>
      <div class="p-list">{rows}</div>
    </div>
    """


POPUP_CSS = """
.popup-card {
  width: 296px;
  background: #ffffff;
  border-radius: 12px;
  padding: 18px 20px 16px;
  box-shadow: 0 22px 50px rgba(15, 23, 42, 0.24), 0 2px 8px rgba(15, 23, 42, 0.10);
  border: 1px solid #e2e8f0;
  color: #1e293b;
}
.p-title {
  font-size: 17px;
  font-weight: 700;
  margin-bottom: 14px;
  color: #0f172a;
}
.p-row {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  line-height: 1.4;
  margin: 8px 0;
  color: #1e293b;
}
.p-all {
  font-weight: 700;
  padding-bottom: 4px;
}
.p-list {
  padding-left: 20px;
}
.chk {
  width: 17px;
  height: 17px;
  border-radius: 4px;
  border: 1.5px solid #cbd5e1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.chk.on {
  background: #c82828;
  border-color: #c82828;
}
"""


def build_screenshot_1_html() -> str:
    # 1280x800: Extension popup showcase + clean YouTube Home preview
    cards = [
        ("#1e3a5f", "#2c5282", "18:42", "Building Reliable Browser Extensions in 2026", "Dev Craft • 142K views • 2 days ago"),
        ("#2d4a3e", "#3b6e57", "12:15", "Why Clean Feeds Help You Stay Focused", "Minimal Tech • 89K views • 5 days ago"),
        ("#4a3352", "#6b4778", "24:09", "Deep Dive: Modern CSS Layout Patterns", "Frontend Lab • 210K views • 1 week ago"),
        ("#5a3b2c", "#825641", "15:31", "Acoustic Coffeehouse Instrumental Mix", "Studio Tape • 540K views • 3 weeks ago"),
        ("#263b4d", "#395d7a", "31:04", "Linux Terminal Workflow Optimization", "Systems Daily • 64K views • 4 days ago"),
        ("#3d3d4e", "#5a5a72", "09:58", "Photography Lighting Basics Explained", "Lens Notes • 118K views • 6 days ago"),
    ]
    video_cards = "\n".join(
        f"""<div class="v-card">
          <div class="v-thumb" style="background: linear-gradient(135deg, {c1}, {c2});">
            <span class="v-dur">{dur}</span>
          </div>
          <div class="v-meta">
            <div class="v-avatar" style="background:{c2};"></div>
            <div>
              <div class="v-title">{title}</div>
              <div class="v-sub">{sub}</div>
            </div>
          </div>
        </div>"""
        for c1, c2, dur, title, sub in cards
    )

    return f"""<!doctype html>
<html>
<head><meta charset="utf-8">
<style>
{COMMON_CSS}
{POPUP_CSS}
body {{
  width: 1280px;
  height: 800px;
  background: linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #2b161b 100%);
  color: #f8fafc;
  display: flex;
  flex-direction: column;
  padding: 46px 56px;
  overflow: hidden;
}}
.header {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 30px;
}}
.brand {{
  display: flex;
  align-items: center;
  gap: 18px;
}}
.brand h1 {{
  margin: 0;
  font-size: 36px;
  font-weight: 700;
  letter-spacing: -0.5px;
}}
.brand p {{
  margin: 5px 0 0;
  font-size: 18px;
  color: #cbd5e1;
}}
.badge {{
  background: rgba(200, 40, 40, 0.20);
  border: 1px solid rgba(248, 113, 113, 0.40);
  color: #fecaca;
  padding: 9px 18px;
  border-radius: 999px;
  font-size: 14px;
  font-weight: 700;
}}
.stage {{
  position: relative;
  flex: 1;
  display: flex;
}}
.browser {{
  width: 100%;
  height: 100%;
  background: #ffffff;
  border-radius: 14px;
  overflow: hidden;
  box-shadow: 0 28px 70px rgba(0, 0, 0, 0.45);
  display: flex;
  flex-direction: column;
}}
.chrome-bar {{
  height: 46px;
  background: #f1f5f9;
  border-bottom: 1px solid #e2e8f0;
  display: flex;
  align-items: center;
  padding: 0 16px;
  gap: 14px;
}}
.dots {{
  display: flex;
  gap: 7px;
}}
.dot {{
  width: 11px;
  height: 11px;
  border-radius: 50%;
}}
.url-bar {{
  flex: 1;
  max-width: 560px;
  height: 28px;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 14px;
  display: flex;
  align-items: center;
  padding: 0 14px;
  font-size: 13px;
  color: #475569;
  margin-left: 14px;
}}
.toolbar-right {{
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 10px;
}}
.ext-btn {{
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: #fee2e2;
  border: 1.5px solid #c82828;
  display: flex;
  align-items: center;
  justify-content: center;
}}
.yt-body {{
  flex: 1;
  display: flex;
  background: #ffffff;
}}
.yt-sidebar {{
  width: 185px;
  border-right: 1px solid #f1f5f9;
  padding: 16px 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}}
.yt-nav {{
  padding: 9px 12px;
  border-radius: 8px;
  font-size: 13px;
  color: #334155;
  display: flex;
  align-items: center;
  gap: 10px;
}}
.yt-nav.active {{
  background: #f1f5f9;
  font-weight: 700;
  color: #0f172a;
}}
.yt-nav.hidden-note {{
  margin-top: 6px;
  border: 1.5px dashed #fca5a5;
  background: #fef2f2;
  color: #b91c1c;
  font-size: 12px;
  font-weight: 700;
}}
.yt-main {{
  flex: 1;
  padding: 20px 24px;
}}
.yt-chips {{
  display: flex;
  gap: 8px;
  margin-bottom: 18px;
}}
.chip {{
  padding: 6px 13px;
  border-radius: 8px;
  background: #f1f5f9;
  color: #334155;
  font-size: 12px;
  font-weight: 700;
}}
.chip.active {{
  background: #0f172a;
  color: #ffffff;
}}
.v-grid {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
}}
.v-thumb {{
  height: 145px;
  border-radius: 10px;
  position: relative;
}}
.v-dur {{
  position: absolute;
  right: 8px;
  bottom: 8px;
  background: rgba(0, 0, 0, 0.8);
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 4px;
}}
.v-meta {{
  display: flex;
  gap: 10px;
  margin-top: 10px;
}}
.v-avatar {{
  width: 30px;
  height: 30px;
  border-radius: 50%;
  flex-shrink: 0;
}}
.v-title {{
  font-size: 13px;
  font-weight: 700;
  color: #0f172a;
  line-height: 1.3;
}}
.v-sub {{
  font-size: 11px;
  color: #64748b;
  margin-top: 4px;
}}
.popup-anchor {{
  position: absolute;
  top: 52px;
  right: 16px;
  z-index: 10;
}}
.popup-arrow {{
  width: 14px;
  height: 14px;
  background: #ffffff;
  border-left: 1px solid #e2e8f0;
  border-top: 1px solid #e2e8f0;
  transform: rotate(45deg);
  position: absolute;
  top: -7px;
  right: 10px;
  z-index: 11;
}}
</style></head>
<body>
  <div class="header">
    <div class="brand">
      {icon_img_markup(62)}
      <div>
        <h1>I hate YouTube Shorts</h1>
        <p>Hide Shorts cleanly with per-section controls — zero clutter, zero tracking.</p>
      </div>
    </div>
    <div class="badge">All options enabled by default</div>
  </div>
  <div class="stage">
    <div class="browser">
      <div class="chrome-bar">
        <div class="dots">
          <span class="dot" style="background:#ef4444;"></span>
          <span class="dot" style="background:#f59e0b;"></span>
          <span class="dot" style="background:#22c55e;"></span>
        </div>
        <div class="url-bar">https://www.youtube.com/</div>
        <div class="toolbar-right">
          <div class="ext-btn">{icon_img_markup(22)}</div>
        </div>
      </div>
      <div class="yt-body">
        <div class="yt-sidebar">
          <div class="yt-nav active">Home</div>
          <div class="yt-nav">Subscriptions</div>
          <div class="yt-nav">History</div>
          <div class="yt-nav">Playlists</div>
          <div class="yt-nav">Watch later</div>
          <div class="yt-nav hidden-note">Shorts menu hidden</div>
        </div>
        <div class="yt-main">
          <div class="yt-chips">
            <span class="chip active">All</span>
            <span class="chip">Programming</span>
            <span class="chip">Music</span>
            <span class="chip">Design</span>
            <span class="chip">Documentaries</span>
            <span class="chip">Podcasts</span>
          </div>
          <div class="v-grid">{video_cards}</div>
        </div>
      </div>
    </div>
    <div class="popup-anchor">
      <div class="popup-arrow"></div>
      {popup_card_html(1.10, "top right")}
    </div>
  </div>
</body>
</html>"""


def build_screenshot_2_html() -> str:
    # 1280x800: Per-section control breakdown
    sections = [
        ("Subscriptions", "Keep your subscription feed strictly focused on full-length videos from channels you follow."),
        ("Home", "Remove Shorts shelves and vertical video cards from the YouTube homepage."),
        ("Search results", "Hide Shorts cards, shelves, and localized Shorts search filter chips in results."),
        ("Video pages", "Clean up sidebar and below-player recommendations while watching videos."),
        ("Channel pages", "Hide Shorts shelves and the Shorts tab on creator channel pages."),
        ("Other pages", "Filter Shorts out of History, playlists, You, and other YouTube pages."),
        ("Shorts menu item", "Remove the Shorts entry from the desktop sidebar and mobile bottom navigation."),
        ("Direct links preserved", "Opening youtube.com/shorts directly still works whenever you intentionally visit it."),
    ]
    cards = "\n".join(
        f"""<div class="s-card {'special' if idx == 7 else ''}">
          <div class="s-top">
            <span class="s-name">{title}</span>
            <span class="toggle {'alt' if idx == 7 else ''}">{'OPEN' if idx == 7 else 'ON'}</span>
          </div>
          <p>{desc}</p>
        </div>"""
        for idx, (title, desc) in enumerate(sections)
    )

    return f"""<!doctype html>
<html>
<head><meta charset="utf-8">
<style>
{COMMON_CSS}
body {{
  width: 1280px;
  height: 800px;
  background: linear-gradient(150deg, #f8fafc 0%, #eef2f7 100%);
  color: #0f172a;
  padding: 54px 64px;
  display: flex;
  flex-direction: column;
}}
.top {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 36px;
}}
.title-wrap {{
  display: flex;
  align-items: center;
  gap: 18px;
}}
h1 {{
  margin: 0;
  font-size: 38px;
  font-weight: 700;
  letter-spacing: -0.6px;
}}
.subtitle {{
  margin: 6px 0 0;
  font-size: 18px;
  color: #475569;
}}
.pill-group {{
  display: flex;
  gap: 10px;
}}
.pill {{
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 999px;
  padding: 9px 16px;
  font-size: 13px;
  font-weight: 700;
  color: #334155;
}}
.grid {{
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  flex: 1;
}}
.s-card {{
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 22px 24px;
  box-shadow: 0 6px 18px rgba(15, 23, 42, 0.05);
  display: flex;
  flex-direction: column;
  justify-content: center;
}}
.s-card.special {{
  background: #fff7f7;
  border-color: #fecaca;
}}
.s-top {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}}
.s-name {{
  font-size: 20px;
  font-weight: 700;
  color: #0f172a;
}}
.toggle {{
  background: #c82828;
  color: #ffffff;
  font-size: 12px;
  font-weight: 700;
  padding: 4px 12px;
  border-radius: 999px;
  letter-spacing: 0.4px;
}}
.toggle.alt {{
  background: #0f172a;
}}
.s-card p {{
  margin: 0;
  font-size: 15px;
  line-height: 1.45;
  color: #475569;
}}
</style></head>
<body>
  <div class="top">
    <div class="title-wrap">
      {icon_img_markup(64)}
      <div>
        <h1>Granular Control for Every Section</h1>
        <div class="subtitle">Toggle each YouTube area individually — or flip them all with "Everywhere".</div>
      </div>
    </div>
    <div class="pill-group">
      <span class="pill">Desktop (www.youtube.com)</span>
      <span class="pill">Mobile (m.youtube.com)</span>
    </div>
  </div>
  <div class="grid">{cards}</div>
</body>
</html>"""


def build_screenshot_3_html() -> str:
    # 1280x800: Before / After comparison + Privacy highlights
    return f"""<!doctype html>
<html>
<head><meta charset="utf-8">
<style>
{COMMON_CSS}
body {{
  width: 1280px;
  height: 800px;
  background: linear-gradient(145deg, #111827 0%, #1f2937 100%);
  color: #f8fafc;
  padding: 48px 58px;
  display: flex;
  flex-direction: column;
}}
.head {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 28px;
}}
.head-left {{
  display: flex;
  align-items: center;
  gap: 16px;
}}
h1 {{
  margin: 0;
  font-size: 36px;
  font-weight: 700;
}}
.sub {{
  margin: 5px 0 0;
  font-size: 17px;
  color: #cbd5e1;
}}
.compare {{
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 30px;
  flex: 1;
}}
.panel {{
  background: #ffffff;
  color: #0f172a;
  border-radius: 14px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
}}
.panel-bar {{
  padding: 13px 20px;
  font-size: 15px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: space-between;
}}
.panel-bar.before {{
  background: #fef2f2;
  color: #991b1b;
  border-bottom: 1px solid #fecaca;
}}
.panel-bar.after {{
  background: #ecfdf5;
  color: #065f46;
  border-bottom: 1px solid #a7f3d0;
}}
.mock {{
  padding: 20px;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 16px;
}}
.row-videos {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}}
.vid {{
  display: flex;
  flex-direction: column;
  gap: 6px;
}}
.vid-box {{
  height: 82px;
  border-radius: 8px;
  background: linear-gradient(135deg, #334155, #475569);
}}
.vid-line {{
  height: 9px;
  border-radius: 4px;
  background: #cbd5e1;
  width: 90%;
}}
.vid-line.short {{
  width: 58%;
  background: #e2e8f0;
}}
.shorts-shelf {{
  border: 2px dashed #dc2626;
  background: #fff1f2;
  border-radius: 12px;
  padding: 14px;
}}
.shelf-head {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
  font-size: 13px;
  font-weight: 700;
  color: #b91c1c;
}}
.shorts-row {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
}}
.short-card {{
  height: 150px;
  border-radius: 8px;
  background: linear-gradient(180deg, #fca5a5, #ef4444);
  display: flex;
  align-items: flex-end;
  padding: 8px;
  color: #ffffff;
  font-size: 11px;
  font-weight: 700;
}}
.clean-banner {{
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
  border-radius: 10px;
  padding: 11px 14px;
  font-size: 13px;
  font-weight: 700;
  text-align: center;
}}
.footer {{
  margin-top: 24px;
  display: flex;
  justify-content: space-between;
  gap: 16px;
}}
.feat {{
  flex: 1;
  background: rgba(255, 255, 255, 0.07);
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 10px;
  padding: 14px 18px;
  text-align: center;
  font-size: 14px;
  font-weight: 700;
  color: #e2e8f0;
}}
</style></head>
<body>
  <div class="head">
    <div class="head-left">
      {icon_img_markup(56)}
      <div>
        <h1>A Cleaner YouTube Experience</h1>
        <div class="sub">Regular videos stay untouched — Shorts shelves, cards, tabs, and menu items disappear.</div>
      </div>
    </div>
  </div>
  <div class="compare">
    <div class="panel">
      <div class="panel-bar before">
        <span>BEFORE</span>
        <span>Shorts shelves interrupt your feed</span>
      </div>
      <div class="mock">
        <div class="row-videos">
          <div class="vid"><div class="vid-box"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
          <div class="vid"><div class="vid-box"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
          <div class="vid"><div class="vid-box"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
        </div>
        <div class="shorts-shelf">
          <div class="shelf-head"><span>Shorts Shelf</span><span>Hidden by extension</span></div>
          <div class="shorts-row">
            <div class="short-card">#shorts</div>
            <div class="short-card">#shorts</div>
            <div class="short-card">#shorts</div>
            <div class="short-card">#shorts</div>
          </div>
        </div>
        <div class="row-videos">
          <div class="vid"><div class="vid-box"></div><div class="vid-line"></div></div>
          <div class="vid"><div class="vid-box"></div><div class="vid-line"></div></div>
          <div class="vid"><div class="vid-box"></div><div class="vid-line"></div></div>
        </div>
      </div>
    </div>
    <div class="panel">
      <div class="panel-bar after">
        <span>AFTER</span>
        <span>Only full videos remain</span>
      </div>
      <div class="mock">
        <div class="row-videos">
          <div class="vid"><div class="vid-box" style="background:linear-gradient(135deg,#1e3a5f,#2c5282);"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
          <div class="vid"><div class="vid-box" style="background:linear-gradient(135deg,#2d4a3e,#3b6e57);"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
          <div class="vid"><div class="vid-box" style="background:linear-gradient(135deg,#4a3352,#6b4778);"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
        </div>
        <div class="row-videos">
          <div class="vid"><div class="vid-box" style="background:linear-gradient(135deg,#5a3b2c,#825641);"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
          <div class="vid"><div class="vid-box" style="background:linear-gradient(135deg,#263b4d,#395d7a);"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
          <div class="vid"><div class="vid-box" style="background:linear-gradient(135deg,#3d3d4e,#5a5a72);"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
        </div>
        <div class="row-videos">
          <div class="vid"><div class="vid-box" style="background:linear-gradient(135deg,#1f4e5f,#2e758e);"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
          <div class="vid"><div class="vid-box" style="background:linear-gradient(135deg,#4f3b2b,#755840);"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
          <div class="vid"><div class="vid-box" style="background:linear-gradient(135deg,#2e3b4e,#465a75);"></div><div class="vid-line"></div><div class="vid-line short"></div></div>
        </div>
        <div class="clean-banner">Mixed shelves keep ordinary videos visible</div>
      </div>
    </div>
  </div>
  <div class="footer">
    <div class="feat">100% Local — Zero Data Collection</div>
    <div class="feat">No Ads, No Trackers, No Remote Code</div>
    <div class="feat">Manifest V3 &amp; Lightweight Observer</div>
  </div>
</body>
</html>"""


def build_promo_small_html() -> str:
    # 440x280 Small Promo Tile
    return f"""<!doctype html>
<html>
<head><meta charset="utf-8">
<style>
{COMMON_CSS}
body {{
  width: 440px;
  height: 280px;
  background: linear-gradient(135deg, #111827 0%, #1e293b 58%, #4c1518 100%);
  color: #ffffff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 28px;
}}
.icon {{
  margin-bottom: 16px;
  filter: drop-shadow(0 10px 22px rgba(0, 0, 0, 0.35));
}}
h1 {{
  margin: 0;
  font-size: 27px;
  font-weight: 700;
  letter-spacing: -0.4px;
}}
p {{
  margin: 10px 0 0;
  font-size: 14px;
  color: #cbd5e1;
  line-height: 1.4;
}}
</style></head>
<body>
  <div class="icon">{icon_img_markup(86)}</div>
  <h1>I hate YouTube Shorts</h1>
  <p>Hide YouTube Shorts section by section.</p>
</body>
</html>"""


def build_promo_marquee_html() -> str:
    # 1400x560 Marquee Promo Tile
    return f"""<!doctype html>
<html>
<head><meta charset="utf-8">
<style>
{COMMON_CSS}
{POPUP_CSS}
body {{
  width: 1400px;
  height: 560px;
  background: linear-gradient(125deg, #0f172a 0%, #1e293b 52%, #52171b 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 96px;
  overflow: hidden;
}}
.left {{
  max-width: 760px;
}}
.top-row {{
  display: flex;
  align-items: center;
  gap: 22px;
  margin-bottom: 24px;
}}
h1 {{
  margin: 0;
  font-size: 56px;
  font-weight: 700;
  letter-spacing: -1px;
  line-height: 1.08;
}}
.lead {{
  margin: 0 0 30px;
  font-size: 24px;
  line-height: 1.45;
  color: #cbd5e1;
}}
.tags {{
  display: flex;
  gap: 14px;
  flex-wrap: wrap;
}}
.tag {{
  background: rgba(255, 255, 255, 0.10);
  border: 1px solid rgba(255, 255, 255, 0.18);
  padding: 10px 18px;
  border-radius: 999px;
  font-size: 15px;
  font-weight: 700;
  color: #f8fafc;
}}
.right {{
  width: 356px;
  height: 390px;
  display: flex;
  align-items: center;
  justify-content: center;
}}
</style></head>
<body>
  <div class="left">
    <div class="top-row">
      {icon_img_markup(88)}
      <h1>I hate YouTube Shorts</h1>
    </div>
    <p class="lead">Remove Shorts from Subscriptions, Home, Search, Video pages, Channels, and the Sidebar — with separate toggles for every section.</p>
    <div class="tags">
      <span class="tag">Per-section settings</span>
      <span class="tag">Desktop &amp; Mobile YouTube</span>
      <span class="tag">100% Local &amp; Private</span>
    </div>
  </div>
  <div class="right">
    {popup_card_html(1.18, "center center")}
  </div>
</body>
</html>"""


def main() -> int:
    chromium = find_chromium()
    STORE_DIR.mkdir(parents=True, exist_ok=True)

    targets = [
        ("icon-128.png", 128, 128, True, build_store_icon_html()),
        ("screenshot-1-popup.png", 1280, 800, False, build_screenshot_1_html()),
        ("screenshot-2-sections.png", 1280, 800, False, build_screenshot_2_html()),
        ("screenshot-3-before-after.png", 1280, 800, False, build_screenshot_3_html()),
        ("promo-small-440x280.png", 440, 280, False, build_promo_small_html()),
        ("promo-marquee-1400x560.png", 1400, 560, False, build_promo_marquee_html()),
    ]

    for filename, width, height, transparent, html in targets:
        out_path = STORE_DIR / filename
        render_html(chromium, html, out_path, width, height, transparent=transparent)
        kind = "32-bit RGBA" if transparent else "24-bit RGB (no alpha)"
        size_kb = out_path.stat().st_size / 1024
        print(f"Generated store/{filename}: {width}x{height} {kind} ({size_kb:.1f} KiB)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

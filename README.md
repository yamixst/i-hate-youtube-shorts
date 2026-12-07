# <img src="icons/icon.svg" width="28" height="28" alt="I hate YouTube Shorts icon" valign="middle"> I hate YouTube Shorts

[![CI](https://github.com/yamixst/i-hate-youtube-shorts/actions/workflows/ci.yml/badge.svg)](https://github.com/yamixst/i-hate-youtube-shorts/actions/workflows/ci.yml)
[![Manifest V3](https://img.shields.io/badge/Manifest-V3-4285F4?logo=googlechrome&logoColor=white)](manifest.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Privacy: Zero Data](https://img.shields.io/badge/Privacy-Zero%20Data%20Collection-2ea44f)](PRIVACY.md)

**English** | [Русский](README.ru.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md)

A lightweight, privacy-first **Manifest V3 Chrome extension** to **hide, remove, or block YouTube Shorts** with individual toggles for every section of YouTube. Works on **desktop (`www.youtube.com`)** and **mobile (`m.youtube.com`)** across Chrome, Edge, Brave, Opera, Vivaldi, and other Chromium browsers — with zero tracking and zero external dependencies.

![I hate YouTube Shorts Chrome extension popup and clean YouTube feed without Shorts](store/screenshot-1-popup.png)

## Features — Where to Hide YouTube Shorts

All filters are enabled by default and can be toggled individually from the extension popup (localized in **English**, **Russian**, **Simplified Chinese**, and **Traditional Chinese**):

- **Everywhere** — one-click master switch to hide or show Shorts across all sections
- **Subscriptions** — remove Shorts shelves and cards from your Subscriptions feed
- **Home** — hide YouTube Shorts recommendations on the Home page
- **Search results** — hide Shorts cards, shelves, and localized Shorts search filter chips
- **Video pages** — remove Shorts shelves from recommendations next to or below the video player
- **Channel pages** — hide Shorts shelves and the Shorts tab on channel pages
- **Other pages** — hide Shorts in History, playlists, and the You tab
- **Shorts menu item** — remove the Shorts button from the desktop sidebar and mobile bottom navigation bar

Regular long-form videos inside mixed shelves stay visible, SPA page transitions are handled smoothly without reloads, and you can still open [youtube.com/shorts](https://www.youtube.com/shorts) directly whenever you want.

![Before and after hiding YouTube Shorts shelves and sidebar items on YouTube](store/screenshot-3-before-after.png)

## Supported Browsers

Works on any Chromium-based browser supporting Manifest V3 (Chromium 105+):

- **Google Chrome**
- **Microsoft Edge**
- **Brave**
- **Opera**
- **Vivaldi**
- **Arc** and other Chromium browsers

Supports both desktop (`www.youtube.com`) and mobile web (`m.youtube.com`) YouTube layouts.

## Installation

### Load unpacked (Chrome, Edge, Brave, Chromium)

1. Clone this repository or download the latest `.zip` archive from [GitHub Releases](https://github.com/yamixst/i-hate-youtube-shorts/releases):
   ```bash
   git clone https://github.com/yamixst/i-hate-youtube-shorts.git
   ```
2. Open `chrome://extensions` (or `edge://extensions` / `brave://extensions`).
3. Enable **Developer mode** in the top right.
4. Click **Load unpacked** and select the repository folder (or the extracted release folder).

## FAQ

### How do I hide or remove YouTube Shorts in Chrome?
Install **I hate YouTube Shorts** from the repository or a release archive. All section toggles are turned on by default, so Shorts disappear from your YouTube feed, search results, and sidebar immediately.

### Can I hide YouTube Shorts only on specific pages?
Yes. Open the extension popup and toggle individual areas — for example, hide Shorts on **Home** and **Search results** while keeping them visible on **Channel pages**.

### Does this block direct links to `youtube.com/shorts`?
No. Direct links to `youtube.com/shorts` continue to work normally whenever you intentionally open them, and regular videos in mixed shelves are never hidden.

### Does it work on Edge, Brave, or mobile YouTube?
Yes. Because it is a standard Manifest V3 extension with zero external dependencies, it works on Chrome, Edge, Brave, Opera, Vivaldi, and other Chromium browsers, and filters both `www.youtube.com` and `m.youtube.com`.

### Does the extension track my browsing history?
No. It runs 100% locally in your browser, makes zero network requests, contains no analytics or ads, and stores only your toggle preferences in `chrome.storage.local`.

## Development & Testing

Run the local Chromium browser fixture suite (requires Python 3 and `chromium` / `google-chrome`, or set `CHROME_BIN`):

```bash
python3 tests/run_fixtures.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

## Packaging & Releases

Validate the manifest, icons, locales, and MV3 CSP rules and build a clean Chrome Web Store upload archive (`dist/i-hate-youtube-shorts-<version>.zip`):

```bash
python3 scripts/build_release.py
```

Store listing copy, permission justifications, and submission checklist are in [`store/LISTING.md`](store/LISTING.md). Graphic assets in `store/` can be regenerated with:

```bash
python3 scripts/generate_store_assets.py
```

Pushing a version tag matching `manifest.json` (for example `v3.0.0`) automatically runs tests, builds the `.zip` archive, and publishes a GitHub Release via [`.github/workflows/release.yml`](.github/workflows/release.yml).

## Troubleshooting

YouTube occasionally updates its page markup. If Shorts start appearing again, please [open a bug report](https://github.com/yamixst/i-hate-youtube-shorts/issues) or update the selectors near the top of [`content.js`](content.js).

## Privacy

This extension runs 100% locally, makes no network requests, and collects no user data. See [`PRIVACY.md`](PRIVACY.md) for details.

## License

Released under the [MIT License](LICENSE).

---

*Disclaimer: This project is independent and is not affiliated with, endorsed by, or sponsored by YouTube or Google LLC.*

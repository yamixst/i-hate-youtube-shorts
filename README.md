# <img src="icons/icon.svg" width="28" height="28" alt="" valign="middle"> I hate YouTube Shorts

**English** | [Русский](README.ru.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md)

A lightweight Manifest V3 Chrome extension that hides YouTube Shorts with individual toggles for each section of YouTube. Works on both desktop (`www.youtube.com`) and mobile (`m.youtube.com`), collects zero data, and requires no external dependencies.

![I hate YouTube Shorts popup and clean YouTube feed](store/screenshot-1-popup.png)

## Where to hide Shorts

All options are enabled by default and can be toggled individually from the extension popup:

- **Everywhere** (toggles all options at once)
- **Subscriptions**
- **Home**
- **Search results** (including localized Shorts search filters)
- **Video pages** (recommendations next to or below the player)
- **Channel pages** (including the Shorts tab)
- **Other pages** (such as History, playlists, and You)
- **Shorts menu item** (in the desktop sidebar and mobile bottom navigation)

Regular videos inside mixed shelves stay visible, and you can still open [youtube.com/shorts](https://www.youtube.com/shorts) directly whenever you want.

## Installation

### Load unpacked (development / manual install)

1. Clone this repository or download a release archive.
2. Open `chrome://extensions` in Chrome or Chromium.
3. Turn on **Developer mode** in the top right.
4. Click **Load unpacked** and select the repository folder (or the extracted release archive).

## Development & Testing

Run the local Chromium browser fixture suite (requires Python 3 and `chromium` / `google-chrome`, or set `CHROME_BIN`):

```bash
python3 tests/run_fixtures.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

## Packaging & Releases

Validate the manifest, icons, and MV3 CSP rules and build a clean Chrome Web Store upload archive (`dist/i-hate-youtube-shorts-<version>.zip`):

```bash
python3 scripts/build_release.py
```

Store listing copy, permission justifications, and submission checklist are in [`store/LISTING.md`](store/LISTING.md). Graphic assets in `store/` can be regenerated with:

```bash
python3 scripts/generate_store_assets.py
```

Pushing a version tag matching `manifest.json` (for example `v3.0.0`) automatically runs tests, builds the `.zip` archive, and publishes a GitHub Release via [`.github/workflows/release.yml`](.github/workflows/release.yml).

## Troubleshooting

YouTube occasionally updates its page markup. If Shorts start appearing again, please open a bug report or update the selectors near the top of [`content.js`](content.js).

## Privacy

This extension runs 100% locally, makes no network requests, and collects no user data. See [`PRIVACY.md`](PRIVACY.md) for details.

## License

Released under the [MIT License](LICENSE).

---

*Disclaimer: This project is independent and is not affiliated with, endorsed by, or sponsored by YouTube or Google LLC.*

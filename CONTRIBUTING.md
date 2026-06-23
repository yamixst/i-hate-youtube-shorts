# Contributing

Contributions are welcome — especially selector updates when YouTube changes its DOM markup, localization fixes, and test fixtures.

## Local Setup

1. Clone the repository.
2. Open `chrome://extensions` in Chrome or Chromium.
3. Enable **Developer mode** and click **Load unpacked**, selecting the repository root.

No build step or external dependencies are required — the extension uses plain HTML, CSS, and JavaScript (Manifest V3), and tooling uses only Python 3 standard library.

## Running Tests

Run the local Chromium fixture suite (requires Python 3 and `chromium` / `google-chrome`, or set `CHROME_BIN`):

```bash
python3 tests/run_fixtures.py
```

When fixing a YouTube markup issue or adding a new filter case, please add or update a fixture in `tests/run_fixtures.py`.

## Validating & Packaging

Before opening a pull request, verify that the manifest, icons, CSP rules, and release archive build cleanly:

```bash
python3 scripts/build_release.py
```

## Guidelines

- Keep runtime dependencies at zero and avoid remote code or external network requests.
- Keep DOM mutation handling lightweight (`content.js` filters unrelated mutations before scheduling a scan).
- Never hide regular non-Shorts videos inside mixed shelves.
- Keep `youtube.com/shorts` direct links working.

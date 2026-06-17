# I hate YouTube Shorts

A Chrome extension that hides YouTube Shorts. You can configure each section individually. All options are enabled by default.

## Where to hide Shorts

- Everywhere (toggles all options at once)
- Subscriptions
- Home
- Search results
- Video pages (recommendations next to or below the player)
- Channel pages (including the Shorts tab)
- Other pages (such as History, playlists, and You)
- Shorts menu item (in the sidebar and bottom navigation)

You can still open the [Shorts page](https://www.youtube.com/shorts) directly.

## Installation

1. Open `chrome://extensions`.
2. Turn on **Developer mode** in the top right.
3. Click **Load unpacked** and select the `i-hate-youtube-shorts` folder.

## Troubleshooting

YouTube sometimes changes its page markup. If the extension stops hiding Shorts, you may need to update the selectors near the top of `content.js`.

## Testing

Run the local Chromium browser fixture suite (requires Python 3 and `chromium` / `google-chrome`, or `CHROME_BIN`):

```bash
python3 tests/run_fixtures.py
```

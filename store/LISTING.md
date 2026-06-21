# Chrome Web Store Listing & Submission Guide

Use this document as a ready-to-paste reference when filling out the Chrome Web Store Developer Dashboard.

---

## 1. Store Listing Tab

### Extension Name
```
I hate YouTube Shorts
```
*(21 / 75 characters — automatically populated from `manifest.json`)*

### Summary (Short Description)
```
Hide YouTube Shorts with separate settings for each section.
```
*(60 / 132 characters — automatically populated from `manifest.json`)*

### Detailed Description
```text
Tired of YouTube Shorts cluttering your feed? I hate YouTube Shorts removes Shorts shelves, cards, tabs, and navigation items across YouTube while letting you choose exactly where to hide them.

FEATURES
• Per-section controls — turn Shorts hiding on or off independently for each area of YouTube:
  – Subscriptions feed
  – Home page
  – Search results (including Shorts search filters)
  – Video pages (recommendations next to or below the player)
  – Channel pages (including the Shorts tab)
  – Other pages (History, playlists, You, etc.)
  – Shorts menu item (sidebar and mobile bottom navigation)
• One-click "Everywhere" toggle to enable or disable all sections at once.
• Works on both desktop (www.youtube.com) and mobile (m.youtube.com) YouTube, including SPA navigation without page reloads.
• Keeps regular videos visible even inside mixed shelves.
• Direct links to youtube.com/shorts still work when you intentionally open them.
• All options are enabled by default — install and enjoy a cleaner YouTube right away.

PRIVACY & PERFORMANCE
• 100% local — collects zero personal data, browsing history, or analytics.
• No remote code, no external network requests, no ads.
• Lightweight MutationObserver filtering that skips unrelated page updates.

DISCLAIMER
This extension is an independent project and is not affiliated with, endorsed by, or sponsored by YouTube or Google LLC.
```

### Category
- **Primary category:** `Tools` (or `Productivity` / `Workflow & Planning`, depending on current CWS category taxonomy)

### Language
- **Primary language:** `English`

### Graphic Assets (in `store/`)
| Asset | File | Dimensions | Format | Required |
| --- | --- | --- | --- | --- |
| Store icon | `store/icon-128.png` | 128×128 px (96×96 art + 16 px transparent padding) | 32-bit PNG (alpha) | Required |
| Screenshot 1 | `store/screenshot-1-popup.png` | 1280×800 px | 24-bit PNG (no alpha) | Required (1–5) |
| Screenshot 2 | `store/screenshot-2-sections.png` | 1280×800 px | 24-bit PNG (no alpha) | Optional |
| Screenshot 3 | `store/screenshot-3-before-after.png` | 1280×800 px | 24-bit PNG (no alpha) | Optional |
| Small promo tile | `store/promo-small-440x280.png` | 440×280 px | 24-bit PNG (no alpha) | Recommended |
| Marquee promo tile | `store/promo-marquee-1400x560.png` | 1400×560 px | 24-bit PNG (no alpha) | Optional |

---

## 2. Privacy Practices Tab

### Single Purpose Description
```text
Hide YouTube Shorts elements across configurable sections of YouTube (desktop and mobile).
```

### Permission Justifications

#### `storage`
```text
Used exclusively via chrome.storage.local to save and restore the user's toggle preferences indicating which YouTube sections should hide Shorts.
```

#### Host access (`https://www.youtube.com/*`, `https://m.youtube.com/*`)
```text
Content scripts run only on www.youtube.com and m.youtube.com to detect YouTube Shorts shelves, cards, search filters, channel tabs, and menu items in the DOM and hide them using CSS according to the user's local settings.
```

### Remote Code
- Select: **No, I am not using remote code.**

### Data Usage
- Leave **all** data collection checkboxes **unchecked** (the extension collects no user data).
- Check all three required certification checkboxes:
  - I do not sell or transfer user data to third parties, outside of the approved use cases.
  - I do not use or transfer user data for purposes that are unrelated to my item's single purpose.
  - I do not use or transfer user data to determine creditworthiness or for lending purposes.

### Privacy Policy URL
- Host `PRIVACY.md` in a public repository (e.g., `https://github.com/<owner>/<repo>/blob/main/PRIVACY.md` or GitHub Pages) and paste that URL in the **Privacy policy** field.

---

## 3. Pre-Submission Checklist

1. **Run automated tests:**
   ```bash
   python3 tests/run_fixtures.py
   ```
2. **Build and validate the release `.zip`:**
   ```bash
   python3 scripts/build_release.py
   ```
   This outputs `dist/i-hate-youtube-shorts-<version>.zip` containing only runtime extension files.
3. **Manual smoke test from the built package:**
   - Extract `dist/i-hate-youtube-shorts-<version>.zip` to a temporary directory.
   - Load it via `chrome://extensions` → **Load unpacked**.
   - Test popup toggles on Home, Subscriptions, Search, Watch, Channel, and Sidebar on `www.youtube.com` and `m.youtube.com`.
   - Confirm no errors appear in `chrome://extensions` or DevTools Console.
4. **Developer Dashboard setup:**
   - Upload `dist/i-hate-youtube-shorts-<version>.zip` under **Package**.
   - Fill in **Store listing** fields and upload images from `store/`.
   - Fill in **Privacy practices** using Section 2 above.
   - Verify your contact email under **Account** (required before submission).
   - Review **Distribution** (visibility: Public, regions: All regions, pricing: Free).
5. **Submit for review.**

### Review Notes
- **Trademark / Brand awareness:** The extension name ("I hate YouTube Shorts") and icon reference YouTube Shorts to clearly describe the tool's purpose. The detailed description includes a clear non-affiliation disclaimer. If Chrome Web Store reviewers request a name adjustment for trademark compliance, consider renaming to `"Hide Shorts for YouTube"`.

#!/usr/bin/env python3
"""Lightweight local Chromium fixture tests for I hate YouTube Shorts.

Uses only Python 3 stdlib and a local Chromium binary. Serves the actual
extension source files over 127.0.0.1 with mocked chrome.storage APIs.
"""

import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.parse

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def find_chromium():
    env_bin = os.environ.get("CHROME_BIN")
    if env_bin:
        return env_bin
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError("No Chromium/Chrome binary found. Set CHROME_BIN to override.")


COMMON_HELPERS = r"""
function isHidden(el) {
  return Boolean(el && el.hasAttribute('data-ihys-shorts') && getComputedStyle(el).display === 'none');
}

function isVisible(el) {
  return Boolean(el && !el.hasAttribute('data-ihys-shorts') && getComputedStyle(el).display !== 'none');
}

function assert(cond, msg) {
  if (!cond) throw new Error(msg);
}

function createStorageMock(initialSettings) {
  let stored = initialSettings ? structuredClone(initialSettings) : undefined;
  const listeners = [];
  return {
    getStored() { return stored; },
    chrome: {
      storage: {
        local: {
          async get(keys) {
            if (stored === undefined) return {};
            return { settings: structuredClone(stored) };
          },
          async set(obj) {
            const oldValue = stored ? structuredClone(stored) : undefined;
            stored = obj.settings ? structuredClone(obj.settings) : undefined;
            const changes = { settings: { oldValue, newValue: stored ? structuredClone(stored) : undefined } };
            listeners.forEach((fn) => fn(changes, 'local'));
          }
        },
        onChanged: {
          addListener(fn) { listeners.push(fn); }
        }
      }
    },
    emitSettings(newSettings) {
      const oldValue = stored ? structuredClone(stored) : undefined;
      stored = newSettings ? structuredClone(newSettings) : undefined;
      const changes = { settings: { oldValue, newValue: stored ? structuredClone(stored) : undefined } };
      listeners.forEach((fn) => fn(changes, 'local'));
    }
  };
}

function report(port, name, payload) {
  return fetch(`http://127.0.0.1:${port}/report`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, ...payload })
  });
}
"""


def content_page(port, name, base_href, initial_path, body_html, test_js):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<base href="{base_href}">
<link rel="stylesheet" href="http://127.0.0.1:{port}/content.css">
</head>
<body>
{body_html}
<script>
const __PORT__ = {port};
const __TEST_NAME__ = {json.dumps(name)};
const __ORIG_RAF__ = window.requestAnimationFrame.bind(window);
function nextFrames(count = 2) {{
  return new Promise((resolve) => {{
    let left = count;
    function step() {{
      left -= 1;
      if (left <= 0) resolve();
      else __ORIG_RAF__(step);
    }}
    __ORIG_RAF__(step);
  }});
}}
{COMMON_HELPERS}
history.replaceState(null, '', location.origin + {json.dumps(initial_path)});
window.__metrics = {{ fullScans: 0, contentScans: 0, rafCalls: 0 }};
const __origDocQsa = Document.prototype.querySelectorAll;
Document.prototype.querySelectorAll = function(sel) {{
  if (sel === '[data-ihys-shorts]') window.__metrics.fullScans += 1;
  if (typeof sel === 'string' && sel.includes('a[href*="/shorts/"]')) window.__metrics.contentScans += 1;
  return __origDocQsa.call(this, sel);
}};
const __origElQsa = Element.prototype.querySelectorAll;
Element.prototype.querySelectorAll = function(sel) {{
  if (typeof sel === 'string' && sel.includes('a[href*="/shorts/"]')) window.__metrics.contentScans += 1;
  return __origElQsa.call(this, sel);
}};
window.requestAnimationFrame = function(cb) {{
  window.__metrics.rafCalls += 1;
  return __ORIG_RAF__(cb);
}};
const __mock = createStorageMock();
window.chrome = __mock.chrome;
</script>
<script src="http://127.0.0.1:{port}/content.js"></script>
<script>
(async () => {{
  const metrics = {{}};
  try {{
    await nextFrames(3);
    {test_js}
    await report(__PORT__, __TEST_NAME__, {{ ok: true, metrics }});
  }} catch (err) {{
    await report(__PORT__, __TEST_NAME__, {{ ok: false, error: err && err.stack ? err.stack : String(err), metrics }});
  }}
}})();
</script>
</body>
</html>
"""


def popup_page(port, name, script_js):
    with open(os.path.join(REPO_ROOT, "popup.html"), "r", encoding="utf-8") as f:
        raw = f.read()
    # Inject test harness before popup.js while preserving exact initial popup.html markup.
    harness = f"""<script>
const __PORT__ = {port};
const __TEST_NAME__ = {json.dumps(name)};
{COMMON_HELPERS}
{script_js}
</script>
<script src="http://127.0.0.1:{port}/popup.js"></script>
<script>
(async () => {{
  try {{
    await window.__runPopupTest();
    await report(__PORT__, __TEST_NAME__, {{ ok: true }});
  }} catch (err) {{
    await report(__PORT__, __TEST_NAME__, {{ ok: false, error: err && err.stack ? err.stack : String(err) }});
  }}
}})();
</script>"""
    marker = '<script src="popup.js"></script>'
    if marker not in raw:
        raise RuntimeError("Expected popup.js script tag in popup.html")
    return raw.replace(marker, harness)


def build_fixtures(port):
    fixtures = {}

    # 1. Desktop content, mixed/generic vs Shorts-only shelves, sidebar, recycling
    fixtures["desktop_shelves_and_content"] = content_page(
        port,
        "desktop_shelves_and_content",
        "https://www.youtube.com/",
        "/",
        """
        <ytd-guide-entry-renderer id="guide-shorts" aria-label="Shorts"><a href="/shorts" title="Shorts">Shorts</a></ytd-guide-entry-renderer>
        <ytd-mini-guide-entry-renderer id="mini-shorts"><a href="/shorts" title="Shorts">Shorts</a></ytd-mini-guide-entry-renderer>
        <ytd-guide-entry-renderer id="guide-home" aria-label="Home"><a href="/" title="Home">Home</a></ytd-guide-entry-renderer>
        <ytd-page-manager>
          <ytd-rich-item-renderer id="standalone-short"><a id="standalone-link" href="/shorts/abc123">Short</a></ytd-rich-item-renderer>
          <ytd-rich-item-renderer id="regular-video"><a href="/watch?v=reg123">Regular</a></ytd-rich-item-renderer>
          <ytd-rich-item-renderer id="external-short"><a href="https://example.com/shorts/ext">External</a></ytd-rich-item-renderer>

          <grid-shelf-view-model id="mixed-grid-lockup">
            <ytm-shorts-lockup-view-model-v2 id="mixed-short-v2"><a href="/shorts/m1">Mixed Short</a></ytm-shorts-lockup-view-model-v2>
            <yt-lockup-view-model id="mixed-reg-1"><a href="/watch?v=r1">Mixed Regular 1</a></yt-lockup-view-model>
          </grid-shelf-view-model>

          <grid-shelf-view-model id="mixed-grid-generic">
            <yt-lockup-view-model id="mixed-short-generic"><a href="/shorts/m2">Short in generic lockup</a></yt-lockup-view-model>
            <yt-lockup-view-model id="mixed-reg-2"><a href="/watch?v=r2">Mixed Regular 2</a></yt-lockup-view-model>
          </grid-shelf-view-model>

          <grid-shelf-view-model id="single-generic-grid">
            <yt-lockup-view-model id="single-generic-short"><a href="/shorts/m3">Single generic short</a></yt-lockup-view-model>
          </grid-shelf-view-model>

          <ytd-rich-section-renderer id="shorts-only-grid-section">
            <grid-shelf-view-model id="shorts-only-grid">
              <div class="header">Shorts</div>
              <ytm-shorts-lockup-view-model-v2 id="only-short-1"><a href="/shorts/o1">Only 1</a></ytm-shorts-lockup-view-model-v2>
              <ytm-shorts-lockup-view-model-v2 id="only-short-2"><a href="/shorts/o2">Only 2</a></ytm-shorts-lockup-view-model-v2>
            </grid-shelf-view-model>
          </ytd-rich-section-renderer>

          <grid-shelf-view-model id="explicit-attr-grid" is-shorts>
            <yt-lockup-view-model><a href="/shorts/o3">Attr Short</a></yt-lockup-view-model>
          </grid-shelf-view-model>

          <ytd-rich-section-renderer id="reel-section">
            <ytd-reel-shelf-renderer id="reel-shelf"><a href="/shorts/r1">Reel</a></ytd-reel-shelf-renderer>
          </ytd-rich-section-renderer>

          <ytd-rich-section-renderer id="rich-shorts-section">
            <ytd-rich-shelf-renderer id="rich-shorts-shelf" is-shorts><a href="/shorts/r2">Rich</a></ytd-rich-shelf-renderer>
          </ytd-rich-section-renderer>
        </ytd-page-manager>
        """,
        """
        assert(isHidden(document.getElementById('guide-shorts')), 'guide-shorts should be hidden');
        assert(isHidden(document.getElementById('mini-shorts')), 'mini-shorts should be hidden');
        assert(isVisible(document.getElementById('guide-home')), 'guide-home should stay visible');

        assert(isHidden(document.getElementById('standalone-short')), 'standalone-short should be hidden');
        assert(isVisible(document.getElementById('regular-video')), 'regular-video should stay visible');
        assert(isVisible(document.getElementById('external-short')), 'external /shorts/ link should stay visible');

        // Mixed grid-shelf-view-model with Shorts lockup + regular video
        assert(isVisible(document.getElementById('mixed-grid-lockup')), 'mixed-grid-lockup shelf must stay visible');
        assert(isHidden(document.getElementById('mixed-short-v2')), 'mixed-short-v2 card must be hidden');
        assert(isVisible(document.getElementById('mixed-reg-1')), 'mixed-reg-1 regular video must stay visible');

        // Mixed grid-shelf-view-model with generic yt-lockup-view-model cards
        assert(isVisible(document.getElementById('mixed-grid-generic')), 'mixed-grid-generic shelf must stay visible');
        assert(isHidden(document.getElementById('mixed-short-generic')), 'mixed-short-generic card must be hidden');
        assert(isVisible(document.getElementById('mixed-reg-2')), 'mixed-reg-2 regular video must stay visible');

        // Generic grid-shelf-view-model without is-shorts or Shorts lockups
        assert(isVisible(document.getElementById('single-generic-grid')), 'single-generic-grid shelf must stay visible');
        assert(isHidden(document.getElementById('single-generic-short')), 'single-generic-short card must be hidden');

        // Explicitly Shorts-only shelves
        assert(isHidden(document.getElementById('shorts-only-grid-section')), 'shorts-only-grid-section must be hidden');
        assert(isHidden(document.getElementById('explicit-attr-grid')), 'explicit-attr-grid must be hidden');
        assert(isHidden(document.getElementById('reel-section')), 'reel-section must be hidden');
        assert(isHidden(document.getElementById('rich-shorts-section')), 'rich-shorts-section must be hidden');

        // Dynamic transition: adding a regular video to shorts-only-grid turns it mixed and restores shelf
        const addedRegular = document.createElement('yt-lockup-view-model');
        addedRegular.id = 'added-regular';
        addedRegular.innerHTML = '<a href="/watch?v=dyn1">Dynamic Regular</a>';
        document.getElementById('shorts-only-grid').appendChild(addedRegular);
        await nextFrames(3);
        assert(isVisible(document.getElementById('shorts-only-grid-section')), 'section must restore when shelf becomes mixed');
        assert(isVisible(document.getElementById('shorts-only-grid')), 'grid shelf must restore when regular video arrives');
        assert(isVisible(addedRegular), 'added regular video must be visible');
        assert(isHidden(document.getElementById('only-short-1')), 'short lockup 1 must remain hidden');
        assert(isHidden(document.getElementById('only-short-2')), 'short lockup 2 must remain hidden');

        // Removing the regular video turns it back to Shorts-only
        addedRegular.remove();
        await nextFrames(3);
        assert(isHidden(document.getElementById('shorts-only-grid-section')), 'section must re-hide when shelf is Shorts-only again');

        // Recycled card: changing href from /shorts/ to /watch restores card
        document.getElementById('standalone-link').setAttribute('href', '/watch?v=recycled');
        await nextFrames(3);
        assert(isVisible(document.getElementById('standalone-short')), 'recycled card must be restored');
        """
    )

    # 2. Mobile YouTube (m.youtube.com): shelves, mixed grid, pivot bar, channel tabs, SPA nav
    fixtures["mobile_content_and_spa"] = content_page(
        port,
        "mobile_content_and_spa",
        "https://m.youtube.com/",
        "/@creator",
        """
        <ytm-pivot-bar-item-renderer id="pivot-shorts">
          <div class="pivot-bar-item-tab pivot-shorts">Shorts</div>
        </ytm-pivot-bar-item-renderer>
        <ytm-pivot-bar-item-renderer id="pivot-home">
          <div class="pivot-bar-item-tab pivot-w2w">Home</div>
        </ytm-pivot-bar-item-renderer>

        <ytm-single-column-browse-results-renderer>
          <div role="tablist">
            <div role="tab" id="m-tab-videos">Videos</div>
            <div role="tab" id="m-tab-shorts-en">Shorts</div>
            <div role="tab" id="m-tab-shorts-loc"><a href="/@creator/shorts">Короткие видео</a></div>
          </div>
        </ytm-single-column-browse-results-renderer>

        <ytm-rich-section-renderer id="m-reel-section">
          <ytm-reel-shelf-renderer id="m-reel-shelf"><a href="/shorts/ms1">Mobile Reel</a></ytm-reel-shelf-renderer>
        </ytm-rich-section-renderer>

        <ytm-rich-item-renderer id="m-item-shorts" class="is-shorts"><div>Mobile Short</div></ytm-rich-item-renderer>
        <ytm-video-with-context-renderer id="m-video-short"><a href="/shorts/ms2">Short Video</a></ytm-video-with-context-renderer>
        <ytm-video-with-context-renderer id="m-video-reg"><a href="/watch?v=mv1">Regular Mobile Video</a></ytm-video-with-context-renderer>

        <grid-shelf-view-model id="m-mixed-grid">
          <ytm-shorts-lockup-view-model id="m-mixed-short"><a href="/shorts/ms3">Mobile Mixed Short</a></ytm-shorts-lockup-view-model>
          <ytm-video-with-context-renderer id="m-mixed-reg"><a href="/watch?v=mv2">Mobile Mixed Reg</a></ytm-video-with-context-renderer>
        </grid-shelf-view-model>

        <ytm-shorts id="m-shorts-player">
          <ytm-shorts-lockup-view-model id="m-player-item"><a href="/shorts/active">Player Short</a></ytm-shorts-lockup-view-model>
        </ytm-shorts>
        """,
        """
        assert(isHidden(document.getElementById('pivot-shorts')), 'mobile pivot-shorts must be hidden');
        assert(isVisible(document.getElementById('pivot-home')), 'mobile pivot-home must stay visible');
        assert(isVisible(document.getElementById('m-tab-videos')), 'mobile Videos tab must stay visible');
        assert(isHidden(document.getElementById('m-tab-shorts-en')), 'mobile English Shorts tab must be hidden');
        assert(isHidden(document.getElementById('m-tab-shorts-loc')), 'mobile localized Shorts tab link must be hidden');

        assert(isHidden(document.getElementById('m-reel-section')), 'mobile reel section must be hidden');
        assert(isHidden(document.getElementById('m-item-shorts')), 'mobile .is-shorts item must be hidden');
        assert(isHidden(document.getElementById('m-video-short')), 'mobile short video must be hidden');
        assert(isVisible(document.getElementById('m-video-reg')), 'mobile regular video must stay visible');
        assert(isVisible(document.getElementById('m-mixed-grid')), 'mobile mixed grid shelf must stay visible');
        assert(isHidden(document.getElementById('m-mixed-short')), 'mobile mixed short card must be hidden');
        assert(isVisible(document.getElementById('m-mixed-reg')), 'mobile mixed regular card must stay visible');
        assert(isVisible(document.getElementById('m-player-item')), 'item inside ytm-shorts player must not be hidden');

        // Mobile SPA nav to /shorts/ restores content items, keeps pivot hidden
        history.pushState(null, '', location.origin + '/shorts/active');
        window.dispatchEvent(new Event('state-navigateend'));
        await nextFrames(3);
        assert(isVisible(document.getElementById('m-reel-section')), 'mobile reel section must restore on /shorts/');
        assert(isVisible(document.getElementById('m-mixed-short')), 'mobile mixed short must restore on /shorts/');
        assert(isHidden(document.getElementById('pivot-shorts')), 'mobile pivot-shorts stays hidden on /shorts/');

        // Back to home via popstate re-hides
        history.pushState(null, '', location.origin + '/');
        window.dispatchEvent(new Event('popstate'));
        await nextFrames(3);
        assert(isHidden(document.getElementById('m-reel-section')), 'mobile reel section must re-hide on /');
        assert(isHidden(document.getElementById('m-mixed-short')), 'mobile mixed short must re-hide on /');
        assert(isVisible(document.getElementById('m-mixed-grid')), 'mobile mixed grid stays visible on /');
        """
    )

    # 3. Localized search filters + negatives + combined sp
    fixtures["localized_search_filters"] = content_page(
        port,
        "localized_search_filters",
        "https://www.youtube.com/",
        "/results?search_query=cats",
        """
        <div id="filters"></div>
        """,
        """
        const filters = document.getElementById('filters');

        // Scenario A: unfiltered search (/results?search_query=cats)
        filters.innerHTML = `
          <ytd-search-filter-renderer id="f-ru-unselected">
            <a href="/results?search_query=cats&sp=EgIQCQ%3D%3D">Короткие видео</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="f-ja-double-enc">
            <a href="/results?search_query=cats&sp=EgIQCQ%253D%253D">ショート</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="f-en-fallback">
            <a href="/results?search_query=cats">Shorts</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="f-video">
            <a href="/results?search_query=cats&sp=EgIQAQ%3D%3D">Видео</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="f-ext-neg">
            <a href="https://example.com/results?search_query=cats&sp=EgIQCQ%3D%3D">External</a>
          </ytd-search-filter-renderer>
        `;
        await nextFrames(3);
        assert(isHidden(document.getElementById('f-ru-unselected')), 'unselected RU Shorts filter must be hidden');
        assert(isHidden(document.getElementById('f-ja-double-enc')), 'unselected JA double-encoded Shorts filter must be hidden');
        assert(isHidden(document.getElementById('f-en-fallback')), 'English Shorts fallback must be hidden');
        assert(isVisible(document.getElementById('f-video')), 'Video filter must stay visible');
        assert(isVisible(document.getElementById('f-ext-neg')), 'External domain filter must stay visible');

        // Scenario B: active Shorts filter (/results?search_query=cats&sp=EgIQCQ%253D%253D double-encoded)
        history.pushState(null, '', location.origin + '/results?search_query=cats&sp=EgIQCQ%253D%253D');
        filters.innerHTML = `
          <ytd-search-filter-renderer id="b-ru-selected" selected>
            <a href="/results?search_query=cats">Короткие видео</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="b-ja-aria">
            <a aria-selected="true" href="/results?search_query=cats">ショート</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="b-dismiss-visible">
            <a href="/results?search_query=cats">Cortos<yt-icon id="dismiss-icon">x</yt-icon></a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="b-dismiss-hidden-attr">
            <a href="/results?search_query=cats">Скрытый<yt-icon id="dismiss-icon" hidden>x</yt-icon></a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="b-dismiss-hidden-css">
            <a href="/results?search_query=cats">Невыбранный<yt-icon id="dismiss-icon" style="display:none">x</yt-icon></a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="b-unselected-clear">
            <a href="/results?search_query=cats">Обычный фильтр</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="b-video-unselected">
            <a href="/results?search_query=cats&sp=EgIQAQ%3D%3D">Видео</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="b-today-preserves-shorts">
            <a href="/results?search_query=cats&sp=EgQIAhAJ">Сегодня</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="b-sort-relevance-selected" selected>
            <a href="/results?search_query=cats&sp=EgIQCQ%3D%3D">По релевантности</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="b-other-query" selected>
            <a href="/results?search_query=dogs">Другой запрос</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="b-selected-other-sp" selected>
            <a href="/results?search_query=cats&sp=EgIQAQ%3D%3D">Видео</a>
          </ytd-search-filter-renderer>
        `;
        document.dispatchEvent(new Event('yt-navigate-finish'));
        await nextFrames(3);
        assert(isHidden(document.getElementById('b-ru-selected')), 'selected RU Shorts filter clearing sp must be hidden');
        assert(isHidden(document.getElementById('b-ja-aria')), 'aria-selected JA Shorts filter clearing sp must be hidden');
        assert(isHidden(document.getElementById('b-dismiss-visible')), 'visible dismiss-icon Shorts filter clearing sp must be hidden');
        assert(isVisible(document.getElementById('b-dismiss-hidden-attr')), 'hidden-attr dismiss-icon filter must stay visible');
        assert(isVisible(document.getElementById('b-dismiss-hidden-css')), 'display:none dismiss-icon filter must stay visible');
        assert(isVisible(document.getElementById('b-unselected-clear')), 'unselected filter with clear link must stay visible');
        assert(isVisible(document.getElementById('b-video-unselected')), 'unselected Video filter must stay visible');
        assert(isVisible(document.getElementById('b-today-preserves-shorts')), 'unselected Today (+Shorts) filter must stay visible');
        assert(isVisible(document.getElementById('b-sort-relevance-selected')), 'selected Relevance filter keeping Shorts sp must stay visible');
        assert(isVisible(document.getElementById('b-other-query')), 'selected filter for different search_query must stay visible');
        assert(isVisible(document.getElementById('b-selected-other-sp')), 'selected filter with non-empty non-Shorts sp must stay visible on exact Shorts sp');

        // In-place selected attribute mutation without navigation event
        const dynSel = document.getElementById('b-unselected-clear');
        dynSel.setAttribute('selected', '');
        await nextFrames(3);
        assert(isHidden(dynSel), 'toggling selected attr in place on clear-link filter must hide it');
        dynSel.removeAttribute('selected');
        await nextFrames(3);
        assert(isVisible(dynSel), 'removing selected attr in place must restore it');

        dynSel.classList.add('selected');
        await nextFrames(3);
        assert(isHidden(dynSel), 'adding selected class in place must hide the filter');
        dynSel.classList.remove('selected');
        await nextFrames(3);
        assert(isVisible(dynSel), 'removing selected class in place must restore the filter');

        const dismiss = document.querySelector('#b-dismiss-hidden-attr yt-icon');
        dismiss.hidden = false;
        await nextFrames(3);
        assert(isHidden(dismiss.closest('ytd-search-filter-renderer')), 'showing the dismiss icon must hide the filter');
        dismiss.hidden = true;
        await nextFrames(3);
        assert(isVisible(dismiss.closest('ytd-search-filter-renderer')), 'hiding the dismiss icon must restore the filter');

        // Scenario C: combined Today + Shorts active (/results?search_query=cats&sp=EgQIAhAJ)
        history.pushState(null, '', location.origin + '/results?search_query=cats&sp=EgQIAhAJ');
        filters.innerHTML = `
          <ytd-search-filter-renderer id="c-ru-shorts-selected" selected>
            <a href="/results?search_query=cats&sp=EgIIAg%3D%3D">Короткие видео</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="c-ru-today-selected" selected>
            <a href="/results?search_query=cats&sp=EgIQCQ%3D%3D">Сегодня</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="c-ru-video-unselected">
            <a href="/results?search_query=cats&sp=EgQIAhAB">Видео</a>
          </ytd-search-filter-renderer>
        `;
        document.dispatchEvent(new Event('yt-navigate-finish'));
        await nextFrames(3);
        assert(isHidden(document.getElementById('c-ru-shorts-selected')), 'selected Shorts filter clearing Shorts from combined sp must be hidden');
        assert(isVisible(document.getElementById('c-ru-today-selected')), 'selected Today filter keeping Shorts must stay visible');
        assert(isVisible(document.getElementById('c-ru-video-unselected')), 'unselected Video filter must stay visible');

        // Scenario D: Today ONLY active (/results?search_query=cats&sp=EgIIAg%3D%3D)
        history.pushState(null, '', location.origin + '/results?search_query=cats&sp=EgIIAg%3D%3D');
        filters.innerHTML = `
          <ytd-search-filter-renderer id="d-ru-today-selected" selected>
            <a href="/results?search_query=cats">Сегодня</a>
          </ytd-search-filter-renderer>
          <ytd-search-filter-renderer id="d-ru-shorts-unselected">
            <a href="/results?search_query=cats&sp=EgQIAhAJ">Короткие видео</a>
          </ytd-search-filter-renderer>
        `;
        document.dispatchEvent(new Event('yt-navigate-finish'));
        await nextFrames(3);
        assert(isVisible(document.getElementById('d-ru-today-selected')), 'selected Today filter when Shorts not active must stay visible');
        assert(isHidden(document.getElementById('d-ru-shorts-unselected')), 'unselected Shorts filter adding Shorts to Today must be hidden');
        """
    )

    # 4. SPA and settings restoration
    fixtures["spa_and_settings_restoration"] = content_page(
        port,
        "spa_and_settings_restoration",
        "https://www.youtube.com/",
        "/",
        """
        <ytd-guide-entry-renderer id="sidebar-shorts" aria-label="Shorts"><a href="/shorts">Shorts</a></ytd-guide-entry-renderer>
        <ytd-page-manager>
          <ytd-rich-item-renderer id="home-short"><a href="/shorts/h1">Home Short</a></ytd-rich-item-renderer>
          <yt-tab-shape id="ch-tab-shorts" tab-title="Shorts">Shorts</yt-tab-shape>
          <yt-tab-shape id="ch-tab-videos" tab-title="Videos">Videos</yt-tab-shape>
          <ytd-shorts id="player"><ytm-shorts-lockup-view-model-v2 id="player-short"><a href="/shorts/p1">Player</a></ytm-shorts-lockup-view-model-v2></ytd-shorts>
        </ytd-page-manager>
        """,
        """
        assert(isHidden(document.getElementById('home-short')), 'home-short initially hidden');
        assert(isHidden(document.getElementById('sidebar-shorts')), 'sidebar-shorts initially hidden');
        assert(isVisible(document.getElementById('player-short')), 'player-short inside ytd-shorts visible');

        // Disable home setting -> home-short restored, sidebar stays hidden
        __mock.emitSettings({ shorts: { home: false, sidebar: true, channel: true } });
        await nextFrames(3);
        assert(isVisible(document.getElementById('home-short')), 'home-short restored when home=false');
        assert(isHidden(document.getElementById('sidebar-shorts')), 'sidebar-shorts stays hidden');

        // Disable sidebar setting -> sidebar restored
        __mock.emitSettings({ shorts: { home: false, sidebar: false, channel: true } });
        await nextFrames(3);
        assert(isVisible(document.getElementById('sidebar-shorts')), 'sidebar-shorts restored when sidebar=false');

        // Re-enable all
        __mock.emitSettings({ shorts: { home: true, sidebar: true, channel: true } });
        await nextFrames(3);
        assert(isHidden(document.getElementById('home-short')), 'home-short re-hidden');
        assert(isHidden(document.getElementById('sidebar-shorts')), 'sidebar-shorts re-hidden');

        // SPA navigate to /shorts/ -> content restored
        history.pushState(null, '', location.origin + '/shorts/p1');
        document.dispatchEvent(new Event('yt-navigate-finish'));
        await nextFrames(3);
        assert(isVisible(document.getElementById('home-short')), 'home-short restored on /shorts/');
        assert(isHidden(document.getElementById('sidebar-shorts')), 'sidebar-shorts stays hidden on /shorts/');

        // SPA navigate via popstate to /@creator -> channel tab hidden, then restored when channel=false
        history.pushState(null, '', location.origin + '/@creator');
        window.dispatchEvent(new Event('popstate'));
        await nextFrames(3);
        assert(isHidden(document.getElementById('ch-tab-shorts')), 'channel Shorts tab hidden on /@creator');
        assert(isVisible(document.getElementById('ch-tab-videos')), 'channel Videos tab visible');

        __mock.emitSettings({ shorts: { home: true, sidebar: true, channel: false } });
        await nextFrames(3);
        assert(isVisible(document.getElementById('ch-tab-shorts')), 'channel Shorts tab restored when channel=false');
        """
    )

    # 5. MutationObserver scan bounding & meaningful mutation preservation
    fixtures["mutation_scan_bounding"] = content_page(
        port,
        "mutation_scan_bounding",
        "https://www.youtube.com/",
        "/",
        """
        <div id="app-shell">
          <ytd-page-manager id="pm-1">
            <ytd-rich-item-renderer id="init-short"><a href="/shorts/init1">Init Short</a></ytd-rich-item-renderer>
            <div id="unrelated-host">
              <button id="player-btn" aria-label="Play" title="Play (k)">Play</button>
              <a id="regular-link" href="/watch?v=1" title="Video 1">Video 1</a>
            </div>
          </ytd-page-manager>
        </div>
        """,
        """
        assert(isHidden(document.getElementById('init-short')), 'init-short hidden on startup');
        const initial = { ...window.__metrics };

        const host = document.getElementById('unrelated-host');
        const btn = document.getElementById('player-btn');
        const regLink = document.getElementById('regular-link');

        // Batch 1: unrelated caption insertion
        const cap = document.createElement('div');
        cap.textContent = 'Subtitle line 1';
        host.appendChild(cap);
        await nextFrames(2);

        // Batch 2: unrelated aria-label, title, and regular href attribute changes
        btn.setAttribute('aria-label', 'Pause 0:15');
        btn.setAttribute('title', 'Pause (k)');
        btn.classList.add('playing');
        regLink.setAttribute('href', '/watch?v=2');
        regLink.setAttribute('title', 'Video 2');
        await nextFrames(2);

        // Batch 3: unrelated regular video card insertion + unrelated removal
        const regCard = document.createElement('ytd-rich-item-renderer');
        regCard.innerHTML = '<a href="/watch?v=3">Video 3</a>';
        document.getElementById('pm-1').appendChild(regCard);
        cap.remove();
        await nextFrames(2);

        const afterUnrelated = { ...window.__metrics };
        const unrelatedDelta = {
          fullScans: afterUnrelated.fullScans - initial.fullScans,
          contentScans: afterUnrelated.contentScans - initial.contentScans,
          rafCalls: afterUnrelated.rafCalls - initial.rafCalls,
        };
        metrics.initial = initial;
        metrics.unrelatedDelta = unrelatedDelta;

        assert(unrelatedDelta.fullScans === 0, `expected 0 fullScans for unrelated batches, got ${unrelatedDelta.fullScans}`);
        assert(unrelatedDelta.contentScans === 0, `expected 0 contentScans for unrelated batches, got ${unrelatedDelta.contentScans}`);
        assert(unrelatedDelta.rafCalls === 0, `expected 0 rafCalls for unrelated batches, got ${unrelatedDelta.rafCalls}`);

        // Meaningful mutation 1: insert new Short card
        const dynShort = document.createElement('ytd-rich-item-renderer');
        dynShort.id = 'dyn-short';
        dynShort.innerHTML = '<a href="/shorts/dyn1">Dynamic Short</a>';
        document.getElementById('pm-1').appendChild(dynShort);
        await nextFrames(3);
        assert(isHidden(dynShort), 'dynamically inserted Short must be hidden');

        // Meaningful mutation 2: insert sidebar Shorts menu entry
        const menu = document.createElement('ytd-guide-entry-renderer');
        menu.id = 'dyn-menu';
        menu.setAttribute('aria-label', 'Shorts');
        document.body.appendChild(menu);
        await nextFrames(3);
        assert(isHidden(menu), 'dynamically inserted menu entry must be hidden');

        // Meaningful mutation 3: channel tab attribute mutation
        history.pushState(null, '', location.origin + '/@creator');
        document.dispatchEvent(new Event('yt-navigate-finish'));
        await nextFrames(2);
        const tab = document.createElement('yt-tab-shape');
        tab.setAttribute('tab-title', 'Videos');
        document.getElementById('pm-1').appendChild(tab);
        await nextFrames(2);
        assert(isVisible(tab), 'Videos tab starts visible');
        tab.setAttribute('tab-title', 'Shorts');
        await nextFrames(3);
        assert(isHidden(tab), 'tab mutated to tab-title="Shorts" must be hidden');

        // Meaningful mutation 4: root replacement (ytd-page-manager replaced) and removal fallback
        history.pushState(null, '', location.origin + '/');
        const oldPm = document.getElementById('pm-1');
        const newPm = document.createElement('ytd-page-manager');
        newPm.id = 'pm-2';
        newPm.innerHTML = '<ytd-rich-item-renderer id="replaced-short"><a href="/shorts/rep1">Replaced</a></ytd-rich-item-renderer>';
        oldPm.replaceWith(newPm);
        await nextFrames(3);
        assert(isHidden(document.getElementById('replaced-short')), 'Short inside replaced ytd-page-manager must be hidden');

        // Removing ytd-page-manager falls back to document root
        const outerShort = document.createElement('ytd-rich-item-renderer');
        outerShort.id = 'outer-short';
        outerShort.innerHTML = '<a href="/shorts/out1">Outer</a>';
        document.body.appendChild(outerShort);
        await nextFrames(2);
        assert(isVisible(outerShort), 'Short outside ytd-page-manager stays untouched while ytd-page-manager exists');
        newPm.remove();
        await nextFrames(3);
        assert(isHidden(outerShort), 'removing ytd-page-manager triggers scan against document root');

        const afterMeaningful = { ...window.__metrics };
        metrics.meaningfulDelta = {
          fullScans: afterMeaningful.fullScans - afterUnrelated.fullScans,
          contentScans: afterMeaningful.contentScans - afterUnrelated.contentScans,
          rafCalls: afterMeaningful.rafCalls - afterUnrelated.rafCalls,
        };
        assert(metrics.meaningfulDelta.fullScans > 0, 'meaningful mutations must still trigger scans');
        """
    )

    # 6. Popup initialization race, Everywhere, rapid clicks, write failure rollback
    fixtures["popup_race_and_writes"] = popup_page(
        port,
        "popup_race_and_writes",
        """
        let resolveGet;
        const getPromise = new Promise((r) => { resolveGet = r; });

        let inFlight = 0;
        let maxConcurrent = 0;
        let setCalls = [];
        let writeHooks = [];
        let stored = undefined;

        window.chrome = {
          storage: {
            local: {
              get() { return getPromise; },
              async set(obj) {
                inFlight += 1;
                if (inFlight > maxConcurrent) maxConcurrent = inFlight;
                const snap = structuredClone(obj);
                setCalls.push(snap);
                const hook = writeHooks.shift();
                try {
                  if (hook) await hook(snap);
                  stored = structuredClone(obj);
                } finally {
                  inFlight -= 1;
                }
              }
            }
          }
        };

        window.__runPopupTest = async () => {
          const allBox = document.getElementById('all');
          const boxes = [...document.querySelectorAll('input[data-key]')];
          const statusEl = document.getElementById('status');
          const subsBox = document.querySelector('input[data-key="subs"]');
          const homeBox = document.querySelector('input[data-key="home"]');
          const searchBox = document.querySelector('input[data-key="search"]');
          const watchBox = document.querySelector('input[data-key="watch"]');

          // 1. All controls must be disabled in initial markup before async get resolves
          assert(allBox.disabled, '#all must be disabled initially');
          assert(boxes.every((b) => b.disabled), 'all option checkboxes must be disabled initially');

          // Early click and synthetic change before load completes must NOT save
          subsBox.click();
          allBox.click();
          subsBox.dispatchEvent(new Event('change', { bubbles: true }));
          await Promise.resolve();
          assert(setCalls.length === 0, `early clicks must not call set(), got ${setCalls.length}`);

          // 2. Resolve initial storage read with empty object (defaults = all true)
          resolveGet({});
          await new Promise((r) => setTimeout(r, 20));
          assert(!allBox.disabled && boxes.every((b) => !b.disabled), 'controls must enable after load');
          assert(allBox.checked && !allBox.indeterminate, '#all must be checked by default');
          assert(boxes.every((b) => b.checked), 'all defaults must be true');
          assert(statusEl.hidden, 'status banner must stay hidden on clean load');

          // 3. Single click on subs preserves all 6 untouched defaults as true
          subsBox.click();
          await new Promise((r) => setTimeout(r, 20));
          assert(setCalls.length === 1, 'one write expected after subs click');
          assert(stored.settings.shorts.subs === false, 'subs must be false');
          for (const k of ['home', 'search', 'watch', 'channel', 'other', 'sidebar']) {
            assert(stored.settings.shorts[k] === true, `untouched key ${k} must remain true`);
          }
          assert(!allBox.checked && allBox.indeterminate, '#all must be indeterminate when partial');

          // 4. Everywhere behavior: toggle all on, then all off, then all on
          allBox.click();
          await new Promise((r) => setTimeout(r, 20));
          assert(allBox.checked && !allBox.indeterminate && boxes.every((b) => b.checked), 'Everywhere should check all');
          assert(Object.values(stored.settings.shorts).every(Boolean), 'storage should have all true');

          allBox.click();
          await new Promise((r) => setTimeout(r, 20));
          assert(!allBox.checked && !allBox.indeterminate && boxes.every((b) => !b.checked), 'Everywhere should uncheck all');
          assert(Object.values(stored.settings.shorts).every((v) => v === false), 'storage should have all false');

          allBox.click();
          await new Promise((r) => setTimeout(r, 20));
          assert(allBox.checked && boxes.every((b) => b.checked), 'Everywhere should re-check all');

          // 5. Rapid clicks while first write is delayed: serialized writes & consistent final state
          let releaseFirstWrite;
          writeHooks.push(() => new Promise((r) => { releaseFirstWrite = r; }));
          subsBox.click();   // subs -> false (starts write 1, blocked)
          homeBox.click();   // home -> false (queued)
          searchBox.click(); // search -> false (queued)
          subsBox.click();   // subs -> true (queued)
          await new Promise((r) => setTimeout(r, 20));
          assert(maxConcurrent === 1, `writes must be serialized, maxConcurrent=${maxConcurrent}`);
          releaseFirstWrite();
          await new Promise((r) => setTimeout(r, 30));
          assert(stored.settings.shorts.subs === true, 'final subs must be true');
          assert(stored.settings.shorts.home === false, 'final home must be false');
          assert(stored.settings.shorts.search === false, 'final search must be false');
          assert(stored.settings.shorts.watch === true, 'final watch must be true');
          assert(subsBox.checked && !homeBox.checked && !searchBox.checked && watchBox.checked, 'UI matches final stored state');
          assert(statusEl.hidden, 'status hidden after successful rapid clicks');

          // 6. Write failure surfaces error and restores UI to last saved state
          writeHooks.push(async () => { throw new Error('Simulated storage write failure'); });
          watchBox.click(); // attempts watch -> false
          await new Promise((r) => setTimeout(r, 30));
          assert(!statusEl.hidden && statusEl.textContent.length > 0, 'write failure must surface error message');
          assert(watchBox.checked === true, 'watch checkbox must revert to last persisted value');
          assert(stored.settings.shorts.watch === true, 'stored watch remains true');

          // Subsequent successful write clears error banner
          watchBox.click();
          await new Promise((r) => setTimeout(r, 30));
          assert(statusEl.hidden, 'successful write must clear error banner');
          assert(watchBox.checked === false && stored.settings.shorts.watch === false, 'subsequent write succeeds');
        };
        """
    )

    # 7. Popup read failure keeps controls disabled and surfaces error
    fixtures["popup_read_failure"] = popup_page(
        port,
        "popup_read_failure",
        """
        let setCalls = 0;
        window.chrome = {
          storage: {
            local: {
              async get() { throw new Error('Simulated storage read failure'); },
              async set() { setCalls += 1; }
            }
          }
        };

        window.__runPopupTest = async () => {
          await new Promise((r) => setTimeout(r, 30));
          const allBox = document.getElementById('all');
          const boxes = [...document.querySelectorAll('input[data-key]')];
          const statusEl = document.getElementById('status');

          assert(allBox.disabled && boxes.every((b) => b.disabled), 'controls must remain disabled after read failure');
          assert(!statusEl.hidden && statusEl.textContent.length > 0, 'read failure must surface error message');
          assert(setCalls === 0, 'read failure must never trigger storage writes');
        };
        """
    )

    # 8. Popup localization (Russian, Simplified Chinese, Traditional Chinese)
    for locale_dir, ui_lang, fail_mode in (
        ("ru", "ru", "save"),
        ("zh_CN", "zh-CN", "load"),
        ("zh_TW", "zh-TW", "save"),
    ):
        locale_path = os.path.join(REPO_ROOT, "_locales", locale_dir, "messages.json")
        with open(locale_path, "r", encoding="utf-8") as lf:
            locale_messages = json.load(lf)

        fixture_name = f"popup_i18n_{locale_dir.lower()}"
        if fail_mode == "load":
            storage_js = """
              async get() { throw new Error('Simulated load error'); },
              async set() {}
            """
            error_check_js = """
              await new Promise((r) => setTimeout(r, 30));
              const statusEl = document.getElementById('status');
              assert(!statusEl.hidden, 'localized load error banner must be visible');
              assert(statusEl.textContent === __MESSAGES__.errorLoadSettings.message,
                `expected localized load error, got ${statusEl.textContent}`);
            """
        else:
            storage_js = """
              async get() { return {}; },
              async set() { throw new Error('Simulated save error'); }
            """
            error_check_js = """
              await new Promise((r) => setTimeout(r, 30));
              document.querySelector('input[data-key="home"]').click();
              await new Promise((r) => setTimeout(r, 30));
              const statusEl = document.getElementById('status');
              assert(!statusEl.hidden, 'localized save error banner must be visible');
              assert(statusEl.textContent === __MESSAGES__.errorSaveSettings.message,
                `expected localized save error, got ${statusEl.textContent}`);
            """

        fixtures[fixture_name] = popup_page(
            port,
            fixture_name,
            f"""
            const __MESSAGES__ = {json.dumps(locale_messages, ensure_ascii=False)};
            window.chrome = {{
              i18n: {{
                getUILanguage() {{ return {json.dumps(ui_lang)}; }},
                getMessage(key) {{ return __MESSAGES__[key]?.message || ''; }}
              }},
              storage: {{
                local: {{
                  {storage_js}
                }}
              }}
            }};

            window.__runPopupTest = async () => {{
              assert(document.documentElement.lang === {json.dumps(ui_lang)},
                `expected html lang {ui_lang}, got ${{document.documentElement.lang}}`);
              assert(document.title === __MESSAGES__.extName.message,
                `expected localized title, got ${{document.title}}`);
              const nodes = [...document.querySelectorAll('[data-i18n]')];
              assert(nodes.length === 10, `expected 10 data-i18n elements, got ${{nodes.length}}`);
              for (const el of nodes) {{
                const key = el.dataset.i18n;
                const expected = __MESSAGES__[key]?.message;
                assert(expected && el.textContent === expected,
                  `mismatch for ${{key}}: expected ${{expected}}, got ${{el.textContent}}`);
              }}
              {error_check_js}
            }};
            """
        )

    return fixtures


def run_all():
    chromium = find_chromium()
    results = {}
    wait_event = threading.Event()
    current_result = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if path in ("/content.js", "/content.css", "/popup.js"):
                fpath = os.path.join(REPO_ROOT, path.lstrip("/"))
                ctype = "text/css" if path.endswith(".css") else "application/javascript"
                with open(fpath, "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.end_headers()
                self.wfile.write(body)
                return

            if path.startswith("/fixture/"):
                name = path[len("/fixture/"):]
                html = fixtures.get(name)
                if html is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                body = html.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)
                return

            self.send_response(404)
            self.end_headers()

        def do_POST(self):
            if self.path == "/report":
                length = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                current_result["data"] = data
                self.send_response(204)
                self.end_headers()
                wait_event.set()
                return
            self.send_response(404)
            self.end_headers()

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_port
    fixtures = build_fixtures(port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    failed = 0
    try:
        for name in fixtures:
            wait_event.clear()
            current_result.clear()
            url = f"http://127.0.0.1:{port}/fixture/{name}"
            proc = subprocess.Popen(
                [
                    chromium,
                    "--headless",
                    "--no-sandbox",
                    "--disable-gpu",
                    "--disable-extensions",
                    "--no-first-run",
                    "--disable-background-networking",
                    url,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            finished = wait_event.wait(timeout=15)
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)

            if not finished or "data" not in current_result:
                failed += 1
                print(f"FAIL {name}: timed out waiting for fixture report")
                continue

            data = current_result["data"]
            results[name] = data
            if data.get("ok"):
                extra = ""
                if data.get("metrics"):
                    extra = " " + json.dumps(data["metrics"])
                print(f"PASS {name}{extra}")
            else:
                failed += 1
                print(f"FAIL {name}: {data.get('error')}")
    finally:
        server.shutdown()

    total = len(fixtures)
    passed = total - failed
    print(f"\nSummary: {passed}/{total} fixture suites passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run_all())

(() => {
  'use strict';

  // ---------- settings ----------

  // All locations are enabled by default.
  const DEFAULT_SHORTS = {
    subs: true,     // subscriptions feed
    home: true,     // home page
    search: true,   // search results
    watch: true,    // video page recommendations
    channel: true,  // channel pages, including the Shorts tab
    other: true,    // other pages, such as History, playlists, and You
    sidebar: true   // Shorts item in the sidebar and bottom navigation
  };

  // Shorts markup
  const EXPLICIT_SHORTS_SHELF = [
    'ytd-reel-shelf-renderer',
    'ytm-reel-shelf-renderer',
    'ytd-rich-shelf-renderer[is-shorts]',
    'ytm-rich-shelf-renderer[is-shorts]',
    'grid-shelf-view-model[is-shorts]'
  ].join(', ');
  const RICH_SECTION = 'ytd-rich-section-renderer, ytm-rich-section-renderer';
  const OUTER_ITEM = [
    'ytd-rich-item-renderer', 'ytd-video-renderer', 'ytd-grid-video-renderer', 'ytd-compact-video-renderer',
    'ytm-rich-item-renderer', 'ytm-video-with-context-renderer', 'ytm-compact-video-renderer'
  ].join(', ');
  const SHORTS_LOCKUP = 'ytm-shorts-lockup-view-model-v2, ytm-shorts-lockup-view-model';
  const INNER_ITEM = 'yt-lockup-view-model, ' + SHORTS_LOCKUP;
  const SHORTS_NODE_QUERY = [
    'a[href*="/shorts/"]',
    '[is-shorts]',
    'ytm-rich-item-renderer.is-shorts',
    'ytd-reel-shelf-renderer',
    'ytm-reel-shelf-renderer',
    SHORTS_LOCKUP
  ].join(', ');
  const MENU_ENTRY = 'ytd-guide-entry-renderer, ytd-mini-guide-entry-renderer, ytd-pivot-bar-item-renderer, ytm-pivot-bar-item-renderer';
  const CHANNEL_TAB = 'yt-tab-shape, tp-yt-paper-tab, [role="tab"]';
  const CHANNEL_SHORTS_PATH = /^\/(?:@[^/]+|(?:channel|c|user)\/[^/]+)\/shorts\/?$/;
  const SHORTS_PATH = /^\/shorts(?:\/|$)/;

  const WATCH_PATH = /^\/watch(?:\/|$)/;
  let settings = { shorts: { ...DEFAULT_SHORTS } };
  let scheduled = false;

  function applySettings(stored) {
    stored = stored || {};
    settings = {
      shorts: { ...DEFAULT_SHORTS, ...(stored.shorts || {}) }
    };
  }

  function pageKey() {
    const p = location.pathname;
    if (SHORTS_PATH.test(p)) return null; // Skip content filtering on the Shorts page.
    if (p === '/feed/subscriptions') return 'subs';
    if (p === '/') return 'home';
    if (p === '/results') return 'search';
    if (p === '/watch') return 'watch';
    if (/^\/(@|channel\/|c\/|user\/)/.test(p)) return 'channel';
    return 'other';
  }

  // ---------- hiding ----------

  function isYouTubeLink(link, path) {
    return link && /^(www\.|m\.)?youtube\.com$/.test(link.hostname) && path.test(link.pathname);
  }

  function isShortsSearchFilter(filter) {
    // A selected filter may link back to the unfiltered results.
    if (filter.textContent.trim() === 'Shorts') return true;
    const params = new URLSearchParams(filter.querySelector('a')?.search);
    return /^EgIQCQ(?:(?:=|%3[Dd]){2})?$/.test(params.get('sp') || '');
  }

  function isShortsOnlyGridShelf(shelf) {
    if (shelf.hasAttribute('is-shorts')) return true;
    if (!shelf.querySelector(SHORTS_LOCKUP)) return false;
    if (shelf.querySelector('yt-lockup-view-model, ytd-playlist-renderer, ytm-playlist-renderer, ytd-channel-renderer, ytm-channel-renderer')) {
      return false;
    }
    for (const item of shelf.querySelectorAll(OUTER_ITEM)) {
      if (!item.matches('[is-shorts], .is-shorts') && !item.querySelector(SHORTS_LOCKUP)) {
        return false;
      }
    }
    for (const link of shelf.querySelectorAll('a[href]')) {
      if (link.closest(SHORTS_LOCKUP)) continue;
      if (isYouTubeLink(link, WATCH_PATH)) return false;
    }
    return true;
  }

  function resolveHideTarget(n) {
    const explicitShelf = n.closest(EXPLICIT_SHORTS_SHELF);
    if (explicitShelf) return explicitShelf.closest(RICH_SECTION) || explicitShelf;

    const gridShelf = n.closest('grid-shelf-view-model');
    if (gridShelf && isShortsOnlyGridShelf(gridShelf)) {
      return gridShelf.closest(RICH_SECTION) || gridShelf;
    }

    return n.closest(OUTER_ITEM) || n.closest('ytm-shorts-lockup-view-model-v2') || n.closest(INNER_ITEM);
  }

  function setAttr(el, name, on) {
    if (on) { if (!el.hasAttribute(name)) el.setAttribute(name, ''); }
    else if (el.hasAttribute(name)) el.removeAttribute(name);
  }

  function processShorts() {
    scheduled = false;
    const hide = new Set();
    const key = pageKey();

    if (key && settings.shorts[key]) {
      const pm = document.querySelector('ytd-page-manager') || document;
      pm.querySelectorAll(SHORTS_NODE_QUERY).forEach((n) => {
        if (n.closest('ytd-shorts, ytm-shorts')) return; // Skip items inside the Shorts player.
        if (n.matches('a') && !isYouTubeLink(n, SHORTS_PATH)) return;
        const target = resolveHideTarget(n);
        if (target) hide.add(target);
      });
      if (key === 'channel') {
        pm.querySelectorAll('yt-tab-shape[tab-title="Shorts"]').forEach((t) => hide.add(t));
        pm.querySelectorAll('ytm-single-column-browse-results-renderer [role="tablist"] [role="tab"]').forEach((tab) => {
          if (tab.textContent.trim() === 'Shorts') hide.add(tab);
        });
        pm.querySelectorAll('a[href*="/shorts"]').forEach((a) => {
          if (isYouTubeLink(a, CHANNEL_SHORTS_PATH)) hide.add(a.closest(CHANNEL_TAB) || a);
        });
      }
      if (key === 'search') {
        document.querySelectorAll('ytd-search-filter-renderer').forEach((filter) => {
          if (isShortsSearchFilter(filter)) hide.add(filter);
        });
      }
    }

    if (settings.shorts.sidebar) {
      document.querySelectorAll(MENU_ENTRY).forEach((el) => {
        const a = el.querySelector('a');
        const isShorts = el.getAttribute('aria-label') === 'Shorts' ||
          a?.getAttribute('title') === 'Shorts' ||
          isYouTubeLink(a, SHORTS_PATH) ||
          el.querySelector('.pivot-bar-item-tab:is(.shorts, .pivot-shorts)');
        if (isShorts) hide.add(el);
      });
    }

    document.querySelectorAll('[data-ihys-shorts]').forEach((el) => {
      if (!hide.has(el)) el.removeAttribute('data-ihys-shorts');
    });
    hide.forEach((el) => setAttr(el, 'data-ihys-shorts', true));
  }

  function schedule() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(processShorts);
  }

  chrome.storage.onChanged.addListener((changes, area) => {
    if (area !== 'local') return;
    if (changes.settings) {
      applySettings(changes.settings.newValue);
      schedule();
    }
  });

  // ---------- startup ----------

  (async () => {
    const data = await chrome.storage.local.get(['settings']);
    applySettings(data.settings);

    schedule();
    document.addEventListener('yt-navigate-finish', schedule);
    window.addEventListener('state-navigateend', schedule);
    window.addEventListener('popstate', schedule);

    new MutationObserver(schedule).observe(document.documentElement, {
      childList: true, subtree: true, attributes: true,
      attributeFilter: ['href', 'is-shorts', 'tab-title', 'aria-label', 'title']
    });
  })();
})();

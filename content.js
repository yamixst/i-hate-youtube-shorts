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
  const SHORTS_SHELF = 'ytd-reel-shelf-renderer, grid-shelf-view-model, ytd-rich-shelf-renderer[is-shorts]';
  const OUTER_ITEM = 'ytd-rich-item-renderer, ytd-video-renderer, ytd-grid-video-renderer, ytd-compact-video-renderer';
  const INNER_ITEM = 'yt-lockup-view-model, ytm-shorts-lockup-view-model-v2, ytm-shorts-lockup-view-model';
  const MENU_ENTRY = 'ytd-guide-entry-renderer, ytd-mini-guide-entry-renderer, ytd-pivot-bar-item-renderer';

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
    if (p.startsWith('/shorts')) return null; // Skip content filtering on the Shorts page.
    if (p === '/feed/subscriptions') return 'subs';
    if (p === '/') return 'home';
    if (p === '/results') return 'search';
    if (p === '/watch') return 'watch';
    if (/^\/(@|channel\/|c\/|user\/)/.test(p)) return 'channel';
    return 'other';
  }

  // ---------- hiding ----------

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
      pm.querySelectorAll('a[href^="/shorts/"], [is-shorts], ytm-shorts-lockup-view-model, ytm-shorts-lockup-view-model-v2')
        .forEach((n) => {
          if (n.closest('ytd-shorts')) return; // Skip items inside the Shorts player.
          const shelf = n.closest(SHORTS_SHELF);
          const target = shelf
            ? (shelf.closest('ytd-rich-section-renderer') || shelf)
            : (n.closest(OUTER_ITEM) || n.closest(INNER_ITEM));
          if (target) hide.add(target);
        });
      if (key === 'channel') {
        pm.querySelectorAll('yt-tab-shape[tab-title="Shorts"]').forEach((t) => hide.add(t));
      }
    }

    if (settings.shorts.sidebar) {
      document.querySelectorAll(MENU_ENTRY).forEach((el) => {
        const a = el.querySelector('a');
        const isShorts = el.getAttribute('aria-label') === 'Shorts' ||
          a?.getAttribute('title') === 'Shorts' ||
          (a?.getAttribute('href') || '').startsWith('/shorts');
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

    new MutationObserver(schedule).observe(document.documentElement, {
      childList: true, subtree: true, attributes: true, attributeFilter: ['href']
    });
  })();
})();

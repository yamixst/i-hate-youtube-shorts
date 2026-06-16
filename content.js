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
  const SHORTS_LOCKUP = 'ytm-shorts-lockup-view-model-v2, ytm-shorts-lockup-view-model, ytd-reel-item-renderer, ytm-reel-item-renderer';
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
  const SELECTED_FILTER = [
    '[selected]', '[active]', '[aria-selected="true"]', '[aria-pressed="true"]',
    '[aria-current]:not([aria-current="false"])', '.selected', '.iron-selected'
  ].join(', ');
  const ROOT_CONTAINER = 'body, ytd-app, ytm-app, ytd-page-manager';
  const RELEVANT_NODE_BASE = [
    'ytd-page-manager',
    'a[href*="/shorts"]',
    '[is-shorts]',
    'ytm-rich-item-renderer.is-shorts',
    SHORTS_LOCKUP,
    'ytd-reel-shelf-renderer',
    'ytm-reel-shelf-renderer',
    'grid-shelf-view-model',
    MENU_ENTRY,
    '.pivot-bar-item-tab.shorts',
    '.pivot-bar-item-tab.pivot-shorts',
    'ytd-search-filter-renderer',
    'yt-tab-shape',
    'tp-yt-paper-tab'
  ].join(', ');
  const RELEVANT_NODE_CHANNEL = RELEVANT_NODE_BASE + ', [role="tab"]';
  const OBSERVED_ATTRS = [
    'href', 'is-shorts', 'tab-title', 'aria-label', 'title', 'class', 'hidden',
    'selected', 'active', 'aria-selected', 'aria-pressed', 'aria-current'
  ];
  const CHANNEL_SHORTS_PATH = /^\/(?:@[^/]+|(?:channel|c|user)\/[^/]+)\/shorts\/?$/;
  const SHORTS_PATH = /^\/shorts(?:\/|$)/;
  const WATCH_PATH = /^\/watch(?:\/|$)/;
  const RESULTS_PATH = /^\/results\/?$/;
  const EXACT_SHORTS_SP = /^EgIQCQ(?:(?:=|%3[Dd]){2})?$/;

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

  function decodeBase64Bytes(raw) {
    if (!raw) return null;
    let value = raw.trim();
    if (!value) return null;
    try {
      value = decodeURIComponent(value);
    } catch {
      return null;
    }
    value = value.replace(/-/g, '+').replace(/_/g, '/');
    const pad = value.length % 4;
    if (pad === 1) return null;
    if (pad) value += '='.repeat(4 - pad);
    if (!/^[A-Za-z0-9+/]+={0,2}$/.test(value)) return null;
    try {
      const bin = atob(value);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i += 1) bytes[i] = bin.charCodeAt(i);
      return bytes;
    } catch {
      return null;
    }
  }

  function readVarint(bytes, pos) {
    let value = 0;
    let shift = 0;
    while (pos < bytes.length && shift < 35) {
      const b = bytes[pos++];
      value |= (b & 0x7f) << shift;
      if ((b & 0x80) === 0) return { value: value >>> 0, pos };
      shift += 7;
    }
    return null;
  }

  function skipField(bytes, pos, wireType) {
    if (wireType === 0) {
      const v = readVarint(bytes, pos);
      return v ? v.pos : -1;
    }
    if (wireType === 1) return pos + 8 <= bytes.length ? pos + 8 : -1;
    if (wireType === 2) {
      const len = readVarint(bytes, pos);
      if (!len || len.pos + len.value > bytes.length) return -1;
      return len.pos + len.value;
    }
    if (wireType === 5) return pos + 4 <= bytes.length ? pos + 4 : -1;
    return -1;
  }

  function hasShortsSp(sp) {
    if (!sp) return false;
    if (EXACT_SHORTS_SP.test(sp)) return true;
    const bytes = decodeBase64Bytes(sp);
    if (!bytes) return false;
    let pos = 0;
    while (pos < bytes.length) {
      const tag = readVarint(bytes, pos);
      if (!tag) return false;
      pos = tag.pos;
      const field = tag.value >>> 3;
      const wire = tag.value & 7;
      if (field === 2 && wire === 2) {
        const len = readVarint(bytes, pos);
        if (!len || len.pos + len.value > bytes.length) return false;
        let inner = len.pos;
        const end = len.pos + len.value;
        while (inner < end) {
          const innerTag = readVarint(bytes, inner);
          if (!innerTag) return false;
          inner = innerTag.pos;
          const innerField = innerTag.value >>> 3;
          const innerWire = innerTag.value & 7;
          if (innerField === 2 && innerWire === 0) {
            const val = readVarint(bytes, inner);
            if (!val) return false;
            if (val.value === 9) return true;
            inner = val.pos;
          } else {
            inner = skipField(bytes, inner, innerWire);
            if (inner < 0 || inner > end) return false;
          }
        }
        pos = end;
      } else {
        pos = skipField(bytes, pos, wire);
        if (pos < 0) return false;
      }
    }
    return false;
  }

  function isSelectedSearchFilter(filter) {
    if (filter.matches(SELECTED_FILTER) || filter.querySelector(SELECTED_FILTER)) return true;
    const dismiss = filter.querySelector('#dismiss-icon:not([hidden]), #dismiss-button:not([hidden])');
    if (dismiss) {
      const style = getComputedStyle(dismiss);
      if (style.display !== 'none' && style.visibility !== 'hidden') return true;
    }
    return false;
  }

  function isShortsSearchFilter(filter, currentParams, currentSp, currentHasShorts) {
    // English label fallback.
    if (filter.textContent.trim() === 'Shorts') return true;

    const link = filter.querySelector('a[href]');
    if (!link) return false;

    const linkParams = new URLSearchParams(link.search);
    const linkSp = linkParams.get('sp') || '';
    const linkHasShorts = hasShortsSp(linkSp);

    // Unselected filter whose link applies the Shorts sp parameter.
    if (!currentHasShorts && linkHasShorts) {
      return isYouTubeLink(link, RESULTS_PATH);
    }

    // Selected localized filter when the current URL has Shorts sp and the link clears it.
    if (currentHasShorts && !linkHasShorts && isSelectedSearchFilter(filter)) {
      if (!isYouTubeLink(link, RESULTS_PATH)) return false;
      if (currentParams.has('search_query') &&
        linkParams.get('search_query') !== currentParams.get('search_query')) {
        return false;
      }
      if (EXACT_SHORTS_SP.test(currentSp) && linkSp) return false;
      return true;
    }

    return false;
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
        const currentParams = new URLSearchParams(location.search);
        const currentSp = currentParams.get('sp') || '';
        const currentHasShorts = hasShortsSp(currentSp);
        document.querySelectorAll('ytd-search-filter-renderer').forEach((filter) => {
          if (isShortsSearchFilter(filter, currentParams, currentSp, currentHasShorts)) {
            hide.add(filter);
          }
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

  // ---------- mutation filtering ----------

  function isRelevantAttrMutation(record, key) {
    const target = record.target;
    if (!(target instanceof Element)) return false;

    const attr = record.attributeName;
    if (attr === 'class') {
      if (key === 'search' && target.closest('ytd-search-filter-renderer')) return true;
      if (target.matches('ytm-rich-item-renderer')) {
        return target.matches('.is-shorts, [data-ihys-shorts]') ||
          Boolean(target.closest('grid-shelf-view-model'));
      }
      return target.matches('.pivot-bar-item-tab') &&
        (target.matches('.shorts, .pivot-shorts') || Boolean(target.closest('[data-ihys-shorts]')));
    }
    if (attr === 'hidden') {
      return key === 'search' && target.matches('#dismiss-icon, #dismiss-button') &&
        Boolean(target.closest('ytd-search-filter-renderer'));
    }

    if (target.closest('[data-ihys-shorts]')) return true;
    if (target.closest('ytd-shorts, ytm-shorts')) return false;

    if (attr === 'is-shorts') return true;
    if (attr === 'tab-title') return key === 'channel' && target.matches(CHANNEL_TAB);
    if (attr === 'aria-label') return target.matches(MENU_ENTRY);
    if (attr === 'title') return target.matches('a') && Boolean(target.closest(MENU_ENTRY));
    if (attr === 'selected' || attr === 'active' || attr === 'aria-selected' ||
      attr === 'aria-pressed' || attr === 'aria-current') {
      return key === 'search' && Boolean(target.closest('ytd-search-filter-renderer'));
    }
    if (attr === 'href') {
      if (!target.matches('a')) return false;
      if (target.closest(MENU_ENTRY) || target.closest('grid-shelf-view-model')) return true;
      if (key === 'search' && target.closest('ytd-search-filter-renderer')) return true;
      const href = target.getAttribute('href') || '';
      return href.includes('/shorts') || isYouTubeLink(target, SHORTS_PATH) ||
        (key === 'channel' && isYouTubeLink(target, CHANNEL_SHORTS_PATH));
    }
    return false;
  }

  function isRelevantAddedElement(el, key) {
    if (el.matches(ROOT_CONTAINER)) return true;
    const selector = key === 'channel' ? RELEVANT_NODE_CHANNEL : RELEVANT_NODE_BASE;
    if (el.matches(selector)) return true;
    return Boolean(el.querySelector(selector));
  }

  function isRelevantRemovedElement(el) {
    return el.matches(ROOT_CONTAINER) || Boolean(el.querySelector('ytd-page-manager'));
  }

  function isRelevantChildListMutation(record, key) {
    const target = record.target;
    if (target instanceof Element) {
      if (target.closest('[data-ihys-shorts]')) return true;
      if (target.closest('ytd-shorts, ytm-shorts')) return false;
      if (target.closest('grid-shelf-view-model')) return true;
      if (target.closest(MENU_ENTRY)) return true;
      if (key === 'search' && target.closest('ytd-search-filter-renderer')) return true;
      if (key === 'channel' && target.closest(CHANNEL_TAB)) return true;
    }

    for (const node of record.addedNodes) {
      if (node.nodeType === 1 && isRelevantAddedElement(node, key)) return true;
    }
    for (const node of record.removedNodes) {
      if (node.nodeType === 1 && isRelevantRemovedElement(node)) return true;
    }
    return false;
  }

  function handleMutations(records) {
    if (scheduled) return;
    const key = pageKey();
    for (const record of records) {
      if (record.type === 'attributes'
        ? isRelevantAttrMutation(record, key)
        : isRelevantChildListMutation(record, key)) {
        schedule();
        return;
      }
    }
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
    try {
      const data = await chrome.storage.local.get(['settings']);
      applySettings(data?.settings);
    } catch (err) {
      console.error('Failed to load Shorts filter settings:', err);
    }

    schedule();
    document.addEventListener('yt-navigate-finish', schedule);
    window.addEventListener('state-navigateend', schedule);
    window.addEventListener('popstate', schedule);

    new MutationObserver(handleMutations).observe(document.documentElement, {
      childList: true, subtree: true, attributes: true,
      attributeFilter: OBSERVED_ATTRS
    });
  })();
})();

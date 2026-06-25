const $ = (id) => document.getElementById(id);
const allBox = $('all');
const statusEl = $('status');
const boxes = [...document.querySelectorAll('input[data-key]')];
const controls = [allBox, ...boxes];
const DEFAULT_SHORTS = { subs: true, home: true, search: true, watch: true, channel: true, other: true, sidebar: true };

let loaded = false;
let lastSaved = null;
let saveVersion = 0;
let saving = false;

function t(key, fallback = '') {
  try {
    const msg = chrome?.i18n?.getMessage?.(key);
    if (msg) return msg;
  } catch {
    // Fall back to default English text when chrome.i18n is unavailable.
  }
  return fallback;
}

function applyI18n() {
  try {
    const uiLang = chrome?.i18n?.getUILanguage?.();
    if (uiLang) document.documentElement.lang = uiLang;
  } catch {
    // Keep the default lang attribute.
  }
  document.querySelectorAll('[data-i18n]').forEach((el) => {
    const msg = t(el.dataset.i18n);
    if (msg) el.textContent = msg;
  });
}

function setDisabled(disabled) {
  controls.forEach((c) => { c.disabled = disabled; });
}

function setStatus(message) {
  statusEl.textContent = message;
  statusEl.hidden = !message;
}

function syncAll() {
  const checked = boxes.filter((b) => b.checked).length;
  allBox.checked = checked === boxes.length;
  allBox.indeterminate = checked > 0 && checked < boxes.length;
}

function applyState(shorts) {
  boxes.forEach((b) => { b.checked = Boolean(shorts[b.dataset.key]); });
  syncAll();
}

function readState() {
  const shorts = {};
  boxes.forEach((b) => { shorts[b.dataset.key] = b.checked; });
  return shorts;
}

async function load() {
  try {
    const data = await chrome.storage.local.get(['settings']);
    const settings = data?.settings || {};
    const shorts = { ...DEFAULT_SHORTS, ...(settings.shorts || {}) };
    applyState(shorts);
    lastSaved = readState();
    loaded = true;
    setDisabled(false);
    setStatus('');
  } catch (err) {
    console.error('Failed to load settings:', err);
    setDisabled(true);
    setStatus(t('errorLoadSettings', 'Could not load settings. Reopen the popup to try again.'));
  }
}

function queueSave() {
  saveVersion += 1;
  if (!saving) flushSaves();
}

async function flushSaves() {
  saving = true;
  try {
    let savedVersion = -1;
    while (savedVersion !== saveVersion) {
      const targetVersion = saveVersion;
      const snapshot = readState();
      try {
        await chrome.storage.local.set({ settings: { shorts: snapshot } });
        lastSaved = snapshot;
        savedVersion = targetVersion;
        if (savedVersion === saveVersion) setStatus('');
      } catch (err) {
        console.error('Failed to save settings:', err);
        if (targetVersion !== saveVersion) continue;
        if (lastSaved) applyState(lastSaved);
        setStatus(t('errorSaveSettings', 'Could not save settings. Previous values were restored.'));
        break;
      }
    }
  } finally {
    saving = false;
  }
}

allBox.addEventListener('change', () => {
  if (!loaded) return;
  boxes.forEach((b) => { b.checked = allBox.checked; });
  syncAll();
  queueSave();
});

boxes.forEach((b) => b.addEventListener('change', () => {
  if (!loaded) return;
  syncAll();
  queueSave();
}));

applyI18n();
load();

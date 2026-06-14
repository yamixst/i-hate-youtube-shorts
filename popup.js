const $ = (id) => document.getElementById(id);
const boxes = [...document.querySelectorAll('input[data-key]')];
const DEFAULT_SHORTS = { subs: true, home: true, search: true, watch: true, channel: true, other: true, sidebar: true };

function syncAll() {
  const checked = boxes.filter((b) => b.checked).length;
  $('all').checked = checked === boxes.length;
  $('all').indeterminate = checked > 0 && checked < boxes.length;
}

async function load() {
  const { settings = {} } = await chrome.storage.local.get(['settings']);
  const shorts = { ...DEFAULT_SHORTS, ...(settings.shorts || {}) };
  boxes.forEach((b) => { b.checked = shorts[b.dataset.key]; });
  syncAll();
}

async function saveSettings() {
  const shorts = {};
  boxes.forEach((b) => { shorts[b.dataset.key] = b.checked; });
  await chrome.storage.local.set({ settings: { shorts } });
}

$('all').addEventListener('change', () => {
  boxes.forEach((b) => { b.checked = $('all').checked; });
  syncAll();
  saveSettings();
});
boxes.forEach((b) => b.addEventListener('change', () => { syncAll(); saveSettings(); }));

load();

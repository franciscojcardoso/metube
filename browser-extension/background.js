const DEFAULT_METUBE_URL = 'http://127.0.0.1:8081';
let initialized = false;
let completedIds = new Set();

chrome.runtime.onInstalled.addListener(async () => {
  await chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });
  await chrome.alarms.create('metube-status', { periodInMinutes: 0.5 });
  await checkDownloads();
});

chrome.runtime.onStartup.addListener(async () => {
  await chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });
  await chrome.alarms.create('metube-status', { periodInMinutes: 0.5 });
  await checkDownloads();
});

chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === 'metube-status') checkDownloads();
});

chrome.runtime.onMessage.addListener((message) => {
  if (message?.type === 'refresh-downloads') checkDownloads();
});

async function getMetubeUrl() {
  const stored = await chrome.storage.local.get('metubeUrl');
  return (stored.metubeUrl || DEFAULT_METUBE_URL).replace(/\/+$/, '');
}

async function checkDownloads() {
  try {
    const baseUrl = await getMetubeUrl();
    const response = await fetch(`${baseUrl}/history`, { cache: 'no-store' });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const history = await response.json();
    const done = Array.isArray(history.done) ? history.done : [];
    const nextIds = new Set(done.map(downloadKey));

    if (initialized) {
      for (const item of done) {
        const key = downloadKey(item);
        if (!completedIds.has(key)) {
          await chrome.notifications.create(`metube-${key}-${Date.now()}`, {
            type: 'basic',
            iconUrl: 'icon.svg',
            title: item.error ? 'Download com erro' : 'Download concluído',
            message: item.title || item.filename || item.url || 'O MeTube terminou um download.',
            priority: 1
          });
        }
      }
    }

    completedIds = nextIds;
    initialized = true;
    await chrome.action.setBadgeText({ text: history.queue?.length ? String(history.queue.length) : '' });
    await chrome.action.setBadgeBackgroundColor({ color: '#8b5cf6' });
  } catch {
    await chrome.action.setBadgeText({ text: '!' });
    await chrome.action.setBadgeBackgroundColor({ color: '#dc2626' });
  }
}

function downloadKey(item) {
  return String(item.id || item.url || item.filename || item.title || 'unknown');
}

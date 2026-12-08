const DEFAULT_METUBE_URL = 'http://127.0.0.1:8081';
let baseUrl = DEFAULT_METUBE_URL;
let activeList = 'queue';
let history = { queue: [], pending: [], done: [] };
let currentTab;

document.addEventListener('DOMContentLoaded', async () => {
  const stored = await chrome.storage.local.get('metubeUrl');
  baseUrl = (stored.metubeUrl || DEFAULT_METUBE_URL).replace(/\/+$/, '');
  document.getElementById('metube-url').value = baseUrl;
  await loadCurrentTab();
  bindEvents();
  await refresh();
  setInterval(refresh, 2500);
});

async function loadCurrentTab() {
  const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
  currentTab = tabs[0];
  document.getElementById('page-title').textContent = currentTab?.title || 'Página atual';
  document.getElementById('page-url').textContent = currentTab?.url || '';
}

function bindEvents() {
  document.getElementById('send-current').addEventListener('click', sendCurrent);
  document.getElementById('open-metube').addEventListener('click', () => chrome.tabs.create({ url: baseUrl }));
  document.getElementById('settings-toggle').addEventListener('click', () => {
    const settings = document.getElementById('settings');
    settings.hidden = !settings.hidden;
  });
  document.getElementById('save-settings').addEventListener('click', saveSettings);
  document.querySelectorAll('.tab').forEach((button) => {
    button.addEventListener('click', () => {
      activeList = button.dataset.list;
      document.querySelectorAll('.tab').forEach((item) => item.classList.toggle('active', item === button));
      render();
    });
  });
  chrome.tabs.onActivated.addListener(loadCurrentTab);
  chrome.tabs.onUpdated.addListener((tabId, changeInfo) => {
    if (tabId === currentTab?.id && (changeInfo.url || changeInfo.title)) loadCurrentTab();
  });
}

async function sendCurrent() {
  const button = document.getElementById('send-current');
  const message = document.getElementById('send-message');
  if (!currentTab?.url?.startsWith('http')) {
    showMessage('Esta página não pode ser enviada.', true);
    return;
  }
  if (currentTab.url.startsWith(baseUrl)) {
    showMessage('Abra a aba do vídeo que deseja baixar antes de enviar.', true);
    return;
  }
  button.disabled = true;
  message.textContent = 'Enviando…';
  message.classList.remove('error');
  try {
    const downloadType = document.getElementById('download-type').value;
    const response = await fetch(`${baseUrl}/add`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        url: currentTab.url,
        download_type: downloadType,
        quality: 'best',
        codec: 'auto',
        format: downloadType === 'audio' ? 'mp3' : 'any',
        ytdl_options_presets: [],
        ytdl_options_overrides: ''
      })
    });
    const result = await response.json();
    if (!response.ok || result.status !== 'ok') throw new Error(result.msg || `HTTP ${response.status}`);
    showMessage('Enviado para o MeTube.');
    chrome.runtime.sendMessage({ type: 'refresh-downloads' });
    await refresh();
  } catch (error) {
    showMessage(`Não foi possível enviar: ${error.message}`, true);
  } finally {
    button.disabled = false;
  }
}

async function refresh() {
  const connection = document.getElementById('connection');
  try {
    const response = await fetch(`${baseUrl}/history`, { cache: 'no-store' });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    history = await response.json();
    connection.textContent = 'Conectado';
    connection.className = 'status online';
    render();
  } catch {
    connection.textContent = 'Desconectado';
    connection.className = 'status offline';
  }
}

function render() {
  for (const list of ['queue', 'pending', 'done']) {
    document.getElementById(`${list}-count`).textContent = history[list]?.length || 0;
  }
  const container = document.getElementById('downloads');
  const items = history[activeList] || [];
  if (!items.length) {
    container.innerHTML = '<div class="empty">Nenhum download nesta lista.</div>';
    return;
  }
  container.replaceChildren(...items.map(downloadCard));
}

function downloadCard(item) {
  const card = document.createElement('article');
  card.className = 'download';
  const title = document.createElement('p');
  title.className = 'download-title';
  title.textContent = item.title || item.filename || item.url || 'Download';
  const meta = document.createElement('div');
  meta.className = 'download-meta';
  const status = document.createElement('span');
  status.textContent = statusLabel(item.status);
  const detail = document.createElement('span');
  detail.textContent = item.percent != null ? `${Math.round(Number(item.percent))}%` : formatSize(item.size);
  meta.append(status, detail);
  card.append(title, meta);
  if (item.percent != null) {
    const progress = document.createElement('div');
    progress.className = 'progress';
    const fill = document.createElement('span');
    fill.style.width = `${Math.max(0, Math.min(100, Number(item.percent)))}%`;
    progress.append(fill);
    card.append(progress);
  }
  return card;
}

async function saveSettings() {
  const input = document.getElementById('metube-url');
  baseUrl = input.value.trim().replace(/\/+$/, '') || DEFAULT_METUBE_URL;
  input.value = baseUrl;
  await chrome.storage.local.set({ metubeUrl: baseUrl });
  showMessage('Endereço salvo.');
  await refresh();
}

function showMessage(text, error = false) {
  const message = document.getElementById('send-message');
  message.textContent = text;
  message.classList.toggle('error', error);
}

function statusLabel(status) {
  return ({ downloading: 'Baixando', finished: 'Concluído', error: 'Erro', pending: 'Pendente' })[status] || status || 'Na fila';
}

function formatSize(bytes) {
  if (!Number(bytes)) return '';
  const mb = Number(bytes) / 1024 / 1024;
  return mb >= 1024 ? `${(mb / 1024).toFixed(1)} GB` : `${mb.toFixed(1)} MB`;
}

document.addEventListener('DOMContentLoaded', () => {
  const mediaList = document.getElementById('media-list');
  const metubeUrlInput = document.getElementById('metubeUrl');

  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    let currentTab = tabs[0];
    
    // Fallback: also add the page URL itself as an option
    let pageUrl = currentTab.url;
    
    chrome.scripting.executeScript({
      target: { tabId: currentTab.id },
      files: ['content.js']
    }, (results) => {
      mediaList.innerHTML = '';
      
      let urls = [];
      if (results && results[0] && results[0].result) {
         urls = results[0].result;
      }
      
      // Always add the main page url if it's not a generic page
      if (pageUrl.startsWith('http')) {
         urls.unshift({ url: pageUrl, type: 'Page URL' });
      }

      if (urls.length === 0) {
        mediaList.innerHTML = '<p>No media found.</p>';
        return;
      }

      urls.forEach((item) => {
        let div = document.createElement('div');
        div.className = 'video-item';
        
        let typeSpan = document.createElement('strong');
        typeSpan.textContent = item.type + ': ';
        
        let urlDiv = document.createElement('div');
        urlDiv.className = 'url';
        urlDiv.appendChild(typeSpan);
        urlDiv.appendChild(document.createTextNode(item.url));
        
        let sizeSpan = document.createElement('span');
        sizeSpan.style.marginLeft = '10px';
        sizeSpan.style.color = '#888';
        sizeSpan.style.fontSize = '0.9em';
        sizeSpan.textContent = ' (Calculando tamanho...)';
        urlDiv.appendChild(sizeSpan);
        
        let btn = document.createElement('button');
        btn.textContent = 'Send to MeTube';
        btn.onclick = () => sendToMetube(item.url, btn, pageUrl);

        div.appendChild(urlDiv);
        div.appendChild(btn);
        mediaList.appendChild(div);
        
        if (item.url.startsWith('http')) {
          fetch(item.url, { method: 'HEAD' })
            .then(r => {
              let len = r.headers.get('Content-Length');
              if (len) {
                let mb = (parseInt(len) / (1024*1024)).toFixed(2);
                sizeSpan.textContent = ` (${mb} MB)`;
              } else {
                sizeSpan.textContent = ` (Tamanho desconhecido)`;
              }
            })
            .catch(e => {
              sizeSpan.textContent = ` (Falha ao checar tamanho)`;
            });
        }
      });
    });
  });

  function sendToMetube(url, btn, refererUrl) {
    const metubeUrl = metubeUrlInput.value.replace(/\/+$/, ''); // remove trailing slash
    btn.disabled = true;
    btn.textContent = 'Sending...';

    const body = { url: url, quality: "best" };
    if (refererUrl && url !== refererUrl) {
      body.referer = refererUrl;
    }

    fetch(`${metubeUrl}/add`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(body)
    })
    .then(response => response.json())
    .then(data => {
      if (data.status === 'ok') {
        btn.textContent = 'Sent!';
        btn.style.backgroundColor = 'green';
      } else {
        btn.textContent = 'Error';
        btn.style.backgroundColor = 'red';
        console.error(data);
      }
    })
    .catch(err => {
      btn.textContent = 'Error';
      btn.style.backgroundColor = 'red';
      console.error(err);
    });
  }
});

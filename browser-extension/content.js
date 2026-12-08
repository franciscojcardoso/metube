(function() {
  let urls = [];
  let added = new Set();

  function addUrl(url, type) {
    if (url && url.startsWith('http') && !added.has(url)) {
      added.add(url);
      urls.push({ url: url, type: type });
    }
  }

  // Find videos
  document.querySelectorAll('video').forEach(v => {
    if (v.src) addUrl(v.src, 'Video');
    v.querySelectorAll('source').forEach(s => {
      if (s.src) addUrl(s.src, 'Video Source');
    });
  });

  // Find audios
  document.querySelectorAll('audio').forEach(a => {
    if (a.src) addUrl(a.src, 'Audio');
    a.querySelectorAll('source').forEach(s => {
      if (s.src) addUrl(s.src, 'Audio Source');
    });
  });

  // Find common media links
  document.querySelectorAll('a').forEach(a => {
    if (a.href) {
      let href = a.href.toLowerCase();
      if (href.endsWith('.m3u8') || href.endsWith('.mp4') || href.endsWith('.mkv') || href.endsWith('.webm') || href.endsWith('.mp3')) {
        addUrl(a.href, 'Media Link');
      }
    }
  });

  // Find dynamically loaded m3u8 manifests from network requests
  if (window.performance && window.performance.getEntriesByType) {
    const resources = window.performance.getEntriesByType('resource');
    resources.forEach(r => {
      if (r.name && r.name.toLowerCase().includes('.m3u8')) {
        addUrl(r.name, 'HLS Stream (m3u8)');
      }
    });
  }

  return urls;
})();

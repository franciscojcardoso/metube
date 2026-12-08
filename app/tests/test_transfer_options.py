"""Exercise native HLS parallelism against a controlled local HTTP origin."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import time

import pytest
import yt_dlp
from yt_dlp.downloader.hls import HlsFD
from transfer_options import native_transfer_options


def test_explicit_transfer_settings_and_headers_are_preserved():
    headers = {'Referer': 'https://example.com/player'}
    options = {'concurrent_fragment_downloads': 1, 'fragment_retries': 0,
               'retries': 2, 'continuedl': False, 'http_headers': headers,
               'proxy': 'http://example.com:8888', 'ratelimit': 1024}
    result = native_transfer_options(options)
    assert all(result[key] == value for key, value in options.items())
    assert options.get('file_access_retries') is None


@pytest.fixture
def origin():
    payloads = [bytes([index]) * 4096 for index in range(8)]
    state = {'active': 0, 'max_active': 0, 'fail_once': False, 'fail_always': False, 'attempts': 0}
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path == '/playlist.m3u8':
                content = ('#EXTM3U\n#EXT-X-TARGETDURATION:1\n#EXT-X-MEDIA-SEQUENCE:0\n'
                           + ''.join(f'#EXTINF:1,\n/{i}.ts\n' for i in range(8))
                           + '#EXT-X-ENDLIST\n').encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/vnd.apple.mpegurl')
                self.end_headers()
                self.wfile.write(content)
                return
            index = int(self.path.split('.')[0][1:])
            with lock:
                state['active'] += 1
                state['max_active'] = max(state['max_active'], state['active'])
                if index == 0:
                    state['attempts'] += 1
                fail = index == 0 and (state['fail_always'] or state['fail_once'] and state['attempts'] == 1)
            try:
                time.sleep(0.06)
                if fail:
                    self.send_response(503)
                    self.end_headers()
                else:
                    self.send_response(200)
                    self.send_header('Content-Length', str(len(payloads[index])))
                    self.end_headers()
                    self.wfile.write(payloads[index])
            finally:
                with lock:
                    state['active'] -= 1

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f'http://127.0.0.1:{server.server_port}/playlist.m3u8', state, b''.join(payloads)
    server.shutdown()
    server.server_close()
    thread.join()


def download_hls(url, destination, overrides=None):
    params = native_transfer_options({'quiet': True, 'noprogress': True, **(overrides or {})})
    with yt_dlp.YoutubeDL(params) as ydl:
        downloader = HlsFD(ydl, params)
        return downloader.download(str(destination), {'url': url, 'ext': 'ts', 'protocol': 'm3u8_native', 'is_live': False, 'http_headers': {}})


def test_parallel_fragments_are_bounded_and_assembled_in_order(origin, tmp_path):
    url, state, expected = origin
    destination = tmp_path / 'parallel.ts'
    download_hls(url, destination)
    assert 2 <= state['max_active'] <= 4
    assert hashlib.sha256(destination.read_bytes()).digest() == hashlib.sha256(expected).digest()


def test_single_connection_override_is_respected(origin, tmp_path):
    url, state, expected = origin
    destination = tmp_path / 'sequential.ts'
    download_hls(url, destination, {'concurrent_fragment_downloads': 1})
    assert state['max_active'] == 1
    assert destination.read_bytes() == expected


def test_transient_fragment_failure_is_retried(origin, tmp_path):
    url, state, expected = origin
    state['fail_once'] = True
    destination = tmp_path / 'recovered.ts'
    download_hls(url, destination)
    assert state['attempts'] == 2
    assert destination.read_bytes() == expected


def test_missing_fragment_does_not_report_complete_file(origin, tmp_path):
    url, state, _ = origin
    state['fail_always'] = True
    destination = tmp_path / 'incomplete.ts'
    with pytest.raises(yt_dlp.utils.DownloadError):
        download_hls(url, destination, {'fragment_retries': 1})
    assert not destination.exists()

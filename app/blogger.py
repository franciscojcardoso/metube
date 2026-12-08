"""Blogger player compatibility for MeTube.

Protocol reference: https://github.com/yt-dlp/yt-dlp/pull/17129 (doe1080).
Uses the public player API; does not handle authentication or DRM.
"""
import json
from urllib.parse import parse_qs, urlparse

from yt_dlp.extractor.blogger import BloggerIE as _BloggerIE
from yt_dlp.utils import ExtractorError, urlencode_postdata


class BloggerIE(_BloggerIE):
    _VALID_URL = r'https?://(?:www\.)?blogger\.com/video\.g\?(?:[^#]+&)?token=(?P<id>[\w-]+)'

    @staticmethod
    def _payload(response):
        # batchexecute frames contain a length line followed by one JSON line.
        for line in response.splitlines():
            if not line.lstrip().startswith('['):
                continue
            try:
                messages = json.loads(line)
            except ValueError:
                continue
            if not isinstance(messages, list):
                continue
            for message in messages:
                if (isinstance(message, list) and len(message) > 2
                        and message[:2] == ['wrb.fr', 'WcwnYd']
                        and isinstance(message[2], str)):
                    try:
                        data = json.loads(message[2])
                    except ValueError:
                        continue
                    if isinstance(data, list):
                        return data
        raise ExtractorError('O Blogger não retornou os dados do vídeo. Abra a página original e envie o link novamente.', expected=True)

    def _real_extract(self, url):
        token = self._match_id(url)
        page = self._download_webpage(url, token)
        marker = 'window.WIZ_global_data'
        if marker not in page:
            # Keep support for old players and their original error handling.
            return super()._real_extract(url)
        try:
            tail = page.split(marker, 1)[1].split('=', 1)[1].lstrip()
            config, _ = json.JSONDecoder().raw_decode(tail)
            sid, build = config['FdrFJe'], config['cfb2h']
        except (ValueError, KeyError, IndexError, TypeError):
            raise ExtractorError('O player do Blogger mudou ou está indisponível. Tente novamente com o link da página original.', expected=True)
        response = self._download_webpage(
            'https://www.blogger.com/_/BloggerVideoPlayerUi/data/batchexecute', token,
            query={'rpcids': 'WcwnYd', 'f.sid': sid, 'bl': build},
            data=urlencode_postdata({'f.req': json.dumps([
                [['WcwnYd', json.dumps([token, None, 0]), None, 'generic']],
            ])}),
            headers={'Content-Type': 'application/x-www-form-urlencoded', 'Referer': url})
        data = self._payload(response)
        streams = data[2] if len(data) > 2 and isinstance(data[2], list) else []
        formats = []
        heights = {'7': 240, '18': 360, '22': 720, '37': 1080}
        for stream in streams:
            if not isinstance(stream, list) or not stream or not isinstance(stream[0], str):
                continue
            media = stream[0]
            parsed = urlparse(media)
            if parsed.scheme not in ('http', 'https'):
                continue
            query = parse_qs(parsed.query)
            itag = query.get('itag', [''])[0]
            formats.append({'url': media, 'format_id': itag or None,
                            'ext': 'mp4', 'height': heights.get(itag)})
        if not formats:
            raise ExtractorError('O Blogger não disponibilizou o vídeo. O link pode ter expirado ou o vídeo pode ter sido removido. Abra a página original e envie o link novamente.', expected=True)
        return {'id': str(data[5] if len(data) > 5 and data[5] else token),
                'title': str(data[4] if len(data) > 4 and data[4] else 'Vídeo Blogger'),
                'formats': formats, 'http_headers': {'Referer': url}}

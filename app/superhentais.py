"""Custom extractor for superhentais.com.br video pages."""

import html
import re
from urllib.parse import parse_qs, urljoin, urlparse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, clean_html


class SuperhentaisIE(InfoExtractor):
    _VALID_URL = r'https?://(?:www\.)?superhentais\.com\.br/video/(?P<id>[^/?#]+)'

    _PLAY_VIDEO_IFRAME_RE = re.compile(
        r'<div[^>]+id=["\']playVideo["\'][^>]*>.*?<iframe[^>]+src=["\']([^"\']+)["\']',
        re.IGNORECASE | re.DOTALL,
    )
    _T_PARAM_IFRAME_RE = re.compile(
        r'<iframe[^>]+src=["\']([^"\']*t_param\.php[^"\']*)["\']',
        re.IGNORECASE,
    )
    _IFRAME_SRC_RE = re.compile(
        r'<iframe[^>]+src=["\']([^"\']+)["\']',
        re.IGNORECASE,
    )
    _DIRECT_MEDIA_RE = re.compile(
        r'<(?:video|source)[^>]+src=["\']([^"\']+)["\']',
        re.IGNORECASE,
    )

    def _extract_title(self, page: str, fallback: str) -> str:
        raw = (
            self._html_search_regex(r'<h1[^>]*>(.*?)</h1>', page, 'title', default=None)
            or self._og_search_title(page, default=None)
        )
        if not raw:
            return fallback
        cleaned = re.sub(r'\s+Hentai\s+Online\s*$', '', clean_html(raw), flags=re.IGNORECASE).strip()
        return cleaned or fallback

    def _real_extract(self, url: str):
        video_id = self._match_id(url)
        page = self._download_webpage(url, video_id)
        title = self._extract_title(page, video_id)
        thumbnail = self._html_search_meta(['thumbnailUrl', 'og:image'], page, default=None)

        iframe_match = self._PLAY_VIDEO_IFRAME_RE.search(page) or self._T_PARAM_IFRAME_RE.search(page)
        if iframe_match:
            iframe_url = urljoin(url, html.unescape(iframe_match.group(1)))
            player_page = self._download_webpage(
                iframe_url,
                video_id,
                note='Downloading player frame',
                headers={'Referer': url},
            )
            inner_match = self._IFRAME_SRC_RE.search(player_page)
            if inner_match:
                inner_url = urljoin(iframe_url, html.unescape(inner_match.group(1)))
                parsed_inner = urlparse(inner_url)
                if parsed_inner.netloc.endswith('blogger.com') and parsed_inner.path == '/video.g':
                    token = parse_qs(parsed_inner.query).get('token', [''])[0]
                    if not token:
                        raise ExtractorError(
                            'O player do Super Hentais não retornou um token de vídeo válido.',
                            expected=True,
                        )
                return {
                    '_type': 'url_transparent',
                    'url': inner_url,
                    'id': video_id,
                    'title': title,
                    'thumbnail': thumbnail,
                }

            direct_match = self._DIRECT_MEDIA_RE.search(player_page)
            if direct_match:
                media_url = urljoin(iframe_url, html.unescape(direct_match.group(1)))
                return {
                    'id': video_id,
                    'title': title,
                    'thumbnail': thumbnail,
                    'url': media_url,
                    'http_headers': {'Referer': iframe_url},
                }

        direct_page_match = self._DIRECT_MEDIA_RE.search(page)
        if direct_page_match:
            media_url = urljoin(url, html.unescape(direct_page_match.group(1)))
            return {
                'id': video_id,
                'title': title,
                'thumbnail': thumbnail,
                'url': media_url,
                'http_headers': {'Referer': url},
            }

        raise ExtractorError(
            'Não foi possível localizar o player de vídeo nesta página do Super Hentais.',
            expected=True,
        )

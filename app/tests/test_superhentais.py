from unittest.mock import Mock
import pytest
from yt_dlp import YoutubeDL
from yt_dlp.utils import ExtractorError

from superhentais import SuperhentaisIE


def test_extracts_blogger_iframe_with_metadata():
    main_html = '''
    <html>
      <head>
        <meta itemprop="thumbnailUrl" content="https://cdn.example.com/thumb.webp" />
      </head>
      <body>
        <h1 itemprop="name">Juurin Oukoku &#8211; Episódio 01 Hentai Online</h1>
        <div id="playVideo">
          <iframe src="https://superhentais.com.br/video/video-play.mp4/t_param.php?t=abc&amp;v=1"></iframe>
        </div>
      </body>
    </html>
    '''
    player_html = '''
    <html><body>
      <iframe src="https://www.blogger.com/video.g?token=TOKEN123"></iframe>
    </body></html>
    '''
    with YoutubeDL({'quiet': True}) as ydl:
        extractor = SuperhentaisIE(ydl)
        extractor._download_webpage = Mock(side_effect=[main_html, player_html])
        result = extractor._real_extract('https://superhentais.com.br/video/juurin-oukoku-01-online/')

    assert result['_type'] == 'url_transparent'
    assert result['url'] == 'https://www.blogger.com/video.g?token=TOKEN123'
    assert result['id'] == 'juurin-oukoku-01-online'
    assert result['title'] == 'Juurin Oukoku – Episódio 01'
    assert result['thumbnail'] == 'https://cdn.example.com/thumb.webp'
    second_call = extractor._download_webpage.call_args_list[1]
    assert second_call.args[0] == 'https://superhentais.com.br/video/video-play.mp4/t_param.php?t=abc&v=1'
    assert second_call.kwargs['headers'] == {'Referer': 'https://superhentais.com.br/video/juurin-oukoku-01-online/'}


def test_rejects_empty_blogger_token():
    main_html = '<div id="playVideo"><iframe src="https://superhentais.com.br/video/video-play.mp4/t_param.php?t=abc"></iframe></div>'
    player_html = '<iframe src="https://www.blogger.com/video.g?token="></iframe>'
    with YoutubeDL({'quiet': True}) as ydl:
        extractor = SuperhentaisIE(ydl)
        extractor._download_webpage = Mock(side_effect=[main_html, player_html])
        with pytest.raises(ExtractorError, match='token'):
            extractor._real_extract('https://superhentais.com.br/video/juurin-oukoku-01-online/')


def test_extracts_direct_video_fallback():
    main_html = '<h1>Episódio Teste</h1><div id="playVideo"><video src="/media/ep1.mp4"></video></div>'
    with YoutubeDL({'quiet': True}) as ydl:
        extractor = SuperhentaisIE(ydl)
        extractor._download_webpage = Mock(return_value=main_html)
        result = extractor._real_extract('https://superhentais.com.br/video/ep-teste/')

    assert result['url'] == 'https://superhentais.com.br/media/ep1.mp4'
    assert result['title'] == 'Episódio Teste'
    assert result['http_headers'] == {'Referer': 'https://superhentais.com.br/video/ep-teste/'}

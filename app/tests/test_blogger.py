import json
from unittest.mock import Mock
import pytest
from yt_dlp import YoutubeDL
from yt_dlp.utils import ExtractorError
from blogger import BloggerIE


def test_new_player_preserves_signed_urls_and_quality():
    video = 'https://example.com/video?itag=22&signature=a%2Bb&other=value'
    payload = [None, None, [[video]], None, 'Test video', 'test-id']
    framed = ")]}'\n123\n" + json.dumps([['wrb.fr', 'WcwnYd', json.dumps(payload)]])
    with YoutubeDL({'quiet': True}) as ydl:
        extractor = BloggerIE(ydl)
        extractor._download_webpage = Mock(side_effect=[
            'window.WIZ_global_data = {"FdrFJe":"sid","cfb2h":"build"};', framed])
        result = extractor._real_extract('https://www.blogger.com/video.g?token=abc')
    assert result['formats'][0]['url'] == video
    assert result['formats'][0]['height'] == 720
    assert result['id'] == 'test-id'
    call = extractor._download_webpage.call_args
    assert call.kwargs['query']['rpcids'] == 'WcwnYd'


def test_empty_rpc_is_actionable_error():
    with pytest.raises(ExtractorError, match='Blogger'):
        BloggerIE._payload(")]}'\n10\n[]\n")


def test_invalid_rpc_frame_does_not_crash():
    with pytest.raises(ExtractorError):
        BloggerIE._payload('[123, null, ["wrb.fr", "WcwnYd", "invalid json"]]')

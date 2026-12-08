import json
from pathlib import Path
import shutil
from types import SimpleNamespace

import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
import pytest
from media_merge import merge_files, register_merge_routes, run_media


@pytest.mark.asyncio
async def test_real_merge_order_silent_video_and_audio(tmp_path):
    if not shutil.which('ffmpeg'):
        pytest.skip('FFmpeg is required')
    sources = []
    for index, color in enumerate(('red', 'blue')):
        source = tmp_path / f'in-{index}.mp4'
        await run_media('ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i',
                        f'color={color}:s=160x120:d=0.5', str(source))
        sources.append(source)
    result = tmp_path / 'output.mp4'
    await merge_files(sources, result, tmp_path, False)
    metadata = json.loads(await run_media('ffprobe', '-v', 'error', '-show_streams',
                                         '-show_format', '-of', 'json', str(result)))
    assert [s['codec_type'] for s in metadata['streams']] == ['video', 'audio']
    assert 0.9 < float(metadata['format']['duration']) < 1.5
    pixels = await run_media('ffmpeg', '-v', 'error', '-i', str(result), '-vf',
                             'scale=1:1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-')
    assert pixels[0] > pixels[2] and pixels[-1] > pixels[-3]
    for index, source in enumerate(sources):
        await run_media('ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i',
                        'sine=frequency=440:duration=0.5', str(tmp_path / f'a-{index}.wav'))
    await merge_files([tmp_path / 'a-0.wav', tmp_path / 'a-1.wav'], tmp_path / 'out.m4a', tmp_path, True)
    assert (tmp_path / 'out.m4a').stat().st_size > 0
    assert all(source.exists() for source in sources)


@pytest.mark.asyncio
async def test_upload_rejects_single_file_without_creating_output(tmp_path):
    routes = web.RouteTableDef()
    register_merge_routes(routes, SimpleNamespace(URL_PREFIX='/', DOWNLOAD_DIR=str(tmp_path)))
    app = web.Application()
    app.add_routes(routes)
    async with TestClient(TestServer(app)) as client:
        form = aiohttp.FormData()
        form.add_field('format', 'mp4')
        form.add_field('files', b'not video', filename='clip.mp4')
        response = await client.post('/merge-upload', data=form)
        assert response.status == 400
    assert not list(tmp_path.iterdir())

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import asyncio

import pytest
from final_filename import apply_final_name, validate_final_name
from ytdl import Download, DownloadInfo, DownloadQueue, PersistentQueue


def info():
    return DownloadInfo('test', 'Original', 'https://example.com/video', 'best',
                        'video', 'auto', 'mp4', '', '', None, None, 0, False, None)


def transfer(root):
    return Download(str(root), str(root), '%(title)s.%(ext)s', '%(title)s.%(ext)s', 'best', 'mp4', {}, info())


def config(root):
    return SimpleNamespace(STATE_DIR=str(root / 'state'), DOWNLOAD_DIR=str(root),
                           AUDIO_DOWNLOAD_DIR=str(root), TEMP_DIR=str(root),
                           MAX_CONCURRENT_DOWNLOADS='3', TRANSCRIPTION_ENABLED=False,
                           CUSTOM_DIRS=True, CREATE_CUSTOM_DIRS=True, CLEAR_COMPLETED_AFTER='0')


@pytest.mark.parametrize('name', ['', '..', '../escape', 'a/b', 'a\\b', 'a\x00b', 'a\nb'])
def test_invalid_names_cannot_be_paths(name):
    with pytest.raises(ValueError):
        validate_final_name(name)


def test_extension_and_collision_preserve_existing_files(tmp_path):
    download = transfer(tmp_path)
    download.info.filename = 'original.mp4'
    download.info.final_name = 'Novo nome.mp4'
    (tmp_path / 'original.mp4').write_bytes(b'complete-media')
    (tmp_path / 'Novo nome.mp4').write_bytes(b'existing')
    apply_final_name(download)
    assert download.info.filename == 'Novo nome (2).mp4'
    assert (tmp_path / download.info.filename).read_bytes() == b'complete-media'
    assert (tmp_path / 'Novo nome.mp4').read_bytes() == b'existing'
    assert not (tmp_path / 'original.mp4').exists()
    apply_final_name(download)
    assert download.info.filename == 'Novo nome (2).mp4'


def test_source_outside_download_directory_is_rejected(tmp_path):
    root = tmp_path / 'downloads'
    root.mkdir()
    outside = tmp_path / 'outside.mp4'
    outside.write_bytes(b'untouched')
    download = transfer(root)
    download.info.filename = '../outside.mp4'
    download.info.final_name = 'new'
    with pytest.raises(ValueError):
        apply_final_name(download)
    assert outside.read_bytes() == b'untouched'


@pytest.mark.asyncio
async def test_latest_name_is_applied_only_after_transfer_finishes_and_persisted(tmp_path):
    queue = DownloadQueue(config(tmp_path), AsyncMock())
    download = transfer(tmp_path)
    queue.queue.put(download)
    async def start(*_):
        download.info.status = 'downloading'
        download.info.filename = 'original.mp4'
        (tmp_path / 'original.mp4.part').write_bytes(b'partial')
        assert (await queue.rename_download(download.info.url, 'Primeiro'))['status'] == 'ok'
        assert (await queue.rename_download(download.info.url, 'Último'))['status'] == 'ok'
        assert (tmp_path / 'original.mp4.part').exists()
        assert not (tmp_path / 'Último.mp4').exists()
        (tmp_path / 'original.mp4').write_bytes(b'complete')
        download.info.status = 'finished'
    download.start = start
    await queue._DownloadQueue__start_download(download)
    await asyncio.sleep(0)
    assert (tmp_path / 'Último.mp4').read_bytes() == b'complete'
    assert queue.done.get(download.info.url).info.filename == 'Último.mp4'
    restored = queue.done.saved_items()[0][1]
    assert restored.final_name == 'Último'
    assert restored.filename == 'Último.mp4'
    queue.close()


@pytest.mark.asyncio
async def test_completed_download_can_be_renamed_after_restart(tmp_path):
    queue = DownloadQueue(config(tmp_path), AsyncMock())
    download = transfer(tmp_path)
    download.info.status = 'finished'
    download.info.filename = 'original.mp4'
    (tmp_path / 'original.mp4').write_bytes(b'complete')
    queue.done.put(download)
    queue.close()
    restored = DownloadQueue(config(tmp_path), AsyncMock())
    response = await restored.rename_download(download.info.url, 'Final')
    assert response['status'] == 'ok'
    assert (tmp_path / 'Final.mp4').read_bytes() == b'complete'
    assert restored.done.saved_items()[0][1].filename == 'Final.mp4'
    restored.close()


@pytest.mark.asyncio
async def test_finalization_refuses_late_changes(tmp_path):
    queue = DownloadQueue(config(tmp_path), AsyncMock())
    download = transfer(tmp_path)
    download.final_name_locked = True
    queue.queue.put(download)
    result = await queue.rename_download(download.info.url, 'Late')
    assert result['status'] == 'error'
    assert download.info.final_name == ''
    queue.close()


@pytest.mark.asyncio
async def test_rename_api_validates_and_delegates(monkeypatch):
    import main
    from unittest.mock import MagicMock
    from aiohttp import web
    import json
    fake_queue = SimpleNamespace(rename_download=AsyncMock(return_value={'status': 'ok'}))
    monkeypatch.setattr(main, 'dqueue', fake_queue)
    request = MagicMock()
    request.json = AsyncMock(return_value={'id': 'download-key', 'name': 'Novo nome'})
    response = await main.rename_download(request)
    assert json.loads(response.text)['status'] == 'ok'
    fake_queue.rename_download.assert_awaited_once_with('download-key', 'Novo nome')
    request.json = AsyncMock(return_value={'id': 'download-key', 'name': []})
    with pytest.raises(web.HTTPBadRequest):
        await main.rename_download(request)

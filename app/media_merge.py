"""Ordered media merging for the local web application."""
import asyncio
import json
import os
from pathlib import Path
import tempfile
import uuid

from aiohttp import web


async def run_media(*args):
    process = await asyncio.create_subprocess_exec(
        *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        output, error = await process.communicate()
    except BaseException:
        if process.returncode is None:
            process.kill()
        await process.wait()
        raise
    if process.returncode:
        raise ValueError('Não foi possível processar um dos arquivos. Verifique se o formato selecionado corresponde ao conteúdo e se há espaço livre.')
    return output


async def merge_files(inputs, output, work, audio_only):
    """Normalize each input, then concatenate in precisely the supplied order."""
    segments = []
    for index, source in enumerate(inputs):
        segment = work / f'segment-{index}.{ "m4a" if audio_only else "mp4"}'
        common = ['ffmpeg', '-nostdin', '-y', '-v', 'error', '-protocol_whitelist', 'file,pipe', '-i', str(source)]
        if audio_only:
            options = ['-vn', '-map', '0:a:0', '-c:a', 'aac', '-ar', '48000', '-ac', '2']
        else:
            metadata = json.loads(await run_media(
                'ffprobe', '-v', 'error', '-protocol_whitelist', 'file,pipe',
                '-show_streams', '-of', 'json', str(source)))
            has_audio = any(s.get('codec_type') == 'audio' for s in metadata.get('streams', []))
            options = ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
                       '-map', '0:v:0', '-map', '0:a:0' if has_audio else '1:a:0',
                       '-vf', 'scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23',
                       '-c:a', 'aac', '-ar', '48000', '-ac', '2', '-shortest']
        await run_media(*common, *options, str(segment))
        segments.append(segment)
    manifest = work / 'segments.txt'
    manifest.write_text('\n'.join(f"file '{segment.name}'" for segment in segments))
    await run_media('ffmpeg', '-nostdin', '-y', '-v', 'error',
                    '-protocol_whitelist', 'file,pipe', '-f', 'concat', '-safe', '1',
                    '-i', str(manifest), '-map', '0:v?', '-map', '0:a:0',
                    '-c', 'copy', '-movflags', '+faststart', str(output))


def register_merge_routes(routes, config):
    semaphore = asyncio.Semaphore(1)

    @routes.post(config.URL_PREFIX + 'merge-upload')
    async def merge_upload(request):
        # A single local conversion at a time prevents unbounded FFmpeg processes.
        if semaphore.locked():
            raise web.HTTPServiceUnavailable(reason='Já há uma união em andamento. Aguarde a conclusão.')
        async with semaphore:
            reader = await request.multipart()
            audio_only = False
            name = 'Sequência MeTube'
            inputs = []
            with tempfile.TemporaryDirectory(prefix='metube-merge-') as directory:
                work = Path(directory)
                total = 0
                while part := await reader.next():
                    if part.name == 'format':
                        value = (await part.text()).strip()
                        if value not in ('mp4', 'm4a'):
                            raise web.HTTPBadRequest(reason='Escolha MP4 ou M4A.')
                        audio_only = value == 'm4a'
                    elif part.name == 'name':
                        name = (await part.text()).strip()
                    elif part.name == 'files':
                        if len(inputs) >= 50:
                            raise web.HTTPBadRequest(reason='Selecione até 50 arquivos por vez.')
                        target = work / f'input-{len(inputs)}'
                        with target.open('xb') as destination:
                            while chunk := await part.read_chunk(size=1024 * 1024):
                                total += len(chunk)
                                if total > 10 * 1024 ** 3:
                                    raise web.HTTPRequestEntityTooLarge(max_size=10 * 1024 ** 3, actual_size=total)
                                await asyncio.to_thread(destination.write, chunk)
                        inputs.append(target)
                if len(inputs) < 2:
                    raise web.HTTPBadRequest(reason='Selecione pelo menos dois arquivos.')
                # Reuse the project's filename sanitizer, never a user-supplied path.
                from ytdl import _sanitize_path_component
                stem = _sanitize_path_component(Path(name).name)[:100] or 'Sequência MeTube'
                extension = 'm4a' if audio_only else 'mp4'
                result = work / f'output.{extension}'
                try:
                    await merge_files(inputs, result, work, audio_only)
                except ValueError as exc:
                    raise web.HTTPUnprocessableEntity(reason=str(exc)) from exc
                root = Path(config.DOWNLOAD_DIR).resolve()
                root.mkdir(parents=True, exist_ok=True)
                filename = f'{stem}-{uuid.uuid4().hex[:8]}.{extension}'
                destination = root / filename
                try:
                    # Exclusive creation preserves pre-existing downloads even on collision.
                    with destination.open('xb') as output, result.open('rb') as source:
                        while chunk := await asyncio.to_thread(source.read, 1024 * 1024):
                            await asyncio.to_thread(output.write, chunk)
                except BaseException:
                    # Only remove the file this request created.
                    if 'output' in locals():
                        destination.unlink(missing_ok=True)
                    raise
                return web.json_response({'status': 'ok', 'filename': filename})

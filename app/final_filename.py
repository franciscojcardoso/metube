"""Apply a user-selected media basename after yt-dlp finishes all processing."""
import os
from pathlib import Path
import unicodedata


def validate_final_name(value):
    from ytdl import _sanitize_path_component
    if not isinstance(value, str):
        raise ValueError('Informe um nome para o arquivo.')
    value = value.strip()
    if not value or value in ('.', '..') or any(c in value for c in '/\\') or any(unicodedata.category(c).startswith('C') for c in value):
        raise ValueError('Use um nome sem barras, caminhos ou caracteres de controle.')
    suffix = Path(value).suffix.lower()
    if suffix in {'.mp4', '.mkv', '.webm', '.mov', '.avi', '.mp3', '.m4a', '.wav', '.opus', '.flac', '.aac', '.ogg'}:
        value = value[:-len(suffix)].strip()
    value = _sanitize_path_component(value).strip(' .')
    if not value or len(value.encode('utf-8')) > 180:
        raise ValueError('Use um nome de até 180 bytes (menos caracteres se houver acentos).')
    return value


def apply_final_name(download):
    """Rename only the finalized primary media, never partial files or sidecars."""
    from ytdl import _is_within_directory
    info = download.info
    name = getattr(info, 'final_name', '')
    if not name or not getattr(info, 'filename', None):
        return
    name = validate_final_name(name)
    root = os.path.realpath(download.download_dir)
    source = os.path.realpath(os.path.join(root, info.filename))
    if not _is_within_directory(root, source) or not os.path.isfile(source):
        raise ValueError('O arquivo final não está disponível na pasta de downloads.')
    parent = os.path.dirname(source)
    extension = Path(source).suffix
    candidate = os.path.join(parent, name + extension)
    if candidate == source:
        info.rename_error = None
        return
    index = 2
    while True:
        if candidate == source:
            info.rename_error = None
            return
        if not _is_within_directory(root, os.path.realpath(candidate)):
            raise ValueError('O destino deve ficar dentro da pasta de downloads.')
        try:
            # Atomic exclusive publication: never replace an existing file.
            os.link(source, candidate)
            break
        except FileExistsError:
            candidate = os.path.join(parent, f'{name} ({index}){extension}')
            index += 1
    try:
        os.unlink(source)
    except OSError:
        os.unlink(candidate)
        raise
    info.filename = os.path.relpath(candidate, root)
    info.size = os.path.getsize(candidate)
    info.rename_error = None

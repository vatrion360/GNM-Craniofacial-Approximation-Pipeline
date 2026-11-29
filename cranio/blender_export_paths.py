"""Destinations shared by the Export step file selectors and saved-fit jobs."""
import os
from pathlib import Path
import re

import bpy


def default_folder():
    return Path.home() / 'GNM Exports'


def _path(value, base):
    if value.startswith('//'):
        base = Path(bpy.data.filepath).parent if bpy.data.filepath else default_folder()
        value = value[2:]
    path = Path(value).expanduser()
    if not path.is_absolute() and (path.drive or path.root):
        raise ValueError(f'Choose an absolute export path: {value}')
    return base / path


def export_folder(scene, directory=''):
    base = default_folder()
    # A picker or a scripted absolute destination overrides the scene preference.
    configured = scene.gnm_record.output_parent
    if directory and Path(directory).is_absolute() and not directory.startswith('//'):
        folder = Path(directory)
    else:
        folder = _path(directory, _path(configured, base)) if directory else _path(configured, base)
    if folder.exists() and not folder.is_dir():
        raise ValueError(f'Choose a folder, not a file: {folder}')
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def export_file(scene, value, default):
    raw = os.fspath(value)
    if raw and (Path(raw).is_absolute() or raw.startswith('//')):
        path = _path(raw, Path.home())
    else:
        path = _path(raw, export_folder(scene))
    if not raw or raw.endswith(('/', '\\')) or path.is_dir():
        path /= default
    suffix = Path(default).suffix
    if not path.suffix:
        path = path.with_suffix(suffix)
    elif path.suffix.lower() != suffix:
        raise ValueError(f'Choose a {suffix} filename: {path}')
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def error_message(exc, destination=''):
    if isinstance(exc, PermissionError):
        path = exc.filename2 or exc.filename or destination
        return f'Access denied: {path}. Choose a writable export folder or close the destination file if it is open.'
    return str(exc)


def image_stem(name):
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name).rstrip(' .') or 'GNM'
    if re.match(r'^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)', stem, re.IGNORECASE):
        stem = '_' + stem
    return stem


def publish_captures(staged, folder, filenames):
    """Keep an earlier set of views together when Windows locks one of the files."""
    backups = staged / 'previous'
    backups.mkdir()
    replaced = []
    published = []
    try:
        for name in filenames:
            target = folder / name
            if target.is_dir():
                raise ValueError(f'The image destination is a folder: {target}')
            if target.exists():
                os.replace(target, backups / name)
                replaced.append(name)
        for name in filenames:
            os.replace(staged / name, folder / name)
            published.append(name)
    except (OSError, ValueError):
        for name in published:
            if name not in replaced:
                (folder / name).unlink()
        for name in replaced:
            os.replace(backups / name, folder / name)
        raise

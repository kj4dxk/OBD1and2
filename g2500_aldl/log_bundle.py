"""Portable ALDL recordings, including decoder settings and optional bookmarks."""
import csv
from pathlib import Path
import tempfile
import zipfile

from .decoder import DecoderConfig


def export_bundle(source,destination):
    source=Path(source)
    metadata=source.with_suffix('.meta.toml')
    if metadata.is_file():meta=metadata.read_bytes()
    else:
        with source.open(encoding='utf-8-sig',newline='') as stream:
            fields=next(csv.reader(stream,delimiter='\t'),[])
        size=sum(field.startswith('RAW:') for field in fields)
        if size not in (20,23):raise ValueError('A decoder metadata file is required for this log.')
        cfg=DecoderConfig(data_standard={20:'a058',23:'a179'}[size])
        meta=(f'format_version = 1\n[decoder]\ndata_standard = "{cfg.data_standard}"\n'
              f'tps_min_voltage = {cfg.tps_min_voltage}\ntps_max_voltage = {cfg.tps_max_voltage}\n').encode()
    with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        archive.write(source,'recording.txt')
        archive.writestr('recording.meta.toml',meta)
        marks=source.with_suffix('.marks.jsonl')
        if marks.is_file():archive.write(marks,'recording.marks.jsonl')


def unpack_bundle(source,folder):
    """Extract only known entries to fixed names in a private temporary directory."""
    target=Path(folder)
    with zipfile.ZipFile(source) as archive:
        for name in ('recording.txt','recording.meta.toml','recording.marks.jsonl'):
            if name in archive.namelist():
                (target/name).write_bytes(archive.read(name))
    path=target/'recording.txt'
    if not path.is_file() or not path.with_suffix('.meta.toml').is_file():
        raise ValueError('Incomplete ALDL bundle.')
    return path

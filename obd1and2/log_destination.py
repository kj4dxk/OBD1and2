"""Shared desktop log destination and configuration controls."""
from pathlib import Path

from g2500_aldl.storage import application_directory


def destination(settings=None):
    if settings is None:
        from .session import load_config
        settings = load_config()
    value = settings.get('log_directory', '')
    return Path(value).expanduser() if value else application_directory() / 'OBD1and2-ALDL'


def save_destination(folder):
    from .session import load_config, save_config
    path = Path(folder).expanduser().resolve()
    if not path.is_dir():
        raise ValueError('Choose an existing log folder.')
    # Verify access without touching any recordings.
    import tempfile
    with tempfile.TemporaryFile(dir=path):
        pass
    settings = load_config()
    settings['log_directory'] = str(path)
    save_config(settings)
    return path


def recordings(folder):
    """Return supported recordings, excluding metadata and bookmark sidecars."""
    root = Path(folder)
    paths = {p for pattern in ('*_LOG.txt', '*_LOG.jsonl', '*_OBD2.jsonl', '*.aldl')
             for p in root.glob(pattern) if p.is_file() and not p.name.endswith('.marks.jsonl')}
    return sorted(paths, key=lambda p: p.stat().st_mtime_ns, reverse=True)


def protocol(path):
    return 'obd2' if Path(path).suffix.lower() == '.jsonl' else 'obd1'


def export_recording(path, target):
    """Keep ALDL decoder metadata and bookmarks with text exports."""
    import shutil
    path, target = Path(path), Path(target)
    if path.suffix.lower()=='.txt' and target.suffix.lower()=='.aldl':
        from g2500_aldl.log_bundle import export_bundle
        export_bundle(path,target)
    else:
        shutil.copyfile(path,target)
        if path.suffix.lower()=='.txt':
            for suffix in ('.meta.toml','.marks.jsonl'):
                sidecar=path.with_suffix(suffix)
                if sidecar.is_file():shutil.copyfile(sidecar,target.with_suffix(suffix))


def destination_control(parent, on_saved):
    from tkinter import filedialog, messagebox, ttk
    frame = ttk.LabelFrame(parent, text='Log destination', padding=8)
    current = destination()
    ttk.Label(frame, text=str(current), wraplength=650).pack(anchor='w', fill='x')

    def choose():
        folder = filedialog.askdirectory(parent=parent, title='Choose log destination',
                                         initialdir=str(current), mustexist=True)
        if not folder:
            return
        try:
            selected = save_destination(folder)
        except (OSError, ValueError) as exc:
            messagebox.showerror('Log destination', str(exc), parent=parent)
            return
        if selected != current:
            on_saved()

    ttk.Button(frame, text='Choose log folder…', command=choose).pack(anchor='w', pady=(5, 0))
    return frame

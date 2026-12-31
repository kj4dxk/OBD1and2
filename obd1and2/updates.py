"""User-initiated updates for the portable Windows application."""
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import tempfile
import threading
import urllib.request

from . import __version__

REPO = 'kj4dxk/OBD1and2'
API = f'https://api.github.com/repos/{REPO}/releases/latest'
LIMIT = 160_000_000


def version(tag):
    if not re.fullmatch(r'\d{4}\.\d{2}\.\d{2}\.\d{4}', tag):
        raise ValueError('Expected a Windows release version')
    return tuple(map(int, tag.split('.')))


def select_release(data):
    tag = data['tag_name']
    if data['draft'] or data['prerelease'] or version(tag) <= version(__version__):
        return None
    url = f'https://github.com/{REPO}/releases/download/{tag}/OBD1and2.exe'
    for asset in data['assets']:
        if asset['name'] == 'OBD1and2.exe' and asset['browser_download_url'] == url:
            digest = asset.get('digest') or ''
            if not re.fullmatch('sha256:[0-9a-f]{64}', digest) or not 0 < asset['size'] <= LIMIT:
                raise ValueError('Invalid GitHub digest or file size')
            return tag, url, asset['size'], digest[7:]
    raise ValueError('The Windows download was not found in the latest release')


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent':'OBD1and2-Windows', 'Cache-Control':'no-cache'})
    response = urllib.request.urlopen(request, timeout=30)
    if response.status != 200 or not response.url.startswith('https://'):
        response.close()
        raise ValueError('Expected an HTTPS download')
    return response


def latest():
    with fetch(API) as response:
        return select_release(json.loads(response.read(2_000_000)))


def stage(release, directory):
    _, url, size, digest = release
    sha = hashlib.sha256()
    fd, path = tempfile.mkstemp(prefix='OBD1and2-', suffix='.part', dir=directory)
    path = Path(path)
    try:
        with os.fdopen(fd, 'wb') as output, fetch(url) as response:
            total = 0
            while block := response.read(65536):
                if not total and not block.startswith(b'MZ'):
                    raise ValueError('Invalid Windows executable')
                total += len(block)
                if total > size:
                    raise ValueError('Download exceeds release size')
                sha.update(block)
                output.write(block)
            if total != size or sha.hexdigest() != digest:
                raise ValueError('GitHub checksum or size mismatch')
        return path
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def replace_portable(target, path, digest, launch):
    """Keep the old executable available until its replacement is running."""
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
            raise ValueError('The staged download changed after verification')
    backup = target.with_suffix('.exe.previous')
    target.replace(backup)
    try:
        path.replace(target)
        launch(target)
    except Exception:
        backup.replace(target)
        raise


def launch_swap(path, digest):
    def launch(exe):
        subprocess.Popen([str(exe)], cwd=exe.parent,
                         env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT='1'))
    replace_portable(Path(sys.executable), path, digest, launch)


def check(button):
    from tkinter import messagebox
    root = button.winfo_toplevel()
    if getattr(root, 'update_busy', False):
        return
    root.update_busy = True
    button.configure(text='Checking GitHub...', state='disabled')
    results = queue.Queue()

    def worker():
        try:
            release = latest()
            path = stage(release, Path(sys.executable).parent) if release and getattr(sys, 'frozen', False) else None
            results.put((release, path, None))
        except Exception as exc:
            results.put((None, None, str(exc)))

    def poll():
        try:
            release, path, error = results.get_nowait()
        except queue.Empty:
            root.after(150, poll)
            return
        root.update_busy = False
        if not button.winfo_exists():
            if path:
                path.unlink(missing_ok=True)
            return
        button.configure(text='Update from GitHub', state='normal')
        if error:
            messagebox.showerror('Update failed', error, parent=root)
        elif not release:
            messagebox.showinfo('Up to date', f'Windows {__version__} is up to date.', parent=root)
        elif not path:
            messagebox.showinfo('Source checkout', f'Windows {release[0]} is available. Update this checkout with Git.', parent=root)
        else:
            if not messagebox.askyesno('Update from GitHub',
                    f'Install Windows {release[0]} over {__version__}?\n\n'
                    'This will end the current session, save logs and restart OBD1and2. '
                    'Save pending configuration edits before updating.', parent=root):
                path.unlink(missing_ok=True)
                return
            if not button.winfo_exists() or not root.install_update(path, release[3]):
                path.unlink(missing_ok=True)

    threading.Thread(target=worker, name='GitHub update', daemon=True).start()
    root.after(150, poll)

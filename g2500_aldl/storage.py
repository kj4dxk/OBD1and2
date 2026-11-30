"""Writable application data lives beside the executable, never in _MEIPASS."""
from pathlib import Path
import sys


def application_directory():
    return Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[1]

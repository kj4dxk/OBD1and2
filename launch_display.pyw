"""Launch ALDLai with its isolated MQTT dependency environment."""
from pathlib import Path
import subprocess
import sys

folder = Path(__file__).resolve().parent
pythonw = folder / '.venv' / 'Scripts' / 'pythonw.exe'
subprocess.Popen([str(pythonw if pythonw.exists() else Path(sys.executable)),
                  str(folder / 'van_display.py')], cwd=folder)

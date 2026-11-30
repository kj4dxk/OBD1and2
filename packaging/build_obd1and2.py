"""Build the portable x64 EXE from a Windows Python environment, without secrets."""
from importlib.metadata import distribution
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--distpath',type=Path,default=ROOT/'dist')
output=parser.parse_args().distpath.resolve()
if sys.platform!='win32' or struct.calcsize('P')!=8:
    raise SystemExit('Build with 64-bit Python on Windows')
staging=ROOT/'build'/'portable-resources'
staging.mkdir(parents=True,exist_ok=True)
notices=staging/'third_party_licenses'
notices.mkdir(exist_ok=True)
shutil.copyfile(Path(sys.base_prefix)/'LICENSE.txt',notices/'Python-LICENSE.txt')
tk_license=Path(sys.base_prefix)/'tcl'/'tk8.6'/'license.terms'
if tk_license.is_file():shutil.copyfile(tk_license,notices/'Tk-license.terms')
shutil.copyfile(ROOT/'packaging/licenses/pyserial-LICENSE.txt',notices/'pyserial-LICENSE.txt')
for package in ('paho-mqtt','pyinstaller','pyserial'):
    dist=distribution(package)
    for file in dist.files or []:
        name=str(file).lower()
        if any(part in name for part in ('/license','/copying','/copyright')):
            original=Path(dist.locate_file(file))
            if original.is_file():
                destination=notices/(package+'-'+original.name)
                shutil.copyfile(original,destination)
version=(ROOT/'g2500_aldl'/'version.txt').read_text().strip()
try:
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True,stderr=subprocess.DEVNULL).strip()
except (OSError,subprocess.CalledProcessError):
    commit=None
(staging/'build-info.json').write_text(json.dumps({
    'version':version,'source_commit':commit,'python':sys.version.split()[0],
    'pyinstaller':distribution('pyinstaller').version,
    'paho_mqtt':distribution('paho-mqtt').version,
},indent=2),encoding='utf-8')
parts=tuple(int(part) for part in version.split('.'))
version_file=staging/'windows-version.txt'
version_file.write_text(f'''VSVersionInfo(
  ffi=FixedFileInfo(filevers={parts!r}, prodvers={parts!r}, mask=0x3f, flags=0,
                   OS=0x40004, fileType=0x1, subtype=0, date=(0,0)),
  kids=[StringFileInfo([StringTable('040904B0',[
    StringStruct('CompanyName','kj4dxk'),
    StringStruct('FileDescription','OBD1and2 portable vehicle diagnostics'),
    StringStruct('FileVersion','{version}'),
    StringStruct('ProductName','OBD1and2'),
    StringStruct('ProductVersion','{version}'),
    StringStruct('OriginalFilename','OBD1and2.exe')])]),
    VarFileInfo([VarStruct('Translation',[1033,1200])])])
''',encoding='utf-8')
command=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile',
         '--distpath',str(output),
         '--windowed','--name','OBD1and2','--noupx','--specpath',str(ROOT/'build'),
         '--icon',str(ROOT/'assets'/'OBD1and2.ico'),
         '--version-file',str(version_file), '--hidden-import','paho.mqtt.client',
         '--copy-metadata','paho-mqtt','--hidden-import','serial.tools.list_ports',
         '--hidden-import','serial.tools.list_ports_windows','--copy-metadata','pyserial']
for source,target in [
    (ROOT/'packaging'/'OBD1and2-README.txt','.'),
    (ROOT/'assets'/'OBD1and2.ico','assets'),(ROOT/'assets'/'OBD1and2.png','assets'),
    (ROOT/'assets'/'ALDLai.ico','assets'),(ROOT/'assets'/'ALDLai.png','assets'),
    (ROOT/'g2500_aldl'/'version.txt','g2500_aldl'),
    (ROOT/'g2500_aldl'/'legacy_profiles.json','g2500_aldl'),
    (ROOT/'g2500_aldl'/'applicability.json','g2500_aldl'),
    (ROOT/'config'/'config.portable.toml','config'),
    (ROOT/'config'/'profiles','config/profiles'),
    (ROOT/'research'/'A179.DS','research'),(ROOT/'research'/'A058.DS','research'),
    (ROOT/'LICENSING.md','.'),(ROOT/'LICENSE-ORIGINAL-CC-BY-SA-3.0.txt','.'),
    (ROOT/'packaging'/'PORTABLE-README.txt','.'),
    (staging/'build-info.json','.'),
    (notices,'third_party_licenses'),
]:
    command+=['--add-data',str(source)+':'+target]
command.append(str(ROOT/'obd1and2_app.py'))
subprocess.run(command,cwd=ROOT,check=True)
print(output/'OBD1and2.exe')

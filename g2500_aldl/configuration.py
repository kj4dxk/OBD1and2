"""ALDLai's versioned TOML application and per-ECM vehicle configuration."""
from dataclasses import dataclass, replace
from pathlib import Path
try:
    import tomllib
except ImportError:  # Python 3.10
    import tomli as tomllib

from .logging_io import documents_directory
from .decoder import DecoderConfig


def default_config_path():
    from .storage import application_directory
    return application_directory() / 'OBD1and2-ALDL' / 'config.toml'


def migrate_legacy_configuration():
    """Copy the previous Documents settings once; leave all old files intact."""
    import json,re,shutil
    destination=default_config_path()
    source=documents_directory()/'ALDLai'/'config.toml'
    if destination.exists() or not source.exists() or destination.resolve()==source.resolve():return
    destination.parent.mkdir(parents=True,exist_ok=True)
    old=source.parent/'profiles'
    if old.exists():
        target=destination.parent/'profiles';target.mkdir(exist_ok=True)
        for profile in old.glob('*.toml'):
            if not (target/profile.name).exists():shutil.copyfile(profile,target/profile.name)
    text=source.read_text(encoding='utf-8')
    # Preserve the explicit selection during this intentional storage migration.
    text=re.sub(r'(?m)^location\s*=.*$',lambda m:'location = '+json.dumps(str(destination.resolve())),text)
    with destination.open('x',encoding='utf-8') as stream:stream.write(text)


def ensure_user_configuration(path=None):
    """Seed missing first-run files from bundled defaults; never overwrite edits."""
    path=Path(path or default_config_path())
    source=Path(__file__).resolve().parents[1]/'config'
    path.parent.mkdir(parents=True,exist_ok=True)
    profiles=path.parent/'profiles'
    profiles.mkdir(exist_ok=True)
    for original,destination in [
        *((source/'profiles'/name,profiles/name) for name in ('16146299.toml','1227747.toml')),
        (source/'config.portable.toml',path),
    ]:
        if destination.exists():continue
        content=original.read_bytes()
        try:
            with destination.open('xb') as stream:
                stream.write(content)
        except FileExistsError:
            pass
    return path


def read_toml(path):
    with Path(path).open('rb') as stream:
        return tomllib.load(stream)


def profile_details(profile_path):
    profile = read_toml(profile_path)
    if profile.get('format_version') != 1:
        raise ValueError('Unsupported ALDLai profile version')
    decoder = profile['decoder']
    if not decoder.get('implemented'):
        raise ValueError('This vehicle profile requires a decoder not implemented by this core')
    selected = DecoderConfig(decoder['tps_min_voltage'],decoder['tps_max_voltage'],decoder.get('data_standard','a179'))
    if selected.profile != decoder['winaldl_profile']:
        raise ValueError('Decoder standard does not match the selected ECM profile')
    if decoder.get('frame_bytes',selected.frame_length) != selected.frame_length:
        raise ValueError('Frame length does not match decoder standard')
    return profile, selected


@dataclass(frozen=True)
class AppConfig:
    profile_path: Path
    vehicle: dict
    ecu: dict
    decoder: DecoderConfig
    serial_number: str
    baudrate: int
    auto_profile: bool = True
    backend: str = 'ft232r_d2xx'
    com_port: str = ''
    com_serial: str = ''
    com_vid: int = 0
    com_pid: int = 0
    com_interface: str = ''
    com_hwid: str = ''

    @classmethod
    def load(cls, path=None):
        if path is None:
            path=ensure_user_configuration()
        path = Path(path or default_config_path())
        data = read_toml(path)
        if data.get('format_version') != 1:
            raise ValueError('Unsupported ALDLai configuration version')
        profile_path = (path.parent / data['active_profile']).resolve()
        profile,selected=profile_details(profile_path)
        transport = data['transport']
        backend=transport['backend']
        if backend not in ('ft232r_d2xx','com'):raise ValueError('Unknown connection backend')
        serial = transport['serial_number']
        baud = transport['baudrate']
        if not isinstance(serial, str) or not serial or type(baud) is not int or baud <= 0:
            raise ValueError('Invalid FT232R transport settings')
        auto=transport.get('auto_profile',True)
        if type(auto) is not bool:raise ValueError('auto_profile must be true or false')
        if selection:=data.get('selection'):
            from .vehicle_catalog import find_application
            match=find_application(selection)
            if match is None:raise ValueError('Unknown saved vehicle selection; open Config to choose again')
            selected=DecoderConfig(selected.tps_min_voltage,selected.tps_max_voltage,match.standard)
            if 'G2500 Vandura' in match.description or 'GMC C1500 2WD' in match.description:
                profile_path=path.parent/'profiles'/('16146299.toml' if match.standard=='a179' else '1227747.toml')
                profile,known=profile_details(profile_path)
                selected=DecoderConfig(known.tps_min_voltage,known.tps_max_voltage,match.standard)
            else:
                profile_path=path
                profile={'vehicle':dict(year=match.year,make='GM',model=match.description,engine=match.engine),
                         'ecu':dict(service_number=match.ecu,physically_verified=False,datastream=match.standard)}
            auto=False
        if baud not in (2400,4800):raise ValueError('WinALDL sampling requires 2400 or 4800 baud')
        options={key:transport.get(key,0 if key in ('com_vid','com_pid') else '') for key in
                 ('com_port','com_serial','com_vid','com_pid','com_interface','com_hwid')}
        for key,value in options.items():
            if key in ('com_vid','com_pid'):
                if type(value) is not int or not 0<=value<=65535:raise ValueError('Invalid USB ID')
            elif not isinstance(value,str) or '\0' in value:raise ValueError('Invalid COM identity')
        if backend=='com' and not options['com_port']:raise ValueError('Choose a COM port in Config')
        return cls(profile_path,profile['vehicle'],profile['ecu'],selected,serial,baud,auto,backend,**options)

    @property
    def connection_label(self):
        return 'COM · '+self.com_port if self.backend=='com' else 'FT232R · D2XX'

    def for_frame_length(self,length):
        if length not in (20,23):raise ValueError('Only the two known frame lengths are supported')
        if length==self.decoder.frame_length:return self
        path=self.profile_path.with_name('1227747.toml' if length==20 else '16146299.toml')
        profile,decoder=profile_details(path)
        if decoder.frame_length!=length:raise ValueError('Detected length does not match vehicle profile')
        return replace(self,profile_path=path,vehicle=profile['vehicle'],ecu=profile['ecu'],decoder=decoder)

    @property
    def title(self):
        v = self.vehicle
        return f"{v['year']} {v['make']} {v['model']}  |  {v['engine']}"

"""Shared decoding for A179/16144288 (23 bytes) and A058/1227747 (20 bytes).

Input is an already framed and bit-decoded ALDL payload, NOT USB/UART bytes.
DecoderConfig(data_standard="a179") selects the published A179 conversions.
The explicit legacy/default API mode preserves WinALDL 1.10a numeric output.
The live application selects A179 through its TOML profile.
"""
from dataclasses import asdict, dataclass
from math import isfinite
from struct import pack, unpack
from ._tables import CONSTANTS as C, FIELDS
from .a179 import FLAG_LABELS, DTC_LABELS, COOLANT_TABLE
from . import a058

PROFILE = '16144288'
EXPECTED_ECM = '16146299'
EXPECTED_MASK = '$99'
FRAME_LENGTH = 23
VEHICLE_VIN = '1GDEG25K8N7501591'


def _f32(value: float) -> float:
    return unpack('<f', pack('<f', value))[0]


@dataclass(frozen=True)
class DecoderConfig:
    tps_min_voltage: float = 0.54
    tps_max_voltage: float = 4.60
    data_standard: str = 'winaldl'

    @property
    def frame_length(self):
        if self.data_standard.startswith('legacy_'):
            from .legacy import profile
            return len(profile(self.data_standard)['fields'])
        return 20 if self.data_standard in ('a058','winaldl1227747') else 23

    @property
    def profile(self):
        if self.data_standard.startswith('legacy_'):return self.data_standard
        return '1227747' if self.frame_length==20 else PROFILE

    @property
    def fields(self):
        if self.data_standard.startswith('legacy_'):
            from .legacy import profile
            return tuple(profile(self.data_standard)['fields'])
        return FIELDS[:self.frame_length]

    @property
    def definitions(self):
        return stream_definitions(self.data_standard)

    @property
    def display_name(self):
        if self.data_standard.startswith('legacy_'):
            from .legacy import profile
            return 'WinALDL '+profile(self.data_standard)['name']
        return self.data_standard.upper()

    def __post_init__(self):
        if self.data_standard not in ('winaldl','a179','a058','winaldl1227747',*(f'legacy_{n}' for n in range(14))):
            raise ValueError('Unknown decoding standard')
        lo, hi = self.tps_min_voltage, self.tps_max_voltage
        if not all(isinstance(v, (int, float)) and isfinite(v) for v in (lo, hi)):
            raise ValueError('TPS limits must be finite numbers')
        if not 0 <= lo <= 2 or not 2.01 <= hi <= 5:
            raise ValueError('TPS limits must be within WinALDL ranges: min 0..2, max 2.01..5 V')


@dataclass(frozen=True)
class Flag:
    register: str
    bit: int
    label: str
    set: bool


@dataclass(frozen=True)
class TroubleCode:
    register: str
    bit: int
    code: int
    label: str
    reserved: bool


@dataclass(frozen=True)
class Snapshot:
    raw: bytes
    prom_id: int
    coolant_c: float
    coolant_f: float
    speed_kph: float
    map_voltage: float
    map_kpa: float
    rpm: int
    tps_voltage: float
    tps_percent: float
    oxygen_voltage: float
    battery_voltage: float
    switch_voltage: float | None
    idle_rpm: float | None
    scaled_tps_percent: float | None
    closed_loop: bool
    data_standard: str = 'winaldl'

    @property
    def profile(self):
        return DecoderConfig(data_standard=self.data_standard).profile

    @property
    def definitions(self):
        return stream_definitions(self.data_standard)

    @property
    def raw_fields(self) -> dict[str, int]:
        return dict(zip(FIELDS, self.raw))

    @property
    def speed_mph(self) -> int:
        return self.raw[5]

    @property
    def iac_steps(self) -> int:
        return self.raw[3]

    @property
    def integrator(self) -> int:
        return self.raw[9]

    @property
    def block_learn(self) -> int:
        return self.raw[18]

    @property
    def knock_count(self) -> int:
        return self.raw[17]

    @property
    def oxygen_cross_count(self) -> int:
        return self.raw[19]

    @property
    def flags(self) -> tuple[Flag, ...]:
        labels=self.definitions[0]
        return tuple(Flag(name, bit, label, bool(self.raw[FIELDS.index(name)] & (1 << bit)))
                     for name, group in labels.items() for bit, label in enumerate(group))

    @property
    def trouble_codes(self) -> tuple[TroubleCode, ...]:
        """Set diagnostic bits, including reserved bits explicitly marked as such."""
        result = []
        for name, group in self.definitions[1].items():
            for bit, label in enumerate(group):
                if self.raw[FIELDS.index(name)] & (1 << bit):
                    code, description = label.split(None, 1)
                    result.append(TroubleCode(name, bit, int(code), description,
                                              'not used' in description.lower()))
        return tuple(result)

    def to_dict(self) -> dict:
        result = asdict(self)
        result.pop('raw')
        result['profile'] = self.profile
        result['raw_hex'] = self.raw.hex()
        result['raw_fields'] = self.raw_fields
        for name in ('speed_mph', 'iac_steps', 'integrator', 'block_learn',
                     'knock_count', 'oxygen_cross_count'):
            result[name] = getattr(self, name)
        result['flags'] = [asdict(f) for f in self.flags]
        result['trouble_codes'] = [asdict(t) for t in self.trouble_codes]
        return result


def stream_definitions(standard):
    if standard.startswith('legacy_'):
        from .legacy import profile
        p=profile(standard)
        return p['flags'],p['dtcs']
    if standard=='a058':return a058.FLAG_LABELS,a058.DTC_LABELS
    if standard=='winaldl1227747':return a058.LEGACY_FLAGS,a058.LEGACY_DTCS
    return FLAG_LABELS,DTC_LABELS


def interpolate_coolant(count, table):
    """Shared linear interpolation, clamped at published table endpoints."""
    if count<=table[0][0]:return table[0][1]
    if count>=table[-1][0]:return table[-1][1]
    for (a,ta),(b,tb) in zip(table,table[1:]):
        if a<=count<=b:return ta+(tb-ta)*(count-a)/(b-a)
    raise ValueError('Invalid coolant table')


def coolant_temperature(raw: int) -> float:
    """WinALDL's fifth-degree coolant polynomial, returned as binary32 Celsius."""
    if type(raw) is not int or not 0 <= raw <= 255:
        raise ValueError('Coolant count must be an integer in 0..255')
    return _f32(((((C['0x449b50'] - raw * C['0x449b58']) * raw
                    - C['0x449b48']) * raw + C['0x449b40']) * raw
                  - C['0x449b38']) * raw + C['0x449b30'])


def decode_frame(payload: bytes | bytearray | memoryview,
                 config: DecoderConfig | None = None) -> Snapshot:
    """Decode the selected profile length; reject truncated or concatenated frames.

    No header/checksum bytes are added or removed. Length checking cannot detect
    shifted or corrupt frames; transport framing must be established by the caller.
    """
    if not isinstance(payload, (bytes, bytearray, memoryview)):
        raise TypeError('payload must be bytes, bytearray, or memoryview')
    raw = bytes(payload)
    if config is None:
        config = DecoderConfig()
    if not isinstance(config, DecoderConfig):
        raise TypeError('config must be DecoderConfig')
    if len(raw) != config.frame_length:
        raise ValueError(f'Expected {config.frame_length} decoded bytes, got {len(raw)}')
    if config.data_standard.startswith('legacy_'):
        from .legacy import decode
        return decode(raw,config)
    a179=config.data_standard=='a179'
    a58=config.data_standard=='a058'
    temp = _f32(interpolate_coolant(raw[4], a058.COOLANT_TABLE if a58 else COOLANT_TABLE)) if a179 or a58 else coolant_temperature(raw[4])
    tps = _f32(raw[8] * (5/255 if a179 else C['0x449ae0']))
    lo, hi = _f32(config.tps_min_voltage), _f32(config.tps_max_voltage)
    # WinALDL intentionally permits negative or >100% results; do not clamp.
    return Snapshot(
        raw=raw, prom_id=raw[1] * 256 + raw[2],
        coolant_c=temp,
        coolant_f=_f32(temp*1.8+32) if a179 else _f32(temp * C['0x449af0'] * C['0x449aec'] + C['0x449ae8']),
        speed_kph=_f32(raw[5] * (1.609344 if a179 else C['0x449ae4'])),
        map_voltage=_f32(raw[6] * (5/255 if a179 else C['0x449ae0'])),
        map_kpa=_f32((raw[6] + C['0x449adc']) * C['0x449ad8']),
        rpm=raw[7] * 25, tps_voltage=tps,
        tps_percent=_f32((tps - lo) * C['0x449c40'] / (hi - lo)),
        oxygen_voltage=_f32(raw[10]/226) if a179 else _f32(raw[10]*0.00434) if a58 else _f32(raw[10] * C['0x449ad4']),
        battery_voltage=_f32(raw[15] * C['0x449af4']),
        switch_voltage=_f32(raw[20] * C['0x449af4']) if len(raw)>20 else None,
        idle_rpm=_f32(raw[21] * C['0x449b2c']) if len(raw)>21 else None,
        scaled_tps_percent=(_f32(raw[22]/2.55) if a179 else _f32(raw[22] * C['0x449b28'])) if len(raw)>22 else None,
        closed_loop=bool(raw[14] & 0x80), data_standard=config.data_standard)

"""Parse and validate WinALDL's tab-delimited combined RAW/SENSOR/flag logs."""
import csv
from dataclasses import dataclass, field
from math import isfinite
from pathlib import Path
from .decoder import DecoderConfig, Snapshot, decode_frame
from ._tables import FIELDS, FLAG_LABELS, DTC_LABELS

@dataclass(frozen=True)
class LogRow:
    line_number: int
    time_seconds: float
    snapshot: Snapshot
    columns: dict[str,str] = field(repr=False)

@dataclass(frozen=True)
class Mismatch:
    line_number: int
    column: str
    logged: str
    decoded: float

@dataclass(frozen=True)
class LogValidation:
    rows: int
    compatible_units: tuple[str,...]
    comparisons: dict[str,int]
    mismatch_counts: dict[str,int]
    examples: dict[str,tuple[Mismatch,...]]

def flag_column(register, label, bit, labels):
    # WinALDL's 1227747 table repeats AIR Divert for bits 0 and 1.
    # Preserve both independent bits without duplicate TSV headers.
    suffix=f' [bit {bit}]' if labels.count(label)>1 else ''
    return register+':'+label+suffix


def read_winaldl_log(path, config: DecoderConfig | None = None):
    """Yield typed rows. RAW: columns are decimal payload bytes, not UART samples.

    A file without RAW columns cannot be reconstructed reliably and is rejected.
    Old WinALDL logs have no metadata. New ALDLai logs include a .meta.toml
    sidecar identifying conversions and TPS endpoints; US sensor units are used.
    """
    metadata=Path(path).with_suffix('.meta.toml')
    if config is None and metadata.exists():
        from .configuration import read_toml
        config=DecoderConfig(**read_toml(metadata)['decoder'])
    with Path(path).open('r',encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f,delimiter='\t')
        fields=reader.fieldnames or []
        if len(fields)!=len(set(fields)):
            raise ValueError('Duplicate log column names')
        frame_fields=(config or DecoderConfig()).fields
        required=['Time']+['RAW:'+name for name in frame_fields]
        if any(name not in fields for name in required):
            raise ValueError(f'Log requires Time and all {len(frame_fields)} RAW: columns for this decoder')
        for columns in reader:
            line=reader.line_num
            if None in columns or any(value is None for value in columns.values()):
                raise ValueError(f'Line {line}: column count does not match header')
            try:
                elapsed=float(columns['Time'])
                if not isfinite(elapsed) or elapsed<0:
                    raise ValueError('invalid time')
                payload=bytes(int(columns['RAW:'+name]) for name in frame_fields)
                snapshot=decode_frame(payload,config)
            except (ValueError,TypeError) as exc:
                raise ValueError(f'Line {line}: invalid time or RAW payload: {exc}') from exc
            yield LogRow(line,elapsed,snapshot,columns)

def _sensor_columns(s: Snapshot,units: str):
    if s.data_standard.startswith('legacy_'):
        return {name:(value,3 if isinstance(value,float) else 0) for name,value in s.sensors.items()}
    # Decimal places are read from FUN_00417470 and its printf-format constants.
    return {
      'PROMID':(s.prom_id,0),'IAC':(s.iac_steps,0),
      'Coolant Temp':(s.coolant_f if units=='us' else s.coolant_c,1),
      'SPEED':(s.speed_mph if units=='us' else s.speed_kph,0),
      'MAP':(s.map_kpa,1),'RPM':(s.rpm,0),'TPS':(s.tps_percent,1),
      'INT':(s.integrator,0),'O2':(s.oxygen_voltage,3),
      'Battery Voltage':(s.battery_voltage,1),'Knock counter':(s.knock_count,0),
      'BLM':(s.block_learn,0),'rich / lean counter':(s.oxygen_cross_count,0),
      'FP / PS Switch Voltage':(s.switch_voltage,1),'Idle RPM':(s.idle_rpm,1),
      'Scaled TPS':(s.scaled_tps_percent,1)}

def validate_winaldl_log(path, config: DecoderConfig | None = None) -> LogValidation:
    """Compare logged sensors/flags with raw-byte decoding under both unit systems.

    Empty files and raw-only files do not prove a unit selection. Numerical tests
    allow half a displayed decimal unit plus tiny floating-point tolerance.
    """
    counts={u:0 for u in ('us','metric')}
    failures={u:0 for u in counts}
    examples={u:[] for u in counts}
    n=0; sensor_checks=0
    metadata=Path(path).with_suffix('.meta.toml')
    for row in read_winaldl_log(path,config):
        n+=1
        for units in counts:
            expected={f'SENSOR:{name}':(value,places) for name,(value,places)
                      in _sensor_columns(row.snapshot,units).items()}
            groups_to_check=row.snapshot.definitions if config is not None or metadata.exists() else (FLAG_LABELS,DTC_LABELS)
            for groups in groups_to_check:
                for register,labels in groups.items():
                    byte=row.snapshot.register(register) if row.snapshot.data_standard.startswith('legacy_') else row.snapshot.raw_fields[register]
                    for bit,label in enumerate(labels):
                        expected[flag_column(register,label,bit,labels)]=(int(bool(byte & (1<<bit))),0)
            for column,(value,places) in expected.items():
                if column not in row.columns:
                    continue
                counts[units]+=1
                if units=='us' and column.startswith('SENSOR:'):
                    sensor_checks+=1
                logged=row.columns[column]
                if value is None:
                    if logged!='': failures[units]+=1
                    continue
                try:
                    actual=float(logged)
                    tolerance=(1e-6 if isinstance(value,int) else 0.5*10**(-places)+1e-6) if column.startswith('SENSOR:') else 0
                    match=isfinite(actual) and abs(actual-value)<=tolerance
                except ValueError:
                    match=False
                if not match:
                    failures[units]+=1
                    if len(examples[units])<10:
                        examples[units].append(Mismatch(row.line_number,column,logged,value))
    compatible=tuple(u for u in counts if n and sensor_checks and failures[u]==0)
    return LogValidation(n,compatible,counts,failures,{u:tuple(v) for u,v in examples.items()})

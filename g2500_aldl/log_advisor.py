"""Offline-first ALDL log review shared by the Windows app and its advisor UI."""
from pathlib import Path

from .configuration import read_toml
from .decoder import DecoderConfig
from .logs import read_winaldl_log


def analyze(path, settings=None):
    path=Path(path)
    import zipfile, tempfile
    if zipfile.is_zipfile(path):
        from .log_bundle import unpack_bundle
        with tempfile.TemporaryDirectory() as folder:
            report,prompt=analyze(unpack_bundle(path,folder),settings)
        return report.replace('recording.txt',path.name),prompt.replace('recording.txt',path.name)
    sidecar=path.with_suffix('.meta.toml')
    config=DecoderConfig(**read_toml(sidecar)['decoder']) if sidecar.is_file() else getattr(settings,'decoder',None)
    if not sidecar.is_file():
        import csv
        with path.open(encoding='utf-8-sig',newline='') as stream:
            size=sum(field.startswith('RAW:') for field in next(csv.reader(stream,delimiter='\t'),[]))
        if size in (20,23) and (config is None or config.frame_length!=size):
            config=DecoderConfig(data_standard={20:'a058',23:'a179'}[size])
    rows=list(read_winaldl_log(path,config))
    if not rows:raise ValueError('No complete ALDL frames in this recording.')
    snapshots=[row.snapshot for row in rows]
    last=snapshots[-1]
    codes=sorted({fault.code for snap in snapshots for fault in snap.trouble_codes if not fault.reserved and fault.code!=12})
    rpms=[s.rpm for s in snapshots];temps=[s.coolant_f for s in snapshots];maps=[s.map_kpa for s in snapshots]
    report=(f"Offline ALDL log review: {path.name}\n"
        f"Stream: {last.data_standard.upper()} · PROM {last.prom_id:04X} · {len(rows)} complete frames · {rows[-1].time_seconds:.1f} seconds.\n"
        f"RPM range: {min(rpms)}–{max(rpms)}; coolant: {min(temps):.1f}–{max(temps):.1f} °F; MAP: {min(maps):.1f}–{max(maps):.1f} kPa.\n"
        f"Latest: {last.rpm} rpm, {last.speed_mph:.1f} mph, coolant {last.coolant_f:.1f} °F, MAP {last.map_kpa:.1f} kPa, "
        f"TPS {last.tps_percent:.1f}%, O2 {last.oxygen_voltage:.3f} V, battery {last.battery_voltage:.1f} V.\n"
        f"Recorded trouble codes (excluding code 12): {', '.join(map(str,codes)) if codes else 'none'}.\n"
        "Offline observations describe the saved samples only. Confirm the installed ECM/calibration and use vehicle-specific service information.")
    if last.data_standard=='a058' and settings is not None:
        try:
            from .c1500_advisor import analyze_log_locally
            report=analyze_log_locally(path,settings)
        except (ValueError,KeyError,TypeError):pass
    prompt=("Analyze the attached GM ALDL log. Separate observations from possible causes, prioritize diagnostic checks, "
        "identify missing measurements, and do not claim a root cause from correlation. Preserve the distinction between "
        "raw bytes and derived values.\n\n"+report+f"\n\nSelected local log: {path.name}. Attach this file in the AI page if it was not carried over.")
    return report,prompt

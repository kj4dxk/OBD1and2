"""Opt-in-by-vehicle features adapted from michaeldonini/aldl.

See docs/C1500-Integration.md for attribution, scope and reference conditions.
The owner enables these additions for every explicit 1227747-family selection.
"""
from types import SimpleNamespace


def supports_vehicle(config, vehicle=None):
    return getattr(config, 'data_standard', None) in ('a058', 'winaldl1227747', 'legacy_0')


def measurements(snapshot):
    """Reuse each selected decoder's conversions, including legacy family 0."""
    from .logs import _sensor_columns
    columns = _sensor_columns(snapshot, 'us')
    names = dict(rpm='RPM', map_kpa='MAP', tps_percent='TPS', oxygen_voltage='O2',
                 coolant_f='Coolant Temp', speed_mph='SPEED', iac_steps='IAC',
                 battery_voltage='Battery Voltage', integrator='INT', block_learn='BLM',
                 knock_count='Knock counter', oxygen_cross_count='rich / lean counter')
    values = {attr: columns.get(name, (None, 0))[0] for attr, name in names.items()}
    raw = snapshot.raw_fields.get('TPS')
    values['tps_voltage'] = raw * .0196 if raw is not None else None
    return SimpleNamespace(**values)


def tps_calibration_color(percent, voltage):
    """Contributor's comparison windows, not a sensor fault determination."""
    if voltage is None or percent is None:
        return '#39ff14'
    if percent <= 1:
        return '#39ff14' if .50 <= voltage <= .70 else '#ff9900'
    if percent >= 95:
        return '#39ff14' if voltage >= 4.40 else '#ff9900'
    return '#39ff14'


COMPARISON_REFERENCES = {
    'RPM': '550-650 RPM', 'Idle RPM': '550-650 RPM',
    'IAC': '10-40 steps', 'Coolant Temp': '195-215 °F',
    'MAP': '28-42 kPa', 'Battery Voltage': '13.5-14.5 V',
}

"""Conditioned nominal references shared by every supported vehicle selection.

These are comparison references, not pass/fail limits. Sources and conditions:
docs/Nominals-Per-Profile.md. Never fill unknown calibrations with invented values.
"""
from .legacy import profile,sensor_unit
from .logging_io import SENSOR_NAMES

SHARED={
    'SPEED':'0 MPH','MAP':'101.325 kPa','TPS':'0 %','Scaled TPS':'0 %',
    'INT':'0 %','BLM':'0 %','O2':'0.450 V','O2AVG':'0.450 V',
    'Battery Voltage':'13.5-14.5 V','BAT':'13.5-14.5 V',
    'BAT (Not in 10k mode)':'13.5-14.5 V',
    'EGRDC':'0 %','EGR':'0 %','Knock Retard (Not in 10k mode)':'0 °',
}
NORTH_AMERICAN_GM={'Coolant Temp':'185-221 °F','IAC':'5-50 steps'}
G2500={
    'IAC':'5-30 steps','Coolant Temp':'196-222 °F','RPM':'525 RPM',
    'Battery Voltage':'13.8-14.2 V','Idle RPM':'525 RPM',
}

def sensor_names(config):
    return tuple(profile(config.data_standard)['sensors']) if config.data_standard.startswith('legacy_') else SENSOR_NAMES

def sensor_references(config,vehicle,snapshot=None):
    standard=config.data_standard
    family=int(standard[7:]) if standard.startswith('legacy_') else (0 if config.profile=='1227747' else 13)
    values=dict(SHARED)
    if family!=4:values.update(NORTH_AMERICAN_GM)
    if family in (7,8):
        values.update({'MAT':'50-140 °F','RPM':'825-975 RPM','IAC':'1-50 steps','BPW':'0.7-2.0 ms'})
    if family in (9,10):values.update({'MAT':'50-194 °F','MAF':'4-7 g/s','BPW':'1-4 ms','LV8':'30-60 counts'})
    engine=(str(vehicle.get('engine','')).split() or [''])[0]
    year=str(vehicle.get('year',''))
    description=str(vehicle.get('model','')).lower()
    # Published 1991 truck controlled-idle table: ranges cover listed gear,
    # transmission/GVWR variants when those details are absent from the chooser.
    if year=='1991' and family in (0,2,13) and 'tbi' in (description+' '+str(vehicle.get('engine','')).lower()):
        reference={'2.8L':'800 RPM','4.3L':'525-650 RPM','5.0L':'500-600 RPM','5.7L':'525-600 RPM','7.4L':'750-800 RPM'}.get(engine)
        if reference:values['RPM']=reference
        values['IAC']='5-20 steps' if engine=='2.8L' else '5-30 steps' if engine in ('5.0L','5.7L','7.4L') else '2-35 steps'
    if 'g2500' in description and engine.startswith('5.7'):values.update(G2500)
    if 'c1500' in description and engine.startswith('5.7') and year=='1991':
        values.update({'RPM':'525 RPM','IAC':'5-30 steps'})
    from .c1500 import supports_vehicle,COMPARISON_REFERENCES
    if supports_vehicle(config):values.update(COMPARISON_REFERENCES)
    # Where available, the ECM command is the reference for otherwise unresolved
    # idle RPM. Do not substitute a mechanical minimum-air adjustment setting.
    if 'RPM' not in values and snapshot is not None:
        target=snapshot.sensors.get('Idle RPM') if hasattr(snapshot,'sensors') else getattr(snapshot,'idle_rpm',None)
        if target is not None and 0<target<4000:values['RPM']=f'{target:g} RPM'
    if standard.startswith('legacy_') and not sensor_unit(standard,'BPW'):values.pop('BPW',None)
    return {name:values.get(name,'') for name in sensor_names(config)}

def flag_reference(label):
    """Stationary warm-idle reference; use meaning, never shared bit offsets."""
    text=' '.join(label.lower().replace('_',' ').replace('flag','').split())
    if 'not used' in text or 'unused' in text:return ''
    if any(term in text for term in ('factory test','diagnostic mode','diagnostic switch','aldl mode','clear flood','clear-flood','low battery','vss pulse','road speed pulse')):return '0'
    if text in ('idle','idle condition','closed loop','closed-loop oxygen feedback active'):return '1'
    if 'not closed loop' in text:return '0'
    if 'tcc locked' in text or 'torque converter clutch locked' in text:return '0'
    if 'park/neutral' in text or 'park / neutral' in text:return '1'
    if 'no a/c requested' in text or 'no air-conditioning request' in text:return '1'
    if text in ('a/c requested','a/c request'):return '0'
    return ''

def is_reference_pulse(label):
    text=label.lower()
    return 'reference pulse' in text or 'drp' in text

"""WinALDL 1.10a families, sharing generated conversions and one snapshot model.

These are WinALDL-compatible interpretations, not newly verified GM definitions.
Published A179/A058 remain separate and take precedence for existing vehicles.
"""
import json,re
from pathlib import Path
from dataclasses import dataclass,asdict
from . import _legacy_conversions as conversions

PROFILES=json.loads(Path(__file__).with_name('legacy_profiles.json').read_text())

def profile(standard):
    return PROFILES[int(standard.removeprefix('legacy_'))]

def key(name):
    return re.sub(r'[^a-z0-9]+','_',name.lower()).strip('_')

def sensor_unit(standard,name):
    # These original decoders expose an unscaled BPW count, unlike the MPI
    # decoders that explicitly multiply the combined word by 0.0153 ms/count.
    if name=='BPW' and profile(standard)['index'] in (1,3):return ''
    return NAMES.get(name,('', ''))[1]

NAMES={
 'PROMID':('PROM / calibration ID',''), 'IAC':('Idle Air Control','steps'),
 'Coolant Temp':('Coolant Temperature','°F'), 'SPEED':('Vehicle Speed','MPH'),
 'MAP':('Manifold Absolute Pressure','kPa'), 'RPM':('Engine Speed','RPM'),
 'TPS':('Throttle Position','%'),'INT':('Integrator - short-term fuel trim','counts'),
 'O2':('Oxygen Sensor','V'),'O2AVG':('Average Oxygen Sensor','V'),
 'Battery Voltage':('Battery / System Voltage','V'),'BAT':('Battery Voltage','V'),
 'Knock counter':('Knock Event Counter','events'),'KNOCK_CNT':('Knock Event Counter','events'),
 'BLM':('Block Learn Multiplier','counts'),'rich / lean counter':('Oxygen Cross Counter','counts'),
 'ADVANCE':('Spark Advance','°'),'SAREF':('Spark Reference','°'),
 'MAT':('Manifold Air Temperature','°F'),'IAT':('Intake Air Temperature','°F'),
 'EGRDC':('Exhaust Gas Recirculation Duty Cycle','%'),'EGR':('Exhaust Gas Recirculation','%'),
 'MAF':('Mass Air Flow','g/s'),'BPW':('Base Injector Pulse Width','ms'),
 'IFR':('Injector Fuel Rate','gal/h'),'MC Solenoid DC':('Mixture Control Solenoid Duty Cycle','%'),
 'BARO':('Barometric Sensor Voltage','V'),'SAP':('Spark Advance Position',''),
 'Level':('Level',''), 'LOAD':('Engine Load',''), 'LV8':('Engine Load',''),
 'OLDPA3':('OLDPA3 input',''),
 'FP / PS Switch Voltage':('Fuel Pump / Power Steering Switch Voltage','V'),
 'Idle RPM':('Idle Speed Target','RPM'),'Scaled TPS':('ECM-scaled Throttle Position','%'),
 'Spark Advance (10k mode only)':('Spark Advance - 10k mode only','°'),
 'Knock Retard (Not in 10k mode)':('Knock Retard - outside 10k mode','°'),
 'BAT (Not in 10k mode)':('Battery Voltage - outside 10k mode','V'),
 'MAL CNT (Not in 10k mode)':('Malfunction Counter - outside 10k mode','counts'),
}

@dataclass(frozen=True)
class LegacySnapshot:
    raw: bytes
    data_standard: str
    memory: dict

    @property
    def spec(self):return profile(self.data_standard)
    @property
    def profile(self):return self.data_standard
    @property
    def raw_fields(self):return dict(zip(self.spec['fields'],self.raw))
    @property
    def definitions(self):return self.spec['flags'],self.spec['dtcs']
    @property
    def sensors(self):
        values={n:self.memory[loc['offset']] for n,loc in zip(self.spec['sensors'],self.spec['sensor_locations'])}
        # These fields are multiplexed, not zero-valued readings in the other mode.
        if self.spec['index']==11:
            mode=bool(self.raw[0]&0x20)
            for name in values:
                if ('10k mode only' in name and not mode) or ('Not in 10k mode' in name and mode):values[name]=None
        return values
    def register(self,name):
        if name=='MCUIO3 (Not in 10k mode)':return self.memory.get(0x6c,0)
        return self.raw_fields.get(name,0)
    @property
    def flags(self):
        from .decoder import Flag
        return tuple(Flag(reg,b,label,bool(self.register(reg)&(1<<b)))
                     for reg,labels in self.definitions[0].items() for b,label in enumerate(labels))
    @property
    def trouble_codes(self):
        from .decoder import TroubleCode
        return tuple(TroubleCode(reg,b,int(m[1]),m[2],bool(re.search('not used|unused',label,re.I)))
                     for reg,labels in self.definitions[1].items() for b,label in enumerate(labels)
                     if self.register(reg)&(1<<b) and (m:=re.match(r'(\d+)\s+(.*)',label)))
    @property
    def prom_id(self):return self.sensors['PROMID']
    @property
    def rpm(self):return self.sensors.get('RPM',0)
    @property
    def oxygen_voltage(self):return self.sensors.get('O2',self.sensors.get('O2AVG',0))
    def to_dict(self):
        return dict(profile=self.profile,data_standard=self.data_standard,raw_hex=self.raw.hex(),
                    raw_fields=self.raw_fields,sensors=self.sensors,
                    flags=[asdict(f) for f in self.flags],trouble_codes=[asdict(t) for t in self.trouble_codes])

def decode(raw,config):
    p=profile(config.data_standard)
    return LegacySnapshot(raw,config.data_standard,
        getattr(conversions,f"profile_{p['index']}")(raw,config.tps_min_voltage,config.tps_max_voltage))

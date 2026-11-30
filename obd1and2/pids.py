"""Generic SAE J1979 values; no manufacturer-specific PID claims.

Independent formulas; references documented in docs/OBD2.md.
All numeric fuel trims are correction percentages, already centered on zero.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class PID:
    code: int
    acronym: str
    name: str
    unit: str
    size: int
    decode: object
    nominal: str=''


def word(d):return d[0]*256+d[1]
def percent(d):return d[0]*100/255
def trim(d):return (d[0]-128)*100/128
def temperature(d):return d[0]-40


def readiness(d):
    compression=bool(d[1]&8)
    result={'mil':bool(d[0]&128),'stored_dtc_count':d[0]&127,
            'ignition_type':'compression' if compression else 'spark'}
    for bit,name in enumerate(('misfire','fuel_system','components')):
        result[name+'_ready']=not bool(d[1]&(1<<(bit+4))) if d[1]&(1<<bit) else None
    monitors=({0:'nmhc_catalyst',1:'nox_scr',3:'boost',5:'exhaust_sensor',6:'particulate_filter',7:'egr_vvt'}
              if compression else dict(enumerate(('catalyst','heated_catalyst','evaporative','secondary_air',
                                                   'ac_refrigerant','oxygen_sensor','oxygen_heater','egr_vvt'))))
    for bit,name in monitors.items():result[name+'_ready']=not bool(d[3]&(1<<bit)) if d[2]&(1<<bit) else None
    return result


PIDS={}
def add(code,acronym,name,unit,size,decode,nominal=''):
    PIDS[code]=PID(code,acronym,name,unit,size,decode,nominal)


add(0x01,'MIL / Readiness','MIL, Stored DTC Count and Readiness','',4,readiness)
add(0x02,'Freeze DTC','DTC Associated With Freeze Frame','',2,lambda d:decode_dtcs(d))
add(0x03,'Fuel System','Fuel System Status','',2,lambda d:{'bank1':d[0],'bank2':d[1]})
add(0x04,'Load','Calculated Engine Load','%',1,percent)
add(0x05,'ECT','Engine Coolant Temperature','°C',1,temperature)
for code,bank,longterm in ((6,1,False),(7,1,True),(8,2,False),(9,2,True)):
    add(code,('LTFT' if longterm else 'STFT')+f' B{bank}',
        ('Long-term' if longterm else 'Short-term')+f' Fuel Correction Bank {bank}','%',1,trim,'0%')
add(0x0A,'Fuel Pressure','Fuel Pressure (Gauge)','kPa',1,lambda d:d[0]*3)
add(0x0B,'MAP','Intake Manifold Absolute Pressure','kPa',1,lambda d:d[0])
add(0x0C,'RPM','Engine Speed','RPM',2,lambda d:word(d)/4)
add(0x0D,'Speed','Vehicle Speed','km/h',1,lambda d:d[0])
add(0x0E,'Advance','Ignition Timing Advance','°',1,lambda d:d[0]/2-64)
add(0x0F,'IAT','Intake Air Temperature','°C',1,temperature)
add(0x10,'MAF','Mass Air Flow','g/s',2,lambda d:word(d)/100)
add(0x11,'TPS','Absolute Throttle Position','%',1,percent)
add(0x12,'AIR','Commanded Secondary Air Status','',1,lambda d:d[0])
add(0x13,'O2 Layout','Oxygen Sensor Presence (Two Banks)','',1,lambda d:f'{d[0]:08b}')
for code in range(0x14,0x1C):
    add(code,f'O2 S{code-0x13}','Narrowband Oxygen Voltage / Fuel Correction','',2,
        lambda d:{'voltage_V':d[0]/200,'fuel_correction_percent':None if d[1]==255 else trim(d[1:])})
add(0x1C,'OBD Standard','OBD Compliance Standard','',1,lambda d:d[0])
add(0x1F,'Run Time','Engine Run Time Since Start','s',2,word)
add(0x21,'MIL Distance','Distance With MIL On','km',2,word)
add(0x22,'Rail Pressure','Fuel Rail Pressure Relative to Manifold','kPa',2,lambda d:word(d)*.079)
add(0x23,'Rail Pressure','Fuel Rail Gauge Pressure','kPa',2,lambda d:word(d)*10)
for code in range(0x24,0x2C):
    add(code,f'Wide O2 S{code-0x23}','Wideband Oxygen Equivalence Ratio / Voltage','',4,
        lambda d:{'equivalence_ratio':word(d)/32768,'voltage_V':word(d[2:])/8192})
add(0x2C,'EGR','Commanded EGR','%',1,percent)
add(0x2D,'EGR Error','EGR Error','%',1,trim)
add(0x2E,'Purge','Commanded Evaporative Purge','%',1,percent)
add(0x2F,'Fuel Level','Fuel Tank Level','%',1,percent)
add(0x30,'Warm-ups','Warm-ups Since Codes Cleared','count',1,lambda d:d[0])
add(0x31,'Clear Distance','Distance Since Codes Cleared','km',2,word)
add(0x33,'BARO','Barometric Pressure','kPa',1,lambda d:d[0])
for code in range(0x34,0x3C):
    add(code,f'Wide O2 S{code-0x33}','Wideband Oxygen Equivalence Ratio / Current','',4,
        lambda d:{'equivalence_ratio':word(d)/32768,'current_mA':word(d[2:])/256-128})
for code in range(0x3C,0x40):
    add(code,f'CAT {code-0x3B}','Catalyst Temperature','°C',2,lambda d:word(d)/10-40)
add(0x42,'ECU Voltage','Control Module Voltage','V',2,lambda d:word(d)/1000)
add(0x43,'Abs Load','Absolute Engine Load','%',2,lambda d:word(d)*100/255)
add(0x44,'Commanded EQ','Commanded Equivalence Ratio','',2,lambda d:word(d)/32768,'1')
add(0x45,'Rel TPS','Relative Throttle Position','%',1,percent)
add(0x46,'Ambient','Ambient Air Temperature','°C',1,temperature)
for code,name in ((0x47,'Throttle B'),(0x48,'Throttle C'),(0x49,'Pedal D'),(0x4A,'Pedal E'),(0x4B,'Pedal F'),(0x4C,'Throttle Actuator')):
    add(code,name,name+' Position','%',1,percent)
add(0x4D,'MIL Time','Time With MIL On','min',2,word)
add(0x4E,'Clear Time','Time Since Codes Cleared','min',2,word)
add(0x51,'Fuel Type','Fuel Type','',1,lambda d:d[0])
add(0x52,'Ethanol','Ethanol Fuel Percentage','%',1,percent)
add(0x59,'Abs Rail Pressure','Absolute Fuel Rail Pressure','kPa',2,lambda d:word(d)*10)
add(0x5A,'Rel Pedal','Relative Accelerator Pedal Position','%',1,percent)
add(0x5B,'Hybrid Battery','Hybrid Battery Remaining Life','%',1,percent)
add(0x5C,'Oil Temp','Engine Oil Temperature','°C',1,temperature)
add(0x5D,'Injection Advance','Fuel Injection Timing','°',2,lambda d:word(d)/128-210)
add(0x5E,'Fuel Rate','Engine Fuel Rate','L/h',2,lambda d:word(d)/20)


def decode_pid(code,data):
    spec=PIDS.get(code)
    if spec is None:return {'raw_hex':bytes(data).hex(' ').upper()}
    if len(data)<spec.size:raise ValueError(f'PID {code:02X}: truncated value ({len(data)}/{spec.size} bytes)')
    return spec.decode(data[:spec.size])


def supported_pids(base,data):
    if len(data)!=4:raise ValueError('Supported PID bitmap must contain four bytes')
    bits=int.from_bytes(data,'big')
    return {base+i for i in range(1,33) if bits&(1<<(32-i))}


def decode_dtcs(data):
    if len(data)%2:raise ValueError('DTC payload has an incomplete two-byte code')
    codes=[]
    for a,b in zip(data[::2],data[1::2]):
        if a==b==0:continue
        codes.append('PCBU'[a>>6]+str((a>>4)&3)+f'{a&15:X}{b:02X}')
    return codes

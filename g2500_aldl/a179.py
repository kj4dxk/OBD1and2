"""Application-specific definitions from research/A179.DS (word/bit numbering)."""
from ._tables import FLAG_LABELS as LEGACY_FLAGS, DTC_LABELS as LEGACY_DTCS

FLAG_LABELS={k:list(v) for k,v in LEGACY_FLAGS.items()}
FLAG_LABELS['MW2']=['Road speed pulse occurred (6.25 ms check)',
    'Open-loop idle for AIR switch engagement', 'Reference pulse occurred (6.25 ms check)',
    'Factory test mode (3.9k ohms)', 'Diagnostic mode (0 ohms)', 'ALDL mode (10k ohms)',
    'Regular idle (0=first time, 1=regular)', 'Idle (TPS and speed below calibration thresholds)']
FLAG_LABELS['MWAF1']=['Cranked in clear-flood mode','Learn storage enabled','Low battery',
    'Cold Park-to-Drive air/fuel decay complete','Asynchronous pulse',
    'Closed loop for open-loop-idle condition','Rich mixture (0=lean)','Closed-loop oxygen feedback active']
FLAG_LABELS['MCU2IO']=['AIR switch solenoid engaged','AIR divert solenoid engaged',
    'OF3 governor overspeed light','Torque converter clutch solenoid on',
    'Park/Neutral (0=Drive)','High-gear switch (0=high gear active)',
    'FRTH - Not used','No air-conditioning request']
DTC_LABELS={k:list(v) for k,v in LEGACY_DTCS.items()}
for register,bit,code in [('MALFFLG1',1,23),('MALFFLG2',6,31),('MALFFLG2',7,25)]:
    DTC_LABELS[register][bit]=f'{code}  Not Used'
DTC_LABELS['MALFFLG3'][1]='54  Fuel pump relay malfunction'

# (ADC count, Celsius); endpoint saturation outside the published count range.
COOLANT_TABLE=((0,200),(12,150),(13,145),(14,140),(16,135),(18,130),(21,125),
 (23,120),(26,115),(30,110),(34,105),(39,100),(44,95),(50,90),(56,85),
 (64,80),(72,75),(81,70),(92,65),(102,60),(114,55),(126,50),(139,45),
 (152,40),(165,35),(177,30),(189,25),(199,20),(209,15),(218,10),(225,5),
 (231,0),(237,-5),(241,-10),(245,-15),(247,-20),(250,-25),(251,-30),(253,-40))

def coolant_c(count):
    if count>=253:return -40.0
    for (a,ta),(b,tb) in zip(COOLANT_TABLE,COOLANT_TABLE[1:]):
        if a<=count<=b:return ta+(tb-ta)*(count-a)/(b-a)
    raise ValueError('ADC count outside byte range')

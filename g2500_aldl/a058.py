"""Published A058 / $42 20-byte stream and separate WinALDL compatibility labels."""
from .a179 import FLAG_LABELS as A179_FLAGS, DTC_LABELS as A179_DTCS, COOLANT_TABLE
from ._tables import FLAG_LABELS as SHARED_LEGACY_FLAGS, DTC_LABELS as SHARED_LEGACY_DTCS

FLAG_LABELS={k:list(v) for k,v in A179_FLAGS.items()}
FLAG_LABELS['MW2'][0]='Road speed pulse occurred'
FLAG_LABELS['MW2'][1]='ESC 43B ready for second power enrichment'
FLAG_LABELS['MW2'][2]='Reference pulse occurred'
FLAG_LABELS['MWAF1'][0]='Clear-flood indication (unreliable in A058)'
FLAG_LABELS['MWAF1'][3]='4-3 downshift for TCC unlock'
FLAG_LABELS['MWAF1'][5]='Old high-gear state (0=high gear last time)'
FLAG_LABELS['MCU2IO'][2]='Air-conditioning disabled'
FLAG_LABELS['MCU2IO'][5]='High-gear switch (0=switch open)'
DTC_LABELS={k:list(v) for k,v in A179_DTCS.items()}
DTC_LABELS['MALFFLG2'][6]='31  Governor failure'
# Unlike A179, A058 publishes -40 C at count 255, not 253.
COOLANT_TABLE=COOLANT_TABLE[:-1]+((255,-40),)

LEGACY_FLAGS={k:list(v) for k,v in SHARED_LEGACY_FLAGS.items()}
LEGACY_FLAGS['MW2'][1]='ESC 43B Ready for second Pwr Enrich'
LEGACY_FLAGS['MW2'][7]='Idle / Cool Flag'
LEGACY_FLAGS['MWAF1'][3]='4-3 Downshift for TCC unlock'
LEGACY_FLAGS['MWAF1'][5]='Old High Gear Flag'
LEGACY_FLAGS['MCU2IO'][0]='AIR Divert Solenoid ON'
LEGACY_FLAGS['MCU2IO'][1]='AIR Divert Solenoid ON'
LEGACY_FLAGS['MCU2IO'][6]='Not Used'
LEGACY_DTCS={k:list(v) for k,v in SHARED_LEGACY_DTCS.items()}
LEGACY_DTCS['MALFFLG3'][:4]=['52  CAL Pack missing','53  Not Used',
                          '54  Fuel Pump Relay Faliure','55  ADU error']

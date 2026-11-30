"""Receive wiring for the supported 160-baud streams, not other OBD protocols.

Sources: WinALDL applicability page and GM datastream headers archived at
https://github.com/rchipka/Arduino-ALDL-160-baud/tree/master/datastreams
Unknown resistor requirements stay unknown rather than inheriting another ECU's.
"""
import re

NORMAL_STREAMS={'A001','A003','A008','A028','A030','A033','A035','A040',
                'A041','A058','A059','A068','A083','A084','A090','A104',
                'A136','A137','A179','A195'}
RESISTOR_STREAMS={'A005','A006','A007','A012','A018','A019','A066'}


def connection_notice(application,baudrate=4800):
    """Show software UART sampling rate separately from ECU pulse encoding."""
    index=int(application.standard.removeprefix('legacy_')) if application.standard.startswith('legacy_') else None
    pin='D' if index in (5,6) else 'E'
    streams=set(re.findall(r'\bA\d+\b',application.description))
    if application.standard=='a179':streams={'A179'}
    elif application.standard=='a058':streams={'A058'}
    if index in (5,6):
        resistor='10 kΩ resistor REQUIRED between ALDL B (diagnostic request) and A (ground) for the supported full data stream.'
        if 'A012' in streams:resistor+=' A012 normal mode has only 8 words; this decoder needs the 20-word diagnostic stream.'
    elif streams and streams <= NORMAL_STREAMS:
        resistor='10 kΩ resistor NOT required: the selected stream transmits in normal/open mode. Leave ALDL B unconnected for normal operation.'
        if streams & {'A003','A008'}:resistor+=' Optional 10 kΩ B–A diagnostic mode can change which data is available.'
    else:
        resistor='10 kΩ resistor requirement is NOT VERIFIED for this selection; confirm its factory stream and B–A diagnostic-mode requirements.'
    if application.year in ('Manual','Not listed'):
        resistor+=' Manual family selection does not confirm the installed application.'
    receive=(f'ALDL {pin} → adapter RX; ALDL A → adapter ground.' if index!=4 else
             'Holden connector data/ground pin assignments are NOT VERIFIED; confirm its factory connector diagram before wiring RX and ground.')
    return ('WIRING / BAUD: Receive-only serial RX required: '+receive+' '
            'Use an ALDL-compatible interface or verified TTL-level receive wiring, not a bare ±RS-232 input. '
            'TX data is not required; ALDLai sends no transmit messages.\n'
            +resistor+' Diagnostic mode can change engine operation; do not substitute a direct B–A short.\n'
            +f'ECU data: 160 baud, pulse-width encoded. Software adapter setting: {baudrate} baud, 8N1. '
            'These rates need not match: ALDLai uses WinALDL-style multiple-bit sampling of each ECU pulse, '
            'then reconstructs the 160-baud data; it is not ordinary 160-baud UART reception.')

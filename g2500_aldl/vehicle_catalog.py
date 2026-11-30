"""Factual application catalog from WinALDL's supported-ECM page.

Year/engine are filters, not proof of the installed ECM or calibration.
"""
import json
import re
from pathlib import Path
from dataclasses import dataclass
from .legacy import PROFILES

REFERENCE=json.loads(Path(__file__).with_name('applicability.json').read_text())
PARISIENNE_APPLICATION='Pontiac Parisienne Chevrolet 305 V8, four-barrel carburetor'
C1500_APPLICATION='GMC C1500 2WD pickup, Chevrolet 350 (5.7L) TBI V8, 700R4 automatic (L05) (VIN: K) - A058'

@dataclass(frozen=True)
class Application:
    year: str
    engine: str
    description: str
    standard: str
    ecu: str

def applications():
    result=[Application(r['year'],r['engine'],r['description'],f"legacy_{r['index']}",PROFILES[r['index']]['name'])
            for r in REFERENCE['applications']]
    # Existing, separately researched published definitions remain available.
    result += [Application('1992','5.7L','GMC G2500 Vandura TBI / 700R4 - A179','a179','16146299 / 16144288'),
               Application('1991','5.7L',C1500_APPLICATION,'a058','1227747 (provisional)')]
    original=next(a for a in result if a.year=='1985' and '(LG4)' in a.description)
    result.append(Application('1985','5.0L',PARISIENNE_APPLICATION,original.standard,original.ecu))
    result += [Application(year,'N/A',
                'Holden Commodore VN / VP - confirm installed ECM' if p['index']==4 else 'Manual ECM selection - '+p['name'],
                f"legacy_{p['index']}",p['name']) for year in ('Manual','Not listed') for p in PROFILES]
    return tuple(result)

APPLICATIONS=applications()


ENGINE_NAMES={
    'LV2':'Oldsmobile 307 cu in (5.0L) V8, computer-controlled four-barrel carburetor',
    'LG8':'Oldsmobile 307 cu in (5.0L) High Output V8, computer-controlled four-barrel carburetor',
    'L69':'Chevrolet 305 cu in (5.0L) High Output V8, computer-controlled four-barrel carburetor',
    'LG4':'Chevrolet 305 cu in (5.0L) V8, computer-controlled four-barrel carburetor',
    'LF3':'Chevrolet 305 cu in (5.0L) V8, computer-controlled four-barrel carburetor',
    'LM1':'Chevrolet 350 cu in (5.7L) V8, computer-controlled four-barrel carburetor',
    'LS9':'Chevrolet 350 cu in (5.7L) V8, computer-controlled four-barrel carburetor',
    'LB9':'Chevrolet 305 cu in (5.0L) V8, tuned-port fuel injection',
    'L98':'Chevrolet 350 cu in (5.7L) V8, tuned-port fuel injection',
    'L03':'Chevrolet 305 cu in (5.0L) V8, throttle-body fuel injection',
    'L05':'Chevrolet 350 cu in (5.7L) V8, throttle-body fuel injection',
    'LB4':'Chevrolet 262 cu in (4.3L) V6, throttle-body fuel injection',
    'L19':'Chevrolet 454 cu in (7.4L) V8, throttle-body fuel injection',
    'LU5':'Chevrolet 305 cu in (5.0L) V8, Cross-Fire fuel injection',
    'L83':'Chevrolet 350 cu in (5.7L) V8, Cross-Fire fuel injection',
    'LC2':'Buick 231 cu in (3.8L) turbocharged V6, sequential fuel injection',
}


def application_codes(application):
    """Read engine codes only; quoted F/B body designations are not VIN codes."""
    if application.standard in ('a179','a058'):return 'K','L05'
    if application.description==PARISIENNE_APPLICATION:return 'H','LG4'
    description=application.description
    rpo=re.search(r'\b(?:L[A-Z0-9]{2})\b',description)
    vin=re.search(r'VIN\s*[:=]\s*([A-Z0-9])\b|\(([A-Z0-9])\)|\x27([A-Z0-9])\x27(?!\s*body)',description,re.I)
    return (next((v for v in vin.groups() if v),None) if vin else None,
            rpo[0] if rpo else None)


def application_engine_description(application):
    vin,rpo=application_codes(application)
    if application.standard in ('a179','a058'):
        return ENGINE_NAMES['L05']
    if vin=='5' and rpo=='LB9':
        return '5.0L V8 fuel injection; inherited CFI / LB9 listing needs verification'
    if rpo in ENGINE_NAMES:return ENGINE_NAMES[rpo]
    if application.engine=='N/A':
        return 'Multiple engine applications; confirm the installed ECM, PROM and engine' if 'Holden' not in application.description else 'Holden Commodore VN / VP; engine and VIN code not specified in the reference'
    text=application.description
    layout=re.search(r'\b(V[68]|L4)\b',text,re.I)
    fuel=('computer-controlled carburetor' if re.search(r'\b(CLCC|CARB)\b',text,re.I)
          else 'throttle-body fuel injection' if 'TBI' in text
          else 'sequential fuel injection' if 'SFI' in text
          else 'multiport fuel injection' if re.search(r'\b(MPFI|MPI|PFI)\b',text)
          else 'fuel system not specified in the reference')
    return application.engine+(' '+layout[0] if layout else '')+', '+fuel


def application_label(application):
    """Clarify VIN engine codes without changing persisted catalog identities."""
    if application.description==PARISIENNE_APPLICATION:
        return PARISIENNE_APPLICATION+' (LG4) (VIN: H) - A007'
    text=re.sub(r'\(([A-Z0-9])\)',r'(VIN: \1)',application.description)
    text=re.sub(r'\(VIN\s*=\s*([A-Z0-9])\)',r'(VIN: \1)',text)
    text=re.sub(r'(?<!\()\bVIN\s*=\s*([A-Z0-9])\b',r'(VIN: \1)',text)
    text=re.sub(r"'([A-Z0-9])'(?!\s*body)",r'(VIN: \1)',text)
    return text


def application_engine_note(application):
    vin,rpo=application_codes(application)
    identity=('VIN '+vin if vin else 'VIN engine code not specified')+(' / RPO '+rpo if rpo else '')
    text=identity+': '+application_engine_description(application)+'.'
    text+=' VIN is character 8; RPO is GM\'s engine option code. Codes depend on year/application.'
    if "'F' body" in application.description:text+=' F-body: Camaro / Firebird platform.'
    elif "'B' body" in application.description:text+=' B-body: GM full-size rear-wheel-drive platform.'
    if rpo in ('LM1','LB1'):
        text+=' The inherited listing contains a displacement or cylinder-count inconsistency; verify the factory application.'
    return text


def find_application(selection):
    """Accept older manual selections that stored engine as 'Not listed'."""
    engine=selection.get('engine')
    description=selection.get('application')
    if description=='GMC C1500 2WD TBI / 700R4 - A058':description=C1500_APPLICATION
    if selection.get('year') in ('Manual','Not listed') and engine=='Not listed':engine='N/A'
    return next((a for a in APPLICATIONS if a.year==selection.get('year') and a.engine==engine
                 and a.description==description and a.standard==selection.get('data_standard')),None)

def application_notes(application):
    if application.standard.startswith('legacy_'):
        index=application.standard.removeprefix('legacy_')
    else:index='13' if application.standard=='a179' else '0'
    notes=REFERENCE['notes'].get(index,'')
    stream=re.search(r'\bA\d+\b',application.description)
    if stream:
        lines=notes.splitlines()
        start=next((i for i,line in enumerate(lines) if line.startswith(stream[0])),None)
        if start is not None:
            end=next((i for i in range(start+1,len(lines)) if re.match(r'A\d+',lines[i]) and not re.match(r'A\d+',lines[i-1])),len(lines))
            selected='\n'.join(lines[start:end])
            return selected+'\n\nOther applications in this WinALDL ECU family:\n\n'+notes
    return notes

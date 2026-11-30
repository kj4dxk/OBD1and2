"""Offline narrowing for North American GM VINs and this historical catalog.

VIN structure/check digit: 49 CFR 565.25. Engine-code meaning comes from the
year-specific application catalog, never a universal engine-letter lookup.
"""
import re
from dataclasses import dataclass
from .vehicle_catalog import APPLICATIONS,application_codes

YEAR_CODES='ABCDEFGHJKLMNPRSTVWXY123456789'
WEIGHTS=(8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2)
VALUES={c:i for letters in ('ABCDEFGH','JKLMNPR','STUVWXYZ')
        for c,i in zip(letters,range(2 if letters.startswith('S') else 1,10))}


@dataclass(frozen=True)
class VINFilter:
    vin: str
    year: str
    engine_code: str
    applications: tuple


def narrow_by_vin(value):
    vin=re.sub(r'\s+','',value).upper()
    if not vin:return VINFilter('','','',APPLICATIONS)
    if not re.fullmatch(r'[A-HJ-NPR-Z0-9]{17}',vin):
        raise ValueError('Enter all 17 VIN characters (I, O and Q are not used), or clear VIN for all choices.')
    if vin[:3] not in {'1G1','1G2','1G3','1G4','1G5','1G6','1G8','1GC','1GD','1GK','1GT',
                        '2G1','2G2','2G3','2G4','2G5','2G6','2G7','2G8','2GC','2GD','2GK','2GT',
                        '3G1','3G2','3G3','3G4','3G5','3G6','3G7','3G8','3GC','3GD','3GK','3GT'}:
        raise ValueError('VIN filtering supports North American GM vehicles; clear VIN to browse manually.')
    total=sum((int(c) if c.isdigit() else VALUES[c])*w for c,w in zip(vin,WEIGHTS))
    check='X' if total%11==10 else str(total%11)
    if vin[8]!=check:raise ValueError('VIN check digit does not match; check the entry or clear VIN to browse manually.')
    if vin[9] not in YEAR_CODES:raise ValueError('Unrecognized VIN model-year code.')
    # Catalog concerns 1980s/1990s vehicles, not the later repeating year cycle.
    year=str(1980+YEAR_CODES.index(vin[9]))
    if not vin[6].isdigit():
        raise ValueError('This VIN uses a later year cycle; no matching historical ALDL application. Clear VIN to browse manually.')
    code=vin[7]
    matches=tuple(a for a in APPLICATIONS if a.year==year and application_codes(a)[0]==code)
    return VINFilter(vin,year,code,matches)

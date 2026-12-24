"""Conditioned display warning, not a verified G-van rev limiter.

The 1993 Chevrolet Blazer/Suburban owner's tachometer drawing starts its red
region at 4,000 RPM. See docs/RPM-Warning-Reference.txt for applicability.
"""

def rpm_warning_reference(vehicle):
    if (str(vehicle.get('year'))=='1992'
        and 'g2500' in str(vehicle.get('model','')).lower()
        and str(vehicle.get('engine','')).startswith('5.7')):
        return 4000
    return None

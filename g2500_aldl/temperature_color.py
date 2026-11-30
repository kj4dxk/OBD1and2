"""Smooth display colors relative to a vehicle's nominal coolant range.

The red endpoint is a display warning, not a verified ECM overheat threshold.
Unknown temperature references retain the existing green display color.
"""
import math
import re


def temperature_color(value, reference):
    match = re.fullmatch(r'(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?) °F', reference)
    if not match or value is None or not math.isfinite(value):
        return '#39ff14'
    low, high = map(float, match.groups())
    if high <= low:
        return '#39ff14'
    # Remain green through most of the normal band; start warming toward
    # yellow 10 F below its upper end, then orange and red above the range.
    anchors = ((low-60, (0,128,255)), (low, (57,255,20)),
               (max(low,high-10), (57,255,20)), (high,(255,255,0)),
               (high+10,(255,153,0)), (high+25,(255,0,0)))
    if value <= anchors[0][0]:
        rgb = anchors[0][1]
    elif value >= anchors[-1][0]:
        rgb = anchors[-1][1]
    else:
        for (a,left),(b,right) in zip(anchors,anchors[1:]):
            if a <= value <= b and b > a:
                t = (value-a)/(b-a)
                t = t*t*(3-2*t)
                rgb = tuple(round(x+(y-x)*t) for x,y in zip(left,right))
                break
    return '#%02x%02x%02x' % rgb

"""Presentation scales, not ECU diagnostic thresholds."""
import math
import re

GREEN='#39ff14'
ORANGE='#ff9900'
RED='#ff0000'
VIOLET='#9c27b0'  # Violet endpoint of the existing NWS palette.


def blend(a,b,t):
    t=max(0,min(1,t));t=t*t*(3-2*t)
    return '#'+''.join(f'{round(int(a[i:i+2],16)+(int(b[i:i+2],16)-int(a[i:i+2],16))*t):02x}' for i in (1,3,5))


def trim_color(percent):
    try:percent=float(str(percent).replace('%','').strip())
    except (TypeError,ValueError):return '#cccccc'
    if not math.isfinite(percent):return '#cccccc'
    return blend(GREEN,'#0080ff' if percent<0 else ORANGE,abs(percent)/25)


def voltage_color(value,reference):
    try:value=float(value)
    except (TypeError,ValueError):return '#cccccc'
    if not math.isfinite(value):return '#cccccc'
    match=re.fullmatch(r'(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?) V',reference)
    if not match:return GREEN
    low,high=map(float,match.groups())
    distance=max(low-value,value-high,0)
    # Smoothly reach yellow at 0.5 V outside the reference, orange at 1 V.
    return blend(GREEN,'#ffff00',distance/.5) if distance<=.5 else blend('#ffff00',ORANGE,(distance-.5)/.5)


def knock_count(snapshot):
    sensors=getattr(snapshot,'sensors',None)
    value=next((sensors[n] for n in ('Knock counter','KNOCK_CNT') if sensors.get(n) is not None),None) if sensors is not None else getattr(snapshot,'knock_count',None)
    return int(value) if isinstance(value,(int,float)) and math.isfinite(value) else None


def knock_color(current,previous):
    if current is None or previous is None:return GREEN
    delta=current-previous
    if previous>=240 and current<=15:delta=(current-previous)%256
    # Other decreases establish a new baseline (for example an ECM reset).
    return GREEN if delta<=0 else ORANGE if delta==1 else RED if delta==2 else VIOLET


def dim_color(color):
    return '#'+''.join(f'{round(int(color[i:i+2],16)*.5):02x}' for i in (1,3,5))


def fault_color(text):
    return ORANGE if re.match(r'\d+:',text) else '#ffffff'

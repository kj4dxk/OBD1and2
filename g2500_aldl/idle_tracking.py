"""Continuous target tracking colors, not factory diagnostic limits."""
import math


def tracking_error_color(error):
    if not math.isfinite(error):return '#cccccc'
    error=abs(error)
    anchors=((0,(57,255,20)),(50,(255,255,0)),(100,(255,153,0)),(150,(255,48,48)))
    for (low,a),(high,b) in zip(anchors,anchors[1:]):
        if error<=high:
            t=(error-low)/(high-low);t=t*t*(3-2*t)
            return '#'+''.join(f'{round(x+(y-x)*t):02x}' for x,y in zip(a,b))
    return '#ff3030'


def target_rpm_color(snapshot):
    sensors=getattr(snapshot,'sensors',{})
    target=sensors.get('Idle RPM') if sensors else getattr(snapshot,'idle_rpm',None)
    rpm=snapshot.rpm
    speed=sensors.get('SPEED',0) if sensors else snapshot.speed_mph
    if not snapshot.data_standard.startswith('legacy_'):
        idle=bool(snapshot.raw_fields['MW2']&128)
    else:
        idle=any(f.set and f.label.lower().replace('_',' ').strip() in ('idle','idle flag','idle condition') for f in snapshot.flags)
    if target is None or not math.isfinite(target) or target<=0 or not math.isfinite(rpm) or rpm<=0 or speed!=0 or not idle:
        return '#cccccc'
    return tracking_error_color(rpm-target)

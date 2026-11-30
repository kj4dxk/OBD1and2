"""Weather-map palette copied from the Lovelace ALDL gauge segments."""
import math
import colorsys

PALETTE=('#2c7bb6','#00bcd4','#4caf50','#ffeb3b','#ff9800','#f44336','#9c27b0')
# Fixed display scales, not diagnostic limits; never change with incoming data.
SCALES={'BLM':(-25,25,'%'),'INT':(-25,25,'%'),'O2':(0,1,'V'),'Samples':(0,100,'samples')}

# Degree-six interpolating least-squares fit to unwrapped HSV hue (degrees)
# at t = 0, 1/6, ... 1. Purple is -68.759 degrees, not +291.241 degrees.
HUE_COEFFICIENTS=(18583.98928408359,-55005.479045730215,58838.61853596679,
    -26895.817767315624,4563.214081433036,-358.93638643820543,205.65217391304913)
SATURATION_VALUE=tuple(colorsys.rgb_to_hsv(*(int(c[i:i+2],16)/255 for i in (1,3,5)))[1:] for c in PALETTE)


def hue_degrees(t):
    t=max(0.0,min(1.0,t));hue=0.0
    for coefficient in HUE_COEFFICIENTS:hue=hue*t+coefficient
    return hue


def smooth_color(t):
    t=max(0.0,min(1.0,t));position=t*(len(PALETTE)-1)
    index=min(len(PALETTE)-2,int(position));fraction=position-index
    blend=fraction*fraction*(3-2*fraction)
    saturation,value=(a+(b-a)*blend for a,b in zip(SATURATION_VALUE[index],SATURATION_VALUE[index+1]))
    rgb=colorsys.hsv_to_rgb((hue_degrees(t)%360)/360,saturation,value)
    return '#'+''.join(f'{round(channel*255):02x}' for channel in rgb)


def contrast_text(background):
    channels=[int(background[i:i+2],16)/255 for i in (1,3,5)]
    linear=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in channels]
    luminance=sum(c*w for c,w in zip(linear,(.2126,.7152,.0722)))
    return '#000000' if (luminance+.05)/.05 >= 1.05/(luminance+.05) else '#ffffff'


def displayed_range(values):
    finite=[v for v in values if v is not None and math.isfinite(v)]
    return (min(finite),max(finite)) if finite else (0,0)


def cell_colors(metric,value,updating=False,bounds=None):
    if value is None or not math.isfinite(value):return '#050909','#39ff14'
    low,high=bounds if bounds is not None else SCALES[metric][:2]
    t=.5 if high==low else (value-low)/(high-low)
    background=smooth_color(t);foreground=contrast_text(background)
    return (foreground,background) if updating else (background,foreground)

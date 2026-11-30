"""Display-only dials fed by the existing decoded snapshot, never a USB reader."""
import math
from .fuel_trim import correction_percent
from .temperature_color import temperature_color

# Display scales, not diagnostic limits. Both decoder paths use these same dials.
GAUGES=(
    ('RPM','Engine Speed','RPM','rpm',0,6000,0),
    ('MPH','Vehicle Speed','MPH','speed_mph',0,100,0),
    ('CT','Coolant Temperature','°F','coolant_f',0,260,1),
    ('TPS','Throttle Position','%','tps_percent',0,100,1),
    ('MAP','Manifold Absolute Pressure','kPa','map_kpa',0,110,1),
    ('O2','Oxygen Sensor','V','oxygen_voltage',0,1,3),
    ('VOLT','Battery / System Voltage','V','battery_voltage',0,18,1),
    ('IAC','Idle Air Control','steps','iac_steps',0,255,0),
    ('BLM','Learned Fuel Correction','%','block_learn',-100,100,1),
    ('INT','Short-term Fuel Correction','%','integrator',-100,100,1),
)
NATIVE={'RPM':('RPM',),'MPH':('SPEED',),'CT':('Coolant Temp',),
        'TPS':('TPS',),'MAP':('MAP',),'O2':('O2','O2AVG'),
        'VOLT':('Battery Voltage','BAT','BAT (Not in 10k mode)'),
        'IAC':('IAC',),'BLM':('BLM',),'INT':('INT',)}

def readings(snapshot):
    values={}
    for acronym,_,_,attribute,*_ in GAUGES:
        value=None
        if snapshot is not None:
            if hasattr(snapshot,'sensors'):
                value=next((snapshot.sensors[n] for n in NATIVE[acronym] if snapshot.sensors.get(n) is not None),None)
            else:value=getattr(snapshot,attribute,None)
        value=value if isinstance(value,(int,float)) and math.isfinite(value) else None
        values[acronym]=correction_percent(value) if acronym in ('INT','BLM') else value
    return values

def draw(canvas,snapshot,status,status_color='#aaaaaa',temperature_reference='',readings_override=None,gauge_specs=None,stale_keys=()):
    """Fit all ten gauges to the available area; numeric insets retain overflow."""
    canvas.delete('all')
    w,h=canvas.winfo_width(),canvas.winfo_height()
    if w<100 or h<100:return
    canvas.create_text(14,18,text='Gauges',anchor='w',fill='#ffffff',font=('Segoe UI',-22,'bold'))
    canvas.create_text(14,43,text=status,anchor='w',width=max(50,w-28),fill=status_color,font=('Consolas',-11))
    columns=2 if w<1000 else 5
    specs=GAUGES if gauge_specs is None else gauge_specs
    rows=math.ceil(len(specs)/columns)
    top=76;gap=8;cw=(w-gap*(columns+1))/columns;ch=(h-top-gap*(rows+1))/rows
    values=readings(snapshot) if readings_override is None else readings_override
    for index,(acronym,name,unit,attribute,low,high,precision) in enumerate(specs):
        x=gap+(index%columns)*(cw+gap);y=top+gap+(index//columns)*(ch+gap)
        value=values[acronym]
        color=('#0080ff' if value<.45 else '#ff9900') if acronym=='O2' and value is not None else '#39ff14'
        if acronym=='CT':color=temperature_color(value,temperature_reference)
        if acronym in stale_keys:color='#888888'
        canvas.create_rectangle(x,y,x+cw,y+ch,fill='#101715',outline='#004080')
        font=max(9,min(17,int(ch*.095)))
        canvas.create_text(x+cw/2,y+font,text=f'{acronym} · {name}',width=cw-12,fill='#ffffff',font=('Segoe UI',-font))
        radius=max(12,min(cw*.42,ch*.34));cx=x+cw/2;cy=y+ch*.57
        canvas.create_arc(cx-radius,cy-radius,cx+radius,cy+radius,start=-45,extent=270,style='arc',outline='#24403a',width=5)
        for tick in range(11):
            angle=math.radians(225-270*tick/10)
            canvas.create_line(cx+radius*.85*math.cos(angle),cy-radius*.85*math.sin(angle),cx+radius*math.cos(angle),cy-radius*math.sin(angle),fill='#0080ff',width=2)
        if value is not None:
            fraction=max(0,min(1,(value-low)/(high-low)))
            angle=math.radians(225-270*fraction)
            canvas.create_line(cx,cy,cx+radius*.79*math.cos(angle),cy-radius*.79*math.sin(angle),fill=color,width=3)
        canvas.create_oval(cx-4,cy-4,cx+4,cy+4,fill=color if value is not None else '#888888',outline='')
        canvas.create_text(cx-radius*.75,cy+radius*.78,text=f'{low:g}',fill='#aaaaaa',font=('Consolas',-max(8,font-2)))
        canvas.create_text(cx+radius*.75,cy+radius*.78,text=f'{high:g}',fill='#aaaaaa',font=('Consolas',-max(8,font-2)))
        if acronym in ('INT','BLM'):
            canvas.create_text(cx,cy+radius*.55,text='Nominal 0 %',fill='#ffffff',font=('Consolas',-max(8,font-2)))
        inset_y=y+ch*.86;inset_h=max(14,ch*.18)
        canvas.create_rectangle(x+cw*.15,inset_y-inset_h/2,x+cw*.85,inset_y+inset_h/2,fill='#050909',outline='#004080')
        number='—' if value is None else f'{value:.{precision}f}'
        canvas.create_text(cx,inset_y,text=f'{number} {unit}',fill=color if value is not None else '#cccccc',font=('Consolas',-max(10,min(24,int(ch*.13))),'bold'))

"""Display-only dials fed by the existing decoded snapshot, never a USB reader."""
import math
import re
from tkinter import font as tkfont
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
IDLE_TARGET_COLOR='#00ffff'


def idle_target(snapshot):
    """Only the ECU's decoded command; never substitute a nominal idle value."""
    value=(snapshot.sensors.get('Idle RPM') if hasattr(snapshot,'sensors')
           else getattr(snapshot,'idle_rpm',None))
    return value if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>0 else None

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

def reference_labels(references):
    """Use the same vehicle-specific, conditioned references as the data table."""
    return {key:next((references[name] for name in names if references.get(name)), '')
            for key,names in NATIVE.items()}


def reference_band(acronym,text):
    if not text:return None
    numbers=re.findall(r'\d+(?:\.\d+)?',text)
    if not numbers:return None
    low=float(numbers[0]);high=float(numbers[1]) if len(numbers)>1 else low
    condition={'RPM':'Idle','IAC':'Warm idle','CT':'Warm','VOLT':'Charging',
               'MAP':'Sea level / stopped','O2':'Crossover','MPH':'Stopped',
               'TPS':'Closed throttle','BLM':'Neutral','INT':'Neutral'}.get(acronym,'Reference')
    return low,high,condition+' '+text


def draw(canvas,snapshot,status,status_color='#aaaaaa',temperature_reference='',readings_override=None,gauge_specs=None,stale_keys=(),nominal_references=None,rpm_warning=None,observed_ranges=None):
    """Fit all ten gauges to the available area; numeric insets retain overflow."""
    canvas.delete('all')
    w,h=canvas.winfo_width(),canvas.winfo_height()
    if w<100 or h<100:return
    canvas.create_text(14,18,text='Gauges',anchor='w',fill='#ffffff',font=('Segoe UI',-22,'bold'))
    canvas.create_text(14,43,text=status,anchor='w',width=max(50,w-28),fill=status_color,font=('Consolas',-14))
    legend='Green: reference · Red: dial endpoints'
    if rpm_warning is not None:legend+=f' / RPM ≥ {rpm_warning:,.0f} warning (GM truck ref.)'
    if observed_ranges:legend+=' · White: recorded min/max'
    canvas.create_text(14,66,text=legend,anchor='w',width=max(50,w-28),fill='#cccccc',font=('Segoe UI',-14))
    specs=GAUGES if gauge_specs is None else gauge_specs
    top=90;gap=10
    # Choose the arrangement with the most readable minimum card dimension.
    def fit(columns):
        rows=math.ceil(len(specs)/columns)
        return min((w-gap*(columns+1))/columns/300,(h-top-gap*(rows+1))/rows/230)
    columns=max(range(2,min(5,len(specs))+1),key=fit)
    rows=math.ceil(len(specs)/columns)
    cw=(w-gap*(columns+1))/columns;ch=(h-top-gap*(rows+1))/rows
    values=readings(snapshot) if readings_override is None else readings_override
    target=idle_target(snapshot)
    references={'BLM':'0 %','INT':'0 %','LTFT B1':'0 %','STFT B1':'0 %'}
    if temperature_reference:references['CT']=temperature_reference
    if nominal_references:references.update(nominal_references)
    for index,(acronym,name,unit,attribute,low,high,precision) in enumerate(specs):
        x=gap+(index%columns)*(cw+gap);y=top+gap+(index//columns)*(ch+gap)
        value=values[acronym]
        color=('#0080ff' if value<.45 else '#ff9900') if acronym=='O2' and value is not None else '#39ff14'
        if acronym=='CT':color=temperature_color(value,temperature_reference)
        if acronym=='RPM' and rpm_warning is not None and value is not None and value>=rpm_warning:color='#ff3030'
        if acronym in stale_keys:color='#888888'
        canvas.create_rectangle(x,y,x+cw,y+ch,fill='#101715',outline='#004080')
        font=max(17,min(27,int(min(cw/13,ch*.115))))
        title=canvas.create_text(x+cw/2,y+6,text=f'{acronym} · {name}',anchor='n',width=cw-12,fill='#ffffff',font=('Segoe UI',-font,'bold'))
        radius=max(12,min(cw*.39,ch*.275));cx=x+cw/2;cy=y+ch*.56
        radius=max(12,min(radius,cy-canvas.bbox(title)[3]-8))
        band_width=max(7,min(15,radius*.12))
        def arc(start,end,color,r=radius,width=band_width,tag='scale'):
            a=max(0,min(1,(start-low)/(high-low)));b=max(0,min(1,(end-low)/(high-low)))
            canvas.create_arc(cx-r,cy-r,cx+r,cy+r,start=225-270*b,extent=max(.2,270*(b-a)),style='arc',outline=color,width=width,tags=(tag,))
        arc(low,high,'#24403a')
        arc(low,low+(high-low)*.03,'#ef3030',tag='endpoint')
        arc(high-(high-low)*.03,high,'#ef3030',tag='endpoint')
        if acronym=='RPM' and rpm_warning is not None and low<rpm_warning<high:
            arc(rpm_warning,high,'#ef3030',tag='rpm_warning')
            angle=math.radians(225-270*(rpm_warning-low)/(high-low))
            canvas.create_text(cx+radius*1.16*math.cos(angle),cy-radius*1.16*math.sin(angle),text=f'{rpm_warning:g}',fill='#ff7777',font=('Consolas',-max(13,font-4)),tags=('rpm_warning_label',))
        reference=reference_band(acronym,references.get(acronym,''))
        if reference:
            a,b,label=reference
            if a==b:
                # A point is a point reference, with a visible marker width;
                # do not turn it into an invented acceptable numeric range.
                angle=225-270*max(0,min(1,(a-low)/(high-low)))
                rr=radius*.88
                canvas.create_arc(cx-rr,cy-rr,cx+rr,cy+rr,start=angle-2,extent=4,style='arc',outline='#39ff14',width=band_width,tags=('nominal',))
            else:arc(a,b,'#2dc95b',r=radius*.88,tag='nominal')
        for tick in range(11):
            angle=math.radians(225-270*tick/10)
            canvas.create_line(cx+radius*.85*math.cos(angle),cy-radius*.85*math.sin(angle),cx+radius*math.cos(angle),cy-radius*math.sin(angle),fill='#0080ff',width=2)
        for kind,seen in zip(('min','max'),(observed_ranges or {}).get(acronym,())):
            if not isinstance(seen,(int,float)) or not math.isfinite(seen):continue
            angle=math.radians(225-270*max(0,min(1,(seen-low)/(high-low))))
            canvas.create_line(cx+radius*1.01*math.cos(angle),cy-radius*1.01*math.sin(angle),
                cx+radius*1.19*math.cos(angle),cy-radius*1.19*math.sin(angle),fill='#ffffff',width=3,
                tags=('observed_'+kind,'observed_range',acronym+'_observed_'+kind))
        if acronym=='RPM' and target is not None:
            angle=math.radians(225-270*max(0,min(1,(target-low)/(high-low))))
            target_color='#888888' if acronym in stale_keys else IDLE_TARGET_COLOR
            canvas.create_line(cx,cy,cx+radius*.94*math.cos(angle),cy-radius*.94*math.sin(angle),fill=target_color,width=2,dash=(4,3),tags=('idle_target_needle',))
            points=[]
            for length,direction in ((1.04,angle),(.88,angle-.075),(.88,angle+.075)):
                points.extend((cx+radius*length*math.cos(direction),cy-radius*length*math.sin(direction)))
            canvas.create_polygon(*points,fill=target_color,outline='#050909',tags=('idle_target_marker',))
        if value is not None:
            fraction=max(0,min(1,(value-low)/(high-low)))
            angle=math.radians(225-270*fraction)
            canvas.create_line(cx,cy,cx+radius*.79*math.cos(angle),cy-radius*.79*math.sin(angle),fill=color,width=3)
        canvas.create_oval(cx-4,cy-4,cx+4,cy+4,fill=color if value is not None else '#888888',outline='')
        for fraction in (0,.5,1):
            angle=math.radians(225-270*fraction)
            tx,ty=(cx+radius*.65*math.cos(angle),cy-radius*.65*math.sin(angle))
            if fraction in (0,1):tx,ty=cx+radius*.9*(-1 if fraction==0 else 1),cy+radius*.45
            canvas.create_text(tx,ty,text=f'{low+(high-low)*fraction:g}',fill='#dddddd',font=('Consolas',-max(13,font-4)))
        caption=reference[2] if reference else 'Reference not established'
        caption_color='#b2f7bd' if reference else '#999999'
        caption_tags=('reference_label',)
        if acronym=='RPM' and (gauge_specs is None or target is not None):
            caption=f'Idle target {target:g} RPM' if target is not None else 'Idle target —'
            caption_color=IDLE_TARGET_COLOR if target is not None and acronym not in stale_keys else '#888888'
            caption_tags=('idle_target_label',)
        canvas.create_text(cx,y+ch*.76,text=caption,width=cw-16,fill=caption_color,font=('Segoe UI',-max(13,font-3)),tags=caption_tags)
        inset_y=y+ch*.90;inset_h=max(24,ch*.16)
        canvas.create_rectangle(x+cw*.05,inset_y-inset_h/2,x+cw*.95,inset_y+inset_h/2,fill='#050909',outline='#004080')
        number='—' if value is None else f'{value:.{precision}f}'
        text=f'{number} {unit}'
        number_font=tkfont.Font(canvas,family='Consolas',size=-max(22,min(38,int(ch*.18))),weight='bold')
        while number_font.measure(text)>cw*.86 and abs(number_font.cget('size'))>17:number_font.configure(size=number_font.cget('size')+1)
        canvas.create_text(cx,inset_y,text=text,fill=color if value is not None else '#cccccc',font=('Consolas',number_font.cget('size'),'bold'),tags=('reading',))

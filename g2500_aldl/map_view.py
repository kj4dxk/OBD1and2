"""Touch-sized observed-map viewer, updated by the normal UI poll."""
import time
import tkinter as tk
from .maps import RPM_BINS,MAP_BINS,METRICS,cell_value
from .fuel_trim import correction_percent
from .map_colors import SCALES,cell_colors,displayed_range
from .map_legend import draw_legend


def context_label(context):
    if context[0]=='obd2':return 'OBD-II / '+(f'ECU {context[1]:X}' if context[1] else 'ECU not identified')
    return f'{context[0].upper()} / PROM {context[1]}'


class MapView(tk.Frame):
    def __init__(self,parent,store,vehicle=None):
        super().__init__(parent,bg='#050909')
        self.store=store;self.metric='BLM'
        vehicle=vehicle or {}
        self.rpm_warning=4000 if str(vehicle.get('year'))=='1992' and 'g2500' in str(vehicle.get('model','')).lower() and str(vehicle.get('engine','')).startswith('5.7') else None
        controls=tk.Frame(self,bg='#202020');controls.pack(fill='x')
        self.buttons={}
        extra = ('ALDL',) if store.standard != 'obd2' else ()
        for metric in (*METRICS,'IAC','TPS',*extra):
            button=tk.Button(controls,text=metric,command=lambda m=metric:self.choose(m),
                bg='#333333',fg='#39ff14',activebackground='#39ff14',activeforeground='#050909',
                font=('Segoe UI',14),padx=7 if extra else 16,pady=14,relief='flat')
            button.pack(side='left',padx=3,pady=5);self.buttons[metric]=button
        if extra:
            def fit_controls(event):
                compact = event.width < 700
                for button in self.buttons.values():
                    button.configure(padx=2 if compact else 7,
                                     font=('Segoe UI', 10 if compact else 14))
            controls.bind('<Configure>', fit_controls)
        self.info=tk.Label(self,bg='#050909',fg='#ffffff',anchor='w',justify='left',wraplength=700,font=('Segoe UI',11))
        self.info.pack(fill='x',padx=8,pady=6)
        self.legend=tk.Canvas(self,height=64,bg='#050909',highlightthickness=0)
        self.legend.pack(fill='x',padx=8)
        area=tk.Frame(self,bg='#050909');area.pack(fill='both',expand=True)
        self.area=area;self.iac_view=None;self.tps_view=None;self.o2_view=None
        self.canvas=tk.Canvas(area,bg='#050909',highlightthickness=0)
        ys=tk.Scrollbar(area,orient='vertical',command=self.canvas.yview,width=32)
        xs=tk.Scrollbar(area,orient='horizontal',command=self.canvas.xview,width=32)
        ys.pack(side='right',fill='y');xs.pack(side='bottom',fill='x');self.canvas.pack(fill='both',expand=True)
        self.canvas.configure(yscrollcommand=ys.set,xscrollcommand=xs.set)
        self.canvas.bind('<Configure>',lambda e:self.refresh())
        self.canvas.bind('<ButtonPress-1>',lambda e:self.canvas.scan_mark(e.x,e.y))
        self.canvas.bind('<B1-Motion>',lambda e:self.canvas.scan_dragto(e.x,e.y,gain=1))
        self.canvas.bind('<MouseWheel>',lambda e:self.canvas.yview_scroll(-int(e.delta/120),'units'))

    def choose(self,metric):
        self.metric=metric
        self.canvas.yview_moveto(0)
        self.canvas.xview_moveto(0)
        self.refresh()

    def refresh(self):
        if self.metric in ('IAC','TPS','O2'):
            self.area.pack_forget();self.legend.pack_forget()
            context=self.store.context or (self.store.standard,0)
            description=('IAC commanded position (steps), not measured valve position.\nBlank = no samples; inverted = updating. Return-to-idle learning starts after stationary idle establishes closed TPS; gaps and reconnects reset its timer.\n'+('' if context[0] in ('a179','a058') else 'IAC condition maps require the A179 or A058 decoder.')) if self.metric=='IAC' else 'RPM rows × MAP kPa columns; moving, engine-running samples.\nLeft: average TPS %. Right: TPS sample standard deviation (percentage points). Higher variation can reflect gear changes or mixed conditions, not necessarily hesitation.\nEach cell shows n, the sample count; variation at n=1 shows gray N/A. Inverted = updating.'
            self.info.configure(text=context_label(context)+' — '+description,wraplength=max(250,self.winfo_width()-16))
            if self.metric=='O2':self.info.configure(text=context_label(context)+' — Average O2 voltage: RPM × MAP on the left; RPM × TPS on the right.\nRunning-engine samples, including open loop. Blank = no samples; inverted = updating.')
            self.info.configure(text=self.info.cget('text')+'\nRecent averages: 15 s window, 3 s half-life; fresh visit after >10 s replaces previous data. Saved cells held until updated.')
            for name,button in self.buttons.items():button.configure(bg='#004080' if name==self.metric else '#333333')
            from .iac_view import IACView,TPSView,O2View
            attr={'IAC':'iac_view','TPS':'tps_view','O2':'o2_view'}[self.metric]
            if getattr(self,attr) is None:
                factory={'IAC':lambda:IACView(self,self.store),'TPS':lambda:TPSView(self,self.store,self.rpm_warning),'O2':lambda:O2View(self,self.store,self.rpm_warning)}
                setattr(self,attr,factory[self.metric]())
            for view in (self.iac_view,self.tps_view,self.o2_view):
                if view is not None:view.pack_forget()
            view=getattr(self,attr);view.pack(fill='both',expand=True);view.refresh()
            return
        for view in (self.iac_view,self.tps_view,self.o2_view):
            if view is not None:view.pack_forget()
        if not self.area.winfo_manager():self.area.pack(fill='both',expand=True)
        if self.metric == 'ALDL':
            from .stream_view import draw_stream
            for name,button in self.buttons.items():
                button.configure(bg='#004080' if name==self.metric else '#333333')
            draw_stream(self)
            return
        if not self.legend.winfo_manager():self.legend.pack(fill='x',padx=8,before=self.area)
        key,cells,flashes=self.store.view(self.metric)
        trim=self.metric in ('INT','BLM')
        values={cell:(entry['count'] if self.metric=='Samples' else cell_value(self.metric,entry)) for cell,entry in cells.items()}
        if trim:values={cell:correction_percent(value) for cell,value in values.items()}
        low,high=displayed_range(values.values())
        explanation={
            'BLM':'BLM (Block Learn Multiplier) is the ECM\'s learned long-term fuel correction for an RPM/load region; negative percentages mean subtracting fuel and positive percentages mean adding fuel.',
            'INT':'INT (Integrator) is the ECM\'s short-term fuel correction in response to oxygen-sensor feedback during closed-loop operation; negative percentages mean subtracting fuel and positive percentages mean adding fuel.',
        }.get(self.metric,'')
        metric_label=self.metric
        if key[0]=='obd2' and trim:
            metric_label='LTFT B1' if self.metric=='BLM' else 'STFT B1'
            explanation=metric_label+' is '+('long-term learned' if self.metric=='BLM' else 'short-term feedback')+' fuel correction for bank 1; negative means subtracting fuel and positive means adding fuel.'
        self.info.configure(wraplength=max(250,self.winfo_width()-16))
        self.info.configure(text=context_label(key)+' — observed '+metric_label+' '+
            ('sample counts' if self.metric=='Samples' else 'averages')+
            (' (% fuel correction; nominal 0 %)' if trim else f' ({METRICS[self.metric][1]})')+
            ('\n'+explanation if explanation else '')+
            '\nRPM rows × MAP kPa columns. Running-engine samples, including open loop.\n'+
            ('Samples are lifetime counts. ' if self.metric=='Samples' else 'Recent 15 s; 3 s weight half-life; revisit after >10 s starts fresh. Untouched cells held.\n')+
            'Blank = no samples. Inverted = updating now. Colors are a display scale.\n'+
            (self.store.error or (f'{len(self.store.load_errors)} map file(s) could not be loaded' if self.store.load_errors else str(self.store.directory))))
        for name,button in self.buttons.items():button.configure(bg='#004080' if name==self.metric else '#333333')
        unit=SCALES[self.metric][2]
        draw_legend(self.legend,low,high,unit if values else 'Waiting for samples')
        c=self.canvas;c.delete('all');cw=max(76,(c.winfo_width()-90)/11);rh=48;left=90;now=time.monotonic()
        c.create_text(8,24,text='RPM / kPa',fill='#ffffff',anchor='w',font=('Segoe UI',10))
        for col in range(len(MAP_BINS)-1):
            c.create_text(left+(col+.5)*cw,24,text=f'{MAP_BINS[col]}–{MAP_BINS[col+1]}',fill='#ffffff',font=('Segoe UI',11))
        for row in range(len(RPM_BINS)-1):
            y=(row+1)*rh
            c.create_text(5,y+rh/2,text=f'{RPM_BINS[row]}–{RPM_BINS[row+1]}',fill='#ffffff',anchor='w',font=('Segoe UI',10))
            for col in range(len(MAP_BINS)-1):
                cell=f'{row},{col}';entry=cells.get(cell);inverted=now-flashes.get(cell,float('-inf'))<1.1
                value=values.get(cell)
                bg,fg=cell_colors(self.metric,value,inverted,bounds=(low,high))
                x=left+col*cw
                c.create_rectangle(x,y,x+cw,y+rh,fill=bg,outline='#004080')
                if entry:
                    text=(f'{value:+.1f}%' if value else '0.0%') if trim else str(value) if self.metric=='Samples' else f'{value:.3f}' if self.metric=='O2' else f'{value:.1f}'
                    c.create_text(x+cw/2,y+rh/2,text=text,fill=fg,font=('Consolas',13))
        if self.rpm_warning is not None:
            # RPM bins ascend downward; place the marker on the exact boundary,
            # above all cell fills so updates cannot cover the warning line.
            y=rh+(self.rpm_warning-RPM_BINS[0])/(RPM_BINS[1]-RPM_BINS[0])*rh
            c.create_line(0,y,left+(len(MAP_BINS)-1)*cw,y,fill='#ff0000',width=6,tags='rpm-warning')
        c.configure(scrollregion=(0,0,left+(len(MAP_BINS)-1)*cw,(len(RPM_BINS))*rh))

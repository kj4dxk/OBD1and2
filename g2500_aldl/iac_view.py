"""Shared side-by-side observation maps with independent smooth scales."""
import tkinter as tk
import tkinter.font as tkfont
import time
from .maps import IAC_AXES,TPS_AXES,PAIR_AXES,RPM_BINS,MAP_BINS,cell_value
from .map_colors import displayed_range,cell_colors
from .map_legend import draw_legend


class MapPanel(tk.Frame):
    def __init__(self,parent,store,metric,rpm_warning=None):
        super().__init__(parent,bg='#050909',highlightbackground='#004080',highlightthickness=1)
        self.store=store;self.metric=metric
        self.rpm_warning=rpm_warning
        idle=metric=='IAC_Idle'
        title='Idle IAC vs Coolant Temperature' if idle else 'Return-to-Idle IAC'
        detail='Stationary idle: wait ≥5 s after entry/load change; require ≥3 s stable RPM (span ≤75) and TPS (span ≤0.03 V).' if idle else 'Throttle-release transient, 0–30 s. Each new release replaces older data in cells it visits.'
        self.unit='steps';self.summary='Average IAC steps'
        if metric in TPS_AXES:
            variation=metric=='TPS_Variation'
            title='TPS Variation' if variation else 'Average TPS'
            detail='TPS variation within each RPM/load cell: sample standard deviation for n ≥ 2; N/A at n=1.' if variation else 'Average throttle position for moving, engine-running samples.'
            self.unit='percentage points' if variation else '%';self.summary='TPS standard deviation' if variation else 'Average TPS'
        if metric in ('O2','O2_TPS'):
            title='O2 vs RPM and MAP' if metric=='O2' else 'O2 vs RPM and TPS'
            detail='Average oxygen-sensor voltage; running-engine samples, including open loop.'
            self.unit='V';self.summary='Average O2 voltage'
        self.heading=tk.Label(self,text=title,bg='#050909',fg='#ffffff',font=('Segoe UI',14,'bold'),wraplength=300)
        self.heading.pack(fill='x',padx=6,pady=6)
        self.info=tk.Label(self,text=detail,bg='#050909',fg='#cccccc',font=('Segoe UI',10),wraplength=300,justify='left')
        self.info.pack(fill='x',padx=6)
        self.scale=tk.Label(self,bg='#050909',fg='#ffffff',font=('Segoe UI',10));self.scale.pack(fill='x',pady=6)
        self.legend=tk.Canvas(self,height=64,bg='#050909',highlightthickness=0)
        self.legend.pack(fill='x',padx=6)
        area=tk.Frame(self,bg='#050909');area.pack(fill='both',expand=True)
        self.canvas=tk.Canvas(area,bg='#050909',highlightthickness=0)
        ys=tk.Scrollbar(area,orient='vertical',command=self.canvas.yview,width=30)
        xs=tk.Scrollbar(area,orient='horizontal',command=self.canvas.xview,width=30)
        ys.pack(side='right',fill='y');xs.pack(side='bottom',fill='x');self.canvas.pack(fill='both',expand=True)
        self.canvas.configure(yscrollcommand=ys.set,xscrollcommand=xs.set)
        self.canvas.bind('<ButtonPress-1>',lambda e:self.canvas.scan_mark(e.x,e.y))
        self.canvas.bind('<B1-Motion>',lambda e:self.canvas.scan_dragto(e.x,e.y,gain=1))
        self.canvas.bind('<MouseWheel>',lambda e:self.canvas.yview_scroll(-int(e.delta/120),'units'))
        self.canvas.bind('<Configure>',lambda e:self.refresh())

    def refresh(self):
        _,cells,flashes=self.store.view(self.metric)
        rows,columns,row_axis,column_axis=(RPM_BINS,MAP_BINS,'RPM','MAP kPa') if self.metric=='O2' else PAIR_AXES[self.metric]
        values={cell:cell_value(self.metric,entry) for cell,entry in cells.items()}
        low,high=displayed_range(values.values());total=sum(e['count'] for e in cells.values())
        self.scale.configure(text=f'{self.summary} · n={total}\nRecent 15 s; 3 s weight half-life. Untouched cells held.')
        draw_legend(self.legend,low,high,self.unit)
        width=max(200,self.winfo_width()-16)
        self.heading.configure(wraplength=width);self.info.configure(wraplength=width)
        self.scale.configure(wraplength=width)
        row_labels=[f'{rows[row]}–{rows[row+1]}' for row in range(len(rows)-1)]
        column_labels=[('P / N' if col==0 else 'Drive') if self.metric=='IAC_Idle' else
                       f'{columns[col]}s' if self.metric=='IAC_Return' else f'{columns[col]}–{columns[col+1]}'
                       for col in range(len(columns)-1)]
        axis_font=tkfont.Font(font=('Segoe UI',10))
        left=max(78,max(axis_font.measure(label) for label in [row_axis,*row_labels])+16)
        cw=max(68,max(axis_font.measure(label) for label in column_labels)+16)
        c=self.canvas;c.delete('all');rh=48;top=70;now=time.monotonic()
        visible_grid=max(cw,min((len(columns)-1)*cw,c.winfo_width()-left))
        c.create_text(left+visible_grid/2,18,text=column_axis,
                      fill='#ffffff',font=('Segoe UI',11,'bold'),tags='column-axis')
        c.create_text(5,37,text=row_axis,anchor='w',fill='#ffffff',font=('Segoe UI',10))
        for col,label in enumerate(column_labels):
            # Elapsed times label the start boundary, not the cell midpoint.
            x=left+(col if self.metric=='IAC_Return' else col+.5)*cw
            c.create_text(x,45,text=label,fill='#ffffff',font=('Segoe UI',10),tags='column-value')
        for row in range(len(rows)-1):
            y=top+row*rh
            c.create_text(4,y+rh/2,text=row_labels[row],anchor='w',fill='#ffffff',font=('Segoe UI',10))
            for col in range(len(columns)-1):
                cell=f'{row},{col}';value=values.get(cell);updating=now-flashes.get(cell,float('-inf'))<1.1
                bg,fg=cell_colors('IAC',value,updating,bounds=(low,high));x=left+col*cw
                if cell in cells and value is None:fg='#aaaaaa'
                c.create_rectangle(x,y,x+cw,y+rh,fill=bg,outline='#004080')
                if cell in cells:
                    text='N/A' if value is None else f'{value:.3f}' if self.unit=='V' else f'{value:.1f}'
                    c.create_text(x+cw/2,y+18,text=text,fill=fg,font=('Consolas',12))
                    c.create_text(x+cw/2,y+37,text=f"n={cells[cell]['count']}",fill=fg,font=('Consolas',9))
        if self.rpm_warning and row_axis=='RPM' and rows[0]<self.rpm_warning<rows[-1]:
            y=top+(self.rpm_warning-rows[0])/(rows[1]-rows[0])*rh
            c.create_line(0,y,left+(len(columns)-1)*cw,y,fill='#ff0000',width=6)
        c.configure(scrollregion=(0,0,max(left+(len(columns)-1)*cw,left+300),top+(len(rows)-1)*rh))


class PairedMapView(tk.Frame):
    def __init__(self,parent,store,metrics,rpm_warning=None):
        super().__init__(parent,bg='#050909')
        self.panels=[]
        for metric in metrics:
            panel=MapPanel(self,store,metric,rpm_warning);panel.pack(side='left',fill='both',expand=True,padx=3)
            self.panels.append(panel)

    def refresh(self):
        for panel in self.panels:panel.refresh()


class IACView(PairedMapView):
    def __init__(self,parent,store):super().__init__(parent,store,IAC_AXES)


class TPSView(PairedMapView):
    def __init__(self,parent,store,rpm_warning=None):super().__init__(parent,store,TPS_AXES,rpm_warning)


class O2View(PairedMapView):
    def __init__(self,parent,store,rpm_warning=None):super().__init__(parent,store,('O2','O2_TPS'),rpm_warning)

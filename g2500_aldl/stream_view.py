"""ALDL session view. Use the same scrollable canvas as the other maps."""
import time
from ._tables import FIELDS
from .fuel_trim import correction_percent
from .stream_analysis import ASDU, REF_WIDTH, WINDOW


def draw_stream(view):
    frame, rate, refs, cells, updated, counts = view.store.stream.read()
    c = view.canvas
    c.delete('all')
    view.legend.pack_forget()
    if not frame:
        view.info.configure(text='Waiting for a live A058 or A179 frame.')
        c.configure(scrollregion=(0, 0, 1, 1))
        return
    stale = time.monotonic() - frame.received > 5
    dim = '#9badba'
    green = '#68ecc3'
    width = max(600, c.winfo_width()-6)
    def label(x, y, value, color='#f2f7fa', size=11, anchor='w'):
        c.create_text(x, y, text=value, fill=color, anchor=anchor,
                      font=('Consolas', size))
    def title(y, value):
        c.create_rectangle(0, y-16, width, y+16, fill='#15334b', outline='')
        label(12, y, value, '#a7ddff', 12)

    name, prom = frame.key
    state = 'Stale' if stale else 'Running' if frame.rpm else 'Engine stopped'
    view.info.configure(text=f'{name.upper()}  /  PROM 0x{prom:04X}    •    {state}    •    '
                        f'{frame.rpm} rpm    •    {frame.pressure:.1f} kPa',
                        wraplength=max(250, view.winfo_width()-16))
    rate_text = '—' if rate is None or stale else f'{rate:.2f}/s'
    ref_text = f'{100*sum(on for _,on in refs)/len(refs):.0f}%' if refs else '—'
    title(19, f'O2 crossings  {rate_text}     REF high  {ref_text}   ({len(refs)} frames)')
    asdu = frame.key == ASDU
    label(12, 58, 'ASDU  •  Estimated BLM cells, filtered MAP unavailable' if asdu
          else 'Observed BLM  •  Display bins only, ECU boundaries unknown', green)
    labels = ('<750', '750–1799', '1800–2599', '2600+') if asdu else (
        '<1000', '1000–1799', '1800–2599', '2600+')
    rows = ('0–19', '20–127', '128–191', '192+') if asdu else (
        '<30', '30–49', '50–74', '75+')
    label(12, 90, 'Load / RPM' if asdu else 'kPa / RPM', dim, 10)
    step = (width-104)/4
    for j, col in enumerate(labels):
        label(100+(j+.5)*step, 90, col, dim, 10, 'center')
    for i, row in enumerate(rows):
        y = 130 + i*53
        label(12, y, row)
        for j in range(4):
            key = i,j
            x = 100+j*step
            active = key == updated and not stale
            c.create_rectangle(x,y-25,x+step-2,y+25,fill='#15463f' if active else '#10202b',
                               outline=green if active else '#294253')
            total,n = cells.get(key,(0,0))
            label(x+step/2, y-9, f'{correction_percent(total/n):+.1f}%' if n else '—',
                  green if n else dim, 12, 'center')
            label(x+step/2, y+11, (f'C{i*4+j}  ' if asdu else '')+f'n={n}',dim,9,'center')
    label(12, 338, 'Session mean • stable closed loop • one frame delayed', dim, 10)
    title(376, 'Reference activity by RPM   /   running frames')
    label(12,409,'RPM',dim,10)
    label(135,409,f'Last {WINDOW} frames',dim,10)
    label(width-12,409,'Session   %   high/total',dim,10,'e')
    y = 435
    for band, (high, total) in sorted(counts.items()):
        samples = [on for x,on in refs if x == band]
        recent = f'{sum(samples)/len(samples):.1%}  {sum(samples)}/{len(samples)}' if samples else '—'
        fraction = high/total
        label(12,y,f'{max(1,band*REF_WIDTH)}–{(band+1)*REF_WIDTH-1}')
        label(135,y,recent)
        start, end = 303, width-245
        c.create_rectangle(start,y-5,end,y+5,fill='#233846',outline='')
        if high:
            c.create_rectangle(start,y-5,start+(end-start)*fraction,y+5,fill=green,outline='')
        label(width-12,y,f'{fraction:.1%}  {high}/{total}',anchor='e')
        y += 26
    label(12,y,'MW2 bit 2 can be low during normal operation.',dim,10)
    title(y+37,'Word timing   /   estimated from next sync, before USB delay')
    y += 72
    label(12,y,'Word   Field             Raw      vs MAP      Before RX',dim,10)
    for i, stamp in enumerate(frame.times):
        y += 24
        field = 'OLDPA3' if name=='a058' and i==17 else FIELDS[i]
        label(12,y,f'{i+1:>3}    {field:<17} {frame.raw[i]:>3}   '
              f'{(stamp-frame.times[6])*1000:+8.2f} ms  {(frame.received-stamp)*1000:7.2f} ms',
              green if i in (6,7,18,19) else '#f2f7fa',10)
    y += 36
    label(12,y,'Word starts use 9 bits at 160 bit/s. RX = end of next sync.',dim,10)
    c.configure(scrollregion=(0,0,width,y+22))

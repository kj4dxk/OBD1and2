"""DPI-aware touch targets and direct-tap, drag-to-scroll choice lists."""
def pixels(widget,value):
    return round(value*max(1.0,float(widget.winfo_fpixels('1i'))/96))

class SaveButtonPulse:
    """A slow color breath while the chooser's save action is visible."""
    def __init__(self,button):
        import time
        from tkinter import ttk
        self.button=button;self.style=ttk.Style(button)
        self.name=f'SavePulse{id(button)}.TButton'
        self.started=time.monotonic();self.timer=None;self.running=True
        self.style.configure(self.name,background='#245b37',foreground='#ffffff')
        self.style.map(self.name,background=[('pressed','#18552a')],foreground=[('disabled','#888888')])
        button.configure(style=self.name)
        button.bind('<Destroy>',lambda event:self.stop() if event.widget is button else None,add='+')
        self.tick()

    def tick(self):
        import math,time
        if not self.running:return
        visible=bool(self.button.winfo_ismapped()) and not self.button.instate(['disabled'])
        amount=(1-math.cos((time.monotonic()-self.started)*math.tau/2))/2 if visible else 0
        low=(36,91,55);high=(70,165,92)
        color='#'+''.join(f'{round(a+(b-a)*amount):02x}' for a,b in zip(low,high))
        self.style.configure(self.name,background=color)
        self.timer=self.button.after(60 if visible else 200,self.tick)

    def stop(self):
        if not self.running:return
        self.running=False
        if self.timer is not None:
            try:self.button.after_cancel(self.timer)
            except Exception:pass
        self.timer=None

def touch_list(tree,row_height,on_select=None):
    """Select on release; swiping scrolls without changing the selection."""
    state={}
    def press(event):
        if tree.identify_region(event.x,event.y) in ('heading','separator'):return
        state.update(y=event.y,view=tree.yview()[0],drag=False)
        return 'break'
    def move(event):
        if not state:return
        delta=state['y']-event.y
        if abs(delta)>pixels(tree,8):state['drag']=True
        if state['drag']:
            count=max(1,len(tree.get_children()))
            tree.yview_moveto(state['view']+delta/(count*row_height))
        return 'break'
    def release(event):
        if not state:return
        if not state['drag']:
            item=tree.identify_row(event.y)
            if item:
                tree.selection_set(item);tree.focus(item)
                if on_select:on_select()
        state.clear()
        return 'break'
    tree.bind('<ButtonPress-1>',press)
    tree.bind('<B1-Motion>',move)
    tree.bind('<ButtonRelease-1>',release)

def touch_text(text):
    """Read-only text can be panned by a finger without selecting text."""
    state={}
    def press(event):
        state.update(x=event.x,y=event.y)
        text.scan_mark(event.x,event.y)
        return 'break'
    def move(event):
        if state:
            # Tk scan multiplies motion by ten; compensate for finger panning.
            text.scan_dragto(state['x'],state['y']+(event.y-state['y'])//10)
        return 'break'
    text.bind('<ButtonPress-1>',press)
    text.bind('<B1-Motion>',move)

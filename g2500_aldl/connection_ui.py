"""Touch connection choices with background, read-only hot-plug inventory."""
import queue,threading
from .connections import available_ports
from .ftdi import D2XXAPI

def inventory(stop,updates):
    while not stop.is_set():
        try:ports,error=available_ports(),''
        except Exception as exc:ports,error=(),f'Unable to list COM ports: {exc}'
        try:devices,usb_error=tuple(D2XXAPI().list_devices()),''
        except Exception as exc:devices,usb_error=(),f'Unable to list FT232R USB devices: {exc}'
        result=(ports,error,devices,usb_error)
        # Keep only the newest inventory, including while Config is hidden.
        try:updates.get_nowait()
        except queue.Empty:pass
        updates.put(result)
        stop.wait(1)

def build_connection(parent,saved):
    from tkinter import ttk
    from .touch_ui import pixels,touch_list
    frame=ttk.Frame(parent)
    notice=ttk.Label(frame,text='',font=('Segoe UI',10),foreground='#ff9d24',wraplength=850)
    notice.pack(fill='x',pady=(4,8))
    notice.bind('<Configure>',lambda event:notice.configure(wraplength=max(100,event.width)))
    frame.set_wiring_notice=lambda text:notice.configure(text=text)
    frame.wiring_notice=notice
    backend=saved.get('backend','ft232r_d2xx')
    selected={key:value for key,value in saved.items() if key.startswith('com_')}
    usb_serial=saved.get('serial_number','auto')
    ports={};usb_devices={};updating=False;timer=None;port_error='';usb_error='';usb_identity_hidden=False
    status=ttk.Label(frame,text='Tap an adapter and connection. FTDI cables can appear twice: direct USB and Windows COM.',font=('Segoe UI',10),wraplength=850);status.pack(fill='x',pady=4)
    area=ttk.Frame(frame);area.pack(fill='both',expand=True)
    area.columnconfigure(0,weight=1);area.rowconfigure(0,weight=1)
    tree=ttk.Treeview(area,columns=('port','description'),show='headings',height=3,selectmode='browse')
    tree.heading('port',text='Adapter / connection');tree.heading('description',text='Identity / availability')
    tree.column('port',width=pixels(frame,210),stretch=False);tree.column('description',width=300)
    tree.grid(row=0,column=0,sticky='nsew')
    scroll=ttk.Scrollbar(area,command=tree.yview)
    scroll.grid(row=0,column=1,sticky='ns');scroll.grid_remove()
    def scroll_changed(first,last):
        scroll.set(first,last)
        if float(first)<=0 and float(last)>=1:scroll.grid_remove()
        else:scroll.grid()
    tree.configure(yscrollcommand=scroll_changed)
    touch_list(tree,pixels(frame,48),on_select=lambda:picked())
    def picked(event=None):
        nonlocal usb_serial,backend
        if updating or not tree.selection():return
        item=tree.selection()[0]
        if item in ports:
            backend='com';selected.clear();selected.update(ports[item].settings())
        elif item.startswith('usb:'):
            backend='ft232r_d2xx';usb_serial=item.removeprefix('usb:')
        render_tree()
    tree.bind('<KeyRelease>',picked)
    stop=threading.Event();updates=queue.Queue(maxsize=1)
    def render_tree():
        nonlocal updating
        updating=True
        try:
            items=tuple(ports.values())
            chosen_com=selected.get('com_port','')
            # Follow the saved physical USB adapter across a COM-number change.
            serial=selected.get('com_serial')
            if serial:
                matches=[p for p in items if p.serial==serial and p.vid==selected.get('com_vid') and p.pid==selected.get('com_pid') and (not selected.get('com_interface') or p.interface==selected['com_interface'])]
                if len(matches)==1:selected.update(matches[0].settings());chosen_com=matches[0].device
            desired={key:('USB · '+d.serial_number,d.description+' · D2XX'+(' · in use' if d.opened else ' · available')) for key,d in usb_devices.items()}
            if usb_serial!='auto' and 'usb:'+usb_serial not in desired:
                desired['usb:'+usb_serial]=('USB · '+usb_serial,'Identity hidden while FTDI is open · selected serial retained' if usb_identity_hidden else 'Selected cable missing · reconnect or select another row')
            desired.update({p.device:(p.device+' · Windows COM',p.description+' · '+(p.serial or 'available')) for p in items})
            if chosen_com in ports and serial and ports[chosen_com].serial!=serial:
                desired[chosen_com]=(chosen_com+' · Windows COM','Different adapter · selected USB adapter disconnected; tap to replace')
            if chosen_com and chosen_com not in desired:desired[chosen_com]=(chosen_com+' · Windows COM','Selected adapter disconnected · will reconnect when available')
            if not desired:desired['__empty__']=('—','No adapters detected · plug in a cable')
            chosen=chosen_com if backend=='com' else 'usb:'+usb_serial
            for key in tree.get_children():
                if key not in desired:tree.delete(key)
            for position,(key,values) in enumerate(desired.items()):
                if tree.exists(key):tree.item(key,values=values)
                else:tree.insert('','end',iid=key,values=values)
                tree.move(key,'',position)
            if chosen and tree.exists(chosen) and tree.selection()!=(chosen,):tree.selection_set(chosen)
            errors=' · '.join(e for e in (port_error,usb_error) if e)
            status.configure(text=errors or 'Tap an adapter and connection. FTDI cables can appear twice: direct USB and Windows COM.')
        finally:updating=False
    def render(items,error='',devices=(),device_error=''):
        nonlocal ports,usb_devices,port_error,usb_error,usb_identity_hidden
        ports={p.device:p for p in items};port_error=error;usb_error=device_error
        usb_identity_hidden=any(d.opened and not d.serial_number for d in devices)
        usb_devices={'usb:'+d.serial_number:d for d in devices if d.device_type==5 and d.serial_number}
        render_tree()
    def poll():
        nonlocal timer
        if stop.is_set():return
        try:render(*updates.get_nowait())
        except queue.Empty:pass
        timer=frame.after(250,poll)
    def destroy(event):
        if event.widget is frame:
            stop.set()
            if timer is not None:frame.after_cancel(timer)
    frame.bind('<Destroy>',destroy,add='+')
    def values():
        if backend=='com' and not selected.get('com_port'):raise ValueError('Tap an available COM port before saving')
        return dict(backend=backend,serial_number=usb_serial,**selected)
    frame.values=values;frame.port_list=tree;frame.port_scrollbar=scroll;frame.render_inventory=render
    render(())
    threading.Thread(target=inventory,args=(stop,updates),daemon=True,name='Adapter inventory').start()
    poll()
    return frame

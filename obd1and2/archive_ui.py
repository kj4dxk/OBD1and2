"""Shared database/annotations page; existing raw-log pages remain unchanged."""
import os
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from .archive import ArchiveService


class DatabasePage(ttk.Frame):
    def __init__(self, parent, database: ArchiveService, recording_path=lambda: None):
        super().__init__(parent)
        self.database = database
        self.recording_path = recording_path
        self.timer = None
        self.annotations = {}
        self.annotation_path = None
        self.canvas=tk.Canvas(self,bg='#202020',highlightthickness=0)
        self.scroll=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.canvas.pack(side='left',fill='both',expand=True)
        body=ttk.Frame(self.canvas,padding=14)
        self.body=body
        window=self.canvas.create_window(0,0,window=body,anchor='nw')
        def layout(event=None):
            self.canvas.itemconfigure(window,width=max(1,self.canvas.winfo_width()))
            self.canvas.configure(scrollregion=self.canvas.bbox('all'))
            if body.winfo_reqheight()>self.canvas.winfo_height():self.scroll.pack(side='right',fill='y')
            else:self.scroll.pack_forget()
        body.bind('<Configure>',layout)
        self.canvas.bind('<Configure>',layout)
        top=self.winfo_toplevel()
        def wheel(event):
            if self.winfo_ismapped() and event.widget not in (self.table,self.detail,self.note):
                self.canvas.yview_scroll(-int(event.delta/120),'units')
                return 'break'
        self.wheel_owner=top
        self.wheel_binding=top.bind('<MouseWheel>',wheel,add='+')
        body.columnconfigure(0, weight=1)
        body.rowconfigure(3, weight=1)
        ttk.Label(body, text='Database and annotations', font=('Segoe UI',18,'bold')).grid(row=0,column=0,sticky='ew')
        self.summary = ttk.Label(body, text='Starting database…', wraplength=600, justify='left')
        self.summary.grid(row=1,column=0,sticky='ew',pady=8)
        self.summary.bind('<Configure>',lambda e:self.summary.configure(wraplength=max(100,e.width)))
        buttons = ttk.Frame(body)
        buttons.grid(row=2,column=0,sticky='ew',pady=(0,8))
        ttk.Button(buttons,text='Rescan',command=database.rescan).pack(side='left',padx=(0,8))
        ttk.Button(buttons,text='Open database folder',command=self.open_folder).pack(side='left')
        sync=ttk.Frame(body);sync.grid(row=6,column=0,sticky='ew',pady=12);sync.columnconfigure(0,weight=1)
        ttk.Label(sync,text='Store and forward',font=('Segoe UI',12,'bold')).grid(row=0,column=0,sticky='w')
        self.sync_status=ttk.Label(sync,text='',wraplength=600,justify='left')
        self.sync_status.grid(row=1,column=0,sticky='ew',pady=6)
        self.sync_status.bind('<Configure>',lambda e:self.sync_status.configure(wraplength=max(100,e.width)))
        self.sync_destination=tk.StringVar(master=self)
        try:self.sync_destination.set(database.forward.configuration()['destination'])
        except (OSError,ValueError):pass
        ttk.Entry(sync,textvariable=self.sync_destination,font=('Segoe UI',11)).grid(row=2,column=0,sticky='ew',ipady=10)
        actions=ttk.Frame(sync);actions.grid(row=3,column=0,sticky='ew',pady=6)
        ttk.Button(actions,text='Enable sync / save folder',command=self.enable_sync).pack(side='left')
        ttk.Button(actions,text='Pause sync',command=self.pause_sync).pack(side='right')
        listing = ttk.Frame(body)
        listing.grid(row=3,column=0,sticky='nsew')
        listing.rowconfigure(0,weight=1);listing.columnconfigure(0,weight=1)
        self.table = ttk.Treeview(listing,columns=('time','type','note'),show='headings',height=4,selectmode='browse')
        for key,label,width in [('time','Time',270),('type','Type',110),('note','Annotation',350)]:
            self.table.heading(key,text=label);self.table.column(key,width=width,minwidth=60,stretch=key=='note')
        self.table.grid(row=0,column=0,sticky='nsew')
        scroll=ttk.Scrollbar(listing,orient='vertical',command=self.table.yview)
        scroll.grid(row=0,column=1,sticky='ns');self.table.configure(yscrollcommand=scroll.set)
        self.table.bind('<<TreeviewSelect>>',self.show_detail)
        self.detail=tk.Text(body,height=4,wrap='word',bg='#101414',fg='#cccccc',font=('Segoe UI',10),state='disabled')
        self.detail.grid(row=4,column=0,sticky='ew',pady=6)
        form=ttk.Frame(body);form.grid(row=5,column=0,sticky='ew');form.columnconfigure(1,weight=1)
        ttk.Label(form,text='New annotation').grid(row=0,column=0,columnspan=2,sticky='w',pady=(4,6))
        self.kind=tk.StringVar(master=self,value='Note')
        choices=ttk.Frame(form);choices.grid(row=1,column=0,columnspan=2,sticky='ew')
        for i,kind in enumerate(('Note','Stall','Hesitation','Key off')):
            ttk.Radiobutton(choices,text=kind,variable=self.kind,value=kind,padding=(8,12)).pack(side='left',expand=True,fill='x')
        ttk.Label(form,text='Event time').grid(row=2,column=0,sticky='w',padx=(0,10),pady=6)
        self.when=tk.StringVar(master=self)
        ttk.Entry(form,textvariable=self.when,font=('Segoe UI',12)).grid(row=2,column=1,sticky='ew',ipady=10)
        self.note=tk.Text(form,height=3,wrap='word',bg='#101414',fg='#39ff14',insertbackground='white',font=('Segoe UI',12))
        self.note.grid(row=3,column=0,columnspan=2,sticky='ew',pady=6)
        bottom=ttk.Frame(form);bottom.grid(row=4,column=0,columnspan=2,sticky='ew')
        ttk.Button(bottom,text='Use latest sample time',command=self.latest_time).pack(side='left')
        ttk.Button(bottom,text='Use selected event',command=self.selected_time).pack(side='left',padx=6)
        ttk.Button(bottom,text='Save annotation',command=self.save_note).pack(side='right')
        self.message=ttk.Label(form,text='',wraplength=600)
        self.message.grid(row=5,column=0,columnspan=2,sticky='ew',pady=5)
        self.refresh()
        self.latest_time()
        self.bind('<Destroy>',self.on_destroy)

    def latest_time(self):
        try:
            sample=self.database.latest_sample(self.recording_path())
            if sample:
                self.when.set(sample['timestamp'] or '')
                self.annotation_path=sample.get('path')
        except (OSError,sqlite3.Error):pass

    def open_folder(self):
        try:os.startfile(str(self.database.path.parent))
        except OSError as exc:messagebox.showerror('Database folder',str(exc),parent=self)

    def selected_time(self):
        selected=self.table.selection()
        if not selected or selected[0] not in self.annotations:return
        note=self.annotations[selected[0]]
        if note['occurred_at']:
            self.when.set(note['occurred_at'])
            self.annotation_path=note['recording_ref'] or note['recording_name']

    def save_note(self):
        try:
            self.database.queue_note(self.note.get('1.0','end'),kind=self.kind.get(),
                occurred_at=self.when.get().strip() or None,recording_path=self.annotation_path or self.recording_path())
        except (ValueError,OSError) as exc:
            messagebox.showerror('Save annotation',str(exc),parent=self);return
        self.note.delete('1.0','end')
        self.message.configure(text='Annotation saved separately from the raw log; indexing in the background.')

    def enable_sync(self):
        try:self.database.forward.configure(self.sync_destination.get(),enabled=True)
        except (OSError,ValueError) as exc:messagebox.showerror('Store and forward',str(exc),parent=self)

    def pause_sync(self):
        try:self.database.forward.configure(self.sync_destination.get(),enabled=False)
        except (OSError,ValueError) as exc:messagebox.showerror('Store and forward',str(exc),parent=self)

    def refresh(self):
        if self.timer is not None:self.after_cancel(self.timer);self.timer=None
        status=self.database.status()
        text=status['state']
        if 'samples' in status:
            text+=f" · {status['recordings']:,} recordings · {status['aldl_frames']:,} ALDL frames · {status['obd2_records']:,} OBD-II records · {status['annotations']:,} annotations"
            if status['problems'] or status['import_errors']:
                text+=f"\nImport warnings: {status['problems']} sources, {status['import_errors']} rows. Source data retained."
        if status['error']:text+='\n'+status['error']
        self.summary.configure(text=text)
        forwarded=self.database.forward.status()
        info=f"{forwarded['state']} · {forwarded['pending']} files queued locally · {forwarded['pending_bytes']/1048576:.1f} MiB"
        if forwarded['error']:info+='\n'+forwarded['error']
        if forwarded['spool_error']:info+='\n'+forwarded['spool_error']
        if forwarded['conflicts']:info+=f"\n{forwarded['conflicts']} conflict copies preserved."
        self.sync_status.configure(text=info)
        try:
            notes=self.database.recent_annotations()
            wanted={str(n['id']):n for n in notes}
            for key in self.table.get_children():
                if key not in wanted:self.table.delete(key)
            for position,note in enumerate(notes):
                key=str(note['id'])
                stamp=note['occurred_at'] or ''
                values=(stamp.replace('T',' '),note['kind'],note['title'] if note['origin']!='user' else note['body'].splitlines()[0])
                if self.table.exists(key):self.table.item(key,values=values);self.table.move(key,'',position)
                else:self.table.insert('',position,iid=key,values=values)
            self.annotations=wanted
        except (OSError,sqlite3.Error):pass
        self.timer=self.after(2000,self.refresh)

    def show_detail(self,event=None):
        selected=self.table.selection()
        if not selected or selected[0] not in self.annotations:return
        note=self.annotations[selected[0]]
        content=f"{note['origin']} · {note['confidence']}\nRecording: {note['recording_name'] or note['recording_ref'] or 'Multiple/unspecified'}\nSource: {note['document_path'] or note['locator'] or 'Database observation'}\n\n{note['body']}"
        if note.get('classification_evidence'):
            content+='\n\nClassification review: '+note['classification_evidence']+'\nOriginal observation: '+note['original_kind']+' · '+note['original_title']
        self.detail.configure(state='normal');self.detail.delete('1.0','end')
        self.detail.insert('1.0',content);self.detail.configure(state='disabled')

    def on_destroy(self,event):
        if event.widget is self:
            if self.timer is not None:self.after_cancel(self.timer);self.timer=None
            self.wheel_owner.unbind('<MouseWheel>',self.wheel_binding)

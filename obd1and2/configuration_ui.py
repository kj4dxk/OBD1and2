"""Shared, touch-sized diagnostic-system choice for the integrated Config page."""
import tkinter as tk
from tkinter import ttk


def system_selector(parent, selected, configure):
    frame=ttk.Frame(parent,padding=(8,8))
    ttk.Label(frame,text='Vehicle diagnostic system',font=('Segoe UI',14,'bold')).pack(anchor='w')
    buttons=ttk.Frame(frame);buttons.pack(fill='x',pady=6)
    for mode,label in (('obd1','OBD-I · GM ALDL'),('obd2','OBD-II · OBDLink')):
        button=tk.Button(buttons,text=label,font=('Segoe UI',12),padx=12,pady=14,
                         bg='#004080' if mode==selected else '#333333',fg='white',
                         command=lambda value=mode:configure(value))
        button.pack(side='left',fill='x',expand=True,padx=3)
    from .updates import check
    update=tk.Button(buttons,text='Update from GitHub',font=('Segoe UI',12),padx=8,pady=14,
                     bg='#13614d',fg='white',command=lambda:check(update))
    update.pack(side='left',fill='x',expand=True,padx=3)
    note=ttk.Label(frame,text='Choose the system, then its vehicle and adapter below. Save and connect applies the selection.',
                  wraplength=600)
    note.pack(fill='x');note.bind('<Configure>',lambda event:note.configure(wraplength=max(100,event.width)))
    return frame

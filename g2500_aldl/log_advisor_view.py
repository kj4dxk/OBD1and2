"""Log advisor for ALDL profiles without the vehicle specific road tools."""
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path

from .log_advisor import analyze


class LogAdvisorPage(tk.Frame):
    def __init__(self,parent,settings,logger):
        super().__init__(parent,bg='#202020',padx=20,pady=16)
        self.settings=settings;self.directory=Path(logger.directory);self.prompt='';self.path=None
        tk.Label(self,text='AI Advisor · offline log review',bg='#202020',fg='white',
                 font=('Segoe UI',18,'bold'),anchor='w').pack(fill='x')
        tk.Label(self,text='Review a saved ALDL log locally. Google AI Mode opens with the prompt; attach the log there if needed.',
                 bg='#202020',fg='#cccccc',wraplength=650,justify='left',anchor='w').pack(fill='x',pady=8)
        bar=tk.Frame(self,bg='#202020');bar.pack(fill='x',pady=6)
        for label,action in [('Analyze latest',self.latest),('Choose log…',self.choose),('Copy prompt',self.copy),('Send me to Google',self.google)]:
            tk.Button(bar,text=label,command=action,bg='#3b3b3b',fg='white',relief='flat',padx=10,pady=10).pack(side='left',padx=3)
        self.output=tk.Text(self,bg='#181c1a',fg='#e6f5ea',wrap='word',font=('Segoe UI',12),padx=12,pady=12)
        self.output.pack(fill='both',expand=True,pady=6)

    def set_text(self,text):
        self.output.configure(state='normal');self.output.delete('1.0','end');self.output.insert('1.0',text);self.output.configure(state='disabled')

    def start(self,action):
        if action=='local':self.latest()

    def latest(self):
        from .logging_io import most_recent_log
        path=most_recent_log(self.directory)
        if path:self.load(path)
        else:self.set_text('No ALDL recordings found. Choose a log or record live data first.')

    def choose(self):
        name=filedialog.askopenfilename(parent=self,title='Choose ALDL recording',initialdir=self.directory,
                                        filetypes=[('ALDL recordings','*.aldl *.txt'),('All files','*.*')])
        if name:self.load(Path(name))

    def load(self,path):
        try:
            report,self.prompt=analyze(path,self.settings);self.path=path;self.set_text(report)
        except (OSError,ValueError,KeyError,TypeError) as exc:
            self.prompt='';self.set_text('Unable to analyze this recording: '+str(exc))

    def copy(self):
        if not self.prompt:self.latest()
        if self.prompt:self.clipboard_clear();self.clipboard_append(self.prompt)

    def google(self):
        if not self.prompt:self.latest()
        if self.prompt:
            import webbrowser
            from urllib.parse import quote
            webbrowser.open('https://www.google.com/search?udm=50&q='+quote(self.prompt))

"""Optional advisor page for the selected 1227747 ECM family only."""
import os
import queue
import threading
import tkinter as tk

from .c1500_advisor import require_vehicle, analyze_log_locally, build_ai_prompt, query_gemini_api
from .logging_io import most_recent_log
from .touch_ui import pixels, touch_text


class AdvisorPage(tk.Frame):
    def __init__(self, parent, settings, logger):
        require_vehicle(settings)
        super().__init__(parent, bg='#202020', padx=20, pady=16)
        self.settings, self.logger = settings, logger
        self.results = queue.Queue()
        self.busy = self.disposed = False
        self.timer = None
        tk.Label(self, text='1227747 · Log Advisor', bg='#202020', fg='white',
                 font=('Segoe UI', -pixels(self, 24), 'bold'), anchor='w').pack(fill='x')
        note = tk.Label(self, text='Local analysis stays on this PC. Ask Gemini sends the generated summary to Google. '
            'Comparison ranges originate from the 1991 C1500; confirm the installed calibration.',
            bg='#202020', fg='#bbbbbb', justify='left', anchor='w', wraplength=600)
        note.pack(fill='x', pady=(8, 12))
        note.bind('<Configure>', lambda event: note.configure(wraplength=max(150, event.width)))
        bar = tk.Frame(self, bg='#202020');bar.pack(fill='x')
        self.buttons = []
        for label, action in [('Analyze Latest Log', 'local'), ('Ask Gemini', 'gemini'), ('Copy AI Prompt', 'copy')]:
            button = tk.Button(bar, text=label, command=lambda a=action: self.start(a),
                bg='#3b3b3b', fg='white', activebackground='#484848', activeforeground='white',
                relief='flat', font=('Segoe UI', 11), padx=12, pady=pixels(self, 14))
            button.pack(side='left', padx=(0, 8), pady=(0, 12));self.buttons.append(button)
        area = tk.Frame(self, bg='#202020');area.pack(fill='both', expand=True)
        self.output = tk.Text(area, wrap='word', bg='#181c1a', fg='#e6f5ea', relief='flat',
            padx=14, pady=14, font=('Consolas', -pixels(self, 14)))
        scroll = tk.Scrollbar(area, command=self.output.yview, width=pixels(self, 48));scroll.pack(side='right', fill='y')
        self.output.configure(yscrollcommand=scroll.set);self.output.pack(side='left', fill='both', expand=True)
        touch_text(self.output)
        self.set_text('Choose Analyze Latest Log. No network request is made until Ask Gemini is pressed.')
        self.timer = self.after(100, self.poll)

    def set_text(self, text):
        self.output.configure(state='normal');self.output.delete('1.0', 'end')
        self.output.insert('1.0', text);self.output.configure(state='disabled')

    def start(self, action):
        if self.busy or self.disposed:
            return
        try:
            path = most_recent_log(self.logger.directory)
        except OSError as exc:
            self.set_text('Unable to read the log folder: ' + str(exc));return
        if path is None:
            self.set_text('No 1227747-family recording is available in this selection’s log folder yet.')
            return
        key, model = '', 'gemini-2.5-flash'
        if action == 'gemini':
            from .configuration import read_toml, default_config_path
            try:
                options = read_toml(default_config_path()).get('ai', {})
                key = options.get('gemini_api_key') or os.environ.get('GEMINI_API_KEY', '')
                model = options.get('gemini_model', model)
            except (OSError, ValueError) as exc:
                self.set_text('Unable to read AI settings: ' + str(exc));return
            if not key:
                self.set_text('Add [ai] gemini_api_key to config.toml or set GEMINI_API_KEY. '
                    'Copy AI Prompt and local analysis also work without an API key.');return
        self.busy = True
        for button in self.buttons:button.configure(state='disabled')
        self.set_text('Analyzing ' + path.name + '…')
        # Parse large logs and perform network requests away from the Tk/acquisition threads.
        def work():
            try:
                text = analyze_log_locally(path, self.settings) if action == 'local' else build_ai_prompt(path, self.settings)
                if action == 'gemini':text = query_gemini_api(text, key, model)
                self.results.put((action, text))
            except Exception as exc:
                self.results.put(('error', f'Unable to analyze {path.name}: {exc}'))
        threading.Thread(target=work, daemon=True, name='1227747 log advisor').start()

    def poll(self):
        if self.disposed:return
        try:
            action, text = self.results.get_nowait()
        except queue.Empty:
            pass
        else:
            if action == 'copy':
                self.clipboard_clear();self.clipboard_append(text)
                text = 'Prompt copied.\n\n' + text
            self.set_text(text);self.busy = False
            for button in self.buttons:button.configure(state='normal')
        self.timer = self.after(100, self.poll)

    def destroy(self):
        self.disposed = True
        if self.timer is not None:
            self.after_cancel(self.timer)
        super().destroy()

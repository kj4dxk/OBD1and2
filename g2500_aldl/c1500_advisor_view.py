"""Optional advisor page for the selected 1227747 ECM family only."""
import os
import queue
import threading
import tkinter as tk

from .c1500_advisor import require_vehicle, analyze_log_locally, build_ai_prompt, query_gemini_api
from .logging_io import most_recent_log
from .touch_ui import pixels, touch_text


def recording_status(settings, directory, path):
    """Local status only. Never probe a port or put device details in an AI prompt."""
    from .configuration import read_toml
    active = settings.decoder.data_standard
    port = getattr(settings, 'com_port', '') or 'No COM selected'
    logs = 'Logs writable' if os.path.isdir(directory) and os.access(directory, os.W_OK) else 'Check log folder'
    prefix = f'{port}  |  {logs}  |  '
    if path is None:
        return prefix + 'No recording', True
    sidecar = path.with_suffix('.meta.toml')
    try:
        if not sidecar.is_file():
            return prefix + f'No metadata, using {active}', True
        recorded = read_toml(sidecar)['decoder']['data_standard']
    except (OSError, ValueError, KeyError, TypeError):
        return prefix + 'Check recording metadata', True
    if recorded != active:
        return prefix + f'Recorded {recorded}, selected {active}', True
    return prefix + f'{active} profile matches', logs != 'Logs writable'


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
        note = tk.Label(self, text='Local analysis stays on this PC. Google AI Mode opens with a prompt; attach the selected log on the AI page if needed. '
            'Comparison ranges originate from the 1991 C1500; confirm the installed calibration.',
            bg='#202020', fg='#bbbbbb', justify='left', anchor='w', wraplength=600)
        note.pack(fill='x', pady=(8, 12))
        note.bind('<Configure>', lambda event: note.configure(wraplength=max(150, event.width)))
        self.status = tk.Label(self, bg='#202020', anchor='w', justify='left', wraplength=600)
        self.status.pack(fill='x', pady=(0, 6))
        self.status.bind('<Configure>', lambda e: self.status.configure(wraplength=max(150, e.width)))
        self.refresh_status()
        bar = tk.Frame(self, bg='#202020');bar.pack(fill='x')
        self.buttons = []
        for label, action in [('Analyze Latest Log', 'local'), ('Send me to Google', 'google'), ('Copy AI Prompt', 'copy')]:
            button = tk.Button(bar, text=label, command=lambda a=action: self.start(a),
                bg='#3b3b3b', fg='white', activebackground='#484848', activeforeground='white',
                relief='flat', font=('Segoe UI', 11), padx=12, pady=pixels(self, 14))
            button.pack(side='left', padx=(0, 8), pady=(0, 12));self.buttons.append(button)
        if settings.decoder.data_standard == 'a058':
            from .road_test import EVENTS
            tools = tk.Frame(self, bg='#202020')
            tools.pack(fill='x', pady=(0, 6))
            menu = tk.Menubutton(tools, text='Mark event', relief='raised', pady=8)
            menu.pack(side='left')
            entries = tk.Menu(menu, tearoff=False)
            menu.configure(menu=entries)
            for label in EVENTS:
                entries.add_command(label=label, command=lambda name=label: self.bookmark(name))
            for label, action in [('Road report', 'road'), ('Compare logs', 'compare'), ('Set baseline', 'save')]:
                button = tk.Button(tools, text=label, command=lambda a=action: self.start(a), pady=8)
                button.pack(side='left', padx=4)
                self.buttons.append(button)
        area = tk.Frame(self, bg='#202020');area.pack(fill='both', expand=True)
        self.output = tk.Text(area, wrap='word', bg='#181c1a', fg='#e6f5ea', relief='flat',
            padx=14, pady=14, font=('Consolas', -pixels(self, 14)))
        scroll = tk.Scrollbar(area, command=self.output.yview, width=pixels(self, 48));scroll.pack(side='right', fill='y')
        self.output.configure(yscrollcommand=scroll.set);self.output.pack(side='left', fill='both', expand=True)
        touch_text(self.output)
        self.set_text('Choose Analyze Latest Log for offline results, Copy AI Prompt, or Send me to Google.')
        self.timer = self.after(100, self.poll)

    def set_text(self, text):
        self.output.configure(state='normal');self.output.delete('1.0', 'end')
        self.output.insert('1.0', text);self.output.configure(state='disabled')

    def refresh_status(self):
        try:
            path = most_recent_log(self.logger.directory)
            text, warning = recording_status(self.settings, self.logger.directory, path)
        except OSError:
            path, text, warning = None, 'Unable to read the log folder', True
        self.status.configure(text=text, fg='#ffbf55' if warning else '#87dc9a')
        return path

    def bookmark(self, label):
        from .road_test import mark
        try:
            path, elapsed = self.logger.marker_target()
            self.status.configure(text=mark(path, label, elapsed), fg='#87dc9a')
        except (OSError, ValueError, AttributeError) as exc:
            self.status.configure(text=str(exc), fg='#ffbf55')

    def start(self, action):
        if self.busy or self.disposed:
            return
        other = None
        if action in ('road', 'compare', 'save'):
            from pathlib import Path
            from tkinter import filedialog, messagebox
            def choose(title):
                return filedialog.askopenfilename(parent=self, title=title, initialdir=self.logger.directory,
                                                  filetypes=[('WinALDL logs', '*.txt'), ('All files', '*')])
            selected = choose('Select A058 recording to review')
            if not selected:
                return
            path = Path(selected)
            if action == 'compare':
                other = choose('Select earlier A058 reference recording')
                if not other:
                    return
            if action == 'save' and not messagebox.askyesno('Set baseline',
                    f'Replace the baseline in this folder with {path.name}?', parent=self):
                return
        else:
            path = self.refresh_status()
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
                if action in ('road', 'compare', 'save'):
                    from .road_test import report
                    self.results.put((action, report(path, other, action == 'save')))
                    return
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
            elif action == 'google':
                from urllib.parse import quote
                import webbrowser
                webbrowser.open('https://www.google.com/search?udm=50&q='+quote(text))
                text = 'Google AI Mode opened. Attach the selected local log on the AI page if it was not carried over.\n\n'+text
            self.set_text(text);self.busy = False
            for button in self.buttons:button.configure(state='normal')
        self.timer = self.after(100, self.poll)

    def destroy(self):
        self.disposed = True
        if self.timer is not None:
            self.after_cancel(self.timer)
        super().destroy()

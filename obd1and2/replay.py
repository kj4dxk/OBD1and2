"""Pauseable, single-owner playback for the desktop event loop."""
import time


class ReplayClock:
    def __init__(self, scheduler, clock=time.monotonic):
        self.scheduler=scheduler
        self.clock=clock
        self.state='stopped'
        self.timer=None
        self.generation=0
        self.factory=self.render=self.iterator=self.pending=None
        self.remaining=0
        self.changed=lambda state:None

    def start(self,factory,render):
        self.stop()
        self.factory,self.render=factory,render
        self.play()

    def _cancel(self):
        self.generation+=1
        if self.timer is not None:
            self.scheduler.after_cancel(self.timer)
            self.timer=None

    def _state(self,state):
        self.state=state
        self.changed(state)

    def play(self):
        if self.state=='playing' or self.factory is None:return
        if self.state=='stopped':
            self.iterator=iter(self.factory())
            self.pending=None
            self.remaining=0
        self._state('playing')
        if self.pending is None:self._next()
        else:self._schedule()

    def _next(self):
        try:
            delay,self.pending=next(self.iterator)
        except StopIteration:
            self.pending=None
            self._state('stopped')
            return
        self.remaining=max(0,delay)/1000
        self._schedule()

    def _schedule(self):
        generation=self.generation
        self.deadline=self.clock()+self.remaining
        def fire():
            if generation!=self.generation or self.state!='playing':return
            self.timer=None
            value=self.pending
            self.pending=None
            self.render(value)
            if generation==self.generation and self.state=='playing':self._next()
        self.timer=self.scheduler.after(max(0,round(self.remaining*1000)),fire)

    def pause(self):
        if self.state!='playing':return
        self.remaining=max(0,self.deadline-self.clock())
        self._cancel()
        self._state('paused')

    def stop(self):
        self._cancel()
        self.iterator=self.pending=None
        self.remaining=0
        self._state('stopped')

    def close(self):
        self.stop()
        self.factory=self.render=None


class ReplayControls:
    def __init__(self,root,parent,before):
        from tkinter import ttk
        self.before=before
        self.frame=ttk.Frame(parent,padding=6)
        self.clock=ReplayClock(root)
        self.label=ttk.Label(self.frame,text='Replay')
        self.label.pack(side='left',padx=6)
        self.play=ttk.Button(self.frame,text='Play',command=self.clock.play)
        self.pause=ttk.Button(self.frame,text='Pause',command=self.clock.pause)
        self.stop=ttk.Button(self.frame,text='Stop',command=self.clock.stop)
        for button in (self.play,self.pause,self.stop):button.pack(side='left',padx=4)
        self.clock.changed=self.update
        self.update('stopped')

    def update(self,state):
        self.label.configure(text='Replay · '+state)
        self.play.configure(state='disabled' if state=='playing' else 'normal')
        self.pause.configure(state='normal' if state=='playing' else 'disabled')
        self.stop.configure(state='disabled' if state=='stopped' else 'normal')

    def start(self,factory,render):
        self.frame.pack(fill='x',before=self.before)
        self.clock.start(factory,render)

    def close(self):
        self.clock.close()
        self.frame.pack_forget()

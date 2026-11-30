"""Assign DPI-sized native icons to Tk's outer HWND without Tk resampling.

Tk's ICO class-icon path can upscale its smallest image. Explicit WM_SETICON
handles let the Windows loader select the correct embedded image instead.
"""
import ctypes,os
from ctypes import wintypes as W

class WindowIcon:
    def __init__(self,root,path):
        self.root=root;self.path=str(path);self.handles=();self.dpi=None;self.hwnd=None
        self.timer=None;self.closed=False;self.error=None
        self.user=ctypes.WinDLL('user32',use_last_error=True)
        self.user.GetParent.argtypes=[W.HWND];self.user.GetParent.restype=W.HWND
        self.user.LoadImageW.argtypes=[W.HINSTANCE,W.LPCWSTR,W.UINT,ctypes.c_int,ctypes.c_int,W.UINT]
        self.user.LoadImageW.restype=W.HANDLE
        self.user.SendMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM];self.user.SendMessageW.restype=W.LPARAM
        self.user.DestroyIcon.argtypes=[W.HANDLE]
        self.user.IsWindow.argtypes=[W.HWND];self.user.IsWindow.restype=W.BOOL
        self.user.GetDpiForWindow.argtypes=[W.HWND];self.user.GetDpiForWindow.restype=W.UINT
        self.user.GetSystemMetricsForDpi.argtypes=[ctypes.c_int,W.UINT]
        self.apply()
        self.bindings={name:root.bind(name,callback,add='+') for name,callback in
                       (('<Map>',self.schedule),('<Configure>',self.schedule),('<Destroy>',self.destroy))}
        self.timer=root.after_idle(self.refresh) # Tk creates its outer HWND at idle.

    def apply(self):
        self.timer=None
        if self.closed:return
        hwnd=self.user.GetParent(self.root.winfo_id())
        if not hwnd:return # Never assign icons to Tk's inner child window.
        dpi=self.user.GetDpiForWindow(hwnd) or 96
        if (hwnd,dpi)==(self.hwnd,self.dpi):return
        small=self.user.GetSystemMetricsForDpi(49,dpi) # SM_CXSMICON
        large=self.user.GetSystemMetricsForDpi(11,dpi) # SM_CXICON
        handles=[]
        try:
            for size in (small,large):
                handle=self.user.LoadImageW(None,self.path,1,size,size,0x10) # IMAGE_ICON, LR_LOADFROMFILE
                if not handle:raise ctypes.WinError(ctypes.get_last_error())
                handles.append(handle)
        except OSError:
            for handle in handles:self.user.DestroyIcon(handle)
            raise
        for kind,handle in enumerate(handles):self.user.SendMessageW(hwnd,0x80,kind,handle) # WM_SETICON
        previous=self.handles
        self.handles=tuple(handles);self.hwnd=hwnd;self.dpi=dpi
        for handle in previous:self.user.DestroyIcon(handle)

    def schedule(self,event):
        if event.widget is not self.root or self.closed or self.timer is not None:return
        self.timer=self.root.after_idle(self.refresh)

    def refresh(self):
        try:self.apply();self.error=None
        except OSError as exc:self.error=str(exc) # Retain the last valid icons.

    def destroy(self,event):
        if event.widget is not self.root or self.closed:return
        self.close()

    def close(self):
        if self.closed:return
        self.closed=True
        if self.timer is not None:self.root.after_cancel(self.timer);self.timer=None
        for name,identifier in self.bindings.items():self.root.unbind(name,identifier)
        self.bindings.clear()
        if self.hwnd and self.user.IsWindow(self.hwnd):
            for kind in (0,1):self.user.SendMessageW(self.hwnd,0x80,kind,0)
        for handle in self.handles:self.user.DestroyIcon(handle)
        self.handles=()

def install(root,path):
    return WindowIcon(root,path) if os.name=='nt' else None

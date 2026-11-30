"""Modern dark native Windows title bar, preserving system caption controls."""
import ctypes
from ctypes import wintypes as W
import os


def apply(root):
    if os.name!='nt':return {}
    user=ctypes.WinDLL('user32',use_last_error=True)
    user.GetAncestor.argtypes=[W.HWND,W.UINT];user.GetAncestor.restype=W.HWND
    hwnd=user.GetAncestor(root.winfo_id(),2)  # GA_ROOT: Tk's outer window.
    if not hwnd:return {}
    dwm=ctypes.WinDLL('dwmapi')
    dwm.DwmSetWindowAttribute.argtypes=[W.HWND,W.DWORD,ctypes.c_void_p,W.DWORD]
    dwm.DwmSetWindowAttribute.restype=ctypes.c_long
    result={}
    # Dark mode, rounded corners, subtle border, charcoal caption, white title.
    for attribute,value in ((20,1),(33,2),(34,0x383838),(35,0x202020),(36,0xffffff)):
        setting=W.DWORD(value)
        result[attribute]=dwm.DwmSetWindowAttribute(hwnd,attribute,ctypes.byref(setting),ctypes.sizeof(setting))
    return result  # Unsupported older Windows attributes leave native defaults.

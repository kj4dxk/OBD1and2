import os,sys,gc,ctypes,unittest
from ctypes import wintypes as W


@unittest.skipUnless(os.name=='nt','Native Windows title bar')
class WindowChromeTests(unittest.TestCase):
    def tearDown(self):gc.collect()

    def test_dark_caption_attributes_and_native_title_remain(self):
        if sys.getwindowsversion().build<22000:self.skipTest('Windows 11 caption colors')
        import tkinter as tk
        from g2500_aldl.windows_chrome import apply
        root=tk.Tk();root.title('ALDLai test title');root.withdraw();root.update_idletasks()
        try:
            result=apply(root)
            self.assertTrue(result);self.assertTrue(all(value==0 for value in result.values()),result)
            self.assertEqual(root.title(),'ALDLai test title');self.assertFalse(root.overrideredirect())
            # Caption color attributes support DwmSetWindowAttribute, but their
            # DwmGetWindowAttribute counterparts are not guaranteed. Check the
            # accepted HRESULTs above and preserve native caption/control styles.
            user=ctypes.WinDLL('user32');user.GetAncestor.argtypes=[W.HWND,W.UINT];user.GetAncestor.restype=W.HWND
            hwnd=user.GetAncestor(root.winfo_id(),2)
            user.GetWindowLongW.argtypes=[W.HWND,ctypes.c_int];user.GetWindowLongW.restype=ctypes.c_long
            style=user.GetWindowLongW(hwnd,-16)
            self.assertEqual(style&0x00C00000,0x00C00000)  # WS_CAPTION
            self.assertTrue(style&0x00080000)  # WS_SYSMENU
        finally:root.destroy()

import ctypes,gc,os,struct,unittest
from ctypes import wintypes as W
from pathlib import Path
import tkinter as tk
from g2500_aldl.windows_icon import install

@unittest.skipUnless(os.name=='nt','Native Windows icon API')
class WindowIconTests(unittest.TestCase):
    def tearDown(self):gc.collect()
    def test_window_icons_use_exact_ico_pixels_and_release_handles(self):
        root=tk.Tk();root.withdraw()
        user=ctypes.WinDLL('user32');gdi=ctypes.WinDLL('gdi32')
        user.GetDC.argtypes=[W.HWND];user.GetDC.restype=ctypes.c_void_p
        user.ReleaseDC.argtypes=[W.HWND,ctypes.c_void_p]
        gdi.GetDIBits.argtypes=[ctypes.c_void_p,ctypes.c_void_p,W.UINT,W.UINT,ctypes.c_void_p,ctypes.c_void_p,W.UINT]
        gdi.DeleteObject.argtypes=[ctypes.c_void_p]
        class Info(ctypes.Structure):_fields_=[('icon',W.BOOL),('x',W.DWORD),('y',W.DWORD),('mask',W.HBITMAP),('color',W.HBITMAP)]
        class Bitmap(ctypes.Structure):_fields_=[('type',W.LONG),('width',W.LONG),('height',W.LONG),('stride',W.LONG),('planes',W.WORD),('bits',W.WORD),('pixels',ctypes.c_void_p)]
        user.GetIconInfo.argtypes=[ctypes.c_void_p,ctypes.POINTER(Info)]
        gdi.GetObjectW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p]
        def pixels(handle):
            info=Info();self.assertTrue(user.GetIconInfo(handle,ctypes.byref(info)))
            bitmap=Bitmap();gdi.GetObjectW(info.color,ctypes.sizeof(bitmap),ctypes.byref(bitmap))
            w,h=bitmap.width,bitmap.height
            header=ctypes.create_string_buffer(struct.pack('<IiiHHIIiiII',40,w,-h,1,32,0,w*h*4,0,0,0,0))
            buffer=ctypes.create_string_buffer(w*h*4);dc=user.GetDC(None)
            try:self.assertEqual(gdi.GetDIBits(dc,info.color,0,h,buffer,header,0),h)
            finally:user.ReleaseDC(None,dc);gdi.DeleteObject(info.mask);gdi.DeleteObject(info.color)
            return (w,h,buffer.raw)
        user.CreateIconFromResourceEx.argtypes=[ctypes.c_void_p,W.DWORD,W.BOOL,W.DWORD,ctypes.c_int,ctypes.c_int,W.UINT]
        user.CreateIconFromResourceEx.restype=ctypes.c_void_p
        path=Path(__file__).resolve().parents[1]/'assets/ALDLai.ico'
        source=path.read_bytes();resources={}
        for i in range(struct.unpack_from('<H',source,4)[0]):
            w,h,_,_,_,_,length,offset=struct.unpack_from('<BBBBHHII',source,6+i*16)
            resources[w or 256]=source[offset:offset+length]
        controller=None
        try:
            root.iconbitmap(default=str(path))
            controller=install(root,path);root.deiconify();root.update()
            for kind,handle in enumerate(controller.handles):
                actual=pixels(handle);size=actual[0]
                data=ctypes.create_string_buffer(resources[size])
                reference=user.CreateIconFromResourceEx(data,len(resources[size]),1,0x30000,size,size,0)
                self.assertTrue(reference)
                try:self.assertEqual(actual,pixels(reference)) # Catch Tk upscaling a 16px image into a 48px handle.
                finally:controller.user.DestroyIcon(reference)
                assigned=controller.user.SendMessageW(controller.hwnd,0x7f,kind,0)
                self.assertEqual(assigned,handle)
            old=controller.handles;controller.apply();self.assertEqual(controller.handles,old)
            controller.close();controller.close()
            self.assertEqual(controller.handles,());self.assertFalse(controller.bindings)
            for kind in (0,1):self.assertEqual(controller.user.SendMessageW(controller.hwnd,0x7f,kind,0),0)
        finally:
            if controller:controller.close()
            root.destroy()

if __name__=='__main__':unittest.main()

import gc
import tkinter as tk
import unittest
from types import SimpleNamespace
from g2500_aldl.iac_view import MapPanel
from g2500_aldl.maps import PAIR_AXES


class MapLayoutTests(unittest.TestCase):
    def tearDown(self):gc.collect()

    def test_single_sample_variation_is_gray_na(self):
        root=tk.Tk();root.withdraw()
        store=SimpleNamespace(view=lambda metric:(None,{'0,0':{'count':1,'sum':10,'mean':10,'m2':0}},{}))
        try:
            panel=MapPanel(root,store,'TPS_Variation');panel.refresh()
            items={panel.canvas.itemcget(i,'text'):panel.canvas.itemcget(i,'fill')
                   for i in panel.canvas.find_all() if panel.canvas.type(i)=='text'}
            self.assertEqual(items['N/A'],'#aaaaaa')
            self.assertEqual(items['n=1'],'#aaaaaa')
        finally:root.destroy()

    def test_axes_legends_and_elapsed_time_boundaries(self):
        root=tk.Tk();root.geometry('480x700')
        store=SimpleNamespace(view=lambda metric:(None,{'0,0':{'count':2,'sum':20,'mean':10,'m2':8}},{}))
        try:
            for metric in ('TPS_Average','TPS_Variation','IAC_Return'):
                panel=MapPanel(root,store,metric);panel.pack(fill='both',expand=True)
                root.update();panel.refresh()
                axis=panel.canvas.find_withtag('column-axis')[0]
                self.assertEqual(panel.canvas.itemcget(axis,'text'),PAIR_AXES[metric][3])
                self.assertLess(panel.canvas.coords(axis)[0],panel.canvas.winfo_width())
                ticks=panel.legend.find_withtag('legend-tick')
                values=panel.legend.find_withtag('legend-value')
                self.assertEqual(len(values),5)
                for tick,value in zip(ticks,values):
                    self.assertEqual(panel.legend.coords(tick)[0],panel.legend.coords(value)[0])
                if metric=='IAC_Return':
                    zero=panel.canvas.find_withtag('column-value')[0]
                    self.assertEqual(panel.canvas.itemcget(zero,'text'),'0s')
                    cell=next(i for i in panel.canvas.find_all() if panel.canvas.type(i)=='rectangle')
                    self.assertEqual(panel.canvas.coords(zero)[0],panel.canvas.coords(cell)[0])
                panel.destroy()
        finally:root.destroy()

"""Five aligned numeric ticks beside a smooth observed-value color bar."""
from .map_colors import smooth_color


def draw_legend(canvas, low, high, unit):
    canvas.delete('all')
    width=max(160,canvas.winfo_width())
    left,right=32,width-32
    for i in range(150):
        canvas.create_rectangle(left+(right-left)*i/150,0,
                                left+(right-left)*(i+1)/150,16,
                                fill=smooth_color(i/149 if low!=high else .5),outline='')
    for i in range(5):
        t=i/4;x=left+(right-left)*t
        canvas.create_line(x,16,x,22,fill='#ffffff',tags='legend-tick')
        canvas.create_text(x,32,text=f'{low+(high-low)*t:.1f}',
                           fill='#ffffff',font=('Consolas',10),tags='legend-value')
    canvas.create_text(width/2,51,text=unit,fill='#ffffff',font=('Segoe UI',10))

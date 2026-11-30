"""Render the native OBD1and2 vector design as a yellow multi-size Windows icon."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
scale = 4
image = Image.new('RGBA', (256*scale, 256*scale))
draw = ImageDraw.Draw(image)
draw.rounded_rectangle((8*scale, 8*scale, 248*scale, 248*scale),
                       radius=38*scale, fill='#101b24', outline='#ffff00', width=10*scale)
for text, baseline, size in [('OBD', 111, 88), ('1+2', 216, 104)]:
    font = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', size*scale)
    draw.text((128*scale, baseline*scale), text, font=font, fill='#ffff00', anchor='ms')
image = image.resize((256, 256), Image.Resampling.LANCZOS)
image.save(root/'assets/OBD1and2.png')
image.save(root/'assets/OBD1and2.ico', sizes=[(n,n) for n in (16,20,24,32,40,48,64,96,128,256)])

"""Export the text-free yellow engine artwork at native Windows icon sizes."""
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parents[1]
image = Image.open(root/'assets/obd1and2-engine-source.png').convert('RGBA')
bounds = image.getbbox()
if not bounds:raise ValueError('Engine artwork is empty')
image = image.crop(bounds)
image.thumbnail((248,248), Image.Resampling.LANCZOS)
square = Image.new('RGBA',(256,256))
square.alpha_composite(image,((256-image.width)//2,(256-image.height)//2))
image = square
image.save(root/'assets/OBD1and2.png')
image.save(root/'assets/OBD1and2.ico', sizes=[(n,n) for n in (16,20,24,32,40,48,64,96,128,256)])

"""Render the authoritative SVG into PNG and native Windows ICO sizes.

Install packaging/requirements-icons.txt to regenerate; not a runtime dependency.
"""
from io import BytesIO
from pathlib import Path
from PIL import Image
from resvg_py import svg_to_bytes

root = Path(__file__).resolve().parents[1]
sizes=(16,20,24,32,40,48,64,96,128,256)
frames=[]
for size in sizes:
    png=svg_to_bytes(svg_path=str(root/'assets/OBD1and2.svg'),width=size*4,height=size*4)
    frames.append(Image.open(BytesIO(png)).convert('RGBA').resize((size,size),Image.Resampling.LANCZOS))
image=frames[-1]
image.save(root/'assets/OBD1and2.png')
image.save(root/'assets/OBD1and2.ico',sizes=[(n,n) for n in sizes],append_images=frames[:-1])

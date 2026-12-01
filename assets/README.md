# ALDLai application icon

The original transparent engine/GM artwork was generated for this project at the
owner's request. Its broad central engine block carries large black GM lettering
on amber, for legibility at small sizes.
The built-in image-generation tool was used; the exact prompt is in
[`icon-prompt.txt`](icon-prompt.txt).

- `aldlai-engine-gm-source.png`: original generated artwork, unchanged.
- `ALDLai.png`: square transparent 256-pixel export, preserving aspect ratio.
- `ALDLai.ico`: Windows icon with 16, 20, 24, 32, 40, 48, 64, 96, 128, and 256
  pixel representations.

Exports only scale and center the original on transparent padding. The EXE embeds
the ICO and the Tk window uses the same file. GM lettering identifies the supported
vehicle family; this community project is not an official General Motors product.

The runtime assigns DPI-sized icons directly to Tk's outer Windows HWND with
`LoadImageW` and `WM_SETICON`. The original Tk class-icon path registered visibly
blurred images at 150% display scaling even though the ICO contained exact
24/48-pixel entries. Native window icons now use those entries directly and are
refreshed when the window's DPI changes. Owned handles are released on replacement
and shutdown. The regression test compares actual native icon pixels with the
matching ICO resource, not just dimensions. Artwork and ICO contents are unchanged.
API references: [LoadImage](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-loadimagew)
and [WM_GETICON](https://learn.microsoft.com/en-us/windows/win32/winmsg/wm-geticon).

## OBD1and2 icon

OBD1and2 uses the same engine silhouette in yellow, with black mechanical detail lines and no lettering. `OBD1and2.svg` is the authoritative original vector drawing: paths and circles, with no embedded raster or text elements. Its black outer stroke is 9 SVG units, 3× the previous 3-unit vector outline, so the border remains visibly bold at 24–32 pixel taskbar sizes. The old `obd1and2-engine-source.png` is retained only as historical reference.

Install `packaging/requirements-icons.txt`, then run `python packaging/render_icon.py` to regenerate `OBD1and2.png` and `OBD1and2.ico`. Each native ICO size is rendered from the SVG at 4× resolution and downsampled once. The ICO includes 16, 20, 24, 32, 40, 48, 64, 96, 128 and 256 pixels. Icon-rendering dependencies are development tools, not application runtime requirements.

# Source provenance

The initial working tree was extracted with git archive from [ALDLai f1959790b2a1bd715c2f548867c8f2e710a6eb7b](https://github.com/kj4dxk/ALDLai/commit/f1959790b2a1bd715c2f548867c8f2e710a6eb7b). All tracked source, assets, research, tests, packaging and notices were copied. Credentials, local settings, virtual environments, executables, vehicle captures and Git history were excluded. The original README is retained as README-ALDLai.md.

The new OBD-II package is obd1and2/, launched by obd1and2_app.py. Original ALDL module names remain for reuse. The shared gauge renderer accepts optional generic readings while preserving old calls. ALDL data paths are isolated under OBD1and2-ALDL. The original ALDLai working tree/repository is unchanged by this new project.

Three inherited Tk tests asserting full untruncated labels now explicitly simulate a wide work area; their previous assumptions fail on the current portrait monitor's half-width. The OBD-II view is separately smoke-tested on the actual display with minimum width and scrollbars. This is not a claim of improved narrow-window rendering of the inherited ALDL canvas.

Original code/documentation retain CC BY-SA 3.0; existing third-party terms/provenance are preserved. No python-OBD implementation is copied, bundled or added as a dependency; its primary-source documentation was used to cross-check public standard formulas.

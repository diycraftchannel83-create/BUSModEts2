# BUSModEts2 Windows Livery Studio

A Windows desktop texture/livery editor for ETS2 bus and truck skin projects. This is the first desktop companion milestone; it complements the existing Android concept editor and Blender/SCS asset pipeline.

## Requirements
- Windows 10/11 64-bit
- Python 3.10 or newer
- Internet connection for the first dependency installation

## Run
Double-click `run_windows.bat`, or run:

```powershell
py -3 -m pip install -r requirements.txt
py -3 main.py
```

## Included
- 2048 x 2048 livery canvas (configurable dimensions)
- Brush painting, color selection, and adjustable brush size
- Text and image/logo placement
- Layer list, visibility, opacity, reordering, and deletion
- Optional UV-guide overlay that is not baked into the exported skin
- Save/open editable `.bmlivery` project files
- Export final PNG texture
- Optional DDS conversion through a user-supplied Microsoft DirectXTex `texconv.exe`

## Workflow
1. Import a UV guide using **Load UV Guide**; this is only a visual reference.
2. Add paint, text, and logo layers and design the skin over the guide.
3. Hide the UV guide before exporting; it is never included in the final texture.
4. Save the editable project and export a PNG.
5. For DDS, choose a compatible `texconv.exe` and a compression format supported by the target ETS2 material/profile.

## Important
This editor creates textures; it does not guess a mod's UV layout, material path, skin definition, or vehicle compatibility. Use the exact UV template and texture settings supplied by the authorized vehicle/mod author. DDS export is an optional external conversion step. Complete SCS packaging and in-game validation remain separate pipeline stages.

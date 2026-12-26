# What belongs here

Nothing in this folder is published: it was taken from the original demo.  This is
what the converters (`tools/hw*.py`) read, and the script in `tools/amiga/` that
made it.  The `.xz` files hold JSON or a small binary format that the docstring or
the `data()` / `load()` function of the converter explains.

| File | What | Made by |
|---|---|---|
| `amiga/global_trash_3_v2.mod` | the soundtrack's module | the original demo |
| `cpc/hardwired_dma_data/` | the music converted for the AY: a YM5 file (bass), `sid_table.csv` (melody: frame, channel, lines a cycle, level, duty), drum clips of 4-bit volumes with an index and triggers | converted from the module |
| `intro/frames.xz`, `intro/intro.wav` | every frame of the intro; its sound, 16 bit mono, 156 samples a frame | `intro_frames.py`, `intro_audio.py` |
| `credits/credits.xz` | the lines of text, where each is in every frame | `credits_frames.py` |
| `zoom/zoom.xz` | the zooming logos, 320 x 200, 1 bit, every frame | `zoom_frames.py` |
| `bobs/bobs.xz` | the wire box's pictures, the discs' positions, the caption | `bobs_frames.py` |
| `spline/spline.xz` | 8 corners and the curve's points for each picture | `spline_frames.py` |
| `glenz/glenz.json`, `titles.xz` | five target shapes, springs, 48 faces, 72 edges; the titles | `glenz_data.py` |
| `elastic/elastic.xz` | three points a frame, the caption | `elastic_data.py` |
| `bubbles/bubbles.xz` | 121 points, the sine, the text | `bubbles_data.py` |
| `toilet/toilet.xz` | 36 pictures | `toilet_data.py` |
| `twist/twist.xz` | the ribbon's lines and phases, the statue | `twist_data.py` |
| `cube/cube.xz` | the logo, 1,335 holes | `cube_data.py` |
| `blur/blur.xz` | sine table, five objects (points, lines), angles | `research/mbextract.py` |
| `stars/stars.xz` | points, the camera's angles and distance | `research/stextract.py` |
| `valley/valley.xz`, `balls.xz`, `dots.xz`, `hand.xz` | the valley in 4 pens, the balls' bounces, the dot ball's 179 points and way, the hand | `research/vextract.py`, `vballs.py`, `dspd.py`, `hdata.py` |
| `ice/ice.xz`, `cubes.xz`, `rise.bin` | the letters' corners and the caption; the glass cubes' 8 corners a frame; 11 pictures our own code recorded | `research/icedata.py`, `gcdata.py`, `cubes_smooth.py`, `test_hwice_z80.py` |
| `light/light.xz` | polygons, colours and the light for each frame | `light_data.py` |
| `ship/ship.xz`, `pics.xz` | the ship's polygons and points; the still pictures | `ship_data.py`, `ship_pics.py` |
| `logo/logo.xz` | the big logo in 3 greys | `logo_data.py` |
| `end/end.xz` | letters, 17 texts, 16 small pictures | `end_data.py` |

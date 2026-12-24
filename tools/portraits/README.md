# How the portraits are made

Each portrait in `src/people/` starts from one flat drawing and ends as a small animated figure. File names are drawing numbers, the same ones `#portrait-8` uses. The browser downloads a figure the first time someone opens it. If that fails, the hand-built map figure stands in.

## Steps

1. **Shape.** [TRELLIS.2](https://github.com/microsoft/TRELLIS.2) turns the drawing into a rough 3D model. It runs in ComfyUI on a laptop with an 8 GB graphics card, about 90 seconds each. Each person gets two takes, and the better one is picked by eye.
2. **Paint.** `paint.py` finds the angle the artist drew from, lines up the eyes, nose and mouth, and paints the drawing back onto the model. The model's own colours come out very dark, so they are only used as hints. Sides the drawing can't show borrow colour from the nearest painted surface, measured by walking over the body.
3. **Seams.** `seams.py` splits the figure into pieces, such as shirt, arm, sock and sole, along the borders in the model's own dark paint. Drawing paint that spilled over a border is removed, and sides nobody drew take the colour of their own piece. When the model's paint is unclear, run the same TRELLIS.2 job with another texture seed: the shape is identical, and `seams.py` can read the borders from that copy.
4. **Touch up.** `grid.py` shows four measured views. Spots hidden behind a pet or a sleeve get a colour by hand in `people/<number>.json`, and `touch.py` applies it.
5. **Joints.** `joints.py` finds shoulders, elbows, knees and so on with MediaPipe, from three angles at once.
6. **Rig and shrink.** `rig.py` runs in Blender. It drops surfaces nobody can see, such as the shirt under a jacket, then cuts the model to about 14,500 triangles (18,000 with pets), keeping more where two colours meet, bakes a 1024-pixel WebP picture, attaches the surface to a skeleton, and writes one compact file.

Movement is not stored in the files. `src/portrait-body.mjs` moves every skeleton with the same code: breathing, shifting weight, looking around and greeting.

## Settings for each person

`people/<number>.json` may hold:

| Setting | Meaning |
|---|---|
| `wave` | `L` or `R` raises that hand. `upL` or `upR` moves a hand that is already up. `ride` and `run` are for the snowboarders and the runner. Without it, the person nods. |
| `free` | Hands to cut loose from a hip or pocket before waving |
| `faces` | Triangles to keep |
| `touch` | Colour fixes. `touch.py` explains the format. |
| `seams` | Options for `seams.py`, such as `JOIN` (how alike two colours must be to count as one) |
| `still` | Boxes that never move, for a pet joined to a leg |
| `sunglasses` | Hangs a pair on the collar (Alex) |

## Run it again

```sh
pip install bpy trimesh opencv-python numba scipy pillow playwright
export POSE=<folder with pose.html, face.html and node_modules/@mediapipe>
python3 paint.py model.glb drawing.png work/08
STATE=1 python3 paint.py model.glb drawing.png work/08
python3 seams.py model.glb work/08 [recoloured.glb]
cp people/8.json work/08_extra.json
python3 touch.py work/08
python3 joints.py work/08_fit.npz work/08_tex.png work/08_joints.json
python3 rig.py work/08 ../../src/people/8.bin 18000
```

Set `TRUST=1` for `paint.py` when someone holds a pet or prop, `TILT=1` for a drawing that leans, and `PAIRS` to match points by hand when no face is found.

## Traps

- A few triangles in each model have a texture position that wraps from 1 to 0. Drawn plainly, they cross the whole picture and leave thin dashes on someone's back. Every script skips them.
- Blender's unwrap can fold a patch over itself, so two places share one bit of paint. `rig.py` gives those triangles their own patch.
- `seams.py` cleans hair off cheeks only if the joints file already exists, so run it again after `joints.py`.
## Clean up the baked textures

Keep the outputs of `rig.py` in a separate folder. The original set is also available in `src/people` at commit `661b4c0`. Always start from those files to avoid repeatedly compressing the colours.

From the repository root, use Node 24 and install Sharp for this offline step. The website has no dependency on it.

```sh
npm install --no-save --package-lock=false sharp@0.35.5
export PORTRAIT_INPUT=/path/to/rig-exports
node tools/portraits/cleanup/bake.cjs 0 1
node build.cjs
node --test
```

Omit the numbers to rebuild all 38 figures. In PowerShell, set `$env:PORTRAIT_INPUT` to the input folder. The script reads numbered files such as `0.bin` and replaces the corresponding files in `src/people`.

The bake fits the original drawing to each head, tests which surfaces are visible and uses the skeleton and the per-person settings in `materials.cjs` to colour hidden areas. Eight depth views help choose a surface where UVs overlap. A final pass extends the colours into the gaps between UV islands for texture filtering. Portrait 13 has a separate UV patch on its forearm. Vertices along that seam are duplicated with identical positions, normals and joint weights. All figures retain the same triangle surfaces and skeletons. Recheck the settings in the bind pose if the underlying shape changes.

## Known limits

- Fingers move together, and a sleeve stretches a little on a big wave.
- Backs are a best guess, because nobody drew them.
- Small print and thin lines, such as a drinking straw or racket strings, are lost.

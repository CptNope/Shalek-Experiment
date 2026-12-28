# How the portraits are made

Each portrait in `src/people/` starts from one flat drawing and ends as a small animated figure. File names are drawing numbers, the same ones `#portrait-8` uses. The browser downloads a figure the first time someone opens it. While it loads, the light model of the same person from the team file stands in.

## Steps

Pieces are cut and joined with `parts/make.py`, which runs every step below for one person.

1. **Take the drawing apart.** The head, the body and each pet are cut out separately. Qwen-Image-Edit-2511 redraws each piece on its own, filling in what another piece was covering. `orig.py` then puts the original drawing's own pixels back wherever the two agree.
2. **Shape.** [TRELLIS.2](https://github.com/microsoft/TRELLIS.2) turns each piece into a 3D model. Both models run in ComfyUI on a laptop with an 8 GB graphics card. A head modelled alone gets all the detail that a whole group used to share.
3. **Clean.** `strip.py` takes off the plain shirt that comes with a head, and `cap.py` the white cap on a neck.
4. **Paint.** `multipaint.py` finds the angle the artist drew from, fits the drawing onto the model and paints it. Everywhere else keeps the model's own shading, with each of its colours shifted to the matching colour in the drawing.
5. **Join.** `join.py` sets the head on the neck and places the pets. Both pieces came from the same drawing, so the drawing says where they go. `dab.py` removes specks, `tuck.py` folds a flared neck back into a collar, and `touch.py` recolours a box by hand.
6. **Joints.** `joints.py` finds shoulders, elbows, knees and so on with MediaPipe, from three angles at once.
7. **Rig and shrink.** `rig.py` runs in Blender. It cuts the person to 18,000 triangles (24,000 with pets; Karla has 32,000), bakes a 2048-pixel WebP picture, attaches the surface to a skeleton, and writes one compact file.

Movement is not stored in the files. `src/portrait-body.mjs` moves every skeleton with the same code: breathing, shifting weight, looking around and greeting.

## Settings for each person

`parts/people.json` holds the settings of the current figures, by drawing number. `parts/geo.json` says how each piece was cut from its drawing, and `parts/pose.json` holds the face and body points found in the drawings. From `people/<number>.json`, only `wave` and `headshare` still count. The rest belongs to the first set.

The options of `people/<number>.json`, which also work under `rig` in `parts/people.json`:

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

## The core body

Alex, Jim, Sonny and five people in long trousers (Sergio 10, Adam 12, Trent 13, Mark 24 and Tyler 31) use `core/corebody.py <number>` instead of steps 5 to 7. `core/people.py` holds each person's settings.

- `core.py` and `pose.py` load the CC0 body and rig from [MPFB2](https://github.com/makehumancommunity/mpfb2) and stretch and bend them to the joints found in step 6.
- The clothes are hollow TRELLIS.2 models made from pictures of the empty shirt and shorts. `dress.py` fits them in a plain A-pose, ties them to the body's bones and carries them into the drawing's pose.
- Skin under cloth is removed, except inside collars and sleeves, where a turn or a wave would show the gap.
- Every piece is shrunk and painted on its own, so colours cannot cross. The drawing only paints a piece where it shows that piece, in that piece's colour.
- The head, hair and shoes come from the person's earlier model. Below the jaw, the core neck takes over.
- People in long trousers stand still, so they keep the drawn trousers of their earlier model too (`keep_low`). The lower shirt is shaped to that waist, holes left by the old hands are closed, and fingers inside a pocket are left out.

### Only a new neck

`core/neckfit.py <number>` is for people whose clothes, hair and hands already look right. It removes the torn skin between jaw and collar and fits the core body's neck, sized to the person's own. `NECK` in `core/people.py` holds the settings for the 27 figures done this way.

- It reads bone weights from `src/people/<number>.bin` as it was before the new neck (commit `12d8bf0`), and stops if the file already has one.
- `keep_colour` is for hair or a jacket close to skin colour. `nudge` moves the nape forward, inside the collar.
- `turned` is for a head that faces sideways. `core/touches.py` holds one-off repairs: Tammy's straps, Jeff's racket, Daniela's hair ends, and Tyler's shirt and pendant.
- Set `BEFORE` to a folder with the earlier files to run it again.
- Jasmin (29), Karla (20) and Bokai on his snowboard (35) keep their earlier necks.

Karla also has a core version, on the `core-body` branch, but her current figure is closer to the drawing.

## The first set, made from whole drawings

These scripts made the figures up to commit `03d249c`.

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

## Clean up the baked textures of the first set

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
- Jeff's racket has a solid face, and Tammy's leash ends in the air.
- Some neck edges are slightly ragged up close.
- On the core body, Jim's and Sonny's hip hands sit slightly too far forward, and Alex's sunglasses stand out a little from the side.

The page downloads the copies in `src/small/`. Run `python3 tools/shrink.py` after changing any file in `src/people`, `src/areas` or `src/crowds`; `npm test` fails if a copy is out of date.

# Detailed places

Clicking a location on the map opens the detailed drawing of that place from shaleklab.com, rebuilt as a small 3D scene.
Each scene is one file, `src/areas/<number>.bin`, fetched only when someone opens it. `src/area.mjs` draws it.

| Place | File | Triangles | Draw calls | Size |
|---|---|---|---|---|
| Lab Headquarters | `0.bin` | 65,336 | about 20 | 1.3 MB |
| Communal Space | `1.bin` | 40,948 | 16 | 0.9 MB |
| Collaboration Hub | `2.bin` | 19,745 | 17 | 0.5 MB |

## How a scene is made

1. The drawing is read with one fixed viewpoint, 33 degrees above the ground. From there the 3D scene lines up with the drawing.
2. `headquarters.py` lists the buildings. A roof is fully visible from above, so its outline, moved down by the building's height, is the footprint.
3. `solids.py` turns those into solid shapes. Each face is painted from the drawing where the drawing shows it. Hidden parts are filled from the same face, and walls that face away borrow the paint of the matching wall in front, so the backs are a guess.
4. `leaves_hq.py` picks out the trees by colour. `trees.py` fills each outline with leafy balls, painted with the drawing.
5. `cells_hq.py` separates each round cell's body from its shine, so the body rolls while the light stays still. The flat purple cells are cut out and given thickness.
6. `roads.py` lays the ground back where things stood on it, then redraws the roads underneath.
7. `area.py hq 0` puts it together, with soft shadows painted into the ground, so the page draws none.

Step 7 reads `raster` from `tools/portraits/core/u.py`. Folder names at the top of the scripts are the ones used here and will need changing elsewhere.

## The Collaboration Hub

`hub.py` holds its measurements, `prep_hub.py` finds its trees and its purple cell, and `area.py hub 2` builds it.

- The land and the dock stand above the water, so there are two grounds, each cleaned separately.
- `kit.py` builds the railings, tires, sign posts, seaplanes and ducks from plain colours. They are lifted off the drawing first, and the deck planks are filled along their own direction.
- The planes and ducks ride on the water, and the page sways the drawn water slightly.
- The drawing crops the top of the terminal's roof, so the missing part is a guess.

## The Communal Space

`communal.py` holds its measurements, and `area.py beach 1` builds it. Its leaves are found in `communal.py` too.

- The palms, parasols, stools, railings, ski lift and snowy pines come from `kit.py`. The lift hangs without pylons, as drawn.
- The spiky orange cell is a ball with knobs added by the page.
- Only the blue parts of the ground sway.

No image or 3D generator was used for any of the three places.

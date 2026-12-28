# Detailed places

Clicking a location on the map opens the detailed drawing of that place from shaleklab.com, rebuilt as a small 3D scene.
Each scene is one file, `src/areas/<number>.bin`, fetched only when someone opens it. `src/area.mjs` draws it.

| Place | File | Triangles | Draw calls | Size |
|---|---|---|---|---|
| Lab Headquarters | `0.bin` | 65,336 | about 20 | 1.3 MB |
| Communal Space | `1.bin` | 40,948 | 16 | 0.9 MB |
| Collaboration Hub | `2.bin` | 19,745 | 17 | 0.5 MB |
| Autoimmune & Inflammatory Disease Base | `3.bin` | 40,142 | 28 | 0.9 MB |
| Cancer Base | `4.bin` | 41,270 | 15 | 0.9 MB |
| Infectious Disease Base | `5.bin` | 43,101 | 16 | 1.0 MB |

## How a scene is made

1. The drawing is read with one fixed viewpoint, 33 degrees above the ground. From there the 3D scene lines up with the drawing.
2. `headquarters.py` lists the buildings. A roof is fully visible from above, so its outline, moved down by the building's height, is the footprint.
3. `solids.py` turns those into solid shapes. Each face is painted from the drawing where the drawing shows it. Hidden parts are filled from the same face, and walls that face away borrow the paint of the matching wall in front, so the backs are a guess.
4. `leaves_hq.py` picks out the trees by colour. `trees.py` fills each outline with balls, melts the ones that touch into one leafy crown, and paints it with the drawing. It needs `scikit-image` and `fast-simplification`.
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

## The three disease areas

`inflam.py`, `cancer.py` and `infect.py` hold their measurements. Build them with `area.py inflam 3`, `area.py cancer 4` and `area.py infect 5`.

- `puffs.py` makes soft shapes painted with the drawing: `ball`, `cushion` (an outline blown up, facing the viewpoint) and `lay` (something on the ground that swells up, where every point keeps its own pixel).
- With `AUTO`, everything built takes part in deciding which pixels show what, so nothing has to be masked by hand.
- Cells in piles carry a beat of their own. The page's shader bobs them all in one draw call.
- Glass is clear face on and whiter where it curves away. Holograms keep shining at night.
- Buildings with rooms inside are painted from the outside, except the glass hall, the protein house and the cell tank, which are open.

No image or 3D generator was used for any of the six places.

## The people in the places

`crowd.py` makes `src/crowds/<0-5>.bin` from the finished portraits; run it again after changing a portrait. `places.py` says where each person stands.

1. Each figure is wrapped in one clean outer skin, so folded necks and linings inside it cost nothing.
2. It is reduced to about 1,450 triangles (2,300 with a pet), and the head keeps more of them than the clothes do.
3. The surface is cut into a few flat pieces and repainted from the portrait. Faces get the largest share.
4. A whole team goes into one mesh, one picture and one skeleton. `src/crowd.mjs` draws it in one call and moves everyone with the portraits' own code.

`crowd.py map` makes `src/crowds/map.bin`, the same people lighter still for the islands. Each person is stored once, and `makeTownsfolk` in `src/crowd.mjs` places a copy wherever `src/placements.json` puts them. The hand-built figures in `src/team.mjs` still decide where everyone stands and moves, but they are drawn only if that file fails to load.

On screen a place fills the window. Its ground picture carries on past the edges, mirrored and out of focus, so no empty background shows, and the info card can be tucked away. `src/area.mjs` does the framing in `step`.

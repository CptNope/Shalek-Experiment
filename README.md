# Shalek Islands

[Compare the portraits](https://cptnope.github.io/Shalek-Experiment/#portraits) · [Meet the team in 3D](https://cptnope.github.io/Shalek-Experiment/#team) · [Explore the islands](https://cptnope.github.io/Shalek-Experiment/) · [Compare with the illustration](https://cptnope.github.io/Shalek-Experiment/#compare)

An interactive Three.js interpretation of the [Shalek Lab homepage](https://shaleklab.com/). Follow either dragon, switch between daylight and night, or zoom in on the orcas, seals, dolphins and schooling fish. Use a browser with WebGL 2 and hardware acceleration for best performance.

## Performance

**[Read the performance report](https://cptnope.github.io/Shalek-Experiment/performance.html)** for every optimization with its before and after numbers, and the AI models used.

**[Read the development log](https://cptnope.github.io/Shalek-Experiment/history.html)** for the history of the map, change by change, with pictures of it at eight points along the way.

| | Before | Now |
|---|---|---|
| Download, compressed | 6.02 MB | 1.40 MB |
| Time until the map is moving, no graphics chip | 8.0 s | 3.0 s |
| Draw commands, busiest frame | 1,294 | 324 |
| Typical frame on a PC with Intel Iris Xe graphics | 62 ms | 29 ms |

On an Android phone, the full map and close-ups run at 60 frames per second at full quality.

## Controls

- Drag to orbit, scroll or pinch to zoom, and Shift-drag to pan.
- Press **1–6** to visit a location or **Escape** to return to the overview.
- Choose **People in 3D** at a location, click a figure while zoomed in, or press **T**. Drag to rotate a portrait. Use the magnifier, pinch, scroll or press **+** and **−** for a closer look. The left and right arrows change people while keeping your angle and zoom. Press **Escape** to return.
- In a portrait, select **Compare** or press **C** to browse all 38 original drawings and their moving models. The magnifier zooms both panels. Drag to rotate the model. Toggle **Compare** again for the current model’s local group.
- Press **D** to cycle through both dragons and the map.
- Press **C** for a side-by-side comparison. Use the left and right arrows to change views.
- Press **F**, or add `#speed` to the address, to see the frame rate, quality level and picture size.
- Press **Space** to pause or resume. The animation starts paused if reduced motion is enabled.

## People on the islands

The six locations have 16, 16, 10, 11, 12 and 11 placements respectively. The models interpret the team illustrations from the [original interactive map](https://shaleklab.com/) with light copies of the 3D portraits, including a runner, two snowboarding variants and companion animals. The placement coordinates are adapted to the 3D landscape. Alex Shalek appears at headquarters and the pier, as on the homepage. Everyone on the map comes from the homepage illustration. The same people stand in the six detailed places, where tapping someone opens their portrait.

People greet you when you visit a location or open a portrait. In between they wave now and then, shift their weight and turn to talk to the person beside them. Wind moves the trees and the flag, the tissue swells slowly and bright pulses run down the lava.

Portraits use separate figures made from the drawings with TRELLIS.2, Blender and MediaPipe. [How the portraits are made](tools/portraits/README.md) explains each step. Link to one person with their first name, such as `#alex`, or their drawing number, such as `#portrait-35`.

The portrait tour includes 35 people and three sports variants. The static references are the original illustrations from [Shalek Lab](https://shaleklab.com/), credited to their respective creators. Paths in `src/illustrations/sources.json` are relative to `https://shaleklab.com/wp-content/uploads/`. The page fetches each illustration when you open a comparison. Run `node build.cjs --standalone map.html` for a single file with everything embedded.

## Development

Use Node.js 22 or later. From the repository root run

```sh
npm ci
npm test
npm run build
```

Open `index.html` locally to preview the standalone viewer. GitHub Pages serves the root of `main`. Rebuild and commit `index.html` together with source changes.

- `src/scene.js` contains the models, lighting, shaders, animation and controls.
- `src/team.mjs` defines the characters, poses, movement and close-up camera. The sculpted surfaces use `src/figure-forms.mjs` and `src/portrait-hair.mjs`. Pose landmarks and default viewing angles live in `src/portrait-poses.mjs`. Each row of `src/placements.json` is a group of [wardrobe index, X, Z, ground height, yaw] entries.
- `src/portrait-body.mjs` loads and moves the portrait figures in `src/people/`. `tools/portraits/` makes them.
- `src/marine-motion.mjs` defines swimming routes and calculates body orientation from motion.
- `src/viewer.html.in` contains the viewer layout and styles.
- `src/landmarks.py` sculpts the tumour, stromal tissue, lava, dendritic cells and tree crowns in Blender 5.1 and writes `src/landmarks.json` with an editable `src/Landmarks.blend`. Run it with `blender --background --python src/landmarks.py`, or `pip install bpy` and `python src/landmarks.py`. `src/landmarks.mjs` places the results and paints the flowing lava.
- `src/pace.mjs` matches detail to the device. It lowers resolution, edge smoothing and moving shadows when frames run slow, and raises them again when there is time to spare. The whole map and close-ups keep separate levels. Phones, small laptops and machines without a graphics chip start lighter. A phone that keeps up moves to a finer picture. Add `#lite` to the address to start light, or `#best` to hold full quality. When a light mode is paused and still, it draws one full-size picture. Lighter modes paint the ground and coastline once in `savePaint()` and reuse the pictures.
- `src/clock.mjs` is the one clock for all motion. Everything is placed from elapsed seconds, so it moves at the same speed on every device and screen. Use `ease(rate, clock.step)` for anything that glides toward a target.
- `src/lighter.mjs` makes the simpler shapes used when the map is zoomed out. Still models are merged by paint and area in `settle()`, moving pieces are batched in `enlist()`, and people outside the view are skipped.
- `src/paint-tiles.mjs` paints the surface swatches from `src/gouache.png`. The page uses the saved `src/paint-*.webp` files. To repaint them, serve `src` with a local web server and open `paint-tiles.html`.
- `src/preview.webp` is the blurred picture shown while the map prepares.
- The ground shader in `src/scene.js` paints the tissue cells on sand and slate. The rounded shelves along each shore are generated beside it.
- `src/buildings.py` models the campus, the field labs, the pier terminal and the sample stations in the same way. It writes `src/buildings.json` and `src/Buildings.blend`. `src/buildings.mjs` adds the lit windows and clear domes.
- `src/shade.py` bakes soft shade for the trees, tumour cells, volcano and ground with Blender’s Cycles. It writes `src/shade.json` and `src/shade-ground.webp`. Run `python3 src/shade-export.py <folder>` first to write out the scenery, then `blender --background --python src/shade.py -- <folder> src/shade.json`. Repeat both after adding or moving scenery; the browser console warns when a shape no longer matches.
- `src/sculpts.json` contains the mesh data used by the viewer. Blender is only needed to regenerate it. Running `blender --background --python src/sculpts.py` with Blender 4.2 overwrites both the mesh data and `src/Island-forms.blend`.

## Credits

This is an independent study, unaffiliated with Shalek Lab. The original illustration in the comparison panel, the logo and the “From Cells to Systems” banner come from [Shalek Lab](https://shaleklab.com/) and belong to their respective creators. The viewer includes Three.js, Manrope and Caveat with license notices embedded in the HTML.

`sw.js` keeps the files a visitor has opened for their next visit. It always asks for a fresh page, and files carry their version in the address, so updates need no extra step. To test it locally, open the page with `#keep`.

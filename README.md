# Shalek Islands

[Meet the team in 3D](https://cptnope.github.io/Shalek-Experiment/#team) · [Explore the islands](https://cptnope.github.io/Shalek-Experiment/) · [Compare with the illustration](https://cptnope.github.io/Shalek-Experiment/#compare)

An interactive Three.js interpretation of the [Shalek Lab homepage](https://shaleklab.com/). Follow either dragon, switch between daylight and night, or zoom in on the orcas, seals, dolphins and schooling fish. Use a browser with WebGL 2 and hardware acceleration for best performance.

## Controls

- Drag to orbit, scroll or pinch to zoom, and Shift-drag to pan.
- Press **1–6** to visit a location or **Escape** to return to the overview.
- Choose **People in 3D** at a location, click a figure while zoomed in, or press **T**. Drag to rotate a portrait and use the left and right arrows to browse. Press **Escape** to return.
- Press **D** to cycle through both dragons and the map.
- Press **C** for a side-by-side comparison. Use the left and right arrows to change views.
- Press **Space** to pause or resume. The animation starts paused if reduced motion is enabled.

## People on the islands

The six locations have 16, 16, 10, 11, 12 and 11 placements respectively. The models interpret the team illustrations from the [original interactive map](https://shaleklab.com/) with hand-built Three.js geometry, including a runner, two snowboarding variants and companion animals. The placement coordinates are adapted to the 3D landscape. An original island guide occupies the two director positions at headquarters and the pier.

## Development

Use Node.js 22 or later. From the repository root run

```sh
npm ci
npm test
npm run build
```

Open `index.html` locally to preview the standalone viewer. GitHub Pages serves the root of `main`. Rebuild and commit `index.html` together with source changes.

- `src/scene.js` contains the models, lighting, shaders, animation and controls.
- `src/team.mjs` defines the characters, poses, movement and close-up camera. Each row of `src/placements.json` is a group of [wardrobe index, X, Z, ground height, yaw] entries.
- `src/marine-motion.mjs` defines swimming routes and calculates body orientation from motion.
- `src/viewer.html.in` contains the viewer layout and styles.
- `src/sculpts.json` contains the mesh data used by the viewer. Blender is only needed to regenerate it. Running `blender --background --python src/sculpts.py` with Blender 4.2 overwrites both the mesh data and `src/Island-forms.blend`.

## Credits

This is an independent study, unaffiliated with Shalek Lab. The original illustration in the comparison panel, the logo and the “From Cells to Systems” banner come from [Shalek Lab](https://shaleklab.com/) and belong to their respective creators. The viewer includes Three.js, Manrope and Caveat with license notices embedded in the HTML.

# Arenas from Blender

Four arenas (`fish` 漁市拍賣場, `garage` 通達車業, `night` 夜市尾巷, `roof` 停車塔頂樓), modelled by scripts, lit and baked in Cycles, packed into `assets/env/<arena>.bin`. The game loads them with `src/world/env.js`. Without a pack it draws the old scenery (`src/world/arena.js`, `props.js`), which stays as the fallback.

| File | What it does |
|---|---|
| `kit.py` | modelling helpers, materials, lamps, bake, packing. Read its docstrings first |
| `atlas.py` | paints signs, posters, labels, stains with Pillow into one sheet per arena |
| `<arena>.py`, `<arena>_art.py` | the scene and its own pictures |
| `props_vehicle.py`, `props_street.py` | props used by several arenas: each function returns objects built round the origin. **`PROPS.md` lists them all**, with decals and colours that work |
| `tiles.py`, `decals.py` | writes the texture sets into `blender_src/env/tiles/`; dirt, cracks and marks for `decal()` |
| `look.py` | picture of single props |
| `repaint.py` | after a change to a picture only (sign, poster, backdrop, ground paint): build with `--nobake`, then `python tools/blender/env/repaint.py <that pack> assets/env/<arena>.bin` puts the new pictures into the baked pack |
| `gear.py` | what fighters pick up and hit with (stool, bamboo broom, wok) → `assets/env/gear.bin`, lit live like the fighters. Where they sit in the fist: `Rig.grip` in `src/engine/rig.js`; where they point: `W` in the pose language (`src/engine/poses.js`), `GRIP` in `src/game/view.js`. One move with a weapon, stopped in one frame: `fight-lab.html?shot&arena=garage&a=tuna&b=wrench&wep=wok&act=swing&d=1.2&t=12` |

## Commands (Git Bash, in the project folder)

```bash
export PYTHONUTF8=1 MSYS_NO_PATHCONV=1; B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
"$B" -b --factory-startup -P tools/blender/env/night.py -- --out blender_src/env/night_a --draft      # ~10 s, coarse light, for looking at
"$B" -b --factory-startup -P tools/blender/env/night.py -- --out assets/env                            # final light, a few minutes
"$B" -b --factory-startup -P tools/blender/env/look.py -- --module props_street --names stool,crate --out x.png
W=1920 H=1080 node tools/shot.mjs out.jpg "http://localhost:5188/env-lab.html?shot&arena=night&envs=/blender_src/env/night_a"
```

`--nobake` skips the light (even light, 3 s). `env-lab.html` shows an arena from several cameras at once; its parameters are in the first lines of `tools/env-lab.js` (`v=` cameras, `crowd=0`, `smash=all`, `open=0.42`, `perf=1`, `oldenv` for the old scenery). A real fight: `fight-lab.html?shot&arena=night&envs=…&a=tuna&b=scale&until=block&skip=2&plus=4`.

## Space

Metres. Blender: x right, y away from the camera, z up. Game: (x, y, z) = Blender (x, z, −y). The ring is x ±hx, y ±hz (`segs.js`): fish 4.6/3.5, garage 4.4/3.4, night 4.8/3.4, roof 4.8/3.6. Nothing may stand inside the ring. Its edges belong to the rules and keep their place, width, kind and prop; `S['segs'][i]` holds them, `edge(i, objs)` puts a group there: built round the origin with its front at y = 0 facing −y, depth going to +y (0–0.9 m for props, more for walls behind).

- `wall`: fighters are thrown against it: a solid front between 0 and 1.9 m close to y = 0.05–0.1.
- `break`: everything loose is `tag(o, role='piece')`, one object per piece that flies off (join what belongs together; 12–45 pieces). 2 rows of people stand behind it at depth 1.25 (height 0) and 1.97 (height 0.3).
- `shutter`: opening about 3.2 m wide; the curtain is `role='panel'`, modelled shut, lower edge at z = 0. It moves up; what rises above `lintel` (argument of `begin`) is not drawn, so a housing has to cover that height. In the game it hangs at 2.02 (open) or 0.42 (shut on somebody). Build the inside of the shop behind it.
- `crowd`: people in rows at depth 0.42, 1.14, 1.86 with their feet at height 0, 0.3, 0.6 (rows 2 and 3 only on N, E and W; the S side has two rows at 0). Model what rows 2 and 3 stand on, 0.55–0.7 m deep each, over the width of the edge.

The camera stands on the −y side, 4–7 m from the fight at 1.6–2.3 m height, and turns up to 56° to both sides. So N, E and W are always in the picture, S almost never. Mostly visible: 0–3.5 m height. Further up and away counts for the mood (sky, signs, windows), but needs little detail. No light source right behind the fighters at head height.

## Materials

Good to know: `join(objs)` makes one object out of many and keeps normals, colours and pictures. `tint()`, `shade()`, `boxuv()`, `smooth_edges()` give an object a mesh of its own first, so copies stay as they are. `shade()` multiplies the colour that is there. An object may mix lit, shining and glass faces. All pictures without glow share one material. Fully metallic surfaces show no baked light: use `chrome` only for small parts.

Use the shared surfaces (`PALETTE` in `kit.py`) by name, with a colour if wanted: `box(1, .4, .3, m='plastic:#c23a2c')`. Colours are stored per vertex, so they cost nothing; every new `mat()` costs a draw call. `shade(o, fn)` adds dirt towards the ground or fading. `glow:#ffe2b0:6` is a shining surface.

| Surface | One repeat | What it is |
|---|---|---|
| asphalt | 2.5 m | worn street asphalt |
| concrete | 3 m | trowelled floor slab |
| castwall | 3.6 m | cast concrete with panel joints and tie holes |
| plaster | 3 m | old painted plaster: hairline cracks, stains, a few flakes |
| mosaic | 0.96 m | small glazed facade tiles of old apartment houses |
| whitetile | 1.2 m | 10 cm glazed wall tiles with dirty joints |
| brick | 1.6 m | red brick wall |
| wood / plywood | 1.6 / 1.2 m | planks along u / sheet |
| cardboard, foam, plastic, rubber | 0.8, 0.5, 0.5, 0.5 m | carton, styrofoam, moulded plastic with scratches, tyre rubber |
| tarp | 1 m | woven plastic sheet, seen from both sides |
| zinc, painted, rust, steel | 1.5, 1.5, 1, 0.8 m | galvanised sheet, painted sheet with chips, rusted iron, brushed stainless |

gloss, matte, satin, chrome, brass, dark, glass, smoked have no texture. Everything meant to be coloured (plaster, castwall, mosaic, plastic, painted, tarp, foam) is nearly white in the texture. The third channel of `orm` says where bare metal is.

Uvs are in metres and come with every helper; `boxuv()` makes new ones after own modelling.

## Light

Units are those of the game: `light(kind, at, colour, I)` gives I at 1 m, falling with the square of the distance. The key light (look `key`) gives about 3 in the middle of the ring and is live; its bounce and all other lamps are baked. Walls in the picture look right at 1–2.5, with brighter spots under lamps and real darkness between them. A tube light is about 15–30, a bulb 5–10, a street lamp 60–120. Glowing surfaces light their surroundings too: sign boards 1.2–2, tubes 4–8, bulbs 8–15. Every lamp needs a visible fixture. The finished light is cleaned of grain by itself, so even a draft shows what the light will look like; it is only softer in the shadows. `amb` is weak light from everywhere (night sky): strength 0.1–0.5.

The fighters and the crowd are lit by `key`, `fills` (two coloured point lights) and `hemi` of the look, not by the baked lamps: keep `fills` in the colours of the lamps on that side. Start from the values in `LOOK` (`src/world/arena.js`).

`wet` of the look: 0.3 a few damp spots, 0.5 large damp areas with some puddles, 0.7 wet everywhere (rain). Damp ground is darker and mirrors the lamps as blurred streaks, puddles mirror sharply: bright signs and lamps in the background show up on the ground.

## Budget per arena

Static scenery up to 220,000 triangles, up to 90 draw calls (printed at the end), one sheet of pictures (4096 px at most), file up to 3 MB without texture sets. Small things: 50–600 triangles. Large quiet surfaces need no subdivision. Copies made with `dup()` cost almost nothing in the file. `lm` < 1 for things far away or high up saves room on the light sheet, `lm` 1.5–2 for what stands directly at the ring.

## Style

Late at night in Taiwan, after closing time: practical, crowded, repaired many times, lived in. Believable materials and wear, warm and cold lamps against darkness, a few strong sign colours. Shapes have rounded or bevelled edges; nothing floats, nothing is cut off, things stand on something and are fixed to something. Vary copies (turn, colour, dirt). All shop names, brands, number plates and phone numbers are invented; no real logos, no real people. Texts in Traditional Chinese (Taiwan).

## Rules for everybody who works here

- Headless Blender only. Never use the Blender MCP tools (another project is open there) or the chrome-devtools MCP.
- Write only your own files. Need something in `kit.py`, `atlas.py`, `env.js`: work around it and say so in your report.
- No commits. Never delete with a command whose target contains a variable or a wildcard; leave old test folders where they are.
- Test packs go to `blender_src/env/<your name>_*`, pictures to the scratch folder given to you.
- The dev server on port 5188 is running; do not start another.

## Traps found while building the four arenas

- Glass panes have to be objects of their own; an object that mixes lit faces and glass stops the bake ("not enabled for rendering").
- `decals.paint_line` needs minutes for long thin lines. Use short pieces, or `stripe()` in `garage.py`, `worn()` in `roof.py`.
- Every glow colour and strength and every `printed(glow)` is a material of its own and costs a draw call per group. `tidy()` in `fish.py` and `thrift()` in `garage.py` merge them and move the colour into the vertices.
- Pictures on a moving panel (shutter) need `cast=0`, otherwise they throw solid shadows.
- `dup()` adds its move to the place where the object is now: copy first, move the original afterwards.
- The ground ends at ±13 m; whatever lies farther out needs a floor of its own.
- Light spots on walls and cars in a `--draft` are noise and are gone in the final bake. Thin cloth with many small faces keeps a coloured grain: tag it `mode='vert', soft=1`, which evens the light out (`garment` does so). `soft=2` evens out only the colour of the light, for large smooth paint (cars). Light per vertex is stored in 8 bits, each thing on its own scale (last number of its entry in `items`); one scale for the whole arena rounded dim colours to pink and green.
- A ground picture that is laid twice shows a seam and doubled lights. Paint one big picture and cut both pieces out of it (`road()` in `garage_art.py`); draw reflections on wet ground as lines from the lamp towards the camera.
- `night_art.py` keeps painted pictures on disk between builds, which makes repeated builds much faster.
- Number plates, phone numbers and shop names have to be invented (plates begin with a Chinese character); fonts only from `assets/fonts`.

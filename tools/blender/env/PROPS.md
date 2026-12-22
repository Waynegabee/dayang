# Ready-made props

`import props_street as P, props_vehicle as V`. Every function works without arguments and returns objects built round the origin, front to −y, standing on z = 0. Numbers are triangles. Read the docstring of what you use; look at a prop with `look.py`.

## props_street.py

Wall things have their back at y = 0. `awning`, `eaves_sheet`: lowest edge at z = 0. `window_cage`, `window_grille`: body from z = 0, struts reach down to −0.29 / −0.05. `garment` hangs down from z = 0. `shutter`: rail front at y = 0, opens towards +y, returns `{'panel', 'frame'}` (the panel already is the curtain; give it to `edge(i, …)`). `tank_unit`: front at y = 0, depth to +y. `bulbs` returns `(objects, positions)` for `light()`. Backs of shutter curtains, window and door panes are open: put them against a wall. `split()` and `weld()` in this file are older versions of what `join()` in `kit.py` does now.

| | |
|---|---|
| seats, tables | `stool(color)` 680, `stool_stack(n=5, color, seed)` 3400 (one shared mesh), `folding_table(shape='rect'/'round', w, d, h, color)` 1180/1488, `plastic_chair(color)` 840 |
| containers | `crate(color, kind='fish'/'veg'/'beer', full)` 600/540/1208, `foam_box(text, open, fill='ice'/'scallion', seed, w, d, h, color)` 162–852, `carton(w, d, h, text, seed, open)` 68, `carton_stack(n, seed)` 340, `basket(color, r, h)` 676, `bucket(color, r, h, water)` 508, `barrel(color, lid)` 956, `gas_cylinder(color, text, hose)` 1214, `trash_bag(color, seed, scale)` 696, `trash_can(color, seed)` 868, `pallet(w, d, seed)` 872, `hand_truck(color)` 1336, `water_jug(color)` 494, `bottle(kind, short)` 260, `bottles(n=6, seed, kinds)` 1160, `can(color, kind)` 144, `cans(n=6, seed, kind)` 864 |
| facades | `shutter(w, h, color, text, seed, house)` 3218, `window_grille(w, h, lit, color, variant=0..3, seed, tone)` 530–1434, `window_cage(w, h, d, color, seed, stuff)` 2874, `door_metal(color, seed, couplet, w, h)` 926, `door_wood(color, seed, w, h)` 554, `ac_unit(color, seed, bracket, w, h, d)` 1328, `awning(w, d, colors, rise, stripe, seed, legs)` 904, `eaves_sheet(w, d, color, kind, rise, seed)` 548, `downpipe(h, r, color, shoe, seed)` 608, `pipe_run(points, r, m, clamps, wall)` 1002, `meter_box(n=3, seed)` 1582, `junction_box(w, h, d, color, seed, warn)` 298, `cable_bundle(a, b, n, seed, r, spread, sag)` 674, `utility_pole(h, transformer, seed, number)` 2882, `bulbs(a, b, n, sag, color, k, seed)` 939, `lantern(color, r, lit)` 840, `sign_bracket(w, h, m)` 412, `balcony(w, d, seed, rail, tile, stuff)` 3044 |
| market, food | `scale_floor(dial, color, seed)` 614/398, `ice_heap(w, d, h, seed)` 648, `fish(kind=0 tuna/1 red/2 mackerel/3 squid, lie, glow, n)` 210–296, `fish_tray(kind, seed, w, d, tray)` 478–1406, `tank_unit(w, d, seed, tile)` 2152, `tongs(l)`, `ladle(l)`, `cleaver()`, `chopping_block(r, h, knife)` 408, `sauce_set(seed)` 1004, `skewers(n, seed)` 776, `menu_board(items, title, w, h, stand, bg, glow)` 190–250 |
| plants, odds and ends | `potted_plant(kind=0..3, seed, small)` 344–774, `planter_foam(seed, crop)` 430–956, `broom(lean, color)`, `mop(lean)`, `hose_coil(color, r, turns, wall, seed)` 756, `umbrella(open, colors, R, h, base, seed)` 844, `newspaper_pile(n, seed)` 176, `water_tower(seed, r, name)` 3530, `antenna(h, seed)` 290, `satellite_dish(r, seed)` 650, `garment(kind, color, seed)` 500–900 (light per vertex), `clothesline(w, h, seed, poles, n)` 4,500, `wall_fan(color, r, rpm, tilt, seed)` 1580 (blades turn) |

Weak spots: ice heap, trash bag, fish skin and tank picture are coarse seen from less than 2 m; small print on cartons is not readable from the fight camera.

## props_vehicle.py

Scooter: nose to −y. Car, truck: along x, nose to −x, side to the viewer. Wall things (`pegboard`, `hose_reel`, `extinguisher`, `exhaust_fan`, `cage_lamp`, `floodlight`) have their back at y = 0 and stand out to −y; `cage_lamp` and `floodlight` have their centre at z = 0. `exhaust_pipes` hang from a rail at z = 0. `lift_table`: long side along y, clamp at the −y end.

| | |
|---|---|
| vehicles | `scooter(color, variant=0..2, box, seed, plate, cover, m='gloss'/'painted')` 7,700–9,400, `car(color, plate, variant=0..1, seed, m, lit=0/3)` 12,700, `truck(color, plate, seed, m, load)` 8,900–9,700 |
| tyres, drums | `tyre(r, w, seed)` 1,140, `tyre_stack(n=4, seed, r, w)`, `wheel(kind='scooter'/'cover'/'steel', color)` 1,100–1,550, `oil_drum(color, label, seed)` 1,152, `jerrycan(color, seed)` 716 |
| small | `oil_can(label, color, big, seed, m)` 182, `bottle(color, kind='spray'/'jar'/'tin', label, seed)` 234, `carton(w, d, h, label, color, seed)` 58, `delivery_box()` 464, `battery(color, label)` 562, `funnel(color, r)` 324, `rag(color, size_, seed, hang, deep)` 242 (hang: thrown over a rail that is `deep` thick, top front edge at the origin) |
| workshop | `toolcart(color, seed, drawers=5)` 3,974 (15 objects: body, drawers, tools apart), `toolbox(color, seed)` 416, `vise(color)` 824, `workbench(w=1.8, seed, d, h, clutter)` 5,438, `pegboard(w=2, h=1.1, seed, color)` 11,931, `shelf_unit(w=1.2, h=2, kind='oil'/'parts', seed, d, levels, tyres)` 16,404/11,780, `floor_jack(color)` 938, `compressor(color)` 2,672, `lift_table(height, color, length, w)` 1,420, `engine_block(color, stand)` 2,618, `exhaust_pipes(n=4, seed)` 2,356, `hose_reel(color, seed)` 1,572, `extinguisher(bracket, seed)` 780 |
| street | `cone(color, h, seed)` 516, `wheel_stop(w, seed)` 268, `barrier(kind='board'/'tube', w, seed)` 316/428 |
| lamps, return `(objects, [points])` | `batten(w=1.2, color, strength, tubes, dead)` 692, `pendant(drop, r, color, glow, strength)` 774, `cage_lamp(glow, strength, color)` 514, `floodlight(color, strength, tilt, w)` 530, `street_lamp(h=6, arm, glow, strength, number)` 860, `exit_lamp(text, glow, w, both)` 46, `work_lamp(drop, color, glow, strength, seed)` 714, `ceiling_fan(drop, r, blades, rpm, color, lamp)` 866, `exhaust_fan(d=.6, rpm, color, blades, back, inset)` 2,316 |

The lamp functions only make the fixture and its shining face. Move the group, then put `light()` at the returned points moved the same way. Close to a wall: `cage_lamp` about 1.2, `floodlight` about 5. `shelf_unit` and `pegboard` are the heaviest: one or two of each per scene (or fewer `levels`).

## Pictures for `decal()` (decals.py)

`decal('rust_streak', .3, 1.2, at, seed=4, a=<strength>)`. Walls: `rust_streak(head=False without a bolt)`, `water_stain(open=True under a ceiling)`, `moss` (straight foot: put it on the ground line), `soot`, `peel`, `wall_crack(wide)`, `tape_marks(n)`, `missing_tiles(tile=<edge of one tile in m>, wm=<width of the decal in m>)` (must sit on the joints). Ground, with `lie=True`: `floor_crack`, `oil_spot`, `tyre_marks(n, tread)`, `gum_spots(n)`, `paint_line(color, wear)`, `drain(bars)`, `manhole`, `patch` (asphalt; colours for concrete are in its docstring), `footprints_wet`, `puddle_edge`. `peel`, `missing_tiles`, `drain`, `manhole` have a painted shadow under their upper edges: do not turn them upside down.

Pictures in `atlas.py`: `sign` (through `sign()`), `poster(title, lines, …)`, `label(text, …)`, `plate(text)`, `stain(kind)`, `lettering(text, …)`. Your own go into `<arena>_art.py` (`from atlas import *`).

## Colours that work

The game's grading adds saturation, so choose muted tints. Good: plaster `#8fa89a`, `#c9b48a`, `#b9c0b4`; mosaic `#e8dcc4`, `#9db4ae`; castwall `#b9b6ae`, `#8d8c88`; painted `#3f7f74`; tarp `#3f6fb0`. Strong plastic colours such as `#c23a2c` come out very bright: darken them for large things. Leave asphalt, concrete, brick, wood, plywood, cardboard, rubber, rust untinted or nearly so; under warm lamps a slightly cool floor (`#c9ced6`) keeps asphalt and concrete from turning brown. Rust chips in `painted` are multiplied by the tint too. `castwall` has panels of 1.8 × 0.9 m with joints at z = 0, 0.9, 1.8 …: start walls at a multiple.

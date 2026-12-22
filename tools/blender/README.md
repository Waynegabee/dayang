# Blender fighters

The eight fighters are built headless in Blender 5.2 and packed into `assets/chars/<id>.bin`. The game loads those through `src/engine/baked.js`. The custom fighter's wardrobe is packed into `assets/chars/me.bin` and dressed by `src/engine/wardrobe.js`. The crowd still uses the SDF sculpts in `src/engine/body.js` (`?sdf` in the URL forces them for everyone).

Base anatomy: "Human Base Meshes" 1.4.1 by Blender Studio (realistic male and female bodies by Dan Ulrich), licensed CC0. Everything on top is made here: physiques, faces, clothes, hair, shoes, props, textures.

`blender_src/` is local working data and is not in git. To rebuild it: unzip the bundle from https://download.blender.org/demo/asset-bundles/human-base-meshes/, run `extract_base.py`, and save the two realistic bodies as `base_m` / `base_f` in `blender_src/base.blend`.

## Pipeline

| File | Does |
|---|---|
| `util.py` | mesh from arrays, materials, studio lights, `shoot()` preview render |
| `skeleton.py` | game skeleton in Blender axes, extra finger bones |
| `body.py` | `build(CAST[id])` → shaped low body in bind pose `v` (10,582 verts), weights `W`, joints `J`, eyes; `sculpted(t, low, level)` puts the scan detail back on top |
| `cast.py` | per-fighter numbers |
| `face.py` / `parts_skin.py` | faces, eyes, teeth, morphs → part `skin`; textures are painted by `skin_tex.py` (system Python) from the per-fighter numbers in `skin_look.py` |
| `cloth.py` / `parts_cloth.py` | garments by cloth simulation → part `cloth` |
| `parts_hair.py` | hair, beards, head towel → part `hair` |
| `hair_tex.py` | draws the shared `strands` and `towel` texture sets with numpy (plain Python, no Blender); run before `parts_hair.py` when the atlas changes |
| `parts_gear.py` | shoes, gloves, wraps, accessories → part `gear`; `--only shoes,hands,acc`, `--quick` (no AO bake). Run it after `parts_cloth.py` and `parts_hair.py`: chain and keys lie on the cloth, the hairpin reads the bun. Designs in `gear_shoes/designs/hands/acc.py`, materials in `gear_mats.py`, toolkit in `gearkit.py` |
| `parts_gear_me.py` | the seven gear items of 新來的 → `parts/me/{shoes,hands,acc}_*.blend`, one shared atlas `gear_me` with the tint mask in its alpha channel; always builds all seven (about 40 s, `--quick` without AO). Run it again when the head of `me_m` changes |
| `parts_hair_me.py` | hair, cap, towel and brows of the custom fighter (`python tools/blender/hair_tex.py cap` paints the cap first) |
| `parts_cloth_me.py` | clothes of the custom fighter → `parts/me/{top,bottom}_*.blend` with their textures. The cloth simulation gives other folds every time it runs, so change a finished garment in its texture or in `me_pack.py` where that is possible |
| `pack.py` / `export.py` | collects the parts, hides covered skin, converts textures, writes the `.bin` |
| `me_pack.py` | the same for the custom fighter: ten bodies and all items → `me.bin` (about 15 s) |

Axes: Blender (x, y, z) = game (x, −z, y). The fighter faces −Y. Left side is +X. Bind pose: arms 45° down, legs straight, feet forward, soles at z = 0. Metres; per-fighter height scaling happens in the game.

## Part contract

A part is `blender_src/parts/<id>/<part>.blend`. `pack.py` takes every mesh object that has a custom property `kind`.

- `kind`: `skin`, `eye`, `cloth`, `gear`, `hair`. Double-sided: cloth and hair only.
- mesh in bind pose, transforms applied, no modifiers; vertex groups named after bones in `skeleton.BONES`, at most 4 per vertex (`export.give_weights(o, W)` writes them from an n×len(BONES) array). Never weight to `fin1*`/`fin2*`; use `idx/mid/rng/lit/thb` 1–3.
- active UV layer; `tex` = texture set name, files `<tex>_color.png`, `<tex>_normal.png` (OpenGL, +Y up), `<tex>_orm.png` (R ambient occlusion, G roughness, B metalness) next to the .blend, or in `blender_src/parts/shared/`. `texsize` caps the packed size (ORM is packed at half).
- without `tex`: `color` (linear RGB list), `rough`, `metal`. Vertex colours: colour attribute `Col` (linear), multiplied with the texture.
- `alpha` = 1 for cut-out textures (alpha in the colour PNG). `nocover` = 1 if skin below must stay.
- covers (cloth, gear) may set `near` (how far from the skin they still hide it, default 0.075 m) and `poke` (how deep skin may stick out of them and still be hidden, default 0.004 m; when set higher, enclosed islands of up to 12 exposed vertices are hidden too).
- next to every opening (neckline, armhole, waistband, hem) four rows of covered skin stay (eight under an open shirt), sunk by 4 to 12 mm. `comes_out()` in `export.py` poses skin and cloth in 16 fighting poses (`poses.json`); where the skin would show through the cloth it is sunk up to 14 mm, and left out where that is not enough. Above the waist the three rows next to an opening are never left out, because a gap there shows when an arm is up; below it they are, or the skin comes through the trousers in a crouch (`NEAR`, `WAIST` in `export.py`, and the same in `trim()` in `src/engine/wardrobe.js`).
- skin counts as covered only by cloth that moves with it: the side of a tank top does not hide the inside of the arm next to it (`covered()`).
- the game spreads the twist of upper arms and thighs over 12 extra bones (`src/engine/twist.js`; the same in Python: `spread_twist()` and `twist_bones()` in `skeleton.py`). Weights in the parts stay on the ordinary bones; the extra ones are added when a file is loaded. Anything that tests cloth in a pose has to use them.
- `lift` (metres, set in the `LIFT` table of `pack.py`): the part is drawn as if it were this much nearer to the camera wherever it faces it, so that trousers do not show through an apron or a shirt hem. Only for the outermost garment, and not when gear hangs on it.
- shape keys on skin become morphs: `jaw` (mouth open), `blink`, `strain` (gritted, angry).

Budget per fighter, after packing: about 1.3 MB. Vertices: skin 14k, cloth 14k, hair 14k, gear 9k. Textures: head 1024, body 1024, cloth 2048, gear 1024, hair strands 512 shared.

## Preview

Never render or open an undressed body. Look at heads, hands and shoes close up, at a garment with the skin object hidden, or at a dressed fighter.

```
blender -b --factory-startup -P tools/blender/pack.py -- --ids ice --parts skin,hair --out blender_src/pack/X
W=1600 H=900 node tools/shot.mjs out.jpg "http://localhost:5188/lab.html?m=cast&c=ice&bins=/blender_src/pack/X"
```

`m=cast` takes `z=face`, `z=bust` or a distance factor, `yaw=<deg>`, `spin=1`; `m=anim&a=cross,roundhouse,power&c=ice&n=6&z=3.8&yaw=50`; `m=hands&c=ice`. In a fight: `fight-lab.html?shot&arena=night&a=tuna&b=ice&until=hit&skip=2&bins=…`. The custom fighter is written `me;sex:f;build:2;hair:5;top:3` on both pages (indices into `CUSTOM`, what is left out comes from `defaultCustom()`).

## Custom fighter (新來的)

The player's own fighter in story mode. The choices are `CUSTOM` in `src/game/roster.js`: 2 sexes x 5 builds, 5 skin tones, 10 hair types, 6 hair colours, 7 tops, 5 bottoms, 6 cloth colours, hands, accessories. Bodies: `CAST['me_m']`, `CAST['me_f']` (both build 1, "fit") and `ME` in `cast.py` for all ten.

Every item is made once, on `me_m`. The game moves its vertices to the chosen body with the displacement of the nearest body vertices (all bodies share one topology), so most items need no second version. On `me_f`: `brows_f`, `top_bra`, and `top_tank_f`, which `me_pack.py` makes from the man's tank. When an item `<name>_f` exists, a woman wears that one.

**Builds.** After a change in `ME` only `me_pack.py` has to run again. Leave index 1 of both sexes alone: every item was made on it. Clothes hide a lot, so the numbers have to be further apart than they would for a bare body; muscle below 1 also takes width off arms and thighs.

| Slot | Items, one `blender_src/parts/me/<slot>_<item>.blend` each, textures next to it |
|---|---|
| skin | `parts/me_m/skin.blend`, `parts/me_f/skin.blend`: the normal part contract |
| `hair_` | buzz fade spike slick mohawk bob pony bun cap towel |
| `brows_` | m f |
| `top_` | tank tee hoodie aloha jacket tarp bra |
| `bottom_` | jeans cargo camo shorts boxing |
| `hands_` | wraps gloves |
| `acc_` | chain glasses goggles headband neckTowel |
| `shoes_` | sneaker |

Mesh rules are those of the part contract. In addition:

- **Tint.** The game picks the colours. Object property `tint` = `skin`, `hair`, `top` or `bottom` (leave it out for fixed colours) and `tint0` = the linear RGB that the painted neutral stands for; the game multiplies by chosen colour / `tint0`. Cloth: paint the tinted fabric neutral grey around linear 0.6 (`tint0` = [.6,.6,.6]) so folds and wear can go both ways. Skin: paint for `#d09a70`, `tint0` = that colour in linear.
- **Tint mask.** The alpha channel of `<tex>_color.png` says how much of the tint applies: 255 tinted, 0 keeps its own colour (buttons, zips, lettering, trims, soles, teeth). Such objects do not set `alpha`. Hair keeps `alpha` = 1 as a cut-out; there the whole mesh is tinted and `Col` holds neutral root-to-tip variation.
- **Scalp.** The `me` heads are painted with a clean scalp. A hair item may bring `hair_<item>_scalp.npy`: 10,582 numbers from 0 to 1 in the order of `build()['v']`, how strongly the scalp is shaded towards the hair colour (stubble, fades, hairlines).
- **Short sleeves.** `me_pack.py` hands the hem of the tee and the aloha shirt to the arm alone (`sleeves()`), because the far side of a wide sleeve is nearer to the trunk and was left behind by an arm drawn back. The shape in the guard stays as it was made.
- **Tank.** `tank()` in `me_pack.py` evens out the edges at neck and armholes. For the woman's version it closes the armholes up to the edge of the sports top and keeps the cloth outside the body, so nothing is worn under it.
- **Open shirt on a woman.** `wardrobe.js` adds the sports top (`top_bra`), pushes it out of the skin on builds other than 1 (`layOver()`), and leaves only what shows between the front edges in place (`behindFront()`): further back it would come through the shirt when an arm goes forward.
- **Turned-in edges.** The two outermost rings of a garment's open edge are the inside of the fold; the third ring is the edge one sees. Move that one and let the other two follow. `single()` takes out the inner layer where the fold lies on the skin.
- **Stripes.** A sleeve is cut into several pieces, each with its own pattern coordinates. The striped jacket therefore counts its sleeve stripes round the arm (`round_arm()`).
- **Layers.** Any top goes with any bottom, build, hair and accessory. From z = .86 to 1.08 tops stay at least 14 mm off the skin and waistbands stay within 9 mm. Tops hang outside the waistband.
- Budget: hair 8k vertices, tops 5.5k, bottoms 4.5k, others 2.5k; textures 1024 for tops and bottoms, 512 for the rest.

## Crowd

Sixteen dressed spectators (`crowd/people.json`), made from the game's own parts: the body, heads, hair and clothes of the custom fighter, turned into one closed surface of 3,500 triangles each. All share one file, `assets/chars/crowd.bin` (1.5 MB), and one material. The game draws everybody of one kind in a single call and moves them with the fighters' own skeleton and pose language (`CLIPS` in `src/world/crowd.js`).

| Step | Command | Result in `blender_src/crowd/` |
|---|---|---|
| 1 | `node tools/blender/crowd/export.mjs [ids]` (dev server on 5188) | `<id>.json`, `<id>.bin`: the person as the game dresses him |
| 2 | `python tools/blender/crowd/hull.py <ids>` | `<id>_hull.npz`: the outside as one closed surface, however many layers there are underneath |
| 3 | `blender -b --factory-startup -P tools/blender/crowd/low.py -- <ids>` (about 3 minutes for all) | `<id>_low.npz`: thinned out (faces and hands keep most), unfolded |
| 4 | `python tools/blender/crowd/paint.py [ids]` (about 1 minute), `--pack` only packs | colours, wrinkles and bone weights; then `assets/chars/crowd.bin` |

- The alpha channel of the picture says where the shirt takes on the colour of the instance (`TINTS`), so sixteen people pass for a hundred.
- An open shirt over a sports top is painted as a shirt over an undershirt in the person's `under` colour.
- `env-lab.html?shot&people=clap|1.4` shows the whole cast in two rows in one move, so many seconds in.
- Every person is dressed. Keep it that way: no `top: 0`, always a bottom.

## Look

A modern fighting-game roster: believable anatomy, slightly heightened. People from a Taiwanese night market who happen to fight well. Attractive, distinct, readable from four metres away. No plastic: skin has pores and colour variation, cloth has weight, seams and wear.

| id | Who | Face | Hair | Wears |
|---|---|---|---|---|
| tuna 阿鮪 | fishmonger, 45, huge | broad, fleshy, sun-tanned; wide flat nose, thick brows, heavy stubble, small crinkled eyes, thick neck | white towel wrapped round the head, short black hair at the nape | off-white ribbed tank, teal rubber bib waders with straps, yellow rubber boots, orange-red rubber gloves; dark teal and red fish-scale tattoos on both arms |
| scale 秤姐 | vegetable stall owner, 41 | handsome, mature; high cheekbones, sharp arched brows, firm mouth, brick-red lips | black, pulled back into a low bun, yellow hairpin, a few loose strands | crimson tee, dark green canvas apron (秤仔 / 現秤現算 lettering, pockets, waist ties), dark jeans, off-white sneakers with red soles, cream hand wraps, gold hoops, pencil behind the ear |
| wrench 扳手 | scooter mechanic, 28 | lean, angular jaw, stubble, scar through the left brow to the cheek, cocky | black, spiky, textured | charcoal tank, orange work coveralls tied at the waist with a cream side stripe, black work boots, fingerless black gloves, goggles on the forehead; gear tattoos on both arms, grease smudges |
| ice 冰塊 | ice-plant porter and boxer, 24 | handsome, sharp cheekbones, straight brows, pale grey-blue eyes, no expression | bleached blond textured crop, faded sides | bare torso, blue satin boxing shorts with white waistband and trim, white hand wraps, white and blue boxing boots, pale towel round the neck |
| basil 九層塔 | fried-chicken stall heir, 21 | lively and pretty; soft oval face, large eyes, small nose, full lips | black with green-dyed twin buns, wispy fringe, side locks | mustard hoodie (塔塔 front, 趁熱 back, dark red lettering), black shorts with mustard trim, red high-tops with white soles, red wraps |
| lucky 招財 | claw-machine shop owner, 38 | sly; fuller cheeks, prominent nose, thin moustache | black, slicked back with volume | open green aloha shirt with red and yellow flowers, gold chain, round dark glasses, gold watch, cream trousers, brown belt, brown leather shoes |
| drum 鼓王 | drum-troupe leader, 35, massive | dark tan, heavy brow, broad nose, full beard | mohawk, shaved sides | bare torso, fish-scale tattoos on both arms, red headband, black trousers with red side stripe and red sash, black and red high-tops, red wraps |
| landlord 房東 | the boss, 56 | elegant and menacing; long face, deep nasolabial folds, crow's feet, grey brows | silver, slicked back; silver goatee with moustache | cream pinstripe suit jacket worn open, wine-red shirt, cream trousers, black leather gloves, oxblood shoes, key ring at the hip, gold watch, gold chain |

Exact colours: `src/game/roster.js`.

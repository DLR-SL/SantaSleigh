# Santa's Sleigh: CPACS Dataset

**Merry Christmas, CPACS community!**

Santa Claus in his sleigh, with a sack full of presents, pulled by Rudolph and
eight reindeer. Everything is described in [CPACS](https://cpacs.de/) and
turned into geometry by [TiGL](https://github.com/DLR-SC/tigl).

[![Build and deploy](https://github.com/DLR-SL/SantaSleigh-CPACS/actions/workflows/pages.yml/badge.svg)](https://github.com/DLR-SL/SantaSleigh-CPACS/actions/workflows/pages.yml)

**→ [See it in your browser](https://dlr-sl.github.io/SantaSleigh-CPACS/)**

![Rudolph leading the team](images/team.png)

## What is in the file

`cpacs/santa_sleigh.xml` is a CPACS 3.5.1 dataset with 225 fuselages and 57 wings:

- **The sleigh**: a body with a gilded rail, runners with curled fronts, struts and a seat cushion.
- **Santa Claus**: coat, belt and buckle, beard, hat with pompom, mittens, boots, and the reins to Rudolph.
- **The cargo**: a sack and four presents with ribbons and bows.
- **The team**: Rudolph in front, then Dasher and Dancer, Prancer and Vixen, Comet and Cupid,
  Donner and Blitzen, in a flying gallop and climbing gently. Every reindeer has a head, ears,
  eyes, antlers with tines, four legs with hooves, a tail, a collar with a bell, a belly band and
  a trace to the gangline.
- **Global data**: `designRange` is 40,075 km (once around the world in one night) and the
  payload has exactly one seat.

![Santa](images/santa.png)

## How it is modeled

CPACS was made for aircraft. The sleigh uses only parametric fuselage and wing geometry. It
contains no meshes and no external CAD files.

- **Coordinates**: CPACS convention, with x pointing aft (the team flies towards -x), y to the
  right and z up. The runners stand on z = 0.
- **Sleigh body**: a fuselage lofted through rounded rectangles (`standardProfile/rectangle`).
  Its stations are placed with positionings (`sweepAngle` 90).
- **Tubes** (runners, legs, necks, hat, sack, harness): fuselages whose sections follow a 3D path.
  Each section is translated onto the path and rotated perpendicular to it, using superellipse
  profiles.
- **Round parts** (heads, noses, eyes, bells, hooves): ellipsoids, i.e. fuselages whose end
  sections are scaled to zero. Each present is a prism made of two equal rectangle profiles.
- **Antlers and runner struts**: wings, turned upright as a whole. Every antler tine is a wing of
  its own, because TiGL does not load branched wings.
- **Hierarchy**: the sleigh body is the `parentUID` of every sleigh part. Every reindeer torso is
  the parent of that reindeer's parts. Santa, the runners and the reins use `symmetry="x-z-plane"`.
- **Colors**: CPACS has no appearance data, so the viewer takes the colors from `web/src/parts.json`.

![Rudolph](images/rudolph.png)

## Repository layout

| Path | Contents |
| --- | --- |
| `cpacs/` | The dataset. `santa_sleigh.xml` is generated; edit the generator, not the file. |
| `scripts/` | `build_sleigh.py` (the design: dimensions, poses, colors), `cpacs_writer.py` (building blocks: tubes, ellipsoids, boxes, stations, stick wings), `export_models.py` (TiGL check and mesh export), `build_tigl.sh` (build TiGL from source), `screenshot.js` (render views to PNG) |
| `web/` | three.js viewer, bundled with Vite |
| `.github/workflows/` | Validation, geometry export and deployment to GitHub Pages |

## Getting started

```bash
python3 scripts/build_sleigh.py          # regenerate cpacs/santa_sleigh.xml (standard library only)
python scripts/export_models.py          # needs TiGL with Python bindings and pythonocc
cd web && npm install && npm run dev     # viewer at http://localhost:5173/SantaSleigh-CPACS/
```

`export_models.py` builds every component, including the mirrored sides. Each one must be a
single valid solid, otherwise the script fails. It writes the meshes for the viewer and, with
`--step file.stp`, all solids as STEP (about 90 MB). The workflow validates the dataset against
the CPACS 3.5.1 schema and runs this script on every push.

You can also open the file in TiGLCreator: `tiglcreator --filename cpacs/santa_sleigh.xml`.

## License

Licensed under the [Apache License 2.0](LICENSE).

*Season's greetings from CPACS development at DLR.*

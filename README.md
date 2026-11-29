# Santa's Sleigh: CPACS Dataset

**Merry Christmas, CPACS community!**

Santa Claus in his sleigh, with a sack full of presents, pulled by Rudolph and
eight reindeer. Everything is described in [CPACS](https://cpacs.de/) and
turned into geometry by [TiGL](https://github.com/DLR-SC/tigl).

[![Build and deploy](https://github.com/DLR-SL/SantaSleigh/actions/workflows/pages.yml/badge.svg)](https://github.com/DLR-SL/SantaSleigh/actions/workflows/pages.yml)

**→ [See it in your browser](https://dlr-sl.github.io/SantaSleigh/)**

![Rudolph leading the team](images/team.png)

## What is in the file

`cpacs/santa_sleigh.xml` is a CPACS 3.5.1 dataset that treats the sleigh as what it is, an
aircraft:

- **Airframe**: the sleigh body (a fuselage) with a gilded rail, runners with curled fronts and runner
  struts (three small wings).
- **VIP deck**: one seat module, the *Santa Class seat* (`numberOfSeats` 1). The occupant is included.
- **Cargo deck**: five presents of four container types (`cargoContainerElements`).
- **Fuel system**: the sack is a fuel tank vessel, the *present tank*, sealed with a hand-tied rope.
- **Propulsion system**: nine reindeer, 1 RP (reindeer power) each. Rudolph leads, followed by Dasher and
  Dancer, Prancer and Vixen, Comet and Cupid, Donner and Blitzen, in a flying gallop and climbing
  gently.
- **Navigation lights**: Rudolph's nose, a system of its own, mounted on Rudolph.
- **Power transmission**: the traces and the gangline. **Flight controls**: the reins, a direct
  mechanical link (no fly-by-wire).
- **Global data**: `designRange` is 40,075 km (once around the world in one night) and the payload
  has exactly one seat.

![Santa](images/santa.png)

## How it is modeled

CPACS was made for aircraft. The sleigh uses only parametric geometry: lofts through profiles and a
few primitives. It contains no meshes and no external CAD files.

- **Coordinates**: CPACS convention, with x pointing aft (the team flies towards -x), y to the
  right and z up. The runners stand on z = 0.
- **Sleigh body**: a fuselage lofted through rounded rectangles (`standardProfile/rectangle`).
  Its stations are placed with positionings (`sweepAngle` 90).
- **Tubes** (runners, legs, necks, hat, sack, harness): lofts whose sections follow a 3D path, in
  fuselages, tank vessels and multi-segment shapes alike. Each section is translated onto the path
  and rotated perpendicular to it, using superellipse profiles.
- **Defined once, used many times**: Santa, the presents and the reindeer are *elements*: seat and
  cargo container elements (`vehicles/deckElements`) and system elements (`vehicles/systemElements`).
  Each element is built from `multiSegmentShapes` (lofts through sections, like the tubes above),
  native `ellipsoids`, `cuboids` and `cylinders`. Decks, generic systems and their components only reference an
  element and place it. Nine reindeer therefore need three definitions: two gallop poses, so that the
  pairs do not run in step, and Rudolph, who has no black nose.
- **Runner struts**: small wings, turned upright as a whole.
- **Hierarchy**: the sleigh body is the `parentUID` of the rail, runners, struts, tank, lines and
  reins, and it holds the two decks. The runners use `symmetry="x-z-plane"`. Rudolph's nose is
  placed relative to Rudolph (`parentUID` of a component).
- **Colors**: CPACS has no appearance data. The viewer takes the colors from `web/src/parts.json`,
  one per shape of an element.

![Rudolph](images/rudolph.png)

## The web viewer

Click any part to see where it lives in CPACS: its uID, the system or deck it belongs to and the
element it instantiates, with the descriptions from the file. The buttons fly the camera to
predefined views, the reindeer gallop, and the gift button downloads the dataset. The viewer loads
one binary file with the TiGL meshes; link previews use `web/public/og.png`.

## Repository layout

| Path | Contents |
| --- | --- |
| `cpacs/` | The dataset. `santa_sleigh.xml` is generated; edit the generator, not the file. |
| `scripts/` | `build_sleigh.py` (the design: dimensions, poses, colors), `cpacs_writer.py` (building blocks: tubes, ellipsoids, boxes, stations, stick wings, decks, tanks, system and deck elements), `export_models.py` (TiGL check and mesh export), `tiglcreator_view.js` (draw everything in TiGLCreator, generated), `screenshot.js` (render views to PNG) |
| `web/` | three.js viewer, bundled with Vite |
| `.github/workflows/` | Validation, geometry export and deployment to GitHub Pages |

## Getting started

```bash
python3 scripts/build_sleigh.py          # regenerate cpacs/santa_sleigh.xml (standard library only)
python scripts/export_models.py          # needs TiGL 3.5 (conda install -c dlr-sc -c conda-forge tigl3=3.5.0)
cd web && npm install && npm run dev     # viewer at http://localhost:5173/SantaSleigh/
```

`export_models.py` builds every fuselage, wing, vessel, system and deck component, including the
mirrored sides. If any of them is not valid solid geometry, the script fails. It writes the meshes for the viewer and, with
`--step file.stp`, all solids as STEP (about 90 MB). On every push, the workflow installs the official TiGL 3.5.0
release from conda, checks that `cpacs/santa_sleigh.xml` matches its generator, validates it
against the CPACS 3.5.1 schema and runs this script.

To see the complete dataset in TiGLCreator, run the included script. It draws every component in
its own color; `drawConfiguration()` alone would show only the fuselages and wings, not the decks,
the present tank and the systems:

```bash
tiglcreator --filename cpacs/santa_sleigh.xml --script scripts/tiglcreator_view.js
```

## License

Licensed under the [Apache License 2.0](LICENSE).

*Season's greetings from CPACS development at DLR.*

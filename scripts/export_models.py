"""Build every component of the dataset with TiGL, check it and export
triangle meshes for the web viewer.

    python scripts/export_models.py [cpacs/santa_sleigh.xml] [--mesh web/public/models] [--step out.stp]

Checks per fuselage and wing (and its mirrored side) and per system
component: the geometry builds, is valid (BRepCheck), consists of solids (one
for fuselages and wings) and has a positive volume. Exits with 1
if any check fails. Meshes: models.bin with one block per solid (little-endian
float32 vertices, then uint32 triangle indices) and index.json with the
offsets.
"""
import argparse
import json
import os
import struct
import sys
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

from tixi3 import tixi3wrapper
from tigl3 import tigl3wrapper
import tigl3.configuration
from OCC.Core.BRepCheck import BRepCheck_Analyzer
from OCC.Core.BRepGProp import brepgprop
from OCC.Core.GProp import GProp_GProps
from OCC.Core.Bnd import Bnd_Box
from OCC.Core.BRepBndLib import brepbndlib
from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh
from OCC.Core.TopExp import TopExp_Explorer
from OCC.Core.TopAbs import TopAbs_FACE, TopAbs_SOLID, TopAbs_REVERSED
from OCC.Core.TopoDS import topods
from OCC.Core.BRep import BRep_Tool
from OCC.Core.TopLoc import TopLoc_Location


def solids(shape):
    n, e = 0, TopExp_Explorer(shape, TopAbs_SOLID)
    while e.More():
        n += 1
        e.Next()
    return n


def list_solids(shape):
    out, e = [], TopExp_Explorer(shape, TopAbs_SOLID)
    while e.More():
        out.append(e.Current())
        e.Next()
    return out


def mesh(shape, deflection):
    BRepMesh_IncrementalMesh(shape, deflection, False, 0.3, True)
    verts, tris = [], []
    e = TopExp_Explorer(shape, TopAbs_FACE)
    while e.More():
        face = topods.Face(e.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation(face, loc)
        if tri is not None:
            trsf = loc.Transformation()
            base = len(verts)
            for i in range(1, tri.NbNodes() + 1):
                p = tri.Node(i).Transformed(trsf)
                verts.append((p.X(), p.Y(), p.Z()))
            rev = face.Orientation() == TopAbs_REVERSED
            for i in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(i).Get()
                if rev:
                    b, c = c, b
                tris.append((base + a - 1, base + b - 1, base + c - 1))
        e.Next()
    return verts, tris


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?", default=os.path.join(ROOT, "cpacs", "santa_sleigh.xml"))
    ap.add_argument("--step", help="also write all solids to this STEP file (about 90 MB)")
    ap.add_argument("--mesh", default=os.path.join(ROOT, "web", "public", "models"),
                    help="output directory for the viewer meshes ('' to skip)")
    ap.add_argument("--deflection", type=float, default=float(os.environ.get("TIGL_DEFLECTION", "0.004")),
                    help="tessellation accuracy in m")
    args = ap.parse_args()

    t0 = time.time()
    tixi = tixi3wrapper.Tixi3()
    tixi.open(args.file)
    tigl = tigl3wrapper.Tigl3()
    tigl.open(tixi, "")
    cfg = tigl3.configuration.CCPACSConfigurationManager.get_instance().get_configuration(tigl._handle.value)

    comps = [("fuselage", cfg.get_fuselage(i)) for i in range(1, cfg.get_fuselage_count() + 1)]
    comps += [("wing", cfg.get_wing(i)) for i in range(1, cfg.get_wing_count() + 1)]
    comps = [(k, c, c.get_uid()) for k, c in comps]
    # instances of system elements (generic systems); TiGL registers them in its uID manager
    uid_mgr = cfg.get_uidmanager()
    # instances of system and deck elements and fuel tank vessels; TiGL registers them in its uID manager
    import xml.etree.ElementTree as ET
    model = ET.parse(args.file).getroot().find("vehicles/aircraft/model")
    for path, kind in ((".//genericSystem/components/component", "component"),
                       (".//deck/seatModules/seatModule", "component"),
                       (".//deck/cargoContainers/cargoContainer", "component"),
                       ("fuelTanks/fuelTank/vessels/vessel", "vessel")):
        for node in model.findall(path):
            comps.append((kind, uid_mgr.get_geometric_component(node.get("uID")), node.get("uID")))

    problems, shapes, index, total_vol = [], [], [], 0.0
    if args.mesh:
        os.makedirs(args.mesh, exist_ok=True)
        blob = open(os.path.join(args.mesh, "models.bin"), "wb")
    gmin, gmax = [1e9] * 3, [-1e9] * 3
    for kind, c, uid in comps:
        try:
            variants = [("", c.get_loft())]
            if kind in ("fuselage", "wing") and c.get_symmetry_axis() != tigl3.configuration.TIGL_NO_SYMMETRY:
                # base-class call: the SWIG overload of CCPACSWing.get_mirrored_loft() fails from Python
                variants.append(("_mirrored", tigl3.configuration.CTiglRelativelyPositionedComponent.get_mirrored_loft(c)))
        except Exception as exc:     # noqa: BLE001
            problems.append(f"{uid}: loft failed: {exc}")
            continue
        for suffix, loft in variants:
            shape = loft.shape()
            ok = BRepCheck_Analyzer(shape).IsValid()
            props = GProp_GProps()
            brepgprop.VolumeProperties(shape, props)
            vol = props.Mass()
            ns = solids(shape)
            # a fuselage or wing is one solid; a system component has one solid per shape of its element
            if not ok or vol <= 0 or ns < 1 or (kind != "component" and ns != 1):
                problems.append(f"{uid}{suffix}: valid={ok} solids={ns} volume={vol:.3e}")
            total_vol += vol
            bb = Bnd_Box()
            brepbndlib.Add(shape, bb)
            x0, y0, z0, x1, y1, z1 = bb.Get()
            gmin = [min(a, b) for a, b in zip(gmin, (x0, y0, z0))]
            gmax = [max(a, b) for a, b in zip(gmax, (x1, y1, z1))]
            shapes.append(loft)
            if args.mesh:
                # one mesh per solid: the shapes of an element have their own colours in the viewer
                parts = list_solids(shape) if kind == "component" else [shape]
                for k, part in enumerate(parts):
                    v, t = mesh(part, args.deflection)
                    index.append({"uid": uid, "part": k if kind == "component" else 0, "mirrored": bool(suffix),
                                  "offset": blob.tell(), "verts": len(v), "tris": len(t)})
                    blob.write(struct.pack(f"<{3 * len(v)}f", *[x for p in v for x in p]))
                    blob.write(struct.pack(f"<{3 * len(t)}I", *[i for tr in t for i in tr]))
    print(f"components: {len(comps)} ({sum(k == 'fuselage' for k, _, _ in comps)} fuselages, "
          f"{sum(k == 'wing' for k, _, _ in comps)} wings, {sum(k == 'component' for k, _, _ in comps)} system/deck components, "
          f"{sum(k == 'vessel' for k, _, _ in comps)} vessels), "
          f"bodies built: {len(shapes)}")
    print(f"bounding box: x {gmin[0]:.2f} .. {gmax[0]:.2f}, y {gmin[1]:.2f} .. {gmax[1]:.2f}, "
          f"z {gmin[2]:.2f} .. {gmax[2]:.2f} m; total volume {total_vol:.3f} m^3")
    if args.mesh:
        blob.close()
        with open(os.path.join(args.mesh, "index.json"), "w") as fh:
            json.dump(index, fh)
        print(f"meshes: {sum(i['tris'] for i in index)} triangles in {args.mesh}")
    if args.step:
        from tigl3.exports import create_exporter
        ex = create_exporter("stp")
        for s in shapes:
            ex.add_shape(s)
        ex.write(args.step)
        print(f"STEP written: {args.step}")
    print(f"time: {time.time() - t0:.1f} s")
    if problems:
        print(f"{len(problems)} problem(s):")
        for p in problems:
            print("  " + p)
        return 1
    print("TiGL check: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

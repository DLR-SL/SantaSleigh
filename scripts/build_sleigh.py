"""Santa's sleigh with nine reindeer as a CPACS dataset.

    python3 scripts/build_sleigh.py [output.xml]

Coordinate system (CPACS): x points backwards (the team flies towards -x),
y to the right, z up; ground (runner bottom) at z = 0. Lengths in m.
The sleigh body is the top of the hierarchy (sleigh parts use it as
parentUID). The reindeer are generic systems whose components instantiate
shared system elements.
"""
import math
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from cpacs_writer import Model, sub_el, fmt, add, sub, mul, lerp, norm, naca4_points  # noqa: E402

VERSION = "1.0.0"
TIMESTAMP = "2026-11-29T12:00:00"

m = Model()

# ======================================================================= profiles
m.super_ellipse_profile("prof_round", "Round profile",
                        description="Unit circle (superellipse with all exponents 2)")
m.super_ellipse_profile("prof_body", "Reindeer body profile", m_up=2.2, n_up=2.0, m_lo=2.0, n_lo=2.2,
                        lower=0.55, description="Slightly fuller back, belly a bit lower")
m.rectangle_profile("prof_sleigh", "Sleigh body profile", corner_radius=0.18,
                    description="Unit square with rounded corners")
m.rectangle_profile("prof_box", "Gift box profile", corner_radius=0.04,
                    description="Unit square with slightly rounded corners")
m.point_list_airfoil("af_strut", "NACA 0020", naca4_points("0020", 20),
                     description="Symmetric airfoil for the runner struts, from cpacs_geometry.py")


# ======================================================================= sleigh
SLEIGH = "sleigh_body"
# (x, width, z_bottom, z_top, name)
SLEIGH_STATIONS = [
    (-0.40, 0.95, 1.28, 1.40, "front scroll tip"),
    (-0.25, 1.20, 1.00, 1.43, "front scroll"),
    (0.00, 1.38, 0.68, 1.30, "dash board"),
    (0.35, 1.48, 0.52, 1.08, "foot well"),
    (0.90, 1.52, 0.48, 0.96, "front seat edge"),
    (1.80, 1.52, 0.48, 0.96, "seat"),
    (2.40, 1.52, 0.48, 1.03, "cargo deck front"),
    (3.00, 1.50, 0.50, 1.12, "cargo deck"),
    (3.40, 1.42, 0.55, 1.30, "rear board"),
    (3.60, 1.30, 0.62, 1.44, "rear scroll"),
]
m.fuselage_stations(SLEIGH, "Sleigh body",
                    [(x, w, zt - zb, 0.5 * (zb + zt), n) for x, w, zb, zt, n in SLEIGH_STATIONS],
                    "prof_sleigh", "sleigh_red",
                    description="Body of Santa's sleigh, lofted through rounded rectangles from the front scroll "
                                "to the rear board")

# gold trim along the upper edges (on the rounded corner at 45 degrees)
trim = []
for x, w, zb, zt, _ in SLEIGH_STATIONS:
    h = zt - zb
    k = 0.18 * (1 - math.cos(math.radians(45)))   # corner radius 0.18, relative
    trim.append((x, 0.5 * w - k * w, zt - k * h))
m.tube("sleigh_trim", "Gold trim", trim, [0.06] * len(trim), [0.06] * len(trim), "gold",
       parent=SLEIGH, symmetry="x-z-plane", samples=3, round_ends=(True, True),
       description="Gilded rail along the upper edge of the sleigh body")

# runners with a curled front
RUNNER_Y = 0.72
runner = []
c, r0, r1 = (0.02, 0.40), 0.36, 0.15
for i in range(19, -1, -1):          # spiral from the inner end outwards
    a = math.radians(270.0 * i / 19)
    r = r0 + (r1 - r0) * i / 19
    runner.append((c[0] - r * math.sin(a), RUNNER_Y, c[1] - r * math.cos(a)))
for x in (0.6, 1.4, 2.2, 3.0, 3.45):
    runner.append((x, RUNNER_Y, 0.04))
runner += [(3.70, RUNNER_Y, 0.075), (3.88, RUNNER_Y, 0.16), (3.97, RUNNER_Y, 0.27)]
m.tube("sleigh_runner", "Runner", runner, [0.07] * len(runner), [0.08] * len(runner), "gold",
       parent=SLEIGH, symmetry="x-z-plane", round_ends=(True, True),
       description="Runner (skid) with curled front, mirrored to the left side")

for i, x in enumerate((0.55, 1.65, 2.85)):
    m.stick_wing(f"sleigh_strut{i + 1}", f"Runner strut {i + 1}", (x, RUNNER_Y, 0.05),
                 [(0.0, 0.0, 0.0), (0.0, 0.0, 0.52)], [0.11, 0.09], "af_strut", "gold",
                 parent=SLEIGH, symmetry="x-z-plane",
                 description="Vertical strut between runner and body, a small wing turned upright")

m.box("sleigh_cushion", "Seat cushion", (1.55, 0.0, 1.0), (0.85, 1.25, 0.2), "velvet", parent=SLEIGH,
      profile="prof_sleigh")

# ======================================================================= Santa
SX = 1.52   # x of Santa's body axis
torso = [(SX, 0.0, z) for z in (1.04, 1.09, 1.28, 1.48, 1.64, 1.74, 1.79)]
m.tube("santa_torso", "Santa's coat", torso, [0.40, 0.64, 0.78, 0.72, 0.60, 0.38, 0.0],
       [0.38, 0.58, 0.68, 0.62, 0.50, 0.32, 0.0], "santa_red", parent=SLEIGH,
       up=(0.0, 1.0, 0.0), description="Santa Claus, red coat")
m.tube("santa_belt", "Santa's belt", [(SX, 0.0, 1.24), (SX, 0.0, 1.33)], [0.81, 0.81], [0.71, 0.71], "black",
       parent=SLEIGH)
m.box("santa_buckle", "Belt buckle", (SX - 0.355, 0.0, 1.285), (0.03, 0.13, 0.11), "gold", parent=SLEIGH)
m.ellipsoid("santa_head", "Santa's head", (SX, 0.0, 1.91), (0, 0, 1), 0.14, 0.14, 0.14, "skin", parent=SLEIGH)
m.ellipsoid("santa_nose", "Santa's nose", (SX - 0.14, 0.0, 1.90), (1, 0, 0), 0.035, 0.03, 0.03, "rosy",
            parent=SLEIGH)
m.ellipsoid("santa_eye", "Santa's eye", (SX - 0.122, 0.05, 1.955), (1, 0, 0), 0.016, 0.016, 0.016, "black",
            parent=SLEIGH, symmetry="x-z-plane")
m.tube("santa_beard", "Santa's beard", [(SX - 0.07, 0.0, 1.88), (SX - 0.12, 0.0, 1.80), (SX - 0.16, 0.0, 1.70),
                                          (SX - 0.19, 0.0, 1.61), (SX - 0.21, 0.0, 1.55)],
       [0.22, 0.29, 0.27, 0.17, 0.0], [0.16, 0.16, 0.13, 0.09, 0.0], "white", parent=SLEIGH, samples=2,
       description="Full beard, pointed towards the bottom")
m.ellipsoid("santa_moustache", "Santa's moustache", (SX - 0.135, 0.0, 1.855), (0, 1, 0), 0.10, 0.03, 0.025,
            "white", parent=SLEIGH, up=(1, 0, 0))
m.tube("santa_hat", "Santa's hat", [(SX + 0.01, 0.0, 2.02), (SX + 0.03, 0.0, 2.14), (SX + 0.10, 0.0, 2.27),
                                     (SX + 0.21, 0.0, 2.33), (SX + 0.29, 0.0, 2.29)],
       [0.30, 0.24, 0.15, 0.08, 0.02], [0.30, 0.24, 0.15, 0.08, 0.02], "santa_red", parent=SLEIGH, samples=3)
m.tube("santa_hat_rim", "Fur rim of the hat", [(SX + 0.01, 0.0, 1.985), (SX + 0.01, 0.0, 2.005),
                                               (SX + 0.01, 0.0, 2.045), (SX + 0.01, 0.0, 2.065)],
       [0.30, 0.33, 0.33, 0.30], [0.30, 0.33, 0.33, 0.30], "white", parent=SLEIGH)
m.ellipsoid("santa_pompom", "Pompom", (SX + 0.30, 0.0, 2.28), (0, 0, 1), 0.05, 0.05, 0.05, "white", parent=SLEIGH)
HAND = (SX - 0.40, 0.23, 1.38)
m.tube("santa_arm", "Santa's arm", [(SX, 0.30, 1.63), (SX - 0.05, 0.40, 1.42), (SX - 0.22, 0.31, 1.36), HAND],
       [0.17, 0.15, 0.13, 0.12], [0.17, 0.15, 0.13, 0.12], "santa_red", parent=SLEIGH, symmetry="x-z-plane",
       samples=3, up=(0, 0, 1), round_ends=(True, False))
m.ellipsoid("santa_mitten", "Mitten", add(HAND, (-0.04, 0.0, 0.0)), (1, 0, 0.2), 0.07, 0.055, 0.05, "black",
            parent=SLEIGH, symmetry="x-z-plane")
m.tube("santa_leg", "Santa's leg", [(SX - 0.05, 0.17, 1.13), (SX - 0.30, 0.18, 1.16), (SX - 0.50, 0.18, 1.14),
                                     (SX - 0.56, 0.18, 0.92)],
       [0.20, 0.19, 0.17, 0.15], [0.20, 0.19, 0.17, 0.15], "santa_red", parent=SLEIGH, symmetry="x-z-plane",
       samples=3, round_ends=(True, False))
m.ellipsoid("santa_boot", "Boot", (SX - 0.62, 0.18, 0.97), (1, 0, 0), 0.13, 0.08, 0.08, "black",
            parent=SLEIGH, symmetry="x-z-plane")

# ======================================================================= sack and gifts
SACK = (2.86, -0.10)
sack_z = [1.00, 1.20, 1.50, 1.80, 1.96, 2.03, 2.09, 2.16, 2.21]
sack_w = [0.72, 0.92, 0.96, 0.80, 0.42, 0.20, 0.22, 0.30, 0.0]
m.tube("sack", "Sack of presents", [(SACK[0], SACK[1], z) for z in sack_z], sack_w, [0.85 * w for w in sack_w],
       "sack", parent=SLEIGH, description="Burlap sack, tied at the top")
m.tube("sack_rope", "Rope around the sack", [(SACK[0], SACK[1], 2.02), (SACK[0], SACK[1], 2.07)],
       [0.25, 0.25], [0.22, 0.22], "gold", parent=SLEIGH)

GIFTS = [  # (uid, centre, size, box colour, ribbon colour)
    ("gift1", (2.36, 0.46, 1.17), (0.34, 0.34, 0.28), "gift_green", "gold"),
    ("gift2", (2.98, 0.45, 1.29), (0.40, 0.40, 0.36), "gift_blue", "white"),
    ("gift3", (2.92, 0.47, 1.62), (0.26, 0.26, 0.24), "gift_purple", "gold"),
    ("gift4", (3.30, -0.46, 1.42), (0.30, 0.30, 0.30), "gold", "santa_red"),
]
for uid, cen, (lx, ly, lz), col, rib in GIFTS:
    m.box(uid, f"Present {uid[-1]}", cen, (lx, ly, lz), col, parent=SLEIGH)
    m.box(f"{uid}_ribbon_x", "Ribbon", cen, (lx + 0.012, 0.05, lz + 0.012), rib, parent=SLEIGH)
    m.box(f"{uid}_ribbon_y", "Ribbon", cen, (0.05, ly + 0.012, lz + 0.012), rib, parent=SLEIGH)
    for k, sgn in enumerate((-1, 1)):
        m.ellipsoid(f"{uid}_bow{k + 1}", "Bow loop", (cen[0] + 0.045 * sgn, cen[1], cen[2] + lz / 2 + 0.03),
                    (sgn, 0, 0.8), 0.05, 0.025, 0.02, rib, parent=SLEIGH)

# ======================================================================= reindeer
TEAM = [  # pair index 0 is next to the sleigh; (name, y, variant)
    [("Donner", -0.62, 0), ("Blitzen", 0.62, 1)],
    [("Comet", -0.62, 1), ("Cupid", 0.62, 0)],
    [("Prancer", -0.62, 0), ("Vixen", 0.62, 1)],
    [("Dasher", -0.62, 1), ("Dancer", 0.62, 0)],
    [("Rudolph", 0.0, 0)],
]
PAIR_DX, X0, Z0, CLIMB = 3.1, -2.75, 1.32, 0.13
HITCH = (0.02, 0.0, 0.78)                         # gangline at the sleigh
R_X = X0 - PAIR_DX * 4
R_Z = Z0 + CLIMB * 4
JUNCTION_DX = 1.85                                  # junction behind the torso origin
GANG_END = (R_X + JUNCTION_DX, 0.0, R_Z - 0.28)

TORSO = [  # (x, w, h, z_center, name)
    (0.00, 0.0, 0.0, 0.05, "chest tip"),
    (0.07, 0.30, 0.42, 0.04, "chest"),
    (0.20, 0.42, 0.56, 0.03, "shoulders"),
    (0.50, 0.47, 0.60, 0.00, "withers"),
    (0.90, 0.45, 0.57, 0.00, "belly"),
    (1.25, 0.45, 0.56, 0.03, "hips"),
    (1.50, 0.37, 0.46, 0.06, "rump"),
    (1.61, 0.0, 0.0, 0.08, "tail end"),
]
HEAD = [  # (x, z, w, h) from the snout to the neck base, local
    (-0.83, 0.60, 0.0, 0.0), (-0.80, 0.60, 0.085, 0.085), (-0.74, 0.62, 0.12, 0.13), (-0.60, 0.66, 0.15, 0.17),
    (-0.45, 0.72, 0.20, 0.22), (-0.33, 0.75, 0.21, 0.24), (-0.22, 0.66, 0.18, 0.22), (-0.10, 0.46, 0.20, 0.26),
    (0.05, 0.28, 0.26, 0.34), (0.20, 0.12, 0.30, 0.38),
]
FRONT_LEG = [(0.30, 0.00, 0.16, 0.22), (0.25, -0.20, 0.13, 0.16), (0.17, -0.36, 0.09, 0.10),
             (0.03, -0.50, 0.075, 0.08), (-0.12, -0.60, 0.06, 0.06), (-0.24, -0.65, 0.055, 0.055)]
HIND_LEG = [(1.25, 0.00, 0.18, 0.26), (1.36, -0.22, 0.15, 0.18), (1.48, -0.36, 0.10, 0.10),
            (1.68, -0.48, 0.07, 0.07), (1.88, -0.58, 0.06, 0.06), (1.98, -0.62, 0.055, 0.055)]
ANTLER = [(0.0, 0.0, 0.0), (0.03, 0.06, 0.15), (0.12, 0.14, 0.30), (0.20, 0.20, 0.43), (0.20, 0.24, 0.55),
          (0.14, 0.26, 0.64)]
ANTLER_C = [0.05, 0.045, 0.04, 0.034, 0.027, 0.018]
TINES = [  # (start index on the beam, offsets (dx, dy_out, dz), chords)
    (1, [(0.0, 0.0, -0.02), (-0.08, 0.02, 0.08), (-0.15, 0.03, 0.12)], [0.035, 0.028, 0.014]),
    (3, [(0.0, 0.0, -0.02), (0.10, 0.04, 0.09), (0.16, 0.05, 0.17)], [0.03, 0.024, 0.012]),
]


def leg_points(points, y, variant, front):
    """Small pose variation: variant 1 stretches the legs a bit more."""
    out_p, out_w, out_h = [], [], []
    base = points[0]
    for x, z, w, h in points:
        dx, dz = x - base[0], z - base[1]
        f = 1.0 + 0.10 * variant
        ang = math.radians((-6 if front else 6) * variant)
        rx = dx * math.cos(ang) - dz * math.sin(ang)
        rz = dx * math.sin(ang) + dz * math.cos(ang)
        out_p.append((base[0] + f * rx, y, base[1] + rz))
        out_w.append(w)
        out_h.append(h)
    return out_p, out_w, out_h


def gang_point(x):
    t = (x - HITCH[0]) / (GANG_END[0] - HITCH[0])
    return lerp(HITCH, GANG_END, t)


# ---------------------------------------------------------------------------
# The reindeer share their geometry: every part is defined once as a system
# element (vehicles/systemElements) in reindeer coordinates, and each reindeer
# instantiates it as a component of its own generic system. Only the legs come
# in two poses (A and B, mirrored gaits) so that the pairs do not move in step.

def body_element(pose):
    e = m.system_element(f"el_reindeer_body_{pose.lower()}", f"Reindeer body, pose {pose}", "fur", mass=110.0,
                         description="Torso, head and neck and four legs of a reindeer in flying gallop")
    e.stations(TORSO, "prof_body")
    e.tube([(x, 0.0, z) for x, z, _, _ in HEAD], [w for _, _, w, _ in HEAD], [h for _, _, _, h in HEAD])
    hooves = []
    for s in (-1, 1):
        for leg, pts in (("f", FRONT_LEG), ("h", HIND_LEG)):
            v = (0 if pose == "A" else 1) if s < 0 else (1 if pose == "A" else 0)
            p, w, h = leg_points(pts, s * 0.14, v, leg == "f")
            e.tube(p, w, h, samples=2)
            d = norm(sub(p[-1], p[-2]))
            hooves.append((add(p[-1], mul(d, 0.03)), d))
    he = m.system_element(f"el_reindeer_hooves_{pose.lower()}", f"Reindeer hooves, pose {pose}", "hoof")
    for c, d in hooves:
        he.ellipsoid(c, d, 0.05, 0.04, 0.042)
    return e, he


EL_BODY = {pose: body_element(pose) for pose in ("A", "B")}

EL_FACE = {}
for kind in ("reindeer", "rudolph"):
    e = m.system_element(f"el_{kind}_face", "Eyes and nose" if kind == "reindeer" else "Rudolph's eyes", "black")
    for s in (-1, 1):
        e.ellipsoid((-0.47, s * 0.09, 0.77), (0, s, 0), 0.022, 0.022, 0.022)
    if kind == "reindeer":
        e.ellipsoid((-0.825, 0.0, 0.605), (1, 0, 0), 0.03, 0.032, 0.028)
    EL_FACE[kind] = e
EL_RED_NOSE = m.system_element("el_red_nose", "Red nose", "rudolph_red",
                               description="The red nose that guides the sleigh")
EL_RED_NOSE.ellipsoid((-0.84, 0.0, 0.60), (1, 0, 0), 0.055, 0.055, 0.055)

EL_EARS = m.system_element("el_reindeer_ears", "Reindeer ears", "fur_dark")
EL_ANTLERS = m.system_element("el_reindeer_antlers", "Reindeer antlers", "antler",
                              description="Two beams with two tines each")
for s in (-1, 1):
    EL_EARS.ellipsoid((-0.29, s * 0.15, 0.83), (0, s, 0.35), 0.085, 0.05, 0.022, up=(1, 0, 0))
    root = (-0.33, s * 0.06, 0.84)
    beam = [add(root, (dx, s * dy, dz)) for dx, dy, dz in ANTLER]
    EL_ANTLERS.tube(beam, [0.85 * c for c in ANTLER_C], [0.85 * c for c in ANTLER_C], round_ends=(False, True))
    for i0, offs, chords in TINES:
        path = [add(beam[i0], (dx, s * dy, dz)) for dx, dy, dz in offs]
        EL_ANTLERS.tube(path, [0.85 * c for c in chords], [0.85 * c for c in chords], round_ends=(False, True))

EL_TAIL = m.system_element("el_reindeer_tail", "Reindeer tail", "white")
EL_TAIL.ellipsoid((1.60, 0.0, 0.17), (0.6, 0, 0.8), 0.09, 0.06, 0.05)

COLLAR = ((-0.06, 0.0, 0.42), (0.01, 0.0, 0.34))
EL_HARNESS = m.system_element("el_reindeer_harness", "Collar and belly band", "santa_red")
EL_HARNESS.tube(list(COLLAR), [0.26, 0.27], [0.33, 0.34])
EL_HARNESS.tube([(0.46, 0.0, 0.0), (0.56, 0.0, 0.0)], [0.495, 0.495], [0.625, 0.625])
t = norm(sub(COLLAR[1], COLLAR[0]))
front = (t[2], 0.0, -t[0])                              # perpendicular, pointing forward and down
EL_BELL = m.system_element("el_reindeer_bell", "Sleigh bell", "gold")
EL_BELL.ellipsoid(add(lerp(COLLAR[0], COLLAR[1], 0.5), mul(norm(front), 0.19)), (0, 0, 1), 0.04, 0.04, 0.04)


def reindeer(name, origin, variant, inner_sides):
    key = name.lower()
    rudolph = name == "Rudolph"
    sysm = m.generic_system(key, name, f"Reindeer {name}" + (", leading the team" if rudolph else ""))
    body, hooves = EL_BODY["A" if variant == 0 else "B"]
    parts = [("body", "Body", body), ("hooves", "Hooves", hooves),
             ("face", "Eyes and nose", EL_FACE["rudolph" if rudolph else "reindeer"]),
             ("ears", "Ears", EL_EARS), ("antlers", "Antlers", EL_ANTLERS), ("tail", "Tail", EL_TAIL),
             ("harness", "Collar and belly band", EL_HARNESS), ("bell", "Bell", EL_BELL)]
    if rudolph:
        parts.append(("nose", "Red nose", EL_RED_NOSE))
    for suffix, label, el in parts:
        m.component(sysm, f"{key}_{suffix}", f"{name}: {label}", el, origin)
    # traces from the belly band to the gangline: individual, so plain fuselages
    junction = gang_point(origin[0] + JUNCTION_DX)
    for s in inner_sides:
        start = add(origin, (0.51, s * 0.25, -0.02))
        m.tube(f"{key}_trace_{'l' if s < 0 else 'r'}", f"{name} trace", [start, junction], [0.03, 0.03],
               [0.03, 0.03], "leather", parent=SLEIGH, description=f"Trace from {name}'s belly band to the gangline")


reins_target = None
for i, pair in enumerate(TEAM):
    for name, y, variant in pair:
        origin = (X0 - PAIR_DX * i, y, Z0 + CLIMB * i)
        inner = [-1, 1] if y == 0 else [-1 if y > 0 else 1]
        reindeer(name, origin, variant, inner)
        if name == "Rudolph":
            reins_target = add(origin, (-0.58, 0.11, 0.66))

m.tube("gangline", "Gangline", [HITCH, GANG_END], [0.04, 0.04], [0.04, 0.04], "leather", parent=SLEIGH,
       description="Main line from the sleigh to Rudolph; all traces end on it")
m.ellipsoid("gangline_hitch", "Hitch ring", HITCH, (1, 0, 0), 0.06, 0.06, 0.06, "gold", parent=SLEIGH)
m.tube("reins", "Reins", [add(HAND, (-0.06, -0.02, 0.0)), reins_target], [0.022, 0.022], [0.022, 0.022],
       "leather", parent=SLEIGH, symmetry="x-z-plane", description="Reins from Santa's hands to Rudolph")

# ======================================================================= header, global data
header = ET.Element("header")
sub_el(header, "name", "Santa's sleigh with reindeer")
sub_el(header, "description", "Santa Claus in his sleigh with presents, pulled by Rudolph and eight reindeer. "
                              "Season's greetings to the CPACS community! Geometry only.")
sub_el(header, "version", VERSION)
vi = sub_el(sub_el(header, "versionInfos"), "versionInfo", version=VERSION)
sub_el(vi, "creator", "Marko Alder")
sub_el(vi, "timestamp", TIMESTAMP)
sub_el(vi, "description", "Generated by scripts/build_sleigh.py")
sub_el(vi, "cpacsVersion", "3.5.1")

glob = ET.Element("global")
rng = sub_el(glob, "designRange")
sub_el(rng, "required", fmt(40075000.0))      # once around the world in one night
sub_el(rng, "actual", fmt(40075000.0))
pl = sub_el(glob, "payload")
seats = sub_el(pl, "paxSeats")
sub_el(seats, "required", "1")
sub_el(seats, "actual", "1")

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "cpacs", "santa_sleigh.xml")
m.write(out, header, "santas_sleigh", "Santa's sleigh",
        "Sleigh with runners, Santa Claus, a sack and presents, harnessed to nine reindeer "
        "(Rudolph leading Dasher, Dancer, Prancer, Vixen, Comet, Cupid, Donner and Blitzen).",
        global_el=glob)
print(f"wrote {os.path.abspath(out)}: {len(m.fuselages)} fuselages, {len(m.wings)} wings, {len(m.uids)} uIDs")

# colour key of every component for the viewer (not part of CPACS: CPACS has no appearance data)
import json  # noqa: E402
parts = {uid: {"kind": kind, "name": name, "color": color} for uid, kind, name, color in m.components}
with open(os.path.join(HERE, "..", "web", "src", "parts.json"), "w") as fh:
    json.dump(parts, fh, indent=1)

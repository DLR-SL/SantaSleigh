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

# ======================================================================= Santa: a seat on the VIP deck
# The sleigh body carries two decks. Santa and his cushion form one seat element
# ("occupant included"), placed as a seat module on the VIP deck.
SX = 1.52   # x of Santa's body axis
VIP_DECK = (SX, 0.0, 0.90)                       # deck origin in sleigh coordinates


def L(p):
    """Sleigh coordinates -> VIP deck coordinates."""
    return sub(p, VIP_DECK)


def both(p):
    return [p, (p[0], -p[1], p[2])]


santa = m.seat_element("el_santa_class_seat", "Santa Class seat", "santa_red", seats=1, mass=150.0,
                       description="Single-seat module with cushion. The occupant is included and "
                                   "not removable; payload capacity is covered by the cargo deck.")
santa.cuboid(L((1.55, 0.0, 1.0)), (0.85, 1.25, 0.2), color="velvet")
santa.cuboid(L((SX - 0.355, 0.0, 1.285)), (0.03, 0.13, 0.11), color="gold")            # belt buckle
santa.ellipsoid(L((SX, 0.0, 1.91)), (0, 0, 1), 0.14, 0.14, 0.14, color="skin")            # head
santa.ellipsoid(L((SX - 0.14, 0.0, 1.90)), (1, 0, 0), 0.035, 0.03, 0.03, color="rosy")    # nose
for e in both((SX - 0.122, 0.05, 1.955)):
    santa.ellipsoid(L(e), (1, 0, 0), 0.016, 0.016, 0.016, color="black")               # eyes
santa.ellipsoid(L((SX - 0.135, 0.0, 1.855)), (0, 1, 0), 0.10, 0.03, 0.025, up=(1, 0, 0), color="white")
santa.ellipsoid(L((SX + 0.30, 0.0, 2.28)), (0, 0, 1), 0.05, 0.05, 0.05, color="white")    # pompom
HAND = (SX - 0.40, 0.23, 1.38)
for s_ in (1, -1):
    santa.ellipsoid(L((HAND[0] - 0.04, s_ * HAND[1], HAND[2])), (1, 0, 0.2), 0.07, 0.055, 0.05,
                    color="black")                                                       # mittens
    santa.ellipsoid(L((SX - 0.62, s_ * 0.18, 0.97)), (1, 0, 0), 0.13, 0.08, 0.08, color="black")  # boots
santa.tube([L((SX, 0.0, z)) for z in (1.04, 1.09, 1.28, 1.48, 1.64, 1.74, 1.79)],
           [0.40, 0.64, 0.78, 0.72, 0.60, 0.38, 0.0], [0.38, 0.58, 0.68, 0.62, 0.50, 0.32, 0.0],
           color="santa_red")                                                            # coat
santa.tube([L((SX, 0.0, 1.24)), L((SX, 0.0, 1.33))], [0.81, 0.81], [0.71, 0.71], color="black")   # belt
santa.tube([L((SX - 0.07, 0.0, 1.88)), L((SX - 0.12, 0.0, 1.80)), L((SX - 0.16, 0.0, 1.70)),
            L((SX - 0.19, 0.0, 1.61)), L((SX - 0.21, 0.0, 1.55))],
           [0.22, 0.29, 0.27, 0.17, 0.0], [0.16, 0.16, 0.13, 0.09, 0.0], samples=2, color="white")   # beard
santa.tube([L((SX + 0.01, 0.0, 2.02)), L((SX + 0.03, 0.0, 2.14)), L((SX + 0.10, 0.0, 2.27)),
            L((SX + 0.21, 0.0, 2.33)), L((SX + 0.29, 0.0, 2.29))],
           [0.30, 0.24, 0.15, 0.08, 0.02], [0.30, 0.24, 0.15, 0.08, 0.02], samples=3, color="santa_red")  # hat
santa.tube([L((SX + 0.01, 0.0, z)) for z in (1.985, 2.005, 2.045, 2.065)],
           [0.30, 0.33, 0.33, 0.30], [0.30, 0.33, 0.33, 0.30], color="white")              # fur rim
for s_ in (1, -1):
    santa.tube([L((SX, s_ * 0.30, 1.63)), L((SX - 0.05, s_ * 0.40, 1.42)), L((SX - 0.22, s_ * 0.31, 1.36)),
                L((HAND[0], s_ * HAND[1], HAND[2]))],
               [0.17, 0.15, 0.13, 0.12], [0.17, 0.15, 0.13, 0.12], samples=3, up=(0, 0, 1),
               round_ends=(True, False), color="santa_red")                              # arm
    santa.tube([L((SX - 0.05, s_ * 0.17, 1.13)), L((SX - 0.30, s_ * 0.18, 1.16)), L((SX - 0.50, s_ * 0.18, 1.14)),
                L((SX - 0.56, s_ * 0.18, 0.92))],
               [0.20, 0.19, 0.17, 0.15], [0.20, 0.19, 0.17, 0.15], samples=3, round_ends=(True, False),
               color="santa_red")                                                        # leg

sleigh = next(f for f in m.fuselages if f.get("uID") == SLEIGH)
vip = m.deck(sleigh, "deck_vip", "VIP deck", "VIP", translation=VIP_DECK,
             description="Front deck of the sleigh. Seat pitch: generous.")
m.deck_component(vip, "seat_santa", "Seat 1A (window and aisle)", santa, (0.0, 0.0, 0.0))

# ======================================================================= presents: cargo deck and tank
# The sack is the sleigh's only tank (a fuel tank vessel lofted through sections);
# the presents are cargo containers on the cargo deck, four types, five pieces.
from cpacs_writer import tube_sections  # noqa: E402

SACK = (2.86, -0.10)
sack_z = [1.00, 1.20, 1.50, 1.80, 1.96, 2.03, 2.09, 2.16, 2.21]
sack_w = [0.72, 0.92, 0.96, 0.80, 0.42, 0.20, 0.22, 0.30, 0.0]
m.fuel_tank("present_tank", "Present tank", parent=SLEIGH,
            description="Burlap tank with presents for every child in the world. Refuelled at the North Pole "
                        "once a year; consumption about one present per chimney.",
            vessels=[("present_tank_sack", "Sack",
                      tube_sections([(SACK[0], SACK[1], z) for z in sack_z], sack_w, [0.85 * w for w in sack_w]),
                      "prof_round", "sack"),
                     ("present_tank_seal", "Seal (rope, hand-tied)",
                      tube_sections([(SACK[0], SACK[1], 2.02), (SACK[0], SACK[1], 2.07)], [0.25, 0.25], [0.22, 0.22]),
                      "prof_round", "gold")])

CARGO_DECK = (2.30, 0.0, 1.0)
PRESENT_TYPES = {  # key: (name, size, box colour, ribbon colour)
    "small": ("Present, small", (0.26, 0.26, 0.24), "gift_purple", "gold"),
    "medium": ("Present, medium", (0.34, 0.34, 0.28), "gift_green", "gold"),
    "large": ("Present, large", (0.40, 0.40, 0.36), "gift_blue", "white"),
    "golden": ("Present, golden", (0.30, 0.30, 0.30), "gold", "santa_red"),
}
present_el = {}
for key, (name, (lx, ly, lz), col, rib) in PRESENT_TYPES.items():
    e = m.cargo_container_element(f"el_present_{key}", name, col,
                                  description="Contents: classified. Origin at the centre of the bottom face.")
    e.cuboid((0.0, 0.0, lz / 2), (lx, ly, lz), color=col)
    e.cuboid((0.0, 0.0, lz / 2), (lx + 0.012, 0.05, lz + 0.012), color=rib)
    e.cuboid((0.0, 0.0, lz / 2), (0.05, ly + 0.012, lz + 0.012), color=rib)
    for sgn in (-1, 1):
        e.ellipsoid((0.045 * sgn, 0.0, lz + 0.03), (sgn, 0, 0.8), 0.05, 0.025, 0.02, color=rib)
    present_el[key] = e

cargo = m.deck(sleigh, "deck_cargo", "Cargo deck", "cargo", translation=CARGO_DECK,
               description="Rear deck. Loading sequence: last in, first out, chimney by chimney.")
PRESENTS = [  # (type, bottom centre in sleigh coordinates, rotation about z)
    ("medium", (2.36, 0.46, 1.03), 8.0),
    ("large", (2.98, 0.45, 1.11), -6.0),
    ("small", (2.92, 0.47, 1.50), 20.0),
    ("golden", (3.30, -0.46, 1.27), 0.0),
    ("small", (3.30, -0.46, 1.57), -15.0),
]
for i, (key, bottom, rz) in enumerate(PRESENTS):
    m.deck_component(cargo, f"present{i + 1}", f"{PRESENT_TYPES[key][0]} no. {i + 1}", present_el[key],
                     sub(bottom, CARGO_DECK), rotation=(0.0, 0.0, rz))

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
# Propulsion: nine reindeer, defined as three system elements (two gallop poses
# so that the pairs do not run in step, and Rudolph). Each reindeer is one
# component of the generic system "propulsion". Rudolph's nose is a system of
# its own (navigation light), mounted on Rudolph via parentUID.

def reindeer_element(uid, name, pose, rudolph=False):
    e = m.system_element(uid, name, "fur", mass=110.0,
                         description="Reindeer in flying gallop, harness included. Rated power: 1 RP "
                                     "(reindeer power). Fuel: carrots, lichen and Christmas spirit.")
    # ellipsoids: eyes, nose, ears, hooves, tail, bell
    for s_ in (-1, 1):
        e.ellipsoid((-0.47, s_ * 0.09, 0.77), (0, s_, 0), 0.022, 0.022, 0.022, color="black")
    if not rudolph:
        e.ellipsoid((-0.825, 0.0, 0.605), (1, 0, 0), 0.03, 0.032, 0.028, color="black")
    for s_ in (-1, 1):
        e.ellipsoid((-0.29, s_ * 0.15, 0.83), (0, s_, 0.35), 0.085, 0.05, 0.022, up=(1, 0, 0), color="fur_dark")
    legs = []
    for s_ in (-1, 1):
        for leg, pts in (("f", FRONT_LEG), ("h", HIND_LEG)):
            v = (0 if pose == "A" else 1) if s_ < 0 else (1 if pose == "A" else 0)
            p, w, h = leg_points(pts, s_ * 0.14, v, leg == "f")
            d = norm(sub(p[-1], p[-2]))
            e.ellipsoid(add(p[-1], mul(d, 0.03)), d, 0.05, 0.04, 0.042, color="hoof")
            legs.append((p, w, h))
    e.ellipsoid((1.60, 0.0, 0.17), (0.6, 0, 0.8), 0.09, 0.06, 0.05, color="white")
    collar = ((-0.06, 0.0, 0.42), (0.01, 0.0, 0.34))
    t = norm(sub(collar[1], collar[0]))
    front = (t[2], 0.0, -t[0])                       # perpendicular to the neck, forward and down
    e.ellipsoid(add(lerp(collar[0], collar[1], 0.5), mul(norm(front), 0.19)), (0, 0, 1), 0.04, 0.04, 0.04,
                color="gold")
    # multi-segment shapes: torso, head, legs, antlers, harness
    e.stations(TORSO, "prof_body", color="fur")
    e.tube([(x, 0.0, z) for x, z, _, _ in HEAD], [w for _, _, w, _ in HEAD], [h for _, _, _, h in HEAD], color="fur")
    for p, w, h in legs:
        e.tube(p, w, h, samples=2, color="fur")
    for s_ in (-1, 1):
        root = (-0.33, s_ * 0.06, 0.84)
        beam = [add(root, (dx, s_ * dy, dz)) for dx, dy, dz in ANTLER]
        e.tube(beam, [0.85 * c for c in ANTLER_C], [0.85 * c for c in ANTLER_C], round_ends=(False, True),
               color="antler")
        for i0, offs, chords in TINES:
            path = [add(beam[i0], (dx, s_ * dy, dz)) for dx, dy, dz in offs]
            e.tube(path, [0.85 * c for c in chords], [0.85 * c for c in chords], round_ends=(False, True),
                   color="antler")
    e.tube(list(collar), [0.26, 0.27], [0.33, 0.34], color="santa_red")
    e.tube([(0.46, 0.0, 0.0), (0.56, 0.0, 0.0)], [0.495, 0.495], [0.625, 0.625], color="santa_red")
    return e


EL_REINDEER = {"A": reindeer_element("el_reindeer_a", "Reindeer, gallop pose A", "A"),
               "B": reindeer_element("el_reindeer_b", "Reindeer, gallop pose B", "B"),
               "Rudolph": reindeer_element("el_reindeer_rudolph", "Reindeer, lead edition", "A", rudolph=True)}
EL_NAV_LIGHT = m.system_element("el_nav_light_red", "Navigation light, red", "rudolph_red", mass=0.2,
                                description="Forward-facing red light. Visibility: foggy Christmas Eve.")
EL_NAV_LIGHT.ellipsoid((0.0, 0.0, 0.0), (1, 0, 0), 0.055, 0.055, 0.055)
RUDOLPH_NOSE = (-0.84, 0.0, 0.60)                     # in Rudolph's coordinates

propulsion = m.generic_system("propulsion", "Propulsion system",
                              "Nine reindeer, 9 RP in total. Thrust is transmitted to the sleigh through the "
                              "traces and the gangline.")
nav_lights = m.generic_system("navigation_lights", "Navigation lights",
                              "Required for operations in fog, see the 1939 certification basis.")


def reindeer(name, origin, variant, inner_sides):
    key = name.lower()
    rudolph = name == "Rudolph"
    el = EL_REINDEER["Rudolph" if rudolph else ("A" if variant == 0 else "B")]
    m.component(propulsion, key, name, el, origin,
                description="Lead reindeer" if rudolph else None)
    if rudolph:
        m.component(nav_lights, "rudolph_nose", "Rudolph's nose", EL_NAV_LIGHT, RUDOLPH_NOSE, parent=key)
    # traces from the belly band to the gangline (collected, see the power transmission below)
    junction = gang_point(origin[0] + JUNCTION_DX)
    for s_ in inner_sides:
        TRACES.append((f"{name}, {'left' if s_ < 0 else 'right'}", add(origin, (0.51, s_ * 0.25, -0.02)), junction))


TRACES = []
reins_target = None
for i, pair in enumerate(TEAM):
    for name, y, variant in pair:
        origin = (X0 - PAIR_DX * i, y, Z0 + CLIMB * i)
        inner = [-1, 1] if y == 0 else [-1 if y > 0 else 1]
        reindeer(name, origin, variant, inner)
        if name == "Rudolph":
            reins_target = add(origin, (-0.58, 0.11, 0.66))

# The lines are cylinders in two more systems: traces and gangline transmit the thrust,
# the reins are the flight controls (direct mechanical link, no fly-by-wire).
power = m.system_element("el_power_transmission", "Traces and gangline", "leather",
                         description="Leather lines between the belly bands and the gangline, the gangline itself "
                                     "and the hitch ring at the sleigh.")
for label, start, end in TRACES:
    power.cylinder(start, end, 0.015)
power.cylinder(HITCH, GANG_END, 0.02)
power.ellipsoid(HITCH, (1, 0, 0), 0.06, 0.06, 0.06, color="gold")
m.component(m.generic_system("power_transmission", "Power transmission",
                             "Transmits 9 RP from the reindeer to the sleigh. Maintenance: waxed once a year."),
            "traces_and_gangline", "Traces and gangline", power, (0.0, 0.0, 0.0), parent=SLEIGH)

reins = m.system_element("el_reins", "Reins", "leather",
                         description="Two leather reins from Santa's mittens to Rudolph's bridle.")
for s_ in (1, -1):
    reins.cylinder((HAND[0] - 0.06, s_ * (HAND[1] - 0.02), HAND[2]), (reins_target[0], s_ * reins_target[1], reins_target[2]),
                   0.011)
m.component(m.generic_system("flight_controls", "Flight controls",
                             "Direct mechanical link from the pilot to the lead reindeer. No fly-by-wire, "
                             "no autopilot; Rudolph knows the way anyway."),
            "reins", "Reins", reins, (0.0, 0.0, 0.0), parent=SLEIGH)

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
# plus what the viewer shows when a part is clicked, and the group it moves with
# (each reindeer bobs on its own; Rudolph's nose moves with Rudolph)
parts = {}
for uid, kind, name, color, info in m.components:
    el = info.get("element")
    parts[uid] = {"name": name, "kind": kind, "where": info["where"],
                  "description": info.get("description"),
                  ("colors" if isinstance(color, list) else "color"): color,
                  "group": "rudolph" if uid == "rudolph_nose" else (uid if el in EL_REINDEER.values() else "sleigh")}
    if el:
        parts[uid]["element"] = {"uid": el.uid, "name": el.name, "tag": el.el.tag, "description": el.description}
with open(os.path.join(HERE, "..", "web", "src", "parts.json"), "w") as fh:
    json.dump(parts, fh, indent=1)

# TiGLCreator script that draws the complete dataset, one colour per component.
# drawConfiguration() would only show fuselages and wings, not the decks, tank and systems.
RGB = {"sleigh_red": (165, 15, 38), "gold": (217, 169, 58), "santa_red": (207, 32, 39), "sack": (155, 116, 72),
       "gift_green": (29, 122, 59), "gift_blue": (34, 82, 163), "gift_purple": (106, 60, 158), "fur": (139, 90, 50),
       "leather": (90, 52, 26), "rudolph_red": (230, 0, 0)}
uid_colors = []
for uid, kind, name, color, _ in m.components:
    key = color if isinstance(color, str) else next(
        e.color for e in m.system_elements + sum(m.deck_elements.values(), []) if e.colors == color)
    uid_colors.append(f'    ["{uid}", {list(RGB.get(key, (200, 200, 200)))}],   // {name}')
with open(os.path.join(HERE, "tiglcreator_view.js"), "w") as fh:
    fh.write(f"""// Draws the complete Santa's sleigh in TiGLCreator, every component in its own colour.
// Generated by scripts/build_sleigh.py, do not edit.
//
//   tiglcreator --filename cpacs/santa_sleigh.xml --script scripts/tiglcreator_view.js
//
// or open the dataset first and then this script (File > Open Script).
// drawConfiguration() would show only the fuselages and wings; decks, the present tank
// and the generic systems (reindeer, navigation light) have to be drawn by uID.

var PARTS = [
{chr(10).join(uid_colors)}
];

var doc = app.getDocument();
app.scene.deleteAllObjects();
for (var i = 0; i < PARTS.length; i++) {{
    var uid = PARTS[i][0], rgb = PARTS[i][1];
    try {{
        doc.drawComponentByUID(uid);            // also draws the mirrored side
        app.scene.selectShape(uid);
        app.scene.setObjectsColorRGB(rgb[0], rgb[1], rgb[2]);
    }}
    catch (e) {{
        print("Could not draw " + uid + ": " + e);
    }}
}}
app.viewer.fitAll();
print("Merry Christmas! Drew " + PARTS.length + " components.");
""")

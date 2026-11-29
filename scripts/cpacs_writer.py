"""Small CPACS writer: fuselage-type bodies (tubes, ellipsoids, boxes, stations
along x) and wings (sticks along a path) built from sections with explicit
transformations.

Conventions (CPACS, checked against the cpacs skill references):
- transformation applied as T * Rx * Ry * Rz * S, angles in degrees
- fuselage profiles lie in the y-z plane, normal +x; wing airfoils in the x-z
  plane, normal +y (span)
- a component with parentUID is placed relative to the parent's translation
  (rotation/scaling of the parent are not inherited)
"""
import math
import xml.etree.ElementTree as ET

SCHEMA_LOCATION = "https://www.cpacs.de/schema/v3_5_1/cpacs_schema.xsd"

# ---------------------------------------------------------------- vector math


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def mul(a, s):
    return tuple(x * s for x in a)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    n = math.sqrt(dot(a, a))
    if n < 1e-12:
        raise ValueError("zero vector")
    return mul(a, 1.0 / n)


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def frame(normal, up_hint=(0.0, 1.0, 0.0)):
    """Orthonormal frame (n, u, v) with n = normal, u = up_hint made orthogonal
    to n, v = n x u. Used as columns of a rotation matrix."""
    n = norm(normal)
    u = sub(up_hint, mul(n, dot(up_hint, n)))
    if math.sqrt(dot(u, u)) < 1e-6:          # hint parallel to normal
        alt = (0.0, 0.0, 1.0) if abs(n[2]) < 0.9 else (1.0, 0.0, 0.0)
        u = sub(alt, mul(n, dot(alt, n)))
    u = norm(u)
    v = cross(n, u)
    return n, u, v


def columns(c0, c1, c2):
    return [[c0[i], c1[i], c2[i]] for i in range(3)]


def euler_xyz(m):
    """Angles (a, b, c) in degrees with m = Rx(a) * Ry(b) * Rz(c)."""
    b = math.asin(max(-1.0, min(1.0, m[0][2])))
    if abs(m[0][2]) < 0.999999:
        c = math.atan2(-m[0][1], m[0][0])
        a = math.atan2(-m[1][2], m[2][2])
    else:                                     # gimbal lock: put everything in a
        c = 0.0
        a = math.atan2(m[2][1], m[1][1])
    def norm_angle(x):          # (-180, 180], so that +-180 does not depend on rounding
        d = math.degrees(x)
        return 180.0 if d <= -180.0 + 1e-7 else d
    return tuple(norm_angle(x) for x in (a, b, c))


def rot_matrix(angles):
    a, b, c = (math.radians(x) for x in angles)
    rx = [[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]
    ry = [[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]
    rz = [[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]

    def mm(p, q):
        return [[sum(p[i][k] * q[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mm(rx, mm(ry, rz))


def check_euler(m, angles):
    r = rot_matrix(angles)
    err = max(abs(r[i][j] - m[i][j]) for i in range(3) for j in range(3))
    assert err < 1e-9, f"euler decomposition failed ({err})"


def catmull_rom(points, samples_per_span=4):
    """Dense points through the given control points (centripetal-free, uniform)."""
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(samples_per_span):
            t = k / samples_per_span
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2
                                    + (-a + 3 * b - 3 * c + d) * t3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(points[-1])
    return out


def tangents(points):
    out = []
    for i in range(len(points)):
        a = points[max(i - 1, 0)]
        b = points[min(i + 1, len(points) - 1)]
        out.append(norm(sub(b, a)))
    return out


def naca4_points(code, points_per_side):
    """NACA 4-digit airfoil, chord 0..1, closed trailing edge, CPACS order:
    trailing edge -> lower side -> leading edge -> upper side -> trailing edge."""
    m, p, t = int(code[0]) / 100.0, int(code[1]) / 10.0, int(code[2:]) / 100.0
    n = points_per_side
    xs = [0.5 * (1 - math.cos(math.pi * i / n)) for i in range(n + 1)]  # cosine spacing, LE .. TE

    def thickness(x):  # coefficient -0.1036: closed trailing edge
        return 5 * t * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)

    def camber(x):
        if m == 0 or p == 0:
            return 0.0, 0.0
        if x < p:
            return m / p ** 2 * (2 * p * x - x * x), 2 * m / p ** 2 * (p - x)
        return m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * x - x * x), 2 * m / (1 - p) ** 2 * (p - x)

    upper, lower = [], []
    for x in xs:
        yc, slope = camber(x)
        theta, yt = math.atan(slope), thickness(x)
        upper.append((x - yt * math.sin(theta), yc + yt * math.cos(theta)))
        lower.append((x + yt * math.sin(theta), yc - yt * math.cos(theta)))
    ordered = list(reversed(lower)) + upper[1:]
    ordered[0] = ordered[-1] = (1.0, 0.0)
    return ordered


def tube_sections(path, widths, heights, up=(0.0, 1.0, 0.0), samples=1, round_ends=(False, False)):
    """Sections of a body along a 3D path: each profile is turned
    perpendicular to the path, its width axis follows `up`."""
    if samples > 1:
        pts = catmull_rom(path, samples)
        ws = [p[0] for p in catmull_rom([(w,) for w in widths], samples)]
        hs = [p[0] for p in catmull_rom([(h,) for h in heights], samples)]
    else:
        pts, ws, hs = list(path), list(widths), list(heights)
    tans = tangents(pts)
    if round_ends[0]:   # small dome in front of the first station
        r = 0.5 * min(ws[0], hs[0])
        pts = [sub(pts[0], mul(tans[0], 0.75 * r)), sub(pts[0], mul(tans[0], 0.35 * r))] + pts
        ws = [0.0, 0.75 * ws[0]] + ws
        hs = [0.0, 0.75 * hs[0]] + hs
        tans = [tans[0], tans[0]] + tans
    if round_ends[1]:
        r = 0.5 * min(ws[-1], hs[-1])
        pts = pts + [add(pts[-1], mul(tans[-1], 0.35 * r)), add(pts[-1], mul(tans[-1], 0.75 * r))]
        ws = ws + [0.75 * ws[-1], 0.0]
        hs = hs + [0.75 * hs[-1], 0.0]
        tans = tans + [tans[-1], tans[-1]]
    sections = []
    for p, t, w, h in zip(pts, tans, ws, hs):
        m = columns(*frame(t, up))
        ang = euler_xyz(m)
        check_euler(m, ang)
        sections.append({"pos": p, "rot": ang, "w": w, "h": h})
    return sections


def oriented(axis, up=(0.0, 1.0, 0.0)):
    """Rotation angles that turn local x onto `axis` and local y towards `up`."""
    m = columns(*frame(axis, up))
    ang = euler_xyz(m)
    check_euler(m, ang)
    return ang


def write_sections(model, parent, uid, sections, profile):
    """<sections> of a fuselage or multi-segment shape; returns the element uIDs."""
    secs = sub_el(parent, "sections")
    element_uids = []
    for i, s in enumerate(sections):
        su = model.uid(f"{uid}_sec{i + 1}")
        sec = sub_el(secs, "section", uID=su)
        sname = s.get("name", f"station {i + 1}")
        sub_el(sec, "name", sname)
        transformation(sec, rotation=s.get("rot"), translation=s.get("pos"))
        eu = model.uid(f"{su}_el")
        el = sub_el(sub_el(sec, "elements"), "element", uID=eu)
        sub_el(el, "name", f"{sname} element")
        sub_el(el, "profileUID", s.get("profile", profile))
        transformation(el, scaling=(1.0, s["w"], s["h"]), translation=s.get("el_pos"))
        element_uids.append(eu)
    return element_uids


def write_segments(model, parent, uid, element_uids):
    segs = sub_el(parent, "segments")
    for i in range(len(element_uids) - 1):
        s = sub_el(segs, "segment", uID=model.uid(f"{uid}_seg{i + 1}"))
        sub_el(s, "name", f"segment {i + 1}")
        sub_el(s, "fromElementUID", element_uids[i])
        sub_el(s, "toElementUID", element_uids[i + 1])


class GeometryElement:
    """A predefined, reusable geometry: a system element (genericElement) or a
    deck element (seatElement, cargoContainerElement). Components and deck
    components instantiate it by reference. Coordinates are local to the element.

    Every shape gets a colour key for the viewer. TiGL builds the shapes of an
    element in the order cuboids, ..., ellipsoids, ..., multiSegmentShapes, so
    `colors` lists them in that order (one per solid of the built element)."""

    ORDER = ("cuboids", "cylinders", "ellipsoids", "multiSegmentShapes")

    def __init__(self, model, tag, uid, name, color, description=None, mass=None, extra=None):
        self.model, self.uid, self.color = model, model.uid(uid), color
        self.name, self.description = name, description
        self.el = ET.Element(tag, uID=self.uid)
        sub_el(self.el, "name", name)
        if description:
            sub_el(self.el, "description", description)
        self.geometry = sub_el(self.el, "geometry")
        if mass is not None:
            sub_el(sub_el(self.el, "mass"), "mass", fmt(mass))
        for tag_, text in (extra or []):        # extension elements, e.g. numberOfSeats
            sub_el(self.el, tag_, text)
        self._groups = {}
        self._colors = {k: [] for k in self.ORDER}

    def _group(self, key, color):
        if key not in self._groups:
            self._groups[key] = sub_el(self.geometry, key)
        self._colors[key].append(color or self.color)
        return self._groups[key]

    @property
    def colors(self):
        return [c for k in self.ORDER for c in self._colors[k]]

    def _shape(self, sections, profile, color):
        n = len(self._colors["multiSegmentShapes"]) + 1
        shape = sub_el(self._group("multiSegmentShapes", color), "multiSegmentShape")
        uid = f"{self.uid}_shape{n}"
        euids = write_sections(self.model, shape, uid, sections, profile)
        write_segments(self.model, shape, uid, euids)

    def tube(self, path, widths, heights, profile="prof_round", color=None, **kw):
        self._shape(tube_sections(path, widths, heights, **kw), profile, color)

    def stations(self, stations, profile, color=None):
        """Body along +x: stations (x, w, h, z_center, name)."""
        self._shape([{"pos": (x, 0.0, zc), "w": w, "h": h, "name": n} for x, w, h, zc, n in stations],
                    profile, color)

    def ellipsoid(self, center, axis, a, b, c, up=(0.0, 1.0, 0.0), color=None):
        """Native ellipsoid: semi-axis a along `axis`, b towards `up`, c along the third axis."""
        e = sub_el(self._group("ellipsoids", color), "ellipsoid")
        sub_el(e, "radiusX", fmt(a))
        if abs(b - a) > 1e-12:
            sub_el(e, "radiusY", fmt(b))
        if abs(c - a) > 1e-12:
            sub_el(e, "radiusZ", fmt(c))
        transformation(e, rotation=oriented(axis, up), translation=center)

    def cylinder(self, start, end, radius, color=None):
        """Native cylinder from `start` to `end` (the CPACS cylinder stands on its local z-axis)."""
        d = sub(end, start)
        n, u, v = frame(d)
        m = columns(u, v, n)                     # local z -> axis
        ang = euler_xyz(m)
        check_euler(m, ang)
        e = sub_el(self._group("cylinders", color), "cylinder")
        sub_el(e, "radius", fmt(radius))
        sub_el(e, "height", fmt(math.sqrt(dot(d, d))))
        transformation(e, rotation=ang, translation=start)

    def cuboid(self, center, size, color=None):
        """Native cuboid with its centre at `center` (the CPACS cuboid starts at its local origin)."""
        e = sub_el(self._group("cuboids", color), "cuboid")
        for tag, v in zip(("lengthX", "depthY", "heightZ"), size):
            sub_el(e, tag, fmt(v))
        transformation(e, translation=tuple(c - 0.5 * v for c, v in zip(center, size)))


# ------------------------------------------------------------------ XML layer

def fmt(v):
    if abs(v) < 5e-10:
        v = 0.0
    s = f"{v:.6f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def sub_el(parent, tag, text=None, **attrib):
    e = ET.SubElement(parent, tag, attrib)
    if text is not None:
        e.text = text
    return e


def xyz(parent, tag, v, **attrib):
    e = sub_el(parent, tag, **attrib)
    for axis, val in zip("xyz", v):
        sub_el(e, axis, fmt(val))
    return e


def transformation(parent, scaling=None, rotation=None, translation=None, ref_type=None):
    """Write a transformation; children equal to the default are left out
    (an empty <transformation/> is identity)."""
    t = sub_el(parent, "transformation")
    if scaling is not None and any(abs(s - 1.0) > 1e-12 for s in scaling):
        xyz(t, "scaling", scaling)          # always complete (x, y and z)
    if rotation is not None and any(abs(r) > 1e-9 for r in rotation):
        xyz(t, "rotation", rotation)
    if translation is not None and (ref_type or any(abs(v) > 1e-12 for v in translation)):
        attrib = {"refType": ref_type} if ref_type else {}
        xyz(t, "translation", translation, **attrib)
    return t


class Model:
    """Collects profiles, fuselages and wings and writes one CPACS dataset."""

    def __init__(self):
        self.fuselage_profiles = []   # (uid, builder(el))
        self.wing_airfoils = []
        self.fuselages = []           # Element
        self.wings = []
        self.uids = set()
        self.components = []          # (uid, kind, name, color key)
        self.system_elements = []     # GeometryElement (genericElement)
        self.deck_elements = {"seatElements": [], "cargoContainerElements": []}
        self.generic_systems = []     # Element
        self.fuel_tanks = []          # Element

    def uid(self, u):
        if u in self.uids:
            raise ValueError(f"duplicate uID {u}")
        self.uids.add(u)
        return u

    # ----------------------------------------------------------- profiles
    def super_ellipse_profile(self, uid, name, m_up=2.0, n_up=2.0, m_lo=2.0, n_lo=2.0, lower=0.5,
                              description=None):
        p = ET.Element("fuselageProfile", uID=self.uid(uid))
        sub_el(p, "name", name)
        if description:
            sub_el(p, "description", description)
        se = sub_el(sub_el(p, "standardProfile"), "superEllipse")
        sub_el(se, "mUpper", fmt(m_up))
        sub_el(se, "nUpper", fmt(n_up))
        sub_el(se, "mLower", fmt(m_lo))
        sub_el(se, "nLower", fmt(n_lo))
        sub_el(se, "lowerHeightFraction", fmt(lower))
        self.fuselage_profiles.append(p)

    def rectangle_profile(self, uid, name, corner_radius, ratio=1.0, description=None):
        p = ET.Element("fuselageProfile", uID=self.uid(uid))
        sub_el(p, "name", name)
        if description:
            sub_el(p, "description", description)
        r = sub_el(sub_el(p, "standardProfile"), "rectangle")
        sub_el(r, "cornerRadius", fmt(corner_radius))
        sub_el(r, "heightToWidthRatio", fmt(ratio))
        self.fuselage_profiles.append(p)

    def point_list_airfoil(self, uid, name, points, description=None):
        """points: (x, z) in CPACS order TE -> lower -> LE -> upper -> TE."""
        a = ET.Element("wingAirfoil", uID=self.uid(uid))
        sub_el(a, "name", name)
        if description:
            sub_el(a, "description", description)
        pl = sub_el(a, "pointList")
        sub_el(pl, "x", ";".join(fmt(p[0]) for p in points))
        sub_el(pl, "y", ";".join("0.0" for _ in points))
        sub_el(pl, "z", ";".join(fmt(p[1]) for p in points))
        self.wing_airfoils.append(a)

    # ----------------------------------------------------------- fuselages
    def _component(self, tag, uid, name, description, parent, symmetry, color):
        attrib = {"uID": self.uid(uid)}
        if symmetry:
            attrib["symmetry"] = symmetry
        c = ET.Element(tag, attrib)
        sub_el(c, "name", name)
        if description:
            sub_el(c, "description", description)
        if parent:
            sub_el(c, "parentUID", parent)
        where = {"fuselage": "fuselages / fuselage", "wing": "wings / wing"}[tag]
        if symmetry:
            where += ", mirrored (symmetry " + symmetry + ")"
        self.components.append((uid, tag, name, color, {"where": where, "description": description}))
        return c

    def _segments(self, comp, uid, element_uids):
        write_segments(self, comp, uid, element_uids)

    def fuselage_sections(self, uid, name, sections, profile, color, parent=None, origin=(0, 0, 0),
                          symmetry=None, description=None):
        """Generic body. sections: list of dicts with
        pos (section translation), rot (section rotation angles), w, h (element
        scaling y/z for a unit profile), name (optional)."""
        comp = self._component("fuselage", uid, name, description, parent, symmetry, color)
        transformation(comp, translation=origin, ref_type="absLocal" if parent else None)
        element_uids = write_sections(self, comp, uid, sections, profile)
        self._segments(comp, uid, element_uids)
        self.fuselages.append(comp)
        return comp

    def fuselage_stations(self, uid, name, stations, profile, color, parent=None, origin=(0, 0, 0),
                          symmetry=None, description=None):
        """Body along +x placed with positionings (sweepAngle 90).
        stations: list of (x, w, h, z_center, name)."""
        comp = self._component("fuselage", uid, name, description, parent, symmetry, color)
        transformation(comp, translation=origin, ref_type="absLocal" if parent else None)
        secs = sub_el(comp, "sections")
        poss = ET.Element("positionings")
        element_uids, prev, prev_x = [], None, 0.0
        for i, (x, w, h, zc, sname) in enumerate(stations):
            su = self.uid(f"{uid}_sec{i + 1}")
            sec = sub_el(secs, "section", uID=su)
            sub_el(sec, "name", sname)
            transformation(sec)
            eu = self.uid(f"{su}_el")
            el = sub_el(sub_el(sec, "elements"), "element", uID=eu)
            sub_el(el, "name", f"{sname} element")
            sub_el(el, "profileUID", profile)
            transformation(el, scaling=(1.0, w, h), translation=(0.0, 0.0, zc))
            element_uids.append(eu)
            p = sub_el(poss, "positioning", uID=self.uid(f"{uid}_pos{i + 1}"))
            sub_el(p, "name", f"{sname} station")
            sub_el(p, "length", fmt(x - prev_x if prev else x))
            sub_el(p, "sweepAngle", "90.0")
            sub_el(p, "dihedralAngle", "0.0")
            if prev:
                sub_el(p, "fromSectionUID", prev)
            sub_el(p, "toSectionUID", su)
            prev, prev_x = su, x
        comp.append(poss)
        self._segments(comp, uid, element_uids)
        self.fuselages.append(comp)
        return comp

    def tube(self, uid, name, path, widths, heights, color, profile="prof_round", parent=None,
             symmetry=None, description=None, up=(0.0, 1.0, 0.0), samples=1, round_ends=(False, False)):
        """Fuselage along a 3D path (see tube_sections)."""
        sections = tube_sections(path, widths, heights, up, samples, round_ends)
        return self.fuselage_sections(uid, name, sections, profile, color, parent=parent,
                                      symmetry=symmetry, description=description)

    def ellipsoid(self, uid, name, center, axis, a, b, c, color, parent=None, symmetry=None,
                  description=None, up=(0.0, 1.0, 0.0), n=8, profile="prof_round"):
        """Ellipsoid with semi-axis a along `axis`, b along `up`, c along the third axis."""
        n_axis, u, v = frame(axis, up)
        m = columns(n_axis, u, v)
        ang = euler_xyz(m)
        check_euler(m, ang)
        sections = []
        for i in range(n + 1):
            phi = math.pi * i / n
            s = math.sin(phi) if 0 < i < n else 0.0
            pos = add(center, mul(n_axis, -a * math.cos(phi)))
            sections.append({"pos": pos, "rot": ang, "w": 2 * b * s, "h": 2 * c * s})
        return self.fuselage_sections(uid, name, sections, profile, color, parent=parent,
                                      symmetry=symmetry, description=description)

    def box(self, uid, name, center, size, color, parent=None, symmetry=None, description=None,
            profile="prof_box"):
        """Axis-aligned box: two equal rectangle profiles (ruled loft = prism)."""
        lx, ly, lz = size
        sections = [{"pos": (center[0] - lx / 2, center[1], center[2]), "w": ly, "h": lz, "name": "front face"},
                    {"pos": (center[0] + lx / 2, center[1], center[2]), "w": ly, "h": lz, "name": "rear face"}]
        return self.fuselage_sections(uid, name, sections, profile, color, parent=parent,
                                      symmetry=symmetry, description=description)

    # ----------------------------------------------------------- wings
    def stick_wing(self, uid, name, origin, path, chords, airfoil, color, parent=None, symmetry=None,
                   description=None, chord_dir=(1.0, 0.0, 0.0), span_dir=(0.0, 0.0, 1.0)):
        """Wing along a curved path (global offsets from `origin`). The wing
        coordinate system is turned so that its span (y) points along
        span_dir and its chord (x) along chord_dir; each section is turned
        perpendicular to the path, the airfoil is centred on the path."""
        sd = norm(span_dir)
        cd = norm(sub(chord_dir, mul(sd, dot(chord_dir, sd))))
        td = cross(cd, sd)                               # wing z (thickness)
        mw = columns(cd, sd, td)
        wang = euler_xyz(mw)
        check_euler(mw, wang)
        local = [(dot(p, cd), dot(p, sd), dot(p, td)) for p in path]   # M^T p
        comp = self._component("wing", uid, name, description, parent, symmetry, color)
        transformation(comp, rotation=wang, translation=origin, ref_type="absLocal" if parent else None)
        secs = sub_el(comp, "sections")
        element_uids = []
        for i, (p, t, c) in enumerate(zip(local, tangents(local), chords)):
            # section frame: y -> path tangent, x -> chord as close to wing x as possible
            xs = sub((1.0, 0.0, 0.0), mul(t, dot((1.0, 0.0, 0.0), t)))
            xs = norm(xs)
            zs = cross(xs, t)
            ms = columns(xs, t, zs)
            sang = euler_xyz(ms)
            check_euler(ms, sang)
            su = self.uid(f"{uid}_sec{i + 1}")
            sec = sub_el(secs, "section", uID=su)
            sub_el(sec, "name", f"station {i + 1}")
            transformation(sec, rotation=sang, translation=p)
            eu = self.uid(f"{su}_el")
            el = sub_el(sub_el(sec, "elements"), "element", uID=eu)
            sub_el(el, "name", f"station {i + 1} element")
            sub_el(el, "airfoilUID", airfoil)
            transformation(el, scaling=(c, 1.0, c), translation=(-0.5 * c, 0.0, 0.0))
            element_uids.append(eu)
        self._segments(comp, uid, element_uids)
        self.wings.append(comp)
        return comp

    # ----------------------------------------------------------- systems
    def system_element(self, uid, name, color, description=None, mass=None):
        e = GeometryElement(self, "genericElement", uid, name, color, description, mass)
        self.system_elements.append(e)
        return e

    def seat_element(self, uid, name, color, seats, description=None, mass=None):
        e = GeometryElement(self, "seatElement", uid, name, color, description, mass,
                            extra=[("numberOfSeats", str(seats))])
        self.deck_elements["seatElements"].append(e)
        return e

    def cargo_container_element(self, uid, name, color, description=None, mass=None):
        e = GeometryElement(self, "cargoContainerElement", uid, name, color, description, mass)
        self.deck_elements["cargoContainerElements"].append(e)
        return e

    def deck(self, fuselage, uid, name, deck_type, translation=(0.0, 0.0, 0.0), description=None):
        """Deck inside a fuselage; its components are placed relative to it."""
        decks = fuselage.find("decks")
        if decks is None:
            decks = sub_el(fuselage, "decks")
        d = sub_el(decks, "deck", uID=self.uid(uid))
        sub_el(d, "name", name)
        if description:
            sub_el(d, "description", description)
        transformation(d, translation=translation)
        sub_el(d, "deckType", deck_type)
        return d

    def deck_component(self, deck, uid, name, element, translation, rotation=None, description=None):
        container, tag = {"seatElement": ("seatModules", "seatModule"),
                          "cargoContainerElement": ("cargoContainers", "cargoContainer")}[element.el.tag]
        cont = deck.find(container)
        if cont is None:
            cont = sub_el(deck, container)
        c = sub_el(cont, tag, uID=self.uid(uid))
        sub_el(c, "name", name)
        if description:
            sub_el(c, "description", description)
        sub_el(c, "deckElementUID", element.uid)
        transformation(c, rotation=rotation, translation=translation)
        self.components.append((uid, tag, name, element.colors, {
            "where": f'deck "{deck.findtext("name")}" ({deck.findtext("deckType")}) / {container} / {tag}',
            "description": description, "element": element}))
        return c

    def fuel_tank(self, uid, name, vessels, parent=None, description=None):
        """vessels: list of (uid, name, sections, profile, color)."""
        t = ET.Element("fuelTank", uID=self.uid(uid))
        sub_el(t, "name", name)
        if description:
            sub_el(t, "description", description)
        if parent:
            sub_el(t, "parentUID", parent)
        transformation(t)
        vs = sub_el(t, "vessels")
        for vuid, vname, sections, profile, color in vessels:
            v = sub_el(vs, "vessel", uID=self.uid(vuid))
            sub_el(v, "name", vname)
            transformation(v)
            euids = write_sections(self, v, vuid, sections, profile)
            write_segments(self, v, vuid, euids)
            self.components.append((vuid, "vessel", vname, color, {
                "where": f'fuelTanks / fuelTank "{name}" / vessels / vessel', "description": description}))
        self.fuel_tanks.append(t)
        return t

    def generic_system(self, uid, name, description=None):
        g = ET.Element("genericSystem", uID=self.uid(uid))
        sub_el(g, "name", name)
        if description:
            sub_el(g, "description", description)
        sub_el(g, "components")
        self.generic_systems.append(g)
        return g

    def component(self, system, uid, name, element, translation, rotation=None, parent=None, description=None):
        """Instance of a system element, placed by a rigid transformation."""
        c = sub_el(system.find("components"), "component", uID=self.uid(uid))
        sub_el(c, "name", name)
        if description:
            sub_el(c, "description", description)
        sub_el(c, "systemElementUID", element.uid)
        if parent:
            sub_el(c, "parentUID", parent)
        transformation(c, rotation=rotation, translation=translation)
        self.components.append((uid, "component", name, element.colors, {
            "where": f'genericSystem "{system.findtext("name")}" / components / component'
                     + (f" (parentUID {parent})" if parent else ""),
            "description": description or system.findtext("description"), "element": element}))
        return c

    # ----------------------------------------------------------- output
    def write(self, path, header, model_uid, model_name, model_description, global_el=None):
        root = ET.Element("cpacs", {"xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
                                    "xsi:noNamespaceSchemaLocation": SCHEMA_LOCATION})
        root.append(header)
        vehicles = sub_el(root, "vehicles")
        model = sub_el(sub_el(vehicles, "aircraft"), "model", uID=self.uid(model_uid))
        sub_el(model, "name", model_name)
        sub_el(model, "description", model_description)
        if self.fuselages:
            f = sub_el(model, "fuselages")
            f.extend(self.fuselages)
        if self.wings:
            w = sub_el(model, "wings")
            w.extend(self.wings)
        if self.fuel_tanks:
            sub_el(model, "fuelTanks").extend(self.fuel_tanks)
        if self.generic_systems:
            sub_el(sub_el(model, "systems"), "genericSystems").extend(self.generic_systems)
        if global_el is not None:
            model.append(global_el)
        profiles = sub_el(vehicles, "profiles")
        if self.fuselage_profiles:
            sub_el(profiles, "fuselageProfiles").extend(self.fuselage_profiles)
        if self.wing_airfoils:
            sub_el(profiles, "wingAirfoils").extend(self.wing_airfoils)
        if any(self.deck_elements.values()):
            de = sub_el(vehicles, "deckElements")
            for key, elements in self.deck_elements.items():
                if elements:
                    sub_el(de, key).extend(e.el for e in elements)
        if self.system_elements:
            sub_el(sub_el(vehicles, "systemElements"), "genericElements").extend(e.el for e in self.system_elements)
        ET.indent(root, space="    ")
        with open(path, "wb") as fh:
            fh.write(b'<?xml version="1.0" encoding="UTF-8"?>\n')
            fh.write(ET.tostring(root, encoding="utf-8"))
            fh.write(b"\n")

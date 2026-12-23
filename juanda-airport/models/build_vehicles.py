"""
build_vehicles.py  (Blender 5.2, headless)  ->  vehicles.glb

    blender --background --factory-startup --python build_vehicles.py

Road cars, buses, ramp equipment and landside props for the Juanda scene. Objects that share a
name with airport_life.glb / gse_props.glb replace those older box models in scene.js.
Front faces -Y in Blender (+Z in glTF), wheels touch z = 0, 1 unit = 1 m.
"""
import math
import os

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
GLB_OUT = os.path.join(HERE, "vehicles.glb")
RENDER_DIR = os.path.join(HERE, "renders_life")
os.makedirs(RENDER_DIR, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

# name: (rgb, roughness, metallic, emission strength)
MATS = {
    "Paint_White": ((0.80, 0.81, 0.82), 0.28, 0.0, 0), "Paint_Silver": ((0.42, 0.44, 0.46), 0.30, 0.55, 0),
    "Paint_Dark": ((0.025, 0.028, 0.033), 0.24, 0.2, 0), "Paint_Taxi": ((0.05, 0.22, 0.52), 0.26, 0.1, 0),
    "Paint_Yellow": ((0.80, 0.47, 0.03), 0.36, 0.0, 0), "Paint_Red": ((0.45, 0.02, 0.02), 0.28, 0.0, 0),
    "Paint_Teal": ((0.01, 0.23, 0.30), 0.32, 0.0, 0), "Paint_Blue": ((0.02, 0.08, 0.30), 0.32, 0.0, 0),
    "Glass": ((0.012, 0.017, 0.022), 0.06, 0.0, 0), "Trim": ((0.022, 0.022, 0.024), 0.65, 0.0, 0),
    "Tire": ((0.018, 0.018, 0.019), 0.9, 0.0, 0), "Rim": ((0.50, 0.52, 0.54), 0.30, 0.85, 0),
    "Steel": ((0.26, 0.28, 0.30), 0.45, 0.7, 0), "Alu": ((0.55, 0.57, 0.59), 0.42, 0.6, 0),
    "Lamp": ((0.85, 0.87, 0.88), 0.10, 0.1, 0), "TailLamp": ((0.38, 0.008, 0.008), 0.18, 0.0, 0.25),
    "Indicator": ((0.75, 0.22, 0.01), 0.2, 0.0, 0), "Plate": ((0.75, 0.75, 0.72), 0.5, 0.0, 0),
    "Display": ((1.0, 0.40, 0.02), 0.4, 0.0, 1.6),  # steady; Mat_Amber_Beacon blinks in scene.js
    "Mat_Amber_Beacon": ((1.0, 0.40, 0.01), 0.2, 0.0, 4.0), "Belt": ((0.02, 0.02, 0.022), 0.9, 0.0, 0),
    "Curtain": ((0.03, 0.10, 0.24), 0.8, 0.0, 0), "Bag_Black": ((0.03, 0.03, 0.035), 0.6, 0.0, 0),
    "Bag_Red": ((0.38, 0.03, 0.04), 0.5, 0.0, 0), "Bag_Grey": ((0.20, 0.21, 0.23), 0.5, 0.0, 0),
    "Skin": ((0.42, 0.24, 0.15), 0.6, 0.0, 0), "Jacket": ((0.03, 0.20, 0.07), 0.8, 0.0, 0),
    "Pants": ((0.03, 0.035, 0.05), 0.85, 0.0, 0), "Concrete": ((0.48, 0.47, 0.44), 0.9, 0.0, 0),
    "Seat": ((0.05, 0.05, 0.055), 0.7, 0.0, 0),
}


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    rgb, rough, metal, emit = MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def lerp(a, b, t):
    return a + (b - a) * t


class Part:
    """One exported mesh, assembled from closed pieces so face normals are always well defined."""

    def __init__(self, name):
        self.name, self.bm, self.slots = name, bmesh.new(), []

    def slot(self, mat):
        if mat not in self.slots:
            self.slots.append(mat)
        return self.slots.index(mat)

    def paint(self, faces, mat):
        i = self.slot(mat)
        for f in faces:
            f.material_index = i

    def box(self, c, s, mat, rot=(0, 0, 0), bevel=0.0):
        mtx = Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1))
        old = set(self.bm.faces)
        vs = bmesh.ops.create_cube(self.bm, size=1, matrix=mtx)["verts"]
        if bevel:
            es = list({e for v in vs for e in v.link_edges})
            bmesh.ops.bevel(self.bm, geom=es, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
        self.paint([f for f in self.bm.faces if f not in old], mat)

    def cyl(self, a, b, r, mat, seg=10, r2=None):
        a, b = Vector(a), Vector(b)
        q = (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
        old = set(self.bm.faces)
        bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2,
                              depth=(b - a).length, matrix=Matrix.Translation((a + b) / 2) @ q)
        self.paint([f for f in self.bm.faces if f not in old], mat)

    def ball(self, c, s, mat, seg=12):
        old = set(self.bm.faces)
        bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=seg * 2 // 3, radius=1,
                                  matrix=Matrix.Translation(c) @ Matrix.Diagonal((*s, 1)))
        self.paint([f for f in self.bm.faces if f not in old], mat)

    def loft(self, rings, mat):
        vr = [[self.bm.verts.new(p) for p in r] for r in rings]
        n, faces = len(vr[0]), []
        for a, b in zip(vr, vr[1:]):
            faces += [self.bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
        faces += [self.bm.faces.new(vr[0][::-1]), self.bm.faces.new(vr[-1])]
        self.paint(faces, mat)

    def slab(self, quad, thick, mat):
        """Quad extruded along its own normal: pillars, seams and window frames."""
        q = [Vector(p) for p in quad]
        n = (q[1] - q[0]).cross(q[3] - q[0]).normalized() * thick
        self.loft([[p - n for p in q], [p + n for p in q]], mat)

    def wheel(self, side, y, r, w, x, rim="Rim", spokes=5):
        """side = +1/-1. x is the outer face of the tyre."""
        def lathe(profile, mat, seg=22):
            rings = []
            for rad, off in profile:
                rings.append([(side * (x - off), y + math.cos(k / seg * math.tau) * rad,
                               r + math.sin(k / seg * math.tau) * rad) for k in range(seg)])
            self.loft(rings, mat)
        lathe([(r * 0.64, 0.03), (r * 0.70, 0.0), (r * 0.93, 0.0), (r, 0.03), (r, w - 0.03), (r * 0.9, w)], "Tire")
        lathe([(r * 0.66, 0.012), (r * 0.60, 0.012), (r * 0.58, 0.05), (r * 0.58, 0.07)], rim)
        lathe([(r * 0.58, 0.055), (r * 0.58, 0.075)], "Trim")
        for k in range(spokes):
            a = k / spokes * math.tau + 0.3
            mid = r * 0.33
            self.box((side * (x - 0.035), y + math.cos(a) * mid, r + math.sin(a) * mid),
                     (0.035, r * 0.60, r * 0.17), rim, rot=(a, 0, 0))
        self.cyl((side * (x - 0.06), y, r), (side * (x - 0.012), y, r), r * 0.15, rim, 8)

    def cut_wheels(self, axles, r):
        """Carve wheel arches out of whatever is in the mesh so far."""
        def to_obj(bm, nm):
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = bpy.data.meshes.new(nm)
            bm.to_mesh(me)
            ob = bpy.data.objects.new(nm, me)
            bpy.context.scene.collection.objects.link(ob)
            return ob
        body = to_obj(self.bm, "tmp_body")
        for y, z in axles:
            cb = bmesh.new()
            bmesh.ops.create_cone(cb, cap_ends=True, segments=28, radius1=r, radius2=r, depth=6,
                                  matrix=Matrix.Translation((0, y, z)) @ Euler((0, math.pi / 2, 0)).to_matrix().to_4x4())
            cutter = to_obj(cb, "tmp_cut")
            cb.free()
            mod = body.modifiers.new("cut", "BOOLEAN")
            mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cutter
        dg = bpy.context.evaluated_depsgraph_get()
        self.bm.free()
        self.bm = bmesh.new()
        self.bm.from_mesh(body.evaluated_get(dg).to_mesh())
        well = self.slot("Trim")
        for f in self.bm.faces:
            c = f.calc_center_median()
            if any(math.hypot(c.y - y, c.z - z) < r * 1.002 for y, z in axles):
                f.material_index = well
        for ob in [o for o in bpy.data.objects if o.name.startswith("tmp_")]:
            bpy.data.objects.remove(ob)

    def finish(self, angle=32):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        for f in self.bm.faces:
            f.smooth = True
        sharp = [e for e in self.bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle)]
        bmesh.ops.split_edges(self.bm, edges=sharp)
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for s in self.slots:
            me.materials.append(material(s))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# ----------------------------------------------------------------------------- road cars
def body_ring(y, h, zb, zt, crown=0.02):
    d = zt - zb
    half = [(0.80 * h, zb), (0.95 * h, zb + 0.05), (0.985 * h, zb + 0.16 * d), (h, zb + 0.45 * d),
            (0.985 * h, zb + 0.74 * d), (0.955 * h, zt - 0.045), (0.90 * h, zt), (0.45 * h, zt + crown)]
    return [(x, y, z) for x, z in half] + [(-x, y, z) for x, z in reversed(half)]


def cabin(p, h, belt, roof, yb0, yt0, yt1, yb1, paint, pillars, roof_mat=None, wb=0.90, wt=0.735):
    """Dark glass volume with painted roof and pillars laid over it. pillars = (y_bottom, y_top, width)."""
    wb, wt = wb * h, wt * h
    zb, zt = belt - 0.03, roof - 0.05
    p.loft([[(-wb, yb0, zb), (wb, yb0, zb), (wb, yb1, zb), (-wb, yb1, zb)],
            [(-wt, yt0, zt), (wt, yt0, zt), (wt, yt1, zt), (-wt, yt1, zt)]], "Glass")
    rings = []
    n = 8
    for i in range(n + 1):
        u = i / n
        y = lerp(yt0 - 0.05, yt1 + 0.05, u)
        edge = max(0.0, abs(u - 0.5) * 2 - 0.6) / 0.4
        z = roof - 0.045 * edge ** 2
        w = wt + 0.03 - 0.05 * edge ** 2
        rings.append([(-w, y, z - 0.075), (-w, y, z - 0.04), (-w * 0.9, y, z - 0.008), (-w * 0.45, y, z + 0.012),
                      (w * 0.45, y, z + 0.012), (w * 0.9, y, z - 0.008), (w, y, z - 0.04), (w, y, z - 0.075)])
    p.loft(rings, roof_mat or paint)
    for s in (-1, 1):
        def side(y, v):
            return (s * lerp(wb, wt, v), y, lerp(zb, zt, v))
        for a, b, w, m in pillars:
            p.slab([side(a - w / 2, 0), side(a + w / 2, 0), side(b + w / 2, 1), side(b - w / 2, 1)], 0.014, m)
        for a0, a1, t0, t1 in ((yb0, yb0 + 0.10, yt0, yt0 + 0.08), (yb1 - 0.16, yb1, yt1 - 0.12, yt1)):
            p.slab([side(a0, 0), side(a1, 0), side(t1, 1), side(t0, 1)], 0.014, paint)
        p.slab([side(yb0, 0), side(yb1, 0), side(yb1, 0.10), side(yb0, 0.10)], 0.012, "Trim")
        for yb, yt, k in ((yb0, yt0, 0.07), (yb1, yt1, 0.08)):
            p.slab([(s * wb, yb, zb), (s * (wb - k), yb, zb), (s * (wt - k), yt, zt), (s * wt, yt, zt)], 0.014, paint)


def car(name, L, W, roof, paint, hood, belt, cowl, yt0, yt1, yb1, pillars, deck=None, r=0.32, axles=None,
        clear=0.19, tail="tall", roof_mat=None, rails=False, cladding=False, finish=True, rim="Rim"):
    p = Part(name)
    h, F, R = W / 2, -L / 2, L / 2
    deck = deck or belt
    axles = axles or (F + 0.83, R - 0.80)
    st = [(F, 0.66, clear + 0.16, hood - 0.26), (F + 0.05, 0.80, clear + 0.07, hood - 0.16),
          (F + 0.16, 0.91, clear + 0.02, hood - 0.07), (F + 0.38, 0.97, clear, hood),
          (lerp(F, cowl, 0.65), 0.995, clear, lerp(hood, belt, 0.55)), (cowl, 1.0, clear, belt - 0.01),
          (0.0, 1.0, clear, belt), (R * 0.55, 1.0, clear, belt), (R - 0.42, 0.985, clear, deck),
          (R - 0.17, 0.95, clear + 0.03, deck - 0.01), (R - 0.05, 0.89, clear + 0.09, deck - 0.06),
          (R, 0.78, clear + 0.18, deck - 0.16)]
    p.loft([body_ring(y, h * k, a, b) for y, k, a, b in st], paint)
    p.cut_wheels([(y, r) for y in axles], r + 0.065)
    p.box((0, 0, clear + 0.12), (W * 0.62, L * 0.86, 0.24), "Trim")
    cabin(p, h, belt, roof, cowl, yt0, yt1, yb1, paint, pillars, roof_mat)
    # nose: grille, lower intake, wrap-round lamps, plate
    p.box((0, F + 0.045, hood - 0.20), (W * 0.46, 0.10, 0.12), "Trim", bevel=0.02)
    p.box((0, F + 0.03, hood - 0.185), (W * 0.40, 0.10, 0.018), "Rim")
    p.box((0, F + 0.05, clear + 0.17), (W * 0.60, 0.12, 0.13), "Trim", bevel=0.025)
    p.box((0, F - 0.012, clear + 0.27), (0.42, 0.02, 0.12), "Plate")
    for s in (-1, 1):
        p.box((s * h * 0.745, F + 0.115, hood - 0.165), (0.38, 0.13, 0.13), "Lamp", rot=(0.12, 0, s * 0.42), bevel=0.03)
        p.box((s * h * 0.70, F + 0.085, clear + 0.20), (0.13, 0.08, 0.08), "Lamp", rot=(0, 0, s * 0.3), bevel=0.02)
        # tail
        if tail == "tall":
            p.box((s * h * 0.86, R - 0.085, deck - 0.10), (0.17, 0.14, 0.40), "TailLamp", rot=(0.10, 0, -s * 0.35), bevel=0.035)
        else:
            p.box((s * h * 0.73, R - 0.075, deck - 0.17), (0.40, 0.13, 0.15), "TailLamp", rot=(0, 0, -s * 0.36), bevel=0.03)
        # doors: shut lines, handles, sill, mirror
        d0, d1, d2 = cowl + 0.22, lerp(cowl, yb1, 0.44), axles[1] - 0.36
        for y in (d0, d1, d2):
            p.box((s * h * 0.992, y, lerp(clear, belt, 0.56)), (0.02, 0.012, (belt - clear) * 0.70), "Trim")
        for y in (d1 - 0.18, d2 - 0.14):
            p.box((s * h * 1.0, y, belt - 0.14), (0.045, 0.17, 0.028), "Rim" if paint != "Paint_Dark" else "Trim", bevel=0.008)
        p.box((s * h * 0.965, (axles[0] + axles[1]) / 2, clear + 0.055), (0.09, axles[1] - axles[0] - 2 * r - 0.16, 0.13), "Trim")
        p.box((s * (h + 0.09), cowl + 0.42, belt + 0.07), (0.20, 0.11, 0.14), paint, rot=(0, 0, s * 0.2), bevel=0.04)
        if rails:
            p.cyl((s * h * 0.66, yt0 + 0.2, roof + 0.045), (s * h * 0.66, yt1 - 0.15, roof + 0.045), 0.02, "Trim", 6)
        if cladding:
            for y in axles:
                for k in range(9):
                    a0, a1 = k / 9 * math.pi, (k + 1) / 9 * math.pi
                    q = [(s * (h + 0.012), y + math.cos(a) * rr, r + math.sin(a) * rr)
                         for a, rr in ((a0, r + 0.06), (a1, r + 0.06), (a1, r + 0.13), (a0, r + 0.13))]
                    p.slab(q, 0.02, "Trim")
        for y in axles:
            p.wheel(s, y, r, 0.21, h - 0.012, rim)
    p.box((0, R - 0.02, clear + 0.17), (W * 0.62, 0.10, 0.16), "Trim", bevel=0.03)
    p.box((0, R - 0.005, deck - 0.27), (0.44, 0.04, 0.13), "Plate")
    p.box((0, R - 0.02, deck - 0.17), (0.60, 0.05, 0.03), "Rim")
    if tail == "tall":
        p.box((0, yt1 + 0.10, roof - 0.045), (W * 0.62, 0.20, 0.035), paint, bevel=0.012)
    return p.finish() if finish else p


def mpv(name, paint):
    return car(name, 4.40, 1.73, 1.68, paint, 0.90, 1.00, -1.33, -0.52, 1.72, 2.02,
               [(-0.02, 0.0, 0.09, "Trim"), (1.02, 1.0, 0.11, "Trim")])


def sedan_taxi(name):
    p = car(name, 4.42, 1.70, 1.47, "Paint_Taxi", 0.83, 0.94, -1.05, -0.32, 0.88, 1.52,
            [(0.12, 0.13, 0.09, "Trim")], deck=0.97, tail="wide", finish=False)
    p.box((0, 0.05, 1.56), (0.52, 0.20, 0.13), "Lamp", bevel=0.03)
    p.box((0, 0.05, 1.495), (0.60, 0.24, 0.03), "Trim")
    return p.finish()


# ----------------------------------------------------------------------------- buses and trucks
def coach_ring(y, h, zb, zt, r=0.22):
    half = [(h * 0.94, zb), (h, zb + 0.12), (h, zt - r - 0.7), (h * 0.985, zt - r), (h * 0.93, zt - r * 0.35),
            (h * 0.80, zt - 0.02), (h * 0.4, zt + 0.02)]
    return [(x, y, z) for x, z in half] + [(-x, y, z) for x, z in reversed(half)]


def bus(name, L, W, H, stripe, stripe2, apron):
    p = Part(name)
    h, F, R, zb, r = W / 2, -L / 2, L / 2, 0.30, 0.47
    ax = (F + 2.3, R - 2.9)
    p.loft([coach_ring(F, h * 0.90, zb + 0.12, H - 0.30), coach_ring(F + 0.10, h * 0.97, zb + 0.03, H - 0.10),
            coach_ring(F + 0.35, h, zb, H), coach_ring(0, h, zb, H), coach_ring(R - 0.25, h, zb, H),
            coach_ring(R - 0.05, h * 0.97, zb + 0.05, H - 0.08), coach_ring(R, h * 0.92, zb + 0.12, H - 0.22)], "Paint_White")
    p.cut_wheels([(y, r) for y in ax], r + 0.09)
    p.box((0, 0, 0.55), (W * 0.62, L * 0.9, 0.4), "Trim")
    z0, z1 = (1.15, H - 0.55)
    p.box((0, F + 0.05, (z0 + z1) / 2 + 0.02), (W * 0.86, 0.12, z1 - z0 + 0.1), "Glass", rot=(-0.045, 0, 0), bevel=0.05)
    p.box((0, F + 0.05, H - 0.38), (W * 0.62, 0.13, 0.20), "Trim", bevel=0.02)
    p.box((0, F + 0.015, H - 0.38), (W * 0.52, 0.08, 0.12), "Display")
    p.box((0, R - 0.02, H - 0.95), (W * 0.78, 0.09, 0.75), "Glass", bevel=0.05)
    p.box((0, R - 0.02, 0.95), (W * 0.60, 0.08, 0.55), "Trim", bevel=0.02)
    doors = (F + 0.95, 0.35, R - 1.35) if apron else (F + 0.95,)
    for s in (-1, 1):
        p.box((s * (h - 0.012), (F + R) / 2 + 0.1, (z0 + z1) / 2), (0.05, L - 0.75, z1 - z0), "Glass", bevel=0.02)
        n = int(L / 1.45)
        for k in range(1, n):
            p.box((s * (h + 0.003), F + 0.4 + k * (L - 0.7) / n, (z0 + z1) / 2), (0.035, 0.05, z1 - z0), "Trim")
        p.box((s * (h + 0.002), 0, 0.98), (0.02, L - 0.7, 0.13), stripe)
        p.box((s * (h + 0.002), 0, 0.84), (0.02, L - 0.7, 0.06), stripe2)
        for y in doors:
            if apron or s < 0:
                p.box((s * (h + 0.006), y, 1.42), (0.04, 1.24, 2.05), "Trim", bevel=0.015)
                for d in (-0.3, 0.3):
                    p.box((s * (h + 0.018), y + d, 1.45), (0.04, 0.54, 1.88), "Glass", bevel=0.015)
        p.box((s * h * 0.70, F + 0.05, 0.82), (0.46, 0.13, 0.17), "Lamp", rot=(0, 0, s * 0.14), bevel=0.035)
        p.box((s * h * 0.86, R - 0.03, 1.05), (0.16, 0.10, 0.62), "TailLamp", bevel=0.03)
        p.cyl((s * h * 0.9, F + 0.1, H - 0.45), (s * (h + 0.22), F - 0.24, H - 0.6), 0.022, "Trim", 6)
        p.box((s * (h + 0.22), F - 0.25, H - 0.86), (0.20, 0.09, 0.42), "Trim", bevel=0.03)
        for y in ax:
            p.wheel(s, y, r, 0.28, h - 0.02, "Alu", 8)
    p.box((0, F + 0.02, 0.50), (W * 0.84, 0.14, 0.24), "Trim", bevel=0.04)
    p.box((0, R - 0.02, 0.50), (W * 0.84, 0.12, 0.22), "Trim", bevel=0.04)
    p.box((0, F - 0.055, 0.56), (0.46, 0.02, 0.13), "Plate")
    p.box((0, -1.4, H + 0.10), (W * 0.62, 2.3, 0.24), "Paint_White", bevel=0.08)
    p.box((0, 2.0, H + 0.08), (W * 0.62, 1.7, 0.20), "Paint_White", bevel=0.07)
    for k in range(5):
        p.box((0, -2.2 + k * 0.4, H + 0.225), (W * 0.46, 0.16, 0.012), "Trim")
    if apron:
        p.cyl((0, F + 0.7, H), (0, F + 0.7, H + 0.17), 0.09, "Mat_Amber_Beacon")
    return p.finish()


def truck_cab(p, F, W, H, paint):
    """Cab-over truck front, F = front y. Returns y of the cab's back wall."""
    h, B = W / 2, F + 1.75
    ring = lambda y, k, a, b: [(x * h * k, y, z) for x, z in
                               ((0.96, a), (1, a + 0.1), (1, 1.30), (0.93, b - 0.10), (0.84, b), (-0.84, b),
                                (-0.93, b - 0.10), (-1, 1.30), (-1, a + 0.1), (-0.96, a))]
    p.loft([ring(F, 0.93, 0.55, 1.42), ring(F + 0.08, 0.98, 0.50, 1.55), ring(F + 0.42, 1, 0.50, H - 0.04),
            ring(F + 0.6, 1, 0.50, H), ring(B, 1, 0.50, H)], paint)
    p.slab([(-h * 0.86, F + 0.06, 1.50), (h * 0.86, F + 0.06, 1.50), (h * 0.80, F + 0.40, H - 0.14), (-h * 0.80, F + 0.40, H - 0.14)], 0.03, "Glass")
    p.box((0, F + 0.0, 1.10), (W * 0.62, 0.08, 0.26), "Trim", bevel=0.02)
    p.box((0, F + 0.0, 0.56), (W * 0.97, 0.20, 0.26), "Trim", bevel=0.05)
    p.box((0, F - 0.105, 0.58), (0.44, 0.02, 0.12), "Plate")
    for s in (-1, 1):
        p.slab([(s * (h * 1.0), F + 0.55, 1.42), (s * h, B - 0.32, 1.42), (s * h * 0.945, B - 0.36, H - 0.20), (s * h * 0.945, F + 0.68, H - 0.20)], 0.02, "Glass")
        p.box((s * h, F + 0.47, 1.1), (0.02, 0.015, 1.0), "Trim")
        p.box((s * h, B - 0.24, 1.2), (0.02, 0.015, 1.3), "Trim")
        p.box((s * h * 0.74, F - 0.0, 0.82), (0.40, 0.10, 0.18), "Lamp", bevel=0.03)
        p.box((s * (h + 0.16), F + 0.28, 1.72), (0.17, 0.08, 0.40), "Trim", bevel=0.03)
        p.cyl((s * h * 0.95, F + 0.34, 1.95), (s * (h + 0.16), F + 0.28, 1.86), 0.018, "Trim", 6)
    return B


def chassis(p, F, R, W, axles, r):
    p.box((0, (F + R) / 2 + 0.3, 0.62), (0.9, R - F - 0.8, 0.22), "Trim")
    for y in axles:
        for s in (-1, 1):
            p.wheel(s, y, r, 0.30, W / 2 - 0.04, "Alu", 6)
            p.box((s * (W / 2 - 0.19), y, 2 * r + 0.06), (0.34, 2 * r + 0.18, 0.03), "Trim")
        p.cyl((-W / 2 + 0.2, y, r), (W / 2 - 0.2, y, r), 0.08, "Trim", 8)
    for s in (-1, 1):
        p.box((s * W * 0.40, R - 0.02, 0.72), (0.34, 0.06, 0.14), "TailLamp", bevel=0.01)
        p.box((s * (W / 2 - 0.08), (axles[0] + axles[-1]) / 2, 0.55), (0.05, 1.5, 0.35), "Alu")
    p.box((0, R, 0.52), (W * 0.9, 0.08, 0.10), "Trim")


def catering(name):
    p = Part(name)
    W, F, R = 2.40, -3.9, 3.9
    B = truck_cab(p, F, W, 2.42, "Paint_White")
    chassis(p, F, R, W, (F + 1.15, R - 1.6), 0.44)
    floor = 2.72
    y0, y1 = B + 0.15, R
    # box body with corrugated sides, held up by a real X-scissor
    p.box((0, (y0 + y1) / 2, floor + 1.15), (W, y1 - y0, 2.18), "Paint_White", bevel=0.04)
    p.box((0, (y0 + y1) / 2, floor), (W + 0.04, y1 - y0 + 0.04, 0.14), "Alu")
    p.box((0, (y0 + y1) / 2, 0.86), (W * 0.9, y1 - y0, 0.16), "Steel")
    for s in (-1, 1):
        for k in range(12):
            p.box((s * W / 2, lerp(y0 + 0.2, y1 - 0.2, k / 11), floor + 1.15), (0.03, 0.05, 1.95), "Alu")
        p.box((s * (W / 2 + 0.012), (y0 + y1) / 2, floor + 0.62), (0.03, y1 - y0 - 0.1, 0.30), "Paint_Teal")
        a, b = (y0 + 0.4, 0.95), (y1 - 0.5, floor - 0.10)
        for (ya, za), (yb, zb) in (((a[0], a[1]), (b[0], b[1])), ((b[0], a[1]), (a[0], b[1]))):
            p.cyl((s * 0.92, ya, za), (s * 0.92, yb, zb), 0.075, "Steel", 6)
        p.cyl((s * 0.98, (y0 + y1) / 2 - 0.05, 1.79), (s * 0.80, (y0 + y1) / 2 - 0.05, 1.79), 0.11, "Alu", 8)
    # platform over the cab with handrails
    p.box((0, F + 0.95, floor), (W * 0.86, 2.3, 0.10), "Alu")
    for s in (-1, 1):
        for z in (0.55, 1.05):
            p.cyl((s * W * 0.42, F - 0.15, floor + z), (s * W * 0.42, y0, floor + z), 0.022, "Paint_Yellow", 6)
        for y in (F - 0.15, F + 0.6, F + 1.35):
            p.cyl((s * W * 0.42, y, floor), (s * W * 0.42, y, floor + 1.05), 0.022, "Paint_Yellow", 6)
    p.box((0, F - 0.22, floor), (W * 0.86, 0.14, 0.16), "Belt", bevel=0.03)
    p.box((0, y0 - 0.01, floor + 1.05), (1.5, 0.03, 1.85), "Alu")
    p.cyl((0.8, B - 0.3, 2.40), (0.8, B - 0.3, 2.58), 0.09, "Mat_Amber_Beacon")
    return p.finish()


def fuel_truck(name):
    p = Part(name)
    W, F, R = 2.45, -4.6, 4.6
    B = truck_cab(p, F, W, 2.50, "Paint_White")
    chassis(p, F, R, W, (F + 1.2, R - 2.35, R - 1.15), 0.46)
    seg, rings = 24, []
    for y, k in ((B + 0.2, 0.80), (B + 0.28, 0.95), (B + 0.45, 1), (R - 0.45, 1), (R - 0.28, 0.95), (R - 0.2, 0.80)):
        rings.append([(math.cos(a / seg * math.tau) * 1.18 * k, y, 1.90 + math.sin(a / seg * math.tau) * 0.88 * k) for a in range(seg)])
    p.loft(rings, "Alu")
    for y in (B + 0.9, 0.7, R - 1.0):
        rings = [[(math.cos(a / seg * math.tau) * rr, yy, 1.90 + math.sin(a / seg * math.tau) * (rr - 0.30)) for a in range(seg)]
                 for yy, rr in ((y - 0.05, 1.17), (y - 0.05, 1.205), (y + 0.05, 1.205), (y + 0.05, 1.17))]
        p.loft(rings, "Steel")
    for s in (-1, 1):
        p.box((s * 1.19, (B + R) / 2, 1.92), (0.03, R - B - 1.4, 0.34), "Paint_Red")
        p.box((s * 1.0, B + 1.6, 0.82), (0.42, 1.9, 0.52), "Paint_White", bevel=0.03)
        p.cyl((s * 0.45, B + 0.5, 2.98), (s * 0.45, R - 0.5, 2.98), 0.02, "Paint_Yellow", 6)
    p.box((0, (B + R) / 2, 2.78), (0.8, R - B - 1.0, 0.03), "Steel")
    for k in range(3):
        p.cyl((0, B + 1.2 + k * 1.7, 2.75), (0, B + 1.2 + k * 1.7, 2.90), 0.24, "Alu", 14)
    p.cyl((0, B - 0.4, 2.48), (0, B - 0.4, 2.66), 0.10, "Mat_Amber_Beacon")
    return p.finish()


# ----------------------------------------------------------------------------- ramp equipment
def pushback_tug(name):
    p = Part(name)
    prof = [(-2.5, 0.35, 0.98), (-2.38, 0.27, 1.10), (-0.9, 0.25, 1.16), (0.9, 0.25, 1.16), (2.38, 0.27, 1.08), (2.5, 0.35, 0.95)]
    p.loft([body_ring(y, 1.25 if abs(y) < 2.45 else 1.18, a, b, 0.0) for y, a, b in prof], "Paint_White")
    p.cut_wheels([(-1.45, 0.48), (1.45, 0.48)], 0.58)
    p.box((0, 0, 0.5), (1.5, 4.4, 0.35), "Trim")
    p.loft([[(-0.98, -1.75, 1.12), (0.98, -1.75, 1.12), (0.98, 0.0, 1.12), (-0.98, 0.0, 1.12)],
            [(-0.88, -1.50, 1.86), (0.88, -1.50, 1.86), (0.88, -0.1, 1.86), (-0.88, -0.1, 1.86)]], "Glass")
    p.box((0, -0.80, 1.90), (1.90, 1.55, 0.08), "Paint_White", bevel=0.03)
    for s in (-1, 1):
        for a, b in ((-1.73, -1.49), (-0.02, -0.11)):
            p.cyl((s * 0.97, a, 1.12), (s * 0.87, b, 1.88), 0.045, "Paint_White", 6)
        p.box((s * 1.235, 0, 0.62), (0.05, 1.7, 0.30), "Paint_Teal", bevel=0.01)
        for y, m in ((-2.49, "Lamp"), (2.49, "TailLamp")):
            p.box((s * 0.92, y, 0.80), (0.30, 0.06, 0.14), m, bevel=0.02)
        for y in (-1.45, 1.45):
            p.wheel(s, y, 0.48, 0.34, 1.23, "Alu", 6)
    for k in range(7):
        p.box((0, 0.6 + k * 0.2, 1.165), (1.5, 0.09, 0.02), "Trim")
    for y in (-2.56, 2.56):
        p.box((0, y, 0.50), (2.1, 0.12, 0.26), "Trim", bevel=0.04)
        p.box((0, y * 1.035, 0.50), (0.22, 0.16, 0.14), "Steel")
    p.cyl((0, -0.6, 1.93), (0, -0.6, 2.09), 0.09, "Mat_Amber_Beacon")
    return p.finish()


def bag_tractor(name):
    p = Part(name)
    prof = [(-1.45, 0.30, 0.84), (-1.36, 0.24, 0.95), (-0.35, 0.22, 1.02), (-0.30, 0.22, 0.62), (0.75, 0.22, 0.62), (0.80, 0.22, 0.86), (1.38, 0.24, 0.84), (1.45, 0.30, 0.76)]
    p.loft([body_ring(y, 0.68, a, b, 0.0) for y, a, b in prof], "Paint_White")
    p.cut_wheels([(-0.95, 0.31), (0.95, 0.31)], 0.385)
    p.box((0, 0, 0.36), (0.8, 2.6, 0.2), "Trim")
    p.box((0, -1.455, 0.62), (0.70, 0.05, 0.26), "Trim", bevel=0.015)
    for s in (-1, 1):
        p.box((s * 0.33, 0.42, 0.78), (0.46, 0.44, 0.13), "Seat", bevel=0.04)
        p.box((s * 0.33, 0.66, 1.05), (0.46, 0.11, 0.50), "Seat", bevel=0.04)
        for a, b in ((-0.34, -0.18), (0.82, 0.76)):
            p.cyl((s * 0.62, a, 0.95), (s * 0.58, b, 1.90), 0.028, "Trim", 6)
        p.box((s * 0.50, -1.46, 0.76), (0.18, 0.06, 0.13), "Lamp", bevel=0.02)
        p.box((s * 0.55, 1.45, 0.66), (0.14, 0.05, 0.10), "TailLamp")
        p.box((s * 0.675, 0.2, 0.42), (0.04, 1.0, 0.22), "Paint_Teal")
        for y in (-0.95, 0.95):
            p.wheel(s, y, 0.31, 0.20, 0.68, "Alu", 6)
    p.slab([(-0.58, -0.33, 1.05), (0.58, -0.33, 1.05), (0.54, -0.19, 1.86), (-0.54, -0.19, 1.86)], 0.012, "Glass")
    p.box((0, 0.29, 1.93), (1.30, 1.20, 0.06), "Paint_White", bevel=0.025)
    p.cyl((0.33, -0.28, 0.98), (0.33, 0.06, 1.14), 0.02, "Trim", 6)
    p.cyl((0.33, 0.04, 1.12), (0.33, 0.08, 1.16), 0.17, "Trim", 12)
    p.cyl((0, 0.3, 1.95), (0, 0.3, 2.10), 0.075, "Mat_Amber_Beacon")
    p.box((0, 1.55, 0.40), (0.14, 0.24, 0.08), "Steel")
    return p.finish()


def bags(p, z, y0, y1, w, layers, seed):
    mats = ("Bag_Black", "Bag_Red", "Bag_Grey", "Curtain", "Bag_Black", "Bag_Grey")
    k = seed
    for lay in range(layers):
        y = y0
        while y < y1 - 0.3:
            for x in (-w * 0.26, w * 0.26):
                k = (k * 73 + 41) % 997
                s = (0.40 + (k % 5) * 0.03, 0.56 + (k % 4) * 0.05, 0.25 + (k % 3) * 0.03)
                p.box((x, y + 0.32, z + 0.16 + lay * 0.31), s, mats[k % 6], rot=(0, 0, ((k % 9) - 4) * 0.035), bevel=0.04)
            y += 0.70


def bag_cart(name):
    p = Part(name)
    p.box((0, 0, 0.47), (1.50, 2.90, 0.09), "Steel", bevel=0.015)
    p.box((0, 0, 1.86), (1.54, 2.96, 0.05), "Paint_White", bevel=0.02)
    for s in (-1, 1):
        for y in (-1.40, 0, 1.40):
            p.cyl((s * 0.72, y, 0.5), (s * 0.72, y, 1.85), 0.026, "Alu", 6)
        p.box((0, s * 1.42, 1.18), (1.42, 0.03, 1.32), "Curtain")
        p.box((s * 0.73, -1.12, 1.20), (0.05, 0.42, 1.24), "Curtain", bevel=0.02)
        p.box((s * 0.73, 1.12, 1.20), (0.05, 0.42, 1.24), "Curtain", bevel=0.02)
        for y in (-0.98, 0.98):
            p.wheel(s, y, 0.21, 0.13, 0.70, "Alu", 5)
    bags(p, 0.51, -1.30, 1.35, 1.4, 3, 7)
    p.cyl((0, -1.45, 0.42), (0, -2.15, 0.36), 0.032, "Paint_Yellow", 6)
    return p.finish()


def uld_dolly(name):
    p = Part(name)
    p.box((0, 0, 0.42), (2.30, 1.75, 0.12), "Steel", bevel=0.01)
    for k in range(9):
        p.cyl((-1.05, -0.72 + k * 0.18, 0.50), (1.05, -0.72 + k * 0.18, 0.50), 0.035, "Alu", 6)
    # LD3: rectangular with the lower outboard corner cut away
    prof = [(-0.78, 0.54), (0.78, 0.54), (1.12, 0.98), (1.12, 2.14), (-0.78, 2.14)]
    p.loft([[(x, y, z) for x, z in prof] for y in (-0.76, 0.76)], "Alu")
    for y in (-0.78, 0.78):
        p.box((0.05, y, 1.40), (1.45, 0.02, 1.25), "Paint_White")
        p.box((0.05, y * 1.012, 1.72), (1.10, 0.02, 0.22), "Paint_Blue")
        for x in (-0.76, 0.17, 1.10):
            p.box((x, y, 1.38), (0.06, 0.05, 1.5 if x < 1 else 1.1), "Steel")
    for s in (-1, 1):
        for y in (-0.55, 0.55):
            p.wheel(s, y, 0.18, 0.12, 1.02, "Alu", 5)
    p.cyl((0, -0.88, 0.40), (0, -1.65, 0.34), 0.035, "Paint_Yellow", 6)
    return p.finish()


def belt_loader(name):
    """High end is the front (-Y): it drives nose-first up to the hold door."""
    p = Part(name)
    prof = [(-2.6, 0.42, 0.80), (-2.5, 0.34, 0.88), (2.5, 0.34, 0.88), (2.6, 0.42, 0.80)]
    p.loft([body_ring(y, 1.0, a, b, 0.0) for y, a, b in prof], "Paint_White")
    p.cut_wheels([(-1.55, 0.36), (1.75, 0.36)], 0.44)
    p.box((0, 0, 0.5), (1.2, 4.8, 0.25), "Trim")
    lo, hi = Vector((-0.28, 3.75, 0.95)), Vector((-0.28, -3.85, 2.05))
    ang = math.atan2(hi.z - lo.z, hi.y - lo.y)
    mid, ln = (lo + hi) / 2, (hi - lo).length
    p.box(mid, (0.94, ln, 0.20), "Paint_White", rot=(ang, 0, 0), bevel=0.02)
    p.box(mid + Vector((0, 0, 0.115)), (0.72, ln + 0.05, 0.04), "Belt", rot=(ang, 0, 0))
    for v in (lo, hi):
        p.cyl((v.x - 0.44, v.y, v.z), (v.x + 0.44, v.y, v.z), 0.12, "Trim", 10)
    for s in (-1, 1):
        off = Vector((s * 0.47, 0, 0))
        p.cyl(lo + off + Vector((0, 0, 0.13)), hi + off + Vector((0, 0, 0.13)), 0.025, "Paint_Yellow", 6)
        p.cyl((mid.x + s * 0.4, 1.2, 0.85), (mid.x + s * 0.4, -1.9, 1.72), 0.05, "Steel", 6)
        for y in (-1.55, 1.75):
            p.wheel(s, y, 0.36, 0.22, 0.99, "Alu", 6)
        p.box((s * 0.80, -2.6, 0.66), (0.22, 0.05, 0.13), "Lamp", bevel=0.02)
        p.box((s * 0.80, 2.6, 0.66), (0.20, 0.05, 0.12), "TailLamp")
        p.box((s * 0.995, 0.1, 0.62), (0.03, 2.2, 0.16), "Paint_Teal")
    for i, m in enumerate(("Bag_Black", "Bag_Red", "Bag_Grey", "Bag_Black")):
        c = lo.lerp(hi, 0.16 + i * 0.22) + Vector((0, 0, 0.30))
        p.box(c, (0.44, 0.66, 0.28), m, rot=(ang, 0, 0.08 * (i - 1.5)), bevel=0.045)
    p.box((0.62, -0.75, 1.10), (0.48, 0.46, 0.13), "Seat", bevel=0.04)
    p.box((0.62, -0.50, 1.36), (0.48, 0.11, 0.46), "Seat", bevel=0.04)
    p.box((0.62, -1.85, 1.08), (0.60, 0.35, 0.42), "Paint_White", bevel=0.05)
    p.cyl((0.62, -1.70, 1.25), (0.62, -1.40, 1.42), 0.02, "Trim", 6)
    p.cyl((0.62, -1.42, 1.40), (0.62, -1.38, 1.44), 0.17, "Trim", 12)
    p.cyl((0.92, 0.2, 0.86), (0.92, 0.2, 1.85), 0.02, "Trim", 6)
    p.cyl((0.92, 0.2, 1.85), (0.92, 0.2, 2.0), 0.075, "Mat_Amber_Beacon")
    return p.finish()


def gpu(name):
    p = Part(name)
    p.box((0, 0.1, 0.98), (1.42, 2.55, 1.10), "Paint_Yellow", bevel=0.06)
    p.box((0, 0.1, 0.38), (1.36, 2.65, 0.14), "Trim")
    p.box((0, 0.1, 1.55), (1.20, 2.2, 0.05), "Paint_White", bevel=0.015)
    for s in (-1, 1):
        for y0 in (-0.62, 0.72):
            p.box((s * 0.712, y0, 1.02), (0.012, 0.86, 0.74), "Trim")
            for k in range(7):
                p.box((s * 0.722, y0, 0.74 + k * 0.095), (0.022, 0.80, 0.03), "Paint_Yellow", rot=(0, s * 0.5, 0))
        p.box((s * 0.715, 0.05, 1.02), (0.02, 0.10, 0.10), "Steel")
        for y in (-0.72, 0.92):
            p.wheel(s, y, 0.25, 0.16, 0.70, "Alu", 5)
    p.box((0.2, 1.385, 1.15), (0.72, 0.03, 0.46), "Trim", bevel=0.01)
    for k in range(4):
        p.cyl((-0.02 + k * 0.15, 1.39, 1.25), (-0.02 + k * 0.15, 1.415, 1.25), 0.045, "Lamp", 10)
    for k in range(3):
        r0, seg = 0.24, 16
        for a in range(seg):
            t0, t1 = a / seg * math.tau, (a + 1) / seg * math.tau
            p.cyl((-0.42 + math.cos(t0) * r0, 1.42 + k * 0.05, 0.80 + math.sin(t0) * r0),
                  (-0.42 + math.cos(t1) * r0, 1.42 + k * 0.05, 0.80 + math.sin(t1) * r0), 0.03, "Belt", 5)
    p.cyl((0.45, -0.7, 1.55), (0.45, -0.7, 1.86), 0.045, "Steel", 8)
    p.cyl((-0.45, -0.8, 1.56), (-0.45, -0.8, 1.70), 0.07, "Mat_Amber_Beacon")
    p.cyl((0, -1.2, 0.38), (0, -2.15, 0.32), 0.04, "Trim", 6)
    return p.finish()


def followme(name):
    p = car(name, 4.75, 1.86, 1.80, "Paint_Yellow", 1.02, 1.12, -1.28, -0.62, 1.55, 2.0,
            [(-0.02, 0.0, 0.10, "Trim"), (1.02, 1.0, 0.12, "Trim")], r=0.37, clear=0.26, cladding=True, finish=False)
    for s in (-1, 1):
        for k in range(10):
            for j in range(2):
                if (k + j) % 2 == 0:
                    p.box((s * 0.925, -0.98 + k * 0.215, 0.74 + j * 0.13), (0.03, 0.215, 0.13), "Trim")
    p.box((0, -0.25, 1.88), (1.30, 0.26, 0.10), "Mat_Amber_Beacon", bevel=0.03)
    p.box((0, 0.85, 2.10), (1.35, 0.12, 0.50), "Trim", bevel=0.02)
    for s in (-1, 1):
        p.cyl((s * 0.5, 0.85, 1.78), (s * 0.5, 0.85, 1.90), 0.03, "Trim", 6)
    text(p, "FOLLOW ME", (0, 0.915, 2.10), 0.24, "Display", 0.01, facing=1)
    return p.finish()


# ----------------------------------------------------------------------------- landside
def text(p, body, at, size, mat, depth, facing=-1):
    """Extruded letters standing upright, readable from the -Y side (facing=-1) or +Y side (facing=1)."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body, cu.size, cu.extrude, cu.resolution_u = body, size, depth, 3
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    font = r"C:\Windows\Fonts\ariblk.ttf"
    if os.path.exists(font):
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.transform(Matrix.Translation(at) @ Euler((math.pi / 2, 0, math.pi if facing > 0 else 0)).to_matrix().to_4x4())
    old = set(p.bm.faces)
    p.bm.from_mesh(me)
    p.paint([f for f in p.bm.faces if f not in old], mat)
    bpy.data.objects.remove(ob)


def scooter(name, rider):
    p = Part(name)
    for y in (-0.62, 0.62):
        for s in (-1, 1):
            p.wheel(s, y, 0.27, 0.05, 0.05, "Alu", 5)
    sec = lambda y, w, a, b: [(-w, y, a), (w, y, a), (w * 0.9, y, b), (-w * 0.9, y, b)]
    p.loft([sec(-0.02, 0.12, 0.30, 0.42), sec(0.18, 0.15, 0.32, 0.70), sec(0.55, 0.13, 0.52, 0.76), sec(0.88, 0.05, 0.68, 0.78)], "Paint_Red")
    p.box((0, -0.16, 0.30), (0.28, 0.42, 0.10), "Trim", bevel=0.03)
    p.box((0, -0.40, 0.62), (0.32, 0.08, 0.62), "Paint_Red", rot=(0.28, 0, 0), bevel=0.035)
    p.box((0, 0.36, 0.79), (0.25, 0.72, 0.09), "Seat", bevel=0.035)
    p.cyl((0, -0.62, 0.30), (0, -0.40, 0.98), 0.03, "Trim", 6)
    p.cyl((-0.33, -0.34, 1.0), (0.33, -0.34, 1.0), 0.02, "Trim", 6)
    p.box((0, -0.47, 0.92), (0.24, 0.13, 0.17), "Paint_Red", bevel=0.04)
    p.box((0, -0.54, 0.92), (0.15, 0.03, 0.09), "Lamp", bevel=0.01)
    p.box((0, -0.62, 0.55), (0.12, 0.38, 0.03), "Paint_Red", bevel=0.01)
    p.box((0, 0.90, 0.72), (0.12, 0.04, 0.07), "TailLamp")
    p.box((0, 0.93, 0.58), (0.22, 0.02, 0.10), "Plate")
    for s in (-1, 1):
        p.cyl((s * 0.24, -0.36, 1.0), (s * 0.30, -0.36, 1.18), 0.008, "Trim", 5)
        p.box((s * 0.31, -0.36, 1.20), (0.11, 0.02, 0.07), "Trim", bevel=0.01)
    if rider:
        p.loft([[(math.cos(a / 10 * math.tau) * w, 0.22 + dy + math.sin(a / 10 * math.tau) * w * 0.62, z) for a in range(10)]
                for z, w, dy in ((0.82, 0.18, 0.08), (1.05, 0.19, 0.06), (1.28, 0.23, 0.0), (1.38, 0.17, -0.02))], "Jacket")
        p.cyl((0, 0.20, 1.36), (0, 0.18, 1.46), 0.055, "Skin", 8)
        p.ball((0, 0.17, 1.56), (0.135, 0.155, 0.145), "Paint_White")
        p.box((0, 0.055, 1.55), (0.19, 0.08, 0.10), "Glass", bevel=0.03)
        for s in (-1, 1):
            p.cyl((s * 0.21, 0.20, 1.31), (s * 0.27, -0.02, 1.10), 0.055, "Jacket", 8)
            p.cyl((s * 0.27, -0.02, 1.10), (s * 0.29, -0.31, 1.02), 0.045, "Jacket", 8)
            p.ball((s * 0.29, -0.33, 1.02), (0.05, 0.05, 0.05), "Skin", 8)
            p.cyl((s * 0.10, 0.26, 0.86), (s * 0.15, -0.14, 0.78), 0.075, "Pants", 8)
            p.cyl((s * 0.15, -0.14, 0.78), (s * 0.13, -0.10, 0.40), 0.058, "Pants", 8)
            p.box((s * 0.13, -0.16, 0.38), (0.09, 0.24, 0.08), "Trim", bevel=0.02)
    return p.finish()


def trolley_row(name, n=9):
    p = Part(name)
    for k in range(n):
        y = (k - (n - 1) / 2) * 0.30
        for s in (-1, 1):
            p.cyl((s * 0.27, y - 0.42, 0.20), (s * 0.27, y + 0.42, 0.20), 0.016, "Alu", 5)
            p.cyl((s * 0.27, y + 0.40, 0.20), (s * 0.27, y + 0.50, 1.02), 0.016, "Alu", 5)
            p.cyl((s * 0.27, y + 0.32, 0.07), (s * 0.31, y + 0.32, 0.07), 0.07, "Trim", 8)
        p.cyl((0, y - 0.40, 0.07), (0.04, y - 0.40, 0.07), 0.07, "Trim", 8)
        p.cyl((-0.27, y - 0.42, 0.20), (0.27, y - 0.42, 0.20), 0.016, "Alu", 5)
        p.cyl((-0.29, y + 0.50, 1.02), (0.29, y + 0.50, 1.02), 0.024, "Paint_Red", 6)
        p.box((0, y + 0.45, 0.62), (0.52, 0.02, 0.26), "Paint_Blue", rot=(-0.12, 0, 0))
    return p.finish()


def airport_sign(name):
    p = Part(name)
    p.box((0, 0.1, 0.55), (6.6, 1.3, 1.1), "Concrete", bevel=0.05)
    text(p, "JUANDA", (0, -0.12, 2.62), 1.42, "Paint_Red", 0.13)
    text(p, "AIRPORT", (0, -0.12, 1.55), 1.18, "Paint_White", 0.13)
    for x in (-2.4, -0.8, 0.8, 2.4):
        p.cyl((x, 0.12, 1.0), (x, 0.12, 2.9), 0.035, "Steel", 6)
    return p.finish()


def jersey(name):
    p = Part(name)
    prof = [(-0.30, 0), (0.30, 0), (0.30, 0.12), (0.14, 0.38), (0.09, 0.85), (-0.09, 0.85), (-0.14, 0.38), (-0.30, 0.12)]
    for i, m in enumerate(("Paint_Red", "Paint_White", "Paint_Red")):
        p.loft([[(x, y, z) for x, z in prof] for y in (-0.9 + i * 0.6, -0.9 + (i + 1) * 0.6)], m)
    return p.finish()


ASSETS = [
    mpv("Car_MPV_Silver", "Paint_Silver"),
    car("Car_SUV_Dark", 4.78, 1.86, 1.80, "Paint_Dark", 1.04, 1.13, -1.22, -0.52, 1.72, 2.12,
        [(0.06, 0.08, 0.10, "Trim"), (1.12, 1.10, 0.12, "Trim")], r=0.375, clear=0.25, rails=True, cladding=True),
    car("Car_Hatch_White", 3.70, 1.66, 1.49, "Paint_White", 0.86, 0.95, -1.02, -0.36, 1.18, 1.62,
        [(0.08, 0.10, 0.10, "Trim")], r=0.295),
    sedan_taxi("Car_Taxi_Blue"),
    car("Car_Van_White", 5.10, 1.88, 2.18, "Paint_White", 1.04, 1.20, -1.92, -1.28, 2.38, 2.48,
        [(-0.72, -0.70, 0.10, "Trim"), (0.55, 0.55, 0.12, "Trim"), (1.62, 1.60, 0.12, "Trim")], r=0.34, axles=(-1.72, 1.55)),
    bus("Apron_Bus", 11.6, 2.75, 3.05, "Paint_Teal", "Paint_Blue", True),
    bus("Bus_Damri", 11.8, 2.50, 3.45, "Paint_Blue", "Paint_Red", False),
    followme("FollowMe_Car"), pushback_tug("Pushback_Tug"), bag_tractor("Baggage_Tractor"), bag_cart("Baggage_Cart"),
    uld_dolly("ULD_Dolly"), belt_loader("Belt_Loader"), catering("Catering_HiLift"), fuel_truck("Fuel_Truck"), gpu("GPU_Cart"),
    scooter("Scooter_Rider", True), scooter("Scooter_Parked", False), trolley_row("Trolley_Row"),
    airport_sign("Juanda_Sign"), jersey("Jersey_Barrier"),
]
for o in ASSETS:
    d = o.dimensions
    print(f"{o.name:18s} {sum(len(f.vertices) - 2 for f in o.data.polygons):6d} tris  {d.x:.2f} x {d.y:.2f} x {d.z:.2f}  zmin {min(v.co.z for v in o.data.vertices):.3f}")

bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=GLB_OUT, export_format="GLB", export_yup=True, use_selection=True)
print("EXPORTED", GLB_OUT, round(os.path.getsize(GLB_OUT) / 1e6, 2), "MB")

# ----------------------------------------------------------------------------- contact sheet
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 1700, 1000
sc.world = bpy.data.worlds.new("W")
sc.world.use_nodes = True
bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value, bg.inputs[1].default_value = (0.62, 0.70, 0.80, 1), 0.8
rows = [ASSETS[16:21], ASSETS[8:12] + ASSETS[15:16], ASSETS[0:5], ASSETS[12:15] + ASSETS[7:8], ASSETS[5:7]]
y = 0
for row in rows:
    deep = max(o.dimensions.y for o in row) * 0.8 + 1.2
    y += deep / 2
    span = sum(max(o.dimensions.x, 2.2) + 2.2 for o in row)
    x = -span / 2
    for o in row:
        w = max(o.dimensions.x, 2.2) + 2.2
        o.location, o.rotation_euler = (x + w / 2, y, 0), (0, 0, 0.62 if o.name != "Juanda_Sign" else 0)
        x += w
    y += deep / 2
bpy.ops.mesh.primitive_plane_add(size=300)
g = bpy.context.object
MATS["Ground"] = ((0.22, 0.22, 0.21), 0.95, 0, 0)
g.data.materials.append(material("Ground"))
bpy.ops.object.light_add(type="SUN", rotation=(0.85, 0.15, -0.6))
bpy.context.object.data.energy = 3.5
bpy.ops.object.camera_add(location=(0, -21, 17))
cam = bpy.context.object
cam.rotation_euler = (Vector((0, y * 0.42, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 34
sc.camera = cam
sc.render.filepath = os.path.join(RENDER_DIR, "vehicles_sheet.png")
bpy.ops.render.render(write_still=True)

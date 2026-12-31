"""Spesifikasi resmi Nissan Skyline GT-R (BNR34 V-Spec) & utilitas bahan/mesh."""
import math
from pathlib import Path
import bmesh, bpy, numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent.parent
TEX = HERE / "textures"

# Dimensi resmi pabrik Nissan Skyline GT-R (GF-BNR34 V-Spec)
WB = 2.665
HALF_WB = WB * 0.5
R_BAN = 0.320
W_BAN = 0.245
Z_AS = 0.320
JEJAK_D, JEJAK_B = 1.480, 1.490

B = lambda x, s, z: Vector((float(x), HALF_WB - float(s), float(z)))
B_pt = lambda p: Vector((float(p[0]), HALF_WB - float(p[1]), float(p[2])))

STATE = {
    "MATS": {},
    "ROOT_COL": None,
    "ALL_OBJS": [],
    "CLAY": False,
}

def srgb_lin(col):
    return [((c / 255.0 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 255.0 / 12.92 for c in col]

def catmull(pts, n=8):
    P = [np.array(p, float) for p in pts]
    if len(P) < 3:
        return [Vector(p) for p in P]
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for t in np.linspace(0.0, 1.0, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-1])
    return [Vector(p) for p in out]

def reset(clay: bool = False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    STATE["MATS"] = {}
    STATE["ALL_OBJS"] = []
    STATE["CLAY"] = bool(clay)
    root = bpy.data.collections.new("Skyline_R34_V2")
    bpy.context.scene.collection.children.link(root)
    STATE["ROOT_COL"] = root

def make_mat(name, col=(200, 200, 200), rough=0.35, metal=0.0, coat=0.0, coat_rough=0.04, ior=1.48):
    m = bpy.data.materials.new(name)
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if STATE["CLAY"]:
        bsdf.inputs["Base Color"].default_value = (0.64, 0.62, 0.59, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.78
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Coat Weight"].default_value = 0.0
    else:
        lin = srgb_lin(col)
        bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
        bsdf.inputs["IOR"].default_value = ior
    STATE["MATS"][name] = m
    return m

def siapkan_bahan():
    # Bayside Blue (TV2) metallic clearcoat — iconic BNR34 hero paint
    make_mat("Cat", col=(12, 74, 185), rough=0.18, metal=0.68, coat=1.0, coat_rough=0.03)
    make_mat("Cat_Putih", col=(235, 236, 238), rough=0.18, metal=0.08, coat=1.0, coat_rough=0.03)
    make_mat("Hitam", col=(22, 23, 26), rough=0.55, metal=0.0, coat=0.05)
    make_mat("Plastik_Hitam", col=(32, 34, 38), rough=0.58, metal=0.0, coat=0.04)
    make_mat("Karet_Hitam", col=(26, 27, 30), rough=0.72, metal=0.0, coat=0.02)
    make_mat("Splitter_Abu", col=(48, 52, 58), rough=0.48, metal=0.05, coat=0.08)
    make_mat("Karbon", col=(32, 34, 38), rough=0.22, metal=0.15, coat=0.85, coat_rough=0.05)
    make_mat("Krom", col=(228, 232, 238), rough=0.07, metal=1.0, coat=0.0)
    make_mat("Alu_Radiator", col=(185, 190, 198), rough=0.30, metal=0.92, coat=0.0)
    make_mat("Titanium_Bakar", col=(125, 145, 205), rough=0.18, metal=0.96, coat=0.25)
    make_mat("Velg_OEM", col=(145, 142, 134), rough=0.26, metal=0.88, coat=0.35)
    make_mat("Brembo_Emas", col=(208, 152, 36), rough=0.24, metal=0.80, coat=0.65)
    make_mat("Rotor_Baja", col=(162, 165, 170), rough=0.32, metal=0.95, coat=0.0)
    make_mat("Ban", col=(28, 29, 32), rough=0.76, metal=0.0, coat=0.0)
    make_mat("Sein_Oranye", col=(235, 118, 12), rough=0.12, metal=0.0, coat=0.45)
    make_mat("Lampu_Merah", col=(185, 14, 16), rough=0.08, metal=0.0, coat=0.35)
    make_mat("Lampu_Kuning", col=(235, 145, 12), rough=0.08, metal=0.0, coat=0.35)
    make_mat("Emblem_Merah", col=(205, 18, 24), rough=0.20, metal=0.20, coat=0.70)
    make_mat("Kulit_Kabin", col=(34, 36, 40), rough=0.62, metal=0.0, coat=0.02)
    make_mat("Alcantara_Abu", col=(58, 60, 66), rough=0.85, metal=0.0, coat=0.0)

    # Kaca bening & gelap dengan coat rendah (anti-silau putih susu!)
    for nm, col, alpha in (("Kaca", (18, 26, 34), 0.34), ("Kaca_Gelap", (12, 16, 22), 0.56), ("Lensa_Bening", (220, 232, 245), 0.22)):
        m = make_mat(nm, col=col, rough=0.04, metal=0.0, coat=0.12, coat_rough=0.03, ior=1.48)
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if not STATE["CLAY"]:
            bsdf.inputs["Alpha"].default_value = alpha
            m.surface_render_method = "BLENDED"

    # Emisif lampu & layar MFD
    for nm, col, emit in (
        ("LED_Putih", (235, 244, 255), 14.0),
        ("LED_Merah", (255, 24, 18), 8.0),
        ("LED_Kuning", (255, 165, 20), 6.0),
        ("MFD_Layar", (45, 195, 255), 3.2),
    ):
        m = make_mat(nm, col=col, rough=0.15, metal=0.0)
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if not STATE["CLAY"]:
            lin = srgb_lin(col)
            bsdf.inputs["Emission Color"].default_value = (*lin, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit

def apply_box_uv_mesh(mesh, scale=6.0):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                loop[uv].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv].uv = (co.x * scale, co.z * scale)
    bm.to_mesh(mesh)
    bm.free()

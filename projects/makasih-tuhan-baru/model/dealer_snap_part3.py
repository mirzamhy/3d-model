"""Tenxi & dia — 'Makasih Tuhan' — Part 3 (00:10.0 - 00:15.0) Clay Previs: 'THE DEALER'S SNAP: PART 3'.

Seamless continuation from Part 2 f119 (24 fps, 134 BPM: 1 beat = 10.75f, 1 bar = 43f).
  - f0..f42.35  : Beat 1 ('fokus ku KERJA, bukan perempuan') exact Part 2 f119 handoff -> card lock-in sweep ->
                  Found Studio overhead blade-of-light -> brutalist chiseled KERJA + deadpan strike-through bar
  - f42.65..f76.35 : Beat 2 ('cuman CUAN') hard polarity flip -> Bright Studio curved poker felt + 16-chip ribbon
                  cascade -> hefty Art-Deco black monolith CUAN + foreground cuman -> signature f76 card lens-wipe
  - f76.65..f119: Beat 3 ('yeah, I'm the ONE, gaada lawan') stark obsidian void + 100% cleared empty betting ring ->
                  colossal solitary chiseled ONE + top 'I'm the' + bottom 'gaada lawan' + cocky upright black card

Usage:
  blender -b --factory-startup --python dealer_snap_part3.py -- \
      --out <dir> [--res 640x360] [--spp 12] [--thresh 0.04] [--device GPU|CPU] \
      [--frames 0-119] [--list 0,8,16,...] [--contact <sheet.png>] [--save <file.blend>] [--dry-run]
"""
import os
import sys
import math
import random
import bpy
import bmesh
from mathutils import Vector, Quaternion, Matrix
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tipografi as TG

# ---------- CLI arguments ----------
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def get_arg(flag, default=None):
    return ARGS[ARGS.index(flag) + 1] if flag in ARGS else default


OUT_DIR = get_arg('--out', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frame', 'part3_qc_v1'))
RES_W, RES_H = map(int, get_arg('--res', '640x360').split('x'))
SPP = int(get_arg('--spp', '12'))
ADAPT_THRESH = float(get_arg('--thresh', '0.035'))
STEP = int(get_arg('--step', '1'))
F_START, F_END = map(int, get_arg('--frames', '0-119').split('-'))
FRAME_LIST = [int(v) for v in get_arg('--list', '').split(',') if v.strip()] if '--list' in ARGS else None
CONTACT_OUT = get_arg('--contact', None)
SAVE_BLEND = get_arg('--save', None)
FORCE_DEVICE = get_arg('--device', 'GPU').upper()
THREADS = int(get_arg('--threads', '0'))
DRY_RUN = '--dry-run' in ARGS

random.seed(402)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 24
sc.frame_start = 0
sc.frame_end = 119

# ---------- Stage Anchors & Cut Boundaries ----------
STAGE_1 = Vector((0.0, 90.0, 0.0))   # Exact Part 2 Stage C coordinates for 1:1 f119 -> f0 handoff!
STAGE_2 = Vector((0.0, 0.0, 0.0))    # Bright Daylight Curved Poker Felt + Precision Chip Cascade + CUAN
STAGE_3 = Vector((0.0, 150.0, 0.0))  # Stark Obsidian Void + 100% Cleared Empty Ring + Solitary ONE
ARC_C = (0.0, -8.5)                  # Radial poker table arc center (matching Part 1!)

CUT1_MID = 42.50  # Card-wipe whip-pan swap: Stage 1 (<=42.35) -> Stage 2 Bright Studio (>=42.65)
CUT2_MID = 76.50  # Signature f76 physical card lens-wipe: Stage 2 (<=76.35) -> Stage 3 Obsidian Void (>=76.65)

# Exact Part 2 Beat 3 camera basis (38 deg around STAGE_1) for pixel-identical f0 handoff!
B3_ANG = math.radians(38.0)
B3_BACK = Vector((math.sin(B3_ANG), -math.cos(B3_ANG), 0.0)).normalized()
B3_FWD = -B3_BACK
B3_RIGHT = Vector((math.cos(B3_ANG), math.sin(B3_ANG), 0.0)).normalized()
Z_UP = Vector((0.0, 0.0, 1.0))

# Exact extracted Part 2 f119 camera state!
P2_F119_LOC = Vector((4.5561, 85.2711, 2.3362))
P2_F119_QUAT = Quaternion((0.71348, 0.62045, 0.21364, 0.24567)).normalized()


# ---------- Math & Easing Helpers ----------
def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return t * t * t * (t * (6.0 * t - 15.0) + 10.0)


def ease_out_cubic(a, b, x):
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return 1.0 - (1.0 - t) ** 3


def ease_in_cubic(a, b, x):
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return t * t * t


def ease_in_out_quint(a, b, x):
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return 16.0 * (t ** 5) if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 5) / 2.0


def spring_pop(dt, decay=0.36, freq=0.56):
    if dt <= 0.0:
        return 0.0
    return 1.0 - math.exp(-decay * dt) * math.cos(freq * dt)


def arc_pt(r, phi_deg, z=0.0):
    p = math.radians(phi_deg)
    return Vector((ARC_C[0] + r * math.sin(p), ARC_C[1] + r * math.cos(p), z))


# ---------- Materials (Monochrome High-Contrast Clay Palette, Blender 5.2 safe) ----------
def make_clay(name, val, rough=0.68, tint=(1.0, 0.988, 0.972), bump_str=0.08, bump_scale=5.5, coat=0.0, coat_rough=0.22):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (val * tint[0], val * tint[1], val * tint[2], 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    if coat > 0.0 and 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = coat_rough
    if bump_str > 0.0:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        ns = nt.nodes.new('ShaderNodeTexNoise')
        ns.inputs['Scale'].default_value = bump_scale
        ns.inputs['Detail'].default_value = 4.0
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = bump_str
        bmp.inputs['Distance'].default_value = 0.04
        nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
        nt.links.new(ns.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def make_gallery_halo_material(name='Mat_GalleryHalo'):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
    bsdf.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Location'].default_value = (-1.0, -1.0, 0.0)
    mp.inputs['Scale'].default_value = (2.0, 2.0, 1.0)
    grad = nt.nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'QUADRATIC_SPHERE'
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'B_SPLINE'
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.45)
    e_mid.color = (0.14, 0.15, 0.17, 1.0)
    ramp.color_ramp.elements[-1].position = 1.0
    ramp.color_ramp.elements[-1].color = (0.85, 0.87, 0.90, 1.0)
    mult = nt.nodes.new('ShaderNodeMath')
    mult.operation = 'MULTIPLY'
    mult.inputs[1].default_value = 1.20
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], grad.inputs['Vector'])
    nt.links.new(grad.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Emission Color'])
    nt.links.new(ramp.outputs['Color'], mult.inputs[0])
    nt.links.new(mult.outputs['Value'], bsdf.inputs['Emission Strength'])
    return m, mult.inputs[1]


M_WHITE = make_clay('Clay_White', 0.86, rough=0.62, bump_str=0.08)
M_CRISP_W = make_clay('Clay_CrispWhite', 0.93, rough=0.48, bump_str=0.04)
M_BRUTAL_W = make_clay('Clay_BrutalWhite', 0.91, rough=0.54, bump_str=0.07, bump_scale=9.0, coat=0.14)
M_ONE_W = make_clay('Clay_OneWhite', 0.92, rough=0.42, bump_str=0.04, coat=0.22, coat_rough=0.18)
M_COUPE_W = make_clay('Clay_CoupeWhite', 0.81, rough=0.40, tint=(0.985, 0.972, 0.955), bump_str=0.03, coat=0.25, coat_rough=0.18)
M_LIGHT = make_clay('Clay_Light', 0.56, rough=0.66, bump_str=0.08)
M_MID = make_clay('Clay_Mid', 0.24, rough=0.64, bump_str=0.08)
M_FELT = make_clay('Clay_Felt', 0.017, rough=0.95, tint=(1.0, 1.0, 1.0), bump_str=0.14, bump_scale=28.0)
M_BLACK = make_clay('Clay_Black', 0.024, rough=0.40, tint=(1.0, 1.0, 1.0), bump_str=0.06, coat=0.18)
M_OBSIDIAN = make_clay('Clay_ObsidianPlinth', 0.012, rough=0.88, tint=(0.98, 0.99, 1.0), bump_str=0.08, bump_scale=18.0, coat=0.0)
_obs_bsdf = next(n for n in M_OBSIDIAN.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
if 'Specular IOR Level' in _obs_bsdf.inputs:
    _obs_bsdf.inputs['Specular IOR Level'].default_value = 0.05
M_TEASE_DARK = make_clay('Clay_TeaseDark', 0.062, rough=0.24, tint=(0.96, 0.98, 1.0), bump_str=0.02, coat=0.62, coat_rough=0.14)
M_LIQ_SOLID = make_clay('Clay_LiquidSolid', 0.015, rough=0.045, tint=(1.0, 0.96, 0.98), bump_str=0.02, coat=1.0, coat_rough=0.03)
M_HALO, SOCK_HALO_E = make_gallery_halo_material('Mat_GalleryHalo')

# Fixed-topology UV shader-reveal materials (ZERO Cycles topology warnings!)
M_AMBIL_REV, SOCK_AMBIL_REV = TG.make_reveal_material('Rev_Ambil', base_val=0.93, rough=0.46, edge_soft=0.015)
M_FOKUS_REV, SOCK_FOKUS_REV = TG.make_reveal_material('Rev_Fokus', base_val=0.94, rough=0.45, edge_soft=0.015)
M_BUKAN_REV, SOCK_BUKAN_REV = TG.make_reveal_material('Rev_Bukan', base_val=0.40, rough=0.60, edge_soft=0.015)
M_STRIKE_REV, SOCK_STRIKE_REV = TG.make_reveal_material('Rev_Strike', base_val=0.96, rough=0.35, edge_soft=0.010)
M_CUMAN_REV, SOCK_CUMAN_REV = TG.make_reveal_material('Rev_Cuman', base_val=0.93, rough=0.48, edge_soft=0.015)
M_IMTHE_REV, SOCK_IMTHE_REV = TG.make_reveal_material('Rev_ImThe', base_val=0.93, rough=0.45, edge_soft=0.015)
M_GAADA_REV, SOCK_GAADA_REV = TG.make_reveal_material('Rev_Gaada', base_val=0.93, rough=0.46, edge_soft=0.015)


# ---------- Geometry Primitives ----------
def finish_mesh(obj, mat, bev=0.0, seg=3, smooth=True):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if bev > 0.0:
        m = obj.modifiers.new('Bevel', 'BEVEL')
        m.width = bev
        m.segments = seg
        m.limit_method = 'ANGLE'
    if smooth and obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True
        if bev > 0.0:
            obj.modifiers.new('WN', 'WEIGHTED_NORMAL')
        else:
            obj.data.set_sharp_from_angle(angle=0.68)
    return obj


def make_box(name, loc, dim, mat, bev=0.04, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    finish_mesh(o, mat, bev)
    o.parent = parent
    return o


def make_cyl(name, loc, r, h, mat, bev=0.025, rot=(0, 0, 0), parent=None, n=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    finish_mesh(o, mat, bev)
    o.parent = parent
    return o


def make_torus(name, loc, R, r, mat, rot=(0, 0, 0), parent=None, segs=72):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=R, minor_radius=r, major_segments=segs, minor_segments=16, location=loc, rotation=rot
    )
    o = bpy.context.object
    o.name = name
    finish_mesh(o, mat, 0.0)
    o.parent = parent
    return o


def make_lathe(name, profile_rz, mat, segs=72, closed_cap_top=False, closed_cap_bot=True, parent=None):
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        rr = max(0.001, r)
        ring = [bm.verts.new((rr * math.cos(2.0 * math.pi * k / segs), rr * math.sin(2.0 * math.pi * k / segs), z)) for k in range(segs)]
        rings.append(ring)
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((a[k], a[kn], b[kn], b[k]))
            f.smooth = True
    if closed_cap_bot:
        bm.faces.new(rings[0][::-1]).smooth = False
    if closed_cap_top:
        bm.faces.new(rings[-1]).smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    sc.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def make_arc_band(name, r0, r1, z0, z1, phi0_deg, phi1_deg, mat, segs=96, bev=0.0):
    bm = bmesh.new()
    rings = []
    for i in range(segs + 1):
        phi = math.radians(phi0_deg + (phi1_deg - phi0_deg) * (i / segs))
        sp, cp = math.sin(phi), math.cos(phi)
        rings.append((
            bm.verts.new((ARC_C[0] + r0 * sp, ARC_C[1] + r0 * cp, z0)),
            bm.verts.new((ARC_C[0] + r1 * sp, ARC_C[1] + r1 * cp, z0)),
            bm.verts.new((ARC_C[0] + r1 * sp, ARC_C[1] + r1 * cp, z1)),
            bm.verts.new((ARC_C[0] + r0 * sp, ARC_C[1] + r0 * cp, z1)),
        ))
    for i in range(segs):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((a[k], a[kn], b[kn], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    sc.collection.objects.link(obj)
    return finish_mesh(obj, mat, bev)


def make_arc_bolster(name, r_mid, r_half_w, z_bot, z_top, phi0_deg, phi1_deg, mat, segs=96, prof_n=14):
    bm = bmesh.new()
    z_mid = 0.5 * (z_bot + z_top)
    z_half = 0.5 * (z_top - z_bot)
    prof = []
    for k in range(prof_n):
        ang = 2.0 * math.pi * k / prof_n
        dr = r_half_w * math.cos(ang)
        dz = max(-0.55 * z_half, z_half * math.sin(ang))
        prof.append((r_mid + dr, z_mid + dz))
    rings = []
    for i in range(segs + 1):
        phi = math.radians(phi0_deg + (phi1_deg - phi0_deg) * (i / segs))
        sp, cp = math.sin(phi), math.cos(phi)
        rings.append([bm.verts.new((ARC_C[0] + rr * sp, ARC_C[1] + rr * cp, zz)) for rr, zz in prof])
    for i in range(segs):
        a, b = rings[i], rings[i + 1]
        for k in range(prof_n):
            kn = (k + 1) % prof_n
            f = bm.faces.new((a[k], a[kn], b[kn], b[k]))
            f.smooth = True
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    sc.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def make_reveal_bar(name, length, thickness, height, mat):
    """Fixed-topology horizontal strike-through bar with 'RevealUV' uv.x in [0..1] along local +X!"""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new('RevealUV')
    segs = 28
    ht, hh = thickness * 0.5, height * 0.5
    rings = []
    for i in range(segs + 1):
        u = i / segs
        x = length * u
        rings.append([
            bm.verts.new((x, -ht, -hh)),
            bm.verts.new((x, +ht, -hh)),
            bm.verts.new((x, +ht, +hh)),
            bm.verts.new((x, -ht, +hh)),
        ])
    for i in range(segs):
        u0, u1 = i / segs, (i + 1) / segs
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((a[k], a[kn], b[kn], b[k]))
            for lp, uvx in zip(f.loops, (u0, u0, u1, u1)):
                lp[uv_layer].uv = (uvx, 0.5)
    for end_r, uvx, rev in ((rings[0], 0.0, True), (rings[-1], 1.0, False)):
        f = bm.faces.new(end_r[::-1] if rev else end_r)
        for lp in f.loops:
            lp[uv_layer].uv = (uvx, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    sc.collection.objects.link(obj)
    return obj


def rounded_rect_pts(hw, hh, rad, corner_steps=6):
    pts = []
    corners = [
        (hw - rad, hh - rad, 0.0),
        (-hw + rad, hh - rad, math.pi * 0.5),
        (-hw + rad, -hh + rad, math.pi),
        (hw - rad, -hh + rad, math.pi * 1.5),
    ]
    for cx, cy, a0 in corners:
        for k in range(corner_steps + 1):
            ang = a0 + (math.pi * 0.5) * (k / corner_steps)
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return pts


def build_hero_card(name):
    """Signature sculpted matte-black clay playing card (pierced center diamond, proud white border & pips)."""
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    root.rotation_mode = 'QUATERNION'
    outer = rounded_rect_pts(0.39, 0.56, 0.065)
    diamond_hole = TG.suit_contour('diamond', 0.0, 0.0, 0.145)
    body = TG.build_plaque(name + '_Body', [outer, diamond_hole], depth=0.046, mat=M_BLACK, bevel_depth=0.014, bevel_res=3)
    body.parent = root
    b_out = rounded_rect_pts(0.335, 0.505, 0.042)
    b_in = rounded_rect_pts(0.295, 0.465, 0.028)
    border = TG.build_plaque(name + '_Border', [b_out, b_in], depth=0.074, mat=M_CRISP_W, bevel_depth=0.005, bevel_res=2)
    border.parent = root
    d_out = TG.suit_contour('diamond', 0.0, 0.0, 0.184)
    d_in = TG.suit_contour('diamond', 0.0, 0.0, 0.142)
    d_rim = TG.build_plaque(name + '_DiamondRim', [d_out, d_in], depth=0.076, mat=M_CRISP_W, bevel_depth=0.005, bevel_res=2)
    d_rim.parent = root
    for idx, (px, pz) in enumerate(((-0.230, 0.390), (0.230, -0.390))):
        pip = TG.build_plaque(f'{name}_Pip{idx}', [TG.suit_contour('diamond', px, pz, 0.048)], depth=0.076, mat=M_CRISP_W, bevel_depth=0.004)
        pip.parent = root
    return root


def build_poker_chip(name, loc, r, h, mat_body, mat_trim, n_notches=6):
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    root.location = loc
    make_cyl(name + '_body', (0, 0, 0), r, h, mat_body, bev=min(0.018, h * 0.22), parent=root, n=40)
    make_torus(name + '_ring', (0, 0, h * 0.49), r * 0.64, h * 0.085, mat_trim, parent=root, segs=40)
    for k in range(n_notches):
        ang = 2.0 * math.pi * k / n_notches
        make_box(
            f'{name}_n{k}',
            (math.cos(ang) * r * 0.91, math.sin(ang) * r * 0.91, 0.0),
            (r * 0.20, r * 0.14, h * 0.96),
            mat_trim, bev=0.005, rot=(0.0, 0.0, ang), parent=root,
        )
    return root


def build_coupe_glass(name, loc, mat=M_COUPE_W, scale=1.0, add_rim_accent=False, filled=False):
    """Exact Part 2 Art-Deco sculptural coupe glass (optional filled dark glossy wine meniscus for f0 handoff!)."""
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    root.location = loc
    root.scale = (scale, scale, scale)
    profile = [
        (0.01, 0.00), (0.49, 0.00), (0.51, 0.022), (0.49, 0.055),
        (0.14, 0.095), (0.068, 0.16), (0.056, 0.65), (0.062, 1.06),
        (0.105, 1.16), (0.28, 1.21), (0.54, 1.29), (0.69, 1.43),
        (0.750, 1.58), (0.76, 1.70), (0.744, 1.722), (0.724, 1.702),
        (0.708, 1.58), (0.648, 1.44), (0.505, 1.32), (0.24, 1.24), (0.01, 1.215),
    ]
    body = make_lathe(name + '_Body', profile, mat, segs=72, closed_cap_top=True, closed_cap_bot=True, parent=root)
    if add_rim_accent:
        rim_acc = make_torus(name + '_RimLine', (0.0, 0.0, 1.718), 0.736, 0.010, M_BLACK, parent=body, segs=72)
        rim_acc.scale = (1.0, 1.0, 0.8)
    if filled:
        pool = make_cyl(name + '_Pool', (0.0, 0.0, 1.665), 0.66, 0.06, M_LIQ_SOLID, bev=0.012, parent=root, n=64)
        pool.scale = (1.0985, 1.0985, 1.0)
        rip = make_torus(name + '_Rip', (0.0, 0.0, 1.690), 0.35, 0.018, M_LIQ_SOLID, parent=root, segs=48)
        rip.scale = (1.05, 1.05, 0.55)
    return root


# ==============================================================================
# STAGE 1: EXACT PART 2 f119 HANDOFF -> BEAT 1 ('fokus ku KERJA, bukan perempuan')
# ==============================================================================
S1_START = len(sc.collection.objects)

# Exact velvet matte-charcoal plinth + crisp white rings
make_cyl('S1_Plinth', STAGE_1 + Vector((0.0, 0.0, -0.45)), 4.40, 0.90, M_OBSIDIAN, bev=0.035, n=96)
make_torus('S1_PlinthRingOut', STAGE_1 + Vector((0.0, 0.0, 0.008)), 4.10, 0.022, M_CRISP_W, segs=96)
make_torus('S1_PlinthRingMid', STAGE_1 + Vector((0.0, 0.0, 0.006)), 1.95, 0.014, M_MID, segs=80)

# Part 2 gallery halo panel (fades to 0 as Found Studio blade-of-light locks in!)
bpy.ops.mesh.primitive_plane_add(size=10.5, location=STAGE_1 + B3_FWD * 5.3 + Vector((0.35, 0.0, 2.05)), rotation=(math.pi * 0.5, 0.0, B3_ANG))
S1_HALO = bpy.context.object
S1_HALO.name = 'S1_GalleryHalo'
S1_HALO.data.materials.append(M_HALO)
S1_HALO.visible_shadow = False

# Exact Part 2 f119 filled coupe glass + dark peripheral stems (pushed cleanly to darkened bokeh flanks on f4..f14!)
S1_COUPE = build_coupe_glass('S1_CoupeFilled', STAGE_1, mat=M_COUPE_W, add_rim_accent=True, filled=True)
S1_FLANK_R = build_coupe_glass('S1_FlankStem_R', STAGE_1 + B3_RIGHT * 3.85 + B3_BACK * 1.4, mat=M_TEASE_DARK, scale=0.88)

# Exact Part 2 f119 'ambil gelas ku' & 'TUANG' (swept/faded cleanly out during f2..f9!)
S1_AMBIL = TG.build_brush_word(
    'S1_Word_ambil', 'ambil gelas ku', width=3.20, thickness=0.135, mat=M_AMBIL_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.04
)
S1_AMBIL.location = STAGE_1 + B3_BACK * 1.15 + B3_RIGHT * (0.72 - 1.60) + Vector((0.0, 0.0, 0.015))
S1_AMBIL.rotation_euler = (0.0, 0.0, B3_ANG)

TUA_W, TUA_H = 3.25, 1.54
tua_layout = TG.layout_word('TUANG', TUA_W, TUA_H, envelope=lambda u: (0.0, 0.94 + 0.14 * math.sin(u * math.pi * 0.85)), suits=('diamond',), tracking=0.045)
TUANG_ANCHOR = STAGE_1 + B3_RIGHT * 2.42 + B3_FWD * 0.55 + Vector((0.0, 0.0, 1.76))
S1_TUANG_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(tua_layout):
    fg = TG.sculpt_clay(f'S1_TUA_{i}_{ch}', contours, 0.40, M_CRISP_W, bevel=0.085, puff=0.105, dent=0.014, seed=i + 71)
    bk = TG.sculpt_clay(f'S1_TUA_{i}_{ch}_bk', contours, 0.24, M_BLACK, bevel=0.065, offset=0.065, y_shift=0.16, puff=0.02, dent=0.005, seed=i + 91)
    bk.parent = fg
    fg.rotation_mode = 'QUATERNION'
    S1_TUANG_OBJS.append((fg, cx - TUA_W * 0.5, i))

# Beat 1 Hero Typography: Brutalist squared-off chiseled architectural 'KERJA' standing dead-center ON velvet plinth!
KER_W, KER_H = 4.55, 1.82
ker_layout = TG.layout_word('KERJA', KER_W, KER_H, envelope=lambda u: (0.0, 1.0), suits=('diamond', 'diamond'), tracking=0.05)
KERJA_CENTER = STAGE_1 + B3_RIGHT * 0.68 + B3_FWD * 0.25
S1_KERJA_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(ker_layout):
    # Brutalist sharp squared-off architectural clay (crisp 0.028 bevel, solid 0.48m depth, dark offset backing!)
    fg = TG.build_plaque(f'S1_KER_{i}_{ch}', contours, depth=0.46, mat=M_BRUTAL_W, bevel_depth=0.028, bevel_res=3)
    bk = TG.build_plaque(f'S1_KER_{i}_{ch}_bk', contours, depth=0.22, mat=M_BLACK, offset=0.055, y_shift=0.20, bevel_depth=0.014, bevel_res=2)
    bk.parent = fg
    S1_KERJA_OBJS.append((fg, cx - KER_W * 0.5, i))

# Crisp bright white 'fokus ku' right below KERJA on spotlighted plinth (y=[0.14, 0.22])
S1_FOKUS = TG.build_brush_word(
    'S1_Word_fokus', 'fokus ku', width=2.25, thickness=0.135, mat=M_FOKUS_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.04
)
S1_FOKUS.location = STAGE_1 + B3_BACK * 1.05 + B3_RIGHT * (0.68 - 1.125) + Vector((0.0, 0.0, 0.016))
S1_FOKUS.rotation_euler = (0.0, 0.0, B3_ANG)

# Subdued muted-grey 'bukan perempuan' (+12% larger for effortless readability!) + razor-slim crisp white horizontal strike-through bar!
BUKAN_W = 3.48
S1_BUKAN = TG.build_brush_word(
    'S1_Word_bukan', 'bukan perempuan', width=BUKAN_W, thickness=0.118, mat=M_BUKAN_REV,
    flat=True, flatten=0.14, reveal_mode='stroke', slant=0.10, wobble=0.03
)
BUKAN_ORIGIN = STAGE_1 + B3_BACK * 1.92 + B3_RIGHT * (0.68 - BUKAN_W * 0.5) + Vector((0.0, 0.0, 0.014))
S1_BUKAN.location = BUKAN_ORIGIN
S1_BUKAN.rotation_euler = (0.0, 0.0, B3_ANG)

# Razor-slim crisp white strike-through bar (~50% thinner, floating cleanly 0.038m above text so every letter reads crisply!)
S1_STRIKE = make_reveal_bar('S1_StrikeBar', BUKAN_W + 0.24, 0.026, 0.016, M_STRIKE_REV)
S1_STRIKE.location = BUKAN_ORIGIN - B3_RIGHT * 0.12 + B3_FWD * 0.058 + Vector((0.0, 0.0, 0.052))
S1_STRIKE.rotation_euler = (0.0, 0.0, B3_ANG)

# Stage 1 Hero Black Diamond Card (starts leaning at exact Part 2 f119 -> sweeps -> slashes 'bukan perempuan' -> f42 lens-wipe!)
S1_CARD = build_hero_card('S1_HeroCard')

S1_END = len(sc.collection.objects)


# ==============================================================================
# STAGE 2: BRIGHT STUDIO CURVED POKER FELT + 16-CHIP CASCADE + 'cuman CUAN' (f42.65..f76.35)
# ==============================================================================
S2_START = len(sc.collection.objects)

# Signature curved high-roller poker felt table + white betting arc lines + padded bolster rail!
make_arc_band('S2_Table_Felt', 0.6, 11.1, -0.50, 0.0, -52.0, 52.0, M_FELT, segs=96, bev=0.02)
make_arc_band('S2_Table_Apron', 10.6, 11.25, -1.60, -0.30, -52.0, 52.0, M_LIGHT, segs=80, bev=0.04)
make_arc_bolster('S2_Table_Bolster', 10.95, 0.44, -0.18, 0.44, -52.0, 52.0, M_MID, segs=96, prof_n=16)
make_arc_band('S2_Line_Inner', 7.37, 7.43, 0.001, 0.009, -48.0, 48.0, M_CRISP_W, segs=96)
make_arc_band('S2_Line_Outer', 9.37, 9.43, 0.001, 0.009, -48.0, 48.0, M_CRISP_W, segs=96)
make_arc_band('S2_Line_RailTrim', 10.35, 10.39, 0.001, 0.008, -48.0, 48.0, M_LIGHT, segs=96)

# Precision Ribbon Cascade of 16 Milled Monochrome Poker Chips -> stacks cleanly into 2 crisp flank towers!
S2_CHIPS = []
for side in (-1, +1):
    tower_phi = side * 24.5
    tower_r = 9.30
    for idx in range(8):
        is_dark = (idx % 2 == 0) if side < 0 else (idx % 2 == 1)
        ch = build_poker_chip(
            f'S2_Chip_{"L" if side < 0 else "R"}{idx}',
            arc_pt(8.40, 0.0, 0.05), r=0.40, h=0.095,
            mat_body=M_BLACK if is_dark else M_CRISP_W,
            mat_trim=M_CRISP_W if is_dark else M_BLACK,
            n_notches=6
        )
        S2_CHIPS.append((ch, side, idx, tower_phi, tower_r))

# Hefty luxury matte-black sculpted monolith 'CUAN' (crisp white Art-Deco recessed inlay + diamond A + white offset halo!)
CUAN_W, CUAN_H = 4.70, 1.96
CUAN_PHI0, CUAN_PHI1 = -13.5, +13.5
cuan_env = lambda u: (0.0, 1.04 - 0.12 * math.sin(math.pi * u) + 0.04 * math.cos(math.pi * u))
cuan_layout = TG.layout_word('CUAN', CUAN_W, CUAN_H, envelope=cuan_env, suits=('diamond',), tracking=0.045)
S2_CUAN_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(cuan_layout):
    phi_i = CUAN_PHI0 + (cx / CUAN_W) * (CUAN_PHI1 - CUAN_PHI0)
    fg = TG.build_plaque(f'S2_CUAN_{i}_{ch}', contours, depth=0.44, mat=M_BLACK, bevel_depth=0.026, bevel_res=3)
    in_w = TG.build_plaque(f'S2_CUAN_{i}_{ch}_inw', contours, depth=0.022, mat=M_CRISP_W, offset=-0.055, y_shift=-0.235, bevel_depth=0.004)
    in_w.parent = fg
    in_k = TG.build_plaque(f'S2_CUAN_{i}_{ch}_ink', contours, depth=0.026, mat=M_BLACK, offset=-0.088, y_shift=-0.242, bevel_depth=0.003)
    in_k.parent = fg
    halo = TG.build_plaque(f'S2_CUAN_{i}_{ch}_hl', contours, depth=0.26, mat=M_CRISP_W, offset=0.072, y_shift=0.20, bevel_depth=0.014, bevel_res=2)
    halo.parent = fg
    fg.rotation_mode = 'QUATERNION'
    S2_CUAN_OBJS.append((fg, arc_pt(9.50, phi_i, 0.02), phi_i, i))

# Crisp white calligraphic 'cuman' inlaid cleanly foreground-left on dark curved felt (zero overlap with CUAN base!)
S2_CUMAN = TG.build_brush_word(
    'S2_Word_cuman', 'cuman', width=1.95, thickness=0.145, mat=M_CUMAN_REV,
    flat=True, flatten=0.18, reveal_mode='stroke', slant=0.12, wobble=0.04
)
S2_CUMAN_POS = arc_pt(7.85, -15.5, 0.016)
S2_CUMAN.location = S2_CUMAN_POS
S2_CUMAN.rotation_euler = (0.0, 0.0, math.radians(10.0))

# Stage 2 Hero Black Diamond Card (clears lens -> banks with chips -> f76 physical lens-wipe!)
S2_CARD = build_hero_card('S2_HeroCard')

S2_END = len(sc.collection.objects)


# ==============================================================================
# STAGE 3: STARK OBSIDIAN VOID + 100% CLEARED EMPTY RING + SOLITARY 'ONE' (f76.65..f119)
# ==============================================================================
S3_START = len(sc.collection.objects)

# 100% CLEARED, EMPTY dark velvet circular arena (wide crisp white outer ring r=4.20 + inner betting ring r=2.05)
make_cyl('S3_Plinth', STAGE_3 + Vector((0.0, 0.0, -0.45)), 6.20, 0.90, M_OBSIDIAN, bev=0.04, n=112)
make_torus('S3_RingOuter', STAGE_3 + Vector((0.0, 0.0, 0.008)), 4.25, 0.026, M_CRISP_W, segs=112)
make_torus('S3_RingInner', STAGE_3 + Vector((0.0, 0.0, 0.006)), 2.15, 0.016, M_MID, segs=96)

# Colossal, razor-chiseled architectural matte-white clay 'ONE' (symmetrical architectural 'pill' counter in O, ZERO cheesy #1!)
ONE_W, ONE_H = 4.15, 2.42
one_layout = TG.layout_word('ONE', ONE_W, ONE_H, envelope=lambda u: (0.0, 1.0), suits=('pill',), tracking=0.065)
S3_ONE_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(one_layout):
    fg = TG.sculpt_clay(f'S3_ONE_{i}_{ch}', contours, 0.56, M_ONE_W, bevel=0.055, puff=0.032, dent=0.006, seed=i + 120)
    min_z = min(v.co.z for v in fg.data.vertices)
    for v in fg.data.vertices:
        v.co.z -= min_z
    fg.data.update()
    bk = TG.sculpt_clay(f'S3_ONE_{i}_{ch}_bk', contours, 0.28, M_BLACK, bevel=0.045, offset=0.058, y_shift=0.22, puff=0.01, dent=0.003, seed=i + 140)
    for v in bk.data.vertices:
        v.co.z -= min_z
    bk.data.update()
    bk.parent = fg
    S3_ONE_OBJS.append((fg, cx - ONE_W * 0.5, i))

# Top Accent: crisp small sculpted white script "I'm the" centered squarely above ONE (5:1 @mt21ae contrast!)
S3_IMTHE = TG.build_brush_word(
    'S3_Word_ImThe', "I'm the", width=2.05, thickness=0.125, mat=M_IMTHE_REV,
    flat=False, flatten=0.32, reveal_mode='stroke', slant=0.12, wobble=0.03
)
S3_IMTHE.location = STAGE_3 + Vector((-1.025, 0.25, 2.74))

# Bottom Foreground Ring: crisp white calligraphic 'gaada lawan' written cleanly along empty front ring (zero overlap with ONE!)
S3_GAADA = TG.build_brush_word(
    'S3_Word_gaada', 'gaada lawan', width=3.65, thickness=0.145, mat=M_GAADA_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.04
)
S3_GAADA.location = STAGE_3 + Vector((-1.825, -2.08, 0.015))

# Stage 3 Lens-Wipe Continuation Card (exits smoothly off-right f76.65..f79.5) + Hero Survivor Card planted beside ONE!
S3_WIPE_CARD = build_hero_card('S3_WipeCard')
S3_SURVIVOR_CARD = build_hero_card('S3_SurvivorCard')

S3_END = len(sc.collection.objects)

# Strict Stage Visibility Isolation Sets (sparse hide_render keyframes -> fast Cycles HIP GPU!)
ALL_OBJS = list(sc.collection.objects)
S1_BASE_EXCL = set(
    [o for o, _, _ in S1_TUANG_OBJS] + [ch for o, _, _ in S1_TUANG_OBJS for ch in o.children_recursive]
    + [o for o, _, _ in S1_KERJA_OBJS] + [ch for o, _, _ in S1_KERJA_OBJS for ch in o.children_recursive]
    + [S1_AMBIL, S1_FOKUS, S1_BUKAN, S1_STRIKE, S1_FLANK_R] + list(S1_FLANK_R.children_recursive)
)
S1_ALWAYS = [o for o in ALL_OBJS[S1_START:S1_END] if o not in S1_BASE_EXCL]
S2_OBJS = ALL_OBJS[S2_START:S2_END]
S3_WIPE_SET = {S3_WIPE_CARD} | set(S3_WIPE_CARD.children_recursive)
S3_SURV_SET = {S3_SURVIVOR_CARD} | set(S3_SURVIVOR_CARD.children_recursive)
S3_ONE_SET = {o for o, _, _ in S3_ONE_OBJS} | {ch for o, _, _ in S3_ONE_OBJS for ch in o.children_recursive}
S3_ALWAYS = [o for o in ALL_OBJS[S3_START:S3_END] if o not in S3_WIPE_SET and o not in S3_SURV_SET and o not in S3_ONE_SET]


# ==============================================================================
# BEAT-SNAPPED VARIABLE-BANDWIDTH 3-ACT CAMERA ENGINE (134 BPM)
# ==============================================================================
def look_quat(pos, tgt, up_vec, roll_deg):
    fwd = (Vector(tgt) - Vector(pos)).normalized()
    right = fwd.cross(Vector(up_vec)).normalized()
    up = right.cross(fwd)
    q = Matrix((right, up, -fwd)).transposed().to_quaternion()
    return q @ Quaternion((0.0, 0.0, 1.0), math.radians(roll_deg))


# STAGE 1 Camera (f <= 42.35): exact Part 2 f119 lock -> locked-in push onto KERJA -> +18 deg whip-pan into f42 card wipe!
S1_CAM_KERJA_P = STAGE_1 + B3_BACK * 5.95 + B3_RIGHT * 0.68 + Vector((0.0, 0.0, 1.98))
S1_CAM_KERJA_T = STAGE_1 + B3_RIGHT * 0.68 + Vector((0.0, 0.0, 1.02))
CK_1 = [
    (-4.0, P2_F119_LOC, STAGE_1 + B3_RIGHT * 0.68 + Vector((0.0, 0.0, 1.42)), Z_UP, 0.0, 27.0, 6.5215, 0.8),
    (0.0,  P2_F119_LOC, STAGE_1 + B3_RIGHT * 0.68 + Vector((0.0, 0.0, 1.42)), Z_UP, 0.0, 27.0, 6.5215, 0.8),
    (3.0,  P2_F119_LOC, STAGE_1 + B3_RIGHT * 0.68 + Vector((0.0, 0.0, 1.38)), Z_UP, 0.0, 27.0, 6.50, 1.4),
    (12.0, S1_CAM_KERJA_P, S1_CAM_KERJA_T, Z_UP, 0.0, 27.0, 6.00, 1.8),          # Lock-in dead-center on KERJA!
    (35.0, S1_CAM_KERJA_P - B3_BACK * 0.20, S1_CAM_KERJA_T, Z_UP, 0.0, 27.5, 5.80, 2.2),  # Steady focused hold through strike-through!
    (42.5, S1_CAM_KERJA_P + B3_RIGHT * 2.20, S1_CAM_KERJA_T + B3_RIGHT * 3.80, Z_UP, 18.0, 25.0, 5.40, 1.1),  # +18 deg whip-pan into card wipe!
    (46.0, S1_CAM_KERJA_P + B3_RIGHT * 3.40, S1_CAM_KERJA_T + B3_RIGHT * 5.60, Z_UP, 22.0, 24.0, 5.20, 1.1),
]

# STAGE 2 Camera (42.65 <= f <= 76.35): bright studio curved poker table, -12 deg Dutch bank -> Beat 2 snap level -> f76 card wipe!
CK_2 = [
    (39.0, arc_pt(1.8, -14.0, 0.82), arc_pt(9.3, -4.0, 0.90), Z_UP, -14.0, 24.0, 6.8, 1.2),
    (43.0, arc_pt(2.0, -10.5, 0.88), arc_pt(9.3, -2.5, 0.94), Z_UP, -12.0, 24.0, 7.0, 1.3),
    (50.0, arc_pt(2.5,  -3.5, 1.12), arc_pt(9.3, -0.5, 0.98), Z_UP,  -4.0, 25.0, 6.8, 1.3),
    (54.0, arc_pt(2.7,   0.0, 1.24), arc_pt(9.3,  0.0, 1.00), Z_UP,   0.0, 25.0, 6.6, 2.0),  # Beat 2: snap level CUAN poster!
    (68.0, arc_pt(2.9,  +2.0, 1.28), arc_pt(9.3,  0.5, 1.02), Z_UP,   0.5, 25.0, 6.4, 2.2),  # Hold drift
    (77.0, arc_pt(3.4,  +5.0, 1.32), arc_pt(9.4, +1.5, 1.04), Z_UP,   3.0, 24.0, 5.9, 1.8),  # Forward lean into f76 card wipe
    (80.0, arc_pt(3.7,  +6.5, 1.35), arc_pt(9.4, +2.0, 1.05), Z_UP,   4.0, 24.0, 5.7, 1.8),
]

# STAGE 3 Camera (f >= 76.65): stark obsidian void empty ring -> Bar 3 Beat 1 ONE thud -> authoritative slow elevated pull-back!
CK_3 = [
    (73.0,  STAGE_3 + Vector((0.0, -6.10, 1.55)), STAGE_3 + Vector((0.0, 0.30, 1.30)), Z_UP, 0.0, 27.0, 6.4, 2.0),
    (77.0,  STAGE_3 + Vector((0.0, -6.30, 1.65)), STAGE_3 + Vector((0.0, 0.30, 1.36)), Z_UP, 0.0, 27.0, 6.6, 2.2),
    (86.0,  STAGE_3 + Vector((0.0, -6.95, 1.92)), STAGE_3 + Vector((0.0, 0.25, 1.48)), Z_UP, 0.0, 26.5, 7.2, 2.2),  # ONE slam lock!
    (102.0, STAGE_3 + Vector((0.0, -7.45, 2.22)), STAGE_3 + Vector((0.0, 0.15, 1.42)), Z_UP, 0.0, 26.0, 7.7, 3.0),
    (119.0, STAGE_3 + Vector((0.0, -8.35, 2.75)), STAGE_3 + Vector((0.0, 0.05, 1.32)), Z_UP, 0.0, 25.5, 8.7, 3.2),  # Vast empty ring dominance!
    (128.0, STAGE_3 + Vector((0.0, -8.80, 3.00)), STAGE_3 + Vector((0.0, 0.00, 1.28)), Z_UP, 0.0, 25.5, 9.2, 3.2),
]


def prep_quats(keys):
    out = []
    for idx, k in enumerate(keys):
        q = look_quat(k[1], k[2], k[3], k[4])
        if out and out[-1].dot(q) < 0.0:
            q.negate()
        out.append(q)
    return out


Q1, Q2, Q3 = prep_quats(CK_1), prep_quats(CK_2), prep_quats(CK_3)
# Enforce exact Part 2 f119 quaternion on Stage 1 start keys!
for idx in (0, 1):
    Q1[idx] = P2_F119_QUAT.copy()
    if idx > 0 and Q1[idx - 1].dot(Q1[idx]) < 0.0:
        Q1[idx].negate()
for idx in range(2, len(Q1)):
    if Q1[idx - 1].dot(Q1[idx]) < 0.0:
        Q1[idx].negate()


def sample_raw(keys, quats, f):
    f = max(keys[0][0], min(keys[-1][0] - 1e-4, f))
    i = max(idx for idx in range(len(keys) - 1) if keys[idx][0] <= f)
    a, b = keys[i], keys[i + 1]
    u = (f - a[0]) / (b[0] - a[0])
    return a[1].lerp(b[1], u), quats[i].slerp(quats[i + 1], u), a[5] + (b[5] - a[5]) * u, a[6] + (b[6] - a[6]) * u, a[7] + (b[7] - a[7]) * u


def eval_cam(f):
    if f <= 0.5:
        return P2_F119_LOC.copy(), P2_F119_QUAT.copy(), 27.0, 6.5215
    if f <= CUT1_MID:
        keys, quats = CK_1, Q1
    elif f <= CUT2_MID:
        keys, quats = CK_2, Q2
    else:
        keys, quats = CK_3, Q3

    _, _, _, _, sig_local = sample_raw(keys, quats, f)
    sig = max(0.7, sig_local)
    acc_p = Vector((0.0, 0.0, 0.0))
    acc_q = [0.0, 0.0, 0.0, 0.0]
    acc_l = 0.0
    acc_f = 0.0
    wt_sum = 0.0
    q_ref = None
    half_win = int(math.ceil(sig * 3.0)) * 2
    for k in range(-half_win, half_win + 1):
        d = k * 0.5
        w = math.exp(-(d * d) / (2.0 * sig * sig))
        p, q, l, foc, _ = sample_raw(keys, quats, f + d)
        if q_ref is None:
            q_ref = q
        elif q_ref.dot(q) < 0.0:
            q = -q
        acc_p += p * w
        for ci in range(4):
            acc_q[ci] += q[ci] * w
        acc_l += l * w
        acc_f += foc * w
        wt_sum += w

    pos = acc_p / wt_sum
    qn = Quaternion([c / wt_sum for c in acc_q]).normalized()
    lens = acc_l / wt_sum
    foc = acc_f / wt_sum

    # Subtle 2f floor-impact thud on KERJA lock (f14) & ONE slam (f86)!
    for hit_f, amp_z, amp_r in ((14.0, 0.036, 0.7), (86.0, 0.052, 0.9)):
        dt = f - hit_f
        if 0.0 <= dt < 4.5:
            env = math.exp(-1.05 * dt) * math.sin(2.5 * dt)
            pos = pos + Vector((0.0, 0.0, amp_z * env))
            qn = qn @ Quaternion((0.0, 0.0, 1.0), math.radians(amp_r * env))
    return pos, qn, lens, foc


cam_data = bpy.data.cameras.new('MainCam')
cam_obj = bpy.data.objects.new('MainCam', cam_data)
sc.collection.objects.link(cam_obj)
sc.camera = cam_obj
cam_obj.rotation_mode = 'QUATERNION'
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 1.05
cam_data.clip_start = 0.05
cam_data.clip_end = 250.0


# ==============================================================================
# LIGHTING (Dark Party -> Found Blade-of-Light -> Bright Daylight -> Obsidian Arena)
# ==============================================================================
world = bpy.data.worlds.new('World')
sc.world = world
w_nt = world.node_tree
bg_node = next(n for n in w_nt.nodes if n.type == 'BACKGROUND')
lp = w_nt.nodes.new('ShaderNodeLightPath')
mr = w_nt.nodes.new('ShaderNodeMapRange')
mr.inputs['To Min'].default_value = 0.32
mr.inputs['To Max'].default_value = 1.0
w_nt.links.new(lp.outputs['Is Camera Ray'], mr.inputs['Value'])
w_nt.links.new(mr.outputs['Result'], bg_node.inputs['Strength'])


def add_light(name, kind, loc, tgt, energy, size, col=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'SUN':
        ld.angle = size
    elif kind == 'AREA':
        ld.shape = 'RECTANGLE'
        ld.size = size[0]
        ld.size_y = size[1]
    elif kind == 'SPOT':
        ld.shadow_soft_size = size
    return ld, lo


# Stage 1 Part 2 handoff lights -> morph seamlessly into narrow Found Studio overhead blade-of-light!
SPOT_1, SPOT_1_OBJ = add_light('Spot_1', 'SPOT', STAGE_1 + Vector((0.8, -1.6, 8.6)), STAGE_1 + Vector((0.6, 0.4, 1.2)), 3000.0, 0.45, (1.0, 0.985, 0.96))
SPOT_1.spot_size = math.radians(56.0)
SPOT_1.spot_blend = 0.48
RIM_1_L, _ = add_light('Rim_1_L', 'AREA', STAGE_1 - B3_RIGHT * 3.8 + B3_FWD * 1.4 + Vector((0.0, 0.0, 3.6)), STAGE_1 - B3_RIGHT * 0.4 + Vector((0.0, 0.0, 2.25)), 3500.0, (0.55, 4.0), (0.96, 0.98, 1.0))
RIM_1_R, _ = add_light('Rim_1_R', 'AREA', STAGE_1 + B3_RIGHT * 4.4 + B3_FWD * 0.8 + Vector((0.0, 0.0, 3.6)), STAGE_1 + B3_RIGHT * 0.6 + Vector((0.0, 0.0, 2.05)), 2650.0, (0.60, 4.0), (1.0, 0.97, 0.93))
RIM_1_L.spread = math.radians(65.0)
RIM_1_R.spread = math.radians(65.0)
FILL_1, _ = add_light('Fill_1', 'AREA', STAGE_1 + B3_BACK * 5.6 + B3_RIGHT * 2.2 + Vector((0.0, 0.0, 3.4)), STAGE_1 + B3_RIGHT * 0.8 + Vector((0.0, 0.0, 1.6)), 480.0, (2.4, 1.8), (1.0, 0.99, 0.98))
FILL_1.spread = math.radians(75.0)
# Found Studio crisp narrow overhead blade-of-light strictly illuminating KERJA & fokus ku (zero spill on flank glasses!)
BLADE_1, _ = add_light('Area_Blade1', 'AREA', KERJA_CENTER - B3_RIGHT * 0.9 + Vector((0.0, 0.0, 5.8)), KERJA_CENTER + Vector((0.0, 0.0, 0.8)), 0.0, (3.2, 0.42), (1.0, 0.99, 0.98))
BLADE_1.spread = math.radians(26.0)
# Subtle close-range card-wipe glint light (ONLY fires during f40.5..f42.35 so f42 shows tactile white border/pip instead of dead #000000!)
WIPE_L1_D = bpy.data.lights.new('WipeGlint_1', 'POINT')
WIPE_L1_D.energy = 0.0
WIPE_L1_D.shadow_soft_size = 0.12
WIPE_L1_O = bpy.data.objects.new('WipeGlint_1', WIPE_L1_D)
sc.collection.objects.link(WIPE_L1_O)
WIPE_L1_O.parent = cam_obj
WIPE_L1_O.location = (0.18, 0.12, 0.08)

# Stage 2 Bright Daylight Studio lights
SUN_2, _ = add_light('Sun_2', 'SUN', (-8.0, -14.0, 12.0), (1.0, 0.0, 0.0), 0.0, 0.14, (1.0, 0.99, 0.97))
RIM_2, _ = add_light('Rim_2', 'SUN', (12.0, 8.0, 7.0), (0.0, -2.0, 0.0), 0.0, 0.34, (0.94, 0.97, 1.0))

# Stage 3 Stark Obsidian Arena: ONE authoritative conical overhead spotlight pool + tight architectural rim!
SPOT_3, _ = add_light('Spot_3', 'SPOT', STAGE_3 + Vector((0.0, -1.2, 9.8)), STAGE_3 + Vector((0.0, 0.0, 0.4)), 0.0, 0.35, (1.0, 0.99, 0.97))
SPOT_3.spot_size = math.radians(48.0)
SPOT_3.spot_blend = 0.38
RIM_3, _ = add_light('Rim_3', 'AREA', STAGE_3 + Vector((0.0, 3.6, 4.8)), STAGE_3 + Vector((0.0, 0.3, 1.4)), 0.0, (4.6, 0.95), (0.94, 0.97, 1.0))
RIM_3.spread = math.radians(58.0)
FRONT_3, _ = add_light('Front_3', 'AREA', STAGE_3 + Vector((-2.2, -5.8, 3.6)), STAGE_3 + Vector((0.0, 0.3, 1.4)), 0.0, (2.2, 1.6), (1.0, 0.99, 0.98))
FRONT_3.spread = math.radians(65.0)


# ==============================================================================
# ANIMATION BAKING (With Sub-Frame Cut Guards at 42.35/42.65 & 76.35/76.65!)
# ==============================================================================
EVAL_FRAMES = sorted(set(
    [float(f) for f in range(-2, 122)]
    + [42.35, 42.65, 76.35, 76.65]
))


def bake_kf(obj, f, loc=None, rot_e=None, rot_q=None, scl=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert('location', frame=f)
    if rot_e is not None:
        obj.rotation_euler = rot_e
        obj.keyframe_insert('rotation_euler', frame=f)
    if rot_q is not None:
        obj.rotation_quaternion = rot_q
        obj.keyframe_insert('rotation_quaternion', frame=f)
    if scl is not None:
        obj.scale = scl
        obj.keyframe_insert('scale', frame=f)


def set_hide_tree(root_or_list, hide_val, f):
    items = root_or_list if isinstance(root_or_list, (list, tuple, set)) else [root_or_list]
    for o in items:
        o.hide_render = hide_val
        o.keyframe_insert('hide_render', frame=f)
        for ch in o.children_recursive:
            ch.hide_render = hide_val
            ch.keyframe_insert('hide_render', frame=f)


# Exact card-lens-wipe helper (solid black card face + crisp diagonal white border/pip, pierced diamond shifted safely above top edge!)
def lens_wipe_pose(cam_p, cam_q, loc_x, tilt_deg=15.0):
    p = cam_p + cam_q @ Vector((loc_x, 0.40, -0.172))
    q = cam_q @ Quaternion((1.0, 0.0, 0.0), -math.pi * 0.5) @ Quaternion((0.0, 1.0, 0.0), math.radians(tilt_deg))
    return p, q


flat_x = Quaternion((1.0, 0.0, 0.0), -math.pi * 0.5)

for f in EVAL_FRAMES:
    stage = 1 if f <= CUT1_MID else (2 if f <= CUT2_MID else 3)

    # 1. Camera
    cp, cq, clens, cfoc = eval_cam(f)
    bake_kf(cam_obj, f, loc=cp, rot_q=cq)
    cam_data.lens = clens
    cam_data.keyframe_insert('lens', frame=f)
    cam_data.dof.focus_distance = cfoc
    cam_data.dof.keyframe_insert('focus_distance', frame=f)
    fstop = (1.05 + 0.15 * ss(4.0, 14.0, f)) if stage == 1 else (1.45 if stage == 2 else 1.50)
    cam_data.dof.aperture_fstop = fstop
    cam_data.dof.keyframe_insert('aperture_fstop', frame=f)

    # 2. World & Lights (Polarity Rhythm: Dark -> Bright -> Dark!)
    if stage == 1:
        bg_node.inputs[0].default_value = (0.0010, 0.0010, 0.0015, 1.0)
        # Morph smoothly from Part 2 party lighting (f0..f3) -> razor-tight Found Studio tunnel spotlight on KERJA (flanks drop to dim shadow!)
        snuff = ss(3.0, 12.0, f)
        SPOT_1.energy = 3000.0 * (1.0 - 0.30 * snuff)
        SPOT_1.spot_size = math.radians(56.0 - 30.0 * snuff)  # Tightens cleanly down to 26 deg!
        SPOT_1.spot_blend = 0.48 - 0.24 * snuff
        SPOT_1.keyframe_insert('spot_size', frame=f)
        SPOT_1.keyframe_insert('spot_blend', frame=f)
        # Re-aim SPOT_1 cleanly onto KERJA_CENTER as it tightens so left coupe drops completely into dark unlit shadow!
        s1_tgt = (STAGE_1 + Vector((0.6, 0.4, 1.2))).lerp(KERJA_CENTER + Vector((0.0, 0.0, 0.6)), snuff)
        SPOT_1_OBJ.rotation_euler = (s1_tgt - SPOT_1_OBJ.location).to_track_quat('-Z', 'Y').to_euler()
        SPOT_1_OBJ.keyframe_insert('rotation_euler', frame=f)
        RIM_1_L.energy = 3500.0 * (1.0 - 1.00 * snuff)
        RIM_1_R.energy = 2650.0 * (1.0 - 1.00 * snuff)
        FILL_1.energy = 480.0 * (1.0 - 0.82 * snuff)
        BLADE_1.energy = 1150.0 * snuff
        SOCK_HALO_E.default_value = 1.20 * (1.0 - 0.94 * snuff)
        WIPE_L1_D.energy = 2.6 * ss(40.5, 41.8, f)
        SUN_2.energy = RIM_2.energy = 0.0
        SPOT_3.energy = RIM_3.energy = FRONT_3.energy = 0.0
    elif stage == 2:
        bg_node.inputs[0].default_value = (1.72, 1.74, 1.77, 1.0)
        SPOT_1.energy = RIM_1_L.energy = RIM_1_R.energy = FILL_1.energy = BLADE_1.energy = WIPE_L1_D.energy = 0.0
        SOCK_HALO_E.default_value = 0.0
        SUN_2.energy, RIM_2.energy = 3.5, 0.80
        SPOT_3.energy = RIM_3.energy = FRONT_3.energy = 0.0
    else:
        bg_node.inputs[0].default_value = (0.0010, 0.0010, 0.0015, 1.0)
        SPOT_1.energy = RIM_1_L.energy = RIM_1_R.energy = FILL_1.energy = BLADE_1.energy = WIPE_L1_D.energy = 0.0
        SOCK_HALO_E.default_value = 0.0
        SUN_2.energy = RIM_2.energy = 0.0
        s3_on = ss(76.6, 78.6, f)
        SPOT_3.energy = 4200.0 * s3_on
        RIM_3.energy = 1500.0 * s3_on
        FRONT_3.energy = 340.0 * s3_on

    bg_node.inputs[0].keyframe_insert('default_value', frame=f)
    for l_o in (SPOT_1, RIM_1_L, RIM_1_R, FILL_1, BLADE_1, WIPE_L1_D, SUN_2, RIM_2, SPOT_3, RIM_3, FRONT_3):
        l_o.keyframe_insert('energy', frame=f)
    SOCK_HALO_E.keyframe_insert('default_value', frame=f)

    # 3. Sparse Stage Isolation Keyframes (fast Cycles HIP GPU persistent_data!)
    if f in (-2.0, 2.0, 3.0, 9.0, 10.0, 21.0, 22.0, 42.35, 42.65, 76.35, 76.65, 79.0, 80.0, 81.0, 83.0, 84.0, 121.0):
        in1, in2, in3 = (stage == 1), (stage == 2), (stage == 3)
        for o in S1_ALWAYS:
            o.hide_render = not in1
            o.keyframe_insert('hide_render', frame=f)
        set_hide_tree(S1_FLANK_R, (not in1) or (f < 3.0), f)
        set_hide_tree([o for o, _, _ in S1_TUANG_OBJS], (not in1) or (f >= 10.0), f)
        set_hide_tree(S1_AMBIL, (not in1) or (f >= 10.0), f)
        set_hide_tree([o for o, _, _ in S1_KERJA_OBJS], (not in1) or (f < 9.0), f)
        set_hide_tree(S1_FOKUS, (not in1) or (f < 9.0), f)
        set_hide_tree([S1_BUKAN, S1_STRIKE], (not in1) or (f < 21.0), f)
        for o in S2_OBJS:
            o.hide_render = not in2
            o.keyframe_insert('hide_render', frame=f)
        for o in S3_ALWAYS:
            o.hide_render = not in3
            o.keyframe_insert('hide_render', frame=f)
        set_hide_tree(S3_WIPE_CARD, (not in3) or (f >= 80.0), f)
        set_hide_tree([o for o, _, _ in S3_ONE_OBJS], (not in3) or (f < 81.0), f)
        set_hide_tree(S3_SURVIVOR_CARD, (not in3) or (f < 83.0), f)

    # 4. STAGE 1 ANIMATION: Lock-In Sweep -> KERJA + fokus ku + deadpan strike-through 'bukan perempuan' -> f42 card wipe!
    # Filled coupe slides BACK-LEFT deep into dark unlit bokeh shadow (-B3_RIGHT*2.95 + B3_FWD*0.90) -> symmetric dark flanks & ZERO f8 card clipping!
    u_push = ease_in_out_quint(3.5, 13.5, f)
    bake_kf(S1_COUPE, f, loc=STAGE_1 + (-B3_RIGHT * 2.95 + B3_FWD * 0.90) * u_push)
    bake_kf(S1_FLANK_R, f, loc=STAGE_1 + B3_RIGHT * (6.40 - 2.10 * u_push) + B3_FWD * (0.40 + 0.50 * u_push))

    # Part 2 'ambil gelas ku' fades cleanly (f2..f7) & 'TUANG' sweeps off-right (f3..f9)
    SOCK_AMBIL_REV.default_value = 1.05 - 1.12 * ss(2.0, 7.5, f)
    SOCK_AMBIL_REV.keyframe_insert('default_value', frame=f)
    u_tua_out = ease_in_cubic(2.5, 9.5, f)
    q_tua_face = Quaternion((0.0, 0.0, 1.0), B3_ANG) @ Quaternion((0.0, 1.0, 0.0), math.radians(-5.0))
    for fg, lx0, idx in S1_TUANG_OBJS:
        bake_kf(fg, f, loc=TUANG_ANCHOR + B3_RIGHT * (lx0 + 4.8 * u_tua_out) + Vector((0.0, 0.0, -1.2 * u_tua_out)), rot_q=q_tua_face)

    # Brutalist 'KERJA' locks solidly onto velvet plinth (f10..f17)
    for fg, lx0, idx in S1_KERJA_OBJS:
        dt = f - (9.8 + idx * 0.65)
        a = spring_pop(dt, decay=0.42, freq=0.58)
        z_k = -2.05 + 2.06 * min(1.03, a) if dt > 0.0 else -2.05
        bake_kf(fg, f, loc=KERJA_CENTER + B3_RIGHT * lx0 + Vector((0.0, 0.0, z_k)), rot_e=(0.0, 0.0, B3_ANG))

    # 'fokus ku' writes crisply (f10..f18) + subdued 'bukan perempuan' writes (f22..f29) + strike bar synced to card (f30..f35)!
    SOCK_FOKUS_REV.default_value = -0.02 + 1.07 * ss(10.0, 18.0, f)
    SOCK_FOKUS_REV.keyframe_insert('default_value', frame=f)
    SOCK_BUKAN_REV.default_value = -0.02 + 1.07 * ss(22.0, 29.0, f)
    SOCK_BUKAN_REV.keyframe_insert('default_value', frame=f)
    u_slash = ease_out_cubic(30.0, 35.2, f)
    SOCK_STRIKE_REV.default_value = -0.03 + 1.09 * u_slash
    SOCK_STRIKE_REV.keyframe_insert('default_value', frame=f)

    # Stage 1 Hero Card trajectory: exact Part 2 f119 lean -> lock-in sweep -> horizontal slash across 'bukan perempuan' -> f42 lens-wipe!
    lean_p0 = Vector((-0.2901, 89.4942, 0.405))
    lean_q0 = Quaternion((0.96018, -0.03967, 0.18664, 0.20409)).normalized()
    if f <= 2.0:
        bake_kf(S1_CARD, f, loc=lean_p0, rot_q=lean_q0, scl=(0.72, 0.72, 0.72))
    elif f <= 13.0:
        # Sweeps STRICTLY IN FRONT OF coupe (+B3_BACK*2.80) while coupe retreats BACK-LEFT -> >2.4m separation, ZERO stem clipping at f8!
        u = ss(2.0, 12.5, f)
        p_mid = STAGE_1 + B3_BACK * 2.85 + B3_RIGHT * 0.95 + Vector((0.0, 0.0, 0.88))
        p_end = BUKAN_ORIGIN - B3_RIGHT * 0.55 + B3_BACK * 0.15 + Vector((0.0, 0.0, 0.44))
        iu = 1.0 - u
        p_c = lean_p0 * (iu * iu) + p_mid * (2.0 * u * iu) + p_end * (u * u)
        q_c = Quaternion((0.0, 0.0, 1.0), B3_ANG + math.radians(15.0 + 360.0 * u)) @ Quaternion((0.0, 1.0, 0.0), math.radians(-18.0)) @ flat_x
        sc_c = 0.72 + 0.36 * u
        bake_kf(S1_CARD, f, loc=p_c, rot_q=lean_q0.slerp(q_c, ss(2.0, 5.5, f)), scl=(sc_c, sc_c, sc_c))
    elif f <= 29.5:
        # Poised cockily on left margin pitched +22 deg away from overhead specular -> jet matte-black clay face & razor white diamond!
        p_wait = BUKAN_ORIGIN - B3_RIGHT * 0.55 + B3_BACK * 0.10 + Vector((0.0, 0.0, 0.42 + 0.03 * math.sin(f * 0.5)))
        q_wait = Quaternion((0.0, 0.0, 1.0), B3_ANG + math.radians(18.0)) @ Quaternion((1.0, 0.0, 0.0), math.radians(22.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(-18.0)) @ flat_x
        bake_kf(S1_CARD, f, loc=p_wait, rot_q=q_wait, scl=(1.08, 1.08, 1.08))
    elif f <= 37.5:
        # DEADPAN BALENCIAGA SWIPE: slices horizontally right across 'bukan perempuan' trailing the razor-slim crisp white strike bar!
        p_slash = BUKAN_ORIGIN + B3_RIGHT * (-0.30 + (BUKAN_W + 0.85) * u_slash) + B3_FWD * 0.08 + Vector((0.0, 0.0, 0.28))
        q_slash = Quaternion((0.0, 0.0, 1.0), B3_ANG + math.radians(18.0 - 205.0 * u_slash)) @ Quaternion((1.0, 0.0, 0.0), math.radians(16.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(-10.0)) @ flat_x
        bake_kf(S1_CARD, f, loc=p_slash, rot_q=q_slash, scl=(1.08, 1.08, 1.08))
    else:
        # f37.5 -> f42.35: whips right-to-left straight across camera lens sealing f42.0-42.35 with tactile white border/pip glint!
        p_s_end = BUKAN_ORIGIN + B3_RIGHT * (BUKAN_W + 0.55) + B3_FWD * 0.08 + Vector((0.0, 0.0, 0.28))
        q_s_end = Quaternion((0.0, 0.0, 1.0), B3_ANG - math.radians(187.0)) @ Quaternion((1.0, 0.0, 0.0), math.radians(16.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(-10.0)) @ flat_x
        loc_x = 0.56 - 0.52 * ss(39.8, 42.35, f)
        p_lw, q_lw = lens_wipe_pose(cp, cq, loc_x, tilt_deg=-16.0)
        wb = ss(37.5, 40.0, f)
        sc_w = 1.08 - 0.08 * wb
        bake_kf(S1_CARD, f, loc=p_s_end.lerp(p_lw, wb), rot_q=q_s_end.slerp(q_lw, wb), scl=(sc_w, sc_w, sc_w))

    # 5. STAGE 2 ANIMATION: Bright Studio Curved Poker Felt + 16-Chip Precision Cascade + 'cuman CUAN' + f76 Card Wipe!
    # 16 milled monochrome chips glide smoothly along the curved lane & snap into two crisp 8-chip flank towers!
    for ch, side, idx, t_phi, t_r in S2_CHIPS:
        t0 = 43.0 + idx * 0.75
        u_ch = ease_out_cubic(t0, t0 + 8.5, f)
        # Glide cleanly from center arc outward to flank tower position, lifting seamlessly onto stack height!
        phi_c = side * (2.0 + (abs(t_phi) - 2.0) * u_ch)
        r_c = 8.20 + (t_r - 8.20) * (u_ch ** 0.85)
        z_target = 0.048 + idx * 0.102
        z_c = 0.048 + (z_target - 0.048) * ss(0.55, 1.0, u_ch) + 0.18 * math.sin(math.pi * u_ch) * (idx / 8.0)
        bake_kf(ch, f, loc=arc_pt(r_c, phi_c, z_c), rot_e=(0.0, 0.0, math.radians(-phi_c + side * 240.0 * u_ch + idx * 22.0)))

    # Hefty Art-Deco matte-black 'CUAN' pops upright on Beat 2 (f46..f54)!
    for fg, base_p, phi_i, idx in S2_CUAN_OBJS:
        dt = f - (45.8 + idx * 1.15)
        a = spring_pop(dt, decay=0.36, freq=0.56)
        sz = 1.0 + (0.16 * math.exp(-0.28 * dt) * math.sin(0.65 * dt) if dt > 0.0 else 0.0)
        q_arc = Quaternion((0.0, 0.0, 1.0), -math.radians(phi_i))
        q_pop = Quaternion((1.0, 0.0, 0.0), math.radians(-90.0 * (1.0 - a)))
        bake_kf(fg, f, loc=base_p, rot_q=q_arc @ q_pop, scl=(1.0 / math.sqrt(sz), 1.0 / math.sqrt(sz), sz))

    # 'cuman' crisp white foreground script reveal (f46..f54)
    SOCK_CUMAN_REV.default_value = -0.02 + 1.07 * ss(46.0, 54.0, f)
    SOCK_CUMAN_REV.keyframe_insert('default_value', frame=f)

    # Stage 2 Hero Black Diamond Card: clears off lens (f42.65..46) -> banks smoothly across lane -> kicks airborne -> f76 physical lens-wipe!
    if f <= 46.0:
        loc_x = -0.08 - 0.72 * ss(42.65, 45.8, f)
        p_lw, q_lw = lens_wipe_pose(cp, cq, loc_x, tilt_deg=-16.0)
        bake_kf(S2_CARD, f, loc=p_lw, rot_q=q_lw, scl=(1.0, 1.0, 1.0))
    elif f <= 70.5:
        u_s2 = ease_out_cubic(46.0, 70.5, f)
        phi_c = -18.0 + 36.0 * u_s2
        r_c = 7.75 - 0.15 * math.sin(math.pi * u_s2)
        bank_c = math.radians(-14.0 * math.sin(math.pi * u_s2) - 8.0 * (1.0 - u_s2))
        pitch_c = math.radians(10.0 * math.sin(math.pi * u_s2))
        z_c = max(0.32, 0.14 + 1.25 * (0.56 * abs(math.sin(pitch_c)) + 0.39 * abs(math.sin(bank_c))))
        q_c = Quaternion((0.0, 0.0, 1.0), math.radians(-phi_c + 200.0 * u_s2)) @ Quaternion((0.0, 1.0, 0.0), bank_c) @ Quaternion((1.0, 0.0, 0.0), pitch_c) @ flat_x
        bake_kf(S2_CARD, f, loc=arc_pt(r_c, phi_c, z_c), rot_q=q_c, scl=(1.25, 1.25, 1.25))
    else:
        # f70.5 -> f76.35: kicks airborne and whips flat across lens sealing f76.0-76.35 cleanly!
        p_s2_end = arc_pt(7.75, 18.0, 0.36)
        q_s2_end = Quaternion((0.0, 0.0, 1.0), math.radians(182.0)) @ flat_x
        loc_x = -0.58 + 0.50 * ss(73.5, 76.35, f)
        p_lw, q_lw = lens_wipe_pose(cp, cq, loc_x, tilt_deg=16.0)
        wb = ss(70.5, 73.8, f)
        sc_w = 1.25 - 0.25 * wb
        bake_kf(S2_CARD, f, loc=p_s2_end.lerp(p_lw, wb), rot_q=q_s2_end.slerp(q_lw, wb), scl=(sc_w, sc_w, sc_w))

    # 6. STAGE 3 ANIMATION: Stark Obsidian Void + 100% Cleared Empty Ring + Solitary 'ONE' + Survivor Card!
    # Lens-wipe continuation card exits crisply off-right (f76.65..f78.0 -> dramatic f78 unveil!)
    loc_x3 = -0.04 + 0.95 * ss(76.65, 78.0, f)
    p_w3, q_w3 = lens_wipe_pose(cp, cq, loc_x3, tilt_deg=16.0)
    bake_kf(S3_WIPE_CARD, f, loc=p_w3, rot_q=q_w3, scl=(1.0, 1.0, 1.0))

    # Top accent "I'm the" reveals cleanly (f78..f86)
    SOCK_IMTHE_REV.default_value = -0.02 + 1.07 * ss(78.0, 86.0, f)
    SOCK_IMTHE_REV.keyframe_insert('default_value', frame=f)

    # Colossal solitary matte-white 'ONE' stays cleanly buried (-2.95m & hidden until f81) so f78 is 100% spotless empty ring!
    for fg, lx0, idx in S3_ONE_OBJS:
        dt = f - (81.0 + idx * 0.90)
        a = spring_pop(dt, decay=0.40, freq=0.52)
        z_o = -2.95 + 2.955 * min(1.02, a) if dt > 0.0 else -2.95
        bake_kf(fg, f, loc=STAGE_3 + Vector((lx0, 0.40, z_o)), rot_e=(0.0, 0.0, 0.0))

    # Bottom ring calligraphic 'gaada lawan' writes cleanly along empty front ring (f88..f99)
    SOCK_GAADA_REV.default_value = -0.02 + 1.07 * ss(88.0, 99.0, f)
    SOCK_GAADA_REV.keyframe_insert('default_value', frame=f)

    # Hero Survivor Black Diamond Card glides in from right (f84..f93) & plants cleanly upright at a cocky 10 deg stance beside ONE!
    u_sv = ease_out_cubic(84.0, 93.0, f)
    sv_scl = 1.05
    sv_tilt = math.radians(-10.0)  # Cocky 10-deg lean toward right edge beside ONE
    # Exact zero-floor-clipping Z: half_height=0.56*1.05=0.588, half_w=0.39*1.05=0.410 -> center z = 0.588*cos(10) + 0.410*sin(10) = 0.650!
    sv_rest = STAGE_3 + Vector((2.68, 0.15, 0.652))
    sv_start = STAGE_3 + Vector((6.20, -0.65, 1.35))
    q_sv_rest = Quaternion((0.0, 0.0, 1.0), math.radians(-12.0)) @ Quaternion((0.0, 1.0, 0.0), sv_tilt)
    q_sv_start = Quaternion((0.0, 0.0, 1.0), math.radians(150.0)) @ Quaternion((1.0, 0.0, 0.0), math.radians(-55.0))
    bake_kf(S3_SURVIVOR_CARD, f, loc=sv_start.lerp(sv_rest, u_sv), rot_q=q_sv_start.slerp(q_sv_rest, u_sv), scl=(sv_scl, sv_scl, sv_scl))

# Enforce LINEAR interpolation strictly across BOTH sub-frame cut guards (42.35->42.65 & 76.35->76.65)!
for obj_chk in (cam_obj, S1_CARD, S2_CARD, S3_WIPE_CARD):
    if obj_chk.animation_data and obj_chk.animation_data.action:
        act = obj_chk.animation_data.action
        fcurves = []
        if hasattr(act, 'fcurves'):
            fcurves = list(act.fcurves)
        elif hasattr(act, 'layers'):
            for lay in act.layers:
                for strip in lay.strips:
                    for bag in strip.channelbags:
                        fcurves.extend(bag.fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if (42.0 <= kp.co.x <= 43.0) or (76.0 <= kp.co.x <= 77.0):
                    kp.interpolation = 'LINEAR'

# ==============================================================================
# AUTOMATED FRAMING QA (world_to_camera_view)
# ==============================================================================
sc.render.resolution_x, sc.render.resolution_y = RES_W, RES_H


def check_bounds(f, label, world_pts, margin=0.03):
    sc.frame_set(int(f), subframe=f - int(f))
    xs, ys, zs = [], [], []
    for pt in world_pts:
        co = world_to_camera_view(sc, cam_obj, pt)
        xs.append(co.x)
        ys.append(co.y)
        zs.append(co.z)
    ok = all(z > 0.05 for z in zs) and min(xs) >= margin and max(xs) <= (1.0 - margin) and min(ys) >= margin and max(ys) <= (1.0 - margin)
    print(f'[QA f={f:06.2f}] {label:<18} {"OK" if ok else "CLIP!"}  x=[{min(xs):.2f}, {max(xs):.2f}]  y=[{min(ys):.2f}, {max(ys):.2f}]  z_min={min(zs):.2f}')
    return ok


print('=== PART 3 CAMERA & FRAMING QA ===')
check_bounds(34.0, 'KERJA', [KERJA_CENTER - B3_RIGHT * (KER_W * 0.5), KERJA_CENTER + B3_RIGHT * (KER_W * 0.5) + Vector((0, 0, KER_H))])
check_bounds(34.0, 'fokus ku', [S1_FOKUS.location, S1_FOKUS.location + B3_RIGHT * 2.25])
check_bounds(34.0, 'bukan perempuan', [BUKAN_ORIGIN, BUKAN_ORIGIN + B3_RIGHT * BUKAN_W])
check_bounds(60.0, 'CUAN', [arc_pt(9.50, CUAN_PHI0, 0.05), arc_pt(9.50, CUAN_PHI1, 0.05), arc_pt(9.50, 0.0, CUAN_H)])
check_bounds(60.0, 'cuman', [S2_CUMAN_POS, S2_CUMAN_POS + Vector((1.95, 0.0, 0.02))])
check_bounds(106.0, "I'm the", [STAGE_3 + Vector((-1.025, 0.25, 2.74)), STAGE_3 + Vector((1.025, 0.25, 3.16))])
check_bounds(106.0, 'ONE', [STAGE_3 + Vector((-ONE_W * 0.5, 0.40, 0.05)), STAGE_3 + Vector((ONE_W * 0.5, 0.40, ONE_H))])
check_bounds(106.0, 'gaada lawan', [STAGE_3 + Vector((-1.825, -2.08, 0.02)), STAGE_3 + Vector((1.825, -2.08, 0.02))])
check_bounds(106.0, 'SurvivorCard', [STAGE_3 + Vector((2.25, 0.15, 0.08)), STAGE_3 + Vector((3.10, 0.15, 1.24))])

# ==============================================================================
# RENDER SETUP (Cycles HIP GPU + Adaptive Sampling + OIDN + AgX High Contrast)
# ==============================================================================
r = sc.render
r.engine = 'CYCLES'
cy = sc.cycles
cy.samples = SPP
cy.use_adaptive_sampling = True
cy.adaptive_threshold = ADAPT_THRESH
cy.use_denoising = True
cy.max_bounces = 4
cy.diffuse_bounces = 3
cy.glossy_bounces = 2
cy.transmission_bounces = 0
cy.transparent_max_bounces = 48

if THREADS > 0:
    r.threads_mode = 'FIXED'
    r.threads = THREADS

if FORCE_DEVICE == 'CPU':
    cy.device = 'CPU'
else:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'HIP'
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = (dev.type == 'HIP')
        if any(dev.type == 'HIP' for dev in prefs.devices):
            cy.device = 'GPU'
    except Exception as exc:
        print('HIP setup note:', exc)
print(f'RENDER DEVICE: {cy.device}  RES: {RES_W}x{RES_H}  SPP: {SPP}')

r.use_motion_blur = True
r.motion_blur_shutter = 0.26
r.motion_blur_position = 'CENTER'
r.use_persistent_data = True
r.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - High Contrast'

if SAVE_BLEND:
    os.makedirs(os.path.dirname(os.path.abspath(SAVE_BLEND)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SAVE_BLEND))

if DRY_RUN:
    print('DRY RUN COMPLETE — exiting before render.')
    sys.exit(0)

os.makedirs(OUT_DIR, exist_ok=True)
frames_to_render = FRAME_LIST if FRAME_LIST is not None else list(range(F_START, F_END + 1, STEP))
rendered_paths = []
for f in frames_to_render:
    sc.frame_set(f)
    fp = os.path.join(OUT_DIR, f'f_{f:04d}.png')
    r.filepath = fp
    bpy.ops.render.render(write_still=True)
    rendered_paths.append((f, fp))

# Optional 4x4 contact sheet assembly
if CONTACT_OUT and len(rendered_paths) > 0:
    import numpy as np
    cols = 4
    rows = math.ceil(len(rendered_paths) / cols)
    sheet = np.zeros((rows * RES_H, cols * RES_W, 4), dtype=np.float32)
    sheet[:, :, 3] = 1.0
    for idx, (fnum, fp) in enumerate(rendered_paths):
        img = bpy.data.images.load(fp)
        arr = np.array(img.pixels[:], dtype=np.float32).reshape((RES_H, RES_W, 4))
        bpy.data.images.remove(img)
        r_idx = idx // cols
        c_idx = idx % cols
        y_top = (rows - 1 - r_idx) * RES_H
        sheet[y_top:y_top + RES_H, c_idx * RES_W:(c_idx + 1) * RES_W, :] = arr
        sheet[y_top:y_top + 2, c_idx * RES_W:(c_idx + 1) * RES_W, :3] = 0.85
        sheet[y_top:y_top + RES_H, c_idx * RES_W:c_idx * RES_W + 2, :3] = 0.85
    os.makedirs(os.path.dirname(os.path.abspath(CONTACT_OUT)), exist_ok=True)
    out_img = bpy.data.images.new('ContactSheet', width=cols * RES_W, height=rows * RES_H, alpha=False)
    out_img.pixels.foreach_set(sheet.ravel())
    out_img.filepath_raw = os.path.abspath(CONTACT_OUT)
    out_img.file_format = 'PNG'
    out_img.save()
    print('SAVED CONTACT SHEET:', os.path.abspath(CONTACT_OUT))

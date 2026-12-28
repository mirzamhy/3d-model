"""Tenxi & dia — 'Makasih Tuhan' — Part 2 (00:05.0 - 00:10.0) Clay Previs: 'THE DEALER'S SNAP: PART 2'.

Seamless continuation from Part 1 f119 (24 fps, 134 BPM: 1 beat = 10.75f, 1 bar = 43f).
  - f0..f9.5   : Exact pixel handoff from Part 1 f119 -> camera punches through blazing slit -> white flash swap
  - f10..f43.3 : Beat 1 ('kejar semua PELUANG') bright studio + 3 sliding gates -> overhead spinning white chip (42% H)
  - f43.6..f74 : Beat 2 ('sekarang ku MENANG') circular contour match-cut -> white coupe rim (42% H) -> dark obsidian club
  - f75..f119  : Beat 3 ('ambil gelas ku TUANG') 40-deg orbit -> luxury bottle pour + viscous clay ribbon + crown splash

Usage:
  blender -b --factory-startup --python dealer_snap_part2.py -- \
      --out <dir> [--res 640x360] [--spp 12] [--thresh 0.04] [--device GPU|CPU] \
      [--frames 0-119] [--list 0,6,10,...] [--contact <sheet.png>] [--save <file.blend>] [--dry-run]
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


OUT_DIR = get_arg('--out', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frame', 'part2_qc_v1'))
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

random.seed(268)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 24
sc.frame_start = 0
sc.frame_end = 119

# ---------- Stage Anchors & Cut Boundaries ----------
STAGE_A = Vector((0.0, 45.0, 0.0))   # Exact Part 1 Act II coordinates for 1:1 f119 -> f0 handoff!
STAGE_B = Vector((0.0, 0.0, 0.0))    # Bright Studio White + 3 Sliding Gates + PELUANG + Spinning Chip
STAGE_C = Vector((0.0, 90.0, 0.0))   # Pitch-Black Obsidian Club Void + Coupe + MENANG + Bottle Pour + TUANG

CUT1_MID = 9.50   # White-slit flood swap: Stage A (<=9.35) -> Stage B (>=9.65)
CUT2_MID = 43.50  # Circular contour match-cut: Spinning Chip (<=43.35) -> Coupe Rim (>=43.65)

# Exact 42% frame height overhead math (lens=28mm, sensor 36x20.25mm):
# H_vis = D * (20.25 / 28.0) -> R = 0.21 * H_vis -> D = R / 0.151875
MATCH_R = 0.76
MATCH_LENS = 28.0
MATCH_DIST = MATCH_R / (0.21 * (20.25 / MATCH_LENS))  # 5.004115 m

# Beat 3 orbit frame basis (38 deg rightward around STAGE_C)
B3_ANG = math.radians(38.0)
B3_BACK = Vector((math.sin(B3_ANG), -math.cos(B3_ANG), 0.0)).normalized()
B3_FWD = -B3_BACK
B3_RIGHT = Vector((math.cos(B3_ANG), math.sin(B3_ANG), 0.0)).normalized()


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


def spring_pop(dt, decay=0.34, freq=0.56):
    if dt <= 0.0:
        return 0.0
    return 1.0 - math.exp(-decay * dt) * math.cos(freq * dt)


# ---------- Materials (Monochrome High-Contrast Clay & Glossy Liquid-Clay, Blender 5.2 safe) ----------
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


def make_emissive(name, strength=1.0, col=(1.0, 0.99, 0.97)):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
    bsdf.inputs['Emission Color'].default_value = (*col, 1.0)
    bsdf.inputs['Emission Strength'].default_value = strength
    return m, bsdf.inputs['Emission Strength']


def make_gallery_halo_material(name='Mat_GalleryHalo'):
    """Seamless radial spotlight halo disc: luminous soft alabaster core melting to 0.0 pure black edge!"""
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
    mult.inputs[1].default_value = 0.0  # Keyframed strength!

    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], grad.inputs['Vector'])
    nt.links.new(grad.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Emission Color'])
    nt.links.new(ramp.outputs['Color'], mult.inputs[0])
    nt.links.new(mult.outputs['Value'], bsdf.inputs['Emission Strength'])
    return m, mult.inputs[1]


def make_pour_liquid_material(name='Mat_PourLiquid'):
    """Mirror-gloss dark obsidian wine liquid-clay with dual-end fixed-topology RevealUV mask (head_u & tail_u)!"""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    out_node = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    # Deep glossy dark burgundy-obsidian clay (stays monochrome-luxe, catches razor bright specular!)
    bsdf.inputs['Base Color'].default_value = (0.016, 0.014, 0.018, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.045
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 1.0
        bsdf.inputs['Coat Roughness'].default_value = 0.03
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.85

    # Subtle glossy viscous ripple bump
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 14.0
    ns.inputs['Detail'].default_value = 2.0
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.04
    bmp.inputs['Distance'].default_value = 0.02
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    nt.links.new(ns.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])

    # Dual-end mask: visible where tail_u < uv.x < head_u
    uv = nt.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'RevealUV'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')

    val_head = nt.nodes.new('ShaderNodeValue')
    val_head.outputs[0].default_value = 0.0
    val_tail = nt.nodes.new('ShaderNodeValue')
    val_tail.outputs[0].default_value = 0.0

    sub_h = nt.nodes.new('ShaderNodeMath')
    sub_h.operation = 'SUBTRACT'
    mr_h = nt.nodes.new('ShaderNodeMapRange')
    mr_h.clamp = True
    mr_h.inputs['From Min'].default_value = -0.02
    mr_h.inputs['From Max'].default_value = 0.02

    sub_t = nt.nodes.new('ShaderNodeMath')
    sub_t.operation = 'SUBTRACT'
    mr_t = nt.nodes.new('ShaderNodeMapRange')
    mr_t.clamp = True
    mr_t.inputs['From Min'].default_value = -0.02
    mr_t.inputs['From Max'].default_value = 0.02

    mul_m = nt.nodes.new('ShaderNodeMath')
    mul_m.operation = 'MULTIPLY'

    trans = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')

    nt.links.new(uv.outputs['UV'], sep.inputs['Vector'])
    nt.links.new(val_head.outputs[0], sub_h.inputs[0])
    nt.links.new(sep.outputs['X'], sub_h.inputs[1])
    nt.links.new(sub_h.outputs['Value'], mr_h.inputs['Value'])

    nt.links.new(sep.outputs['X'], sub_t.inputs[0])
    nt.links.new(val_tail.outputs[0], sub_t.inputs[1])
    nt.links.new(sub_t.outputs['Value'], mr_t.inputs['Value'])

    nt.links.new(mr_h.outputs['Result'], mul_m.inputs[0])
    nt.links.new(mr_t.outputs['Result'], mul_m.inputs[1])
    nt.links.new(mul_m.outputs['Value'], mix.inputs['Fac'])
    nt.links.new(trans.outputs['BSDF'], mix.inputs[1])
    nt.links.new(bsdf.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out_node.inputs['Surface'])
    return m, val_head.outputs[0], val_tail.outputs[0]


# Core clay & sculptural materials (matching Part 1 exact tonal DNA!)
M_WHITE = make_clay('Clay_White', 0.86, rough=0.62, bump_str=0.08)
M_CRISP_W = make_clay('Clay_CrispWhite', 0.93, rough=0.50, bump_str=0.04)
M_COUPE_W = make_clay('Clay_CoupeWhite', 0.81, rough=0.40, tint=(0.985, 0.972, 0.955), bump_str=0.03, coat=0.25, coat_rough=0.18)
M_FASHION_W = make_clay('Clay_FashionWhite', 0.93, rough=0.42, bump_str=0.04, coat=0.24, coat_rough=0.20)
M_MID = make_clay('Clay_Mid', 0.24, rough=0.64, bump_str=0.08)
M_FELT = make_clay('Clay_Felt', 0.017, rough=0.95, tint=(1.0, 1.0, 1.0), bump_str=0.14, bump_scale=28.0)
M_BLACK = make_clay('Clay_Black', 0.024, rough=0.40, tint=(1.0, 1.0, 1.0), bump_str=0.06, coat=0.18)
M_SLATE = make_clay('Clay_Slate', 0.022, rough=0.52, tint=(0.98, 0.99, 1.0), bump_str=0.07, coat=0.15)
M_SLAB = make_clay('Clay_Slab', 0.028, rough=0.44, tint=(0.98, 0.99, 1.0), bump_str=0.07, coat=0.18)
M_SLAB_TRIM = make_clay('Clay_SlabTrim', 0.052, rough=0.34, tint=(0.98, 0.99, 1.0), bump_str=0.05, coat=0.28)
M_OBSIDIAN = make_clay('Clay_ObsidianPlinth', 0.012, rough=0.88, tint=(0.98, 0.99, 1.0), bump_str=0.08, bump_scale=18.0, coat=0.0)
M_TEASE_DARK = make_clay('Clay_TeaseDark', 0.062, rough=0.24, tint=(0.96, 0.98, 1.0), bump_str=0.02, coat=0.62, coat_rough=0.14)
M_BOTTLE = make_clay('Clay_SatinBottle', 0.024, rough=0.16, tint=(0.98, 0.99, 1.0), bump_str=0.02, coat=0.88, coat_rough=0.08)
M_LIQ_SOLID = make_clay('Clay_LiquidSolid', 0.015, rough=0.045, tint=(1.0, 0.96, 0.98), bump_str=0.02, coat=1.0, coat_rough=0.03)
# Deep velvet matte-charcoal plinth (zero silver glare washout -> 3x sharper contrast for 'sekarang ku' & 'ambil gelas ku'!)
_obs_bsdf = next(n for n in M_OBSIDIAN.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
if 'Specular IOR Level' in _obs_bsdf.inputs:
    _obs_bsdf.inputs['Specular IOR Level'].default_value = 0.05

M_SLIT, SOCK_SLIT_E = make_emissive('Glow_Slit', strength=20.0, col=(1.0, 0.99, 0.97))
M_SEAM, SOCK_SEAM_E = make_emissive('Glow_Seam', strength=5.5, col=(0.96, 0.98, 1.0))
M_HALO, SOCK_HALO_E = make_gallery_halo_material('Mat_GalleryHalo')
M_POUR, SOCK_POUR_HEAD, SOCK_POUR_TAIL = make_pour_liquid_material('Mat_PourLiquid')

# Fixed-topology shader-reveal brush script materials (ZERO Cycles topology warnings!)
M_KEJAR_REV, SOCK_KEJAR_REV = TG.make_reveal_material('Rev_Kejar', base_val=0.93, rough=0.48, edge_soft=0.015)
M_SEK_REV, SOCK_SEK_REV = TG.make_reveal_material('Rev_Sekarang', base_val=0.93, rough=0.46, edge_soft=0.015)
M_AMBIL_REV, SOCK_AMBIL_REV = TG.make_reveal_material('Rev_Ambil', base_val=0.93, rough=0.46, edge_soft=0.015)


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


def make_torus(name, loc, R, r, mat, rot=(0, 0, 0), parent=None, segs=64):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=R, minor_radius=r, major_segments=segs, minor_segments=16, location=loc, rotation=rot
    )
    o = bpy.context.object
    o.name = name
    finish_mesh(o, mat, 0.0)
    o.parent = parent
    return o


def make_lathe(name, profile_rz, mat, segs=72, closed_cap_top=False, closed_cap_bot=True, parent=None):
    """Build ultra-smooth spun sculptural ceramic/clay mesh from (r, z) profile points."""
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        rr = max(0.001, r)
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            ring.append(bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((a[k], a[kn], b[kn], b[k]))
            f.smooth = True
    if closed_cap_bot:
        f = bm.faces.new(rings[0][::-1])
        f.smooth = False
    if closed_cap_top:
        f = bm.faces.new(rings[-1])
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    sc.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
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
    """Exact Part 1 sculpted matte-black clay playing card (pierced diamond, proud white border & pips)."""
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


def build_spin_chip(name, loc, r=MATCH_R, h=0.16):
    """High-precision milled white poker chip sized to EXACT MATCH_R=0.76m for contour match-cut!"""
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    root.location = loc
    # Main luminous white body (top surface at local z = +h/2)
    make_cyl(name + '_body', (0, 0, 0), r, h, M_CRISP_W, bev=0.022, parent=root, n=72)
    # Recessed dark inner contrast ring + inner white ring -> spins into an Art-Deco concentric circle!
    make_torus(name + '_ring_out', (0, 0, h * 0.485), r * 0.78, 0.026, M_BLACK, parent=root, segs=72)
    make_torus(name + '_ring_in', (0, 0, h * 0.485), r * 0.52, 0.018, M_MID, parent=root, segs=64)
    # 12 precision dark milled rim notches around circumference (motion-blur into crisp dark-accented white rim!)
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        make_box(
            f'{name}_n{k}',
            (math.cos(ang) * r * 0.90, math.sin(ang) * r * 0.90, 0.0),
            (r * 0.16, r * 0.095, h * 0.96),
            M_BLACK,
            bev=0.006,
            rot=(0.0, 0.0, ang),
            parent=root,
        )
    # Center sculpted diamond emblem
    em = TG.build_plaque(name + '_Dia', [TG.suit_contour('diamond', 0.0, 0.0, 0.16)], depth=0.022, mat=M_BLACK, bevel_depth=0.004)
    em.parent = root
    em.rotation_euler = (-math.pi * 0.5, 0.0, 0.0)
    em.location = (0.0, 0.0, h * 0.49)
    return root


def build_coupe_glass(name, loc, mat=M_COUPE_W, scale=1.0, add_rim_accent=False):
    """Sleek Art-Deco sculptural matte-pearl coupe wine glass with EXACT rim radius R=0.76m at z=1.72m!"""
    profile = [
        (0.01, 0.00),
        (0.49, 0.00),
        (0.51, 0.022),
        (0.49, 0.055),
        (0.14, 0.095),
        (0.068, 0.16),
        (0.056, 0.65),
        (0.062, 1.06),
        (0.105, 1.16),
        (0.28, 1.21),
        (0.54, 1.29),
        (0.69, 1.43),
        (0.750, 1.58),
        (MATCH_R, 1.70),       # Outer rim right at 0.76m!
        (MATCH_R - 0.016, 1.722),  # Rounded rim lip crest at exact z=1.72m!
        (MATCH_R - 0.036, 1.702),  # Inner lip turn
        (0.708, 1.58),
        (0.648, 1.44),
        (0.505, 1.32),
        (0.24, 1.24),
        (0.01, 1.215),         # Smooth flat-dish bowl bottom
    ]
    obj = make_lathe(name, profile, mat, segs=80, closed_cap_top=True, closed_cap_bot=True)
    obj.location = loc
    obj.scale = (scale, scale, scale)
    if add_rim_accent:
        # Crisp hairline recessed dark-charcoal inner rim collar so coupe bowl silhouette pops cleanly against white MENANG!
        rim_acc = make_torus(name + '_RimLine', (0.0, 0.0, 1.718), MATCH_R - 0.024, 0.010, M_BLACK, parent=obj, segs=80)
        rim_acc.scale = (1.0, 1.0, 0.8)
    return obj


def build_wine_bottle(name):
    """High-fashion satin-obsidian sculptural wine bottle with crisp white architectural neck collar & blank label!

    Local origin at center of bottle base (z=0); mouth lip sits cleanly at local (0, 0, 2.38).
    """
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    root.rotation_mode = 'QUATERNION'

    # Bottle profile (slender luxury Champagne/Burgundy silhouette, height=2.38m, body radius=0.33m)
    prof = [
        (0.01, 0.00),
        (0.31, 0.00),
        (0.335, 0.05),
        (0.340, 0.25),
        (0.340, 1.22),
        (0.325, 1.42),
        (0.255, 1.60),
        (0.165, 1.76),
        (0.122, 1.94),
        (0.115, 2.26),
        (0.132, 2.31),
        (0.134, 2.36),
        (0.116, 2.38),
        (0.082, 2.38),
        (0.075, 2.15),
    ]
    make_lathe(name + '_Body', prof, M_BOTTLE, segs=64, closed_cap_top=False, closed_cap_bot=True, parent=root)

    # Crisp matte-white luxury foil collar around upper neck (instant silhouette readability!)
    neck_band = [
        (0.120, 2.02),
        (0.123, 2.25),
        (0.136, 2.29),
        (0.138, 2.33),
        (0.119, 2.33),
        (0.116, 2.02),
    ]
    make_lathe(name + '_NeckCollar', neck_band, M_CRISP_W, segs=64, closed_cap_top=True, closed_cap_bot=True, parent=root)

    # Minimalist high-fashion blank matte-white architectural wrap label band around torso (z=0.52..1.04)
    lbl_prof = [
        (0.345, 0.52),
        (0.348, 0.535),
        (0.348, 1.025),
        (0.345, 1.04),
    ]
    make_lathe(name + '_Label', lbl_prof, M_CRISP_W, segs=64, closed_cap_top=False, closed_cap_bot=False, parent=root)
    # Subtle crisp black micro-divider band inside label
    make_lathe(name + '_LabelLine', [(0.351, 0.62), (0.351, 0.645)], M_BLACK, segs=64, closed_cap_top=False, closed_cap_bot=False, parent=root)
    return root


def build_pour_ribbon(name, p_lip, p_impact, mat, steps=48, rings=16):
    """Static fixed-topology parabolic viscous liquid-clay pour tube with 'RevealUV' uv.x in [0, 1]."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new('RevealUV')

    # Smooth ballistic gravity arc from tilted bottle lip down into center of coupe bowl
    # Horizontal velocity v0 along (p_impact - p_lip).xy, smooth gravity drop in Z
    pts = []
    rads = []
    for i in range(steps + 1):
        u = i / steps
        # Parabolic drop: linear in XY, quadratic accelerating gravity in Z!
        px = p_lip.x + (p_impact.x - p_lip.x) * (u ** 0.82)
        py = p_lip.y + (p_impact.y - p_lip.y) * (u ** 0.82)
        pz = p_lip.z + (p_impact.z - p_lip.z) * (0.28 * u + 0.72 * u * u)
        pts.append(Vector((px, py, pz)))
        # Lush sculptural liquid stream: thick glossy neck (0.078), sleek waist (0.058), flared bowl impact (0.086)!
        rad = 0.078 * (1.0 - u) + 0.086 * u - 0.024 * math.sin(math.pi * u)
        rads.append(rad)

    ring_verts = []
    for i in range(steps + 1):
        p_prev = pts[max(0, i - 1)]
        p_next = pts[min(steps, i + 1)]
        tang = (p_next - p_prev).normalized()
        ref = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.9 else Vector((1.0, 0.0, 0.0))
        side = tang.cross(ref).normalized()
        norm = side.cross(tang).normalized()
        ring = []
        for k in range(rings):
            ang = 2.0 * math.pi * k / rings
            pos = pts[i] + (side * math.cos(ang) + norm * math.sin(ang)) * rads[i]
            ring.append(bm.verts.new(pos))
        ring_verts.append(ring)

    for i in range(steps):
        u0, u1 = i / steps, (i + 1) / steps
        r0, r1 = ring_verts[i], ring_verts[i + 1]
        for k in range(rings):
            kn = (k + 1) % rings
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.smooth = True
            for lp, uvx in zip(f.loops, (u0, u0, u1, u1)):
                lp[uv_layer].uv = (uvx, 0.5)

    for end_r, uvx, rev in ((ring_verts[0], 0.0, True), (ring_verts[-1], 1.0, False)):
        f = bm.faces.new(end_r[::-1] if rev else end_r)
        f.smooth = True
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


# ==============================================================================
# STAGE A: EXACT PART 1 f119 HANDOFF + SLIT PUNCH (f0..f9.35, at STAGE_A)
# ==============================================================================
STAGE_A_START = len(sc.collection.objects)

make_box('A_Slate_L', STAGE_A + Vector((-7.045, -5.6, -0.35)), (14.0, 11.1, 0.70), M_SLATE, bev=0.018)
make_box('A_Slate_R', STAGE_A + Vector((7.045, -5.6, -0.35)), (14.0, 11.1, 0.70), M_SLATE, bev=0.018)
make_box('A_Slate_BackL', STAGE_A + Vector((-7.045, 5.8, -0.35)), (14.0, 10.1, 0.70), M_SLATE, bev=0.018)
make_box('A_Slate_BackR', STAGE_A + Vector((7.045, 5.8, -0.35)), (14.0, 10.1, 0.70), M_SLATE, bev=0.018)
make_box('A_Slate_SlotFloor', STAGE_A + Vector((0.0, 0.35, -2.20)), (16.0, 2.0, 0.40), M_SLATE, bev=0.0)
make_box('A_Slate_SeamGlow', STAGE_A + Vector((0.0, 0.0, -0.04)), (0.09, 20.0, 0.03), M_SEAM, bev=0.0)

# Exact clamped SUSAH from Part 1 f119 (vise_u=1.0, PinchBulge=0.90, BuckleSag=0.72)
SUSAH_W, SUSAH_H = 4.60, 1.88
SUSAH_CRACKS = {
    0: [[(-0.34, 1.62), (-0.16, 1.38), (-0.32, 1.15), (-0.12, 0.92)]],
    1: [[(-0.24, 0.14), (-0.08, 0.42), (-0.18, 0.72)]],
    2: [[(0.28, 1.68), (0.14, 1.36), (0.30, 1.06), (0.14, 0.78)]],
    3: [[(0.24, 0.12), (0.16, 0.46), (0.36, 0.78), (0.20, 1.08)]],
    4: [[(0.32, 1.78), (0.22, 1.44), (0.38, 1.16), (0.24, 0.88)]],
}
susah_layout = TG.layout_word(
    'SUSAH', SUSAH_W, SUSAH_H,
    envelope=lambda u: (0.0, 1.0 - 0.06 * math.sin(u * 8.0)),
    suits=('oval',), tracking=0.04,
    jitter=[(1.0, 1.5), (0.96, -1.2), (1.02, 1.5), (0.98, -1.2), (1.0, 1.0)]
)
for i, (ch, contours, cx, lw) in enumerate(susah_layout):
    obj = TG.sculpt_clay(
        f'A_SUSAH_{i}_{ch}', contours, 0.56, M_WHITE,
        bevel=0.14, puff=0.15, dent=0.026, cracks=SUSAH_CRACKS.get(i, ()), seed=i + 31
    )
    min_z = min(v.co.z for v in obj.data.vertices)
    side_sign = -1.0 if i < 2 else (1.0 if i > 2 else 0.0)
    # Bake exact Part 1 f119 clamped bulge+buckle deformation directly into vertices!
    for v in obj.data.vertices:
        x_, y_, z_ = v.co.x, v.co.y, v.co.z - min_z
        hn = max(0.0, min(1.0, z_ / SUSAH_H))
        belly = math.sin(math.pi * hn)
        v1 = Vector((x_ * (0.86 + 0.06 * belly), y_ * (1.0 + 0.52 * belly), z_ * (1.0 + 0.08 * belly)))
        v2 = Vector((x_ - 0.10 * side_sign * hn * hn, y_ - 0.16 * belly, z_ * (0.97 + 0.03 * hn)))
        base = Vector((x_, y_, z_))
        v.co = base + (v1 - base) * 0.90 + (v2 - base) * 0.72
    obj.data.update()
    lx0 = cx - SUSAH_W * 0.5
    obj.location = STAGE_A + Vector((lx0 * 0.86, 0.30, 0.005))
    obj.rotation_euler = (0.0, math.radians((-2.0, 1.4, -1.6, 1.3, -2.0)[i]), math.radians((4.5, -3.5, 2.5, -4.5, 3.5)[i]))
    obj.scale = (0.90, 1.0, 1.04)


def build_stage_a_vise(name, sign):
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    make_box(name + '_Lower', (sign * 2.40, 0.70, 1.01), (4.80, 3.10, 2.02), M_SLAB, bev=0.065, parent=root)
    make_box(name + '_RailTrim', (sign * 0.12, 0.45, 1.01), (0.26, 2.85, 1.88), M_SLAB_TRIM, bev=0.055, parent=root)
    make_box(name + '_Upper', (sign * (3.17 - 1.495), 1.45, 5.42), (6.34, 1.90, 6.80), M_SLAB, bev=0.045, parent=root)
    make_box(name + '_Baffle', (sign * (4.00 - 1.495), 2.15, 4.20), (8.00, 0.50, 9.20), M_SLAB, bev=0.02, parent=root)
    return root


A_VISE_L = build_stage_a_vise('A_Vise_L', -1.0)
A_VISE_R = build_stage_a_vise('A_Vise_R', +1.0)
A_SLIT_PANEL = make_box('A_Slit_GlowPanel', STAGE_A + Vector((0.0, 3.15, 4.40)), (3.80, 0.12, 9.20), M_SLIT, bev=0.0)
A_SLIT_PANEL.visible_shadow = False
A_CARD = build_hero_card('A_WedgedCard')

STAGE_A_END = len(sc.collection.objects)


# ==============================================================================
# STAGE B: BRIGHT WHITE STUDIO + 3 SLIDING GATES + PELUANG + SPIN CHIP (f9.65..f43.35)
# ==============================================================================
STAGE_B_START = len(sc.collection.objects)

# Sleek dark charcoal architectural runway + circular chip pad tucked cleanly behind PELUANG at y=+34.5 (r=4.2m -> zero side bumps at f30, 100% seamless felt at f43!)
CHIP_Y = 34.5
make_box('B_Runway', STAGE_B + Vector((0.0, 11.2, -0.254)), (5.40, 34.4, 0.50), M_FELT, bev=0.025)
make_cyl('B_ChipPad', STAGE_B + Vector((0.0, CHIP_Y, -0.250)), 4.40, 0.50, M_FELT, bev=0.025, n=80)
# Crisp white architectural runway lane lines & subtle side guide curbs
make_box('B_Line_L', STAGE_B + Vector((-2.15, 10.2, 0.005)), (0.065, 31.0, 0.010), M_CRISP_W, bev=0.0)
make_box('B_Line_R', STAGE_B + Vector((+2.15, 10.2, 0.005)), (0.065, 31.0, 0.010), M_CRISP_W, bev=0.0)
make_box('B_CenterLine', STAGE_B + Vector((0.0, 7.8, 0.004)), (0.032, 23.0, 0.008), M_MID, bev=0.0)
# Subtle concentric crisp white target ring around the spinning chip pad (y=CHIP_Y)
make_torus('B_ChipRingOuter', STAGE_B + Vector((0.0, CHIP_Y, 0.006)), 1.95, 0.022, M_CRISP_W, segs=80)

# 3 Staggered Sliding Matte-Charcoal Architectural Gates (Territory Hijack)
B_GATES = []
for g_idx, gy in enumerate((4.0, 10.0, 16.0)):
    gl = bpy.data.objects.new(f'B_Gate{g_idx}_L', None)
    gr = bpy.data.objects.new(f'B_Gate{g_idx}_R', None)
    sc.collection.objects.link(gl)
    sc.collection.objects.link(gr)
    # Left panel extends to -X from inner face x=0; Right extends to +X from x=0
    make_box(f'B_G{g_idx}_LP', (-2.40, 0.0, 3.30), (4.80, 0.56, 6.60), M_SLAB, bev=0.04, parent=gl)
    make_box(f'B_G{g_idx}_LT', (-0.04, -0.29, 3.30), (0.09, 0.04, 6.50), M_CRISP_W, bev=0.008, parent=gl)
    make_box(f'B_G{g_idx}_RP', (+2.40, 0.0, 3.30), (4.80, 0.56, 6.60), M_SLAB, bev=0.04, parent=gr)
    make_box(f'B_G{g_idx}_RT', (+0.04, -0.29, 3.30), (0.09, 0.04, 6.50), M_CRISP_W, bev=0.008, parent=gr)
    B_GATES.append((gl, gr, gy))

# Crisp matte-white foreground floor script 'kejar semua' inlaid flush on dark runway (y=18.8, comfy lower-third below PELUANG!)
B_KEJAR = TG.build_brush_word(
    'B_Word_kejar', 'kejar semua', width=3.35, thickness=0.145, mat=M_KEJAR_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.04
)
B_KEJAR.location = STAGE_B + Vector((-1.675, 18.80, 0.015))

# Monumental sharp architectural matte-black 'PELUANG' (distinct from puffy TARUHAN: crisp beveled monolith + white offset halo!)
PEL_W, PEL_H = 6.10, 2.02
pel_layout = TG.layout_word(
    'PELUANG', PEL_W, PEL_H,
    envelope=lambda u: (0.0, 1.0 + 0.08 * math.cos(math.pi * (u - 0.5) * 1.4)),
    suits=('diamond', 'diamond'), tracking=0.042
)
B_PELUANG_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(pel_layout):
    # Sharp crisp architectural matte-black plaque monolith + subtle light-silver front bevel highlight + white backing halo
    fg = TG.build_plaque(f'B_PEL_{i}_{ch}', contours, depth=0.40, mat=M_BLACK, bevel_depth=0.024, bevel_res=3)
    inlay = TG.build_plaque(f'B_PEL_{i}_{ch}_in', contours, depth=0.020, mat=M_CRISP_W, offset=-0.055, y_shift=-0.215, bevel_depth=0.004)
    inlay.parent = fg
    inlay_k = TG.build_plaque(f'B_PEL_{i}_{ch}_ink', contours, depth=0.024, mat=M_BLACK, offset=-0.088, y_shift=-0.222, bevel_depth=0.003)
    inlay_k.parent = fg
    rim = TG.build_plaque(f'B_PEL_{i}_{ch}_rim', contours, depth=0.22, mat=M_CRISP_W, offset=0.068, y_shift=0.22, bevel_depth=0.012, bevel_res=2)
    rim.parent = fg
    B_PELUANG_OBJS.append((fg, cx - PEL_W * 0.5, i))

# Hero Black Diamond Card weaving through the 3 gates + sweeping past PELUANG
B_CARD = build_hero_card('B_HeroCard')

# Fast-spinning precision-milled white poker chip centered at (0, CHIP_Y) for EXACT 42% H contour match-cut!
B_CHIP = build_spin_chip('B_SpinChip', STAGE_B + Vector((0.0, CHIP_Y, 0.08)), r=MATCH_R, h=0.16)

STAGE_B_END = len(sc.collection.objects)


# ==============================================================================
# STAGE C: DARK OBSIDIAN CLUB VOID + COUPE + MENANG + BOTTLE POUR + TUANG (f43.65..f119)
# ==============================================================================
STAGE_C_START = len(sc.collection.objects)

# Circular dark matte-obsidian plinth + crisp white outer trim ring
make_cyl('C_Plinth', STAGE_C + Vector((0.0, 0.0, -0.45)), 4.40, 0.90, M_OBSIDIAN, bev=0.035, n=96)
make_torus('C_PlinthRingOut', STAGE_C + Vector((0.0, 0.0, 0.008)), 4.10, 0.022, M_CRISP_W, segs=96)
make_torus('C_PlinthRingMid', STAGE_C + Vector((0.0, 0.0, 0.006)), 1.95, 0.014, M_MID, segs=80)

# Seamless Radial Soft Gallery-Halo Backdrop Plane (orbits behind glass/pour axis -> ZERO black-on-black mush!)
bpy.ops.mesh.primitive_plane_add(size=10.5, location=STAGE_C + Vector((0.0, 5.2, 2.2)), rotation=(math.pi * 0.5, 0.0, 0.0))
C_HALO_PANEL = bpy.context.object
C_HALO_PANEL.name = 'C_GalleryHalo'
C_HALO_PANEL.data.materials.append(M_HALO)
C_HALO_PANEL.visible_shadow = False

# Sculptural Matte-Pearl Art-Deco Coupe Wine Glass dead-center at STAGE_C (rim r=0.76m @ z=1.72m, crisp dark hairline rim collar!)
C_COUPE = build_coupe_glass('C_CoupeGlass', STAGE_C, mat=M_COUPE_W, add_rim_accent=True)

# Hero Black Diamond Card leaning coolly at 22 deg against the coupe glass foot (zero floor/stem clipping!)
C_LEAN_CARD = build_hero_card('C_LeanCard')

# Beat 2: Foreground crisp white script 'sekarang ku' + High-fashion tall slender matte-white 'MENANG' cleanly clear of coupe bowl!
C_SEKARANG = TG.build_brush_word(
    'C_Word_sekarang', 'sekarang ku', width=2.65, thickness=0.135, mat=M_SEK_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.04
)
C_SEKARANG.location = STAGE_C + Vector((0.02, -1.18, 0.015))

MEN_W, MEN_H = 4.35, 2.18
men_layout = TG.layout_word('MENANG', MEN_W, MEN_H, envelope=lambda u: (0.0, 1.0), suits=('diamond',), tracking=0.055)
C_MENANG_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(men_layout):
    # Tall slender refined editorial matte-white clay + subtle matte-black shadow plate so MENANG separates sharply behind white coupe!
    obj = TG.sculpt_clay(
        f'C_MEN_{i}_{ch}', contours, 0.36, M_FASHION_W,
        bevel=0.06, puff=0.04, dent=0.008, seed=i + 50
    )
    min_z = min(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z -= min_z
    obj.data.update()
    bk = TG.sculpt_clay(
        f'C_MEN_{i}_{ch}_bk', contours, 0.22, M_BLACK,
        bevel=0.045, offset=0.055, y_shift=0.14, puff=0.01, dent=0.004, seed=i + 150
    )
    for v in bk.data.vertices:
        v.co.z -= min_z
    bk.data.update()
    bk.parent = obj
    C_MENANG_OBJS.append((obj, cx - MEN_W * 0.5, i))

# Beat 3: Luxury Satin-Obsidian Wine Bottle + Viscous Glossy Liquid-Clay Pour Ribbon + Rising Meniscus + Ripples + Crown Splash!
C_BOTTLE = build_wine_bottle('C_WineBottle')

# Bottle tilted +112 deg clockwise around +B3_FWD (neck 22 deg below horizontal pouring DOWN-RIGHT from upper-left base!)
BOTTLE_POUR_TILT = math.radians(112.0)
# Exact bottle lip world position during pour (above left-center of coupe bowl, x_ndc~0.35, y_ndc~0.68):
POUR_LIP_WORLD = STAGE_C - B3_RIGHT * 0.42 + Vector((0.0, 0.0, 2.42))
POUR_IMPACT_WORLD = STAGE_C + Vector((0.0, 0.0, 1.38))
C_POUR_RIBBON = build_pour_ribbon('C_PourRibbon', POUR_LIP_WORLD, POUR_IMPACT_WORLD, M_POUR, steps=52, rings=18)

# Rising glossy dark liquid pool (meniscus) strictly matched to inner coupe bowl contour!
C_POOL = make_cyl('C_LiquidPool', STAGE_C + Vector((0.0, 0.0, 1.30)), 0.66, 0.06, M_LIQ_SOLID, bev=0.012, n=72)
# 3 concentric sculptural clay ripple rings pulsing across meniscus
C_RIPPLES = [
    make_torus(f'C_Ripple_{k}', STAGE_C + Vector((0.0, 0.0, 1.36)), 0.35, 0.022, M_LIQ_SOLID, segs=64)
    for k in range(3)
]
# 6 controlled slow-mo sculpted glossy crown-splash droplets arcing symmetrically out of bowl (zero messy confetti!)
C_DROPS = []
DROP_SPECS = [
    # (azimuth_deg, radius_reach, apex_height, start_f, dur_f, size)
    (-145.0, 0.54, 0.54, 87.0, 15.0, 0.068),
    (-75.0,  0.48, 0.48, 88.5, 14.0, 0.058),
    (-15.0,  0.56, 0.62, 87.5, 16.0, 0.072),
    (55.0,   0.50, 0.50, 89.5, 14.5, 0.062),
    (125.0,  0.52, 0.52, 88.0, 15.0, 0.064),
    (185.0,  0.46, 0.46, 90.5, 13.5, 0.055),
]
for idx, spec in enumerate(DROP_SPECS):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=spec[5], location=STAGE_C)
    d_obj = bpy.context.object
    d_obj.name = f'C_Drop_{idx}'
    finish_mesh(d_obj, M_LIQ_SOLID, 0.0)
    C_DROPS.append((d_obj, spec))

# Beat 3: Foreground bottom plinth script 'ambil gelas ku' (oriented squarely to Beat 3 camera, clean cushion in front of coupe foot!)
C_AMBIL = TG.build_brush_word(
    'C_Word_ambil', 'ambil gelas ku', width=3.20, thickness=0.135, mat=M_AMBIL_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.04
)
C_AMBIL.location = STAGE_C + B3_BACK * 1.15 + B3_RIGHT * (0.72 - 1.60) + Vector((0.0, 0.0, 0.015))
C_AMBIL.rotation_euler = (0.0, 0.0, B3_ANG)

# Beat 3: Bold celebratory matte-white sculpted clay 'TUANG' (center-right hero, crisp breathing space past coupe rim!)
TUA_W, TUA_H = 3.25, 1.54
tua_env = lambda u: (0.0, 0.94 + 0.14 * math.sin(u * math.pi * 0.85))
tua_layout = TG.layout_word('TUANG', TUA_W, TUA_H, envelope=tua_env, suits=('diamond',), tracking=0.045)
C_TUANG_OBJS = []
TUANG_ANCHOR = STAGE_C + B3_RIGHT * 2.42 + B3_FWD * 0.55 + Vector((0.0, 0.0, 1.76))
for i, (ch, contours, cx, lw) in enumerate(tua_layout):
    fg = TG.sculpt_clay(
        f'C_TUA_{i}_{ch}', contours, 0.40, M_CRISP_W,
        bevel=0.085, puff=0.105, dent=0.014, seed=i + 71
    )
    # Crisp matte-black offset backing slab so TUANG pops aggressively against the soft gallery halo!
    bk = TG.sculpt_clay(
        f'C_TUA_{i}_{ch}_bk', contours, 0.24, M_BLACK,
        bevel=0.065, offset=0.065, y_shift=0.16, puff=0.02, dent=0.005, seed=i + 91
    )
    bk.parent = fg
    C_TUANG_OBJS.append((fg, cx - TUA_W * 0.5, i))

# Peripheral Part 3 Tease: 2 sleek DEEP DARK SATIN CHARCOAL bokeh wine stems whispering softly at extreme far-left & far-right edges!
C_TEASE_L = build_coupe_glass('C_TeaseGlass_L', STAGE_C + B3_BACK * 4.55 - B3_RIGHT * 1.15 + Vector((0.0, 0.0, 0.10)), mat=M_TEASE_DARK, scale=0.58)
C_TEASE_R = build_coupe_glass('C_TeaseGlass_R', STAGE_C + B3_BACK * 4.55 + B3_RIGHT * 2.55 + Vector((0.0, 0.0, 0.10)), mat=M_TEASE_DARK, scale=0.58)

STAGE_C_END = len(sc.collection.objects)

# Strict Stage Visibility Sets (sparse hide_render keyframes -> fast Cycles HIP persistent_data!)
ALL_OBJS = list(sc.collection.objects)
STAGE_A_OBJS = ALL_OBJS[STAGE_A_START:STAGE_A_END]
STAGE_B_OBJS = ALL_OBJS[STAGE_B_START:STAGE_B_END]
STAGE_C_BASE_EXCL = set(
    [o for o, _, _ in C_MENANG_OBJS]
    + [ch for o, _, _ in C_MENANG_OBJS for ch in o.children_recursive]
    + [o for o, _, _ in C_TUANG_OBJS]
    + [ch for o, _, _ in C_TUANG_OBJS for ch in o.children_recursive]
    + [C_BOTTLE] + list(C_BOTTLE.children_recursive)
    + [C_POUR_RIBBON, C_POOL] + C_RIPPLES
    + [d for d, _ in C_DROPS]
    + [C_TEASE_L, C_TEASE_R, C_SEKARANG, C_AMBIL]
)
STAGE_C_ALWAYS = [o for o in ALL_OBJS[STAGE_C_START:STAGE_C_END] if o not in STAGE_C_BASE_EXCL]


# ==============================================================================
# BEAT-SNAPPED VARIABLE-BANDWIDTH 3-ACT CAMERA ENGINE (134 BPM)
# ==============================================================================
Z_UP = Vector((0.0, 0.0, 1.0))


def look_quat(pos, tgt, up_vec, roll_deg):
    fwd = (Vector(tgt) - Vector(pos)).normalized()
    right = fwd.cross(Vector(up_vec)).normalized()
    up = right.cross(fwd)
    q = Matrix((right, up, -fwd)).transposed().to_quaternion()
    return q @ Quaternion((0.0, 0.0, 1.0), math.radians(roll_deg))


# STAGE A Camera (f <= 9.35): exact Part 1 f119 match at f0 -> aggressive punch straight into blazing slit!
CK_A = [
    (-4.0, STAGE_A + Vector((0.0, -5.36, 1.629)), STAGE_A + Vector((0.0, 0.60, 1.75)), Z_UP, 0.0, 26.0, 5.91, 0.8),
    (0.0,  STAGE_A + Vector((0.0, -5.36, 1.629)), STAGE_A + Vector((0.0, 0.60, 1.75)), Z_UP, 0.0, 26.0, 5.91, 0.8),
    (2.0,  STAGE_A + Vector((0.0, -5.10, 1.70)),  STAGE_A + Vector((0.0, 0.80, 1.95)), Z_UP, 0.0, 26.0, 5.80, 1.2),
    (6.0,  STAGE_A + Vector((0.0, -1.65, 2.38)),  STAGE_A + Vector((0.0, 3.20, 2.75)), Z_UP, 2.0, 24.0, 4.20, 1.2),
    (9.5,  STAGE_A + Vector((0.0,  2.70, 2.86)),  STAGE_A + Vector((0.0, 5.00, 2.86)), Z_UP, 5.0, 22.0, 2.50, 1.0),
    (12.0, STAGE_A + Vector((0.0,  4.80, 2.90)),  STAGE_A + Vector((0.0, 7.00, 2.90)), Z_UP, 6.0, 22.0, 2.00, 1.0),
]

# STAGE B Camera (9.65 <= f <= 43.35): banking through 3 sliding gates -> PELUANG hold -> exact 42% H chip lock!
CK_B = [
    (7.0,   STAGE_B + Vector((0.0, -2.5, 1.55)), STAGE_B + Vector((0.0, 14.0, 1.35)), Z_UP,  13.0, 23.0, 7.5, 1.2),
    (10.0,  STAGE_B + Vector((0.0,  0.2, 1.48)), STAGE_B + Vector((0.0, 16.0, 1.28)), Z_UP,  11.0, 23.0, 8.0, 1.3),
    (16.0,  STAGE_B + Vector((0.35, 6.2, 1.42)), STAGE_B + Vector((0.0, 21.0, 1.15)), Z_UP,  -9.5, 24.0, 9.0, 1.3),
    (22.5,  STAGE_B + Vector((0.0, 12.6, 1.38)), STAGE_B + Vector((0.0, 22.5, 1.02)), Z_UP,   0.0, 25.0, 9.8, 1.6),  # Beat 3: Gate 3 opens -> PELUANG!
    (30.0,  STAGE_B + Vector((0.0, 13.8, 1.36)), STAGE_B + Vector((0.0, 22.5, 1.00)), Z_UP,   0.0, 25.0, 8.8, 2.4),  # Unobstructed poster hold!
    (34.5,  STAGE_B + Vector((0.0, 15.2, 1.65)), STAGE_B + Vector((0.0, 24.0, 0.90)), Z_UP,   4.0, 25.0, 8.0, 1.4),
    (38.0,  STAGE_B + Vector((0.0, 26.5, 5.20)), STAGE_B + Vector((0.0, CHIP_Y - 0.7, 0.16)), Vector((0, 1, 0)), 14.0, 27.0, 5.4, 1.2),
    (41.8,  STAGE_B + Vector((0.0, CHIP_Y, 0.16 + MATCH_DIST)), STAGE_B + Vector((0.0, CHIP_Y, 0.16)), Vector((0, 1, 0)), 0.0, MATCH_LENS, MATCH_DIST, 0.7),
    (43.5,  STAGE_B + Vector((0.0, CHIP_Y, 0.16 + MATCH_DIST)), STAGE_B + Vector((0.0, CHIP_Y, 0.16)), Vector((0, 1, 0)), 0.0, MATCH_LENS, MATCH_DIST, 0.6),
    (46.0,  STAGE_B + Vector((0.0, CHIP_Y, 0.16 + MATCH_DIST)), STAGE_B + Vector((0.0, CHIP_Y, 0.16)), Vector((0, 1, 0)), 0.0, MATCH_LENS, MATCH_DIST, 0.6),
]

# STAGE C Camera (f >= 43.65): exact 42% H coupe rim match -> swoop to Beat 2 MENANG (coupe left!) -> 40-deg orbit to Beat 3 TUANG (+3.5 deg higher look-down so filled dark glossy liquid is visible!)
COUPE_RIM_Z = 1.72
B3_CAM_P86 = STAGE_C + B3_BACK * 6.00 + B3_RIGHT * 0.65 + Vector((0.0, 0.0, 2.24))
B3_CAM_T86 = STAGE_C + B3_RIGHT * 0.65 + Vector((0.0, 0.0, 1.44))
B3_CAM_P119 = STAGE_C + B3_BACK * 6.50 + B3_RIGHT * 0.68 + Vector((0.0, 0.0, 2.34))
B3_CAM_T119 = STAGE_C + B3_RIGHT * 0.68 + Vector((0.0, 0.0, 1.42))

CK_C = [
    (41.0,  STAGE_C + Vector((0.0, 0.0, COUPE_RIM_Z + MATCH_DIST)), STAGE_C + Vector((0.0, 0.0, COUPE_RIM_Z)), Vector((0, 1, 0)), 0.0, MATCH_LENS, MATCH_DIST, 0.6),
    (43.65, STAGE_C + Vector((0.0, 0.0, COUPE_RIM_Z + MATCH_DIST)), STAGE_C + Vector((0.0, 0.0, COUPE_RIM_Z)), Vector((0, 1, 0)), 0.0, MATCH_LENS, MATCH_DIST, 0.6),
    (45.2,  STAGE_C + Vector((0.0, -0.45, COUPE_RIM_Z + MATCH_DIST - 0.15)), STAGE_C + Vector((0.0, 0.0, COUPE_RIM_Z)), Vector((0, 1, 0)), 11.0, MATCH_LENS, MATCH_DIST, 1.1),
    (49.0,  STAGE_C + Vector((0.65, -4.00, 3.85)), STAGE_C + Vector((0.85, 0.30, 1.32)), Z_UP, 6.0, 28.0, 5.4, 1.4),
    (54.0,  STAGE_C + Vector((1.32, -6.05, 1.76)), STAGE_C + Vector((1.32, 0.30, 1.16)), Z_UP, 0.0, 28.0, 6.0, 2.2),  # Beat 2: Coupe left (0.31), MENANG 100% clear right!
    (68.0,  STAGE_C + Vector((1.38, -6.20, 1.72)), STAGE_C + Vector((1.36, 0.35, 1.14)), Z_UP, 0.0, 28.0, 6.2, 2.4),  # Calm boss hold!
    (75.5,  STAGE_C + Vector((2.85, -5.20, 2.02)), STAGE_C + Vector((0.70, 0.20, 1.38)), Z_UP, 6.5, 27.5, 6.0, 1.4),  # 40-deg celebratory orbit!
    (83.0,  B3_CAM_P86, B3_CAM_T86, Z_UP, 0.0, 27.0, 6.0, 1.8),                                                        # Lock for Bar 3 Beat 1 pour!
    (96.0,  B3_CAM_P86 + B3_BACK * 0.12, B3_CAM_T86, Z_UP, 0.0, 27.0, 6.1, 2.8),                                      # Peak pour hold!
    (118.0, B3_CAM_P119, B3_CAM_T119, Z_UP, 0.0, 27.0, 6.5, 3.2),                                                     # Slow celebratory pull-back!
    (128.0, B3_CAM_P119 + B3_BACK * 0.25, B3_CAM_T119, Z_UP, 0.0, 27.0, 6.7, 3.2),
]


def prep_quats(keys):
    out = []
    for k in keys:
        q = look_quat(k[1], k[2], k[3], k[4])
        if out and out[-1].dot(q) < 0.0:
            q.negate()
        out.append(q)
    return out


QA, QB, QC = prep_quats(CK_A), prep_quats(CK_B), prep_quats(CK_C)


def sample_raw(keys, quats, f):
    f = max(keys[0][0], min(keys[-1][0] - 1e-4, f))
    i = max(idx for idx in range(len(keys) - 1) if keys[idx][0] <= f)
    a, b = keys[i], keys[i + 1]
    u = (f - a[0]) / (b[0] - a[0])
    pos = a[1].lerp(b[1], u)
    q = quats[i].slerp(quats[i + 1], u)
    lens = a[5] + (b[5] - a[5]) * u
    foc = a[6] + (b[6] - a[6]) * u
    sig = a[7] + (b[7] - a[7]) * u
    return pos, q, lens, foc, sig


def eval_cam(f):
    if f <= CUT1_MID:
        keys, quats = CK_A, QA
    elif f <= CUT2_MID:
        keys, quats = CK_B, QB
    else:
        keys, quats = CK_C, QC

    # Exact pixel locks at f0 (Part 1 handoff) and f43.35 / f43.65 (circular match-cut!)
    if f <= 0.5:
        p, q, l, foc, _ = sample_raw(CK_A, QA, 0.0)
        return p, q, l, foc
    if 42.5 <= f <= 43.5:
        p, q, l, foc, _ = sample_raw(CK_B, QB, 43.35)
        return p, q, l, foc
    if 43.5 < f <= 43.8:
        p, q, l, foc, _ = sample_raw(CK_C, QC, 43.65)
        return p, q, l, foc

    _, _, _, _, sig_local = sample_raw(keys, quats, f)
    sig = max(0.6, sig_local)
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

    # Subtle 2f beat-drop celebration impact shake on Bar 3 Beat 1 pour + TUANG pop (f86)!
    dt = f - 86.0
    if 0.0 <= dt < 4.5:
        env = math.exp(-1.0 * dt) * math.sin(2.5 * dt)
        pos = pos + Vector((0.0, 0.0, 0.042 * env))
        qn = qn @ Quaternion((0.0, 0.0, 1.0), math.radians(1.0 * env))

    return pos, qn, lens, foc


cam_data = bpy.data.cameras.new('MainCam')
cam_obj = bpy.data.objects.new('MainCam', cam_data)
sc.collection.objects.link(cam_obj)
sc.camera = cam_obj
cam_obj.rotation_mode = 'QUATERNION'
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 1.4
cam_data.clip_start = 0.05
cam_data.clip_end = 250.0


# ==============================================================================
# LIGHTING (Stage A Exact Part 1 -> Stage B Bright Daylight -> Stage C Obsidian Club Halo)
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


# Stage A lights (1:1 exact Part 1 f119!)
SPOT_A, _ = add_light('Spot_A', 'SPOT', STAGE_A + Vector((0.0, -2.1, 8.6)), STAGE_A + Vector((0.0, 0.2, 0.80)), 2900.0, 0.35, (1.0, 0.985, 0.96))
SPOT_A.spot_size = math.radians(64.0)
SPOT_A.spot_blend = 0.45
SLIT_LIGHT_A, _ = add_light('Area_Slit_A', 'AREA', STAGE_A + Vector((0.0, 2.55, 2.75)), STAGE_A + Vector((0.0, -3.5, 1.0)), 4000.0, (1.10, 6.4), (1.0, 0.99, 0.98))
SLAB_RIM_A, _ = add_light('Area_SlabRim_A', 'AREA', STAGE_A + Vector((-3.5, -5.5, 5.2)), STAGE_A + Vector((0.0, 0.6, 1.4)), 290.0, (2.2, 1.6), (0.86, 0.92, 1.0))

# Stage B bright studio daylight lights
SUN_B, _ = add_light('Sun_B', 'SUN', (-8.0, -10.0, 14.0), (2.0, 12.0, 0.0), 0.0, 0.14, (1.0, 0.99, 0.97))
RIM_B, _ = add_light('Rim_B', 'SUN', (10.0, 26.0, 9.0), (0.0, 16.0, 0.0), 0.0, 0.32, (0.94, 0.97, 1.0))

# Stage C luxury obsidian club lighting (overhead key spot + elevated vertical strip rim lights aimed at bottle/pour, NOT glazing plinth!)
SPOT_C, _ = add_light('Spot_C', 'SPOT', STAGE_C + Vector((0.8, -1.6, 8.6)), STAGE_C + Vector((0.6, 0.4, 1.2)), 0.0, 0.45, (1.0, 0.985, 0.96))
SPOT_C.spot_size = math.radians(56.0)
SPOT_C.spot_blend = 0.48
# Left-rear & right-rear vertical softbox strip rim lights with tight 65-deg spread aimed high at bottle & pour -> zero plinth washout!
RIM_C_L, _ = add_light('Rim_C_L', 'AREA', STAGE_C - B3_RIGHT * 3.8 + B3_FWD * 1.4 + Vector((0.0, 0.0, 3.6)), STAGE_C - B3_RIGHT * 0.4 + Vector((0.0, 0.0, 2.25)), 0.0, (0.55, 4.0), (0.96, 0.98, 1.0))
RIM_C_R, _ = add_light('Rim_C_R', 'AREA', STAGE_C + B3_RIGHT * 4.4 + B3_FWD * 0.8 + Vector((0.0, 0.0, 3.6)), STAGE_C + B3_RIGHT * 0.6 + Vector((0.0, 0.0, 2.05)), 0.0, (0.60, 4.0), (1.0, 0.97, 0.93))
RIM_C_L.spread = math.radians(65.0)
RIM_C_R.spread = math.radians(65.0)
# Subtle soft front fill so matte-white coupe, TUANG, & MENANG stay luminous without flattening rich matte-charcoal plinth!
FILL_C, _ = add_light('Fill_C', 'AREA', STAGE_C + B3_BACK * 5.6 + B3_RIGHT * 2.2 + Vector((0.0, 0.0, 3.4)), STAGE_C + B3_RIGHT * 0.8 + Vector((0.0, 0.0, 1.6)), 0.0, (2.4, 1.8), (1.0, 0.99, 0.98))
FILL_C.spread = math.radians(75.0)


# ==============================================================================
# ANIMATION BAKING (With Sub-Frame Cut Guards at 9.35/9.65 & 43.35/43.65!)
# ==============================================================================
EVAL_FRAMES = sorted(set(
    [float(f) for f in range(-2, 122)]
    + [9.35, 9.65, 43.35, 43.65]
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


# Compute exact bottle tilt quaternion & pivot: glides in (f74..f84), tilts 112 deg to pour (f85..f107),
# then executes a graceful bartender wrist-lift (112->42 deg) & glides smoothly up-left cleanly OUT OF FRAME by f115!
def bottle_pose(f):
    u_in = ease_out_cubic(74.0, 84.0, f)
    u_tilt = ease_in_out_quint(80.0, 86.0, f)
    u_exit = ease_in_out_quint(107.0, 116.0, f)
    tilt = math.radians(68.0) + (BOTTLE_POUR_TILT - math.radians(68.0)) * u_tilt - math.radians(70.0) * u_exit
    q_base = Matrix((B3_RIGHT, B3_FWD, Z_UP)).transposed().to_quaternion()
    q_rot = Quaternion(B3_FWD, +tilt) @ q_base
    lip_offset = q_rot @ Vector((0.0, 0.0, 2.38))
    enter_off = (-B3_RIGHT * 1.15 + Vector((0.0, 0.0, 0.65))) * (1.0 - u_in)
    exit_off = (-B3_RIGHT * 2.90 + Vector((0.0, 0.0, 2.15))) * u_exit
    target_lip = POUR_LIP_WORLD + enter_off + exit_off
    base_pos = target_lip - lip_offset
    return base_pos, q_rot


for f in EVAL_FRAMES:
    stage = 'A' if f <= CUT1_MID else ('B' if f <= CUT2_MID else 'C')

    # 1. Camera (open aperture to f/1.1 during Beat 3 finale f100..f119 for silky heavy peripheral bokeh!)
    cp, cq, clens, cfoc = eval_cam(f)
    bake_kf(cam_obj, f, loc=cp, rot_q=cq)
    cam_data.lens = clens
    cam_data.keyframe_insert('lens', frame=f)
    cam_data.dof.focus_distance = cfoc
    cam_data.dof.keyframe_insert('focus_distance', frame=f)
    cam_data.dof.aperture_fstop = 1.4 - 0.35 * ss(98.0, 108.0, f)
    cam_data.dof.keyframe_insert('aperture_fstop', frame=f)

    # 2. World & Lights (Hard Polarity Flips strictly across sub-frame cut guards!)
    if stage == 'A':
        bg_node.inputs[0].default_value = (0.0010, 0.0010, 0.0015, 1.0)
        SPOT_A.energy, SLIT_LIGHT_A.energy, SLAB_RIM_A.energy = 2900.0, 4000.0, 290.0
        SUN_B.energy, RIM_B.energy = 0.0, 0.0
        SPOT_C.energy, RIM_C_L.energy, RIM_C_R.energy, FILL_C.energy = 0.0, 0.0, 0.0, 0.0
        SOCK_HALO_E.default_value = 0.0
    elif stage == 'B':
        bg_node.inputs[0].default_value = (1.72, 1.74, 1.77, 1.0)
        SPOT_A.energy, SLIT_LIGHT_A.energy, SLAB_RIM_A.energy = 0.0, 0.0, 0.0
        SUN_B.energy, RIM_B.energy = 3.5, 0.80
        SPOT_C.energy, RIM_C_L.energy, RIM_C_R.energy, FILL_C.energy = 0.0, 0.0, 0.0, 0.0
        SOCK_HALO_E.default_value = 0.0
    else:
        bg_node.inputs[0].default_value = (0.0010, 0.0010, 0.0015, 1.0)
        SPOT_A.energy, SLIT_LIGHT_A.energy, SLAB_RIM_A.energy = 0.0, 0.0, 0.0
        SUN_B.energy, RIM_B.energy = 0.0, 0.0
        # Keep overhead match-cut crisp white on black (f43.65..f46), then smoothly bring in soft luminous gallery halo!
        halo_on = ss(45.5, 53.0, f)
        pour_boost = ss(76.0, 86.0, f)
        SPOT_C.energy = 2500.0 + 500.0 * pour_boost
        RIM_C_L.energy = 900.0 * halo_on + 2600.0 * pour_boost
        RIM_C_R.energy = 750.0 * halo_on + 1900.0 * pour_boost
        FILL_C.energy = 260.0 + 220.0 * pour_boost
        # Soft luminous alabaster radial halo strictly behind glass & pour axis -> razor silhouette on dark bottle & pour!
        SOCK_HALO_E.default_value = 0.55 * halo_on + 0.65 * pour_boost

    bg_node.inputs[0].keyframe_insert('default_value', frame=f)
    for l_o in (SPOT_A, SLIT_LIGHT_A, SLAB_RIM_A, SUN_B, RIM_B, SPOT_C, RIM_C_L, RIM_C_R, FILL_C):
        l_o.keyframe_insert('energy', frame=f)
    SOCK_HALO_E.keyframe_insert('default_value', frame=f)

    # 3. Sparse Stage Isolation Keyframes (zero BVH rebuild slowdown on HIP GPU!)
    if f in (-2.0, 9.35, 9.65, 43.35, 43.65, 121.0):
        for o in STAGE_A_OBJS:
            o.hide_render = (stage != 'A')
            o.keyframe_insert('hide_render', frame=f)
        for o in STAGE_B_OBJS:
            o.hide_render = (stage != 'B')
            o.keyframe_insert('hide_render', frame=f)
        for o in STAGE_C_ALWAYS:
            o.hide_render = (stage != 'C')
            o.keyframe_insert('hide_render', frame=f)

    # 4. STAGE A: Part 1 f119 exact match -> card pops free into blazing slit!
    # Vise slightly loosens 8cm at f3..f7 right as card shoots forward!
    a_pop = ease_in_cubic(3.0, 9.35, f)
    a_vx = 2.07 + 0.16 * ss(2.5, 6.5, f)
    bake_kf(A_VISE_L, f, loc=STAGE_A + Vector((-a_vx, 0.0, 0.0)))
    bake_kf(A_VISE_R, f, loc=STAGE_A + Vector((+a_vx, 0.0, 0.0)))
    a_card_pos = STAGE_A + Vector((0.0, 0.68 + 2.85 * a_pop, 2.86 + 0.10 * a_pop))
    q_a0 = Quaternion((0.0, 1.0, 0.0), math.radians(18.0))
    q_a1 = Quaternion((1.0, 0.0, 0.0), math.radians(-78.0)) @ Quaternion((0.0, 0.0, 1.0), math.radians(24.0))
    bake_kf(A_CARD, f, loc=a_card_pos, rot_q=q_a0.slerp(q_a1, ss(3.5, 8.5, f)), scl=(1.18, 1.18, 1.18))

    # 5. STAGE B: 3 Sliding Architectural Gates + Banking Black Card + 'kejar semua PELUANG' + Spinning Chip!
    gate_timings = ((9.5, 14.5, 0.65, 4.8), (13.5, 18.5, 0.50, 4.8), (17.8, 23.2, 0.48, 5.4))
    for (gl, gr, gy), (t0, t1, x_closed, x_open) in zip(B_GATES, gate_timings):
        gu = ease_in_out_quint(t0, t1, f)
        gx = x_closed + (x_open - x_closed) * gu
        bake_kf(gl, f, loc=STAGE_B + Vector((-gx, gy, 0.0)))
        bake_kf(gr, f, loc=STAGE_B + Vector((+gx, gy, 0.0)))

    # 'kejar semua' shader reveal cleanly across dark runway floor (f12..f22)
    SOCK_KEJAR_REV.default_value = -0.02 + 1.07 * ss(12.0, 22.0, f)
    SOCK_KEJAR_REV.keyframe_insert('default_value', frame=f)

    # 'PELUANG' architectural monoliths crisp rise on Beat 3 (f18..f24) -> rock-steady poster hold f24..f34!
    for fg, lx0, idx in B_PELUANG_OBJS:
        dt = f - (18.2 + idx * 0.55)
        a = spring_pop(dt, decay=0.40, freq=0.58)
        z_cur = -2.20 + 2.22 * min(1.06, a) if dt > 0.0 else -2.20
        bake_kf(fg, f, loc=STAGE_B + Vector((lx0, 22.6, z_cur)), rot_e=(0.0, 0.0, 0.0))

    # Hero Black Card banking dynamically through the 3 gates -> sweeping past right of PELUANG -> exiting before chip lock!
    flat_x = Quaternion((1.0, 0.0, 0.0), -math.pi * 0.5)
    if f <= 26.0:
        u_b = ss(9.6, 26.0, f)
        bx = 0.55 * math.sin(u_b * math.pi * 2.2) + 2.85 * ss(21.0, 26.0, f)
        by = 3.2 + 17.5 * u_b
        bz = 0.72 - 0.34 * ss(20.0, 26.0, f) + 0.14 * math.sin(u_b * math.pi * 2.0)
        bank_b = math.radians(22.0 * math.cos(u_b * math.pi * 2.2))
        yaw_b = math.radians(-18.0 * math.cos(u_b * math.pi * 2.0) + 180.0 * u_b)
        q_b = Quaternion((0.0, 0.0, 1.0), yaw_b) @ Quaternion((0.0, 1.0, 0.0), bank_b) @ flat_x
        bake_kf(B_CARD, f, loc=STAGE_B + Vector((bx, by, bz)), rot_q=q_b, scl=(1.22, 1.22, 1.22))
    else:
        # Sweeps gracefully around right of PELUANG tilted 28 deg toward camera so diamond & white border gleam clearly!
        u_c = ss(26.0, 41.5, f)
        bx = 3.55 + 1.65 * math.sin(math.pi * u_c) + 2.80 * ss(38.0, 41.5, f)
        by = 20.6 + 12.0 * u_c
        bz = 0.55 + 0.18 * math.sin(math.pi * u_c)
        q_b = Quaternion((0.0, 0.0, 1.0), math.radians(180.0 + 260.0 * u_c)) @ Quaternion((1.0, 0.0, 0.0), math.radians(28.0 * (1.0 - ss(34.0, 39.0, f)))) @ Quaternion((0.0, 1.0, 0.0), math.radians(-16.0)) @ flat_x
        bake_kf(B_CARD, f, loc=STAGE_B + Vector((bx, by, bz)), rot_q=q_b, scl=(1.22, 1.22, 1.22))

    # Fast-spinning precision-milled white poker chip at (0, CHIP_Y) -> rapid 38 deg/frame Z-spin motion-blurs into crisp white ring!
    bake_kf(B_CHIP, f, loc=STAGE_B + Vector((0.0, CHIP_Y, 0.08)), rot_e=(0.0, 0.0, math.radians(38.0 * f)))

    # 6. STAGE C: Soft Halo Orientation + Leaning Card + Beat 2 ('sekarang ku MENANG') + Beat 3 ('ambil gelas ku TUANG')!
    # Smoothly rotate soft gallery halo panel behind the active camera viewing axis (Beat 2 -> Beat 3 38-deg orbit!)
    u_orb = ss(69.0, 82.0, f)
    halo_ang = B3_ANG * u_orb
    halo_dir = Vector((-math.sin(halo_ang), math.cos(halo_ang), 0.0))  # Points away from camera behind plinth
    halo_pos = STAGE_C + halo_dir * 5.3 + Vector((0.40 * (1.0 - u_orb) + 0.35 * u_orb, 0.0, 2.05))
    bake_kf(C_HALO_PANEL, f, loc=halo_pos, rot_e=(math.pi * 0.5, 0.0, halo_ang))

    # Hero Black Diamond Card glides in (f48..f56) and leans coolly at 22 deg visibly touching the coupe glass foot/stem!
    c_card_in = ease_out_cubic(48.0, 56.5, f)
    card_s = 0.72
    lean_rad = math.radians(22.0)
    lean_rest_pos = STAGE_C - B3_RIGHT * 0.54 + B3_BACK * 0.22 + Vector((0.0, 0.0, 0.405))
    lean_start_pos = lean_rest_pos - B3_RIGHT * 2.80 + B3_BACK * 0.60 + Vector((0.0, 0.0, 0.25))
    q_lean_rest = Quaternion((0.0, 0.0, 1.0), B3_ANG - math.radians(14.0)) @ Quaternion((0.0, 1.0, 0.0), lean_rad)
    q_lean_start = Quaternion((0.0, 0.0, 1.0), B3_ANG - math.radians(95.0)) @ Quaternion((1.0, 0.0, 0.0), math.radians(-68.0))
    bake_kf(C_LEAN_CARD, f, loc=lean_start_pos.lerp(lean_rest_pos, c_card_in), rot_q=q_lean_start.slerp(q_lean_rest, c_card_in), scl=(card_s, card_s, card_s))

    # Beat 2: 'sekarang ku' finishes cleanly by f53.5 (100% readable on Beat 2 f54!) & fades cleanly away during orbit (f69.5..f74.5)!
    sek_val = (-0.02 + 1.07 * ss(46.0, 53.5, f)) if f < 69.5 else (1.05 - 1.10 * ss(69.5, 74.5, f))
    SOCK_SEK_REV.default_value = sek_val
    SOCK_SEK_REV.keyframe_insert('default_value', frame=f)

    # Beat 2: Tall slender editorial 'MENANG' rises cleanly to the RIGHT of coupe (x_center=2.12 -> M-E-N-A-N-G 100% legible!)
    men_exit = ease_in_cubic(69.5, 75.5, f)
    for obj, lx0, idx in C_MENANG_OBJS:
        dt = f - (47.0 + idx * 0.55)
        a = spring_pop(dt, decay=0.38, freq=0.52)
        z_rise = -2.45 + 2.74 * min(1.04, a) if dt > 0.0 else -2.45
        z_cur = z_rise - 3.15 * men_exit
        bake_kf(obj, f, loc=STAGE_C + Vector((2.12 + lx0, 2.05, z_cur)), rot_e=(0.0, 0.0, 0.0))

    # Beat 3: Sleek Satin-Obsidian Wine Bottle glides in (f74..f84), tilts 112 deg to pour, wrist-lifts & exits cleanly by f115!
    b_pos, b_quat = bottle_pose(f)
    bake_kf(C_BOTTLE, f, loc=b_pos, rot_q=b_quat)

    # Beat 3: Dual-end fixed-topology viscous dark liquid-clay pour stream (shoots f85..f88.5, cleanly pinches off f105..f109!)
    SOCK_POUR_HEAD.default_value = -0.02 + 1.08 * ss(85.0, 88.5, f)
    SOCK_POUR_TAIL.default_value = -0.05 + 1.12 * ss(105.0, 109.5, f)
    SOCK_POUR_HEAD.keyframe_insert('default_value', frame=f)
    SOCK_POUR_TAIL.keyframe_insert('default_value', frame=f)

    # Rising glossy dark meniscus filling visibly near rim (z=1.24 -> z=1.665, r=0.715, clearly visible in coupe saucer at f104-f118!)
    fill_u = ss(87.0, 109.0, f)
    pool_z = 1.24 + 0.425 * fill_u
    pool_r_scl = (0.24 + 0.485 * (fill_u ** 0.70)) / 0.66
    bake_kf(C_POOL, f, loc=STAGE_C + Vector((0.0, 0.0, pool_z)), scl=(pool_r_scl, pool_r_scl, 1.0))

    # 3 concentric sculptural clay ripples pulsing smoothly across filled dark meniscus (stay softly rippling through f119!)
    for k, rip in enumerate(C_RIPPLES):
        cyc = ((f - 87.0 + k * 4.5) % 13.5) / 13.5
        active = (1.0 - 0.55 * ss(110.0, 119.0, f)) if f >= 87.0 else 0.0
        r_max = (0.24 + 0.47 * (fill_u ** 0.70)) * 0.88
        r_s = max(0.05, (0.14 + 0.86 * cyc) * (r_max / 0.35)) * (1.0 if f >= 87.0 else 0.0)
        z_s = max(0.01, (1.0 - cyc) * 1.15) * active
        bake_kf(rip, f, loc=STAGE_C + Vector((0.0, 0.0, pool_z + 0.028)), scl=(r_s, r_s, z_s))

    # 6 controlled slow-mo glossy crown-splash droplets arcing out of bowl (f87.5..f105)
    for d_obj, (az_deg, r_reach, apex_h, t0, dur, base_sz) in C_DROPS:
        u_d = (f - t0) / dur
        if 0.0 < u_d < 1.0:
            ang = math.radians(az_deg) + B3_ANG
            rr = 0.08 + r_reach * u_d
            zz = pool_z + 0.06 + 4.0 * apex_h * u_d * (1.0 - u_d)
            ds = math.sin(math.pi * u_d) ** 0.45
            # Slight elongation along arc for sculptural liquid droplet feel
            bake_kf(d_obj, f, loc=STAGE_C + Vector((rr * math.cos(ang), rr * math.sin(ang), zz)), scl=(ds, ds, ds * 1.35))
        else:
            bake_kf(d_obj, f, loc=STAGE_C + Vector((0.0, 0.0, 1.22)), scl=(0.001, 0.001, 0.001))

    # Beat 3: Foreground bottom plinth script 'ambil gelas ku' writes cleanly (f74..f85)
    SOCK_AMBIL_REV.default_value = -0.02 + 1.07 * ss(74.0, 85.0, f)
    SOCK_AMBIL_REV.keyframe_insert('default_value', frame=f)

    # Beat 3: Bold celebratory matte-white 'TUANG' pops upright right on Bar 3 Beat 1 (f86)!
    for fg, lx0, idx in C_TUANG_OBJS:
        dt = f - (85.2 + idx * 0.50)
        a = spring_pop(dt, decay=0.34, freq=0.60)
        sz = 1.0 + (0.20 * math.exp(-0.28 * dt) * math.sin(0.68 * dt) if dt > 0.0 else 0.0)
        q_face = Quaternion((0.0, 0.0, 1.0), B3_ANG) @ Quaternion((0.0, 1.0, 0.0), math.radians(-5.0))
        q_pop = Quaternion((1.0, 0.0, 0.0), math.radians(-92.0 * (1.0 - a)))
        fg.rotation_mode = 'QUATERNION'
        pos_t = TUANG_ANCHOR + B3_RIGHT * lx0
        bake_kf(fg, f, loc=pos_t, rot_q=q_face @ q_pop, scl=(1.0 / math.sqrt(sz), 1.0 / math.sqrt(sz), sz))

    # Peripheral Part 3 tease dark satin wine stems whisper gently into extreme far-left (x~0.03) & far-right (x~0.97) heavy bokeh!
    t_in = ss(99.0, 115.0, f)
    bake_kf(C_TEASE_L, f, loc=STAGE_C + B3_BACK * 4.55 - B3_RIGHT * (1.75 - 0.55 * t_in) + Vector((0.0, 0.0, 0.12)))
    bake_kf(C_TEASE_R, f, loc=STAGE_C + B3_BACK * 4.55 + B3_RIGHT * (3.15 - 0.55 * t_in) + Vector((0.0, 0.0, 0.12)))

    # Sparse visibility toggles for Stage C Beat 2 vs Beat 3 assets (zero stale objects & fast GPU!)
    if f in (-2.0, 43.35, 43.65, 73.0, 74.0, 76.0, 84.0, 85.0, 99.0, 100.0):
        in_c = (stage == 'C')
        set_hide_tree([o for o, _, _ in C_MENANG_OBJS], (not in_c) or (f >= 76.0), f)
        set_hide_tree(C_SEKARANG, (not in_c) or (f >= 76.0), f)
        set_hide_tree(C_BOTTLE, (not in_c) or (f < 74.0), f)
        set_hide_tree(C_AMBIL, (not in_c) or (f < 74.0), f)
        set_hide_tree([o for o, _, _ in C_TUANG_OBJS], (not in_c) or (f < 85.0), f)
        set_hide_tree([C_POUR_RIBBON, C_POOL] + C_RIPPLES + [d for d, _ in C_DROPS], (not in_c) or (f < 85.0), f)
        set_hide_tree([C_TEASE_L, C_TEASE_R], (not in_c) or (f < 100.0), f)

# Enforce LINEAR interpolation across BOTH sub-frame cut guards (9.35->9.65 & 43.35->43.65) so zero motion-blur jump!
for obj_chk in (cam_obj, C_HALO_PANEL):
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
                if (9.0 <= kp.co.x <= 10.0) or (43.0 <= kp.co.x <= 44.0):
                    kp.interpolation = 'LINEAR'

# ==============================================================================
# AUTOMATED FRAMING & CONTOUR MATCH-CUT QA (world_to_camera_view)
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


print('=== PART 2 CAMERA, FRAMING & MATCH-CUT QA ===')
check_bounds(30.0, 'kejar semua', [STAGE_B + Vector((-1.675, 18.80, 0.02)), STAGE_B + Vector((1.675, 18.80, 0.02))])
check_bounds(30.0, 'PELUANG', [STAGE_B + Vector((-PEL_W * 0.5, 22.6, 0.05)), STAGE_B + Vector((PEL_W * 0.5, 22.6, PEL_H))])

# Exact circular contour match-cut verification at f43.35 (Chip) vs f43.65 (Coupe Rim)!
sc.frame_set(43, subframe=0.35)
chip_c = world_to_camera_view(sc, cam_obj, STAGE_B + Vector((0.0, CHIP_Y, 0.16)))
chip_t = world_to_camera_view(sc, cam_obj, STAGE_B + Vector((0.0, CHIP_Y + MATCH_R, 0.16)))
sc.frame_set(43, subframe=0.65)
rim_c = world_to_camera_view(sc, cam_obj, STAGE_C + Vector((0.0, 0.0, COUPE_RIM_Z)))
rim_t = world_to_camera_view(sc, cam_obj, STAGE_C + Vector((0.0, MATCH_R, COUPE_RIM_Z)))
chip_r_ndc = abs(chip_t.y - chip_c.y)
rim_r_ndc = abs(rim_t.y - rim_c.y)
mc_ok = abs(chip_c.x - 0.5) < 0.005 and abs(rim_c.x - 0.5) < 0.005 and abs(chip_r_ndc - rim_r_ndc) < 0.005
print(f'[QA MATCH-CUT]     {"OK" if mc_ok else "MISMATCH!"}  Chip=({chip_c.x:.3f},{chip_c.y:.3f} r={chip_r_ndc:.3f}) vs Coupe=({rim_c.x:.3f},{rim_c.y:.3f} r={rim_r_ndc:.3f})')

check_bounds(54.0, 'sekarang ku', [STAGE_C + Vector((0.02, -1.18, 0.02)), STAGE_C + Vector((2.67, -1.18, 0.02))])
check_bounds(54.0, 'Coupe (Beat 2)', [STAGE_C + Vector((-MATCH_R, 0.0, 0.0)), STAGE_C + Vector((MATCH_R, 0.0, COUPE_RIM_Z))])
check_bounds(54.0, 'MENANG', [STAGE_C + Vector((2.12 - MEN_W * 0.5, 2.05, 0.25)), STAGE_C + Vector((2.12 + MEN_W * 0.5, 2.05, 0.25 + MEN_H))])

bp94, bq94 = bottle_pose(94.0)
check_bounds(94.0, 'Bottle (Beat 3)', [bp94, POUR_LIP_WORLD])
check_bounds(94.0, 'Coupe (Beat 3)', [STAGE_C - B3_RIGHT * MATCH_R, STAGE_C + B3_RIGHT * MATCH_R + Vector((0.0, 0.0, COUPE_RIM_Z))])
check_bounds(94.0, 'TUANG', [TUANG_ANCHOR - B3_RIGHT * (TUA_W * 0.5), TUANG_ANCHOR + B3_RIGHT * (TUA_W * 0.5) + Vector((0.0, 0.0, TUA_H))])
check_bounds(94.0, 'ambil gelas ku', [C_AMBIL.location, C_AMBIL.location + B3_RIGHT * 3.20])
check_bounds(94.0, 'LeaningCard', [STAGE_C - B3_RIGHT * 0.78 + B3_BACK * 0.28 + Vector((0.0, 0.0, 0.05)), STAGE_C - B3_RIGHT * 0.78 + B3_BACK * 0.28 + Vector((0.0, 0.0, 0.78))])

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

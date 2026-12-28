"""Tenxi & dia — 'Makasih Tuhan' — Part 4 Grand Finale (00:15.0 - 00:20.0) Clay Previs:
'THE DEALER'S SNAP: PART 4 FINALE'.

Seamless single-take continuation from Part 3 f119 (24 fps, 134 BPM: 1 beat = 10.75f, 1 bar = 43f).
ZERO hard cuts — one continuous, silky camera evolution right on the cleared circular obsidian arena:
  - f0..f48   : Beat 1 ('MAKASIH TUHAN') exact Part 3 f119 handoff -> ONE sinks & texts fade ->
                serene skylight halo bloom -> 2-tier editorial MAKASIH / TUHAN + peaceful ring-orbiting card
  - f48..f78  : Beat 2 ('sekarang ku have fun') downward playful swoop (-9 deg bank -> dead-level 3/4 tabletop) ->
                Balenciaga matte-white archival ribbon unfurls cleanly pulled by skimming black diamond card
                (ZERO cash registers!) + crisp white 'sekarang ku have fun' on dark velvet foreground
  - f78..f119 : Beat 3 ('udah kebeli, ku gak mau REFUND') print-poster jet-black script on white ribbon +
                bookend winning flat black card at bottom-right -> heavy architectural Celine/Rick Owens satin-obsidian
                notary monolith block slams flat (f92, 2.5f clay thud), holds deadpan (f92-f97), lifts (f97-f105)
                unveiling razor-sharp '[ NO REFUND ]' architectural seal -> calm 20s museum-grade finale hold

Usage:
  blender -b --factory-startup --python dealer_snap_part4.py -- \
      --out <dir> [--res 640x360] [--spp 12] [--thresh 0.04] [--device GPU|CPU] \
      [--frames 0-119] [--list 0,8,18,...] [--contact <sheet.png>] [--save <file.blend>] [--dry-run]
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


OUT_DIR = get_arg('--out', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frame', 'part4_qc_v1'))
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

random.seed(504)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 24
sc.frame_start = 0
sc.frame_end = 119

# ---------- Exact Single-Take Stage Origin & Extracted Part 3 f119 State ----------
STAGE = Vector((0.0, 150.0, 0.0))  # Exact Part 3 Stage 3 coordinates for 1:1 f119 -> f0 handoff!
Z_UP = Vector((0.0, 0.0, 1.0))

P3_F119_LOC = Vector((0.0, 141.653778, 2.745666))
P3_F119_QUAT = Quaternion((0.763715, 0.645553, 0.0, 0.0)).normalized()
P3_F119_LENS = 25.537302
P3_F119_FD = 8.695808
P3_F119_FSTOP = 1.50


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


def ease_in_out_cubic(a, b, x):
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def spring_pop(dt, decay=0.38, freq=0.52):
    if dt <= 0.0:
        return 0.0
    return 1.0 - math.exp(-decay * dt) * math.cos(freq * dt)


# ---------- Materials (Balenciaga / Off-White / Celine Monochrome Tactile Palette) ----------
def make_clay(name, val, rough=0.68, tint=(1.0, 0.988, 0.972), bump_str=0.08, bump_scale=5.5,
              coat=0.0, coat_rough=0.22, spec_ior=None):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (val * tint[0], val * tint[1], val * tint[2], 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    if spec_ior is not None and 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = spec_ior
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


def make_skylight_halo_material(name='Mat_SkylightHalo'):
    """Serene cathedral/museum alabaster skylight column fading seamlessly into deep obsidian void."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
    bsdf.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    # Centered luminous alabaster skylight column (maps Generated [0,1] -> [-1,1] centered slightly above horizon)
    mp.inputs['Location'].default_value = (-1.00, -1.08, 0.0)
    mp.inputs['Scale'].default_value = (2.00, 1.85, 1.0)
    grad = nt.nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'QUADRATIC_SPHERE'
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'B_SPLINE'
    ramp.color_ramp.elements[0].position = 0.02
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.45)
    e_mid.color = (0.28, 0.295, 0.32, 1.0)
    ramp.color_ramp.elements[-1].position = 1.0
    ramp.color_ramp.elements[-1].color = (0.95, 0.96, 0.99, 1.0)
    mult = nt.nodes.new('ShaderNodeMath')
    mult.operation = 'MULTIPLY'
    mult.inputs[1].default_value = 0.0
    bsdf.inputs['Emission Color'].default_value = (0.90, 0.92, 0.96, 1.0)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], grad.inputs['Vector'])
    nt.links.new(grad.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mult.inputs[0])
    nt.links.new(mult.outputs['Value'], bsdf.inputs['Emission Strength'])
    return m, mult.inputs[1]


def make_ribbon_reveal_material(name, base_val=0.84, rough=0.68, tint=(0.992, 0.986, 0.974),
                                bump_str=0.05, bump_scale=22.0, edge_soft=0.008, spec_ior=0.18):
    """Fixed-topology UV.x shader-reveal material for Balenciaga cotton-paper archival ribbon."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    out_node = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf.inputs['Base Color'].default_value = (base_val * tint[0], base_val * tint[1], base_val * tint[2], 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = spec_ior

    if bump_str > 0.0:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        ns = nt.nodes.new('ShaderNodeTexNoise')
        ns.inputs['Scale'].default_value = bump_scale
        ns.inputs['Detail'].default_value = 5.0
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = bump_str
        bmp.inputs['Distance'].default_value = 0.02
        nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
        nt.links.new(ns.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])

    uv = nt.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'RevealUV'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    val = nt.nodes.new('ShaderNodeValue')
    val.outputs[0].default_value = -0.02
    sub = nt.nodes.new('ShaderNodeMath')
    sub.operation = 'SUBTRACT'
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.clamp = True
    mr.inputs['From Min'].default_value = -edge_soft
    mr.inputs['From Max'].default_value = edge_soft
    mr.inputs['To Min'].default_value = 0.0
    mr.inputs['To Max'].default_value = 1.0

    trans = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')

    nt.links.new(uv.outputs['UV'], sep.inputs['Vector'])
    nt.links.new(val.outputs[0], sub.inputs[0])
    nt.links.new(sep.outputs['X'], sub.inputs[1])
    nt.links.new(sub.outputs['Value'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], mix.inputs['Fac'])
    nt.links.new(trans.outputs['BSDF'], mix.inputs[1])
    nt.links.new(bsdf.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out_node.inputs['Surface'])
    return m, val.outputs[0]


# Core Palette
M_CRISP_W = make_clay('Clay_CrispWhite', 0.93, rough=0.48, bump_str=0.04)
M_ONE_W = make_clay('Clay_OneWhite', 0.92, rough=0.42, bump_str=0.04, coat=0.22, coat_rough=0.18)
M_GRAT_W = make_clay('Clay_GratitudeWhite', 0.92, rough=0.44, tint=(1.0, 0.992, 0.980), bump_str=0.04, coat=0.22, coat_rough=0.18)
M_MID = make_clay('Clay_Mid', 0.24, rough=0.64, bump_str=0.08)
M_BLACK = make_clay('Clay_Black', 0.015, rough=0.58, tint=(1.0, 1.0, 1.0), bump_str=0.06, coat=0.04, spec_ior=0.12)
M_OBSIDIAN = make_clay('Clay_ObsidianPlinth', 0.012, rough=0.88, tint=(0.98, 0.99, 1.0), bump_str=0.08, bump_scale=18.0, coat=0.0, spec_ior=0.05)

# Beat 3 Luxury Notary Monolith (deep Celine/Rick Owens satin-obsidian!) & Zero-Glare Carbon Print-Poster Ink Seal
M_MONOLITH = make_clay('Clay_NotaryMonolith', 0.016, rough=0.36, tint=(0.97, 0.98, 1.0), bump_str=0.03, bump_scale=12.0, coat=0.18, coat_rough=0.22, spec_ior=0.18)
M_MONOLITH_TOP = make_clay('Clay_NotaryMonolithTop', 0.022, rough=0.30, tint=(0.98, 0.99, 1.0), bump_str=0.02, bump_scale=14.0, coat=0.24, coat_rough=0.18, spec_ior=0.22)
M_SEAL_BLK = make_clay('Clay_NotarySealInk', 0.007, rough=0.94, tint=(1.0, 1.0, 1.0), bump_str=0.02, bump_scale=24.0, coat=0.0, spec_ior=0.0)
M_SKY_HALO, SOCK_SKY_E = make_skylight_halo_material('Mat_SkylightHalo')

# Fixed-topology UV shader-reveal materials (ZERO Cycles topology warnings!)
M_IMTHE_REV, SOCK_IMTHE_REV = TG.make_reveal_material('Rev_ImThe', base_val=0.93, rough=0.45, edge_soft=0.015)
M_GAADA_REV, SOCK_GAADA_REV = TG.make_reveal_material('Rev_Gaada', base_val=0.93, rough=0.46, edge_soft=0.015)
M_RIBBON_W, SOCK_RIBBON_W = make_ribbon_reveal_material('Rev_RibbonWhite', base_val=0.78, rough=0.82, bump_str=0.055, bump_scale=24.0, edge_soft=0.008, spec_ior=0.05)
M_RIBBON_LINE, SOCK_RIBBON_LINE = make_ribbon_reveal_material('Rev_RibbonLine', base_val=0.009, rough=0.92, bump_str=0.01, bump_scale=18.0, edge_soft=0.008, spec_ior=0.0)
M_SEKARANG_REV, SOCK_SEKARANG_REV = TG.make_reveal_material('Rev_Sekarang', base_val=0.94, rough=0.46, edge_soft=0.015)
M_UDAH_REV, SOCK_UDAH_REV = TG.make_reveal_material('Rev_Udah', base_val=0.007, rough=0.94, tint=(1.0, 1.0, 1.0), edge_soft=0.015)
# True zero-glare carbon-black letterpress ink (20:1 print-poster contrast on white cotton ribbon!)
_udah_bsdf = next(n for n in M_UDAH_REV.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
if 'Specular IOR Level' in _udah_bsdf.inputs:
    _udah_bsdf.inputs['Specular IOR Level'].default_value = 0.0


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


def make_reveal_slab(name, x0, x1, y0, y1, z0, z1, mat, segs_x=80, uv_x0=None, uv_x1=None, chamfer=0.006):
    """Fixed-topology beveled architectural slab with 'RevealUV' mapped cleanly along X."""
    ux0 = x0 if uv_x0 is None else uv_x0
    ux1 = x1 if uv_x1 is None else uv_x1
    span = max(1e-6, ux1 - ux0)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new('RevealUV')

    c = min(chamfer, (y1 - y0) * 0.25, (z1 - z0) * 0.40)
    # 8-point chamfered YZ cross-section
    if c > 1e-5:
        prof = [
            (y0 + c, z0), (y1 - c, z0), (y1, z0 + c), (y1, z1 - c),
            (y1 - c, z1), (y0 + c, z1), (y0, z1 - c), (y0, z0 + c),
        ]
    else:
        prof = [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]
    pn = len(prof)

    rings = []
    us = []
    for i in range(segs_x + 1):
        t = i / segs_x
        x = x0 + (x1 - x0) * t
        u = (x - ux0) / span
        rings.append([bm.verts.new((x, py, pz)) for py, pz in prof])
        us.append(u)

    for i in range(segs_x):
        a, b = rings[i], rings[i + 1]
        u0, u1 = us[i], us[i + 1]
        for k in range(pn):
            kn = (k + 1) % pn
            f = bm.faces.new((a[k], a[kn], b[kn], b[k]))
            f.smooth = False
            for lp, uvx in zip(f.loops, (u0, u0, u1, u1)):
                lp[uv_layer].uv = (uvx, 0.5)

    for end_r, uvx, rev in ((rings[0], us[0], True), (rings[-1], us[-1], False)):
        f = bm.faces.new(end_r[::-1] if rev else end_r)
        f.smooth = False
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


def rect_pts(hw, hh):
    return [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]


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


def build_notary_monolith(name):
    """Celine / Rick Owens architectural satin-obsidian notary press monolith block (ZERO wooden toy stamp!)."""
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    # Main solid chamfered satin-obsidian architectural block (4.56m x 1.12m x 1.22m, bottom at local z=0.0)
    make_box(name + '_Body', (0.0, 0.0, 0.61), (4.56, 1.12, 1.22), M_MONOLITH, bev=0.036, parent=root)
    # Crisp inlaid white hairline architectural belt around upper-mid waist so silhouette pops cleanly against black void
    make_box(name + '_InlayBand', (0.0, 0.0, 0.94), (4.582, 1.142, 0.024), M_CRISP_W, bev=0.005, parent=root)
    # Minimalist chamfered architectural base plinth rim (clean notary press contact lip)
    make_box(name + '_BaseFoot', (0.0, 0.0, 0.045), (4.60, 1.16, 0.09), M_BLACK, bev=0.014, parent=root)
    # Sleek satin-obsidian low-profile Celine bridge handle with subtle hairline white front trim (zero neon glow!)
    make_box(name + '_RiserL', (-1.55, 0.0, 1.28), (0.30, 0.24, 0.14), M_MONOLITH_TOP, bev=0.015, parent=root)
    make_box(name + '_RiserR', (+1.55, 0.0, 1.28), (0.30, 0.24, 0.14), M_MONOLITH_TOP, bev=0.015, parent=root)
    make_box(name + '_TopBar', (0.0, 0.0, 1.39), (3.76, 0.18, 0.11), M_MONOLITH_TOP, bev=0.016, parent=root)
    make_box(name + '_TopTrim', (0.0, -0.088, 1.39), (3.70, 0.016, 0.022), M_CRISP_W, bev=0.004, parent=root)
    return root


# ==============================================================================
# SCENE CONSTRUCTION (SINGLE CONTINUOUS OBSIDIAN ARENA)
# ==============================================================================
# 1. Exact Part 3 f119 Circular Velvet Arena + Rings
S4_PLINTH = make_cyl('S4_Plinth', STAGE + Vector((0.0, 0.0, -0.45)), 6.20, 0.90, M_OBSIDIAN, bev=0.04, n=112)
S4_RING_OUT = make_torus('S4_RingOuter', STAGE + Vector((0.0, 0.0, 0.008)), 4.25, 0.026, M_CRISP_W, segs=112)
S4_RING_IN = make_torus('S4_RingInner', STAGE + Vector((0.0, 0.0, 0.006)), 2.15, 0.016, M_MID, segs=96)

# Serene Gallery Skylight Halo Backdrop (size BEFORE rotation so it is truly 14.5m wide x 10.5m tall!)
bpy.ops.mesh.primitive_plane_add(size=1.0, location=STAGE + Vector((0.0, 6.2, 3.05)), rotation=(0.0, 0.0, 0.0))
S4_SKY_HALO = bpy.context.object
S4_SKY_HALO.name = 'S4_SkylightHalo'
S4_SKY_HALO.scale = (14.5, 10.5, 1.0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
S4_SKY_HALO.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
S4_SKY_HALO.data.materials.append(M_SKY_HALO)
S4_SKY_HALO.visible_shadow = False

# 2. Exact Part 3 f119 Handoff Elements (ONE + "I'm the" + "gaada lawan")
ONE_W, ONE_H = 4.15, 2.42
one_layout = TG.layout_word('ONE', ONE_W, ONE_H, envelope=lambda u: (0.0, 1.0), suits=('pill',), tracking=0.065)
S4_ONE_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(one_layout):
    fg = TG.sculpt_clay(f'S4_ONE_{i}_{ch}', contours, 0.56, M_ONE_W, bevel=0.055, puff=0.032, dent=0.006, seed=i + 120)
    min_z = min(v.co.z for v in fg.data.vertices)
    for v in fg.data.vertices:
        v.co.z -= min_z
    fg.data.update()
    bk = TG.sculpt_clay(f'S4_ONE_{i}_{ch}_bk', contours, 0.28, M_BLACK, bevel=0.045, offset=0.058, y_shift=0.22, puff=0.01, dent=0.003, seed=i + 140)
    for v in bk.data.vertices:
        v.co.z -= min_z
    bk.data.update()
    bk.parent = fg
    S4_ONE_OBJS.append((fg, cx - ONE_W * 0.5, i))

S4_IMTHE = TG.build_brush_word(
    'S4_Word_ImThe', "I'm the", width=2.05, thickness=0.125, mat=M_IMTHE_REV,
    flat=False, flatten=0.32, reveal_mode='stroke', slant=0.12, wobble=0.03
)
S4_IMTHE.location = STAGE + Vector((-1.025, 0.25, 2.74))

S4_GAADA = TG.build_brush_word(
    'S4_Word_gaada', 'gaada lawan', width=3.65, thickness=0.145, mat=M_GAADA_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.04
)
S4_GAADA.location = STAGE + Vector((-1.825, -2.08, 0.015))

# 3. BEAT 1 Hero 2-Tier Editorial Typography: 'MAKASIH' (Tier 1) + 'TUHAN' (Tier 2)
MAK_W, MAK_H, MAK_Z = 5.35, 1.12, 2.12
mak_layout = TG.layout_word('MAKASIH', MAK_W, MAK_H, envelope=lambda u: (0.0, 1.0), suits=('oval', 'oval'), tracking=0.055)
S4_MAK_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(mak_layout):
    fg = TG.sculpt_clay(f'S4_MAK_{i}_{ch}', contours, 0.38, M_GRAT_W, bevel=0.048, puff=0.028, dent=0.006, seed=i + 201)
    min_z = min(v.co.z for v in fg.data.vertices)
    for v in fg.data.vertices:
        v.co.z -= min_z
    fg.data.update()
    bk = TG.sculpt_clay(f'S4_MAK_{i}_{ch}_bk', contours, 0.22, M_BLACK, bevel=0.038, offset=0.048, y_shift=0.18, puff=0.01, dent=0.003, seed=i + 221)
    for v in bk.data.vertices:
        v.co.z -= min_z
    bk.data.update()
    bk.parent = fg
    S4_MAK_OBJS.append((fg, cx - MAK_W * 0.5, i))

TUH_W, TUH_H, TUH_Z = 4.85, 1.55, 0.18
tuh_layout = TG.layout_word('TUHAN', TUH_W, TUH_H, envelope=lambda u: (0.0, 1.0), suits=('oval',), tracking=0.055)
S4_TUH_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(tuh_layout):
    fg = TG.sculpt_clay(f'S4_TUH_{i}_{ch}', contours, 0.48, M_GRAT_W, bevel=0.055, puff=0.035, dent=0.007, seed=i + 241)
    min_z = min(v.co.z for v in fg.data.vertices)
    for v in fg.data.vertices:
        v.co.z -= min_z
    fg.data.update()
    bk = TG.sculpt_clay(f'S4_TUH_{i}_{ch}_bk', contours, 0.26, M_BLACK, bevel=0.044, offset=0.055, y_shift=0.20, puff=0.01, dent=0.003, seed=i + 261)
    for v in bk.data.vertices:
        v.co.z -= min_z
    bk.data.update()
    bk.parent = fg
    S4_TUH_OBJS.append((fg, cx - TUH_W * 0.5, i))

# 4. BEAT 2 Balenciaga Archival Matte-White Ribbon (6.80m x 2.30m x 0.032m) + Hairline Charcoal Stripes
RIB_X0, RIB_X1 = -3.40, +3.40
RIB_Y0, RIB_Y1 = -0.85, +1.45
RIB_Z0, RIB_Z1 = 0.002, 0.034
S4_RIBBON = make_reveal_slab(
    'S4_BalenciagaRibbon', RIB_X0, RIB_X1, RIB_Y0, RIB_Y1, RIB_Z0, RIB_Z1,
    M_RIBBON_W, segs_x=88, uv_x0=RIB_X0, uv_x1=RIB_X1, chamfer=0.007
)
S4_RIBBON.location = STAGE
S4_RIB_LINE_TOP = make_reveal_slab(
    'S4_RibbonLineTop', RIB_X0 + 0.14, RIB_X1 - 0.14, RIB_Y1 - 0.130, RIB_Y1 - 0.094, RIB_Z1, RIB_Z1 + 0.005,
    M_RIBBON_LINE, segs_x=80, uv_x0=RIB_X0, uv_x1=RIB_X1, chamfer=0.001
)
S4_RIB_LINE_TOP.location = STAGE
S4_RIB_LINE_BOT = make_reveal_slab(
    'S4_RibbonLineBot', RIB_X0 + 0.14, RIB_X1 - 0.14, RIB_Y0 + 0.094, RIB_Y0 + 0.130, RIB_Z1, RIB_Z1 + 0.005,
    M_RIBBON_LINE, segs_x=80, uv_x0=RIB_X0, uv_x1=RIB_X1, chamfer=0.001
)
S4_RIB_LINE_BOT.location = STAGE
S4_RIBBON_ALL = [S4_RIBBON, S4_RIB_LINE_TOP, S4_RIB_LINE_BOT]

# Beat 2 Crisp Bright White Foreground Script: 'sekarang ku have fun' on dark velvet right in front of ribbon
SEK_W = 4.65
S4_SEKARANG = TG.build_brush_word(
    'S4_Word_sekarang', 'sekarang ku have fun', width=SEK_W, thickness=0.135, mat=M_SEKARANG_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.035
)
S4_SEKARANG.location = STAGE + Vector((-SEK_W * 0.5, -1.88, 0.015))

# 5. BEAT 3 Upper Print-Poster Jet-Black Script: 'udah kebeli, ku gak mau' directly on white archival ribbon
UDAH_W = 5.40
S4_UDAH = TG.build_brush_word(
    'S4_Word_udah', 'udah kebeli, ku gak mau', width=UDAH_W, thickness=0.132, mat=M_UDAH_REV,
    flat=True, flatten=0.14, reveal_mode='stroke', slant=0.10, wobble=0.03
)
S4_UDAH.location = STAGE + Vector((-UDAH_W * 0.5, +0.68, RIB_Z1 + 0.006))

# 6. BEAT 3 Architectural Notary Seal '[ NO REFUND ]' (hidden until f93, revealed as Notary Block lifts!)
SEAL_CY = -0.24
SEAL_ROOT = bpy.data.objects.new('S4_NotarySeal', None)
sc.collection.objects.link(SEAL_ROOT)
SEAL_ROOT.location = STAGE + Vector((0.0, SEAL_CY, RIB_Z1))

# Double-line crisp jet-black architectural rectangular frame (4.35m x 0.88m outer, 4.16m x 0.69m inner)
frame_out = TG.build_plaque(
    'S4_SealFrameOut', [rect_pts(2.175, 0.440), rect_pts(2.131, 0.396)],
    depth=0.018, mat=M_SEAL_BLK, bevel_depth=0.003, bevel_res=2
)
frame_out.rotation_euler = (-math.pi * 0.5, 0.0, 0.0)
frame_out.location = (0.0, 0.0, 0.008)
frame_out.parent = SEAL_ROOT

frame_in = TG.build_plaque(
    'S4_SealFrameIn', [rect_pts(2.080, 0.345), rect_pts(2.060, 0.325)],
    depth=0.014, mat=M_SEAL_BLK, bevel_depth=0.002, bevel_res=2
)
frame_in.rotation_euler = (-math.pi * 0.5, 0.0, 0.0)
frame_in.location = (0.0, 0.0, 0.006)
frame_in.parent = SEAL_ROOT

# Bold sharp matte-black sculpted uppercase 'NO REFUND' (clean architectural 'pill' counters in O and D!)
NOREF_W, NOREF_H = 3.74, 0.48
noref_layout = TG.layout_word('NO REFUND', NOREF_W, NOREF_H, envelope=lambda u: (0.0, 1.0), suits=('pill', 'pill'), tracking=0.065)
for i, (ch, contours, cx, lw) in enumerate(noref_layout):
    pl = TG.build_plaque(f'S4_Seal_{i}_{ch}', contours, depth=0.022, mat=M_SEAL_BLK, bevel_depth=0.004, bevel_res=2)
    # Rotate flat onto XY plane facing straight UP (+Z): local +Z -> world +Y, local -Y -> world +Z!
    pl.rotation_euler = (-math.pi * 0.5, 0.0, 0.0)
    pl.location = (cx - NOREF_W * 0.5, -NOREF_H * 0.5, 0.010)
    pl.parent = SEAL_ROOT

# 7. BEAT 3 Architectural Celine / Rick Owens Notary Monolith Press Block (ZERO toy stamp!)
S4_NOTARY_BLOCK = build_notary_monolith('S4_NotaryBlock')

# 8. Single Continuous Hero Black Diamond Card (Survivor stance -> Gratitude orbit -> Ribbon puller -> Flat winning bookend!)
S4_CARD = build_hero_card('S4_HeroCard')


# ==============================================================================
# SILKY SINGLE-TAKE CAMERA ENGINE (EXACT PART 3 f119 LOCK -> SKY-LIFT -> TABLETOP)
# ==============================================================================
def look_quat(pos, tgt, up_vec, roll_deg):
    fwd = (Vector(tgt) - Vector(pos)).normalized()
    right = fwd.cross(Vector(up_vec)).normalized()
    up = right.cross(fwd)
    q = Matrix((right, up, -fwd)).transposed().to_quaternion()
    return q @ Quaternion((0.0, 0.0, 1.0), math.radians(roll_deg))


# Camera control timeline (single continuous take, zero hard cuts!)
CK_4 = [
    (-6.0,  P3_F119_LOC, STAGE + Vector((0.0, 0.05, 1.32)), Z_UP, 0.0, P3_F119_LENS, P3_F119_FD, 1.0, P3_F119_FSTOP),
    (0.0,   P3_F119_LOC, STAGE + Vector((0.0, 0.05, 1.32)), Z_UP, 0.0, P3_F119_LENS, P3_F119_FD, 1.2, P3_F119_FSTOP),
    (16.0,  STAGE + Vector((0.00, -8.10, 2.38)), STAGE + Vector((0.0, 0.30, 1.78)), Z_UP,  0.0, 26.0, 8.4, 2.2, 1.65),  # Gratitude Sky-Lift
    (30.0,  STAGE + Vector((0.32, -8.05, 2.34)), STAGE + Vector((0.0, 0.30, 1.76)), Z_UP,  0.0, 26.0, 8.4, 2.4, 1.70),  # Serene MAKASIH TUHAN hold (full orbiting card inside!)
    (44.0,  STAGE + Vector((0.76, -7.90, 2.50)), STAGE + Vector((0.0, 0.25, 1.70)), Z_UP,  0.0, 26.2, 8.3, 2.0, 1.75),  # Gentle +6 deg drift
    (51.0,  STAGE + Vector((0.28, -7.05, 3.88)), STAGE + Vector((0.0, 0.05, 0.55)), Z_UP, -9.0, 27.5, 7.8, 1.4, 1.80),  # Playful -9 deg downward swoop!
    (57.0,  STAGE + Vector((0.00, -6.55, 4.88)), STAGE + Vector((0.0, -0.05, 0.05)), Z_UP, 0.0, 28.0, 8.1, 1.6, 1.85),  # Dead-level high 3/4 luxury tabletop
    (70.0,  STAGE + Vector((0.00, -6.45, 4.82)), STAGE + Vector((0.0, -0.10, 0.05)), Z_UP, 0.0, 28.0, 8.0, 2.0, 1.90),  # Full Balenciaga ribbon + sekarang ku have fun
    (84.0,  STAGE + Vector((0.00, -5.58, 4.58)), STAGE + Vector((0.0, 0.00, 0.06)),  Z_UP, 0.0, 28.0, 7.2, 2.2, 2.00),  # Print-poster lock-in
    (105.0, STAGE + Vector((0.00, -5.54, 4.58)), STAGE + Vector((0.0, 0.00, 0.06)),  Z_UP, 0.0, 28.0, 7.2, 2.6, 2.00),  # Deadpan lock through slam & lift unveil!
    (119.0, STAGE + Vector((0.00, -6.05, 5.12)), STAGE + Vector((0.0, -0.08, 0.04)), Z_UP, 0.0, 27.5, 7.9, 3.0, 2.10),  # Museum-grade 20s finale elevation drift
    (128.0, STAGE + Vector((0.00, -6.30, 5.38)), STAGE + Vector((0.0, -0.12, 0.02)), Z_UP, 0.0, 27.5, 8.2, 3.0, 2.10),
]

Q4 = []
for idx, k in enumerate(CK_4):
    q = P3_F119_QUAT.copy() if idx <= 1 else look_quat(k[1], k[2], k[3], k[4])
    if Q4 and Q4[-1].dot(q) < 0.0:
        q.negate()
    Q4.append(q)


def sample_raw(f):
    f = max(CK_4[0][0], min(CK_4[-1][0] - 1e-4, f))
    i = max(idx for idx in range(len(CK_4) - 1) if CK_4[idx][0] <= f)
    a, b = CK_4[i], CK_4[i + 1]
    u = (f - a[0]) / (b[0] - a[0])
    return (
        a[1].lerp(b[1], u),
        Q4[i].slerp(Q4[i + 1], u),
        a[5] + (b[5] - a[5]) * u,
        a[6] + (b[6] - a[6]) * u,
        a[7] + (b[7] - a[7]) * u,
        a[8] + (b[8] - a[8]) * u,
    )


def eval_cam(f):
    if f <= 0.25:
        return P3_F119_LOC.copy(), P3_F119_QUAT.copy(), P3_F119_LENS, P3_F119_FD, P3_F119_FSTOP

    _, _, _, _, sig_local, _ = sample_raw(f)
    sig = max(0.7, sig_local)
    acc_p = Vector((0.0, 0.0, 0.0))
    acc_q = [0.0, 0.0, 0.0, 0.0]
    acc_l = 0.0
    acc_f = 0.0
    acc_fs = 0.0
    wt_sum = 0.0
    q_ref = None
    half_win = int(math.ceil(sig * 3.0)) * 2
    for k in range(-half_win, half_win + 1):
        d = k * 0.5
        w = math.exp(-(d * d) / (2.0 * sig * sig))
        p, q, l, foc, _, fs = sample_raw(f + d)
        if q_ref is None:
            q_ref = q
        elif q_ref.dot(q) < 0.0:
            q = -q
        acc_p += p * w
        for ci in range(4):
            acc_q[ci] += q[ci] * w
        acc_l += l * w
        acc_f += foc * w
        acc_fs += fs * w
        wt_sum += w

    pos = acc_p / wt_sum
    qn = Quaternion([c / wt_sum for c in acc_q]).normalized()
    lens = acc_l / wt_sum
    foc = acc_f / wt_sum
    fstop = acc_fs / wt_sum

    # C2-smooth exact lock into Part 3 f119 over f0..f4 so f0 is 100.000% pixel-identical!
    if f < 4.5:
        b = ss(0.25, 4.5, f)
        q0 = P3_F119_QUAT.copy()
        if q0.dot(qn) < 0.0:
            q0.negate()
        pos = P3_F119_LOC.lerp(pos, b)
        qn = q0.slerp(qn, b)
        lens = P3_F119_LENS + (lens - P3_F119_LENS) * b
        foc = P3_F119_FD + (foc - P3_F119_FD) * b
        fstop = P3_F119_FSTOP + (fstop - P3_F119_FSTOP) * b

    # 2.5-frame damped heavy clay impact thud right on Notary Monolith slam (f92.0)!
    dt = f - 92.0
    if 0.0 <= dt < 4.5:
        env = math.exp(-1.15 * dt) * math.sin(2.6 * dt)
        pos = pos + Vector((0.0, 0.0, -0.055 * env))
        qn = qn @ Quaternion((0.0, 0.0, 1.0), math.radians(0.45 * env))

    return pos, qn, lens, foc, fstop


cam_data = bpy.data.cameras.new('MainCam')
cam_obj = bpy.data.objects.new('MainCam', cam_data)
sc.collection.objects.link(cam_obj)
sc.camera = cam_obj
cam_obj.rotation_mode = 'QUATERNION'
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = P3_F119_FSTOP
cam_data.clip_start = 0.05
cam_data.clip_end = 250.0


# ==============================================================================
# LIGHTING (Exact Part 3 f119 -> Serene Gratitude Skylight -> Luxury Tabletop)
# ==============================================================================
world = bpy.data.worlds.new('World')
sc.world = world
w_nt = world.node_tree
bg_node = next(n for n in w_nt.nodes if n.type == 'BACKGROUND')
bg_node.inputs[0].default_value = (0.0010, 0.0010, 0.0015, 1.0)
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
    if kind == 'AREA':
        ld.shape = 'RECTANGLE'
        ld.size = size[0]
        ld.size_y = size[1]
    elif kind == 'SPOT':
        ld.shadow_soft_size = size
    return ld, lo


SPOT_MAIN, SPOT_MAIN_O = add_light('Spot_Main', 'SPOT', STAGE + Vector((0.0, -1.2, 9.8)), STAGE + Vector((0.0, 0.0, 0.4)), 4200.0, 0.35, (1.0, 0.99, 0.97))
SPOT_MAIN.spot_size = math.radians(48.0)
SPOT_MAIN.spot_blend = 0.38

RIM_MAIN, RIM_MAIN_O = add_light('Rim_Main', 'AREA', STAGE + Vector((0.0, 3.6, 4.8)), STAGE + Vector((0.0, 0.3, 1.4)), 1500.0, (4.6, 0.95), (0.94, 0.97, 1.0))
RIM_MAIN.spread = math.radians(58.0)

FRONT_MAIN, FRONT_MAIN_O = add_light('Front_Main', 'AREA', STAGE + Vector((-2.2, -5.8, 3.6)), STAGE + Vector((0.0, 0.3, 1.4)), 340.0, (2.2, 1.6), (1.0, 0.99, 0.98))
FRONT_MAIN.spread = math.radians(65.0)

# Subtle dedicated low side-graze rim strictly for Beat 3 Monolith Block bevels & Flat Winning Card edges (zero mirror glare!)
CARD_RIM, CARD_RIM_O = add_light('Card_Rim', 'AREA', STAGE + Vector((5.4, -1.6, 1.5)), STAGE + Vector((1.6, -0.8, 0.4)), 0.0, (1.4, 0.6), (0.97, 0.98, 1.0))
CARD_RIM.spread = math.radians(48.0)


# ==============================================================================
# ANIMATION BAKING (100% Continuous Single-Take + Sparse hide_render for Fast HIP)
# ==============================================================================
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


flat_x = Quaternion((1.0, 0.0, 0.0), -math.pi * 0.5)
sv_p0 = STAGE + Vector((2.68, 0.15, 0.652))
sv_q0 = Quaternion((0.0, 0.0, 1.0), math.radians(-12.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(-10.0))

# Exact Bookend Winning Card flat pose on dark velvet felt beside lower-right corner of ribbon!
WIN_CARD_LOC = STAGE + Vector((2.68, -1.75, 0.044))
WIN_CARD_QUAT = Quaternion((0.0, 0.0, 1.0), math.radians(-14.0)) @ flat_x
WIN_CARD_SCL = 1.02

# Sparse hide_render transition frames (prevents per-frame GPU BVH rebuilds!)
VIS_FRAMES = {-2, 5, 6, 9, 10, 11, 12, 14, 15, 48, 49, 50, 53, 54, 55, 77, 78, 80, 87, 88, 93, 106, 121}

for f in range(-2, 122):
    # 1. Camera
    cp, cq, clens, cfoc, cfstop = eval_cam(float(f))
    bake_kf(cam_obj, f, loc=cp, rot_q=cq)
    cam_data.lens = clens
    cam_data.keyframe_insert('lens', frame=f)
    cam_data.dof.focus_distance = cfoc
    cam_data.dof.keyframe_insert('focus_distance', frame=f)
    cam_data.dof.aperture_fstop = cfstop
    cam_data.dof.keyframe_insert('aperture_fstop', frame=f)

    # 2. Smooth Lighting Choreography (Part 3 lock -> Gratitude Skylight -> Zero-Glare Balenciaga Tabletop)
    u_sky_in = ss(6.0, 18.0, f)
    u_sky_out = ss(44.0, 54.0, f)
    u_tab = ss(45.0, 58.0, f)
    u_b3 = ss(72.0, 86.0, f)

    # Soft cathedral alabaster skylight glow behind MAKASIH TUHAN (clearly visible, never washes out white letters!)
    SOCK_SKY_E.default_value = 0.62 * u_sky_in * (1.0 - u_sky_out)
    SOCK_SKY_E.keyframe_insert('default_value', frame=f)

    # Main overhead spot: 4200W (P3 lock) -> 4450W (Beat 1) -> 2400W off-axis raking (tactile cotton ribbon, zero blowout!)
    spot_e = 4200.0 + 250.0 * u_sky_in * (1.0 - u_tab) - 1800.0 * u_tab
    spot_loc = (STAGE + Vector((0.0, -1.2, 9.8))).lerp(STAGE + Vector((2.6, -1.8, 9.0)), u_tab)
    spot_tgt_b1 = (STAGE + Vector((0.0, 0.0, 0.4))).lerp(STAGE + Vector((0.0, 0.25, 1.55)), u_sky_in)
    spot_tgt = spot_tgt_b1.lerp(STAGE + Vector((0.0, -0.15, 0.05)), u_tab)
    SPOT_MAIN.energy = spot_e
    SPOT_MAIN.spot_size = math.radians(48.0 + 6.0 * u_sky_in + 4.0 * u_tab)
    SPOT_MAIN.spot_blend = 0.38 + 0.08 * u_tab
    SPOT_MAIN.keyframe_insert('energy', frame=f)
    SPOT_MAIN.keyframe_insert('spot_size', frame=f)
    SPOT_MAIN.keyframe_insert('spot_blend', frame=f)
    bake_kf(SPOT_MAIN_O, f, loc=spot_loc, rot_e=(spot_tgt - spot_loc).to_track_quat('-Z', 'Y').to_euler())

    # Architectural rim: shifts OFF camera mirror reflection axis in Beat 2/3 -> low side-back grazer for razor Monolith silhouette & zero grey ink washout!
    rim_e = 1500.0 + 300.0 * u_sky_in * (1.0 - u_tab) - 720.0 * u_tab
    rim_loc = (STAGE + Vector((0.0, 3.6, 4.8))).lerp(STAGE + Vector((-5.6, 3.2, 2.2)), u_tab)
    rim_tgt = (STAGE + Vector((0.0, 0.3, 1.4))).lerp(STAGE + Vector((0.0, -0.20, 0.65)), u_tab)
    RIM_MAIN.energy = rim_e
    RIM_MAIN.keyframe_insert('energy', frame=f)
    bake_kf(RIM_MAIN_O, f, loc=rim_loc, rot_e=(rim_tgt - rim_loc).to_track_quat('-Z', 'Y').to_euler())

    # Gentle front fill: 340W -> 380W (Beat 1) -> 220W (Beat 2/3 keeps velvet deep black & monolith dramatic!)
    front_e = 340.0 + 40.0 * u_sky_in * (1.0 - u_tab) - 120.0 * u_tab
    FRONT_MAIN.energy = front_e
    FRONT_MAIN.keyframe_insert('energy', frame=f)

    # Beat 3 subtle low side-graze rim for Monolith chamfer & flat card white pips
    CARD_RIM.energy = 240.0 * u_b3
    CARD_RIM.keyframe_insert('energy', frame=f)

    # Inner ring gently sinks flush into obsidian velvet right before ribbon unfurls (f46..f49) so ribbon rests 100% flat!
    z_ring_in = 0.006 - 0.024 * ss(46.0, 49.0, f)
    bake_kf(S4_RING_IN, f, loc=STAGE + Vector((0.0, 0.0, z_ring_in)))

    # 3. Sparse Visibility Isolation
    if f in VIS_FRAMES:
        set_hide_tree([S4_IMTHE, S4_GAADA], f >= 9, f)
        set_hide_tree([o for o, _, _ in S4_ONE_OBJS], f >= 12, f)
        set_hide_tree(S4_SKY_HALO, (f < 6) or (f >= 55), f)
        set_hide_tree([o for o, _, _ in S4_MAK_OBJS], (f < 10) or (f >= 53), f)
        set_hide_tree([o for o, _, _ in S4_TUH_OBJS], (f < 14) or (f >= 53), f)
        set_hide_tree(S4_RIBBON_ALL, f < 49, f)
        set_hide_tree(S4_SEKARANG, (f < 53) or (f >= 80), f)
        set_hide_tree(S4_UDAH, f < 77, f)
        set_hide_tree(SEAL_ROOT, f < 93, f)
        set_hide_tree(S4_NOTARY_BLOCK, (f < 87) or (f >= 106), f)

    # 4. Part 3 Handoff Exit (f2..f11)
    SOCK_IMTHE_REV.default_value = 1.05 - 1.12 * ss(2.0, 8.0, f)
    SOCK_IMTHE_REV.keyframe_insert('default_value', frame=f)
    SOCK_GAADA_REV.default_value = 1.05 - 1.12 * ss(2.0, 8.0, f)
    SOCK_GAADA_REV.keyframe_insert('default_value', frame=f)

    u_one_sink = ease_in_cubic(3.0, 11.0, f)
    for fg, lx0, idx in S4_ONE_OBJS:
        bake_kf(fg, f, loc=STAGE + Vector((lx0, 0.40, 0.005 - 3.15 * u_one_sink)), rot_e=(0.0, 0.0, 0.0))

    # 5. BEAT 1: 2-Tier Editorial 'MAKASIH' (z=2.12) + 'TUHAN' (z=0.18) -> graceful upward exit (f44..f52)
    u_grat_exit = ease_in_cubic(44.0, 52.0, f)
    for fg, lx0, idx in S4_MAK_OBJS:
        u_in = ease_out_cubic(10.5 + idx * 0.35, 19.5 + idx * 0.35, f)
        z_m = -1.25 + (MAK_Z + 1.25) * u_in + 6.80 * u_grat_exit
        bake_kf(fg, f, loc=STAGE + Vector((lx0, 0.35, z_m)), rot_e=(0.0, 0.0, 0.0))

    for fg, lx0, idx in S4_TUH_OBJS:
        u_in = ease_out_cubic(14.5 + idx * 0.45, 23.5 + idx * 0.45, f)
        z_t = -1.75 + (TUH_Z + 1.75) * u_in + 6.80 * u_grat_exit
        bake_kf(fg, f, loc=STAGE + Vector((lx0, 0.35, z_t)), rot_e=(0.0, 0.0, 0.0))

    # 6. BEAT 2: Balenciaga Matte-White Archival Ribbon Unfurl (f49..f67, crisp steady glide -> f54 already 25% unfurled!) + 'sekarang ku have fun' (f54..f79)
    t_rib = max(0.0, min(1.0, (f - 49.0) / 18.0))
    u_rib = t_rib * t_rib * (3.0 - 2.0 * t_rib) * 0.45 + t_rib * 0.55
    rib_rev = -0.02 + 1.06 * u_rib
    SOCK_RIBBON_W.default_value = rib_rev
    SOCK_RIBBON_W.keyframe_insert('default_value', frame=f)
    SOCK_RIBBON_LINE.default_value = rib_rev
    SOCK_RIBBON_LINE.keyframe_insert('default_value', frame=f)

    if f <= 73:
        sek_rev = -0.02 + 1.07 * ss(54.0, 70.0, f)
    else:
        sek_rev = 1.05 - 1.12 * ss(74.0, 79.0, f)
    SOCK_SEKARANG_REV.default_value = sek_rev
    SOCK_SEKARANG_REV.keyframe_insert('default_value', frame=f)

    # 7. BEAT 3: Print-Poster Jet-Black Script 'udah kebeli, ku gak mau' (f78..f88)
    SOCK_UDAH_REV.default_value = -0.02 + 1.07 * ss(78.0, 88.0, f)
    SOCK_UDAH_REV.keyframe_insert('default_value', frame=f)

    # 8. BEAT 3: Heavy Architectural Notary Monolith Block Slam (f88..f92 -> 5f hold f92..f97 -> lift f97..f105)
    if f <= 88:
        z_blk = 3.90
    elif f <= 92:
        t_drop = (f - 88.0) / 4.0
        # Punchy gravity plunge so f91 catches the monolith mid-air ~1.25m above the pristine ribbon with crisp motion blur!
        z_blk = 3.90 - (3.90 - RIB_Z1) * (t_drop ** 1.38)
    elif f <= 97:
        # 5-frame deadpan motionless heavy hold flat on the white ribbon!
        z_blk = RIB_Z1
    elif f <= 105:
        # Authoritative straight upward lift revealing '[ NO REFUND ]' cleanly underneath!
        z_blk = RIB_Z1 + 4.30 * ss(97.0, 105.0, f)
    else:
        z_blk = 4.35
    bake_kf(S4_NOTARY_BLOCK, f, loc=STAGE + Vector((0.0, SEAL_CY, z_blk)), rot_e=(0.0, 0.0, 0.0))

    # 9. Single Continuous Hero Black Diamond Card Trajectory (f0..f119):
    if f <= 3:
        bake_kf(S4_CARD, f, loc=sv_p0, rot_q=sv_q0, scl=(1.05, 1.05, 1.05))
    elif f <= 48:
        u_orb = ss(3.5, 47.5, f)
        u_lift = ss(3.5, 12.0, f)
        # Orbit radius 3.25m keeps 100% of card cleanly inside frame at f30 while gliding right inside the outer white ring!
        phi = math.radians(3.0 - 189.0 * u_orb)
        r_orb = 2.68 + (3.25 - 2.68) * u_lift + 0.15 * ss(40.0, 48.0, f)
        z_orb = 0.652 + (0.44 - 0.652) * u_lift - 0.16 * ss(42.0, 48.0, f)
        p_orb = STAGE + Vector((r_orb * math.cos(phi), r_orb * math.sin(phi), z_orb))
        p_rib0 = STAGE + Vector((RIB_X0 - 0.06, 0.30, 0.28))
        b_rib0 = ss(43.0, 48.0, f)
        p_c = p_orb.lerp(p_rib0, b_rib0)

        q_orb = Quaternion((0.0, 0.0, 1.0), phi + math.radians(90.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(8.0)) @ flat_x
        q_rib0 = Quaternion((0.0, 0.0, 1.0), math.radians(-16.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(-10.0)) @ flat_x
        q_c = sv_q0.slerp(q_orb, ss(3.5, 10.5, f)).slerp(q_rib0, b_rib0)
        sc_c = 1.05 - 0.11 * u_lift + 0.04 * b_rib0
        bake_kf(S4_CARD, f, loc=p_c, rot_q=q_c, scl=(sc_c, sc_c, sc_c))
    elif f <= 67:
        # Physically leads/pulls the unfurling leading edge of the Balenciaga archival ribbon left-to-right!
        x_lead = RIB_X0 + (RIB_X1 - RIB_X0) * u_rib + 0.14
        y_lead = 0.30 + 0.12 * math.sin(math.pi * u_rib)
        z_lead = 0.26 + 0.06 * math.sin(math.pi * u_rib)
        q_pull = (
            Quaternion((0.0, 0.0, 1.0), math.radians(-16.0 + 38.0 * u_rib))
            @ Quaternion((0.0, 1.0, 0.0), math.radians(-10.0 + 8.0 * u_rib))
            @ flat_x
        )
        bake_kf(S4_CARD, f, loc=STAGE + Vector((x_lead, y_lead, z_lead)), rot_q=q_pull, scl=(0.98, 0.98, 0.98))
    elif f <= 84:
        # Graceful wide-arc wrist-glide clear of ribbon right corner down onto the dark velvet bookend spot (2.68, -1.75, 0.044)!
        u_land = ease_out_cubic(67.0, 84.0, f)
        p_start = STAGE + Vector((RIB_X1 + 0.14, 0.30, 0.26))
        p_mid = STAGE + Vector((3.82, -1.05, 0.44))
        iu = 1.0 - u_land
        p_c = p_start * (iu * iu) + p_mid * (2.0 * u_land * iu) + WIN_CARD_LOC * (u_land * u_land)
        q_start = Quaternion((0.0, 0.0, 1.0), math.radians(22.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(-2.0)) @ flat_x
        q_c = q_start.slerp(WIN_CARD_QUAT, ss(67.0, 83.0, f))
        sc_c = 0.98 + (WIN_CARD_SCL - 0.98) * u_land
        bake_kf(S4_CARD, f, loc=p_c, rot_q=q_c, scl=(sc_c, sc_c, sc_c))
    else:
        # Calm, flat, face-up winning bookend card resting coolly on the dark velvet felt!
        bake_kf(S4_CARD, f, loc=WIN_CARD_LOC, rot_q=WIN_CARD_QUAT, scl=(WIN_CARD_SCL, WIN_CARD_SCL, WIN_CARD_SCL))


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
    print(f'[QA f={f:06.2f}] {label:<22} {"OK" if ok else "CLIP!"}  x=[{min(xs):.2f}, {max(xs):.2f}]  y=[{min(ys):.2f}, {max(ys):.2f}]  z_min={min(zs):.2f}')
    return ok


print('=== PART 4 GRAND FINALE CAMERA & FRAMING QA ===')
check_bounds(0.0, 'P3 Handoff ONE', [STAGE + Vector((-ONE_W * 0.5, 0.40, 0.05)), STAGE + Vector((ONE_W * 0.5, 0.40, ONE_H))])
check_bounds(30.0, 'MAKASIH', [STAGE + Vector((-MAK_W * 0.5, 0.35, MAK_Z)), STAGE + Vector((MAK_W * 0.5, 0.35, MAK_Z + MAK_H))])
check_bounds(30.0, 'TUHAN', [STAGE + Vector((-TUH_W * 0.5, 0.35, TUH_Z)), STAGE + Vector((TUH_W * 0.5, 0.35, TUH_Z + TUH_H))])
check_bounds(70.0, 'BalenciagaRibbon', [STAGE + Vector((RIB_X0, RIB_Y0, RIB_Z1)), STAGE + Vector((RIB_X1, RIB_Y1, RIB_Z1))])
check_bounds(70.0, 'sekarang ku have fun', [STAGE + Vector((-SEK_W * 0.5, -2.02, 0.02)), STAGE + Vector((SEK_W * 0.5, -1.52, 0.02))])
check_bounds(86.0, 'udah kebeli, ku gak', [STAGE + Vector((-UDAH_W * 0.5, 0.46, 0.04)), STAGE + Vector((UDAH_W * 0.5, 1.18, 0.04))])
check_bounds(94.0, 'NotaryBlock', [STAGE + Vector((-2.30, SEAL_CY - 0.58, RIB_Z1)), STAGE + Vector((2.30, SEAL_CY + 0.58, RIB_Z1 + 1.48))])
check_bounds(112.0, '[ NO REFUND ] Seal', [STAGE + Vector((-2.175, SEAL_CY - 0.44, 0.05)), STAGE + Vector((2.175, SEAL_CY + 0.44, 0.05))])
check_bounds(112.0, 'WinningCard', [WIN_CARD_LOC + Vector((-0.44, -0.58, 0.0)), WIN_CARD_LOC + Vector((0.44, 0.58, 0.05))])
check_bounds(112.0, 'Finale Ribbon', [STAGE + Vector((RIB_X0, RIB_Y0, RIB_Z1)), STAGE + Vector((RIB_X1, RIB_Y1, RIB_Z1))])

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

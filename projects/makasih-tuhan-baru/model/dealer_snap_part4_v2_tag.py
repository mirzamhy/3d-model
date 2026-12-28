"""Tenxi & dia — 'Makasih Tuhan' — Part 4B Alternate Grand Finale (00:15.0 - 00:20.0) Clay Previs:
'CHISELED MONOLITH x OFF-WHITE SECURITY TAG'.

Seamless single-take continuation from Part 3 f119 (24 fps, 134 BPM: 1 beat = 10.75f, 1 bar = 43f).
ZERO hard cuts, ZERO ribbon, ZERO notary stamp, ZERO cash register — inverted-polarity museum sculpture:
  - f0..f46   : Beat 1 ('MAKASIH TUHAN') exact Part 3 f119 handoff -> ONE sinks & texts fade ->
                massive pierced alabaster stone-clay monolith rises with deep jet-charcoal stone-cut
                'MAKASIH / TUHAN' + gleaming upper-right drilled eyelet under serene cathedral skylight
  - f46..f78  : Beat 2 ('sekarang ku have fun') confident 30 deg rightward corner orbit (-9 deg playful bank
                settling level) -> crisp white 'sekarang ku have fun' on dark velvet foreground while Hero
                Card arcs up framing the corner eyelet as a sculpted Off-White matte-black zip-tie loop +
                ratchet head threads cleanly through the pierced stone bore
  - f78..f119 : Beat 3 ('udah kebeli, ku gak mau REFUND') inverted matte-black Off-White security hang-tag
                ('NO REFUND' crisp white relief + white grommet + hairline border + diagonal ticks) swings
                into sharp foreground-right focus -> f92 cheeky 2f mechanical zip-tie cinch tug + silky damped
                pendulum settle -> Hero Card tucked coolly at monolith lower-left base -> museum-irony poster hold

Usage:
  blender -b --factory-startup --python dealer_snap_part4_v2_tag.py -- \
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


OUT_DIR = get_arg('--out', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frame', 'part4b_qc_v1'))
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

random.seed(604)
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


def catmull_rom_3d(pts, subdiv=10, closed=True):
    n = len(pts)
    out = []
    segs = n if closed else n - 1
    for i in range(segs):
        p0 = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p1 = pts[i % n]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed else pts[min(n - 1, i + 2)]
        for k in range(subdiv):
            u = k / subdiv
            u2 = u * u
            u3 = u2 * u
            v = 0.5 * (
                2.0 * p1
                + (p2 - p0) * u
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
            )
            out.append(v)
    if not closed:
        out.append(pts[-1].copy())
    return out


# ---------- Materials (Rick Owens Alabaster Monolith x Virgil Abloh Off-White Security Tag) ----------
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
    """Serene cathedral alabaster skylight column fading cleanly into deep obsidian void."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
    bsdf.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Location'].default_value = (-1.00, -1.05, 0.0)
    mp.inputs['Scale'].default_value = (2.00, 1.80, 1.0)
    grad = nt.nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'QUADRATIC_SPHERE'
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'B_SPLINE'
    ramp.color_ramp.elements[0].position = 0.02
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.45)
    e_mid.color = (0.26, 0.275, 0.30, 1.0)
    ramp.color_ramp.elements[-1].position = 1.0
    ramp.color_ramp.elements[-1].color = (0.92, 0.94, 0.97, 1.0)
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


def make_ziptie_reveal_material(name='Rev_ZipTie', base_val=0.018, rough=0.32, coat=0.35, edge_soft=0.012):
    """Fixed-topology UV.x shader-reveal satin-black nylon material for the Off-White zip-tie loop."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    out_node = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf.inputs['Base Color'].default_value = (base_val, base_val, base_val * 1.04, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = 0.16

    tc = nt.nodes.new('ShaderNodeTexCoord')
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 18.0
    ns.inputs['Detail'].default_value = 3.0
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.04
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
M_CRISP_W = make_clay('Clay_CrispWhite', 0.94, rough=0.45, bump_str=0.03)
M_TAG_W = make_clay('Clay_TagWhiteInk', 0.88, rough=0.58, tint=(1.0, 0.996, 0.990), bump_str=0.02, spec_ior=0.08)
M_ONE_W = make_clay('Clay_OneWhite', 0.92, rough=0.42, bump_str=0.04, coat=0.22, coat_rough=0.18)
M_ALABASTER = make_clay('Clay_AlabasterStone', 0.72, rough=0.76, tint=(0.990, 0.983, 0.970), bump_str=0.08, bump_scale=16.0, coat=0.0, spec_ior=0.05)
M_CARVE_BLK = make_clay('Clay_StoneCutBlack', 0.010, rough=0.90, tint=(1.0, 1.0, 1.0), bump_str=0.04, bump_scale=20.0, coat=0.0, spec_ior=0.01)
M_GROMMET = make_clay('Clay_CharcoalGrommet', 0.022, rough=0.34, tint=(0.96, 0.98, 1.0), bump_str=0.02, coat=0.30, coat_rough=0.18)
M_MID = make_clay('Clay_Mid', 0.24, rough=0.64, bump_str=0.08)
M_BLACK = make_clay('Clay_Black', 0.016, rough=0.48, tint=(1.0, 1.0, 1.0), bump_str=0.05, coat=0.08)
M_OBSIDIAN = make_clay('Clay_ObsidianPlinth', 0.012, rough=0.88, tint=(0.98, 0.99, 1.0), bump_str=0.08, bump_scale=18.0, coat=0.0, spec_ior=0.05)

# Off-White Industrial Zip-Tie & DEEP JET MATTE-BLACK Security Hang-Tag Materials (20:1 inverted contrast!)
M_ZIP_SOLID = make_clay('Clay_ZipTieSolid', 0.013, rough=0.46, tint=(0.96, 0.98, 1.0), bump_str=0.03, bump_scale=18.0, coat=0.16, coat_rough=0.22, spec_ior=0.12)
M_ZIP_REV, SOCK_ZIP_REV = make_ziptie_reveal_material('Rev_ZipTieLoop', base_val=0.013, rough=0.46, coat=0.16, edge_soft=0.012)
M_TAG_BLK = make_clay('Clay_SecurityTagBlack', 0.010, rough=0.82, tint=(0.98, 0.99, 1.0), bump_str=0.04, bump_scale=22.0, coat=0.0, spec_ior=0.03)
M_SKY_HALO, SOCK_SKY_E = make_skylight_halo_material('Mat_SkylightHalo')

# Fixed-topology UV shader-reveal script materials
M_IMTHE_REV, SOCK_IMTHE_REV = TG.make_reveal_material('Rev_ImThe', base_val=0.93, rough=0.45, edge_soft=0.015)
M_GAADA_REV, SOCK_GAADA_REV = TG.make_reveal_material('Rev_Gaada', base_val=0.93, rough=0.46, edge_soft=0.015)
M_SEKARANG_REV, SOCK_SEKARANG_REV = TG.make_reveal_material('Rev_Sekarang', base_val=0.94, rough=0.46, edge_soft=0.015)
M_UDAH_REV, SOCK_UDAH_REV = TG.make_reveal_material('Rev_Udah', base_val=0.94, rough=0.46, edge_soft=0.015)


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


def make_box(name, loc, dim, mat, bev=0.02, rot=(0, 0, 0), parent=None):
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


def circle_pts(cx, cy, r, steps=40):
    return [(cx + r * math.cos(2.0 * math.pi * k / steps), cy + r * math.sin(2.0 * math.pi * k / steps)) for k in range(steps)]


def chamfer_rect_pts(x0, x1, y0, y1, ch):
    return [
        (x0 + ch, y0), (x1 - ch, y0), (x1, y0 + ch), (x1, y1 - ch),
        (x1 - ch, y1), (x0 + ch, y1), (x0, y1 - ch), (x0, y0 + ch),
    ]


def hang_tag_pts(hw, y_top, y_bot, top_ch=0.22, bot_ch=0.055):
    """Iconic architectural Off-White / luxury hang-tag silhouette (notched top shoulders + crisp chamfered base)."""
    return [
        (-hw + bot_ch, y_bot),
        (hw - bot_ch, y_bot),
        (hw, y_bot + bot_ch),
        (hw, y_top - top_ch),
        (hw - top_ch, y_top),
        (-hw + top_ch, y_top),
        (-hw, y_top - top_ch),
        (-hw, y_bot + bot_ch),
    ]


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


def build_ziptie_loop(name, ctrl_pts, mat, rx=0.038, ry=0.026, rings=14):
    """Closed fixed-topology sculpted Off-White zip-tie strap mesh with sequential 'RevealUV' uv.x in [0..1]."""
    pts = catmull_rom_3d([Vector(p) for p in ctrl_pts], subdiv=14, closed=True)
    n = len(pts)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new('RevealUV')

    # Arc length along closed loop for uniform threading speed
    acc = [0.0]
    for i in range(n):
        acc.append(acc[-1] + (pts[(i + 1) % n] - pts[i]).length)
    total_len = acc[-1] or 1.0

    # Parallel transport frame around closed 3D loop (zero twist!)
    ring_verts = []
    ring_u = []
    t0 = (pts[1] - pts[-1]).normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.85 else Vector((1.0, 0.0, 0.0))
    n_vec = t0.cross(ref).normalized()
    b_vec = t0.cross(n_vec).normalized()

    for i in range(n):
        p_prev = pts[(i - 1) % n]
        p_next = pts[(i + 1) % n]
        tang = (p_next - p_prev).normalized()
        # Project previous normal perpendicular to new tangent
        n_vec = (n_vec - tang * n_vec.dot(tang))
        if n_vec.length < 1e-6:
            n_vec = tang.cross(Vector((0.0, 1.0, 0.0))).normalized()
        else:
            n_vec.normalize()
        b_vec = tang.cross(n_vec).normalized()

        ring = []
        for k in range(rings):
            ang = 2.0 * math.pi * k / rings
            pos = pts[i] + n_vec * (rx * math.cos(ang)) + b_vec * (ry * math.sin(ang))
            ring.append(bm.verts.new(pos))
        ring_verts.append(ring)
        ring_u.append(acc[i] / total_len)

    # Stitch closed tube (duplicate final seam UV cleanly to 1.0)
    for i in range(n):
        r0 = ring_verts[i]
        r1 = ring_verts[(i + 1) % n]
        u0 = ring_u[i]
        u1 = ring_u[i + 1] if (i + 1) < n else 1.0
        for k in range(rings):
            kn = (k + 1) % rings
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.smooth = True
            for lp, uvx in zip(f.loops, (u0, u0, u1, u1)):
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
# SCENE CONSTRUCTION (SINGLE CONTINUOUS OBSIDIAN ARENA)
# ==============================================================================
# 1. Exact Part 3 f119 Circular Velvet Arena + Rings
S4B_PLINTH = make_cyl('S4B_Plinth', STAGE + Vector((0.0, 0.0, -0.45)), 6.20, 0.90, M_OBSIDIAN, bev=0.04, n=112)
S4B_RING_OUT = make_torus('S4B_RingOuter', STAGE + Vector((0.0, 0.0, 0.008)), 4.25, 0.026, M_CRISP_W, segs=112)
S4B_RING_IN = make_torus('S4B_RingInner', STAGE + Vector((0.0, 0.0, 0.006)), 2.15, 0.016, M_MID, segs=96)

# Serene Cathedral Skylight Halo Backdrop (tall alabaster glow behind monolith in Beat 1, dims gently for Beat 3 drama)
bpy.ops.mesh.primitive_plane_add(size=1.0, location=STAGE + Vector((0.0, 6.4, 3.10)), rotation=(0.0, 0.0, 0.0))
S4B_SKY_HALO = bpy.context.object
S4B_SKY_HALO.name = 'S4B_SkylightHalo'
S4B_SKY_HALO.scale = (14.5, 10.5, 1.0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
S4B_SKY_HALO.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
S4B_SKY_HALO.data.materials.append(M_SKY_HALO)
S4B_SKY_HALO.visible_shadow = False

# 2. Exact Part 3 f119 Handoff Elements (ONE + "I'm the" + "gaada lawan")
ONE_W, ONE_H = 4.15, 2.42
one_layout = TG.layout_word('ONE', ONE_W, ONE_H, envelope=lambda u: (0.0, 1.0), suits=('pill',), tracking=0.065)
S4B_ONE_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(one_layout):
    fg = TG.sculpt_clay(f'S4B_ONE_{i}_{ch}', contours, 0.56, M_ONE_W, bevel=0.055, puff=0.032, dent=0.006, seed=i + 120)
    min_z = min(v.co.z for v in fg.data.vertices)
    for v in fg.data.vertices:
        v.co.z -= min_z
    fg.data.update()
    bk = TG.sculpt_clay(f'S4B_ONE_{i}_{ch}_bk', contours, 0.28, M_BLACK, bevel=0.045, offset=0.058, y_shift=0.22, puff=0.01, dent=0.003, seed=i + 140)
    for v in bk.data.vertices:
        v.co.z -= min_z
    bk.data.update()
    bk.parent = fg
    S4B_ONE_OBJS.append((fg, cx - ONE_W * 0.5, i))

S4B_IMTHE = TG.build_brush_word(
    'S4B_Word_ImThe', "I'm the", width=2.05, thickness=0.125, mat=M_IMTHE_REV,
    flat=False, flatten=0.32, reveal_mode='stroke', slant=0.12, wobble=0.03
)
S4B_IMTHE.location = STAGE + Vector((-1.025, 0.25, 2.74))

S4B_GAADA = TG.build_brush_word(
    'S4B_Word_gaada', 'gaada lawan', width=3.65, thickness=0.145, mat=M_GAADA_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.04
)
S4B_GAADA.location = STAGE + Vector((-1.825, -2.08, 0.015))

# 3. BEAT 1 HERO: REAL PIERCED ALABASTER STONE MONOLITH + CARVED JET-CHARCOAL 'MAKASIH' / 'TUHAN'
MONO_Y = 0.50
EYE_X, EYE_Z, EYE_R = 2.14, 2.62, 0.19
MONO_ROOT = bpy.data.objects.new('S4B_MonolithRoot', None)
sc.collection.objects.link(MONO_ROOT)
MONO_ROOT.location = STAGE + Vector((0.0, MONO_Y, 0.0))

# Outer chamfered stone rectangle (5.30m wide x 3.10m tall x 0.66m deep after 0.05 bevel!) + REAL pierced circular eyelet bore (r=0.19 clear!)
mono_outer = chamfer_rect_pts(-2.60, +2.60, 0.05, 3.05, ch=0.06)
mono_hole = circle_pts(EYE_X, EYE_Z, EYE_R + 0.05, steps=48)
S4B_MONO_BODY = TG.build_plaque(
    'S4B_MonolithBody', [mono_outer, mono_hole], depth=0.56, mat=M_ALABASTER, bevel_depth=0.050, bevel_res=3
)
S4B_MONO_BODY.parent = MONO_ROOT

# Subtle architectural charcoal base foot trim anchoring monolith cleanly onto arena floor
make_box('S4B_MonolithFoot', (0.0, 0.0, 0.032), (5.34, 0.70, 0.064), M_GROMMET, bev=0.014, parent=MONO_ROOT)

# Recessed dark charcoal metal-clay grommet collar lining the pierced upper-right eyelet (front + rear flanges + inner sleeve!)
grom_front = make_torus('S4B_EyeGromFront', (EYE_X, -0.322, EYE_Z), EYE_R + 0.018, 0.032, M_GROMMET, rot=(math.pi * 0.5, 0.0, 0.0), parent=MONO_ROOT, segs=48)
grom_back = make_torus('S4B_EyeGromBack', (EYE_X, +0.322, EYE_Z), EYE_R + 0.018, 0.032, M_GROMMET, rot=(math.pi * 0.5, 0.0, 0.0), parent=MONO_ROOT, segs=48)
grom_inner = TG.build_plaque(
    'S4B_EyeGromSleeve', [circle_pts(EYE_X, EYE_Z, EYE_R + 0.025, 48), circle_pts(EYE_X, EYE_Z, EYE_R - 0.008, 48)],
    depth=0.64, mat=M_GROMMET, bevel_depth=0.006, bevel_res=2
)
grom_inner.parent = MONO_ROOT

# Deep jet matte-charcoal stone-cut 'MAKASIH' (Tier 1, x_c=-0.28 so generous 0.33m margin left of eyelet!) & 'TUHAN' (Tier 2, 0.30m gap!)
MAK_W, MAK_H, MAK_XC, MAK_Z = 3.80, 0.82, -0.28, 1.82
mak_layout = TG.layout_word('MAKASIH', MAK_W, MAK_H, envelope=lambda u: (0.0, 1.0), suits=('oval', 'oval'), tracking=0.055)
for i, (ch, contours, cx, lw) in enumerate(mak_layout):
    pl = TG.build_plaque(f'S4B_MAK_{i}_{ch}', contours, depth=0.044, mat=M_CARVE_BLK, bevel_depth=0.009, bevel_res=2)
    pl.location = (MAK_XC + cx - MAK_W * 0.5, -0.342, MAK_Z)
    pl.parent = MONO_ROOT

TUH_W, TUH_H, TUH_XC, TUH_Z = 3.65, 1.08, -0.22, 0.44
tuh_layout = TG.layout_word('TUHAN', TUH_W, TUH_H, envelope=lambda u: (0.0, 1.0), suits=('oval',), tracking=0.055)
for i, (ch, contours, cx, lw) in enumerate(tuh_layout):
    pl = TG.build_plaque(f'S4B_TUH_{i}_{ch}', contours, depth=0.046, mat=M_CARVE_BLK, bevel_depth=0.010, bevel_res=2)
    pl.location = (TUH_XC + cx - TUH_W * 0.5, -0.342, TUH_Z)
    pl.parent = MONO_ROOT

# 4. BEAT 2/3 OFF-WHITE INDUSTRIAL MATTE-BLACK ZIP-TIE LOOP + RATCHET HEAD + RIBBED TAIL
# Physically threads RIGHT THROUGH pierced eyelet (2.14, 0.50, 2.62), wraps right edge (x=+2.65), and interlocks with Tag Pivot!
TAG_PIVOT_REL = Vector((3.04, -0.20, 1.98))  # Strictly right of x=+2.65 AND in front of y=+0.17 -> ZERO monolith/text clipping!
TAG_PIVOT = STAGE + TAG_PIVOT_REL

ZIP_ROOT = bpy.data.objects.new('S4B_ZipTieRoot', None)
sc.collection.objects.link(ZIP_ROOT)
ZIP_ROOT.location = STAGE + Vector((EYE_X, MONO_Y, EYE_Z))  # Scale/cinch pivot centered right at the stone eyelet!

# Control points relative to ZIP_ROOT (i.e. relative to eyelet center (2.14, 0.50, 2.62)):
# Eyelet bore is (0, -0.33..+0.33, 0), Tag pivot is (+0.90, -0.70, -0.64)!
ZIP_CTRL_LOCAL = [
    (0.06, -0.36, +0.02),   # Front hole mouth (start of RevealUV!)
    (0.08,  0.00, +0.02),   # Dead inside open bore (r_offset=0.082 < 0.19!)
    (0.08, +0.36, +0.01),   # Rear hole exit
    (0.62, +0.39, -0.04),   # Wraps behind right-rear chamfer (x=2.76 > 2.65, y=0.89 > 0.83!)
    (0.92, -0.04, -0.24),   # Sweeps cleanly along outside right wall
    (0.92, -0.58, -0.56),   # Descends to rear of Tag top grommet
    (0.90, -0.70, -0.64),   # THREADS DIRECTLY THROUGH Tag Grommet Center (TAG_PIVOT)!
    (0.84, -0.80, -0.54),   # Front exit of Tag grommet
    (0.56, -0.66, -0.22),   # Sweeps cleanly up-left in front of monolith face (y=-0.16 < +0.17!)
    (0.24, -0.50, -0.04),   # Re-enters front hole mouth cleanly!
]
S4B_ZIP_LOOP = build_ziptie_loop('S4B_ZipTieLoop', ZIP_CTRL_LOCAL, M_ZIP_REV, rx=0.036, ry=0.024, rings=14)
S4B_ZIP_LOOP.parent = ZIP_ROOT

# Signature Virgil Abloh / Off-White Rectangular Ratchet Lock Head + Ribbed Tail Stub on prominent upper front-right arc!
ZIP_HEAD = bpy.data.objects.new('S4B_ZipRatchetHead', None)
sc.collection.objects.link(ZIP_HEAD)
ZIP_HEAD.parent = ZIP_ROOT
ZIP_HEAD.location = (0.72, -0.44, -0.26)
ZIP_HEAD.rotation_euler = (math.radians(16.0), math.radians(-38.0), math.radians(14.0))

make_box('S4B_RatchetBox', (0.0, 0.0, 0.0), (0.20, 0.14, 0.14), M_ZIP_SOLID, bev=0.016, parent=ZIP_HEAD)
# Crisp subtle matte-white architectural slot inlay on front face of ratchet box so it pops against dark void!
make_box('S4B_RatchetSlot', (0.0, -0.070, 0.0), (0.12, 0.012, 0.024), M_CRISP_W, bev=0.003, parent=ZIP_HEAD)
# Angled ribbed zip-tie tail stub projecting crisply upper-right out of the ratchet lock!
make_box('S4B_ZipTail', (0.24, 0.0, 0.03), (0.34, 0.032, 0.056), M_ZIP_SOLID, bev=0.006, rot=(0.0, math.radians(-10.0), 0.0), parent=ZIP_HEAD)
for rk in range(5):
    make_box(f'S4B_ZipRib{rk}', (0.13 + rk * 0.052, -0.017, 0.018 + rk * 0.008), (0.016, 0.008, 0.046), M_MID, bev=0.002, rot=(0.0, math.radians(-10.0), 0.0), parent=ZIP_HEAD)

# 5. BEAT 3 HERO: INVERTED MATTE-BLACK OFF-WHITE INDUSTRIAL SECURITY HANG-TAG ('NO REFUND')
# Origin pinned dead-center at top circular grommet eyelet (0,0,0) -> parented at TAG_PIVOT!
TAG_ROOT = bpy.data.objects.new('S4B_SecurityTagRoot', None)
sc.collection.objects.link(TAG_ROOT)
TAG_ROOT.rotation_mode = 'QUATERNION'
TAG_ROOT.location = TAG_PIVOT

TAG_W, TAG_H = 2.26, 1.22
TAG_Y_TOP = +0.16   # Grommet sits cleanly 0.16m below top shoulder edge
TAG_Y_BOT = TAG_Y_TOP - TAG_H  # -1.06m (bottom at world z = 1.98 - 1.06 = 0.92m, generous clearance above floor!)

# Heavy chamfered matte-black clay hang-tag slab with REAL pierced grommet hole at (0, 0)!
tag_outer = hang_tag_pts(TAG_W * 0.5, TAG_Y_TOP, TAG_Y_BOT, top_ch=0.22, bot_ch=0.055)
tag_hole = circle_pts(0.0, 0.0, 0.082, steps=36)
tag_body = TG.build_plaque('S4B_TagBody', [tag_outer, tag_hole], depth=0.052, mat=M_TAG_BLK, bevel_depth=0.012, bevel_res=3)
tag_body.parent = TAG_ROOT

# Reinforced bright matte-white circular eyelet grommet ring (protrudes proudly on BOTH faces!)
tag_grom_out = circle_pts(0.0, 0.0, 0.114, steps=36)
tag_grom_in = circle_pts(0.0, 0.0, 0.068, steps=36)
tag_grom = TG.build_plaque('S4B_TagGrommet', [tag_grom_out, tag_grom_in], depth=0.082, mat=M_TAG_W, bevel_depth=0.004, bevel_res=2)
tag_grom.parent = TAG_ROOT

# Crisp proud white hairline perimeter border following the exact notched hang-tag silhouette!
tag_b_out = hang_tag_pts(TAG_W * 0.5 - 0.068, TAG_Y_TOP - 0.064, TAG_Y_BOT + 0.068, top_ch=0.18, bot_ch=0.036)
tag_b_in = hang_tag_pts(TAG_W * 0.5 - 0.090, TAG_Y_TOP - 0.086, TAG_Y_BOT + 0.090, top_ch=0.165, bot_ch=0.026)
tag_border = TG.build_plaque('S4B_TagBorder', [tag_b_out, tag_b_in], depth=0.080, mat=M_TAG_W, bevel_depth=0.003, bevel_res=2)
tag_border.parent = TAG_ROOT

# Minimalist Virgil Abloh / Off-White architectural diagonal accent ticks (3 crisp bars top-left & bottom-right)
for idx_s in range(3):
    make_box(
        f'S4B_TagTickTL_{idx_s}', (-0.82 + idx_s * 0.105, -0.042, -0.10), (0.028, 0.010, 0.12),
        M_TAG_W, bev=0.002, rot=(0.0, math.radians(-38.0), 0.0), parent=TAG_ROOT
    )
    make_box(
        f'S4B_TagTickBR_{idx_s}', (+0.62 + idx_s * 0.105, -0.042, -0.88), (0.028, 0.010, 0.12),
        M_TAG_W, bev=0.002, rot=(0.0, math.radians(-38.0), 0.0), parent=TAG_ROOT
    )
# Subtle minimalist registration bar below grommet
make_box('S4B_TagRegBar', (0.0, -0.042, -0.18), (0.62, 0.010, 0.016), M_MID, bev=0.002, parent=TAG_ROOT)

# Bold razor-crisp sculpted matte-white relief 'NO REFUND' (generous Virgil Abloh tracking + razor bevel so O/R/D counters stay 100% open!)
TAG_TXT_W, TAG_TXT_H = 1.94, 0.36
tag_txt_layout = TG.layout_word('NO REFUND', TAG_TXT_W, TAG_TXT_H, envelope=lambda u: (0.0, 1.0), suits=('pill', 'pill'), tracking=0.125)
for i, (ch, contours, cx, lw) in enumerate(tag_txt_layout):
    pl = TG.build_plaque(f'S4B_TagTxt_{i}_{ch}', contours, depth=0.018, mat=M_TAG_W, bevel_depth=0.002, bevel_res=2)
    pl.location = (cx - TAG_TXT_W * 0.5, -0.043, -0.68)
    pl.parent = TAG_ROOT

# 6. BEAT 2 & BEAT 3 FOREGROUND CALLIGRAPHIC LYRICS (Cleanly rotated to face the 3/4 orbit camera, ZERO overlap!)
ORB_TXT_YAW = math.radians(24.0)  # Matches Beat 2/3 rightward camera azimuth so text reads dead-level horizontal!
SEK_W = 3.85
S4B_SEKARANG = TG.build_brush_word(
    'S4B_Word_sekarang', 'sekarang ku have fun', width=SEK_W, thickness=0.135, mat=M_SEKARANG_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.035
)
# Centered cleanly along dark velvet foreground strip directly facing Beat 2 camera (y_ndc ~ [0.11, 0.17], zero clip!)
_sek_dir = Vector((math.cos(ORB_TXT_YAW), math.sin(ORB_TXT_YAW), 0.0))
S4B_SEKARANG.location = STAGE + Vector((1.25, -1.55, 0.016)) - _sek_dir * (SEK_W * 0.5)
S4B_SEKARANG.rotation_euler = (0.0, 0.0, ORB_TXT_YAW)

UDAH_W = 4.20
S4B_UDAH = TG.build_brush_word(
    'S4B_Word_udah', 'udah kebeli, ku gak mau', width=UDAH_W, thickness=0.132, mat=M_UDAH_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.035
)
S4B_UDAH.location = STAGE + Vector((1.28, -1.52, 0.016)) - _sek_dir * (UDAH_W * 0.5)
S4B_UDAH.rotation_euler = (0.0, 0.0, ORB_TXT_YAW)

# 7. Single Continuous Hero Black Diamond Card (Survivor -> Beat 1 ring orbit -> Eyelet guide -> Lower-left Monolith Bookend!)
S4B_CARD = build_hero_card('S4B_HeroCard')


# ==============================================================================
# SILKY SINGLE-TAKE CAMERA ENGINE (EXACT PART 3 f119 -> MONOLITH -> 3/4 TAG ORBIT)
# ==============================================================================
def look_quat(pos, tgt, up_vec, roll_deg):
    fwd = (Vector(tgt) - Vector(pos)).normalized()
    right = fwd.cross(Vector(up_vec)).normalized()
    up = right.cross(fwd)
    q = Matrix((right, up, -fwd)).transposed().to_quaternion()
    return q @ Quaternion((0.0, 0.0, 1.0), math.radians(roll_deg))


# Camera control timeline: exact P3 f119 -> Monumental centered Monolith -> confident 30 deg rightward corner orbit!
CK_4B = [
    (-6.0,  P3_F119_LOC, STAGE + Vector((0.0, 0.05, 1.32)), Z_UP, 0.0, P3_F119_LENS, P3_F119_FD, 1.0, P3_F119_FSTOP),
    (0.0,   P3_F119_LOC, STAGE + Vector((0.0, 0.05, 1.32)), Z_UP, 0.0, P3_F119_LENS, P3_F119_FD, 1.2, P3_F119_FSTOP),
    (18.0,  STAGE + Vector((0.00, -8.35, 2.22)), STAGE + Vector((0.00, 0.45, 1.62)), Z_UP,  0.0, 26.0, 8.8, 2.2, 1.80),  # Monolith rising lock
    (32.0,  STAGE + Vector((0.18, -8.30, 2.18)), STAGE + Vector((0.00, 0.45, 1.60)), Z_UP,  0.0, 26.0, 8.7, 2.4, 1.85),  # Serene MAKASIH TUHAN monolith hold
    (44.0,  STAGE + Vector((0.55, -8.15, 2.20)), STAGE + Vector((0.18, 0.42, 1.60)), Z_UP,  0.0, 26.2, 8.6, 1.9, 1.85),  # Orbit initiation
    (53.0,  STAGE + Vector((2.35, -7.25, 2.18)), STAGE + Vector((0.88, 0.35, 1.56)), Z_UP, -9.0, 27.0, 7.9, 1.5, 1.85),  # Playful -9 deg corner whip-orbit!
    (64.0,  STAGE + Vector((3.45, -6.55, 2.02)), STAGE + Vector((1.02, 0.25, 1.48)), Z_UP,  0.0, 27.5, 7.2, 1.7, 1.90),  # Level 3/4 corner lock framing eyelet + zip-tie!
    (76.0,  STAGE + Vector((3.55, -6.48, 2.00)), STAGE + Vector((1.08, 0.20, 1.42)), Z_UP,  0.0, 27.8, 6.7, 2.0, 1.90),  # Transition smoothly into Tag focus
    (88.0,  STAGE + Vector((3.48, -6.38, 1.98)), STAGE + Vector((1.05, 0.16, 1.38)), Z_UP,  0.0, 28.0, 6.3, 2.2, 1.95),  # Razor Tag focus, Monolith nobly legible behind!
    (104.0, STAGE + Vector((3.50, -6.42, 2.02)), STAGE + Vector((1.05, 0.16, 1.38)), Z_UP,  0.0, 28.0, 6.3, 2.5, 1.95),  # Post-cinch settle lock
    (119.0, STAGE + Vector((3.72, -6.95, 2.26)), STAGE + Vector((1.02, 0.14, 1.36)), Z_UP,  0.0, 27.5, 6.9, 3.0, 2.05),  # Calm museum-irony finale pull-back!
    (128.0, STAGE + Vector((3.85, -7.22, 2.38)), STAGE + Vector((1.00, 0.12, 1.35)), Z_UP,  0.0, 27.5, 7.2, 3.0, 2.05),
]

Q4B = []
for idx, k in enumerate(CK_4B):
    q = P3_F119_QUAT.copy() if idx <= 1 else look_quat(k[1], k[2], k[3], k[4])
    if Q4B and Q4B[-1].dot(q) < 0.0:
        q.negate()
    Q4B.append(q)


def sample_raw(f):
    f = max(CK_4B[0][0], min(CK_4B[-1][0] - 1e-4, f))
    i = max(idx for idx in range(len(CK_4B) - 1) if CK_4B[idx][0] <= f)
    a, b = CK_4B[i], CK_4B[i + 1]
    u = (f - a[0]) / (b[0] - a[0])
    return (
        a[1].lerp(b[1], u),
        Q4B[i].slerp(Q4B[i + 1], u),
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

    # Subtle 2f heavy stone settle on f22.0 + cheeky 2f mechanical zip-tie cinch micro-kick on f92.0!
    for hit_f, amp_z, amp_r in ((22.0, -0.028, 0.25), (92.0, 0.036, -0.55)):
        dt = f - hit_f
        if 0.0 <= dt < 4.0:
            env = math.exp(-1.25 * dt) * math.sin(2.7 * dt)
            pos = pos + Vector((0.0, 0.0, amp_z * env))
            qn = qn @ Quaternion((0.0, 0.0, 1.0), math.radians(amp_r * env))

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
# LIGHTING (Part 3 Lock -> Cathedral Monolith -> Crisp Sculpted Black Tag Rim!)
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

# Dedicated sculptural grazing rim strictly for the matte-black Zip-Tie + Security Tag chamfer bevels against pitch-black void!
TAG_RIM, TAG_RIM_O = add_light('Tag_EdgeRim', 'AREA', STAGE + Vector((5.8, 1.8, 2.8)), TAG_PIVOT + Vector((0.0, 0.0, -0.35)), 0.0, (0.9, 2.4), (0.95, 0.98, 1.0))
TAG_RIM.spread = math.radians(42.0)

# Gentle off-axis front-left sculptural key strictly illuminating the crisp white 'NO REFUND' relief without specular glare on jet-black tag face!
TAG_KEY, TAG_KEY_O = add_light('Tag_FrontKey', 'AREA', STAGE + Vector((1.2, -5.2, 2.2)), TAG_PIVOT + Vector((-0.1, 0.0, -0.50)), 0.0, (1.2, 1.0), (1.0, 0.995, 0.985))
TAG_KEY.spread = math.radians(42.0)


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

# Bookend Hero Card pose: coolly leaning upright against the lower-left base of the alabaster monolith!
BOOK_CARD_LOC = STAGE + Vector((-2.78, -0.32, 0.665))
BOOK_CARD_QUAT = Quaternion((0.0, 0.0, 1.0), math.radians(28.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(11.0))
BOOK_CARD_SCL = 1.08

# Base Tag yaw facing dead-square at the Beat 3 camera (~+15 deg around Z)!
TAG_BASE_YAW = math.radians(16.0)

VIS_FRAMES = {-2, 5, 6, 9, 10, 11, 12, 51, 52, 57, 58, 67, 68, 75, 76, 77, 78, 80, 121}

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

    # 2. Smooth Lighting Choreography
    u_sky_in = ss(6.0, 18.0, f)
    u_orb = ss(46.0, 64.0, f)
    u_tag_l = ss(62.0, 82.0, f)

    # Tall cathedral alabaster skylight blooms in Beat 1 (0.58), dims gently to 0.24 atmospheric halo in Beat 3 so eyelet & monolith silhouette glow!
    SOCK_SKY_E.default_value = (0.58 - 0.34 * u_orb) * u_sky_in
    SOCK_SKY_E.keyframe_insert('default_value', frame=f)

    # Overhead Spot: 4200W (P3) -> 2950W raking slightly left-front onto monolith so alabaster stone shows rich architectural grain & zero white blowout!
    spot_e = 4200.0 - 1250.0 * ss(6.0, 20.0, f) - 250.0 * u_orb
    spot_loc = (STAGE + Vector((0.0, -1.2, 9.8))).lerp(STAGE + Vector((-1.6, -2.8, 9.2)), ss(6.0, 24.0, f))
    spot_tgt = (STAGE + Vector((0.0, 0.0, 0.4))).lerp(STAGE + Vector((0.2, 0.35, 1.35)), ss(6.0, 24.0, f))
    SPOT_MAIN.energy = spot_e
    SPOT_MAIN.spot_size = math.radians(48.0 + 7.0 * u_sky_in)
    SPOT_MAIN.spot_blend = 0.38 + 0.08 * u_sky_in
    SPOT_MAIN.keyframe_insert('energy', frame=f)
    SPOT_MAIN.keyframe_insert('spot_size', frame=f)
    SPOT_MAIN.keyframe_insert('spot_blend', frame=f)
    bake_kf(SPOT_MAIN_O, f, loc=spot_loc, rot_e=(spot_tgt - spot_loc).to_track_quat('-Z', 'Y').to_euler())

    # Architectural Rim behind monolith (highlights stone top chamfer & pierced eyelet inner rim!)
    RIM_MAIN.energy = 1500.0 + 450.0 * u_sky_in - 350.0 * u_orb
    RIM_MAIN.keyframe_insert('energy', frame=f)

    # Soft front fill (keeps stone-cut MAKASIH TUHAN rich & velvet foreground crisp!)
    FRONT_MAIN.energy = 340.0 - 80.0 * u_sky_in + 60.0 * u_orb
    FRONT_MAIN.keyframe_insert('energy', frame=f)

    # Dedicated Off-White Zip-Tie & Security Tag sculpting lights (carves razor edge-rim on jet-black tag, ZERO glare washout!)
    TAG_RIM.energy = 680.0 * ss(56.0, 74.0, f)
    TAG_RIM.keyframe_insert('energy', frame=f)
    TAG_KEY.energy = 145.0 * u_tag_l
    TAG_KEY.keyframe_insert('energy', frame=f)

    # Gently sink inner ring flush into obsidian velvet (f12..f18) so Beat 2/3 foreground script rests on 100% spotless velvet!
    z_ring_in = 0.006 - 0.026 * ss(12.0, 18.0, f)
    bake_kf(S4B_RING_IN, f, loc=STAGE + Vector((0.0, 0.0, z_ring_in)))

    # 3. Sparse Visibility Isolation
    if f in VIS_FRAMES:
        set_hide_tree([S4B_IMTHE, S4B_GAADA], f >= 9, f)
        set_hide_tree([o for o, _, _ in S4B_ONE_OBJS], f >= 12, f)
        set_hide_tree(S4B_SKY_HALO, f < 6, f)
        set_hide_tree(MONO_ROOT, f < 10, f)
        set_hide_tree(S4B_SEKARANG, (f < 51) or (f >= 80), f)
        set_hide_tree(S4B_ZIP_LOOP, f < 57, f)
        set_hide_tree(ZIP_HEAD, f < 68, f)
        set_hide_tree(TAG_ROOT, f < 75, f)
        set_hide_tree(S4B_UDAH, f < 77, f)

    # 4. Part 3 Handoff Exit (f2..f11)
    SOCK_IMTHE_REV.default_value = 1.05 - 1.12 * ss(2.0, 8.0, f)
    SOCK_IMTHE_REV.keyframe_insert('default_value', frame=f)
    SOCK_GAADA_REV.default_value = 1.05 - 1.12 * ss(2.0, 8.0, f)
    SOCK_GAADA_REV.keyframe_insert('default_value', frame=f)

    u_one_sink = ease_in_cubic(3.0, 11.0, f)
    for fg, lx0, idx in S4B_ONE_OBJS:
        bake_kf(fg, f, loc=STAGE + Vector((lx0, 0.40, 0.005 - 3.15 * u_one_sink)), rot_e=(0.0, 0.0, 0.0))

    # 5. BEAT 1: Massive Pierced Alabaster Stone Monolith rises solidly from circular arena floor (f11..f23)!
    u_mono = ease_out_cubic(11.0, 22.5, f)
    # Subtle 1.5cm heavy stone settle bounce right at f22
    dt_m = f - 22.0
    m_settle = -0.022 * math.exp(-1.1 * dt_m) * math.sin(2.4 * dt_m) if 0.0 <= dt_m < 4.5 else 0.0
    z_mono = -3.25 + 3.25 * u_mono + m_settle if f >= 11 else -3.25
    bake_kf(MONO_ROOT, f, loc=STAGE + Vector((0.0, MONO_Y, z_mono)))

    # 6. BEAT 2: Foreground 'sekarang ku have fun' (writes f52..f72, fades cleanly f74..f79)
    if f <= 73:
        sek_rev = -0.02 + 1.07 * ss(52.0, 72.0, f)
    else:
        sek_rev = 1.05 - 1.12 * ss(74.0, 79.0, f)
    SOCK_SEKARANG_REV.default_value = sek_rev
    SOCK_SEKARANG_REV.keyframe_insert('default_value', frame=f)

    # 7. BEAT 2/3: Off-White Matte-Black Zip-Tie Loop threads cleanly through pierced stone eyelet (f58..f74) + f92 cinch tug!
    u_zip = ease_in_out_cubic(58.0, 74.0, f)
    SOCK_ZIP_REV.default_value = -0.02 + 1.07 * u_zip
    SOCK_ZIP_REV.keyframe_insert('default_value', frame=f)

    # Ratchet head pops smoothly onto upper-right curve as loop snaps closed (f68..f74)
    sc_hd = ss(68.0, 73.5, f)
    bake_kf(ZIP_HEAD, f, scl=(max(0.01, sc_hd), max(0.01, sc_hd), max(0.01, sc_hd)))

    # Cheeky 2-frame mechanical zip-tie cinch tug right on f92 (tightens loop 6% & yanks tag pivot upward +0.065m!)
    u_cinch = ease_out_cubic(91.5, 93.5, f)
    dt_c = f - 92.0
    cinch_kick = 0.045 * math.exp(-1.35 * dt_c) * math.sin(2.8 * dt_c) if 0.0 <= dt_c < 4.5 else 0.0
    zip_s = 1.0 - 0.055 * u_cinch - 0.03 * cinch_kick
    bake_kf(ZIP_ROOT, f, loc=STAGE + Vector((EYE_X, MONO_Y, EYE_Z)), scl=(zip_s, zip_s, zip_s))

    # 8. BEAT 3: Foreground 'udah kebeli, ku gak mau' (writes cleanly f78..f89)
    SOCK_UDAH_REV.default_value = -0.02 + 1.07 * ss(78.0, 89.0, f)
    SOCK_UDAH_REV.keyframe_insert('default_value', frame=f)

    # 9. BEAT 3: Inverted Matte-Black Off-White 'NO REFUND' Security Hang-Tag (drops/swings f76..f92 -> f92 cinch tug + damped pendulum f92..f104!)
    # Follow exact tightened position of zip-tie loop bottom vertex at (0.90, -0.70, -0.64) scaled by zip_s!
    tag_pin_world = STAGE + Vector((EYE_X, MONO_Y, EYE_Z)) + Vector((0.90 * zip_s, -0.70 * zip_s, -0.64 * zip_s))

    if f <= 75:
        bake_kf(TAG_ROOT, f, loc=tag_pin_world + Vector((0.0, 0.0, 0.15)), rot_q=Quaternion((0.0, 0.0, 1.0), TAG_BASE_YAW), scl=(0.01, 0.01, 0.01))
    else:
        # Smooth scale-unfold from grommet pin over f76..f83 + dramatic swing down into focus!
        u_tag_in = ease_out_cubic(76.0, 86.0, f)
        sc_t = max(0.01, ss(75.5, 81.5, f))
        # Pendulum roll angle in the tag's own viewing plane (zero backward pitch -> ZERO monolith collision!)
        if f < 91.5:
            # Swings in from right (+28 deg -> -5 deg) naturally settling right before the f92 cinch yank!
            pend_deg = 28.0 * (1.0 - u_tag_in) - 5.0 * ss(84.0, 91.5, f)
            pitch_fwd = 12.0 * (1.0 - u_tag_in)  # Gently leans forward (away from monolith!) during entry
            yaw_tw = 24.0 * (1.0 - u_tag_in)
        else:
            # f92 cheeky mechanical cinch yank: kicks +15 deg and settles via silky damped pendulum oscillation f92..f106 to crisp -3 deg natural hang!
            dt_p = f - 91.5
            pend_deg = -3.0 + 17.5 * math.exp(-0.22 * dt_p) * math.sin(0.68 * dt_p + 0.35)
            pitch_fwd = 3.5 * math.exp(-0.32 * dt_p) * abs(math.sin(0.68 * dt_p))
            yaw_tw = 5.0 * math.exp(-0.28 * dt_p) * math.cos(0.62 * dt_p)

        q_tag = (
            Quaternion((0.0, 0.0, 1.0), TAG_BASE_YAW + math.radians(yaw_tw))
            @ Quaternion((0.0, 1.0, 0.0), math.radians(pend_deg))
            @ Quaternion((1.0, 0.0, 0.0), math.radians(pitch_fwd))
        )
        bake_kf(TAG_ROOT, f, loc=tag_pin_world, rot_q=q_tag, scl=(sc_t, sc_t, sc_t))

    # 10. Single Continuous Hero Black Diamond Card Journey (f0..f119):
    #     f0..f3    : Exact Part 3 f119 upright survivor stance
    #     f4..f46   : Poised low-altitude ring arc framing MAKASIH TUHAN monolith cleanly
    #     f46..f66  : Glides gracefully UP & RIGHT to frame the pierced corner eyelet as zip-tie threads!
    #     f66..f82  : Sweeps cleanly down-left & plants coolly tucked at lower-left monolith base as bookend!
    #     f82..f119 : Calm motionless bookend signature leaning against monolith lower-left!
    if f <= 3:
        bake_kf(S4B_CARD, f, loc=sv_p0, rot_q=sv_q0, scl=(1.05, 1.05, 1.05))
    elif f <= 46:
        u_orb_c = ss(3.5, 46.0, f)
        u_lift = ss(3.5, 12.0, f)
        # Smooth graceful arc across front of circular ring (r=3.15m, phi +3 deg -> -125 deg)
        phi = math.radians(3.0 - 128.0 * u_orb_c)
        r_c = 2.68 + (3.15 - 2.68) * u_lift
        z_c = 0.652 + (0.44 - 0.652) * u_lift
        p_c = STAGE + Vector((r_c * math.cos(phi), r_c * math.sin(phi), z_c))
        q_orb = Quaternion((0.0, 0.0, 1.0), phi + math.radians(90.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(8.0)) @ flat_x
        q_c = sv_q0.slerp(q_orb, ss(3.5, 11.0, f))
        sc_c = 1.05 - 0.12 * u_lift
        bake_kf(S4B_CARD, f, loc=p_c, rot_q=q_c, scl=(sc_c, sc_c, sc_c))
    elif f <= 68:
        # Sweeps gracefully UP & RIGHT around the low front rim -> framing upper-right pierced stone eyelet while zip-tie threads (NEVER blocks TUHAN!)
        u_up = ease_in_out_cubic(46.0, 65.0, f)
        p0 = STAGE + Vector((3.15 * math.cos(math.radians(-125.0)), 3.15 * math.sin(math.radians(-125.0)), 0.44))
        p_mid = STAGE + Vector((2.60, -2.10, 0.72))
        p_eye = STAGE + Vector((3.42, -0.55, 2.75))  # Framing upper-right eyelet clearly outside right corner!
        iu = 1.0 - u_up
        p_c = p0 * (iu * iu) + p_mid * (2.0 * u_up * iu) + p_eye * (u_up * u_up)
        q0 = Quaternion((0.0, 0.0, 1.0), math.radians(-35.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(8.0)) @ flat_x
        q_eye = Quaternion((0.0, 0.0, 1.0), math.radians(22.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(-14.0)) @ Quaternion((1.0, 0.0, 0.0), math.radians(-12.0))
        bake_kf(S4B_CARD, f, loc=p_c, rot_q=q0.slerp(q_eye, u_up), scl=(0.93, 0.93, 0.93))
    elif f <= 82:
        # Glides cleanly LOW along front velvet margin (z~0.38m -> NEVER crosses TUHAN!) and plants upright at lower-left monolith base!
        u_bk = ease_out_cubic(68.0, 82.0, f)
        p_eye = STAGE + Vector((3.42, -0.55, 2.75))
        p_mid = STAGE + Vector((0.80, -2.85, 0.36))
        iu = 1.0 - u_bk
        p_c = p_eye * (iu * iu) + p_mid * (2.0 * u_bk * iu) + BOOK_CARD_LOC * (u_bk * u_bk)
        q_eye = Quaternion((0.0, 0.0, 1.0), math.radians(22.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(-14.0)) @ Quaternion((1.0, 0.0, 0.0), math.radians(-12.0))
        sc_c = 0.93 + (BOOK_CARD_SCL - 0.93) * u_bk
        bake_kf(S4B_CARD, f, loc=p_c, rot_q=q_eye.slerp(BOOK_CARD_QUAT, u_bk), scl=(sc_c, sc_c, sc_c))
    else:
        bake_kf(S4B_CARD, f, loc=BOOK_CARD_LOC, rot_q=BOOK_CARD_QUAT, scl=(BOOK_CARD_SCL, BOOK_CARD_SCL, BOOK_CARD_SCL))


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


print('=== PART 4B CHISELED MONOLITH x OFF-WHITE TAG CAMERA & FRAMING QA ===')
check_bounds(0.0, 'P3 Handoff ONE', [STAGE + Vector((-ONE_W * 0.5, 0.40, 0.05)), STAGE + Vector((ONE_W * 0.5, 0.40, ONE_H))])
check_bounds(30.0, 'Monolith Slab', [STAGE + Vector((-2.65, 0.17, 0.02)), STAGE + Vector((2.65, 0.17, 3.10))])
check_bounds(30.0, 'MAKASIH (Carved)', [STAGE + Vector((MAK_XC - MAK_W * 0.5, 0.15, MAK_Z)), STAGE + Vector((MAK_XC + MAK_W * 0.5, 0.15, MAK_Z + MAK_H))])
check_bounds(30.0, 'TUHAN (Carved)', [STAGE + Vector((TUH_XC - TUH_W * 0.5, 0.15, TUH_Z)), STAGE + Vector((TUH_XC + TUH_W * 0.5, 0.15, TUH_Z + TUH_H))])
check_bounds(70.0, 'Pierced Eyelet', [STAGE + Vector((EYE_X - EYE_R, 0.17, EYE_Z - EYE_R)), STAGE + Vector((EYE_X + EYE_R, 0.17, EYE_Z + EYE_R))])
check_bounds(70.0, 'sekarang ku have fun', [S4B_SEKARANG.location, S4B_SEKARANG.location + _sek_dir * SEK_W])
check_bounds(112.0, 'MAKASIH (B3)', [STAGE + Vector((MAK_XC - MAK_W * 0.5, 0.15, MAK_Z)), STAGE + Vector((MAK_XC + MAK_W * 0.5, 0.15, MAK_Z + MAK_H))])
check_bounds(112.0, 'NO REFUND Tag', [TAG_PIVOT + Vector((-1.10, -0.25, -1.06)), TAG_PIVOT + Vector((1.10, 0.25, +0.16))])
check_bounds(112.0, 'ZipTie + Ratchet', [STAGE + Vector((EYE_X, 0.17, EYE_Z)), TAG_PIVOT])
check_bounds(112.0, 'udah kebeli, ku gak', [S4B_UDAH.location, S4B_UDAH.location + _sek_dir * UDAH_W])
check_bounds(112.0, 'BookendCard', [BOOK_CARD_LOC + Vector((-0.38, 0.0, -0.55)), BOOK_CARD_LOC + Vector((0.38, 0.0, 0.55))])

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

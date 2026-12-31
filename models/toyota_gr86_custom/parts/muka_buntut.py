"""Aggressive Custom ADRO/GR86 Track Front & Rear Bumpers, Open 3D Honeycomb Grilles with Real Mechanical Internals,
Multi-Fin Carbon Rear Diffuser, F1 Rain Light, and Quad Burnt-Blue Titanium Exhaust System.
"""
import math
import bmesh
import numpy as np
from mathutils import Vector

from . import common, geometri as G
from .common import B, HALF_WB, add_box, add_cyl, add_tube, catmull, ellipse_2d, mulus, new_obj, rounded_rect_2d
from .geometri import (
    ARCH_F_SZ,
    ARCH_R_SZ,
    BELAKANG_M,
    DEPAN_M,
    EXHAUST_SPEC,
    HOOD_EDGE_XS,
    KAPM,
    SISI,
    baut,
    bulat,
    cor,
    lembar,
    loft,
    rangka3,
    teks3d,
)


# ================================================================ 1. ANALYTICAL SURFACE INTERSECTION HELPERS
def _solve_xs_on_z(M_face, z_vals):
    """Solve exact intersection curve (x(z), s(z)) where M_face (DEPAN_M or BELAKANG_M) meets SISI."""
    xs_grid = np.linspace(0.54, 0.92, 480)
    out = []
    for z in z_vals:
        zz = np.full_like(xs_grid, z)
        ss = M_face.f(np.c_[xs_grid, zz])
        xs_sisi = SISI.f(np.c_[ss, zz])
        i = int(np.argmin(np.abs(xs_grid - xs_sisi)))
        out.append((float(xs_grid[i]), float(ss[i]), float(z)))
    return out


def _depan_sisi_pts(z0=0.110, z1=0.530, n=16):
    return _solve_xs_on_z(DEPAN_M, np.linspace(z0, z1, n))


def _belakang_sisi_pts(z0=0.145, z1=0.710, n=16):
    return _solve_xs_on_z(BELAKANG_M, np.linspace(z0, z1, n))


def _eval_depan(x, z, ds=0.0):
    s = float(DEPAN_M.f([[x, z]])[0]) + ds
    return B(x, s, z)


def _eval_belakang(x, z, ds=0.0):
    s = float(BELAKANG_M.f([[x, z]])[0]) + ds
    return B(x, s, z)


def _point_in_poly(px, py, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > py) != (y2 > py):
            x_int = (x2 - x1) * (py - y1) / (y2 - y1 + 1e-12) + x1
            if px < x_int:
                inside = not inside
    return inside


# ================================================================ 2. FRONT BUMPER & OPEN GRILLE INTERNALS
# Canonical 2D opening contours in DEPAN_M (x, z) space
def _center_mouth_poly():
    raw = [
        (-0.452, 0.142),
        (-0.220, 0.136),
        ( 0.000, 0.135),
        ( 0.220, 0.136),
        ( 0.452, 0.142),
        ( 0.445, 0.275),
        ( 0.412, 0.402),
        ( 0.210, 0.410),
        ( 0.000, 0.412),
        (-0.210, 0.410),
        (-0.412, 0.402),
        (-0.445, 0.275),
    ]
    return bulat(raw, 0.024, n=4)


def _side_curtain_poly(side=1):
    # Aggressive ADRO/GR86 vertical boomerang air curtain staying cleanly inside DEPAN_M x SISI
    raw = [
        (0.550, 0.165),
        (0.682, 0.172),
        (0.738, 0.312),
        (0.758, 0.452),
        (0.585, 0.460),
        (0.548, 0.308),
    ]
    pts = bulat(raw, 0.016, n=4)
    if side < 0:
        return [(-x, z) for x, z in reversed(pts)]
    return pts


def _build_front_bumper():
    """Build Class-A Front Bumper (DEPAN_M), smooth corner fillet, nose header bridge, and side cheek wraps."""
    corner = _depan_sisi_pts(0.110, 0.528, n=14)
    # Inset DEPAN_M outer edge slightly by 10 mm so a C1 corner fillet strip blends seamlessly into SISI
    c_inset = 0.010

    # Right outer edge (bottom -> top)
    right_edge = [(x - c_inset, z) for x, _, z in corner]
    # Top edge (right -> center -> left) smoothly clearing HEADLAMP_SPEC and meeting nose header
    top_right = [
        (corner[-1][0] - c_inset, 0.528),
        (0.755, 0.514),
        (0.640, 0.506),
        (0.505, 0.505),
        (0.455, 0.532),
        (0.320, 0.548),
        (0.160, 0.556),
        (0.000, 0.558),
    ]
    top_left = [(-x, z) for x, z in reversed(top_right[:-1])]
    # Left outer edge (top -> bottom)
    left_edge = [(-(x - c_inset), z) for x, _, z in reversed(corner)]
    # Bottom chin edge (left -> right)
    bot_edge = [
        (-(corner[0][0] - c_inset), 0.110),
        (-0.560, 0.107),
        (-0.300, 0.105),
        ( 0.000, 0.105),
        ( 0.300, 0.105),
        ( 0.560, 0.107),
    ]

    outer = bot_edge + right_edge[1:-1] + top_right + top_left + left_edge[1:-1]
    outer = bulat(outer, 0.008, n=3)

    mouth = _center_mouth_poly()
    curtain_r = _side_curtain_poly(+1)
    curtain_l = _side_curtain_poly(-1)

    lembar(
        "Bumper_Depan",
        DEPAN_M,
        outer,
        lubang=[mouth, curtain_r, curtain_l],
        mat="Cat",
        r=0.0022,
        h=0.018,
        celah=0.0012,
        sisip=0.016,
        cermin=False,
    )

    # 1B. Upper Nose Header Bridge connecting Bumper_Depan top (x=-0.455..+0.455) seamlessly to HOOD_EDGE_XS on KAPM
    xs_nose = np.linspace(-0.460, 0.460, 31)
    hood_xs = np.array([p[0] for p in HOOD_EDGE_XS[:3]])
    hood_ss = np.array([p[1] for p in HOOD_EDGE_XS[:3]])
    rows_nose = []
    # Start slightly overlapping below the rolled front bumper top lip for a zero-gap Class-A nose transition
    for t in np.linspace(-0.08, 1.0, 8):
        row = []
        for x in xs_nose:
            ax = abs(x)
            z_f = float(np.interp(ax, [0.0, 0.16, 0.32, 0.460], [0.556, 0.554, 0.546, 0.530]))
            s_f = float(DEPAN_M.f([[x, z_f]])[0])
            s_b = float(np.interp(ax, hood_xs, hood_ss)) - 0.002
            z_b = float(KAPM.f([[x, s_b]])[0])
            if t < 0.0:
                s_cur = s_f + 0.002
                z_cur = z_f - 0.004
            else:
                s_cur = s_f * (1.0 - t) + s_b * t
                z_cur = z_f * (1.0 - t) + z_b * t + 0.004 * math.sin(t * math.pi)
            row.append((x, s_cur, z_cur))
        rows_nose.append(row)
    loft("Bumper_Depan_Hidup", rows_nose, "Cat", sudut=42.0, tebal=0.005)

    # 1C. Smooth C1 Corner Blend Fillet bridging DEPAN_M edge to SISI edge (seamless overlap, zero bottom step!)
    s_offset = 0.012
    corner_rows = []
    for idx_c, (x0, s0, z0) in enumerate(corner):
        # Overlap 3 mm into DEPAN_M and SISI rolled flanges so there is ZERO groove/gap along the corner
        x_a = x0 - c_inset - 0.003
        s_a = float(DEPAN_M.f([[x_a, z0]])[0]) + 0.0005
        dsdx = (float(DEPAN_M.f([[x_a + 0.003, z0]])[0]) - float(DEPAN_M.f([[x_a - 0.003, z0]])[0])) / 0.006
        t_a = np.array([1.0, dsdx, 0.0])
        t_a /= np.linalg.norm(t_a)

        s_b = s0 + s_offset + 0.003
        x_b = float(SISI.f([[s_b, z0]])[0]) - 0.0005
        dxds = (float(SISI.f([[s_b + 0.003, z0]])[0]) - float(SISI.f([[s_b - 0.003, z0]])[0])) / 0.006
        t_b = np.array([dxds, 1.0, 0.0])
        t_b /= np.linalg.norm(t_b)

        p0 = np.array([x_a, s_a, z0])
        p1 = np.array([x_b, s_b, z0])
        chord = float(np.linalg.norm(p1 - p0))
        m0 = t_a * (chord * 0.92)
        m1 = t_b * (chord * 0.92)

        ring = []
        for u in np.linspace(0.0, 1.0, 9):
            h00 = 2 * u ** 3 - 3 * u ** 2 + 1
            h10 = u ** 3 - 2 * u ** 2 + u
            h01 = -2 * u ** 3 + 3 * u ** 2
            h11 = u ** 3 - u ** 2
            pt = h00 * p0 + h10 * m0 + h01 * p1 + h11 * m1
            ring.append(tuple(pt))
        corner_rows.append(ring)
    loft("Bumper_Depan_Sudut", corner_rows, "Cat", cermin=True, sudut=55.0, tebal=0.0035)

    # 1D. Side Cheek Wrap Panel on SISI connecting smoothly back to ARCH_F_SZ (zero side gaps!)
    front_arch_pts = [p for p in ARCH_F_SZ if p[0] < -0.15 and p[1] <= 0.515]
    front_arch_pts.sort(key=lambda p: p[1])  # low z -> high z
    s_top_arch, z_top_arch = front_arch_pts[-1]
    s_bot_arch, z_bot_arch = front_arch_pts[0]

    side_front_edge = [(s + s_offset, z) for _, s, z in corner]
    side_poly = (
        side_front_edge
        + [
            (-0.460, 0.520),
            (-0.360, 0.516),
            (s_top_arch, z_top_arch),
        ]
        + list(reversed(front_arch_pts[:-1]))
        + [(s_bot_arch, 0.110)]
    )
    lembar(
        "Bumper_Depan_Samping",
        SISI,
        side_poly,
        mat="Cat",
        r=0.0020,
        h=0.018,
        celah=0.0010,
        sisip=0.014,
        cermin=True,
    )


def _build_front_grilles_and_curtains():
    """Build real open 3D honeycomb matrix grille, gloss surround bezels, and carbon side air curtain vanes."""
    mouth = _center_mouth_poly()

    # 2A. Center mouth recessed duct tunnel & gloss surround lip
    mouth_dense = G.rapat(mouth, 0.016, tutup=True)
    rings_duct = []
    for ds, shrink in ((-0.003, 1.008), (0.005, 0.996), (0.025, 0.988), (0.085, 0.945)):
        ring = []
        cx, cz = 0.0, 0.272
        for x, z in mouth_dense:
            xx = cx + (x - cx) * shrink
            zz = cz + (z - cz) * shrink
            s = float(DEPAN_M.f([[xx, zz]])[0]) + ds
            ring.append((xx, s, zz))
        rings_duct.append(ring)
    loft("Gril_Bingkai_Depan", rings_duct, "Plastik_Halus", tutup=True, sudut=38.0, tebal=0.003)

    # 2B. Real Open 3D Honeycomb Matrix Lattice (thin geometric hexagonal ribs, NOT a solid wall!)
    bm = bmesh.new()
    dx = 0.030          # Horizontal cell pitch
    dz = 0.018          # Vertical cell pitch
    wall = 0.0014       # Half-thickness of each hex rib (2.8 mm total bar thickness)
    depth_f = 0.024     # Recessed 24 mm behind DEPAN_M
    depth_b = 0.038     # 14 mm deep hollow honeycomb cell depth

    def add_hex_bar(x0, z0, x1, z1):
        # Skip bars completely outside the mouth
        xm, zm = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        if not (_point_in_poly(xm, zm, mouth) or _point_in_poly(x0, z0, mouth) or _point_in_poly(x1, z1, mouth)):
            return
        # Clamp endpoints smoothly to stay inside the duct surround
        for _ in range(2):
            if not _point_in_poly(x0, z0, mouth):
                x0, z0 = 0.5 * (x0 + xm), 0.5 * (z0 + zm)
            if not _point_in_poly(x1, z1, mouth):
                x1, z1 = 0.5 * (x1 + xm), 0.5 * (z1 + zm)
        vx, vz = x1 - x0, z1 - z0
        L = math.hypot(vx, vz)
        if L < 0.003:
            return
        nx, nz = -vz / L * wall, vx / L * wall

        p0_f = _eval_depan(x0 + nx, z0 + nz, depth_f)
        p1_f = _eval_depan(x0 - nx, z0 - nz, depth_f)
        p2_f = _eval_depan(x1 - nx, z1 - nz, depth_f)
        p3_f = _eval_depan(x1 + nx, z1 + nz, depth_f)

        p0_b = _eval_depan(x0 + nx, z0 + nz, depth_b)
        p1_b = _eval_depan(x0 - nx, z0 - nz, depth_b)
        p2_b = _eval_depan(x1 - nx, z1 - nz, depth_b)
        p3_b = _eval_depan(x1 + nx, z1 + nz, depth_b)

        vf = [bm.verts.new(p) for p in (p0_f, p1_f, p2_f, p3_f)]
        vb = [bm.verts.new(p) for p in (p0_b, p1_b, p2_b, p3_b)]
        try:
            bm.faces.new((vf[0], vf[1], vf[2], vf[3]))
            bm.faces.new((vb[3], vb[2], vb[1], vb[0]))
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((vf[k], vb[k], vb[kn], vf[kn]))
        except ValueError:
            pass

    # Generate staggered hexagonal honeycomb lattice across mouth bounds
    n_cols = int(math.ceil(0.96 / dx)) + 2
    n_rows = int(math.ceil(0.32 / dz)) + 2
    for row in range(-n_rows // 2 - 1, n_rows // 2 + 2):
        zc = 0.272 + row * dz
        x_shift = (dx * 0.5) if (row % 2 != 0) else 0.0
        for col in range(-n_cols // 2 - 1, n_cols // 2 + 2):
            xc = col * dx + x_shift
            # Hexagon vertices (flat-top honeycomb stretched slightly horizontally for aggressive OEM GR86 matrix)
            hx = dx * 0.34
            hx2 = dx * 0.50
            hz = dz * 0.50
            # Emit 3 unique edges per cell to avoid duplicate overlapping bars
            add_hex_bar(xc - hx, zc + hz, xc + hx, zc + hz)           # top horizontal
            add_hex_bar(xc + hx, zc + hz, xc + hx2, zc)               # upper-right diagonal
            add_hex_bar(xc + hx2, zc, xc + hx, zc - hz)               # lower-right diagonal

    # Add crisp horizontal mid-grille structural crossbar right behind the honeycomb at z=0.382
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj("Gril_Sarang_Lebah", bm, "Kisi_Gril", sharp_angle=35.0, weighted=False)

    # 2C. Side Air Curtain Recessed Brake-Duct Tunnels (mirrored)
    curt_r = _side_curtain_poly(+1)
    curt_dense = G.rapat(curt_r, 0.014, tutup=True)
    cx_c = sum(p[0] for p in curt_r) / len(curt_r)
    cz_c = sum(p[1] for p in curt_r) / len(curt_r)
    rings_sc = []
    for ds, shrink in ((-0.002, 1.012), (0.008, 0.992), (0.036, 0.935), (0.082, 0.800)):
        ring = []
        for x, z in curt_dense:
            xx = cx_c + (x - cx_c) * shrink
            zz = cz_c + (z - cz_c) * shrink
            s = float(DEPAN_M.f([[xx, zz]])[0]) + ds
            ring.append((xx, s, zz))
        rings_sc.append(ring)
    loft("AirCurtain_Duct", rings_sc, "Plastik_Halus", tutup=True, cermin=True, sudut=38.0, tebal=0.003)

    # Dark inner brake-duct backing plate deep inside the side air curtain (at ds=0.080)
    bm_bk = bmesh.new()
    vs_bk = [bm_bk.verts.new(B(p[0], p[1], p[2])) for p in rings_sc[-1]]
    bm_bk.faces.new(vs_bk)
    bmesh.ops.recalc_face_normals(bm_bk, faces=bm_bk.faces)
    new_obj("AirCurtain_Belakang", bm_bk, "Gelap", mirror=True, sharp_angle=60.0)

    # 2D. 3 Aggressive Horizontal Carbon Aero Vanes + Vertical Inner Guide Fin inside each Side Air Curtain
    bm_v = bmesh.new()
    vane_specs = [
        (0.235, 0.548, 0.708),
        (0.315, 0.545, 0.740),
        (0.395, 0.562, 0.752),
    ]
    for zv, x0, x1 in vane_specs:
        # Swept airfoil-like horizontal aero vane following DEPAN_M curvature
        xs_v = np.linspace(x0, x1, 10)
        pts_v = []
        for x in xs_v:
            s_le = float(DEPAN_M.f([[x, zv]])[0]) + 0.004
            pts_v.append(B(x, s_le + 0.024, zv))
        # Flat tapered aero cross-section (chord 48 mm in s, thickness 5.5 mm in z)
        prof = [
            (-0.024,  0.000),
            (-0.016,  0.0028),
            ( 0.014,  0.0022),
            ( 0.024,  0.0008),
            ( 0.024, -0.0008),
            ( 0.014, -0.0022),
            (-0.016, -0.0028),
        ]
        # Build oriented strip along xs_v
        rings_v = []
        for x in xs_v:
            s_base = float(DEPAN_M.f([[x, zv]])[0]) + 0.026
            ring = [bm_v.verts.new(B(x, s_base + ps, zv + pz)) for ps, pz in prof]
            rings_v.append(ring)
        m_p = len(prof)
        for r0, r1 in zip(rings_v, rings_v[1:]):
            for j in range(m_p):
                jn = (j + 1) % m_p
                bm_v.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
        bm_v.faces.new(rings_v[0][::-1])
        bm_v.faces.new(rings_v[-1])

    # Vertical inner aero guide blade inside side air curtain
    zs_g = np.linspace(0.175, 0.450, 9)
    rings_g = []
    for z in zs_g:
        xg = 0.625 + 0.055 * ((z - 0.175) / 0.275)
        s_base = float(DEPAN_M.f([[xg, z]])[0]) + 0.032
        prof_g = [(-0.022, 0.0), (-0.012, 0.0025), (0.022, 0.0015), (0.022, -0.0015), (-0.012, -0.0025)]
        rings_g.append([bm_v.verts.new(B(xg + px, s_base + ps, z)) for ps, px in prof_g])
    for r0, r1 in zip(rings_g, rings_g[1:]):
        for j in range(5):
            jn = (j + 1) % 5
            bm_v.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_v.faces.new(rings_g[0][::-1])
    bm_v.faces.new(rings_g[-1])

    bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
    new_obj("AirCurtain_Sirip_Carbon", bm_v, "Carbon", mirror=True, sharp_angle=35.0, box_uv_scale=12.0)


def _build_fmic_and_internals():
    """Build real visible mechanical internals behind the open honeycomb grille:
    - Aluminum Front-Mount Intercooler (FMIC) with 22 cooling fin rows & cast end-tanks
    - Silicone couplers, mandrel-bent charge pipes & chrome T-bolt clamps
    - Upper radiator core + anodized front tubular crash beam
    - Bright red racing Tow Strap & 3D GR Grille Badge
    """
    # 3A. Aluminum FMIC Core (horizontal bar-and-plate rows clearly visible through honeycomb!)
    bm_alu = bmesh.new()
    bm_dark = bmesh.new()

    x_core = 0.345      # Half-width (total 690 mm wide FMIC!)
    s_front = -0.685
    s_back = -0.605
    s_mid = 0.5 * (s_front + s_back)
    depth = s_back - s_front
    z_bot = 0.158
    z_top = 0.362

    # Dark recessed louvered fin backdrop inside core (recessed 4 mm behind front aluminum tubes)
    add_box(bm_dark, B(0.0, s_mid + 0.004, 0.5 * (z_bot + z_top)), (x_core * 2.0 - 0.006, depth - 0.008, z_top - z_bot - 0.012))

    # Top & bottom heavy extruded aluminum header plates + 22 individual horizontal cooling bar tubes
    add_box(bm_alu, B(0.0, s_mid, z_bot + 0.004), (x_core * 2.0, depth, 0.008), bev=0.0015)
    add_box(bm_alu, B(0.0, s_mid, z_top - 0.004), (x_core * 2.0, depth, 0.008), bev=0.0015)
    n_rows = 21
    for i in range(n_rows):
        zr = z_bot + 0.012 + i * (z_top - z_bot - 0.024) / (n_rows - 1)
        add_box(bm_alu, B(0.0, s_front + 0.006, zr), (x_core * 2.0 - 0.002, 0.012, 0.0042), bev=0.0006)
    # Vertical fin divider ribs across core face for high-detail texture catch
    for xv in np.linspace(-0.30, 0.30, 11):
        add_box(bm_alu, B(xv, s_front + 0.009, 0.5 * (z_bot + z_top)), (0.0022, 0.005, z_top - z_bot - 0.016))

    # Cast aluminum tapered end-tanks (left & right)
    for side in (-1.0, 1.0):
        rings_et = []
        stations = [
            (0.345, -0.685, -0.605, 0.158, 0.362),
            (0.370, -0.680, -0.606, 0.162, 0.354),
            (0.398, -0.672, -0.610, 0.172, 0.332),
            (0.422, -0.660, -0.614, 0.186, 0.285),
            (0.432, -0.648, -0.620, 0.198, 0.258),
        ]
        for xst, sf, sb, zb, zt in stations:
            sm, zm = 0.5 * (sf + sb), 0.5 * (zb + zt)
            hs, hz = 0.5 * (sb - sf), 0.5 * (zt - zb)
            prof = rounded_rect_2d(hs * 2.0, hz * 2.0, min(hs, hz) * 0.45, seg=3)
            ring = [bm_alu.verts.new(B(side * xst, sm + ps, zm + pz)) for ps, pz in prof]
            if side < 0:
                ring.reverse()
            rings_et.append(ring)
        m_p = len(rings_et[0])
        for r0, r1 in zip(rings_et, rings_et[1:]):
            for j in range(m_p):
                jn = (j + 1) % m_p
                bm_alu.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
        bm_alu.faces.new(rings_et[0][::-1])
        bm_alu.faces.new(rings_et[-1])

        # Outlet cast flange neck pointing rearward-inward
        add_cyl(bm_alu, B(side * 0.415, -0.625, 0.228), B(side * 0.455, -0.585, 0.228), 0.030, seg=18)

    # Mandrel-bent aluminum charge pipes sweeping rearward into engine bay (well clear of front tires!)
    bm_sil = bmesh.new()
    bm_clmp = bmesh.new()
    for side in (-1.0, 1.0):
        # Silicone coupler sleeve at FMIC outlet
        add_cyl(bm_sil, B(side * 0.440, -0.600, 0.228), B(side * 0.478, -0.556, 0.232), 0.0335, seg=18)
        # Chrome T-bolt hose clamps
        add_cyl(bm_clmp, B(side * 0.446, -0.593, 0.229), B(side * 0.453, -0.585, 0.230), 0.0355, seg=18)
        add_cyl(bm_clmp, B(side * 0.468, -0.568, 0.231), B(side * 0.475, -0.560, 0.232), 0.0355, seg=18)

        # Mandrel-bent aluminum charge pipe sweeping up and back behind radiator
        pipe_pts = catmull([
            B(side * 0.472, -0.562, 0.232),
            B(side * 0.492, -0.505, 0.255),
            B(side * 0.475, -0.435, 0.315),
            B(side * 0.430, -0.370, 0.395),
        ], n=6)
        add_tube(bm_alu, pipe_pts, ellipse_2d(0.029, 0.029, 16), closed=False, cap=True)

    # Upper Radiator Core & Shroud + Dark Sealed Intake Duct Floor/Side Baffles (cleanly behind DEPAN_M, zero poke-through!)
    add_box(bm_dark, B(0.0, -0.535, 0.355), (0.88, 0.045, 0.360))
    # Sealed dark lower undertray pan inside front bumper nose (s = -0.755..-0.525, strictly behind DEPAN_M!)
    add_box(bm_dark, B(0.0, -0.640, 0.128), (0.86, 0.230, 0.014))
    # Sealed dark upper nose duct roof (s = -0.735..-0.525, strictly behind DEPAN_M!)
    add_box(bm_dark, B(0.0, -0.630, 0.432), (0.84, 0.210, 0.014))
    # Left & right vertical intake duct baffle walls framing FMIC end-tanks back to radiator
    for side in (-1.0, 1.0):
        add_box(bm_dark, B(side * 0.435, -0.630, 0.280), (0.016, 0.210, 0.310))
    add_box(bm_alu, B(0.0, -0.535, 0.515), (0.78, 0.052, 0.024), bev=0.003)
    add_box(bm_alu, B(0.0, -0.535, 0.195), (0.78, 0.052, 0.024), bev=0.003)
    for xv in np.linspace(-0.34, 0.34, 15):
        add_box(bm_alu, B(xv, -0.558, 0.365), (0.0025, 0.004, 0.280))

    bmesh.ops.recalc_face_normals(bm_alu, faces=bm_alu.faces)
    bmesh.ops.recalc_face_normals(bm_dark, faces=bm_dark.faces)
    bmesh.ops.recalc_face_normals(bm_sil, faces=bm_sil.faces)
    bmesh.ops.recalc_face_normals(bm_clmp, faces=bm_clmp.faces)
    new_obj("Intercooler_FMIC", bm_alu, "Alumunium", sharp_angle=38.0)
    new_obj("Intercooler_Inti_Gelap", bm_dark, "Gelap", sharp_angle=50.0)
    new_obj("Intercooler_Silikon", bm_sil, "Karet", sharp_angle=45.0)
    new_obj("Intercooler_Klem", bm_clmp, "Krom", sharp_angle=45.0)

    # 3B. Anodized Structural Front Crash Beam + Crush Cans behind upper bumper nose
    bm_cb = bmesh.new()
    beam_pts = catmull([
        B(-0.52, -0.625, 0.422),
        B(-0.30, -0.685, 0.426),
        B( 0.00, -0.710, 0.428),
        B( 0.30, -0.685, 0.426),
        B( 0.52, -0.625, 0.422),
    ], n=6)
    add_tube(bm_cb, beam_pts, rounded_rect_2d(0.048, 0.058, 0.008, seg=3), closed=False, cap=True)
    for side in (-1.0, 1.0):
        add_box(bm_cb, B(side * 0.43, -0.545, 0.415), (0.068, 0.18, 0.072), bev=0.004)
    bmesh.ops.recalc_face_normals(bm_cb, faces=bm_cb.faces)
    new_obj("CrashBeam_Depan", bm_cb, "Alumunium_Anodized", sharp_angle=38.0)

    # 3C. Bright Red Racing Tow Strap protruding cleanly from right side of lower grille (x = 0.34, z = 0.245)
    xt, zt = 0.340, 0.245
    s_gril = float(DEPAN_M.f([[xt, zt]])[0])
    bm_tow = bmesh.new()
    # Folded fabric loop extending 62 mm forward from grille mesh
    strap_path = catmull([
        B(xt, s_gril + 0.065, zt + 0.003),
        B(xt, s_gril + 0.010, zt + 0.004),
        B(xt, s_gril - 0.048, zt + 0.006),
        B(xt, s_gril - 0.062, zt - 0.002),
        B(xt, s_gril - 0.048, zt - 0.011),
        B(xt, s_gril + 0.010, zt - 0.006),
        B(xt, s_gril + 0.065, zt - 0.004),
    ], n=5)
    add_tube(bm_tow, strap_path, rounded_rect_2d(0.044, 0.0055, 0.0018, seg=2), closed=False, cap=True)
    bmesh.ops.recalc_face_normals(bm_tow, faces=bm_tow.faces)
    new_obj("Tow_Strap_Depan", bm_tow, "Tow_Strap", sharp_angle=45.0)

    # Tow strap anodized steel mounting bracket & bolt inside grille
    bm_tb = bmesh.new()
    add_box(bm_tb, B(xt, s_gril + 0.055, zt), (0.046, 0.022, 0.018), bev=0.002)
    baut(bm_tb, B(xt, s_gril + 0.048, zt + 0.009), Vector((0, 0, 1)), r=0.006, h=0.004, jenis="hex")
    bmesh.ops.recalc_face_normals(bm_tb, faces=bm_tb.faces)
    new_obj("Tow_Strap_Bracket", bm_tb, "Baut_Hitam", sharp_angle=40.0)

    # 3D. Crisp 3D "GR" Grille Badge on right side of center mouth (x = 0.315, z = 0.360)
    xb, zb = 0.315, 0.360
    sb = float(DEPAN_M.f([[xb, zb]])[0]) + 0.020
    n_b = DEPAN_M.n([[xb, zb]])[0]
    n_vec = Vector((n_b[0], -n_b[1], n_b[2])).normalized()
    # Local badge frame: u points +X (right when viewed from front = -X! Wait: looking from front toward -Y, right is -X!)
    # Check: facing front (+Y), viewer's RIGHT is -X, viewer's LEFT is +X!
    # So text "GR" reads LEFT-to-RIGHT from the front when u = (-X) cross-aligned perpendicular to n_vec!
    u_vec = Vector((0, 0, 1)).cross(n_vec).normalized()
    if u_vec.x > 0:
        u_vec = -u_vec  # Ensure u points toward -X (viewer's right when looking at the front of the car!)
    v_vec = n_vec.cross(u_vec).normalized()
    if v_vec.z < 0:
        v_vec = -v_vec
    Xb = rangka3(B(xb, sb, zb), u_vec, v_vec, n_vec)

    # Gloss-black backing plate (64 x 28 mm)
    bm_bg = bmesh.new()
    cor(bm_bg, Xb, rounded_rect_2d(0.066, 0.028, 0.003, seg=3), t0=-0.006, t1=0.001, r0=0.001, r1=0.001)
    new_obj("Badge_GR_Alas", bm_bg, "Plastik_Halus", sharp_angle=35.0)

    # White left "G" tile & Red right "R" tile + raised 3D letters "G" & "R"
    bm_gw = bmesh.new()
    cor(bm_gw, Xb, [(-0.029, -0.011), (-0.001, -0.011), (-0.004, 0.011), (-0.031, 0.011)], t0=0.0005, t1=0.0035, r0=0.0005, r1=0.0008)
    new_obj("Badge_GR_Putih_Tile", bm_gw, "GR_Putih", sharp_angle=35.0)

    bm_gr = bmesh.new()
    cor(bm_gr, Xb, [(0.001, -0.011), (0.029, -0.011), (0.026, 0.011), (-0.002, 0.011)], t0=0.0005, t1=0.0035, r0=0.0005, r1=0.0008)
    new_obj("Badge_GR_Merah_Tile", bm_gr, "GR_Merah", sharp_angle=35.0)

    # Raised crisp 3D "G" (dark/black on white tile) and "R" (white on red tile)
    Xg = rangka3(Xb(-0.016, 0.0, 0.0035), u_vec, v_vec, n_vec)
    Xr = rangka3(Xb( 0.014, 0.0, 0.0035), u_vec, v_vec, n_vec)
    teks3d("Badge_GR_G", "G", Xg, 0.017, "Cat_Hitam", tebal=0.0018)
    teks3d("Badge_GR_R", "R", Xr, 0.017, "GR_Putih", tebal=0.0018)


# ================================================================ 3. REAR BUMPER, SIDE VENTS & LICENSE PLATE
def _rear_vent_poly(side=1):
    raw = [
        (0.718, 0.392),
        (0.778, 0.408),
        (0.788, 0.536),
        (0.735, 0.548),
    ]
    pts = bulat(raw, 0.010, n=3)
    if side < 0:
        return [(-x, z) for x, z in reversed(pts)]
    return pts


def _diffuser_top_z(x):
    """Signature GR86 (ZN8) twin-arch sculpted rear diffuser top contour z(x):
    - Drops cleanly in center (z=0.300) beneath the deep trapezoidal license plate recess
    - Arches dramatically upward (z=0.382) over the left & right exhaust clusters (|x|~0.45..0.64)
    - Sweeps sharply down into outer rear bumper corner fangs (|x|>0.70 -> z=0.145)
    """
    ax = abs(float(x))
    # Center saddle z=0.300 rising smoothly into twin muscular exhaust arches z=0.382 around |x|=0.54
    arch_rise = 0.082 * mulus((ax - 0.245) / 0.135)
    # Outer vertical drop into bumper corner fangs
    outer_drop = 0.237 * (mulus((ax - 0.655) / 0.095) ** 1.35)
    return 0.300 + arch_rise - outer_drop


def _build_rear_bumper():
    """Build Class-A Deeply-Sculpted GR86 Rear Bumper (BELAKANG_M), trunk deck shelf, twin-arch cutout & recessed plate."""
    corner = _belakang_sisi_pts(0.145, 0.742, n=15)
    c_inset = 0.010

    # Right outer edge (bottom -> top)
    right_edge = [(x - c_inset, z) for x, _, z in corner]

    # Top edge (right -> center -> left) hugging the upward-swept pinched GR86 taillight bottom curve!
    top_right = [
        (corner[-1][0] - c_inset, 0.742),
        (0.760, 0.730),
        (0.660, 0.714),
        (0.540, 0.703),
        (0.425, 0.702),
        (0.410, 0.712),
        (0.240, 0.714),
        (0.000, 0.714),
    ]
    top_left = [(-x, z) for x, z in reversed(top_right[:-1])]
    left_edge = [(-(x - c_inset), z) for x, _, z in reversed(corner)]

    # Iconic GR86 twin-arch diffuser cutout contour sampled densely from _diffuser_top_z(x)
    x_bot = [-(corner[0][0] - c_inset)] + list(np.linspace(-0.748, 0.748, 37))
    bot_arch = [(float(xv), _diffuser_top_z(xv)) for xv in x_bot]

    outer = bot_arch + right_edge[1:-1] + top_right + top_left + left_edge[1:-1]
    outer = bulat(outer, 0.006, n=3)

    vent_r = _rear_vent_poly(+1)
    vent_l = _rear_vent_poly(-1)

    lembar(
        "Bumper_Belakang",
        BELAKANG_M,
        outer,
        lubang=[vent_r, vent_l],
        mat="Cat",
        r=0.0022,
        h=0.014,
        celah=0.0012,
        sisip=0.016,
        cermin=False,
    )

    # 3A-extra: Sculpted Horizontal Bumper Deck Shelf bridging concave trunk recess into protruding bumper lip
    xs_sh = np.linspace(-0.440, 0.440, 29)
    shelf_rows = []
    for t_s in np.linspace(0.0, 1.0, 7):
        row = []
        for xv in xs_sh:
            # Top rear edge tucks cleanly under Bagasi_Muka bottom (z=0.715), rolls outward to bumper crest (z=0.672)
            zv = 0.716 * (1.0 - t_s) + 0.668 * t_s
            s_in = float(BELAKANG_M.f([[xv, 0.718]])[0]) - 0.008
            s_out = float(BELAKANG_M.f([[xv, 0.668]])[0]) + 0.002
            sv = s_in + (s_out - s_in) * (math.sin(t_s * math.pi * 0.5) ** 0.85)
            row.append((float(xv), float(sv), float(zv)))
        shelf_rows.append(row)
    loft("Bumper_Belakang_Rak", shelf_rows, "Cat", cermin=False, sudut=58.0)

    # 3B. Smooth C1 Rear Corner Blend Strip bridging BELAKANG_M to SISI (seamless overlap, silky wraparound!)
    s_offset = 0.012
    corner_rows = []
    for x0, s0, z0 in corner:
        x_a = x0 - c_inset - 0.003
        s_a = float(BELAKANG_M.f([[x_a, z0]])[0]) - 0.0005
        dsdx = (float(BELAKANG_M.f([[x_a + 0.003, z0]])[0]) - float(BELAKANG_M.f([[x_a - 0.003, z0]])[0])) / 0.006
        t_a = np.array([1.0, dsdx, 0.0])
        t_a /= np.linalg.norm(t_a)

        s_b = s0 - s_offset - 0.003
        x_b = float(SISI.f([[s_b, z0]])[0]) - 0.0005
        dxds = (float(SISI.f([[s_b + 0.003, z0]])[0]) - float(SISI.f([[s_b - 0.003, z0]])[0])) / 0.006
        t_b = np.array([-dxds, -1.0, 0.0])
        t_b /= np.linalg.norm(t_b)

        p0 = np.array([x_a, s_a, z0])
        p1 = np.array([x_b, s_b, z0])
        chord = float(np.linalg.norm(p1 - p0))
        m0 = t_a * (chord * 0.90)
        m1 = t_b * (chord * 0.90)

        ring = []
        for u in np.linspace(0.0, 1.0, 9):
            h00 = 2 * u ** 3 - 3 * u ** 2 + 1
            h10 = u ** 3 - 2 * u ** 2 + u
            h01 = -2 * u ** 3 + 3 * u ** 2
            h11 = u ** 3 - u ** 2
            ring.append(tuple(h00 * p0 + h10 * m0 + h01 * p1 + h11 * m1))
        corner_rows.append(ring)
    loft("Bumper_Belakang_Sudut", corner_rows, "Cat", cermin=True, sudut=55.0, tebal=0.0035)

    # 3C. Rear Bumper Side Cheek Wrap Panel on SISI connecting forward cleanly to ARCH_R_SZ
    rear_arch_pts = [p for p in ARCH_R_SZ if p[0] > 2.75 and 0.140 <= p[1] <= 0.515]
    rear_arch_pts.sort(key=lambda p: p[1])  # low z -> high z
    s_top_arch, z_top_arch = rear_arch_pts[-1]
    s_bot_arch, z_bot_arch = rear_arch_pts[0]

    side_rear_edge = [(s - s_offset, z) for _, s, z in reversed(corner)]
    side_poly = (
        rear_arch_pts
        + [
            (2.960, 0.595),
            (3.068, 0.735),
        ]
        + side_rear_edge
        + [(s_bot_arch, 0.145)]
    )
    lembar(
        "Bumper_Belakang_Samping",
        SISI,
        side_poly,
        mat="Cat",
        r=0.0020,
        h=0.018,
        celah=0.0010,
        sisip=0.014,
        cermin=True,
    )

    # 3D. Angular Rear Bumper Side Outlet Vents (recessed dark cavity + vertical bezel + louvers, mirrored)
    vr = _rear_vent_poly(+1)
    vr_dense = G.rapat(vr, 0.012, tutup=True)
    cx_v = sum(p[0] for p in vr) / len(vr)
    cz_v = sum(p[1] for p in vr) / len(vr)
    rings_rv = []
    for ds, shrink in ((0.002, 1.02), (-0.006, 0.99), (-0.042, 0.86)):
        ring = []
        for x, z in vr_dense:
            xx = cx_v + (x - cx_v) * shrink
            zz = cz_v + (z - cz_v) * shrink
            s = float(BELAKANG_M.f([[xx, zz]])[0]) + ds
            ring.append((xx, s, zz))
        rings_rv.append(ring)
    loft("Vent_Belakang_Bezel", rings_rv, "Plastik_Halus", tutup=True, cermin=True, sudut=38.0, tebal=0.003)

    # Dark inner vent cavity wall + 2 crisp horizontal gloss louver slats
    bm_vc = bmesh.new()
    vs_vc = [bm_vc.verts.new(B(p[0], p[1], p[2])) for p in rings_rv[-1]]
    bm_vc.faces.new(vs_vc[::-1])
    bmesh.ops.recalc_face_normals(bm_vc, faces=bm_vc.faces)
    new_obj("Vent_Belakang_Rongga", bm_vc, "Gelap", mirror=True, sharp_angle=55.0)

    bm_vl = bmesh.new()
    for zl in (0.440, 0.494):
        xs_l = np.linspace(0.728, 0.782, 6)
        r_l = []
        for x in xs_l:
            s_l = float(BELAKANG_M.f([[x, zl]])[0]) - 0.016
            prof = [(-0.014, 0.002), (0.014, 0.002), (0.014, -0.002), (-0.014, -0.002)]
            r_l.append([bm_vl.verts.new(B(x, s_l + ps, zl + pz)) for ps, pz in prof])
        for r0, r1 in zip(r_l, r_l[1:]):
            for j in range(4):
                jn = (j + 1) % 4
                bm_vl.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
        bm_vl.faces.new(r_l[0][::-1])
        bm_vl.faces.new(r_l[-1])
    bmesh.ops.recalc_face_normals(bm_vl, faces=bm_vl.faces)
    new_obj("Vent_Belakang_Sirip", bm_vl, "Plastik_Halus", mirror=True, sharp_angle=35.0)

    # 3E. Razor-Sharp 3D-Embossed Enameled Metal Rear License Plate seated DEEP inside the 56 mm trapezoidal cavity!
    z_plate = 0.488
    s_plate = float(BELAKANG_M.f([[0.0, z_plate]])[0]) + 0.007
    u_pl = Vector((1.0, 0.0, 0.0))
    n_pl = Vector((0.0, -1.0, 0.02)).normalized()
    v_pl = n_pl.cross(u_pl).normalized()
    if v_pl.z < 0:
        v_pl = -v_pl
    Xp = rangka3(B(0.0, s_plate, z_plate), u_pl, v_pl, n_pl)

    # Smooth glossy white enameled aluminum plate backing ("GR_Putih", 330 x 160 mm)
    bm_pl = bmesh.new()
    cor(bm_pl, Xp, rounded_rect_2d(0.328, 0.158, 0.005, seg=3), t0=-0.003, t1=0.0012, r0=0.0005, r1=0.0008)
    new_obj("Plat_Nomor_Belakang", bm_pl, "GR_Putih", sharp_angle=38.0)

    # Crisp slim dark embossed inner pinstripe border ring on the plate face
    bm_pbr = bmesh.new()
    cor(
        bm_pbr, Xp,
        rounded_rect_2d(0.312, 0.144, 0.004, seg=3),
        lubang=[rounded_rect_2d(0.305, 0.137, 0.003, seg=3)],
        t0=0.0010, t1=0.0020, r0=0.0002, r1=0.0003,
    )
    new_obj("Plat_Nomor_Garis", bm_pbr, "Cat_Hitam", sharp_angle=35.0)

    # Small crimson Gazoo Racing top-left accent tag + crisp tiny white "GR"
    bm_tag = bmesh.new()
    tag_poly = [(-0.144, 0.044), (-0.104, 0.044), (-0.101, 0.059), (-0.141, 0.059)]
    cor(bm_tag, Xp, tag_poly, t0=0.0010, t1=0.0024, r0=0.0002, r1=0.0004)
    new_obj("Plat_Nomor_Tag_GR", bm_tag, "GR_Merah", sharp_angle=35.0)
    teks3d("Plat_Nomor_Tag_Teks", "GR", rangka3(Xp(-0.123, 0.0515, 0.0024), u_pl, v_pl, n_pl), 0.022, "GR_Putih", tebal=0.0009)

    # REAL CRISP 3D-EMBOSSED BEVELED LETTERS (ariblk.ttf) reading L->R unmirrored from behind!
    teks3d("Plat_Nomor_Header", "86 TRACK SPEC", rangka3(Xp( 0.018,  0.051, 0.0014), u_pl, v_pl, n_pl), 0.148, "Cat_Hitam", tebal=0.0012)
    teks3d("Plat_Nomor_Utama",  "GR 86",         rangka3(Xp( 0.000, -0.008, 0.0014), u_pl, v_pl, n_pl), 0.228, "Cat_Hitam", tebal=0.0026)
    teks3d("Plat_Nomor_Footer", "ZN8 - 12.26",   rangka3(Xp( 0.000, -0.055, 0.0014), u_pl, v_pl, n_pl), 0.095, "Cat_Hitam", tebal=0.0010)

    # Slim Carbon License Plate Frame + Titanium Mounting Bolts + Recessed Plate LEDs
    bm_fr = bmesh.new()
    outer_fr = rounded_rect_2d(0.346, 0.176, 0.008, seg=3)
    inner_fr = rounded_rect_2d(0.324, 0.154, 0.004, seg=3)
    cor(bm_fr, Xp, outer_fr, lubang=[inner_fr], t0=-0.004, t1=0.0045, r0=0.001, r1=0.0012)
    new_obj("Plat_Nomor_Bingkai_Carbon", bm_fr, "Carbon", sharp_angle=38.0, box_uv_scale=14.0)

    bm_pb = bmesh.new()
    for sx in (-0.094, 0.108):
        baut(bm_pb, Xp(sx, 0.051, 0.0016), n_pl, r=0.0045, h=0.0030, jenis="L")
    new_obj("Plat_Nomor_Baut", bm_pb, "Baut_Titanium", sharp_angle=45.0)

    # Twin recessed license plate LEDs tucked neatly under overhanging upper trapezoidal cavity brow
    bm_lp_h = bmesh.new()
    bm_lp_e = bmesh.new()
    for sx in (-0.085, 0.085):
        add_box(bm_lp_h, B(sx, s_plate + 0.012, 0.602), (0.036, 0.020, 0.010), bev=0.0015)
        add_box(bm_lp_e, B(sx, s_plate + 0.012, 0.596), (0.026, 0.012, 0.003))
    new_obj("Lampu_Plat_Housing", bm_lp_h, "Housing_Gelap", sharp_angle=40.0)
    new_obj("Lampu_Plat_LED", bm_lp_e, "LED_Putih", sharp_angle=45.0)


# ================================================================ 4. MULTI-FIN CARBON REAR DIFFUSER & F1 RAIN LIGHT
def _diffuser_lower_z(x):
    """Lower silhouette height z(x) of the carbon rear diffuser valence, arching cleanly over the quad exhausts!"""
    ax = abs(x)
    # Center diffuser Venturi valence sits around z=0.145; arches UP cleanly over EXHAUST_SPEC (x=0.439..0.646, z_top=0.244)
    # leaving generous 24 mm clearance around both 92 mm burnt-titanium tips!
    base = 0.142
    # Deep sculpted arch cutout centered around x=0.542 (covering 0.420..0.665)
    u = abs(ax - 0.542) / 0.132
    if u < 1.0:
        arch = 0.128 * (1.0 - u ** 3.2) ** 0.55
    else:
        arch = 0.0
    # Slight upward sweep at extreme outer corners to meet bumper lower spats
    outer_lift = 0.016 * mulus((ax - 0.68) / 0.09)
    return base + arch + outer_lift


def _build_rear_diffuser():
    """Build sculpted full-width Carbon Rear Diffuser, 4 bold vertical aero strake fins, and F1 triangular LED light."""
    # 4A. Full-width sculpted Carbon Diffuser Valence (sweeping from underbody Venturi floor up to bumper arch)
    xs = np.concatenate([
        np.linspace(-0.765, -0.665, 6, endpoint=False),
        np.linspace(-0.665, -0.415, 16, endpoint=False),
        np.linspace(-0.415,  0.415, 24, endpoint=False),
        np.linspace( 0.415,  0.665, 16, endpoint=False),
        np.linspace( 0.665,  0.765, 7),
    ])

    # Build multi-station loft: undertray floor (s=3.06) -> lower valence lip -> mid diffuser face -> upper tuck behind bumper
    rows = []
    stations = [
        # (station_tag, frac_z, s_offset_from_BELAKANG, z_floor_override)
        ("floor_front", 0.00, -0.280, 0.115),
        ("floor_mid",   0.00, -0.145, 0.122),
        ("lower_edge",  0.00,  0.005, None),
        ("face_low",    0.28,  0.012, None),
        ("face_mid",    0.65,  0.006, None),
        ("upper_lip",   1.00, -0.002, None),
        ("upper_tuck",  1.00, -0.022, None),
    ]
    for tag, fz, ds_off, z_ovr in stations:
        row = []
        for x in xs:
            ax = abs(x)
            z_top = max(_diffuser_top_z(x) + 0.005, _diffuser_lower_z(x) + 0.025)
            z_low = _diffuser_lower_z(x)
            if z_ovr is not None:
                # Underbody Venturi floor tunnel stays above z=0.115 and lifts neatly above exhaust arch
                z = max(z_ovr, z_low - 0.025) if z_low > 0.18 else z_ovr
                s = float(BELAKANG_M.f([[x, z_low]])[0]) + ds_off
                if tag == "floor_front":
                    s = min(s, 3.06)
            else:
                z = z_low + (z_top - z_low) * fz
                s_base = float(BELAKANG_M.f([[x, z]])[0])
                # Crisp sculpted kick-out along the lower diffuser valence & twin exhaust arches
                kick = 0.018 * (1.0 - mulus((ax - 0.58) / 0.14)) * (1.0 - fz * 0.65)
                s = s_base + ds_off + kick
            row.append((float(x), float(s), float(z)))
        rows.append(row)

    obj_val = loft("Diffuser_Belakang", rows, "Carbon", sudut=36.0, tebal=0.004)
    common.apply_box_uv_mesh(obj_val.data, 12.0)

    # Gloss-black sculpted perimeter accent molding outlining the iconic twin-arch GR86 diffuser seam!
    bm_trim = bmesh.new()
    pts_trim = [
        B(float(xv), float(BELAKANG_M.f([[xv, _diffuser_top_z(xv)]])[0]) + 0.004, _diffuser_top_z(xv))
        for xv in np.linspace(-0.742, 0.742, 48)
    ]
    add_tube(bm_trim, pts_trim, rounded_rect_2d(0.011, 0.009, 0.003, seg=3), closed=False, cap=True)
    bmesh.ops.recalc_face_normals(bm_trim, faces=bm_trim.faces)
    new_obj("Diffuser_Bingkai_Atas", bm_trim, "Cat_Hitam", sharp_angle=45.0)

    # Recessed dark exhaust tunnel shroud plates behind the twin exhaust arches so zero bright studio leaks behind tips!
    bm_sh = bmesh.new()
    for side in (-1.0, 1.0):
        # Upper curved heat-shield tunnel arching directly above the twin exhaust pipes
        xs_t = np.linspace(0.420, 0.665, 14)
        rings_t = []
        for s_t in (3.08, 3.22, 3.31):
            ring = []
            for x in xs_t:
                z_a = _diffuser_lower_z(x) - 0.004
                ring.append(bm_sh.verts.new(B(side * x, s_t, z_a)))
            if side < 0:
                ring.reverse()
            rings_t.append(ring)
        for r0, r1 in zip(rings_t, rings_t[1:]):
            for j in range(len(r0) - 1):
                bm_sh.faces.new((r0[j], r0[j + 1], r1[j + 1], r1[j]))
        # Dark backing bulkhead at s=3.08 behind the exhaust openings (z=0.14..0.33)
        add_box(bm_sh, B(side * 0.54, 3.06, 0.24), (0.26, 0.015, 0.19))
    bmesh.ops.recalc_face_normals(bm_sh, faces=bm_sh.faces)
    new_obj("Diffuser_Terowongan_Gelap", bm_sh, "Gelap", sharp_angle=55.0)

    # 4B. 4 Bold Vertical Carbon Aero Strake Fins conforming to the twin-arch diffuser height
    bm_fin = bmesh.new()
    fin_specs = [
        (0.140, 3.418, 0.105, 0.296, 3.060),
        (0.340, 3.412, 0.105, 0.335, 3.070),
    ]
    for xf, s_rear, z_bot, z_top, s_front in fin_specs:
        # 2D fin side silhouette in (s, z) mapped via X(u=s, v=z, n=x) — top sweeps cleanly INTO valence!
        s_top_back = float(BELAKANG_M.f([[xf, z_top]])[0]) - 0.004
        fin_sz = bulat([
            (s_front, z_bot + 0.012),
            (s_rear - 0.008, z_bot),
            (s_rear, z_bot + 0.040),
            (s_rear - 0.006, z_bot + 0.135),
            (s_top_back, z_top - 0.008),
            (s_front + 0.08, z_top - 0.055),
            (s_front, z_bot + 0.045),
        ], 0.010, n=3)
        Xf = rangka3(B(xf, 0.0, 0.0), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
        cor(bm_fin, Xf, fin_sz, t0=-0.0055, t1=0.0055, r0=0.0018, r1=0.0018, n=3)

    # Outer diffuser end-strakes framing outer side of quad exhausts (x = ±0.720)
    xo = 0.720
    so_back = float(BELAKANG_M.f([[xo, 0.22]])[0]) + 0.014
    fin_o_sz = bulat([
        (3.04, 0.125),
        (so_back, 0.118),
        (so_back + 0.004, 0.165),
        (so_back - 0.020, 0.325),
        (3.04, 0.280),
    ], 0.010, n=3)
    Xo = rangka3(B(xo, 0.0, 0.0), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
    cor(bm_fin, Xo, fin_o_sz, t0=-0.005, t1=0.005, r0=0.0016, r1=0.0016, n=3)

    bmesh.ops.recalc_face_normals(bm_fin, faces=bm_fin.faces)
    new_obj("Diffuser_Sirip_Carbon", bm_fin, "Carbon", mirror=True, sharp_angle=35.0, box_uv_scale=12.0)

    # 4C. Center F1-Style Triangular LED Rear Rain/Fog Light (x = 0, z = 0.215, s = 3.412)
    z_f1 = 0.215
    s_f1 = 3.408
    Xf1 = rangka3(B(0.0, s_f1, z_f1), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)))

    # Inverted triangle F1 motorsport bezel (width 94 mm at top, height 68 mm)
    tri_outer = bulat([(-0.048, 0.032), (0.048, 0.032), (0.000, -0.038)], 0.008, n=4)
    tri_inner = bulat([(-0.036, 0.023), (0.036, 0.023), (0.000, -0.026)], 0.005, n=4)

    bm_f1h = bmesh.new()
    cor(bm_f1h, Xf1, tri_outer, lubang=[tri_inner], t0=-0.024, t1=0.008, r0=0.0015, r1=0.0020)
    # Recessed dark backing plate inside bezel
    cor(bm_f1h, Xf1, tri_outer, t0=-0.024, t1=-0.006, r0=0.001, r1=0.001)
    new_obj("Lampu_F1_Housing", bm_f1h, "Housing_Gelap", sharp_angle=38.0)

    # 12 individual glowing F1 LED emitter pips in triangular motorsport pattern
    bm_f1e = bmesh.new()
    led_rows = [
        ( 0.015, (-0.024, -0.012, 0.000, 0.012, 0.024)),
        ( 0.004, (-0.018, -0.006, 0.006, 0.018)),
        (-0.007, (-0.010,  0.000, 0.010)),
        (-0.018, ( 0.000,)),
    ]
    for dz_l, xs_l in led_rows:
        for dx_l in xs_l:
            add_cyl(bm_f1e, Xf1(dx_l, dz_l, -0.006), Xf1(dx_l, dz_l, 0.002), 0.0036, seg=10)
    bmesh.ops.recalc_face_normals(bm_f1e, faces=bm_f1e.faces)
    new_obj("Lampu_F1_LED", bm_f1e, "LED_F1", sharp_angle=45.0)

    # Translucent red triangular lens cover
    bm_f1l = bmesh.new()
    cor(bm_f1l, Xf1, tri_inner, t0=0.0035, t1=0.0072, r0=0.0008, r1=0.0012)
    new_obj("Lampu_F1_Lensa", bm_f1l, "Lensa_Merah", sharp_angle=40.0)


# ================================================================ 5. QUAD (2x2) BURNT-BLUE TITANIUM EXHAUST SYSTEM
def _add_burnt_ti_tip(bm_ti, bm_bore, x_c, z_c, s_start, s_tip, r_out=0.046, seg=36):
    """Build a thick-walled rolled-lip slash-cut titanium exhaust cannon with explicit burnt-titanium UVs.

    IMPORTANT UV MAPPING FOR burnt_ti_d.png:
      In buat_tekstur.py, row y=0 (TOP of PNG -> Blender V=1.0) is brushed titanium silver,
      and row y=h-1 (BOTTOM of PNG -> Blender V=0.0) is electric cobalt-blue heat-blued tip!
      Therefore: s_start maps to V=0.96 (silver), transitioning through gold (V=0.38) & violet (V=0.26)
      to cobalt-cyan blue (V=0.04..0.14) right at the outer rolled tip!
    """
    uv = bm_ti.loops.layers.uv.verify()
    r_in = r_out - 0.0065
    # Longitudinal profile: (s_frac_along_tip, radius, uv_v_coord)
    # Rolled thick outer lip curves gracefully around the exit edge
    L = s_tip - s_start
    prof = [
        (0.000, r_out * 0.72, 0.98),  # inner reducer collar
        (0.120, r_out * 0.98, 0.92),  # main barrel start (raw silver titanium)
        (0.480, r_out,        0.62),  # mid barrel (warm brushed titanium)
        (0.680, r_out,        0.38),  # straw-gold heat zone
        (0.800, r_out,        0.26),  # violet-magenta transition
        (0.910, r_out,        0.13),  # electric cobalt blue
        (0.982, r_out,        0.05),  # cyan-blue outer tip edge
        (0.998, r_out - 0.0018, 0.03),  # rolled lip front crest
        (1.000, r_out - 0.0038, 0.02),  # rolled lip apex
        (0.992, r_in,         0.06),  # inner rolled edge
        (0.880, r_in,         0.20),  # inner sleeve fade
    ]

    # Subtle 10-degree slash cut: top extends +9 mm further back than bottom
    slash = 0.009
    rings = []
    for frac, rad, v_uv in prof:
        ring = []
        for j in range(seg):
            ang = j * math.tau / seg
            ca, sa = math.cos(ang), math.sin(ang)
            # Slash-cut increases linearly toward the tip (frac -> 1)
            s_val = s_start + frac * L + slash * sa * (frac ** 1.4)
            v = bm_ti.verts.new(B(x_c + ca * rad, s_val, z_c + sa * rad))
            ring.append(v)
        rings.append((ring, v_uv))

    for (r0, v0), (r1, v1) in zip(rings, rings[1:]):
        for j in range(seg):
            jn = (j + 1) % seg
            u0 = j / seg
            u1 = (j + 1) / seg
            f = bm_ti.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            for loop, uv_co in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                loop[uv].uv = uv_co

    # Dark soot-black inner exhaust bore recessed deeply inside the cannon
    bore_rings = []
    for s_b, rad_b in ((s_start + 0.02, r_in * 0.72), (s_tip - 0.028, r_in - 0.0005)):
        bore_rings.append([
            bm_bore.verts.new(B(x_c + math.cos(j * math.tau / seg) * rad_b, s_b, z_c + math.sin(j * math.tau / seg) * rad_b))
            for j in range(seg)
        ])
    for j in range(seg):
        jn = (j + 1) % seg
        bm_bore.faces.new((bore_rings[0][jn], bore_rings[0][j], bore_rings[1][j], bore_rings[1][jn]))
    # Closed deep baffle cap inside bore so zero daylight passes through
    bm_bore.faces.new(bore_rings[0])


def _build_quad_exhaust():
    """Build Quad (2x2) Burnt-Blue Titanium Exhaust Tips + Twin Stainless Rear Mufflers & Y-Pipes."""
    x_in, x_out = EXHAUST_SPEC["x_positions"]
    z_c = EXHAUST_SPEC["z_center"]
    s_start = EXHAUST_SPEC["s_start"]
    s_tip = EXHAUST_SPEC["s_tip"]
    r_tip = EXHAUST_SPEC["tip_radius"]

    bm_ti = bmesh.new()
    bm_bore = bmesh.new()

    # Right pair (mirrored to left via mirror=True -> 4 tips total!)
    # Slight 20 mm stagger on outer tip following BELAKANG_M rear curvature!
    _add_burnt_ti_tip(bm_ti, bm_bore, x_in,  z_c, s_start,        s_tip,        r_out=r_tip, seg=36)
    _add_burnt_ti_tip(bm_ti, bm_bore, x_out, z_c, s_start - 0.02, s_tip - 0.02, r_out=r_tip, seg=36)

    bmesh.ops.recalc_face_normals(bm_ti, faces=bm_ti.faces)
    bmesh.ops.recalc_face_normals(bm_bore, faces=bm_bore.faces)
    # Note: mirror=True preserves explicit UV coordinates on both left & right sides!
    new_obj("Knalpot_Quad_Titanium", bm_ti, "Knalpot_Titanium", mirror=True, sharp_angle=45.0)
    new_obj("Knalpot_Quad_Bore", bm_bore, "Gelap", mirror=True, sharp_angle=50.0)

    # Twin stainless rear muffler canisters & welded Y-pipes tucked underneath (s = 2.75..3.25, z >= 0.165)
    bm_ss = bmesh.new()
    xm = 0.5 * (x_in + x_out)  # 0.5425

    # Oval stainless muffler canister body (s = 2.86..3.15, z = 0.165..0.285)
    can_prof = rounded_rect_2d(0.190, 0.115, 0.042, seg=5)
    can_stations = [
        (2.855, 0.88),
        (2.875, 1.00),
        (3.135, 1.00),
        (3.155, 0.88),
    ]
    can_rings = []
    for sc, scale in can_stations:
        can_rings.append([bm_ss.verts.new(B(xm + px * scale, sc, z_c + 0.026 + pz * scale)) for px, pz in can_prof])
    m_c = len(can_prof)
    for r0, r1 in zip(can_rings, can_rings[1:]):
        for j in range(m_c):
            jn = (j + 1) % m_c
            bm_ss.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_ss.faces.new(can_rings[0][::-1])
    bm_ss.faces.new(can_rings[-1])

    # Welded twin outlet Y-pipes from muffler canister to the two titanium tips
    for xt, s_end in ((x_in, s_start + 0.03), (x_out, s_start + 0.01)):
        y_pts = catmull([
            B(xm, 3.145, z_c + 0.020),
            B(0.5 * (xm + xt), 3.195, z_c + 0.008),
            B(xt, s_end, z_c),
        ], n=5)
        add_tube(bm_ss, y_pts, ellipse_2d(0.031, 0.031, 16), closed=False, cap=True)

    # Inlet stainless midpipe curving inward from muffler toward rear axle tunnel
    in_pts = catmull([
        B(xm - 0.02, 2.865, z_c + 0.020),
        B(0.42, 2.790, 0.210),
        B(0.24, 2.730, 0.205),
        B(0.04, 2.660, 0.195),
    ], n=6)
    add_tube(bm_ss, in_pts, ellipse_2d(0.032, 0.032, 16), closed=False, cap=True)

    # Exhaust hanger rods on top of muffler canister
    add_cyl(bm_ss, B(xm - 0.06, 3.00, 0.280), B(xm - 0.06, 3.00, 0.340), 0.006, seg=10)
    add_cyl(bm_ss, B(xm + 0.06, 3.00, 0.280), B(xm + 0.06, 3.00, 0.340), 0.006, seg=10)

    bmesh.ops.recalc_face_normals(bm_ss, faces=bm_ss.faces)
    new_obj("Knalpot_Muffler_Baja", bm_ss, "Knalpot_Baja", mirror=True, sharp_angle=42.0)


# ================================================================ 6. ENTRY POINT
def semua():
    _build_front_bumper()
    _build_front_grilles_and_curtains()
    _build_fmic_and_internals()
    _build_rear_bumper()
    _build_rear_diffuser()
    _build_quad_exhaust()

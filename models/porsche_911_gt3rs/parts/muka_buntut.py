"""Class-A Front/Rear Fascia, Open Lower Intake & Angled Aluminum Radiator, Rear Matte Apron,
6-Strake Rear Diffuser, Motorfest GT3 RS Plate, 3D PORSCHE Rear Script, and Center Twin Exhaust
for Porsche 911 GT3 RS (992) Weissach Edition.
"""
import math
import bmesh
import numpy as np
from mathutils import Vector

from . import common, geometri as G
from .bodi import FENDER_TOP_M, _z_fender_outer
from .common import (
    B,
    add_box,
    add_cyl,
    add_tube,
    catmull,
    ellipse_2d,
    mulus,
    new_obj,
    rounded_rect_2d,
)
from .geometri import (
    ARCH_F_SZ,
    BELAKANG_M,
    DECK_M,
    DEPAN_M,
    EXHAUST_SPEC,
    HOOD_EDGE_XS,
    KAPM,
    SISI,
    TAILLAMP_SPEC,
    baut,
    bulat,
    cor,
    lembar,
    loft,
    papan,
    rangka3,
    teks3d,
)


# ================================================================ 1. ANALYTICAL INTERSECTION & GEOMETRY HELPERS
def _scalar(val):
    return float(np.asarray(val, float).ravel()[0])


def _solve_face_sisi(M_face, z_vals, x_lo=0.55, x_hi=0.96):
    """Solve exact intersection curve (x(z), s(z), z) where DEPAN_M or BELAKANG_M meets SISI."""
    xs_grid = np.linspace(x_lo, x_hi, 520)
    out = []
    for z in z_vals:
        zz = np.full_like(xs_grid, float(z))
        ss = M_face.f(np.c_[xs_grid, zz])
        xs_s = SISI.f(np.c_[ss, zz])
        i = int(np.argmin(np.abs(xs_grid - xs_s)))
        out.append((float(xs_grid[i]), float(ss[i]), float(z)))
    return out


def _solve_depan_kapm(x_vals):
    """Solve exact ridge curve (x, s(x), z(x)) where DEPAN_M meets KAPM."""
    zs_grid = np.linspace(0.38, 0.72, 420)
    out = []
    for x in x_vals:
        xx = np.full_like(zs_grid, float(x))
        ss_d = DEPAN_M.f(np.c_[xx, zs_grid])
        zs_k = KAPM.f(np.c_[xx, ss_d])
        i = int(np.argmin(np.abs(zs_grid - zs_k)))
        out.append((float(x), float(ss_d[i]), float(zs_grid[i])))
    return out


def _solve_depan_fender_top(x_vals):
    """Solve exact ridge curve (x, s(x), z(x)) where DEPAN_M meets FENDER_TOP_M (for |x| >= 0.545)."""
    zs_grid = np.linspace(0.42, 0.66, 360)
    out = []
    for x in x_vals:
        xx = np.full_like(zs_grid, float(x))
        ss_d = DEPAN_M.f(np.c_[xx, zs_grid])
        zs_f = FENDER_TOP_M.f(np.c_[xx, ss_d])
        i = int(np.argmin(np.abs(zs_grid - zs_f)))
        out.append((float(x), float(ss_d[i]), float(zs_grid[i])))
    return out


def _solve_front_upper_ridge(x_vals):
    """Smooth continuous upper front bumper ridge bridging DEPAN_M x KAPM (center) into DEPAN_M x FENDER_TOP_M (cheeks)."""
    r_kap = _solve_depan_kapm(x_vals)
    r_fnd = _solve_depan_fender_top(x_vals)
    out = []
    for (x, sk, zk), (_, sf, zf) in zip(r_kap, r_fnd):
        w = float(mulus((abs(x) - 0.455) / 0.105))
        z_blend = zk * (1.0 - w) + zf * w
        z_blend = min(z_blend, 0.585)
        s_blend = _scalar(DEPAN_M.f([[x, z_blend]]))
        out.append((float(x), float(s_blend), float(z_blend)))
    return out


def _solve_belakang_deck(x_vals):
    """Solve exact ridge curve (x, s(x), z(x)) where BELAKANG_M meets DECK_M."""
    zs_grid = np.linspace(0.84, 0.94, 280)
    out = []
    for x in x_vals:
        xx = np.full_like(zs_grid, float(x))
        ss_b = BELAKANG_M.f(np.c_[xx, zs_grid])
        zs_d = DECK_M.f(np.c_[xx, ss_b])
        i = int(np.argmin(np.abs(zs_grid - zs_d)))
        out.append((float(x), float(ss_b[i]), float(zs_grid[i])))
    return out


def _eval_depan(x, z, ds=0.0):
    return B(x, _scalar(DEPAN_M.f([[x, z]])) + ds, z)


def _eval_belakang(x, z, ds=0.0):
    return B(x, _scalar(BELAKANG_M.f([[x, z]])) + ds, z)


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


def _add_honeycomb_mesh(bm, poly_xz, depth_f, depth_b, dx=0.024, dz=0.014, wall=0.0012):
    """Generate genuine 3D open hexagonal honeycomb rib lattice conformed to DEPAN_M inside poly_xz."""
    xs_p = [p[0] for p in poly_xz]
    zs_p = [p[1] for p in poly_xz]
    x_min, x_max = min(xs_p), max(xs_p)
    z_min, z_max = min(zs_p), max(zs_p)
    xc_mid = 0.5 * (x_min + x_max)
    zc_mid = 0.5 * (z_min + z_max)

    def add_bar(x0, z0, x1, z1):
        xm, zm = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        in0 = _point_in_poly(x0, z0, poly_xz)
        in1 = _point_in_poly(x1, z1, poly_xz)
        inm = _point_in_poly(xm, zm, poly_xz)
        if not (in0 or in1 or inm):
            return
        for _ in range(3):
            if not _point_in_poly(x0, z0, poly_xz):
                x0, z0 = 0.5 * (x0 + xm), 0.5 * (z0 + zm)
            if not _point_in_poly(x1, z1, poly_xz):
                x1, z1 = 0.5 * (x1 + xm), 0.5 * (z1 + zm)
        vx, vz = x1 - x0, z1 - z0
        L = math.hypot(vx, vz)
        if L < 0.0025:
            return
        nx, nz = -vz / L * wall, vx / L * wall
        pts_f = (
            _eval_depan(x0 + nx, z0 + nz, depth_f),
            _eval_depan(x0 - nx, z0 - nz, depth_f),
            _eval_depan(x1 - nx, z1 - nz, depth_f),
            _eval_depan(x1 + nx, z1 + nz, depth_f),
        )
        pts_b = (
            _eval_depan(x0 + nx, z0 + nz, depth_b),
            _eval_depan(x0 - nx, z0 - nz, depth_b),
            _eval_depan(x1 - nx, z1 - nz, depth_b),
            _eval_depan(x1 + nx, z1 + nz, depth_b),
        )
        vf = [bm.verts.new(p) for p in pts_f]
        vb = [bm.verts.new(p) for p in pts_b]
        try:
            bm.faces.new((vf[0], vf[1], vf[2], vf[3]))
            bm.faces.new((vb[3], vb[2], vb[1], vb[0]))
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((vf[k], vb[k], vb[kn], vf[kn]))
        except ValueError:
            pass

    n_cols = int(math.ceil((x_max - x_min) / dx)) + 3
    n_rows = int(math.ceil((z_max - z_min) / dz)) + 3
    hx = dx * 0.34
    hx2 = dx * 0.50
    hz = dz * 0.50
    for r in range(-n_rows // 2 - 1, n_rows // 2 + 2):
        zc = zc_mid + r * dz
        x_shift = (dx * 0.5) if (r % 2 != 0) else 0.0
        for c in range(-n_cols // 2 - 1, n_cols // 2 + 2):
            xc = xc_mid + c * dx + x_shift
            add_bar(xc - hx, zc + hz, xc + hx, zc + hz)
            add_bar(xc + hx, zc + hz, xc + hx2, zc)
            add_bar(xc + hx2, zc, xc + hx, zc - hz)


# ================================================================ 2. FRONT BUMPER (SHARK BLUE CLASS-A SKIN)
def _drl_pocket_poly(side=1):
    """Sleek slim horizontal DRL bezel pocket on the Shark Blue bumper above each outer intake."""
    pts = bulat([
        (0.494, 0.397),
        (0.744, 0.397),
        (0.744, 0.413),
        (0.494, 0.413),
    ], 0.004, n=3)
    if side < 0:
        return [(-x, z) for x, z in reversed(pts)]
    return pts


def _build_front_bumper():
    """Build Shark Blue 992 GT3 RS upper front bumper, full-width nose & under-headlamp cheeks, C1 corners & side cheeks."""
    z_top_corner = 0.585  # Exact match to Spatbor_Depan z_front_top = 0.585
    corner = _solve_face_sisi(DEPAN_M, np.linspace(0.116, z_top_corner, 18), x_lo=0.70, x_hi=0.92)
    c_inset = 0.012

    # Solve exact smooth upper ridge bridging DEPAN_M x KAPM (center) -> DEPAN_M x FENDER_TOP_M (under headlights!)
    x_top_max = corner[-1][0] - c_inset
    ridge_xs = np.linspace(0.0, x_top_max, 24)
    ridge = _solve_front_upper_ridge(ridge_xs)

    top_right = [(x, z - 0.0015) for x, _, z in reversed(ridge)]
    top_left = [(-x, z) for x, z in reversed(top_right[:-1])]

    right_edge = [(x - c_inset, z) for x, _, z in corner]
    left_edge = [(-(x - c_inset), z) for x, _, z in reversed(corner)]

    # Bottom contour: painted Shark Blue side cheeks drop cleanly to z=0.116 onto matte-carbon splitter collar,
    # arching seamlessly over the massive matte-black lower intake mouth (z=0.366..0.378)!
    bot_edge = [
        (-(corner[0][0] - c_inset), 0.116),
        (-0.738, 0.116),
        (-0.722, 0.245),
        (-0.696, 0.376),
        (-0.540, 0.378),
        (-0.340, 0.368),
        ( 0.000, 0.366),
        ( 0.340, 0.368),
        ( 0.540, 0.378),
        ( 0.696, 0.376),
        ( 0.722, 0.245),
        ( 0.738, 0.116),
    ]

    outer = bulat(bot_edge + right_edge[1:-1] + top_right + top_left + left_edge[1:-1], 0.007, n=3)
    drl_r = _drl_pocket_poly(+1)
    drl_l = _drl_pocket_poly(-1)

    lembar(
        "Bumper_Depan",
        DEPAN_M,
        outer,
        lubang=[drl_r, drl_l],
        mat="Cat",
        r=0.0020,
        h=0.017,
        celah=0.0010,
        sisip=0.014,
        cermin=False,
    )

    # 2B. Full-Width Lush Rounded Shark Blue Nose Header & Under-Headlamp Upper Cheek Bridge!
    # Connects Bumper_Depan top seamlessly across the ENTIRE width (-x_top_max .. +x_top_max)
    # back to Kap_Mesin (HOOD_EDGE_XS on KAPM for |x|<=0.545) AND Spatbor_Atas (front_top_edge on FENDER_TOP_M for |x|>0.545),
    # completely sealing the under-headlight cheek with ZERO gaping black triangle!
    hood_smooth = G.halusi(list(HOOD_EDGE_XS), 32)
    hood_front = [p for p in hood_smooth if p[1] <= -0.778]
    hood_front.append((0.545, -0.780))
    hood_fx = np.array([p[0] for p in hood_front], float)
    hood_fs = np.array([p[1] for p in hood_front], float)

    x_sisi_top = _scalar(SISI.f([[-0.680, _scalar(_z_fender_outer(-0.680))]]))
    fender_front_ctrl = [
        (0.545, -0.780),
        (0.645, -0.768),
        (0.735, -0.744),
        (0.818, -0.712),
        (x_sisi_top, -0.680),
    ]
    fender_front = G.halusi(fender_front_ctrl, 20)
    fnd_fx = np.array([p[0] for p in fender_front], float)
    fnd_fs = np.array([p[1] for p in fender_front], float)

    ridge_x_arr = np.array([p[0] for p in ridge], float)
    ridge_z_arr = np.array([p[2] for p in ridge], float)

    # Dense symmetric sampling with extra stations around the hood-to-fender corner (|x|=0.44..0.60)
    xs_pos = np.unique(np.concatenate([
        np.linspace(0.000, 0.440, 12),
        np.linspace(0.440, 0.620, 12),
        np.linspace(0.620, x_top_max + 0.008, 14),
    ]))
    xs_nose = np.concatenate([-xs_pos[:0:-1], xs_pos])

    rows_nose = []
    for t in np.linspace(-0.08, 1.0, 11):
        row = []
        for x in xs_nose:
            ax = abs(x)
            z_f = float(np.interp(ax, ridge_x_arr, ridge_z_arr)) - 0.0025
            s_f = _scalar(DEPAN_M.f([[x, z_f]]))

            if ax <= 0.545:
                s_b = float(np.interp(ax, hood_fx, hood_fs)) + 0.0025
                z_b = _scalar(KAPM.f([[x, s_b]])) - 0.0010
            else:
                s_b = float(np.interp(ax, fnd_fx, fnd_fs)) + 0.0045
                z_b = _scalar(FENDER_TOP_M.f([[ax, s_b]])) - 0.0010

            if s_b < s_f + 0.004:
                s_b = s_f + 0.004

            if t < 0.0:
                s_cur = s_f + 0.0025
                z_cur = z_f - 0.0065
            else:
                s_cur = s_f * (1.0 - t) + s_b * t
                # Smoothly evaluate exact target top surface (KAPM inside hood, FENDER_TOP_M under headlamp)
                z_k = _scalar(KAPM.f([[x, s_cur]]))
                z_ft = _scalar(FENDER_TOP_M.f([[max(ax, 0.545), s_cur]]))
                w_ft = float(mulus((ax - 0.505) / 0.065))
                z_target = z_k * (1.0 - w_ft) + z_ft * w_ft
                w_surf = float(mulus(t / 0.58))
                z_lin = z_f * (1.0 - t) + z_b * t
                # Gentle convex bumper nose shoulder crown tapering smoothly to zero at outer fender edge
                crown = 0.0026 * math.sin(t * math.pi) * (1.0 - 0.55 * float(mulus((ax - 0.62) / 0.24)))
                z_cur = z_lin * (1.0 - w_surf) + z_target * w_surf + crown
                if t > 0.96:
                    z_cur -= 0.0008
            row.append((float(x), float(s_cur), float(z_cur)))
        rows_nose.append(row)
    loft("Bumper_Depan_Hidup", rows_nose, "Cat", sudut=48.0, tebal=0.004)

    # 2C. Smooth C1 Corner Blend Fillet bridging DEPAN_M to SISI (mirrored)
    s_offset = 0.014
    corner_rows = []
    for x0, s0, z0 in corner:
        x_a = x0 - c_inset - 0.003
        s_a = _scalar(DEPAN_M.f([[x_a, z0]])) + 0.0005
        dsdx = (_scalar(DEPAN_M.f([[x_a + 0.003, z0]])) - _scalar(DEPAN_M.f([[x_a - 0.003, z0]]))) / 0.006
        t_a = np.array([1.0, dsdx, 0.0])
        t_a /= np.linalg.norm(t_a)

        s_b = s0 + s_offset + 0.003
        x_b = _scalar(SISI.f([[s_b, z0]])) - 0.0005
        dxds = (_scalar(SISI.f([[s_b + 0.003, z0]])) - _scalar(SISI.f([[s_b - 0.003, z0]]))) / 0.006
        t_b = np.array([dxds, 1.0, 0.0])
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
    loft("Bumper_Depan_Sudut", corner_rows, "Cat", cermin=True, sudut=55.0, tebal=0.0035)

    # 2D. Shark Blue Front Side Cheek Wrap Panel on SISI (slightly recessed -0.8 mm so Spatbor_Depan renders zero-zfight!)
    front_arch_pts = [p for p in ARCH_F_SZ if p[0] < -0.18 and 0.114 <= p[1] <= 0.580]
    front_arch_pts.sort(key=lambda p: p[1])
    s_top_arch, z_top_arch = front_arch_pts[-1]
    s_bot_arch, _ = front_arch_pts[0]

    side_front_edge = [(s + s_offset, z) for _, s, z in corner]
    side_poly = (
        side_front_edge
        + [
            (-0.560, 0.584),
            (-0.440, 0.580),
            (s_top_arch, z_top_arch),
        ]
        + list(reversed(front_arch_pts[:-1]))
        + [(s_bot_arch, 0.116)]
    )
    lembar(
        "Bumper_Depan_Samping",
        SISI,
        side_poly,
        mat="Cat",
        naik=-0.0008,
        r=0.0020,
        h=0.017,
        celah=0.0010,
        sisip=0.014,
        cermin=True,
    )

    # 2E. Sleek Recessed Gloss-Black Front DRL Bezel Housing Pockets (mirrored) matching lampu.py
    drl_p = _drl_pocket_poly(+1)
    drl_dense = G.rapat(drl_p, 0.010, tutup=True)
    cx_d = sum(p[0] for p in drl_p) / len(drl_p)
    cz_d = sum(p[1] for p in drl_p) / len(drl_p)
    rings_drl = []
    for ds, shrink in ((-0.0005, 1.015), (0.005, 0.988), (0.024, 0.935)):
        ring = []
        for x, z in drl_dense:
            xx = cx_d + (x - cx_d) * shrink
            zz = cz_d + (z - cz_d) * shrink
            ring.append((xx, _scalar(DEPAN_M.f([[xx, zz]])) + ds, zz))
        rings_drl.append(ring)
    loft("DRL_Bezel_Depan", rings_drl, "Cat_Hitam", tutup=True, cermin=True, sudut=38.0, tebal=0.0025)


# ================================================================ 3. FRONT MATTE INTAKE SURROUND, HONEYCOMB & RADIATOR
def _center_radiator_poly():
    """Wide central trapezoidal radiator mouth matching 02_front34_crop.png & 07_front_crop.png."""
    return bulat([
        (-0.448, 0.150),
        ( 0.448, 0.150),
        ( 0.422, 0.344),
        (-0.422, 0.344),
    ], 0.014, n=4)


def _outer_intake_poly(side=1):
    """Outer corner cooling duct opening flanking the sculpted angled vertical intake dividers."""
    pts = bulat([
        (0.542, 0.156),
        (0.706, 0.156),
        (0.684, 0.352),
        (0.498, 0.348),
    ], 0.012, n=4)
    if side < 0:
        return [(-x, z) for x, z in reversed(pts)]
    return pts


def _build_front_intake_and_radiator():
    """Build massive matte-black lower intake surround, bold angled dividers, open honeycomb & angled aluminum radiator."""
    # 3A. Matte-Black Lower Intake Surround Fascia Plate (|x| <= 0.768, z = 0.114..0.384) with 3 clean openings,
    # flaring gracefully at bottom corners to flow seamlessly into the matte-carbon front splitter!
    surround_outer = bulat([
        (-0.768, 0.114),
        ( 0.768, 0.114),
        ( 0.746, 0.185),
        ( 0.728, 0.275),
        ( 0.706, 0.384),
        ( 0.540, 0.386),
        ( 0.340, 0.376),
        ( 0.000, 0.374),
        (-0.340, 0.376),
        (-0.540, 0.386),
        (-0.706, 0.384),
        (-0.728, 0.275),
        (-0.746, 0.185),
    ], 0.012, n=3)

    c_mouth = _center_radiator_poly()
    s_mouth_r = _outer_intake_poly(+1)
    s_mouth_l = _outer_intake_poly(-1)

    # Recessed 4.5 mm cleanly inside DEPAN_M so it tucks tightly behind the Shark Blue bumper arch (zero z-fight!)
    lembar(
        "Intake_Depan_Surround",
        DEPAN_M,
        surround_outer,
        lubang=[c_mouth, s_mouth_r, s_mouth_l],
        mat="Plastik_Aero",
        naik=-0.0045,
        r=0.0022,
        h=0.016,
        celah=0.0006,
        sisip=0.018,
        cermin=False,
    )

    # 3B. Sculpted Matte-Black Lower Chin Aero Sill / Floor Shelf sweeping smoothly into Splitter_Depan_Collar!
    xs_chin = np.linspace(-0.772, 0.772, 37)
    chin_rows = []
    # Smooth recessed lower intake deck lip transitioning cleanly down onto matte-carbon front splitter (z >= 0.112)
    chin_prof = [
        (+0.110, 0.148),
        (+0.012, 0.148),
        (-0.008, 0.142),
        (-0.013, 0.130),
        (-0.008, 0.115),
        (+0.032, 0.112),
        (+0.120, 0.118),
    ]
    for ds_c, z_c in chin_prof:
        row = []
        for x in xs_chin:
            ax = abs(x)
            # Subtle center chin lip tapering cleanly inward at outer corners to meet Splitter_Depan_Collar flush
            proj = -0.005 * (1.0 - mulus((ax - 0.42) / 0.32)) if ds_c < 0.0 else 0.0
            s_cur = _scalar(DEPAN_M.f([[x, z_c]])) + ds_c + proj
            row.append((float(x), float(s_cur), float(z_c)))
        chin_rows.append(row)
    loft("Intake_Depan_Chin_Sill", chin_rows, "Plastik_Aero", sudut=38.0, tebal=0.003)

    # 3C. Bold Sculpted Angled Vertical Intake Dividers (sweeping downward & outward at |x| = 0.44..0.54, mirrored!)
    # Matches the exact dramatic twin angled pillars in 02_front34_crop.png & 07_front_crop.png!
    div_rows = []
    zs_div = np.linspace(0.126, 0.376, 13)
    for z in zs_div:
        t = (z - 0.126) / (0.376 - 0.126)  # 0 at bottom -> 1 at top
        x_in = 0.452 * (1.0 - t) + 0.422 * t
        x_out = 0.542 * (1.0 - t) + 0.495 * t
        x_mid = 0.5 * (x_in + x_out)
        s_in = _scalar(DEPAN_M.f([[x_in, z]]))
        s_out = _scalar(DEPAN_M.f([[x_out, z]]))
        s_mid = _scalar(DEPAN_M.f([[x_mid, z]]))
        ring = [
            (x_in,  s_in + 0.095,  z),
            (x_in,  s_in + 0.012,  z),
            (x_in + 0.010, s_in - 0.006, z),
            (x_mid, s_mid - 0.009, z),
            (x_out - 0.010, s_out - 0.006, z),
            (x_out, s_out + 0.012, z),
            (x_out, s_out + 0.095, z),
        ]
        div_rows.append(ring)
    loft("Intake_Depan_Divider", div_rows, "Plastik_Aero", tutup=True, ujung=(True, True), cermin=True, sudut=38.0)

    # 3D. Deep Recessed Central Radiator Duct Tunnel & Outer Corner Cooling Duct Tunnels
    c_dense = G.rapat(c_mouth, 0.016, tutup=True)
    rings_cd = []
    for ds, sx, sz in ((0.002, 1.005, 1.005), (0.036, 0.992, 0.985), (0.125, 0.960, 0.955)):
        ring = []
        for x, z in c_dense:
            xx = x * sx
            zz = 0.247 + (z - 0.247) * sz
            ring.append((xx, _scalar(DEPAN_M.f([[xx, zz]])) + ds, zz))
        rings_cd.append(ring)
    loft("Intake_Depan_Duct_Tengah", rings_cd, "Plastik_Aero", tutup=True, sudut=38.0, tebal=0.003)

    s_dense = G.rapat(s_mouth_r, 0.014, tutup=True)
    cx_s = sum(p[0] for p in s_mouth_r) / len(s_mouth_r)
    cz_s = sum(p[1] for p in s_mouth_r) / len(s_mouth_r)
    rings_sd = []
    for ds, shrink in ((0.002, 1.008), (0.032, 0.975), (0.105, 0.880)):
        ring = []
        for x, z in s_dense:
            xx = cx_s + (x - cx_s) * shrink
            zz = cz_s + (z - cz_s) * shrink
            ring.append((xx, _scalar(DEPAN_M.f([[xx, zz]])) + ds, zz))
        rings_sd.append(ring)
    loft("Intake_Depan_Duct_Samping", rings_sd, "Plastik_Aero", tutup=True, cermin=True, sudut=38.0, tebal=0.003)

    # Subtle horizontal splitter vane across each outer cooling duct
    bm_sv = bmesh.new()
    zv = 0.252
    xs_v = np.linspace(0.515, 0.695, 8)
    prof_v = [(-0.022, 0.0), (-0.012, 0.0030), (0.024, 0.0022), (0.024, -0.0022), (-0.012, -0.0030)]
    r_sv = [[bm_sv.verts.new(B(x, _scalar(DEPAN_M.f([[x, zv]])) + 0.028 + ps, zv + pz)) for ps, pz in prof_v] for x in xs_v]
    for r0, r1 in zip(r_sv, r_sv[1:]):
        for j in range(len(prof_v)):
            jn = (j + 1) % len(prof_v)
            bm_sv.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_sv.faces.new(r_sv[0][::-1])
    bm_sv.faces.new(r_sv[-1])
    bmesh.ops.recalc_face_normals(bm_sv, faces=bm_sv.faces)
    new_obj("Intake_Depan_Sirip_Samping", bm_sv, "Plastik_Aero", mirror=True, sharp_angle=35.0)

    # 3E. REAL 3D Open Honeycomb Grille Mesh (Center + Outer Ducts) — thin hexagonal bars, NOT solid wall!
    bm_hc = bmesh.new()
    _add_honeycomb_mesh(bm_hc, c_mouth, depth_f=0.032, depth_b=0.044, dx=0.024, dz=0.014, wall=0.0012)
    bmesh.ops.recalc_face_normals(bm_hc, faces=bm_hc.faces)
    new_obj("Gril_Depan_Tengah", bm_hc, "Kisi_Gril", sharp_angle=35.0, weighted=False)

    bm_hs = bmesh.new()
    _add_honeycomb_mesh(bm_hs, s_mouth_r, depth_f=0.028, depth_b=0.040, dx=0.022, dz=0.013, wall=0.0012)
    bmesh.ops.recalc_face_normals(bm_hs, faces=bm_hs.faces)
    new_obj("Gril_Depan_Samping", bm_hs, "Kisi_Gril", mirror=True, sharp_angle=35.0, weighted=False)

    # 3F. REAL Recessed Angled Aluminum Central Radiator Heat-Exchanger Core (992 GT3 RS iconic tilted center radiator!)
    # Cleanly positioned behind honeycomb mesh (DEPAN_M center s=-1.005 -> radiator s=-0.895..-0.805, tilted 24 deg!)
    bm_alu = bmesh.new()
    bm_dark = bmesh.new()

    x_rad = 0.405
    tilt_deg = 24.0  # Tilted rearward toward Weissach hood exit ducts!
    rad_center_s = -0.848
    rad_center_z = 0.252
    rad_h = 0.215
    rad_th = 0.044

    # Dark louvered fin core substrate (recessed 4 mm behind front aluminum tubes)
    add_box(bm_dark, B(0.0, rad_center_s + 0.006, rad_center_z), (x_rad * 2.0 - 0.008, rad_th - 0.008, rad_h - 0.016), rot_deg=(-tilt_deg, 0, 0))

    # Top & bottom extruded aluminum radiator header rails + welded side end-tanks
    tilt_r = math.radians(tilt_deg)
    dz_h = math.cos(tilt_r) * (rad_h * 0.5 - 0.006)
    ds_h = math.sin(tilt_r) * (rad_h * 0.5 - 0.006)
    add_box(bm_alu, B(0.0, rad_center_s - ds_h, rad_center_z - dz_h), (x_rad * 2.0 + 0.040, rad_th, 0.012), rot_deg=(-tilt_deg, 0, 0), bev=0.002)
    add_box(bm_alu, B(0.0, rad_center_s + ds_h, rad_center_z + dz_h), (x_rad * 2.0 + 0.040, rad_th, 0.012), rot_deg=(-tilt_deg, 0, 0), bev=0.002)
    for side in (-1.0, 1.0):
        add_box(bm_alu, B(side * (x_rad + 0.018), rad_center_s, rad_center_z), (0.036, rad_th + 0.006, rad_h), rot_deg=(-tilt_deg, 0, 0), bev=0.004)

    # 20 individual bright horizontal aluminum cooling tubes + 15 vertical fin stiffener ribs visible through honeycomb!
    n_tubes = 20
    for i in range(n_tubes):
        u = -0.5 + (i + 0.5) / n_tubes
        zt = rad_center_z + u * (rad_h - 0.022) * math.cos(tilt_r)
        st = rad_center_s + u * (rad_h - 0.022) * math.sin(tilt_r) - rad_th * 0.44
        add_box(bm_alu, B(0.0, st, zt), (x_rad * 2.0 - 0.004, 0.008, 0.0036), rot_deg=(-tilt_deg, 0, 0))
    for xv in np.linspace(-x_rad + 0.035, x_rad - 0.035, 15):
        add_box(bm_alu, B(xv, rad_center_s - rad_th * 0.36, rad_center_z), (0.0020, 0.005, rad_h - 0.020), rot_deg=(-tilt_deg, 0, 0))

    # Secondary recessed side brake/cooling shrouds & dark backing walls so ZERO studio light leaks through!
    add_box(bm_dark, B(0.0, -0.775, 0.255), (0.94, 0.016, 0.265))
    add_box(bm_dark, B(0.0, -0.845, 0.132), (0.96, 0.195, 0.012))
    add_box(bm_dark, B(0.0, -0.840, 0.378), (0.94, 0.185, 0.012))

    # Outer corner side radiator shrouds & dark recessed backing plates (left & right)
    for side in (-1.0, 1.0):
        s_bk = _scalar(DEPAN_M.f([[0.610, 0.252]])) + 0.105
        add_box(bm_dark, B(side * 0.610, s_bk, 0.252), (0.245, 0.016, 0.235), rot_deg=(0, 0, side * -18.0))
        # Subtle angled auxiliary aluminum cooler fins deep inside outer ducts
        for k in range(8):
            zk = 0.175 + k * 0.022
            add_box(bm_alu, B(side * 0.605, s_bk - 0.016, zk), (0.165, 0.008, 0.0035), rot_deg=(0, 0, side * -18.0))

    bmesh.ops.recalc_face_normals(bm_alu, faces=bm_alu.faces)
    bmesh.ops.recalc_face_normals(bm_dark, faces=bm_dark.faces)
    new_obj("Radiator_Depan_Inti", bm_alu, "Alumunium", sharp_angle=38.0)
    new_obj("Radiator_Depan_Gelap", bm_dark, "Gelap", sharp_angle=50.0)


# ================================================================ 4. REAR BUMPER, MATTE APRON, REFLECTORS & PLATE
def _rear_vent_slot_poly(side=1):
    """Recessed horizontal rear vent & reflector slot positioned wider on the charcoal rear apron (03_rear34_low & 05_rear)."""
    pts = bulat([
        (0.532, 0.362),
        (0.790, 0.366),
        (0.796, 0.412),
        (0.540, 0.410),
    ], 0.006, n=3)
    if side < 0:
        return [(-x, z) for x, z in reversed(pts)]
    return pts


def _build_rear_bumper():
    """Build Shark Blue upper tail cap, rounded 992 rear bumper belt, lush C1 corners, wide charcoal apron, reflectors & plate."""
    # Generous rounded Porsche 992 rear corner blend parameters (shared consistently with lampu.py!)
    c_inset = 0.032
    s_offset = 0.036

    # 4A. Upper Shark Blue Tail Cap ABOVE the full-width lightbar (z = 0.824 .. BELAKANG_M x DECK_M ~ 0.901)
    z_lb_top = TAILLAMP_SPEC["z_outer_high"]  # 0.824
    corner_top = _solve_face_sisi(BELAKANG_M, np.linspace(z_lb_top, 0.892, 7), x_lo=0.78, x_hi=0.95)
    x_top_max = corner_top[-1][0] - c_inset

    deck_ridge = _solve_belakang_deck(np.linspace(0.0, x_top_max, 17))
    cap_top_r = [(x, z) for x, _, z in reversed(deck_ridge)]
    cap_top_l = [(-x, z) for x, z in reversed(cap_top_r[:-1])]
    cap_r_edge = [(x - c_inset, z) for x, _, z in corner_top]
    cap_l_edge = [(-(x - c_inset), z) for x, _, z in reversed(corner_top)]
    cap_bot = [
        (-(corner_top[0][0] - c_inset), z_lb_top),
        (-0.550, z_lb_top),
        (-0.440, TAILLAMP_SPEC["z_bar_high"]),
        ( 0.000, TAILLAMP_SPEC["z_bar_high"]),
        ( 0.440, TAILLAMP_SPEC["z_bar_high"]),
        ( 0.550, z_lb_top),
    ]
    cap_outer = bulat(cap_bot + cap_r_edge[1:-1] + cap_top_r + cap_top_l + cap_l_edge[1:-1], 0.005, n=3)
    lembar(
        "Bumper_Belakang_Atas",
        BELAKANG_M,
        cap_outer,
        mat="Cat",
        r=0.0018,
        h=0.018,
        celah=0.0008,
        sisip=0.012,
        cermin=False,
    )

    # Smooth lush C1 corner blend above the taillight bar wrapping into SISI (mirrored)
    cap_corner_rows = []
    for x0, s0, z0 in corner_top:
        x_a = x0 - c_inset - 0.003
        s_a = _scalar(BELAKANG_M.f([[x_a, z0]])) - 0.0005
        dsdx = (_scalar(BELAKANG_M.f([[x_a + 0.003, z0]])) - _scalar(BELAKANG_M.f([[x_a - 0.003, z0]]))) / 0.006
        t_a = np.array([1.0, dsdx, 0.0])
        t_a /= np.linalg.norm(t_a)

        s_b = s0 - s_offset - 0.003
        x_b = _scalar(SISI.f([[s_b, z0]])) - 0.0005
        dxds = (_scalar(SISI.f([[s_b + 0.003, z0]])) - _scalar(SISI.f([[s_b - 0.003, z0]]))) / 0.006
        t_b = np.array([-dxds, -1.0, 0.0])
        t_b /= np.linalg.norm(t_b)

        p0, p1 = np.array([x_a, s_a, z0]), np.array([x_b, s_b, z0])
        ch = float(np.linalg.norm(p1 - p0))
        m0, m1 = t_a * (ch * 0.92), t_b * (ch * 0.92)
        cap_corner_rows.append([
            tuple((2*u**3 - 3*u**2 + 1)*p0 + (u**3 - 2*u**2 + u)*m0 + (-2*u**3 + 3*u**2)*p1 + (u**3 - u**2)*m1)
            for u in np.linspace(0.0, 1.0, 9)
        ])
    loft("Bumper_Belakang_Atas_Sudut", cap_corner_rows, "Cat", cermin=True, sudut=58.0, tebal=0.003)

    # 4B. Main Shark Blue Rear Bumper Belt with Smooth Curved Horizontal Apron Shoulder!
    # Matches 03_rear34_low_crop.png & 05_rear_crop.png: smooth graceful horizontal shoulder across the wide
    # matte-charcoal apron (|x| <= 0.815), curving organically downward into slim outer painted cheeks!
    z_cheek_bot = 0.245
    z_belt_top = TAILLAMP_SPEC["z_outer_low"]  # 0.742
    corner_main = _solve_face_sisi(BELAKANG_M, np.linspace(z_cheek_bot, z_belt_top, 18), x_lo=0.78, x_hi=0.95)

    r_edge = [(x - c_inset, z) for x, _, z in corner_main]
    l_edge = [(-(x - c_inset), z) for x, _, z in reversed(corner_main)]

    # Top edge hugs cleanly right underneath the full-width lightbar & deeper outer clusters
    top_r = [
        (corner_main[-1][0] - c_inset, 0.742),
        (0.720, 0.742),
        (0.515, 0.742),
        (0.445, 0.768),
        (0.220, 0.768),
        (0.000, 0.768),
    ]
    top_l = [(-x, z) for x, z in reversed(top_r[:-1])]

    # Smooth curved horizontal shoulder over the wider matte-charcoal rear apron (NO sharp boxy vertical cut!)
    x_bot_r = corner_main[0][0] - c_inset  # ~0.836
    bot_step = [
        (-x_bot_r, z_cheek_bot),
        (-0.822, 0.345),
        (-0.814, 0.448),
        (-0.796, 0.496),
        (-0.755, 0.516),
        (-0.620, 0.522),
        (-0.300, 0.524),
        ( 0.000, 0.524),
        ( 0.300, 0.524),
        ( 0.620, 0.522),
        ( 0.755, 0.516),
        ( 0.796, 0.496),
        ( 0.814, 0.448),
        ( 0.822, 0.345),
        ( x_bot_r, z_cheek_bot),
    ]

    main_outer = bulat(bot_step[:-1] + r_edge + top_r[1:] + top_l + l_edge[:-1], 0.008, n=4)
    lembar(
        "Bumper_Belakang",
        BELAKANG_M,
        main_outer,
        mat="Cat",
        r=0.0020,
        h=0.017,
        celah=0.0009,
        sisip=0.015,
        cermin=False,
    )

    # 4C. Lush Rounded C1 Rear Corner Blend Fillet bridging BELAKANG_M to SISI (mirrored)
    main_corner_rows = []
    for x0, s0, z0 in corner_main:
        x_a = x0 - c_inset - 0.003
        s_a = _scalar(BELAKANG_M.f([[x_a, z0]])) - 0.0005
        dsdx = (_scalar(BELAKANG_M.f([[x_a + 0.003, z0]])) - _scalar(BELAKANG_M.f([[x_a - 0.003, z0]]))) / 0.006
        t_a = np.array([1.0, dsdx, 0.0])
        t_a /= np.linalg.norm(t_a)

        s_b = s0 - s_offset - 0.003
        x_b = _scalar(SISI.f([[s_b, z0]])) - 0.0005
        dxds = (_scalar(SISI.f([[s_b + 0.003, z0]])) - _scalar(SISI.f([[s_b - 0.003, z0]]))) / 0.006
        t_b = np.array([-dxds, -1.0, 0.0])
        t_b /= np.linalg.norm(t_b)

        p0, p1 = np.array([x_a, s_a, z0]), np.array([x_b, s_b, z0])
        ch = float(np.linalg.norm(p1 - p0))
        m0, m1 = t_a * (ch * 0.94), t_b * (ch * 0.94)
        main_corner_rows.append([
            tuple((2*u**3 - 3*u**2 + 1)*p0 + (u**3 - 2*u**2 + u)*m0 + (-2*u**3 + 3*u**2)*p1 + (u**3 - u**2)*m1)
            for u in np.linspace(0.0, 1.0, 11)
        ])
    loft("Bumper_Belakang_Sudut", main_corner_rows, "Cat", cermin=True, sudut=58.0, tebal=0.0035)

    # 4D. Shark Blue Rear Side Cheek Wrap Panel on SISI matching Bodi_Samping's EXACT rear edge (ZERO black slit gap!)
    # Matches bodi.py's rear_edge: (2.860,0.220)->(2.955,0.360)->(2.990,0.545)->(3.120,0.630)->(3.155,0.720)->(3.165,0.742)
    side_rear_edge = [(s - s_offset, z) for _, s, z in reversed(corner_main)]
    side_poly = bulat(
        [
            (2.862, 0.220),
            (2.956, 0.360),
            (2.991, 0.545),
            (3.121, 0.630),
            (3.156, 0.720),
            (3.165, 0.742),
        ]
        + side_rear_edge
        + [
            (3.160, 0.242),
            (3.010, 0.232),
        ],
        0.006,
        n=3,
    )
    lembar(
        "Bumper_Belakang_Samping",
        SISI,
        side_poly,
        mat="Cat",
        r=0.0020,
        h=0.017,
        celah=0.0012,
        sisip=0.014,
        cermin=True,
    )

    # 4E. Wider Matte-Charcoal Rear Bumper Apron (|x| <= 0.842, curving gracefully around rear corners!)
    apron_outer = bulat([
        (-0.836, 0.205),
        (-0.775, 0.235),
        (-0.620, 0.264),
        (-0.220, 0.278),
        ( 0.000, 0.296),   # Subtle upward arch clearance for center twin exhaust brow!
        ( 0.220, 0.278),
        ( 0.620, 0.264),
        ( 0.775, 0.235),
        ( 0.836, 0.205),
        ( 0.840, 0.345),
        ( 0.832, 0.452),
        ( 0.810, 0.502),
        ( 0.762, 0.522),
        ( 0.580, 0.528),
        ( 0.000, 0.528),
        (-0.580, 0.528),
        (-0.762, 0.522),
        (-0.810, 0.502),
        (-0.832, 0.452),
        (-0.840, 0.345),
    ], 0.010, n=4)

    slot_r = _rear_vent_slot_poly(+1)
    slot_l = _rear_vent_slot_poly(-1)

    lembar(
        "Apron_Belakang",
        BELAKANG_M,
        apron_outer,
        lubang=[slot_r, slot_l],
        mat="Plastik_Aero",
        naik=-0.0020,
        r=0.0020,
        h=0.017,
        celah=0.0008,
        sisip=0.016,
        cermin=False,
    )

    # Smooth Matte-Charcoal Lower Corner Valance Wrap (Apron_Belakang_Sudut, mirrored!)
    # Wraps the lower charcoal apron gracefully around the rear bumper corner (z=0.178..0.256) into the lower side sill
    # so the dark matte apron envelops the outer diffuser corner smoothly like 03_rear34_low_crop.png & 05_rear_crop.png!
    corner_apron = _solve_face_sisi(BELAKANG_M, np.linspace(0.178, 0.256, 8), x_lo=0.76, x_hi=0.95)
    ap_corner_rows = []
    for k_z, (x0, s0, z0) in enumerate(corner_apron):
        t_z = k_z / max(len(corner_apron) - 1, 1)
        x_a = x0 - c_inset - 0.025 + 0.020 * t_z
        s_a = _scalar(BELAKANG_M.f([[x_a, z0]])) - 0.001
        dsdx = (_scalar(BELAKANG_M.f([[x_a + 0.003, z0]])) - _scalar(BELAKANG_M.f([[x_a - 0.003, z0]]))) / 0.006
        t_a = np.array([1.0, dsdx, 0.0])
        t_a /= np.linalg.norm(t_a)

        s_b = s0 - s_offset - 0.028
        x_b = _scalar(SISI.f([[s_b, z0]])) - 0.002
        dxds = (_scalar(SISI.f([[s_b + 0.003, z0]])) - _scalar(SISI.f([[s_b - 0.003, z0]]))) / 0.006
        t_b = np.array([-dxds, -1.0, 0.0])
        t_b /= np.linalg.norm(t_b)

        p0, p1 = np.array([x_a, s_a, z0]), np.array([x_b, s_b, z0])
        ch = float(np.linalg.norm(p1 - p0))
        m0, m1 = t_a * (ch * 0.90), t_b * (ch * 0.90)
        ap_corner_rows.append([
            tuple((2*u**3 - 3*u**2 + 1)*p0 + (u**3 - 2*u**2 + u)*m0 + (-2*u**3 + 3*u**2)*p1 + (u**3 - u**2)*m1)
            for u in np.linspace(0.0, 1.0, 9)
        ])
    loft("Apron_Belakang_Sudut", ap_corner_rows, "Plastik_Aero", cermin=True, sudut=55.0, tebal=0.004)

    # Crisp sculpted horizontal character lip ledge along the bottom of the wider apron (z=0.228..0.305)
    xs_ap = np.linspace(-0.825, 0.825, 39)
    ap_lip_rows = []
    for ds_l, dz_l in ((-0.006, 0.020), (0.009, 0.013), (0.013, 0.004), (0.005, -0.008), (-0.018, -0.010)):
        row = []
        for x in xs_ap:
            ax = abs(x)
            # Arches gently higher over center exhaust bay, curving gracefully downward near outer corners
            arch = 0.024 * math.exp(-((ax / 0.165) ** 2.6))
            corner_drop = -0.042 * mulus((ax - 0.62) / 0.21)
            z = 0.272 + arch + corner_drop + dz_l
            s = _scalar(BELAKANG_M.f([[x, z]])) + ds_l
            row.append((float(x), float(s), float(z)))
        ap_lip_rows.append(row)
    loft("Apron_Belakang_Bibir", ap_lip_rows, "Plastik_Aero", sudut=38.0, tebal=0.003)

    # 4F. Recessed Horizontal Rear Vent Slots + Crisp Horizontal Red Rear Reflector Bars (mirrored)
    sr_dense = G.rapat(slot_r, 0.012, tutup=True)
    cx_sr = sum(p[0] for p in slot_r) / len(slot_r)
    cz_sr = sum(p[1] for p in slot_r) / len(slot_r)
    rings_rv = []
    for ds, shrink in ((0.001, 1.012), (-0.006, 0.992), (-0.036, 0.890)):
        ring = []
        for x, z in sr_dense:
            xx = cx_sr + (x - cx_sr) * shrink
            zz = cz_sr + (z - cz_sr) * shrink
            ring.append((xx, _scalar(BELAKANG_M.f([[xx, zz]])) + ds, zz))
        rings_rv.append(ring)
    loft("Vent_Belakang_Bezel", rings_rv, "Plastik_Aero", tutup=True, cermin=True, sudut=38.0, tebal=0.0025)

    # Dark recessed backing wall behind vent/reflector slot
    bm_vbk = bmesh.new()
    vs_vbk = [bm_vbk.verts.new(B(p[0], p[1], p[2])) for p in rings_rv[-1]]
    bm_vbk.faces.new(vs_vbk[::-1])
    bmesh.ops.recalc_face_normals(bm_vbk, faces=bm_vbk.faces)
    new_obj("Vent_Belakang_Rongga", bm_vbk, "Gelap", mirror=True, sharp_angle=55.0)

    # Upper horizontal slatted vent blade inside slot (z = 0.400)
    bm_vs = bmesh.new()
    xs_sl = np.linspace(0.546, 0.786, 9)
    r_sl = [
        [bm_vs.verts.new(B(x, _scalar(BELAKANG_M.f([[x, 0.399]])) - 0.012 + ps, 0.399 + pz))
         for ps, pz in ((-0.012, 0.0022), (0.010, 0.0022), (0.010, -0.0022), (-0.012, -0.0022))]
        for x in xs_sl
    ]
    for r0, r1 in zip(r_sl, r_sl[1:]):
        for j in range(4):
            jn = (j + 1) % 4
            bm_vs.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_vs.faces.new(r_sl[0][::-1])
    bm_vs.faces.new(r_sl[-1])
    bmesh.ops.recalc_face_normals(bm_vs, faces=bm_vs.faces)
    new_obj("Vent_Belakang_Sirip", bm_vs, "Kisi_Gril", mirror=True, sharp_angle=35.0)

    # Crisp Horizontal Red Rear Reflector Bar (Reflektor_Merah) cleanly visible in 03_rear34_low_crop.png & 05_rear_crop.png!
    ref_rows = []
    xs_ref = np.linspace(0.540, 0.784, 12)
    ref_prof = [
        (-0.010, -0.0085),
        (+0.003, -0.0075),
        (+0.005,  0.0000),
        (+0.003, +0.0075),
        (-0.010, +0.0085),
    ]
    for x in xs_ref:
        zc_r = 0.376 + 0.003 * ((x - 0.540) / 0.244)
        sc_r = _scalar(BELAKANG_M.f([[x, zc_r]])) - 0.004
        ref_rows.append([(float(x), float(sc_r + ps), float(zc_r + pz)) for ps, pz in ref_prof])
    loft("Reflektor_Belakang", ref_rows, "Reflektor_Merah", tutup=True, ujung=(True, True), cermin=True, sudut=38.0)

    # 4G. Recessed Center License Plate Pocket + Motorfest GT3 RS Plate (Plat_Nomor) + Slim Gloss Frame + 2 Bolts
    z_plate = 0.442
    s_plate = _scalar(BELAKANG_M.f([[0.0, z_plate]])) + 0.0065
    # Facing rear (-Y looking +Y): u = +X (right), v = +Z (up), n = -Y (rearward) -> 100% unmirrored right-side-up!
    u_pl = Vector((1.0, 0.0, 0.0))
    n_pl = Vector((0.0, -1.0, 0.015)).normalized()
    v_pl = n_pl.cross(u_pl).normalized()
    if v_pl.z < 0:
        v_pl = -v_pl
    Xp = rangka3(B(0.0, s_plate, z_plate), u_pl, v_pl, n_pl)

    # Textured Motorfest GT3 RS plate face (0.305 m x 0.152 m, exact UV (0,0)->(1,1) right-side-up facing -Y!)
    papan("Plat_Nomor_Belakang", rangka3(Xp(0.0, 0.0, 0.0018), u_pl, v_pl, n_pl), 0.305, 0.152, "Plat_Nomor")

    # Solid dark plate backing substrate behind the textured quad
    bm_pb = bmesh.new()
    cor(bm_pb, Xp, rounded_rect_2d(0.307, 0.154, 0.004, seg=3), t0=-0.004, t1=0.0014, r0=0.0005, r1=0.0006)
    new_obj("Plat_Nomor_Alas", bm_pb, "Cat_Hitam", sharp_angle=38.0)

    # Slim Cat_Hitam license plate frame surrounding plate cleanly
    bm_pf = bmesh.new()
    cor(
        bm_pf,
        Xp,
        rounded_rect_2d(0.322, 0.168, 0.007, seg=3),
        lubang=[rounded_rect_2d(0.301, 0.148, 0.003, seg=3)],
        t0=-0.004,
        t1=0.0042,
        r0=0.0008,
        r1=0.0012,
    )
    new_obj("Plat_Nomor_Bingkai", bm_pf, "Cat_Hitam", sharp_angle=38.0)

    # 2 tiny titanium mounting bolts (Baut_Titanium) matching plate_gt3rs.png bolt locations
    bm_pbolt = bmesh.new()
    for bx in (-0.099, 0.099):
        baut(bm_pbolt, Xp(bx, 0.056, 0.0020), n_pl, r=0.0042, h=0.0028, jenis="L")
    new_obj("Plat_Nomor_Baut", bm_pbolt, "Baut_Titanium", sharp_angle=45.0)

    # Twin miniature recessed license plate LEDs tucked neatly under top pocket brow (z = 0.520)
    bm_lph = bmesh.new()
    bm_lpe = bmesh.new()
    for lx in (-0.075, 0.075):
        add_box(bm_lph, B(lx, s_plate + 0.008, 0.520), (0.032, 0.018, 0.009), bev=0.0012)
        add_box(bm_lpe, B(lx, s_plate + 0.008, 0.515), (0.022, 0.010, 0.0025))
    new_obj("Lampu_Plat_Housing", bm_lph, "Housing_Gelap", sharp_angle=40.0)
    new_obj("Lampu_Plat_LED", bm_lpe, "LED_Putih", sharp_angle=45.0)

    # 4H. 3D Spaced "P O R S C H E" Rear Script Badge centered strictly INSIDE glossy black lightbar strip!
    # Width = 0.460 m, height = exact ~16 mm (z = 0.778..0.794 centered strictly at z = 0.786), Krom_Gelap!
    z_badge = 0.786
    def X_porsche(u, v, n):
        xp = float(u)
        # Scale vertical axis cleanly from 30.8 mm -> 16.0 mm for sleek wide-lettered factory Porsche 992 proportions!
        zp = z_badge + float(v) * 0.52
        sp = _scalar(BELAKANG_M.f([[xp, zp]])) + 0.0028 + float(n)
        return B(xp, sp, zp)

    teks3d("Emblem_Porsche_Belakang", "P   O   R   S   C   H   E", X_porsche, 0.460, "Krom_Gelap", tebal=0.0030)


# ================================================================ 5. MASSIVE 6-STRAKE REAR DIFFUSER (CARBON_MATTE)
def _build_rear_diffuser():
    """Build sweeping Venturi floor (z>=0.120) tapering smoothly upward into outer rear bumper corners,
    6 sculpted vertical strake fins (|x|=0.175,0.365,0.560), clean outer arch surround (ZERO boxy side tabs!),
    and dark center exhaust pocket arch framing EXHAUST_SPEC.
    """
    # 5A. Sweeping Venturi Diffuser Floor Tunnel (s = 3.12..3.49, z = 0.120 -> 0.268, tapering smoothly UP at outer corners!)
    xs = np.concatenate([
        np.linspace(-0.755, -0.580, 6, endpoint=False),
        np.linspace(-0.580, -0.180, 12, endpoint=False),
        np.linspace(-0.180,  0.180, 14, endpoint=False),
        np.linspace( 0.180,  0.580, 12, endpoint=False),
        np.linspace( 0.580,  0.755, 7),
    ])

    # Multi-station smooth Venturi ramp from flat underbody floor (s=3.12, z=0.120) up to rear diffuser lip
    s_fracs = [0.00, 0.22, 0.48, 0.74, 0.94, 1.00]
    rows = []
    for f in s_fracs:
        row = []
        for x in xs:
            ax = abs(x)
            s_rear = _scalar(BELAKANG_M.f([[x, 0.262]])) + 0.005
            s_front = 3.120 + 0.055 * mulus((ax - 0.55) / 0.21)
            s = s_front * (1.0 - f) + s_rear * f
            # Concave Venturi upward kick toward rear
            z_ramp = 0.120 + (0.266 - 0.120) * (f ** 1.35)
            # Smooth arch UP over dead-center twin exhaust bay (|x| < 0.165) near rear (f > 0.35)
            ex_mask = math.exp(-((ax / 0.148) ** 3.2))
            z_arch = 0.046 * ex_mask * mulus((f - 0.25) / 0.55)
            # Taper outer diffuser flanks smoothly UPWARD into lower rear bumper corner (NO boxy sticking-out floor!)
            z_outer_up = 0.062 * mulus((ax - 0.58) / 0.175) * (1.0 - 0.65 * f)
            z = max(0.118, z_ramp + z_arch + z_outer_up)
            row.append((float(x), float(s), float(z)))
        rows.append(row)

    obj_df = loft("Diffuser_Belakang", rows, "Carbon_Matte", sudut=38.0, tebal=0.004)
    common.apply_box_uv_mesh(obj_df.data, 10.0)

    # 5B. Clean Swept Matte-Black Diffuser Arch Brow Framing Diffuser & Center Twin Exhaust
    # Tapers gracefully UPWARD & INWARD into the lower rear bumper corner (ZERO protruding boxy side corner tabs!)
    arch_rows = []
    arch_xz = [
        (-0.775, 0.205),
        (-0.768, 0.244),
        (-0.735, 0.268),
        (-0.600, 0.278),
        (-0.380, 0.282),
        (-0.195, 0.286),
        (-0.145, 0.302),
        ( 0.000, 0.312),
        ( 0.145, 0.302),
        ( 0.195, 0.286),
        ( 0.380, 0.282),
        ( 0.600, 0.278),
        ( 0.735, 0.268),
        ( 0.768, 0.244),
        ( 0.775, 0.205),
    ]
    arch_smooth = catmull([Vector((x, 0.0, z)) for x, z in arch_xz], n=4)
    # Sleek arch frame cross-section tucked tightly along BELAKANG_M
    prof_arch = [
        (-0.024, -0.011),
        (+0.010, -0.010),
        (+0.013,  0.000),
        (+0.010, +0.010),
        (-0.024, +0.011),
    ]
    n_pts = len(arch_smooth)
    for i, p in enumerate(arch_smooth):
        x, z = float(p.x), float(p.z)
        p_prev = arch_smooth[max(0, i - 1)]
        p_next = arch_smooth[min(n_pts - 1, i + 1)]
        tx, tz = float(p_next.x - p_prev.x), float(p_next.z - p_prev.z)
        L = math.hypot(tx, tz) + 1e-9
        nx, nz = -tz / L, tx / L
        # Gently taper cross-section thickness at the very outer corner tips so it blends flush into Apron_Belakang_Sudut!
        tip_scale = 0.65 + 0.35 * (1.0 - float(mulus((abs(x) - 0.70) / 0.08)))
        s0 = _scalar(BELAKANG_M.f([[x, max(z, 0.175)]]))
        ring = [(x + nx * pn * tip_scale, s0 + ps * tip_scale, max(0.165, z + nz * pn * tip_scale)) for ps, pn in prof_arch]
        arch_rows.append(ring)
    loft("Diffuser_Bingkai_Arch", arch_rows, "Plastik_Aero", tutup=True, ujung=(True, True), sudut=40.0)

    # 5C. Recessed Center Twin-Exhaust Pocket Arch Tunnel & Pitch-Black Backing Bulkhead (zero studio light leaks!)
    bm_ex_tun = bmesh.new()
    angs = np.linspace(-0.12 * math.pi, 1.12 * math.pi, 18)
    tun_rings = []
    for s_t, rad_sc in ((3.22, 0.96), (3.36, 0.99), (3.485, 1.00)):
        ring = []
        for a in angs:
            xt = math.cos(a) * 0.145 * rad_sc
            zt = 0.228 + math.sin(a) * 0.072 * rad_sc
            ring.append(bm_ex_tun.verts.new(B(xt, s_t, max(0.165, zt))))
        tun_rings.append(ring)
    for r0, r1 in zip(tun_rings, tun_rings[1:]):
        for j in range(len(r0) - 1):
            bm_ex_tun.faces.new((r0[j], r0[j + 1], r1[j + 1], r1[j]))
    add_box(bm_ex_tun, B(0.0, 3.21, 0.235), (0.34, 0.016, 0.175))
    add_box(bm_ex_tun, B(0.0, 3.12, 0.205), (1.44, 0.018, 0.155))
    bmesh.ops.recalc_face_normals(bm_ex_tun, faces=bm_ex_tun.faces)
    new_obj("Diffuser_Terowongan_Gelap", bm_ex_tun, "Gelap", sharp_angle=50.0)

    # 5D. 6 Crisp Sculpted Vertical Diffuser Strake Fins (|x| = 0.175, 0.365, 0.560, mirrored -> 6 total!)
    # Plus sleek upswept outer containment vane at |x| = 0.725 tapering smoothly upward into lower bumper corner!
    bm_fin = bmesh.new()
    strake_specs = [
        # (x_pos, z_bot_front, z_bot_rear, z_top_extra, half_thick)
        (0.175, 0.120, 0.120, 0.288, 0.0068),
        (0.365, 0.120, 0.120, 0.280, 0.0065),
        (0.560, 0.120, 0.124, 0.274, 0.0062),
        (0.725, 0.152, 0.194, 0.264, 0.0052),
    ]
    for xf, z_bf, z_br, z_top, ht in strake_specs:
        s_rear_top = _scalar(BELAKANG_M.f([[xf, z_top]])) + 0.010
        s_rear_bot = _scalar(BELAKANG_M.f([[xf, z_br + 0.02]])) + 0.010
        s_front = 3.125 + 0.038 * mulus((xf - 0.55) / 0.20)
        fin_sz = bulat([
            (s_front, z_bf + 0.006),
            (s_rear_bot - 0.010, z_br),
            (s_rear_bot, z_br + 0.028),
            (s_rear_top, z_top - 0.008),
            (s_front + 0.090, z_top - 0.065),
            (s_front, z_bf + 0.038),
        ], 0.008, n=3)
        Xf = rangka3(B(xf, 0.0, 0.0), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
        cor(bm_fin, Xf, fin_sz, t0=-ht, t1=ht, r0=0.0018, r1=0.0018, n=3)

    bmesh.ops.recalc_face_normals(bm_fin, faces=bm_fin.faces)
    new_obj("Diffuser_Sirip", bm_fin, "Carbon_Matte", mirror=True, sharp_angle=36.0, box_uv_scale=12.0)


# ================================================================ 6. ICONIC GT3 TWIN CENTER-EXIT EXHAUST SYSTEM
def _add_center_exhaust_tip(bm_tip, bm_bore, x_c, z_c, s_start, s_tip, r_out=0.047, seg=36):
    """Build thick-walled double-walled matte-black/dark-titanium circular GT3 center exhaust tip with rolled bevel lip."""
    r_in = r_out - 0.0068
    L = s_tip - s_start
    # Double-walled profile: outer barrel -> crisp beveled rolled outer lip -> recessed inner thermal sleeve
    prof = [
        (0.000, r_out * 0.72),
        (0.140, r_out * 0.98),
        (0.550, r_out),
        (0.955, r_out),
        (0.985, r_out - 0.0014),
        (1.000, r_out - 0.0034),
        (0.992, r_in + 0.0012),
        (0.972, r_in),
        (0.840, r_in),
        (0.790, r_in - 0.0030),
        (0.520, r_in - 0.0032),
    ]
    slash = 0.0055  # Crisp subtle 6-deg motorsport slash cut (top slightly further back)
    rings = []
    for frac, rad in prof:
        ring = []
        for j in range(seg):
            ang = j * math.tau / seg
            ca, sa = math.cos(ang), math.sin(ang)
            s_val = s_start + frac * L + slash * sa * (frac ** 1.3)
            ring.append(bm_tip.verts.new(B(x_c + ca * rad, s_val, z_c + sa * rad)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(seg):
            jn = (j + 1) % seg
            bm_tip.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    # Deep pitch-black inner exhaust bore + closed rear baffle cap (zero daylight through pipes!)
    bore_rings = []
    for s_b, rad_b in ((s_start + 0.025, r_in * 0.68), (s_tip - 0.042, r_in - 0.0034)):
        bore_rings.append([
            bm_bore.verts.new(B(x_c + math.cos(j * math.tau / seg) * rad_b, s_b, z_c + math.sin(j * math.tau / seg) * rad_b))
            for j in range(seg)
        ])
    for j in range(seg):
        jn = (j + 1) % seg
        bm_bore.faces.new((bore_rings[0][jn], bore_rings[0][j], bore_rings[1][j], bore_rings[1][jn]))
    bm_bore.faces.new(bore_rings[0])


def _build_center_exhaust():
    """Build Iconic Porsche 992 GT3 RS Twin Center-Exit Exhaust Tips + Inner Stainless Feeder Pipes & Silencer."""
    x_pos = EXHAUST_SPEC["x_positions"][0]  # 0.066 -> mirrored to x = ±0.066 dead center!
    z_c = EXHAUST_SPEC["z_center"]          # 0.238
    s_start = 3.300
    s_tip = 3.512
    r_tip = EXHAUST_SPEC["tip_radius"]      # 0.047

    bm_tip = bmesh.new()
    bm_bore = bmesh.new()
    _add_center_exhaust_tip(bm_tip, bm_bore, x_pos, z_c, s_start, s_tip, r_out=r_tip, seg=36)

    bmesh.ops.recalc_face_normals(bm_tip, faces=bm_tip.faces)
    bmesh.ops.recalc_face_normals(bm_bore, faces=bm_bore.faces)
    new_obj("Knalpot_Tengah_Tips", bm_tip, "Knalpot_Hitam", mirror=True, sharp_angle=44.0)
    new_obj("Knalpot_Tengah_Bore", bm_bore, "Gelap", mirror=True, sharp_angle=50.0)

    # Stainless inner feeder pipes & transverse GT3 center titanium-look rear muffler box (hidden cleanly above diffuser)
    bm_ss = bmesh.new()
    # Transverse rear silencer canister centered at x=0, s=3.14, z=0.255 (strictly above z=0.185!)
    can_prof = rounded_rect_2d(0.115, 0.135, 0.036, seg=4)
    can_rings = []
    for xc_s, sc in ((-0.265, 0.88), (-0.245, 1.00), (0.245, 1.00), (0.265, 0.88)):
        can_rings.append([bm_ss.verts.new(B(xc_s, 3.135 + ps * sc, 0.258 + pz * sc)) for ps, pz in can_prof])
    m_c = len(can_prof)
    for r0, r1 in zip(can_rings, can_rings[1:]):
        for j in range(m_c):
            jn = (j + 1) % m_c
            bm_ss.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_ss.faces.new(can_rings[0][::-1])
    bm_ss.faces.new(can_rings[-1])

    # Twin stainless feeder pipes curving cleanly from transverse silencer into both center tips
    for side in (-1.0, 1.0):
        feed_pts = catmull([
            B(side * 0.115, 3.175, 0.252),
            B(side * 0.088, 3.240, 0.244),
            B(side * x_pos, s_start + 0.035, z_c),
        ], n=5)
        add_tube(bm_ss, feed_pts, ellipse_2d(0.031, 0.031, 16), closed=False, cap=True)
        # Inlet headers entering silencer from rear flat-6 side banks
        in_pts = catmull([
            B(side * 0.245, 3.120, 0.258),
            B(side * 0.340, 3.040, 0.245),
            B(side * 0.380, 2.940, 0.235),
        ], n=5)
        add_tube(bm_ss, in_pts, ellipse_2d(0.028, 0.028, 14), closed=False, cap=True)

    bmesh.ops.recalc_face_normals(bm_ss, faces=bm_ss.faces)
    new_obj("Knalpot_Tengah_Pipa", bm_ss, "Knalpot_Baja", sharp_angle=44.0)


# ================================================================ 7. ENTRY POINT
def semua():
    _build_front_bumper()
    _build_front_intake_and_radiator()
    _build_rear_bumper()
    _build_rear_diffuser()
    _build_center_exhaust()

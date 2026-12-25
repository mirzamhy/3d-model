"""Roda 14 inci pola asli: 5 lengan lurus bercabang di 57% jari-jari, cabang berakhir 33 derajat dari lengan utama."""
import math
import bmesh, numpy as np
from mathutils import Matrix, Vector
from . import common
from .common import B, new_obj, add_tube, add_cyl, add_box, lathe_uv, ellipse_2d, rounded_rect_2d, catmull, R_F, R_R, W_F, W_R, RIM_R, WB, CASTER_DEG

def _lengan(bm, p, q, w0, w1, t0, t1, n=5, bev=.0028):
    """Lengan lurus dari p ke q (bidang YZ lokal), lebar w, tebal t (arah X), sisi miring seperti cor."""
    d = (q-p).normalized(); s = Vector((0, -d.z, d.y)); L = []
    for f in np.linspace(0, 1, n):
        c = p.lerp(q, f); w = w0+(w1-w0)*f; t = t0+(t1-t0)*f; b = bev
        prof = [(-w/2, -t/2+b), (-w/2+b, -t/2), (w/2-b, -t/2), (w/2, -t/2+b), (w/2, t/2-b), (w/2-b, t/2), (-w/2+b, t/2), (-w/2, t/2-b)]
        L.append([bm.verts.new(c+s*a+Vector((e, 0, 0))) for a, e in prof])
    for a, b2 in zip(L, L[1:]):
        for i in range(8): bm.faces.new((a[i], a[(i+1)%8], b2[(i+1)%8], b2[i]))
    bm.faces.new(L[0][::-1]); bm.faces.new(L[-1])

def _cakram(bm, x, r0, r1, tb, n=30, baris=((.33, .0033), (.72, .0036)), mat=0):
    """Cakram berlubang sungguhan (dinding lubang ikut dibuat)."""
    def P(r, a, sx): return Vector((x+sx*tb/2, math.cos(a)*r, math.sin(a)*r))
    batas = [r0, (r0+r1)/2, r1]; K = 12
    for bi, (fr, rh) in enumerate(baris):
        a0r, a1r = batas[bi], batas[bi+1]
        for k in range(n):
            da = math.tau/n; g = da*.5*(bi % 2); A = k*da+g; rc = r0+(r1-r0)*fr; Ac = A+da/2; lp = []
            sisi = [(a0r, A+da*i/3) for i in range(3)]+[(a0r+(a1r-a0r)*i/3, A+da) for i in range(3)]+[(a1r, A+da-da*i/3) for i in range(3)]+[(a1r-(a1r-a0r)*i/3, A) for i in range(3)]
            for r, a in sisi: lp.append((r, a))
            for sx in (1, -1):
                O = [bm.verts.new(P(r, a, sx)) for r, a in lp]; H = []
                for r, a in lp:
                    v = np.array([(r-rc), (a-Ac)*rc]); v = v/np.linalg.norm(v)*rh; H.append(bm.verts.new(P(rc+v[0], Ac+v[1]/rc, sx)))
                for i in range(K):
                    f = (O[i], O[(i+1)%K], H[(i+1)%K], H[i]); bm.faces.new(f if sx < 0 else f[::-1])
                if sx > 0: Hp = H
                else:
                    for i in range(K): bm.faces.new((Hp[i], Hp[(i+1)%K], H[(i+1)%K], H[i]))
    for r in (r0, r1):
        for k in range(90):
            a, b = k*math.tau/90, (k+1)*math.tau/90; q = [bm.verts.new(P(r, a, 1)), bm.verts.new(P(r, b, 1)), bm.verts.new(P(r, b, -1)), bm.verts.new(P(r, a, -1))]; bm.faces.new(q if r == r0 else q[::-1])

def roda(nama, R, W, ban, sisi, rc, induk=None, lokal=None, fase=1.):
    hw, rr = W/2, RIM_R; h = R-rr
    # ban
    bm = bmesh.new()
    pr = [(rr-.004, hw*.66), (rr+h*.06, hw*.80), (rr+h*.20, hw*.93), (rr+h*.42, hw*1.0), (rr+h*.64, hw*.985), (R-.016, hw*.86)]
    lathe_uv(bm, pr, seg=112, mat_idx=1, uv_mode='side'); lathe_uv(bm, [(r, -x) for r, x in reversed(pr)], seg=112, mat_idx=1, uv_mode='side', flip_u=True)
    lathe_uv(bm, [(R-.016, -hw*.86), (R-.0085, -hw*.70), (R-.0035, -hw*.48), (R-.0008, -hw*.24), (R, 0), (R-.0008, hw*.24), (R-.0035, hw*.48), (R-.0085, hw*.70), (R-.016, hw*.86)], seg=112, mat_idx=0, uv_mode='tread', repeat_u=6.)
    ob = new_obj(nama, bm, ['Tyre_Tread', ban], parent=induk, local_mat=lokal, sharp_angle=50)
    # pelek + ruji
    bm = bmesh.new(); rw = W*.37
    lathe_uv(bm, [(rr+.004, -rw), (rr+.0075, -rw*.96), (rr+.0075, -rw*.88), (rr-.001, -rw*.82), (rr-.004, -rw*.62), (rr-.015, -rw*.42), (rr-.017, 0), (rr-.015, rw*.42), (rr-.004, rw*.62), (rr-.001, rw*.82), (rr+.0075, rw*.88), (rr+.0075, rw*.96), (rr+.004, rw),
                  (rr-.003, rw*1.01), (rr-.0065, rw*.97), (rr-.0085, rw*.80), (rr-.0200, rw*.50), (rr-.0225, 0), (rr-.0200, -rw*.50), (rr-.0085, -rw*.80), (rr-.0065, -rw*.97), (rr-.003, -rw*1.01), (rr+.004, -rw)], seg=112, mat_idx=0, uv_mode='side')
    RO = rr-.0205; pol = lambda r, g: Vector((0, math.cos(math.radians(g))*r, math.sin(math.radians(g))*r))
    for k in range(5):
        g = 1+72*k; ak, cb, uj, uj2 = pol(.040, g-24), pol(RO*.585, g+1), pol(RO+.003, g), pol(RO+.003, g+33)
        _lengan(bm, ak, cb, .043, .0265, .042, .034); _lengan(bm, cb-(uj-cb).normalized()*.004, uj, .0250, .0190, .034, .029); _lengan(bm, cb-(uj2-cb).normalized()*.004, uj2, .0205, .0170, .032, .027)
        for q, w, t in ((uj, .0190, .029), (uj2, .0170, .027)):      # kaki lengan melebar halus di pelek
            d_ = (q-cb).normalized(); _lengan(bm, q-d_*.026, q-d_*.010, w+.0001, w+.0035, t+.0001, t+.0008, n=3, bev=.0032); _lengan(bm, q-d_*.010, q+d_*.004, w+.0035, w+.0120, t+.0008, t+.0030, n=4, bev=.0032)
        # jaring pengisi antar lengan di dekat naf
        a, b = pol(.066, g-13), pol(.060, g+30); _lengan(bm, a, b, .010, .010, .026, .026, n=2)
        # rusuk timbul di punggung lengan
        for sx in (1, -1): add_tube(bm, [ak.lerp(cb, .15)+Vector((sx*.0195, 0, 0)), cb+Vector((sx*.0155, 0, 0)), cb.lerp(uj, .85)+Vector((sx*.0128, 0, 0))], ellipse_2d(.0017, .0017, 6))
    lathe_uv(bm, [(.018, -.046), (.030, -.046), (.034, -.042), (.044, -.030), (.052, -.018), (.054, 0), (.052, .018), (.044, .030), (.034, .042), (.030, .046), (.018, .046)], seg=48, mat_idx=0, uv_mode='side')
    new_obj(nama+'_Pelek', bm, 'Wheel_BurntTitanium', parent=ob, sharp_angle=32)
    # pentil, bantalan
    bm = bmesh.new(); a = pol(RO, 304); u = a.normalized(); add_cyl(bm, a, a-u*.012, .0062, seg=16); add_cyl(bm, a-u*.011, a-u*.030+Vector((.006, 0, 0)), .0042, seg=14); add_cyl(bm, a-u*.029+Vector((.006, 0, 0)), a-u*.036+Vector((.008, 0, 0)), .0053, seg=14)
    for sx in (1, -1): add_cyl(bm, (sx*.040, 0, 0), (sx*.050, 0, 0), .0185, seg=28)
    new_obj(nama+'_Pentil', bm, 'Rubber_Grip', parent=ob, sharp_angle=40)
    # cakram + baut + cincin ABS
    if sisi:
        xc = sisi*(.0505 if rc > .1 else .056); bm = bmesh.new(); _cakram(bm, xc, rc*.60, rc, .0040); new_obj(nama+'_Cakram', bm, 'Cakram_Baja', parent=ob, sharp_angle=30)
        bm = bmesh.new()
        for k in range(5):
            g = 72*k+36; _lengan(bm, pol(.030, g)+Vector((xc, 0, 0)), pol(rc*.63, g)+Vector((xc, 0, 0)), .020, .014, .0045, .0045, n=2, bev=.0008)
        add_cyl(bm, (sisi*.040, 0, 0), (xc+sisi*.002, 0, 0), .036, seg=40)
        ri, ru = rc*.44, rc*.545
        for k in range(48):
            a0 = k*math.tau/48; c_ = Vector((xc+sisi*.0040, math.cos(a0)*(ri+ru)/2, math.sin(a0)*(ri+ru)/2)); add_box(bm, c_, (.0018, ru-ri, .0032), (math.degrees(a0), 0, 0))
        for r in (ri, ru): add_tube(bm, [Vector((xc+sisi*.0040, math.cos(t)*r, math.sin(t)*r)) for t in np.linspace(0, math.tau, 60, endpoint=False)], [(-.0014,-.0011),(.0014,-.0011),(.0014,.0011),(-.0014,.0011)], closed=True, up_hint=Vector((1, 0, 0)))
        new_obj(nama+'_ABS_Ring', bm, 'Dark_Steel', parent=ob, sharp_angle=30)
        bm = bmesh.new()
        for k in range(5):
            q = pol(rc*.60, 72*k+36)+Vector((xc, 0, 0)); add_cyl(bm, q, q+Vector((sisi*.0062, 0, 0)), .0062, seg=6)
        new_obj(nama+'_Baut', bm, 'Chrome', parent=ob, sharp_angle=30)
    return ob

def garpu():
    """Garpu depan, kaliper, sensor ABS, selang rem. Semua ikut setang."""
    em = common.STATE['STEER_EMPTY']; tl = common.STEER_INV; tn = math.tan(math.radians(CASTER_DEG)); L = lambda z: .030+(z-R_F)*tn
    def ob(n, bm, m, **k):
        for v in bm.verts: v.co = tl@v.co
        return new_obj(n, bm, m, parent=em, **k)
    X = .0775; sl = bmesh.new(); ch = bmesh.new(); kr = bmesh.new(); bt = bmesh.new()
    for sx in (1, -1):
        add_cyl(sl, B(sx*X, L(.212), .212), B(sx*X, L(.500), .500), .0165, seg=32); add_cyl(sl, B(sx*X, L(.204), .204), B(sx*X, L(.213), .213), .0135, seg=32, r2=.0165)
        add_box(sl, B(sx*X, .012, R_F), (.030, .052, .036), (0, 0, 0), bev=.007)               # rumah as, di depan tabung
        add_cyl(kr, B(sx*X, L(.496), .496), B(sx*X, L(.516), .516), .0185, seg=32, r2=.0165); add_cyl(ch, B(sx*X, L(.505), .505), B(sx*X, L(.655), .655), .0130, seg=32)
        add_cyl(bt, B(sx*(X+.012), 0, R_F), B(sx*(X+.026), 0, R_F), .0105, seg=6); add_cyl(bt, B(sx*(X+.010), 0, R_F), B(sx*(X+.0175), 0, R_F), .0140, seg=28); add_cyl(bt, B(sx*(X+.024), 0, R_F), B(sx*(X+.031), 0, R_F), .0062, seg=20)
        add_cyl(bt, B(sx*.098, .062, .347), B(sx*.1055, .062, .347), .0068, seg=6)              # baut spakbor
    add_box(sl, B(0, L(.628)+.006, .628), (.200, .046, .030), (-CASTER_DEG, 0, 0), bev=.008)
    ob('Garpu_Tabung', sl, 'Satin_Hitam', sharp_angle=36); ob('Garpu_Krom', ch, 'Chrome', sharp_angle=40); ob('Garpu_Seal', kr, 'Rubber_Grip', sharp_angle=40); ob('Garpu_Baut', bt, 'Chrome', sharp_angle=28)
    # kaliper kiri (di belakang kaki garpu)
    k = bmesh.new(); xc = -.0505
    add_box(k, B(xc-.020, .098, .302), (.026, .050, .078), (-24, 0, 0), bev=.007); add_box(k, B(xc+.017, .098, .302), (.018, .044, .066), (-24, 0, 0), bev=.005); add_box(k, B(xc, .124, .312), (.052, .016, .062), (-24, 0, 0), bev=.004)
    for dz in (-.017, .017): add_cyl(k, B(xc-.030, .098+dz*.35, .302+dz), B(xc-.037, .098+dz*.35, .302+dz), .0125, seg=28)
    ob('Kaliper_Depan', k, 'Gunmetal_CVT', sharp_angle=34)
    k = bmesh.new(); add_box(k, B(xc-.014, .070, .318), (.010, .052, .030), (-10, 0, 0), bev=.003); add_box(k, B(xc-.014, .066, .284), (.010, .046, .024), (14, 0, 0), bev=.003); ob('Kaliper_Braket', k, 'Satin_Hitam', sharp_angle=34)
    k = bmesh.new()
    for s, z in ((.052, .322), (.050, .280)): add_cyl(k, B(xc-.018, s, z), B(xc-.026, s, z), .0065, seg=6)
    add_cyl(k, B(xc-.032, .118, .332), B(xc-.042, .118, .332), .0060, seg=6); ob('Kaliper_Baut', k, 'Chrome', sharp_angle=28)
    k = bmesh.new()
    add_tube(k, catmull([B(xc-.038, .118, .332), B(xc-.046, .150, .366), B(xc-.040, .175, .430), B(xc-.034, .196, .520), B(-.070, .225, .610)], 7), ellipse_2d(.0042, .0042, 12))
    add_tube(k, catmull([B(xc-.0165, .038, .222), B(xc-.026, .060, .238), B(xc-.030, .080, .330), B(xc-.030, .150, .470), B(-.062, .205, .600)], 7), ellipse_2d(.0026, .0026, 10)); add_box(k, B(xc-.0168, .038, .222), (.018, .016, .014), (0, 0, 0), bev=.003)
    ob('Selang_Rem_Depan', k, 'Rubber_Grip', sharp_angle=60)

def bangun_roda():
    roda('Wheel_F', R_F, W_F, 'Tyre_F', -1, .110, common.STATE['STEER_EMPTY'], common.STEER_INV@Matrix.Translation(B(0, 0, R_F)))
    roda('Wheel_R', R_R, W_R, 'Tyre_R', +1, .095, None, Matrix.Translation(B(0, WB, R_R))); garpu()

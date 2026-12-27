"""Bagian belakang: pintu bagasi, kaca belakang, spoiler, bumper belakang, garnis hitam. Lekuk mendatar x*x dan profil tegak dari siluet P7 + titik P5/P6."""
from .bentuk import *
from .bentuk import U_
from .kulit import Miring, kulit
from .tempel import *
from .tambal import loft
from .bantu import teks3d
from .muka import pchip_
def prof(tab, z0, z1, n=9, dn=0.):
    """tab (z, s di tengah, K): s = C(z) - K(z) x^2 -> medan halus menghadap belakang."""
    t = np.array(sorted(tab), float); z = np.linspace(z0, z1, n); x = np.linspace(-.72, .72, 13); X_, Z = np.meshgrid(x, z); C = pchip_(t[:, 0], t[:, 1], Z.ravel()); K_ = pchip_(t[:, 0], t[:, 2], Z.ravel()); return Miring((0, 1, 0), np.c_[X_.ravel(), C-K_*X_.ravel()**2+dn, Z.ravel()], halus=1e-7)
_atas = [(.912, 3.882, .150), (.97, 3.888, .150), (1.03, 3.887, .148), (1.115, 3.877, .148), (1.175, 3.864, .150), (1.245, 3.838, .155), (1.307, 3.805, .172), (1.34, 3.788, .178)]
_bwh = [(.70, 3.880, .150), (.74, 3.884, .150), (.80, 3.888, .150), (.86, 3.890, .150), (.890, 3.889, .150)]
MB1, MB2 = prof(_atas, .912, 1.34, 13), prof(_bwh, .70, .89, 9)
MKB = prof([(1.28, 3.819, .175), (1.307, 3.807, .176), (1.38, 3.787, .178), (1.455, 3.768, .178), (1.53, 3.726, .176), (1.607, 3.676, .172), (1.66, 3.636, .17)], 1.28, 1.66, 12)
def s_(M, x, z): return M.X(M.ke(np.c_[np.atleast_1d(x), np.zeros(np.size(x)), np.atleast_1d(z)*np.ones(np.size(x))]))
def rr(M, uv, foto='P5', n=0.): T = Tp(M, foto); return T.P(np.c_[T.px(uv, n), np.full(len(r(uv)), n)])
def ujung0(L): L = L.copy(); L[-1, 0] = 0.; return L
PLT = Medan('B', P(*[(x, 3.848-(z-.995)*.295-.10*x*x*0, z) for x in (-.3, 0, .3) for z in (.9, 1.0, 1.1, 1.2)])) if 0 else Miring((0, 1, .28), P(*[(x, 3.843-(z-.995)*.295, z) for x in (-.35, -.1, .1, .35) for z in (.9, 1.0, 1.1, 1.2)]))
LUB = '965,489 968,515 976,550 987,578 1000,597 1020,609 1045,616 1070,619 1110,620 1189,620.5'; LUD = '990,489 993,520 1000,555 1010,578 1026,592 1050,601 1080,603.5 1189,604'
def pintu_bagasi():
    kb = ujung0(rr(MB1, '853.5,414.6 900,414.8 1000,414.7 1100,414.6 1189,414.5')); sl = halusi(rr(MB1, '853.5,414.6 856,450 857.5,489'), 14); s2 = halusi(rr(MB1, '857.5,489 857,496 853,500 840,510.5 829,520.5 827,524 827,530'), 14); s3 = rr(MB1, '827,530 827.5,590 828,638.3')
    nt = ujung0(rr(MB1, '828,638.3 900,639.6 1000,640.3 1100,640.4 1189,640.2')); lb = ujung0(halusi(rr(MB1, LUB), 40)); ld = ujung0(halusi(rr(PLT, LUD), 40)); g0 = P((lb[0, 0], lb[0, 1], lb[0, 2]), (ld[0, 0], ld[0, 1], ld[0, 2])); at = P((ld[0, 0], ld[0, 1], ld[0, 2]), (0, PLT.X(PLT.ke([(0, 3.8, ld[0, 2])]))[0, 1], ld[0, 2])); ats = np.vstack([lb[:1], P((lb[0, 0]-.004, 0, 1.196), (.2, 0, 1.196), (0, 0, 1.196))]); ats[1:] = s_(MB1, ats[1:, 0], ats[1:, 2])
    n2 = nt.copy(); n2[:, 2] -= .0022; n2[:, 1] -= .003; pt = nt-[0, 0, .029]; pt = s_(MB2, pt[:, 0], pt[:, 2]); pt[0, 0] = n2[0, 0]; b1 = rr(MB2, '827.5,651 827,690 827,720'); b1[0] = pt[0]; bw = ujung0(np.vstack([halusi(rr(MB2, '827,720 829,725 836,728.5 850,734 870,741 888,745.8 905,748 930,748.8 960,749'), 30), rr(MB2, '1000,748.8 1100,748.3 1189,747.8')]))
    kulit('Pintu_Bagasi', [dict(k=[kb, np.vstack([kb[-1:], ats[-1:]]), ats[::-1], lb, np.vstack([lb[-1:], nt[-1:]]), nt[::-1], s3[::-1], s2[::-1], sl[::-1]], M=MB1), dict(k=[lb[::-1], g0, ld, np.vstack([ld[-1:], lb[-1:]])], n=(.3, .75, .6), halus=1e-6), dict(k=[ld[::-1], at, np.vstack([at[-1:], ld[-1:]])], M=PLT)], 'Cat', h=.024, r=.0022, celah=.0016)
    kulit('Pintu_Bagasi_Bawah', [dict(k=[n2, np.vstack([n2[-1:], pt[-1:]]), pt[::-1], np.vstack([pt[:1], n2[:1]])], n=(0, .8, .6), halus=1e-6), dict(k=[pt, np.vstack([pt[-1:], bw[-1:]]), bw[::-1], b1[::-1]], M=MB2)], 'Cat', h=.024, r=.0022, celah=.0016)
    # garnis hitam kilap: muka atas landai, muka depan, bibir bawah
    ta = r('896,463.5 898,461.5 903,460 1000,460 1090,460.3 1112,462 1138,466.5 1189,467'); tm = r('899,467 902,468 908,468 990,468.8 1000,472 1012,476.3 1100,476 1189,474.6'); tb = r('910.5,490.5 915,492 922,492.5 1000,506.8 1008,508 1016,508.2 1100,508.3 1189,508.4'); T = Tp(MB1, 'P5'); f = lambda A, n: (lambda Q: np.c_[Q, np.full(len(Q), n)])(np.array([np.stack([np.interp(q, np.linspace(0, 1, len(A)), A[:, k]) for k in range(2)]) for q in np.linspace(0, 1, 64)]))
    R = []
    for A, n, d in ((ta, -.012, 0), (ta, .003, 0), (ta, .0050, .8), (tm, .0150, -1.3), (tm, .0172, .3), (tm, .0168, 2.2), (tb, .0120, -2.5), (tb, .0100, -.6), (tb, .0070, 0), (tb, -.020, 0)): q = f(A+[0, d], n); R.append(ujung0(T.P(np.c_[T.px(q[:, :2], n), q[:, 2]])))
    R = np.array(R); loft('Garnis_Bagasi', R, 'Plastik_Halus', cermin=True, sudut=38); i0 = R[:, 0]; loft('Garnis_Bagasi_Ujung', [i0, np.repeat(i0.mean(0)[None], len(i0), 0)], 'Plastik_Halus', cermin=True, sudut=38)
    TP = Tp(PLT, 'P5'); from .gril import _utuh
    cetak('Lampu_Pelat_Rumah', TP, _utuh(TP, '1079,505 1138,505 1141,509 1156,509 1159,505 1189,505 1189,513.5 1079,513.5', .020), 'Krom_Satin', -.004, .022, ab=True, cermin=False, rt=.003); cetak('Lampu_Pelat', TP, '1100,510 1125,510 1125,513 1100,513', 'Lampu_Susu', .0, .0235, rt=.001)
    c = TP.P([(*TP.px('1047,507', .022)[0], .022)])[0]*[-1, 1, 1]; benda_putar('Kamera_Belakang', c, (0, .72, -.70), [(-.03, .0125), (.002, .0125), (.004, .011), (.002, .009), (.0045, .0055), (.0050, .0004)], 'Hitam_Kilap', cermin=False)
    from .gril import pelat_nomor
    pn = np.array([0, .9592, .2829]); pb = np.array([0, -.2829, .9592]); o = np.array([0, PLT.X(PLT.ke([(0, 3.8, 1.0615)]))[0, 1], 1.0615]); pelat_nomor('Belakang', lambda a, b, n: Vector((a, HALF_WB-(o+pn*(n+.007)+pb*b)[1], (o+pn*(n+.007)+pb*b)[2])), .2045, .0725)
    # lambang dan tulisan
    for i, (L, u) in enumerate((('1189,420.5 1179.5,435 1189,448.7', 1), ('1187.8,450 1178.5,462.5 1161,462.5 1170.4,450', 0))): cetak(f'Lambang_Belakang_{i+1}', T, _utuh(T, L, .004) if u else L, 'Krom', -.002, .0045, rt=.0022, ab=bool(u), cermin=not u)
    tulis('Tulisan_Pajero', 'PAJERO SPORT', MB2, .438, .8513, .244, -1, mat='Baja', miring=.32)
    tulis('Tulisan_4x4', '4x4', MB1, .486, .9943, .108, 1, mat='Baja', miring=.38, font='C:/Windows/Fonts/ariblk.ttf'); tulis('Tulisan_Dakar', 'DAKAR', MB2, .489, .8545, .122, 1, mat='Baja', miring=.32); q = [(.433, .8345), (.552, .8345), (.546, .8155), (.427, .8155)]
    T2 = Tp(MB2, 'P5'); cetak('Lencana_Ultimate', T2, [tuple(MB2.ke([(-a, 3.8, b)])[0]) for a, b in q] if 0 else [tuple(MB2.ke([(a, 3.8, b)])[0]) for a, b in q], 'Hitam_Kilap', -.001, .0022, ab=True, cermin=False, rt=.0008, h=.02); tulis('Tulisan_Ultimate', 'ULTIMATE', MB2, .4888, .8250, .104, 1, n=.0022)
def tulis(nm, s, M, xc, z, w, sx, n=0., mat='Krom_Satin', font='C:/Windows/Fonts/ariblk.ttf', miring=.22):
    """Huruf timbul mengikuti lengkung panel; xc = |x| tengah, sx = sisi (-1 kiri, 1 kanan)."""
    def X(a, b, k):
        x = sx*xc+a+b*miring; p = M.X(M.ke([(x, 3.8, z+b)]), np.array([n+k]))[0]; return Vector((p[0], HALF_WB-p[1], p[2]))
    teks3d(nm, s, X, w, mat, tebal=.0022, font=font)
def kaca_belakang():
    T = Tp(MKB, 'P5'); from .gril import _utuh
    k = _utuh(T, '884,206 875,250 866,300 859,350 854.5,413.4 1189,413.4 1189,196 1000,198'); cetak('Kaca_Belakang', T, k, 'Kaca', -.0045, 0, ab=True, cermin=False, rt=.001, h=.05); lb = _utuh(T, '892,232 876,290 866,340 862,400 870,404 1189,404 1189,226 1000,228 920,231'); cetak('Kaca_Belakang_Frit', T, k, 'Frit', -.0062, -.0052, ab=True, cermin=False, rt=0, h=.05, lubang=[lb])
    # penyeka: poros di tengah bawah, lengan ke kiri
    p = T.P([(*T.px('1189,398')[0], .0)])[0]; benda_putar('Penyeka_Belakang_Poros', p, (0, .97, .2), [(-.004, .019), (.012, .018), (.018, .015), (.020, .0004)], 'Plastik_Halus', cermin=False)
    A = [tuple(q) for q in MKB.ke(np.c_[[0, -.10, -.22, -.31], np.full(4, 3.75), [1.338, 1.352, 1.366, 1.372]])]; cetak('Penyeka_Belakang_Lengan', T, pita(A, [.026, .020, .016, .014]), 'Plastik_Halus', .010, .020, ab=True, cermin=False, rt=.003, h=.02); B_ = [tuple(q) for q in MKB.ke(np.c_[[.01, -.12, -.33], np.full(3, 3.75), [1.352, 1.363, 1.383]])]; cetak('Penyeka_Belakang_Karet', T, pita(B_, .010), 'Karet', .0005, .012, ab=True, cermin=False, rt=.002, h=.02)
def spoiler():
    x = np.array([0, .10, .20, .235, .285, .34, .42, .50, .555, .580, .596]); st = np.array([3.668, 3.667, 3.663, 3.664, 3.678, 3.683, 3.674, 3.660, 3.645, 3.632, 3.615]); d = lambda uv: r(uv)
    uv = d('1189,196.5 1130,196.8 1075,197 1058,195 1035,184 1008,179.6 960,182.5 905,188.5 876,193.5 864,199 856,212'); zt = np.array([di('P5', [u], s=s, kiri=False)[0, 2] for u, s in zip(uv, st)]); TE = np.c_[x, st, zt]; TE = halusi(TE, 60); TE[0, 0] = 0
    pd_ = PILD[PILD[:, 2].argsort()[::-1]]; a, b = pd_[0], pd_[-1]; atp = P((0, 3.462, zatap(0., 3.462)), (.2, 3.460, zatap(.2, 3.460)), (.4, 3.454, zatap(.4, 3.454)), a); bw = halusi([TE[-1], (.606, 3.606, 1.640), (.611, 3.600, 1.618), (.609, 3.596, 1.6075)], 10); sm = halusi([bw[-1], (.618, 3.583, 1.6065), b], 6)
    k1 = halusi([TE[-1], (.598, 3.612, 1.655)], 3)
    dl = TE-[0, .004, .015]; dl[:, 1] -= 0; dd = np.c_[np.minimum(TE[:, 0], .566), np.interp(TE[:, 0], [0, .24, .30, .566, .6], [3.600, 3.600, 3.606, 3.572, 3.560]), np.interp(TE[:, 0], [0, .3, .566, .6], [1.668, 1.664, 1.640, 1.625])]
    n = np.vstack([bw, sm[1:]]); al = np.vstack([atp, pd_[1:]]); al = al[np.r_[True, np.linalg.norm(np.diff(al, axis=0), axis=1) > 1e-4]]
    kulit('Spoiler', [dict(k=[TE[::-1], np.vstack([TE[:1], atp[:1]]), al, n[::-1]], n=(.35, .35, .9), halus=2e-7)], 'Cat', h=.022, r=.002, celah=.0012, sisip=.012)
    loft('Spoiler_Tepi', [TE-[0, .001, .0004], TE+[0, .0008, -.004], TE+[0, .0004, -.011], dl, dl-[0, .006, .003], (dl+dd)/2-[0, 0, .003], dd], 'Cat', cermin=True, sudut=50)
    q = np.vstack([bw, sm[1:]]); loft('Spoiler_Sirip', [q-[.001, 0, 0], q-[.010, .004, -.0], q-[.030, .02, -.004]], 'Cat', cermin=True, sudut=40)
    # lampu rem ketiga di bawah spoiler
    Xs = lambda a, b, n=0.: Vector((a, HALF_WB-3.652-n*.8+b*.35, 1.6535+b-n*.45)); from .bidang import duri
    duri('Lampu_Rem_Tiga_Rumah', Xs, [(-.172, -.017), (.172, -.017), (.150, .015), (-.150, .015)], 'Hitam_Kilap', -.03, .0, .003, sr=.006); duri('Lampu_Rem_Tiga_Lensa', Xs, [(-.150, -.010), (.150, -.010), (.146, .004), (-.146, .004)], 'Merah_Kaca', -.002, .0014, .001, sr=.003)
    for i in range(13): duri(f'Lampu_Rem_Tiga_LED_{i+1}', Xs, lingkar(-.138+i*.023, -.003, .0045, 14), 'LED_Merah', .0, .0022, .0006)
LIP = halusi(P((.805, 3.789, .903), (.812, 3.779, .865), (.827, 3.752, .830), (.835, 3.688, .803), (.840, 3.542, .781), (.862, 3.413, .764)), 40)
LC = halusi(P((.868, 3.360, .470), (.872, 3.470, .492), (.855, 3.590, .511), (.820, 3.686, .522), (.770, 3.765, .532), (.708, 3.797, .536)), 40)
BWO = halusi(P((.866, 3.337, .421), (.866, 3.40, .431), (.864, 3.470, .443), (.843, 3.575, .462), (.795, 3.665, .477), (.735, 3.735, .490), (.688, 3.774, .500)), 40)
BWB = halusi(P((.740, 3.306, .402), (.735, 3.40, .424), (.731, 3.484, .437), (.714, 3.652, .466), (.677, 3.759, .482)), 24)
def bumper_belakang():
    sb = di_sisi(SEMB); sb = sb[sb[:, 1].argsort()]; sb = sb[sb[:, 1] < 3.775]; g = LIP[-1]; j = int(np.abs(sb[:, 1]-3.345).argmin()); arb = ARB[ARB[:, 1] > 3.2]; arb = arb[(arb[:, 2] < sb[0, 2]-.004) & (arb[:, 2] > .50)]; arb = arb[arb[:, 2].argsort()]                # lengkung roda dari bawah ke atas
    rk = 3.915; lp = P(U_['L6'], U_['L7']); C = lambda x, z: P(*[(a, 3.919-.112*a*a, z) for a in x]); t0 = rr(MB2, '824,648 824,690 824,721'); t0[0] = lp[1]; e0 = ujung0(np.vstack([halusi(rr(MB2, '824,721 826,727.5 834,731.5 849,737 869,744 887,749 905,751.2 930,752 960,752.2'), 30), rr(MB2, '1000,752 1100,751.5 1189,751')])); x_ = np.linspace(.60, 0, 24); e1 = np.vstack([[(.648, 3.853, .722)], [(a, rk-.112*a*a, .700) for a in x_]]); e1[1:4, 2] += [.009, .004, .001]; e1[1:4, 1] -= [.008, .004, .001]
    hb = np.vstack([halusi(P((.708, 3.797, .536), (.730, 3.838, .545)), 4), halusi(P((.730, 3.838, .545), (.662, 3.857, .600), (.612, 3.869, .642), (.588, 3.872, .6535), (.55, 3.880, .6545)), 20)[1:], P((.306, 3.904, .6545), (.15, 3.912, .655), (0, 3.914, .655))])
    # denah bumper di beberapa ketinggian, tiap denah satu lengkung mulus
    den = lambda z, *q: halusi(np.array([(x, y, z) for x, y in q]), 26); rk = 3.915
    lun = np.vstack([den(.678, (.903, 3.385), (.888, 3.50), (.872, 3.62), (.856, 3.73), (.820, 3.813), (.752, 3.860), (.652, 3.875), (.45, 3.894), (.23, 3.909), (0, rk)), den(.610, (.895, 3.385), (.885, 3.50), (.868, 3.61), (.849, 3.717), (.810, 3.807), (.742, 3.853), (.655, 3.867)), (lambda d: d[d[:, 0] > .70])(den(.775, (.845, 3.70), (.820, 3.777), (.772, 3.814), (.71, 3.827), (.655, 3.829))), den(.86, (.795, 3.797), (.760, 3.814), (.71, 3.822), (.655, 3.825))[::2]])
    ket = np.vstack([LIP[::3], LC[::3], hb[::4], e1[::4], lp, t0, arb[::4], sb[:j:3]]); ket = ket[np.linalg.norm(ket-[.708, 3.797, .536], axis=1) > .004]; MBB = Miring((.62, .78, 0), np.vstack([lun, ket]), bobot=np.r_[np.full(len(lun), 1e-3), np.full(len(ket), 1e-4)])
    lk = halusi([sb[j], (sb[j]+g)/2+[.004, 0, 0], g], 6); kn = np.vstack([sb[-1:], halusi([(.803, 3.788, .9205), (.765, 3.809, .9195), U_['L6']], 6)])
    kulit('Bumper_Belakang', [dict(k=[sb[j:], np.vstack([sb[-1:], LIP[:1]]), LIP, lk[::-1]], n=(1, .25, .1), halus=1e-6),
        dict(k=[np.vstack([LC[:1], arb, sb[:1]]), sb[:j+1], lk, LIP[::-1], np.vstack([LIP[:1], kn[1:]]) if 0 else np.vstack([LIP[:1], sb[-1:], kn[1:]]) if 0 else np.vstack([LIP[:1], kn[1:]]), lp, t0, np.vstack([t0[-1:], e1[:1]]), e1, np.vstack([e1[-1:], hb[-1:]]), hb[::-1], LC[::-1]], M=MBB),
        dict(k=[e0, np.vstack([e0[-1:], e1[-1:]]), e1[::-1], np.vstack([e1[:1], e0[:1]])], n=(.1, .55, .85), halus=1e-6),
        dict(k=[LC, np.vstack([LC[-1:], BWO[-1:]]), BWO[::-1], np.vstack([BWO[:1], LC[:1]])], n=(.8, .55, -.25), halus=1e-6), dict(k=[BWO, np.vstack([BWO[-1:], BWB[-1:]]), BWB[::-1], np.vstack([BWB[:1], BWO[:1]])], n=(.1, .1, -1), halus=1e-6)], 'Cat', h=.022, r=.0022, celah=.0010, sisip=.016)
    from .gril import sensor
    for i, (p, n) in enumerate((((.652, 3.8765, .677), (.15, .98, 0)), ((.232, 3.913, .676), (.05, 1, 0)))): sensor(f'Belakang_{i+1}', np.array(p), n)
MG = Miring((0, 1, -.05), P(*[(sx*a, b, c) for sx in (-1, 1) for a, b, c in ((.73, 3.834, .545), (.588, 3.868, .653), (.45, 3.886, .652), (.306, 3.896, .652), (.02, 3.904, .653), (.306, 3.893, .60), (.02, 3.902, .60), (.447, 3.884, .575), (.60, 3.862, .59), (.631, 3.856, .562), (.37, 3.888, .555), (.02, 3.900, .55), (.389, 3.880, .499), (.285, 3.873, .496), (.237, 3.875, .526), (.02, 3.876, .52), (.67, 3.800, .49), (.55, 3.845, .495))]), halus=1e-5)
def garnis_bawah():
    """Pelindung bawah belakang hitam dengan reflektor merah."""
    T = Tp(MG, 'P5'); from .gril import _utuh; c = dict(ab=True, cermin=False); 
    def U(L):
        q = _utuh(T, L, tol=.02); n = len(q); return [(a, b if a else (q[i-1] if q[i-1][0] else q[(i+1) % n])[1]) for i, (a, b) in enumerate(q)]          # tengah lurus
    cetak('Garnis_Bawah_Alas', T, U('792,851 866,793 1000,792 1189,791 1189,871 1153,871 1126,855 1064,855 1037,871 978,874 966,883 836,884 826,870'), 'Plastik', -.060, -.030, rt=.002, **c)
    cetak('Garnis_Bawah_Bingkai', T, '787.5,851 862,790 1012,790 1022,811 997,819 985,808 868,808.5 850,817 818,848 826,880 815,879', 'Gril_Abu', -.05, -.001, rt=.005, sr=.002, h=.02); cetak('Garnis_Bawah_Atas', T, U('1019,789 1100,788.7 1189,788.5 1189,812 1100,812 1028,812'), 'Plastik_Halus', -.05, -.012, rt=.004, **c)
    cetak('Garnis_Bawah_Rak', T, U('1000,814 1100,813 1189,813 1189,820 1100,820 990,820.5'), 'Gril_Abu', -.05, -.004, rt=.0025, **c); cetak('Garnis_Bawah_Garis', T, U('990,826.5 1100,826 1189,825.8 1189,828.6 1100,828.8 990,829.4'), 'Plastik_Halus', -.05, -.016, rt=.001, **c)
    cetak('Garnis_Bawah_Muka', T, U('826,851 950,852 1000,833.5 1100,833 1189,832.5 1189,877 1153,877 1126,860 1062,860 1036,877 976,877 955,865.5 836,865.5'), 'Gril_Abu', -.055, -.002, rt=.004, **c)
    cetak('Reflektor_Belakang_Bingkai', T, '834,843 866,811 985,811 984,819 952,848 834,849', 'Hitam_Kilap', -.03, -.014, rt=.002, sr=.003); cetak('Reflektor_Belakang', T, '841,840.5 870,816 980,816 978,819 943,840.5', 'Merah_Kaca', -.02, -.0095, rt=.0016, sr=.002)
    for i in range(7): t = (i+.5)/7; lis(f'Reflektor_Belakang_Alur_{i+1}', T, f'{843+t*30},{840-t*24} {946+t*31},{840-t*24}', .0012, 'Merah_Gelap', -.012, -.0095, rt=.0003)
def semua(): pintu_bagasi(); kaca_belakang(); spoiler(); bumper_belakang(); garnis_bawah()

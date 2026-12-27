"""Gril heksagon, palang krom gelap, lambang H, emblem RS, bukaan bawah, bibir, pelat. Kontur dari F7 (depan) dan F3."""
import math
from .bentuk import *
from .dasar import _dalam
from .tempel import *
from .alat import _luas, _geser
from .muka import GR, FA, FC, FB, BI, BW, LB
from .tambal import loft
from .bantu import teks3d, cor
from .common import new_obj
_kf = KAPF[KAPF[:, 0] < .43]
GU = Medan('D', np.vstack([GR[::4], _kf[::4]+[0, .002, -.004], jatuh(MSF, LPK)[::3]*0+LPK[::3]+[0, .004, 0], P((0, -.722, .62), (.2, -.716, .62), (.33, -.700, .61), (0, -.720, .55), (.2, -.713, .55), (0, -.722, .69), (.2, -.714, .69), (.34, -.690, .69))]), halus=2e-4)
def _utuh(T, L, n=0., tol=.006):
    """Kontur setengah (dua titik di garis tengah) -> kontur penuh simetris."""
    q = [(0., b) if abs(a) < tol else (abs(a), b) for a, b in T.px(L, n)]; m = len(q); i = next((k for k in range(m) if q[k][0] == 0 and q[(k+1) % m][0] == 0), None); q = q[i+1:]+q[:i+1] if i is not None else q; return q+[(-a, b) for a, b in q[::-1] if a > 0]
KC = dict(ab=True, cermin=False)
def _xz(L): return [(p[0], p[2]) for p in L]
def _pen(q): q = [p for p in q]; return q+[(-a, b) for a, b in q[::-1] if a > 1e-4]
def jala():
    """Lembar jala heksagon datar atas: jarak kolom 27,5 mm, baris 39 mm (F1), tiap palang mendatar punya balok timbul."""
    T = Tp(GU, 'F7'); lk = LPK if LPK[0, 2] > LPK[-1, 2] else LPK[::-1]; tepi = _pen([(0, GR[-1, 2]-.004)]+_xz(GR[::-1][1:]*[1, 1, 1]+[0, 0, -.004])+[(p[0]+.006, p[2]) for p in lk[::-1][1:]]+[(0.40, .752), (.33, .742), (.25, .728), (.10, .718), (0, .716)]); tepi = tepi if _luas(tepi) > 0 else tepi[::-1]
    R = .0196; hx = [(R*math.cos(math.radians(60*k)), R*.93*math.sin(math.radians(60*k))) for k in range(6)]; dalam = np.array(_geser(tepi, .007)); H, BL = [], []
    for i in range(-18, 19):
        for j in range(-6, 8):
            c = np.array([i*.0275, .618+j*.039+(i % 2)*.0195]); h = c+np.array(hx); ok = _dalam(h, [dalam])
            if ok.all() and not (abs(c[0]) < .082 and abs(c[1]-.669) < .076): H.append([tuple(p) for p in bulat([tuple(p) for p in h], .0022, 3)])
            b = c+[0, .0195]
            if _dalam(np.array([b+[-.016, .006], b+[.016, .006], b+[.016, -.006], b+[-.016, -.006]]), [dalam]).all() and not (abs(b[0]) < .094 and abs(b[1]-.669) < .084): BL.append(b)
    cetak('Gril_Jala', T, tepi, 'Hitam_Kilap', -.034, -.012, lubang=H, rt=.0022, h=.03, **KC); cetak('Gril_Latar', T, tepi, 'Gelap', -.052, -.046, h=.05, rt=.0005, **KC)
    bm = bmesh.new(); X = lambda a, b, n=0.: Vector((a, b, n))
    for c in BL:
        w, t = .0125, .0040; q = [T.W([(c[0]+a, c[1]+b, n)])[0] for a, b, n in ((-w, -t, -.016), (w, -t, -.016), (w, t, -.016), (-w, t, -.016), (-w+.002, -t+.0012, -.0035), (w-.002, -t+.0012, -.0035), (w-.002, t-.0014, -.0080), (-w+.002, t-.0014, -.0080))]; v = [bm.verts.new(p) for p in q]; [bm.faces.new([v[k] for k in f]) for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Gril_Balok', bm, 'Plastik_Gril', sharp_angle=20)
def krom():
    T = Tp(GU, 'F7'); kf = [(p[0], p[2]-.0035) for p in _kf[_kf[:, 0].argsort()]]; bw = T.px('577,604 640,604 700,599 750,592 800,585 820,581 836,571 850,560 868,546 874,528', 0)
    q = _pen([(0, kf[0][1])]+kf[1:]+[(a, b) for a, b in bw[::-1][:-1]]+[(0, bw[0][1])]); cetak('Gril_Pita_Hitam', T, q, 'Hitam_Kilap', -.040, -.0185, rt=.0025, h=.03, **KC)
    k = dict(rt=.0022, sr=.0015, h=.02); f = lambda uv, m=40: halusi(np.array([(*q, 0) for q in T.px(uv)]), m)[:, :2]; at_ = f('641,590 700,585.5 750,578.5 788,572 812,562.5 836,547 852,540 870,531.5'); lp = f('641,607.5 700,603 750,598 788,593 808,588.5 828,579 846,569 862,560.5'); u = np.linspace(0, 1, 40); na = np.interp(u, [0, .55, .75, 1], [-.021, -.021, -.012, -.007]); g = lambda q, n: T.P(np.c_[q, n]); mx = lambda t: at_*(1-t)+lp*t
    loft('Gril_Krom_Atas', [g(at_+[0, .002], na-.012), g(at_, na), g(mx(.03), na+.0010), g(mx(.55), na*.42+.0022), g(mx(.90), np.full(40, .0030)), g(mx(1.0), np.full(40, .0024)), g(mx(1.03), np.full(40, -.0030))], 'Krom_Gelap', cermin=True, sudut=40)
    cetak('Gril_Krom_Bawah', T, '642,608 700,604 750,599 790,593.5 806,590 826,581.5 845,570.5 861.5,562 859,571 845,579 828,589 806,599.5 790,604.5 750,611 700,616 643,619.5', 'Krom', -.030, -.0005, **k)
    # bingkai hitam antara gril dan lampu, mengikuti tepi lampu
    lk = LPK if LPK[0, 2] > LPK[-1, 2] else LPK[::-1]; L = np.vstack([lk[0]+[.0, 0, .004], lk]); loft('Gril_Bingkai_Lampu', [L+[.0035, .030, 0], L+[.0030, .002, 0], L+[-.001, -.0015, 0], L+[-.008, -.0020, 0], L+[-.013, .003, 0], L+[-.014, .034, 0]], 'Plastik_Halus', cermin=True, sudut=45)
def lambang():
    """Lambang H: cincin trapesium membulat berundak, H bersayap menyatu ke cincin."""
    T = Tp(GU, 'F7', n=0.); U = lambda s, n: _utuh(T, s, n); sm = lambda q: bulat(q, .010, 5)
    a = '578.5,587 606,588.5 622,594 633,604 637.5,616 637,641 631,664 622,677 606,683 578.5,685'; b = '578.5,601 606,602 618,606 624.5,614 625.5,628 622.5,652 616.5,667 607,674.5 595,677 578.5,677.5'
    L0, L1 = sm(U(a, .018)), sm(U(b, .022)); c = np.array([0, np.mean([p[1] for p in L0])]); sk = lambda L, k: [tuple((np.array(p)-c)*k+c) for p in L]
    cetak('Lambang_Rumah', T, sk(L0, 1.02), 'Krom_Gelap', -.03, .008, rt=.005, h=.012, **KC); cetak('Lambang_Alas', T, sk(L0, .97), 'Hitam_Kilap', .0, .0125, rt=.001, h=.02, **KC); cetak('Lambang_Cincin_Luar', T, sk(L0, .995), 'Krom', .006, .0185, rt=.0045, lubang=[sk(L0, .90)], h=.012, **KC); cetak('Lambang_Cincin', T, sk(L1, 1.0), 'Krom', .008, .0215, rt=.0026, lubang=[sk(L1, .925)], h=.012, **KC)
    H = U('578.5,652.5 569.5,651.5 565,647 562.5,640 556.5,608.5 547.5,608.5 549,635 554,675 564.5,675 567,665 571.5,659.6 578.5,658.8', .020); H = H if _luas(H) > 0 else H[::-1]; cetak('Lambang_H', T, H, 'Krom', .010, .0230, rt=.0028, h=.02, **KC)
_HR = [('0,46 15,0 93,0 105,8 97,22 83,28 87,46 65,46 60,28 33,28 25,46', ['37,10 77,10 77,16 33,18']), ('130,0 213,0 210,10 145,10 143,16 195,16 203,24 195,46 110,46 115,35 173,35 177,28 127,28 117,20', [])]
def emblem_rs(nama, X, lebar):
    """Emblem RS miring merah berbingkai krom; X(a,b,n), a ke kanan pembaca."""
    k = lebar/213
    for i, (L, hb) in enumerate(_HR):
        f = lambda s: [((x-106.5)*k, (23-y)*k) for x, y in r(s)]; q = f(L); q = q if _luas(q) > 0 else q[::-1]; hh = [f(h) for h in hb]; hh = [h if _luas(h) > 0 else h[::-1] for h in hh]; t = lebar*.012
        for nm, d, z0, z1, m in (('Krom', -t, -.002, .0022, 'Krom'), ('Merah', t*.55, .0, .0030, 'Merah_Emblem')):
            bm = bmesh.new(); cor(bm, X, bulat(_geser(q, d), t*1.2, 3), [_geser(h, -d if d < 0 else -t*.4) if 0 else h for h in hh], z0, z1, 0, .0005); new_obj(f'{nama}_{nm}_{"RS"[i]}', bm, m, sharp_angle=35)
def rs():
    T = Tp(GU, 'F7'); a0, a1 = -.2345, -.3400; cx, cz = -.2885, .5375
    # kiri mobil = kanan pembaca dari depan: a pembaca = -x
    emblem_rs('Emblem_RS_Depan', lambda a, b, n: Vector(T.W([(cx-a, cz+b*1.05, n+.002)])[0]), .118); cetak('Emblem_RS_Alas', T, [(cx-.056, cz-.017), (cx+.056, cz-.017), (cx+.052, cz+.017), (cx-.060, cz+.017)], 'Hitam_Kilap', -.020, -.0002, rt=.001, sr=.004, h=.03, **KC)
GL = Medan('D', P((0, -.716, .40), (.2, -.712, .40), (.40, -.706, .42), (0, -.708, .30), (.2, -.704, .30), (.40, -.690, .32), (0, -.690, .235), (.2, -.688, .235), (.42, -.672, .235)), halus=1e-5)
def pelat_nomor(nm, X, a, b, teks='BRIO RS', lebar=None):
    from .bidang import duri
    duri('Pelat_'+nm, X, [(-a, -b), (a, -b), (a, b), (-a, b)], 'Pelat_Putih', -.004, .0004, .0004, sr=.009); L = lambda k: bulat([(-a+k, -b+k), (a-k, -b+k), (a-k, b-k), (-a+k, b-k)], .008-k); duri('Pelat_Bingkai_'+nm, X, L(.0005), 'Pelat_Putih', .0002, .0016, .0005, [L(.0035)])
    teks3d('Pelat_Huruf_'+nm, teks, lambda u, v, n: X(u, v, .0004+n), lebar or a*2*.80, 'Huruf', tebal=.0008, font='C:/Windows/Fonts/ariblk.ttf')
def bawah():
    """Bukaan bawah hitam berbilah mendatar, bibir plastik abu, pelat nomor."""
    T = Tp(GL, 'F3'); q = _pen([(0, .392), (.26, .398), (.40, .418), (.455, .425), (.445, .33), (.415, .325), (.465, .275), (.505, .235), (.49, .205), (0, .20)]); cetak('Bukaan_Latar', T, q, 'Gelap', -.085, -.075, h=.05, rt=.001, **KC)
    for i, (z, w, n, h) in enumerate(((.366, .40, -.018, .010), (.343, .405, -.026, .0065), (.318, .43, -.006, .013), (.292, .43, -.030, .0065), (.268, .455, -.022, .0085))): cetak(f'Bukaan_Bilah_{i+1}', T, [(x, z-h/2+.018*(abs(x)/.45)**3) for x in np.linspace(-w, w, 13)]+[(x, z+h/2+.018*(abs(x)/.45)**3) for x in np.linspace(w, -w, 13)], 'Plastik_Gril' if i != 2 else 'Plastik_Halus', -.070, n, rt=.002, h=.04, **KC)
    for i, x in enumerate((.06, .18, .30, .39)): cetak(f'Bukaan_Tiang_{i+1}', T, [(x-.003, .222), (x+.003, .222), (x+.003, .385), (x-.003, .385)], 'Plastik', -.075, -.036, rt=.001, ab=True)
    # bibir: muka atas miring abu-abu, muka depan membulat, lalu masuk ke kolong
    x = np.linspace(-1, 1, 61); a = np.abs(x); X = x*.530; f = lambda v: np.interp(np.abs(X), [0, .20, .33, .42, .48, .53], v); s = lambda v: halusi(np.c_[X, f(v), 0*X], 61)[:, 1]
    B_ = [(f([-.650, -.648, -.640, -.622, -.600, -.570]), f([.252, .252, .252, .250, .243, .222])), (f([-.676, -.673, -.664, -.645, -.617, -.580]), f([.249, .249, .250, .250, .240, .219])), (f([-.704, -.700, -.688, -.664, -.630, -.588]), f([.240, .240, .240, .237, .226, .208])), (f([-.708, -.704, -.692, -.667, -.633, -.590]), f([.232, .232, .231, .227, .216, .200])), (f([-.703, -.699, -.687, -.662, -.628, -.586]), f([.216, .216, .215, .211, .203, .192])), (f([-.680, -.676, -.664, -.640, -.608, -.572]), f([.196, .196, .195, .193, .190, .186])), (f([-.600, -.600, -.592, -.575, -.555, -.53]), f([.178, .178, .178, .178, .178, .178])), (f([-.44, -.44, -.44, -.44, -.44, -.44]), f([.174, .174, .174, .174, .174, .174]))]
    loft('Bibir_Depan', [np.c_[X, u, v] for u, v in B_], 'Plastik', sudut=40, tebal=.0025)
    X_ = lambda a, b, n: Vector((-a, HALF_WB+.742+n+b*.05, .383+b)); pelat_nomor('Depan', X_, .225, .064); from .bidang import duri; duri('Pelat_Dudukan_Depan', X_, [(-.20, -.055), (.20, -.055), (.20, .055), (-.20, .055)], 'Plastik', -.060, -.004, .002, sr=.01)
    for t, x in (('R', .14), ('L', -.14)): benda_putar('Pelat_Baut_Depan_'+t, (x, -.7450, .428), (0, -1, .05), [(0, .0062), (.0018, .0060), (.0030, .0045), (.0034, .0003)], 'Krom_Satin', 14, cermin=False)
_n = np.array([.70, -.72, .02]); _n /= np.linalg.norm(_n)
_ab = np.vstack([FA, FC[1:]]); _ab = _ab[_ab[:, 0] > .375]
MF = Miring(_n, np.vstack([FA[::3]-_n*.012, _ab[30:][::4]-_n*.010, FB[::4]-_n*.012, P((.60, -.600, .40), (.68, -.545, .40), (.50, -.665, .385))-_n*.022]), halus=1e-5)
def sekat():
    """Sekat angin hitam di bawah bumper, di depan ban (F9)."""
    x = np.linspace(0, 1, 9); R = []
    for z, sm, sl in ((.250, -.400, -.390), (.205, -.405, -.395), (.165, -.408, -.398), (.112, -.412, -.402), (.103, -.418, -.408)): R.append(np.c_[.56+x*.225, sm-.055*np.sin(np.pi*x)**.8*(1-.15*(.205-z)/.1)+(sl-sm)*x, np.full(9, z)+.012*(1-x)*((.205-z)/.1)])
    loft('Sekat_Angin_Depan', R, 'Plastik', cermin=True, sudut=40, tebal=.005)
def kabut():
    """Ceruk lampu kabut hitam doff: tajuk segitiga, palang mendatar dengan tepi terang, lampu kabut LED bulat."""
    T = Tp(MF, 'F3'); L = np.vstack([FA, FC[1:][FC[1:, 0] > .392], [(.392, -.722, .400)], FB[::-1]]); L = [tuple(p) for p in MF.ke(L)]; L = L if _luas(L) > 0 else L[::-1]; c = lambda n, uv, m, a, b, **k: cetak('Kabut_'+n, T, uv, m, a, b, h=.02, **k)
    lp = T.px('1211,1108')[0]; ro = .0285; c('Ceruk', _geser(L, -.006), 'Plastik', -.030, 0, rt=.0005, ab=True, lubang=[lingkar(*lp, ro+.004, 28)])
    c('Palang', '884,1103 1000,1096 1100,1089 1196,1083 1232,1083 1243,1090 1240,1101 1232,1124 1222,1139 1200,1143 1100,1147 1000,1151 896,1154', 'Plastik_Halus', -.02, .0125, rt=.004, sr=.003, lubang=['1211,1108']) if 0 else None
    q = T.px('884,1104.5 1000,1096.5 1100,1089.5 1190,1083.5 1230,1083.5 1240,1091 1236,1108 1229,1128 1220,1138.5 1200,1142 1100,1146.5 1000,1150.5 896,1153.5'); q = bulat(q, .004); c('Palang', q, 'Plastik_Halus', -.02, .0100, rt=.0035, ab=True, lubang=[lingkar(*lp, ro+.0012, 28)]); lis('Kabut_Garis_Atas', T, '886,1103.5 1000,1095.5 1100,1088.5 1190,1082.5 1228,1082.5', .0035, 'Krom_Satin', -.01, .0108, rt=.0010); lis('Kabut_Alur_Bawah', T, '900,1146 1000,1143 1100,1139.5 1195,1135', .0022, 'Gelap', .0, .0104, rt=.0002)
    p = MF.X([lp], .004)[0]; d = np.array([.30, -.95, .02]); d /= np.linalg.norm(d); P_ = lambda n, pr, m, **k: benda_putar('Kabut_Lampu_'+n, p, d, pr, m, 40, **k)
    P_('Cincin', [(-.030, ro+.001), (.0075, ro), (.0092, ro-.0015), (.0088, ro-.0038), (.002, ro-.0050), (-.020, ro-.006)], 'Hitam_Kilap', tutup=False); P_('Mangkuk', [(.003, ro-.0052), (-.006, ro-.0075), (-.016, .012), (-.020, .0004)], 'Reflektor', tutup=False); P_('LED', [(-.018, .0065), (-.011, .0062), (-.0095, .0045), (-.009, .0004)], 'LED'); P_('Lensa', [(.0030, ro-.0046), (.0052, ro-.0075), (.0070, .012), (.0076, .0004)], 'Lensa', tutup=False)
    for k in range(6): t = k/6*math.tau; u = np.cross(d, [0, 0, 1.]); u /= np.linalg.norm(u); v = np.cross(u, d); o = p+(u*math.cos(t)+v*math.sin(t))*.0145-d*.010; benda_putar(f'Kabut_Lampu_Faset_{k+1}', o, d, [(-.004, .0050), (.004, .0046), (.0055, .0004)], 'Krom', 6)
def derek():
    """Tutup kait derek di sisi kiri mobil (F3, F7)."""
    from .muka import MU; from .dasar import satu_sisi
    T = Tp(MU, 'F3'); L = bulat(T.px('961,1043 963,1036 980,1021 1000,1018 1020,1016.5 1025,1021 1026,1046 1012,1061 1000,1066 968,1069.5 961.5,1062'), .004); satu_sisi(cetak('Tutup_Derek_Celah', T, L, 'Gelap', -.004, .0002, rt=.0001, ab=True, h=.01), -1); satu_sisi(cetak('Tutup_Derek', T, _geser(L if _luas(L) > 0 else L[::-1], .0011), 'Cat', -.004, .0008, rt=.0006, ab=True, h=.01), -1)
def latar():
    """Lembar gelap di belakang gril dan bukaan bawah supaya tidak tembus cahaya."""
    x = np.linspace(-.60, .60, 25); loft('Latar_Depan', [np.c_[x, -.655+.38*x**2+d, np.full(25, z)] for z, d in ((.215, .03), (.30, .0), (.55, .0), (.70, .0), (.755, .0), (.768, .05))], 'Gelap', sudut=40, tebal=.002)
def semua(): latar(); sekat(); jala(); krom(); lambang(); rs(); bawah(); kabut(); derek()

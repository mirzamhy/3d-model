"""Konsol tengah HR-V RS: terowongan hitam mengilap berpipi kulit jahitan merah, tuas eCVT berbalut kulit, alas pengisi nirkabel, tempat gelas, deret sakelar (mode berkendara, HDC, rem parkir listrik, BRAKE HOLD), kotak sandaran tangan.
Titik (x,s,z) dari tiga foto K0, K1, K2; konsol condong ke pengemudi, sumbunya x = +.035...+.040."""
import math
import bmesh, numpy as np
from .ruang import *
from .kolong import kotak
from .bantu import cor
from .dasbor import ikon
XC = lambda s: float(np.interp(s, (.58, .90), (.034, .041)))
ZG = lambda s: float(np.interp(s, (.55, .62, .70, .834, .885), (.676, .668, .656, .6335, .626)))          # muka hitam mengilap
WG = lambda s: float(np.interp(s, (.55, .62, .70, .80, .885), (.130, .122, .108, .091, .079)))         # setengah lebar muka
ZR = lambda s: float(np.interp(s, (.55, .62, .70, .80, .896), (.742, .728, .712, .682, .645)))         # punggung pipi kulit
def P_(sx, a, s, z): return (XC(s)+sx*a, s, z)
FF = np.linspace(0, math.tau, 64, endpoint=False)
X_ = lambda a, b, h: B(a, b, ZG(b)+h)
GR = [(-.0065, .836), (.0515, .836), (.0565, .712), (-.0085, .716)]          # bingkai alur tuas
def terowongan():
    S = np.r_[np.linspace(.552, .87, 26), .880, .886, .889]
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        R = []; J = []; N = []
        for s in S:
            e = float(mulus((s-.868)/.021)); w = WG(s); z = ZR(s)-.012*e; d = interp(s, (.60, .89), (.0190, .0145)); L = w+d; m = interp(s, (.62, .86), (1., .15)); g = [(w-.001, ZG(s)-.006), (w+.0010, ZG(s)+.004), (w+d*.16, z-.008), (w+d*.34, z-.0015), (w+d*.55, z), (w+d*.78, z-.0035), (w+d*.94, z-.011), (L, z-.024), (L+.0012, .610), (L-.004*m, .560), (L-.012*m, .46), (L-.014*m, .238)]; ze = 1-float(mulus((s-.880)/.009)); R.append([P_(sx, a, s, b if b < .603 else .603+(b-.603)*ze) for a, b in g])
            J.append(P_(sx, L+.0004, s, z-.0165)); N.append((sx*.95, 0, .25))
        loft(f'Konsol_Pipi_{t}', R, 'Kulit', uv=20., sudut=60); jahit(f'Konsol_Pipi_Jahitan_{t}', J[2:-3], N[2:-3], 'Jahitan_Merah', w=.0011, p=.0046, jarak=.0066, t=.0008)
    # muka hitam mengilap berlubang alur tuas, bibir tepi terangkat, dinding belakang mengilap
    S = np.linspace(.692, .878, 16); lu = [(XC(s)-WG(s), s) for s in S]+[(XC(s)+WG(s), s) for s in S[::-1]]; g = bulat(GR, .010, 6); bm = bmesh.new(); cor(bm, X_, lu, [g], -.006, 0., 0., .0008, kisi=.012); new_obj('Konsol_Muka', bm, 'Hitam_Kilap', sharp_angle=40)
    loft('Konsol_Muka_Belakang', [[(XC(.88)+u*(WG(.885)+.001), s, z) for u in np.linspace(-1, 1, 15)] for s, z in ((.877, ZG(.877)), (.8835, ZG(.8835)-.0010), (.8875, ZG(.8875)-.005), (.8890, .610), (.8895, .585))], 'Hitam_Kilap', sudut=50)
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')): strip(f'Konsol_Bibir_{t}', [(XC(s)+sx*(WG(s)-.004), s, ZG(s)-.0008) for s in np.linspace(.56, .876, 30)], .0075, .0052, 'Hitam_Kilap', (0, .15, 1))
    strip('Konsol_Bibir_Belakang', [(XC(.874)+u*(WG(.874)-.004), .8735+.003*u*u, ZG(.874)-.0008) for u in np.linspace(-1, 1, 20)], .0075, .0040, 'Hitam_Kilap', (0, .15, 1))
    lm = [(a+(a-.0225)*.075, b+(b-.775)*.04) for a, b in GR]; duri('Tuas_Bingkai', X_, bulat(lm, .012, 6), 'Krom_Satin', -.002, .0042, .0016, [g], sudut=60)
def tuas():
    """Kaus tuas kulit dengan dua jalur jahitan merah, kerah krom, kenop kulit condong ke depan."""
    c0 = np.array([.0215, .774]); g = np.array(contoh2(np.array(bulat(GR, .010, 6)+[bulat(GR, .010, 6)[0]]), 49)[:-1]); A = np.arctan2(g[:, 1]-c0[1], g[:, 0]-c0[0]); A = np.arctan2(g[:, 1]-.774, g[:, 0]-.0215); R = [[(a, b, ZG(b)-.001) for a, b in g], [(c0[0]+(a-c0[0])*.93, c0[1]+(b-c0[1])*.95, ZG(b)-.008) for a, b in g]]
    for t, cx, cs, rx, rs, z in ((.0, .0215, .770, .0235, .040, .641), (.12, .0213, .760, .0205, .031, .651), (.35, .0210, .745, .0185, .0245, .668), (.62, .0207, .733, .0168, .0205, .684), (.85, .0204, .7255, .0150, .0170, .696), (1., .0202, .7235, .0140, .0150, .7005)):
        R.append([(cx+rx*np.sign(math.cos(f))*abs(math.cos(f))**.8*(1+.03*math.sin(7*f+9*t)*(1-t)), cs+rs*np.sign(math.sin(f))*abs(math.sin(f))**.8, z+.0015*math.sin(5*f+4*t)*(1-t)) for f in A])
    R = np.array(R); D = np.stack([halusi(R[1:, j], 26) for j in range(R.shape[1])], 1); loft('Tuas_Kaus', [R[0]]+list(D), 'Kulit', tutup=True, uv=26., sudut=70)
    for i, d in enumerate((-.20, .20)):          # jahitan di punggung kaus (sisi penumpang belakang)
        k = int(np.argmin(np.abs(((A-(math.pi/2+d)+math.pi) % math.tau)-math.pi))); Q = D[3:, k]; n = Q-np.c_[np.interp(Q[:, 2], (.641, .70), (.0215, .0202)), np.interp(Q[:, 2], (.641, .70), (.770, .7235)), Q[:, 2]]; n = n/np.linalg.norm(n, axis=1)[:, None]+[0, 0, .5]; jahit(f'Tuas_Kaus_Jahitan_{i+1}', Q+n*.0003, n/np.linalg.norm(n, axis=1)[:, None], 'Jahitan_Merah', w=.0012, p=.0042, jarak=.0060, t=.0009)
    o = np.array([.0202, .7232, .698]); ax = np.array([.0, .05, 1.]); ax /= np.linalg.norm(ax); u = np.array([1., 0, 0]); v = np.cross(ax, u); v = v if v[1] > 0 else -v; C = lambda t, w, l, k=.8, m=0., dx=0.: [o+ax*t+v*m+u*(w*np.sign(math.cos(f))*abs(math.cos(f))**k+dx)+v*l*np.sign(math.sin(f))*abs(math.sin(f))**k for f in FF]
    loft('Tuas_Kerah', [C(0, .0136, .0140), C(.0008, .0146, .0150), C(.0155, .0146, .0150), C(.0163, .0140, .0144), C(.0170, .0146, .0150), C(.0178, .0150, .0154), C(.045, .0150, .0150)], 'Krom_Satin', tutup=True, sudut=40)
    H = lambda L, m: np.stack([halusi(np.array([C(*p) for p in L])[:, j], m) for j in range(len(FF))], 1)
    loft('Tuas_Kenop', H([(.027, .0170, .0125, .7, -.0060), (.034, .0190, .0165, .7, -.0085), (.046, .0205, .0225, .7, -.0130), (.058, .0212, .0275, .68, -.0165), (.070, .0214, .0300, .68, -.0185), (.079, .0205, .0295, .70, -.0190), (.0855, .0175, .0255, .75, -.0190), (.0890, .0115, .0175, .85, -.0190), (.0897, .0004, .0004, 1., -.0190)], 44), 'Kulit', tutup=True, uv=24., sudut=70, ujung=(True, False))
    # sisi kenop: panel halus dengan alur; bilah krom satin di belakang; tombol pelepas di depan
    strip('Tuas_Bilah', [o+ax*t+v*(.0112-.0012*((t-.040)/.02)**2) for t in np.linspace(.020, .0600, 12)], .0165, .0030, 'Krom_Satin', v)
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')): Q = halusi(np.array([o+ax*a+v*b+u*sx*c for a, b, c in ((.030, .004, .0172), (.046, .0065, .0205), (.064, .0085, .0212), (.078, .0060, .0205), (.0855, -.001, .0165))]), 30); strip(f'Tuas_Kenop_Alur_{t}', Q, .0012, .0005, 'Garis_Gelap', u*sx)
    duri('Tuas_Tombol', lambda a, c, h: B(*(o+ax*(.066+c)+v*(-.0468-h)+u*a)), bulat([(-.009, -.012), (.009, -.012), (.009, .012), (-.009, .012)], .004), 'Plastik_Tombol', -.006, .0022, .0014)
    # huruf R N D B dan lampu P di kanan
    q = di_z('K0', '1398,1398 1398,1437', .642); s0, s1 = q[:, 1]; print('huruf gigi s', np.round(q, 3).tolist()); pi = (s1-s0)/2; kartu('Tuas_Huruf', lambda a, b, h: B(.0675+a, (s0+1.5*pi)-b, ZG((s0+1.5*pi)-b)+.0006+h), -pi*.50, pi*.50, -pi*2, pi*2, 'Gigi'); duri('Tuas_Huruf_Alur', X_, bulat([(.0590, s0-.045), (.0790, s0-.045), (.0770, s0+pi*3.7), (.0590, s0+pi*3.7)], .004), 'Gelap_Halus', -.001, .0003, .0002)
    duri('Tuas_Lampu_P', X_, lingkar(.0615, .727, .0017, 16), 'Lampu_Ambar', -.001, .0008, .0003)
def alas():
    """Alas pengisi daya nirkabel di depan tuas, bersekat bilah mengilap, label kuning."""
    a, b = .553, .686; S = np.linspace(a, b-.004, 12); L = [(XC(s)-WG(s)+.010, s) for s in S]+[(XC(s)+WG(s)-.010, s) for s in S[::-1]]; duri('Alas_Nirkabel', X_, bulat(L, .010, 5), 'Karet', -.012, -.0040, .001); loft('Alas_Dinding', [[(x, s, ZG(s)+h) for x, s in bulat(L, .010, 5)] for h in (.0002, -.0060)], 'Hitam_Kilap', tutup=True)
    strip('Alas_Sekat', [(XC(.69)+u*(WG(.69)-.006), .689, ZG(.689)-.001) for u in np.linspace(-1, 1, 12)], .0090, .0042, 'Hitam_Kilap', (0, .15, 1)); strip('Alas_Sekat_Krom', [(XC(.69)+u*(WG(.69)-.012), .6935, ZG(.689)+.0024) for u in np.linspace(-1, 1, 12)], .0018, .0008, 'Krom_Satin', (0, .15, 1))
    K = lambda x, y, h: B(x, .640-y, ZG(.640-y)-.0036+h); u = 10; ui, vi = (u % 4)/4, 1-(u//4+1)/4; kartu('Alas_Ikon', lambda x, y, h: K(x+.066, y, h), -.013, .013, -.013, .013, 'Ikon_Umum', (ui, vi, ui+.25, vi+.25)); duri('Alas_Label', lambda x, y, h: K(x+.066, y-.031, h), bulat([(-.026, -.0065), (.026, -.0065), (.026, .0065), (-.026, .0065)], .0015), 'Label_Kuning', -.0006, .0002, .0001)
    for i in range(3): strip(f'Alas_Label_Garis_{i+1}', [K(-.0+.066-.021, -.031+.0032-.0032*i, .0004), K(.066+.012-.006*i, -.031+.0032-.0032*i, .0004)] if False else [(.045, .640+.031-.0032+.0032*i, ZG(.671)-.0033), (.078-.006*i, .640+.031-.0032+.0032*i, ZG(.671)-.0033)], .0011, .0002, 'Garis_Gelap', (0, .15, 1))
    strip('Alas_Penahan', [(.004, .600, ZG(.60)-.004), (.004, .665, ZG(.665)-.004)], .0030, .0030, 'Perak_Gelap', (0, .15, 1)); duri('Alas_Lampu', X_, lingkar(.108, .672, .0014, 14), 'Lampu_Hijau', -.006, -.0030, .0003)
ZB = lambda s: float(np.interp(s, (.88, .90, 1.06, 1.10, 1.145, 1.20), (.6055, .6060, .6060, .6100, .622, .628)))          # muka belakang berbintik
XB = lambda a, b, h: B(a, b, ZB(b)+h)
KP = [(-.0335, .8985), (.0480, .8950), (.0560, 1.030), (.0560, 1.120), (.0350, 1.141), (-.0180, 1.141), (-.0335, 1.120)]
PS = [(.0660, .8965), (.1140, .8965), (.1165, 1.0560), (.0725, 1.0560)]
def belakang():
    XO = lambda s: (-.0475-.002*mulus((s-.88)/.2), .1335+.004*mulus((s-.88)/.2)); S = np.r_[.8795, .8815, .885, np.linspace(.89, 1.20, 20)]
    for i, t, sx in ((0, 'Kiri', -1), (1, 'Kanan', 1)):
        R = []
        for s in S: x = XO(s)[i]; z = ZB(s)-.010*(1-float(mulus((s-.8795)/.006))); R.append([(x-sx*.0100, s, z), (x-sx*.0035, s, z-.0012), (x, s, z-.0065), (x+sx*.0015, s, z-.020), (x+sx*.0030, s, z-.055), (x+sx*.0060, s, .46), (x+sx*.0100, s, .238)])
        loft(f'Konsol_Belakang_Sisi_{t}', R, 'Dasbor', uv=14., sudut=60); strip(f'Konsol_Belakang_Garis_{t}', [(XO(s)[i]+sx*.0024, s, ZB(s)-.0405) for s in S[3:]], .0014, .0004, 'Garis_Gelap', (sx, 0, .1))
    lu = [(XO(s)[0]+.0100, s) for s in S[2:]]+[(XO(s)[1]-.0100, s) for s in S[2:][::-1]]; kp, ps = bulat(KP, .016, 7), bulat(PS, .006, 5); bm = bmesh.new(); cor(bm, XB, lu, [kp, ps], -.006, 0., 0., .0030, kisi=.012); new_obj('Konsol_Belakang_Muka', bm, 'Dasbor', sharp_angle=50, box_uv_scale=14.)
    # ceruk gelas ganda: dinding, dasar, sirip penahan
    c = np.mean(kp, 0); f = lambda k, h: [(c[0]+(a-c[0])*k, c[1]+(b-c[1])*k, ZB(b)+h if h > -.02 else .606+h) for a, b in kp]; loft('Gelas_Dinding', [f(1., -.002), f(.985, -.012), f(.95, -.066), f(.90, -.0720), f(.004, -.0725)], 'Gelap_Halus', tutup=True, sudut=45)
    strip('Gelas_Tingkat', [np.array(p)*[1, 1, 1] for p in f(.968, -.040)], .0016, .0007, 'Plastik', (0, 0, 1), tutup=True)
    f_ = [tuple(v[:2]) for v in di_z('K2', [(300+x*.5333, 600+y*.5333) for x, y in ((335, 1035), (375, 1012), (500, 992), (588, 940), (598, 982), (560, 1010), (500, 1042), (350, 1042))], .598)]; f_ = [(max(a, -.0345), b) for a, b in f_]; print('sekat gelas', np.round(f_, 3).tolist()); duri('Gelas_Sekat', lambda a, b, h: B(a, b, .598+h), bulat(f_, .004, 4), 'Dasbor', -.012, 0., .003, box=14.); c1 = np.mean(f_, 0); loft('Gelas_Sekat_Kaki', [[(c1[0]+a, c1[1]+.004+b, z) for a, b in bulat([(-.018, -.006), (.018, -.006), (.018, .006), (-.018, .006)], .003)] for z in (.588, .535)], 'Plastik', tutup=True)
    for i, (x, s, sg) in enumerate(((-.0325, .955, 1), (-.0325, 1.080, 1), (.0540, .960, -1), (.0545, 1.080, -1))): duri(f'Gelas_Sirip_{i+1}', lambda a, b, h, x=x, s=s, sg=sg: B(x+sg*h, s+a, .575+b), bulat([(-.0085, -.028), (.0085, -.028), (.0085, .010), (-.0085, .010)], .003), 'Karet', -.004, .0100, .004)
    # deret sakelar
    q = np.array(ps); loft('Sakelar_Dinding', [[(a, b, ZB(b)+h) for a, b in ps] for h in (-.002, -.0075)], 'Plastik_Halus', tutup=True); duri('Sakelar_Alas', XB, ps, 'Hitam_Kilap', -.010, -.0060, .0003)
    x0 = lambda s: interp(s, (.8965, 1.056), (.0672, .0737)); x1 = lambda s: interp(s, (.8965, 1.056), (.1128, .1153)); kk = lambda a, b: [(x0(a), a), (x1(a), a), (x1(b), b), (x0(b), b)]
    def ik(n, s, uk, i, h=.0002): u, v = (i % 4)/4, 1-(i//4+1)/4; xm = (x0(s)+x1(s))/2; kartu(n, lambda a, b, d: B(xm+a, s-b, ZB(s)+h+d), -uk/2, uk/2, -uk/2, uk/2, 'Ikon_Umum', (u, v, u+.25, v+.25))
    for n, a, b, h, mt in (('Mode_Alas', .8985, .9160, -.0030, 'Plastik_Tombol'), ('HDC', .9345, .9610, -.0008, 'Plastik_Tombol'), ('Rem_Parkir', 1.0010, 1.0300, .0010, 'Plastik_Tombol'), ('Brake_Hold', 1.0320, 1.0545, -.0006, 'Plastik_Tombol')): duri(f'Sakelar_{n}', XB, bulat(kk(a, b), .0022, 4), mt, -.008, h, .0014)
    for n, s, h, w in (('Mode', .9235, .0052, .0085), ('Rem_Parkir', .9985, .0036, .0062)): xa, xb = x0(s)+.0008, x1(s)-.0008; loft(f'Sakelar_{n}_Tuas', [[(x, s+a*w/2, ZB(s)+h*b+g) for a, b, g in ((-1.1, -.9, -.002), (-1, .5, 0), (-.5, 1, 0), (.4, .92, 0), (1, .35, 0), (1.1, -.9, -.002))] for x in np.linspace(xa, xb, 8)], 'Krom_Satin', sudut=50, ujung=(True, True))
    ik('Sakelar_Mode_Ikon', .9072, .020, 5, -.0027); ik('Sakelar_HDC_Ikon', .9478, .020, 4, -.0005); ik('Sakelar_Rem_Parkir_Ikon', 1.0195, .017, 6, .0013); ik('Sakelar_Brake_Hold_Ikon', 1.0433, .020, 7, -.0003)
    xm = (x0(1.0065)+x1(1.0065))/2; duri('Sakelar_Rem_Parkir_Lampu', XB, bulat([(xm-.0045, 1.0058), (xm+.0045, 1.0058), (xm+.0045, 1.0076), (xm-.0045, 1.0076)], .0008), 'Lampu_Ambar', 0, .0014, .0002)
def sandaran():
    """Kotak konsol dengan tutup sandaran tangan kulit berjahit merah."""
    xa, xb, sa, sb = -.0530, .1370, 1.150, 1.452; c = ((xa+xb)/2, (sa+sb)/2); lu = lambda d, r=.045: bulat([(xa+d, sa+d), (xb-d, sa+d), (xb-d, sb-d), (xa+d, sb-d)], r-d*.6, 9); zt = lambda s: .686-.10*(s-1.16)*.05; R = []
    for d, z in ((.012, .628), (.004, .630), (.0, .637), (-.002, .652), (.000, .666), (.006, .6765), (.014, .6825), (.030, .6865), (.055, .6880), (.090, .6885)):
        L = lu(d) if d < .06 else [(c[0]+(a-c[0])*.35, c[1]+(b-c[1])*.6) for a, b in lu(.055)]; R.append([(a, b, z) for a, b in L])
    R.append([(c[0], c[1]+(b-c[1])*.4, .6888) for a, b in R[-1] for _ in (0,)] if False else [(c[0]+(a-c[0])*.02, c[1]+(b-c[1])*.5, .6888) for a, b, _ in R[-1]]); loft('Sandaran_Tangan', R, 'Kulit', tutup=True, uv=20., sudut=60, ujung=(True, True))
    L = lu(.0125); L = np.array(L+[L[0]]); L = contoh2(L, 160)[:-1]; m = np.array(c); N = [np.r_[(p-m)/np.linalg.norm(p-m)*.6, .8] for p in L]; jahit('Sandaran_Tangan_Jahitan', [(a, b, .6821) for a, b in L], N, 'Jahitan_Merah', w=.0012, p=.0048, jarak=.0070, t=.0011); strip('Sandaran_Tangan_Kampuh', [(a, b, .6795) for a, b in contoh2(np.array(lu(.0092)+[lu(.0092)[0]]), 120)[:-1]], .0014, .0004, 'Garis_Gelap', [np.r_[(np.array(p)-m)/np.linalg.norm(np.array(p)-m)*.8, .6] for p in contoh2(np.array(lu(.0092)+[lu(.0092)[0]]), 120)[:-1]], tutup=True)
    R = [[(c[0]+(a-c[0])*k, b if b < 1.3 else b+o, z) for a, b in lu(.006, .035)] for k, o, z in ((.985, 0, .630), (.985, 0, .600), (.990, .004, .560), (1.02, .010, .42), (1.05, .014, .238))]; loft('Konsol_Kotak', R, 'Dasbor', tutup=True, uv=14., sudut=60)
def buritan():
    """Sisi belakang kotak konsol menghadap baris kedua: dua kisi angin dan dua soket USB."""
    K = Bid((.042, 1.4615, .520), -3.0); lu = bulat([(-.070, -.075), (.070, -.075), (.072, .070), (-.072, .070)], .014, 6); ls = [bulat([(sx*a, b) for a, b in ((.003, .008), (.060, .008), (.062, .058), (.003, .058))], .006, 4) for sx in (-1, 1)]; duri('Konsol_Buritan', K.X, lu, 'Dasbor_Gelap', -.020, .0040, .003, ls, box=14.)
    for i, sx in enumerate((-1, 1)):
        a, b = sorted((sx*.0035, sx*.0605)); vana(f'Kisi_Belakang_{i+1}', K.X, a, b, .010, .056, 4, 5, dalam=.026); duri(f'Kisi_Belakang_{i+1}_Dasar', K.X, ls[i], 'Gelap', -.030, -.027, .0002); loft(f'Kisi_Belakang_{i+1}_Dinding', [[K.P(*v, h) for v in ls[i]] for h in (.002, -.028)], 'Gelap_Halus', tutup=True); knop(f'Kisi_Belakang_{i+1}_Knob', K.X, sx*.032, .033, .0045, .006, 'Krom_Satin', 24, n0=-.002)
        u = 8; uu, vv = (u % 4)/4, 1-(u//4+1)/4; c = sx*.022; duri(f'USB_Belakang_{i+1}', K.X, bulat([(c-.013, -.040), (c+.013, -.040), (c+.013, -.012), (c-.013, -.012)], .003), 'Plastik_Halus', .002, .0052, .0008); duri(f'USB_Belakang_{i+1}_Lubang', K.X, bulat([(c-.0045, -.0335), (c+.0045, -.0335), (c+.0045, -.0305), (c-.0045, -.0305)], .0014), 'Gelap', .002, .0054, .0001); kartu(f'USB_Belakang_{i+1}_Ikon', K.geser(.0054).X, c-.009, c+.009, -.0295, -.0115, 'Ikon_Umum', (uu, vv, uu+.25, vv+.25))
def semua(): terowongan(); tuas(); alas(); belakang(); sandaran(); buritan()

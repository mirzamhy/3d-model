"""Konsol tengah Pajero Sport: rumah, baki, soket, panel tuas, dial 4WD, rem parkir, tempat gelas, kotak sandaran, bantalan lutut."""
import math
import bmesh, numpy as np
from .ruang import *
from .kolong import kotak
from .dasbor import TG
G_ = 'K_konsol'; K = Bid((0, 1.07, .9155), 78.4, 0., G_); p = lambda s: K.px(uv(s))
def rumah():
    ST = np.linspace(.86, 1.335, 20); zt = lambda s: .9155-(s-1.07)*.2059; R = []
    for s in ST: z = zt(s)-.004-(.034 if s < .922 else 0); w = .100; R.append([(-w-.012, s, .36), (-w-.006, s, z-.10), (-w, s, z-.012), (-w+.006, s, z), (w-.006, s, z), (w, s, z-.012), (w+.006, s, z-.10), (w+.012, s, .36)])
    loft('Konsol_Badan', R, 'Plastik', sudut=35, uv=10.); R = []
    for s in np.linspace(1.30, 1.70, 14): e = max(0, (s-1.62)/.08); z = .885-.02*e; w = .098-.006*e; R.append([(-w-.010, s-.02*e, .36), (-w-.004, s, z-.12), (-w, s, z), (w, s, z), (w+.004, s, z-.12), (w+.010, s-.02*e, .36)])
    loft('Konsol_Belakang_Badan', R, 'Plastik', sudut=35, uv=10., ujung=(False, True))
    # baki kecil beralur karet
    kotak('Baki_Alas', (-.092, .092), (.872, .925), (.905, .910), 'Karet', .002); bm = bmesh.new()
    for x in np.linspace(-.060, .060, 25): pelat(bm, lambda a, b, h: B(a, .898+b, .910+h), [(x-.0012, -.022), (x+.0012, -.022), (x+.0012, .022), (x-.0012, .022)], (), 0, .0016, .0004)
    new_obj('Baki_Alur', bm, 'Karet', sharp_angle=30)
def tumpukan():
    """Bagian bawah tumpukan tengah: tutup kosong, HDMI, soket 12 V."""
    P, N = TG.ke(G_, '585,48'); T = Bid(P[0]+N[0]*.0025, math.degrees(math.asin(N[0][2])), 0., G_); q = lambda s: T.px(uv(s)); L = q('422,14 497,14 497,88 420,88'); duri('Soket_Tutup', T.X, bulat(L, .003), 'Plastik_Halus', -.006, .0014, .0010)
    duri('HDMI_Muka', T.X, bulat(q('510,14 566,14 566,70 510,70'), .003), 'Plastik_Halus', -.006, .0014, .0010); a, b = q('526,44')[0]; duri('HDMI_Lubang', T.X, bulat([(a-.0026, b-.0085), (a+.0026, b-.0060), (a+.0026, b+.0060), (a-.0026, b+.0085)], .001), 'Gelap', .0004, .0018, .0003); c, d = q('526,63')[0]; kartu('HDMI_Ikon', T.geser(.0016).X, a-.013, a+.013, d+.006-.017, d+.006+.017, 'Ikon_HDMI')
    a, b = q('712,44')[0]; duri('Soket_12V_Cincin', T.X, lingkar(a, b, .0165, 48), 'Plastik_Halus', -.006, .0030, .0012, [lingkar(a, b, .0132, 48)]); knop('Soket_12V_Tutup', T.X, a, b, .0128, .0052, 'Hitam_Kilap', 48); knop('Soket_12V_Tengah', T.X, a, b, .0085, .0068, 'Plastik_Halus', 40)
def panel():
    luar = p('450,187 748,190 768,648 430,645'); sekat = p('757,452 440,449'); L = bulat(luar, .003); dalam = p('453,190 745,193 765,645 433,642'); duri('Tuas_Bingkai_Lis', K.X, L, 'Perak', -.006, .0032, .0010, [bulat(dalam, .002)]); y0 = np.array(sekat)[:, 1].mean(); d = np.array(dalam); ix = lambda y, i, j: float(d[i, 0]+(d[j, 0]-d[i, 0])*(y-d[i, 1])/(d[j, 1]-d[i, 1])); xl, xr = ix(y0, 0, 3), ix(y0, 1, 2)
    g = bulat(p('485,204 711,209 722,431 474,430'), .004); duri('Tuas_Bingkai_Tekstur', K.X, [d[0], d[1], (xr, y0), (xl, y0)], 'Bingkai_Tekstur', -.004, .0020, .0006, [g], box=22.); gd = bulat(p('489,208 707,212 718,427 478,426'), .003); duri('Tuas_Lis', K.X, g, 'Krom_Satin', -.004, .0036, .0010, [gd])
    lb = bulat(p('538,214 656,217 666,421 530,419'), .008); duri('Tuas_Alas', K.X, gd, 'Hitam_Kilap', -.004, .0014, .0004, [lb]); loft('Tuas_Lubang', [[K.P(a, b, n) for a, b in lb] for n in (.0012, -.030)], 'Gelap_Halus', tutup=True); duri('Tuas_Dasar', K.X, lb, 'Gelap', -.031, -.029, .0004); duri('Konsol_Alas_Bawah', K.X, [(xl, y0-.0006), (xr, y0-.0006), d[2], d[3]], 'Hitam_Kilap', -.004, .0014, .0005)
    a = np.array(p('685,250 687,290 690,335 692,379')); c = a.mean(0); kartu('Tuas_Huruf', K.geser(.0018).X, c[0]-.0105, c[0]+.0115, c[1]-.0465+.001, c[1]+.0455+.001, 'Gigi')
def tuas():
    """Selubung kulit dan kenop tuas; kenop di titik foto (612,100) setinggi 12 cm di atas panel."""
    a0 = np.array(p('597,320')[0]); alas = np.array(p('545,222 650,222 662,414 536,414')); o = np.array(K.c); top = di_x(G_, '612,185', float(K.P(*a0, 0)[0])+.002)[0]; n = np.array(K.P(0, 0, 1))-np.array(K.P(0, 0, 0)); u = np.array(K.P(1, 0, 0))-o; v = np.array(K.P(0, 1, 0))-o; A = np.array(K.P(*a0, 0)); leher = A+n*.062+v*.030; F = np.linspace(0, math.tau, 48, endpoint=False); R = []
    sq = lambda f, k: (np.sign(math.cos(f))*abs(math.cos(f))**k, np.sign(math.sin(f))*abs(math.sin(f))**k)
    for t, w, l, k in ((0, .0245, .043, .35), (.10, .0215, .039, .45), (.28, .0145, .026, .7), (.48, .0150, .020, .9), (.68, .0190, .022, .95), (.86, .0170, .019, 1), (1, .0130, .0135, 1)): c = A+(leher-A)*np.clip(t*1.05-.05, 0, 1)-n*.006*(t == 0); R.append([c+u*w*sq(f, k)[0]*(1+.03*math.cos(6*f+t*9)*(0 < t < 1))+v*l*sq(f, k)[1] for f in F])
    loft('Tuas_Selubung', halus_cincin(R, 26), 'Kulit', tutup=True, sudut=60, uv=16.); J = [r[36]+(-v)*.0008 for r in halus_cincin(R, 26)]
    for j, x in enumerate((-.0022, .0022)): jahit(f'Tuas_Jahitan_{"ab"[j]}', [q+u*x for q in J], -v+n*.4, 'Jahitan_Gelap', w=.0008)
    ax = (n*.93+v*.36); ax /= np.linalg.norm(ax); ay = np.cross(ax, u); ay = ay if ay@v > 0 else -ay; H = lambda t, w, l, k, m=0: [leher+ax*t+ay*m+u*w*sq(f, k)[0]+ay*l*sq(f, k)[1] for f in F]
    loft('Tuas_Leher', [H(-.004, .0125, .0125, 1), H(.0, .0140, .0140, 1), H(.006, .0140, .0140, 1), H(.008, .0125, .0125, 1), H(.014, .0125, .0125, 1)], 'Krom_Satin', tutup=True, sudut=35)
    P = [(.010, .0130, .0140, .9, 0), (.020, .0170, .0190, .8, 0), (.040, .0215, .0235, .7, .001), (.062, .0245, .0260, .62, .002), (.078, .0250, .0255, .60, .002), (.088, .0240, .0235, .62, .001), (.0945, .0205, .0195, .7, 0), (.0965, .0120, .0120, .8, 0), (.0968, .0005, .0005, 1, 0)]; loft('Tuas_Kenop', halus_cincin([H(*q) for q in P], 40), 'Kulit', tutup=True, sudut=60, uv=16.)
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        Q = [(.016, .0158), (.040, .0208), (.062, .0236), (.078, .0243), (.088, .0232), (.093, .0205)]; pita2(f'Tuas_Bilah_{t}', [leher+ax*a+u*sx*(w*.93)+ay*.0125 for a, w in Q], [leher+ax*a+u*sx*(w*.93)-ay*.0125 for a, w in Q], 'Perak', u*sx, t=.0032, n=30, cembung=.0010, tepi=.002)
    b = leher+ax*.070+u*.0258; duri('Tuas_Tombol', lambda a, c, h: B(*(b+ay*a+ax*c+u*h)), bulat([(-.007, -.012), (.007, -.012), (.007, .012), (-.007, .012)], .003), 'Plastik_Tombol', -.003, .0022, .001)
def halus_cincin(R, n):
    R = np.array(R, float); return np.stack([halusi(R[:, j], n) for j in range(R.shape[1])], 1)
def dial():
    c = np.array(K.px(uv('545,566'))[0]); n = np.array(K.X(0, 0, 1))-np.array(K.X(0, 0, 0)); c[1] -= .001; o = K.X(c[0], c[1], .001); kk = .0335
    knop('Dial_Alas', K.X, c[0], c[1], kk*1.10, .0045, 'Hitam_Kilap', 72); bm = bmesh.new(); putar(bm, o, n, [(.003, kk), (.006, kk*1.005), (.0065, kk*.985), (.0185, kk*.915), (.0195, kk*.93), (.0225, kk*.915), (.0240, kk*.86), (.0238, kk*.80), (.0228, kk*.79)], 96); new_obj('Dial_Cincin', bm, 'Krom_Satin', sharp_angle=35); knop('Dial_Muka', K.X, c[0], c[1], kk*.80, .0240, 'Hitam_Kilap', 72); bm = bmesh.new()
    # pola belah ketupat: enam kelompok
    for g in range(9):
        for i in range(6):
            for j in range(5):
                f = (g*40+(i-2.5)*4.6)*math.pi/180; t = .0076+j*.0024; r0 = kk*(.985-.07*(t-.0065)/.012); q = [K.X(c[0]+(r0+h)*math.cos(f+df), c[1]+(r0+h)*math.sin(f+df), .001+t+dt) for df, dt, h in ((-.032, 0, 0), (0, -.0011, 0), (.032, 0, 0), (0, .0011, 0), (0, 0, .0009))]; V = [bm.verts.new(x) for x in q]; [bm.faces.new((V[a], V[(a+1) % 4], V[4])) for a in range(4)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); ob = new_obj('Dial_Gerigi', bm, 'Krom_Satin', sharp_angle=10); kartu('Dial_Tulisan', K.geser(.0245).X, c[0]-.0285, c[0]+.0285, c[1]-.0285, c[1]+.0285, 'Ikon_4WD')
def tombol():
    for n, s in (('1', '465,458 546,458 546,517 463,517'), ('2', '549,458 630,458 632,517 549,517')): duri(f'Mode_Tombol_{n}', K.X, bulat(p(s), .0016), 'Plastik_Tombol', -.003, .0034, .0009)
    T = K.geser(.0036)
    for n, m, a0, a1, b0, b1 in (('Mode_Ikon_1', '503,478', -43, -17, 5, 23), ('Mode_Ikon_2', '587,478', -9, 10, 5, 23)): c = np.array(T.px(uv(m))[0]); w = (a1-a0)/2e3*1.0; h = (b1-b0)/2e3*1.0; kartu(n, T.X, c[0]-w, c[0]+w, c[1]-h, c[1]+h, 'Ikon_EPB', ((a0+50)/100, (b0+30)/60, (a1+50)/100, (b1+30)/60))
    lu = bulat(p('652,458 731,458 737,596 657,596'), .003); dl = bulat(p('655,462 728,462 733,592 660,592'), .003); duri('Rem_Parkir_Bingkai', K.X, lu, 'Plastik_Halus', -.003, .0036, .0010, [dl]); duri('Rem_Parkir_Dasar', K.X, dl, 'Gelap', -.004, .0004, .0003); w = p('657,512 730,512 732,556 659,556'); y = np.array(w)[:, 1]; bm = bmesh.new(); pelat(bm, lambda a, b, h: K.X(h, a, b), [(y.min(), .0), (y.max(), .0), (y.max(), .0100), (y.max()-.004, .0112), (y.min(), .0052)], (), np.array(w)[[0, 3], 0].mean(), np.array(w)[[1, 2], 0].mean(), .0008); new_obj('Rem_Parkir_Tuas', bm, 'Plastik_Tombol', sharp_angle=30); a, b = p('657,508 730,508'); strip('Rem_Parkir_Lis', [K.P(*a, .0112), K.P(*b, .0112)], .0028, .0010, 'Perak', (0, .2, 1)); duri('Auto_Hold_Tombol', K.X, bulat(p('659,560 732,560 733,590 661,590'), .0015), 'Plastik_Tombol', -.002, .0052, .0010)
    for n, m, a0, a1, b0, b1, h in (('Rem_Parkir_Ikon', '694,530', 22, 40, 2, 21, .0098), ('Auto_Hold_Ikon', '696,576', 15, 47, -24, -7, .0055)): T = K.geser(h); c = np.array(T.px(uv(m))[0]); w = (a1-a0)/2e3*.95; g = (b1-b0)/2e3*.95; kartu(n, T.X, c[0]-w, c[0]+w, c[1]-g, c[1]+g, 'Ikon_EPB', ((a0+50)/100, (b0+30)/60, (a1+50)/100, (b1+30)/60))
def gelas():
    """Dua tempat gelas bersebelahan dalam satu bingkai perak."""
    q = p('355,790 385,725 445,688 595,676 740,688 800,725 830,790'); q = np.array(q); yb = -.262; L = bulat([*map(tuple, q[::-1])]+[(q[0, 0], yb), (q[-1, 0], yb)][:], .014, 5) if 0 else None; x0, x1 = q[0, 0], q[-1, 0]; yt = q[3, 1]; L = bulat([(x0, yb), (x1, yb), (x1, yt-.038), (x1-.018, yt-.010), (x1-.045, yt), (x0+.045, yt), (x0+.018, yt-.010), (x0, yt-.038)], .012, 5); D = bulat([(x0+.006, yb+.004), (x1-.006, yb+.004), (x1-.006, yt-.040), (x1-.021, yt-.015), (x1-.047, yt-.0055), (x0+.047, yt-.0055), (x0+.021, yt-.015), (x0+.006, yt-.040)], .010, 5)
    duri('Gelas_Bingkai', K.X, L, 'Perak', -.006, .0058, .0018, [D]); c = [((x0+x1)/2+sx*.0455, yt-.050) for sx in (-1, 1)]; H = [lingkar(*k, .0400, 56) for k in c]; duri('Gelas_Alas', K.X, D, 'Hitam_Kilap', -.004, .0024, .0008, H)
    for (a, b), t in zip(c, ('Kiri', 'Kanan')):
        bm = bmesh.new(); putar(bm, K.X(a, b, 0), np.array(K.X(0, 0, 1))-np.array(K.X(0, 0, 0)), [(.0024, .0400), (.001, .0392), (-.066, .0355), (-.070, .0330), (-.070, .0005)], 56); ob = new_obj(f'Gelas_{t}', bm, 'Gelap_Halus', sharp_angle=40)
        for i, f in enumerate((30, 150, 270)): f = math.radians(f); T = lambda x, y, h, f=f: K.X(a+(.0385-h)*math.cos(f)-x*math.sin(f), b+(.0385-h)*math.sin(f)+x*math.cos(f), y); duri(f'Gelas_{t}_Klip_{i+1}', T, bulat([(-.007, -.030), (.007, -.030), (.007, -.012), (-.007, -.012)], .003), 'Karet', -.002, .0055, .002)
def sandaran():
    """Kotak sandaran tangan berlapis kulit maron."""
    F = np.linspace(0, math.tau, 72, endpoint=False); c = (.0065, 1.5035); w, l = .0885, .1655; sq = lambda f, k: (np.sign(math.cos(f))*abs(math.cos(f))**k, np.sign(math.sin(f))*abs(math.sin(f))**k); R = []
    for h, k, e in ((.884, .985, .20), (.890, 1.0, .20), (.930, 1.0, .20), (.945, .985, .21), (.955, .945, .23), (.960, .88, .26), (.9625, .72, .32), (.9632, .4, .5), (.9634, .003, 1)): R.append([(c[0]+(w-(1-k)*.09)*sq(f, e)[0] if k > .5 else c[0]+w*k*sq(f, e)[0], c[1]+(l-(1-k)*.09)*sq(f, e)[1] if k > .5 else c[1]+l*k*sq(f, e)[1], h-.0) for f in F])
    loft('Sandaran_Tangan', R, 'Maron', tutup=True, sudut=60, uv=14.); loft('Sandaran_Tangan_Celah', [[(c[0]+(w-.003)*sq(f, .2)[0], c[1]+(l-.003)*sq(f, .2)[1], h) for f in F] for h in (.876, .886)], 'Gelap', tutup=True)
    # kisi belakang konsol
    Q = lambda a, b, h: B(a, 1.700+h, .79+b); duri('Konsol_Kisi_Bingkai', Q, bulat([(-.075, -.028), (.075, -.028), (.072, .030), (-.072, .030)], .006), 'Plastik_Halus', -.004, .005, .0015, [[(-.066, -.018), (-.003, -.018), (-.003, .021), (-.066, .021)], [(.003, -.018), (.066, -.018), (.066, .021), (.003, .021)]])
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')): vana(f'Konsol_Kisi_{t}', Q, min(sx*.004, sx*.065), max(sx*.004, sx*.065), -.018, .021, 4, 4, dalam=.022)
    duri('Konsol_Kisi_Dasar', Q, [(-.07, -.022), (.07, -.022), (.07, .025), (-.07, .025)], 'Gelap', -.003, .0004, .0002)
def lutut():
    """Bantalan maron di kedua sisi konsol, jahitan ganda."""
    lu = np.array([di_x(G_, q, x)[0] for q, x in (('306,68', -.166), ('306,110', -.163), ('311,250', -.152), ('318,420', -.143), ('328,560', -.136), ('340,650', -.129))]); da = np.array([di_x(G_, q, x)[0] for q, x in (('330,75', -.150), ('355,112', -.138), ('368,180', -.128), ('372,350', -.121), ('375,560', -.114), ('382,660', -.108))]); lu, da = halusi(lu, 40), halusi(da, 40)
    for sx, t in ((1, 'Kiri'), (-1, 'Kanan')):
        m = np.array([sx, 1, 1]); R = []
        for a, c in zip(lu, da):
            a = a*m; c = c*m; w = c-a; e = np.array([-sx, 0, 0]); R.append([c+[0, 0, -.030], c+[0, 0, -.006], c+[0, 0, .002], c-w*.12+[0, 0, .0065], c-w*.35+[0, 0, .0095], a+w*.35+[0, 0, .0085], a+w*.10+[0, 0, .003], a+[0, 0, -.004]+e*.002, a+e*.006+[0, 0, -.020], a+e*.006+[0, 0, -.070], a-e*.004+[0, 0, -.150]])
        loft(f'Lutut_Bantal_{t}', R, 'Maron', sudut=60, uv=14., ujung=(True, True))
        for j, k in enumerate((.40, .62)): jahit(f'Lutut_Jahitan_{t}_{j+1}', [np.array(r[3])*(1-k)+np.array(r[6])*k+[0, 0, .0052] for r in R[1:-1]], (0, .2, 1), 'Jahitan_Maron', w=.0009)
        strip(f'Lutut_Lipit_{t}', [np.array(r[3])*.49+np.array(r[6])*.51+[0, 0, .0052] for r in R[1:-1]], .0014, .0005, 'Jahitan_Maron', (0, .2, 1))
        # panel samping konsol di bawah bantalan
        loft(f'Konsol_Samping_{t}', [[r[-1], np.array(r[-1])+[0, 0, -.16], [r[-1][0]*.95, r[-1][1], .36]] for r in R], 'Plastik', sudut=40, uv=10.)
def semua(): rumah(); tumpukan(); panel(); tuas(); dial(); tombol(); gelas(); sandaran(); lutut()

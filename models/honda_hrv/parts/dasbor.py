"""Dasbor HR-V RS: bantalan atas, pita kisi hitam kilap selebar dasbor dengan kisi sudut berlis krom, layar 8 inci, panel AC tiga kenop, baki, saklar, meter.
Koordinat (x, z) pada muka dasbor M dibaca dari tiga foto terkalibrasi K0, K1, K2 (ukur/kabin.py); selisih antar foto sekitar 1 cm."""
import math
import bmesh, bpy, numpy as np
from .ruang import *
from .bentuk import KACAD
from .dasar import Medan, lembar
from .bantu import teks3d
TZ = np.array([.30, .55, .62, .70, .755, .79, .815, .845, .88, .90, .922, .945, .965, .985, 1.01, 1.03, 1.10]); TS = np.array([.50, .55, .565, .585, .598, .606, .622, .642, .646, .648, .643, .630, .610, .590, .580, .567, .50])
class Muka(Medan):
    """Muka dasbor s = f(x,z) menghadap ke belakang; menjauh di dekat pintu."""
    def __init__(m): m.j = 'B'; m.a, m.b, m.c, m.t = m.U['B']; m.tambah = []
    def dasar(m, q): x, z = np.atleast_2d(np.array(q, float)).T; e = np.abs(x); return halus1(z)-.020*np.clip((e-.30)/.38, 0, 1.2)**2
_zz = np.linspace(.28, 1.12, 200); _w = np.hanning(9); _ss = np.convolve(np.pad(np.interp(_zz, TZ, TS), 4, 'edge'), _w/_w.sum(), 'valid'); halus1 = lambda z: np.interp(z, _zz, _ss)
M = Muka()
def dm(foto, q, naik=0.):
    """Piksel -> (x,z) pada muka dasbor + naik."""
    o, d = sinar(foto, uv(q)); s = np.full(len(d), .68)
    for _ in range(25): P = o+d*((s-o[1])/d[:, 1])[:, None]; s = .5*s+.5*(M.f(P[:, [0, 2]])+naik)
    return [(float(p[0]), float(p[2])) for p in P]
# X3: titik muka -> dunia
X3 = lambda L, n=0.: M.X(np.array(L, float), n)
def pel(nama, L, mat, naik=0., lubang=(), sr=0., r=.0018, sisip=.010, h=.014, uvs=14., n=5): return lembar(nama, M, bulat([tuple(p) for p in L], sr, n) if sr else [tuple(p) for p in L], [bulat([tuple(p) for p in q], sr, n) if sr else q for q in lubang], mat, naik=naik, r=r, sisip=sisip, h=h, cermin=False, uv=uvs)
def garis(nama, L, w, mat, naik=0., t=.002, n=60, c=.3, **k): Q = contoh2(np.array(L, float), n); return strip(nama, M.X(Q), w, t, mat, M.n(Q), c=c, naik=naik, **k)
mir = lambda L: [(-x, z) for x, z in L][::-1]
# ---------- garis bersama (m), |x| untuk bagian yang setangkup ----------
ZA = lambda x: interp(abs(x), (0, .13, .55, .64, .725), (1.025, 1.024, 1.019, 1.018, 1.010))   # tepi atas pita kisi
ZB = lambda x: interp(abs(x), (0, .13, .32, .50, .65, .725), (.966, .966, .961, .958, .955, .952))   # tepi bawah pita
LISM = .8800                                                                                     # lis merah kiri
KOTAK = lambda x0, x1, z0, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
HAZ = KOTAK(-.0455, .0455, .9085, .9415); BAKI = [(-.088, .822), (-.086, .765), (-.070, .748), (.070, .748), (.086, .765), (.088, .822)]
USB = [KOTAK(-.149, -.099, .770, .821), KOTAK(.105, .155, .770, .821)]
VK = [(.5535, .963), (.632, .963), (.632, 1.0085), (.5535, 1.0085)]; VT = [(.176, .9725), (.224, .9725), (.219, 1.0095), (.180, 1.0095)]
SK = KOTAK(.560, .676, .797, .853); SAKU = [(.590, .700), (.680, .700), (.684, .744), (.584, .744)]
# bukaan tudung meter di bidang depan
TB = [(.268, .908), (.500, .908), (.534, .952), (.546, 1.002), (.532, 1.030), (.488, 1.051), (.434, 1.062), (.380, 1.065), (.328, 1.060), (.283, 1.046), (.250, 1.022), (.243, .995), (.250, .952)]
def TBs(P): P = np.atleast_2d(np.array(P, float)); z = P[:, 1]; s = M.f(np.c_[P[:, 0], np.minimum(z, .985)])-.22*np.maximum(0, z-.985)+.0045; return np.c_[P[:, 0], s, z]
def bidang(x, z, n=0., foto='K0'):
    N = M.n([(x, z)])[0]; K = Bid(M.X([(x, z)], n)[0], math.degrees(math.asin(N[2])), 0., foto); return K
def _s0(x): e = abs(x)/.70; return .235+.13*e*e
def _zkaca(x, s): return float(KACAD.f([(np.clip(x, -.62, .62), s)])[0])
def penampang(x, z1, s1, zc):
    s0 = _s0(x); z0 = _zkaca(x, s0)-.012; zc = max(zc, z1+.009); a = [(s0, min(z0, zc-.003)), (s0+.05, min(zc-.002, z0+.012)), (max(s0+.09, min(s0+.14, s1-.15)), zc), (s1-.11, zc-.0008), (s1-.045, zc-(zc-z1)*.22), (s1-.014, zc-(zc-z1)*.66), (s1-.002, z1+.006)]; return np.vstack([halusi(a, 26), [(s1, z1+.0022), (s1-.0015, z1), (s1-.010, z1-.001), (s1-.040, z1-.002)]])
ZC = lambda x: 1.050-.012*(abs(x)/.70)**2
def zatas(x, s):
    """Tinggi permukaan bantalan atas di (x, s)."""
    i = int(np.argmin([abs(r[0][0]-x) for r in ATAS])); r = np.array(ATAS[i])[:26]; return float(np.interp(s, r[:, 1], r[:, 2]))
def bantal():
    """Bantalan atas selebar mobil; di bawah tudung meter bibirnya ditarik mundur."""
    global ATAS; R = []
    for x in np.r_[np.linspace(-.722, .150, 62), .160, .172, .19, .22, np.linspace(.26, .50, 9), .515, .528, .540, np.linspace(.552, .722, 14)]:
        z1 = ZA(x); m = float(mulus((x-.150)/.030)*mulus((.545-x)/.030)); s1 = float(M.f([(x, z1)])[0])+.013; R.append([(x, s, z) for s, z in penampang(x, z1+.014*m, s1-.125*m, ZC(x))])
    ATAS = R; loft('Dasbor_Atas', R, 'Dasbor', uv=14., sudut=45)
    # kisi pengeras suara tengah di belakang layar
    P = lambda a, b, h: B(a, b, zatas(a, b)+h); lu = bulat([(-.060, .330), (.150, .330), (.160, .455), (-.070, .455)], .014, 5); L = contoh2(np.array(lu+[lu[0]]), 61)[:-1]; c = L.mean(0); T = [[(*(c+(p-c)*k), zatas(*(c+(p-c)*k))+h) for p in L] for k, h in ((1.03, -.002), (1.015, .0018), (.995, .0030), (.8, .0032), (.5, .0032), (.2, .0032), (.002, .0032))]; loft('Dasbor_Pengeras_Tengah', T, 'Kisi_Titik', tutup=True, uv=60., sudut=50)
    # lubang embun kaca di pangkal kaca
    for sx in (-1, 1): lembar_ = [(sx*x, _s0(x)+.030, zatas(sx*x, _s0(x)+.030)+.0012) for x in np.linspace(.06, .50, 24)]; strip(f'Embun_Kaca_{"RL"[sx < 0]}', lembar_, .014, .0012, 'Gelap', (0, 0, 1)); strip(f'Embun_Kaca_{"RL"[sx < 0]}_Bibir', [(a, b, c+.0002) for a, b, c in lembar_], .004, .0022, 'Plastik_Halus', (0, 0, 1))
    # kisi lonjong di sudut
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        cx, cs = sx*.614, .468; e = .02; gx = (zatas(cx+e, cs)-zatas(cx-e, cs))/2/e; gs = (zatas(cx, cs+e)-zatas(cx, cs-e))/2/e; z0 = zatas(cx, cs); X = lambda a, b, h, cx=cx, gx=gx, gs=gs, z0=z0: B(cx+a, cs+b, z0+gx*a+gs*b+h); el = lambda p, q, n=64: [(p*np.sign(math.cos(f))*abs(math.cos(f))**.9, q*math.sin(f)) for f in np.linspace(0, math.tau, n, endpoint=False)]
        duri(f'Kisi_Kaca_{t}_Bibir', X, el(.047, .0175), 'Plastik_Halus', -.004, .0036, .0018, [el(.041, .0125)]); duri(f'Kisi_Kaca_{t}_Dasar', X, el(.0415, .0128), 'Gelap', -.004, .0008, .0002); bm = bmesh.new(); [pelat(bm, X, [(-.040*w, y-.0008), (.040*w, y-.0008), (.040*w, y+.0008), (-.040*w, y+.0008)], (), .0008, .0030, .0002) for y, w in ((-.0065, .84), (0, 1), (.0065, .84))]; [pelat(bm, X, [(x-.0007, -h), (x+.0007, -h), (x+.0007, h), (x-.0007, h)], (), .0008, .0026, .0002) for x, h in ((-.024, .010), (-.008, .0122), (.008, .0122), (.024, .010))]; new_obj(f'Kisi_Kaca_{t}_Bilah', bm, 'Hitam_Kisi', sharp_angle=30)
def dasar():
    """Pelat gelap di belakang semua panel dan sekat ruang mesin."""
    Lb = [(x, ZA(x)+.004) for x in np.linspace(-.72, .15, 24)]+[(.165, 1.0245), (.24, 1.0265), (.53, 1.0265)]+[(x, ZA(x)+.004) for x in np.linspace(.55, .72, 7)]+[(.72, .605), (-.72, .605)]; mt = [(a+(a-.388)*.03, b+(b-.985)*.03) for a, b in TB if b < 1.015]; mt = [(.236, 1.0235)]+[p for p in mt if p[0] < .38][::-1]+[p for p in mt if p[0] >= .38]+[(.548, 1.0225)]; mt = [mt[0]]+sorted([p for p in mt[1:-1] if p[0] < .39], key=lambda p: -p[1])+sorted([p for p in mt[1:-1] if p[0] >= .39], key=lambda p: p[1])+[mt[-1]]; band = [(-.700, .957), (-.140, .9665), (-.140, 1.0235), (-.640, 1.018), (-.700, 1.010)]
    lembar('Dasbor_Dasar', M, Lb, [band, mt, BAKI, *USB, SK, SAKU, HAZ, VK, VT, [(.638, .957), (.706, .957), (.700, 1.013), (.638, 1.016)]], 'Dasbor_Gelap', naik=-.013, r=.001, sisip=.01, h=.03, cermin=False, uv=14.)
    loft('Dasbor_Sekat', [[(x, s-.055*(abs(x)/.68)**2, z) for x in np.linspace(-.68, .68, 15)] for s, z in ((.50, .61), (.50, .80), (.42, .985))], 'Gelap', sudut=60, tebal=.002)
def _rel(nama, J, w, h, mat='Krom', N=None):
    J = np.array(J, float); N = M.n(J[:, [0, 2]]) if N is None else N; T = np.gradient(J, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; S_ = np.cross(N, T); w = np.broadcast_to(w, (len(J),))
    return loft(nama, [[p+n*h*q+s*b*k for b, q in ((-1, -.4), (-1, .55), (-.75, .88), (-.3, 1), (.3, 1), (.75, .88), (1, .55), (1, -.4))] for p, n, s, k in zip(J, N, S_, w)], mat, sudut=35, ujung=(True, True), tutup=True)
def _kisi(nama, q, nd, nt=5, knob=0., dalam=.040, tepi=True):
    q = np.array(bulat(q, .004, 4)); c = q.mean(0); lembar(nama+'_Dasar', M, [tuple(p) for p in q], (), 'Gelap', naik=-dalam, r=0, sisip=0, h=.02, cermin=False); loft(nama+'_Dinding', [M.X(q, .001), M.X(c+(q-c)*.99, -dalam)], 'Hitam_Kilap', tutup=True); K = bidang(*c, 0.); d = (M.X(q)-K.c)@np.c_[K.a, K.b]; y0, y1 = d[:, 1].min(), d[:, 1].max()
    def tp(y, f): s = [a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]) for a, b in zip(d, np.roll(d, -1, 0)) if (a[1]-y)*(b[1]-y) <= 0 and a[1] != b[1]]; return f(s) if s else 0.
    kl = lambda y: np.clip(y, y0+.0015, y1-.0015); vana(nama+'_Bilah', K.X, lambda y: tp(kl(y), min)+.0008, lambda y: tp(kl(y), max)-.0008, y0, y1, nd, nt, mat='Hitam_Kisi', dalam=dalam*.8, tebal=.0016)
    # bilah tengah tebal berlis krom, dengan tombol geser
    ym = (y0+y1)/2; a, b = tp(ym, min), tp(ym, max); duri(nama+'_Bilah_Tengah', K.X, [(a+.0006, ym-.0028), (b-.0006, ym-.0028), (b-.0006, ym+.0028), (a+.0006, ym+.0028)], 'Hitam_Kilap', -.022, .0020, .0012); strip(nama+'_Lis', [K.P(a+.001, ym, .0019), K.P(b-.001, ym, .0019)], .0016, .0008, 'Krom_Satin', K.n)
    if knob is not None: g = knob; duri(nama+'_Knop', K.X, bulat([(g-.0135, ym-.0046), (g+.0135, ym-.0046), (g+.0135, ym+.0046), (g-.0135, ym+.0046)], .0022, 4), 'Plastik_Halus', -.012, .0085, .0020); strip(nama+'_Knop_Lis', [K.P(g-.0115, ym, .0083), K.P(g+.0115, ym, .0083)], .0030, .0008, 'Krom_Satin', K.n)
    return K
def ikon(nama, K, a, b, s, i): u, v = (i % 4)/4, 1-(i//4+1)/4; kartu(nama, K.X, a-s/2, a+s/2, b-s/2, b+s/2, 'Ikon_Umum', (u, v, u+.25, v+.25))
def pita():
    """Pita kisi kiri: panel hitam kilap cekung dengan satu garis logam, kisi sungguhan di samping layar; blok sudut di kedua ujung."""
    x = np.linspace(-.634, -.238, 40); R = [[M.X([(a, ZB(a)+(ZA(a)-ZB(a))*t)], n)[0] for t, n in ((-.02, .004), (.02, .001), (.05, -.010), (.30, -.019), (.46, -.018), (.47, -.013), (.53, -.013), (.54, -.018), (.72, -.022), (.95, -.018), (1.02, -.004))] for a in x]; loft('Pita_Panel', R, 'Hitam_Kilap', sudut=35, ujung=(True, True)); zm = lambda a: ZB(a)+(ZA(a)-ZB(a))*.50
    strip('Pita_Lis', M.X([(a, zm(a)) for a in np.linspace(-.632, -.240, 40)], -.0128), .0022, .0014, 'Krom_Satin', M.n([(a, zm(a)) for a in np.linspace(-.632, -.240, 40)]), c=.3)
    q = [(-.232, ZB(-.232)+.002), (-.133, ZB(-.133)+.002), (-.133, ZA(-.133)-.002), (-.232, ZA(-.232)-.002)]; _kisi('Kisi_Tengah_Kiri', q, 4, 6, knob=.020); pel('Pita_Sekat', KOTAK(-.2385, -.2335, ZB(-.236)+.001, ZA(-.236)-.001), 'Hitam_Kilap', -.002, r=.001, sisip=.002, h=.02)
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        S = (lambda L: [tuple(p) for p in L]) if sx > 0 else mir; ik = bidang(sx*.6690, .988, .0062)
        # rumah luar mengikuti bantalan, celah gelap, lis krom berbentuk L, muka kenop
        luar = [(.634, ZB(.634)-.001), (.688, .9485), (.706, .948), (.717, .960), (.722, .985), (.716, 1.012), (.700, 1.0265), (.66, 1.0320), (.625, 1.0300), (.618, 1.0215), (.634, 1.0195)]; dl = bulat([(.6365, .957), (.692, .954), (.7015, .985), (.697, 1.010), (.684, 1.019), (.6365, 1.0185)], .006, 5); pel(f'Kisi_Sudut_{t}_Rumah', S(luar), 'Dasbor', .010, [S(dl)], sr=.004, r=.005, sisip=.012, h=.030)
        J = np.array([(.622, 1.0225), (.655, 1.0232), (.684, 1.0205), (.6995, 1.0100), (.7040, .985), (.6985, .9600), (.686, .9535)]); J = J if sx > 0 else J*[-1, 1]; J = contoh2(bulat3(M.X(J, .0085), .012, 6), 70); _rel(f'Kisi_Sudut_{t}_Lis', J, np.interp(np.linspace(0, 1, 70), (0, .08, .45, .85, 1), (.0012, .0024, .0034, .0032, .0014)), .0040)
        c = np.mean(dl, 0); loft(f'Kisi_Sudut_{t}_Dinding', [M.X(np.array(S(dl)), .009), M.X(np.array(S(dl)), -.030)], 'Hitam_Kilap', tutup=True); lembar(f'Kisi_Sudut_{t}_Dasar', M, S(dl), (), 'Gelap', naik=-.028, r=0, sisip=0, h=.01, cermin=False)
        pel(f'Kisi_Sudut_{t}_Muka', S([(.6375, .9575), (.6880, .9555), (.6925, .984), (.6885, 1.0040), (.6800, 1.0095), (.6375, 1.0090)]), 'Plastik_Halus', .006, sr=.004, r=.002, sisip=.008, h=.020)
        knop(f'Kisi_Sudut_{t}_Kenop', ik.X, 0, 0, .0158, .0150, 'Plastik_Tombol', 64, .0016); bm = bmesh.new(); n = ik.X(0, 0, 1)-ik.X(0, 0, 0); putar(bm, ik.X(0, 0, 0), n, [(.0120, .0161), (.0145, .0159), (.0156, .0148), (.0154, .0134), (.0146, .0132)], 64, False); new_obj(f'Kisi_Sudut_{t}_Kenop_Cincin', bm, 'Krom_Satin', sharp_angle=40); bm = bmesh.new()
        for f in np.linspace(0, math.tau, 40, endpoint=False): X = lambda a, b, h, f=f: ik.X((.0156+h)*math.cos(f)-a*math.sin(f), (.0156+h)*math.sin(f)+a*math.cos(f), b); pelat(bm, X, [(-.0004, .001), (.0004, .001), (.0004, .0115), (-.0004, .0115)], (), 0, .0008, .0002)
        new_obj(f'Kisi_Sudut_{t}_Kenop_Gerigi', bm, 'Plastik_Tombol', sharp_angle=30); g = bidang(sx*.6690, .988, .0064); [ikon(f'Kisi_Sudut_{t}_Ikon_{i}', g, a, b, .0085, k) for i, a, b, k in (('A', .004, .0205, 14), ('B', -.0215*(1 if sx > 0 else -1), .003, 12), ('C', .004, -.0215, 13))]
    # kisi pengemudi kanan dan kisi kecil di kanan layar
    pel('Kisi_Kanan_Rumah', [(.5505, .9565), (.6345, .9555), (.6345, 1.0195), (.5505, 1.0190)], 'Plastik_Halus', .004, [bulat(VK, .004, 4)], sr=.003, r=.002, sisip=.010, h=.012); _kisi('Kisi_Kanan', VK, 4, 6, knob=0.); _kisi('Kisi_Tengah_Kanan', VT, 4, 3, knob=None)
def bantalan():
    """Bantalan lunak di bawah pita, menerus melewati layar; lubang tombol hazard; bantalan kecil di sisi pengemudi; lis merah."""
    a = [(x, ZB(x)-.0025) for x in np.linspace(-.722, .150, 30)]; L = a+[(.156, .957), (.163, .930), (.166, .9035), (.160, .8950), (-.158, .8950), (-.166, .8850), (-.722, .8850)]; hz = bulat(HAZ, .012, 6); pel('Bantalan', L, 'Dasbor', .006, [hz], sr=.004, r=.008, sisip=.018, h=.018)
    c = np.array([0, .925]); h_ = np.array(hz); loft('Hazard_Dinding', [M.X(h_, .0055), M.X(c+(h_-c)*[.93, .86], -.002)], 'Hitam_Kilap', tutup=True); t = bulat(KOTAK(-.0385, .0385, .9130, .9368), .009, 6); pel('Hazard_Tombol', t, 'Plastik_Tombol', .0035, sr=.0, r=.002, sisip=.006, h=.010); K = bidang(0, .925, .0040); kartu('Hazard_Muka', K.X, -.0165, .0165, -.0112, .0112, 'Hazard')
    Rk = [(.520, .8965), (.517, .912), (.540, .927), (.576, .946), (.590, .9520), (.722, .9500), (.722, .8955)]; pel('Bantalan_Kanan', Rk, 'Dasbor', .010, sr=.013, r=.006, sisip=.018, h=.020)
    X = np.linspace(-.716, -.163, 60); J = M.X([(x, LISM) for x in X], .003); _rel('Aksen_Kiri', J, np.interp(X, (-.716, -.70, -.18, -.163), (.0020, .0034, .0036, .0022)), .0058, 'Aksen'); X = np.linspace(.514, .686, 40); zq = np.interp(X, (.514, .56, .60, .65, .686), (.8870, .8895, .8915, .8900, .8865)); J = M.X(np.c_[X, zq], .006); _rel('Aksen_Kanan', J, np.interp(X, (.514, .52, .67, .686), (.0024, .0036, .0040, .0020)), .0058, 'Aksen')
def laci():
    """Laci di bawah lis merah, gagang di tepi bawah, panel lutut dan bawah."""
    L = [(-.720, .8745), (-.166, .8745), (-.157, .862), (-.1405, .8315), (-.1530, .7745), (-.720, .7745)]; g = bulat([(-.425, .7760), (-.325, .7760), (-.335, .7900), (-.415, .7900)], .004, 4); pel('Laci', L, 'Dasbor_Gelap', .008, [g], sr=.005, r=.005, sisip=.020, h=.016); lembar('Laci_Gagang_Dasar', M, [(-.428, .774), (-.322, .774), (-.332, .792), (-.418, .792)], (), 'Gelap', naik=-.010, r=0, sisip=0, h=.01, cermin=False); pel('Laci_Tuas', [(-.421, .7748), (-.329, .7748), (-.333, .7815), (-.417, .7815)], 'Plastik_Halus', .010, sr=.002, r=.003, sisip=.006, h=.012)
    pel('Laci_Bawah', [(-.720, .7710), (-.168, .7710), (-.180, .72), (-.215, .640), (-.690, .640), (-.720, .69)], 'Dasbor_Gelap', .002, sr=.010, r=.005, sisip=.02, h=.016)
def layar():
    """Unit layar 249 x 136 mm melayang di depan pita, lajur tombol di kanan, layar aktif 177 x 100 mm."""
    c = np.array([.0015, .634, 1.0125]); K = Bid(c, 7.5, 0., 'K0'); w, h = .1245, .0680; bx = lambda k, r=.008: bulat([(-w*k, -h*k), (w*k, -h*k), (w*k, h*k), (-w*k, h*k)], r, 6); global KL; KL = K; bl = lambda d, r=.008: bulat([(-w+d, -h+d), (w-d, -h+d), (w-d, h-d), (-w+d, h-d)], r, 6)
    loft('Layar_Rumah', [[K.P(a, b, n) for a, b in bl(d, r)] for d, r, n in ((.030, .012, -.030), (.012, .010, -.022), (.002, .008, -.012), (0, .008, -.004), (.0004, .008, -.0012), (.0016, .0075, .0))], 'Plastik_Halus', tutup=True, ujung=(True, False), sudut=40); duri('Layar_Kaca', K.X, bl(.0014, .0072), 'Hitam_Kilap', -.004, .0010, .0008)
    kartu('Layar_Muka', K.geser(.0013).X, -.1080, .0690, -.0480, .0520, 'Layar'); a = .1010; pel_ = K.geser(.0012); strip('Layar_Sekat', [K.P(.0830, -.062, .0009), K.P(.0830, .062, .0009)], .0007, .0003, 'Plastik_Halus', K.n)
    # tombol sentuh: beranda, kembali, volume +/-, daya
    from .bantu import teks3d; Z = lambda y: (690-y)/292*.136-.068; T = lambda P, n, w_=.0011: strip(f'Layar_Tombol_{n}', [K.P(a+x*.001, Z(y0)+y*.001, .0010) for x, y in P], w_, .0003, 'Huruf_Putih', K.n, sudut=30)
    for i in range(6): x, y = -3.4+(i % 3)*3.4, (i//3)*3.2-1.6; y0 = 473; T([(x-1.1, y), (x+1.1, y)], f'Menu_{i+1}', .0022)
    y0 = 512; T([(3, -2.2), (-3, -2.2), (-3, 0)], 'Kembali_A'); T([(-3, 0), (-3, 2.2), (3, 2.2)], 'Kembali_B'); y0 = 554; T([(-2.6, 0), (2.6, 0)], 'Plus_A'); T([(0, -2.6), (0, 2.6)], 'Plus_B'); y0 = 590; T([(-2.6, 0), (2.6, 0)], 'Minus'); y0 = 632; T([(2.4*math.sin(f), 2.4*math.cos(f)) for f in np.linspace(.6, math.tau-.6, 24)], 'Daya_A', .0009); T([(0, .4), (0, 3)], 'Daya_B', .0009)
def ac():
    """Panel AC hitam kilap berbentuk trapesium, tiga kenop bercincin krom, lajur suhu di atas, tombol sentuh di antaranya."""
    lu = [(-.1525, .8915), (.1525, .8915), (.1405, .8620), (.1205, .8285), (.095, .8250), (-.095, .8250), (-.1205, .8285), (-.1405, .8620)]; pel('AC_Rumah', lu, 'Hitam_Kilap', .009, sr=.004, r=.003, sisip=.016, h=.016)
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')): J = M.X(contoh2(np.array([(sx*.1560, .8900), (sx*.1440, .8610), (sx*.1255, .8300)]), 24), .007); _rel(f'AC_Lis_{t}', J, .0013, .0042, 'Krom_Satin')
    Y = bidang(0, .8820, .0098); kartu('AC_Layar', Y.X, -.105, .105, -.0062, .0062, 'AC_Muka'); K = bidang(0, .8555, .0098); kartu('AC_Tombol_Ikon', K.X, -.120, .120, -.0065, .0065, 'Ikon_AC')
    for i, x in enumerate((-.0805, 0, .0805)):
        knop(f'AC_Kenop_{i+1}', K.X, x, 0, .0152, .0195, 'Plastik_Tombol', 64, .0010); n = K.X(0, 0, 1)-K.X(0, 0, 0); bm = bmesh.new(); putar(bm, K.X(x, 0, 0), n, [(-.001, .0186), (.0022, .0186), (.0030, .0178), (.0030, .0165)], 72, False); new_obj(f'AC_Kenop_{i+1}_Alas', bm, 'Gelap_Halus', sharp_angle=40); bm = bmesh.new(); putar(bm, K.X(x, 0, 0), n, [(.0020, .0156), (.0025, .0166), (.0120, .0168), (.0185, .0171), (.0205, .0168), (.0212, .0160), (.0208, .0150), (.0198, .0147)], 72, False); new_obj(f'AC_Kenop_{i+1}_Cincin', bm, 'Krom_Satin', sharp_angle=30); bm = bmesh.new()
        for f in np.linspace(0, math.tau, 48, endpoint=False): X = lambda a, b, h, f=f, x=x: K.X(x+(.0167+h)*math.cos(f)-a*math.sin(f), (.0167+h)*math.sin(f)+a*math.cos(f), b); pelat(bm, X, [(-.0004, .0035), (.0004, .0035), (.0004, .0120), (-.0004, .0120)], (), 0, .0007, .0002)
        new_obj(f'AC_Kenop_{i+1}_Gerigi', bm, 'Plastik_Halus', sharp_angle=30); kartu(f'AC_Kenop_{i+1}_Ikon', K.geser(.0197).X, x-.0135, x+.0135, -.0135, .0135, 'Ikon_Kenop', (i/3, 0, (i+1)/3, 1))
def baki():
    """Bagian bawah tengah: bingkai, baki dalam, dua panel USB, bibir hitam kilap berlis krom yang menerus ke lutut pengemudi."""
    L = [(-.1375, .8280), (-.1210, .8250), (.1210, .8250), (.1375, .8280), (.1610, .8260), (.1700, .800), (.1700, .7330), (-.0950, .7330), (-.1200, .7440), (-.1510, .7640)]; pel('Tengah_Bawah', L, 'Dasbor_Gelap', .004, [bulat(BAKI, .006, 4), *[bulat(u, .003, 4) for u in USB]], sr=.004, r=.004, sisip=.016, h=.014)
    q = np.array(bulat(BAKI, .006, 4)); c = q.mean(0); loft('Baki_Dinding', [M.X(q, .003), M.X(c+(q-c)*[.985, .98], -.02), M.X(c+(q-c)*[.94, .94], -.105)], 'Gelap_Halus', tutup=True, sudut=60); lembar('Baki_Dasar', M, [tuple(c+(p-c)*[.95, .95]) for p in q], (), 'Gelap', naik=-.104, r=0, sisip=0, h=.02, cermin=False); s0 = float(M.f([(0, .75)])[0]); duri('Baki_Alas', lambda a, b, h: B(a, b, .7515+h), bulat([(-.066, s0-.095), (.066, s0-.095), (.070, s0-.002), (-.070, s0-.002)], .010), 'Karet', -.002, .0014, .0006)
    for (u, t, k) in ((USB[0], 'Kiri', 8), (USB[1], 'Kanan', 9)):
        c = np.mean(u, 0); K = bidang(*c, 0.); pel(f'USB_{t}_Muka', [tuple(c+(np.array(p)-c)*.95) for p in u], 'Plastik_Halus', .001, sr=.0025, r=.0015, sisip=.006, h=.010); P = K.geser(.0015); ikon(f'USB_{t}_Ikon', P, 0, .0060, .0235, k)
        for i, b in enumerate((-.0018,)): duri(f'USB_{t}_Colokan', P.X, bulat([(-.0058, b-.0026), (.0058, b-.0026), (.0058, b+.0026), (-.0058, b+.0026)], .0024 if k == 8 else .0006, 5), 'Gelap', -.004, .0002, .0001); duri(f'USB_{t}_Lidah', P.X, [(-.0042, b-.0006), (.0042, b-.0006), (.0042, b+.0006), (-.0042, b+.0006)], 'Krom_Satin' if k == 8 else 'Plastik_Halus', -.003, .0004, .0001)
    # bibir: jalur dari bawah panel USB kiri menikung lalu lurus ke kanan
    J = bulat3([(-.0980, M.f([(0, .72)])[0]+.004, .7160), (-.0900, M.f([(0, .745)])[0]+.020, .7450), (-.050, .640, .7505), (.060, .646, .7515), (.236, .634, .7525)], .035, 8); J = contoh2(J, 70); R = []
    for i, p in enumerate(J): e = float(mulus(i/8)*.6+.4); R.append([p+np.array(d) for d in ((0, -.050, .003), (0, -.004, .003), (0, .002, .0015), (0, .004, -.003*e), (0, .003, -.018*e), (0, -.004, -.026*e), (0, -.050, -.028*e))])
    loft('Baki_Bibir', R, 'Hitam_Kilap', sudut=40, ujung=(True, True)); strip('Baki_Bibir_Lis', J+[0, .0022, .0014], .0034, .0022, 'Krom', (0, .75, .66), c=.35)
def kanan():
    """Sisi pengemudi: kerangka di sekeliling meter, tombol daya, kenop meter, panel saklar 2 x 2 dan dua besar, saku kecil, panel lutut."""
    tb = bulat(TB, .012, 4); ki = [p for p in tb if p[0] < .39 and p[1] < 1.018 and p[1] > .915][::1]; ka = [p for p in tb if p[0] > .39 and p[1] < 1.018 and p[1] > .915]; ki = sorted(ki, key=lambda p: -p[1]); ka = sorted(ka, key=lambda p: p[1]); bw = sorted([p for p in tb if p[1] <= .915], key=lambda p: p[0])
    L = [(.153, .963), (.158, 1.0215), (.200, 1.0235), (.236, 1.0245)]+ki+bw+ka+[(.5475, 1.0190), (.5495, 1.0190), (.5495, .9545), (.573, .9480), (.536, .9290), (.5135, .9130), (.5160, .8000), (.1735, .8000), (.1660, .8950), (.1690, .9035), (.1660, .9320)]; L[-11:-11] = []; pel('Kerangka_Meter', L, 'Dasbor', .003, [bulat(VT, .004, 4)], r=.003, sisip=.012, h=.014)
    D = bidang(.2225, .9420, .0035); knop('Meter_Kenop_Alas', D.X, 0, 0, .0215, .0040, 'Hitam_Kilap', 64, .0014); knop('Meter_Kenop', D.X, 0, 0, .0178, .0085, 'Plastik_Halus', 64, .0018); strip('Meter_Kenop_Celah', [D.P(0, -.017, .0084), D.P(0, .017, .0084)], .0008, .0003, 'Gelap', D.n); [strip(f'Meter_Kenop_Tanda_{i}', [D.P(a-.0028, 0, .0084), D.P(a+.0028, 0, .0084)], .0008, .0003, 'Huruf_Putih', D.n) for i, a in (('A', -.0095), ('B', .0095))]; strip('Meter_Kenop_Tanda_C', [D.P(.0095, -.0028, .0084), D.P(.0095, .0028, .0084)], .0008, .0003, 'Huruf_Putih', D.n)
    E = bidang(.5560, .9445, .0060); knop('Tombol_Daya_Alas', E.X, 0, 0, .0180, .0060, 'Plastik_Halus', 64, .0016); knop('Tombol_Daya', E.X, 0, 0, .0152, .0085, 'Hitam_Kilap', 64, .0012); bm = bmesh.new(); putar(bm, E.X(0, 0, 0), E.X(0, 0, 1)-E.X(0, 0, 0), [(.0055, .0170), (.0072, .0168), (.0076, .0162), (.0072, .0155), (.0050, .0154)], 64, False); new_obj('Tombol_Daya_Cincin', bm, 'Krom_Satin', sharp_angle=40); ikon('Tombol_Daya_Ikon', E.geser(.0087), 0, 0, .0215, 11)
    pel('Panel_Kanan', [(.5195, .8845), (.722, .8845), (.722, .7600), (.690, .690), (.660, .640), (.190, .640), (.1735, .700), (.1735, .7970), (.5195, .7970)], 'Dasbor_Gelap', .004, [bulat(SK, .004, 4), bulat(SAKU, .008, 5)], sr=.005, r=.006, sisip=.02, h=.016)
    c = np.mean(SK, 0); K = bidang(*c, .0010); w, h = .0565, .0268; ub = lambda n, x0, x1, y0, y1: duri(n, K.X, bulat([(x0+.0007, y0+.0007), (x1-.0007, y0+.0007), (x1-.0007, y1-.0007), (x0+.0007, y1-.0007)], .0018, 4), 'Plastik_Tombol', -.006, .0030, .0010); duri('Saklar_Dasar', K.X, bulat([(-w-.001, -h-.001), (w+.001, -h-.001), (w+.001, h+.001), (-w-.001, h+.001)], .004), 'Gelap', -.008, -.001, .0003); g = w/2
    ub('Saklar_Kosong_1', -w, -g, -h, h); ub('Saklar_Bagasi', -g, 0, -h, h); ub('Saklar_Parkir', 0, g, 0, h); ub('Saklar_Kosong_2', 0, g, -h, 0); ub('Saklar_Sonar', g, w, 0, h); ub('Saklar_VSA', g, w, -h, 0); P = K.geser(.0032); [ikon(f'Saklar_Ikon_{i}', P, a, b, .020, k) for i, a, b, k in ((1, -g/2, 0, 0), (2, g/2, h/2, 1), (3, g*1.5, h/2, 2), (4, g*1.5, -h/2, 3))]; duri('Saklar_Lampu', P.X, bulat([(g*.14, h*.3), (g*.24, h*.3), (g*.24, h*.7), (g*.14, h*.7)], .0008), 'Plastik_Halus', -.001, .0004, .0002)
    q = np.array(bulat(SAKU, .008, 5)); c = q.mean(0); loft('Saku_Dinding', [M.X(q, .004), M.X(c+(q-c)*[.97, .95], -.01), M.X(c+(q-c)*[.92, .88], -.055)], 'Gelap_Halus', tutup=True, sudut=60); lembar('Saku_Dasar', M, [tuple(c+(p-c)*[.93, .89]) for p in q], (), 'Gelap', naik=-.054, r=0, sisip=0, h=.01, cermin=False); garis('Saku_Bibir', [(x, .7015) for x in np.linspace(.594, .676, 20)], .0060, 'Plastik_Halus', .0070, .0045, 20)
# ---------- meter ----------
G = Bid((.3790, .4650, .9590), 12., 0., 'K2'); FRT = Bid((.388, .600, .985), 22., 0., 'K1')
def meter():
    """Panel kaca tunggal: TFT 7 inci di kiri-tengah dan spidometer jarum di kanan, di dalam tudung lebar."""
    n = 120; rap = lambda L: contoh2(np.array(L+[L[0]]), n+1)[:-1]; tb = rap(bulat(TB, .012, 5)); c = tb.mean(0); muka = TBs(tb)
    kc = rap(bulat([(-.118, -.0655), (.128, -.0655), (.150, -.030), (.158, .020), (.140, .058), (.095, .076), (.030, .082), (-.040, .081), (-.100, .072), (-.142, .050), (-.155, .015), (-.146, -.030)], .010, 4)); i = int(np.argmin(np.linalg.norm(kc-kc[0], axis=1))); D = np.array([G.P(a, b, .004) for a, b in kc])
    # selaraskan titik awal menurut sudut
    an = lambda P, m: np.unwrap(np.arctan2(P[:, 1]-m[1], P[:, 0]-m[0])); A0, A1 = np.arctan2(tb[:, 1]-c[1], tb[:, 0]-c[0]), np.arctan2(kc[:, 1], kc[:, 0]); D = np.roll(D, -int(np.argmin(np.abs(np.angle(np.exp(1j*(A1-A0[0])))))), 0); loft('Tudung_Dalam', [muka, muka*.72+D*.28, muka*.30+D*.70, D], 'Gelap_Halus', tutup=True, sudut=60); duri('Meter_Dasar', G.X, [tuple(q*1.02) for q in kc], 'Hitam_Kilap', -.006, .0038, .0006); K = G.geser(.0042); bm = bmesh.new(); ul = bm.loops.layers.uv.new('UVMap'); V = [bm.verts.new(K.X(a, b, 0)) for a, b in kc]; f = bm.faces.new(V)
    for l, (a, b) in zip(f.loops, kc): l[ul].uv = (.5+a/.330, .5+(b-.005)/.155)
    f.normal_update()
    if f.normal.dot(K.X(0, 0, 1)-K.X(0, 0, 0)) < 0: f.normal_flip()
    new_obj('Meter_Muka', bm, 'Meter_Muka', sharp_angle=60)
    a, b = (639-478)*.000486, (290-298)*.000486; th = math.radians(226-270*52/220); J = lambda p, q, h: K.X(a+p*math.cos(th)-q*math.sin(th), b+p*math.sin(th)+q*math.cos(th), h); duri('Jarum_Kecepatan', J, [(-.004, -.0011), (.0405, -.0005), (.0405, .0005), (-.004, .0011)], 'Jarum', .0050, .0062, .0003); knop('Jarum_Kecepatan_Pusat', K.X, a, b, .0165, .0070, 'Plastik_Halus', 56, .0016)
    # tudung: visor lebar yang menerus ke bantalan; kedua ujung meruncing (penampang tiap x)
    ZO = lambda x: interp(x, (.160, .185, .215, .260, .320, .380, .440, .500, .550, .580, .598, .606), (1.026, 1.036, 1.047, 1.063, 1.0765, 1.0815, 1.0795, 1.0710, 1.0590, 1.0490, 1.0390, 1.0300)); at = sorted([p for p in tb if p[1] > 1.0 and .2445 < p[0] < .5445], key=lambda p: p[0]); ax, az = np.array(at).T; ZI = lambda x: float(np.interp(x, np.r_[.160, .225, ax, .565, .606], np.r_[1.019, 1.0185, az, 1.0185, 1.0230])); R = []
    for x in np.r_[.160, .164, .170, .180, np.linspace(.195, .24, 5), np.linspace(.247, .543, 44), np.linspace(.550, .59, 7), .597, .602, .605, .606]:
        zi, zo = ZI(x), max(ZO(x), ZI(x)+.002); h = zo-zi; e = float(mulus((x-.158)/.06)*mulus((.608-x)/.05)); sl = float(TBs([(x, 1.02)])[0][1])-.0045+.013*(.55+.45*e)
        q = halusi([(sl-.006, zi+h*.02), (sl+.004*e, zi+h*.16), (sl+.0065*e, zi+h*.42), (sl+.002*e-.001, zi+h*.74), (sl-.014, zi+h*.96), (sl-.036, zo), (sl-.085, zo-.18*max(0, zo-1.05)), (sl-.145, max(zo-.75*max(0, zo-1.045), 1.046) if zo > 1.047 else zo), (sl-.200, 1.043)], 30); R.append([(x, sl-.045, zi+.0035), (x, sl-.020, zi+.0008)]+[(x, a, b) for a, b in q])
    loft('Tudung_Meter', R, 'Dasbor', uv=14., sudut=60)
def ujung():
    """Sisi dasbor yang membulat ke arah pintu."""
    for sx, t in ((-1, 'Kiri'), (1, 'Kanan')):
        Z = np.linspace(.655, 1.006, 30); R = []
        for z in Z: s = float(M.f([(.72, z)])[0])+.004; R.append([(sx*(.7185+d), s-e, z) for d, e in ((0, .010), (.001, .002), (.0045, .0), (.011, .003), (.018, .012), (.0225, .030), (.0235, .075), (.0235, .16))])
        loft(f'Dasbor_Ujung_{t}', R, 'Dasbor', uv=14., sudut=50); r = ATAS[0 if sx < 0 else -1]; r = np.array(r)[:30]; loft(f'Dasbor_Ujung_Atas_{t}', [[(p[0]+sx*d, p[1], p[2]-e) for p in r] for d, e in ((0, 0), (.006, .0008), (.013, .004), (.0195, .012), (.0215, .030))], 'Dasbor', uv=14., sudut=50)
def semua(): bantal(); dasar(); pita(); bantalan(); laci(); layar(); ac(); baki(); kanan(); meter(); ujung()

"""Garis luar tombol, rumah, dan sayap dari foto pabrik (piksel foto), diubah ke mm. Saklar: sumbu setang (t, v) di kedalaman n. Sayap: bidang M speedometer (u, v)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from ukur_saklar import lokal, sinar, C
G = (.345, 1.012)
def zk(a, b): return (a*1211/1560/2.3652, b*1211/1560/2.3652+480)
def zn(a, b): return (a*1211/1560/2.3652+1088, b*1211/1560/2.3652+480)
def z3(a, b): return (850+a/2.0105, 460+b/2.0105)      # potongan sayap kanan
def setang(q, sx, n):
    p = lokal(q, sx, n/1000); return p[0], p[1]+6
def bidangM(q, n=0.):
    """potong sinar dengan bidang speedometer M: asal (0,.385,1.0436), normal (0,.785,.620)"""
    B = lambda a, s, h: np.array([a, .6385-s, h]); O = B(0, .385, 1.0436); N = B(0, .785, .620)-B(0, 0, 0); N /= np.linalg.norm(N); U = np.array([1., 0, 0]); V = np.array([0, 0, 1.]); V = V-N*(V@N); V /= np.linalg.norm(V)
    r = sinar(q); k = ((O+N*n/1000-C)@N)/(r@N); p = C+r*k-O; return p@U*1000, p@V*1000
if __name__ == '__main__':
    KI = dict(rumah=[(455,440),(525,350),(700,260),(820,208),(895,225),(950,300),(985,420),(1040,640),(1010,730),(940,815),(890,865),(810,880),(620,915),(590,860),(545,740),(500,600)],
              dim_muka=[(530,340),(690,262),(750,450),(605,555)], dim_atas=[(525,300),(680,235)], lipat=[(755,545),(980,450)], klakson=[(640,660),(740,570),(850,515),(885,590),(903,690),(890,708),(680,700)], sein=[(690,840),(772,838),(800,900),(745,945),(690,930)], ceruk=[(665,790),(785,775),(800,870),(665,900)], slot=[(882,760),(912,757),(893,855)], ikon=[(748,280),(787,390),(686,772),(793,752),(815,642)])
    KA = dict(rumah=[(640,230),(700,195),(760,205),(1060,335),(1120,400),(1000,780),(940,960),(920,1000),(470,930),(445,860),(455,760),(500,600),(590,350)], tepi_kn=[(1060,335),(890,810)], langkah=[(480,740),(890,810)],
              idl=[(790,235),(940,295),(865,540),(705,440)], idl_patah=[(715,420),(870,495)], ceruk=[(550,790),(845,850),(840,985),(545,940)], starter=[(565,868),(820,890),(780,985),(550,945)], ikon=[(847,308),(826,350),(803,410),(720,930)])
    for nm, D, f, sx in (('KIRI', KI, zk, -1), ('KANAN', KA, zn, 1)):
        for n in (14, 26): print(nm, 'n', n); [print('  %-10s' % k, ' '.join('(%.0f,%.0f)' % setang(f(*q), sx, n) for q in P)) for k, P in D.items()]
    SA = dict(niche=[(605,118),(690,122),(665,245),(480,328)], dasar=[(600,215),(480,328)], lipat=[(150,520),(340,410),(520,330),(640,290),(730,300),(815,325)], batas=[(180,600),(420,430),(560,370),(660,360),(810,400)], tepi_luar=[(705,95),(735,200),(835,262),(800,440),(765,545)], bawah=[(765,545),(600,550),(520,560),(400,640),(340,690)], putih=[(470,25),(480,68),(735,90),(750,65)])
    print('SAYAP bidang M'); [print('  %-10s' % k, ' '.join('(%.0f,%.0f)' % bidangM(z3(*q)) for q in P)) for k, P in SA.items()]

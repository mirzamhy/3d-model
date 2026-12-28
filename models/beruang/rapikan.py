"""Tempelkan mesh hasil retopologi ke medan bentuk dan ratakan sebarannya: python rapikan.py <masuk> <keluar>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
import numpy as np
import tubuh
from bentuk import Paralel
from kuku_telinga import rapatkan  # noqa: E402  (dari ../kuda_perang/parts)


def main():
    d = np.load(sys.argv[1])
    V, F = d["V"].astype(float), d["F"]
    field = Paralel(tubuh.medan)
    e = np.unique(np.sort(np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]), 1), axis=0)
    deg = np.bincount(e.ravel(), minlength=len(V))[:, None]
    for i in range(4):
        V = field.project(V, None, 2, .008)
        if i == 3:
            break
        avg = np.zeros_like(V)
        np.add.at(avg, e[:, 0], V[e[:, 1]])
        np.add.at(avg, e[:, 1], V[e[:, 0]])
        n = field.gradient(V)
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        s = .4 * (avg / deg - V)
        V += s - (s * n).sum(1)[:, None] * n
    # muka dan jari dirapatkan sekali, lalu mata, hidung, dan mulut sekali lagi
    pr = lambda p: field.project(p, None, 5, .004)
    def sv(p):
        q = np.stack([-p[:, 1], p[:, 2]], 1) - tubuh.HIDUNG
        return q @ tubuh.HD, q @ tubuh.HN
    c = V[F].mean(1)
    s, v = sv(c)
    jari = (c[:, 2] < .075) & ((-c[:, 1] > .385) | (-c[:, 1] > -.385) & (-c[:, 1] < -.2))
    telinga = np.linalg.norm((c - tubuh.P(*tubuh.TELINGA)) * 1.0 * [1, 1, 1], axis=1) < .085
    telinga |= np.linalg.norm(c * [-1, 1, 1] - tubuh.P(*tubuh.TELINGA), axis=1) < .085
    V, F = rapatkan(V, F, (s < .215) | jari | telinga, pr)
    c = V[F].mean(1)
    s, v = sv(c)
    mata = (s - tubuh.MATA[0]) ** 2 + (v - tubuh.MATA[1]) ** 2 < .042 ** 2
    V, F = rapatkan(V, F, (s < .118) | mata, pr)
    print("titik", len(V), "muka", len(F))
    # titik yang tidak sampai ke permukaan (lipatan sempit) diratakan dari tetangganya
    e = np.unique(np.sort(np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]), 1), axis=0)
    e = e[e[:, 0] != e[:, 1]]
    buruk = np.abs(field(V)) > .0006
    for a, b in ((0, 1), (1, 0)):
        buruk[e[buruk[e[:, a]], b]] = True
    deg = np.bincount(e.ravel(), minlength=len(V))[:, None]
    for _ in range(40):
        avg = np.zeros_like(V)
        np.add.at(avg, e[:, 0], V[e[:, 1]])
        np.add.at(avg, e[:, 1], V[e[:, 0]])
        V[buruk] += .6 * (avg / deg - V)[buruk]
    print("titik diratakan", buruk.sum())
    r = np.abs(field(V))
    print(f"sisa jarak ke bentuk: rata {r.mean()*1e3:.3f} mm, p99 {np.percentile(r,99)*1e3:.2f} mm, maks {r.max()*1e3:.2f} mm")
    N = field.gradient(V)
    np.savez(sys.argv[2], V=V, F=F, N=N / (np.linalg.norm(N, axis=1)[:, None] + 1e-9))


if __name__ == "__main__":
    main()


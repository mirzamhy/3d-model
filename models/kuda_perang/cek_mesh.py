import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
d = np.load(sys.argv[1]); V, F = d["V"], d["F"]
e = np.sort(np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]), 1); e = e[e[:, 0] != e[:, 1]]
u, c = np.unique(e, axis=0, return_counts=True)
b = u[c != 2]
print("tepi tak wajar", len(b), "sebaran", np.unique(c, return_counts=True))
for p in V[b].mean(1)[:12]: print(p.round(3))
n, l = connected_components(coo_matrix((np.ones(len(u)), u.T), (len(V),) * 2))
print("potongan", n, np.sort(np.bincount(l))[::-1][:6])

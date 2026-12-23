"""Ringkas hasil periksa.py per jenis temuan: python ringkas_periksa.py [glb_v2] [objek ...]"""
import collections, json, re, sys
from pathlib import Path

a = sys.argv[1:] or ["glb_v2"]
h = json.loads((Path(__file__).resolve().parent.parent / a[0] / "info" / "_periksa.json").read_text("utf-8"))
k = collections.defaultdict(lambda: collections.defaultdict(list))
for f, q in h.items():
    o, t = f.split("/")[-1][:-4].rsplit("_", 1)
    if a[1:] and o not in a[1:]:
        continue
    for j, x in q["temuan"]:
        k[j][o, re.sub(r"\\d+x?\\b", "#", x) if j == "roda" else x].append(t[:3])
for j, d in k.items():
    print("==", j)
    c = collections.defaultdict(list)
    for (o, x), t in d.items():
        c[o].append(f"{x} [{','.join(sorted(set(t)))}]")
    for o, x in c.items():
        print("  ", o, len(x), ":", " | ".join(x[:6])[:560])

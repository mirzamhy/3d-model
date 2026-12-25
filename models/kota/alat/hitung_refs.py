"""Isi tabel jumlah foto acuan di obsidian/referensi/Ref-Kota.md dari isi folder refs/: python models/kota/alat/hitung_refs.py"""
import json, re
from pathlib import Path
K = Path(__file__).resolve().parent.parent; N = K.parent.parent / "obsidian/referensi/Ref-Kota.md"
c = {d.name: len(list(d.glob("*.jpg"))) for d in sorted((K / "refs").iterdir()) if d.is_dir()}
yatim = [d for d in c if (f := K / "refs" / d / "credits.json").exists() and {x["file"] for x in json.loads(f.read_text("utf-8"))} != {p.name for p in (K / "refs" / d).glob("*.jpg")}]
kurang = sorted((n, o) for o, n in c.items() if n < 10)
t = f"**{sum(c.values())} foto untuk {len(c)} objek.** {len(c) - len(kurang)} objek punya 10 foto atau lebih."
if kurang:
    t += "\n\nMasih di bawah 10:\n\n| Objek | Foto |\n| :--- | ---: |\n" + "\n".join(f"| {o} | {n} |" for n, o in kurang)
s = N.read_text("utf-8"); s = re.sub(r"(<!-- jumlah:mulai -->).*?(<!-- jumlah:selesai -->)", lambda m: f"{m[1]}\n{t}\n{m[2]}", s, flags=re.S); N.write_text(s, "utf-8", newline="\n")
print(t); print("credits tidak cocok dengan berkas:", yatim)

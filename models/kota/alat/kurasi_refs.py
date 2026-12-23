"""Buang foto acuan yang salah sasaran: python alat/kurasi_refs.py "ruko:01,08 mal:03 ..." ; judulnya masuk tolak.json supaya tidak terunduh lagi."""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "refs"
for b in " ".join(sys.argv[1:]).split():
    oid, _, no = b.partition(":")
    d, buang = R / oid, {f"{n}.jpg" for n in no.split(",")}
    c = json.loads((d / "credits.json").read_text("utf-8"))
    f = d / "tolak.json"
    t = json.loads(f.read_text("utf-8")) if f.exists() else []
    t += [x["title"] for x in c if x["file"] in buang and x["title"] not in t]
    f.write_text(json.dumps(t, ensure_ascii=False, indent=1), "utf-8")
    sisa = [x for x in c if x["file"] not in buang]
    (d / "credits.json").write_text(json.dumps(sisa, ensure_ascii=False, indent=1), "utf-8")
    for x in buang:
        (d / x).unlink(missing_ok=True)
    if len(sisa) < 12:
        print(oid, len(sisa), end="; ")

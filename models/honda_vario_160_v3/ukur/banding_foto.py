"""Sandingkan foto user dengan render dek_foto (diputar sesuai guling kamera). banding_foto.py foto render keluar"""
import sys
from PIL import Image
a, b = Image.open(sys.argv[1]).convert('RGB'), Image.open(sys.argv[2]).convert('RGB').rotate(8.7, resample=3, expand=False)
w, h = b.size; b = b.crop((int(w*.07), int(h*.02), int(w*.93), int(h*.98))); H = 900; a = a.resize((int(a.width*H/a.height), H)); b = b.resize((int(b.width*H/b.height), H)); o = Image.new('RGB', (a.width+b.width, H)); o.paste(a); o.paste(b, (a.width, 0)); o.save(sys.argv[3])

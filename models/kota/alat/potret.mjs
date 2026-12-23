// node models/kota/alat/potret.mjs <keluar.jpg> [--kolom=4] [--lebar=480] [--tinggi=330] [--tanpa-label] petak...
// petak: "glb/kendaraan/mobil_city_detail.glb@tiga@pbr@1" (berkas@sudut@mode@zoom@x,y,z) atau foto "refs/mobil_city/12.jpg".
import fs from 'node:fs'; import path from 'node:path'; import { buka, AKAR } from './peramban.mjs';
const a = process.argv.slice(2), opt = Object.fromEntries(a.filter((x) => x.startsWith('--')).map((x) => x.slice(2).split('='))), [out, ...t] = a.filter((x) => !x.startsWith('--'));
const lengkap = (x) => { const [f, ...r] = x.split('@'); return ['../' + f, ...r].join('@'); };
const h = await buka('models/kota/alat/potret.html');
try {
  const job = { tugas: t.map(lengkap), kolom: Number(opt.kolom ?? 4), lebar: Number(opt.lebar ?? 480), tinggi: Number(opt.tinggi ?? 330), label: 'tanpa-label' in opt ? [] : t.map((x) => path.basename(x.split('@')[0]).replace('.glb', '') + ' ' + (x.split('@').slice(1, 3).join(' '))) };
  const b = await h.jalankan(`window.lembar(${JSON.stringify(job)})`); fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true }); fs.writeFileSync(out, Buffer.from(b, 'base64')); console.log(out, (b.length * 0.75 / 1024 | 0) + ' KB');
} finally { await h.tutup(); }

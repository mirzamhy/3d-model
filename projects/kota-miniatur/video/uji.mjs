// node uji.mjs [kota perkotaan pelabuhan pedesaan]: menjalankan uji tata letak tiap miniatur secara bersamaan.
import { buka } from '../../../models/kota/alat/peramban.mjs';
const L = process.argv.slice(2).length ? process.argv.slice(2) : ['kota', 'perkotaan', 'pelabuhan', 'pedesaan'];
await Promise.all(L.map(async (n) => { const p = await buka(`projects/kota-miniatur/video/index.html?peta=${n}&rekam=1&w=320&h=180&tingkat=semi`, { lebar: 320, tinggi: 180 }); try { console.log(`== ${n}\n` + JSON.stringify(await p.jalankan('uji()'), null, 1).slice(0, 5200)); } catch (e) { console.log(n, 'GALAT', e.message); } finally { await p.tutup(); } }));

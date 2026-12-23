// peramban.mjs: Chrome tanpa jendela + server statis dari akar repo. Dipakai potret.mjs, uji fungsi, dan render miniatur.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
import { spawn } from 'node:child_process'; import { fileURLToPath } from 'node:url';

export const AKAR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
const CHROME = process.env.CHROME_EXE ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const JENIS = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary', '.jpg': 'image/jpeg', '.png': 'image/png', '.css': 'text/css' };

export async function buka(halaman, { lebar = 1280, tinggi = 720, log = true } = {}) {
  const srv = http.createServer((q, r) => {
    const f = path.join(AKAR, decodeURIComponent(new URL(q.url, 'http://x').pathname));
    if (!f.startsWith(AKAR) || /[\\/]\.git([\\/]|$)/.test(f) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) return r.writeHead(404).end();
    r.writeHead(200, { 'content-type': JENIS[path.extname(f).toLowerCase()] ?? 'application/octet-stream', 'cache-control': 'no-store' });
    fs.createReadStream(f).pipe(r);
  });
  await new Promise((r) => srv.listen(0, '127.0.0.1', r));
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'kota-'));
  const ch = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${prof}`, `--window-size=${lebar},${tinggi}`, '--use-gl=angle', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--no-first-run', '--hide-scrollbars', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const port = await new Promise((r, x) => { let b = ''; ch.stderr.on('data', (d) => { b += d; const m = b.match(/127\.0\.0\.1:(\d+)\/devtools/); if (m) r(m[1]); }); ch.on('exit', () => x(new Error('Chrome berhenti: ' + b))); });
  const page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((p) => p.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener('open', r));
  let id = 0; const tunggu = new Map(), galat = [];
  ws.addEventListener('message', (e) => {
    const m = JSON.parse(e.data);
    if (m.method === 'Runtime.consoleAPICalled') { const t = m.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 900); if (['error', 'warning'].includes(m.params.type)) galat.push(t); if (log && (m.params.type !== 'warning')) console.log('[halaman]', t); }
    if (m.method === 'Runtime.exceptionThrown') { const t = m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text; galat.push(t); console.log('[error]', t); }
    tunggu.get(m.id)?.(m); tunggu.delete(m.id);
  });
  const kirim = (method, params = {}) => new Promise((r) => { tunggu.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  const jalankan = async (expression) => { const m = await kirim('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (m.result?.exceptionDetails) throw new Error(m.result.exceptionDetails.exception?.description ?? m.result.exceptionDetails.text); return m.result?.result?.value; };
  const tutup = async () => { ws.close(); ch.kill(); srv.close(); await new Promise((r) => setTimeout(r, 400)); try { fs.rmSync(prof, { recursive: true, force: true }); } catch {} };
  await kirim('Runtime.enable'); await kirim('Emulation.setDeviceMetricsOverride', { width: lebar, height: tinggi, deviceScaleFactor: 1, mobile: false });
  await kirim('Page.navigate', { url: `http://127.0.0.1:${srv.address().port}/${halaman}` });
  try { for (let i = 0; !(await jalankan('!!window.__READY__')); i++) { if (i > 300) throw new Error('halaman tidak siap: ' + galat.join(' | ')); await new Promise((r) => setTimeout(r, 150)); } } catch (e) { await tutup(); throw e; }
  return { jalankan, kirim, tutup, galat, url: `http://127.0.0.1:${srv.address().port}/` };
}

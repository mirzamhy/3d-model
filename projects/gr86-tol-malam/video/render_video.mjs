import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '../../..');
const THREE_ROOT = path.join(REPO_ROOT, 'vendor/three');
const MODELS_ROOT = path.join(REPO_ROOT, 'models');
const CHROME_EXE = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';

const WIDTH = 1280;
const HEIGHT = 720;
const FPS = 30;
const TOTAL_FRAMES = 502; // exact 16.7333s synced 1:1 to Download (39).mp4 audio (audio_ref39_sync.wav)
const DURATION = TOTAL_FRAMES / FPS;

const PREVIEW_MODE = process.argv.includes('--preview');
// 12 keyframes sampling all 8 beat-synced shots + Front-Right 3/4 hero (11.85s) + sustained exhaust backfire peaks (2.50s, 8.45s, 15.85s)
const PREVIEW_TIMES = [0.60, 1.45, 2.50, 4.35, 5.90, 6.85, 8.45, 9.85, 11.85, 13.75, 14.55, 15.85];

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.css': 'text/css',
  '.wav': 'audio/wav',
};

function startStaticServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const reqPath = decodeURIComponent((req.url || '/').split('?')[0]);
      let filePath;
      if (reqPath.startsWith('/three/')) {
        filePath = path.join(THREE_ROOT, reqPath.slice('/three/'.length));
      } else if (reqPath.startsWith('/models/')) {
        filePath = path.join(MODELS_ROOT, reqPath.slice('/models/'.length));
        if (!fs.existsSync(filePath) && reqPath === '/models/toyota_gr86_custom.glb') {
          filePath = path.join(MODELS_ROOT, 'toyota_gr86_custom/toyota_gr86_custom.glb');
        }
      } else {
        filePath = path.join(__dirname, reqPath === '/' ? 'scene.html' : reqPath.slice(1));
      }
      if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
        res.writeHead(404);
        res.end('Not Found: ' + reqPath);
        return;
      }
      const ext = path.extname(filePath).toLowerCase();
      res.writeHead(200, {
        'Content-Type': MIME[ext] || 'application/octet-stream',
        'Cache-Control': 'no-cache',
      });
      fs.createReadStream(filePath).pipe(res);
    });
    server.listen(0, '127.0.0.1', () => {
      resolve({ server, port: server.address().port });
    });
  });
}

function findFreePort() {
  return new Promise((resolve) => {
    const s = net.createServer();
    s.listen(0, '127.0.0.1', () => {
      const p = s.address().port;
      s.close(() => resolve(p));
    });
  });
}

async function waitForPageWs(cdpPort) {
  for (let i = 0; i < 90; i++) {
    await new Promise((r) => setTimeout(r, 150));
    try {
      const res = await fetch(`http://127.0.0.1:${cdpPort}/json/list`);
      const list = await res.json();
      const page = list.find((t) => t.type === 'page' && t.webSocketDebuggerUrl);
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
  }
  throw new Error('Timed out waiting for Chrome CDP endpoint');
}

function createCdpClient(wsUrl) {
  const ws = new WebSocket(wsUrl);
  let nextId = 1;
  const pending = new Map();
  const listeners = new Map();
  const ready = new Promise((resolve, reject) => {
    ws.addEventListener('open', resolve);
    ws.addEventListener('error', reject);
  });
  ws.addEventListener('message', (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) reject(new Error(JSON.stringify(msg.error)));
      else resolve(msg.result);
    } else if (msg.method && listeners.has(msg.method)) {
      for (const fn of listeners.get(msg.method)) fn(msg.params);
    }
  });
  return {
    ready,
    send(method, params = {}) {
      return new Promise((resolve, reject) => {
        const id = nextId++;
        pending.set(id, { resolve, reject });
        ws.send(JSON.stringify({ id, method, params }));
      });
    },
    on(method, fn) {
      if (!listeners.has(method)) listeners.set(method, []);
      listeners.get(method).push(fn);
    },
    close() { ws.close(); },
  };
}

async function main() {
  const { server, port } = await startStaticServer();
  const cdpPort = await findFreePort();
  const chromeProc = spawn(
    CHROME_EXE,
    [
      '--headless=new',
      `--remote-debugging-port=${cdpPort}`,
      '--use-gl=angle',
      '--use-angle=d3d11',
      '--enable-webgl',
      '--ignore-gpu-blocklist',
      '--no-first-run',
      '--no-default-browser-check',
      '--disable-background-timer-throttling',
      '--disable-renderer-backgrounding',
      '--mute-audio',
      `--window-size=${WIDTH},${HEIGHT}`,
      'about:blank',
    ],
    { stdio: ['ignore', 'ignore', 'pipe'] }
  );

  let cdp = null;
  let ffmpegProc = null;
  try {
    const wsUrl = await waitForPageWs(cdpPort);
    cdp = createCdpClient(wsUrl);
    await cdp.ready;

    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    await cdp.send('Log.enable');
    await cdp.send('Emulation.setDeviceMetricsOverride', {
      width: WIDTH,
      height: HEIGHT,
      deviceScaleFactor: 1,
      mobile: false,
    });

    const errors = [];
    cdp.on('Runtime.exceptionThrown', (params) => {
      const txt = params.exceptionDetails?.text || 'Exception';
      const desc = params.exceptionDetails?.exception?.description || '';
      console.error('[PAGE_EXCEPTION]', txt, desc);
      errors.push(`${txt}: ${desc}`);
    });
    cdp.on('Runtime.consoleAPICalled', (params) => {
      const text = (params.args || []).map((a) => a.value ?? a.description ?? '').join(' ');
      if (params.type === 'error') {
        console.error('[CONSOLE_ERROR]', text);
        errors.push(text);
      } else if (params.type === 'log') {
        console.log('[PAGE]', text);
      }
    });

    const url = `http://127.0.0.1:${port}/scene.html?headless=1`;
    await cdp.send('Page.navigate', { url });

    let ready = false;
    for (let i = 0; i < 300; i++) {
      const r = await cdp.send('Runtime.evaluate', {
        expression: 'Boolean(window.__READY__) || (window.__INIT_ERROR__ ? "ERR:" + window.__INIT_ERROR__ : false)',
        returnByValue: true,
      });
      const val = r.result.value;
      if (val === true) { ready = true; break; }
      if (typeof val === 'string' && val.startsWith('ERR:')) {
        throw new Error('Scene init failed: ' + val);
      }
      await new Promise((res) => setTimeout(res, 150));
    }
    if (!ready) throw new Error('Timed out waiting for window.__READY__');
    if (errors.length > 0) throw new Error(`Errors during init:\n${errors.join('\n')}`);

    if (PREVIEW_MODE) {
      const outDir = path.resolve(__dirname, '../frame/preview');
      fs.mkdirSync(outDir, { recursive: true });
      const tStart = performance.now();
      for (const tVal of PREVIEW_TIMES) {
        const tf0 = performance.now();
        await cdp.send('Runtime.evaluate', {
          expression: `window.seek(${tVal.toFixed(4)})`,
          awaitPromise: false,
        });
        const shot = await cdp.send('Page.captureScreenshot', { format: 'png' });
        const name = `t_${tVal.toFixed(2).padStart(5, '0').replace('.', 'p')}s.png`;
        fs.writeFileSync(path.join(outDir, name), Buffer.from(shot.data, 'base64'));
        console.log(`Captured ${name} (${((performance.now() - tf0) / 1000).toFixed(2)}s)`);
      }
      console.log(`PREVIEW DONE: ${PREVIEW_TIMES.length} frames in ${((performance.now() - tStart) / 1000).toFixed(1)}s`);
    } else {
      const audioPath = path.join(__dirname, 'audio/audio_ref39_sync.wav');
      const outMp4 = path.join(__dirname, 'gr86_tol_malam.mp4');
      const tmpMp4 = path.join(__dirname, 'gr86_tol_malam.tmp.mp4');
      if (!fs.existsSync(audioPath)) {
        throw new Error('audio/audio_ref39_sync.wav missing — extract from Download (39).mp4 first');
      }
      ffmpegProc = spawn(
        'ffmpeg',
        [
          '-y',
          '-f', 'image2pipe',
          '-vcodec', 'mjpeg',
          '-framerate', String(FPS),
          '-i', '-',
          '-i', audioPath,
          '-c:v', 'libx264',
          '-preset', 'medium',
          '-crf', '17',
          '-vf', 'scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p',
          '-color_range', 'tv',
          '-colorspace', 'bt709',
          '-color_primaries', 'bt709',
          '-color_trc', 'bt709',
          '-c:a', 'aac',
          '-b:a', '192k',
          '-movflags', '+faststart',
          '-shortest',
          tmpMp4,
        ],
        { stdio: ['pipe', 'ignore', 'pipe'] }
      );
      let ffErr = '';
      ffmpegProc.stderr.on('data', (d) => { ffErr += d.toString(); });
      const ffDone = new Promise((resolve, reject) => {
        ffmpegProc.on('close', (code) => {
          if (code === 0) resolve();
          else reject(new Error(`ffmpeg exited ${code}:\n${ffErr.slice(-2000)}`));
        });
      });

      const tStart = performance.now();
      for (let f = 0; f < TOTAL_FRAMES; f++) {
        const tVal = f / FPS;
        await cdp.send('Runtime.evaluate', {
          expression: `window.seek(${tVal.toFixed(6)})`,
          awaitPromise: false,
        });
        const shot = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95 });
        const buf = Buffer.from(shot.data, 'base64');
        if (!ffmpegProc.stdin.write(buf)) {
          await new Promise((res) => ffmpegProc.stdin.once('drain', res));
        }
        if ((f + 1) % 30 === 0 || f === TOTAL_FRAMES - 1) {
          const el = (performance.now() - tStart) / 1000;
          const rate = el / (f + 1);
          const eta = rate * (TOTAL_FRAMES - f - 1);
          console.log(`Frame ${f + 1}/${TOTAL_FRAMES} (t=${tVal.toFixed(2)}s) | ${rate.toFixed(2)}s/f | elapsed=${el.toFixed(1)}s | eta=${eta.toFixed(1)}s`);
        }
      }
      ffmpegProc.stdin.end();
      await ffDone;
      fs.renameSync(tmpMp4, outMp4);
      const sz = fs.statSync(outMp4).size;
      console.log(`RENDER DONE: ${outMp4} (${(sz / 1048576).toFixed(2)} MB) in ${((performance.now() - tStart) / 1000).toFixed(1)}s`);
    }

    if (errors.length > 0) throw new Error(`Errors during render:\n${errors.join('\n')}`);
  } finally {
    if (cdp) { try { cdp.close(); } catch {} }
    try { chromeProc.kill(); } catch {}
    server.close();
  }
}

main().catch((err) => {
  console.error('RENDER_FAILED:', err);
  process.exit(1);
});

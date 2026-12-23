import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const THREE_ROOT = path.resolve(__dirname, '../../vendor/three');
const MODELS_ROOT = path.resolve(__dirname, '../models');
const REF_AIRCRAFT_ROOT = path.resolve(__dirname, '../references/aircraft');
const CHROME_EXE = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';

const WIDTH = 720;
const HEIGHT = 1280;
const FPS = 30;
const DURATION = 32.0;
const TOTAL_FRAMES = Math.round(FPS * DURATION); // 960 frames

// --preview renders every keyframe; --preview=9.5,24.2 renders only those times.
// Any other argument stops here, so a typo can never start a full render.
const ARGS = process.argv.slice(2);
const PREVIEW_ARG = ARGS.find((a) => a === '--preview' || /^--preview=\d+(\.\d+)?(,\d+(\.\d+)?)*$/.test(a));
// --frames=0-437 renders only that range, silent, to parts/; join the parts with ffmpeg concat + audio.wav.
const RANGE_ARG = ARGS.find((a) => /^--frames=\d+-\d+$/.test(a));
const [F_FROM, F_TO] = RANGE_ARG ? RANGE_ARG.split('=')[1].split('-').map(Number) : [0, TOTAL_FRAMES - 1];
const UNKNOWN_ARGS = ARGS.filter((a) => a !== PREVIEW_ARG && a !== RANGE_ARG);
if (UNKNOWN_ARGS.length) {
  console.error(`Unknown argument: ${UNKNOWN_ARGS.join(' ')}`);
  process.exit(1);
}
if (F_FROM > F_TO || F_TO >= TOTAL_FRAMES) {
  console.error(`Bad frame range: ${F_FROM}-${F_TO}`);
  process.exit(1);
}
const PREVIEW_MODE = Boolean(PREVIEW_ARG);
const PREVIEW_TIMES = PREVIEW_ARG?.includes('=') ? PREVIEW_ARG.split('=')[1].split(',').map(Number) : [1.8, 4.8, 7.0, 8.1, 9.5, 10.8, 12.6, 13.9, 15.6, 17.5, 19.4, 21.8, 24.2, 26.4, 28.9, 31.0];

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.css': 'text/css; charset=utf-8',
  '.wav': 'audio/wav',
  '.wasm': 'application/wasm',
  '.hdr': 'application/octet-stream',
};

function safeResolve(rootDir, relPath) {
  const root = path.resolve(rootDir);
  const resolved = path.resolve(root, relPath);
  if (resolved !== root && !resolved.startsWith(root + path.sep)) {
    return null;
  }
  return resolved;
}

function startStaticServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const reqPath = decodeURIComponent((req.url || '/').split('?')[0]);
      if (reqPath === '/favicon.ico') {
        res.writeHead(204);
        res.end();
        return;
      }

      let filePath = null;
      if (reqPath.startsWith('/three/')) {
        filePath = safeResolve(THREE_ROOT, reqPath.slice('/three/'.length));
      } else if (reqPath.startsWith('/models/')) {
        filePath = safeResolve(MODELS_ROOT, reqPath.slice('/models/'.length));
      } else if (reqPath.startsWith('/ref_aircraft/')) {
        filePath = safeResolve(REF_AIRCRAFT_ROOT, reqPath.slice('/ref_aircraft/'.length));
      } else {
        filePath = safeResolve(__dirname, reqPath === '/' ? 'scene.html' : reqPath.slice(1));
      }

      if (!filePath || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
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
  for (let i = 0; i < 80; i++) {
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
    close() {
      ws.close();
    },
  };
}

async function seekFrame(cdp, tVal, errors) {
  const r = await cdp.send('Runtime.evaluate', {
    expression: `window.seek(${tVal.toFixed(6)})`,
    awaitPromise: false,
  });
  if (r.exceptionDetails) {
    const txt = r.exceptionDetails.text || 'window.seek exception';
    const desc = r.exceptionDetails.exception?.description || '';
    throw new Error(`window.seek(${tVal.toFixed(3)}) failed: ${txt} ${desc}`);
  }
  if (errors.length > 0) {
    throw new Error(`Console/page errors detected:\n${errors.join('\n')}`);
  }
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
      } else if (params.type === 'warning' && text.toLowerCase().includes('webgl')) {
        console.warn('[WEBGL_WARN]', text);
      }
    });
    cdp.on('Log.entryAdded', (params) => {
      const entry = params.entry;
      if (entry && entry.level === 'error') {
        const msg = `[LOG_ERROR] ${entry.source || ''}: ${entry.text || ''} ${entry.url || ''}`.trim();
        console.error(msg);
        errors.push(msg);
      }
    });

    const url = `http://127.0.0.1:${port}/scene.html?headless=1`;
    await cdp.send('Page.navigate', { url });

    // Wait for window.__READY__ === true
    let ready = false;
    for (let i = 0; i < 240; i++) {
      const r = await cdp.send('Runtime.evaluate', {
        expression: 'Boolean(window.__READY__) || (window.__INIT_ERROR__ ? "ERR:" + window.__INIT_ERROR__ : false)',
        returnByValue: true,
      });
      const val = r.result.value;
      if (val === true) {
        ready = true;
        break;
      }
      if (typeof val === 'string' && val.startsWith('ERR:')) {
        throw new Error('Scene init failed: ' + val);
      }
      if (errors.length > 0) {
        throw new Error(`Console/page errors detected during init:\n${errors.join('\n')}`);
      }
      await new Promise((res) => setTimeout(res, 150));
    }
    if (!ready) throw new Error('Timed out waiting for window.__READY__');
    if (errors.length > 0) {
      throw new Error(`Console/page errors detected during init:\n${errors.join('\n')}`);
    }

    if (PREVIEW_MODE) {
      const outDir = path.join(__dirname, 'preview_frames_v4');
      fs.mkdirSync(outDir, { recursive: true });
      const tStart = performance.now();
      for (const tVal of PREVIEW_TIMES) {
        const tf0 = performance.now();
        await seekFrame(cdp, tVal, errors);
        const shot = await cdp.send('Page.captureScreenshot', { format: 'png' });
        const name = `t_${tVal.toFixed(Math.abs(tVal * 10 - Math.round(tVal * 10)) < 1e-6 ? 1 : 3).padStart(4, '0').replace('.', 'p')}s.png`;
        fs.writeFileSync(path.join(outDir, name), Buffer.from(shot.data, 'base64'));
        console.log(`Captured ${name} (${((performance.now() - tf0) / 1000).toFixed(2)}s)`);
      }
      const total = (performance.now() - tStart) / 1000;
      console.log(`PREVIEW DONE: ${PREVIEW_TIMES.length} frames in ${total.toFixed(2)}s (avg ${(total / PREVIEW_TIMES.length).toFixed(2)}s/frame)`);
    } else {
      const audioPath = path.join(__dirname, 'audio.wav');
      const partsDir = path.join(__dirname, 'parts');
      if (RANGE_ARG) fs.mkdirSync(partsDir, { recursive: true });
      const outMp4 = RANGE_ARG
        ? path.join(partsDir, `part_${String(F_FROM).padStart(3, '0')}.mp4`)
        : path.join(__dirname, 'juanda_takeoff_reel.mp4');
      const partMp4 = outMp4.replace(/\.mp4$/, '.part.mp4'); // renamed only when complete
      if (!fs.existsSync(audioPath)) {
        throw new Error('audio.wav missing — run python make_juanda_audio.py first');
      }
      ffmpegProc = spawn(
        'ffmpeg',
        [
          '-y',
          '-f', 'image2pipe',
          '-vcodec', 'mjpeg',
          '-framerate', String(FPS),
          '-i', '-',
          ...(RANGE_ARG ? [] : ['-i', audioPath]),
          '-c:v', 'libx264',
          '-preset', 'medium',
          '-crf', '17',
          // Chrome JPEGs are full-range BT.601; players expect limited-range BT.709
          '-vf', 'scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p',
          '-color_range', 'tv',
          '-colorspace', 'bt709',
          '-color_primaries', 'bt709',
          '-color_trc', 'bt709',
          ...(RANGE_ARG ? [] : ['-c:a', 'aac', '-b:a', '192k']),
          '-movflags', '+faststart',
          '-shortest',
          partMp4,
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
      for (let f = F_FROM; f <= F_TO; f++) {
        const tVal = f / FPS;
        await seekFrame(cdp, tVal, errors);
        const shot = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95 });
        const buf = Buffer.from(shot.data, 'base64');
        if (!ffmpegProc.stdin.write(buf)) {
          await new Promise((res) => ffmpegProc.stdin.once('drain', res));
        }
        if ((f + 1) % 30 === 0 || f === F_TO) {
          const el = (performance.now() - tStart) / 1000;
          const rate = el / (f - F_FROM + 1);
          const eta = rate * (F_TO - f);
          console.log(`Frame ${f + 1}/${F_TO + 1} (t=${tVal.toFixed(2)}s) | ${rate.toFixed(2)}s/frame | elapsed=${el.toFixed(1)}s | eta=${eta.toFixed(1)}s`);
        }
      }
      ffmpegProc.stdin.end();
      await ffDone;
      fs.renameSync(partMp4, outMp4);
      const total = (performance.now() - tStart) / 1000;
      const sz = fs.statSync(outMp4).size;
      console.log(`RENDER DONE: ${outMp4} (${(sz / 1048576).toFixed(2)} MB) in ${total.toFixed(1)}s`);
    }

    if (errors.length > 0) {
      throw new Error(`Console/page errors during render:\n${errors.join('\n')}`);
    }
  } finally {
    if (cdp) { try { cdp.close(); } catch {} }
    if (ffmpegProc && ffmpegProc.exitCode === null) { try { ffmpegProc.kill(); } catch {} }
    try { chromeProc.kill(); } catch {}
    server.close();
  }
}

main().catch((err) => {
  console.error('RENDER_FAILED:', err);
  process.exit(1);
});

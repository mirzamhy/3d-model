#!/usr/bin/env node
/**
 * clay2final CLI — Zero-dependency 3D Animation Production Pipeline
 * Planning -> Previs Clay Playblast -> Class-A Multi-Pass QA -> Deterministic MP4
 *
 * MIT License — Copyright (c) 2026 Mirza Muhyidin (mirzamhy)
 */

import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import net from 'node:net';
import os from 'node:os';
import { spawn, spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import {
  scanModels,
  resolveModelFromCatalog,
  scanCleanableTargets,
  scanVideoProjects,
  writeObsidianCatalog,
  createObsidianProjectNote,
  formatBytes,
  isSameOrInside,
} from './obsidian_bridge.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '..');

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.wasm': 'application/wasm',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.wav': 'audio/wav',
};

function printHelp() {
  console.log(`
clay2final v1.0.0 — 3D Animation Production Pipeline (Blender + Three.js + FFmpeg)

Usage:
  node cli/clay2final.mjs <command> [options]

Commands:
  doctor                                Check Node, Python, Blender, Chrome, FFmpeg, FFprobe
  init <name-or-path> [--template car-reel|character-shot|city-flythrough]
                      [--model <id-or-glb>] [--force] [--obsidian|--no-obsidian]
                                        Scaffold clean reference/model/video/frame project (+ Obsidian note)
  studio [--port 8080] [--project path] Start local Web Studio UI server
  inspect <model.glb> [--out dir] [--all-passes|--zebra|--clay|--wireframe]
                                        Headless Blender GLB audit + Zebra/Clay/Wireframe QA
  breakdown <model.glb> [--out dir] [--palette pastel|mint] [--explode 0.35] [--res 1280x720]
                                        Headless Blender 6-pass + exploded + 5-band wipe
  render <project.json> --mode previs|clay|final [--preview] [--out path] [--fps N] [--res WxH]
                        [--audio wav] [--clean-frames]
                                        Deterministic headless Chrome -> FFmpeg H.264/BT.709 MP4
  verify <video.mp4>                    Validate codec, yuv420p, tv range, bt709, duration & audio
  clean [target-dir] [--all] [--apply] [--include-renders] [--include-drafts]
                                        Audit & safely prune disposable frames/caches (dry-run default)
  catalog [--json] [--write|--no-write] Scan all 3D models & sync Obsidian catalog (--json is read-only)
`);
}

function commandWorks(bin, args = ['--version']) {
  try {
    const r = spawnSync(bin, args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 8000 });
    if (r.error) return null;
    const line = (r.stdout || r.stderr || '').split(/\r?\n/).find((l) => l.trim().length > 0) || 'ok';
    return { bin, version: line.trim() };
  } catch {
    return null;
  }
}

function findBin(envKey, candidates, versionArgs = ['--version']) {
  const list = [];
  if (process.env[envKey]) list.push(process.env[envKey]);
  list.push(...candidates);
  for (const c of list) {
    if (!c) continue;
    if (path.isAbsolute(c) && !fs.existsSync(c)) continue;
    const ok = commandWorks(c, versionArgs);
    if (ok) return ok;
  }
  return null;
}

const findBlender = () => findBin('BLENDER_BIN', [
  'C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe',
  'C:\\Program Files\\Blender Foundation\\Blender 5.1\\blender.exe',
  'C:\\Program Files\\Blender Foundation\\Blender 5.0\\blender.exe',
  '/Applications/Blender.app/Contents/MacOS/Blender',
  'blender',
]);

const findChrome = () => findBin('CHROME_BIN', [
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  'google-chrome',
  'chromium',
]);

const findFfmpeg = () => findBin('FFMPEG_BIN', ['ffmpeg'], ['-version']);
const findFfprobe = () => findBin('FFPROBE_BIN', ['ffprobe'], ['-version']);
const findPython = () => findBin('PYTHON_BIN', ['python', 'python3'], ['--version']);

const VALID_TEMPLATES = ['car-reel', 'character-shot', 'city-flythrough'];
const CLEAN_FORBIDDEN_ROOTS = new Set([
  'obsidian', 'references', 'cli', 'studio', 'tools', 'vendor',
  '.git', 'schemas', 'examples', 'docs', '.github', '.claude',
]);

function getFlag(args, name, fallback = null, { requiredIfPresent = false } = {}) {
  const i = args.indexOf(name);
  if (i < 0) return fallback;
  if (i + 1 >= args.length || args[i + 1].startsWith('--')) {
    if (requiredIfPresent) {
      console.error(`Flag "${name}" requires a value.`);
      process.exit(1);
    }
    return fallback;
  }
  return args[i + 1];
}

async function cmdDoctor() {
  console.log('\nclay2final doctor — Runtime Check\n');
  const checks = [
    ['Node.js', { bin: process.execPath, version: process.version }, true],
    ['Python 3', findPython(), false],
    ['Blender', findBlender(), false],
    ['Chrome/Chromium', findChrome(), true],
    ['FFmpeg', findFfmpeg(), true],
    ['FFprobe', findFfprobe(), true],
  ];
  let hardFail = false;
  for (const [label, res, required] of checks) {
    if (res) console.log(`  [PASS] ${label.padEnd(16)} ${res.version} (${res.bin})`);
    else {
      console.log(`  [${required ? 'FAIL' : 'WARN'}] ${label.padEnd(16)} not found`);
      if (required) hardFail = true;
    }
  }
  console.log('');
  process.exitCode = hardFail ? 1 : 0;
}

function slugify(str) {
  return String(str || '').trim().toLowerCase().replace(/[^a-z0-9_-]+/g, '-').replace(/^-+|-+$/g, '') || 'untitled-project';
}

function getPositionalArgs(args, valueFlags = []) {
  const vf = new Set(valueFlags);
  const out = [];
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (vf.has(a)) { i++; continue; }
    if (a.startsWith('--')) continue;
    out.push(a);
  }
  return out;
}

function resolveProjectServerUrl(projPath) {
  const abs = path.resolve(projPath);
  if (isSameOrInside(abs, REPO_ROOT)) {
    return '/' + path.relative(REPO_ROOT, abs).replace(/\\/g, '/');
  }
  return `/__project__/${path.basename(abs)}`;
}

function cmdInit(args) {
  const positionals = getPositionalArgs(args, ['--template', '--model']);
  const rawTarget = positionals[0];
  if (!rawTarget) {
    console.error('Usage: clay2final init <name-or-path> [--template car-reel|character-shot|city-flythrough] [--model <id-or-glb>] [--force] [--obsidian|--no-obsidian]');
    process.exit(1);
  }
  const template = getFlag(args, '--template', 'car-reel', { requiredIfPresent: true });
  if (!VALID_TEMPLATES.includes(template)) {
    console.error(`Invalid --template "${template}". Choose one of: ${VALID_TEMPLATES.join(', ')}`);
    process.exit(1);
  }
  const modelQuery = getFlag(args, '--model', null, { requiredIfPresent: true });
  const force = args.includes('--force');
  const isBareName = !/[\\/]/.test(rawTarget) && rawTarget !== '.' && rawTarget !== '..';
  const slug = slugify(isBareName ? rawTarget : path.basename(path.resolve(rawTarget)));
  const absDir = isBareName
    ? path.join(REPO_ROOT, 'projects', slug)
    : path.resolve(rawTarget);
  const insideRepo = isSameOrInside(absDir, REPO_ROOT);

  // Overwrite protection & backup on --force
  const existingProjFile = path.join(absDir, 'project.json');
  if (fs.existsSync(existingProjFile)) {
    if (!force) {
      console.error(`Project already exists at: ${absDir}\nPass --force to overwrite (existing files will be backed up first).`);
      process.exit(1);
    }
    const stamp = new Date().toISOString().replace(/[:.]/g, '-');
    const backupDir = path.join(absDir, `.backup-${stamp}`);
    fs.mkdirSync(backupDir, { recursive: true });
    for (const rel of ['project.json', 'README.md', 'reference/reference.md', 'model/build_proxy.py', 'model/build_hero.py', 'video/audio/make_audio.py', 'frame/README.md']) {
      const src = path.join(absDir, rel);
      if (fs.existsSync(src)) {
        const dst = path.join(backupDir, rel);
        fs.mkdirSync(path.dirname(dst), { recursive: true });
        fs.copyFileSync(src, dst);
      }
    }
    console.log(`Backed up existing files to: ${backupDir}`);
  }

  let selectedModel = null;
  if (modelQuery) {
    const resolved = resolveModelFromCatalog(REPO_ROOT, modelQuery);
    if (!resolved) {
      const avail = scanModels(REPO_ROOT).map((m) => m.id).join(', ');
      console.error(`Model "${modelQuery}" not found in catalog.\nAvailable IDs: ${avail}`);
      process.exit(1);
    }
    if (resolved.ambiguous) {
      console.error(`Ambiguous --model "${modelQuery}". Please specify an exact ID:`);
      for (const c of resolved.candidates) console.error(`  - ${c.id} (${c.relPath})`);
      process.exit(1);
    }
    selectedModel = resolved;
  }

  for (const sub of ['reference', 'model', path.join('video', 'audio'), 'frame']) {
    fs.mkdirSync(path.join(absDir, sub), { recursive: true });
  }

  const sampleDir = path.join(REPO_ROOT, 'examples', 'showcase-reel');
  const baseProj = JSON.parse(fs.readFileSync(path.join(sampleDir, 'project.json'), 'utf8'));
  baseProj.name = `${path.basename(absDir)} (${template})`;
  baseProj.folders = {
    reference: 'reference',
    model: 'model',
    video: 'video',
    frame: 'frame',
  };
  baseProj.audio = {
    ...(baseProj.audio || {}),
    path: './video/audio/audio.wav',
  };

  if (selectedModel) {
    baseProj.asset.label = selectedModel.id;
    baseProj.asset.referenceModelId = selectedModel.id;
    baseProj.asset.source = selectedModel.source || 'repo';
    if (insideRepo && isSameOrInside(selectedModel.absPath, REPO_ROOT)) {
      baseProj.asset.glb = path.relative(absDir, selectedModel.absPath).replace(/\\/g, '/');
    } else if (isSameOrInside(selectedModel.absPath, REPO_ROOT)) {
      baseProj.asset.glb = '/' + selectedModel.relPath;
    } else {
      const destGlb = path.join(absDir, 'model', path.basename(selectedModel.absPath));
      if (!fs.existsSync(destGlb)) fs.copyFileSync(selectedModel.absPath, destGlb);
      baseProj.asset.glb = `./model/${path.basename(selectedModel.absPath)}`;
      baseProj.asset.source = 'local-only';
    }
    if (baseProj.asset.source === 'local-only') {
      console.warn(`WARN: Model "${selectedModel.id}" is local-only (gitignored or outside repo). It will not be included in a public GitHub push.`);
    }
  } else if (template === 'character-shot') {
    baseProj.asset.label = 'RobotExpressive (CC0)';
    baseProj.asset.source = 'cc0';
    baseProj.asset.glb = insideRepo
      ? path.relative(absDir, path.join(REPO_ROOT, 'references', 'RobotExpressive.glb')).replace(/\\/g, '/')
      : '/references/RobotExpressive.glb';
    baseProj.asset.normalizeSize = 3.0;
  } else if (template === 'city-flythrough') {
    baseProj.asset.label = 'City Block Proxy';
    baseProj.asset.source = 'repo';
    baseProj.asset.glb = './model/proxy.glb';
    baseProj.shots[0].name = 'Aerial Establish';
    baseProj.shots[1].name = 'Street Canyon Sweep';
  } else {
    baseProj.asset.label = 'ToyCar (CC0)';
    baseProj.asset.source = 'cc0';
    baseProj.asset.glb = insideRepo
      ? path.relative(absDir, path.join(REPO_ROOT, 'references', 'ToyCar.glb')).replace(/\\/g, '/')
      : '/references/ToyCar.glb';
  }

  fs.copyFileSync(path.join(sampleDir, 'assets', 'build_proxy.py'), path.join(absDir, 'model', 'build_proxy.py'));
  fs.copyFileSync(path.join(sampleDir, 'assets', 'build_hero.py'), path.join(absDir, 'model', 'build_hero.py'));
  fs.copyFileSync(path.join(sampleDir, 'audio', 'make_audio.py'), path.join(absDir, 'video', 'audio', 'make_audio.py'));

  const refDoc = `# Reference Sheet — ${baseProj.name}

Store reference photos, orthographic blueprints, moodboards, and proportion notes in this folder (\`reference/\`).

## Reused 3D Model Reference
${selectedModel
    ? `- **Catalog ID:** \`${selectedModel.id}\` (${selectedModel.category}, ${selectedModel.variant})\n- **Source / License:** \`${selectedModel.source}\` · ${selectedModel.licenseNote}\n- **Source GLB:** \`${selectedModel.relPath}\` (${selectedModel.sizeMB.toFixed(2)} MB)\n- **Builder Script:** \`${selectedModel.builderScript || 'N/A'}\`\n- **Obsidian Notes:** ${selectedModel.obsidianNotes?.length ? selectedModel.obsidianNotes.map((n) => `[[${n}]]`).join(', ') : 'None yet'}`
    : `- Template default asset: \`${baseProj.asset.glb}\` (\`${baseProj.asset.source}\`)\n- Run \`node cli/clay2final.mjs catalog\` to browse reusable 3D models.`}

## Reference Checklist
| Angle | File | Source / License |
| :--- | :--- | :--- |
| Side | | |
| Front | | |
| Rear | | |
| Top | | |
| 3/4 Front | | |
| Detail | | |
`;
  fs.writeFileSync(path.join(absDir, 'reference', 'reference.md'), refDoc, 'utf8');

  const projRelDir = insideRepo ? path.relative(REPO_ROOT, absDir).replace(/\\/g, '/') : '.';
  const cliCmdRef = insideRepo ? 'cli/clay2final.mjs' : path.join(REPO_ROOT, 'cli/clay2final.mjs').replace(/\\/g, '/');
  const projJsonRef = insideRepo ? `${projRelDir}/project.json` : './project.json';
  const cleanTargetRef = insideRepo ? projRelDir : '.';

  const frameReadme = `# Disposable Frame Cache (\`frame/\`)

Everything inside this folder (except this \`README.md\`, \`.c2fkeep\`, and contact sheets like \`perbandingan_*\` / \`*_sheet.*\`) stores temporary preview PNGs and scratch frames.
Safe to wipe after your final MP4 is verified:

\`\`\`bash
node ${cliCmdRef} clean "${cleanTargetRef}" --apply
\`\`\`
`;
  fs.writeFileSync(path.join(absDir, 'frame', 'README.md'), frameReadme, 'utf8');

  const shouldSyncObsidian = !args.includes('--no-obsidian') && (
    args.includes('--obsidian') || (insideRepo && fs.existsSync(path.join(REPO_ROOT, 'obsidian')))
  );
  let noteInfo = null;
  if (shouldSyncObsidian) {
    noteInfo = createObsidianProjectNote(REPO_ROOT, {
      slug,
      projectName: baseProj.name,
      template,
      absDir,
      selectedModel,
      projectJson: baseProj,
    });
    baseProj.obsidianNote = `obsidian/notes/${noteInfo.stem}.md`;
  }

  fs.writeFileSync(path.join(absDir, 'project.json'), JSON.stringify(baseProj, null, 2), 'utf8');

  const readme = `# ${baseProj.name}

Generated by \`clay2final init --template ${template}${selectedModel ? ` --model ${selectedModel.id}` : ''}\`.

## Folder Layout
- \`reference/\` — Reference images, blueprints, \`reference.md\` (KEEP)
- \`model/\` — Blender scripts (\`build_proxy.py\`, \`build_hero.py\`), exported \`.glb\` assets (KEEP)
- \`video/\` — \`audio/make_audio.py\` and rendered MP4s (KEEP \`final.mp4\`)
- \`frame/\` — Disposable preview keyframes (SAFE TO PRUNE; drop \`.c2fkeep\` to lock)

## Commands
${template === 'city-flythrough' && !selectedModel ? `\`\`\`powershell\n# Generate ./model/proxy.glb before rendering:\nblender --background --factory-startup --python ${projRelDir === '.' ? 'model/build_proxy.py' : `${projRelDir}/model/build_proxy.py`} -- ${projRelDir === '.' ? 'model/proxy.glb' : `${projRelDir}/model/proxy.glb`}\n\`\`\`\n\n` : ''}\`\`\`powershell
node ${cliCmdRef} studio --project "${projJsonRef}"
node ${cliCmdRef} render "${projJsonRef}" --mode previs
node ${cliCmdRef} render "${projJsonRef}" --mode clay --preview
python ${projRelDir === '.' ? 'video/audio/make_audio.py' : `${projRelDir}/video/audio/make_audio.py`}
node ${cliCmdRef} render "${projJsonRef}" --mode final --clean-frames
node ${cliCmdRef} verify ${projRelDir === '.' ? 'video/final.mp4' : `${projRelDir}/video/final.mp4`}
node ${cliCmdRef} clean "${cleanTargetRef}" --apply
\`\`\`
`;
  fs.writeFileSync(path.join(absDir, 'README.md'), readme, 'utf8');

  if (shouldSyncObsidian) {
    writeObsidianCatalog(REPO_ROOT);
  }

  console.log(`Scaffolded clay2final project (${template}) at: ${absDir}`);
  console.log(`  Folders: reference/  model/  video/audio/  frame/`);
  if (selectedModel) console.log(`  Model  : ${selectedModel.id} (${baseProj.asset.source}) -> ${baseProj.asset.glb}`);
  if (template === 'city-flythrough' && !selectedModel) {
    console.log(`  Next   : Generate ./model/proxy.glb first with Blender:`);
    console.log(`           blender --background --factory-startup --python "${path.join(absDir, 'model', 'build_proxy.py')}" -- "${path.join(absDir, 'model', 'proxy.glb')}"`);
  }
  if (noteInfo) console.log(`  Obsidian: ${noteInfo.notePath} (${noteInfo.created ? 'created' : 'kept existing'})`);
}

function createStaticServer(projectDir = null) {
  return http.createServer((req, res) => {
    let cleanUrl;
    try {
      cleanUrl = decodeURIComponent((req.url || '/').split('?')[0]);
    } catch {
      res.writeHead(400);
      res.end('Bad Request: invalid URL encoding');
      return;
    }
    if (/(^|\/)\.git(\/|$)/i.test(cleanUrl)) {
      res.writeHead(403);
      res.end('Forbidden');
      return;
    }
    let filePath;
    if (projectDir && cleanUrl.startsWith('/__project__/')) {
      const rel = cleanUrl.slice('/__project__/'.length);
      filePath = path.resolve(projectDir, rel);
      if (!isSameOrInside(filePath, projectDir)) { res.writeHead(403); res.end('Forbidden'); return; }
    } else {
      const rel = cleanUrl === '/' ? 'index.html' : cleanUrl.replace(/^\/+/, '');
      filePath = path.resolve(REPO_ROOT, rel);
      if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) {
        filePath = path.join(filePath, 'index.html');
      }
      if (!isSameOrInside(filePath, REPO_ROOT)) { res.writeHead(403); res.end('Forbidden'); return; }
    }
    if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
      res.writeHead(404); res.end('Not found: ' + cleanUrl); return;
    }
    const ext = path.extname(filePath).toLowerCase();
    res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
    fs.createReadStream(filePath).pipe(res);
  });
}

function freePort() {
  return new Promise((res, rej) => {
    const s = net.createServer();
    s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => res(p)); });
    s.on('error', rej);
  });
}

async function cmdStudio(args) {
  const port = Number(getFlag(args, '--port', '8080'));
  const projArg = getFlag(args, '--project', null);
  const absProj = projArg ? path.resolve(projArg) : null;
  const projectDir = absProj && !isSameOrInside(absProj, REPO_ROOT) ? path.dirname(absProj) : null;
  const server = createStaticServer(projectDir);
  server.listen(port, '127.0.0.1', () => {
    const q = absProj ? `?project=${encodeURIComponent(resolveProjectServerUrl(absProj))}` : '';
    console.log(`\nclay2final Web Studio running at:`);
    console.log(`  http://127.0.0.1:${port}/studio/${q}\n`);
    console.log(`Press Ctrl+C to stop.`);
  });
}

function runBlenderScript(scriptRel, extraArgs) {
  const bl = findBlender();
  if (!bl) { console.error('Blender not found. Set BLENDER_BIN or install Blender 5.2.'); process.exit(1); }
  const scriptPath = path.join(REPO_ROOT, scriptRel);
  const r = spawnSync(bl.bin, ['--background', '--factory-startup', '--python', scriptPath, '--', ...extraArgs], { stdio: 'inherit' });
  if (r.status !== 0) process.exit(r.status || 1);
}

function cmdInspect(args) {
  const model = args[0];
  if (!model) { console.error('Usage: clay2final inspect <model.glb> [--out dir] [--all-passes|--zebra|--clay|--wireframe]'); process.exit(1); }
  const outDir = path.resolve(getFlag(args, '--out', path.join(process.cwd(), 'out', 'inspect')));
  const flags = args.slice(1).filter((a) => ['--all-passes', '--zebra', '--clay', '--wireframe'].includes(a));
  if (flags.length === 0) flags.push('--all-passes');
  runBlenderScript('tools/inspect_glb.py', [path.resolve(model), outDir, ...flags]);
  const specFile = path.join(outDir, 'spec.json');
  if (fs.existsSync(specFile)) {
    const sp = JSON.parse(fs.readFileSync(specFile, 'utf8'));
    console.log(`\nInspect Summary: ${sp.summary.total_triangles} tris | ${sp.summary.material_count} mats | min_z=${sp.bounding_box.min[2]} | out=${outDir}`);
  }
}

function cmdBreakdown(args) {
  const model = args[0];
  if (!model) { console.error('Usage: clay2final breakdown <model.glb> [--out dir] [--palette pastel|mint] [--explode 0.35] [--res 1280x720]'); process.exit(1); }
  const outDir = path.resolve(getFlag(args, '--out', path.join(process.cwd(), 'out', 'breakdown')));
  const extra = [path.resolve(model), outDir];
  for (const k of ['--palette', '--explode', '--res', '--angle', '--elev']) {
    const v = getFlag(args, k, null);
    if (v !== null) extra.push(k, v);
  }
  runBlenderScript('tools/blender_cgi_breakdown.py', extra);
}

async function waitForJson(url, timeoutMs = 15000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try { const r = await fetch(url); if (r.ok) return await r.json(); } catch {}
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error('Timed out waiting for ' + url);
}

class CDP {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.openPromise = new Promise((res, rej) => {
      this.ws.addEventListener('open', res, { once: true });
      this.ws.addEventListener('error', rej, { once: true });
    });
    this.ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { res, rej } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        msg.error ? rej(new Error(JSON.stringify(msg.error))) : res(msg.result);
      }
    });
  }
  async send(method, params = {}) {
    await this.openPromise;
    const id = ++this.id;
    return new Promise((res, rej) => {
      this.pending.set(id, { res, rej });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  close() { try { this.ws.close(); } catch {} }
}

async function cmdRender(args) {
  const projPath = args[0] ? path.resolve(args[0]) : null;
  if (!projPath || !fs.existsSync(projPath)) {
    console.error('Usage: clay2final render <project.json> --mode previs|clay|final [--preview] [--out path] [--fps N] [--res WxH] [--audio wav]');
    process.exit(1);
  }
  const mode = getFlag(args, '--mode', 'previs', { requiredIfPresent: true }).toLowerCase();
  if (!['previs', 'clay', 'final'].includes(mode)) {
    console.error(`Invalid --mode "${mode}". Choose previs, clay, or final.`);
    process.exit(1);
  }
  const preview = args.includes('--preview');
  const cleanFrames = args.includes('--clean-frames');
  const proj = JSON.parse(fs.readFileSync(projPath, 'utf8'));
  const projDir = path.dirname(projPath);

  // Pre-flight check: fail fast if referenced GLB asset is missing
  if (proj.asset?.glb) {
    const glbRef = proj.asset.glb;
    const absGlb = glbRef.startsWith('/')
      ? path.resolve(REPO_ROOT, glbRef.replace(/^\/+/, ''))
      : path.resolve(projDir, glbRef);
    if (!fs.existsSync(absGlb)) {
      console.error(`Referenced asset GLB not found: ${absGlb}`);
      if (glbRef.toLowerCase().endsWith('proxy.glb')) {
        console.error(`Generate it first with Blender:\n  blender --background --factory-startup --python "${path.join(projDir, 'model', 'build_proxy.py')}" -- "${absGlb}"`);
      }
      process.exit(1);
    }
  }

  const fps = Number(getFlag(args, '--fps', String(proj.video.fps || 30), { requiredIfPresent: true }));
  const duration = Number(proj.video.duration || 8.0);
  const resFlag = getFlag(args, '--res', null, { requiredIfPresent: true });
  let width = proj.video.width || 1280;
  let height = proj.video.height || 720;
  if (resFlag) {
    const [rw, rh] = resFlag.toLowerCase().split('x').map(Number);
    width = rw; height = rh;
  } else if (mode === 'previs') {
    const s = proj.video.previsScale || 0.5;
    width = Math.max(2, Math.floor((width * s) / 2) * 2);
    height = Math.max(2, Math.floor((height * s) / 2) * 2);
  }
  width -= width % 2;
  height -= height % 2;

  const hasFrameDir = fs.existsSync(path.join(projDir, 'frame'));
  const hasVideoDir = fs.existsSync(path.join(projDir, 'video'));
  const defaultOut = preview
    ? (hasFrameDir ? path.join(projDir, 'frame', `preview_${mode}`) : path.join(process.cwd(), 'out', `preview_${mode}`))
    : (hasVideoDir ? path.join(projDir, 'video', `${mode}.mp4`) : path.join(process.cwd(), 'out', `${mode}.mp4`));
  const outPath = path.resolve(getFlag(args, '--out', defaultOut));
  const audioFlag = getFlag(args, '--audio', null);
  const audioPath = audioFlag
    ? path.resolve(audioFlag)
    : proj.audio?.path && fs.existsSync(path.resolve(projDir, proj.audio.path))
      ? path.resolve(projDir, proj.audio.path)
      : null;

  const chromeBin = findChrome();
  const ffmpegBin = preview ? null : findFfmpeg();
  if (!chromeBin) { console.error('Chrome/Chromium not found. Set CHROME_BIN.'); process.exit(1); }
  if (!preview && !ffmpegBin) { console.error('FFmpeg not found. Set FFMPEG_BIN or install ffmpeg.'); process.exit(1); }

  const server = createStaticServer(projDir);
  const port = await freePort();
  const cdpPort = await freePort();
  await new Promise((res) => server.listen(port, '127.0.0.1', res));

  const tmpProfile = fs.mkdtempSync(path.join(os.tmpdir(), 'c2f-chrome-'));
  const chromeArgs = [
    '--headless=new',
    `--remote-debugging-port=${cdpPort}`,
    `--user-data-dir=${tmpProfile}`,
    `--window-size=${width},${height}`,
    '--disable-gpu-sandbox',
    '--ignore-gpu-blocklist',
    '--enable-webgl',
    '--use-gl=angle',
    ...(process.platform === 'win32' ? ['--use-angle=d3d11'] : []),
    '--no-first-run',
    'about:blank',
  ];
  const chrome = spawn(chromeBin.bin, chromeArgs, { stdio: 'ignore' });
  const chromeExit = new Promise((res) => chrome.once('exit', res));
  const tStart = Date.now();
  let tmpOutPath = null;

  try {
    await waitForJson(`http://127.0.0.1:${cdpPort}/json/version`);
    const list = await waitForJson(`http://127.0.0.1:${cdpPort}/json/list`);
    const page = list.find((t) => t.type === 'page') || list[0];
    const cdp = new CDP(page.webSocketDebuggerUrl);
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    await cdp.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });

    const projServerUrl = resolveProjectServerUrl(projPath);
    const navUrl = `http://127.0.0.1:${port}/studio/index.html?render=1&hud=0&mode=${mode}&burnin=${mode === 'final' ? '0' : '1'}&project=${encodeURIComponent(projServerUrl)}`;
    await cdp.send('Page.navigate', { url: navUrl });

    const waitStart = Date.now();
    let ready = false;
    while (Date.now() - waitStart < 45000) {
      const r = await cdp.send('Runtime.evaluate', { expression: 'Boolean(window.__ready)', returnByValue: true });
      if (r.result?.value === true) { ready = true; break; }
      await new Promise((r) => setTimeout(r, 200));
    }
    if (!ready) throw new Error('Timed out waiting for clay2final studio window.__ready');

    await cdp.send('Runtime.evaluate', {
      expression: `window.setRenderConfig({ mode: ${JSON.stringify(mode)}, width: ${width}, height: ${height}, burnIn: ${mode !== 'final'}, t: 0 })`,
      awaitPromise: true,
    });

    if (preview) {
      fs.mkdirSync(outPath, { recursive: true });
      const sampleFracs = [0.05, 0.20, 0.38, 0.56, 0.74, 0.92];
      const thumbs = [];
      for (let i = 0; i < sampleFracs.length; i++) {
        const ts = Number((sampleFracs[i] * duration).toFixed(2));
        await cdp.send('Runtime.evaluate', { expression: `window.seek(${ts})` });
        const shot = await cdp.send('Page.captureScreenshot', { format: 'png' });
        const name = `kf_${i + 1}_${ts.toFixed(2).replace('.', 'p')}s.png`;
        fs.writeFileSync(path.join(outPath, name), Buffer.from(shot.data, 'base64'));
        thumbs.push({ name, ts });
        console.log(`Captured preview ${name}`);
      }
      const html = `<!doctype html><html><head><meta charset="utf-8"><title>clay2final preview (${mode})</title><style>body{background:#0b0e14;color:#eef2f7;font-family:system-ui;margin:20px}h1{font-size:18px}div.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}figure{margin:0;background:#141a26;border:1px solid #263147;border-radius:8px;overflow:hidden}img{width:100%;display:block}figcaption{padding:8px 10px;font-size:12px;color:#9eb0c8}</style></head><body><h1>clay2final Preview · ${proj.name} (${mode}, ${width}x${height})</h1><div class="g">${thumbs.map((x) => `<figure><img src="${x.name}"><figcaption>${x.name} — t=${x.ts}s</figcaption></figure>`).join('')}</div></body></html>`;
      fs.writeFileSync(path.join(outPath, 'storyboard.html'), html);
      console.log(`Preview storyboard: ${path.join(outPath, 'storyboard.html')}`);
    } else {
      fs.mkdirSync(path.dirname(outPath), { recursive: true });
      tmpOutPath = `${outPath}.tmp.mp4`;
      const totalFrames = Math.max(1, Math.round(fps * duration));
      const ffArgs = [
        '-y',
        '-f', 'image2pipe',
        '-vcodec', 'mjpeg',
        '-framerate', String(fps),
        '-i', '-',
        ...(audioPath ? ['-i', audioPath] : []),
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v', 'libx264',
        '-preset', 'medium',
        '-crf', mode === 'previs' ? '22' : '17',
        '-pix_fmt', 'yuv420p',
        '-color_range', 'tv',
        '-colorspace', 'bt709',
        '-color_primaries', 'bt709',
        '-color_trc', 'bt709',
        ...(audioPath ? ['-c:a', 'aac', '-b:a', '192k', '-shortest'] : ['-an']),
        '-movflags', '+faststart',
        tmpOutPath,
      ];
      console.log(`Rendering ${totalFrames} frames (${width}x${height} @ ${fps}fps, mode=${mode}) -> ${outPath}`);
      const ff = spawn(ffmpegBin.bin, ffArgs, { stdio: ['pipe', 'ignore', 'pipe'] });
      let ffErr = '';
      let ffClosed = false;
      ff.stderr.on('data', (d) => { ffErr += d.toString(); });
      ff.stdin.on('error', () => {});
      const ffDone = new Promise((res, rej) => {
        ff.on('error', (err) => { ffClosed = true; rej(err); });
        ff.on('close', (code) => {
          ffClosed = true;
          code === 0 ? res() : rej(new Error(`FFmpeg exited ${code}: ${ffErr.slice(-400)}`));
        });
      });

      try {
        for (let f = 0; f < totalFrames; f++) {
          if (ffClosed) { await ffDone; break; }
          await cdp.send('Runtime.evaluate', { expression: `window.seek(${(f / fps).toFixed(6)})` });
          const shot = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: mode === 'previs' ? 86 : 94 });
          const buf = Buffer.from(shot.data, 'base64');
          if (!ff.stdin.write(buf)) {
            await Promise.race([
              new Promise((res) => ff.stdin.once('drain', res)),
              ffDone,
            ]);
          }
          if ((f + 1) % Math.max(1, Math.round(totalFrames / 8)) === 0 || f === totalFrames - 1) {
            process.stdout.write(`  frame ${f + 1}/${totalFrames} (${Math.round(((f + 1) / totalFrames) * 100)}%)\n`);
          }
        }
        if (!ffClosed) ff.stdin.end();
        await ffDone;
        fs.renameSync(tmpOutPath, outPath);
        tmpOutPath = null;
      } catch (err) {
        if (tmpOutPath && fs.existsSync(tmpOutPath)) {
          try { fs.rmSync(tmpOutPath, { force: true }); } catch {}
        }
        throw err;
      }
      const mb = (fs.statSync(outPath).size / (1024 * 1024)).toFixed(2);
      console.log(`Done in ${((Date.now() - tStart) / 1000).toFixed(1)}s -> ${outPath} (${mb} MB)`);
      if (cleanFrames && mode === 'final' && hasFrameDir) {
        const frameRoot = path.join(projDir, 'frame');
        let freed = 0;
        for (const ent of fs.readdirSync(frameRoot, { withFileTypes: true })) {
          if (ent.isDirectory() && ent.name.startsWith('preview_')) {
            const p = path.join(frameRoot, ent.name);
            const scan = scanCleanableTargets(p, REPO_ROOT, { includeDrafts: false });
            for (const item of scan.tier2) {
              try {
                fs.rmSync(item.absPath, { recursive: true, force: true, maxRetries: 5, retryDelay: 150 });
                freed += item.sizeBytes;
              } catch {}
            }
            try {
              if (fs.existsSync(p) && fs.readdirSync(p).length === 0) fs.rmdirSync(p);
            } catch {}
          }
        }
        if (freed > 0) console.log(`Cleaned preview frames (${formatBytes(freed)} freed).`);
      }
    }
    cdp.close();
  } finally {
    try { chrome.kill(); } catch {}
    await Promise.race([chromeExit, new Promise((r) => setTimeout(r, 3000))]);
    server.close();
    try {
      fs.rmSync(tmpProfile, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 });
    } catch (e) {
      console.warn(`WARN: Could not remove temp Chrome profile ${tmpProfile}: ${e.message}`);
    }
  }
}

function cmdVerify(args) {
  const file = args[0] ? path.resolve(args[0]) : null;
  if (!file || !fs.existsSync(file)) { console.error('Usage: clay2final verify <video.mp4>'); process.exit(1); }
  const fp = findFfprobe();
  if (!fp) { console.error('ffprobe not found.'); process.exit(1); }
  const r = spawnSync(fp.bin, ['-v', 'error', '-print_format', 'json', '-show_format', '-show_streams', file], { encoding: 'utf8' });
  if (r.status !== 0) { console.error(r.stderr); process.exit(1); }
  const info = JSON.parse(r.stdout);
  const v = info.streams.find((s) => s.codec_type === 'video');
  const a = info.streams.find((s) => s.codec_type === 'audio');
  const rows = [
    ['Video codec', v?.codec_name, v?.codec_name === 'h264'],
    ['Pixel format', v?.pix_fmt, v?.pix_fmt === 'yuv420p'],
    ['Color range', v?.color_range, v?.color_range === 'tv'],
    ['Color space', v?.color_space, v?.color_space === 'bt709'],
    ['Resolution', `${v?.width}x${v?.height}`, Boolean(v?.width && v?.height)],
    ['Duration', `${Number(info.format.duration).toFixed(3)}s`, Number(info.format.duration) > 0],
    ['Audio', a ? `${a.codec_name} ${a.sample_rate}Hz ${a.channels}ch` : 'none', !a || Number(a.sample_rate) === 48000],
  ];
  console.log(`\nclay2final verify — ${path.basename(file)}\n`);
  let failed = false;
  for (const [k, val, ok] of rows) {
    console.log(`  [${ok ? 'PASS' : 'FAIL'}] ${k.padEnd(14)} ${val}`);
    if (!ok) failed = true;
  }
  console.log('');
  process.exitCode = failed ? 1 : 0;
}

function printCleanBucket(label, items, bytes, statusTag = '') {
  console.log(`\n  ${label} (${items.length} items, ${formatBytes(bytes)})${statusTag ? ` [${statusTag}]` : ''}:`);
  if (items.length === 0) {
    console.log('    (none)');
  } else {
    for (const item of items.slice(0, 25)) {
      console.log(`    ${formatBytes(item.sizeBytes).padStart(10)}  ${item.relPath}  [${item.reason}]`);
    }
    if (items.length > 25) console.log(`    ... +${items.length - 25} more items`);
  }
}

function cmdClean(args) {
  const apply = args.includes('--apply');
  const includeAll = args.includes('--all');
  const includeRenders = args.includes('--include-renders');
  const includeDrafts = args.includes('--include-drafts');
  const positionals = getPositionalArgs(args, []);
  const targetDir = path.resolve(positionals[0] || REPO_ROOT);
  if (!fs.existsSync(targetDir)) {
    console.error(`Target directory not found: ${targetDir}`);
    process.exit(1);
  }

  for (const prot of CLEAN_FORBIDDEN_ROOTS) {
    const protPath = path.join(REPO_ROOT, prot);
    if (isSameOrInside(targetDir, protPath)) {
      console.error(`Refusing to clean inside protected folder: ${protPath}`);
      process.exit(1);
    }
  }

  const isRepoRoot = process.platform === 'win32'
    ? targetDir.toLowerCase() === REPO_ROOT.toLowerCase()
    : targetDir === REPO_ROOT;

  if (apply && isRepoRoot && !includeAll) {
    console.error('Refusing to apply clean on entire repository root without --all.');
    console.error('Specify a project directory, or pass: node cli/clay2final.mjs clean --all --apply');
    process.exit(1);
  }
  if (apply && !isSameOrInside(targetDir, REPO_ROOT) && !fs.existsSync(path.join(targetDir, 'project.json'))) {
    console.error(`Refusing to apply clean outside repo without project.json: ${targetDir}`);
    process.exit(1);
  }

  const report = scanCleanableTargets(targetDir, REPO_ROOT, { includeDrafts, includeRenders });
  console.log(`\nclay2final clean — Storage Audit (${apply ? 'APPLY' : 'DRY RUN'})\n`);
  console.log(`  Target       : ${report.targetDir}`);
  console.log(`  Total scanned: ${formatBytes(report.totalBytes)}`);

  printCleanBucket('Tier 2 — Safe disposable preview/verify frames & caches', report.tier2, report.tier2Bytes, 'SELECTED');
  printCleanBucket('Tier 2b — Expensive render sequences (e.g. Blender frames/)', report.tier2b, report.tier2bBytes, includeRenders ? 'SELECTED' : 'SKIPPED unless --include-renders');
  printCleanBucket('Tier 3 — Superseded drafts & script-referenced WAVs', report.tier3, report.tier3Bytes, includeDrafts ? 'SELECTED' : 'SKIPPED unless --include-drafts');
  printCleanBucket('Perlu Tinjauan Manual (NEVER auto-deleted)', report.reviewNeeded, report.reviewNeededBytes, 'PROTECTED');

  console.log('\n  Protected (NEVER deleted): project.json, *.py, *.js, *.mjs, *.glb, reference/, model/, video/final*.mp4, .c2fkeep, comparison sheets, obsidian/\n');

  const toDelete = [
    ...report.tier2,
    ...(includeRenders ? report.tier2b : []),
    ...(includeDrafts ? report.tier3 : []),
  ];
  if (!apply) {
    console.log(`DRY RUN — no files deleted. Reclaimable now: ${formatBytes(report.reclaimableBytes)} (all tiers max: ${formatBytes(report.tier2Bytes + report.tier2bBytes + report.tier3Bytes)}).`);
    const flags = [
      isRepoRoot ? '--all' : null,
      '--apply',
      includeRenders ? '--include-renders' : null,
      includeDrafts ? '--include-drafts' : null,
    ].filter(Boolean).join(' ');
    console.log(`To apply: node cli/clay2final.mjs clean ${isRepoRoot ? '' : `"${targetDir}" `}${flags}\n`);
    return;
  }

  let freed = 0;
  let removed = 0;
  let failures = 0;
  for (const item of toDelete) {
    if (!fs.existsSync(item.absPath)) continue;
    try {
      fs.rmSync(item.absPath, { recursive: true, force: true, maxRetries: 5, retryDelay: 150 });
      freed += item.sizeBytes;
      removed++;
    } catch (err) {
      failures++;
      console.error(`  [FAIL] ${item.relPath}: ${err.message}`);
    }
  }
  console.log(`Deleted ${removed} item(s). Freed ${formatBytes(freed)}.${failures ? ` (${failures} failed)` : ''}\n`);
  if (failures > 0) process.exitCode = 1;
}

function cmdCatalog(args) {
  const asJson = args.includes('--json');
  const forceWrite = args.includes('--write');
  const noWrite = args.includes('--no-write') || (asJson && !forceWrite);

  let result;
  if (noWrite) {
    result = {
      outPath: null,
      models: scanModels(REPO_ROOT),
      projects: scanVideoProjects(REPO_ROOT),
      storage: scanCleanableTargets(REPO_ROOT, REPO_ROOT, { includeDrafts: false, includeRenders: false }),
    };
  } else {
    result = writeObsidianCatalog(REPO_ROOT);
  }

  if (asJson) {
    console.log(JSON.stringify({
      outPath: result.outPath,
      modelCount: result.models.length,
      models: result.models.map(({ absPath, builderAbsPath, previewAbsPath, ...rest }) => rest),
      projects: {
        standardized: result.projects.standardized.map(({ absDir, ...r }) => r),
        legacy: result.projects.legacy.map(({ absDir, ...r }) => r),
      },
      storageSummary: {
        totalBytes: result.storage.totalBytes,
        tier2Bytes: result.storage.tier2Bytes,
        tier2bBytes: result.storage.tier2bBytes,
        tier3Bytes: result.storage.tier3Bytes,
        reviewNeededBytes: result.storage.reviewNeededBytes,
        topFolders: result.storage.topFolders,
      },
    }, null, 2));
    return;
  }

  console.log(`\nclay2final catalog — ${result.models.length} 3D model(s) indexed\n`);
  for (const m of result.models) {
    const tris = m.triangles !== null ? `${m.triangles.toLocaleString('en-US')} tris` : '-';
    const mats = m.materials !== null ? `${m.materials} mat` : '-';
    console.log(`  ${m.id.padEnd(22)} ${m.sizeMB.toFixed(2).padStart(6)} MB  ${tris.padStart(14)}  ${mats.padStart(8)}  [${m.source}] ${m.relPath}`);
  }
  console.log(`\nStorage: total=${formatBytes(result.storage.totalBytes)} | tier2=${formatBytes(result.storage.tier2Bytes)} | tier2b=${formatBytes(result.storage.tier2bBytes)} | tier3=${formatBytes(result.storage.tier3Bytes)} | review=${formatBytes(result.storage.reviewNeededBytes)}`);
  if (result.outPath) {
    console.log(`Obsidian catalog updated: ${result.outPath}\n`);
  } else {
    console.log('(Obsidian write skipped)\n');
  }
}

const [cmd, ...rest] = process.argv.slice(2);
switch (cmd) {
  case 'doctor': await cmdDoctor(); break;
  case 'init': cmdInit(rest); break;
  case 'studio': await cmdStudio(rest); break;
  case 'inspect': cmdInspect(rest); break;
  case 'breakdown': cmdBreakdown(rest); break;
  case 'render': await cmdRender(rest); break;
  case 'verify': cmdVerify(rest); break;
  case 'clean': cmdClean(rest); break;
  case 'catalog': case 'obsidian': cmdCatalog(rest); break;
  case '--help': case '-h': case undefined: printHelp(); break;
  default:
    console.error(`Unknown command: ${cmd}`);
    printHelp();
    process.exit(1);
}

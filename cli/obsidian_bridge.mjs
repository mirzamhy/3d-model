/**
 * clay2final Obsidian Bridge, GLB Cataloger & Storage Retention Auditor
 * Zero external dependencies — Node.js 20+ built-ins only.
 *
 * MIT License — Copyright (c) 2026 Mirza Muhyidin (mirzamhy)
 */

import fs from 'node:fs';
import path from 'node:path';

const GLB_MAGIC = 0x46546c67; // "glTF"
const GLB_JSON_CHUNK = 0x4e4f534a; // "JSON"

const MODEL_SCAN_SKIP_DIRS = new Set([
  '.git',
  'node_modules',
  '_site',
  'out',
  'vendor',
  '.claude',
  'obsidian',
  'studio',
  'tools',
  'schemas',
  'docs',
  'cli',
  '.github',
]);

const CLEAN_PROTECTED_DIRS = new Set([
  '.git',
  'node_modules',
  'obsidian',
  'vendor',
  'cli',
  'studio',
  'tools',
  'schemas',
  'references',
  'examples',
  'docs',
  '.github',
  '.claude',
]);

const CLEAN_PROTECTED_SUBTREES = new Set([
  'reference',
  'model',
]);

const EXPENSIVE_RENDER_DIR_PATTERNS = [
  /^frames$/i,
  /^render_frames.*$/i,
];

const PREVIEW_FRAME_DIR_PATTERNS = [
  /^preview_frames$/i,
  /^preview_frames_.*$/i,
  /^verify_frames$/i,
  /^verify_frames_.*$/i,
];

const PARTS_DIR_PATTERNS = [
  /^parts$/i,
  /^parts_real$/i,
];

const PROTECTED_BULK_EXTENSIONS = new Set([
  '.glb',
  '.gltf',
  '.blend',
  '.py',
  '.js',
  '.mjs',
  '.json',
]);

const PARTS_ALLOWED_EXTENSIONS = new Set(['.mp4', '.txt', '.log']);

const EVIDENCE_FILE_PATTERN = /^(perbandingan_.*|.*_sheet\.(png|jpe?g|webp)|storyboard\.html)$/i;
const RAW_FRAME_FILE_PATTERN = /^(t_|kf_|f_|frame_).*\.(png|jpe?g)$/i;

const DRAFT_MP4_PATTERNS = [
  /^previs\.mp4$/i,
  /^clay\.mp4$/i,
  /_v\d+\.mp4$/i,
  /_draft.*\.mp4$/i,
  /^cuplikan_.*\.mp4$/i,
];

const AUDIO_GEN_PATTERN = /^make.*audio.*\.py$/i;
const LOCAL_ONLY_PATH_PATTERN = /^(models\/(rb20|rb33_verstappen|w11_hamilton)|final-lap|dan-cooper)\//i;

const STUDY_HINTS = {
  ferrari: 'study_ferrari',
  robotexpressive: 'study_robot',
  a320_nologo: 'study_a320',
  b737_nologo: 'study_b737',
};

const KNOWN_OBSIDIAN_EMBEDS = {
  skyline_r34: 'attachments/gaya/realistis_skyline.jpg',
  skyline_r34_clay: 'attachments/gaya/clay-pastel_skyline.jpg',
  walle: 'attachments/gaya/realistis_walle.jpg',
  rb20: 'attachments/rb20_photo_match.png',
  b737_garuda: 'attachments/b737_front.png',
  terminal1_juanda: 'attachments/t1_airside.png',
  terminal2_juanda: 'attachments/t2_3q.png',
  atc_tower_juanda: 'attachments/atc_full.png',
  ferrari: 'attachments/cgi-breakdown/blender_5pass_breakdown_ferrari.jpg',
};

const KNOWN_OBSIDIAN_NOTES = {
  skyline_r34: ['Ref-Skyline-R34', '03-Proyek-Skyline-R34-dan-WALLE'],
  skyline_r34_clay: ['Ref-Skyline-R34', '03-Proyek-Skyline-R34-dan-WALLE'],
  walle: ['Ref-WALL-E', '03-Proyek-Skyline-R34-dan-WALLE'],
  rb20: ['12-Proyek-F1-Red-Bull-RB20'],
  rb33_verstappen: ['Ref-F1-Abu-Dhabi-2021', '13-Proyek-The-Final-Lap'],
  w11_hamilton: ['Ref-F1-Abu-Dhabi-2021', '13-Proyek-The-Final-Lap'],
  w11_hamilton_clay: ['Ref-F1-Abu-Dhabi-2021', '13-Proyek-The-Final-Lap'],
  car: ['Ref-F1-Abu-Dhabi-2021', '13-Proyek-The-Final-Lap'],
  cendol44: ['Ref-F1-Abu-Dhabi-2021', '13-Proyek-The-Final-Lap'],
  b737_garuda: ['Ref-B737-800-Garuda', '05-Garuda-B737-4K-Livery-dan-Geometri'],
  terminal1_juanda: ['04-Proyek-Bandara-Juanda-3D-Assets'],
  terminal2_juanda: ['04-Proyek-Bandara-Juanda-3D-Assets'],
  atc_tower_juanda: ['04-Proyek-Bandara-Juanda-3D-Assets'],
  gedung_radar: ['04-Proyek-Bandara-Juanda-3D-Assets'],
  south_smr_tower: ['04-Proyek-Bandara-Juanda-3D-Assets'],
  juanda_landmarks: ['04-Proyek-Bandara-Juanda-3D-Assets'],
  gse_props: ['04-Proyek-Bandara-Juanda-3D-Assets'],
  airport_life: ['04-Proyek-Bandara-Juanda-3D-Assets'],
  vehicles: ['04-Proyek-Bandara-Juanda-3D-Assets'],
  A320_nologo: ['04-Proyek-Bandara-Juanda-3D-Assets'],
  B737_nologo: ['Ref-B737-800-Garuda', '04-Proyek-Bandara-Juanda-3D-Assets'],
  ferrari: ['21-Breakdown-Clay-MatCap-dan-Pass-CGI'],
};

const LEGACY_VIDEO_PROJECTS = [
  { dir: 'video-skyline', label: 'Nissan Skyline GT-R R34 Reel', note: '10-Bedah-Recreate-Video-Contoh-Skyline-R34', finalHint: 'skyline_r34_reel.mp4' },
  { dir: 'juanda-airport', label: 'Bandara Internasional Juanda v3', note: '11-Bedah-Recreate-Video-Bandara-Juanda', finalHint: 'video/juanda_takeoff_reel.mp4' },
  { dir: 'final-lap', label: 'The Final Lap (Abu Dhabi 2021)', note: '13-Proyek-The-Final-Lap', finalHint: 'final_lap_clay_to_real_lose_my_mind.mp4' },
  { dir: 'dan-cooper', label: 'Film Dokumenter Dan Cooper (65s)', note: '20-Film-Dan-Cooper', finalHint: 'dan_cooper_1menit.mp4' },
];

const CATEGORY_ORDER = [
  'Mobil / Otomotif',
  'F1 / Motorsport',
  'Pesawat & Bandara',
  'Karakter / Robot',
  'Sample CC0',
  'Referensi Lokal',
  'Proyek Video',
];

export function formatBytes(bytes) {
  const b = Number(bytes) || 0;
  if (b >= 1024 * 1024 * 1024) return `${(b / (1024 * 1024 * 1024)).toFixed(2)} GB`;
  if (b >= 1024 * 1024) return `${(b / (1024 * 1024)).toFixed(2)} MB`;
  if (b >= 1024) return `${(b / 1024).toFixed(1)} KB`;
  return `${b} B`;
}

export function toFileUrl(absPath) {
  const norm = path.resolve(absPath).replace(/\\/g, '/');
  const encoded = norm.split('/').map((seg, i) => (i === 0 && /^[A-Za-z]:$/.test(seg) ? seg : encodeURIComponent(seg))).join('/');
  return norm.startsWith('/') ? `file://${encoded}` : `file:///${encoded}`;
}

export function isSameOrInside(child, parent) {
  const c = path.resolve(child);
  const p = path.resolve(parent);
  if (process.platform === 'win32') {
    const cl = c.toLowerCase();
    const pl = p.toLowerCase();
    return cl === pl || cl.startsWith(pl.endsWith('\\') ? pl : `${pl}\\`);
  }
  return c === p || c.startsWith(plEnsureSep(p));
}

function plEnsureSep(p) {
  return p.endsWith(path.sep) ? p : `${p}${path.sep}`;
}

export function dirSize(absDir) {
  let total = 0;
  let stack = [absDir];
  while (stack.length > 0) {
    const cur = stack.pop();
    let entries;
    try {
      entries = fs.readdirSync(cur, { withFileTypes: true });
    } catch {
      continue;
    }
    for (const ent of entries) {
      const full = path.join(cur, ent.name);
      if (ent.isDirectory()) stack.push(full);
      else if (ent.isFile()) {
        try { total += fs.statSync(full).size; } catch {}
      }
    }
  }
  return total;
}

function mat4FromNode(node) {
  if (Array.isArray(node.matrix) && node.matrix.length === 16) return node.matrix;
  const t = node.translation || [0, 0, 0];
  const r = node.rotation || [0, 0, 0, 1];
  const s = node.scale || [1, 1, 1];
  const [x, y, z, w] = r;
  const x2 = x + x, y2 = y + y, z2 = z + z;
  const xx = x * x2, xy = x * y2, xz = x * z2;
  const yy = y * y2, yz = y * z2, zz = z * z2;
  const wx = w * x2, wy = w * y2, wz = w * z2;
  return [
    (1 - (yy + zz)) * s[0], (xy + wz) * s[0], (xz - wy) * s[0], 0,
    (xy - wz) * s[1], (1 - (xx + zz)) * s[1], (yz + wx) * s[1], 0,
    (xz + wy) * s[2], (yz - wx) * s[2], (1 - (xx + yy)) * s[2], 0,
    t[0], t[1], t[2], 1,
  ];
}

function mat4Mul(a, b) {
  const out = new Array(16).fill(0);
  for (let col = 0; col < 4; col++) {
    for (let row = 0; row < 4; row++) {
      out[col * 4 + row] =
        a[0 * 4 + row] * b[col * 4 + 0] +
        a[1 * 4 + row] * b[col * 4 + 1] +
        a[2 * 4 + row] * b[col * 4 + 2] +
        a[3 * 4 + row] * b[col * 4 + 3];
    }
  }
  return out;
}

function expandBoundsByMat4(bbMin, bbMax, m, localMin, localMax) {
  for (let ix = 0; ix < 2; ix++) {
    const px = ix ? localMax[0] : localMin[0];
    for (let iy = 0; iy < 2; iy++) {
      const py = iy ? localMax[1] : localMin[1];
      for (let iz = 0; iz < 2; iz++) {
        const pz = iz ? localMax[2] : localMin[2];
        const wx = m[0] * px + m[4] * py + m[8] * pz + m[12];
        const wy = m[1] * px + m[5] * py + m[9] * pz + m[13];
        const wz = m[2] * px + m[6] * py + m[10] * pz + m[14];
        if (wx < bbMin[0]) bbMin[0] = wx;
        if (wy < bbMin[1]) bbMin[1] = wy;
        if (wz < bbMin[2]) bbMin[2] = wz;
        if (wx > bbMax[0]) bbMax[0] = wx;
        if (wy > bbMax[1]) bbMax[1] = wy;
        if (wz > bbMax[2]) bbMax[2] = wz;
      }
    }
  }
}

export function parseGlbMetadata(filePath) {
  let fd;
  try {
    fd = fs.openSync(filePath, 'r');
    const hdr = Buffer.alloc(20);
    const readHdr = fs.readSync(fd, hdr, 0, 20, 0);
    if (readHdr < 20) return null;
    if (hdr.readUInt32LE(0) !== GLB_MAGIC) return null;
    const chunkLen = hdr.readUInt32LE(12);
    const chunkType = hdr.readUInt32LE(16);
    if (chunkType !== GLB_JSON_CHUNK || chunkLen <= 0 || chunkLen > 64 * 1024 * 1024) return null;

    const jsonBuf = Buffer.alloc(chunkLen);
    fs.readSync(fd, jsonBuf, 0, chunkLen, 20);
    const gltf = JSON.parse(jsonBuf.toString('utf8'));

    const accessors = Array.isArray(gltf.accessors) ? gltf.accessors : [];
    const meshes = Array.isArray(gltf.meshes) ? gltf.meshes : [];
    const nodes = Array.isArray(gltf.nodes) ? gltf.nodes : [];
    const scenes = Array.isArray(gltf.scenes) ? gltf.scenes : [];
    const materials = Array.isArray(gltf.materials) ? gltf.materials : [];
    const textures = Array.isArray(gltf.textures) ? gltf.textures : [];
    const animations = Array.isArray(gltf.animations) ? gltf.animations : [];

    let triangles = 0;
    const bbMin = [Infinity, Infinity, Infinity];
    const bbMax = [-Infinity, -Infinity, -Infinity];
    let hasBounds = false;

    for (const mesh of meshes) {
      for (const prim of (mesh.primitives || [])) {
        const mode = prim.mode ?? 4;
        let count = 0;
        if (prim.indices !== undefined && accessors[prim.indices]) {
          count = Number(accessors[prim.indices].count) || 0;
        } else if (prim.attributes?.POSITION !== undefined && accessors[prim.attributes.POSITION]) {
          count = Number(accessors[prim.attributes.POSITION].count) || 0;
        }
        if (mode === 4) triangles += Math.floor(count / 3);
        else if (mode === 5 || mode === 6) triangles += Math.max(0, count - 2);
      }
    }

    const identity = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
    function visitNode(idx, parentMat) {
      const node = nodes[idx];
      if (!node) return;
      const worldMat = mat4Mul(parentMat, mat4FromNode(node));
      if (node.mesh !== undefined && meshes[node.mesh]) {
        for (const prim of (meshes[node.mesh].primitives || [])) {
          const posAcc = prim.attributes?.POSITION !== undefined ? accessors[prim.attributes.POSITION] : null;
          if (posAcc && Array.isArray(posAcc.min) && Array.isArray(posAcc.max) && posAcc.min.length >= 3 && posAcc.max.length >= 3) {
            const mn = posAcc.min.slice(0, 3).map(Number);
            const mx = posAcc.max.slice(0, 3).map(Number);
            if (mn.every(Number.isFinite) && mx.every(Number.isFinite)) {
              expandBoundsByMat4(bbMin, bbMax, worldMat, mn, mx);
              hasBounds = true;
            }
          }
        }
      }
      for (const cIdx of (node.children || [])) visitNode(cIdx, worldMat);
    }

    const activeScene = scenes[gltf.scene ?? 0];
    if (activeScene && Array.isArray(activeScene.nodes)) {
      for (const rootIdx of activeScene.nodes) visitNode(rootIdx, identity);
    } else {
      for (const mesh of meshes) {
        for (const prim of (mesh.primitives || [])) {
          const posAcc = prim.attributes?.POSITION !== undefined ? accessors[prim.attributes.POSITION] : null;
          if (posAcc && Array.isArray(posAcc.min) && Array.isArray(posAcc.max) && posAcc.min.length >= 3 && posAcc.max.length >= 3) {
            const mn = posAcc.min.slice(0, 3).map(Number);
            const mx = posAcc.max.slice(0, 3).map(Number);
            if (mn.every(Number.isFinite) && mx.every(Number.isFinite)) {
              expandBoundsByMat4(bbMin, bbMax, identity, mn, mx);
              hasBounds = true;
            }
          }
        }
      }
    }

    // Standardize glTF Y-up (X, Y, Z) -> { width: X, length: Z, height: Y }
    const dimensions = hasBounds
      ? {
          width: Number((bbMax[0] - bbMin[0]).toFixed(2)),
          length: Number((bbMax[2] - bbMin[2]).toFixed(2)),
          height: Number((bbMax[1] - bbMin[1]).toFixed(2)),
        }
      : null;
    const bboxSize = dimensions ? [dimensions.width, dimensions.length, dimensions.height] : null;

    const materialNames = materials.map((m) => (m?.name || '').trim()).filter(Boolean).slice(0, 5);
    const nodeNames = nodes.map((n) => (n?.name || '').trim()).filter(Boolean);
    const meshNames = meshes.map((m) => (m?.name || '').trim()).filter(Boolean);
    const partNames = (nodeNames.length > 0 ? nodeNames : meshNames).slice(0, 6);

    return {
      meshCount: meshes.length,
      nodeCount: nodes.length,
      materialCount: materials.length,
      textureCount: textures.length,
      animationCount: animations.length,
      triangles,
      bboxSize,
      dimensions,
      materialNames,
      partNames,
    };
  } catch {
    return null;
  } finally {
    if (fd !== undefined) {
      try { fs.closeSync(fd); } catch {}
    }
  }
}

function collectObsidianNoteIndex(repoRoot) {
  const index = new Map();
  const obsDir = path.join(repoRoot, 'obsidian');
  if (!fs.existsSync(obsDir)) return index;

  for (const sub of ['', 'referensi', 'notes', 'templates']) {
    const dir = sub ? path.join(obsDir, sub) : obsDir;
    if (!fs.existsSync(dir)) continue;
    for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
      if (!ent.isFile() || !ent.name.toLowerCase().endsWith('.md')) continue;
      const stem = ent.name.slice(0, -3);
      index.set(stem.toLowerCase(), stem);
    }
  }
  return index;
}

function findSpecForModel(absGlbPath, stemLower) {
  const dir = path.dirname(absGlbPath);
  const candidates = [path.join(dir, 'inspect', 'spec.json')];
  const hint = STUDY_HINTS[stemLower];
  if (hint) {
    candidates.push(path.join(dir, hint, 'spec.json'));
    candidates.push(path.join(path.dirname(dir), hint, 'spec.json'));
  }
  let glbMtime = 0;
  try { glbMtime = fs.statSync(absGlbPath).mtimeMs; } catch {}

  for (const c of candidates) {
    if (!fs.existsSync(c)) continue;
    try {
      // Ignore stale spec.json older than the .glb itself
      const specMtime = fs.statSync(c).mtimeMs;
      if (glbMtime && specMtime + 1000 < glbMtime) continue;
      const sp = JSON.parse(fs.readFileSync(c, 'utf8'));
      const rawSize = Array.isArray(sp.bounding_box?.size)
        ? sp.bounding_box.size.map((n) => Number(Number(n).toFixed(2)))
        : null;
      // Blender Z-up [X, Y, Z] -> { width: X, length: Y, height: Z }
      const dimensions = rawSize && rawSize.length >= 3
        ? { width: rawSize[0], length: rawSize[1], height: rawSize[2] }
        : null;
      return {
        path: c,
        triangles: sp.summary?.total_triangles ?? null,
        materials: sp.summary?.material_count ?? null,
        meshes: sp.summary?.mesh_count ?? null,
        dimensions,
        bboxSize: dimensions ? [dimensions.width, dimensions.length, dimensions.height] : null,
        minZ: sp.bounding_box?.min?.[2] !== undefined ? Number(Number(sp.bounding_box.min[2]).toFixed(3)) : null,
      };
    } catch {}
  }
  return null;
}

function findBuilderScript(absGlbPath, stemLower) {
  const dir = path.dirname(absGlbPath);
  const glbNameLower = path.basename(absGlbPath).toLowerCase();
  const baseStemLower = stemLower.replace(/_clay$/, '');
  const baseGlbLower = `${baseStemLower}.glb`;
  let files;
  try {
    files = fs.readdirSync(dir).filter((f) => /^(build|make)_.*\.py$/i.test(f));
  } catch {
    return null;
  }
  if (files.length === 0) return null;

  // Prefer exact filename reference inside the Python builder script
  for (const f of files.sort()) {
    const full = path.join(dir, f);
    try {
      const txt = fs.readFileSync(full, 'utf8').toLowerCase();
      if (txt.includes(glbNameLower) || (baseGlbLower !== glbNameLower && txt.includes(baseGlbLower))) {
        return full;
      }
    } catch {}
  }

  if (files.length === 1) return path.join(dir, files[0]);
  const tokens = baseStemLower.split(/[_-]+/).filter((t) => t.length >= 2 && t !== 'juanda');
  const scored = files.map((f) => {
    const fl = f.toLowerCase();
    let score = fl.startsWith('build_') ? 2 : 1;
    for (const tok of tokens) {
      if (fl.includes(tok)) score += 10;
    }
    if (baseStemLower.includes('skyline') && fl.includes('r34')) score += 10;
    return { f, score };
  }).sort((a, b) => b.score - a.score || a.f.localeCompare(b.f));
  if (scored[0].score >= 10) {
    return path.join(dir, scored[0].f);
  }
  return null;
}

function findPreviewImage(absGlbPath, stemLower) {
  const dir = path.dirname(absGlbPath);
  const dirs = [path.join(dir, 'renders'), path.join(dir, 'inspect')];
  const hint = STUDY_HINTS[stemLower];
  if (hint) {
    dirs.push(path.join(dir, hint), path.join(path.dirname(dir), hint));
  }
  const preferred = ['hero.png', 'front_3q.png', 'three_quarter.png', '_sheet.jpg', 'front.png'];
  for (const d of dirs) {
    if (!fs.existsSync(d)) continue;
    for (const p of preferred) {
      const full = path.join(d, p);
      if (fs.existsSync(full)) return full;
    }
  }
  return null;
}

function classifyModel(relPath, stemLower) {
  const rl = relPath.toLowerCase();
  if (stemLower === 'robotexpressive' || stemLower === 'toycar') return 'Sample CC0';
  if (rl.startsWith('references/') || stemLower.endsWith('_nologo')) return 'Referensi Lokal';
  if (rl.startsWith('projects/')) return 'Proyek Video';
  if (rl.startsWith('models/kota/')) return 'Aset Kota';
  if (rl.startsWith('juanda-airport/')) return 'Pesawat & Bandara';
  if (rl.startsWith('final-lap/') || /^models\/(rb20|rb33|w11)/.test(rl)) return 'F1 / Motorsport';
  if (stemLower.includes('walle') || stemLower.includes('robot')) return 'Karakter / Robot';
  if (stemLower.includes('skyline') || stemLower.includes('car')) return 'Mobil / Otomotif';
  return 'Proyek Video';
}

function getLicenseNote(relPath, stemLower) {
  if (stemLower === 'toycar' || stemLower === 'robotexpressive') return 'CC0 (Siap Deploy)';
  if (stemLower === 'ferrari' || stemLower.endsWith('_nologo') || relPath.toLowerCase().startsWith('references/')) {
    return 'Referensi Lokal (Non-Deploy)';
  }
  return 'Belum diverifikasi';
}

function getSourceKind(relPath, stemLower) {
  if (stemLower === 'toycar' || stemLower === 'robotexpressive') return 'cc0';
  if (LOCAL_ONLY_PATH_PATTERN.test(relPath)) return 'local-only';
  return 'repo';
}

export function scanModels(repoRoot) {
  const noteIndex = collectObsidianNoteIndex(repoRoot);
  const rawFiles = [];

  function walk(cur) {
    let entries;
    try {
      entries = fs.readdirSync(cur, { withFileTypes: true });
    } catch {
      return;
    }
    for (const ent of entries) {
      if (ent.isDirectory()) {
        if (MODEL_SCAN_SKIP_DIRS.has(ent.name)) continue;
        walk(path.join(cur, ent.name));
      } else if (ent.isFile() && ent.name.toLowerCase().endsWith('.glb')) {
        rawFiles.push(path.join(cur, ent.name));
      }
    }
  }
  walk(repoRoot);
  rawFiles.sort();

  // Detect stem collisions for clean unique IDs
  const stemCounts = new Map();
  for (const fp of rawFiles) {
    const stem = path.basename(fp, path.extname(fp));
    stemCounts.set(stem.toLowerCase(), (stemCounts.get(stem.toLowerCase()) || 0) + 1);
  }

  const usedIds = new Set();
  const models = rawFiles.map((absPath) => {
    const relPath = path.relative(repoRoot, absPath).replace(/\\/g, '/');
    const parts = relPath.split('/');
    const stem = path.basename(absPath, path.extname(absPath));
    const stemLower = stem.toLowerCase();
    const parentName = path.basename(path.dirname(absPath));
    let baseId;
    if (parts[0].toLowerCase() === 'projects' && parts.length >= 3) {
      baseId = `${parts[1]}_${stem}`;
    } else if ((stemCounts.get(stemLower) || 0) > 1) {
      baseId = `${parentName}_${stem}`;
    } else {
      baseId = stem;
    }
    let id = baseId;
    let suffix = 2;
    while (usedIds.has(id.toLowerCase())) {
      id = `${baseId}-${suffix++}`;
    }
    usedIds.add(id.toLowerCase());

    const sizeBytes = fs.statSync(absPath).size;
    const glbMeta = parseGlbMetadata(absPath);
    const spec = findSpecForModel(absPath, stemLower);
    const builderAbs = findBuilderScript(absPath, stemLower);
    const previewAbs = findPreviewImage(absPath, stemLower);

    const embedCandidate = KNOWN_OBSIDIAN_EMBEDS[stem] || KNOWN_OBSIDIAN_EMBEDS[stemLower] || null;
    const obsidianEmbed = embedCandidate && fs.existsSync(path.join(repoRoot, 'obsidian', embedCandidate))
      ? embedCandidate
      : null;

    const noteCandidates = KNOWN_OBSIDIAN_NOTES[stem] || KNOWN_OBSIDIAN_NOTES[stemLower] || [];
    const obsidianNotes = noteCandidates
      .map((n) => noteIndex.get(n.toLowerCase()) || null)
      .filter(Boolean);

    const dimensions = spec?.dimensions ?? glbMeta?.dimensions ?? null;
    const bboxSize = dimensions ? [dimensions.width, dimensions.length, dimensions.height] : null;

    return {
      id,
      stem,
      relPath,
      absPath,
      sizeBytes,
      sizeMB: Number((sizeBytes / (1024 * 1024)).toFixed(2)),
      category: classifyModel(relPath, stemLower),
      variant: stemLower.endsWith('_clay') ? 'Clay' : 'Master PBR',
      source: getSourceKind(relPath, stemLower),
      licenseNote: getLicenseNote(relPath, stemLower),
      triangles: spec?.triangles ?? glbMeta?.triangles ?? null,
      materials: spec?.materials ?? glbMeta?.materialCount ?? null,
      meshes: spec?.meshes ?? glbMeta?.meshCount ?? null,
      dimensions,
      bboxSize,
      minZ: spec?.minZ ?? null,
      animations: glbMeta?.animationCount ?? 0,
      partNames: glbMeta?.partNames ?? [],
      materialNames: glbMeta?.materialNames ?? [],
      specPath: spec ? path.relative(repoRoot, spec.path).replace(/\\/g, '/') : null,
      builderScript: builderAbs ? path.relative(repoRoot, builderAbs).replace(/\\/g, '/') : null,
      builderAbsPath: builderAbs,
      previewFile: previewAbs ? path.relative(repoRoot, previewAbs).replace(/\\/g, '/') : null,
      previewAbsPath: previewAbs,
      obsidianEmbed,
      obsidianNotes,
    };
  });

  models.sort((a, b) => {
    const ca = CATEGORY_ORDER.indexOf(a.category);
    const cb = CATEGORY_ORDER.indexOf(b.category);
    const catDiff = (ca === -1 ? 99 : ca) - (cb === -1 ? 99 : cb);
    if (catDiff !== 0) return catDiff;
    return a.id.localeCompare(b.id);
  });

  return models;
}

export function resolveModelFromCatalog(repoRoot, query) {
  if (!query) return null;
  const trimmed = query.trim();

  // Direct filesystem path check
  const asPath = path.resolve(trimmed);
  if (fs.existsSync(asPath) && fs.statSync(asPath).isFile() && asPath.toLowerCase().endsWith('.glb')) {
    const models = scanModels(repoRoot);
    const match = models.find((m) => isSameOrInside(m.absPath, asPath) && m.absPath.toLowerCase() === asPath.toLowerCase());
    if (match) return match;
    const sizeBytes = fs.statSync(asPath).size;
    const glbMeta = parseGlbMetadata(asPath);
    const relPath = isSameOrInside(asPath, repoRoot) ? path.relative(repoRoot, asPath).replace(/\\/g, '/') : asPath.replace(/\\/g, '/');
    return {
      id: path.basename(asPath, path.extname(asPath)),
      stem: path.basename(asPath, path.extname(asPath)),
      relPath,
      absPath: asPath,
      sizeBytes,
      sizeMB: Number((sizeBytes / (1024 * 1024)).toFixed(2)),
      category: 'Eksternal',
      variant: 'Master PBR',
      source: isSameOrInside(asPath, repoRoot) ? getSourceKind(relPath, path.basename(asPath, '.glb').toLowerCase()) : 'local-only',
      licenseNote: 'Belum diverifikasi',
      triangles: glbMeta?.triangles ?? null,
      materials: glbMeta?.materialCount ?? null,
      meshes: glbMeta?.meshCount ?? null,
      dimensions: glbMeta?.dimensions ?? null,
      bboxSize: glbMeta?.bboxSize ?? null,
      minZ: null,
      animations: glbMeta?.animationCount ?? 0,
      partNames: glbMeta?.partNames ?? [],
      materialNames: glbMeta?.materialNames ?? [],
      specPath: null,
      builderScript: null,
      builderAbsPath: null,
      previewFile: null,
      previewAbsPath: null,
      obsidianEmbed: null,
      obsidianNotes: [],
    };
  }

  const models = scanModels(repoRoot);
  const q = trimmed.toLowerCase();
  const exact = models.find((m) => m.id.toLowerCase() === q);
  if (exact) return exact;

  const stemMatches = models.filter((m) => m.stem.toLowerCase() === q);
  if (stemMatches.length === 1) return stemMatches[0];
  if (stemMatches.length > 1) return { ambiguous: true, candidates: stemMatches };

  const subMatches = models.filter((m) => m.id.toLowerCase().includes(q) || m.relPath.toLowerCase().includes(q));
  if (subMatches.length === 1) return subMatches[0];
  if (subMatches.length > 1) return { ambiguous: true, candidates: subMatches };
  return null;
}

function listFilesRecursive(absDir) {
  const out = [];
  const stack = [absDir];
  while (stack.length > 0) {
    const cur = stack.pop();
    let entries;
    try { entries = fs.readdirSync(cur, { withFileTypes: true }); } catch { continue; }
    for (const ent of entries) {
      const full = path.join(cur, ent.name);
      if (ent.isDirectory()) stack.push(full);
      else if (ent.isFile()) out.push({ full, name: ent.name, ext: path.extname(ent.name).toLowerCase() });
    }
  }
  return out;
}

function hasKeepMarker(absDir) {
  return fs.existsSync(path.join(absDir, '.c2fkeep'));
}

function inspectDirContentsForSafety(absDir, { partsMode = false } = {}) {
  const files = listFilesRecursive(absDir);
  let hasProtected = false;
  let hasEvidence = false;
  let nonPartsExt = false;
  let hasKeep = hasKeepMarker(absDir);

  for (const f of files) {
    const nl = f.name.toLowerCase();
    if (nl === '.c2fkeep') { hasKeep = true; continue; }
    if (PROTECTED_BULK_EXTENSIONS.has(f.ext) || /^final.*\.mp4$/i.test(f.name)) {
      hasProtected = true;
    }
    if (EVIDENCE_FILE_PATTERN.test(f.name)) {
      hasEvidence = true;
    }
    if (partsMode && !PARTS_ALLOWED_EXTENSIONS.has(f.ext)) {
      nonPartsExt = true;
    }
  }
  return { files, hasKeep, hasProtected, hasEvidence, nonPartsExt };
}

export function scanCleanableTargets(targetDir, repoRoot, { includeDrafts = false, includeRenders = false } = {}) {
  const absTarget = path.resolve(targetDir);
  const absRepo = path.resolve(repoRoot);
  const tier2 = [];
  const tier2b = [];
  const tier3 = [];
  const reviewNeeded = [];
  let totalBytes = 0;

  function findAudioGeneratorReferencing(fileDir, wavNameLower) {
    const dirName = path.basename(fileDir).toLowerCase();
    if (dirName === 'vo' || dirName === 'voiceover' || dirName === 'voiceovers') return { matched: null, hasAnyGen: false };
    const candidateDirs = [fileDir];
    const audioSub = path.join(fileDir, 'audio');
    if (fs.existsSync(audioSub)) candidateDirs.push(audioSub);
    let hasAnyGen = false;
    for (const d of candidateDirs) {
      let entries;
      try { entries = fs.readdirSync(d, { withFileTypes: true }); } catch { continue; }
      for (const e of entries) {
        if (!e.isFile()) continue;
        if (e.name.toLowerCase() !== 'make_audio.py' && !AUDIO_GEN_PATTERN.test(e.name)) continue;
        hasAnyGen = true;
        try {
          const txt = fs.readFileSync(path.join(d, e.name), 'utf8').toLowerCase();
          if (txt.includes(wavNameLower)) return { matched: e.name, hasAnyGen: true };
        } catch {}
      }
    }
    return { matched: null, hasAnyGen };
  }

  function findNewerMasterMp4(fileDir, draftName, draftMtimeMs) {
    let entries;
    try { entries = fs.readdirSync(fileDir, { withFileTypes: true }); } catch { return null; }
    const isPrevisOrClay = /^(previs|clay)\.mp4$/i.test(draftName);
    for (const e of entries) {
      if (!e.isFile() || !e.name.toLowerCase().endsWith('.mp4')) continue;
      if (e.name.toLowerCase() === draftName.toLowerCase()) continue;
      if (DRAFT_MP4_PATTERNS.some((re) => re.test(e.name))) continue;
      if (isPrevisOrClay && !/^final/i.test(e.name)) continue;
      try {
        const st = fs.statSync(path.join(fileDir, e.name));
        if (st.mtimeMs >= draftMtimeMs) return e.name;
      } catch {}
    }
    return null;
  }

  function recordItem(bucket, absPath, kind, sizeBytes, reason) {
    const base = isSameOrInside(absPath, absRepo) ? absRepo : absTarget;
    bucket.push({
      absPath,
      relPath: path.relative(base, absPath).replace(/\\/g, '/'),
      kind,
      sizeBytes,
      reason,
    });
  }

  function handlePreviewDir(full, bucket, reason) {
    const safety = inspectDirContentsForSafety(full);
    if (safety.hasKeep) {
      totalBytes += dirSize(full);
      return;
    }
    if (safety.hasProtected) {
      totalBytes += dirSize(full);
      recordItem(reviewNeeded, full, 'dir', dirSize(full), 'Contains protected files (.glb/.py/.json/final)');
      return;
    }
    if (safety.hasEvidence) {
      // Preserve comparison sheets & storyboards; prune only raw timestamped frame dumps
      let entries = [];
      try { entries = fs.readdirSync(full, { withFileTypes: true }); } catch {}
      for (const fe of entries) {
        const fFull = path.join(full, fe.name);
        if (fe.isDirectory()) {
          walk(fFull, 99, false);
          continue;
        }
        let sz = 0;
        try { sz = fs.statSync(fFull).size; } catch { continue; }
        totalBytes += sz;
        if (RAW_FRAME_FILE_PATTERN.test(fe.name) && !EVIDENCE_FILE_PATTERN.test(fe.name)) {
          recordItem(bucket, fFull, 'file', sz, `${reason} (raw frame, sheet kept)`);
        }
      }
      return;
    }
    const sz = dirSize(full);
    totalBytes += sz;
    recordItem(bucket, full, 'dir', sz, reason);
  }

  function walk(cur, depth = 0, inProtectedSubtree = false) {
    if (hasKeepMarker(cur)) {
      totalBytes += dirSize(cur);
      return;
    }
    let entries;
    try {
      entries = fs.readdirSync(cur, { withFileTypes: true });
    } catch {
      return;
    }
    for (const ent of entries) {
      const full = path.join(cur, ent.name);
      const nameLower = ent.name.toLowerCase();
      if (ent.isDirectory()) {
        if (CLEAN_PROTECTED_DIRS.has(ent.name)) continue;
        if (hasKeepMarker(full)) {
          totalBytes += dirSize(full);
          continue;
        }
        if (nameLower === '__pycache__') {
          const sz = dirSize(full);
          totalBytes += sz;
          recordItem(tier2, full, 'dir', sz, 'Python bytecode cache');
          continue;
        }

        // Inside `reference/` or `model/`: never delete subdirs like frames/ or parts/
        if (inProtectedSubtree || CLEAN_PROTECTED_SUBTREES.has(nameLower)) {
          walk(full, depth + 1, true);
          continue;
        }

        // Never bulk-delete root `out/` (may hold final.mp4); descend instead
        const isRootOut = nameLower === 'out' && (
          depth === 0 ||
          path.dirname(full).toLowerCase() === absRepo.toLowerCase() ||
          path.dirname(full).toLowerCase() === absTarget.toLowerCase()
        );
        if (isRootOut) {
          walk(full, depth + 1, false);
          continue;
        }

        // Standardized project `frame/` folder: prune contents except README.md/.c2fkeep/evidence
        if (nameLower === 'frame') {
          let frameEntries = [];
          try { frameEntries = fs.readdirSync(full, { withFileTypes: true }); } catch {}
          for (const fe of frameEntries) {
            const fFull = path.join(full, fe.name);
            const fl = fe.name.toLowerCase();
            if (fe.isFile() && (fl === 'readme.md' || fl === '.c2fkeep' || EVIDENCE_FILE_PATTERN.test(fe.name))) {
              try { totalBytes += fs.statSync(fFull).size; } catch {}
              continue;
            }
            if (fe.isDirectory()) {
              handlePreviewDir(fFull, tier2, 'Disposable frame cache');
            } else {
              let sz = 0;
              try { sz = fs.statSync(fFull).size; } catch { continue; }
              totalBytes += sz;
              if (PROTECTED_BULK_EXTENSIONS.has(path.extname(fe.name).toLowerCase()) || /^final.*\.mp4$/i.test(fe.name)) {
                recordItem(reviewNeeded, fFull, 'file', sz, 'Protected file inside frame/');
              } else {
                recordItem(tier2, fFull, 'file', sz, 'Disposable frame cache');
              }
            }
          }
          continue;
        }

        // Expensive Blender/render frame sequences -> Tier 2b (--include-renders)
        if (EXPENSIVE_RENDER_DIR_PATTERNS.some((re) => re.test(ent.name))) {
          handlePreviewDir(full, tier2b, 'Expensive render sequence (--include-renders)');
          continue;
        }

        // Preview / verify frame folders -> Tier 2 (keeps comparison sheets & protected files)
        if (PREVIEW_FRAME_DIR_PATTERNS.some((re) => re.test(ent.name))) {
          handlePreviewDir(full, tier2, 'Preview/verify frame cache');
          continue;
        }

        // Chunk dirs (`parts/`, `parts_real/`): allow Tier 2 ONLY when containing exclusively .mp4/.txt/.log and no final*.mp4
        if (PARTS_DIR_PATTERNS.some((re) => re.test(ent.name))) {
          const safety = inspectDirContentsForSafety(full, { partsMode: true });
          const sz = dirSize(full);
          if (!safety.hasKeep && !safety.hasProtected && !safety.nonPartsExt) {
            totalBytes += sz;
            recordItem(tier2, full, 'dir', sz, 'Temporary MP4 chunk directory');
            continue;
          }
          totalBytes += sz;
          continue;
        }

        walk(full, depth + 1, false);
      } else if (ent.isFile()) {
        let st;
        try { st = fs.statSync(full); } catch { continue; }
        const sz = st.size;
        totalBytes += sz;

        if (/\.blend1$/i.test(ent.name) || /\.pyc$/i.test(ent.name)) {
          recordItem(tier2, full, 'file', sz, 'Blender backup / Python bytecode');
          continue;
        }
        if (inProtectedSubtree) continue;

        if (/^final/i.test(ent.name) && /\.mp4$/i.test(ent.name)) {
          if (/_v\d+\.mp4$/i.test(ent.name) || /_draft/i.test(ent.name)) {
            recordItem(reviewNeeded, full, 'file', sz, 'Versioned final* MP4 — verify manually before deleting');
          }
          continue;
        }
        if (DRAFT_MP4_PATTERNS.some((re) => re.test(ent.name))) {
          const newerMaster = findNewerMasterMp4(cur, ent.name, st.mtimeMs);
          if (newerMaster) {
            recordItem(tier3, full, 'file', sz, `Superseded draft (newer master: ${newerMaster})`);
          } else {
            recordItem(reviewNeeded, full, 'file', sz, 'Draft MP4 without newer master in same folder');
          }
          continue;
        }
        if (/\.wav$/i.test(ent.name)) {
          const dirName = path.basename(cur).toLowerCase();
          if (dirName === 'vo' || dirName === 'voiceover' || dirName === 'voiceovers') continue;
          const { matched } = findAudioGeneratorReferencing(cur, ent.name.toLowerCase());
          if (matched) {
            recordItem(tier3, full, 'file', sz, `Reproducible WAV (referenced by ${matched})`);
          } else {
            recordItem(reviewNeeded, full, 'file', sz, 'WAV not referenced by local audio generator script');
          }
        }
      }
    }
  }

  if (fs.existsSync(absTarget)) {
    walk(absTarget, 0, false);
  }

  tier2.sort((a, b) => b.sizeBytes - a.sizeBytes);
  tier2b.sort((a, b) => b.sizeBytes - a.sizeBytes);
  tier3.sort((a, b) => b.sizeBytes - a.sizeBytes);
  reviewNeeded.sort((a, b) => b.sizeBytes - a.sizeBytes);

  const tier2Bytes = tier2.reduce((s, x) => s + x.sizeBytes, 0);
  const tier2bBytes = tier2b.reduce((s, x) => s + x.sizeBytes, 0);
  const tier3Bytes = tier3.reduce((s, x) => s + x.sizeBytes, 0);
  const reviewNeededBytes = reviewNeeded.reduce((s, x) => s + x.sizeBytes, 0);

  // Per top-level folder breakdown for targetDir
  const topFolders = [];
  if (fs.existsSync(absTarget)) {
    const ents = fs.readdirSync(absTarget, { withFileTypes: true }).filter((e) => e.isDirectory());
    for (const ent of ents) {
      if (['.git', 'node_modules', '.github', '.claude', '_site'].includes(ent.name)) continue;
      const full = path.join(absTarget, ent.name);
      const sz = dirSize(full);
      const t2 = tier2.filter((i) => isSameOrInside(i.absPath, full)).reduce((s, x) => s + x.sizeBytes, 0);
      const t2b = tier2b.filter((i) => isSameOrInside(i.absPath, full)).reduce((s, x) => s + x.sizeBytes, 0);
      const t3 = tier3.filter((i) => isSameOrInside(i.absPath, full)).reduce((s, x) => s + x.sizeBytes, 0);
      const rev = reviewNeeded.filter((i) => isSameOrInside(i.absPath, full)).reduce((s, x) => s + x.sizeBytes, 0);
      topFolders.push({ name: ent.name, totalBytes: sz, tier2Bytes: t2, tier2bBytes: t2b, tier3Bytes: t3, reviewNeededBytes: rev });
    }
    topFolders.sort((a, b) => b.totalBytes - a.totalBytes);
  }

  return {
    targetDir: absTarget,
    includeDrafts,
    includeRenders,
    totalBytes,
    tier2,
    tier2b,
    tier3,
    reviewNeeded,
    tier2Bytes,
    tier2bBytes,
    tier3Bytes,
    reviewNeededBytes,
    reclaimableBytes: tier2Bytes + (includeRenders ? tier2bBytes : 0) + (includeDrafts ? tier3Bytes : 0),
    topFolders,
  };
}

export function scanVideoProjects(repoRoot) {
  const noteIndex = collectObsidianNoteIndex(repoRoot);
  const standardized = [];
  const projectsRoot = path.join(repoRoot, 'projects');
  if (fs.existsSync(projectsRoot)) {
    for (const ent of fs.readdirSync(projectsRoot, { withFileTypes: true })) {
      if (!ent.isDirectory()) continue;
      const absDir = path.join(projectsRoot, ent.name);
      const projFile = path.join(absDir, 'project.json');
      let proj = null;
      if (fs.existsSync(projFile)) {
        try { proj = JSON.parse(fs.readFileSync(projFile, 'utf8')); } catch {}
      }
      const foldersOk = ['reference', 'model', 'video', 'frame'].filter((f) => fs.existsSync(path.join(absDir, f)));
      const finalMp4 = path.join(absDir, 'video', 'final.mp4');
      let noteStem = null;
      if (typeof proj?.obsidianNote === 'string' && proj.obsidianNote.trim()) {
        const parsedStem = path.basename(proj.obsidianNote.trim(), '.md').toLowerCase();
        noteStem = noteIndex.get(parsedStem) || null;
      }
      if (!noteStem) noteStem = noteIndex.get(`proyek-${ent.name}`.toLowerCase()) || null;
      standardized.push({
        slug: ent.name,
        name: proj?.name || ent.name,
        relDir: `projects/${ent.name}`,
        absDir,
        sizeBytes: dirSize(absDir),
        folders: foldersOk,
        hasFinal: fs.existsSync(finalMp4),
        referenceModelId: proj?.asset?.referenceModelId || null,
        obsidianNote: noteStem,
      });
    }
    standardized.sort((a, b) => a.slug.localeCompare(b.slug));
  }

  const legacy = [];
  for (const item of LEGACY_VIDEO_PROJECTS) {
    const absDir = path.join(repoRoot, item.dir);
    if (!fs.existsSync(absDir)) continue;
    const finalPath = path.join(absDir, item.finalHint);
    legacy.push({
      dir: item.dir,
      label: item.label,
      absDir,
      sizeBytes: dirSize(absDir),
      hasFinal: fs.existsSync(finalPath),
      finalRel: fs.existsSync(finalPath) ? `${item.dir}/${item.finalHint}` : null,
      obsidianNote: noteIndex.get(item.note.toLowerCase()) || null,
    });
  }

  return { standardized, legacy };
}

function fmtDims(size) {
  if (!Array.isArray(size) || size.length < 3) return '-';
  return `${size[0]}×${size[1]}×${size[2]} m`;
}

function fmtGeom(m) {
  const parts = [];
  if (m.meshes !== null) parts.push(`${m.meshes} mesh`);
  if (m.triangles !== null) parts.push(`${m.triangles.toLocaleString('en-US')} tris`);
  if (m.materials !== null) parts.push(`${m.materials} mat`);
  const top = parts.join(' · ') || '-';
  const dims = fmtDims(m.bboxSize);
  return dims !== '-' ? `${top}<br/>${dims}` : top;
}

export function writeObsidianCatalog(repoRoot) {
  const models = scanModels(repoRoot);
  const projects = scanVideoProjects(repoRoot);
  const storage = scanCleanableTargets(repoRoot, repoRoot, { includeDrafts: false });
  const noteIndex = collectObsidianNoteIndex(repoRoot);
  const obsDir = path.join(repoRoot, 'obsidian');
  fs.mkdirSync(obsDir, { recursive: true });
  const outPath = path.join(obsDir, '22-Katalog-Model-3D-dan-Manajemen-Proyek.md');
  const today = new Date().toISOString().slice(0, 10);

  const navTargets = [
    ['Home', 'Home'],
    ['16-Papan-Referensi', 'Papan Referensi'],
    ['15-Galeri-Gaya-3D', 'Galeri Gaya 3D'],
    ['18-Playbook-Prompt-dan-Pipeline-v2', 'Playbook v2'],
    ['21-Breakdown-Clay-MatCap-dan-Pass-CGI', 'Breakdown Clay & Pass'],
  ].filter(([stem]) => noteIndex.has(stem.toLowerCase()));
  const navLine = navTargets.map(([stem, label]) => `[[${noteIndex.get(stem.toLowerCase())}|${label}]]`).join(' · ');

  const totalModelBytes = models.reduce((s, m) => s + m.sizeBytes, 0);
  const cc0Count = models.filter((m) => m.licenseNote.startsWith('CC0')).length;

  // Pustaka besar diringkas satu baris per folder; daftar lengkapnya lewat `catalog --json`.
  const PACK = /^(models\/kota\/glb(?:_v2)?\/[^/]+)\//;
  const packs = new Map();
  for (const m of models) {
    const dir = m.relPath.match(PACK)?.[1];
    if (!dir) continue;
    const q = packs.get(dir) ?? { n: 0, bytes: 0 };
    q.n++;
    q.bytes += m.sizeBytes;
    packs.set(dir, q);
  }
  const kotaNote = noteIndex.get('23-aset-kota-dan-miniatur');
  const packRows = [...packs].map(([dir, q]) => `| \`${dir.split('/').slice(2).join('/')}\` (${q.n} file) | Aset Kota${dir.includes('glb_v2') ? '' : ' (versi lama, dibekukan)'}<br/>\`repo\` | [${dir}](${toFileUrl(path.join(repoRoot, dir))}) (${(q.bytes / 1048576).toFixed(2)} MB) | — | [bangun.py](${toFileUrl(path.join(repoRoot, 'models/kota/bangun.py'))}) | ${kotaNote ? `[[${kotaNote}]]` : '—'} | \`catalog --json\` |`);

  const modelRows = models.filter((m) => !PACK.test(m.relPath)).map((m) => {
    const fileLink = `[${m.relPath}](${toFileUrl(m.absPath)})`;
    const builderCell = m.builderAbsPath
      ? `[${path.basename(m.builderAbsPath)}](${toFileUrl(m.builderAbsPath)})`
      : '—';
    const noteCell = m.obsidianNotes.length > 0
      ? m.obsidianNotes.map((n) => `[[${n}]]`).join(', ')
      : '—';
    return `| \`${m.id}\` | ${m.category} (${m.variant})<br/>\`${m.source}\` · ${m.licenseNote} | ${fileLink} (${m.sizeMB.toFixed(2)} MB) | ${fmtGeom(m)} | ${builderCell} | ${noteCell} | \`--model ${m.id}\` |`;
  });
  modelRows.push(...packRows);

  const embeddedModels = models.filter((m) => m.obsidianEmbed);
  const galleryCards = [];
  for (let i = 0; i < embeddedModels.length; i += 2) {
    const a = embeddedModels[i];
    const b = embeddedModels[i + 1];
    const colA = `**\`${a.id}\`** (${a.sizeMB.toFixed(2)} MB)<br/>![[${a.obsidianEmbed}\\|280]]`;
    const colB = b ? `**\`${b.id}\`** (${b.sizeMB.toFixed(2)} MB)<br/>![[${b.obsidianEmbed}\\|280]]` : ' ';
    galleryCards.push(`| ${colA} | ${colB} |`);
  }

  const folderAuditRows = storage.topFolders
    .filter((f) => f.totalBytes >= 1024 * 1024 || f.tier2Bytes > 0 || f.tier2bBytes > 0 || f.tier3Bytes > 0 || f.reviewNeededBytes > 0 || f.name === 'projects')
    .map((f) => `| \`${f.name}/\` | ${formatBytes(f.totalBytes)} | ${formatBytes(f.tier2Bytes)} | ${formatBytes(f.tier2bBytes)} | ${formatBytes(f.tier3Bytes)} | ${formatBytes(f.reviewNeededBytes)} |`);

  const projectRows = [];
  for (const p of projects.standardized) {
    const noteLink = p.obsidianNote ? `[[${p.obsidianNote}]]` : '—';
    const status = p.hasFinal ? 'Final MP4 ada' : 'Produksi / Draft';
    const reuse = p.referenceModelId ? `\`${p.referenceModelId}\`` : 'Model baru';
    projectRows.push(`| \`${p.relDir}/\` | ${p.name} | ${p.folders.join(', ')} | ${formatBytes(p.sizeBytes)} | ${reuse} | ${status} | ${noteLink} |`);
  }
  for (const l of projects.legacy) {
    const noteLink = l.obsidianNote ? `[[${l.obsidianNote}]]` : '—';
    const status = l.hasFinal ? 'Final MP4 ada' : 'Aset / Belum MP4';
    projectRows.push(`| \`${l.dir}/\` | ${l.label} *(Arsip Lab)* | Struktur lama | ${formatBytes(l.sizeBytes)} | — | ${status} | ${noteLink} |`);
  }

  const START_MARKER = '<!-- c2f:catalog:start -->';
  const END_MARKER = '<!-- c2f:catalog:end -->';
  let manualTail = '';
  if (fs.existsSync(outPath)) {
    const prev = fs.readFileSync(outPath, 'utf8');
    const endIdx = prev.indexOf(END_MARKER);
    if (endIdx >= 0) {
      manualTail = prev.slice(endIdx + END_MARKER.length);
    }
  }

  const md = `---
title: Katalog Model 3D dan Manajemen Proyek
tags:
  - katalog
  - model-3d
  - proyek
  - storage
  - moc
created: 2026-12-24
updated: ${today}
---

${START_MARKER}
# 22 — Katalog Model 3D & Manajemen Proyek (\`clay2final\`)

${navLine}

> [!INFO] Sinkronisasi Otomatis
> Catatan ini dibuat otomatis oleh \`node cli/clay2final.mjs catalog\`. Setiap kali kamu menambah model \`.glb\` baru atau membuat proyek video lewat \`clay2final init\`, jalankan ulang perintah tersebut. Catatan manual di bawah penanda \`c2f:catalog:end\` akan tetap dipertahankan.

**Ringkasan Cepat:** \`${models.length}\` file \`.glb\` terindeks (total **${formatBytes(totalModelBytes)}**, \`${cc0Count}\` sample *CC0* siap deploy) · **${formatBytes(storage.tier2Bytes)}** *Tier 2* (aman hapus) · **${formatBytes(storage.tier2bBytes)}** *Tier 2b* (render mahal) · **${formatBytes(storage.tier3Bytes)}** *Tier 3* (draft/WAV terverifikasi) · **${formatBytes(storage.reviewNeededBytes)}** *Perlu Tinjauan Manual*.

---

## 1. Katalog Model 3D Tersedia (Siap Jadi Referensi & Pakai Ulang)

Gunakan kolom **Pakai Ulang** langsung saat membuat proyek video baru agar model lama langsung terhubung sebagai referensi/aset utama:

\`\`\`powershell
node cli/clay2final.mjs init nama-video-baru --model skyline_r34
\`\`\`

| ID Model | Kategori, Varian, Source & Lisensi | File \`.glb\` (Ukuran) | Geometri (Mesh · Tris · Mat · Dimensi W×L×H) | Skrip Builder | Catatan Obsidian | Pakai Ulang |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
${modelRows.join('\n')}

---

## 2. Galeri Referensi Visual Model Sebelumnya

Pratinjau cepat aset yang sudah memiliki lampiran terverifikasi di dalam vault \`obsidian/attachments/\`:

| Model A | Model B |
| :--- | :--- |
${galleryCards.join('\n')}

> [!TIP] Tambah Referensi Baru
> Lihat [[16-Papan-Referensi]] untuk menempel foto acuan (*front, side, 3/4, detail*) sebelum membuat model hero baru dari nol.

---

## 3. Standar Pemfolderan Proyek Video (\`projects/<slug>/\`)

Setiap kali ingin membuat video baru, satu perintah CLI langsung membuat struktur rapi dan catatan proyek di \`obsidian/notes/\`:

\`\`\`powershell
# Pakai template default (sample CC0)
node cli/clay2final.mjs init kejar-kejaran-malam --template car-reel

# Pakai ulang model 3D lama dari katalog
node cli/clay2final.mjs init review-r34 --model skyline_r34
\`\`\`

\`\`\`text
projects/<slug>/
├── project.json          # Kontrak tunggal: kamera, shot, mode previs/clay/final, durasi
├── README.md             # Cheatsheet perintah studio / render / verify / clean (relatif repo)
├── reference/            # Foto acuan, blueprint, moodboard, reference.md (TERLINDUNGI)
├── model/                # Skrip Blender (build_proxy.py, build_hero.py), *.glb (TERLINDUNGI)
├── video/
│   ├── audio/            # make_audio.py & audio.wav (WAV hanya terhapus bila disebut skrip)
│   ├── previs.mp4        # Draft blocking (Tier 3 bila ada final*.mp4 lebih baru)
│   └── final.mp4         # Master video final terverifikasi (TERLINDUNGI)
└── frame/                # Hasil --preview & cache frame (sheet/perbandingan tetap disimpan)
    └── README.md         # Penanda folder cache aman-hapus (opsional tambah .c2fkeep untuk kunci)
\`\`\`

---

## 4. Kebijakan Penyimpanan Efektif (3-Tier Retention + Tier 2b) & Audit Disk Live

Kenapa \`clay2final render\` sudah hemat ruang? Karena setiap frame dari Headless Chrome langsung dikirim (*pipe*) ke FFmpeg via \`image2pipe\` tanpa menumpuk ratusan PNG di disk (**0 MB** *frame dump* untuk render MP4 penuh!).

| Tier | Isi | Aturan Penyimpanan |
| :--- | :--- | :--- |
| **Tier 1 — WAJIB SIMPAN (Sumber Kebenaran)** | \`project.json\`, \`*.py\`, \`*.js\`, \`*.mjs\`, \`reference/\`, \`model/\` (termasuk \`model/parts/*.glb\`), \`video/final*.mp4\`, \`obsidian/\`, folder ber-\`.c2fkeep\`, serta contact sheet (\`perbandingan_*\`, \`*_sheet.*\`) | **Jangan dihapus.** |
| **Tier 2 — AMAN DIHAPUS OTOMATIS** | Isi \`frame/\` (kecuali \`README.md\`/sheet), \`preview_frames*/\`, \`verify_frames*/\`, \`parts/\` (hanya bila isinya \`.mp4/.txt/.log\`), \`*.blend1\`, \`__pycache__/\` | Bersihkan rutin lewat \`clay2final clean <dir> --apply\`. |
| **Tier 2b — RENDER MAHAL (\`--include-renders\`)** | \`frames/\` (mis. input JPG komposit Blender \`dan-cooper/blender/frames\`), \`render_frames*/\` | **Tidak ikut terhapus** pada \`clean --apply\` biasa; wajib flag \`--include-renders\`. |
| **Tier 3 — HAPUS OPSIONAL (\`--include-drafts\`)** | Draft MP4 non-\`final\` yang **sudah ada master lebih baru** di folder sama, serta \`.wav\` yang namanya **eksplisit disebut** di skrip \`make_audio.py\` lokal | Hapus dengan \`--include-drafts\` setelah \`final.mp4\` lolos \`verify\`. |
| **Perlu Tinjauan Manual** | WAV non-VO yang tidak disebut di skrip generator, \`final*_v*.mp4\`, atau draft tanpa master lebih baru | **Tidak pernah dihapus otomatis.** |

### Audit Disk Workspace Saat Ini (\`${today}\`)

| Folder | Total Ukuran | Tier 2 (Aman) | Tier 2b (Render Mahal) | Tier 3 (Draft/WAV Valid) | Perlu Tinjauan |
| :--- | :---: | :---: | :---: | :---: | :---: |
${folderAuditRows.join('\n')}
| **TOTAL TERPANTAU** | **${formatBytes(storage.totalBytes)}** | **${formatBytes(storage.tier2Bytes)}** | **${formatBytes(storage.tier2bBytes)}** | **${formatBytes(storage.tier3Bytes)}** | **${formatBytes(storage.reviewNeededBytes)}** |

> [!WARNING] Dry-Run Default & Pengaman \`--all\`
> Perintah \`node cli/clay2final.mjs clean\` **tidak pernah menghapus file** tanpa flag \`--apply\`, dan menghapus dari root repo wajib menambah \`--all\`:
> \`\`\`powershell
> node cli/clay2final.mjs clean projects/review-r34             # cek dulu (dry-run)
> node cli/clay2final.mjs clean projects/review-r34 --apply     # hapus Tier 2 saja
> node cli/clay2final.mjs clean projects/review-r34 --apply --include-drafts
> node cli/clay2final.mjs clean --all --apply                   # root repo: Tier 2 saja
> \`\`\`

---

## 5. Daftar Proyek Video (\`projects/\` & Arsip Lab)

| Folder | Proyek | Struktur | Ukuran | Model Referensi | Status | Catatan Obsidian |
| :--- | :--- | :--- | :---: | :--- | :--- | :--- |
${projectRows.join('\n')}
${END_MARKER}${manualTail || '\n'}`;

  fs.writeFileSync(outPath, md, 'utf8');
  return { outPath, models, projects, storage };
}

export function createObsidianProjectNote(repoRoot, { slug, projectName, template, absDir, selectedModel = null, projectJson = null, force = false }) {
  const notesDir = path.join(repoRoot, 'obsidian', 'notes');
  fs.mkdirSync(notesDir, { recursive: true });
  const notePath = path.join(notesDir, `Proyek-${slug}.md`);
  if (fs.existsSync(notePath) && !force) {
    return { notePath, created: false, stem: `Proyek-${slug}` };
  }

  const noteIndex = collectObsidianNoteIndex(repoRoot);
  const today = new Date().toISOString().slice(0, 10);

  const modelSection = selectedModel
    ? `### Model 3D Referensi / Aset Terpilih
- **ID Katalog:** \`${selectedModel.id}\` (${selectedModel.category}, ${selectedModel.variant})
- **File \`.glb\`:** [${path.basename(selectedModel.absPath)}](${toFileUrl(selectedModel.absPath)}) (\`${selectedModel.sizeMB.toFixed(2)} MB\`)
- **Geometri:** ${selectedModel.meshes ?? '-'} mesh · ${selectedModel.triangles !== null ? selectedModel.triangles.toLocaleString('en-US') : '-'} tris · ${selectedModel.materials ?? '-'} mat · ${fmtDims(selectedModel.bboxSize)}
- **Skrip Builder:** ${selectedModel.builderAbsPath ? `[${path.basename(selectedModel.builderAbsPath)}](${toFileUrl(selectedModel.builderAbsPath)})` : '—'}
- **Catatan Referensi Terkait:** ${selectedModel.obsidianNotes?.length ? selectedModel.obsidianNotes.map((n) => `[[${n}]]`).join(', ') : '—'}${selectedModel.obsidianEmbed ? `\n\n![[${selectedModel.obsidianEmbed}|360]]` : ''}`
    : `### Model 3D Referensi / Aset Terpilih
- **Asset Default (\`${template}\`):** \`${projectJson?.asset?.glb || '-'}\`
- Cek model lama yang bisa dipakai ulang di [[22-Katalog-Model-3D-dan-Manajemen-Proyek]] atau tempel foto acuan baru di [[16-Papan-Referensi]].`;

  const navLinks = [
    noteIndex.has('22-katalog-model-3d-dan-manajemen-proyek') ? `[[${noteIndex.get('22-katalog-model-3d-dan-manajemen-proyek')}|Katalog Model 3D]]` : null,
    noteIndex.has('16-papan-referensi') ? `[[${noteIndex.get('16-papan-referensi')}|Papan Referensi]]` : null,
    noteIndex.has('home') ? `[[${noteIndex.get('home')}|Home]]` : null,
  ].filter(Boolean).join(' · ');

  const md = `---
title: Proyek — ${projectName}
tags:
  - proyek
  - video
  - clay2final
created: ${today}
template: ${template}
---

# Proyek — ${projectName}

${navLinks ? `${navLinks}\n\n` : ''}Proyek video terstruktur yang dibuat dengan \`clay2final init\`.

## Lokasi Folder Proyek

| Folder / File | Link | Fungsi & Retensi |
| :--- | :--- | :--- |
| \`project.json\` | [project.json](${toFileUrl(path.join(absDir, 'project.json'))}) | Kontrak timeline, kamera, shot, & mode render (**SIMPAN**) |
| \`reference/\` | [reference/](${toFileUrl(path.join(absDir, 'reference'))}) | Foto acuan, blueprint, \`reference.md\` (**SIMPAN**) |
| \`model/\` | [model/](${toFileUrl(path.join(absDir, 'model'))}) | Skrip Blender \`build_proxy.py\`, \`build_hero.py\`, & \`.glb\` (**SIMPAN**) |
| \`video/\` | [video/](${toFileUrl(path.join(absDir, 'video'))}) | Skrip audio \`make_audio.py\` & hasil MP4 (**SIMPAN \`final.mp4\`**) |
| \`frame/\` | [frame/](${toFileUrl(path.join(absDir, 'frame'))}) | Hasil \`--preview\`, storyboard HTML, cache (**AMAN DIHAPUS**) |

${modelSection}

## Checklist Produksi & Hemat Penyimpanan

- [ ] Kumpulkan foto acuan & spesifikasi ukuran di \`reference/reference.md\`
- [ ] Uji *blocking* & pacing kamera dengan \`node cli/clay2final.mjs render "${path.relative(repoRoot, path.join(absDir, 'project.json')).replace(/\\/g, '/')}" --mode previs\`
- [ ] Cek siluet & kontinuitas permukaan dengan \`--mode clay --preview\` (atau \`inspect --all-passes\`)
- [ ] Render audio 48 kHz stereo (\`python video/audio/make_audio.py\`) lalu render \`--mode final\`
- [ ] Verifikasi hasil dengan \`node cli/clay2final.mjs verify\`
- [ ] Bersihkan cache frame setelah final ACC: \`node cli/clay2final.mjs clean "${path.relative(repoRoot, absDir).replace(/\\/g, '/')}" --apply\`
`;

  fs.writeFileSync(notePath, md, 'utf8');
  return { notePath, created: true, stem: `Proyek-${slug}` };
}

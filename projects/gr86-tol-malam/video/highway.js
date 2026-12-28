import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import {
  SPEED,
  LOOP_LEN,
  LOOP_FRONT,
  DECK_HALF_W,
  MEDIAN_HALF_W,
  LOWER_GROUND_Y,
  mulberry32,
  clamp,
  smoothstep,
  wrapZ,
} from './config.js';

// ============================================================================
// DETERMINISTIC GEOMETRY & TEXTURE HELPERS
// ============================================================================

function safeMerge(geometries) {
  const list = [];
  for (const raw of geometries) {
    if (!raw) continue;
    const g = raw.index ? raw.toNonIndexed() : raw.clone();
    if (!g.attributes.normal) g.computeVertexNormals();
    if (!g.attributes.uv) {
      const count = g.attributes.position.count;
      g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(count * 2), 2));
    }
    // Strip extra attributes (e.g. tangent/color) so mergeGeometries never mismatches
    for (const key of Object.keys(g.attributes)) {
      if (key !== 'position' && key !== 'normal' && key !== 'uv') {
        g.deleteAttribute(key);
      }
    }
    list.push(g);
  }
  const merged = mergeGeometries(list, false);
  for (const g of list) g.dispose();
  return merged;
}

/**
 * Builds a crisp swept profile mesh along Z from zStart to zEnd.
 * Profile points are ordered [(x0, y0), (x1, y1), ...] in XY plane.
 * Flat-shaded per segment so concrete bevels catch sharp wet specular highlights.
 * U maps along profile perimeter (0..1), V maps along Z in tileLenZ meters.
 */
function buildSweptProfile(points, zStart, zEnd, tileLenZ = 12.0, flipNormals = false) {
  const segCount = points.length - 1;
  const zSteps = Math.max(1, Math.round(Math.abs(zEnd - zStart) / 15.0));

  // Precompute cumulative arc length for clean vertical UV mapping
  const arc = [0];
  let totalArc = 0;
  for (let i = 0; i < segCount; i++) {
    const dx = points[i + 1][0] - points[i][0];
    const dy = points[i + 1][1] - points[i][1];
    totalArc += Math.hypot(dx, dy);
    arc.push(totalArc);
  }
  const invArc = totalArc > 1e-5 ? 1.0 / totalArc : 1.0;

  const positions = [];
  const normals = [];
  const uvs = [];

  for (let s = 0; s < segCount; s++) {
    const [x0, y0] = points[s];
    const [x1, y1] = points[s + 1];
    const dx = x1 - x0;
    const dy = y1 - y0;
    const len = Math.hypot(dx, dy);
    if (len < 1e-5) continue;

    // Outward 2D normal for segment swept along +Z
    let nx = dy / len;
    let ny = -dx / len;
    if (flipNormals) {
      nx = -nx;
      ny = -ny;
    }

    const u0 = arc[s] * invArc;
    const u1 = arc[s + 1] * invArc;

    for (let k = 0; k < zSteps; k++) {
      const za = zStart + ((zEnd - zStart) * k) / zSteps;
      const zb = zStart + ((zEnd - zStart) * (k + 1)) / zSteps;
      const va = za / tileLenZ;
      const vb = zb / tileLenZ;

      if (!flipNormals) {
        // Tri 1: (0,a), (1,a), (1,b)
        positions.push(x0, y0, za, x1, y1, za, x1, y1, zb);
        normals.push(nx, ny, 0, nx, ny, 0, nx, ny, 0);
        uvs.push(u0, va, u1, va, u1, vb);
        // Tri 2: (0,a), (1,b), (0,b)
        positions.push(x0, y0, za, x1, y1, zb, x0, y0, zb);
        normals.push(nx, ny, 0, nx, ny, 0, nx, ny, 0);
        uvs.push(u0, va, u1, vb, u0, vb);
      } else {
        positions.push(x0, y0, za, x1, y1, zb, x1, y1, za);
        normals.push(nx, ny, 0, nx, ny, 0, nx, ny, 0);
        uvs.push(u0, va, u1, vb, u1, va);
        positions.push(x0, y0, za, x0, y0, zb, x1, y1, zb);
        normals.push(nx, ny, 0, nx, ny, 0, nx, ny, 0);
        uvs.push(u0, va, u0, vb, u1, vb);
      }
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  return geo;
}

/**
 * Builds a periodic curved swept profile along Z in [0, LOOP_LEN] for the
 * flanking lower-level interchange slip-road.
 */
function buildCurvedSweptProfile(points, pathFn, zStart, zEnd, zSteps, tileLenZ = 12.0, flipNormals = false) {
  const segCount = points.length - 1;
  const arc = [0];
  let totalArc = 0;
  for (let i = 0; i < segCount; i++) {
    totalArc += Math.hypot(points[i + 1][0] - points[i][0], points[i + 1][1] - points[i][1]);
    arc.push(totalArc);
  }
  const invArc = totalArc > 1e-5 ? 1.0 / totalArc : 1.0;

  const positions = [];
  const uvs = [];

  for (let s = 0; s < segCount; s++) {
    const [x0, y0] = points[s];
    const [x1, y1] = points[s + 1];
    const u0 = arc[s] * invArc;
    const u1 = arc[s + 1] * invArc;

    for (let k = 0; k < zSteps; k++) {
      const za = zStart + ((zEnd - zStart) * k) / zSteps;
      const zb = zStart + ((zEnd - zStart) * (k + 1)) / zSteps;
      const pa = pathFn(za);
      const pb = pathFn(zb);
      const va = za / tileLenZ;
      const vb = zb / tileLenZ;

      const ax0 = pa.x + x0, ay0 = pa.y + y0;
      const ax1 = pa.x + x1, ay1 = pa.y + y1;
      const bx0 = pb.x + x0, by0 = pb.y + y0;
      const bx1 = pb.x + x1, by1 = pb.y + y1;

      if (!flipNormals) {
        positions.push(ax0, ay0, za, ax1, ay1, za, bx1, by1, zb);
        uvs.push(u0, va, u1, va, u1, vb);
        positions.push(ax0, ay0, za, bx1, by1, zb, bx0, by0, zb);
        uvs.push(u0, va, u1, vb, u0, vb);
      } else {
        positions.push(ax0, ay0, za, bx1, by1, zb, ax1, ay1, za);
        uvs.push(u0, va, u1, vb, u1, va);
        positions.push(ax0, ay0, za, bx0, by0, zb, bx1, by1, zb);
        uvs.push(u0, va, u0, vb, u1, vb);
      }
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.computeVertexNormals();
  return geo;
}

/**
 * Adds a 3D strut cylinder/bar oriented cleanly between two Vector3 points.
 */
function makeStrutGeo(pA, pB, radius = 0.055, radialSegments = 6) {
  const dir = new THREE.Vector3().subVectors(pB, pA);
  const len = dir.length();
  const geo = new THREE.CylinderGeometry(radius, radius, len, radialSegments, 1);
  const mid = new THREE.Vector3().addVectors(pA, pB).multiplyScalar(0.5);
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
  const m = new THREE.Matrix4().compose(mid, q, new THREE.Vector3(1, 1, 1));
  geo.applyMatrix4(m);
  return geo;
}

// ============================================================================
// PROCEDURAL CANVAS TEXTURES (100% DETERMINISTIC VIA mulberry32)
// ============================================================================

function createConcreteTextures(anisotropy = 4) {
  const rng = mulberry32(86011);
  const W = 512;
  const H = 512;

  const colCanvas = document.createElement('canvas');
  colCanvas.width = W;
  colCanvas.height = H;
  const ctx = colCanvas.getContext('2d');

  // Wet dark-gray poured viaduct concrete base
  ctx.fillStyle = '#363b42';
  ctx.fillRect(0, 0, W, H);

  // Subtle horizontal bands (U runs across profile height -> X in canvas, V runs along Z -> Y in canvas)
  // Splash-zone grime near base (x near 0 and x near W for symmetrical Jersey profile)
  const grimeL = ctx.createLinearGradient(0, 0, W * 0.24, 0);
  grimeL.addColorStop(0.0, 'rgba(12, 14, 17, 0.72)');
  grimeL.addColorStop(0.6, 'rgba(20, 23, 27, 0.28)');
  grimeL.addColorStop(1.0, 'rgba(20, 23, 27, 0.0)');
  ctx.fillStyle = grimeL;
  ctx.fillRect(0, 0, W * 0.26, H);

  const grimeR = ctx.createLinearGradient(W, 0, W * 0.76, 0);
  grimeR.addColorStop(0.0, 'rgba(12, 14, 17, 0.72)');
  grimeR.addColorStop(0.6, 'rgba(20, 23, 27, 0.28)');
  grimeR.addColorStop(1.0, 'rgba(20, 23, 27, 0.0)');
  ctx.fillStyle = grimeR;
  ctx.fillRect(W * 0.74, 0, W * 0.26, H);

  // Aggregate blotches
  for (let i = 0; i < 1600; i++) {
    const x = rng() * W;
    const y = rng() * H;
    const r = 1.5 + rng() * 9.0;
    const shade = Math.floor(38 + rng() * 44);
    ctx.fillStyle = `rgba(${shade}, ${shade + 2}, ${shade + 5}, ${0.06 + rng() * 0.12})`;
    ctx.fillRect(x, y, r, r * (0.6 + rng() * 1.4));
  }

  // Rain drip streaks running across U (vertical height of barrier)
  for (let i = 0; i < 110; i++) {
    const y = rng() * H;
    const len = W * (0.15 + rng() * 0.55);
    const startX = rng() * (W - len);
    const w = 1.0 + rng() * 3.5;
    ctx.fillStyle = `rgba(14, 17, 22, ${0.14 + rng() * 0.22})`;
    ctx.fillRect(startX, y, len, w);
  }

  // Precast formwork seam lines along Z (V axis -> horizontal lines in canvas)
  for (let s = 0; s < 4; s++) {
    const y = Math.floor((s + 0.5) * (H / 4));
    ctx.fillStyle = 'rgba(10, 12, 16, 0.52)';
    ctx.fillRect(0, y, W, 3);
    ctx.fillStyle = 'rgba(95, 102, 112, 0.18)';
    ctx.fillRect(0, y + 3, W, 2);
  }

  // Matching wet roughness map (darker = glossier wet streaks)
  const roughCanvas = document.createElement('canvas');
  roughCanvas.width = W;
  roughCanvas.height = H;
  const rctx = roughCanvas.getContext('2d');
  rctx.fillStyle = '#808080';
  rctx.fillRect(0, 0, W, H);
  // Glossy wet top crown (center of U)
  const topGloss = rctx.createLinearGradient(W * 0.35, 0, W * 0.65, 0);
  topGloss.addColorStop(0.0, 'rgba(65, 65, 65, 0.0)');
  topGloss.addColorStop(0.5, 'rgba(42, 42, 42, 0.75)');
  topGloss.addColorStop(1.0, 'rgba(65, 65, 65, 0.0)');
  rctx.fillStyle = topGloss;
  rctx.fillRect(W * 0.3, 0, W * 0.4, H);

  for (let i = 0; i < 140; i++) {
    const y = rng() * H;
    const h = 2 + rng() * 7;
    const v = Math.floor(48 + rng() * 110);
    rctx.fillStyle = `rgba(${v},${v},${v},0.35)`;
    rctx.fillRect(0, y, W, h);
  }

  const map = new THREE.CanvasTexture(colCanvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = THREE.RepeatWrapping;
  map.wrapT = THREE.RepeatWrapping;
  map.anisotropy = anisotropy;

  const roughnessMap = new THREE.CanvasTexture(roughCanvas);
  roughnessMap.wrapS = THREE.RepeatWrapping;
  roughnessMap.wrapT = THREE.RepeatWrapping;
  roughnessMap.anisotropy = anisotropy;

  return { map, roughnessMap };
}

function createChevronTexture(anisotropy = 4) {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 128;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#e8ecf0';
  ctx.fillRect(0, 0, 256, 128);
  ctx.fillStyle = '#ff5e0a';
  // Bold diagonal orange/white chevron stripes
  for (let x = -128; x < 384; x += 64) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x + 34, 0);
    ctx.lineTo(x + 98, 128);
    ctx.lineTo(x + 64, 128);
    ctx.closePath();
    ctx.fill();
  }
  // Crisp thin dark border
  ctx.strokeStyle = '#1d2228';
  ctx.lineWidth = 6;
  ctx.strokeRect(3, 3, 250, 122);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = anisotropy;
  return tex;
}

function createDelineatorTexture(anisotropy = 4) {
  const c = document.createElement('canvas');
  c.width = 128;
  c.height = 256;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#eef2f5';
  ctx.fillRect(0, 0, 128, 256);
  ctx.fillStyle = '#d91c1c';
  for (let y = -128; y < 384; y += 64) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(128, y + 48);
    ctx.lineTo(128, y + 80);
    ctx.lineTo(0, y + 32);
    ctx.closePath();
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = anisotropy;
  return tex;
}

function createSlipRoadTexture(anisotropy = 4) {
  const rng = mulberry32(99104);
  const W = 256;
  const H = 512;
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#11151d';
  ctx.fillRect(0, 0, W, H);
  // Subtle wet aggregate
  for (let i = 0; i < 800; i++) {
    const v = 14 + Math.floor(rng() * 18);
    ctx.fillStyle = `rgb(${v},${v + 2},${v + 6})`;
    ctx.fillRect(rng() * W, rng() * H, 2 + rng() * 4, 4 + rng() * 12);
  }
  // Crisp edge shoulder lines
  ctx.fillStyle = 'rgba(210, 165, 35, 0.72)';
  ctx.fillRect(14, 0, 6, H);
  ctx.fillStyle = 'rgba(220, 226, 232, 0.72)';
  ctx.fillRect(W - 20, 0, 6, H);
  // Center dashed white line
  ctx.fillStyle = 'rgba(225, 232, 240, 0.78)';
  ctx.fillRect(W * 0.5 - 3, 28, 6, 170);
  ctx.fillRect(W * 0.5 - 3, 284, 6, 170);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.anisotropy = anisotropy;
  return tex;
}

function drawRoundedRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}

function drawDownArrow(ctx, cx, cy, scale = 1.0) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(scale, scale);
  ctx.fillStyle = '#dce3de';
  ctx.beginPath();
  // Authentic slender Indonesian RPPJ downward lane arrow
  ctx.moveTo(0, 48);
  ctx.lineTo(36, 4);
  ctx.lineTo(14, 4);
  ctx.lineTo(14, -46);
  ctx.lineTo(-14, -46);
  ctx.lineTo(-14, 4);
  ctx.lineTo(-36, 4);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

function drawDiagExitArrow(ctx, cx, cy, scale = 1.0) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(Math.PI * 0.25);
  ctx.scale(scale, scale);
  ctx.fillStyle = '#dce3de';
  ctx.beginPath();
  ctx.moveTo(0, -48);
  ctx.lineTo(36, -4);
  ctx.lineTo(14, -4);
  ctx.lineTo(14, 46);
  ctx.lineTo(-14, 46);
  ctx.lineTo(-14, -4);
  ctx.lineTo(-36, -4);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

function drawAirplaneIcon(ctx, cx, cy, s = 1.0) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(s, s);
  ctx.fillStyle = '#dce3de';
  ctx.beginPath();
  ctx.moveTo(0, -28);
  ctx.lineTo(6, -16);
  ctx.lineTo(6, -4);
  ctx.lineTo(28, 10);
  ctx.lineTo(28, 17);
  ctx.lineTo(6, 9);
  ctx.lineTo(6, 22);
  ctx.lineTo(14, 28);
  ctx.lineTo(14, 33);
  ctx.lineTo(0, 29);
  ctx.lineTo(-14, 33);
  ctx.lineTo(-14, 28);
  ctx.lineTo(-6, 22);
  ctx.lineTo(-6, 9);
  ctx.lineTo(-28, 17);
  ctx.lineTo(-28, 10);
  ctx.lineTo(-6, -4);
  ctx.lineTo(-6, -16);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

/**
 * Generates authentic weathered Indonesian Jasa Marga / PUPR RPPJ Tol Dalam Kota overhead sign PBR maps:
 * - Authentic DIN/ClearviewHwy condensed Title-Case typography (Bahnschrift SemiBold Condensed)
 * - Horizontal extruded aluminum plank seams + bolt rivets
 * - Heavy Jakarta expressway diesel exhaust soot, top-edge mildew & tropical rain grime streaks
 * - Full PBR map + roughnessMap + bumpMap + uneven overhead-floodlight emissiveMap (zero shiny AI-card gloss!)
 */
function createTollSignTextures(config, seed, anisotropy = 4) {
  const rng = mulberry32(seed);
  const W = 1024;
  const H = 512;

  const colCanvas = document.createElement('canvas');
  colCanvas.width = W; colCanvas.height = H;
  const ctx = colCanvas.getContext('2d');

  const roughCanvas = document.createElement('canvas');
  roughCanvas.width = W; roughCanvas.height = H;
  const rctx = roughCanvas.getContext('2d');

  const bumpCanvas = document.createElement('canvas');
  bumpCanvas.width = W; bumpCanvas.height = H;
  const bctx = bumpCanvas.getContext('2d');

  const emisCanvas = document.createElement('canvas');
  emisCanvas.width = W; emisCanvas.height = H;
  const ectx = emisCanvas.getContext('2d');

  // 1. Deep, slightly weathered Indonesian RPPJ traffic green (#07492a .. #0b5633 — NOT neon bright!)
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0.0, '#074427');
  bg.addColorStop(0.45, '#0a5331');
  bg.addColorStop(1.0, '#063d22');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Neutral matte-satin base roughness (~0.76) & flat mid-grey bump
  rctx.fillStyle = '#c2c2c2';
  rctx.fillRect(0, 0, W, H);
  bctx.fillStyle = '#808080';
  bctx.fillRect(0, 0, W, H);

  // 2. Subtle 3M micro-prismatic retroreflective sheeting cell texture + aged fading blotches
  for (let i = 0; i < 60; i++) {
    const px = rng() * W;
    const py = rng() * H;
    const rx = 50 + rng() * 160;
    const ry = 30 + rng() * 110;
    const darker = rng() < 0.65;
    const g = ctx.createRadialGradient(px, py, 6, px, py, rx);
    g.addColorStop(0, darker ? `rgba(5, 16, 10, ${0.08 + rng() * 0.12})` : `rgba(42, 92, 64, ${0.05 + rng() * 0.08})`);
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.save();
    ctx.translate(px, py);
    ctx.scale(1, ry / rx);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(0, 0, rx, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  // Subtle horizontal retroreflective sheeting grain + aluminum mill texture
  for (let i = 0; i < 1400; i++) {
    const gx = rng() * W;
    const gy = rng() * H;
    const v = rng() < 0.5 ? 0 : 255;
    ctx.fillStyle = `rgba(${v},${v},${v},${0.02 + rng() * 0.035})`;
    ctx.fillRect(gx, gy, 2 + rng() * 6, 1 + rng() * 2);
    const rv = 155 + Math.floor(rng() * 75);
    rctx.fillStyle = `rgba(${rv},${rv},${rv},0.28)`;
    rctx.fillRect(gx, gy, 4 + rng() * 10, 2 + rng() * 6);
  }

  // 3. Authentic single thin white inset RPPJ border (dust-muted off-white, not pure #fff)
  drawRoundedRect(ctx, 20, 20, W - 40, H - 40, 18);
  ctx.strokeStyle = '#d8dfd9';
  ctx.lineWidth = 8;
  ctx.stroke();

  const HWY_FONT = '"Bahnschrift SemiBold Condensed", "Bahnschrift Condensed", "Arial Narrow", sans-serif';
  const HWY_FONT_REG = '"Bahnschrift Condensed", "Arial Narrow", sans-serif';

  if (config.mode === 'main') {
    // Clean authentic Indonesian Jasa Marga RPPJ layout: Title Case condensed destinations + downward lane arrows
    ctx.fillStyle = '#dde4df';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    // Subtle upper route header line (authentic small condensed RPPJ label — zero rounded UI pills!)
    ctx.font = `600 32px ${HWY_FONT_REG}`;
    ctx.fillStyle = '#c8d4cc';
    ctx.fillText('TOL DALAM KOTA', W * 0.5, 68);

    // Primary destination (Title Case, condensed highway gothic)
    ctx.fillStyle = '#e2e8e4';
    ctx.font = `600 96px ${HWY_FONT}`;
    ctx.fillText(config.line1, W * 0.5, 166);

    // Secondary destination
    ctx.font = `600 74px ${HWY_FONT}`;
    ctx.fillText(config.line2, W * 0.5 - (config.airplane ? 32 : 0), 266);

    if (config.airplane) {
      drawAirplaneIcon(ctx, W * 0.84, 264, 0.96);
    }

    // Authentic slender white divider rule + downward lane arrows pointing directly at lanes below
    ctx.fillStyle = 'rgba(220, 228, 222, 0.55)';
    ctx.fillRect(48, 332, W - 96, 4);
    drawDownArrow(ctx, W * 0.28, 412, 0.96);
    drawDownArrow(ctx, W * 0.72, 412, 0.96);
  } else {
    // Authentic Indonesian Exit RPPJ sign: Clean top yellow-accent KELUAR header bar + Title Case destinations + exit arrow
    ctx.fillStyle = '#c7a228'; // weathered Indonesian highway amber-yellow header band
    ctx.fillRect(26, 26, W - 52, 74);
    ctx.fillStyle = '#141715';
    ctx.font = `700 44px ${HWY_FONT}`;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText(config.exitHeader, 54, 65);

    // Distance right-aligned in header band
    if (config.exitDist) {
      ctx.textAlign = 'right';
      ctx.font = `600 42px ${HWY_FONT}`;
      ctx.fillText(config.exitDist, W - 54, 65);
    }

    // Crisp Title Case destination names (left-aligned)
    ctx.fillStyle = '#e0e6e1';
    ctx.textAlign = 'left';
    ctx.font = `600 88px ${HWY_FONT}`;
    ctx.fillText(config.line1, 56, 206);

    ctx.font = `600 76px ${HWY_FONT}`;
    ctx.fillText(config.line2, 56, 306);

    // Authentic angled exit arrow on right
    drawDiagExitArrow(ctx, W - 148, 372, 1.12);

    // Clean lower divider + distance note
    ctx.fillStyle = 'rgba(220, 228, 222, 0.45)';
    ctx.fillRect(54, 384, W - 265, 3);
    ctx.fillStyle = '#c8d2cb';
    ctx.font = `600 36px ${HWY_FONT_REG}`;
    ctx.fillText('Lajur Kiri / Keluar', 56, 434);
  }

  // 4. Physical Extruded Aluminum Plank Seams (5 horizontal bolted planks) + Dust in Seams + Rivets
  const plankCount = 5;
  const plankH = H / plankCount;
  for (let p = 1; p < plankCount; p++) {
    const sy = Math.round(p * plankH);
    // Dark recessed aluminum joint gap + grime shelf along seam
    ctx.fillStyle = 'rgba(4, 10, 7, 0.72)';
    ctx.fillRect(0, sy - 2, W, 4);
    ctx.fillStyle = 'rgba(180, 198, 186, 0.14)';
    ctx.fillRect(0, sy + 2, W, 2);
    // Dust/grime bleeding slightly downward from horizontal seam
    const seamGrime = ctx.createLinearGradient(0, sy + 2, 0, sy + 24);
    seamGrime.addColorStop(0, 'rgba(10, 14, 11, 0.34)');
    seamGrime.addColorStop(1, 'rgba(10, 14, 11, 0.0)');
    ctx.fillStyle = seamGrime;
    ctx.fillRect(0, sy + 2, W, 22);

    // Bump & roughness groove for seam
    bctx.fillStyle = '#202020';
    bctx.fillRect(0, sy - 2, W, 4);
    bctx.fillStyle = '#b4b4b4';
    bctx.fillRect(0, sy + 2, W, 2);
    rctx.fillStyle = '#e8e8e8';
    rctx.fillRect(0, sy - 3, W, 14);
  }

  // Vertical mounting truss bolt columns + rust/grime streaks dripping from bolt heads
  const boltCols = [132, 376, 648, 892];
  for (const bx of boltCols) {
    for (let p = 0; p < plankCount; p++) {
      const by = Math.round((p + 0.5) * plankH);
      // Grime teardrop below each mounting bolt
      const dg = ctx.createLinearGradient(bx, by, bx, by + 48 + rng() * 32);
      dg.addColorStop(0, 'rgba(14, 15, 11, 0.45)');
      dg.addColorStop(1, 'rgba(14, 15, 11, 0.0)');
      ctx.fillStyle = dg;
      ctx.fillRect(bx - 4, by, 8, 56);

      // Bolt head dot + bump
      ctx.fillStyle = 'rgba(34, 42, 38, 0.85)';
      ctx.beginPath(); ctx.arc(bx, by, 4.2, 0, Math.PI * 2); ctx.fill();
      bctx.fillStyle = '#dadada';
      bctx.beginPath(); bctx.arc(bx, by, 4.5, 0, Math.PI * 2); bctx.fill();
    }
  }

  // 5. Heavy Realistic Jakarta Tol Diesel Exhaust Soot, Algae/Mildew & Tropical Rain Runoff Grime!
  // Top edge soot & rain-drip shadow from steel gantry frame
  const topSoot = ctx.createLinearGradient(0, 0, 0, 138);
  topSoot.addColorStop(0.0, 'rgba(12, 13, 10, 0.62)');
  topSoot.addColorStop(0.35, 'rgba(14, 16, 12, 0.30)');
  topSoot.addColorStop(1.0, 'rgba(14, 16, 12, 0.0)');
  ctx.fillStyle = topSoot;
  ctx.fillRect(0, 0, W, 138);

  // Bottom road-spray exhaust grime band
  const botSoot = ctx.createLinearGradient(0, H, 0, H - 115);
  botSoot.addColorStop(0.0, 'rgba(15, 14, 11, 0.56)');
  botSoot.addColorStop(0.45, 'rgba(18, 17, 13, 0.22)');
  botSoot.addColorStop(1.0, 'rgba(18, 17, 13, 0.0)');
  ctx.fillStyle = botSoot;
  ctx.fillRect(0, H - 115, W, 115);

  // Side-edge weathering & rust/dust darkening
  const leftEdge = ctx.createLinearGradient(0, 0, 75, 0);
  leftEdge.addColorStop(0, 'rgba(12, 14, 11, 0.42)');
  leftEdge.addColorStop(1, 'rgba(12, 14, 11, 0.0)');
  ctx.fillStyle = leftEdge; ctx.fillRect(0, 0, 75, H);

  const rightEdge = ctx.createLinearGradient(W, 0, W - 75, 0);
  rightEdge.addColorStop(0, 'rgba(12, 14, 11, 0.42)');
  rightEdge.addColorStop(1, 'rgba(12, 14, 11, 0.0)');
  ctx.fillStyle = rightEdge; ctx.fillRect(W - 75, 0, 75, H);

  // 150 realistic irregular rain-runoff dirt & soot drip streaks (vary roughness too!)
  for (let i = 0; i < 150; i++) {
    const sx = rng() * W;
    const sy = rng() < 0.72 ? (rng() * 65) : (rng() * H * 0.65);
    const sh = 65 + rng() * 290;
    const sw = 2 + rng() * 9;
    const alpha = 0.08 + rng() * 0.22;
    const dg = ctx.createLinearGradient(sx, sy, sx, sy + sh);
    dg.addColorStop(0, `rgba(12, 13, 9, ${alpha})`);
    dg.addColorStop(0.6, `rgba(18, 18, 13, ${alpha * 0.55})`);
    dg.addColorStop(1, 'rgba(18, 18, 13, 0.0)');
    ctx.fillStyle = dg;
    ctx.fillRect(sx, sy, sw, sh);

    // Wet rain runoff path is slightly smoother than dusty matte sheeting
    const isWetTrack = rng() < 0.45;
    rctx.fillStyle = isWetTrack ? 'rgba(110, 110, 110, 0.45)' : 'rgba(232, 232, 232, 0.45)';
    rctx.fillRect(sx, sy, sw * 1.1, sh);
  }

  // Dust/grime raises matte roughness along top/bottom edges
  rctx.fillStyle = 'rgba(242, 242, 242, 0.65)';
  rctx.fillRect(0, 0, W, 62);
  rctx.fillRect(0, H - 54, W, 54);

  // Subtle surface scuff marks & minor weathered scratches
  ctx.strokeStyle = 'rgba(195, 204, 198, 0.08)';
  for (let i = 0; i < 24; i++) {
    ctx.lineWidth = 1 + rng() * 1.5;
    const x0 = rng() * W;
    const y0 = rng() * H;
    ctx.beginPath();
    ctx.moveTo(x0, y0);
    ctx.lineTo(x0 + (rng() - 0.5) * 90, y0 + (rng() - 0.5) * 55);
    ctx.stroke();
  }

  // 6. Build realistic UNEVEN OVERHEAD FLOODLIGHT emissiveMap (brighter directly beneath the 2 overhead lamps, moody & dim in dirty corners!)
  ectx.drawImage(colCanvas, 0, 0);
  // Multiply by overhead floodlight falloff mask using 'multiply' compositing
  ectx.globalCompositeOperation = 'multiply';
  ectx.fillStyle = '#242926'; // dark unlit ambient base so bottom/corners never glow uniformly!
  ectx.fillRect(0, 0, W, H);
  ectx.globalCompositeOperation = 'lighter';
  // Two overhead cantilevered floodlight cones shining down onto the weathered retroreflective sign
  const lampXs = [W * 0.27, W * 0.73];
  const maskCanvas = document.createElement('canvas');
  maskCanvas.width = W; maskCanvas.height = H;
  const mctx = maskCanvas.getContext('2d');
  mctx.fillStyle = '#2d322f';
  mctx.fillRect(0, 0, W, H);
  for (const lx of lampXs) {
    const lg = mctx.createRadialGradient(lx, H * 0.14, 24, lx, H * 0.34, W * 0.46);
    lg.addColorStop(0.0, 'rgba(235, 240, 232, 0.92)');
    lg.addColorStop(0.45, 'rgba(155, 162, 152, 0.55)');
    lg.addColorStop(1.0, 'rgba(0, 0, 0, 0.0)');
    mctx.fillStyle = lg;
    mctx.fillRect(0, 0, W, H);
  }
  ectx.globalCompositeOperation = 'source-over';
  ectx.clearRect(0, 0, W, H);
  ectx.drawImage(colCanvas, 0, 0);
  ectx.globalCompositeOperation = 'multiply';
  ectx.drawImage(maskCanvas, 0, 0);
  ectx.globalCompositeOperation = 'source-over';

  const makeTex = (canvas, isColor) => {
    const tex = new THREE.CanvasTexture(canvas);
    if (isColor) tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = anisotropy;
    tex.needsUpdate = true;
    return tex;
  };

  return {
    map: makeTex(colCanvas, true),
    emissiveMap: makeTex(emisCanvas, true),
    roughnessMap: makeTex(roughCanvas, false),
    bumpMap: makeTex(bumpCanvas, false),
  };
}

function createSpeedLimit80Texture(anisotropy = 4) {
  const rng = mulberry32(4080);
  const S = 256;
  const c = document.createElement('canvas');
  c.width = S;
  c.height = S;
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, S, S);

  // Weathered off-white aluminum disc (not blinding sterile white)
  ctx.beginPath();
  ctx.arc(S * 0.5, S * 0.5, S * 0.47, 0, Math.PI * 2);
  ctx.fillStyle = '#cfd4d2';
  ctx.fill();

  // Slightly weathered Indonesian regulatory crimson red ring
  ctx.beginPath();
  ctx.arc(S * 0.5, S * 0.5, S * 0.405, 0, Math.PI * 2);
  ctx.strokeStyle = '#a81e1c';
  ctx.lineWidth = 24;
  ctx.stroke();

  // Authentic condensed DIN/highway-gothic "80"
  ctx.fillStyle = '#181b1d';
  ctx.font = '700 120px "Bahnschrift SemiBold Condensed", "Arial Narrow", sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('80', S * 0.5, S * 0.48);

  ctx.font = '600 26px "Bahnschrift Condensed", "Arial Narrow", sans-serif';
  ctx.fillText('km/j', S * 0.5, S * 0.75);

  // Realistic exhaust soot & rain dirt streaks + rim rust spots + mounting bolts
  ctx.save();
  ctx.beginPath();
  ctx.arc(S * 0.5, S * 0.5, S * 0.47, 0, Math.PI * 2);
  ctx.clip();
  const topGrime = ctx.createLinearGradient(0, 0, 0, S * 0.45);
  topGrime.addColorStop(0, 'rgba(18, 16, 12, 0.48)');
  topGrime.addColorStop(1, 'rgba(18, 16, 12, 0.0)');
  ctx.fillStyle = topGrime;
  ctx.fillRect(0, 0, S, S * 0.45);
  for (let i = 0; i < 28; i++) {
    const x = rng() * S;
    ctx.fillStyle = `rgba(22, 20, 15, ${0.08 + rng() * 0.16})`;
    ctx.fillRect(x, rng() * 40, 2 + rng() * 4, 40 + rng() * 140);
  }
  ctx.fillStyle = '#2d2620';
  ctx.beginPath(); ctx.arc(S * 0.5, 24, 4, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.arc(S * 0.5, S - 24, 4, 0, Math.PI * 2); ctx.fill();
  ctx.restore();

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = anisotropy;
  return tex;
}

/**
 * Generates a high-detail 1024x1024 seamless PBR Asphalt texture set (albedo + normal + roughness)
 * with realistic crushed-stone basalt/granite aggregate pebbles, snaking black tar crack repairs,
 * subtle resurfacing tarmac patches, and coarse porous bitumen micro-relief!
 */
function createAsphaltTextures(anisotropy = 8) {
  const rng = mulberry32(86991);
  const S = 1024;

  // Heightfield float buffer [0..1] for accurate Sobel tangent-space normal map + aggregate albedo
  const height = new Float32Array(S * S);
  const albedo = new Uint8ClampedArray(S * S * 4);
  const rough  = new Uint8ClampedArray(S * S * 4);

  // 1. Seamless low-frequency macro road unevenness & resurfacing patches (32x32 lattice)
  const gN = 32;
  const gLat = new Float32Array(gN * gN);
  for (let i = 0; i < gLat.length; i++) gLat[i] = rng();
  const samplePeriodic = (u, v, freq) => {
    const gx = u * freq;
    const gy = v * freq;
    const x0 = ((Math.floor(gx) % gN) + gN) % gN;
    const y0 = ((Math.floor(gy) % gN) + gN) % gN;
    const x1 = (x0 + 1) % gN;
    const y1 = (y0 + 1) % gN;
    const fx = gx - Math.floor(gx);
    const fy = gy - Math.floor(gy);
    const sx = fx * fx * (3 - 2 * fx);
    const sy = fy * fy * (3 - 2 * fy);
    const v00 = gLat[y0 * gN + x0];
    const v10 = gLat[y0 * gN + x1];
    const v01 = gLat[y1 * gN + x0];
    const v11 = gLat[y1 * gN + x1];
    return (v00 + (v10 - v00) * sx) * (1 - sy) + (v01 + (v11 - v01) * sx) * sy;
  };

  // 2. Populate dense coarse + fine crushed-stone mineral aggregate across 1024x1024
  for (let y = 0; y < S; y++) {
    const v = y / S;
    for (let x = 0; x < S; x++) {
      const u = x / S;
      const idx = y * S + x;

      const macro = samplePeriodic(u, v, 4) * 0.55 + samplePeriodic(u + 0.31, v + 0.17, 10) * 0.30 + samplePeriodic(u + 0.67, v + 0.43, 24) * 0.15;
      // High-frequency crushed basalt/granite stone pebble grain
      const nFine = rng();
      const pebble = nFine > 0.74 ? (0.65 + (nFine - 0.74) * 1.35) : (nFine * 0.52);
      const hVal = clamp(macro * 0.38 + pebble * 0.62, 0.0, 1.0);
      height[idx] = hVal;

      // Crushed asphalt stone color: matte dark charcoal bitumen with occasional slate/quartz specks
      const isLightStone = nFine > 0.91;
      const isWarmSpeck  = nFine > 0.85 && nFine <= 0.91 && rng() < 0.45;
      const baseTone = 24 + macro * 22 + pebble * 34;
      let r = baseTone;
      let g = baseTone + 1.5;
      let b = baseTone + 4.0;
      if (isLightStone) {
        const boost = 24 + rng() * 34;
        r += boost; g += boost; b += boost + 3;
      } else if (isWarmSpeck) {
        r += 16; g += 11; b += 5;
      }

      const p4 = idx * 4;
      albedo[p4]     = clamp(Math.round(r), 10, 125);
      albedo[p4 + 1] = clamp(Math.round(g), 11, 128);
      albedo[p4 + 2] = clamp(Math.round(b), 13, 134);
      albedo[p4 + 3] = 255;

      // Rough porous asphalt stones: mostly very rough (185..245), tiny stone facets slightly lower
      const roughByte = clamp(Math.round(238 - macro * 32 - (isLightStone ? 36 : pebble * 22)), 145, 250);
      rough[p4] = rough[p4 + 1] = rough[p4 + 2] = roughByte;
      rough[p4 + 3] = 255;
    }
  }

  // 3. Stamp 14,000 crisp multi-pixel crushed aggregate gravel chips (2..5px) so close-up shots show real tarmac grit!
  const setWrapped = (px, py, dr, dg, db, dh, rByte) => {
    const wx = ((px % S) + S) % S;
    const wy = ((py % S) + S) % S;
    const idx = wy * S + wx;
    height[idx] = clamp(height[idx] + dh, 0.0, 1.0);
    const p4 = idx * 4;
    albedo[p4]     = clamp(albedo[p4] + dr, 8, 138);
    albedo[p4 + 1] = clamp(albedo[p4 + 1] + dg, 9, 140);
    albedo[p4 + 2] = clamp(albedo[p4 + 2] + db, 11, 146);
    if (rByte !== null) {
      rough[p4] = rough[p4 + 1] = rough[p4 + 2] = rByte;
    }
  };

  for (let i = 0; i < 14000; i++) {
    const cx = Math.floor(rng() * S);
    const cy = Math.floor(rng() * S);
    const rad = rng() < 0.72 ? 1 : 2;
    const bright = rng() < 0.52;
    const delta = bright ? (12 + Math.floor(rng() * 28)) : -(8 + Math.floor(rng() * 14));
    const dh = bright ? (0.14 + rng() * 0.16) : -(0.12 + rng() * 0.12);
    const rVal = bright ? (168 + Math.floor(rng() * 44)) : (220 + Math.floor(rng() * 30));
    for (let dy = -rad; dy <= rad; dy++) {
      for (let dx = -rad; dx <= rad; dx++) {
        if (dx * dx + dy * dy <= rad * rad + 0.35) {
          setWrapped(cx + dx, cy + dy, delta, delta, delta + 1, dh, rVal);
        }
      }
    }
  }

  // 4. Add authentic Tol Dalam Kota resurfacing repair patch (subtle darker coarse tarmac overlay)
  const patchX0 = 110, patchX1 = 470, patchY0 = 180, patchY1 = 760;
  for (let y = patchY0; y < patchY1; y++) {
    for (let x = patchX0; x < patchX1; x++) {
      const edgeX = Math.min(x - patchX0, patchX1 - 1 - x);
      const edgeY = Math.min(y - patchY0, patchY1 - 1 - y);
      const edge = Math.min(edgeX, edgeY);
      const fade = clamp(edge / 14.0, 0.0, 1.0);
      const idx = y * S + x;
      const p4 = idx * 4;
      // Slightly darker newer bitumen inside patch + crisp black tar seal along perimeter!
      const isBorder = edge < 4;
      if (isBorder) {
        albedo[p4] = 12; albedo[p4 + 1] = 13; albedo[p4 + 2] = 15;
        height[idx] = clamp(height[idx] - 0.18, 0.0, 1.0);
        rough[p4] = rough[p4 + 1] = rough[p4 + 2] = 82; // shiny black tar sealant border
      } else {
        albedo[p4]     = Math.round(albedo[p4] * (1.0 - 0.22 * fade));
        albedo[p4 + 1] = Math.round(albedo[p4 + 1] * (1.0 - 0.22 * fade));
        albedo[p4 + 2] = Math.round(albedo[p4 + 2] * (1.0 - 0.20 * fade));
      }
    }
  }

  // 5. Add 5 snaking black bitumen tar-sealed road cracks (classic Indonesian highway maintenance!)
  for (let c = 0; c < 5; c++) {
    let cx = rng() * S;
    let cy = rng() * S;
    const isLongitudinal = c < 3;
    const steps = 220 + Math.floor(rng() * 180);
    let ang = isLongitudinal ? (Math.PI * 0.5 + (rng() - 0.5) * 0.3) : ((rng() - 0.5) * 0.45);
    for (let s = 0; s < steps; s++) {
      ang += (rng() - 0.5) * 0.34;
      cx += Math.cos(ang) * 2.1;
      cy += Math.sin(ang) * 2.1;
      const ix = Math.round(cx);
      const iy = Math.round(cy);
      for (let dy = -2; dy <= 2; dy++) {
        for (let dx = -2; dx <= 2; dx++) {
          const d2 = dx * dx + dy * dy;
          if (d2 <= 4) {
            const wx = ((ix + dx) % S + S) % S;
            const wy = ((iy + dy) % S + S) % S;
            const idx = wy * S + wx;
            const p4 = idx * 4;
            const core = d2 <= 1;
            albedo[p4]     = core ? 9  : Math.round(albedo[p4] * 0.55);
            albedo[p4 + 1] = core ? 10 : Math.round(albedo[p4 + 1] * 0.55);
            albedo[p4 + 2] = core ? 12 : Math.round(albedo[p4 + 2] * 0.58);
            height[idx] = clamp(height[idx] - (core ? 0.28 : 0.10), 0.0, 1.0);
            rough[p4] = rough[p4 + 1] = rough[p4 + 2] = core ? 78 : 132;
          }
        }
      }
    }
  }

  // 6. Compute crisp seamless tangent-space Normal Map from heightfield via wrapped Sobel filter
  const normal = new Uint8ClampedArray(S * S * 4);
  const strength = 3.2;
  for (let y = 0; y < S; y++) {
    const ym = (y - 1 + S) % S;
    const yp = (y + 1) % S;
    for (let x = 0; x < S; x++) {
      const xm = (x - 1 + S) % S;
      const xp = (x + 1) % S;
      const tl = height[ym * S + xm], t = height[ym * S + x], tr = height[ym * S + xp];
      const l  = height[y  * S + xm],                        r  = height[y  * S + xp];
      const bl = height[yp * S + xm], b = height[yp * S + x], br = height[yp * S + xp];
      const gx = (tr + 2 * r + br) - (tl + 2 * l + bl);
      const gy = (bl + 2 * b + br) - (tl + 2 * t + tr);
      let nx = -gx * strength;
      let ny = -gy * strength;
      let nz = 1.0;
      const invL = 1.0 / Math.hypot(nx, ny, nz);
      nx *= invL; ny *= invL; nz *= invL;
      const p4 = (y * S + x) * 4;
      normal[p4]     = Math.round((nx * 0.5 + 0.5) * 255);
      normal[p4 + 1] = Math.round((ny * 0.5 + 0.5) * 255);
      normal[p4 + 2] = Math.round((nz * 0.5 + 0.5) * 255);
      normal[p4 + 3] = 255;
    }
  }

  const mkDataTex = (arr, isColor) => {
    const c = document.createElement('canvas');
    c.width = S; c.height = S;
    const cx = c.getContext('2d');
    cx.putImageData(new ImageData(arr, S, S), 0, 0);
    const tex = new THREE.CanvasTexture(c);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.anisotropy = Math.min(16, anisotropy);
    if (isColor) tex.colorSpace = THREE.SRGBColorSpace;
    tex.needsUpdate = true;
    return tex;
  };

  return {
    map: mkDataTex(albedo, true),
    normalMap: mkDataTex(normal, false),
    roughnessMap: mkDataTex(rough, false),
  };
}

/**
 * Generates an authentic Indonesian amber LED dot-matrix Variable Message Sign (VMS).
 * Returns separate dot-matrix pixel alpha mask texture so our ShaderMaterial drives
 * ONLY the lit amber LED pixels above HDR bloom threshold (~3.8) while bezel stays #06080c!
 */
function createVMSTexture(line1, line2, anisotropy = 4) {
  const W = 1024;
  const H = 256;
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const ctx = c.getContext('2d');

  ctx.fillStyle = '#000000';
  ctx.fillRect(0, 0, W, H);

  // Caution warning triangle on left (drawn in green channel for independent blink + red for always-on text!)
  // Wait: simpler & cleaner: draw glowing amber text in R channel (0..255) and blinking caution icons in G channel!
  // Let's draw bright white on an offscreen canvas, then quantize onto an LED dot grid!
  const src = document.createElement('canvas');
  src.width = W;
  src.height = H;
  const sctx = src.getContext('2d');
  sctx.fillStyle = '#000000';
  sctx.fillRect(0, 0, W, H);

  // Red channel = steady amber LED text
  sctx.fillStyle = '#ff0000';
  sctx.font = '900 58px "Courier New", Consolas, monospace';
  sctx.textAlign = 'center';
  sctx.textBaseline = 'middle';
  sctx.fillText(line1, W * 0.53, 86);

  sctx.font = '900 44px "Courier New", Consolas, monospace';
  sctx.fillText(line2, W * 0.53, 174);

  // Green channel = flashing caution triangles on left & right
  const drawWarnTri = (cx, cy, r) => {
    sctx.strokeStyle = '#00ff00';
    sctx.lineWidth = 10;
    sctx.beginPath();
    sctx.moveTo(cx, cy - r);
    sctx.lineTo(cx + r * 0.96, cy + r * 0.78);
    sctx.lineTo(cx - r * 0.96, cy + r * 0.78);
    sctx.closePath();
    sctx.stroke();
    sctx.fillStyle = '#00ff00';
    sctx.fillRect(cx - 5, cy - r * 0.35, 10, r * 0.62);
    sctx.fillRect(cx - 5, cy + r * 0.40, 10, 10);
  };
  drawWarnTri(76, H * 0.5, 50);
  drawWarnTri(W - 62, H * 0.5, 42);

  // Sample onto crisp LED dot-matrix cells (8px spacing)
  const imgData = sctx.getImageData(0, 0, W, H).data;
  const pitch = 8;
  for (let y = 4; y < H; y += pitch) {
    for (let x = 4; x < W; x += pitch) {
      const idx = (y * W + x) * 4;
      const r = imgData[idx];
      const g = imgData[idx + 1];
      if (r > 60 || g > 60) {
        ctx.fillStyle = `rgb(${r}, ${g}, 0)`;
        ctx.beginPath();
        ctx.arc(x, y, 2.85, 0, Math.PI * 2);
        ctx.fill();
      } else {
        // Faint unlit LED diode dot in blue channel for subtle industrial screen texture
        ctx.fillStyle = 'rgb(0, 0, 28)';
        ctx.fillRect(x - 1, y - 1, 2, 2);
      }
    }
  }

  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = anisotropy;
  return tex;
}

function createRadialLightDecalTexture(innerRgba, midRgba) {
  const S = 128;
  const c = document.createElement('canvas');
  c.width = S;
  c.height = S;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(S * 0.5, S * 0.5, 2, S * 0.5, S * 0.5, S * 0.5);
  g.addColorStop(0.0, innerRgba);
  g.addColorStop(0.38, midRgba);
  g.addColorStop(1.0, 'rgba(0,0,0,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, S, S);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createTruckRearChevronTexture() {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 64;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#f0c418';
  ctx.fillRect(0, 0, 256, 64);
  ctx.fillStyle = '#d41b1b';
  for (let x = -64; x < 320; x += 48) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x + 24, 0);
    ctx.lineTo(x + 48, 64);
    ctx.lineTo(x + 24, 64);
    ctx.closePath();
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// ============================================================================
// CUSTOM WET RAIN-SOAKED URBAN TOLL ASPHALT REFLECTOR SHADER (LINEAR HDR)
// ============================================================================

const WetTollAsphaltShader = {
  name: 'WetTollAsphaltShader',
  uniforms: {
    color: { value: null },
    tDiffuse: { value: null },
    textureMatrix: { value: null },
    uAsphaltMap: { value: null },
    uAsphaltNormal: { value: null },
    uAsphaltRough: { value: null },
    uScrollDist: { value: 0.0 },
    uTime: { value: 0.0 },
    uCarPos: { value: new THREE.Vector3(2.65, 0.0, 0.0) },
    uCarYaw: { value: 0.0 },
    uFlame: { value: 0.0 },
    uFogColor: { value: new THREE.Color('#0a1324') },
  },
  vertexShader: /* glsl */`
    uniform mat4 textureMatrix;
    varying vec4 vReflUv;
    varying vec3 vWorldPos;
    void main() {
      vReflUv = textureMatrix * vec4(position, 1.0);
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vWorldPos = wp.xyz;
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `,
  fragmentShader: /* glsl */`
    uniform vec3 color;
    uniform sampler2D tDiffuse;
    uniform sampler2D uAsphaltMap;
    uniform sampler2D uAsphaltNormal;
    uniform sampler2D uAsphaltRough;
    uniform float uScrollDist;
    uniform float uTime;
    uniform vec3 uCarPos;
    uniform float uCarYaw;
    uniform float uFlame;
    uniform vec3 uFogColor;

    varying vec4 vReflUv;
    varying vec3 vWorldPos;

    float hash(vec2 p) {
      return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
    }

    float vnoise(vec2 p) {
      vec2 i = floor(p);
      vec2 f = fract(p);
      vec2 u = f * f * (3.0 - 2.0 * f);
      return mix(
        mix(hash(i + vec2(0.0, 0.0)), hash(i + vec2(1.0, 0.0)), u.x),
        mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
        u.y
      );
    }

    float fbm(vec2 p) {
      float v = 0.0;
      float a = 0.5;
      for (int i = 0; i < 4; i++) {
        v += a * vnoise(p);
        p = p * 2.04 + vec2(13.7, 7.3);
        a *= 0.5;
      }
      return v;
    }

    // Delicate micro-scale (~10-18 cm) concentric raindrop puddle ripples
    vec2 rainRippleGrad(vec2 uv, float t) {
      vec2 grad = vec2(0.0);
      for (int layer = 0; layer < 2; layer++) {
        float sc = (layer == 0) ? 2.65 : 4.45;
        vec2 st = uv * sc + vec2(float(layer) * 5.7, float(layer) * 3.1);
        vec2 id = floor(st);
        vec2 f = fract(st);
        float h1 = hash(id);
        float h2 = hash(id + vec2(19.3, 47.1));
        vec2 ctr = vec2(0.22 + 0.56 * h1, 0.22 + 0.56 * h2);
        float age = fract(t * (1.45 + 0.65 * h1) + h2 * 3.7);
        vec2 diff = f - ctr;
        float d = length(diff);
        float rad = age * 0.40;
        float env = (1.0 - age) * smoothstep(0.0, 0.08, age) * exp(-pow((d - rad) * 20.0, 2.0)) * 0.45;
        float wave = sin((d - rad) * 46.0) * env;
        grad += (diff / max(d, 0.002)) * wave;
      }
      return grad;
    }

    float sdRoundBox(vec2 p, vec2 b, float r) {
      vec2 q = abs(p) - b + r;
      return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
    }

    void main() {
      vec2 p = vWorldPos.xz;
      float zScroll = p.y - uScrollDist; // Features move toward +Z at SPEED m/s
      float camDist = length(vWorldPos - cameraPosition);
      float absX = abs(p.x);

      // 1. REAL multi-scale crushed-stone asphalt PBR sampling (4.2m fine gravel + 15.0m resurfacing wear)
      vec2 uvFine  = vec2(p.x, zScroll) / 4.2;
      vec2 uvMacro = vec2(p.x + 1.9, zScroll * 0.85) / 15.0;
      vec3 asphTexFine  = texture2D(uAsphaltMap, uvFine).rgb;
      vec3 asphTexMacro = texture2D(uAsphaltMap, uvMacro).rgb;
      vec3 asphNormRaw  = texture2D(uAsphaltNormal, uvFine).xyz * 2.0 - 1.0;
      float asphRough   = texture2D(uAsphaltRough, uvFine).r * 0.72 + texture2D(uAsphaltRough, uvMacro).r * 0.28;

      // Crushed aggregate gravel luminance & real road macro variation (patches, paving seams, worn ruts)
      float grain = clamp(dot(asphTexFine, vec3(0.333)) * 2.4, 0.0, 1.0);
      float macro = fbm(vec2(p.x * 0.34 + 2.9, zScroll * 0.095));
      float macroPatch = fbm(vec2(p.x * 0.14 - 4.1, zScroll * 0.045));

      // Longitudinal paving cold-joint seams between lanes (+-4.20, +-7.70)
      float paveSeam = exp(-pow(abs(absX - 4.20) * 18.0, 2.0)) + exp(-pow(abs(absX - 7.70) * 18.0, 2.0));

      // HIGH-CONTRAST ORGANIC RAINWATER PUDDLE ISLANDS (~42-48% gleaming standing water vs ~52-58% rough gritty damp asphalt!)
      float inLanes = step(0.72, absX) * step(absX, 11.20);
      float laneLocal = abs(mod(max(0.0, absX - 0.70), 3.50) - 1.75);
      float tireRut = exp(-pow((laneLocal - 0.78) * 2.65, 2.0)) * inLanes;
      float edgePool = smoothstep(10.65, 12.20, absX) * 0.34 + smoothstep(1.30, 0.64, absX) * 0.30;
      float puddleNoise = fbm(vec2(p.x * 0.38 + 2.9, zScroll * 0.14));
      float puddleField = puddleNoise + tireRut * 0.18 + edgePool - (asphRough - 0.80) * 0.16;
      // Crisp organic puddle shoreline separating smooth mirror water pools from rough crushed-stone asphalt!
      float puddles = smoothstep(0.47, 0.56, puddleField);
      // Dark soaked 10-15cm asphalt border hugging every puddle shoreline (iconic real-life wet-road cue!)
      float shoreWetRing = smoothstep(0.37, 0.48, puddleField) * (1.0 - puddles);
      float dampness = clamp(smoothstep(0.24, 0.52, puddleField), 0.14, 1.0);

      // 2. Transverse steel bridge expansion joints every 30.0m (synced to config.js suspension bump!)
      float jointCycle = mod(zScroll + 0.22, 30.0) - 0.22;
      float jointPlate = smoothstep(0.15, 0.11, abs(jointCycle));
      float jointGap   = smoothstep(0.19, 0.15, abs(jointCycle)) * (1.0 - jointPlate);
      float jointRib   = 0.5 + 0.5 * sin(p.x * 26.0);

      // 3. Crisp concentric raindrop ripples across standing puddle mirrors + stone normal scatter on rough asphalt!
      float ripFade = smoothstep(28.0, 4.0, camDist) * puddles;
      vec2 ripGrad = rainRippleGrad(vec2(p.x, zScroll), uTime) * ripFade * 1.45;
      float windRip = sin(p.x * 18.0 + uTime * 8.5) * sin(zScroll * 6.0 - uTime * 15.0) * 0.0014 * puddles;

      // Effective surface normal: coarse crushed stone on rough damp asphalt -> mirror-flat rippled water inside puddles!
      vec3 stoneNormal = normalize(vec3(asphNormRaw.x * 1.15, 1.0, asphNormRaw.y * 1.15));
      vec3 waterNormal = normalize(vec3(ripGrad.x * 0.85, 1.0, ripGrad.y * 0.85));
      vec3 surfNormal  = normalize(mix(stoneNormal, waterNormal, puddles * 0.96));

      vec2 reflUv = vReflUv.xy / max(vReflUv.w, 0.0001);
      // Rough damp asphalt scatters reflections completely; standing water puddles hold CRISP liquid water reflections!
      float stoneScatter = (1.0 - puddles) * 0.038;
      float xDist = surfNormal.x * mix(0.038, 0.0095, puddles) + (macro - 0.5) * mix(0.009, 0.002, puddles) + windRip;
      float yBias = surfNormal.z * mix(0.024, 0.0065, puddles);
      float ySpread = mix(0.048, 0.0042, puddles) * (1.0 - jointPlate * 0.35);
      float xSpread = mix(0.015 + stoneScatter * 0.25, 0.0014, puddles);

      vec3 refl = vec3(0.0);
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist - xSpread * 0.60, yBias - ySpread * 1.00), 0.002, 0.998)).rgb * 0.036;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist + xSpread * 0.45, yBias - ySpread * 0.75), 0.002, 0.998)).rgb * 0.074;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist - xSpread * 0.35, yBias - ySpread * 0.50), 0.002, 0.998)).rgb * 0.125;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist + xSpread * 0.25, yBias - ySpread * 0.25), 0.002, 0.998)).rgb * 0.170;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist * 0.65,           yBias),                  0.002, 0.998)).rgb * 0.190;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist - xSpread * 0.25, yBias + ySpread * 0.25), 0.002, 0.998)).rgb * 0.170;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist + xSpread * 0.35, yBias + ySpread * 0.50), 0.002, 0.998)).rgb * 0.125;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist - xSpread * 0.45, yBias + ySpread * 0.75), 0.002, 0.998)).rgb * 0.074;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist + xSpread * 0.60, yBias + ySpread * 1.00), 0.002, 0.998)).rgb * 0.036;

      // Boost crisp liquid water reflection luminance inside standing puddles so car, taillights & PJU gleam vividly!
      vec3 reflClamped = refl / (1.0 + max(vec3(0.0), refl - 2.65) * 0.38);
      float reflLum = dot(reflClamped, vec3(0.2126, 0.7152, 0.0722));
      vec3 reflTinted = reflClamped * mix(vec3(0.70, 0.78, 0.92), vec3(1.04, 1.01, 0.98), smoothstep(0.18, 1.25, reflLum))
                      * mix(1.0, 1.48, puddles);

      // 4. REAL Textured Coarse Charcoal-Grey Crushed-Stone Asphalt Base Albedo
      vec3 gravelAlbedo = mix(asphTexFine, asphTexMacro, 0.28);
      vec3 asphalt = gravelAlbedo * vec3(0.135, 0.140, 0.152); // clearly readable matte-damp crushed stone tarmac
      // Darker tire-oil rubber tracks + longitudinal paving cold seams + darkened puddle shoreline + deep puddle water!
      asphalt *= (1.0 - tireRut * 0.22) * (1.0 - paveSeam * 0.32) * (1.0 - shoreWetRing * 0.42);
      asphalt *= mix(1.0, 0.72, dampness * 0.45) * mix(1.0, 0.32, puddles);
      // Subtle ambient night sky diffuse illumination on coarse stone texture so grit reads clearly!
      float stoneNdotUp = clamp(surfNormal.y, 0.35, 1.0);
      asphalt *= (0.72 + 0.42 * stoneNdotUp);

      // 5. Authentically rain-worn, wet-darkened Indonesian Tol Dalam Kota markings (subtle focus on hero car)
      float aa = 0.014 + camDist * 0.00075;
      float paintWear = (0.50 + 0.34 * vnoise(vec2(p.x * 11.0, zScroll * 2.2))) * (0.76 + 0.24 * grain);
      float wetDarken = mix(1.0, 0.62, puddles);

      // Solid yellow median shoulder edge lines at x = +-0.72 (width 0.14m -> half-width 0.07m)
      float yellowMask = smoothstep(0.070 + aa, 0.070 - aa * 0.4, abs(absX - 0.72));

      // Dashed white lane dividers at x = +-4.20 and +-7.70 (3.5m on / 6.5m off, 10m period)
      float dashCycle = mod(zScroll, 10.0);
      float dashOn = smoothstep(0.0, 0.09, dashCycle) * smoothstep(3.56, 3.44, dashCycle);
      float divMask = (
        smoothstep(0.070 + aa, 0.070 - aa * 0.4, abs(absX - 4.20)) +
        smoothstep(0.070 + aa, 0.070 - aa * 0.4, abs(absX - 7.70))
      ) * dashOn;

      // Solid white outer shoulder lines at x = +-11.20 (width 0.16m -> half-width 0.08m)
      float outerMask = smoothstep(0.080 + aa, 0.080 - aa * 0.4, abs(absX - 11.20));

      // Subtle rain-worn painted directional arrows every 60m (low contrast so overhead shots stay on GR86)
      float arrowZ = mod(zScroll + 15.0, 60.0) - 30.0;
      float azDir = (p.x >= 0.0) ? arrowZ : -arrowZ;
      float shaft = smoothstep(0.15 + aa, 0.13, laneLocal) *
                    smoothstep(-0.62, -0.52, azDir) * smoothstep(2.35, 2.25, azDir);
      float headSpan = clamp((azDir + 2.35) * 0.30, 0.0, 0.58);
      float head = smoothstep(headSpan + aa, headSpan - 0.02, laneLocal) *
                   smoothstep(-2.38, -2.30, azDir) * smoothstep(-0.48, -0.58, azDir);
      float arrowMask = clamp(shaft + head, 0.0, 1.0) * inLanes * 0.22;

      // Subtle tire-worn painted "80" speed stencil in Hero Lane 2 (x = +5.95) every 120m
      float stZ = mod(zScroll + 75.0, 120.0) - 60.0;
      float mask80 = 0.0;
      if (p.x > 4.6 && p.x < 7.3 && abs(stZ) < 2.2) {
        vec2 p8Top = vec2(p.x - 5.42, stZ + 0.62);
        vec2 p8Bot = vec2(p.x - 5.42, stZ - 0.62);
        float d8Top = abs(sdRoundBox(p8Top, vec2(0.34, 0.62), 0.24)) - 0.095;
        float d8Bot = abs(sdRoundBox(p8Bot, vec2(0.37, 0.68), 0.26)) - 0.095;
        float d8 = min(d8Top, d8Bot);
        vec2 p0 = vec2(p.x - 6.48, stZ);
        float d0 = abs(sdRoundBox(p0, vec2(0.37, 1.24), 0.29)) - 0.095;
        float d80 = min(d8, d0);
        mask80 = smoothstep(aa + 0.015, -0.01, d80) * 0.18;
      }

      // Suppress road paint across steel expansion joints
      float paintSuppress = 1.0 - clamp(jointPlate + jointGap, 0.0, 1.0);
      float whiteAlpha = clamp(divMask + outerMask + arrowMask + mask80, 0.0, 1.0) * paintSuppress;
      float yellowAlpha = yellowMask * paintSuppress;

      vec3 yellowCol = vec3(0.46, 0.30, 0.025) * paintWear * wetDarken;
      vec3 whiteCol  = vec3(0.34, 0.38, 0.43) * paintWear * wetDarken;
      asphalt = mix(asphalt, whiteCol, whiteAlpha * 0.70);
      asphalt = mix(asphalt, yellowCol, yellowAlpha * 0.76);

      // Apply metallic steel expansion joint plate & dark rubber gap
      vec3 steelJoint = vec3(0.052, 0.062, 0.076) * (0.82 + 0.36 * jointRib);
      asphalt = mix(asphalt, vec3(0.002, 0.003, 0.005), jointGap);
      asphalt = mix(asphalt, steelJoint, jointPlate);

      // 6. Physically-based High-Contrast Rough-Asphalt vs Gleaming-Puddle-Mirror reflection!
      // Non-puddle damp tarmac stays ROUGH & MATTE (0.04..0.14); standing water puddles reflect vividly (0.45..0.92)!
      vec3 viewDir = normalize(cameraPosition - vWorldPos);
      float ndv = clamp(dot(surfNormal, viewDir), 0.0, 1.0);
      float fresnel = 0.05 + 0.95 * pow(max(0.0, 1.0 - ndv), 2.8);
      float roughDamp = clamp(1.0 - asphRough * 0.85, 0.08, 0.60);
      float paintDamp = 1.0 - clamp(whiteAlpha + yellowAlpha, 0.0, 1.0) * 0.42;
      float dampRefl   = fresnel * 0.15 * dampness * roughDamp;
      float puddleRefl = clamp((0.34 + 0.66 * fresnel) * 0.92, 0.34, 0.92);
      float reflWeight = clamp(mix(dampRefl, puddleRefl, puddles) * paintDamp, 0.0, 0.92);
      reflWeight = mix(reflWeight, clamp(fresnel * 0.86, 0.24, 0.86), jointPlate);

      vec3 col = mix(asphalt, reflTinted, reflWeight);

      // 7. Realistic Textured Asphalt PJU Streetlamp Lighting + Gleaming Puddle Golden Reflections & Stone Sparkle!
      float lampZ = mod(zScroll, 30.0) - 15.0;
      vec2 lampD = vec2((absX - 3.85) / 5.6, lampZ / 9.4);
      float lampPool = exp(-dot(lampD, lampD) * 1.38);
      vec3 toLamp = normalize(vec3(sign(p.x + 0.0001) * 3.85 - p.x, 10.2, -lampZ));
      vec3 halfL  = normalize(toLamp + viewDir);
      float stoneSpec = pow(max(0.0, dot(surfNormal, halfL)), mix(22.0, 110.0, puddles));
      float gravelDiffuse = clamp(0.45 + 0.95 * grain, 0.35, 1.55) * (0.65 + 0.55 * max(0.0, dot(surfNormal, toLamp)));
      vec3 sodiumTint = vec3(0.20, 0.105, 0.032) * lampPool * gravelDiffuse * (1.0 - puddles * 0.35)
                      + vec3(1.15, 0.62, 0.18) * lampPool * stoneSpec * mix(0.26 * (0.4 + grain), 1.15, puddles)
                      + vec3(0.42, 0.22, 0.065) * lampPool * puddles * (0.45 + 0.55 * fresnel)
                      + vec3(0.68, 0.36, 0.10) * lampPool * jointPlate * 0.75;
      col += sodiumTint * (1.0 + (whiteAlpha + yellowAlpha) * 0.50);

      // 8. Dynamic Hero GR86 Light Pools (transformed into car-local space with yaw)
      vec2 rel = p - uCarPos.xz;
      float cy = cos(uCarYaw);
      float sy = sin(uCarYaw);
      float lx = rel.x * cy - rel.y * sy;
      float lz = rel.x * sy + rel.y * cy;

      // 8a. Crisp twin cool-white hero headlight tarmac pools illuminating REAL crushed-stone gravel!
      vec2 hL = vec2(lx + 0.65, lz + 2.00);
      vec2 hR = vec2(lx - 0.65, lz + 2.00);
      float dfL = max(0.0, -hL.y);
      float dfR = max(0.0, -hR.y);
      float wL = 0.48 + dfL * 0.145;
      float wR = 0.48 + dfR * 0.145;
      float beamL = smoothstep(0.35, -1.35, hL.y) * exp(-dfL * 0.066) * smoothstep(38.0, 20.0, dfL) * exp(-pow(hL.x / wL, 2.0));
      float beamR = smoothstep(0.35, -1.35, hR.y) * exp(-dfR * 0.066) * smoothstep(38.0, 20.0, dfR) * exp(-pow(hR.x / wR, 2.0));
      float coreL = smoothstep(0.15, -1.20, hL.y) * exp(-dfL * 0.112) * exp(-pow(hL.x / (0.27 + dfL * 0.072), 2.0));
      float coreR = smoothstep(0.15, -1.20, hR.y) * exp(-dfR * 0.112) * exp(-pow(hR.x / (0.27 + dfR * 0.072), 2.0));
      float headGravel = (0.48 + 0.96 * grain) * (0.70 + 0.45 * max(0.0, surfNormal.y));
      vec3 headPool = vec3(0.72, 0.80, 0.95) * (beamL + beamR) * 0.34
                    + vec3(1.02, 0.95, 0.84) * (coreL + coreR) * 0.30;
      // Steel expansion joint glints sharply under oncoming GR86 headlights!
      float jointFlash = jointPlate * (beamL + beamR) * (1.35 + 0.90 * jointRib);
      col += headPool * mix(headGravel, 1.18, puddles * 0.45) * (1.0 + (whiteAlpha + yellowAlpha) * 0.78);
      col += vec3(0.98, 0.99, 1.05) * jointFlash * 0.85;

      // 8b. Vivid wet crimson C-blade taillight + center F1 rain light streak trailing behind (+Z)
      vec2 tL = vec2(lx + 0.65, lz - 2.10);
      vec2 tR = vec2(lx - 0.65, lz - 2.10);
      vec2 tC = vec2(lx,        lz - 2.20);
      float drL = max(0.0, tL.y);
      float drR = max(0.0, tR.y);
      float drC = max(0.0, tC.y);
      float rearL = smoothstep(-0.25, 0.65, tL.y) * exp(-drL * 0.21) * exp(-pow(tL.x / (0.42 + drL * 0.22), 2.0));
      float rearR = smoothstep(-0.25, 0.65, tR.y) * exp(-drR * 0.21) * exp(-pow(tR.x / (0.42 + drR * 0.22), 2.0));
      float rearF1 = smoothstep(-0.15, 0.45, tC.y) * exp(-drC * 0.36) * exp(-pow(tC.x / (0.26 + drC * 0.17), 2.0));
      vec3 tailPool = vec3(1.34, 0.030, 0.045) * (rearL + rearR) * mix(0.48, 0.88, puddles)
                    + vec3(1.42, 0.048, 0.040) * rearF1 * 0.44;
      col += tailPool * (1.0 + jointPlate * 0.65);

      // 8c. Dramatic fiery orange-amber / electric-blue exhaust backfire ground flash scaled by uFlame!
      if (uFlame > 0.005) {
        vec2 fPos = vec2(lx, lz - 2.50);
        float fDist = max(0.0, fPos.y + 0.35);
        float wideFlash = exp(-pow(fPos.x / (1.40 + fDist * 0.34), 2.0)) *
                          exp(-pow((fPos.y - 0.95) / 3.0, 2.0)) *
                          smoothstep(-0.9, 0.25, fPos.y);
        float tipL = exp(-dot(vec2((lx + 0.54) / 0.65, (lz - 2.55) / 1.15), vec2((lx + 0.54) / 0.65, (lz - 2.55) / 1.15)));
        float tipR = exp(-dot(vec2((lx - 0.54) / 0.65, (lz - 2.55) / 1.15), vec2((lx - 0.54) / 0.65, (lz - 2.55) / 1.15)));
        vec3 amberWash = vec3(2.65, 0.84, 0.12) * wideFlash * mix(0.78, 1.38, puddles);
        vec3 blueCore  = vec3(0.48, 1.05, 2.75) * (tipL + tipR) * 0.92;
        col += (amberWash + blueCore) * uFlame;
      }

      // 8d. Soft under-car AO contact shadow directly beneath hero GR86
      vec2 dCar = vec2(lx / 1.04, lz / 2.38);
      float aoStrength = 0.86 * (1.0 - clamp(uFlame * 0.28 * smoothstep(0.6, 2.0, lz), 0.0, 0.45));
      float ao = 1.0 - aoStrength * exp(-dot(dCar, dCar) * 2.05);
      col *= ao;

      // Crisp micro raindrop impact patter shimmer across wet asphalt puddles under headlights, streetlamps & taillights!
      float ripSparkle = pow(clamp(length(ripGrad) * 2.1, 0.0, 1.0), 2.4) * ripFade * 1.15;
      col += vec3(0.65, 0.78, 0.92) * ripSparkle * (lampPool * 1.2 + (beamL + beamR) * 1.35 + (rearL + rearR) * 0.8 + 0.16);

      // 9. Seamless distance humid night-rain mist fade matching scene.fog
      float fogF = smoothstep(28.0, 145.0, camDist);
      col = mix(col, uFogColor, fogF);

      gl_FragColor = vec4(col, 1.0);
    }
  `,
};

// ============================================================================
// VOLUMETRIC STREETLAMP RAIN-MIST CONE & WET-RAIN HALO SPRITE SHADERS
// ============================================================================

function createLampConeMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: {
      uColor: { value: new THREE.Color('#ffac48') },
      uOpacity: { value: 0.21 },
    },
    vertexShader: /* glsl */`
      varying vec2 vUv;
      varying vec3 vNormalW;
      varying vec3 vWorldPos;
      void main() {
        vUv = uv;
        vec4 localPos = vec4(position, 1.0);
        vec3 localNorm = normal;
        #ifdef USE_INSTANCING
          localPos = instanceMatrix * localPos;
          localNorm = mat3(instanceMatrix) * localNorm;
        #endif
        vec4 wp = modelMatrix * localPos;
        vWorldPos = wp.xyz;
        vNormalW = normalize(mat3(modelMatrix) * localNorm);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */`
      uniform vec3 uColor;
      uniform float uOpacity;
      varying vec2 vUv;
      varying vec3 vNormalW;
      varying vec3 vWorldPos;
      void main() {
        vec3 viewDir = normalize(cameraPosition - vWorldPos);
        float edge = pow(abs(dot(normalize(vNormalW), viewDir)), 1.85);
        // vUv.y = 1 at top bulb, 0 at bottom near asphalt
        float vertical = pow(clamp(vUv.y, 0.0, 1.0), 1.55) * smoothstep(1.0, 0.86, vUv.y);
        float camDist = length(cameraPosition - vWorldPos);
        float distFade = smoothstep(175.0, 26.0, camDist) * smoothstep(2.4, 7.2, camDist);
        float alpha = edge * vertical * uOpacity * distFade;
        gl_FragColor = vec4(uColor * alpha, alpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    toneMapped: false,
  });
}

function createLampHaloMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: {
      uSize: { value: 5.6 },
      uOpacity: { value: 0.92 },
    },
    vertexShader: /* glsl */`
      uniform float uSize;
      varying vec2 vUv;
      varying float vDistFade;
      void main() {
        vUv = uv;
        vec4 instCenter = vec4(0.0, 0.0, 0.0, 1.0);
        #ifdef USE_INSTANCING
          instCenter = instanceMatrix * instCenter;
        #endif
        vec4 worldCenter = modelMatrix * instCenter;
        float camDist = length(cameraPosition - worldCenter.xyz);
        // Smooth close & far atmospheric fade so receding sodium halos form a lush misty corridor
        vDistFade = smoothstep(3.8, 12.5, camDist) * smoothstep(182.0, 34.0, camDist);
        float dynSize = uSize * mix(0.82, 1.38, smoothstep(16.0, 125.0, camDist));
        vec4 mvCenter = viewMatrix * worldCenter;
        mvCenter.xy += position.xy * dynSize;
        gl_Position = projectionMatrix * mvCenter;
      }
    `,
    fragmentShader: /* glsl */`
      uniform float uOpacity;
      varying vec2 vUv;
      varying float vDistFade;
      void main() {
        vec2 p = vUv * 2.0 - 1.0;
        float r2 = dot(p, p);
        if (r2 >= 1.0) discard;
        // Zero-edge smooth radial envelope
        float edgeMask = pow(max(0.0, 1.0 - r2), 2.1);
        float core = exp(-r2 * 13.5);
        float mist = exp(-r2 * 3.0) * 0.44;
        // Subtle humid rain-lens horizontal sodium flare streak
        float streak = exp(-abs(p.y) * 14.5) * exp(-p.x * p.x * 2.6) * 0.24;
        vec3 col = vec3(1.00, 0.74, 0.34) * core * 0.92
                 + vec3(1.00, 0.56, 0.16) * mist * 0.88
                 + vec3(1.00, 0.65, 0.24) * streak * 0.68;
        float alpha = edgeMask * vDistFade * uOpacity;
        gl_FragColor = vec4(col * alpha, alpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    toneMapped: false,
  });
}

// ============================================================================
// AMBER LED VMS SHADER (ONLY LED PIXELS EXCEED BLOOM THRESHOLD!)
// ============================================================================

function createVMSMaterial(vmsTex) {
  return new THREE.ShaderMaterial({
    uniforms: {
      uMap: { value: vmsTex },
      uBlink: { value: 1.0 },
    },
    vertexShader: /* glsl */`
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */`
      uniform sampler2D uMap;
      uniform float uBlink;
      varying vec2 vUv;
      void main() {
        vec4 s = texture2D(uMap, vUv);
        // Dark matte aluminum LED matrix housing background (well below bloom!)
        vec3 bg = vec3(0.012, 0.015, 0.022) + vec3(0.010, 0.012, 0.015) * s.b;
        // Crisp HDR glowing amber LED diodes (exceeds 2.85 threshold cleanly!)
        float ledText = smoothstep(0.18, 0.72, s.r);
        float ledWarn = smoothstep(0.18, 0.72, s.g) * uBlink;
        vec3 amberText = vec3(4.5, 2.25, 0.16) * ledText;
        vec3 amberWarn = vec3(5.2, 2.55, 0.14) * ledWarn;
        vec3 col = bg + amberText + amberWarn;
        gl_FragColor = vec4(col, 1.0);
      }
    `,
    toneMapped: false,
  });
}

// ============================================================================
// REAL GLB TRAFFIC UPGRADE & INDONESIAN BOX TRUCK EXTERIOR DETAILING
// ============================================================================

/**
 * Generates deterministic brushed corrugated-aluminum karoseri textures
 * (albedo + bump + wet rain-streak roughness) for truk_boks_detail.glb so
 * the cargo box has crisp vertical ribs, riveted seams & lower road-spray grime.
 */
function createKaroseriTextures(anisotropy = 4) {
  const rng = mulberry32(74129);
  const W = 512;
  const H = 512;

  const colCanvas = document.createElement('canvas');
  colCanvas.width = W;
  colCanvas.height = H;
  const ctx = colCanvas.getContext('2d');

  const bumpCanvas = document.createElement('canvas');
  bumpCanvas.width = W;
  bumpCanvas.height = H;
  const bctx = bumpCanvas.getContext('2d');

  const roughCanvas = document.createElement('canvas');
  roughCanvas.width = W;
  roughCanvas.height = H;
  const rctx = roughCanvas.getContext('2d');

  // Base brushed metallic aluminum tone
  ctx.fillStyle = '#d4dbe4';
  ctx.fillRect(0, 0, W, H);
  bctx.fillStyle = '#808080';
  bctx.fillRect(0, 0, W, H);
  rctx.fillStyle = '#888888';
  rctx.fillRect(0, 0, W, H);

  // Fine horizontal/vertical brushed metal micro-grain
  for (let i = 0; i < 1400; i++) {
    const x = rng() * W;
    const y = rng() * H;
    const v = 195 + Math.floor(rng() * 42);
    ctx.fillStyle = `rgba(${v},${v + 2},${v + 5},0.08)`;
    ctx.fillRect(x, y, 1 + rng() * 2, 12 + rng() * 34);
  }

  // Vertical corrugated aluminum box ribs (16px pitch = ~6.25cm per rib)
  const ribPitch = 16;
  for (let x = 0; x < W; x += ribPitch) {
    // Soft metallic rib shading in color map
    const grad = ctx.createLinearGradient(x, 0, x + ribPitch, 0);
    grad.addColorStop(0.00, 'rgba(65, 74, 86, 0.24)');
    grad.addColorStop(0.24, 'rgba(255, 255, 255, 0.22)');
    grad.addColorStop(0.54, 'rgba(225, 232, 240, 0.08)');
    grad.addColorStop(0.82, 'rgba(42, 48, 58, 0.26)');
    grad.addColorStop(1.00, 'rgba(65, 74, 86, 0.24)');
    ctx.fillStyle = grad;
    ctx.fillRect(x, 0, ribPitch, H);

    // Embossed corrugation flute height in bump map
    const bgrad = bctx.createLinearGradient(x, 0, x + ribPitch, 0);
    bgrad.addColorStop(0.00, '#484848');
    bgrad.addColorStop(0.26, '#dcdcdc');
    bgrad.addColorStop(0.62, '#d4d4d4');
    bgrad.addColorStop(0.86, '#484848');
    bgrad.addColorStop(1.00, '#484848');
    bctx.fillStyle = bgrad;
    bctx.fillRect(x, 0, ribPitch, H);
  }

  // Riveted aluminum panel vertical seams every 128px (0.5m sheet width) + top/bottom frame bands
  for (let sx = 0; sx < W; sx += 128) {
    ctx.fillStyle = 'rgba(28, 33, 42, 0.56)';
    ctx.fillRect(sx, 0, 2, H);
    ctx.fillStyle = 'rgba(255, 255, 255, 0.24)';
    ctx.fillRect(sx + 2, 0, 1, H);

    bctx.fillStyle = '#202020';
    bctx.fillRect(sx, 0, 2, H);

    // Stainless steel rivet dots running vertically beside each seam
    for (let ry = 18; ry < H - 14; ry += 28) {
      for (const rx of [sx + 6, (sx - 6 + W) % W]) {
        ctx.fillStyle = 'rgba(245, 250, 255, 0.42)';
        ctx.fillRect(rx - 1, ry - 1, 2, 2);
        bctx.fillStyle = '#f2f2f2';
        bctx.fillRect(rx - 1, ry - 1, 2, 2);
      }
    }
  }

  // Horizontal upper/lower reinforced frame seam rails
  for (const hy of [22, H - 30]) {
    ctx.fillStyle = 'rgba(30, 36, 46, 0.40)';
    ctx.fillRect(0, hy, W, 3);
    bctx.fillStyle = '#303030';
    bctx.fillRect(0, hy, W, 3);
    for (let rx = 10; rx < W; rx += 24) {
      ctx.fillStyle = 'rgba(240, 246, 255, 0.35)';
      ctx.fillRect(rx, hy + 6, 2, 2);
      bctx.fillStyle = '#ebebeb';
      bctx.fillRect(rx, hy + 6, 2, 2);
    }
  }

  // Wet vertical rain-drip streaks across panels (darker in roughnessMap = glossy wet streams!)
  for (let i = 0; i < 110; i++) {
    const x = rng() * W;
    const y = rng() * H * 0.45;
    const h = H * (0.28 + rng() * 0.65);
    const w = 1.5 + rng() * 4.5;
    ctx.fillStyle = `rgba(38, 44, 54, ${0.06 + rng() * 0.09})`;
    ctx.fillRect(x, y, w, h);
    const rv = Math.floor(38 + rng() * 62);
    rctx.fillStyle = `rgba(${rv},${rv},${rv},0.48)`;
    rctx.fillRect(x, y, w, h);
  }

  // Lower highway rain-spray grime darkening along bottom skirt (y -> H maps to v -> 0!)
  const grimeGrad = ctx.createLinearGradient(0, H * 0.72, 0, H);
  grimeGrad.addColorStop(0.0, 'rgba(22, 26, 32, 0.0)');
  grimeGrad.addColorStop(0.55, 'rgba(22, 26, 32, 0.28)');
  grimeGrad.addColorStop(1.0, 'rgba(14, 17, 22, 0.68)');
  ctx.fillStyle = grimeGrad;
  ctx.fillRect(0, H * 0.72, W, H * 0.28);

  // Grime splash dots near lower skirt
  for (let i = 0; i < 360; i++) {
    const x = rng() * W;
    const y = H * (0.76 + rng() * 0.24);
    const r = 1 + rng() * 3.5;
    ctx.fillStyle = `rgba(18, 22, 28, ${0.12 + rng() * 0.24})`;
    ctx.fillRect(x, y, r, r);
  }

  // Rougher lower grime band vs glossier wet upper aluminum
  const rGrime = rctx.createLinearGradient(0, H * 0.76, 0, H);
  rGrime.addColorStop(0.0, 'rgba(180,180,180,0.0)');
  rGrime.addColorStop(1.0, 'rgba(210,210,210,0.55)');
  rctx.fillStyle = rGrime;
  rctx.fillRect(0, H * 0.76, W, H * 0.24);

  const map = new THREE.CanvasTexture(colCanvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = THREE.RepeatWrapping;
  map.wrapT = THREE.ClampToEdgeWrapping;
  map.anisotropy = anisotropy;

  const bumpMap = new THREE.CanvasTexture(bumpCanvas);
  bumpMap.wrapS = THREE.RepeatWrapping;
  bumpMap.wrapT = THREE.ClampToEdgeWrapping;
  bumpMap.anisotropy = anisotropy;

  const roughnessMap = new THREE.CanvasTexture(roughCanvas);
  roughnessMap.wrapS = THREE.RepeatWrapping;
  roughnessMap.wrapT = THREE.ClampToEdgeWrapping;
  roughnessMap.anisotropy = anisotropy;

  return { map, bumpMap, roughnessMap };
}

/**
 * Generates clean meter-scaled upright box UVs on KT_Karoseri geometries
 * (including UV-less rear cargo door panels) so vertical corrugated ribs and
 * bottom road-spray grime align cleanly across all sides & rear doors.
 */
function applyKaroseriBoxUVs(geometry) {
  const pos = geometry.attributes.position;
  if (!pos) return;
  if (!geometry.attributes.normal) geometry.computeVertexNormals();
  const norm = geometry.attributes.normal;
  const uvs = new Float32Array(pos.count * 2);
  const yMin = 0.96;
  const ySpan = 2.12;

  for (let i = 0; i < pos.count; i++) {
    const px = pos.getX(i);
    const py = pos.getY(i);
    const pz = pos.getZ(i);
    const nx = Math.abs(norm.getX(i));
    const ny = Math.abs(norm.getY(i));
    const nz = Math.abs(norm.getZ(i));

    let u;
    let v;
    if (nx >= ny && nx >= nz) {
      u = pz / 2.0;
      v = clamp((py - yMin) / ySpan, 0.005, 0.995);
    } else if (nz >= ny) {
      u = px / 2.0;
      v = clamp((py - yMin) / ySpan, 0.005, 0.995);
    } else {
      // Roof / underside uses clean upper aluminum strip (no lower road grime)
      u = px / 2.0;
      v = 0.85;
    }
    uvs[i * 2] = u;
    uvs[i * 2 + 1] = v;
  }

  geometry.setAttribute('uv', new THREE.BufferAttribute(uvs, 2));
  geometry.attributes.uv.needsUpdate = true;
}

/**
 * Mounts authentic 3D Indonesian night-safety exterior hardware flush onto a
 * grounded truk_boks_detail.glb clone (cab clearance LEDs, upper box corner
 * markers, side-rail markers, rear conspicuity chevron bar, stainless underrun
 * bumper + mudflaps, and warm rear license plate downlight).
 */
function mountTruckExteriorDetails(root, model, sharedAssets) {
  model.updateMatrixWorld(true);
  const fullBox = new THREE.Box3().setFromObject(model);
  const cabBox = new THREE.Box3();
  const karoseriBox = new THREE.Box3();
  const tmpBox = new THREE.Box3();

  model.traverse((obj) => {
    if (!obj.isMesh || !obj.material) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    const hasCat = mats.some((m) => m.name === 'KT_Cat');
    const hasKar = mats.some((m) => m.name === 'KT_Karoseri');
    const isGlassObj = /kaca/i.test(obj.name || '') || /kaca/i.test(obj.parent?.name || '');
    if (hasCat && !isGlassObj) {
      tmpBox.setFromObject(obj);
      cabBox.union(tmpBox);
    }
    if (hasKar) {
      tmpBox.setFromObject(obj);
      karoseriBox.union(tmpBox);
    }
  });

  // Safe fallbacks if mesh bounds are ever partial
  const cabMaxY = cabBox.isEmpty() ? Math.min(2.24, fullBox.max.y * 0.73) : Math.min(2.26, cabBox.max.y);
  const cabMinZ = cabBox.isEmpty() ? fullBox.min.z : cabBox.min.z;
  const kMaxX = karoseriBox.isEmpty() ? 1.012 : Math.min(1.06, Math.max(Math.abs(karoseriBox.min.x), Math.abs(karoseriBox.max.x)));
  const kMaxY = karoseriBox.isEmpty() ? fullBox.max.y : karoseriBox.max.y;
  const kMinZ = karoseriBox.isEmpty() ? -1.02 : karoseriBox.min.z;
  const kMaxZ = karoseriBox.isEmpty() ? fullBox.max.z : karoseriBox.max.z;

  const { housingMat, stainlessMat, rubberMat, amberLedMat, redLedMat, plateLedMat, truckChevronMat, reflectTrimMat } = sharedAssets;

  // 1. 3x Recessed Amber LED Cab Roof Clearance Lamps (flush along top-front edge of cab)
  for (const cx of [-0.56, 0.0, 0.56]) {
    const bezel = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.044, 0.088), housingMat);
    bezel.position.set(cx, cabMaxY + 0.018, cabMinZ + 0.34);
    root.add(bezel);
    const lens = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.026, 0.036), amberLedMat);
    lens.position.set(cx, cabMaxY + 0.020, cabMinZ + 0.305);
    root.add(lens);
  }

  // 2. 2x Upper Rear Box Corner Red Marker LEDs + 2x Upper Front Box Corner Amber Markers
  for (const sx of [-1, 1]) {
    const mx = sx * (kMaxX - 0.085);
    const rBezel = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.056, 0.046), housingMat);
    rBezel.position.set(mx, kMaxY - 0.068, kMaxZ + 0.016);
    root.add(rBezel);
    const rLens = new THREE.Mesh(new THREE.BoxGeometry(0.095, 0.034, 0.026), redLedMat);
    rLens.position.set(mx, kMaxY - 0.068, kMaxZ + 0.030);
    root.add(rLens);

    const fBezel = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.056, 0.046), housingMat);
    fBezel.position.set(mx, kMaxY - 0.068, kMinZ - 0.014);
    root.add(fBezel);
    const fLens = new THREE.Mesh(new THREE.BoxGeometry(0.095, 0.034, 0.026), amberLedMat);
    fLens.position.set(mx, kMaxY - 0.068, kMinZ - 0.028);
    root.add(fLens);
  }

  // 3. 2x per side Amber Side-Rail Marker LEDs along lower cargo frame
  for (const sx of [-1, 1]) {
    for (const sz of [-0.28, 2.34]) {
      const sBezel = new THREE.Mesh(new THREE.BoxGeometry(0.030, 0.052, 0.135), housingMat);
      sBezel.position.set(sx * (kMaxX + 0.010), 0.96, sz);
      root.add(sBezel);
      const sLens = new THREE.Mesh(new THREE.BoxGeometry(0.018, 0.030, 0.100), amberLedMat);
      sLens.position.set(sx * (kMaxX + 0.022), 0.96, sz);
      root.add(sLens);
    }
  }

  // 4. Crisp Indonesian Red/Yellow Reflective Rear Conspicuity Chevron Bar (above rear lights!)
  const chevronW = kMaxX * 1.90;
  const chevBacking = new THREE.Mesh(new THREE.BoxGeometry(chevronW + 0.04, 0.145, 0.024), housingMat);
  chevBacking.position.set(0, 0.955, kMaxZ + 0.006);
  root.add(chevBacking);
  const chevFace = new THREE.Mesh(new THREE.PlaneGeometry(chevronW, 0.125), truckChevronMat);
  chevFace.position.set(0, 0.955, kMaxZ + 0.020);
  root.add(chevFace);

  // 5. Stainless Steel Rear Underrun Bumper Bar + Mounting Gussets + Ribbed Rubber Mudflaps
  const bumperBar = new THREE.Mesh(new THREE.BoxGeometry(kMaxX * 1.92, 0.105, 0.090), stainlessMat);
  bumperBar.position.set(0, 0.40, kMaxZ - 0.055);
  root.add(bumperBar);
  for (const gx of [-0.56, 0.56]) {
    const gusset = new THREE.Mesh(new THREE.BoxGeometry(0.075, 0.36, 0.095), housingMat);
    gusset.position.set(gx, 0.59, kMaxZ - 0.085);
    root.add(gusset);
  }
  // Twin heavy rubber mudflaps neatly behind dual rear wheels
  for (const mx of [-0.76, 0.76]) {
    const flap = new THREE.Mesh(new THREE.BoxGeometry(0.48, 0.42, 0.024), rubberMat);
    flap.position.set(mx, 0.34, 2.20);
    root.add(flap);
    const trim = new THREE.Mesh(new THREE.PlaneGeometry(0.44, 0.045), reflectTrimMat);
    trim.position.set(mx, 0.175, 2.214);
    root.add(trim);
  }

  // 6. Subtle Rear License Plate Warm-White Downlight Hood above KT_Plat_Kuning
  const plateHood = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.032, 0.052), housingMat);
  plateHood.position.set(0, 0.785, kMaxZ - 0.015);
  root.add(plateHood);
  const plateBulb = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.016, 0.024), plateLedMat);
  plateBulb.position.set(0, 0.768, kMaxZ - 0.008);
  root.add(plateBulb);
}

/**
 * Instantiates a cloned GLB traffic vehicle, upgrades its night-rain materials
 * & HDR lights, mounts extra truck exterior details, grounds it at Y = 0.000m,
 * collects Wheel_FL/FR/RL/RR pivots, and attaches subtle wet-road light decals.
 */
function buildTrafficGLBInstance(template, wheelRadius, spec, sharedAssets, maxAniso) {
  const root = new THREE.Group();
  const model = template.clone(true);
  root.add(model);

  // Ground cleanly at exact Y = 0.000m
  model.updateMatrixWorld(true);
  const bInit = new THREE.Box3().setFromObject(model);
  if (Number.isFinite(bInit.min.y)) {
    model.position.y -= bInit.min.y;
  }
  model.updateMatrixWorld(true);

  const wheels = [];
  const matCache = new Map();
  const headColor = spec.warmHeadlights ? new THREE.Color('#fff0d4') : new THREE.Color('#e6f2ff');
  const headIntensity = spec.warmHeadlights ? 5.2 : 5.6;
  const tailColor = new THREE.Color('#ff0e18');
  const amberColor = new THREE.Color('#ff8814');

  const getClonedMat = (origMat) => {
    let cloned = matCache.get(origMat);
    if (!cloned) {
      cloned = origMat.clone();
      matCache.set(origMat, cloned);
    }
    return cloned;
  };

  model.traverse((obj) => {
    if (obj.name === 'Wheel_FL' || obj.name === 'Wheel_FR' || obj.name === 'Wheel_RL' || obj.name === 'Wheel_RR') {
      wheels.push(obj);
    }
    if (!obj.isMesh || !obj.material) return;

    const isArray = Array.isArray(obj.material);
    const origList = isArray ? obj.material : [obj.material];
    const objName = obj.name || '';
    const parentName = obj.parent?.name || '';
    const isFrontLampMesh = /lampu_depan/i.test(objName) || /lampu_depan/i.test(parentName);

    const outList = origList.map((orig) => {
      const m = getClonedMat(orig);
      const n = m.name || '';

      // Max anisotropy on all embedded GLB textures
      for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'emissiveMap', 'bumpMap']) {
        if (m[k]) {
          m[k].anisotropy = maxAniso;
          m[k].needsUpdate = true;
        }
      }

      if (n === 'Cat' || n === 'KT_Cat') {
        if (spec.bodyColor) {
          m.color.set(spec.bodyColor);
        }
        m.roughness = 0.16;
        m.metalness = spec.paintMetalness ?? 0.78;
        m.envMapIntensity = 1.65;
        if ('clearcoat' in m) {
          m.clearcoat = 1.0;
          m.clearcoatRoughness = 0.035;
        }
      } else if (n === 'KT_Karoseri') {
        m.color.set(spec.karoseriColor || '#b4beca');
        m.map = sharedAssets.karoseriTex.map;
        m.bumpMap = sharedAssets.karoseriTex.bumpMap;
        m.bumpScale = 0.026;
        m.roughnessMap = sharedAssets.karoseriTex.roughnessMap;
        m.roughness = 0.34;
        m.metalness = 0.58;
        m.envMapIntensity = 1.35;
        m.needsUpdate = true;
      } else if (
        n === 'LED' ||
        n === 'Lampu_DRL' ||
        n === 'Lampu_Susu' ||
        n === 'Lensa_Susu' ||
        n === 'KT_Lampu' ||
        n === 'KT_LED_DRL' ||
        (n === 'KT_Reflektor' && isFrontLampMesh)
      ) {
        m.emissive = headColor.clone();
        m.emissiveIntensity = headIntensity;
        m.toneMapped = false;
      } else if (
        n === 'LED_Merah' ||
        n === 'Lensa_Merah' ||
        n === 'Merah_Kaca' ||
        n === 'Merah_Samping' ||
        n === 'KT_Lampu_Merah' ||
        n === 'KT_LED_Merah'
      ) {
        m.emissive = tailColor.clone();
        m.emissiveIntensity = 5.5;
        m.toneMapped = false;
      } else if (n === 'KT_Lensa_Merah') {
        m.emissive = tailColor.clone();
        m.emissiveIntensity = 3.2;
        m.toneMapped = false;
      } else if (n === 'KT_Lampu_Sein' || n === 'Sein_Oranye' || n === 'Sein') {
        m.emissive = amberColor.clone();
        m.emissiveIntensity = 1.65;
      } else if (n === 'Kaca' || n === 'Kaca_Depan' || n === 'Kaca_Gelap' || n === 'KT_Kaca_Mobil') {
        m.envMapIntensity = 1.85;
        m.roughness = Math.min(m.roughness ?? 0.10, 0.08);
      } else if (
        n === 'Velg_Bubut' ||
        n === 'Velg_Hitam' ||
        n === 'Velg_Gelap' ||
        n === 'Velg_Arang' ||
        n === 'Velg_Krom_Gelap' ||
        n === 'Krom' ||
        n === 'Krom_Satin' ||
        n === 'KT_Krom' ||
        n === 'KT_Velg' ||
        n === 'KT_Baja' ||
        n === 'KT_Tangki'
      ) {
        m.envMapIntensity = 1.75;
      } else if (n === 'KT_Reflektor_Merah' || n === 'KT_Reflektor_Putih') {
        m.emissive = m.color ? m.color.clone() : new THREE.Color('#ff3030');
        m.emissiveIntensity = 0.75;
      } else if (n === 'KT_Plat_Kuning' || n === 'Pelat_Putih' || n === 'KT_Plat') {
        m.emissive = m.color ? m.color.clone() : new THREE.Color('#f0c820');
        m.emissiveIntensity = 0.22;
      } else {
        m.envMapIntensity = Math.max(m.envMapIntensity ?? 1.0, 1.15);
      }
      return m;
    });

    obj.material = isArray ? outList : outList[0];
  });

  // Extra exterior realism hardware flush-mounted onto truk_boks_detail.glb
  if (spec.modelKey === 'truck') {
    mountTruckExteriorDetails(root, model, sharedAssets);
  }

  // Compute exact grounded bounding box for wet-road headlight/taillight glow decals
  model.updateMatrixWorld(true);
  const fullBox = new THREE.Box3().setFromObject(model);
  const frontZ = Number.isFinite(fullBox.min.z) ? fullBox.min.z : -2.3;
  const rearZ = Number.isFinite(fullBox.max.z) ? fullBox.max.z : 2.3;

  // Subtle upward-facing additive wet-road headlight & taillight glow decals
  // (FrontSide upward -> auto-culled from Reflector's underside virtual camera!)
  const headDecal = new THREE.Mesh(
    new THREE.PlaneGeometry(3.0, 8.8),
    spec.warmHeadlights ? sharedAssets.glowDecals.headWarmMat : sharedAssets.glowDecals.headCoolMat
  );
  headDecal.rotation.x = -Math.PI / 2;
  headDecal.position.set(0, 0.022, frontZ - 3.9);
  root.add(headDecal);

  const tailDecal = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 5.8), sharedAssets.glowDecals.tailMat);
  tailDecal.rotation.x = -Math.PI / 2;
  tailDecal.position.set(0, 0.024, rearZ + 2.5);
  root.add(tailDecal);

  if (spec.opposing) {
    root.rotation.y = Math.PI;
  }

  return {
    root,
    wheels,
    wheelRadius,
    spec,
  };
}

// ============================================================================
// OVERHEAD 3D LATTICE-TRUSS INDONESIAN TOLL GANTRY BUILDER
// ============================================================================

function createTollGantry(variant, mats, anisotropy) {
  const group = new THREE.Group();
  const trussGeos = [];
  const spanX = 13.15;
  const botY = 6.45;
  const topY = 8.15;
  const halfD = 0.56;

  // 1. Vertical lattice truss legs outside parapets (x = +-13.15, y = -1.2 .. 8.35)
  for (const side of [-1, 1]) {
    const legX = side * spanX;
    const legOuter = legX + side * 0.78;
    const cols = [
      [legX, -halfD],
      [legX,  halfD],
      [legOuter, -halfD],
      [legOuter,  halfD],
    ];
    for (const [cx, cz] of cols) {
      trussGeos.push(makeStrutGeo(new THREE.Vector3(cx, -1.15, cz), new THREE.Vector3(cx, topY + 0.2, cz), 0.095, 7));
    }
    // Concrete structural side-corbel anchor plinth bolted onto outer viaduct fascia
    const basePlinth = new THREE.BoxGeometry(1.18, 1.55, 1.58);
    basePlinth.translate(legX + side * 0.39, -0.45, 0);
    trussGeos.push(basePlinth);

    // Horizontal & diagonal X-bracing bays along vertical truss leg
    const bayH = 1.65;
    for (let y = 0.1; y < topY - 0.3; y += bayH) {
      const yNext = Math.min(topY + 0.1, y + bayH);
      // Horizontal perimeter ring
      trussGeos.push(makeStrutGeo(new THREE.Vector3(legX, y, -halfD), new THREE.Vector3(legX, y, halfD), 0.045, 5));
      trussGeos.push(makeStrutGeo(new THREE.Vector3(legOuter, y, -halfD), new THREE.Vector3(legOuter, y, halfD), 0.045, 5));
      trussGeos.push(makeStrutGeo(new THREE.Vector3(legX, y, -halfD), new THREE.Vector3(legOuter, y, -halfD), 0.045, 5));
      trussGeos.push(makeStrutGeo(new THREE.Vector3(legX, y, halfD), new THREE.Vector3(legOuter, y, halfD), 0.045, 5));
      // Diagonal braces on front/rear/outer faces
      trussGeos.push(makeStrutGeo(new THREE.Vector3(legX, y, halfD), new THREE.Vector3(legOuter, yNext, halfD), 0.04, 5));
      trussGeos.push(makeStrutGeo(new THREE.Vector3(legOuter, y, -halfD), new THREE.Vector3(legX, yNext, -halfD), 0.04, 5));
      trussGeos.push(makeStrutGeo(new THREE.Vector3(legX, y, -halfD), new THREE.Vector3(legX, yNext, halfD), 0.04, 5));
      trussGeos.push(makeStrutGeo(new THREE.Vector3(legOuter, y, halfD), new THREE.Vector3(legOuter, yNext, -halfD), 0.04, 5));
    }
  }

  // 2. Full-span horizontal 3D box-truss girder (4 main tubular chords + Warren diagonal cross-bracing)
  const chordCoords = [
    [botY, -halfD],
    [botY,  halfD],
    [topY, -halfD],
    [topY,  halfD],
  ];
  for (const [cy, cz] of chordCoords) {
    trussGeos.push(makeStrutGeo(new THREE.Vector3(-spanX - 0.78, cy, cz), new THREE.Vector3(spanX + 0.78, cy, cz), 0.088, 7));
  }

  const bayCount = 14;
  const bayW = (spanX * 2) / bayCount;
  for (let i = 0; i <= bayCount; i++) {
    const x = -spanX + i * bayW;
    // Vertical struts & top/bottom transverse bars
    trussGeos.push(makeStrutGeo(new THREE.Vector3(x, botY, halfD), new THREE.Vector3(x, topY, halfD), 0.048, 5));
    trussGeos.push(makeStrutGeo(new THREE.Vector3(x, botY, -halfD), new THREE.Vector3(x, topY, -halfD), 0.048, 5));
    trussGeos.push(makeStrutGeo(new THREE.Vector3(x, botY, -halfD), new THREE.Vector3(x, botY, halfD), 0.045, 5));
    trussGeos.push(makeStrutGeo(new THREE.Vector3(x, topY, -halfD), new THREE.Vector3(x, topY, halfD), 0.045, 5));

    if (i < bayCount) {
      const xNext = x + bayW;
      const alt = i % 2 === 0;
      // Front/rear Warren diagonals
      trussGeos.push(makeStrutGeo(
        new THREE.Vector3(x, alt ? botY : topY, halfD),
        new THREE.Vector3(xNext, alt ? topY : botY, halfD),
        0.042, 5
      ));
      trussGeos.push(makeStrutGeo(
        new THREE.Vector3(x, alt ? topY : botY, -halfD),
        new THREE.Vector3(xNext, alt ? botY : topY, -halfD),
        0.042, 5
      ));
      // Top & bottom plan cross-bracing
      trussGeos.push(makeStrutGeo(
        new THREE.Vector3(x, topY, alt ? -halfD : halfD),
        new THREE.Vector3(xNext, topY, alt ? halfD : -halfD),
        0.036, 5
      ));
      trussGeos.push(makeStrutGeo(
        new THREE.Vector3(x, botY, alt ? halfD : -halfD),
        new THREE.Vector3(xNext, botY, alt ? -halfD : halfD),
        0.036, 5
      ));
    }
  }

  // 3. Top service catwalk walkway grating & twin safety handrail bars
  const catwalkDeck = new THREE.BoxGeometry(spanX * 2, 0.06, 0.92);
  catwalkDeck.translate(0, botY + 0.05, 0);
  trussGeos.push(catwalkDeck);

  for (const ry of [topY + 0.48, topY + 0.92]) {
    trussGeos.push(makeStrutGeo(new THREE.Vector3(-spanX, ry, -halfD), new THREE.Vector3(spanX, ry, -halfD), 0.028, 5));
    trussGeos.push(makeStrutGeo(new THREE.Vector3(-spanX, ry, halfD), new THREE.Vector3(spanX, ry, halfD), 0.028, 5));
  }
  for (let i = 0; i <= bayCount; i += 2) {
    const x = -spanX + i * bayW;
    trussGeos.push(makeStrutGeo(new THREE.Vector3(x, topY, -halfD), new THREE.Vector3(x, topY + 0.94, -halfD), 0.028, 5));
    trussGeos.push(makeStrutGeo(new THREE.Vector3(x, topY, halfD), new THREE.Vector3(x, topY + 0.94, halfD), 0.028, 5));
  }

  // 4. Overhead sign uplight brackets (cantilevered on +Z and -Z faces)
  const floodPositions = [];
  for (const fx of [2.1, 4.9, 7.6, 10.2]) {
    // Hero carriageway (+Z face)
    trussGeos.push(makeStrutGeo(new THREE.Vector3(fx, topY + 0.1, halfD), new THREE.Vector3(fx, topY + 0.32, halfD + 1.15), 0.032, 5));
    floodPositions.push([fx, topY + 0.30, halfD + 1.12, 1]);
  }
  for (const fx of [-10.2, -7.6, -4.9, -2.1]) {
    // Opposing carriageway (-Z face)
    trussGeos.push(makeStrutGeo(new THREE.Vector3(fx, topY + 0.1, -halfD), new THREE.Vector3(fx, topY + 0.32, -halfD - 1.15), 0.032, 5));
    floodPositions.push([fx, topY + 0.30, -halfD - 1.12, -1]);
  }

  const mergedTruss = safeMerge(trussGeos);
  for (const g of trussGeos) g.dispose();
  const trussMesh = new THREE.Mesh(mergedTruss, mats.trussSteel);
  group.add(trussMesh);

  // Floodlight housings + HDR LED floodlight bars
  for (const [fx, fy, fz, dirZ] of floodPositions) {
    const housing = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.11, 0.18), mats.darkMetal);
    housing.position.set(fx, fy, fz);
    group.add(housing);
    const bulb = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.05, 0.08), mats.floodLed);
    bulb.position.set(fx, fy - 0.04, fz - dirZ * 0.06);
    group.add(bulb);
  }

  // 5. Authentic Weathered Indonesian Jasa Marga RPPJ Green Highway Signs (Title Case + Grime PBR)
  const isA = variant === 'A';

  const heroMainTex = createTollSignTextures(
    isA
      ? { mode: 'main', line1: 'Semanggi', line2: 'Slipi / Grogol', airplane: false }
      : { mode: 'main', line1: 'Cawang', line2: 'Halim / Bandara', airplane: true },
    isA ? 3011 : 3022,
    anisotropy
  );
  const heroExitTex = createTollSignTextures(
    isA
      ? { mode: 'exit', exitHeader: 'KELUAR', exitDist: '500 m', line1: 'Kuningan', line2: 'Sudirman' }
      : { mode: 'exit', exitHeader: 'KELUAR', exitDist: '1 km', line1: 'Gatot Subroto', line2: 'Senayan' },
    isA ? 3033 : 3044,
    anisotropy
  );
  const oppMainTex = createTollSignTextures(
    isA
      ? { mode: 'main', line1: 'Pluit / Ancol', line2: 'Tanjung Priok', airplane: false }
      : { mode: 'main', line1: 'Kebon Jeruk', line2: 'Tomang / Merak', airplane: false },
    isA ? 3055 : 3066,
    anisotropy
  );
  const oppExitTex = createTollSignTextures(
    isA
      ? { mode: 'exit', exitHeader: 'KELUAR', exitDist: '800 m', line1: 'Grogol', line2: 'Tangerang' }
      : { mode: 'exit', exitHeader: 'KELUAR', exitDist: '1.2 km', line1: 'Pancoran', line2: 'Tebet / Mampang' },
    isA ? 3077 : 3088,
    anisotropy
  );

  const makeSignPanel = (texSet, w, h, x, y, z, faceNegZ = false) => {
    const signMat = new THREE.MeshStandardMaterial({
      map: texSet.map,
      emissiveMap: texSet.emissiveMap,
      emissive: new THREE.Color('#dce8de'),
      emissiveIntensity: 0.28, // Realistic uneven floodlit dirty aluminum RPPJ — zero clean backlit TV glare!
      roughnessMap: texSet.roughnessMap,
      roughness: 0.82,
      bumpMap: texSet.bumpMap,
      bumpScale: 0.022,
      metalness: 0.08,
      envMapIntensity: 0.45,
    });
    // Panel box: aluminum backing + illuminated face
    const box = new THREE.Mesh(
      new THREE.BoxGeometry(w, h, 0.12),
      [
        mats.darkMetal,
        mats.darkMetal,
        mats.darkMetal,
        mats.darkMetal,
        faceNegZ ? mats.signBack : signMat,
        faceNegZ ? signMat : mats.signBack,
      ]
    );
    box.position.set(x, y, z);
    group.add(box);
  };

  // Hero carriageway green signs (+Z facing approaching GR86 & chase cams)
  makeSignPanel(heroMainTex, 5.20, 2.55, 3.55, 7.36, halfD + 0.14, false);
  makeSignPanel(heroExitTex, 4.85, 2.55, 8.90, 7.36, halfD + 0.14, false);

  // Speed limit '80' circular plaque beside hero exit sign (+Z face, upright CircleGeometry!)
  const plaqueBody = new THREE.Mesh(new THREE.CylinderGeometry(0.56, 0.56, 0.08, 24), mats.darkMetal);
  plaqueBody.rotation.x = Math.PI / 2;
  plaqueBody.position.set(11.98, 7.36, halfD + 0.14);
  group.add(plaqueBody);
  const plaqueFace = new THREE.Mesh(new THREE.CircleGeometry(0.555, 28), mats.speed80Mat);
  plaqueFace.position.set(11.98, 7.36, halfD + 0.185);
  group.add(plaqueFace);

  // Opposing carriageway green signs (-Z facing front-tracking cameras!)
  makeSignPanel(oppMainTex, 5.10, 2.50, -3.55, 7.36, -halfD - 0.14, true);
  makeSignPanel(oppExitTex, 4.85, 2.50, -8.85, 7.36, -halfD - 0.14, true);

  // 6. Glowing Amber LED Variable Message Sign (VMS) boxes
  const vmsMatMain = createVMSMaterial(mats.vmsTexMain);
  const vmsMatOpp = createVMSMaterial(mats.vmsTexOpp);

  const addVMS = (x, y, z, w, h, vmsMat, faceNegZ = false) => {
    const casing = new THREE.Mesh(new THREE.BoxGeometry(w + 0.22, h + 0.22, 0.34), mats.darkMetal);
    casing.position.set(x, y, z);
    group.add(casing);
    // Rain hood visor over VMS
    const hood = new THREE.Mesh(new THREE.BoxGeometry(w + 0.24, 0.06, 0.42), mats.darkMetal);
    hood.position.set(x, y + h * 0.5 + 0.11, z + (faceNegZ ? -0.18 : 0.18));
    group.add(hood);
    // Glowing LED matrix face
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(w, h), vmsMat);
    screen.position.set(x, y, z + (faceNegZ ? -0.18 : 0.18));
    if (faceNegZ) screen.rotation.y = Math.PI;
    group.add(screen);
  };

  // Hero-side (+Z face) primary VMS prominently over inner opposing / median span
  addVMS(-2.70, 7.36, halfD + 0.22, 4.95, 1.32, vmsMatMain, false);
  // Reverse-side (-Z face) VMS repeater so front-tracking shots catch glowing amber LEDs too
  addVMS(2.90, 7.36, -halfD - 0.22, 4.75, 1.28, vmsMatOpp, true);

  return {
    group,
    vmsMaterials: [vmsMatMain, vmsMatOpp],
  };
}

// ============================================================================
// MAIN EXPORT: buildHighway(scene, renderer)
// ============================================================================

export function buildHighway(scene, renderer) {
  const highwayRoot = new THREE.Group();
  highwayRoot.name = 'TolDalamKotaHighway';
  scene.add(highwayRoot);

  const anisotropy = Math.min(8, renderer?.capabilities?.getMaxAnisotropy?.() || 4);

  // ==========================================================================
  // 1. REAL TEXTURED CRUSHED-STONE ASPHALT TOLL DECK WITH PATCHY RAIN PUDDLES
  // ==========================================================================
  const asphaltTex = createAsphaltTextures(Math.min(16, renderer?.capabilities?.getMaxAnisotropy?.() || 8));
  const deckGeo = new THREE.PlaneGeometry(DECK_HALF_W * 2, 260.0);
  const reflector = new Reflector(deckGeo, {
    clipBias: 0.002,
    textureWidth: 768,
    textureHeight: 768,
    color: 0xffffff,
    multisample: 0,
    shader: WetTollAsphaltShader,
  });
  reflector.material.uniforms.uAsphaltMap.value = asphaltTex.map;
  reflector.material.uniforms.uAsphaltNormal.value = asphaltTex.normalMap;
  reflector.material.uniforms.uAsphaltRough.value = asphaltTex.roughnessMap;
  reflector.rotation.x = -Math.PI / 2;
  reflector.position.set(0.0, 0.0, -55.0); // covers Z in [-185, +75]
  highwayRoot.add(reflector);

  // Sync initial fog color if scene already defines one
  if (scene.fog && scene.fog.color) {
    reflector.material.uniforms.uFogColor.value.copy(scene.fog.color);
  }

  // ==========================================================================
  // SHARED MATERIALS FOR CONCRETE, GALVANIZED STEEL, AND HDR ACCENTS
  // ==========================================================================
  const concreteTex = createConcreteTextures(anisotropy);
  const concreteMat = new THREE.MeshStandardMaterial({
    color: '#9aa4b0',
    map: concreteTex.map,
    roughnessMap: concreteTex.roughnessMap,
    roughness: 0.72,
    metalness: 0.06,
    envMapIntensity: 0.78,
  });

  // Separate non-scrolled weathered concrete material for discrete moving piers & viaduct ribs
  const pierConcreteMat = new THREE.MeshStandardMaterial({
    color: '#6e7782',
    map: concreteTex.map.clone(),
    roughness: 0.78,
    metalness: 0.05,
    envMapIntensity: 0.65,
  });
  pierConcreteMat.map.needsUpdate = true;

  const steelRailMat = new THREE.MeshStandardMaterial({
    color: '#6e7884',
    roughness: 0.28,
    metalness: 0.86,
    envMapIntensity: 1.28,
  });

  const darkMetalMat = new THREE.MeshStandardMaterial({
    color: '#232830',
    roughness: 0.42,
    metalness: 0.78,
    envMapIntensity: 0.95,
  });

  const signBackMat = new THREE.MeshStandardMaterial({
    color: '#343c46',
    roughness: 0.52,
    metalness: 0.68,
    envMapIntensity: 0.80,
  });

  const seamBandMat = new THREE.MeshStandardMaterial({
    color: '#12151a',
    roughness: 0.92,
    metalness: 0.05,
  });

  // ==========================================================================
  // 2. RETRO-REFLECTIVE CAT'S-EYE ROAD STUDS (PAKU JALAN TOL, EVERY 10m)
  // ==========================================================================
  const STUD_SPACING = 10.0;
  const STUD_STATIONS = Math.round(LOOP_LEN / STUD_SPACING); // 24 stations over 240m
  const studBodyGeo = new THREE.BoxGeometry(0.115, 0.022, 0.115);
  const studLensGeo = new THREE.BoxGeometry(0.088, 0.014, 0.122);

  const studBodyMat = new THREE.MeshStandardMaterial({
    color: '#2a3038',
    roughness: 0.35,
    metalness: 0.82,
  });
  // HDR retroreflective lenses -> subtle cinematic road twinkle above bloom threshold
  const studAmberMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.6, 1.95, 0.16), toneMapped: false });
  const studWhiteMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.15, 3.35, 3.85), toneMapped: false });
  const studRedMat   = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.85, 0.26, 0.14), toneMapped: false });

  const studAmberXs = [-0.72, 0.72];
  const studWhiteXs = [-7.70, -4.20, 4.20, 7.70];
  const studRedXs   = [-11.20, 11.20];
  const totalStuds  = STUD_STATIONS * (studAmberXs.length + studWhiteXs.length + studRedXs.length); // 192

  const studBodyInst  = new THREE.InstancedMesh(studBodyGeo, studBodyMat, totalStuds);
  const studAmberInst = new THREE.InstancedMesh(studLensGeo, studAmberMat, STUD_STATIONS * studAmberXs.length);
  const studWhiteInst = new THREE.InstancedMesh(studLensGeo, studWhiteMat, STUD_STATIONS * studWhiteXs.length);
  const studRedInst   = new THREE.InstancedMesh(studLensGeo, studRedMat, STUD_STATIONS * studRedXs.length);
  for (const m of [studBodyInst, studAmberInst, studWhiteInst, studRedInst]) {
    m.frustumCulled = false;
    highwayRoot.add(m);
  }

  // ==========================================================================
  // 3. SCULPTED NEW JERSEY MEDIAN & OUTER VIADUCT PARAPET WALLS
  // ==========================================================================
  const WALL_Z0 = -190.0;
  const WALL_Z1 = 80.0;
  const WALL_TILE_Z = 12.0;

  // 3a. Center Concrete New Jersey Median (x = 0, base width 1.04m -> top width 0.36m, height 0.92m)
  const jerseyProfile = [
    [-MEDIAN_HALF_W, -0.02],
    [-MEDIAN_HALF_W,  0.08],
    [-0.26,           0.34],
    [-0.18,           0.90],
    [-0.14,           0.925],
    [ 0.14,           0.925],
    [ 0.18,           0.90],
    [ 0.26,           0.34],
    [ MEDIAN_HALF_W,  0.08],
    [ MEDIAN_HALF_W, -0.02],
  ];
  const jerseyGeo = buildSweptProfile(jerseyProfile, WALL_Z0, WALL_Z1, WALL_TILE_Z, true);
  const jerseyMesh = new THREE.Mesh(jerseyGeo, concreteMat);
  highwayRoot.add(jerseyMesh);

  // Precast Jersey concrete dark expansion seam bands every 6.0m (40 per 240m loop)
  const JERSEY_SEAM_COUNT = 40;
  const jerseySeamGeo = buildSweptProfile(
    jerseyProfile.map(([x, y]) => [x * 1.012, y + 0.004]),
    -0.028, 0.028, 1.0, true
  );
  const jerseySeamInst = new THREE.InstancedMesh(jerseySeamGeo, seamBandMat, JERSEY_SEAM_COUNT);
  jerseySeamInst.frustumCulled = false;
  highwayRoot.add(jerseySeamInst);

  // Top Anti-Glare Highway Louver Paddles along Jersey median (every 2.0m, skipping around streetlamp bases)
  const paddleZ0s = [];
  for (let i = 0; i < Math.round(LOOP_LEN / 2.0); i++) {
    const z0 = -LOOP_FRONT + i * 2.0;
    // Streetlamp bases sit at z0 ≡ 15 (mod 30) -> leave 1.5m clearance on each side of poles
    const lampMod = Math.abs((((z0 - 15.0) % 30.0) + 30.0) % 30.0);
    const distToLamp = Math.min(lampMod, 30.0 - lampMod);
    if (distToLamp > 1.45) {
      paddleZ0s.push(z0);
    }
  }
  const paddleGeo = new THREE.BoxGeometry(0.18, 0.48, 0.026);
  const paddleMat = new THREE.MeshStandardMaterial({
    color: '#14442e', // iconic dark highway-green Indonesian anti-glare blades
    roughness: 0.45,
    metalness: 0.18,
  });
  const paddleInst = new THREE.InstancedMesh(paddleGeo, paddleMat, paddleZ0s.length);
  paddleInst.frustumCulled = false;
  highwayRoot.add(paddleInst);

  // Orange/White Reflective Median Chevron Tabs every 12.0m (20 stations x 2 faces = 40 instances)
  const CHEVRON_STATIONS = 20;
  const chevronTex = createChevronTexture(anisotropy);
  const chevronMat = new THREE.MeshStandardMaterial({
    map: chevronTex,
    emissiveMap: chevronTex,
    emissive: new THREE.Color('#ff8428'),
    emissiveIntensity: 0.55,
    roughness: 0.30,
    metalness: 0.15,
  });
  const chevronGeo = new THREE.BoxGeometry(0.032, 0.16, 0.34);
  const chevronInst = new THREE.InstancedMesh(chevronGeo, chevronMat, CHEVRON_STATIONS * 2);
  chevronInst.frustumCulled = false;
  highwayRoot.add(chevronInst);

  // 3b. Left & Right Outer Concrete Viaduct Parapet Walls (x = +-12.65, height 1.08m)
  const rightParapetProfile = [
    [12.24, -0.05],
    [12.24,  0.10],
    [12.42,  0.34],
    [12.48,  1.05],
    [12.52,  1.08],
    [12.96,  1.08],
    [13.00,  1.02],
    [13.00, -0.08],
  ];
  const leftParapetProfile = rightParapetProfile.map(([x, y]) => [-x, y]).reverse();

  const rightParapetMesh = new THREE.Mesh(
    buildSweptProfile(rightParapetProfile, WALL_Z0, WALL_Z1, WALL_TILE_Z, true),
    concreteMat
  );
  const leftParapetMesh = new THREE.Mesh(
    buildSweptProfile(leftParapetProfile, WALL_Z0, WALL_Z1, WALL_TILE_Z, true),
    concreteMat
  );
  highwayRoot.add(rightParapetMesh, leftParapetMesh);

  // Crowned Galvanized Tubular Steel Safety Guardrails (y = 1.25m, 1.48m) + Corrugated W-Beam Guardrails (y = 0.56m)
  const linearSteelGeos = [];
  const wBeamRightProfile = [
    [12.22, 0.41],
    [12.14, 0.44],
    [12.14, 0.51],
    [12.20, 0.56],
    [12.14, 0.61],
    [12.14, 0.68],
    [12.22, 0.71],
  ];
  const wBeamLeftProfile = wBeamRightProfile.map(([x, y]) => [-x, y]).reverse();

  linearSteelGeos.push(buildSweptProfile(wBeamRightProfile, WALL_Z0, WALL_Z1, 6.0, true));
  linearSteelGeos.push(buildSweptProfile(wBeamLeftProfile, WALL_Z0, WALL_Z1, 6.0, true));

  // Twin tubular safety rails on top of both outer parapets
  for (const side of [-1, 1]) {
    for (const ry of [1.25, 1.48]) {
      const pipe = new THREE.CylinderGeometry(0.036, 0.036, WALL_Z1 - WALL_Z0, 8, 1);
      pipe.rotateX(Math.PI / 2);
      pipe.translate(side * 12.68, ry, (WALL_Z0 + WALL_Z1) * 0.5);
      linearSteelGeos.push(pipe);
    }
  }
  const linearSteelMesh = new THREE.Mesh(safeMerge(linearSteelGeos), steelRailMat);
  for (const g of linearSteelGeos) g.dispose();
  highwayRoot.add(linearSteelMesh);

  // Vertical Tubular Rail Stanchion Posts & W-Beam I-Posts every 3.0m (80 per side = 160 instances)
  const POST_STATIONS = 80;
  const postComboGeo = safeMerge([
    (() => { const g = new THREE.CylinderGeometry(0.032, 0.036, 0.46, 6); g.translate(0.0, 1.30, 0.0); return g; })(),
    (() => { const g = new THREE.BoxGeometry(0.14, 0.04, 0.14); g.translate(0.0, 1.09, 0.0); return g; })(),
    (() => { const g = new THREE.BoxGeometry(0.12, 0.58, 0.09); g.translate(-0.46, 0.34, 0.0); return g; })(),
  ]);
  const railPostInst = new THREE.InstancedMesh(postComboGeo, steelRailMat, POST_STATIONS * 2);
  railPostInst.frustumCulled = false;
  highwayRoot.add(railPostInst);

  // Alternating Red/White Diagonal Reflector Delineator Posts every 12.0m (20 per side = 40 instances)
  const DELIN_STATIONS = 20;
  const delinTex = createDelineatorTexture(anisotropy);
  const delinMat = new THREE.MeshStandardMaterial({
    map: delinTex,
    emissiveMap: delinTex,
    emissive: new THREE.Color('#ff7070'),
    emissiveIntensity: 0.45,
    roughness: 0.32,
    metalness: 0.18,
  });
  const delinPostGeo = new THREE.BoxGeometry(0.08, 0.56, 0.12);
  const delinPostInst = new THREE.InstancedMesh(delinPostGeo, delinMat, DELIN_STATIONS * 2);
  delinPostInst.frustumCulled = false;
  highwayRoot.add(delinPostInst);

  const delinGlowGeo = new THREE.BoxGeometry(0.025, 0.14, 0.10);
  const delinGlowMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.6, 0.35, 0.25), toneMapped: false });
  const delinGlowInst = new THREE.InstancedMesh(delinGlowGeo, delinGlowMat, DELIN_STATIONS * 2);
  delinGlowInst.frustumCulled = false;
  highwayRoot.add(delinGlowInst);

  // Roadside Drainage Scupper Slots (every 10.0m) & Parapet Concrete Expansion Seams (every 15.0m)
  const SCUPPER_STATIONS = 24;
  const scupperGeo = new THREE.BoxGeometry(0.09, 0.11, 0.44);
  const scupperInst = new THREE.InstancedMesh(scupperGeo, seamBandMat, SCUPPER_STATIONS * 2);
  scupperInst.frustumCulled = false;
  highwayRoot.add(scupperInst);

  const PARAPET_SEAM_STATIONS = 16;
  const parapetSeamGeo = new THREE.BoxGeometry(0.84, 1.12, 0.05);
  const parapetSeamInst = new THREE.InstancedMesh(parapetSeamGeo, seamBandMat, PARAPET_SEAM_STATIONS * 2);
  parapetSeamInst.frustumCulled = false;
  highwayRoot.add(parapetSeamInst);

  // ==========================================================================
  // 4. ELEVATED VIADUCT STRUCTURE (BOX-GIRDER APRON, T-HEAD PIERS, SLIP-ROAD)
  // ==========================================================================
  // 4a. Deep cantilevered prestressed concrete box-girder viaduct apron (y = -0.05 down to -2.25m)
  const viaductApronProfile = [
    [-13.00, -0.05],
    [-12.96, -0.46],
    [-12.55, -0.58],
    [ -9.20, -1.16],
    [ -8.45, -2.25],
    [  8.45, -2.25],
    [  9.20, -1.16],
    [ 12.55, -0.58],
    [ 12.96, -0.46],
    [ 13.00, -0.05],
  ];
  const viaductApronMesh = new THREE.Mesh(
    buildSweptProfile(viaductApronProfile, WALL_Z0, WALL_Z1, 15.0, false),
    concreteMat
  );
  highwayRoot.add(viaductApronMesh);

  // Recessed cantilevered structural girder ribs under viaduct wings every 6.0m (40 per side = 80 instances)
  const RIB_STATIONS = 40;
  const ribShape = new THREE.Shape();
  ribShape.moveTo(0.0, 0.0);
  ribShape.lineTo(3.85, 0.0);
  ribShape.lineTo(3.85, -0.42);
  ribShape.lineTo(0.42, -1.55);
  ribShape.lineTo(0.0, -1.55);
  ribShape.closePath();
  const ribGeo = new THREE.ExtrudeGeometry(ribShape, { depth: 0.34, bevelEnabled: false });
  ribGeo.translate(0, 0, -0.17);
  const ribInst = new THREE.InstancedMesh(ribGeo, pierConcreteMat, RIB_STATIONS * 2);
  ribInst.frustumCulled = false;
  highwayRoot.add(ribInst);

  // 4b. Massive T-Head Concrete Viaduct Support Piers every 30.0m (8 piers over 240m loop)
  const PIER_COUNT = 8;
  const pierGeos = [];
  // Hammerhead pier cap crossbeam (width 17.6m, y = -2.25 .. -4.05m)
  const capTop = new THREE.BoxGeometry(17.6, 1.15, 2.35);
  capTop.translate(0, -2.84, 0);
  pierGeos.push(capTop);
  // Sloped haunch lower section of hammerhead
  const capLow = new THREE.BoxGeometry(12.6, 0.85, 2.18);
  capLow.translate(0, -3.72, 0);
  pierGeos.push(capLow);
  // Neoprene elastomeric bearing pads
  for (const bx of [-6.8, -2.4, 2.4, 6.8]) {
    const pad = new THREE.BoxGeometry(0.95, 0.16, 1.35);
    pad.translate(bx, -2.22, 0);
    pierGeos.push(pad);
  }
  // Twin massive vertical pier columns dropping to LOWER_GROUND_Y = -12.5m
  const colHeight = Math.abs(LOWER_GROUND_Y) - 3.6 + 0.6;
  const colCenterY = -3.6 - colHeight * 0.5;
  for (const px of [-4.7, 4.7]) {
    const col = new THREE.BoxGeometry(2.25, colHeight, 2.05);
    col.translate(px, colCenterY, 0);
    pierGeos.push(col);
    // Flared concrete footing pedestal at arterial street level
    const foot = new THREE.BoxGeometry(3.15, 0.95, 2.85);
    foot.translate(px, LOWER_GROUND_Y + 0.45, 0);
    pierGeos.push(foot);
  }
  // Structural concrete portal tie-beam between twin columns
  const tie = new THREE.BoxGeometry(8.2, 1.15, 1.55);
  tie.translate(0, -7.8, 0);
  pierGeos.push(tie);

  const mergedPierGeo = safeMerge(pierGeos);
  for (const g of pierGeos) g.dispose();
  const pierInst = new THREE.InstancedMesh(mergedPierGeo, pierConcreteMat, PIER_COUNT);
  pierInst.frustumCulled = false;
  highwayRoot.add(pierInst);

  // 4c. Flanking Lower-Level Curved Interchange Slip-Road (x ≈ +14.8..+21.8, y ≈ -4.5m)
  // Seamless periodic curve with period LOOP_LEN = 240m, tiled twice so it scrolls infinitely without pops!
  const slipPath = (z) => {
    const phase = (z / LOOP_LEN) * Math.PI * 2.0;
    return {
      x: 18.4 + Math.sin(phase) * 1.45,
      y: -4.55 + Math.cos(phase) * 0.42,
    };
  };

  const slipRoadTex = createSlipRoadTexture(anisotropy);
  const slipRoadMat = new THREE.MeshStandardMaterial({
    map: slipRoadTex,
    roughness: 0.26,
    metalness: 0.25,
    envMapIntensity: 1.15,
  });

  const buildSlipRoadTile = () => {
    const tile = new THREE.Group();
    const zSteps = 48;

    // Wet asphalt slip-road deck surface (width 6.6m)
    const deckPts = [[-3.3, 0.0], [3.3, 0.0]];
    const slipDeckGeo = buildCurvedSweptProfile(deckPts, slipPath, 0, LOOP_LEN, zSteps, 16.0, true);
    tile.add(new THREE.Mesh(slipDeckGeo, slipRoadMat));

    // Slip-road concrete side parapets & cantilevered underside box girder
    const slipParapetL = [[-3.58, -0.95], [-3.58, 0.84], [-3.30, 0.84], [-3.22, 0.0]];
    const slipParapetR = [[3.22, 0.0], [3.30, 0.84], [3.58, 0.84], [3.58, -0.95]];
    const slipBoxUnder = [[-3.58, -0.95], [-2.55, -1.55], [2.55, -1.55], [3.58, -0.95]];
    const slipConcreteGeo = safeMerge([
      buildCurvedSweptProfile(slipParapetL, slipPath, 0, LOOP_LEN, zSteps, 12.0, true),
      buildCurvedSweptProfile(slipParapetR, slipPath, 0, LOOP_LEN, zSteps, 12.0, true),
      buildCurvedSweptProfile(slipBoxUnder, slipPath, 0, LOOP_LEN, zSteps, 12.0, false),
    ]);
    tile.add(new THREE.Mesh(slipConcreteGeo, pierConcreteMat));

    // Slip-road concrete piers & miniature single-arm amber streetlamps every 30m (8 per tile)
    const slipPierGeos = [];
    const slipPoleGeos = [];
    const slipBulbGeos = [];

    for (let i = 0; i < 8; i++) {
      const z = i * 30.0 + 15.0;
      const p = slipPath(z);
      // Single T-pier down to LOWER_GROUND_Y
      const pCap = new THREE.BoxGeometry(5.2, 0.85, 1.35);
      pCap.translate(p.x, p.y - 1.85, z);
      slipPierGeos.push(pCap);
      const colH = Math.abs(LOWER_GROUND_Y - (p.y - 2.1)) + 0.5;
      const pCol = new THREE.BoxGeometry(1.35, colH, 1.35);
      pCol.translate(p.x, (p.y - 2.1) - colH * 0.5, z);
      slipPierGeos.push(pCol);

      // Miniature curved slip-road streetlamp mounted on outer parapet
      const mastH = 6.2;
      const mast = new THREE.CylinderGeometry(0.055, 0.095, mastH, 6);
      mast.translate(p.x + 3.42, p.y + 0.80 + mastH * 0.5, z);
      slipPoleGeos.push(mast);
      const arm = new THREE.BoxGeometry(1.85, 0.09, 0.09);
      arm.translate(p.x + 2.55, p.y + 0.80 + mastH, z);
      slipPoleGeos.push(arm);
      const head = new THREE.BoxGeometry(0.52, 0.14, 0.24);
      head.translate(p.x + 1.65, p.y + 0.78 + mastH, z);
      slipPoleGeos.push(head);
      const bulb = new THREE.BoxGeometry(0.38, 0.06, 0.18);
      bulb.translate(p.x + 1.65, p.y + 0.70 + mastH, z);
      slipBulbGeos.push(bulb);
    }

    tile.add(new THREE.Mesh(safeMerge(slipPierGeos), pierConcreteMat));
    tile.add(new THREE.Mesh(safeMerge(slipPoleGeos), steelRailMat));
    tile.add(new THREE.Mesh(
      safeMerge(slipBulbGeos),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(4.5, 2.55, 0.85), toneMapped: false })
    ));
    for (const g of [...slipPierGeos, ...slipPoleGeos, ...slipBulbGeos]) g.dispose();

    return tile;
  };

  const slipTileA = buildSlipRoadTile();
  const slipTileB = slipTileA.clone();
  const slipTileC = slipTileA.clone();
  highwayRoot.add(slipTileA, slipTileB, slipTileC);

  // 2 subtle moving ambient taillight streaks gliding along the lower slip-road (adds depth in overhead shots!)
  const slipCarMatRed   = new THREE.MeshBasicMaterial({ color: new THREE.Color(4.8, 0.24, 0.18), toneMapped: false });
  const slipCarMatWhite = new THREE.MeshBasicMaterial({ color: new THREE.Color(4.4, 4.5, 4.8), toneMapped: false });
  const slipCars = [];
  for (let i = 0; i < 3; i++) {
    const g = new THREE.Group();
    const b = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.85, 4.2), darkMetalMat);
    b.position.y = 0.65;
    g.add(b);
    const tl = new THREE.Mesh(new THREE.BoxGeometry(1.52, 0.14, 0.08), slipCarMatRed);
    tl.position.set(0, 0.76, 2.12);
    g.add(tl);
    const hl = new THREE.Mesh(new THREE.BoxGeometry(1.48, 0.14, 0.08), slipCarMatWhite);
    hl.position.set(0, 0.62, -2.12);
    g.add(hl);
    highwayRoot.add(g);
    slipCars.push({ group: g, z0: -140 + i * 80, laneOff: i % 2 === 0 ? -1.4 : 1.4 });
  }

  // ==========================================================================
  // 5. DUAL-ARM COBRA-HEAD HIGHWAY STREETLAMPS (PJU TOL, EVERY 30.0m, 8 POLES)
  // ==========================================================================
  const LAMP_COUNT = 8;
  // Placed at z0 = -165, -135, -105, -75, -45, -15, +15, +45 -> exact 15m offset from gantries (-60, -180)!
  const lampZ0s = [];
  for (let i = 0; i < LAMP_COUNT; i++) {
    lampZ0s.push(-165.0 + i * 30.0);
  }

  // Build reusable merged cobra-head dual-arm pole steel geometry
  const poleGeos = [];
  // Concrete base collar & flanged steel base plate on top of Jersey median
  const plinth = new THREE.BoxGeometry(0.44, 0.28, 0.54);
  plinth.translate(0, 1.04, 0);
  poleGeos.push(plinth);
  // Tall tapered galvanized steel mast (y = 1.05 .. 10.2m)
  const mast = new THREE.CylinderGeometry(0.075, 0.145, 9.15, 8);
  mast.translate(0, 1.05 + 9.15 * 0.5, 0);
  poleGeos.push(mast);
  // Graceful curved dual overhang arms reaching x = +-3.85m, y = 10.65m
  for (const side of [-1, 1]) {
    const curve = new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(0, 9.25, 0),
      new THREE.Vector3(side * 1.65, 10.65, 0),
      new THREE.Vector3(side * 3.85, 10.62, 0)
    );
    poleGeos.push(new THREE.TubeGeometry(curve, 12, 0.052, 6, false));
    // Lower diagonal brace strut
    poleGeos.push(makeStrutGeo(
      new THREE.Vector3(0, 8.65, 0),
      new THREE.Vector3(side * 1.45, 9.95, 0),
      0.030, 5
    ));
    // Cobra-head cast-aluminum luminaire housing
    const head = new THREE.BoxGeometry(0.92, 0.20, 0.38);
    head.rotateZ(side * 0.06);
    head.translate(side * 3.92, 10.62, 0);
    poleGeos.push(head);
    const shroud = new THREE.BoxGeometry(0.55, 0.12, 0.30);
    shroud.translate(side * 3.55, 10.66, 0);
    poleGeos.push(shroud);
  }

  const lampPoleGeo = safeMerge(poleGeos);
  for (const g of poleGeos) g.dispose();
  const lampPoleInst = new THREE.InstancedMesh(lampPoleGeo, steelRailMat, LAMP_COUNT);
  lampPoleInst.frustumCulled = false;
  highwayRoot.add(lampPoleInst);

  // Bright warm-amber/sodium HDR emitter lenses (boosted above bloom threshold ~2.85!)
  const bulbGeos = [];
  for (const side of [-1, 1]) {
    const b = new THREE.BoxGeometry(0.68, 0.08, 0.28);
    b.rotateZ(side * 0.06);
    b.translate(side * 3.96, 10.49, 0);
    bulbGeos.push(b);
  }
  const lampBulbGeo = safeMerge(bulbGeos);
  for (const g of bulbGeos) g.dispose();
  const lampBulbMat = new THREE.MeshBasicMaterial({
    color: new THREE.Color(5.2, 3.05, 1.08),
    toneMapped: false,
  });
  const lampBulbInst = new THREE.InstancedMesh(lampBulbGeo, lampBulbMat, LAMP_COUNT);
  lampBulbInst.frustumCulled = false;
  highwayRoot.add(lampBulbInst);

  // Soft additive downward volumetric rain-mist cones beneath each cobra head (16 cones total)
  const coneGeo = new THREE.ConeGeometry(4.45, 10.1, 20, 1, true);
  // Shift cone so apex sits near y = 0 and opens downward to y = -10.1
  coneGeo.translate(0, -5.05, 0);
  const lampConeMat = createLampConeMaterial();
  const lampConeInst = new THREE.InstancedMesh(coneGeo, lampConeMat, LAMP_COUNT * 2);
  lampConeInst.frustumCulled = false;
  lampConeInst.renderOrder = 4;
  highwayRoot.add(lampConeInst);

  // Soft camera-facing radial wet-rain streetlamp halo sprites around every cobra-head bulb (16 halos)
  const haloGeo = new THREE.PlaneGeometry(1.0, 1.0);
  const lampHaloMat = createLampHaloMaterial();
  const lampHaloInst = new THREE.InstancedMesh(haloGeo, lampHaloMat, LAMP_COUNT * 2);
  lampHaloInst.frustumCulled = false;
  lampHaloInst.renderOrder = 5;
  highwayRoot.add(lampHaloInst);

  // 3 Pooled Real PointLights dynamically bound to the 3 nearest streetlamps along Hero Carriageway!
  // Sweeps a lush warm golden highlight ribbon across the GR86 clearcoat roof, hood louvers, widebody & wing!
  const pooledLampLights = [];
  for (let i = 0; i < 3; i++) {
    const pl = new THREE.PointLight(0xffbe6b, 30.0, 44.0, 1.62);
    pl.position.set(3.55, 9.85, 0.0);
    highwayRoot.add(pl);
    pooledLampLights.push(pl);
  }

  // ==========================================================================
  // 6. ICONIC 3D LATTICE-TRUSS INDONESIAN OVERHEAD TOLL GANTRIES (2 PER LOOP)
  // ==========================================================================
  const speed80Tex = createSpeedLimit80Texture(anisotropy);
  const gantryMats = {
    trussSteel: new THREE.MeshStandardMaterial({
      color: '#5b6673',
      roughness: 0.34,
      metalness: 0.80,
      envMapIntensity: 1.15,
    }),
    darkMetal: darkMetalMat,
    signBack: signBackMat,
    floodLed: new THREE.MeshBasicMaterial({
      color: new THREE.Color(3.9, 4.2, 4.6),
      toneMapped: false,
    }),
    speed80Mat: new THREE.MeshStandardMaterial({
      map: speed80Tex,
      emissiveMap: speed80Tex,
      emissive: new THREE.Color('#d8ddd8'),
      emissiveIntensity: 0.18,
      roughness: 0.78,
      metalness: 0.08,
      envMapIntensity: 0.40,
    }),
    vmsTexMain: createVMSTexture('HATI-HATI JALAN LICIN', 'HUJAN DERAS  •  KURANGI KECEPATAN', anisotropy),
    vmsTexOpp:  createVMSTexture('HATI-HATI JALAN LICIN', 'NYALAKAN LAMPU  •  JAGA JARAK', anisotropy),
  };

  const gantryA = createTollGantry('A', gantryMats, anisotropy);
  const gantryB = createTollGantry('B', gantryMats, anisotropy);
  highwayRoot.add(gantryA.group, gantryB.group);
  const gantries = [
    { ...gantryA, z0: -60.0 },
    { ...gantryB, z0: -180.0 },
  ];

  // ==========================================================================
  // 7. HIGH-DETAIL GLB INDONESIAN NIGHT TRAFFIC (8 ZERO-COLLISION SLOTS)
  // ==========================================================================
  const maxTrafficAniso = Math.min(16, renderer?.capabilities?.getMaxAnisotropy?.() || 4);
  const truckChevronTex = createTruckRearChevronTexture();
  const karoseriTex = createKaroseriTextures(maxTrafficAniso);

  const trafficSharedAssets = {
    karoseriTex,
    housingMat: new THREE.MeshStandardMaterial({ color: '#10141a', roughness: 0.42, metalness: 0.65 }),
    stainlessMat: new THREE.MeshStandardMaterial({
      color: '#cfd6de',
      roughness: 0.20,
      metalness: 0.94,
      envMapIntensity: 1.75,
    }),
    rubberMat: new THREE.MeshStandardMaterial({ color: '#111317', roughness: 0.88, metalness: 0.05 }),
    amberLedMat: new THREE.MeshBasicMaterial({ color: new THREE.Color(4.5, 2.05, 0.14), toneMapped: false }),
    redLedMat: new THREE.MeshBasicMaterial({ color: new THREE.Color(5.2, 0.20, 0.14), toneMapped: false }),
    plateLedMat: new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 2.9, 2.3), toneMapped: false }),
    truckChevronMat: new THREE.MeshStandardMaterial({
      map: truckChevronTex,
      emissiveMap: truckChevronTex,
      emissive: new THREE.Color('#ffaa33'),
      emissiveIntensity: 0.42,
      roughness: 0.34,
    }),
    reflectTrimMat: new THREE.MeshStandardMaterial({
      color: '#eef2f6',
      emissive: new THREE.Color('#ff4444'),
      emissiveIntensity: 0.55,
      roughness: 0.28,
    }),
    glowDecals: {
      headCoolMat: new THREE.MeshBasicMaterial({
        map: createRadialLightDecalTexture('rgba(205,222,248,0.32)', 'rgba(140,175,225,0.10)'),
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        side: THREE.FrontSide,
      }),
      headWarmMat: new THREE.MeshBasicMaterial({
        map: createRadialLightDecalTexture('rgba(255,228,180,0.34)', 'rgba(215,168,100,0.12)'),
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        side: THREE.FrontSide,
      }),
      tailMat: new THREE.MeshBasicMaterial({
        map: createRadialLightDecalTexture('rgba(235,24,28,0.34)', 'rgba(175,10,16,0.12)'),
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        side: THREE.FrontSide,
      }),
    },
  };

  const TRAFFIC_MODELS = {
    avanza: { url: '/models/toyota_avanza/toyota_avanza.glb', wheelRadius: 0.317 },
    pajero: { url: '/models/mitsubishi_pajero_sport/mitsubishi_pajero_sport.glb', wheelRadius: 0.380 },
    brio:   { url: '/models/honda_brio/honda_brio.glb', wheelRadius: 0.292 },
    truck:  { url: '/models/kota/glb_v2/kendaraan/truk_boks_detail.glb', wheelRadius: 0.403 },
    sedan:  { url: '/models/kota/glb_v2/kendaraan/mobil_sedan_detail.glb', wheelRadius: 0.300 },
  };

  /**
   * Mathematically verified ZERO-COLLISION 8-slot Indonesian Tol Dalam Kota GLB traffic roster:
   * - Hero Lane 1 Overtake (t=10.25s, Shot 7A): Mitsubishi Pajero Sport (deep metallic obsidian black)
   * - Hero Lane 2 Aerial Pass (t=3.50s, Shot 3): Toyota Avanza (metallic silver)
   * - Hero Lane 3 Slow (x=+9.55): Authentic Yellow-Cab Box Truck (z0=-155, never photobombs Shot 1!) + Dark Slate-Blue Honda Brio (z0=-65)
   * - Opposing Lanes (x=-2.45, -5.95, -9.45): Pearl White Pajero Sport, Dark Gunmetal Avanza, Deep Blue Box Truck, Dark Grey Sedan
   */
  const TRAFFIC_SPECS = [
    // --- 4 Hero-Carriageway Vehicles (Same Direction) ---
    { modelKey: 'pajero', x:  2.35, passT: 10.25, opposing: false, wrap: false, relSpeed: SPEED - 24, bodyColor: '#141820', warmHeadlights: false },
    { modelKey: 'avanza', x:  6.05, passT:  3.50, opposing: false, wrap: false, relSpeed: SPEED - 26, bodyColor: '#9ba4b2', warmHeadlights: false },
    { modelKey: 'truck',  x:  9.55, z0: -155,     opposing: false, wrap: true,  relSpeed: SPEED - 24, bodyColor: null,      karoseriColor: '#b4beca', warmHeadlights: true },
    { modelKey: 'brio',   x:  9.55, z0:  -65,     opposing: false, wrap: true,  relSpeed: SPEED - 24, bodyColor: '#1f304a', warmHeadlights: false },

    // --- 4 Opposing-Direction Vehicles (separated by concrete Jersey median, rotation.y = Math.PI) ---
    { modelKey: 'pajero', x: -2.45, z0: -145,     opposing: true,  wrap: true,  relSpeed: SPEED + 26, bodyColor: '#cfd6de', warmHeadlights: false },
    { modelKey: 'avanza', x: -5.95, z0:  -90,     opposing: true,  wrap: true,  relSpeed: SPEED + 26, bodyColor: '#282f3a', warmHeadlights: false },
    { modelKey: 'truck',  x: -9.45, z0:  -35,     opposing: true,  wrap: true,  relSpeed: SPEED + 24, bodyColor: '#1e3758', karoseriColor: '#727b88', warmHeadlights: true },
    { modelKey: 'sedan',  x: -2.45, z0:   20,     opposing: true,  wrap: true,  relSpeed: SPEED + 26, bodyColor: '#3b4350', warmHeadlights: false },
  ];

  const trafficVehicles = [];
  let trafficLoadPromise = null;
  let lastUpdateTime = 0;

  function updateTrafficPositions(t) {
    for (const v of trafficVehicles) {
      const s = v.spec;
      let z;
      if (s.wrap) {
        z = wrapZ(s.z0, t * s.relSpeed);
      } else {
        z = (t - s.passT) * s.relSpeed;
      }

      // Tight visibility culling keeps high-poly GLB rendering fast & crisp
      const visible = z >= -145.0 && z <= 48.0;
      v.root.visible = visible;
      if (!visible) continue;

      // Subtle deterministic micro-sway so traffic feels organically driven
      const microSway = Math.sin(t * 0.85 + s.x * 1.7) * 0.05;
      v.root.position.set(s.x + microSway, 0.0, z);

      // Spin all isolated Wheel_FL/FR/RL/RR pivots at each vehicle's true road speed
      const vehicleRoadSpeed = s.opposing ? 26.0 : (SPEED - s.relSpeed);
      const wheelTravel = t * vehicleRoadSpeed;
      const spinAngle = -wheelTravel / v.wheelRadius;
      for (const w of v.wheels) {
        w.rotation.x = spinAngle;
      }
    }
  }

  async function loadTrafficModels() {
    if (trafficLoadPromise) return trafficLoadPromise;

    trafficLoadPromise = (async () => {
      const loader = new GLTFLoader();
      const entries = Object.entries(TRAFFIC_MODELS);
      const loadedTemplates = {};

      await Promise.all(
        entries.map(async ([key, cfg]) => {
          const gltf = await loader.loadAsync(cfg.url);
          const tpl = gltf.scene;

          // Pre-generate clean meter-scaled upright box UVs once on truk_boks_detail KT_Karoseri meshes
          if (key === 'truck') {
            tpl.traverse((obj) => {
              if (!obj.isMesh || !obj.material) return;
              const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
              if (mats.length === 1 && mats[0].name === 'KT_Karoseri') {
                applyKaroseriBoxUVs(obj.geometry);
              }
            });
          }

          loadedTemplates[key] = tpl;
        })
      );

      for (const spec of TRAFFIC_SPECS) {
        const tpl = loadedTemplates[spec.modelKey];
        const cfg = TRAFFIC_MODELS[spec.modelKey];
        if (!tpl) continue;
        const inst = buildTrafficGLBInstance(tpl, cfg.wheelRadius, spec, trafficSharedAssets, maxTrafficAniso);
        highwayRoot.add(inst.root);
        trafficVehicles.push(inst);
      }

      // Immediately sync newly mounted traffic to current deterministic timestamp
      updateTrafficPositions(lastUpdateTime);
      console.log(`Loaded ${trafficVehicles.length} high-detail Indonesian GLB traffic vehicles`);
    })();

    return trafficLoadPromise;
  }

  // ==========================================================================
  // REUSABLE SCRATCH OBJECTS FOR ZERO-GC DETERMINISTIC PER-FRAME UPDATES
  // ==========================================================================
  const dummy = new THREE.Object3D();
  const lampWrappedZs = new Array(LAMP_COUNT);
  const lampIndices = [0, 1, 2, 3, 4, 5, 6, 7];

  function update(t, dist, carKin, camera) {
    const scrollDist = (typeof dist === 'number') ? dist : (carKin?.dist ?? t * SPEED);
    const carX = carKin?.x ?? 2.65;
    const carY = carKin?.y ?? 0.0;
    const carZ = carKin?.z ?? 0.0;
    const carYaw = carKin?.yaw ?? 0.0;
    const flame = carKin?.flame ?? 0.0;

    // 1. Update Wet Reflective Asphalt Uniforms
    const u = reflector.material.uniforms;
    u.uScrollDist.value = scrollDist;
    u.uTime.value = t;
    u.uCarPos.value.set(carX, carY, carZ);
    u.uCarYaw.value = carYaw;
    u.uFlame.value = flame;
    if (scene.fog && scene.fog.color) {
      u.uFogColor.value.copy(scene.fog.color);
    }

    // Scroll continuous concrete wall UVs seamlessly along +Z
    const concreteOffsetV = -((scrollDist / WALL_TILE_Z) % 1.0);
    concreteTex.map.offset.y = concreteOffsetV;
    concreteTex.roughnessMap.offset.y = concreteOffsetV;

    // 2. Scroll Retro-Reflective Cat's-Eye Road Studs (every 10m)
    let bodyIdx = 0;
    let amberIdx = 0;
    let whiteIdx = 0;
    let redIdx = 0;
    for (let i = 0; i < STUD_STATIONS; i++) {
      const zSolid = wrapZ(-LOOP_FRONT + i * STUD_SPACING, scrollDist);
      const zDash  = wrapZ(-LOOP_FRONT + i * STUD_SPACING + 6.75, scrollDist); // centered in 6.5m dash gap!

      for (const sx of studAmberXs) {
        dummy.position.set(sx, 0.011, zSolid);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        studBodyInst.setMatrixAt(bodyIdx++, dummy.matrix);
        dummy.position.y = 0.018;
        dummy.updateMatrix();
        studAmberInst.setMatrixAt(amberIdx++, dummy.matrix);
      }
      for (const sx of studWhiteXs) {
        dummy.position.set(sx, 0.011, zDash);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        studBodyInst.setMatrixAt(bodyIdx++, dummy.matrix);
        dummy.position.y = 0.018;
        dummy.updateMatrix();
        studWhiteInst.setMatrixAt(whiteIdx++, dummy.matrix);
      }
      for (const sx of studRedXs) {
        dummy.position.set(sx, 0.011, zSolid);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        studBodyInst.setMatrixAt(bodyIdx++, dummy.matrix);
        dummy.position.y = 0.018;
        dummy.updateMatrix();
        studRedInst.setMatrixAt(redIdx++, dummy.matrix);
      }
    }
    studBodyInst.instanceMatrix.needsUpdate = true;
    studAmberInst.instanceMatrix.needsUpdate = true;
    studWhiteInst.instanceMatrix.needsUpdate = true;
    studRedInst.instanceMatrix.needsUpdate = true;

    // 3. Scroll Jersey Seams, Anti-Glare Paddles, Chevrons, Parapet Posts, Delineators, Scuppers, Viaduct Ribs & Piers
    for (let i = 0; i < JERSEY_SEAM_COUNT; i++) {
      const z = wrapZ(-LOOP_FRONT + i * 6.0, scrollDist);
      dummy.position.set(0, 0, z);
      dummy.rotation.set(0, 0, 0);
      dummy.scale.set(1, 1, 1);
      dummy.updateMatrix();
      jerseySeamInst.setMatrixAt(i, dummy.matrix);
    }
    jerseySeamInst.instanceMatrix.needsUpdate = true;

    for (let i = 0; i < paddleZ0s.length; i++) {
      const z = wrapZ(paddleZ0s[i], scrollDist);
      dummy.position.set(0, 1.16, z);
      dummy.rotation.set(0, 0.32, 0); // 18 deg anti-glare louver angle
      dummy.scale.set(1, 1, 1);
      dummy.updateMatrix();
      paddleInst.setMatrixAt(i, dummy.matrix);
    }
    paddleInst.instanceMatrix.needsUpdate = true;

    for (let i = 0; i < CHEVRON_STATIONS; i++) {
      const z = wrapZ(-LOOP_FRONT + i * 12.0 + 3.0, scrollDist);
      for (let s = 0; s < 2; s++) {
        const side = s === 0 ? -1 : 1;
        dummy.position.set(side * 0.22, 0.72, z);
        dummy.rotation.set(0, 0, -side * 0.14);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        chevronInst.setMatrixAt(i * 2 + s, dummy.matrix);
      }
    }
    chevronInst.instanceMatrix.needsUpdate = true;

    for (let i = 0; i < POST_STATIONS; i++) {
      const z = wrapZ(-LOOP_FRONT + i * 3.0, scrollDist);
      for (let s = 0; s < 2; s++) {
        const side = s === 0 ? -1 : 1;
        dummy.position.set(side * 12.68, 0, z);
        dummy.rotation.set(0, side === 1 ? 0 : Math.PI, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        railPostInst.setMatrixAt(i * 2 + s, dummy.matrix);
      }
    }
    railPostInst.instanceMatrix.needsUpdate = true;

    for (let i = 0; i < DELIN_STATIONS; i++) {
      const z = wrapZ(-LOOP_FRONT + i * 12.0 + 6.0, scrollDist);
      for (let s = 0; s < 2; s++) {
        const side = s === 0 ? -1 : 1;
        dummy.position.set(side * 12.40, 1.36, z);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        delinPostInst.setMatrixAt(i * 2 + s, dummy.matrix);

        dummy.position.set(side * 12.35, 1.48, z);
        dummy.updateMatrix();
        delinGlowInst.setMatrixAt(i * 2 + s, dummy.matrix);
      }
    }
    delinPostInst.instanceMatrix.needsUpdate = true;
    delinGlowInst.instanceMatrix.needsUpdate = true;

    for (let i = 0; i < SCUPPER_STATIONS; i++) {
      const z = wrapZ(-LOOP_FRONT + i * 10.0 + 4.5, scrollDist);
      for (let s = 0; s < 2; s++) {
        const side = s === 0 ? -1 : 1;
        dummy.position.set(side * 12.23, 0.06, z);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        scupperInst.setMatrixAt(i * 2 + s, dummy.matrix);
      }
    }
    scupperInst.instanceMatrix.needsUpdate = true;

    for (let i = 0; i < PARAPET_SEAM_STATIONS; i++) {
      const z = wrapZ(-LOOP_FRONT + i * 15.0, scrollDist);
      for (let s = 0; s < 2; s++) {
        const side = s === 0 ? -1 : 1;
        dummy.position.set(side * 12.64, 0.54, z);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        parapetSeamInst.setMatrixAt(i * 2 + s, dummy.matrix);
      }
    }
    parapetSeamInst.instanceMatrix.needsUpdate = true;

    for (let i = 0; i < RIB_STATIONS; i++) {
      const z = wrapZ(-LOOP_FRONT + i * 6.0, scrollDist);
      // Right side cantilevered wing rib
      dummy.position.set(8.65, -0.52, z);
      dummy.rotation.set(0, 0, 0);
      dummy.scale.set(1, 1, 1);
      dummy.updateMatrix();
      ribInst.setMatrixAt(i * 2, dummy.matrix);
      // Left side mirrored wing rib
      dummy.position.set(-8.65, -0.52, z);
      dummy.rotation.set(0, Math.PI, 0);
      dummy.updateMatrix();
      ribInst.setMatrixAt(i * 2 + 1, dummy.matrix);
    }
    ribInst.instanceMatrix.needsUpdate = true;

    // Massive T-head concrete piers every 30m (aligned directly under bridge expansion joints!)
    for (let i = 0; i < PIER_COUNT; i++) {
      const z = wrapZ(-180.0 + i * 30.0, scrollDist);
      dummy.position.set(0, 0, z);
      dummy.rotation.set(0, 0, 0);
      dummy.scale.set(1, 1, 1);
      dummy.updateMatrix();
      pierInst.setMatrixAt(i, dummy.matrix);
    }
    pierInst.instanceMatrix.needsUpdate = true;

    // 4. Scroll Seamless Flanking Lower-Level Curved Interchange Slip-Road (3 tiled copies cover [-240, +240] always!)
    const slipMod = ((scrollDist % LOOP_LEN) + LOOP_LEN) % LOOP_LEN;
    slipTileA.position.z = slipMod - LOOP_LEN * 2.0;
    slipTileB.position.z = slipMod - LOOP_LEN;
    slipTileC.position.z = slipMod;

    for (const sc of slipCars) {
      const z = wrapZ(sc.z0, t * (SPEED - 18.0));
      const zCurve = z - scrollDist;
      const p = slipPath(zCurve);
      const pAhead = slipPath(zCurve - 1.5);
      sc.group.position.set(p.x + sc.laneOff, p.y + 0.02, z);
      sc.group.rotation.y = Math.atan2(p.x - pAhead.x, 1.5);
    }

    // 5. Scroll Dual-Arm Cobra-Head Streetlamps, Volumetric Cones, Halo Sprites & 3 Pooled PointLights
    for (let i = 0; i < LAMP_COUNT; i++) {
      const z = wrapZ(lampZ0s[i], scrollDist);
      lampWrappedZs[i] = z;

      dummy.position.set(0, 0, z);
      dummy.rotation.set(0, 0, 0);
      dummy.scale.set(1, 1, 1);
      dummy.updateMatrix();
      lampPoleInst.setMatrixAt(i, dummy.matrix);
      lampBulbInst.setMatrixAt(i, dummy.matrix);

      // Left & Right soft volumetric rain-mist cones & radial wet-rain halo sprites around each cobra-head
      dummy.position.set(-3.96, 10.48, z);
      dummy.updateMatrix();
      lampConeInst.setMatrixAt(i * 2, dummy.matrix);
      dummy.position.set(-3.96, 10.46, z);
      dummy.updateMatrix();
      lampHaloInst.setMatrixAt(i * 2, dummy.matrix);

      dummy.position.set(3.96, 10.48, z);
      dummy.updateMatrix();
      lampConeInst.setMatrixAt(i * 2 + 1, dummy.matrix);
      dummy.position.set(3.96, 10.46, z);
      dummy.updateMatrix();
      lampHaloInst.setMatrixAt(i * 2 + 1, dummy.matrix);
    }
    lampPoleInst.instanceMatrix.needsUpdate = true;
    lampBulbInst.instanceMatrix.needsUpdate = true;
    lampConeInst.instanceMatrix.needsUpdate = true;
    lampHaloInst.instanceMatrix.needsUpdate = true;

    // Sort 8 pole indices by distance to hero car focus zone (z = -4) and assign 3 pooled PointLights
    lampIndices.sort((a, b) => Math.abs(lampWrappedZs[a] + 4.0) - Math.abs(lampWrappedZs[b] + 4.0));
    for (let k = 0; k < pooledLampLights.length; k++) {
      const lz = lampWrappedZs[lampIndices[k]];
      const pl = pooledLampLights[k];
      pl.position.set(3.55, 9.85, lz);
      // Smooth edge fade so light pool swaps are completely imperceptible (clean golden sweep, zero glass bloom blobs)
      const fade = smoothstep(56.0, 22.0, Math.abs(lz + 2.0));
      pl.intensity = 30.0 * fade;
    }

    // 6. Scroll Overhead 3D Lattice-Truss Indonesian Toll Gantries & Pulse VMS Caution Triangles
    const vmsBlink = 0.35 + 0.65 * smoothstep(-0.2, 0.2, Math.sin(t * 7.2));
    for (const g of gantries) {
      g.group.position.z = wrapZ(g.z0, scrollDist);
      for (const vm of g.vmsMaterials) {
        vm.uniforms.uBlink.value = vmsBlink;
      }
    }

    // 7. Update 8 High-Detail Indonesian GLB Traffic Vehicles (safe no-op until loadTrafficModels resolves)
    lastUpdateTime = t;
    updateTrafficPositions(t);
  }

  // Initialize deterministic state at t = 0 so scene is immediately valid before first update()
  update(0, 0, { x: 2.65, y: 0, z: 0, yaw: 0, flame: 0 }, null);

  return {
    reflector,
    loadTrafficModels,
    update,
  };
}

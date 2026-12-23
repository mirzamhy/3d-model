import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';

// ============================================================================
// CONSTANTS & DETERMINISTIC HELPERS
// ============================================================================
const WIDTH = 720;
const HEIGHT = 1280;
const DURATION = 32.0;
const WIPE_START = 7.50;
const WIPE_END = 8.85;
const ROLL_START = 18.40;
const LIFTOFF_TIME = 26.20;
const RWY_W = 45.0;
const START_Z = 560.0; // Hero Garuda B737-800 MLG lines up here, nose points -Z toward RWY 10
const MLG_RADIUS = 0.56;
const NLG_RADIUS = 0.34;
const SUB_SAMPLES = 3;
const SHUTTER_HALF = 0.008;

function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function clamp(x, a, b) { return Math.max(a, Math.min(b, x)); }
function lerp(a, b, t) { return a + (b - a) * t; }
function smoothstep(e0, e1, x) {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
}
function easeInOutCubic(t) {
  t = clamp(t, 0, 1);
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}
function easeOutCubic(t) {
  t = clamp(t, 0, 1);
  return 1 - Math.pow(1 - t, 3);
}
function lerpVec3(a, b, t) {
  return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
}
function addVec3(a, b) { return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]; }

// ============================================================================
// RENDERER, SHADOWS & DUAL-SCENE HDR POST-PROCESSING
// ============================================================================
const renderer = new THREE.WebGLRenderer({
  antialias: true,
  powerPreference: 'high-performance',
  preserveDrawingBuffer: true,
});
renderer.setSize(WIDTH, HEIGHT, false);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NoToneMapping;
renderer.toneMappingExposure = 1.0;
document.body.appendChild(renderer.domElement);
const maxAniso = Math.min(16, renderer.capabilities.getMaxAnisotropy());

function applyAnisotropy(root, aniso = maxAniso) {
  if (!root) return;
  const texKeys = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'emissiveMap'];
  root.traverse((o) => {
    if (!o.isMesh || !o.material) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) {
      for (const k of texKeys) {
        const tex = m[k];
        if (tex && tex.isTexture) {
          tex.anisotropy = aniso;
          tex.needsUpdate = true;
        }
      }
    }
  });
}

const camera = new THREE.PerspectiveCamera(46, WIDTH / HEIGHT, 0.25, 4400);

const rtOpts = {
  type: THREE.HalfFloatType,
  minFilter: THREE.LinearFilter,
  magFilter: THREE.LinearFilter,
  format: THREE.RGBAFormat,
  depthBuffer: true,
  stencilBuffer: false,
};
const subTarget = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, rtOpts);
const accumTarget = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, { ...rtOpts, depthBuffer: false });
const clayTarget = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, rtOpts);

const bloomPass = new UnrealBloomPass(
  new THREE.Vector2(WIDTH, HEIGHT),
  0.20, // crisp subtle flare on strobes, beacons, marshalling wands & sun glint
  0.34,
  2.75  // high HDR threshold -> ZERO blowout on white fuselage or clouds!
);
bloomPass.renderToScreen = false;

const fsScene = new THREE.Scene();
const fsCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const fsGeo = new THREE.PlaneGeometry(2, 2);

const accumMat = new THREE.ShaderMaterial({
  uniforms: { tDiffuse: { value: subTarget.texture }, uWeight: { value: 1.0 / SUB_SAMPLES } },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uWeight; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tDiffuse, vUv).rgb * uWeight, 1.0); }`,
  blending: THREE.AdditiveBlending,
  depthTest: false,
  depthWrite: false,
  transparent: true,
});
const accumQuad = new THREE.Mesh(fsGeo, accumMat);

const finalMat = new THREE.ShaderMaterial({
  uniforms: {
    tDiffuse: { value: accumTarget.texture },
    tClay: { value: clayTarget.texture },
    uExposure: { value: 0.99 },
    uWipe: { value: -1.0 },
    uWipeActive: { value: 0.0 },
    uFade: { value: 1.0 },
  },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: /* glsl */`
    uniform sampler2D tDiffuse;
    uniform sampler2D tClay;
    uniform float uExposure;
    uniform float uWipe;
    uniform float uWipeActive;
    uniform float uFade;
    varying vec2 vUv;
    vec3 acesFilm(vec3 x) {
      return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
    }
    vec3 linearToSRGB(vec3 c) {
      return mix(c * 12.92, 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
    }
    void main() {
      vec3 realCol = max(texture2D(tDiffuse, vUv).rgb, vec3(0.0));
      vec3 clayCol = max(texture2D(tClay, vUv).rgb, vec3(0.0));
      float scan = vUv.x * 0.86 + (1.0 - vUv.y) * 0.14;
      // Left of scan wave = sunlit Real, Right of scan wave = Pastel Clay
      float isClay = smoothstep(uWipe - 0.014, uWipe + 0.014, scan);
      vec3 col = mix(realCol, clayCol, isClay) * uExposure;
      // Gemini Neon cyan-white architectural scanline glow during wipe
      if (uWipeActive > 0.5) {
        float dist = scan - uWipe;
        float core = exp(-pow(dist / 0.0038, 2.0));
        float halo = exp(-pow(dist / 0.022, 2.0));
        col += vec3(0.95, 1.0, 1.0) * core * 2.1;
        col += vec3(0.16, 0.84, 1.0) * halo * 0.68;
      }
      col = acesFilm(col);
      float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
      col = mix(vec3(lum), col, mix(0.98, 1.10, isClay));
      // Warm 06:30 WIB Surabaya golden morning grade only on Real side (preserves crisp white fuselage!)
      col = mix(col, col * vec3(1.032, 1.006, 0.955), 0.26 * (1.0 - isClay));
      vec2 p = vUv * 2.0 - 1.0;
      float vig = 1.0 - dot(p * vec2(0.85, 0.70), p * vec2(0.85, 0.70)) * 0.16;
      col *= clamp(vig, 0.82, 1.0) * uFade;
      gl_FragColor = vec4(linearToSRGB(clamp(col, 0.0, 1.0)), 1.0);
    }
  `,
  depthTest: false,
  depthWrite: false,
});
const finalQuad = new THREE.Mesh(fsGeo, finalMat);

const NOISE_GLSL = /* glsl */`
  float hash2(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
  float noise2(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash2(i), hash2(i + vec2(1.0, 0.0)), f.x), mix(hash2(i + vec2(0.0, 1.0)), hash2(i + vec2(1.0, 1.0)), f.x), f.y);
  }
  float fbm2(vec2 p) {
    float v = 0.0, a = 0.5;
    for (int i = 0; i < 5; i++) { v += a * noise2(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; }
    return v;
  }
`;

// ============================================================================
// HIGH-DETAIL PROCEDURAL TEXTURES
// ============================================================================
function createRunwayTexture(isClay = false) {
  const W = 1024;
  const H = 4096;
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const ctx = c.getContext('2d');
  const rng = mulberry32(4242);

  // Asphalt base
  ctx.fillStyle = isClay ? '#4a515b' : '#676662';
  ctx.fillRect(0, 0, W, H);
  // Subtle aggregate grain + longitudinal tire polish streaks
  for (let i = 0; i < 12000; i++) {
    const x = rng() * W;
    const y = rng() * H;
    const shade = isClay ? 66 + Math.floor(rng() * 18) : 78 + Math.floor(rng() * 44);
    ctx.fillStyle = isClay ? `rgba(${shade},${shade + 2},${shade + 4},0.30)` : `rgba(${shade},${shade - 1},${shade - 5},0.30)`;
    ctx.fillRect(x, y, 2 + rng() * 4, 10 + rng() * 34);
  }
  if (!isClay) {
    // Faint asphalt seal crack lines
    ctx.strokeStyle = 'rgba(52,51,48,0.55)';
    ctx.lineWidth = 2;
    for (let i = 0; i < 42; i++) {
      let cx = rng() * W, cy = rng() * H;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      for (let s = 0; s < 6; s++) {
        cx += (rng() - 0.5) * 40;
        cy += rng() * 65;
        ctx.lineTo(cx, cy);
      }
      ctx.stroke();
    }
  }

  // Stopway blast pads (100 m each end of 3,200 m total canvas)
  const m2px = H / 3200.0;
  const rwyTop = 100 * m2px;
  const rwyBot = H - 100 * m2px;

  // Yellow V-chevron blast pads
  ctx.strokeStyle = isClay ? '#d7cb88' : '#deb830';
  ctx.lineWidth = 16;
  for (let d = 15; d < 92; d += 26) {
    const y0 = d * m2px;
    ctx.beginPath();
    ctx.moveTo(W * 0.12, y0); ctx.lineTo(W * 0.5, y0 + 34); ctx.lineTo(W * 0.88, y0);
    ctx.stroke();
    const y1 = H - d * m2px;
    ctx.beginPath();
    ctx.moveTo(W * 0.12, y1); ctx.lineTo(W * 0.5, y1 - 34); ctx.lineTo(W * 0.88, y1);
    ctx.stroke();
  }

  // Darkened touchdown rubber skid marks
  if (!isClay) {
    for (const startY of [rwyTop + 260 * m2px, rwyBot - 780 * m2px]) {
      const g = ctx.createLinearGradient(0, startY, 0, startY + 520 * m2px);
      g.addColorStop(0.0, 'rgba(34,33,32,0.0)');
      g.addColorStop(0.22, 'rgba(34,33,32,0.50)');
      g.addColorStop(0.78, 'rgba(34,33,32,0.44)');
      g.addColorStop(1.0, 'rgba(34,33,32,0.0)');
      ctx.fillStyle = g;
      ctx.fillRect(W * 0.25, startY, W * 0.50, 520 * m2px);
    }
    // Fine individual skid lines
    ctx.fillStyle = 'rgba(10,11,12,0.34)';
    for (let i = 0; i < 85; i++) {
      const sx = W * (0.28 + rng() * 0.44);
      const sy = rwyBot - (280 + rng() * 480) * m2px;
      ctx.fillRect(sx, sy, 3 + rng() * 5, 45 + rng() * 140);
    }
  }

  // White edge stripes
  ctx.fillStyle = isClay ? '#c9d0c4' : '#e6eaee';
  ctx.fillRect(30, rwyTop, 18, rwyBot - rwyTop);
  ctx.fillRect(W - 48, rwyTop, 18, rwyBot - rwyTop);

  // Threshold Piano Keys (12 stripes)
  const pkLen = 34 * m2px;
  for (const startY of [rwyTop + 10 * m2px, rwyBot - 10 * m2px - pkLen]) {
    for (let i = 0; i < 6; i++) {
      ctx.fillRect(88 + i * 64, startY, 36, pkLen);
      ctx.fillRect(W - 88 - 36 - i * 64, startY, 36, pkLen);
    }
  }

  // Threshold numerals "10" and "28"
  ctx.save();
  ctx.fillStyle = isClay ? '#d6ddd2' : '#eef2f6';
  ctx.font = 'bold 116px Arial, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('10', W * 0.5, rwyTop + 95 * m2px);
  ctx.translate(W * 0.5, rwyBot - 95 * m2px);
  ctx.rotate(Math.PI);
  ctx.fillText('28', 0, 0);
  ctx.restore();

  // Centerline dashes
  for (let m = 135; m < 2865; m += 50) {
    ctx.fillRect(W * 0.5 - 10, rwyTop + m * m2px, 20, 30 * m2px);
  }
  // Aiming points
  for (const ay of [rwyTop + 400 * m2px, rwyBot - 455 * m2px]) {
    ctx.fillRect(W * 0.16, ay, 144, 55 * m2px);
    ctx.fillRect(W * 0.84 - 144, ay, 144, 55 * m2px);
  }
  // TDZ bars
  for (const base of [150, 300, 600, 750]) {
    for (const ty of [rwyTop + base * m2px, rwyBot - (base + 26) * m2px]) {
      ctx.fillRect(W * 0.21, ty, 76, 26 * m2px);
      ctx.fillRect(W * 0.79 - 76, ty, 76, 26 * m2px);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = maxAniso;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createShoulderTexture(isClay = false) {
  const W = 128, H = 1024;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  ctx.fillStyle = isClay ? '#424952' : '#5f5e59';
  ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = isClay ? '#c9bc78' : '#d8b42c';
  ctx.lineWidth = 10;
  for (let y = 0; isClay && y < H; y += 96) { // real shoulders at Juanda are plain asphalt
    ctx.beginPath();
    ctx.moveTo(10, y + 6);
    ctx.lineTo(W - 10, y + 58);
    ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping; tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(1, 24);
  tex.anisotropy = maxAniso;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createApronTexture(isClay = false) {
  const W = 1024, H = 2048;
  const K = isClay ? 1 : 3; // same layout, drawn 3x sharper (about 5 cm per pixel)
  const c = document.createElement('canvas');
  c.width = W * K; c.height = H * K;
  const ctx = c.getContext('2d');
  ctx.scale(K, K);
  const rng = mulberry32(7733);

  ctx.fillStyle = isClay ? '#565d67' : '#969893';
  ctx.fillRect(0, 0, W, H);

  // Weathered 6m x 6m concrete slab expansion joint grid + crisp panel tonal variation
  const cols = 16, rows = 36;
  const cw = W / cols, ch = H / rows;
  for (let r = 0; r < rows; r++) {
    for (let col = 0; col < cols; col++) {
      if (!isClay) {
        const d = Math.floor((rng() - 0.5) * 20);
        ctx.fillStyle = `rgb(${150 + d},${151 + d},${146 + d})`;
        ctx.fillRect(col * cw, r * ch, cw, ch);
      }
      ctx.strokeStyle = isClay ? 'rgba(58,64,72,0.52)' : 'rgba(62,62,58,0.42)';
      ctx.lineWidth = isClay ? 2.6 : 1.1;
      ctx.strokeRect(col * cw, r * ch, cw, ch);
      if (!isClay) {
        ctx.strokeStyle = 'rgba(188,190,184,0.22)';
        ctx.lineWidth = 1;
        ctx.strokeRect(col * cw + 2.5, r * ch + 2.5, cw - 5, ch - 5);
      }
    }
  }
  if (!isClay) {
    // Fuel and oil drips: small soft spots instead of square patches
    for (let i = 0; i < 5200; i++) {
      ctx.fillStyle = rng() > 0.35 ? 'rgba(48,48,45,0.16)' : 'rgba(196,196,188,0.14)';
      ctx.beginPath();
      ctx.ellipse(rng() * W, rng() * H, 0.4 + rng() * rng() * 3.2, 0.4 + rng() * rng() * 2.4, rng() * 3.14, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // Apron service lanes (left X=108..116, right X=174..182 mapped into W)
  const drawServiceLane = (lx, lw) => {
    ctx.fillStyle = isClay ? '#4d545e' : '#6c706e';
    ctx.fillRect(lx, 0, lw, H);
    ctx.fillStyle = isClay ? '#cdd4cc' : '#e6eaec';
    ctx.fillRect(lx + 4, 0, 6, H);
    ctx.fillRect(lx + lw - 10, 0, 6, H);
    for (let y = 0; y < H; y += 64) {
      ctx.fillRect(lx + lw * 0.5 - 3, y, 6, 30);
    }
    // Zebra crossings near gates
    for (const zy of [420, 960, 1480]) {
      for (let sx = 12; sx < lw - 14; sx += 16) {
        ctx.fillRect(lx + sx, zy, 8, 34);
      }
    }
  };
  drawServiceLane(100, 82);
  drawServiceLane(W - 220, 82);

  // Red-and-white aircraft safety envelope boxes + yellow nose-gear lead-in lines & stand tags
  const standYs = [280, 620, 960, 1300, 1640];
  standYs.forEach((sy, idx) => {
    // Richer dark oil/tire weathering around stand centerline & main gear tracks
    if (!isClay) {
      const og = ctx.createRadialGradient(W * 0.48, sy, 18, W * 0.48, sy, 140);
      og.addColorStop(0, 'rgba(28,30,29,0.44)');
      og.addColorStop(0.55, 'rgba(38,40,38,0.22)');
      og.addColorStop(1, 'rgba(34,35,34,0.0)');
      ctx.fillStyle = og;
      ctx.fillRect(W * 0.22, sy - 140, W * 0.56, 280);
      // Dual MLG/tug tire scuff streaks
      ctx.fillStyle = 'rgba(24,25,24,0.22)';
      ctx.fillRect(W * 0.20, sy - 38, W * 0.46, 12);
      ctx.fillRect(W * 0.20, sy + 26, W * 0.46, 12);
      // Faint hydraulic oil spot under nose gear & belly
      const sp = ctx.createRadialGradient(W * 0.58, sy + 4, 2, W * 0.58, sy + 4, 28);
      sp.addColorStop(0, 'rgba(22,20,18,0.38)');
      sp.addColorStop(1, 'rgba(22,20,18,0)');
      ctx.fillStyle = sp;
      ctx.fillRect(W * 0.52, sy - 24, 60, 56);
    }
    // Red safety box around stand
    ctx.strokeStyle = isClay ? '#c99ca0' : '#d6342a';
    ctx.lineWidth = 7;
    ctx.strokeRect(218, sy - 118, W - 462, 236);
    ctx.strokeStyle = isClay ? '#dce2da' : '#f2f4f0';
    ctx.lineWidth = 3;
    ctx.strokeRect(226, sy - 110, W - 478, 220);

    // Yellow lead-in line & nose-gear stop bar
    ctx.fillStyle = isClay ? '#d7cb88' : '#e8be2c';
    ctx.fillRect(0, sy - 5, W - 310, 10);
    ctx.fillRect(W - 315, sy - 38, 10, 76);

    // Painted stand label
    ctx.fillStyle = isClay ? '#3a4048' : '#202428';
    ctx.fillRect(W - 286, sy - 26, 48, 52);
    ctx.fillStyle = isClay ? '#d7cb88' : '#f4ca36';
    ctx.font = 'bold 28px Arial, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(`A${idx + 1}`, W - 262, sy);
  });

  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = maxAniso;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createAirNavPlazaTexture(isClay = false) {
  const S = 1024;
  const c = document.createElement('canvas');
  c.width = S; c.height = S;
  const ctx = c.getContext('2d');
  const rng = mulberry32(6161);

  // World plane: 118 x 96 centered at (178, 148) -> X: [119..237], Z: [100..196]
  const wx = (x) => ((x - 119) / 118) * S;
  const wz = (z) => ((z - 100) / 96) * S;
  const sw = (w) => (w / 118) * S;
  const sh = (h) => (h / 96) * S;

  // Crisp concrete paving grid base
  ctx.fillStyle = isClay ? '#636b75' : '#b2b4ae';
  ctx.fillRect(0, 0, S, S);
  const step = 32;
  for (let y = 0; y < S; y += step) {
    for (let x = 0; x < S; x += step) {
      if (!isClay) {
        const d = Math.floor((rng() - 0.5) * 14);
        ctx.fillStyle = `rgb(${178 + d},${179 + d},${172 + d})`;
        ctx.fillRect(x, y, step, step);
      }
      ctx.strokeStyle = isClay ? 'rgba(60,68,78,0.36)' : 'rgba(92,94,88,0.36)';
      ctx.lineWidth = 1.6;
      ctx.strokeRect(x, y, step, step);
    }
  }
  if (!isClay) {
    for (let i = 0; i < 3600; i++) {
      ctx.fillStyle = rng() > 0.5 ? 'rgba(218,218,210,0.12)' : 'rgba(72,74,70,0.12)';
      ctx.fillRect(rng() * S, rng() * S, 2 + rng() * 5, 2 + rng() * 5);
    }
  }

  // Asphalt entrance driveway (Z = 169..180, X = 119..184) connecting up to roundabout & parking
  ctx.fillStyle = isClay ? '#444b54' : '#5d5c59';
  ctx.fillRect(wx(119), wz(168.5), sw(66), sh(11.5));
  // Curved apron access loop around roundabout center (164, 148)
  ctx.beginPath();
  ctx.arc(wx(164), wz(148), sw(16.5), 0, Math.PI * 2);
  ctx.fill();
  // West connector aisle to staff parking bays
  ctx.fillRect(wx(146), wz(120), sw(19), sh(55));
  // Clean driveway apron directly in front of AOB entrance
  ctx.fillRect(wx(168), wz(138), sw(14), sh(20));

  // White edge lines on entry road
  ctx.strokeStyle = isClay ? '#cfd5cd' : '#ebeff2';
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(wx(119), wz(169.4)); ctx.lineTo(wx(183), wz(169.4));
  ctx.moveTo(wx(119), wz(179.1)); ctx.lineTo(wx(183), wz(179.1));
  ctx.stroke();

  // Yellow center dashed line on entry driveway
  ctx.fillStyle = isClay ? '#d7cb88' : '#e6be2e';
  for (let x = 122; x < 164; x += 6) {
    ctx.fillRect(wx(x), wz(174.0), sw(3.0), 4);
  }
  // White zebra crosswalk at guard post entry & podium front
  ctx.fillStyle = isClay ? '#d4dad2' : '#f0f3f5';
  for (let z = 170.0; z <= 178.4; z += 1.4) {
    ctx.fillRect(wx(166.5), wz(z), sw(3.2), sh(0.75));
  }
  for (let z = 142.5; z <= 153.5; z += 1.6) {
    ctx.fillRect(wx(175.5), wz(z), sw(3.0), sh(0.85));
  }

  // Painted circular roundabout ring lane marking centered at (164, 148)
  ctx.strokeStyle = isClay ? '#d4c686' : '#e4bd32';
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.arc(wx(164), wz(148), sw(7.2), 0, Math.PI * 2);
  ctx.stroke();
  ctx.strokeStyle = isClay ? '#cfd5cd' : 'rgba(240,244,246,0.75)';
  ctx.lineWidth = 3;
  ctx.setLineDash([16, 12]);
  ctx.beginPath();
  ctx.arc(wx(164), wz(148), sw(12.2), 0, Math.PI * 2);
  ctx.stroke();
  ctx.setLineDash([]);

  // Staff parking bay markings aligned to SUVs at X=154, Z=125.5..137.5
  ctx.fillStyle = isClay ? '#444b54' : '#5d5c59';
  ctx.fillRect(wx(148.5), wz(122.0), sw(11.0), sh(19.0));
  ctx.strokeStyle = isClay ? '#d4dad2' : '#f2f4f6';
  ctx.lineWidth = 4;
  for (const bz of [123.5, 127.5, 131.5, 135.5, 139.5]) {
    ctx.beginPath();
    ctx.moveTo(wx(150.0), wz(bz));
    ctx.lineTo(wx(158.5), wz(bz));
    ctx.stroke();
  }
  ctx.beginPath();
  ctx.moveTo(wx(158.5), wz(123.5));
  ctx.lineTo(wx(158.5), wz(139.5));
  ctx.stroke();

  // Walkway & courtyard edge curbs around AOB perimeter (decorative terracotta/cream border pavers)
  ctx.fillStyle = isClay ? '#8f847c' : '#8c8a82';
  ctx.fillRect(wx(178.5), wz(120), sw(4.2), sh(56));
  ctx.strokeStyle = isClay ? '#c9c4b8' : '#e0dcd2';
  ctx.lineWidth = 4;
  ctx.strokeRect(wx(178.5), wz(120), sw(4.2), sh(56));

  // Green lawn border strips around north/south courtyard edges
  ctx.fillStyle = isClay ? '#7f9882' : '#4a6e34';
  ctx.fillRect(wx(119), wz(100), sw(118), sh(10));
  ctx.fillRect(wx(119), wz(186), sw(118), sh(10));

  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = maxAniso;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createBoulevardRoadTexture(isClay = false, label = 'DROP OFF') {
  const W = 512, H = 1024;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  const rng = mulberry32(9911);
  ctx.fillStyle = isClay ? '#444b54' : '#5d5c59';
  ctx.fillRect(0, 0, W, H);
  if (!isClay) {
    for (let i = 0; i < 4500; i++) {
      const sh = 74 + Math.floor(rng() * 40);
      ctx.fillStyle = `rgba(${sh},${sh - 1},${sh - 4},0.28)`;
      ctx.fillRect(rng() * W, rng() * H, 2 + rng() * 3, 6 + rng() * 18);
    }
  }
  // Yellow curbs
  ctx.fillStyle = isClay ? '#d4c686' : '#e0b828';
  ctx.fillRect(0, 0, 18, H);
  ctx.fillRect(W - 18, 0, 18, H);
  // White dashed lane dividers (3 lanes)
  ctx.fillStyle = isClay ? '#d2d8d0' : '#eaedf0';
  for (const lx of [W * 0.34, W * 0.66]) {
    for (let y = 0; y < H; y += 92) {
      ctx.fillRect(lx - 5, y, 10, 44);
    }
  }
  // Zebra crosswalk & painted text
  for (let x = 36; x < W - 36; x += 40) {
    ctx.fillRect(x, 220, 22, 66);
    ctx.fillRect(x, 760, 22, 66);
  }
  ctx.save();
  ctx.fillStyle = isClay ? '#cfd5cd' : 'rgba(236,240,244,0.85)';
  ctx.font = 'bold 46px Arial, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText(label, W * 0.5, 520);
  ctx.restore();

  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping; tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(1, 2);
  tex.anisotropy = maxAniso;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createParkingLotTexture(isClay = false) {
  const W = 1024, H = 2048;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  ctx.fillStyle = isClay ? '#464d56' : '#62615e';
  ctx.fillRect(0, 0, W, H);
  // 4 vertical parking bays separated by drive aisles
  const bayXs = [48, 300, 552, 804];
  ctx.strokeStyle = isClay ? '#c9d0c8' : '#e6eaee';
  ctx.lineWidth = 2;
  for (const bx of bayXs) {
    ctx.beginPath();
    ctx.moveTo(bx + 86, 40); ctx.lineTo(bx + 86, H - 40);
    ctx.stroke();
    for (let y = 40; y <= H - 40; y += 19) { // 2.7 m stalls
      ctx.beginPath();
      ctx.moveTo(bx, y); ctx.lineTo(bx + 172, y);
      ctx.stroke();
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = maxAniso;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createPromenadeTexture(isClay = false) {
  const S = 512;
  const c = document.createElement('canvas');
  c.width = S; c.height = S;
  const ctx = c.getContext('2d');
  ctx.fillStyle = isClay ? '#b8bab0' : '#c9c4ba';
  ctx.fillRect(0, 0, S, S);
  const step = 64;
  for (let y = 0; y < S; y += step) {
    for (let x = 0; x < S; x += step) {
      ctx.fillStyle = ((x + y) / step) % 2 === 0 ? 'rgba(255,255,255,0.08)' : 'rgba(60,55,48,0.08)';
      ctx.fillRect(x, y, step, step);
      ctx.strokeStyle = 'rgba(90,85,78,0.28)';
      ctx.strokeRect(x, y, step, step);
    }
  }
  // Yellow tactile guiding line
  ctx.fillStyle = isClay ? '#d7cb88' : '#e2b622';
  ctx.fillRect(S * 0.65, 0, 14, S);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping; tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(1, 26);
  tex.anisotropy = maxAniso;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Juanda's roof tiles are sun-bleached brown, not fresh orange.
function weatherRoofs(root) {
  const seen = new Set();
  root.traverse((o) => {
    if (!o.isMesh || seen.has(o.material) || !/Terracotta|Kampung_Roof/.test(o.material.name)) return;
    seen.add(o.material);
    o.material.color.multiply(new THREE.Color().setRGB(0.52, 0.74, 0.92)); // pull red down, keep green and blue
  });
}

// World-space noise tint: breaks up tiled or flat ground so it never reads as carpet.
function addMacroVariation(mat, strength, freq, tintHex, grain = 9, grainAmt = 0.30) {
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uMacroTint = { value: new THREE.Color(tintHex) };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vMacroXZ;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvMacroXZ = (modelMatrix * vec4(transformed, 1.0)).xz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec2 vMacroXZ;
        uniform vec3 uMacroTint;
        ${NOISE_GLSL}`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        float macroN = fbm2(vMacroXZ * vec2(${(freq * 1.6).toFixed(4)}, ${freq.toFixed(4)}));
        float macroF = fbm2(vMacroXZ * ${(freq * 9).toFixed(4)} + 17.0);
        diffuseColor.rgb = mix(diffuseColor.rgb, uMacroTint * (0.75 + 0.5 * macroF), smoothstep(0.42, 0.78, macroN) * ${strength.toFixed(2)});
        diffuseColor.rgb *= 0.80 + 0.40 * macroF;
        // Close-up grain, faded out before it can alias
        vec2 grainP = vMacroXZ * ${grain.toFixed(1)};
        float grainFade = 1.0 - smoothstep(0.25, 0.9, max(fwidth(grainP.x), fwidth(grainP.y)));
        diffuseColor.rgb *= 1.0 + (noise2(grainP) + noise2(grainP * 2.3 + 7.0) - 1.0) * ${grainAmt.toFixed(2)} * grainFade;`);
  };
  mat.customProgramCacheKey = () => `macro-${strength}-${freq}-${grain}-${grainAmt}`;
}

// Close-up surface detail in metres: albedo wear, roughness and relief for every large surface.
// Each layer fades out before it gets smaller than a pixel, so it cannot shimmer in motion.
const DETAIL_GLSL = /* glsl */`
  float dHash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float dNoise(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(dHash(i), dHash(i + vec2(1.0, 0.0)), f.x), mix(dHash(i + vec2(0.0, 1.0)), dHash(i + vec2(1.0, 1.0)), f.x), f.y);
  }
  float dFbm(vec2 p) { return dNoise(p) * 0.5 + dNoise(p * 2.03 + 11.3) * 0.3 + dNoise(p * 4.1 + 5.7) * 0.2; }
  float dFade(float px, float size) { return 1.0 - smoothstep(0.22, 0.55, px / size); }
  float dCrack(vec2 p, float w) { return 1.0 - smoothstep(0.0, w, abs(dFbm(p) - 0.5)); }
  // Flat coordinates on the surface: x runs level, y runs up the wall or slope (or z on the ground)
  // Painted markings are the bright or saturated texels: chip and grey them
  vec3 dWornPaint(vec3 c, vec2 p, float px) {
    float hi = max(c.r, max(c.g, c.b)), lo = min(c.r, min(c.g, c.b));
    float paint = max(smoothstep(0.42, 0.62, lo), smoothstep(0.16, 0.34, hi - lo));
    float chip = smoothstep(0.50, 0.68, dFbm(p * 3.1) * 0.55 + dFbm(p * vec2(13.0, 11.0)) * 0.45 * dFade(px, 0.08) + 0.225 * (1.0 - dFade(px, 0.08)));
    return mix(c, mix(c, vec3(0.20, 0.20, 0.19), 0.62), paint * chip);
  }
  vec2 dPlane(vec3 p, vec3 n) {
    vec3 a = abs(n);
    if (a.y > 0.985) return p.xz;
    float side = a.x > a.z ? p.z : p.x;
    return vec2(side, p.y / max(sqrt(1.0 - n.y * n.y), 0.12));
  }
`;
const DETAIL_KINDS = {
  concrete: {
    height: 'return (dNoise(p * 42.0) * 0.0016) * dFade(px, 0.024) + (dFbm(p * 9.0) * 0.004) * dFade(px, 0.11) - dCrack(p * 0.42, 0.010) * 0.005 * dFade(px, 0.05);',
    albedo: `
      float blot = dFbm(p * 0.33);
      float fine = dFbm(p * 5.0);
      col *= 0.90 + 0.20 * blot;
      col = dWornPaint(col, p, px);
      col *= 1.0 + (fine - 0.5) * 0.46 * dFade(px, 0.20);
      col *= 1.0 + (dFbm(p * 13.0 + 3.0) - 0.5) * 0.34 * dFade(px, 0.077);
      col *= 1.0 + (dNoise(p * 38.0) - 0.5) * 0.36 * dFade(px, 0.026);
      col *= 1.0 - 0.34 * dCrack(p * 0.42, 0.010) * smoothstep(0.50, 0.66, dNoise(p * 0.09 + 3.0)) * dFade(px, 0.05);
      col = mix(col, col * vec3(0.66, 0.64, 0.61), smoothstep(0.64, 0.80, dFbm(p * 0.85 + 40.0)) * 0.55);
      rough = 0.10 * (fine - 0.5);`,
  },
  asphalt: {
    height: 'return (dNoise(p * 55.0) * 0.0030) * dFade(px, 0.018) + (dNoise(p * 17.0) * 0.003) * dFade(px, 0.06) - dCrack(p * 0.30, 0.009) * 0.006 * dFade(px, 0.05);',
    albedo: `
      float stone = dHash(floor(p * 52.0));
      col *= 0.88 + 0.24 * dFbm(p * vec2(0.55, 0.09));
      col = dWornPaint(col, p, px);
      col *= 1.0 + (dFbm(p * 6.0) - 0.5) * 0.50 * dFade(px, 0.16);
      col *= 1.0 + (dNoise(p * 21.0) - 0.5) * 0.40 * dFade(px, 0.048);
      col += col * (smoothstep(0.90, 1.0, stone) * 0.75 - smoothstep(0.20, 0.0, stone) * 0.30) * dFade(px, 0.019);
      col *= 1.0 - 0.45 * dCrack(p * 0.30, 0.009) * smoothstep(0.48, 0.62, dNoise(p * 0.07 + 9.0)) * dFade(px, 0.05);
      rough = 0.08 * (dNoise(p * 3.0) - 0.5);`,
  },
  wall: {
    height: 'return (dFbm(p * 14.0) * 0.004) * dFade(px, 0.07) + (dNoise(p * 60.0) * 0.0012) * dFade(px, 0.017);',
    albedo: `
      float run = dNoise(vec2(p.x * 2.6, p.y * 0.16)) * 0.6 + dNoise(vec2(p.x * 7.0, p.y * 0.30) + 9.0) * 0.4 * dFade(px, 0.14) + 0.2 * (1.0 - dFade(px, 0.14));
      float vert = 1.0 - smoothstep(0.35, 0.75, abs(n.y));
      col *= 0.93 + 0.14 * dFbm(p * 0.45);
      col = mix(col, col * vec3(0.60, 0.58, 0.53), smoothstep(0.54, 0.84, run) * 0.62 * vert);
      col = mix(col, col * vec3(0.62, 0.57, 0.50), (1.0 - smoothstep(0.0, 1.6, w.y + dNoise(p * 1.4) * 0.8)) * 0.55 * vert);
      col *= 1.0 + (dFbm(p * 9.0) - 0.5) * 0.16 * dFade(px, 0.11);
      rough = 0.12 * (run - 0.5);`,
  },
  roof: {
    // Overlapping tiles: 0.42 m courses, 0.34 m wide, every other course shifted by half a tile
    height: `
      float row = floor(p.y / 0.42);
      float fx = fract(p.x / 0.34 + mod(row, 2.0) * 0.5), fy = fract(p.y / 0.42);
      return ((1.0 - fy) * 0.045 + sin(fx * 3.14159) * 0.030) * dFade(px, 0.36);`,
    albedo: `
      float row = floor(p.y / 0.42);
      float tx = p.x / 0.34 + mod(row, 2.0) * 0.5;
      float fy = fract(p.y / 0.42), fx = fract(tx);
      float near = dFade(px, 0.42);
      col = mix(col, vec3(dot(col, vec3(0.45, 0.40, 0.15))) * vec3(1.42, 0.80, 0.56), 0.55);
      col *= 1.0 + (dHash(vec2(floor(tx), row)) - 0.5) * 0.50 * near;
      col *= 1.0 - 0.50 * smoothstep(0.74, 1.0, fy) * near;
      col *= 1.0 - 0.28 * smoothstep(0.36, 0.5, abs(fx - 0.5)) * dFade(px, 0.30);
      col *= 0.80 + 0.40 * dFbm(p * vec2(0.30, 0.12));
      col = mix(col, vec3(0.055, 0.058, 0.040), smoothstep(0.56, 0.80, dFbm(p * vec2(0.55, 0.16) + 21.0)) * 0.42);
      rough = 0.10;`,
  },
  paint: {
    local: true,
    height: 'return 0.0;',
    albedo: `
      float dust = dFbm(p * 2.2);
      col = mix(col, col * 0.55 + vec3(0.10, 0.085, 0.065), (1.0 - smoothstep(0.25, 1.15, w.y + (dust - 0.5) * 0.7)) * 0.60);
      col *= 0.90 + 0.20 * dust;
      col = mix(col, col * vec3(0.70, 0.67, 0.62), smoothstep(0.60, 0.85, dNoise(vec2(p.x * 7.0, p.y * 0.9))) * 0.30 * dFade(px, 0.14));
      rough = 0.30 * (dust - 0.30);`,
  },
};

function addSurfaceDetail(mat, kind) {
  if (mat.userData.detailDone) return;
  mat.userData.detailDone = true;
  const k = DETAIL_KINDS[kind];
  const prevCompile = mat.onBeforeCompile, prevKey = mat.customProgramCacheKey.bind(mat);
  const keyBase = prevKey();
  mat.onBeforeCompile = (shader, r) => {
    prevCompile.call(mat, shader, r);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vDetP;\nvarying vec3 vDetN;')
      .replace('#include <begin_vertex>', k.local
        ? '#include <begin_vertex>\nvDetP = position; vDetN = normal;'
        : `#include <begin_vertex>
          mat4 detM = modelMatrix;
          #ifdef USE_INSTANCING
            detM = modelMatrix * instanceMatrix;
          #endif
          vDetP = (detM * vec4(transformed, 1.0)).xyz; vDetN = mat3(detM) * normal;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vDetP;
        varying vec3 vDetN;
        ${DETAIL_GLSL}
        float detRough = 0.0;
        float detHeight(vec2 p, float px) { ${k.height} }
        void detAlbedo(inout vec3 col, inout float rough, vec2 p, vec3 w, vec3 n, float px) { ${k.albedo} }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        vec3 detN = normalize(vDetN);
        vec2 detP = dPlane(vDetP, detN);
        vec2 detDx = dFdx(detP), detDy = dFdy(detP);
        float detPx = max(length(detDx), length(detDy));
        detAlbedo(diffuseColor.rgb, detRough, detP, vDetP, detN, detPx);`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = clamp(roughnessFactor + detRough, 0.04, 1.0);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        {
          float h0 = detHeight(detP, detPx);
          vec2 dH = vec2(detHeight(detP + detDx, detPx) - h0, detHeight(detP + detDy, detPx) - h0);
          vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition);
          vec3 r1 = cross(sy, normal), r2 = cross(normal, sx);
          float det = dot(sx, r1) * faceDirection;
          vec3 g = sign(det) * (dH.x * r1 + dH.y * r2);
          normal = normalize(abs(det) * normal - g);
        }`);
  };
  mat.customProgramCacheKey = () => `${keyBase}|detail-${kind}`;
  mat.needsUpdate = true;
}

// Runs once on the finished real scene. Ground materials carry userData.detail; models go by name.
function detailRealScene(root) {
  const rules = [
    [/Ridge/, null],
    [/Terracotta|Kampung_Roof/, 'roof'],
    [/Concrete_(Cream|Trim|Dark|Seam)|Stucco|Precast|Core_Wall|Ops_Concrete|BlueGrey_Concrete|Kampung_Wall|Masjid_Arch|Marble|Plinth|T2_Roof_Silver|Cargo_Metal|T1_Garbarata_White|Mat_Steel_White/, 'wall'],
    [/^Paint_|^Curtain$|Mat_(White_Paint|MPV_Silver|SUV_Dark|Taxi_Blue|GSE_Yellow|Hatch_White|Fuel_Tank|Red_Paint)$/, 'paint'],
  ];
  const count = {};
  root.traverse((o) => {
    if (!o.isMesh) return;
    for (const m of Array.isArray(o.material) ? o.material : [o.material]) {
      if (!m.isMeshStandardMaterial || m.transparent || m.userData.detailDone) continue;
      const rule = rules.find(([re]) => re.test(m.name));
      const kind = m.userData.detail || (rule && rule[1]);
      if (kind) { addSurfaceDetail(m, kind); count[kind] = (count[kind] || 0) + 1; }
    }
  });
  window.__detailCount = count;
}

function createGrassTexture() {
  const S = 1024;
  const c = document.createElement('canvas');
  c.width = S; c.height = S;
  const ctx = c.getContext('2d');
  const rng = mulberry32(1212);
  // Natural mottled Surabaya tropical airfield grass with subtle mowing bands & fine blades!
  ctx.fillStyle = '#5c6843';
  ctx.fillRect(0, 0, S, S);
  // Very subtle lawn mowing bands
  for (let bx = 0; bx < S; bx += 128) {
    ctx.fillStyle = ((bx / 128) % 2 === 0) ? 'rgba(116,144,68,0.08)' : 'rgba(34,54,22,0.08)';
    ctx.fillRect(bx, 0, 128, S);
  }
  for (let i = 0; i < 650; i++) {
    const x = rng() * S, y = rng() * S, r = 18 + rng() * 64;
    const pal = ['rgba(94,122,52,0.14)', 'rgba(58,84,34,0.16)', 'rgba(118,120,56,0.11)', 'rgba(72,102,42,0.15)'];
    ctx.fillStyle = pal[Math.floor(rng() * pal.length)];
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
  }
  // Fine high-frequency grass blade grain (1-2px strokes -> zero blocky pixels!)
  for (let i = 0; i < 38000; i++) {
    const gx = rng() * S, gy = rng() * S;
    ctx.fillStyle = rng() > 0.44 ? 'rgba(132,146,88,0.26)' : 'rgba(46,56,34,0.28)';
    ctx.fillRect(gx, gy, 1.4, 2.5 + rng() * 3.5);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping; tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(220, 220);
  tex.anisotropy = maxAniso;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createSawahTexture(variant) {
  const S = 512;
  const c = document.createElement('canvas');
  c.width = S; c.height = S;
  const ctx = c.getContext('2d');
  const rng = mulberry32(8100 + variant * 111);

  if (variant === 0) {
    // Flooded newly-planted paddy: rich olive-teal shallow water + crisp tender green rice seedling rows!
    ctx.fillStyle = '#25423a';
    ctx.fillRect(0, 0, S, S);
    const wg = ctx.createLinearGradient(0, 0, S, S);
    wg.addColorStop(0.0, 'rgba(72,118,128,0.28)');
    wg.addColorStop(0.5, 'rgba(34,64,50,0.16)');
    wg.addColorStop(1.0, 'rgba(92,134,126,0.24)');
    ctx.fillStyle = wg;
    ctx.fillRect(0, 0, S, S);
    for (let x = 0; x < S; x += 14) {
      ctx.fillStyle = 'rgba(84,148,46,0.72)';
      ctx.fillRect(x, 0, 4, S);
      for (let y = 0; y < S; y += 10) {
        if (rng() > 0.10) {
          ctx.fillStyle = rng() > 0.5 ? 'rgba(116,184,54,0.95)' : 'rgba(78,142,40,0.90)';
          ctx.fillRect(x + (rng() - 0.5) * 1.5, y, 3, 6);
        }
      }
      ctx.fillStyle = 'rgba(128,176,194,0.20)';
      ctx.fillRect(x + 7, 0, 4, S);
    }
  } else if (variant === 1) {
    // Lush emerald paddy (dense parallel East Java rice rows)
    ctx.fillStyle = '#4b8028';
    ctx.fillRect(0, 0, S, S);
    for (let x = 0; x < S; x += 10) {
      ctx.fillStyle = rng() > 0.5 ? 'rgba(104,158,44,0.55)' : 'rgba(56,98,28,0.48)';
      ctx.fillRect(x, 0, 6, S);
    }
  } else if (variant === 2) {
    // Golden maturing paddy
    ctx.fillStyle = '#9e8e2e';
    ctx.fillRect(0, 0, S, S);
    for (let x = 0; x < S; x += 10) {
      ctx.fillStyle = rng() > 0.5 ? 'rgba(196,174,64,0.52)' : 'rgba(128,112,34,0.45)';
      ctx.fillRect(x, 0, 6, S);
    }
  } else {
    // Plowed dark tropical earth
    ctx.fillStyle = '#4e4234';
    ctx.fillRect(0, 0, S, S);
    for (let x = 0; x < S; x += 12) {
      ctx.fillStyle = rng() > 0.5 ? 'rgba(92,74,56,0.5)' : 'rgba(56,44,32,0.5)';
      ctx.fillRect(x, 0, 6, S);
    }
  }
  for (let i = 0; i < 600; i++) {
    ctx.fillStyle = rng() > 0.5 ? 'rgba(255,255,255,0.04)' : 'rgba(0,0,0,0.06)';
    ctx.fillRect(rng() * S, rng() * S, 10 + rng() * 28, 10 + rng() * 28);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping; tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 2);
  tex.anisotropy = maxAniso;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createTropicalBoughTexture(variant = 0) {
  const S = 256;
  const c = document.createElement('canvas');
  c.width = S; c.height = S;
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, S, S);
  const rng = mulberry32(9001 + variant * 137);
  ctx.strokeStyle = 'rgba(46, 36, 26, 0.85)';
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(S * 0.5, S * 0.96);
  ctx.quadraticCurveTo(S * 0.48, S * 0.52, S * 0.51, S * 0.14);
  ctx.stroke();

  const pals = [
    ['#1d3d18', '#2a5620', '#3a6f28', '#4d8734', '#2c5b22'],
    ['#21421b', '#2e5922', '#41762c', '#588e38', '#336124'],
    ['#193616', '#264b1d', '#346425', '#467d30', '#2b5420'],
  ];
  const pal = pals[variant % pals.length];
  for (let i = 0; i < 185; i++) {
    const t = Math.pow(rng(), 0.72);
    const y = S * (0.08 + t * 0.84);
    const spread = S * (0.14 + 0.34 * Math.sin(t * Math.PI * 0.92));
    const x = S * 0.5 + (rng() - 0.5) * 2 * spread;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate((x - S * 0.5) * 0.015 + (rng() - 0.5) * 1.1);
    ctx.fillStyle = pal[Math.floor(rng() * pal.length)];
    ctx.beginPath();
    ctx.ellipse(0, 0, 10 + rng() * 19, 5 + rng() * 11, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createPalmFrondTexture() {
  const W = 256, H = 256;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, W, H);
  // Central rib
  ctx.strokeStyle = '#3b6424';
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(W * 0.5, H * 0.98);
  ctx.lineTo(W * 0.5, H * 0.04);
  ctx.stroke();
  // Pinnate leaflets fanning outward
  const rng = mulberry32(3030);
  for (let y = H * 0.92; y > H * 0.06; y -= 11) {
    const t = 1.0 - (y / H);
    const len = Math.sin(t * Math.PI * 0.96) * 108 + 14;
    for (const s of [-1, 1]) {
      ctx.strokeStyle = rng() > 0.45 ? '#356a22' : '#4a842e';
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(W * 0.5, y);
      ctx.quadraticCurveTo(W * 0.5 + s * len * 0.55, y - 10, W * 0.5 + s * len, y - 22 - t * 6);
      ctx.stroke();
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createBarkTexture() {
  const W = 64, H = 128;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  const rng = mulberry32(3131);
  ctx.fillStyle = '#3d3024';
  ctx.fillRect(0, 0, W, H);
  for (let i = 0; i < 65; i++) {
    const sh = 38 + Math.floor(rng() * 34);
    ctx.fillStyle = `rgb(${sh + 14},${sh + 4},${sh - 6})`;
    ctx.fillRect(rng() * W, rng() * H, 2 + rng() * 4, 14 + rng() * 34);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping; tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createMorningEnvTexture() {
  const W = 1024, H = 512;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  const rng = mulberry32(9090);
  const grad = ctx.createLinearGradient(0, 0, 0, H);
  grad.addColorStop(0.00, '#7f98b4');
  grad.addColorStop(0.20, '#a3b4c4');
  grad.addColorStop(0.42, '#d3d6d6');
  grad.addColorStop(0.50, '#c6ced3');
  grad.addColorStop(0.55, '#77795f');
  grad.addColorStop(1.00, '#4a4c3e');
  ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);
  for (let i = 0; i < 36; i++) {
    const x = rng() * W, y = H * (0.14 + rng() * 0.28);
    const rx = 38 + rng() * 98, ry = 12 + rng() * 26;
    const g = ctx.createRadialGradient(x, y, 4, x, y, rx);
    g.addColorStop(0, 'rgba(255,244,224,0.78)'); g.addColorStop(1, 'rgba(255,235,205,0)');
    ctx.fillStyle = g;
    ctx.save(); ctx.translate(x, y); ctx.scale(1, ry / rx);
    ctx.beginPath(); ctx.arc(0, 0, rx, 0, Math.PI * 2); ctx.fill(); ctx.restore();
  }
  const sx = W * 0.68, sy = H * 0.40;
  const sg = ctx.createRadialGradient(sx, sy, 4, sx, sy, 150);
  sg.addColorStop(0, 'rgba(255,248,214,0.98)'); sg.addColorStop(0.28, 'rgba(255,212,148,0.56)'); sg.addColorStop(1, 'rgba(255,200,130,0)');
  ctx.fillStyle = sg; ctx.beginPath(); ctx.arc(sx, sy, 150, 0, Math.PI * 2); ctx.fill();
  const tex = new THREE.CanvasTexture(c);
  tex.mapping = THREE.EquirectangularReflectionMapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createFlareTexture() {
  const S = 256;
  const c = document.createElement('canvas');
  c.width = S; c.height = S;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(S / 2, S / 2, 2, S / 2, S / 2, S / 2);
  g.addColorStop(0.0, 'rgba(255,252,238,1.0)');
  g.addColorStop(0.14, 'rgba(255,238,195,0.78)');
  g.addColorStop(0.38, 'rgba(255,214,148,0.22)');
  g.addColorStop(1.0, 'rgba(255,200,120,0.0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, S, S);
  // Subtle anamorphic horizontal streak
  const sg = ctx.createLinearGradient(0, S / 2, S, S / 2);
  sg.addColorStop(0.0, 'rgba(255,235,190,0)');
  sg.addColorStop(0.5, 'rgba(255,248,220,0.55)');
  sg.addColorStop(1.0, 'rgba(255,235,190,0)');
  ctx.fillStyle = sg;
  ctx.fillRect(0, S / 2 - 4, S, 8);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createAirNavFlagTexture() {
  const W = 512, H = 320;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  const grad = ctx.createLinearGradient(0, 0, W, H);
  grad.addColorStop(0, '#0068b8');
  grad.addColorStop(1, '#004c92');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, W, H);
  // Subtle white border & radar arc emblem
  ctx.strokeStyle = 'rgba(255,255,255,0.88)';
  ctx.lineWidth = 8;
  ctx.strokeRect(18, 18, W - 36, H - 36);
  ctx.beginPath();
  ctx.arc(W * 0.5, H * 0.40, 56, 0, Math.PI * 2);
  ctx.strokeStyle = '#ffffff';
  ctx.lineWidth = 10;
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(W * 0.5, H * 0.40, 34, Math.PI * 1.15, Math.PI * 1.92);
  ctx.strokeStyle = '#7ad4ff';
  ctx.lineWidth = 8;
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(W * 0.42, H * 0.46);
  ctx.quadraticCurveTo(W * 0.50, H * 0.30, W * 0.62, H * 0.34);
  ctx.strokeStyle = '#ffffff';
  ctx.lineWidth = 8;
  ctx.stroke();
  ctx.fillStyle = '#ffffff';
  ctx.font = 'bold 54px Arial, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('AirNav', W * 0.5, H * 0.72);
  ctx.font = 'bold 20px Arial, sans-serif';
  ctx.fillStyle = '#bfe8ff';
  ctx.fillText('INDONESIA', W * 0.5, H * 0.85);
  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = maxAniso;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createMerahPutihTexture() {
  const W = 256, H = 160;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#d41b24';
  ctx.fillRect(0, 0, W, H * 0.5);
  ctx.fillStyle = '#f5f6f8';
  ctx.fillRect(0, H * 0.5, W, H * 0.5);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createShadowBlobTexture() {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 256;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(128, 128, 18, 128, 128, 122);
  g.addColorStop(0.0, 'rgba(0,0,0,0.48)'); g.addColorStop(0.55, 'rgba(0,0,0,0.22)'); g.addColorStop(1.0, 'rgba(0,0,0,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 256, 256);
  return new THREE.CanvasTexture(c);
}

function createParkedAirlineTexture(bodyHex, bellyHex, stripeHex, tailHex) {
  const W = 512, H = 512;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  ctx.fillStyle = bodyHex; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = bellyHex; ctx.fillRect(0, H * 0.65, W, H * 0.35);
  ctx.fillStyle = stripeHex; ctx.fillRect(0, H * 0.56, W, H * 0.08);
  ctx.fillStyle = tailHex; ctx.fillRect(0, 0, W, H * 0.16);
  // Subtle passenger window row
  ctx.fillStyle = '#1b2836';
  for (let x = 20; x < W - 20; x += 18) ctx.fillRect(x, H * 0.44, 7, 11);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// ============================================================================
// BUILD SCENE A (CLAY) & SCENE B (BRIGHT MORNING REAL WITH REAL SHADOWS)
// ============================================================================
const clayScene = new THREE.Scene();
clayScene.background = new THREE.Color('#424a54');
clayScene.fog = new THREE.Fog('#424a54', 420, 1550);
clayScene.add(new THREE.HemisphereLight('#f2f6ff', '#58606c', 1.38));
const clayKey = new THREE.DirectionalLight('#fff6ea', 1.45);
clayKey.position.set(220, 340, -180);
clayScene.add(clayKey);
const clayFill = new THREE.DirectionalLight('#c4d8f4', 0.65);
clayFill.position.set(-220, 140, 260);
clayScene.add(clayFill);

const realScene = new THREE.Scene();
// Humid Surabaya haze: must equal the sky horizon colour so distance melts into sky
const HAZE = new THREE.Color().setRGB(0.50, 0.56, 0.61);
realScene.fog = new THREE.FogExp2(HAZE, 0.00052);

const pmrem = new THREE.PMREMGenerator(renderer);
pmrem.compileEquirectangularShader();
const rawEnv = createMorningEnvTexture();
realScene.environment = pmrem.fromEquirectangular(rawEnv).texture;
rawEnv.dispose();

// Golden Morning Surabaya (06:30 WIB, ~19° elevation)
const sunDir = new THREE.Vector3(-0.74, 0.33, 0.58).normalize();

const skyDome = new THREE.Mesh(
  new THREE.SphereGeometry(3700, 32, 20),
  new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: {
      uSunDir: { value: new THREE.Vector3(0.55, 0.28, -0.79).normalize() },
      uHaze: { value: HAZE },
      uTime: { value: 0 },
    },
    vertexShader: `varying vec3 vDir; void main(){ vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */`
      uniform vec3 uSunDir;
      uniform vec3 uHaze;
      uniform float uTime;
      varying vec3 vDir;
      ${NOISE_GLSL}
      void main() {
        vec3 d = normalize(vDir);
        float h = max(d.y, 0.0);
        vec3 col = mix(uHaze, vec3(0.23, 0.38, 0.57), smoothstep(0.02, 0.40, h));
        col = mix(col, vec3(0.12, 0.25, 0.46), smoothstep(0.35, 1.0, h));
        float s = max(dot(d, uSunDir), 0.0);
        // Layered stratus deck projected on a plane, thinning toward the horizon haze
        vec2 cp = d.xz / (h + 0.16) * 1.25 + vec2(uTime * 0.004, 0.0);
        float n = fbm2(cp + 0.55 * vec2(fbm2(cp * 1.7 + 3.1), fbm2(cp * 1.7 + 9.4)));
        float cover = smoothstep(0.42, 0.62, n) * smoothstep(0.015, 0.16, h);
        float lit = fbm2(cp * 2.3 + 5.0 + uSunDir.xz * 0.12);
        vec3 cloud = mix(vec3(0.34, 0.39, 0.45), vec3(0.86, 0.84, 0.80), smoothstep(0.30, 0.62, lit));
        cloud += vec3(0.42, 0.28, 0.15) * pow(s, 8.0);
        col = mix(col, cloud, cover * 0.88);
        col += vec3(0.62, 0.42, 0.24) * pow(s, 6.0) * 0.30;
        col += vec3(1.38, 1.08, 0.72) * pow(s, 140.0) * 0.50;
        col += vec3(2.2, 1.9, 1.45) * smoothstep(0.9985, 0.9996, s) * (1.0 - cover * 0.6);
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  })
);
realScene.add(skyDome);

realScene.add(new THREE.HemisphereLight('#d6e0e8', '#6d6a58', 0.85));
const sunLight = new THREE.DirectionalLight('#ffecd2', 2.2);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.near = 20;
sunLight.shadow.camera.far = 760;
const SBOUNDS = 145;
sunLight.shadow.camera.left = -SBOUNDS;
sunLight.shadow.camera.right = SBOUNDS;
sunLight.shadow.camera.top = SBOUNDS;
sunLight.shadow.camera.bottom = -SBOUNDS;
sunLight.shadow.bias = -0.00035;
sunLight.shadow.normalBias = 0.045;
sunLight.position.copy(sunDir).multiplyScalar(280);
realScene.add(sunLight);
realScene.add(sunLight.target);

const rimFill = new THREE.DirectionalLight('#dbe4ec', 0.5);
rimFill.position.set(260, 180, -240);
realScene.add(rimFill);

// Mount Penanggungan & Arjuno-Welirang Volcanic Silhouette Ring (East Java)
const mtnGeo = new THREE.CylinderGeometry(2350, 2350, 260, 128, 1, true);
const mPos = mtnGeo.attributes.position;
for (let i = 0; i < mPos.count; i++) {
  const y = mPos.getY(i);
  if (y > 0) {
    const ang = Math.atan2(mPos.getZ(i), mPos.getX(i));
    const penanggungan = 0.68 * Math.exp(-Math.pow(((ang + 0.56) * 5.4), 2));       // iconic symmetric cone (Shot 6b & 11)
    const arjuno       = 0.86 * Math.exp(-Math.pow(((ang + 1.24) * 3.6), 2));       // towering Arjuno massif (Shot 11)
    const welirang     = 0.62 * Math.exp(-Math.pow(((ang + 1.50) * 4.4), 2));       // twin Welirang ridge
    const eastRidge    = 0.54 * Math.exp(-Math.pow(((ang - 2.30) * 2.8), 2));
    const westRidge    = 0.44 * Math.exp(-Math.pow(((ang + 2.60) * 3.2), 2));
    const noise = 0.08 * Math.sin(ang * 9.0) + 0.05 * Math.cos(ang * 19.0) + 0.025 * Math.sin(ang * 33.0);
    const ridge = Math.max(0.0, 0.14 + penanggungan + arjuno + welirang + eastRidge + westRidge + noise);
    mPos.setY(i, ridge * 230);
  } else {
    mPos.setY(i, -12);
  }
}
mtnGeo.computeVertexNormals();
realScene.add(new THREE.Mesh(mtnGeo, new THREE.MeshBasicMaterial({ color: '#8fa3b5', side: THREE.BackSide, transparent: true, opacity: 0.34, fog: false })));

// ============================================================================
// BUILD AIRFIELD, LANDSIDE BOULEVARD, PARKING, SAWAH, TAMBAK & FOLIAGE
// ============================================================================
const dummy = new THREE.Object3D();

function setShadowFlags(obj, cast = true, receive = true) {
  obj.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = cast;
    o.receiveShadow = receive;
  });
}

function addPlane(scene, w, l, x, y, z, mat, receiveShadow = true) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, l), mat);
  m.rotation.x = -Math.PI / 2;
  m.position.set(x, y, z);
  m.receiveShadow = receiveShadow;
  scene.add(m);
  return m;
}

function buildTropicalFoliage(scene, isClay, sawahBounds = null) {
  const rngT = mulberry32(6060);
  const treeSpots = [];
  const palmSpots = [];
  const bushSpots = [];

  // Keep village footprints clear inside departure corridor
  const inKampung = (x, z) => (
    (Math.hypot(x - 140, z + 680) < 52) ||
    (Math.hypot(x + 190, z + 820) < 48)
  );

  // Perimeter tree belts along both sides of airport & kampung edges (skipping departure sawah plots!)
  for (let i = 0; i < 360; i++) {
    const side = i % 2 === 0 ? 1 : -1;
    const x = side > 0 ? 392 + rngT() * 340 : -(275 + rngT() * 360);
    const z = -1150 + rngT() * 2150;
    if (side > 0 && x < 430 && z > 220 && z < 560) continue; // keep T1 parking clear
    if (side > 0 && x < 420 && z > 720 && z < 980) continue; // keep pond clear
    if (z < -390) continue; // departure sawah uses strictly bund-edge trees!
    if (inKampung(x, z)) continue;
    treeSpots.push([x, z, 0.85 + rngT() * 0.95]);
  }
  // Trees near ATC/Masjid/Grha Satu & T1 approach
  for (let i = 0; i < 65; i++) {
    const x = 235 + rngT() * 145;
    const z = 40 + rngT() * 195;
    if (Math.hypot(x - 192, z - 148) < 38) continue;
    if (Math.hypot(x - 310, z - 145) < 34) continue;
    if (Math.hypot(x - 252, z - 198) < 28) continue;
    treeSpots.push([x, z, 0.72 + rngT() * 0.65]);
  }
  // Departure corridor trees & coconut palms STRICTLY along sawah bund edges (pematang) & kampung edges!
  if (sawahBounds) {
    for (const sp of sawahBounds.bundTreeSpots) treeSpots.push(sp);
    for (const sp of sawahBounds.bundPalmSpots) palmSpots.push(sp);
  }
  // Dense palms & tropical shade trees framing both Kampung Sedati clusters
  for (const [kx, kz, rad] of [[140, -680, 48], [-190, -820, 44]]) {
    for (let i = 0; i < 18; i++) {
      const a = (i / 18) * Math.PI * 2 + (rngT() - 0.5) * 0.2;
      const rr = rad + rngT() * 10;
      const tx = kx + Math.cos(a) * rr, tz = kz + Math.sin(a) * rr;
      if (i % 2 === 0) treeSpots.push([tx, tz, 0.85 + rngT() * 0.55]);
      else palmSpots.push([tx, tz, 0.95 + rngT() * 0.35]);
    }
  }

  // Royal & Coconut Palms: T1 raised median (world_X = 263), parking islands & Masjid
  for (let z = 252; z <= 528; z += 16) palmSpots.push([263, z, 0.90 + rngT() * 0.22]);
  for (let z = 265; z <= 515; z += 40) {
    palmSpots.push([312, z, 0.85 + rngT() * 0.25]);
    palmSpots.push([352, z, 0.85 + rngT() * 0.25]);
  }
  for (let i = 0; i < 32; i++) {
    const a = (i / 32) * Math.PI * 2;
    palmSpots.push([310 + Math.cos(a) * (30 + rngT() * 14), 145 + Math.sin(a) * (30 + rngT() * 14), 0.95 + rngT() * 0.25]);
  }
  for (let i = 0; i < 65; i++) {
    const side = i % 2 === 0 ? 1 : -1;
    const x = side * (310 + rngT() * 520);
    const z = -340 + rngT() * 1150;
    if (side > 0 && x < 410 && z > 210 && z < 570) continue;
    if (side > 0 && x < 245 && z > 95 && z < 200) continue; // keep AirNav plaza clear
    palmSpots.push([x, z, 0.92 + rngT() * 0.40]);
  }

  // Low organic tropical hedges along T1 median & ATC lawn (NOT smooth half-spheres!)
  for (let z = 248; z <= 532; z += 4.2) bushSpots.push([263.2 + (rngT() - 0.5) * 2.2, z + (rngT() - 0.5) * 1.4, 0.72 + rngT() * 0.55]);
  for (let z = 115; z <= 185; z += 5.5) bushSpots.push([232 + rngT() * 5, z, 0.75 + rngT() * 0.45]);

  if (isClay) {
    const clayPal = ['#8da893', '#ba929c', '#a79cb9', '#d9ccb1', '#9cc4b4', '#c5bd8f'];
    const tTrunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.32, 0.52, 6.2, 5), new THREE.MeshStandardMaterial({ color: '#a1908c', roughness: 0.9, flatShading: true }), treeSpots.length);
    const tCrown = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(4.6, 1), new THREE.MeshStandardMaterial({ roughness: 0.84, flatShading: true }), treeSpots.length);
    const col = new THREE.Color();
    treeSpots.forEach(([x, z, sc], i) => {
      dummy.position.set(x, 3.1 * sc, z); dummy.rotation.set(0, rngT() * 6, 0); dummy.scale.set(sc, sc, sc); dummy.updateMatrix();
      tTrunk.setMatrixAt(i, dummy.matrix);
      dummy.position.set(x, 7.6 * sc, z); dummy.scale.set(sc * 1.15, sc * 0.9, sc * 1.15); dummy.updateMatrix();
      tCrown.setMatrixAt(i, dummy.matrix);
      tCrown.setColorAt(i, col.set(clayPal[i % clayPal.length]));
    });
    scene.add(tTrunk, tCrown);

    const pTrunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.18, 0.30, 9.8, 5), new THREE.MeshStandardMaterial({ color: '#a69c92', roughness: 0.9 }), palmSpots.length);
    const pTop = new THREE.InstancedMesh(new THREE.ConeGeometry(3.2, 2.2, 6), new THREE.MeshStandardMaterial({ color: '#8da893', roughness: 0.84, flatShading: true }), palmSpots.length);
    palmSpots.forEach(([x, z, sc], i) => {
      dummy.position.set(x, 4.9 * sc, z); dummy.rotation.set(0, rngT() * 6, 0); dummy.scale.set(sc, sc, sc); dummy.updateMatrix();
      pTrunk.setMatrixAt(i, dummy.matrix);
      dummy.position.set(x, 9.8 * sc, z); dummy.rotation.set(Math.PI, rngT() * 6, 0); dummy.updateMatrix();
      pTop.setMatrixAt(i, dummy.matrix);
    });
    scene.add(pTrunk, pTop);
    return;
  }

  // REAL SCENE: Alpha-feathered Tropical Shade Trees (bark trunk + 5 crossed feathered bough cards!)
  const barkTex = createBarkTexture();
  const trunkMat = new THREE.MeshStandardMaterial({ map: barkTex, roughness: 0.92 });
  const tTrunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.28, 0.50, 6.2, 7), trunkMat, treeSpots.length);
  tTrunk.castShadow = true; tTrunk.receiveShadow = true;

  const boughMats = [0, 1, 2].map((v) => new THREE.MeshStandardMaterial({
    map: createTropicalBoughTexture(v),
    alphaTest: 0.42,
    side: THREE.DoubleSide,
    roughness: 0.82,
    metalness: 0.0,
  }));
  const cardGeo = new THREE.PlaneGeometry(7.2, 6.4);
  const cardsPerTree = 5;
  const totalCards = treeSpots.length * cardsPerTree;
  const cardMesh = new THREE.InstancedMesh(cardGeo, boughMats[0], totalCards);
  cardMesh.castShadow = true; cardMesh.receiveShadow = true;
  const leafTint = new THREE.Color();
  let ci = 0;
  treeSpots.forEach(([x, z, sc], i) => {
    const ry = rngT() * Math.PI * 2;
    dummy.position.set(x, 3.1 * sc, z); dummy.rotation.set(0, ry, 0); dummy.scale.set(sc, sc, sc); dummy.updateMatrix();
    tTrunk.setMatrixAt(i, dummy.matrix);
    for (let k = 0; k < cardsPerTree; k++) {
      const a = ry + (k / cardsPerTree) * Math.PI * 2;
      const tilt = k === 4 ? 1.15 : 0.48 + rngT() * 0.28;
      dummy.position.set(x + Math.cos(a) * 1.4 * sc, (6.2 + (k === 4 ? 2.1 : rngT() * 1.4)) * sc, z + Math.sin(a) * 1.4 * sc);
      dummy.rotation.set(tilt * Math.sin(a), a + Math.PI * 0.5, tilt * Math.cos(a));
      dummy.scale.set(sc * (0.95 + rngT() * 0.35), sc * (0.9 + rngT() * 0.28), sc);
      dummy.updateMatrix();
      cardMesh.setMatrixAt(ci, dummy.matrix);
      const hue = 0.26 + (rngT() - 0.5) * 0.05;
      const sat = 0.20 + rngT() * 0.12;
      const lit = 0.46 + rngT() * 0.22;
      cardMesh.setColorAt(ci, leafTint.setHSL(hue, sat, lit));
      ci++;
    }
  });
  scene.add(tTrunk, cardMesh);

  // Coconut / Royal Palms (curved trunk + 12 arching feathered pinnate fronds in 2 tiers!)
  const pTrunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.16, 0.28, 10.2, 7), trunkMat, palmSpots.length);
  pTrunk.castShadow = true; pTrunk.receiveShadow = true;
  // Feather frond: folded along the midrib and arching over under its own weight
  const frondGeo = new THREE.PlaneGeometry(1.7, 1, 2, 9);
  const fp = frondGeo.attributes.position;
  const FROND_LEN = 5.0;
  for (let vi = 0; vi < fp.count; vi++) {
    const ft = fp.getY(vi) + 0.5;
    const bend = 1.45;
    const fold = Math.abs(fp.getX(vi)) * 0.42;
    fp.setY(vi, FROND_LEN * Math.sin(ft * bend) / bend + fold * Math.sin(ft * bend));
    fp.setZ(vi, FROND_LEN * (1 - Math.cos(ft * bend)) / bend - fold * Math.cos(ft * bend) * -1);
  }
  frondGeo.computeVertexNormals();
  const frondMat = new THREE.MeshStandardMaterial({
    map: createPalmFrondTexture(),
    alphaTest: 0.34,
    side: THREE.DoubleSide,
    roughness: 0.74,
  });
  const frondsPerPalm = 18;
  const pFronds = new THREE.InstancedMesh(frondGeo, frondMat, palmSpots.length * frondsPerPalm);
  pFronds.castShadow = true;
  let fi = 0;
  palmSpots.forEach(([x, z, sc], i) => {
    const leanX = (rngT() - 0.5) * 0.08, leanZ = (rngT() - 0.5) * 0.08;
    dummy.position.set(x, 5.1 * sc, z); dummy.rotation.set(leanX, rngT() * 6, leanZ); dummy.scale.set(sc, sc, sc); dummy.updateMatrix();
    pTrunk.setMatrixAt(i, dummy.matrix);
    const topX = x + Math.sin(leanZ) * 9.8 * sc * -1;
    const topZ = z + Math.sin(leanX) * 9.8 * sc;
    for (let k = 0; k < frondsPerPalm; k++) {
      // young fronds stand up in the middle, older ones hang lower on the outside
      const age = k / (frondsPerPalm - 1);
      const a = k * 2.39996 + rngT() * 0.25;
      const droop = 0.12 + age * 1.38 + (rngT() - 0.5) * 0.14;
      dummy.position.set(topX, 10.15 * sc, topZ);
      dummy.rotation.order = 'YXZ';
      dummy.rotation.set(droop, a, 0);
      dummy.scale.setScalar(sc * (0.72 + 0.30 * Math.sin((0.25 + age * 0.6) * Math.PI)));
      dummy.updateMatrix();
      pFronds.setMatrixAt(fi, dummy.matrix);
      pFronds.setColorAt(fi, leafTint.setHSL(0.21 + (rngT() - 0.5) * 0.05, 0.40, (0.94 - age * 0.22) + rngT() * 0.06));
      fi++;
    }
  });
  scene.add(pTrunk, pFronds);

  // Organic layered tropical median hedge clusters (crossed bough cards with dark/light greens!)
  const hedgeCardGeo = new THREE.PlaneGeometry(2.6, 1.8);
  const hedgePerSpot = 4;
  const hedgeMesh = new THREE.InstancedMesh(hedgeCardGeo, boughMats[1], bushSpots.length * hedgePerSpot);
  hedgeMesh.castShadow = true; hedgeMesh.receiveShadow = true;
  let hi = 0;
  bushSpots.forEach(([x, z, sc]) => {
    const baseRot = rngT() * Math.PI;
    for (let k = 0; k < hedgePerSpot; k++) {
      const a = baseRot + (k / hedgePerSpot) * Math.PI * 2;
      const sx = sc * (0.9 + rngT() * 0.6);
      const sy = sc * (0.55 + rngT() * 0.45);
      dummy.position.set(x + (rngT() - 0.5) * 0.8, 0.62 * sy, z + (rngT() - 0.5) * 0.8);
      dummy.rotation.set((rngT() - 0.5) * 0.42, a, (rngT() - 0.5) * 0.25);
      dummy.scale.set(sx, sy, 1);
      dummy.updateMatrix();
      hedgeMesh.setMatrixAt(hi, dummy.matrix);
      hedgeMesh.setColorAt(hi, leafTint.setHSL(0.27 + (rngT() - 0.5) * 0.06, 0.44 + rngT() * 0.16, 0.58 + rngT() * 0.34));
      hi++;
    }
  });
  scene.add(hedgeMesh);
}

function buildSawahAndTambak(scene, isClay) {
  const rngS = mulberry32(4455);
  const sawahMats = isClay
    ? ['#84a288', '#a0b48a', '#ccb880', '#7e7060'].map((hx) => new THREE.MeshStandardMaterial({ color: hx, roughness: 0.90 }))
    : [0, 1, 2, 3].map((v) => {
        if (v === 0) {
          // Reflective flooded morning paddy with natural olive-teal sheen (never blown-out white!)
          return new THREE.MeshPhysicalMaterial({
            map: createSawahTexture(0),
            roughness: 0.55,
            metalness: 0.08,
            clearcoat: 0.12,
            clearcoatRoughness: 0.35,
            envMapIntensity: 0.42,
          });
        }
        return new THREE.MeshStandardMaterial({
          map: createSawahTexture(v),
          roughness: 0.88,
          metalness: 0.0,
        });
      });
  const bundMat = new THREE.MeshStandardMaterial({ color: isClay ? '#7d7868' : '#584b38', roughness: 0.94 });
  const ditchMat = isClay
    ? new THREE.MeshStandardMaterial({ color: '#7ea8b2', roughness: 0.7 })
    : new THREE.MeshPhysicalMaterial({ color: '#245848', roughness: 0.06, metalness: 0.16, clearcoat: 1.0, clearcoatRoughness: 0.04, envMapIntensity: 1.35 });

  // Staggered organic sawah mosaic plots + tracked bund-edge foliage spots
  const plotDefs = [];
  const bundTreeSpots = [];
  const bundPalmSpots = [];

  const overlapsKampung = (x, z, w, l) => {
    for (const [kx, kz, kw, kl] of [[140, -680, 118, 98], [-190, -820, 110, 92]]) {
      if (Math.abs(x - kx) < (w + kw) * 0.48 && Math.abs(z - kz) < (l + kl) * 0.48) return true;
    }
    return false;
  };

  // Departure corridor organic staggered strips (hero view in Shots 10 & 11!)
  let curZ = -410;
  for (let row = 0; row < 12 && curZ > -1480; row++) {
    const rowLen = 70 + rngS() * 58; // varied plot lengths!
    const pz = curZ - rowLen * 0.5;
    let curX = -560 + (row % 2 === 0 ? 0 : rngS() * 44);
    while (curX < 560) {
      const plotW = 64 + rngS() * 76; // varied aspect ratios!
      const px = curX + plotW * 0.5;
      curX += plotW + 3.2;
      if (Math.abs(px) < 58 && pz > -1620) continue; // keep RWY 10/28 clear
      if (px > -288 && px < -125 && pz > -560) continue; // keep T2 clear
      if (overlapsKampung(px, pz, plotW, rowLen)) continue;
      plotDefs.push([px, pz, plotW, rowLen, true]);
    }
    curZ -= rowLen + 3.2 + (row === 3 ? 11.0 : 0.0); // room for east-west gleaming canal!
  }
  // West/South side outside T2
  for (let gx = 0; gx < 6; gx++) {
    for (let gz = -3; gz <= 6; gz++) {
      const w = 88 + rngS() * 34, l = 84 + rngS() * 36;
      plotDefs.push([-320 - gx * 118 + (rngS() - 0.5) * 16, gz * 112 + (rngS() - 0.5) * 14, w, l, false]);
    }
  }
  // East/North-East side outside T1 parking & pond
  for (let gx = 0; gx < 4; gx++) {
    for (let gz = -2; gz <= 4; gz++) {
      const px = 425 + gx * 124 + (rngS() - 0.5) * 14;
      const pz = -280 + gz * 116 + (rngS() - 0.5) * 14;
      if (px < 520 && pz > 680) continue;
      plotDefs.push([px, pz, 98 + rngS() * 28, 90 + rngS() * 28, false]);
    }
  }

  const bundGeo = new THREE.BoxGeometry(1, 0.44, 1);
  const bundList = [];
  plotDefs.forEach(([x, z, w, l, isDep]) => {
    const r = rngS();
    const v = r < 0.36 ? 0 : (r < 0.68 ? 1 : (r < 0.88 ? 2 : 3)); // rich mix highlighting reflective flooded plots!
    addPlane(scene, w, l, x, 0.025, z, sawahMats[v], true);
    const bz = z - l * 0.5 - 1.5;
    const bx = x - w * 0.5 - 1.5;
    bundList.push([x, bz, w + 3.4, 3.0]);
    bundList.push([bx, z, 3.0, l + 3.4]);
    // Place departure-corridor coconut palms & shade trees STRICTLY along bund edges (pematang)!
    if (isDep) {
      if (rngS() < 0.42) {
        const tx = x + (rngS() - 0.5) * (w * 0.72);
        if (rngS() < 0.56) bundPalmSpots.push([tx, bz, 0.90 + rngS() * 0.42]);
        else bundTreeSpots.push([tx, bz, 0.82 + rngS() * 0.62]);
      }
      if (rngS() < 0.34) {
        const tz = z + (rngS() - 0.5) * (l * 0.72);
        if (rngS() < 0.54) bundPalmSpots.push([bx, tz, 0.88 + rngS() * 0.40]);
        else bundTreeSpots.push([bx, tz, 0.80 + rngS() * 0.56]);
      }
    }
  });
  const bundMesh = new THREE.InstancedMesh(bundGeo, bundMat, bundList.length);
  bundMesh.receiveShadow = true;
  bundList.forEach(([x, z, sx, sz], i) => {
    dummy.position.set(x, 0.22, z); dummy.rotation.set(0, 0, 0); dummy.scale.set(sx, 1, sz); dummy.updateMatrix();
    bundMesh.setMatrixAt(i, dummy.matrix);
  });
  scene.add(bundMesh);

  // Shimmering Juanda Retention Pond NE of RWY 28 + Sedati Tambak coastal fishponds
  addPlane(scene, 185, 245, 210, 0.035, 860, ditchMat, false);
  const rngP = mulberry32(404);
  for (let i = 0; i < 18; i++) {
    const pw = 95 + rngP() * 140, pl = 110 + rngP() * 160;
    addPlane(scene, pw, pl, 430 + (i % 4) * 205 + rngP() * 25, 0.035, -360 + Math.floor(i / 4) * 270 + rngP() * 35, ditchMat, false);
  }
  // Gleaming narrow irrigation canals cutting cleanly through the departure sawah!
  addPlane(scene, 14, 1280, 396, 0.04, -220, ditchMat, false);
  addPlane(scene, 11, 1080, 232, 0.042, -920, ditchMat, false);
  addPlane(scene, 780, 10, 120, 0.042, -792, ditchMat, false);

  return { bundTreeSpots, bundPalmSpots };
}

function createFacadeTexture() {
  const c = document.createElement('canvas');
  c.width = 128; c.height = 256;
  const ctx = c.getContext('2d');
  const rng = mulberry32(8181);
  ctx.fillStyle = '#c9cbca'; ctx.fillRect(0, 0, 128, 256);
  for (let y = 6; y < 250; y += 10) {
    for (let x = 5; x < 122; x += 12) {
      const v = 92 + Math.floor(rng() * 50);
      ctx.fillStyle = `rgb(${v},${v + 8},${v + 16})`;
      ctx.fillRect(x, y, 8, 6);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = maxAniso;
  return tex;
}

// What a spotter sees past the fence: tree belt, tiled-roof housing, sheds, then the hazy skyline.
// North is +X and west is -Z here, so the city sits toward +X/-Z. It is pulled in to ~2 km
// (really 10+ km) at reduced height, which matches how a long lens stacks it behind the field.
function buildSurabayaBackdrop(scene) {
  const rng = mulberry32(3105);
  const col = new THREE.Color();
  const instanced = (geo, mat, list, paint) => {
    const mesh = new THREE.InstancedMesh(geo, mat, list.length);
    list.forEach(([x, y, z, sx, sy, sz, ry], i) => {
      dummy.position.set(x, y, z); dummy.rotation.set(0, ry, 0); dummy.scale.set(sx, sy, sz); dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
      mesh.setColorAt(i, paint(col));
    });
    mesh.frustumCulled = false;
    scene.add(mesh);
  };

  // Tree belt: irregular crowns, several rows deep
  const crowns = [];
  const belt = (x0, z0, x1, z1, rows, step) => {
    const len = Math.hypot(x1 - x0, z1 - z0), nx = (z1 - z0) / len, nz = -(x1 - x0) / len;
    for (let r = 0; r < rows; r++) {
      for (let d = 0; d < len; d += step) {
        const u = (d + rng() * step) / len, off = r * 9 + rng() * 7;
        const w = 6 + rng() * 6, h = 5 + rng() * 6.5 + r * 1.2;
        crowns.push([x0 + (x1 - x0) * u + nx * off, h * 0.62, z0 + (z1 - z0) * u + nz * off, w, h, w, rng() * 6]);
      }
    }
  };
  belt(800, -1300, 800, 1100, 3, 7);
  belt(-700, 1040, 800, 1040, 3, 7);
  belt(-760, 1040, -760, -1300, 2, 9);
  const crownGeo = new THREE.IcosahedronGeometry(1, 3);
  const cp = crownGeo.attributes.position;
  for (let i = 0; i < cp.count; i++) {
    const x = cp.getX(i), y = cp.getY(i), z = cp.getZ(i);
    const k = 0.86 + 0.2 * Math.sin(x * 7.1 + y * 3.3) * Math.cos(z * 6.3 - y * 4.1) + 0.08 * Math.sin(x * 15 + z * 13);
    cp.setXYZ(i, x * k, y * k, z * k);
    crownGeo.attributes.normal.setXYZ(i, x, y, z); // smooth shading, lumpy outline
  }
  const crownMat = new THREE.MeshStandardMaterial({ roughness: 1, envMapIntensity: 0.5 });
  crownMat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vCrown;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvCrown = (instanceMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vCrown;\n${NOISE_GLSL}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        float leaf = fbm2(vec2(vCrown.x + vCrown.z, vCrown.y * 1.3) * 0.85);
        diffuseColor.rgb *= 0.35 + 1.3 * leaf;`);
  };
  instanced(crownGeo, crownMat, crowns,
    (c) => c.setHSL(0.24 + rng() * 0.06, 0.22 + rng() * 0.12, 0.13 + rng() * 0.09));

  // Housing with hipped tile roofs
  const walls = [], roofs = [];
  const houses = (n, x0, x1, z0, z1) => {
    for (let i = 0; i < n; i++) {
      const x = x0 + rng() * (x1 - x0), z = z0 + rng() * (z1 - z0);
      const w = 9 + rng() * 9, l = 9 + rng() * 11, h = 4 + rng() * 6, ry = (rng() < 0.5 ? 0 : Math.PI / 2) + rng() * 0.2;
      walls.push([x, h / 2, z, w, h, l, ry]);
      roofs.push([x, h + 1.7, z, w * 0.82, 3.4, l * 0.82, ry]);
    }
  };
  houses(1100, 850, 1500, -1500, 1200);
  houses(520, -700, 850, 1085, 1500);
  houses(420, -600, 900, -1900, -1560);
  const box = new THREE.BoxGeometry(1, 1, 1);
  const hip = new THREE.CylinderGeometry(0.16, Math.SQRT1_2, 1, 4, 1);
  hip.rotateY(Math.PI / 4);
  instanced(box, new THREE.MeshStandardMaterial({ roughness: 0.95 }), walls, (c) => c.setHSL(0.09, 0.08 + rng() * 0.12, 0.55 + rng() * 0.25));
  instanced(hip, new THREE.MeshStandardMaterial({ roughness: 0.95, flatShading: true }), roofs,
    (c) => (rng() < 0.8 ? c.setHSL(0.03 + rng() * 0.03, 0.34 + rng() * 0.16, 0.24 + rng() * 0.14) : c.setHSL(0.58, 0.05, 0.45 + rng() * 0.2)));

  // Long pale industrial sheds
  const sheds = [];
  for (let i = 0; i < 46; i++) {
    sheds.push(i < 30
      ? [880 + rng() * 420, 0, -1400 + i * 85 + rng() * 30, 22 + rng() * 14, 9 + rng() * 6, 55 + rng() * 60, 0]
      : [-650 + (i - 30) * 95 + rng() * 30, 0, 1130 + rng() * 260, 55 + rng() * 50, 9 + rng() * 6, 22 + rng() * 14, 0]);
  }
  instanced(box, new THREE.MeshStandardMaterial({ roughness: 0.7 }), sheds.map(([x, , z, w, h, l, ry]) => [x, h / 2, z, w, h, l, ry]),
    (c) => c.setHSL(0.57, 0.04, 0.66 + rng() * 0.18));

  // Skyline: tight clusters with gaps between them
  const towers = [];
  const clusters = [[-0.95, 0.10, 16, 150], [-0.62, 0.14, 24, 190], [-0.28, 0.09, 13, 130], [0.05, 0.12, 20, 165], [0.42, 0.10, 14, 140], [0.95, 0.16, 18, 150], [1.35, 0.10, 12, 120], [-1.35, 0.10, 12, 125]];
  for (const [ang, spread, n, top] of clusters) {
    for (let i = 0; i < n; i++) {
      const a = ang + (rng() + rng() - 1) * spread, rad = 1850 + rng() * 420;
      const h = top * (0.30 + 0.70 * Math.pow(rng(), 1.5)), w = 20 + rng() * 26, d = 20 + rng() * 22;
      const x = Math.cos(a) * rad, z = Math.sin(a) * rad;
      towers.push([x, h / 2, z, w, h, d, rng() * 1.5]);
      if (rng() < 0.4) towers.push([x, h + 5, z, w * 0.5, 10, d * 0.5, 0]);
    }
  }
  instanced(box, new THREE.MeshStandardMaterial({ map: createFacadeTexture(), roughness: 0.6 }), towers, (c) => c.setHSL(0.58, 0.10 * rng(), 0.42 + rng() * 0.4));
}

function buildAirfield(scene, isClay) {
  // Base natural mottled ground (NO toy stripes!)
  const gMat = isClay
    ? new THREE.MeshStandardMaterial({ color: '#3b424c', roughness: 0.94 })
    : new THREE.MeshStandardMaterial({ map: createGrassTexture(), roughness: 1.0, metalness: 0.0, envMapIntensity: 0.6 });
  if (!isClay) addMacroVariation(gMat, 0.50, 0.016, '#7f7a48', 5, 0.75);
  addPlane(scene, 5600, 5600, 0, -0.08, 0, gMat, true);

  // Runway 10/28 + Paved Yellow-Chevron Shoulders (7.5 m each side)
  const rwyMat = new THREE.MeshStandardMaterial({ map: createRunwayTexture(isClay), roughness: isClay ? 0.92 : 0.86, metalness: isClay ? 0.04 : 0.0 });
  if (!isClay) rwyMat.userData.detail = 'asphalt';
  if (!isClay) addMacroVariation(rwyMat, 0.22, 0.06, '#4f4d49');
  addPlane(scene, RWY_W, 3200, 0, 0.015, 0, rwyMat, true);
  const shMat = new THREE.MeshStandardMaterial({ map: createShoulderTexture(isClay), roughness: 0.88 });
  if (!isClay) shMat.userData.detail = 'asphalt';
  addPlane(scene, 7.8, 3200, -(RWY_W * 0.5 + 3.9), 0.012, 0, shMat, true);
  addPlane(scene, 7.8, 3200, (RWY_W * 0.5 + 3.9), 0.012, 0, shMat, true);

  // Detailed North Apron (Terminal 1 gates Z=215..565 ONLY — no stand box under ATC!), plain ATC plaza, Cargo & South Apron
  const apronMat = new THREE.MeshStandardMaterial({ map: createApronTexture(isClay), roughness: isClay ? 0.92 : 0.86, metalness: 0.02 });
  if (!isClay) apronMat.userData.detail = 'concrete';
  addPlane(scene, 134, 355, 146, 0.010, 392, apronMat, true);
  addPlane(scene, 122, 290, 148, 0.008, -155, apronMat, true);
  addPlane(scene, 142, 430, -162, 0.008, -115, apronMat, true);
  // High-res textured AirNav ATC courtyard plaza (zero stand boxes, crisp paving & bays!)
  const plazaMat = new THREE.MeshStandardMaterial({ map: createAirNavPlazaTexture(isClay), roughness: isClay ? 0.90 : 0.84, metalness: 0.02 });
  if (!isClay) plazaMat.userData.detail = 'concrete';
  addPlane(scene, 118, 96, 178, 0.011, 148, plazaMat, true);

  // Parallel Taxiways + Connectors + Yellow Centerlines + Blue Taxiway Edge Lights!
  const txwMat = new THREE.MeshStandardMaterial({ color: isClay ? '#4d545e' : '#6b6964', roughness: 0.90 });
  if (!isClay) txwMat.userData.detail = 'asphalt';
  if (!isClay) addMacroVariation(txwMat, 0.16, 0.045, '#5c5a55');
  const yelMat = new THREE.MeshBasicMaterial({ color: isClay ? '#d7cb88' : '#e6be32' });
  const blueLightMat = new THREE.MeshBasicMaterial({ color: isClay ? '#9bb8d4' : '#3aa8ff' });
  const blGeo = new THREE.SphereGeometry(0.32, 5, 5);
  for (const side of [-1, 1]) {
    addPlane(scene, 23, 2100, side * 72, 0.010, 80, txwMat, true);
    addPlane(scene, 0.5, 2060, side * 72, 0.019, 80, yelMat, false);
    const zStops = side > 0 ? [-320, -140, 80, 260, 420, 560, 740] : [-320, -140, 80, 320, 560];
    for (const zs of zStops) {
      addPlane(scene, 110, 22, side * 58, 0.009, zs, txwMat, true);
      addPlane(scene, 98, 0.45, side * 58, 0.018, zs, yelMat, false);
    }
    for (let z = -760; z <= 820; z += 45) {
      const bm = new THREE.Mesh(blGeo, blueLightMat);
      bm.position.set(side * 84.5, 0.35, z);
      scene.add(bm);
    }
  }

  // TERMINAL 1 LANDSIDE: Promenade + 3-lane Drop-Off + Palm Median + Outer Boulevard + Multi-Row Parking!
  addPlane(scene, 8.5, 340, 240.0, 0.04, 390, new THREE.MeshStandardMaterial({ map: createPromenadeTexture(isClay), roughness: 0.82, userData: isClay ? {} : { detail: 'concrete' } }), true);
  addPlane(scene, 16.5, 420, 251.5, 0.022, 390, new THREE.MeshStandardMaterial({ map: createBoulevardRoadTexture(isClay, 'DROP OFF'), roughness: 0.80, userData: isClay ? {} : { detail: 'asphalt' } }), true);
  // Raised Landscaped Median (world_X = 259.5..267.0)
  const medMesh = new THREE.Mesh(new THREE.BoxGeometry(7.2, 0.28, 330), new THREE.MeshStandardMaterial({ color: isClay ? '#8aa08a' : '#56623a', roughness: 0.92 }));
  medMesh.position.set(263.2, 0.14, 390);
  medMesh.receiveShadow = true;
  scene.add(medMesh);
  // Indonesian Black-and-White Painted Kanstin Curb Blocks along median (x=259.6 & x=266.8, z=228..552)
  const kanstinGeo = new THREE.BoxGeometry(0.46, 0.32, 1.0);
  const kanstinMat = new THREE.MeshStandardMaterial({ roughness: 0.82 });
  const kCount = Math.floor((552 - 228) / 1.05 + 1) * 2;
  const kMesh = new THREE.InstancedMesh(kanstinGeo, kanstinMat, kCount);
  kMesh.receiveShadow = true;
  const kCol = new THREE.Color();
  let ki = 0;
  for (const kx of [259.6, 266.8]) {
    let idx = 0;
    for (let z = 228; z <= 552; z += 1.05) {
      if (ki >= kCount) break;
      dummy.position.set(kx, 0.16, z); dummy.rotation.set(0, 0, 0); dummy.scale.set(1, 1, 1); dummy.updateMatrix();
      kMesh.setMatrixAt(ki, dummy.matrix);
      const isWhite = idx % 2 === 0;
      kMesh.setColorAt(ki, kCol.set(isClay ? (isWhite ? '#d0d4d0' : '#4a525c') : (isWhite ? '#eef1f4' : '#1b1f24')));
      ki++; idx++;
    }
  }
  scene.add(kMesh);
  // Steel Sidewalk Bollards along drop-off promenade (x=243.8, z=240..540)
  const bollardPts = [];
  for (let z = 240; z <= 540; z += 4.5) bollardPts.push(z);
  const bPoleMesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.085, 0.095, 0.92, 8), new THREE.MeshStandardMaterial({ color: isClay ? '#8894a0' : '#3a424c', metalness: isClay ? 0.1 : 0.72, roughness: 0.36 }), bollardPts.length);
  const bBandMesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.092, 0.092, 0.14, 8), new THREE.MeshStandardMaterial({ color: isClay ? '#d7cb88' : '#e8be2c', roughness: 0.45 }), bollardPts.length);
  bPoleMesh.castShadow = !isClay;
  bollardPts.forEach((bz, i) => {
    dummy.position.set(243.8, 0.46, bz); dummy.rotation.set(0, 0, 0); dummy.scale.set(1, 1, 1); dummy.updateMatrix();
    bPoleMesh.setMatrixAt(i, dummy.matrix);
    dummy.position.set(243.8, 0.78, bz); dummy.updateMatrix();
    bBandMesh.setMatrixAt(i, dummy.matrix);
  });
  scene.add(bPoleMesh, bBandMesh);
  // Outer Access Boulevard (world_X = 267..283.5)
  addPlane(scene, 16.5, 580, 275.2, 0.022, 370, new THREE.MeshStandardMaterial({ map: createBoulevardRoadTexture(isClay, 'EXIT / PARKIR'), roughness: 0.80, userData: isClay ? {} : { detail: 'asphalt' } }), true);
  // Multi-row striped Parking Lot (world_X = 286..374, Z = 245..535)
  addPlane(scene, 88, 290, 330, 0.022, 390, new THREE.MeshStandardMaterial({ map: createParkingLotTexture(isClay), roughness: 0.84, userData: isClay ? {} : { detail: 'asphalt' } }), true);
  // Perimeter Ring Road connecting ATC, Masjid & Parking
  addPlane(scene, 12, 820, 275.2, 0.020, 60, txwMat, true);

  // Airfield Perimeter Security Fence (white concrete posts + thin mesh band)
  const postGeo = new THREE.BoxGeometry(0.28, 2.8, 0.28);
  const fencePostMat = new THREE.MeshStandardMaterial({ color: isClay ? '#c2c8cc' : '#d6dae0', roughness: 0.8 });
  const postPts = [];
  for (let z = -340; z <= 640; z += 18) postPts.push([384, z]);
  for (let z = -340; z <= 640; z += 18) postPts.push([-270, z]);
  const fPosts = new THREE.InstancedMesh(postGeo, fencePostMat, postPts.length);
  postPts.forEach(([x, z], i) => {
    dummy.position.set(x, 1.4, z); dummy.rotation.set(0, 0, 0); dummy.scale.set(1, 1, 1); dummy.updateMatrix();
    fPosts.setMatrixAt(i, dummy.matrix);
  });
  scene.add(fPosts);

  // Runway Edge Lights (HIRL) + Green Threshold + PAPI 4-light Box
  const wLightMat = new THREE.MeshBasicMaterial({ color: isClay ? '#d8e0c8' : '#fff7dc' });
  const aLightMat = new THREE.MeshBasicMaterial({ color: isClay ? '#e0ca88' : '#ffbb30' });
  const gLightMat = new THREE.MeshBasicMaterial({ color: isClay ? '#9cd4aa' : '#2aff74' });
  const rLightMat = new THREE.MeshBasicMaterial({ color: isClay ? '#dc9fa8' : '#ff2a2a' });
  const lightGeo = new THREE.SphereGeometry(0.45, 6, 6);
  for (let z = -1480; z <= 1480; z += 75) {
    for (const side of [-1, 1]) {
      const m = new THREE.Mesh(lightGeo, Math.abs(z) > 900 ? aLightMat : wLightMat);
      m.position.set(side * 24.5, 0.45, z);
      scene.add(m);
    }
  }
  for (let x = -20; x <= 20; x += 4.5) {
    const gm = new THREE.Mesh(lightGeo, gLightMat);
    gm.position.set(x, 0.4, 1500);
    scene.add(gm);
  }
  for (let i = 0; i < 4; i++) {
    const pm = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.9, 0.9), i < 2 ? wLightMat : rLightMat);
    pm.position.set(-29 - i * 3.8, 0.55, 1120);
    scene.add(pm);
  }

  const sawahBounds = buildSawahAndTambak(scene, isClay);
  buildTropicalFoliage(scene, isClay, sawahBounds);
}

buildAirfield(clayScene, true);
buildAirfield(realScene, false);
buildSurabayaBackdrop(realScene);

// ============================================================================
// PASTEL CLAY MATERIAL OVERRIDE HELPER
// ============================================================================
const CLAY_PASTELS = {
  T1_Joglo_Roof: '#e2a8a0', T1_Limasan_Roofs: '#d8b1b8', T1_Concourse_Body: '#b8dfd4',
  T1_Windows: '#8fa9be', T1_Signage: '#e3c89e', T1_DropOff_Canopy: '#e6be9e', T1_Garbarata: '#dfe2a6',
  T2_Vaulted_Roofs: '#c6b8dc', T2_Concourse_Body: '#a8cfc4', T2_Glass_Curtain: '#9ab4c8', T2_Garbarata: '#dfe2a6',
  ATC_AOB_Base: '#e4c2a8', ATC_Shaft: '#c6bddb', ATC_Crown_Tiers: '#b8dfd4', ATC_VCR_Cab: '#9cb8cb',
  ATC_VCR_Glass: '#8aa4ba', ATC_Roof_Antennas: '#dfe2a6', ATC_AirNav_Sign: '#a2c2e2', Aerodrome_Beacon: '#a8e2b8',
  Radar_Building: '#b4c6cf', Radar_Lattice_Tower: '#e2a4a8', Radar_Scanner: '#dfe2a6',
  SMR_Tower_Body: '#b8c4d8', SMR_Bar: '#e0c6b2',
  Fuselage_Main: '#b8e0d4', Wings_Main: '#e3b7c4', Flaps_L: '#dfe2a6', Flaps_R: '#dfe2a6',
  Tail_Assembly: '#c4b2e0', Engine_Nacelles: '#a6d4b2', Fan_L: '#9ca8ba', Fan_R: '#9ca8ba',
  Gear_Nose: '#e6c1ab', Gear_Main_L: '#e6c1ab', Gear_Main_R: '#e6c1ab',
  Wheels_Nose: '#b4a6a0', Wheels_MLG_L: '#b4a6a0', Wheels_MLG_R: '#b4a6a0',
  Masjid_AtTaqwa: '#e0b0a4', Otoritas_Bandara: '#b8c8dc', Grha_Satu: '#d6ccb4',
  Cargo_Warehouse_A: '#c4d8c8', Cargo_Warehouse_B: '#d8c2d0',
  Marshaller_Body: '#e6e49e', Marshaller_Arm_L: '#e6a89c', Marshaller_Arm_R: '#e6a89c',
  Apron_Bus: '#b8d4e6', FollowMe_Car: '#ebe0a2', Baggage_Tractor: '#dfe2a6', Baggage_Cart: '#e2b8b8',
  Car_Taxi_Blue: '#9ec0e6', Car_MPV_Silver: '#cbd4dc', Car_SUV_Dark: '#8b95a2', Car_Hatch_White: '#dde4ea',
  Kampung_House_A: '#dfb0a4', Kampung_House_B: '#d8c0a8',
};

const clayWireMat = new THREE.LineBasicMaterial({ color: '#324a5e', transparent: true, opacity: 0.28, depthWrite: false });

function makeClayClone(sourceObj, fallbackHex = '#b9d4cc', addWireframe = false) {
  const clone = sourceObj.clone(true);
  clone.traverse((obj) => {
    if (!obj.isMesh) return;
    let hex = fallbackHex;
    let cur = obj;
    while (cur) {
      if (CLAY_PASTELS[cur.name]) { hex = CLAY_PASTELS[cur.name]; break; }
      cur = cur.parent;
    }
    const isGlass = obj.name.toLowerCase().includes('glass') || obj.name.toLowerCase().includes('window');
    obj.material = new THREE.MeshStandardMaterial({
      color: hex, roughness: isGlass ? 0.45 : 0.82, metalness: 0.03,
      transparent: isGlass, opacity: isGlass ? 0.78 : 1.0,
    });
    obj.castShadow = false; obj.receiveShadow = false;
    if (addWireframe && obj.geometry && !isGlass) {
      const edges = new THREE.EdgesGeometry(obj.geometry, 28);
      obj.add(new THREE.LineSegments(edges, clayWireMat));
    }
  });
  return clone;
}

// Normalize helper so offset GLB meshes sit cleanly centered at (0,0) with min.y === 0.000
function normalizeToOrigin(src) {
  const wrap = new THREE.Group();
  const c = src.clone(true);
  wrap.add(c);
  wrap.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(c);
  if (!box.isEmpty()) {
    const midX = 0.5 * (box.min.x + box.max.x);
    const midZ = 0.5 * (box.min.z + box.max.z);
    c.position.set(-midX, -box.min.y, -midZ);
  }
  return wrap;
}

// ============================================================================
// DYNAMIC ANIMATION HANDLES
// ============================================================================
const heroRealRoot = new THREE.Group();
const heroClayRoot = new THREE.Group();
realScene.add(heroRealRoot);
clayScene.add(heroClayRoot);

const shadowBlobTex = createShadowBlobTexture();
function addContactShadow(scene, x, z, sx, sz, opacity = 0.42, y = 0.032) {
  const m = new THREE.Mesh(
    new THREE.PlaneGeometry(sx, sz),
    new THREE.MeshBasicMaterial({ map: shadowBlobTex, transparent: true, depthWrite: false, opacity })
  );
  m.rotation.x = -Math.PI / 2;
  m.position.set(x, y, z);
  scene.add(m);
  return m;
}
function attachContactShadow(parent, sx, sz, opacity = 0.40, y = 0.032, ox = 0, oz = 0) {
  const m = new THREE.Mesh(
    new THREE.PlaneGeometry(sx, sz),
    new THREE.MeshBasicMaterial({ map: shadowBlobTex, transparent: true, depthWrite: false, opacity })
  );
  m.rotation.x = -Math.PI / 2;
  m.position.set(ox, y, oz);
  parent.add(m);
  return m;
}

const heroShadow = new THREE.Mesh(
  new THREE.PlaneGeometry(42, 46),
  new THREE.MeshBasicMaterial({ map: shadowBlobTex, transparent: true, depthWrite: false, opacity: 0.52 })
);
heroShadow.rotation.x = -Math.PI / 2;
heroShadow.position.y = 0.04;
realScene.add(heroShadow);
const clayShadow = heroShadow.clone();
clayScene.add(clayShadow);

const animRefs = {
  realFanL: null, realFanR: null, clayFanL: null, clayFanR: null,
  realGearN: null, realGearML: null, realGearMR: null, realDoorsN: null,
  realWheelsN: null, realWheelsML: null, realWheelsMR: null,
  beaconReal: null, beaconClay: null,
  radarReal: null, radarClay: null,
  smrReal: null, smrClay: null,
  strobeMats: [], beaconMats: [], amberMats: [],
  marshallers: [],    // { armL, armR, phase }
  walkers: [],        // { rObj, cObj, z0, x0, dir, spd, minZ, maxZ }
  movingCars: [],     // { rObj, cObj, z0, x0, dir, spd, minZ, maxZ }
  baggageTrain: [],   // { rObj, cObj, offset }
  apronBuses: [],     // { rObj, cObj, z0, dir, spd, minZ, maxZ }
  boulevardBuses: [], // { rObj, cObj, x0, z0, dir, spd, minZ, maxZ }
  kampungCars: [],    // { rObj, cObj, x0, z0, dir, spd, min, max, axis }
  flags: [],          // { geo, basePos, phase }
  jetPlumes: [],      // { mesh, mat }
  landingFlares: [],  // { sp, isNose }
  followMe: null,     // { rObj, cObj }
};

// ============================================================================
// REALISTIC BOEING 737-800 TAKEOFF PHYSICS
// ============================================================================
function getAircraftState(t) {
  let z = START_Z, y = 0.0, pitch = 0.0, iasKt = 0, altFt = 0, speedMs = 0;
  let phase = 'READY RWY 28', wheelDist = 0, gearRetract = 0.0, fanAngle = t * 38.0;

  if (t < ROLL_START) {
    z = START_Z;
    iasKt = Math.round(lerp(0, 12, t / ROLL_START));
  } else if (t < LIFTOFF_TIME) {
    const rollDur = LIFTOFF_TIME - ROLL_START; // 7.8s roll
    const u = (t - ROLL_START) / rollDur;
    speedMs = 76.0 * Math.pow(u, 0.85);
    wheelDist = (76.0 * rollDur / 1.85) * Math.pow(u, 1.85);
    z = START_Z - wheelDist;
    iasKt = Math.round(speedMs * 1.94384);
    fanAngle = ROLL_START * 38.0 + (t - ROLL_START) * lerp(55.0, 175.0, easeOutCubic(Math.min(1, u * 1.4)));
    phase = iasKt < 120 ? 'TAKEOFF ROLL' : 'V1 • ROTATE';
    if (t >= LIFTOFF_TIME - 1.2) {
      pitch = THREE.MathUtils.degToRad(9.8 * easeInOutCubic((t - (LIFTOFF_TIME - 1.2)) / 1.2));
    }
  } else {
    const dt = t - LIFTOFF_TIME;
    const rollDist = 76.0 * (LIFTOFF_TIME - ROLL_START) / 1.85;
    speedMs = lerp(76.0, 98.0, easeOutCubic(Math.min(1, dt / 6.0)));
    const distAir = 76.0 * dt + 0.5 * 2.5 * dt * dt;
    z = START_Z - (rollDist + distAir);
    const climbSlope = THREE.MathUtils.degToRad(14.5);
    y = Math.sin(climbSlope) * (distAir * easeInOutCubic(Math.min(1, dt / 2.2)));
    pitch = THREE.MathUtils.degToRad(lerp(9.8, 14.5, easeInOutCubic(Math.min(1, dt / 1.8))));
    iasKt = Math.round(speedMs * 1.94384);
    altFt = Math.round(y * 3.28084);
    wheelDist = rollDist + Math.min(dt, 2.0) * 18.0;
    fanAngle = ROLL_START * 38.0 + (LIFTOFF_TIME - ROLL_START) * 145.0 + dt * 175.0;
    gearRetract = easeInOutCubic(clamp((t - (LIFTOFF_TIME + 1.6)) / 2.8, 0, 1));
    phase = gearRetract > 0.1 && gearRetract < 0.99 ? 'GEAR UP' : 'POSITIVE CLIMB';
  }
  return { z, y, pitch, iasKt, altFt, speedMs, phase, wheelDist, gearRetract, fanAngle };
}

// ============================================================================
// 11-SHOT 32s CAMERA CHOREOGRAPHY (BUILDING-FIRST WIPE -> LIVING AIRPORT -> TAKEOFF)
// ============================================================================
function getCameraState(t, ac) {
  let pos, look, fov;

  if (t < 3.80) {
    // Shot 1 [CLAY + INTRO]: Wide sweep across T1 airside, Joglo roof, garbaratas & apron
    const u = easeInOutCubic(t / 3.80);
    pos = lerpVec3([34, 42, 540], [56, 26, 330], u);
    look = lerpVec3([212, 16, 390], [206, 15, 355], u);
    fov = 50;
  } else if (t < 6.20) {
    // Shot 2 [CLAY]: Crane orbit up 63m AirNav ATC Tower & pastel trees
    const u = easeInOutCubic((t - 3.80) / 2.40);
    const ang = lerp(-2.65, -2.02, u);
    const rad = lerp(124, 98, u);
    pos = [192 + Math.cos(ang) * rad, lerp(20, 48, u), 148 + Math.sin(ang) * rad];
    look = [192, lerp(28, 44, u), 148];
    fov = 48;
  } else if (t < 10.10) {
    // Shot 3 & 4a [CLAY LOCK-ON 6.2-7.5 -> GLOWING WIPE 7.5-8.85 -> REAL T1 JOGLO & RED SIGN 8.85-10.1]!
    const u = easeInOutCubic((t - 6.20) / 3.90);
    pos = lerpVec3([86, 26, 485], [96, 20, 315], u);
    look = lerpVec3([206, 15, 395], [204, 14, 378], u);
    fov = lerp(49, 46, u);
  } else if (t < 11.45) {
    // Shot 4b [REAL]: Landside Drop-Off Canopy, Walking Passengers, Moving Taxis, Gantry & Parking!
    const u = easeInOutCubic((t - 10.10) / 1.35);
    pos = lerpVec3([296, 17.5, 250], [284, 12.0, 286], u);
    look = lerpVec3([250, 5.2, 372], [250, 4.8, 392], u);
    fov = 49;
  } else if (t < 14.60) {
    // Shot 5 [REAL]: Living North Apron — Waving Marshaller in Foreground, Baggage Train, Apron Bus & Docked Garuda B737!
    const u = easeInOutCubic((t - 11.45) / 3.15);
    pos = lerpVec3([120, 4.4, 344], [126, 4.8, 352], u);
    look = lerpVec3([158, 4.2, 374], [164, 5.2, 378], u);
    fov = 50;
  } else if (t < 16.25) {
    // Shot 6a [REAL]: Low-angle 3/4 Reveal — AirNav Blue Sign, Terracotta Wings, Flags, Guard Post, Roundabout & 63m Shaft!
    const u = easeInOutCubic((t - 14.60) / 1.65);
    pos = lerpVec3([130, 6.8, 188], [136, 10.2, 170], u);
    look = lerpVec3([190, 9.2, 148], [190, 12.0, 148], u);
    fov = 48;
  } else if (t < 18.40) {
    // Shot 6b [REAL]: Crane up Cream Fluted Shaft -> Red Cages -> Slanted 16-pane VCR Cab + Controllers + Gedung Radar & Sawah!
    const u = easeInOutCubic((t - 16.25) / 2.15);
    pos = lerpVec3([146, 48, 166], [160, 60, 168], u);
    look = lerpVec3([192, 56.5, 148], [194, 58.2, 148], u);
    fov = lerp(46, 43, u);
  } else if (t < 20.80) {
    // Shot 7 [REAL]: Hero Garuda B737-800 Line-Up & TOGA Spool on RWY 28 (with N5|28 sign + Follow-Me!)
    const u = easeInOutCubic((t - 18.40) / 2.40);
    const rel = lerpVec3([-44.0, 10.5, -56.0], [-36.0, 8.2, -46.0], u);
    pos = addVec3([0, ac.y, ac.z], rel);
    look = [lerp(4.0, 6.0, u), ac.y + 4.8, ac.z + 2.0];
    fov = 48;
  } else if (t < 23.00) {
    // Shot 8 [REAL]: Low Tarmac Close-Up beside Left CFM56 Engine + subtle handheld jet-blast micro-shake!
    const u = easeInOutCubic((t - 20.80) / 2.20);
    const shAmp = 0.085 * (0.6 + 0.4 * Math.sin(u * Math.PI));
    pos = [
      -15.8 + u * 0.8 + Math.sin(t * 47.0) * shAmp,
      2.55 + Math.sin(t * 63.1 + 1.1) * shAmp * 0.72,
      ac.z - 16.5 + u * 3.0 + Math.cos(t * 39.7 + 2.2) * shAmp * 0.65,
    ];
    look = [-3.6, 2.45 + Math.sin(t * 53.0) * shAmp * 0.3, ac.z - 1.5];
    fov = 48;
  } else if (t < 25.60) {
    // Shot 9 [REAL]: Classic Juanda Plane-Spotting Pan passing T1 Joglo, Active Apron, ATC Tower & Palms + subtle rumble!
    const u = easeInOutCubic((t - 23.00) / 2.60);
    const shAmp = 0.052;
    pos = [
      lerp(-66.0, -56.0, u) + Math.sin(t * 43.0) * shAmp,
      lerp(11.5, 8.2, u) + Math.sin(t * 59.3 + 0.7) * shAmp * 0.65,
      ac.z + lerp(-24.0, -16.0, u),
    ];
    look = [lerp(8.0, 14.0, u), ac.y + 6.2, ac.z + 2.0];
    fov = 50;
  } else if (t < 28.40) {
    // Shot 10 [REAL]: Full Nose-to-Tail Runway Vr Rotation & Clean Liftoff over lush perimeter trees & T2
    const u = easeInOutCubic((t - 25.60) / 2.80);
    pos = [lerp(-58.0, -48.0, u), lerp(4.2, 6.8, u), ac.z + lerp(-52.0, 26.0, u)];
    look = [0.0, ac.y + 6.2, ac.z - 5.0];
    fov = lerp(50, 53, u);
  } else {
    // Shot 11 [REAL]: Climb, Gear Retraction & East Java Sawah/Tambak/Kampung/Clouds Finale!
    const u = easeInOutCubic((t - 28.40) / (DURATION - 28.40));
    pos = [lerp(-54.0, -38.0, u), ac.y + lerp(2.0, -10.5, u), ac.z + lerp(44.0, 58.0, u)];
    look = [lerp(14.0, 6.0, u), ac.y + lerp(-3.5, 8.5, u), ac.z - 12.0];
    fov = lerp(52, 54, u);
  }

  return { pos, look, fov };
}

// ============================================================================
// OVERLAY & HUD CONTROLLERS
// ============================================================================
const overlayEl = document.getElementById('overlay');
const subtitleEl = document.getElementById('subtitle');
const oldStrikeEl = document.getElementById('old-strike');
const neonRowEl = document.getElementById('neon-row');
const badgeEl = document.getElementById('badge');


function updateOverlay(t) {
  if (t >= 3.80) {
    overlayEl.style.opacity = '0';
  } else {
    const fin = smoothstep(0.0, 0.25, t);
    const fout = 1.0 - smoothstep(3.15, 3.75, t);
    overlayEl.style.opacity = String(fin * fout);
    subtitleEl.style.transform = `translateY(${lerp(8, 0, easeOutCubic(t / 0.35))}px)`;
    const sp = easeOutCubic((t - 0.90) / 0.42);
    oldStrikeEl.style.transform = `translateY(-50%) rotate(-4.2deg) scaleX(${sp})`;
    const np = easeOutCubic((t - 1.15) / 0.40);
    neonRowEl.style.opacity = String(np);
    neonRowEl.style.transform = `translateY(${lerp(14, 0, np)}px)`;
    const bp = easeOutCubic((t - 1.45) / 0.40);
    badgeEl.style.opacity = String(bp);
    badgeEl.style.transform = `translateY(${lerp(12, 0, bp)}px) scale(${lerp(0.95, 1.0, bp)})`;
  }
}

// ============================================================================
// SCENE UPDATE & MAIN window.seek(t)
// ============================================================================
function updateWorld(t, isReal, wheelBlurDt = 0.0) {
  const ac = getAircraftState(t);

  skyDome.material.uniforms.uTime.value = t;

  const bRot = t * 1.65, rRot = t * 1.15, sRot = t * 3.1;
  if (animRefs.beaconReal) animRefs.beaconReal.rotation.y = bRot;
  if (animRefs.beaconClay) animRefs.beaconClay.rotation.y = bRot;
  if (animRefs.radarReal) animRefs.radarReal.rotation.y = rRot;
  if (animRefs.radarClay) animRefs.radarClay.rotation.y = rRot;
  if (animRefs.smrReal) animRefs.smrReal.rotation.y = sRot;
  if (animRefs.smrClay) animRefs.smrClay.rotation.y = sRot;

  // Aviation strobe double-flash, red beacon & amber GSE beacon pulse
  const strobePhase = t % 1.15;
  const strobeOn = (strobePhase < 0.055) || (strobePhase > 0.14 && strobePhase < 0.195);
  for (const m of animRefs.strobeMats) m.emissiveIntensity = strobeOn ? 14.0 : 0.25;
  const bcnOn = (t % 1.05) < 0.11;
  for (const m of animRefs.beaconMats) m.emissiveIntensity = bcnOn ? 9.5 : 0.4;
  const ambOn = (t % 0.72) < 0.28;
  for (const m of animRefs.amberMats) m.emissiveIntensity = ambOn ? 9.5 : 1.0;

  // Animate waving Marshallers (arms pivoted cleanly at shoulder Z=1.40)
  for (const ms of animRefs.marshallers) {
    const wave = Math.sin(t * 5.2 + ms.phase) * 0.42;
    if (ms.armL) ms.armL.rotation.z = 0.28 + wave;
    if (ms.armR) ms.armR.rotation.z = -0.28 - wave;
  }

  // Animate walking passengers along T1 departure promenade
  for (const w of animRefs.walkers) {
    const span = w.maxZ - w.minZ;
    let z = w.z0 + w.dir * w.spd * t;
    z = w.minZ + ((((z - w.minZ) % span) + span) % span);
    const bob = Math.abs(Math.sin(t * 6.5 + w.z0)) * 0.04;
    w.rObj.position.set(w.x0, bob, z);
    w.cObj.position.set(w.x0, bob, z);
  }

  // Animate Landside cars along T1 drop-off lane
  for (const mc of animRefs.movingCars) {
    const span = mc.maxZ - mc.minZ;
    const z = mc.minZ + ((((mc.z0 - mc.minZ + mc.dir * mc.spd * t) % span) + span) % span);
    mc.rObj.position.z = z; mc.cObj.position.z = z;
  }

  // Animate Apron & Outer Boulevard Shuttle Buses
  for (const ab of animRefs.apronBuses) {
    const span = ab.maxZ - ab.minZ;
    const z = ab.minZ + ((((ab.z0 - ab.minZ + ab.dir * ab.spd * t) % span) + span) % span);
    ab.rObj.position.z = z; ab.cObj.position.z = z;
  }
  for (const bb of animRefs.boulevardBuses) {
    const span = bb.maxZ - bb.minZ;
    const z = bb.minZ + ((((bb.z0 - bb.minZ + bb.dir * bb.spd * t) % span) + span) % span);
    bb.rObj.position.z = z; bb.cObj.position.z = z;
  }

  // Animate tiny cars along Kampung Sedati rural roads
  for (const kc of animRefs.kampungCars) {
    const span = kc.max - kc.min;
    const p = kc.min + ((((kc.p0 - kc.min + kc.dir * kc.spd * t) % span) + span) % span);
    if (kc.axis === 'x') { kc.rObj.position.x = p; kc.cObj.position.x = p; }
    else { kc.rObj.position.z = p; kc.cObj.position.z = p; }
  }

  // Animate undulating cloth flags (Merah-Putih & AirNav Indonesia)
  for (const fl of animRefs.flags) {
    const posAttr = fl.geo.attributes.position;
    const bp = fl.basePos;
    for (let i = 0; i < posAttr.count; i++) {
      const bx = bp[i * 3];
      const by = bp[i * 3 + 1];
      const u = clamp(bx / 2.8, 0, 1); // 0 pinned to pole, 1 trailing tip
      const wave = (Math.sin(t * 5.2 - u * 5.6 + fl.phase) * 0.22 + Math.sin(t * 9.1 - u * 9.2 + fl.phase) * 0.05) * u;
      posAttr.setZ(i, wave);
      posAttr.setY(i, by - 0.04 * u * Math.sin(t * 3.8 + fl.phase));
    }
    posAttr.needsUpdate = true;
    fl.geo.computeVertexNormals();
  }

  // Animate CFM56 exhaust heat shimmer cones & landing light lens flares
  if (isReal) {
    const thrust = t >= ROLL_START ? (t < LIFTOFF_TIME ? lerp(0.55, 1.0, easeOutCubic(clamp((t - ROLL_START) / 2.2, 0, 1))) : 0.92) : 0.14;
    for (let i = 0; i < animRefs.jetPlumes.length; i++) {
      const jp = animRefs.jetPlumes[i];
      const pulse = 0.92 + 0.08 * Math.sin(t * 37.0 + i * 2.3);
      jp.mesh.scale.set(1.0 + 0.06 * pulse * thrust, 1.0 + 0.06 * pulse * thrust, 0.72 + 0.55 * thrust * pulse);
      jp.mat.uniforms.uIntensity.value = thrust * 0.28 * pulse;
      jp.mat.uniforms.uTime.value = t + i * 1.7;
      jp.mesh.visible = t >= 18.0;
    }
    const lightsOn = t >= ROLL_START;
    for (const lf of animRefs.landingFlares) {
      lf.sp.visible = lightsOn && (!lf.isNose || ac.gearRetract < 0.25);
    }
  }

  // Animate Baggage Train gliding past Hero Apron (world_X = 176.5)
  const trainBaseZ = 345 + ((t * 4.8) % 180) - 40;
  for (const bt of animRefs.baggageTrain) {
    bt.rObj.position.set(176.5, 0, trainBaseZ + bt.offset);
    bt.cObj.position.set(176.5, 0, trainBaseZ + bt.offset);
  }

  // Follow-Me car waiting/rolling near RWY 28 N5 holding point
  if (animRefs.followMe) {
    const fmZ = 505 + clamp((t - 18.0) * 1.4, -20, 0);
    animRefs.followMe.rObj.position.set(58, 0, fmZ);
    animRefs.followMe.cObj.position.set(58, 0, fmZ);
  }

  // Hero Garuda B737-800 transform
  const targetRoot = isReal ? heroRealRoot : heroClayRoot;
  targetRoot.position.set(0, ac.y, ac.z);
  targetRoot.rotation.set(ac.pitch, 0, 0);

  const shadow = isReal ? heroShadow : clayShadow;
  shadow.position.set(0, 0.04, ac.z + 4.0);
  const shScale = 1.0 + ac.y * 0.015;
  shadow.scale.set(shScale, shScale, 1);
  shadow.material.opacity = clamp(0.50 - ac.y * 0.008, 0.0, 0.50);

  const fAng = ac.fanAngle + wheelBlurDt * 180.0;
  if (isReal) {
    if (animRefs.realFanL) animRefs.realFanL.rotation.z = fAng;
    if (animRefs.realFanR) animRefs.realFanR.rotation.z = -fAng;
    const wDist = ac.wheelDist + wheelBlurDt * ac.speedMs * 2.2;
    if (animRefs.realWheelsN) animRefs.realWheelsN.rotation.x = -wDist / NLG_RADIUS;
    if (animRefs.realWheelsML) animRefs.realWheelsML.rotation.x = -wDist / MLG_RADIUS;
    if (animRefs.realWheelsMR) animRefs.realWheelsMR.rotation.x = -wDist / MLG_RADIUS;
    if (animRefs.realGearN) animRefs.realGearN.rotation.x = ac.gearRetract * 1.62;
    if (animRefs.realGearML) animRefs.realGearML.rotation.z = ac.gearRetract * 1.56;
    if (animRefs.realGearMR) animRefs.realGearMR.rotation.z = -ac.gearRetract * 1.56;
    if (animRefs.realDoorsN) animRefs.realDoorsN.visible = ac.gearRetract < 0.94;
  } else {
    if (animRefs.clayFanL) animRefs.clayFanL.rotation.z = fAng;
    if (animRefs.clayFanR) animRefs.clayFanR.rotation.z = -fAng;
  }

  const cs = getCameraState(t, ac);
  camera.fov = cs.fov;
  camera.position.set(cs.pos[0], cs.pos[1], cs.pos[2]);
  camera.lookAt(cs.look[0], cs.look[1], cs.look[2]);
  camera.updateProjectionMatrix();

  // Keep dynamic sun shadow frustum centered crisply on the active camera target!
  if (isReal) {
    const fx = cs.look[0];
    const fz = cs.look[2];
    const fy = Math.min(cs.look[1], 18);
    sunLight.target.position.set(fx, fy, fz);
    sunLight.position.set(fx + sunDir.x * 280, fy + sunDir.y * 280, fz + sunDir.z * 280);
    sunLight.target.updateMatrixWorld();
  }
  return ac;
}

window.__READY__ = false;

window.seek = function (tRaw) {
  const t = clamp(Number(tRaw) || 0, 0, DURATION);
  const ac = getAircraftState(t);
  updateOverlay(t);

  const needClay = t < WIPE_END;
  const needReal = t >= WIPE_START;

  // Render Clay pass to HDR target with NoToneMapping (unified ACES inside finalMat!)
  if (needClay) {
    renderer.shadowMap.autoUpdate = false;
    updateWorld(t, false, 0.0);
    renderer.setRenderTarget(clayTarget);
    renderer.clear();
    renderer.render(clayScene, camera);
  }

  // Render Real pass to accumTarget + UnrealBloomPass
  if (needReal) {
    renderer.shadowMap.autoUpdate = true;
    const samples = (t >= 20.5 && t <= 27.0) ? SUB_SAMPLES : 1;
    renderer.setRenderTarget(accumTarget);
    renderer.setClearColor(0x000000, 1);
    renderer.clear();
    accumMat.uniforms.uWeight.value = 1.0 / samples;

    for (let k = 0; k < samples; k++) {
      const frac = samples > 1 ? (k / (samples - 1)) * 2.0 - 1.0 : 0.0;
      const tk = clamp(t + frac * SHUTTER_HALF * 0.35, WIPE_START, DURATION);
      updateWorld(tk, true, frac * SHUTTER_HALF);
      renderer.setRenderTarget(subTarget);
      renderer.render(realScene, camera);

      fsScene.children.length = 0;
      fsScene.add(accumQuad);
      renderer.setRenderTarget(accumTarget);
      renderer.autoClear = false;
      renderer.render(fsScene, fsCam);
      renderer.autoClear = true;
    }
    bloomPass.render(renderer, null, accumTarget, 0, false);
  }

  const isWiping = (t >= WIPE_START && t < WIPE_END);
  const uWipe = t < WIPE_START
    ? -1.0
    : (t >= WIPE_END ? 2.0 : lerp(-0.08, 1.08, easeInOutCubic((t - WIPE_START) / (WIPE_END - WIPE_START))));
  finalMat.uniforms.uWipe.value = uWipe;
  finalMat.uniforms.uWipeActive.value = isWiping ? 1.0 : 0.0;
  finalMat.uniforms.uExposure.value = 0.99;
  finalMat.uniforms.uFade.value = 1.0 - smoothstep(31.25, 32.0, t);

  fsScene.children.length = 0;
  fsScene.add(finalQuad);
  renderer.setRenderTarget(null);
  renderer.render(fsScene, fsCam);
};

// ============================================================================
// LOAD ALL GLBs & ASSEMBLE LIVING BANDARA JUANDA
// ============================================================================
const loader = new GLTFLoader();
const loadGLB = (url) => new Promise((res, rej) => loader.load(url, res, undefined, rej));
const texLoader = new THREE.TextureLoader();
const loadLiveryTex = (url) => new Promise((res) => {
  texLoader.load(
    url,
    (tex) => {
      tex.flipY = false;
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.anisotropy = maxAniso;
      tex.needsUpdate = true;
      res(tex);
    },
    undefined,
    (err) => {
      console.warn('Livery texture load fallback:', url, err?.message || err);
      res(null);
    }
  );
});

async function init() {
  const [
    t1G, t2G, atcG, radarG, smrG, landG, gseG, lifeG, vehG, b737G,
    lionFus, lionTail, lionWinglet,
    citiFus, citiTail, citiWinglet,
  ] = await Promise.all([
    loadGLB('/models/terminal1_juanda.glb'),
    loadGLB('/models/terminal2_juanda.glb'),
    loadGLB('/models/atc_tower_juanda.glb'),
    loadGLB('/models/gedung_radar.glb'),
    loadGLB('/models/south_smr_tower.glb'),
    loadGLB('/models/juanda_landmarks.glb'),
    loadGLB('/models/gse_props.glb'),
    loadGLB('/models/airport_life.glb'),
    loadGLB('/models/vehicles.glb'),
    loadGLB('/models/b737_garuda.glb'),
    loadLiveryTex('/models/liveries/lion_fuselage_bc.png'),
    loadLiveryTex('/models/liveries/lion_tail_bc.png'),
    loadLiveryTex('/models/liveries/lion_winglet_bc.png'),
    loadLiveryTex('/models/liveries/citilink_fuselage_bc.png'),
    loadLiveryTex('/models/liveries/citilink_tail_bc.png'),
    loadLiveryTex('/models/liveries/citilink_winglet_bc.png'),
  ]);

  // Max anisotropy (16x) on every loaded GLB texture!
  for (const gltf of [t1G, t2G, atcG, radarG, smrG, landG, gseG, lifeG, vehG, b737G]) {
    applyAnisotropy(gltf.scene, maxAniso);
    weatherRoofs(gltf.scene);
  }

  function placePair(src, pos, rotY = 0, fallbackClay = '#c4d8d0', normalize = false, scale = 1.0, addWireframe = false) {
    const base = normalize ? normalizeToOrigin(src) : src;
    const rObj = base.clone(true);
    rObj.position.set(...pos); rObj.rotation.y = rotY; rObj.scale.setScalar(scale);
    setShadowFlags(rObj, true, true);
    realScene.add(rObj);

    const cObj = makeClayClone(base, fallbackClay, addWireframe);
    cObj.position.set(...pos); cObj.rotation.y = rotY; cObj.scale.setScalar(scale);
    clayScene.add(cObj);
    return { rObj, cObj };
  }

  // vehicles.glb holds the detailed models; the older GLBs still supply people, masts, stairs and signs
  function lifeNode(name) { return vehG.scene.getObjectByName(name) || lifeG.scene.getObjectByName(name); }
  function gseNode(name) { return vehG.scene.getObjectByName(name) || gseG.scene.getObjectByName(name); }

  // Repaint one placed vehicle. Materials are cached per colour so clones keep sharing them.
  const paintCache = new Map();
  const PAINTED = /^Paint_(Silver|Dark|White|Red)$/;
  function repaint(root, hex) {
    root.traverse((o) => {
      if (!o.isMesh || !PAINTED.test(o.material.name)) return;
      const key = `${o.material.name}|${hex}`;
      if (!paintCache.has(key)) {
        const m = o.material.clone();
        m.color.set(hex); m.metalness = 0.15; m.roughness = 0.28;
        paintCache.set(key, m);
      }
      o.material = paintCache.get(key);
    });
  }

  // 1. Hero Terminal 1 (airside -X, drop-off canopy +X) — wireframe accent in clay phase!
  placePair(t1G.scene, [215, 0, 390], -Math.PI / 2, '#c4d8d0', false, 1.0, true);

  // 2. Terminal 2 (airside +X)
  placePair(t2G.scene, [-235, 0, -140], -Math.PI / 2);

  // 3. 63 m AirNav ATC Tower (airside -X, clear 52 m gap south of T1!) — wireframe accent in clay phase!
  const atc = placePair(atcG.scene, [192, 0, 148], -Math.PI / 2, '#c4d8d0', false, 1.0, true);
  animRefs.beaconReal = atc.rObj.getObjectByName('Aerodrome_Beacon');
  animRefs.beaconClay = atc.cObj.getObjectByName('Aerodrome_Beacon');
  // 3 ATC Controllers clearly visible near the 63m VCR glass perimeter!
  const ctrlSrc = lifeNode('ATC_Controller');
  if (ctrlSrc) {
    placePair(ctrlSrc, [188.6, 56.0, 146.2], -Math.PI * 0.4, '#d8e2ea');
    placePair(ctrlSrc, [188.8, 56.0, 149.8], -Math.PI * 0.6, '#d8e2ea');
    placePair(ctrlSrc, [192.0, 56.0, 144.6], Math.PI, '#d8e2ea');
  }

  // 3b. Procedural AirNav Plaza Props (Flagpoles + Waving Flags, Pos Satpam + Gate, Roundabout Planter, Staff SUVs & Staff!)
  const chromeMat = new THREE.MeshStandardMaterial({ color: '#e4eaf0', metalness: 0.90, roughness: 0.20 });
  const goldMat = new THREE.MeshStandardMaterial({ color: '#f2ca48', metalness: 0.88, roughness: 0.22 });
  const plinthMat = new THREE.MeshStandardMaterial({ color: '#d8dad2', roughness: 0.80 });
  const clayPoleMat = new THREE.MeshStandardMaterial({ color: '#b8c4d0', roughness: 0.82 });
  const flagDefs = [
    { pos: [166, 0, 134], tex: createMerahPutihTexture(), clayCol: '#dca6a6', phase: 0.0 },
    { pos: [166, 0, 162], tex: createAirNavFlagTexture(), clayCol: '#9cbce0', phase: 1.8 },
  ];
  for (const fd of flagDefs) {
    for (const [sc, isC] of [[realScene, false], [clayScene, true]]) {
      const grp = new THREE.Group();
      grp.position.set(...fd.pos);
      const base = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.58, 0.42, 12), plinthMat);
      base.position.y = 0.21; base.castShadow = !isC; base.receiveShadow = true;
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.11, 11.0, 12), isC ? clayPoleMat : chromeMat);
      pole.position.y = 5.5; pole.castShadow = !isC;
      const finial = new THREE.Mesh(new THREE.SphereGeometry(0.14, 10, 8), isC ? clayPoleMat : goldMat);
      finial.position.y = 11.12;
      grp.add(base, pole, finial);
      // Subdivided waving cloth flag attached cleanly to halyard edge at x=0, high above AirNav sign!
      const fGeo = new THREE.PlaneGeometry(2.8, 1.85, 16, 8);
      fGeo.translate(1.4, 0, 0);
      const fMat = isC
        ? new THREE.MeshStandardMaterial({ color: fd.clayCol, side: THREE.DoubleSide, roughness: 0.86 })
        : new THREE.MeshStandardMaterial({ map: fd.tex, side: THREE.DoubleSide, roughness: 0.78 });
      const fMesh = new THREE.Mesh(fGeo, fMat);
      fMesh.position.set(0.08, 9.92, 0);
      fMesh.rotation.y = -Math.PI * 0.42; // streams broadside toward Shot 6a camera!
      fMesh.castShadow = !isC;
      grp.add(fMesh);
      sc.add(grp);
      if (!isC) {
        animRefs.flags.push({ geo: fGeo, basePos: Float32Array.from(fGeo.attributes.position.array), phase: fd.phase });
        addContactShadow(realScene, fd.pos[0], fd.pos[2], 2.2, 2.2, 0.34);
      }
    }
  }

  // Security Guard Post (Pos Satpam) at [152, 0, 174] with terracotta hip roof + red-white striped barrier gate arm!
  for (const [sc, isC] of [[realScene, false], [clayScene, true]]) {
    const gp = new THREE.Group();
    gp.position.set(152, 0, 174);
    const pad = new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.18, 3.2), new THREE.MeshStandardMaterial({ color: isC ? '#9ea6ae' : '#96948c', roughness: 0.88 }));
    pad.position.set(0, 0.09, -5.9);
    const body = new THREE.Mesh(new THREE.BoxGeometry(3.2, 2.8, 2.6), new THREE.MeshStandardMaterial({ color: isC ? '#d8d2c6' : '#dcd6c6', roughness: 0.84 }));
    body.position.set(0, 1.58, -5.9); body.castShadow = !isC; body.receiveShadow = true;
    const win = new THREE.Mesh(new THREE.BoxGeometry(2.8, 1.15, 2.68), new THREE.MeshStandardMaterial({ color: isC ? '#8aa4ba' : '#1b2c3c', roughness: 0.25, metalness: isC ? 0.0 : 0.45 }));
    win.position.set(0, 2.05, -5.9);
    const roofGeo = new THREE.ConeGeometry(2.9, 1.45, 4).toNonIndexed();
    roofGeo.computeVertexNormals(); // flat faces, so the tile rows stay straight
    const roof = new THREE.Mesh(roofGeo, new THREE.MeshStandardMaterial({ color: isC ? '#d8a69e' : '#7d4a38', roughness: 0.78, userData: isC ? {} : { detail: 'roof' } }));
    roof.position.set(0, 3.70, -5.9); roof.rotation.y = Math.PI * 0.25; roof.castShadow = !isC;
    // Barrier gate housing + red-white striped arm across entry road (Z = 170.2..177.2!)
    const ped = new THREE.Mesh(new THREE.BoxGeometry(0.55, 1.15, 0.55), new THREE.MeshStandardMaterial({ color: isC ? '#dce0d2' : '#f2c420', roughness: 0.45 }));
    ped.position.set(0, 0.575, -3.8); ped.castShadow = !isC;
    gp.add(pad, body, win, roof, ped);
    for (let s = 0; s < 8; s++) {
      const seg = new THREE.Mesh(
        new THREE.BoxGeometry(0.10, 0.12, 0.82),
        new THREE.MeshStandardMaterial({ color: s % 2 === 0 ? (isC ? '#d69ea4' : '#e02424') : (isC ? '#e2e6e4' : '#f6f8fa'), roughness: 0.5 })
      );
      seg.position.set(0, 1.02, -3.2 + s * 0.82);
      seg.castShadow = !isC;
      gp.add(seg);
    }
    sc.add(gp);
    if (!isC) addContactShadow(realScene, 152, 168.1, 5.2, 4.6, 0.36);
  }

  // Central Circular Garden Roundabout Planter at [164, 0, 148] with curved curb, lush bushes, bougainvillea & ornamental palm!
  for (const [sc, isC] of [[realScene, false], [clayScene, true]]) {
    const rb = new THREE.Group();
    rb.position.set(164, 0, 148);
    const curb = new THREE.Mesh(new THREE.CylinderGeometry(5.6, 5.9, 0.48, 32), new THREE.MeshStandardMaterial({ color: isC ? '#cfd4cc' : '#d2d0c8', roughness: 0.84 }));
    curb.position.y = 0.24; curb.receiveShadow = true; curb.castShadow = !isC;
    const soil = new THREE.Mesh(new THREE.CylinderGeometry(5.1, 5.1, 0.50, 32), new THREE.MeshStandardMaterial({ color: isC ? '#8ca08c' : '#4a6e34', roughness: 0.92 }));
    soil.position.y = 0.25; soil.receiveShadow = true;
    rb.add(curb, soil);
    const rngRb = mulberry32(164148);
    for (let i = 0; i < 20; i++) {
      const a = (i / 20) * Math.PI * 2;
      const rad = 2.4 + (i % 3) * 0.95;
      const bCol = isC ? '#8da893' : (i % 2 === 0 ? '#29541f' : '#3d6e2a');
      const sh = new THREE.Mesh(new THREE.IcosahedronGeometry(0.62 + rngRb() * 0.34, 1), new THREE.MeshStandardMaterial({ color: bCol, roughness: 0.90 }));
      sh.position.set(Math.cos(a) * rad, 0.72 + rngRb() * 0.16, Math.sin(a) * rad);
      sh.scale.set(1.15, 0.74, 1.05); sh.castShadow = !isC; sh.receiveShadow = true;
      rb.add(sh);
      if (i % 2 === 0) {
        for (let f = 0; f < 4; f++) {
          const fa = rngRb() * Math.PI * 2, fr = 0.25 + rngRb() * 0.42;
          const flCol = isC ? '#d6a2bc' : (f % 2 === 0 ? '#b82862' : '#d84e88');
          const bl = new THREE.Mesh(new THREE.DodecahedronGeometry(0.18 + rngRb() * 0.08, 0), new THREE.MeshStandardMaterial({ color: flCol, roughness: 0.85 }));
          bl.position.set(Math.cos(a) * rad + Math.cos(fa) * fr, 0.96 + rngRb() * 0.24, Math.sin(a) * rad + Math.sin(fa) * fr);
          rb.add(bl);
        }
      }
    }
    // Ornamental courtyard palm centerpiece
    const pTrk = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.24, 5.8, 8), new THREE.MeshStandardMaterial({ color: isC ? '#a69c92' : '#584432', roughness: 0.9 }));
    pTrk.position.y = 3.1; pTrk.castShadow = !isC;
    rb.add(pTrk);
    const fTex = createPalmFrondTexture();
    const fMat = isC ? new THREE.MeshStandardMaterial({ color: '#8da893', roughness: 0.84 }) : new THREE.MeshStandardMaterial({ map: fTex, alphaTest: 0.34, side: THREE.DoubleSide, roughness: 0.74 });
    const frGeo = new THREE.PlaneGeometry(1.5, 3.2, 1, 5);
    const fpos = frGeo.attributes.position;
    for (let vi = 0; vi < fpos.count; vi++) {
      const tt = (fpos.getY(vi) + 1.6) / 3.2;
      fpos.setY(vi, tt * 3.1);
      fpos.setZ(vi, tt * tt * 1.45);
    }
    frGeo.computeVertexNormals();
    for (let k = 0; k < 10; k++) {
      const fr = new THREE.Mesh(frGeo, fMat);
      fr.position.set(0, 5.8, 0);
      fr.rotation.order = 'YXZ';
      fr.rotation.set(k < 4 ? 0.95 : 1.38, (k / 10) * Math.PI * 2, 0);
      fr.castShadow = !isC;
      rb.add(fr);
    }
    sc.add(rb);
  }

  // 4. Gedung Radar & South SMR Tower
  const rad = placePair(radarG.scene, [255, 0, 625], -Math.PI / 2);
  animRefs.radarReal = rad.rObj.getObjectByName('Radar_Scanner');
  animRefs.radarClay = rad.cObj.getObjectByName('Radar_Scanner');
  const smr = placePair(smrG.scene, [-205, 0, 120], Math.PI / 2);
  animRefs.smrReal = smr.rObj.getObjectByName('SMR_Bar');
  animRefs.smrClay = smr.cObj.getObjectByName('SMR_Bar');

  // 5. Named Juanda Landmarks (zero overlap!)
  const landmarks = [
    ['Otoritas_Bandara',  [210, 0, 62],   -Math.PI / 2],
    ['Grha_Satu',         [252, 0, 198],  -Math.PI / 2],
    ['Masjid_AtTaqwa',    [310, 0, 145],  -Math.PI / 2],
    ['Cargo_Warehouse_A', [215, 0, -90],  -Math.PI / 2],
    ['Cargo_Warehouse_B', [218, 0, -230], -Math.PI / 2],
  ];
  for (const [nm, pos, ry] of landmarks) {
    const src = landG.scene.getObjectByName(nm);
    if (src) placePair(src, pos, ry, CLAY_PASTELS[nm] || '#c8d6cc');
  }

  // 6. Track emissive amber beacons across airport_life.glb
  const registerAmber = (root) => {
    root.traverse((o) => {
      if (o.isMesh && o.material && o.material.name === 'Mat_Amber_Beacon') {
        o.material = o.material.clone();
        o.material.emissive = new THREE.Color('#ff9800');
        animRefs.amberMats.push(o.material);
      }
    });
  };

  // 7. Normalized GSE Props (floodlights, windsocks, tugs, stairs, fuel trucks)
  const mastSrc = gseNode('Apron_Floodlight_Mast');
  const sockSrc = gseNode('Windsock_Pole');
  const tugSrc = gseNode('Pushback_Tug');
  const stairSrc = gseNode('Boarding_Stairs');
  const fuelSrc = gseNode('Fuel_Truck');
  for (const mz of [130, 245, 360, 475, 575]) if (mastSrc) placePair(mastSrc, [96, 0, mz], -Math.PI / 2, '#b8c4cf', true);
  for (const mz of [-280, -140, 0]) if (mastSrc) placePair(mastSrc, [-96, 0, mz], Math.PI / 2, '#b8c4cf', true);
  if (sockSrc) {
    placePair(sockSrc, [38, 0, 660], 0.4, '#e6b89e', true);
    placePair(sockSrc, [-38, 0, -520], 0.4, '#e6b89e', true);
  }
  for (const tz of [295, 392, 465]) {
    if (tugSrc) placePair(tugSrc, [126, 0, tz], Math.PI * 0.5, '#dfe2a6', true);
    if (stairSrc) placePair(stairSrc, [170, 0, tz + 16], 0.2, '#c8d6e4', true);
  }
  if (fuelSrc) {
    placePair(fuelSrc, [150.5, 0, 339.6], Math.PI * 0.5, '#e6c8b2', true);
    placePair(fuelSrc, [146, 0, 459], -Math.PI * 0.5, '#e6c8b2', true);
    placePair(fuelSrc, [-122, 0, -110], 0.6, '#e6c8b2', true);
  }

  // 8. Hero Docked Garuda B737-800s + REAL B737-800 Clones with 2K Lion Air & Citilink Liveries!
  const dockedGarudaPositions = [[148, 0, 368], [148, 0, 438]];
  for (const pos of dockedGarudaPositions) {
    const p = placePair(b737G.scene, pos, -Math.PI / 2, '#c6dad4');
    p.rObj.traverse((o) => { if (o.isMesh && o.material && o.material.name.includes('Fuselage')) o.material.envMapIntensity = 0.85; });
    addContactShadow(realScene, pos[0], pos[2], 38, 42, 0.44);
  }

  // Curved yellow GPU power cables snaking cleanly across the apron from GPU carts to nose belly receptacles
  const cableMatReal = new THREE.MeshStandardMaterial({ color: '#f2c200', roughness: 0.42, metalness: 0.08 });
  const cableMatClay = new THREE.MeshStandardMaterial({ color: '#e6da88', roughness: 0.82 });
  const gpuCables = [
    [
      new THREE.Vector3(138.9, 0.55, 355.4),
      new THREE.Vector3(141.4, 0.06, 356.2),
      new THREE.Vector3(147.8, 0.06, 357.8),
      new THREE.Vector3(154.6, 0.06, 359.8),
      new THREE.Vector3(158.6, 0.06, 363.8),
      new THREE.Vector3(159.8, 0.45, 366.2),
      new THREE.Vector3(160.2, 1.65, 367.2),
    ],
    [
      new THREE.Vector3(158.0, 0.55, 429.0),
      new THREE.Vector3(158.4, 0.06, 430.8),
      new THREE.Vector3(159.2, 0.06, 433.6),
      new THREE.Vector3(159.9, 0.48, 436.1),
      new THREE.Vector3(160.2, 1.65, 437.2),
    ],
  ];
  for (const pts of gpuCables) {
    const curve = new THREE.CatmullRomCurve3(pts);
    const tubeGeo = new THREE.TubeGeometry(curve, 36, 0.07, 8, false);
    const rCable = new THREE.Mesh(tubeGeo, cableMatReal); rCable.castShadow = true; realScene.add(rCable);
    const cCable = new THREE.Mesh(tubeGeo, cableMatClay); clayScene.add(cCable);
  }

  // Pushback Tug + yellow/orange steel towbar cleanly connected to docked Garuda nose gear [161.06, 0.34, 368.0]!
  if (tugSrc) {
    const tugPos = [165.2, 0, 365.4];
    const nosePt = new THREE.Vector3(161.06, 0.34, 368.0);
    const hitchPt = new THREE.Vector3(164.1, 0.34, 366.05);
    const dx = nosePt.x - tugPos[0], dz = nosePt.z - tugPos[2];
    const tugYaw = Math.atan2(dx, dz); // face towbar toward nose gear, clear of T1 garbarata at z=372!
    const pbTug = placePair(tugSrc, tugPos, tugYaw, '#dfe2a6', true);
    attachContactShadow(pbTug.rObj, 5.4, 3.6, 0.44);
    const barVec = new THREE.Vector3().subVectors(nosePt, hitchPt);
    const barLen = barVec.length();
    const barGeo = new THREE.CylinderGeometry(0.085, 0.085, barLen, 10);
    const barMid = new THREE.Vector3().addVectors(nosePt, hitchPt).multiplyScalar(0.5);
    const barQuat = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), barVec.clone().normalize());
    for (const [sc, colHex] of [[realScene, '#f47b1c'], [clayScene, '#e6b898']]) {
      const bar = new THREE.Mesh(barGeo, new THREE.MeshStandardMaterial({ color: colHex, roughness: 0.38, metalness: 0.55 }));
      bar.position.copy(barMid); bar.quaternion.copy(barQuat);
      if (sc === realScene) bar.castShadow = true;
      sc.add(bar);
    }
  }

  // Parked Lion Air & Citilink B737-800s using cloned real b737_garuda.glb with 2K textures (never mutating hero Garuda!)
  const fleetLiveries = {
    lion: { Fuselage_Livery: lionFus, Tail_Livery: lionTail, Winglet_Livery: lionWinglet },
    citilink: { Fuselage_Livery: citiFus, Tail_Livery: citiTail, Winglet_Livery: citiWinglet },
  };
  const parkSpecs = [
    [[148, 0, 268], -Math.PI / 2, 'citilink'],
    [[148, 0, 316], -Math.PI / 2, 'lion'],
    [[148, 0, 496], -Math.PI / 2, 'lion'],
    [[-148, 0, -205], Math.PI / 2, 'citilink'],
    [[-148, 0, -135], Math.PI / 2, 'lion'],
    [[-148, 0, -68], Math.PI / 2, 'citilink'],
  ];
  for (const [pos, ry, carrier] of parkSpecs) {
    const rJ = b737G.scene.clone(true);
    rJ.position.set(...pos); rJ.rotation.y = ry;
    const liv = fleetLiveries[carrier];
    rJ.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true; o.receiveShadow = true;
      if (o.material) {
        const mName = o.material.name || '';
        const newTex = liv[mName];
        if (newTex) {
          o.material = o.material.clone();
          o.material.map = newTex;
          o.material.envMapIntensity = 0.85;
          o.material.needsUpdate = true;
        }
      }
    });
    realScene.add(rJ);
    addContactShadow(realScene, pos[0], pos[2], 38, 42, 0.42);
    const cJ = makeClayClone(b737G.scene, '#cfd6dc');
    cJ.position.set(...pos); cJ.rotation.y = ry;
    clayScene.add(cJ);
  }

  // 9. Living People: Waving Marshallers in clear open apron foreground, Ramp Crew, AirNav Staff & Passengers!
  const marshSrc = lifeNode('Marshaller_Root');
  if (marshSrc) {
    [[136.5, 0, 362.5, -Math.PI * 0.62, 0.0], [160.0, 0, 438.0, -Math.PI * 0.5, 1.4]].forEach(([x, y, z, ry, ph]) => {
      const m = placePair(marshSrc, [x, y, z], ry, '#e6e49e');
      attachContactShadow(m.rObj, 1.4, 1.4, 0.46);
      m.rObj.traverse((o) => {
        if (o.isMesh && o.material && o.material.name === 'Mat_Marshalling_Wand') {
          o.material = o.material.clone();
          o.material.emissive = new THREE.Color('#ff2e08');
          o.material.emissiveIntensity = 8.5;
        }
      });
      animRefs.marshallers.push({
        armL: m.rObj.getObjectByName('Marshaller_Arm_L'),
        armR: m.rObj.getObjectByName('Marshaller_Arm_R'),
        phase: ph,
      });
    });
  }
  const crewO = lifeNode('Crew_Tech_Orange');
  const crewY = lifeNode('Crew_Tech_Yellow');
  const crewCoords = [
    [152, 356, 0.4], [156, 362, 1.8], [148, 378, -0.8], [138, 372, 2.2],
    [154, 424, 0.9], [146, 448, -1.2], [134, 434, 1.5], [162, 386, -0.4],
    [164, 344, 0.8], [156, 310, 2.0], [144, 298, 0.3], [148, 274, -0.5],
    [146, 492, 1.1], [136, 482, -1.6], [128, 360, 0.2], [172, 368, 3.1],
    [-144, -142, 0.4], [-138, -124, 2.1],
  ];
  crewCoords.forEach(([x, z, ry], i) => {
    const src = i % 2 === 0 ? crewO : crewY;
    if (src) {
      const cr = placePair(src, [x, 0, z], ry, i % 2 === 0 ? '#eab090' : '#e6e49e');
      attachContactShadow(cr.rObj, 1.25, 1.25, 0.42);
    }
  });

  const passList = [lifeNode('Passenger_A'), lifeNode('Passenger_B'), lifeNode('Passenger_C')].filter(Boolean);
  const rngPass = mulberry32(8888);
  // 36 existing passengers + 16 extra right along the canopy drop-off curb (x=240.2..243.0, z=295..445)!
  for (let i = 0; i < 52; i++) {
    const isExtra = i >= 36;
    const src = passList[i % passList.length];
    const px = isExtra ? 240.2 + rngPass() * 2.8 : 238.8 + rngPass() * 3.4;
    const pz = isExtra ? 295 + rngPass() * 150 : 285 + rngPass() * 210;
    const dir = i % 2 === 0 ? 1 : -1;
    const p = placePair(src, [px, 0, pz], dir > 0 ? 0 : Math.PI, '#c8d6e4');
    attachContactShadow(p.rObj, 1.1, 1.1, 0.36);
    if (i < 18 || (isExtra && i < 46)) {
      animRefs.walkers.push({
        rObj: p.rObj, cObj: p.cObj, x0: px, z0: pz, dir,
        spd: 0.9 + rngPass() * 0.55,
        minZ: isExtra ? 292 : 280,
        maxZ: isExtra ? 450 : 500,
      });
    }
  }
  // 4 walking/standing uniformed AirNav staff near the AOB podium entrance [170..176, 0, 144..152]
  if (ctrlSrc) {
    const staffDefs = [
      [172.0, 146.5, 1, 0.72],
      [174.5, 149.2, -1, 0.65],
      [171.2, 151.0, 1, 0.0],
      [176.2, 144.8, -1, 0.0],
    ];
    staffDefs.forEach(([sx, sz, dir, spd]) => {
      const sp = placePair(ctrlSrc, [sx, 0, sz], dir > 0 ? 0 : Math.PI, '#c0d6e8');
      attachContactShadow(sp.rObj, 1.1, 1.1, 0.38);
      if (spd > 0) animRefs.walkers.push({ rObj: sp.rObj, cObj: sp.cObj, x0: sx, z0: sz, dir, spd, minZ: 141, maxZ: 155 });
    });
  }

  // 10. Airport Vehicles, Apron Buses, Baggage Train, Follow-Me, Belt Loaders, HiLifts, Cones!
  const busSrc = lifeNode('Apron_Bus');
  const fmSrc = lifeNode('FollowMe_Car');
  const tracSrc = lifeNode('Baggage_Tractor');
  const cartSrc = lifeNode('Baggage_Cart');
  const beltSrc = lifeNode('Belt_Loader');
  const catSrc = lifeNode('Catering_HiLift');
  const gpuSrc = lifeNode('GPU_Cart');
  const coneSrc = lifeNode('Safety_Cone');

  if (busSrc) {
    [[112, 300, 1, 8.2], [116, 480, -1, 7.6]].forEach(([x, z, dir, spd]) => {
      const b = placePair(busSrc, [x, 0, z], dir > 0 ? 0 : Math.PI, '#b8d4e6');
      registerAmber(b.rObj);
      attachContactShadow(b.rObj, 4.2, 12.6, 0.44);
      animRefs.apronBuses.push({ rObj: b.rObj, cObj: b.cObj, z0: z, dir, spd, minZ: 180, maxZ: 540 });
    });
  }
  if (fmSrc) {
    const fm = placePair(fmSrc, [58, 0, 505], Math.PI, '#ebe0a2');
    registerAmber(fm.rObj);
    attachContactShadow(fm.rObj, 3.0, 5.4, 0.42);
    animRefs.followMe = fm;
  }
  if (tracSrc && cartSrc) {
    const t0 = placePair(tracSrc, [176.5, 0, 345], 0, '#dfe2a6');
    registerAmber(t0.rObj);
    attachContactShadow(t0.rObj, 2.4, 3.6, 0.40);
    animRefs.baggageTrain.push({ rObj: t0.rObj, cObj: t0.cObj, offset: 0 });
    for (let k = 1; k <= 3; k++) {
      const ct = placePair(cartSrc, [176.5, 0, 345 - k * 3.8], 0, '#e2b8b8');
      attachContactShadow(ct.rObj, 2.2, 3.2, 0.36);
      animRefs.baggageTrain.push({ rObj: ct.rObj, cObj: ct.cObj, offset: -k * 3.8 });
    }
  }
  // Turnaround equipment on the starboard side of every docked 737. T1 jets park nose +X, so
  // starboard is +Z: loaders and trucks face -Z with their high end at the hold or galley door.
  const uldSrc = lifeNode('ULD_Dolly');
  const serve = (src, x, z, ry, clay, sx, sz) => {
    if (!src) return;
    const o = placePair(src, [x, 0, z], ry, clay);
    registerAmber(o.rObj);
    attachContactShadow(o.rObj, sx, sz, 0.42);
  };
  for (const [gx, gz, d] of [[148, 268, 1], [148, 316, 1], [148, 368, 1], [148, 438, 1], [148, 496, 1], [-148, -205, -1], [-148, -135, -1], [-148, -68, -1]]) {
    const face = d > 0 ? Math.PI : 0;
    serve(beltSrc, gx - 7 * d, gz + 6.2 * d, face, '#dfe2a6', 2.8, 7.6);
    serve(beltSrc, gx + 9.5 * d, gz + 6.2 * d, face, '#dfe2a6', 2.8, 7.6);
    serve(catSrc, gx - 13.6 * d, gz + 6.3 * d, face, '#dce2e8', 3.2, 8.8);
    serve(tracSrc, gx - 10.2 * d, gz + 17.4 * d, d > 0 ? 0 : Math.PI, '#dfe2a6', 2.2, 3.6);
    for (let k = 0; k < 3; k++) serve(cartSrc, gx - 10.2 * d, gz + (13.4 - k * 3.7) * d, d > 0 ? 0 : Math.PI, '#e2b8b8', 2.2, 3.4);
  }
  // Staging rows between stands
  for (const sz of [342, 403, 467]) {
    for (let k = 0; k < 4; k++) serve(uldSrc, 133 + k * 3.1, sz, 0, '#ccd6dc', 2.8, 2.6);
    for (let k = 0; k < 3; k++) serve(cartSrc, 160 + k * 2.4, sz - 1, 0, '#e2b8b8', 2.2, 3.4);
  }
  // Remote-bus and equipment park along the terminal face
  const parkX = 187;
  for (const [src, z] of [[busSrc, 292], [busSrc, 296], [busSrc, 300], [tugSrc, 322], [tugSrc, 326], [tracSrc, 329], [tracSrc, 331.6],
    [catSrc, 388], [catSrc, 392], [fmSrc, 396], [busSrc, 414], [busSrc, 418], [tracSrc, 442], [tracSrc, 444.6], [tugSrc, 448]]) {
    serve(src, parkX, z, -Math.PI * 0.5, '#c8d6e4', 3.2, 6.5);
  }
  if (gpuSrc) [[138, 355, 0.4], [158, 429, 0.2], [148, 319, 0.5], [-148, -128, -0.5]].forEach(([x, z, ry]) => {
    const g = placePair(gpuSrc, [x, 0, z], ry, '#ebe0a2');
    attachContactShadow(g.rObj, 2.2, 3.8, 0.44);
  });
  if (coneSrc) {
    for (const gz of [368, 438, 316, 268]) {
      for (const ox of [-11, -3, 7]) {
        placePair(coneSrc, [148 + ox, 0, gz + 16.5], 0, '#e8b090');
        placePair(coneSrc, [148 + ox, 0, gz - 16.5], 0, '#e8b090');
      }
    }
  }

  // 11. Landside Signage, Streetlamps, Animated Cars & Buses (Inner + Outer Boulevard!), AirNav SUVs & Parking Lot!
  const signSrc = lifeNode('Taxiway_Sign_N5');
  if (signSrc) {
    for (const sz of [520, 415, 255]) placePair(signSrc, [34.5, 0, sz], -Math.PI / 2, '#d8c88a');
    placePair(signSrc, [-31.0, 0, 526], -Math.PI * 0.22, '#d8c88a');
  }
  const lampSrc = lifeNode('Street_Lamp_Double');
  if (lampSrc) {
    for (let z = 250; z <= 530; z += 28) placePair(lampSrc, [263.2, 0, z], 0, '#b8c4cf');
  }
  const gantrySrc = lifeNode('Highway_Gantry_Sign');
  if (gantrySrc) placePair(gantrySrc, [275.2, 0, 312], 0, '#9cb8b0');

  const carModels = ['Car_MPV_Silver', 'Car_Taxi_Blue', 'Car_SUV_Dark', 'Car_MPV_Silver', 'Car_Hatch_White', 'Car_Van_White', 'Car_MPV_Silver', 'Car_SUV_Dark']
    .map(lifeNode).filter(Boolean);
  const CAR_COLOURS = ['#e9eaea', '#1c1e21', '#8e9296', '#e9eaea', '#54585d', '#7a1518', '#c9ccce', '#1b2f52', '#6b5a48'];
  const placeCar = (src, pos, ry, i) => {
    const c = placePair(src, pos, ry, '#b8c8d8');
    if (src.name !== 'Car_Taxi_Blue') repaint(c.rObj, CAR_COLOURS[(i * 5 + 2) % CAR_COLOURS.length]);
    attachContactShadow(c.rObj, 2.6, 5.2, 0.44);
    return c;
  };
  const rngCar = mulberry32(5544);
  const wrapZ0 = (zAt10p8, dir, spd, minZ = 205, maxZ = 565) => {
    const span = maxZ - minZ;
    return minZ + ((((zAt10p8 - dir * spd * 10.8) - minZ) % span) + span) % span;
  };
  // 8 animated vehicles on INNER drop-off road (247.5 & 254.0)
  const innerTargets = [312, 338, 366, 398, 434, 468, 508, 276];
  for (let i = 0; i < 8; i++) {
    const src = carModels[i % carModels.length];
    const lane = i % 2;
    const x = lane === 0 ? 249.6 : 255.6;
    const dir = lane === 0 ? 1 : -1;
    const spd = 5.5 + rngCar() * 2.5;
    const z0 = wrapZ0(innerTargets[i], dir, spd);
    const c = placeCar(src, [x, 0, z0], dir > 0 ? 0 : Math.PI, i);
    animRefs.movingCars.push({ rObj: c.rObj, cObj: c.cObj, x0: x, z0, dir, spd, minZ: 205, maxZ: 565 });
  }
  // 12 animated cars on OUTER 3-lane boulevard (x=270.2, 275.2, 280.2) — 6 right under/near gantry & crosswalk at t=10.8s!
  const outerCarSpecs = [
    [275.2, 294, 8.6], [280.2, 303, 9.4], [270.2, 307, 8.2],
    [275.2, 322, 9.2], [280.2, 338, 10.0], [270.2, 358, 8.8],
    [275.2, 378, 9.5], [280.2, 398, 9.0], [270.2, 422, 8.4],
    [275.2, 452, 9.8], [280.2, 484, 8.9], [270.2, 518, 9.2],
  ];
  outerCarSpecs.forEach(([x, zAt10p8, spd], i) => {
    const src = carModels[(i + 1) % carModels.length];
    const z0 = wrapZ0(zAt10p8, 1, spd);
    const c = placeCar(src, [x, 0, z0], 0, i + 3);
    animRefs.movingCars.push({ rObj: c.rObj, cObj: c.cObj, x0: x, z0, dir: 1, spd, minZ: 205, maxZ: 565 });
  });
  // Cars stopped at the kerb dropping passengers off, trolleys on the promenade, scooters in traffic
  for (let i = 0, z = 262; z < 520; i++, z += 6.4 + rngCar() * 5) placeCar(carModels[(i * 3 + 1) % carModels.length], [245.6, 0, z], 0, i + 7);
  const trolleySrc = lifeNode('Trolley_Row');
  if (trolleySrc) for (const z of [286, 318, 352, 384, 418, 452]) placePair(trolleySrc, [237.4, 0.04, z], 0, '#c8d0d6');
  const riderSrc = lifeNode('Scooter_Rider');
  const JACKETS = ['#1f6b35', '#26282c', '#23406e', '#6d6f72', '#7a2326'];
  if (riderSrc) {
    [[272.8, 289, 9.6], [282.2, 297, 10.4], [277.8, 312, 9.9], [268.6, 326, 9.0], [282.3, 330, 10.2], [272.7, 345, 9.4], [277.7, 366, 10.1], [268.7, 392, 9.3]]
      .forEach(([x, zAt10p8, spd], i) => {
        const z0 = wrapZ0(zAt10p8, 1, spd);
        const c = placePair(riderSrc, [x, 0, z0], 0, '#d8c4b0');
        repaint(c.rObj, ['#b3171b', '#e6e7e8', '#1b1d20', '#1d3f86'][i % 4]);
        c.rObj.traverse((o) => { if (o.isMesh && o.material.name === 'Jacket') { o.material = o.material.clone(); o.material.color.set(JACKETS[i % JACKETS.length]); } });
        attachContactShadow(c.rObj, 1.0, 2.1, 0.42);
        animRefs.movingCars.push({ rObj: c.rObj, cObj: c.cObj, x0: x, z0, dir: 1, spd, minZ: 205, maxZ: 565 });
      });
  }
  const juandaSign = lifeNode('Juanda_Sign');
  if (juandaSign) placePair(juandaSign, [263.2, 0.2, 324], Math.PI, '#dca6a6');
  const damriSrc = lifeNode('Bus_Damri');
  // 2 animated Apron/Damri shuttle buses on OUTER boulevard (1 bus clearly past gantry at t=10.8s!)
  if (busSrc) {
    [[270.2, 330, 7.2], [280.2, 434, 6.8]].forEach(([x, zAt10p8, spd]) => {
      const z0 = wrapZ0(zAt10p8, 1, spd);
      const b = placePair(damriSrc || busSrc, [x, 0, z0], 0, '#b8d4e6');
      attachContactShadow(b.rObj, 4.2, 12.6, 0.44);
      animRefs.boulevardBuses.push({ rObj: b.rObj, cObj: b.cObj, x0: x, z0, dir: 1, spd, minZ: 205, maxZ: 565 });
    });
  }
  // 4 parked AirNav staff SUVs/MPVs in courtyard bays [154, 0, 125.5..137.5]
  const staffCarModels = [lifeNode('Car_SUV_Dark'), lifeNode('Car_MPV_Silver'), lifeNode('Car_Hatch_White'), lifeNode('Car_SUV_Dark')].filter(Boolean);
  [125.5, 129.5, 133.5, 137.5].forEach((bz, i) => {
    const src = staffCarModels[i % staffCarModels.length];
    if (src) {
      const sc = placePair(src, [154.0, 0, bz], Math.PI * 0.5, '#b8c8d8');
      attachContactShadow(sc.rObj, 2.7, 5.2, 0.40);
    }
  });
  // Parking lot: instanced so a full-looking lot costs a handful of draw calls
  const parkShSpots = [];
  const stalls = new Map(carModels.map((m) => [m, []]));
  for (const bx of [293.8, 301.2, 315.4, 322.8, 337.1, 344.5, 358.8, 366.2]) {
    for (let k = 0; k < 102; k++) {
      if (rngCar() > 0.36) continue;
      const bz = 252.0 + k * 2.69;
      stalls.get(carModels[Math.floor(rngCar() * carModels.length)]).push([bx + (rngCar() - 0.5) * 0.5, bz, (rngCar() < 0.5 ? 0.5 : -0.5) * Math.PI]);
      parkShSpots.push([bx, bz]);
    }
  }
  const parkClayMat = new THREE.MeshStandardMaterial({ color: '#c4ced8', roughness: 0.82 });
  const parkCol = new THREE.Color();
  for (const [src, spots] of stalls) {
    if (!spots.length) continue;
    src.traverse((o) => {
      if (!o.isMesh) return;
      const painted = PAINTED.test(o.material.name) && src.name !== 'Car_Taxi_Blue';
      const mat = painted ? o.material.clone() : o.material;
      if (painted) { mat.color.set('#ffffff'); mat.metalness = 0.15; }
      const real = new THREE.InstancedMesh(o.geometry, mat, spots.length);
      const clay = new THREE.InstancedMesh(o.geometry, parkClayMat, spots.length);
      spots.forEach(([x, z, ry], i) => {
        dummy.position.set(x, 0, z); dummy.rotation.set(0, ry, 0); dummy.scale.set(1, 1, 1); dummy.updateMatrix();
        real.setMatrixAt(i, dummy.matrix); clay.setMatrixAt(i, dummy.matrix);
        if (painted) real.setColorAt(i, parkCol.set(CAR_COLOURS[(i * 7 + 1) % CAR_COLOURS.length]));
      });
      real.receiveShadow = true;
      realScene.add(real); clayScene.add(clay);
    });
  }
  if (parkShSpots.length > 0) {
    const pShMesh = new THREE.InstancedMesh(
      new THREE.PlaneGeometry(5.2, 2.7),
      new THREE.MeshBasicMaterial({ map: shadowBlobTex, transparent: true, depthWrite: false, opacity: 0.38 }),
      parkShSpots.length
    );
    parkShSpots.forEach(([px, pz], i) => {
      dummy.position.set(px, 0.032, pz);
      dummy.rotation.set(-Math.PI / 2, 0, 0);
      dummy.scale.set(1, 1, 1);
      dummy.updateMatrix();
      pShMesh.setMatrixAt(i, dummy.matrix);
    });
    realScene.add(pShMesh);
  }

  // 12. East Java Kampung Sedati Terracotta Houses + 2 Tight Departure-Sawah Village Clusters w/ Village Mosques!
  const khA = lifeNode('Kampung_House_A');
  const khB = lifeNode('Kampung_House_B');
  const rngK = mulberry32(7171);
  for (let i = 0; i < 48; i++) {
    const side = i < 26 ? 1 : -1;
    const kx = side > 0 ? 408 + rngK() * 260 : -(310 + rngK() * 240);
    const kz = side > 0 ? -420 + rngK() * 980 : -650 + rngK() * 1150;
    if (side > 0 && kx < 440 && kz > 230 && kz < 560) continue;
    if (kz < -400) continue; // keep departure sawah open except tight Kampung clusters below!
    const src = i % 2 === 0 ? khA : khB;
    if (src) placePair(src, [kx, 0, kz], Math.floor(rngK() * 4) * Math.PI * 0.5, '#d8b0a0');
  }

  function addVillageCluster(cx, cz, isEast) {
    const roadMatReal = new THREE.MeshStandardMaterial({ color: '#383b40', roughness: 0.88 });
    const roadMatClay = new THREE.MeshStandardMaterial({ color: '#4c535e', roughness: 0.90 });
    const dashMat = new THREE.MeshBasicMaterial({ color: '#e6eaee' });
    // Narrow paved rural road cutting cleanly through kampung
    addPlane(realScene, 94, 7.5, cx, 0.032, cz, roadMatReal, true);
    addPlane(clayScene, 94, 7.5, cx, 0.032, cz, roadMatClay, true);
    for (let dx = -40; dx <= 40; dx += 12) addPlane(realScene, 5, 0.35, cx + dx, 0.04, cz, dashMat, false);
    // Tiny village cars moving along rural road
    for (let ci = 0; ci < 3; ci++) {
      const src = carModels[ci % carModels.length];
      if (!src) continue;
      const dir = ci % 2 === 0 ? 1 : -1;
      const p0 = cx - 34 + ci * 28;
      const vc = placePair(src, [p0, 0, cz + dir * 1.8], dir > 0 ? Math.PI * 0.5 : -Math.PI * 0.5, '#c4ced8');
      attachContactShadow(vc.rObj, 2.7, 5.2, 0.38);
      animRefs.kampungCars.push({ rObj: vc.rObj, cObj: vc.cObj, p0, dir, spd: 5.5 + ci * 1.1, min: cx - 44, max: cx + 44, axis: 'x' });
    }
    // Tight terracotta houses lining both sides of the rural village road
    const slots = [
      [-34, -15, 0], [-18, -16, 0], [18, -16, 0], [34, -15, 0],
      [-34, 15, Math.PI], [-18, 16, Math.PI], [0, 17, Math.PI], [18, 16, Math.PI], [34, 15, Math.PI],
      [-28, -30, Math.PI * 0.5], [26, -30, -Math.PI * 0.5], [-10, 31, 0], [12, 31, 0],
    ];
    slots.forEach(([ox, oz, ry], i) => {
      const src = (i + (isEast ? 0 : 1)) % 2 === 0 ? khA : khB;
      if (src) placePair(src, [cx + ox, 0, cz + oz], ry, '#dfb0a4');
    });
    // Procedural East Java Village Mosque (cream walls, silver/emerald dome & twin slender minarets!)
    for (const [sc, isC] of [[realScene, false], [clayScene, true]]) {
      const mq = new THREE.Group();
      mq.position.set(cx, 0, cz - 19.5);
      const wallM = new THREE.MeshStandardMaterial({ color: isC ? '#e2dfd6' : '#eee9dc', roughness: 0.84 });
      const domeM = new THREE.MeshStandardMaterial({ color: isC ? '#9cc4b4' : (isEast ? '#1b8a5a' : '#cfd8e0'), metalness: isC ? 0.05 : 0.68, roughness: isC ? 0.78 : 0.24 });
      const goldM = new THREE.MeshStandardMaterial({ color: isC ? '#e2d89c' : '#efc644', metalness: isC ? 0.1 : 0.85, roughness: 0.25 });
      const hall = new THREE.Mesh(new THREE.BoxGeometry(14, 6.2, 13), wallM);
      hall.position.y = 3.1; hall.castShadow = !isC; hall.receiveShadow = true;
      const trim = new THREE.Mesh(new THREE.BoxGeometry(15.2, 0.75, 14.2), domeM);
      trim.position.y = 6.3; trim.castShadow = !isC;
      const drum = new THREE.Mesh(new THREE.CylinderGeometry(4.0, 4.3, 1.8, 20), wallM);
      drum.position.y = 7.4;
      const dome = new THREE.Mesh(new THREE.SphereGeometry(4.1, 20, 14, 0, Math.PI * 2, 0, Math.PI * 0.62), domeM);
      dome.position.y = 8.0; dome.castShadow = !isC;
      const spire = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.18, 2.8, 8), goldM);
      spire.position.y = 13.0;
      mq.add(hall, trim, drum, dome, spire);
      for (const mx of [-7.8, 7.8]) {
        const min = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.92, 17.5, 12), wallM);
        min.position.set(mx, 8.75, 5.2); min.castShadow = !isC;
        const cap = new THREE.Mesh(new THREE.SphereGeometry(0.85, 12, 10), domeM);
        cap.position.set(mx, 17.8, 5.2);
        const pin = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.10, 1.8, 6), goldM);
        pin.position.set(mx, 19.3, 5.2);
        mq.add(min, cap, pin);
      }
      sc.add(mq);
    }
  }
  addVillageCluster(140, -680, true);
  addVillageCluster(-190, -820, false);

  // 13. HERO GARUDA INDONESIA BOEING 737-800 (PK-GNI) ON RWY 28!
  const heroReal = b737G.scene.clone(true);
  heroReal.traverse((obj) => {
    if (!obj.isMesh || !obj.material) return;
    obj.castShadow = true; obj.receiveShadow = true;
    const mat = obj.material, nm = mat.name || '';
    if (nm.includes('Fuselage') || nm.includes('Tail') || nm.includes('Winglet') || nm.includes('Nacelle')) {
      mat.envMapIntensity = 0.88;
    } else if (nm === 'Light_Landing') {
      mat.emissive = new THREE.Color('#fffbe8'); mat.emissiveIntensity = 12.0;
    } else if (nm === 'Light_Strobe') {
      mat.emissive = new THREE.Color('#f4faff'); mat.emissiveIntensity = 10.0; animRefs.strobeMats.push(mat);
    } else if (nm === 'Light_Beacon') {
      mat.emissive = new THREE.Color('#ff1c1c'); mat.emissiveIntensity = 8.0; animRefs.beaconMats.push(mat);
    } else if (nm === 'Light_Nav_Red') {
      mat.emissive = new THREE.Color('#ff2218'); mat.emissiveIntensity = 7.0;
    } else if (nm === 'Light_Nav_Green') {
      mat.emissive = new THREE.Color('#18ff64'); mat.emissiveIntensity = 7.0;
    } else if (nm === 'Cockpit_Glass' || nm === 'Metal_Chrome') {
      mat.envMapIntensity = 1.35;
    }
  });
  heroRealRoot.add(heroReal);

  // Subtle CFM56-7B Jet Exhaust Heat Shimmer Cones extending aft (+Z) from Engine_Nacelles (±4.75, 1.46, -2.0)!
  const plumeGeo = new THREE.CylinderGeometry(0.54, 1.18, 7.0, 20, 1, true);
  // Shift top (narrow nozzle exit) to y=0, bottom (wide aft tail) to y=-7, then rotate +X=90deg -> nozzle at z=0, aft at +Z!
  plumeGeo.translate(0, -3.5, 0);
  plumeGeo.rotateX(-Math.PI / 2);
  for (const sgn of [-1, 1]) {
    const pMat = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      uniforms: { uIntensity: { value: 0.16 }, uTime: { value: 0.0 } },
      vertexShader: `varying vec2 vUv; varying vec3 vNorm; varying vec3 vView; void main(){ vUv = uv; vec4 mv = modelViewMatrix * vec4(position, 1.0); vNorm = normalize(normalMatrix * normal); vView = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }`,
      fragmentShader: /* glsl */`
        uniform float uIntensity;
        uniform float uTime;
        varying vec2 vUv;
        varying vec3 vNorm;
        varying vec3 vView;
        void main() {
          float axial = vUv.y; // 1.0 at nozzle exit, 0.0 at aft tail
          float edge = pow(abs(dot(normalize(vNorm), normalize(vView))), 1.45);
          float shimmer = 0.85 + 0.15 * sin(axial * 24.0 - uTime * 28.0);
          float fade = smoothstep(0.0, 0.72, axial) * smoothstep(1.0, 0.90, axial);
          vec3 col = mix(vec3(0.86, 0.92, 1.0), vec3(1.0, 0.82, 0.56), smoothstep(0.35, 1.0, axial));
          gl_FragColor = vec4(col * (fade * edge * shimmer * uIntensity), 1.0);
        }
      `,
    });
    const pm = new THREE.Mesh(plumeGeo, pMat);
    pm.position.set(4.75 * sgn, 1.46, -1.6);
    pm.visible = false;
    heroRealRoot.add(pm);
    animRefs.jetPlumes.push({ mesh: pm, mat: pMat });
  }

  // Landing Light Lens Flare Sprites (wing-root ±2.40, 2.16, -5.36 & nose gear 0, 1.03, -13.26)!
  const flareTex = createFlareTexture();
  const flareDefs = [
    { pos: [-2.40, 2.16, -5.42], sc: 3.4, isNose: false },
    { pos: [ 2.40, 2.16, -5.42], sc: 3.4, isNose: false },
    { pos: [ 0.00, 1.03, -13.34], sc: 2.8, isNose: true },
  ];
  for (const fd of flareDefs) {
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({
      map: flareTex, transparent: true, opacity: 0.78, blending: THREE.AdditiveBlending, depthWrite: false, fog: false,
    }));
    sp.position.set(...fd.pos);
    sp.scale.set(fd.sc, fd.sc * 0.75, 1);
    sp.visible = false;
    heroRealRoot.add(sp);
    animRefs.landingFlares.push({ sp, isNose: fd.isNose });
  }

  const heroClay = makeClayClone(heroReal);
  heroClayRoot.add(heroClay);

  animRefs.realFanL = heroReal.getObjectByName('Fan_L');
  animRefs.realFanR = heroReal.getObjectByName('Fan_R');
  animRefs.clayFanL = heroClay.getObjectByName('Fan_L');
  animRefs.clayFanR = heroClay.getObjectByName('Fan_R');
  animRefs.realGearN = heroReal.getObjectByName('Gear_Nose');
  animRefs.realGearML = heroReal.getObjectByName('Gear_Main_L');
  animRefs.realGearMR = heroReal.getObjectByName('Gear_Main_R');
  animRefs.realDoorsN = heroReal.getObjectByName('GearDoors_Nose');
  animRefs.realWheelsN = heroReal.getObjectByName('Wheels_Nose');
  animRefs.realWheelsML = heroReal.getObjectByName('Wheels_MLG_L');
  animRefs.realWheelsMR = heroReal.getObjectByName('Wheels_MLG_R');

  detailRealScene(realScene);

  // Warm-render Pass 1, Wipe & Pass 2 to compile all shaders cleanly
  window.seek(0.0);
  window.seek(WIPE_START + 0.6);
  window.seek(0.0);
  window.__READY__ = true;

  if (new URLSearchParams(location.search).get('headless') !== '1') {
    const start = performance.now();
    const tick = () => {
      window.seek(((performance.now() - start) / 1000) % DURATION);
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
}

init().catch((err) => {
  console.error('INIT_ERROR:', err);
  window.__INIT_ERROR__ = String(err);
});

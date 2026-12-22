import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';

// ============================================================================
// CONSTANTS & DETERMINISTIC HELPERS
// ============================================================================
const WIDTH = 720;
const HEIGHT = 1280;
const DURATION = 20.0;
const DROP_TIME = 7.60;
const SPEED = 34.0; // m/s (~122 km/h) toward -Z
const WHEEL_RADIUS = 0.326;
const LOOP_LEN = 180.0;
const LOOP_FRONT = 125.0; // trees spawn z in [-125, +55]
const SUB_SAMPLES = 3;
const SHUTTER_HALF = 0.008; // crisp panning motion blur without multi-ghosting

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

function clamp(x, a, b) {
  return Math.max(a, Math.min(b, x));
}
function lerp(a, b, t) {
  return a + (b - a) * t;
}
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
function wrapZ(z0, dist) {
  const raw = z0 + LOOP_FRONT + dist;
  return ((raw % LOOP_LEN) + LOOP_LEN) % LOOP_LEN - LOOP_FRONT;
}

function lerpVec3(a, b, t) {
  return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
}
function catmullRomVec3(p0, p1, p2, p3, t) {
  const t2 = t * t;
  const t3 = t2 * t;
  const out = [0, 0, 0];
  for (let i = 0; i < 3; i++) {
    out[i] = 0.5 * (
      (2 * p1[i]) +
      (-p0[i] + p2[i]) * t +
      (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t2 +
      (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t3
    );
  }
  return out;
}

// ============================================================================
// RENDERER & POST-PROCESSING TARGETS
// ============================================================================
const renderer = new THREE.WebGLRenderer({
  antialias: true,
  powerPreference: 'high-performance',
  preserveDrawingBuffer: true,
});
renderer.setSize(WIDTH, HEIGHT, false);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = false;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
document.body.appendChild(renderer.domElement);

const camera = new THREE.PerspectiveCamera(44, WIDTH / HEIGHT, 0.1, 260);

// Linear HDR targets for Pass 2 shutter accumulation + bloom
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

const bloomPass = new UnrealBloomPass(
  new THREE.Vector2(WIDTH, HEIGHT),
  0.24, // crisp cinematic glow only on LED headlights & taillights
  0.40, // tight radius
  3.00  // high HDR threshold -> ZERO paint/roof/hood glare hotspots!
);
bloomPass.renderToScreen = false;

const fsScene = new THREE.Scene();
const fsCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const fsGeo = new THREE.PlaneGeometry(2, 2);

const accumMat = new THREE.ShaderMaterial({
  uniforms: {
    tDiffuse: { value: subTarget.texture },
    uWeight: { value: 1.0 / SUB_SAMPLES },
  },
  vertexShader: /* glsl */`
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = vec4(position.xy, 0.0, 1.0);
    }
  `,
  fragmentShader: /* glsl */`
    uniform sampler2D tDiffuse;
    uniform float uWeight;
    varying vec2 vUv;
    void main() {
      vec3 c = texture2D(tDiffuse, vUv).rgb;
      gl_FragColor = vec4(c * uWeight, 1.0);
    }
  `,
  blending: THREE.AdditiveBlending,
  depthTest: false,
  depthWrite: false,
  transparent: true,
});
const accumQuad = new THREE.Mesh(fsGeo, accumMat);

const finalMat = new THREE.ShaderMaterial({
  uniforms: {
    tDiffuse: { value: accumTarget.texture },
    uExposure: { value: 1.05 },
    uFlash: { value: 0.0 },
    uFade: { value: 1.0 },
  },
  vertexShader: /* glsl */`
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = vec4(position.xy, 0.0, 1.0);
    }
  `,
  fragmentShader: /* glsl */`
    uniform sampler2D tDiffuse;
    uniform float uExposure;
    uniform float uFlash;
    uniform float uFade;
    varying vec2 vUv;

    vec3 acesFilm(vec3 x) {
      const float a = 2.51;
      const float b = 0.03;
      const float c = 2.43;
      const float d = 0.59;
      const float e = 0.14;
      return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
    }

    vec3 linearToSRGB(vec3 c) {
      vec3 lo = c * 12.92;
      vec3 hi = 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055;
      return mix(lo, hi, step(vec3(0.0031308), c));
    }

    void main() {
      vec3 col = max(texture2D(tDiffuse, vUv).rgb, vec3(0.0));
      col *= uExposure;
      // Beat-drop flash boost
      col += vec3(0.92, 0.98, 1.05) * uFlash;
      // Filmic tone mapping
      col = acesFilm(col);
      // Subtle cinematic overcast teal/silver grade
      float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
      col = mix(col, col * vec3(0.96, 1.01, 1.03), 0.35 * (1.0 - smoothstep(0.4, 0.95, lum)));
      col = mix(vec3(lum), col, 1.06);
      // Mild contrast S-curve
      col = mix(col, col * col * (3.0 - 2.0 * col), 0.14);
      // Soft edge vignette
      vec2 p = vUv * 2.0 - 1.0;
      float vig = 1.0 - dot(p * vec2(0.88, 0.72), p * vec2(0.88, 0.72)) * 0.32;
      col *= clamp(vig, 0.65, 1.0);
      // End fade
      col *= uFade;
      gl_FragColor = vec4(linearToSRGB(clamp(col, 0.0, 1.0)), 1.0);
    }
  `,
  depthTest: false,
  depthWrite: false,
});
const finalQuad = new THREE.Mesh(fsGeo, finalMat);

// ============================================================================
// PROCEDURAL TEXTURE GENERATORS
// ============================================================================
function createShadowBlobTexture() {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 512;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(128, 256, 20, 128, 256, 220);
  g.addColorStop(0.0, 'rgba(0,0,0,0.62)');
  g.addColorStop(0.55, 'rgba(0,0,0,0.40)');
  g.addColorStop(0.85, 'rgba(0,0,0,0.12)');
  g.addColorStop(1.0, 'rgba(0,0,0,0.0)');
  ctx.fillStyle = g;
  ctx.save();
  ctx.scale(0.56, 1.0);
  ctx.fillRect(0, 0, 512, 512);
  ctx.restore();
  const tex = new THREE.CanvasTexture(c);
  tex.needsUpdate = true;
  return tex;
}

function createForestEnvTexture() {
  const W = 1024;
  const H = 512;
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const ctx = c.getContext('2d');
  const rng = mulberry32(4242);

  // Base vertical overcast forest gradient
  const grad = ctx.createLinearGradient(0, 0, 0, H);
  grad.addColorStop(0.00, '#c8d6d6');
  grad.addColorStop(0.18, '#a4bab9');
  grad.addColorStop(0.36, '#647f7a');
  grad.addColorStop(0.47, '#22352c');
  grad.addColorStop(0.51, '#121e19');
  grad.addColorStop(0.58, '#0b1215');
  grad.addColorStop(1.00, '#070b0e');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, W, H);

  // Overhead overcast cloud strips for natural metallic car hood/roof reflections
  for (let i = 0; i < 16; i++) {
    const x = rng() * W;
    const y = rng() * H * 0.28;
    const rx = 60 + rng() * 150;
    const ry = 18 + rng() * 40;
    const g = ctx.createRadialGradient(x, y, 4, x, y, rx);
    g.addColorStop(0, 'rgba(235,245,246,0.42)');
    g.addColorStop(1, 'rgba(235,245,246,0.0)');
    ctx.fillStyle = g;
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(1, ry / rx);
    ctx.beginPath();
    ctx.arc(0, 0, rx, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  // Horizon misty canopy silhouettes (leave bright skylight corridor straight overhead & along road axis!)
  for (let i = 0; i < 110; i++) {
    const x = rng() * W;
    const distFromCorridor = Math.min(Math.abs(x - W * 0.25), Math.abs(x - W * 0.75));
    const treeTop = H * (0.20 + rng() * 0.16) + (distFromCorridor < 90 ? 45 : 0);
    const w = 14 + rng() * 42;
    ctx.fillStyle = `rgba(${18 + Math.floor(rng() * 20)}, ${34 + Math.floor(rng() * 26)}, ${26 + Math.floor(rng() * 22)}, ${0.45 + rng() * 0.35})`;
    ctx.beginPath();
    ctx.moveTo(x - w * 0.5, H * 0.52);
    ctx.quadraticCurveTo(x, treeTop - rng() * 25, x + w * 0.5, H * 0.52);
    ctx.fill();
  }

  // Soft side light ribbons simulating road sky gaps so chrome rims & silver flanks gleam
  const ribbons = [
    { x: W * 0.12, y: H * 0.38, w: 90, h: 16, a: 0.70 },
    { x: W * 0.62, y: H * 0.36, w: 110, h: 18, a: 0.75 },
    { x: W * 0.38, y: H * 0.14, w: 180, h: 24, a: 0.90 },
    { x: W * 0.88, y: H * 0.16, w: 170, h: 22, a: 0.85 },
  ];
  for (const rb of ribbons) {
    const g = ctx.createRadialGradient(rb.x, rb.y, 2, rb.x, rb.y, rb.w);
    g.addColorStop(0, `rgba(245,252,255,${rb.a})`);
    g.addColorStop(1, 'rgba(245,252,255,0)');
    ctx.fillStyle = g;
    ctx.save();
    ctx.translate(rb.x, rb.y);
    ctx.scale(1, rb.h / rb.w);
    ctx.beginPath();
    ctx.arc(0, 0, rb.w, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  const tex = new THREE.CanvasTexture(c);
  tex.mapping = THREE.EquirectangularReflectionMapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

function createFoliageBoughTexture(variant = 0) {
  const S = 256;
  const c = document.createElement('canvas');
  c.width = S;
  c.height = S;
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, S, S);
  const rng = mulberry32(9001 + variant * 137);

  // Subtle central twig skeleton
  ctx.strokeStyle = 'rgba(28, 26, 20, 0.85)';
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(S * 0.5, S * 0.96);
  ctx.quadraticCurveTo(S * 0.48, S * 0.52, S * 0.51, S * 0.08);
  ctx.stroke();

  // Layered organic feathery pine-needle/leaf clusters
  const palettes = [
    ['#102116', '#183021', '#22422c', '#2e5236', '#1c3526'],
    ['#122519', '#1b3523', '#27462d', '#335737', '#1e3a28'],
    ['#0e1d15', '#152b1f', '#1e3c2a', '#2b4d35', '#173022'],
  ];
  const pal = palettes[variant % palettes.length];

  for (let i = 0; i < 165; i++) {
    const t = Math.pow(rng(), 0.72); // denser near base/mid, tapering toward tip
    const y = S * (0.10 + t * 0.82);
    const maxSpread = S * (0.12 + 0.34 * Math.sin(t * Math.PI * 0.92));
    const x = S * 0.5 + (rng() - 0.5) * 2 * maxSpread;
    const rx = 8 + rng() * 19;
    const ry = 4 + rng() * 10;
    const ang = (x - S * 0.5) * 0.012 + (rng() - 0.5) * 1.1;

    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(ang);
    ctx.fillStyle = pal[Math.floor(rng() * pal.length)];
    ctx.beginPath();
    ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  // Soft misty tip highlights (gives overcast light filtering through wet canopy)
  for (let i = 0; i < 36; i++) {
    const t = rng() * 0.7;
    const y = S * (0.10 + t * 0.65);
    const maxSpread = S * (0.10 + 0.28 * Math.sin(t * Math.PI));
    const x = S * 0.5 + (rng() - 0.5) * 2 * maxSpread;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate((rng() - 0.5) * 1.4);
    ctx.fillStyle = `rgba(68, 102, 74, ${0.42 + rng() * 0.35})`;
    ctx.beginPath();
    ctx.ellipse(0, 0, 5 + rng() * 10, 3 + rng() * 5, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

function createBarkTexture() {
  const W = 128;
  const H = 256;
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const ctx = c.getContext('2d');
  const rng = mulberry32(3131);
  ctx.fillStyle = '#1b1815';
  ctx.fillRect(0, 0, W, H);
  for (let i = 0; i < 180; i++) {
    const x = rng() * W;
    const y = rng() * H;
    const h = 18 + rng() * 64;
    const w = 2 + rng() * 5;
    const shade = 16 + Math.floor(rng() * 28);
    ctx.fillStyle = `rgb(${shade + 5}, ${shade + 2}, ${shade})`;
    ctx.fillRect(x, y, w, h);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createSprayPuffTexture() {
  const S = 128;
  const c = document.createElement('canvas');
  c.width = S;
  c.height = S;
  const ctx = c.getContext('2d');
  const rng = mulberry32(5511);
  ctx.clearRect(0, 0, S, S);
  for (let i = 0; i < 20; i++) {
    const ang = rng() * Math.PI * 2;
    const dist = rng() * 20;
    const x = S * 0.5 + Math.cos(ang) * dist;
    const y = S * 0.5 + Math.sin(ang) * dist;
    const r = 24 + rng() * 24;
    const g = ctx.createRadialGradient(x, y, 2, x, y, r);
    g.addColorStop(0.0, 'rgba(215, 228, 232, 0.22)');
    g.addColorStop(0.45, 'rgba(182, 198, 204, 0.10)');
    g.addColorStop(1.0, 'rgba(150, 170, 178, 0.0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.needsUpdate = true;
  return tex;
}

function createMistTexture() {
  const W = 256;
  const H = 128;
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(W * 0.5, H * 0.55, 8, W * 0.5, H * 0.55, W * 0.48);
  g.addColorStop(0.0, 'rgba(165, 192, 186, 0.28)');
  g.addColorStop(0.55, 'rgba(130, 160, 152, 0.12)');
  g.addColorStop(1.0, 'rgba(100, 128, 122, 0.0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
  const tex = new THREE.CanvasTexture(c);
  tex.needsUpdate = true;
  return tex;
}

// ============================================================================
// CUSTOM WET ASPHALT REFLECTOR SHADER (Linear HDR — NO internal tonemap/sRGB!)
// ============================================================================
const WetRoadShader = {
  name: 'WetRoadShader',
  uniforms: {
    color: { value: null },
    tDiffuse: { value: null },
    textureMatrix: { value: null },
    uScrollDist: { value: 0.0 },
    uTime: { value: 0.0 },
    uCarPos: { value: new THREE.Vector3(0, 0, 0) },
    uFogColor: { value: new THREE.Color('#2d4039') },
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
    uniform float uScrollDist;
    uniform float uTime;
    uniform vec3 uCarPos;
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
      for (int i = 0; i < 3; i++) {
        v += a * vnoise(p);
        p *= 2.07;
        a *= 0.5;
      }
      return v;
    }

    void main() {
      vec2 p = vWorldPos.xz;
      float zScroll = p.y - uScrollDist; // road features move toward +Z

      // Wet asphalt grain & puddle mask
      float grain = vnoise(vec2(p.x * 16.0, zScroll * 4.5));
      float macro = fbm(vec2(p.x * 0.45 + 3.1, zScroll * 0.14));
      float tireTrackL = exp(-pow((p.x + 0.78) * 1.4, 2.0));
      float tireTrackR = exp(-pow((p.x - 0.78) * 1.4, 2.0));
      float puddles = clamp(smoothstep(0.32, 0.72, macro) * 0.75 + (tireTrackL + tireTrackR) * 0.42 + 0.25, 0.0, 1.0);

      // Subtle rain ripple & asphalt micro-distortion for wet reflection
      float rip = sin(p.x * 18.0 + uTime * 9.0) * sin(zScroll * 6.0 - uTime * 16.0) * 0.0020;
      vec2 reflUv = vReflUv.xy / max(vReflUv.w, 0.0001);
      float xDist = (macro - 0.5) * 0.008 + (grain - 0.5) * 0.003 + rip;
      float ySpread = mix(0.011, 0.0028, puddles);

      // 9-tap tight cohesive longitudinal wet reflection blur (no separated dots!)
      vec3 refl = vec3(0.0);
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist,        -ySpread * 1.00), 0.002, 0.998)).rgb * 0.07;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist * 0.85, -ySpread * 0.75), 0.002, 0.998)).rgb * 0.10;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist * 0.70, -ySpread * 0.50), 0.002, 0.998)).rgb * 0.12;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist * 0.50, -ySpread * 0.25), 0.002, 0.998)).rgb * 0.14;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist * 0.35,  0.00),           0.002, 0.998)).rgb * 0.14;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist * 0.50,  ySpread * 0.25), 0.002, 0.998)).rgb * 0.14;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist * 0.70,  ySpread * 0.50), 0.002, 0.998)).rgb * 0.12;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist * 0.85,  ySpread * 0.75), 0.002, 0.998)).rgb * 0.10;
      refl += texture2D(tDiffuse, clamp(reflUv + vec2(xDist,         ySpread * 1.00), 0.002, 0.998)).rgb * 0.07;

      // Dark soaked asphalt base albedo
      vec3 asphalt = vec3(0.009, 0.012, 0.014) * (0.72 + 0.56 * grain);
      asphalt *= mix(1.0, 0.58, puddles);

      // Road lane markings (scrolling white dashed center line + subtle edge lines)
      float dashCycle = mod(zScroll, 10.0);
      float dashMask = step(dashCycle, 4.4) * smoothstep(0.095, 0.068, abs(p.x));
      float edgeMask = (smoothstep(0.095, 0.068, abs(p.x - 4.25)) + smoothstep(0.095, 0.068, abs(p.x + 4.25)));
      float paintWear = 0.78 + 0.22 * vnoise(vec2(p.x * 12.0, zScroll * 2.0));
      vec3 lineCol = vec3(0.68, 0.73, 0.76) * paintWear;
      float lineAlpha = clamp(dashMask + edgeMask * 0.75, 0.0, 1.0);
      asphalt = mix(asphalt, lineCol, lineAlpha * 0.88);

      // Fresnel-weighted reflection strength (stays dark top-down, gleaming at grazing angles!)
      vec3 viewDir = normalize(cameraPosition - vWorldPos);
      float ndv = clamp(viewDir.y, 0.0, 1.0);
      float fresnel = 0.12 + 0.88 * pow(1.0 - ndv, 2.8);
      float reflWeight = clamp(fresnel * mix(0.42, 0.94, puddles) * (1.0 - lineAlpha * 0.45), 0.0, 0.92);

      // Soft headlight road pool ahead of the car (-Z)
      vec2 hcL = vec2(p.x + 0.64, p.y + 2.35);
      vec2 hcR = vec2(p.x - 0.64, p.y + 2.35);
      float fwdL = smoothstep(0.3, -1.6, hcL.y) * exp(-max(0.0, -hcL.y) * 0.085) * exp(-pow(hcL.x / (0.48 + max(0.0, -hcL.y) * 0.18), 2.0));
      float fwdR = smoothstep(0.3, -1.6, hcR.y) * exp(-max(0.0, -hcR.y) * 0.085) * exp(-pow(hcR.x / (0.48 + max(0.0, -hcR.y) * 0.18), 2.0));
      vec3 headPool = vec3(0.68, 0.78, 0.90) * (fwdL + fwdR) * mix(0.16, 0.30, 1.0 - lineAlpha * 0.2);

      // Subtle red taillight wash behind the car (+Z)
      vec2 tcL = vec2(p.x + 0.62, p.y - 2.32);
      vec2 tcR = vec2(p.x - 0.62, p.y - 2.32);
      float rearL = smoothstep(-0.1, 0.7, tcL.y) * exp(-max(0.0, tcL.y) * 0.30) * exp(-pow(tcL.x / (0.42 + max(0.0, tcL.y) * 0.22), 2.0));
      float rearR = smoothstep(-0.1, 0.7, tcR.y) * exp(-max(0.0, tcR.y) * 0.30) * exp(-pow(tcR.x / (0.42 + max(0.0, tcR.y) * 0.22), 2.0));
      vec3 tailPool = vec3(0.95, 0.03, 0.04) * (rearL + rearR) * 0.42;

      // Under-car soft AO contact shadow
      vec2 dCar = (p - uCarPos.xz) / vec2(1.06, 2.42);
      float ao = 1.0 - 0.84 * exp(-dot(dCar, dCar) * 1.9);

      // Dark muddy forest shoulder edges outside road width
      float shoulder = smoothstep(4.5, 5.6, abs(p.x));
      vec3 mud = vec3(0.015, 0.022, 0.016) * (0.6 + 0.6 * grain);

      vec3 col = mix(asphalt, refl * mix(vec3(0.85, 0.92, 0.95), vec3(1.0), 0.5), reflWeight);
      col += headPool * mix(0.55, 1.15, grain) + tailPool;
      col *= ao;
      col = mix(col, mud, shoulder);

      // Linear distance mist fade matching forest sky horizon
      float dist = length(vWorldPos - cameraPosition);
      float fogF = smoothstep(22.0, 128.0, dist);
      col = mix(col, uFogColor * 0.30, fogF);

      gl_FragColor = vec4(col, 1.0);
    }
  `,
};

// ============================================================================
// SCENE A: PASS 1 — PASTEL CLAY VIEWPORT
// ============================================================================
const clayScene = new THREE.Scene();
clayScene.background = new THREE.Color('#424852');
clayScene.fog = new THREE.Fog('#424852', 42, 155);

// Viewport lighting
const clayHemi = new THREE.HemisphereLight('#f2f4fa', '#585c66', 1.35);
clayScene.add(clayHemi);
const clayKey = new THREE.DirectionalLight('#fff8ee', 1.45);
clayKey.position.set(-14, 24, -18);
clayScene.add(clayKey);
const clayFill = new THREE.DirectionalLight('#c4d4f0', 0.65);
clayFill.position.set(16, 10, 14);
clayScene.add(clayFill);

// Clay road
const clayRoadMat = new THREE.MeshStandardMaterial({
  color: '#464d56',
  roughness: 0.92,
  metalness: 0.02,
});
const clayRoad = new THREE.Mesh(new THREE.PlaneGeometry(11.6, 210), clayRoadMat);
clayRoad.rotation.x = -Math.PI / 2;
clayRoad.position.z = -35;
clayScene.add(clayRoad);

// Outer matte ground skirt for Clay
const clayGround = new THREE.Mesh(
  new THREE.PlaneGeometry(120, 210),
  new THREE.MeshStandardMaterial({ color: '#3b4149', roughness: 0.95, metalness: 0.0 })
);
clayGround.rotation.x = -Math.PI / 2;
clayGround.position.set(0, -0.02, -35);
clayScene.add(clayGround);

// Clay scrolling lane markings (warm yellow dashed center line + muted shoulder lines)
const clayDashGroup = new THREE.Group();
clayScene.add(clayDashGroup);
const clayDashItems = [];
const clayDashGeo = new THREE.BoxGeometry(0.16, 0.01, 4.2);
const clayDashMat = new THREE.MeshStandardMaterial({ color: '#e2cf7c', roughness: 0.85, metalness: 0.0 });
for (let i = 0; i < 18; i++) {
  const m = new THREE.Mesh(clayDashGeo, clayDashMat);
  const z0 = -LOOP_FRONT + i * 10.0;
  m.position.set(0, 0.008, z0);
  clayDashGroup.add(m);
  clayDashItems.push({ obj: m, z0 });
}
const clayEdgeMat = new THREE.MeshStandardMaterial({ color: '#6b727d', roughness: 0.9 });
for (const side of [-1, 1]) {
  const edgeLine = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.008, 210), clayEdgeMat);
  edgeLine.position.set(side * 4.25, 0.006, -35);
  clayScene.add(edgeLine);
}

// Clay W-beam guardrails
const clayGuardItems = [];
const clayRailMat = new THREE.MeshStandardMaterial({ color: '#9aaea2', roughness: 0.82, metalness: 0.08 });
const clayPostMat = new THREE.MeshStandardMaterial({ color: '#7b878e', roughness: 0.88, metalness: 0.05 });
const guardSegLen = 3.6;
const guardCount = Math.ceil(LOOP_LEN / guardSegLen);
const beamGeo = new THREE.BoxGeometry(0.08, 0.22, guardSegLen + 0.04);
const postGeo = new THREE.BoxGeometry(0.09, 0.82, 0.09);
for (const side of [-1, 1]) {
  for (let i = 0; i < guardCount; i++) {
    const g = new THREE.Group();
    const b1 = new THREE.Mesh(beamGeo, clayRailMat);
    b1.position.set(0, 0.62, 0);
    const b2 = new THREE.Mesh(beamGeo, clayRailMat);
    b2.position.set(0, 0.36, 0);
    const post = new THREE.Mesh(postGeo, clayPostMat);
    post.position.set(side * 0.09, 0.41, 0);
    g.add(b1, b2, post);
    const z0 = -LOOP_FRONT + i * guardSegLen;
    g.position.set(side * 5.28, 0, z0);
    clayScene.add(g);
    clayGuardItems.push({ obj: g, z0 });
  }
}

// Dense faceted low-poly pastel forest (230 trees)
function displaceIcosahedron(radius, detail, seed) {
  const geo = new THREE.IcosahedronGeometry(radius, detail);
  const pos = geo.attributes.position;
  const rng = mulberry32(seed);
  const jitter = new Map();
  for (let i = 0; i < pos.count; i++) {
    const vx = pos.getX(i).toFixed(3);
    const vy = pos.getY(i).toFixed(3);
    const vz = pos.getZ(i).toFixed(3);
    const key = `${vx},${vy},${vz}`;
    let s = jitter.get(key);
    if (s === undefined) {
      s = 0.78 + rng() * 0.44;
      jitter.set(key, s);
    }
    pos.setXYZ(i, pos.getX(i) * s, pos.getY(i) * (s * 0.96), pos.getZ(i) * s);
  }
  geo.computeVertexNormals();
  return geo;
}

const clayPastelPalette = [
  '#8da893', '#ba929c', '#a79cb9', '#d9ccb1',
  '#c8a090', '#9cc4b4', '#98a682', '#b9a6c8',
  '#d2b4a0', '#9ab0c4', '#c5bd8f', '#b297a8',
];
const clayTrunkPalette = ['#9d8ca4', '#8e9e91', '#b09a90', '#8d96aa', '#a9a28d'];
const clayCanopyGeos = [
  displaceIcosahedron(1.9, 1, 101),
  displaceIcosahedron(2.3, 1, 202),
  displaceIcosahedron(1.5, 1, 303),
  displaceIcosahedron(2.1, 1, 404),
];
const clayTrunkGeo = new THREE.CylinderGeometry(0.14, 0.24, 1.0, 6);
const clayTreeItems = [];
const rngClay = mulberry32(1337);
for (let i = 0; i < 230; i++) {
  const side = i % 2 === 0 ? -1 : 1;
  const distOut = 6.3 + Math.pow(rngClay(), 0.75) * 19.0;
  const z0 = -LOOP_FRONT + rngClay() * LOOP_LEN;
  const trunkH = 3.2 + rngClay() * 4.8;
  const tree = new THREE.Group();

  const trunkMat = new THREE.MeshStandardMaterial({
    color: clayTrunkPalette[Math.floor(rngClay() * clayTrunkPalette.length)],
    roughness: 0.85,
    flatShading: true,
  });
  const trunk = new THREE.Mesh(clayTrunkGeo, trunkMat);
  trunk.scale.set(1 + rngClay() * 0.6, trunkH, 1 + rngClay() * 0.6);
  trunk.position.y = trunkH * 0.5;
  tree.add(trunk);

  const blobs = 2 + Math.floor(rngClay() * 2);
  for (let b = 0; b < blobs; b++) {
    const mat = new THREE.MeshStandardMaterial({
      color: clayPastelPalette[Math.floor(rngClay() * clayPastelPalette.length)],
      roughness: 0.84,
      metalness: 0.02,
      flatShading: true,
    });
    const m = new THREE.Mesh(clayCanopyGeos[Math.floor(rngClay() * clayCanopyGeos.length)], mat);
    const sc = 0.75 + rngClay() * 0.95;
    m.scale.set(sc * (0.9 + rngClay() * 0.3), sc * (0.85 + rngClay() * 0.4), sc * (0.9 + rngClay() * 0.3));
    m.position.set(
      (rngClay() - 0.5) * 1.4,
      trunkH + b * 1.65 + rngClay() * 0.6,
      (rngClay() - 0.5) * 1.4
    );
    m.rotation.set(rngClay() * 3, rngClay() * 3, rngClay() * 3);
    tree.add(m);
  }
  tree.position.set(side * distOut, 0, z0);
  clayScene.add(tree);
  clayTreeItems.push({ obj: tree, z0 });
}

// Soft contact shadow under clay car
const shadowTex = createShadowBlobTexture();
const clayCarShadow = new THREE.Mesh(
  new THREE.PlaneGeometry(2.55, 5.15),
  new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false, opacity: 0.62 })
);
clayCarShadow.rotation.x = -Math.PI / 2;
clayCarShadow.position.y = 0.012;
clayScene.add(clayCarShadow);

const clayCarRoot = new THREE.Group();
const clayChassis = new THREE.Group();
const clayWheelGroup = new THREE.Group();
clayCarRoot.add(clayChassis, clayWheelGroup);
clayScene.add(clayCarRoot);
const clayWheels = [];

// ============================================================================
// SCENE B: PASS 2 — PHOTOREALISTIC RAINY FOREST
// ============================================================================
const realScene = new THREE.Scene();
const fogHex = '#21302a';
realScene.background = new THREE.Color('#192520');
realScene.fog = new THREE.FogExp2(fogHex, 0.0155);

// Procedural overcast misty forest environment map
const pmrem = new THREE.PMREMGenerator(renderer);
pmrem.compileEquirectangularShader();
const envTexRaw = createForestEnvTexture();
const forestEnvRT = pmrem.fromEquirectangular(envTexRaw);
realScene.environment = forestEnvRT.texture;
envTexRaw.dispose();

// Misty overcast sky dome
const skyDome = new THREE.Mesh(
  new THREE.SphereGeometry(200, 32, 20),
  new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
    uniforms: {},
    vertexShader: /* glsl */`
      varying vec3 vDir;
      void main() {
        vDir = normalize(position);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */`
      varying vec3 vDir;
      void main() {
        float h = clamp(vDir.y, -0.2, 1.0);
        vec3 zenith = vec3(0.34, 0.44, 0.43);
        vec3 mid = vec3(0.18, 0.27, 0.23);
        vec3 horizon = vec3(0.07, 0.12, 0.10);
        vec3 col = mix(horizon, mid, smoothstep(-0.02, 0.24, h));
        col = mix(col, zenith, smoothstep(0.22, 0.85, h));
        // Subtle bright skylight break overhead
        col += vec3(0.12, 0.16, 0.16) * smoothstep(0.45, 0.98, h);
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  })
);
realScene.add(skyDome);

// Overcast forest lighting (balanced so silver metallic paint gleams without whiteout!)
const realHemi = new THREE.HemisphereLight('#c8dcd8', '#141d19', 1.05);
realScene.add(realHemi);
const realKey = new THREE.DirectionalLight('#eaf2f6', 1.15);
realKey.position.set(-10, 26, -12);
realScene.add(realKey);
const realRim = new THREE.DirectionalLight('#a8c6cc', 0.72);
realRim.position.set(14, 10, 18);
realScene.add(realRim);
const realRearFill = new THREE.DirectionalLight('#c6dad6', 0.45);
realRearFill.position.set(0, 6, 22);
realScene.add(realRearFill);

// Wet Mirror Asphalt Highway via Reflector
const wetRoadGeo = new THREE.PlaneGeometry(14.0, 220.0);
const wetRoad = new Reflector(wetRoadGeo, {
  clipBias: 0.003,
  textureWidth: 360,
  textureHeight: 640,
  color: 0xffffff,
  multisample: 0,
  shader: WetRoadShader,
});
const wetRoadRenderFn = wetRoad.onBeforeRender;
const noopRenderFn = () => {};
wetRoad.rotation.x = -Math.PI / 2;
wetRoad.position.set(0, 0, -40);
realScene.add(wetRoad);

// Outer wet muddy forest ground skirts outside the highway
const realGroundMat = new THREE.MeshStandardMaterial({
  color: '#0e1611',
  roughness: 0.72,
  metalness: 0.05,
});
for (const side of [-1, 1]) {
  const g = new THREE.Mesh(new THREE.PlaneGeometry(55, 220), realGroundMat);
  g.rotation.x = -Math.PI / 2;
  g.position.set(side * 34.4, -0.015, -40);
  realScene.add(g);
}

// Wet metallic guardrails + glowing orange reflector posts
const realGuardItems = [];
const wetRailMat = new THREE.MeshStandardMaterial({
  color: '#4f5a59',
  roughness: 0.28,
  metalness: 0.85,
  envMapIntensity: 1.25,
});
const wetPostMat = new THREE.MeshStandardMaterial({
  color: '#2c3332',
  roughness: 0.45,
  metalness: 0.6,
});
const reflHousingMat = new THREE.MeshStandardMaterial({ color: '#1b1d1e', roughness: 0.5 });
const reflOrangeMat = new THREE.MeshStandardMaterial({
  color: '#ff7a18',
  emissive: new THREE.Color('#ff6e12'),
  emissiveIntensity: 3.1,
  roughness: 0.2,
});
const postGeoReal = new THREE.BoxGeometry(0.08, 0.86, 0.08);
const refTabGeo = new THREE.BoxGeometry(0.11, 0.14, 0.06);
for (const side of [-1, 1]) {
  for (let i = 0; i < guardCount; i++) {
    const g = new THREE.Group();
    const b1 = new THREE.Mesh(beamGeo, wetRailMat);
    b1.position.set(0, 0.62, 0);
    const b2 = new THREE.Mesh(beamGeo, wetRailMat);
    b2.position.set(0, 0.36, 0);
    const post = new THREE.Mesh(postGeoReal, wetPostMat);
    post.position.set(side * 0.09, 0.43, 0);
    g.add(b1, b2, post);
    if (i % 1 === 0) {
      const refCap = new THREE.Mesh(refTabGeo, reflHousingMat);
      refCap.position.set(-side * 0.06, 0.78, 0);
      const refGlow = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.08, 0.08), reflOrangeMat);
      refGlow.position.set(-side * 0.08, 0.79, 0);
      g.add(refCap, refGlow);
    }
    const z0 = -LOOP_FRONT + i * guardSegLen;
    g.position.set(side * 5.20, 0, z0);
    realScene.add(g);
    realGuardItems.push({ obj: g, z0 });
  }
}

// Realistic tall misty evergreen/forest trees with alpha-masked pine/leaf cards
const barkTex = createBarkTexture();
const barkMat = new THREE.MeshStandardMaterial({
  map: barkTex,
  color: '#2b251f',
  roughness: 0.72,
  metalness: 0.04,
});
const foliageMats = [0, 1, 2].map((v) => {
  const tex = createFoliageBoughTexture(v);
  return new THREE.MeshStandardMaterial({
    map: tex,
    alphaTest: 0.34,
    side: THREE.DoubleSide,
    roughness: 0.66,
    metalness: 0.02,
    envMapIntensity: 0.85,
  });
});

const realTrunkGeo = new THREE.CylinderGeometry(0.10, 0.34, 1.0, 8);
const boughPlaneGeo = new THREE.PlaneGeometry(1.0, 1.0);
// Build 3 reusable tree foliage crown templates (crossed curved bough cards)
function buildForestTreeGroup(seed, height, trunkRadius, matIdx) {
  const rng = mulberry32(seed);
  const g = new THREE.Group();
  const trunk = new THREE.Mesh(realTrunkGeo, barkMat);
  trunk.scale.set(trunkRadius, height * 0.92, trunkRadius);
  trunk.position.y = height * 0.46;
  trunk.rotation.z = (rng() - 0.5) * 0.05;
  trunk.rotation.x = (rng() - 0.5) * 0.04;
  g.add(trunk);

  const fMat = foliageMats[matIdx];
  const tiers = 7 + Math.floor(rng() * 3);
  for (let t = 0; t < tiers; t++) {
    const frac = t / (tiers - 1);
    const y = height * (0.24 + frac * 0.72);
    const spread = (1.0 - frac * 0.62) * (3.2 + rng() * 1.4);
    const cards = 3;
    for (let c = 0; c < cards; c++) {
      const ang = (c / cards) * Math.PI * 2 + t * 1.1 + rng() * 0.5;
      const card = new THREE.Mesh(boughPlaneGeo, fMat);
      card.scale.set(spread * 1.45, spread * 1.32, 1.0);
      card.position.set(
        Math.cos(ang) * spread * 0.24,
        y,
        Math.sin(ang) * spread * 0.24
      );
      card.rotation.y = ang + Math.PI * 0.5;
      card.rotation.x = -0.35 - rng() * 0.35; // gently drooping wet boughs
      g.add(card);
    }
  }
  return g;
}

const realTreeItems = [];
const rngReal = mulberry32(7777);
for (let i = 0; i < 185; i++) {
  const side = i % 2 === 0 ? -1 : 1;
  const distOut = 6.2 + Math.pow(rngReal(), 0.72) * 21.5;
  const z0 = -LOOP_FRONT + rngReal() * LOOP_LEN;
  const height = 14.0 + rngReal() * 14.0;
  const trunkR = 0.85 + rngReal() * 0.85;
  const matIdx = Math.floor(rngReal() * foliageMats.length);
  const tree = buildForestTreeGroup(5000 + i, height, trunkR, matIdx);
  tree.position.set(side * distOut, 0, z0);
  tree.rotation.y = rngReal() * Math.PI * 2;
  realScene.add(tree);
  realTreeItems.push({ obj: tree, z0 });
}

// Low roadside ferns / forest undergrowth along guardrails
const shrubGeo = new THREE.PlaneGeometry(3.8, 2.4);
const realShrubItems = [];
for (let i = 0; i < 90; i++) {
  const side = i % 2 === 0 ? -1 : 1;
  const z0 = -LOOP_FRONT + rngReal() * LOOP_LEN;
  const card = new THREE.Mesh(shrubGeo, foliageMats[i % foliageMats.length]);
  card.position.set(side * (6.0 + rngReal() * 2.5), 1.05 + rngReal() * 0.6, z0);
  card.rotation.y = (rngReal() - 0.5) * 0.9 + Math.PI * 0.5;
  card.rotation.z = (rngReal() - 0.5) * 0.25;
  realScene.add(card);
  realShrubItems.push({ obj: card, z0 });
}

// Rolling misty forest fog planes between tree trunks
const mistTex = createMistTexture();
const realMistItems = [];
for (let i = 0; i < 24; i++) {
  const side = i % 2 === 0 ? -1 : 1;
  const z0 = -LOOP_FRONT + rngReal() * LOOP_LEN;
  const mistMat = new THREE.MeshBasicMaterial({
    map: mistTex,
    transparent: true,
    opacity: 0.22 + rngReal() * 0.16,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(18, 9), mistMat);
  m.position.set(side * (8.5 + rngReal() * 8.0), 3.6 + rngReal() * 2.4, z0);
  m.rotation.y = side * 0.45;
  realScene.add(m);
  realMistItems.push({ obj: m, z0 });
}

// Hero Car Root + Real Lights + Volumetric Headlight Beams
const realCarRoot = new THREE.Group();
const realChassis = new THREE.Group();
const realWheelGroup = new THREE.Group();
realCarRoot.add(realChassis, realWheelGroup);
realScene.add(realCarRoot);
const realWheels = [];

// Twin forward SpotLights from headlights (illuminating wet forest road ahead without blowing out bumper)
for (const x of [-0.62, 0.62]) {
  const spot = new THREE.SpotLight('#e2f0ff', 22, 34, Math.PI * 0.22, 0.72, 1.8);
  spot.position.set(x, 0.56, -2.55);
  spot.target.position.set(x * 1.15, 0.05, -20.0);
  realCarRoot.add(spot, spot.target);
}
// Twin subtle rear red PointLights (tight range so zero red bleed onto front wheel/skirts!)
for (const x of [-0.60, 0.60]) {
  const pt = new THREE.PointLight('#ff1826', 1.8, 3.0, 2.0);
  pt.position.set(x, 0.68, 2.75);
  realCarRoot.add(pt);
}

// Volumetric additive headlight beam cones (visible in front 3/4 & top-down finale!)
const beamConeMat = new THREE.ShaderMaterial({
  transparent: true,
  depthWrite: false,
  blending: THREE.AdditiveBlending,
  side: THREE.DoubleSide,
  uniforms: {},
  vertexShader: /* glsl */`
    varying vec2 vUv;
    varying vec3 vNormal;
    varying vec3 vViewDir;
    void main() {
      vUv = uv;
      vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
      vNormal = normalize(normalMatrix * normal);
      vViewDir = normalize(-mvPos.xyz);
      gl_Position = projectionMatrix * mvPos;
    }
  `,
  fragmentShader: /* glsl */`
    varying vec2 vUv;
    varying vec3 vNormal;
    varying vec3 vViewDir;
    void main() {
      // Cylinder uv.y: 1.0 at headlight apex -> 0.0 at far end
      float along = clamp(1.0 - vUv.y, 0.0, 1.0);
      float fadeEnd = pow(1.0 - along, 1.65);
      float fadeStart = smoothstep(0.0, 0.08, along);
      float edge = pow(abs(dot(normalize(vNormal), normalize(vViewDir))), 1.75);
      float intensity = fadeStart * fadeEnd * edge * 0.14;
      vec3 col = mix(vec3(0.80, 0.90, 1.0), vec3(0.45, 0.60, 0.75), along);
      gl_FragColor = vec4(col * intensity, intensity);
    }
  `,
});
const coneLen = 17.5;
const beamConeGeo = new THREE.CylinderGeometry(0.10, 1.55, coneLen, 24, 1, true);
beamConeGeo.translate(0, -coneLen * 0.5, 0);
beamConeGeo.rotateX(Math.PI / 2); // points toward -Z!
for (const x of [-0.62, 0.62]) {
  const cone = new THREE.Mesh(beamConeGeo, beamConeMat);
  cone.position.set(x, 0.54, -2.35);
  cone.rotation.x = -0.04; // slight downward rake onto asphalt
  realCarRoot.add(cone);
}

// Tire Water Spray Clouds (deterministic, heaviest behind rear wheels, soft red tint near taillights)
const sprayTex = createSprayPuffTexture();
const sprayParticles = [];
const rngSpray = mulberry32(2026);
const sprayGeo = new THREE.PlaneGeometry(1, 1);
const emitterSpecs = [
  { x: -0.75, z: 1.48, count: 24, weight: 1.0, rear: true },
  { x: 0.75, z: 1.48, count: 24, weight: 1.0, rear: true },
  { x: -0.74, z: -1.16, count: 14, weight: 0.62, rear: false },
  { x: 0.74, z: -1.16, count: 14, weight: 0.62, rear: false },
];
for (const em of emitterSpecs) {
  for (let i = 0; i < em.count; i++) {
    const mat = new THREE.MeshBasicMaterial({
      map: sprayTex,
      transparent: true,
      depthWrite: false,
      opacity: 0.25,
      color: em.rear ? new THREE.Color('#c8d4d8') : new THREE.Color('#d0dde2'),
    });
    const m = new THREE.Mesh(sprayGeo, mat);
    realScene.add(m);
    sprayParticles.push({
      mesh: m,
      mat,
      ex: em.x,
      ez: em.z,
      rear: em.rear,
      weight: em.weight,
      phase: i / em.count + rngSpray() * 0.1,
      driftX: (rngSpray() - 0.5) * 0.55 + (em.x > 0 ? 0.18 : -0.18),
      driftY: 0.22 + rngSpray() * 0.58,
      speed: 8.5 + rngSpray() * 5.0,
      life: 0.34 + rngSpray() * 0.22,
      rot0: rngSpray() * Math.PI * 2,
      rotSpd: (rngSpray() - 0.5) * 3.0,
      baseScale: 0.55 + rngSpray() * 0.65,
    });
  }
}

// 3D Rain Streaks rushing deterministically past camera (single crisp pass — no multi-copy ghosting!)
const rainGeo = new THREE.PlaneGeometry(0.008, 1.15);
const rainMat = new THREE.MeshBasicMaterial({
  color: '#c2dce4',
  transparent: true,
  opacity: 0.28, // delicate silky rain on center sub-sample only
  depthWrite: false,
  side: THREE.DoubleSide,
  blending: THREE.AdditiveBlending,
});
const rainCount = 320;
const rainMesh = new THREE.InstancedMesh(rainGeo, rainMat, rainCount);
realScene.add(rainMesh);
const rainSeeds = [];
const rngRain = mulberry32(8888);
for (let i = 0; i < rainCount; i++) {
  rainSeeds.push({
    x: (rngRain() - 0.5) * 18.0,
    y0: rngRain() * 14.0,
    z0: -14.0 + rngRain() * 26.0,
    fallSpd: 18.0 + rngRain() * 9.0,
    scaleY: 0.7 + rngRain() * 0.9,
  });
}
const dummy = new THREE.Object3D();

// ============================================================================
// GLB LOADING & MATERIAL SETUP
// ============================================================================
const loader = new GLTFLoader();

function loadGLB(url) {
  return new Promise((resolve, reject) => {
    loader.load(url, resolve, undefined, reject);
  });
}

function getClayPastelHex(topName, matName) {
  // Blender Viewport Solid -> Color: Random curated pastel palette per part
  if (topName === 'Wheel_FL' || topName === 'Wheel_FR') {
    if (matName.includes('tire')) return '#b9aba4';
    if (matName.includes('rotor')) return '#b5c2c9';
    if (matName.includes('chrome')) return '#cad7e3';
    return '#a7b0cf'; // periwinkle rim face
  }
  if (topName === 'Wheel_RL' || topName === 'Wheel_RR') {
    if (matName.includes('tire')) return '#a6d4b2';
    if (matName.includes('rotor')) return '#c6c9b5';
    if (matName.includes('chrome')) return '#d9d0e4';
    return '#b6c9c2';
  }
  if (topName === 'Brake_Calipers') return '#e3d0a0';
  if (topName === 'Body_Shell') {
    if (matName.includes('carbon')) return '#cabbe0';
    if (matName.includes('black')) return '#9da2b0';
    return '#b7dfd3'; // mint aqua
  }
  if (topName === 'Front_Bumper') {
    if (matName.includes('intercooler')) return '#c7c4d9';
    if (matName.includes('black')) return '#a29fb2';
    return '#e3b7c4'; // blush pink
  }
  if (topName === 'Rear_Bumper') {
    if (matName.includes('plate')) return '#f0eee0';
    if (matName.includes('black')) return '#a6aab5';
    return '#dfe2a6'; // butter yellow
  }
  if (topName === 'GT_Wing') {
    if (matName.includes('carbon')) return '#baa8d4';
    return '#cbb8df'; // dusty lilac
  }
  if (topName === 'Mirrors') return '#e6c1ab'; // peach
  if (topName === 'Glass') return '#9cb7c4';
  if (topName === 'Window_Trim') return '#9690ab';
  if (topName === 'Exterior_Details') return '#d4a6b5';
  if (topName === 'Exhaust') return '#b8c4cf';
  if (topName === 'Headlights') return matName.includes('led') ? '#f0ede4' : '#ced8de';
  if (topName === 'Taillights') {
    if (matName.includes('red') || matName.includes('core')) return '#dca8b2';
    if (matName.includes('turn')) return '#e6c8a2';
    return '#c5ccd4';
  }
  if (topName === 'Interior') {
    if (matName.includes('seat') || matName.includes('cage')) return '#a6bdd4';
    return '#9b9fa8';
  }
  return '#cbd4d0';
}

function setupClayCar(gltf) {
  const root = gltf.scene;
  const children = [...root.children];
  for (const node of children) {
    const topName = node.name;
    node.traverse((obj) => {
      if (!obj.isMesh) return;
      const oldMat = Array.isArray(obj.material) ? obj.material[0] : obj.material;
      const mName = (oldMat && oldMat.name ? oldMat.name : '').toLowerCase();
      const hex = getClayPastelHex(topName, mName);
      const isGlass = topName === 'Glass' || mName.includes('lens');
      obj.material = new THREE.MeshStandardMaterial({
        color: hex,
        roughness: isGlass ? 0.42 : 0.80,
        metalness: isGlass ? 0.12 : 0.03,
        transparent: isGlass,
        opacity: isGlass ? 0.72 : 1.0,
      });
    });

    if (topName.startsWith('Wheel_')) {
      clayWheelGroup.add(node);
      clayWheels.push(node);
    } else if (topName === 'Brake_Calipers') {
      clayWheelGroup.add(node); // stays aligned with wheel axles
    } else {
      clayChassis.add(node);
    }
  }
}

function setupRealCar(gltf) {
  const root = gltf.scene;
  const children = [...root.children];
  for (const node of children) {
    const topName = node.name;
    node.traverse((obj) => {
      if (!obj.isMesh) return;
      const oldMat = obj.material;
      if (!oldMat) return;
      const mName = oldMat.name || '';

      // Upgrade hero paint materials to MeshPhysicalMaterial for wet clearcoat gleam
      if (mName === 'R34_2F2F_Livery' || mName === 'R34_2F2F_Blue' || mName === 'R34_Silver_Metallic') {
        const phys = new THREE.MeshPhysicalMaterial({
          name: mName,
          color: oldMat.color ? oldMat.color.clone() : new THREE.Color('#ffffff'),
          map: oldMat.map || null,
          metalness: oldMat.metalness,
          metalnessMap: oldMat.metalnessMap || null,
          roughness: Math.min(oldMat.roughness ?? 0.22, 0.24),
          roughnessMap: oldMat.roughnessMap || null,
          normalMap: oldMat.normalMap || null,
          clearcoat: 0.55,
          clearcoatRoughness: 0.24,
          envMapIntensity: 0.98,
        });
        obj.material = phys;
        return;
      }

      if (mName === 'R34_Headlight_LED') {
        oldMat.color = new THREE.Color('#eef7ff');
        oldMat.emissive = new THREE.Color('#cde6ff');
        oldMat.emissiveIntensity = 5.8;
        oldMat.roughness = 0.06;
      } else if (mName === 'R34_Taillight_Core') {
        oldMat.color = new THREE.Color('#ff1c12');
        oldMat.emissive = new THREE.Color('#ff1e12');
        oldMat.emissiveIntensity = 4.5;
      } else if (mName === 'R34_Taillight_Red') {
        oldMat.color = new THREE.Color('#8a040a');
        oldMat.emissive = new THREE.Color('#e80a16');
        oldMat.emissiveIntensity = 3.2;
      } else if (mName === 'R34_Turn_Signal') {
        oldMat.emissive = new THREE.Color('#ff6a08');
        oldMat.emissiveIntensity = 2.0;
      } else if (mName === 'R34_Reverse_Light') {
        oldMat.emissive = new THREE.Color('#d8e6f5');
        oldMat.emissiveIntensity = 0.45;
      } else if (mName === 'R34_MFD_Screen') {
        oldMat.emissive = new THREE.Color('#1f8aff');
        oldMat.emissiveIntensity = 0.85;
      } else if (mName === 'R34_GTR_Red') {
        oldMat.emissive = new THREE.Color('#aa0810');
        oldMat.emissiveIntensity = 0.08;
      } else if (
        mName === 'R34_Chrome' ||
        mName === 'R34_Rim_HyperChrome' ||
        mName === 'R34_Exhaust_Titanium' ||
        mName === 'R34_Exhaust_BurntBlue' ||
        mName === 'R34_Headlight_ChromeHousing' ||
        mName === 'R34_Brembo_YellowGold' ||
        mName === 'R34_Brake_Rotor'
      ) {
        oldMat.envMapIntensity = 1.22;
      } else if (mName === 'R34_Tinted_Glass' || mName === 'R34_Headlight_Lens') {
        oldMat.envMapIntensity = 1.15;
        oldMat.roughness = 0.04;
      } else if (mName === 'R34_Carbon_Trim') {
        oldMat.envMapIntensity = 1.05;
      } else {
        oldMat.envMapIntensity = 0.90;
      }
      oldMat.needsUpdate = true;
    });

    if (topName.startsWith('Wheel_')) {
      realWheelGroup.add(node);
      realWheels.push(node);
    } else if (topName === 'Brake_Calipers') {
      realWheelGroup.add(node);
    } else {
      realChassis.add(node);
    }
  }
}

// ============================================================================
// 13-SHOT CAMERA CHOREOGRAPHY (EXACT IG REFERENCE TIMING & CONTINUITY)
// ============================================================================
const SHOTS = [
  // Pass 1: Pastel Clay Viewport (0.00 -> 7.60s) — full-body generous 9:16 framing!
  { t0: 0.00, t1: 1.70, p0: [0.0, 3.8, -10.4],  p1: [-0.55, 1.05, -6.5], l0: [0.0, 0.58, -0.2],   l1: [0.05, 0.54, -0.2], fov0: 44, fov1: 48 },
  { t0: 1.70, t1: 3.00, p0: [-2.25, 0.96, -5.6],p1: [-2.00, 0.78, -3.7], l0: [0.0, 0.52, 0.2],    l1: [-0.30, 0.48, 0.4], fov0: 52, fov1: 52 },
  { t0: 3.00, t1: 4.80, p0: [-1.92, 0.46, -2.85],p1: [-2.05, 0.50, -2.55],l0: [-0.66, 0.36, -0.85],l1: [-0.66, 0.38, -0.55],fov0: 44, fov1: 44 },
  { t0: 4.80, t1: 6.50, p0: [3.25, 1.85, 7.25], p1: [-0.25, 1.25, 7.35], l0: [0.0, 0.62, 0.0],    l1: [0.0, 0.62, 0.0],   fov0: 48, fov1: 48 },
  { t0: 6.50, t1: 7.60, p0: [-3.55, 1.48, -7.25],p1: [-3.05, 1.12, -6.85],l0: [0.0, 0.54, 0.0],   l1: [0.0, 0.54, 0.0],   fov0: 48, fov1: 48 },

  // Pass 2: Photorealistic Rainy Forest (7.60 -> 20.00s) — EXACT beat-drop lock!
  { t0: 7.60, t1: 8.80, p0: [-3.05, 1.12, -6.85],p1: [-2.55, 0.96, -6.45],l0: [0.0, 0.54, 0.0],   l1: [0.0, 0.54, 0.0],   fov0: 48, fov1: 48 },
  { t0: 8.80, t1: 9.90, p0: [-2.35, 0.85, 5.95], p1: [-2.05, 0.78, 5.45], l0: [0.05, 0.54, -0.4], l1: [0.05, 0.54, -0.4], fov0: 52, fov1: 52 },
  { t0: 9.90, t1:10.90, p0: [-1.92, 0.48, -2.85],p1: [-2.05, 0.50, -2.45],l0: [-0.66, 0.36, -0.78],l1: [-0.66, 0.36, -0.78],fov0: 44, fov1: 44 },
  { t0:10.90, t1:12.00, p0: [0.0, 0.92, -8.2],   p1: [-0.25, 0.84, -6.8], l0: [0.0, 0.54, -0.2],  l1: [0.0, 0.54, -0.2],  fov0: 44, fov1: 44 },
  { t0:12.00, t1:12.80, p0: [-2.75, 0.76, 0.2],  p1: [-2.95, 0.92, 3.60], l0: [-0.15, 0.50, 0.4], l1: [0.0, 0.54, 0.1],   fov0: 54, fov1: 54 },
  { t0:12.80, t1:14.80, p0: [3.15, 1.80, 7.30],  p1: [-0.45, 1.22, 7.35], l0: [0.0, 0.60, 0.0],   l1: [0.0, 0.60, 0.0],   fov0: 48, fov1: 48 },
  { t0:14.80, t1:16.50, p0: [-3.45, 1.18, -7.25],p1: [-3.05, 2.85, -6.45],l0: [0.0, 0.56, 0.0],   l1: [0.0, 0.56, 0.0],   fov0: 48, fov1: 48 },
];

function getCameraState(t) {
  let pos, look, fov;
  if (t >= 16.50) {
    // Shot 13: Continuous Crane Climb -> High Top-Down Tracking Finale (shows full car + headlight cones + guardrails!)
    const u = easeInOutCubic((t - 16.50) / (DURATION - 16.50));
    const pMid = catmullRomVec3(
      [-3.05, 2.85, -6.45],
      [-3.05, 2.85, -6.45],
      [-3.30, 9.80, -3.50],
      [-1.85, 15.80, -0.50],
      Math.min(1, u * 1.15)
    );
    if (u > 0.5) {
      const u2 = easeOutCubic((u - 0.5) * 2.0);
      pos = lerpVec3(pMid, [-1.75, 15.80, -0.45], u2);
    } else {
      pos = pMid;
    }
    look = lerpVec3([0.0, 0.56, 0.0], [0.0, 0.25, -1.35], u);
    fov = lerp(48, 54, u);
  } else {
    let sh = SHOTS[SHOTS.length - 1];
    for (const s of SHOTS) {
      if (t >= s.t0 && t < s.t1) { sh = s; break; }
    }
    const u = easeInOutCubic((t - sh.t0) / Math.max(0.0001, sh.t1 - sh.t0));
    pos = lerpVec3(sh.p0, sh.p1, u);
    look = lerpVec3(sh.l0, sh.l1, u);
    fov = lerp(sh.fov0, sh.fov1, u);
  }

  // Subtle high-speed camera road breath + beat-drop impact shake
  if (t >= DROP_TIME && t < DROP_TIME + 0.38) {
    const dt = t - DROP_TIME;
    const decay = Math.exp(-dt * 11.5);
    pos[0] += Math.sin(dt * 85.0) * 0.095 * decay;
    pos[1] += Math.cos(dt * 102.0) * 0.075 * decay;
    look[0] += Math.sin(dt * 72.0) * 0.05 * decay;
  } else if (t >= DROP_TIME) {
    // Very slight engine/road vibration micro-shake in Pass 2
    pos[1] += Math.sin(t * 23.0) * 0.004 + Math.cos(t * 37.0) * 0.003;
  }

  return { pos, look, fov };
}

// ============================================================================
// DETERMINISTIC INTRO OVERLAY CONTROLLER
// ============================================================================
const overlayEl = document.getElementById('overlay');
const subtitleEl = document.getElementById('subtitle');
const strikeEl = document.getElementById('blender-strike');
const threeRowEl = document.getElementById('threejs-row');
const badgeEl = document.getElementById('badge');

function updateOverlay(t) {
  if (t >= 3.15) {
    overlayEl.style.opacity = '0';
    return;
  }
  const fadeOut = 1.0 - smoothstep(2.55, 3.10, t);
  const fadeIn = smoothstep(0.0, 0.25, t);
  overlayEl.style.opacity = String(fadeIn * fadeOut);
  subtitleEl.style.transform = `translateY(${lerp(8, 0, easeOutCubic(t / 0.35))}px)`;

  // Red strikethrough sweeping across "Blender" at t=0.90..1.35s
  const strikeP = easeOutCubic((t - 0.90) / 0.42);
  strikeEl.style.transform = `translateY(-50%) rotate(-5deg) scaleX(${strikeP})`;

  // "Three.js" fading/sliding in at t=1.12..1.52s
  const threeP = easeOutCubic((t - 1.12) / 0.38);
  threeRowEl.style.opacity = String(threeP);
  threeRowEl.style.transform = `translateY(${lerp(16, 0, threeP)}px)`;

  // Orange-coral pill badge popping in at t=1.42..1.80s
  const badgeP = easeOutCubic((t - 1.42) / 0.36);
  badgeEl.style.opacity = String(badgeP);
  badgeEl.style.transform = `translateY(${lerp(12, 0, badgeP)}px) scale(${lerp(0.94, 1.0, badgeP)})`;
}

// ============================================================================
// DETERMINISTIC WORLD STATE UPDATE
// ============================================================================
function updateWorldForTime(t, isReal, wheelOnlyBlurDt = 0.0, showRain = true) {
  // Camera first: spray sprites and rain below read camera.position
  const cs = getCameraState(t);
  camera.fov = cs.fov;
  camera.position.set(cs.pos[0], cs.pos[1], cs.pos[2]);
  camera.lookAt(cs.look[0], cs.look[1], cs.look[2]);
  camera.updateProjectionMatrix();

  const dist = t * SPEED;
  const wheelAngle = -(dist + wheelOnlyBlurDt * SPEED * 2.4) / WHEEL_RADIUS;

  // High-speed subtle suspension heave & roll
  const heave = Math.sin(t * 14.5) * 0.0045 + Math.cos(t * 27.0) * 0.0022;
  const pitch = Math.sin(t * 11.0 + 0.5) * 0.0014;
  const roll = Math.sin(t * 6.5) * 0.0018;

  if (!isReal) {
    clayChassis.position.y = heave;
    clayChassis.rotation.set(pitch, 0, roll);
    for (const w of clayWheels) w.rotation.x = wheelAngle;

    for (const it of clayDashItems) it.obj.position.z = wrapZ(it.z0, dist);
    for (const it of clayGuardItems) it.obj.position.z = wrapZ(it.z0, dist);
    for (const it of clayTreeItems) it.obj.position.z = wrapZ(it.z0, dist);
  } else {
    realChassis.position.y = heave;
    realChassis.rotation.set(pitch, 0, roll);
    for (const w of realWheels) w.rotation.x = wheelAngle;

    const u = wetRoad.material.uniforms;
    u.uScrollDist.value = dist;
    u.uTime.value = t;
    u.uCarPos.value.set(0, 0, 0);

    for (const it of realGuardItems) it.obj.position.z = wrapZ(it.z0, dist);
    for (const it of realTreeItems) it.obj.position.z = wrapZ(it.z0, dist);
    for (const it of realShrubItems) it.obj.position.z = wrapZ(it.z0, dist);
    for (const it of realMistItems) it.obj.position.z = wrapZ(it.z0, dist);

    // Deterministic low billowing tire water spray clouds (subtle & grounded!)
    for (const sp of sprayParticles) {
      const age = ((t / sp.life) + sp.phase) % 1.0; // 0..1
      const z = sp.ez + age * sp.speed * sp.life + 0.15;
      const x = sp.ex + sp.driftX * age * 1.15;
      const y = 0.10 + age * sp.driftY * 0.62;
      const sc = sp.baseScale * (0.38 + age * 1.55);
      sp.mesh.position.set(x, y, z);
      sp.mesh.scale.set(sc, sc * 0.56, 1);
      sp.mesh.lookAt(camera.position);
      sp.mesh.rotateZ(sp.rot0 + age * sp.rotSpd);
      const fade = Math.sin(age * Math.PI);
      sp.mat.opacity = fade * sp.weight * 0.24;
      if (sp.rear) {
        const redGlow = clamp(1.0 - age * 2.2, 0, 1);
        sp.mat.color.setRGB(
          lerp(0.60, 0.72, redGlow * 0.5),
          lerp(0.68, 0.22, redGlow * 0.55),
          lerp(0.72, 0.24, redGlow * 0.55)
        );
      }
    }

    // 3D Rain streaks rendered only on center sub-sample (skip rain within 1.5m of camera lens!)
    rainMesh.visible = showRain;
    if (showRain) {
      for (let i = 0; i < rainCount; i++) {
        const r = rainSeeds[i];
        const ry = ((r.y0 - t * r.fallSpd) % 13.5 + 13.5) % 13.5;
        const rz = ((r.z0 + dist * 0.85) % 26.0 + 26.0) % 26.0 - 14.0;
        const dx = r.x - camera.position.x;
        const dy = ry - camera.position.y;
        const dz = rz - camera.position.z;
        const nearCam = (dx * dx + dy * dy + dz * dz) < 2.8;
        dummy.position.set(r.x, ry, rz);
        dummy.rotation.set(0.28, camera.rotation.y, -0.06);
        dummy.scale.set(1, nearCam ? 0.0 : r.scaleY, 1);
        dummy.updateMatrix();
        rainMesh.setMatrixAt(i, dummy.matrix);
      }
      rainMesh.instanceMatrix.needsUpdate = true;
    }
  }
}

// ============================================================================
// MAIN DETERMINISTIC ENTRY POINT: window.seek(t)
// ============================================================================
window.__READY__ = false;

window.seek = function (tRaw) {
  const t = clamp(Number(tRaw) || 0, 0, DURATION);
  updateOverlay(t);

  if (t < DROP_TIME) {
    // Pass 1: Crisp Pastel Clay Viewport
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.04;
    renderer.setRenderTarget(null);
    updateWorldForTime(t, false);
    renderer.render(clayScene, camera);
  } else {
    // Pass 2: Photorealistic Rainy Forest — 5-sample Shutter Accumulation + HDR Bloom + Filmic Grade
    renderer.toneMapping = THREE.NoToneMapping;
    renderer.setRenderTarget(accumTarget);
    renderer.setClearColor(0x000000, 1);
    renderer.clear();

    accumMat.uniforms.uWeight.value = 1.0 / SUB_SAMPLES;

    for (let k = 0; k < SUB_SAMPLES; k++) {
      const frac = SUB_SAMPLES > 1 ? (k / (SUB_SAMPLES - 1)) * 2.0 - 1.0 : 0.0;
      const worldDt = frac * SHUTTER_HALF * 0.38; // tight silky panning streak on trees
      const tk = clamp(t + worldDt, DROP_TIME, DURATION);
      const isCenter = (k === Math.floor(SUB_SAMPLES / 2));
      updateWorldForTime(tk, true, frac * SHUTTER_HALF, isCenter);

      // Update reflector ONLY once per frame (center/first sample) -> 2.5x faster & cleaner reflections!
      wetRoad.onBeforeRender = (k === 0) ? wetRoadRenderFn : noopRenderFn;
      wetRoad.forceUpdate = (k === 0);

      renderer.setRenderTarget(subTarget);
      renderer.render(realScene, camera);

      // Additively accumulate sub-frame into accumTarget
      fsScene.children.length = 0;
      fsScene.add(accumQuad);
      renderer.setRenderTarget(accumTarget);
      renderer.autoClear = false;
      renderer.render(fsScene, fsCam);
      renderer.autoClear = true;
    }
    wetRoad.onBeforeRender = wetRoadRenderFn;

    // HDR Bloom applied in-place on accumTarget (linear HDR)
    bloomPass.render(renderer, null, accumTarget, 0, false);

    // Beat-drop flash pulse & smooth end fade-out
    const dtDrop = t - DROP_TIME;
    const flash = dtDrop >= 0 && dtDrop < 0.22 ? Math.exp(-dtDrop * 18.0) * 0.85 : 0.0;
    const fade = 1.0 - smoothstep(19.35, 20.0, t);

    finalMat.uniforms.uExposure.value = 1.02;
    finalMat.uniforms.uFlash.value = flash;
    finalMat.uniforms.uFade.value = fade;

    fsScene.children.length = 0;
    fsScene.add(finalQuad);
    renderer.setRenderTarget(null);
    renderer.render(fsScene, fsCam);
  }
};

// ============================================================================
// INIT & BOOT
// ============================================================================
async function init() {
  const [clayGltf, realGltf] = await Promise.all([
    loadGLB('/models/skyline_r34_clay.glb'),
    loadGLB('/models/skyline_r34.glb'),
  ]);
  setupClayCar(clayGltf);
  setupRealCar(realGltf);

  // Warm-render both Pass 1 and Pass 2 to compile every shader & upload textures
  window.seek(0.0);
  window.seek(DROP_TIME + 0.2);
  window.seek(0.0);

  window.__READY__ = true;

  const params = new URLSearchParams(location.search);
  if (params.get('headless') !== '1') {
    const start = performance.now();
    function tick() {
      const elapsed = ((performance.now() - start) / 1000) % DURATION;
      window.seek(elapsed);
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }
}

init().catch((err) => {
  console.error('INIT_ERROR:', err);
  window.__INIT_ERROR__ = String(err);
});

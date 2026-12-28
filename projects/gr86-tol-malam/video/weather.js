import * as THREE from 'three';
import {
  DECK_HALF_W,
  EXHAUST_TIPS_LOCAL,
  FLAME_EVENTS,
  HEADLIGHTS_LOCAL,
  HEIGHT,
  LOOP_FRONT,
  LOOP_LEN,
  REAR_TIRES_LOCAL,
  SPEED,
  TAILLIGHTS_LOCAL,
  WIDTH,
  clamp,
  getCarKinematics,
  lerp,
  mulberry32,
  smoothstep,
} from './config.js';

/**
 * Cinema Rainy-Night VFX Suite for Toyota GR86 Custom — Tol Dalam Kota Night Rain:
 *   1.  26,000 Razor-Crisp Glassy Pouring Night Rain Streaks (post-DOF `rainScene` + soft `uSceneDepth` 3D occlusion)
 *   1B. 3,500 Animated Wet-Asphalt Raindrop Impact Crown Splashes (post-DOF `rainScene` + soft `uSceneDepth` 3D occlusion)
 *   2.  260 Rich Backlit Aerodynamic Tire-Vortex Water Spray Wake Plumes (32m reach, crystal-clear rear diffuser/plate)
 *   3.  Silky Sculpted Twin Volumetric Headlight Projector Cones + Anamorphic Mie Corona
 *   4.  Explosive Quad Burnt-Titanium Exhaust Backfire Flames + 52 Bouncing Ballistic Sparks + PointLight
 *   5.  64 Lush Moody Rainy-Night Highway Mist Ribbons (golden sodium + cool rain-slate, clean hero bubble)
 *
 * 100% deterministic (mulberry32 + pure functions of t, dist, carKin, camera).
 */

const RAIN_COUNT = 13500;
const SPLASH_COUNT = 2200;
const SPRAY_COUNT = 260;
const SPARK_COUNT = 52;
const MIST_COUNT = 64;
const WAKE_SAMPLES = 8;

const FLAME_ORANGE = new THREE.Color('#ff6b1a');
const FLAME_BLUE = new THREE.Color('#42a8ff');
const TEMP_COLOR = new THREE.Color();

/**
 * Deterministic electric-blue ignition/finale mix factor in [0..1] synchronized to FLAME_EVENTS.
 * Shared across exhaust flame shells, dynamic PointLight, spray plume flash, and raindrop lighting.
 */
function getFlameBlueMix(t) {
  let bestBlue = 0.0;
  let bestWeight = 0.0;
  for (let i = 0; i < FLAME_EVENTS.length; i++) {
    const ev = FLAME_EVENTS[i];
    if (t >= ev.t0 && t <= ev.t0 + ev.dur) {
      const u = (t - ev.t0) / ev.dur;
      // Sharp unburnt-fuel electric-blue plasma pop on ignition, tapering into blazing amber-orange
      const ignitionPop = (1.0 - smoothstep(0.04, 0.36, u)) * 0.68;
      // Extra vivid blue-orange contrast on the massive Shot 8 finale burst
      const isFinale = ev.intensity >= 1.12 ? 1.0 : 0.0;
      const finaleWave =
        isFinale * (0.30 + 0.36 * Math.pow(0.5 + 0.5 * Math.sin(u * 26.0 + 1.1), 2.0));
      const flicker = 0.09 * (0.5 + 0.5 * Math.sin(u * 52.0 + ev.t0 * 11.3));
      const blue = clamp(ignitionPop + finaleWave + flicker, 0.0, 0.90);
      if (ev.intensity >= bestWeight) {
        bestWeight = ev.intensity;
        bestBlue = blue;
      }
    }
  }
  return bestBlue;
}

/**
 * Generates a deterministic 256x256 wispy swirling water-vapor CanvasTexture
 * with domain-warped 4-octave periodic value noise and airy internal filaments
 * (reads as translucent photorealistic spray vapor instead of solid airbrush puffs).
 */
function createOrganicMistTexture(seed = 8602, wispy = true) {
  const size = 256;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');

  const rand = mulberry32(seed);

  // Build deterministic 2D periodic value-noise lattice (32x32)
  const gridN = 32;
  const lattice = new Float32Array(gridN * gridN);
  for (let i = 0; i < lattice.length; i++) {
    lattice[i] = rand();
  }

  function sampleGrid(gx, gy) {
    const x0 = ((Math.floor(gx) % gridN) + gridN) % gridN;
    const y0 = ((Math.floor(gy) % gridN) + gridN) % gridN;
    const x1 = (x0 + 1) % gridN;
    const y1 = (y0 + 1) % gridN;
    const fx = gx - Math.floor(gx);
    const fy = gy - Math.floor(gy);
    const sx = fx * fx * (3.0 - 2.0 * fx);
    const sy = fy * fy * (3.0 - 2.0 * fy);

    const v00 = lattice[y0 * gridN + x0];
    const v10 = lattice[y0 * gridN + x1];
    const v01 = lattice[y1 * gridN + x0];
    const v11 = lattice[y1 * gridN + x1];
    const vx0 = v00 + (v10 - v00) * sx;
    const vx1 = v01 + (v11 - v01) * sx;
    return vx0 + (vx1 - vx0) * sy;
  }

  function fbm2(u, v) {
    let sum = 0.0;
    let amp = 0.52;
    let freq = wispy ? 4.5 : 3.2;
    for (let oct = 0; oct < 4; oct++) {
      sum += amp * sampleGrid(u * freq + oct * 3.7, v * freq + oct * 5.3);
      freq *= 2.05;
      amp *= 0.5;
    }
    return sum;
  }

  // Generate overlapping off-center vapor lobes
  const puffCount = wispy ? 30 : 20;
  const puffs = [];
  for (let i = 0; i < puffCount; i++) {
    const angle = rand() * Math.PI * 2.0;
    const dist = Math.pow(rand(), wispy ? 0.66 : 0.80) * (wispy ? 0.28 : 0.22);
    puffs.push({
      cx: 0.5 + Math.cos(angle) * dist,
      cy: 0.5 + Math.sin(angle) * dist,
      r: (wispy ? 0.11 : 0.18) + rand() * (wispy ? 0.17 : 0.22),
      w: 0.25 + rand() * 0.50,
    });
  }

  const img = ctx.createImageData(size, size);
  const data = img.data;

  for (let py = 0; py < size; py++) {
    const v = (py + 0.5) / size;
    const dy0 = v - 0.5;
    for (let px = 0; px < size; px++) {
      const u = (px + 0.5) / size;
      const dx0 = u - 0.5;
      const radial = Math.sqrt(dx0 * dx0 + dy0 * dy0) * 2.0; // 0 at center, 1 at edge

      let lobe = 0.0;
      for (let k = 0; k < puffs.length; k++) {
        const p = puffs[k];
        const dx = u - p.cx;
        const dy = v - p.cy;
        const d = Math.sqrt(dx * dx + dy * dy) / p.r;
        if (d < 1.0) {
          const s = 1.0 - d * d;
          lobe += s * s * p.w;
        }
      }
      lobe = 1.0 - Math.exp(-lobe * (wispy ? 0.82 : 0.90));

      // Strong domain-warped fBM wisps for turbulent water-vapor curl filaments
      const warpAmt = wispy ? 0.34 : 0.18;
      const warpX = fbm2(u + 0.17, v + 0.43) - 0.5;
      const warpY = fbm2(u + 0.61, v + 0.29) - 0.5;
      const n1 = fbm2(u * 1.2 + warpX * warpAmt, v * 1.2 + warpY * warpAmt);
      const n2 = fbm2(u * 2.6 - warpY * 0.18, v * 2.6 + warpX * 0.18);

      let wisp;
      if (wispy) {
        // Airy filaments with genuine wispy translucency between vapor curls
        wisp = clamp(0.16 + 1.08 * smoothstep(0.24, 0.84, n1 * 0.72 + n2 * 0.28), 0.0, 1.25);
      } else {
        // Ultra-soft velvety atmospheric mist sheet for highway ambience
        wisp = clamp(0.58 + 0.55 * n1 + 0.18 * (n2 - 0.5), 0.0, 1.15);
      }

      // Smooth outer envelope ensures exact 0.0 alpha well before quad borders
      const edgeMask = Math.pow(1.0 - smoothstep(wispy ? 0.10 : 0.08, 0.94, radial), wispy ? 1.75 : 1.85);
      const alpha = clamp(lobe * wisp * edgeMask, 0.0, 1.0);

      // Clean silver-white internal volumetric shading
      const shade = clamp(0.78 + 0.20 * n1 + 0.10 * (0.5 - dy0) - 0.10 * radial, 0.58, 1.0);
      const rgb = Math.round(shade * 255);
      const idx = (py * size + px) * 4;
      data[idx] = rgb;
      data[idx + 1] = rgb;
      data[idx + 2] = rgb;
      data[idx + 3] = Math.round(alpha * 255);
    }
  }

  ctx.putImageData(img, 0, 0);

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

/**
 * Generates a razor-sharp projector LED Mie corona + subtle cinematic blue-white anamorphic streak
 * (compact vertical spread so the GR86's amber J-DRL, grille & front bumper stay razor-sharp).
 */
function createHeadlightCoronaTexture() {
  const w = 256;
  const h = 128;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  const img = ctx.createImageData(w, h);
  const data = img.data;

  for (let y = 0; y < h; y++) {
    const dy = ((y + 0.5) / h) * 2.0 - 1.0;
    for (let x = 0; x < w; x++) {
      const dx = ((x + 0.5) / w) * 2.0 - 1.0;
      // Aspect-corrected radial distance for pinpoint circular core (plane is 2:1)
      const rCore = Math.sqrt((dx * 2.0) * (dx * 2.0) + dy * dy);
      const rEllip = Math.sqrt(dx * dx + dy * dy);

      // Pinpoint LED projector core
      const core = Math.exp(-rCore * rCore * 38.0) * 0.92;
      // Tight, restrained optical rain-mist halo (zero foggy washout over grille!)
      const halo = Math.exp(-rCore * 6.4) * 0.20;
      // Subtle cinematic horizontal anamorphic streak (thin & razor-clean)
      const anamPrimary = Math.exp(-Math.abs(dy) * 26.0) * Math.exp(-Math.abs(dx) * 3.2) * 0.44;
      const anamFine = Math.exp(-Math.abs(dy) * 52.0) * Math.exp(-Math.abs(dx) * 1.8) * 0.18;

      const mask = 1.0 - smoothstep(0.70, 0.98, rEllip);
      const anam = (anamPrimary + anamFine) * mask;
      const total = clamp((core + halo) * mask + anam, 0.0, 1.0);

      // Neutral crisp white core + delicate sapphire-ice blue anamorphic halation tint
      const rCol = clamp((core * 1.00 + halo * 0.78) * mask + anam * 0.58, 0.0, 1.0);
      const gCol = clamp((core * 0.99 + halo * 0.88) * mask + anam * 0.80, 0.0, 1.0);
      const bCol = clamp((core * 1.00 + halo * 1.00) * mask + anam * 1.00, 0.0, 1.0);

      const idx = (y * w + x) * 4;
      data[idx] = Math.round(rCol * 255);
      data[idx + 1] = Math.round(gCol * 255);
      data[idx + 2] = Math.round(bCol * 255);
      data[idx + 3] = Math.round(total * 255);
    }
  }
  ctx.putImageData(img, 0, 0);

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.needsUpdate = true;
  return tex;
}

/**
 * SUBSYSTEM 1: 26,000 Razor-Crisp Glassy Pouring Night Rain Streaks
 * Rendered into dedicated post-DOF `rainScene` (or fallback `scene`) with exact soft 3D occlusion
 * against `uSceneDepth` so pouring rain stays razor-crisp and never gets smeared by motion blur or bokeh!
 */
function buildRainSystem(targetScene, useRainScene) {
  const rand = mulberry32(8601);

  const baseQuad = new THREE.PlaneGeometry(1, 1);
  const geom = new THREE.InstancedBufferGeometry();
  geom.index = baseQuad.index;
  geom.attributes.position = baseQuad.attributes.position;
  geom.attributes.uv = baseQuad.attributes.uv;
  geom.instanceCount = RAIN_COUNT;

  const seedPos = new Float32Array(RAIN_COUNT * 3);
  const params = new Float32Array(RAIN_COUNT * 4);

  const VOL_X = 34.0;
  const VOL_Y = 18.0;
  const VOL_Z = 38.0;

  for (let i = 0; i < RAIN_COUNT; i++) {
    seedPos[i * 3 + 0] = rand() * VOL_X;
    seedPos[i * 3 + 1] = rand() * VOL_Y;
    seedPos[i * 3 + 2] = rand() * VOL_Z;

    params[i * 4 + 0] = 0.85 + rand() * 0.40;       // fall speed multiplier (0.85 .. 1.25)
    params[i * 4 + 1] = 0.30 + rand() * 0.32;       // delicate natural rain streak length (0.30 .. 0.62 m)
    params[i * 4 + 2] = 0.0038 + rand() * 0.0034;   // ultra-fine hair-thin glassy raindrop width (3.8 .. 7.2 mm)
    params[i * 4 + 3] = rand() * 6.2831853;         // deterministic phase / sparkle variation
  }

  geom.setAttribute('aSeedPos', new THREE.InstancedBufferAttribute(seedPos, 3));
  geom.setAttribute('aParams', new THREE.InstancedBufferAttribute(params, 4));

  const uniforms = {
    uTime: { value: 0.0 },
    uScrollDist: { value: 0.0 },
    uCamPos: { value: new THREE.Vector3() },
    uCarInvMatrix: { value: new THREE.Matrix4() },
    uFlame: { value: 0.0 },
    uFlameBlue: { value: 0.0 },
    uVolume: { value: new THREE.Vector3(VOL_X, VOL_Y, VOL_Z) },
    uSpeed: { value: SPEED },
    uHeadL: { value: new THREE.Vector3(...HEADLIGHTS_LOCAL[0]) },
    uHeadR: { value: new THREE.Vector3(...HEADLIGHTS_LOCAL[1]) },
    uTailL: { value: new THREE.Vector3(...TAILLIGHTS_LOCAL[0]) },
    uTailR: { value: new THREE.Vector3(...TAILLIGHTS_LOCAL[1]) },
    uSceneDepth: { value: null },
    uUseDepth: { value: 0.0 },
    uResolution: { value: new THREE.Vector2(WIDTH, HEIGHT) },
    uCamNear: { value: 0.08 },
    uCamFar: { value: 380.0 },
  };

  const mat = new THREE.ShaderMaterial({
    uniforms,
    transparent: true,
    depthWrite: false,
    depthTest: !useRainScene,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    toneMapped: false,
    vertexShader: /* glsl */ `
      attribute vec3 aSeedPos;
      attribute vec4 aParams;

      uniform float uTime;
      uniform float uScrollDist;
      uniform vec3 uCamPos;
      uniform mat4 uCarInvMatrix;
      uniform float uFlame;
      uniform float uFlameBlue;
      uniform vec3 uVolume;
      uniform float uSpeed;
      uniform vec3 uHeadL;
      uniform vec3 uHeadR;
      uniform vec3 uTailL;
      uniform vec3 uTailR;

      varying vec2 vUv;
      varying vec3 vColor;
      varying float vAlpha;
      varying float vSeed;
      varying float vLinearDepth;

      void main() {
        vUv = uv;
        vSeed = aParams.w;

        float speedMul = aParams.x;
        float baseLen = aParams.y;
        float baseWidth = aParams.z;

        // Natural gravity-dominated pouring tropical monsoon angle (~35-55 deg from vertical, never flat warp lasers!)
        float windX = -2.4 + 0.45 * sin(uTime * 0.85 + aParams.w * 2.0);
        float fallY = -22.5 * speedMul;
        float streakZMul = 0.28 + 0.18 * fract(aParams.w * 1.73);
        vec3 vel = vec3(windX, fallY, uSpeed * streakZMul);

        // Bias toroidal center slightly forward along view XZ so dense pouring rain extends cleanly ahead of camera
        vec3 camFwd = -vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]);
        vec3 wrapCenter = uCamPos + vec3(camFwd.x * 4.0, 0.0, camFwd.z * 5.0);

        // Advect smoothly through world space and wrap toroidally around wrapCenter
        vec3 rawPos = aSeedPos + vec3(windX * uTime, fallY * uTime, uScrollDist * 0.42);
        vec3 rel = mod(rawPos - wrapCenter + 0.5 * uVolume, uVolume) - 0.5 * uVolume;
        vec3 worldPos = wrapCenter + rel;

        // Soft outer-box fade so toroidal wrapping is 100% invisible
        vec3 boxNorm = abs(rel) / (0.5 * uVolume);
        float boxFade = 1.0 - smoothstep(0.80, 1.0, max(boxNorm.x, max(boxNorm.y, boxNorm.z)));

        // Crisp near-camera & smooth far-distance fades (near/mid rain stays unmistakable, far blends gently into bokeh)
        vec3 toCamVec = uCamPos - worldPos;
        float camDist = length(toCamVec);
        float nearFade = smoothstep(1.35, 2.75, camDist);
        float farFade = 1.0 - smoothstep(16.0, 32.0, camDist);

        // Clip raindrops beneath the solid elevated toll deck (|X| < 12.6, Y < 0)
        // while allowing rain to keep falling into the city canyon beside the viaduct
        float overDeck = 1.0 - smoothstep(12.1, 13.2, abs(worldPos.x));
        float deckFade = mix(1.0, smoothstep(-0.08, 0.14, worldPos.y), overDeck);

        // Transform into hero car-local space for exact car lighting & widebody exclusion
        vec3 localPos = (uCarInvMatrix * vec4(worldPos, 1.0)).xyz;

        // Keep rain cleanly outside solid GR86 widebody & cabin volume
        vec3 cabinBox = max(abs(localPos - vec3(0.0, 0.68, 0.05)) - vec3(0.96, 0.58, 2.08), 0.0);
        float cabinFade = smoothstep(0.0, 0.26, length(cabinBox));

        // ---- PHOTOREALISTIC GLASSY NIGHT-RAIN LIGHTING (delicate translucent water filaments, NEVER bright meteors!) ----
        // 1. Subtle cool translucent silver-blue ambient rainfall
        float dropBright = 0.72 + 0.48 * fract(aParams.w * 3.17);
        vec3 litColor = vec3(0.54, 0.67, 0.85) * 0.24 * dropBright;
        float litAlphaBoost = 0.0;

        // 2. Soft golden-amber rain catching overhead PJU streetlamp cones (every 30m)
        float lampZ = mod(worldPos.z - uScrollDist + 15.0, 30.0) - 15.0;
        float lampX = abs(worldPos.x) - 2.75;
        float belowLamp = smoothstep(10.8, 7.6, worldPos.y) * smoothstep(-0.12, 1.05, worldPos.y);
        float coneSpread = 1.0 + max(0.0, 9.0 - worldPos.y) * 0.44;
        float lampRadialD2 = (lampX * lampX + lampZ * lampZ) / (coneSpread * coneSpread * 6.8);
        float lampHit = exp(-lampRadialD2) * belowLamp * (1.0 - smoothstep(8.5, 16.2, abs(worldPos.x)));
        litColor += vec3(0.95, 0.72, 0.36) * lampHit * 0.44;
        litAlphaBoost += lampHit * 0.14;

        // 3. Crisp ice-white rain illuminated inside the twin GR86 LED headlight cones
        if (localPos.z < -1.6 && localPos.z > -38.0) {
          vec3 beamDir = normalize(vec3(0.0, -0.0436, -1.0));
          vec3 dL = localPos - uHeadL;
          vec3 dR = localPos - uHeadR;
          float tL = max(0.0, dot(dL, beamDir));
          float tR = max(0.0, dot(dR, beamDir));
          float rL = length(dL - beamDir * tL);
          float rR = length(dR - beamDir * tR);
          float coneRL = 0.24 + tL * 0.120;
          float coneRR = 0.24 + tR * 0.120;
          float inL = (1.0 - smoothstep(coneRL * 0.16, coneRL, rL)) * exp(-tL * 0.058) * smoothstep(0.0, 0.70, tL);
          float inR = (1.0 - smoothstep(coneRR * 0.16, coneRR, rR)) * exp(-tR * 0.058) * smoothstep(0.0, 0.70, tR);
          float headHit = clamp(inL + inR, 0.0, 1.25);
          litColor += vec3(0.98, 1.18, 1.45) * headHit * 0.56;
          litAlphaBoost += headHit * 0.22;
        }

        // 4. Gentle crimson tint near rear taillights (safely guarded > 2.4m from camera)
        if (localPos.z > 1.85 && localPos.z < 9.2) {
          float dzRear = localPos.z - 2.04;
          float dTL = length((localPos - uTailL) * vec3(0.70, 1.05, 0.38));
          float dTR = length((localPos - uTailR) * vec3(0.70, 1.05, 0.38));
          float tailGlow = clamp(exp(-dTL * dTL * 0.65) + exp(-dTR * dTR * 0.65), 0.0, 1.0)
                         * smoothstep(0.0, 0.60, dzRear)
                         * (1.0 - smoothstep(4.5, 9.0, dzRear));
          float tailSafe = smoothstep(2.4, 4.4, camDist);
          litColor += vec3(0.85, 0.12, 0.09) * tailGlow * 0.20 * tailSafe;
          litAlphaBoost += tailGlow * 0.06 * tailSafe;
        }

        // 5. Quad exhaust backfire flame flash zone (only active during the 6 FLAME_EVENTS)
        if (uFlame > 0.005) {
          vec3 dFlame = localPos - vec3(0.0, 0.28, 2.75);
          float flameDist = length(dFlame * vec3(0.68, 0.86, 0.48));
          float flameHit = exp(-flameDist * flameDist * 0.068) * uFlame * smoothstep(2.1, 3.9, camDist);
          vec3 flameTint = mix(vec3(1.25, 0.58, 0.14), vec3(0.42, 0.92, 1.65), uFlameBlue);
          litColor += flameTint * flameHit * 0.48;
          litAlphaBoost += flameHit * 0.18;
        }

        // Build camera-facing streak ribbon aligned with natural diagonal 3D rainfall velocity
        vec3 streakDir = normalize(vel);
        vec3 toCam = toCamVec / max(camDist, 0.0001);
        vec3 rawSide = cross(streakDir, toCam);
        float sinAngle = length(rawSide);
        vec3 side = sinAngle > 0.005 ? (rawSide / sinAngle) : vec3(1.0, 0.0, 0.0);

        // Delicate natural rain streak length with foreshortening
        float shutterLen = baseLen * mix(0.32, 1.0, clamp(sinAngle * 1.35, 0.0, 1.0));
        // Minimal distance width boost so rain stays fine & glassy at every distance
        float width = baseWidth * (1.0 + clamp(camDist * 0.028, 0.0, 1.45));

        vec3 offset = side * (position.x * width) + streakDir * (position.y * shutterLen);
        vec3 finalPos = worldPos + offset;

        vColor = litColor;
        vAlpha = clamp((0.15 + litAlphaBoost) * boxFade * nearFade * farFade * deckFade * cabinFade, 0.0, 0.44);

        vec4 viewPos = viewMatrix * vec4(finalPos, 1.0);
        vLinearDepth = -viewPos.z;
        gl_Position = projectionMatrix * viewPos;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uSceneDepth;
      uniform float uUseDepth;
      uniform vec2 uResolution;
      uniform float uCamNear;
      uniform float uCamFar;

      varying vec2 vUv;
      varying vec3 vColor;
      varying float vAlpha;
      varying float vSeed;
      varying float vLinearDepth;

      void main() {
        // Ultra-delicate glassy water filament tapering smoothly at BOTH ends (zero glowing meteor head!)
        float edgeX = 1.0 - smoothstep(0.30, 0.50, abs(vUv.x - 0.5));
        float dx = (vUv.x - 0.5) * 4.2;
        float across = exp(-(dx * dx)) * edgeX;

        float along = smoothstep(0.0, 0.28, vUv.y) * (1.0 - smoothstep(0.72, 1.0, vUv.y));
        float glint = 0.84 + 0.16 * sin(vUv.y * 12.0 + vSeed * 9.0);
        float alpha = clamp(across * along * glint * vAlpha, 0.0, 0.42);
        if (alpha < 0.003) discard;

        if (uUseDepth > 0.5) {
          vec2 screenUv = gl_FragCoord.xy / uResolution;
          float rawZ = texture2D(uSceneDepth, clamp(screenUv, 0.001, 0.999)).x;
          float ndc = rawZ * 2.0 - 1.0;
          float sceneDepth = (2.0 * uCamNear * uCamFar) / max(0.0001, uCamFar + uCamNear - ndc * (uCamFar - uCamNear));
          // Smooth depth occlusion: rain behind GR86, traffic, gantries or barriers is cleanly occluded!
          float occ = smoothstep(vLinearDepth - 0.12, vLinearDepth + 0.18, sceneDepth);
          if (occ < 0.01) discard;
          alpha *= occ;
        }

        // Translucent liquid glass filament (AdditiveBlending multiplies rgb * alpha once -> silky cinema rain!)
        gl_FragColor = vec4(vColor * 0.72, alpha);
      }
    `,
  });

  const mesh = new THREE.Mesh(geom, mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = 10;
  targetScene.add(mesh);

  return { mesh, uniforms };
}

/**
 * SUBSYSTEM 1B: 3,500 Animated Wet-Asphalt Raindrop Impact Crown Splashes
 * Toroidally wrapped flat across the elevated toll carriageway (|worldX| < 11.8 m, excluding center
 * median & GR86 underbody) inside a 24.0 m x 30.0 m patch at Y = 0.005 .. 0.16 m.
 * Rendered into post-DOF `rainScene` with soft 3D `uSceneDepth` occlusion so erupting water crowns
 * around spinning tires, front splitter, headlights & PJU lamp pools read with razor-crisp realism!
 */
function buildRainSplashSystem(targetScene, useRainScene) {
  const rand = mulberry32(8611);

  const baseQuad = new THREE.PlaneGeometry(1, 1);
  const geom = new THREE.InstancedBufferGeometry();
  geom.index = baseQuad.index;
  geom.attributes.position = baseQuad.attributes.position;
  geom.attributes.uv = baseQuad.attributes.uv;
  geom.instanceCount = SPLASH_COUNT;

  const PATCH_X = 24.0;
  const PATCH_Z = 30.0;

  const aSeedPos = new Float32Array(SPLASH_COUNT * 3);     // x = x0 in [0..24], y = phase in [0..1], z = z0 in [0..30]
  const aSplashParams = new Float32Array(SPLASH_COUNT * 4); // x = speedJitter, y = sizeJitter, z = seed, w = brightJitter

  for (let i = 0; i < SPLASH_COUNT; i++) {
    aSeedPos[i * 3 + 0] = rand() * PATCH_X;
    aSeedPos[i * 3 + 1] = rand();
    aSeedPos[i * 3 + 2] = rand() * PATCH_Z;

    aSplashParams[i * 4 + 0] = rand() * 2.2;            // cycle speed jitter (total freq 3.8 .. 6.0 Hz)
    aSplashParams[i * 4 + 1] = rand();                  // size jitter [0..1]
    aSplashParams[i * 4 + 2] = rand() * 6.2831853;      // deterministic crown variation seed
    aSplashParams[i * 4 + 3] = 0.78 + rand() * 0.52;    // sparkle brightness variation
  }

  geom.setAttribute('aSeedPos', new THREE.InstancedBufferAttribute(aSeedPos, 3));
  geom.setAttribute('aSplashParams', new THREE.InstancedBufferAttribute(aSplashParams, 4));

  const uniforms = {
    uTime: { value: 0.0 },
    uScrollDist: { value: 0.0 },
    uCamPos: { value: new THREE.Vector3() },
    uCarInvMatrix: { value: new THREE.Matrix4() },
    uFlame: { value: 0.0 },
    uFlameBlue: { value: 0.0 },
    uPatch: { value: new THREE.Vector2(PATCH_X, PATCH_Z) },
    uTailL: { value: new THREE.Vector3(...TAILLIGHTS_LOCAL[0]) },
    uTailR: { value: new THREE.Vector3(...TAILLIGHTS_LOCAL[1]) },
    uSceneDepth: { value: null },
    uUseDepth: { value: 0.0 },
    uResolution: { value: new THREE.Vector2(WIDTH, HEIGHT) },
    uCamNear: { value: 0.08 },
    uCamFar: { value: 380.0 },
  };

  const mat = new THREE.ShaderMaterial({
    uniforms,
    transparent: true,
    depthWrite: false,
    depthTest: !useRainScene,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    toneMapped: false,
    vertexShader: /* glsl */ `
      attribute vec3 aSeedPos;
      attribute vec4 aSplashParams;

      uniform float uTime;
      uniform float uScrollDist;
      uniform vec3 uCamPos;
      uniform mat4 uCarInvMatrix;
      uniform float uFlame;
      uniform float uFlameBlue;
      uniform vec2 uPatch;
      uniform vec3 uTailL;
      uniform vec3 uTailR;

      varying vec2 vUv;
      varying vec3 vColor;
      varying float vAlpha;
      varying float vAge;
      varying float vSeed;
      varying float vLinearDepth;

      void main() {
        vUv = uv;
        float speedJitter = aSplashParams.x;
        float sizeJitter = aSplashParams.y;
        float seed = aSplashParams.z;
        float brightJitter = aSplashParams.w;

        vSeed = seed;

        // Fast deterministic raindrop impact eruption cycle
        float age = fract(uTime * (3.8 + speedJitter) + aSeedPos.y);
        vAge = age;

        // Toroidally wrap within 24.0m x 30.0m patch biased slightly ahead of camera along viewing direction
        vec3 camFwd = -vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]);
        float centerX = clamp(uCamPos.x, -0.35, 0.35);
        float centerZ = uCamPos.z + camFwd.z * 7.0;

        float relX = mod(aSeedPos.x - centerX + 0.5 * uPatch.x, uPatch.x) - 0.5 * uPatch.x;
        float worldX = centerX + relX;

        // Stick splashes physically to the scrolling wet asphalt (+uScrollDist along +Z)
        float rawZ = aSeedPos.z + uScrollDist;
        float relZ = mod(rawZ - centerZ + 0.5 * uPatch.y, uPatch.y) - 0.5 * uPatch.y;
        float worldZ = centerZ + relZ;

        // Strict toll carriageway mask: |worldX| < 11.8 m and cleanly outside center Jersey median (|worldX| > 0.62 m)
        float outerRoadMask = 1.0 - smoothstep(11.2, 11.8, abs(worldX));
        float medianMask = smoothstep(0.58, 0.78, abs(worldX));
        float roadMask = outerRoadMask * medianMask;

        // Invisible Z-patch boundary fade
        float patchFadeZ = 1.0 - smoothstep(0.76, 1.0, abs(relZ) / (0.5 * uPatch.y));

        vec3 basePos = vec3(worldX, 0.005, worldZ);
        vec3 localPos = (uCarInvMatrix * vec4(basePos, 1.0)).xyz;

        // Rain cannot strike asphalt directly beneath the solid GR86 chassis
        vec2 underCar = max(abs(localPos.xz - vec2(0.0, 0.02)) - vec2(0.95, 2.08), 0.0);
        float carClear = smoothstep(0.0, 0.20, length(underCar));

        float camDist = length(uCamPos - basePos);
        float nearFade = smoothstep(1.05, 2.15, camDist);
        float farFade = 1.0 - smoothstep(13.5, 25.0, camDist);

        // ---- DELICATE PHOTOREALISTIC WET-ASPHALT MICRO-MIST IMPACT SPLASHES ----
        // Nearly invisible on unlit dark asphalt; subtly sparkles ONLY where real lights hit the wet road!
        vec3 litColor = vec3(0.42, 0.54, 0.70) * 0.16 * brightJitter;
        float litAlpha = 0.035;

        // 2. Crisp micro-splashes inside GR86 twin LED headlight pools
        if (localPos.z < -1.35 && localPos.z > -32.0) {
          float tFwd = max(0.0, -localPos.z - 1.94);
          float poolW = 0.58 + tFwd * 0.24;
          float dL = (localPos.x - (-0.65 - tFwd * 0.028)) / poolW;
          float dR = (localPos.x - ( 0.65 + tFwd * 0.028)) / poolW;
          float headHit = clamp(exp(-(dL * dL) * 1.40) + exp(-(dR * dR) * 1.40), 0.0, 1.25)
                        * smoothstep(-1.35, -2.55, localPos.z)
                        * exp(-tFwd * 0.062);
          litColor += vec3(0.88, 1.05, 1.25) * headHit * 0.48;
          litAlpha += headHit * 0.24;
        }

        // 3. Soft warm micro-splashes inside overhead PJU streetlamp pools (every 30m)
        float lampZ = mod(worldZ - uScrollDist + 15.0, 30.0) - 15.0;
        float lampX = abs(worldX) - 3.35;
        float lampPool = exp(-(lampZ * lampZ * 0.017 + lampX * lampX * 0.026))
                       * (1.0 - smoothstep(8.2, 11.8, abs(worldX)));
        litColor += vec3(0.82, 0.54, 0.22) * lampPool * 0.36;
        litAlpha += lampPool * 0.14;

        // 4. Subtle crimson micro-mist splash behind taillights
        if (localPos.z > 1.65 && localPos.z < 11.5) {
          float dzRear = localPos.z - 2.04;
          vec2 dTL = (localPos.xz - uTailL.xz) * vec2(0.54, 0.26);
          vec2 dTR = (localPos.xz - uTailR.xz) * vec2(0.54, 0.26);
          float tailHit = clamp(exp(-dot(dTL, dTL) * 0.58) + exp(-dot(dTR, dTR) * 0.58), 0.0, 1.0)
                        * smoothstep(-0.35, 0.45, dzRear)
                        * (1.0 - smoothstep(5.0, 11.2, dzRear));
          litColor += vec3(0.85, 0.12, 0.09) * tailHit * 0.32;
          litAlpha += tailHit * 0.14;
        }

        // 5. Exhaust flame sparkle on asphalt impacts during FLAME_EVENTS
        if (uFlame > 0.005) {
          vec2 dF = (localPos.xz - vec2(0.0, 2.85)) * vec2(0.50, 0.28);
          float flameHit = exp(-dot(dF, dF)) * uFlame;
          vec3 flameTint = mix(vec3(1.15, 0.52, 0.12), vec3(0.36, 0.85, 1.45), uFlameBlue);
          litColor += flameTint * flameHit * 0.42;
          litAlpha += flameHit * 0.18;
        }

        // Tiny delicate real-world raindrop micro-splash (2.5..6.8 cm wide, 1.4..4.2 cm tall — NEVER giant glowing crowns!)
        vec3 camRight = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
        vec3 horizRight = vec3(camRight.x, 0.0, camRight.z);
        float hrLen = length(horizRight);
        horizRight = hrLen > 0.001 ? (horizRight / hrLen) : vec3(1.0, 0.0, 0.0);

        float popSin = max(0.0001, sin(age * 3.14159265));
        float splashH = popSin * (0.015 + 0.026 * sizeJitter);
        float splashW = mix(0.024, 0.068, pow(max(0.0001, age), 0.65)) * (0.82 + 0.32 * sizeJitter);

        vec3 finalPos = basePos
                      + horizRight * (position.x * splashW)
                      + vec3(0.0, 1.0, 0.0) * (uv.y * splashH);

        vColor = litColor;
        vAlpha = clamp(litAlpha * roadMask * patchFadeZ * carClear * nearFade * farFade, 0.0, 0.30);

        vec4 viewPos = viewMatrix * vec4(finalPos, 1.0);
        vLinearDepth = -viewPos.z;
        gl_Position = projectionMatrix * viewPos;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uSceneDepth;
      uniform float uUseDepth;
      uniform vec2 uResolution;
      uniform float uCamNear;
      uniform float uCamFar;

      varying vec2 vUv;
      varying vec3 vColor;
      varying float vAlpha;
      varying float vAge;
      varying float vSeed;
      varying float vLinearDepth;

      void main() {
        if (vAlpha < 0.004) discard;

        // Centered horizontal x in [-1, 1], upward y in [0, 1]
        vec2 p = vec2((vUv.x - 0.5) * 2.0, vUv.y);
        float a = vAge;

        // Soft organic water-impact vapor puff + delicate tiny horizontal splash mist (ZERO cartoonish 5-bead candles!)
        float puffW = mix(0.32, 0.85, pow(max(0.0001, a), 0.65));
        vec2 mp = vec2(p.x / puffW, (p.y - 0.30) / 0.42);
        float mistPuff = exp(-dot(mp, mp) * 2.8) * 0.58;

        // Tiny bright water rebound sparkle near impact center during first 45% of splash
        vec2 sp = vec2(p.x / 0.24, (p.y - mix(0.18, 0.56, a)) / 0.28);
        float centerSpark = exp(-dot(sp, sp) * 3.5) * (1.0 - smoothstep(0.15, 0.65, a)) * 0.52;

        float lifeFade = smoothstep(0.0, 0.12, a) * (1.0 - smoothstep(0.55, 1.0, a));
        float shape = (mistPuff + centerSpark) * lifeFade;
        float alpha = clamp(shape * vAlpha, 0.0, 0.28);
        if (alpha < 0.003) discard;

        if (uUseDepth > 0.5) {
          vec2 screenUv = gl_FragCoord.xy / uResolution;
          float rawZ = texture2D(uSceneDepth, clamp(screenUv, 0.001, 0.999)).x;
          float ndc = rawZ * 2.0 - 1.0;
          float sceneDepth = (2.0 * uCamNear * uCamFar) / max(0.0001, uCamFar + uCamNear - ndc * (uCamFar - uCamNear));
          float occ = smoothstep(vLinearDepth - 0.12, vLinearDepth + 0.18, sceneDepth);
          if (occ < 0.01) discard;
          alpha *= occ;
        }

        gl_FragColor = vec4(vColor * 0.65, alpha);
      }
    `,
  });

  const mesh = new THREE.Mesh(geom, mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = 9;
  targetScene.add(mesh);

  return { mesh, uniforms };
}

/**
 * SUBSYSTEM 2: Rich Backlit Twin Aerodynamic Tire-Vortex Water Spray Wake (260 Wispy Vapor Sprites)
 * Emits cleanly behind the two rear semi-slick tires (x = +-0.86, z = 1.60) billowing outward into
 * dramatic backlit 0.5m .. 32.0m plumes, with secondary diffuser low-mist starting ONLY past z >= 2.85m!
 * Keeps rear center (|x| < 0.72, z < 3.35m) CRYSTAL CLEAR so carbon diffuser, quad burnt-titanium
 * exhaust tips, GR 86 plate & F1 rain light shine unobstructed.
 */
function buildSprayWakeSystem(scene, sprayMistTexture) {
  const rand = mulberry32(8603);

  const baseQuad = new THREE.PlaneGeometry(1, 1);
  const geom = new THREE.InstancedBufferGeometry();
  geom.index = baseQuad.index;
  geom.attributes.position = baseQuad.attributes.position;
  geom.attributes.uv = baseQuad.attributes.uv;
  geom.instanceCount = SPRAY_COUNT;

  // Derive exact left/right tire-plume anchors from REAR_TIRES_LOCAL pushed cleanly to x = +-0.86, z = 1.60
  const leftTireX = Math.sign(REAR_TIRES_LOCAL[0][0]) * 0.86;
  const rightTireX = Math.sign(REAR_TIRES_LOCAL[1][0]) * 0.86;
  const tireY = REAR_TIRES_LOCAL[0][1] + 0.02;

  const emitters = [
    { pos: [leftTireX, tireY, 1.60],  side: -1.0, isDiffuser: 0.0, count: 100 },
    { pos: [rightTireX, tireY, 1.60], side:  1.0, isDiffuser: 0.0, count: 100 },
    // Soft secondary diffuser low-mist sheet starting ONLY past z >= 2.85m
    { pos: [-0.36, 0.10, 2.85],       side: -1.0, isDiffuser: 1.0, count: 30 },
    { pos: [ 0.36, 0.10, 2.85],       side:  1.0, isDiffuser: 1.0, count: 30 },
  ];

  const aOrigin = new Float32Array(SPRAY_COUNT * 4);     // xyz origin in car space, w = emitter side (-1/+1)
  const aLife = new Float32Array(SPRAY_COUNT * 4);       // x = phase, y = speedMul, z = sizeMul, w = isDiffuser
  const aTurbulence = new Float32Array(SPRAY_COUNT * 4); // x = latJitter, y = heightMul, z = initRot, w = seed

  let idx = 0;
  for (let e = 0; e < emitters.length; e++) {
    const em = emitters[e];
    for (let k = 0; k < em.count; k++) {
      // Stratified phase across [0..1] + jitter so the 28m wake never develops gaps
      const phase = (k + rand()) / em.count;

      aOrigin[idx * 4 + 0] = em.pos[0] + (rand() - 0.5) * 0.08;
      aOrigin[idx * 4 + 1] = em.pos[1] + rand() * 0.08;
      aOrigin[idx * 4 + 2] = em.pos[2] + (rand() - 0.5) * 0.10;
      aOrigin[idx * 4 + 3] = em.side;

      aLife[idx * 4 + 0] = phase;
      aLife[idx * 4 + 1] = 0.88 + rand() * 0.28; // advection speed multiplier
      aLife[idx * 4 + 2] = 0.78 + rand() * 0.44; // diameter scale jitter
      aLife[idx * 4 + 3] = em.isDiffuser;

      aTurbulence[idx * 4 + 0] = (rand() - 0.5) * 1.65; // lateral swirl offset
      aTurbulence[idx * 4 + 1] = 0.62 + rand() * 0.72;  // vertical loft multiplier
      aTurbulence[idx * 4 + 2] = rand() * 6.2831853;    // initial billboard roll
      aTurbulence[idx * 4 + 3] = rand() * 100.0;        // unique noise seed
      idx++;
    }
  }

  geom.setAttribute('aOrigin', new THREE.InstancedBufferAttribute(aOrigin, 4));
  geom.setAttribute('aLife', new THREE.InstancedBufferAttribute(aLife, 4));
  geom.setAttribute('aTurbulence', new THREE.InstancedBufferAttribute(aTurbulence, 4));

  const wakeXArray = new Float32Array(WAKE_SAMPLES);

  const uniforms = {
    uMistTex: { value: sprayMistTexture },
    uTime: { value: 0.0 },
    uScrollDist: { value: 0.0 },
    uCarPos: { value: new THREE.Vector3() },
    uCarYaw: { value: 0.0 },
    uCarInvMatrix: { value: new THREE.Matrix4() },
    uFlame: { value: 0.0 },
    uFlameBlue: { value: 0.0 },
    uTailL: { value: new THREE.Vector3(...TAILLIGHTS_LOCAL[0]) },
    uTailR: { value: new THREE.Vector3(...TAILLIGHTS_LOCAL[1]) },
    uWakeX: { value: wakeXArray },
  };

  // Premultiplied alpha blending for photorealistic translucent silver-grey vapor + selective rim glow
  const mat = new THREE.ShaderMaterial({
    uniforms,
    transparent: true,
    depthWrite: false,
    depthTest: true,
    blending: THREE.CustomBlending,
    blendEquation: THREE.AddEquation,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
    side: THREE.DoubleSide,
    toneMapped: false,
    vertexShader: /* glsl */ `
      attribute vec4 aOrigin;
      attribute vec4 aLife;
      attribute vec4 aTurbulence;

      uniform float uTime;
      uniform float uScrollDist;
      uniform vec3 uCarPos;
      uniform float uCarYaw;
      uniform mat4 uCarInvMatrix;
      uniform float uFlame;
      uniform float uFlameBlue;
      uniform vec3 uTailL;
      uniform vec3 uTailR;
      uniform float uWakeX[${WAKE_SAMPLES}];

      varying vec2 vUv;
      varying vec4 vMisc; // x=age, y=seed, z=opacity, w=flipX
      varying vec3 vMistColor;
      varying vec3 vTailRimGlow;
      varying vec3 vFlameGlow;
      varying vec3 vLampGlow;
      varying vec3 vLocalPos;

      float sampleWakeX(float ageNorm) {
        float f = clamp(ageNorm, 0.0, 1.0) * float(${WAKE_SAMPLES - 1});
        int i0 = int(floor(f));
        int i1 = min(i0 + 1, ${WAKE_SAMPLES - 1});
        float frac = f - float(i0);
        float x0 = uWakeX[0];
        float x1 = uWakeX[0];
        for (int k = 0; k < ${WAKE_SAMPLES}; k++) {
          if (k == i0) x0 = uWakeX[k];
          if (k == i1) x1 = uWakeX[k];
        }
        return mix(x0, x1, frac);
      }

      void main() {
        vUv = uv;
        float seed = aTurbulence.w;
        float flipX = step(0.5, fract(aTurbulence.w * 0.37)) * 2.0 - 1.0;

        float phase = aLife.x;
        float speedMul = aLife.y;
        float sizeMul = aLife.z;
        float isDiffuser = aLife.w;
        float sideSign = aOrigin.w;

        // Continuous deterministic lifecycle driven by highway scroll distance (0.5m .. 32.0m behind car)
        float age = max(0.0001, fract(phase + (uScrollDist / 32.0) * speedMul));

        // Tire plumes start 0.50m behind tire origin (z=2.10m) and billow out to 32.0m;
        // Secondary diffuser sheet starts at z=2.85 + 0.55 = 3.40m and stays low & airy
        float dz = mix(0.50, 0.55, isDiffuser) + 31.5 * pow(age, 1.32);

        // Tight aerodynamic exit behind rear tires billowing into wide swirling downstream rooster-tails
        float diam = mix(0.46, 3.85, pow(age, 0.82)) * sizeMul;
        if (isDiffuser > 0.5) {
          diam = mix(0.72, 3.25, pow(age, 0.82)) * sizeMul;
        }

        // Twin aerodynamic tire-vortex curve: curves cleanly OUTWARD from the tires (NEVER inward into diffuser!)
        float wakeSpread = sideSign * mix(0.14, 1.72, smoothstep(0.0, 0.92, age)) * (1.0 - 0.62 * isDiffuser);
        float vortexAngle = age * 8.2 + aTurbulence.z + uTime * 3.2;
        float vortexR = mix(0.03, 0.64, pow(age, 0.78));
        float swirlX = cos(vortexAngle) * vortexR * sideSign + aTurbulence.x * mix(0.04, 0.94, pow(age, 1.1));
        float swirlY = sin(vortexAngle) * vortexR * 0.40;

        // Dramatic billowing tire rooster-tail loft vs low ground-hugging diffuser mist sheet
        float loftY = mix(0.06, 2.65, pow(age, 0.84)) * aTurbulence.y;
        if (isDiffuser > 0.5) {
          loftY = mix(0.05, 1.45, pow(age, 0.88)) * aTurbulence.y;
        }

        // Exact curved S-wake world X following the GR86's historical lane weave!
        float trailCarX = sampleWakeX(dz / 32.0);
        float yawRotX = aOrigin.x * cos(uCarYaw) + aOrigin.z * sin(uCarYaw);
        float worldX = mix(uCarPos.x + yawRotX, trailCarX + aOrigin.x, smoothstep(0.0, 0.20, age))
                     + wakeSpread + swirlX;
        float worldZ = uCarPos.z + aOrigin.z + dz;
        float worldY = max(diam * 0.28, uCarPos.y + aOrigin.y + loftY + swirlY);

        vec3 centerWorld = vec3(worldX, worldY, worldZ);
        vec3 centerLocal = (uCarInvMatrix * vec4(centerWorld, 1.0)).xyz;

        // ---- DRAMATIC BACKLIT SILVER-SLATE WET-VAPOR PLUME LIGHTING ----
        // 1. Rich billowing silver-slate wet-vapor catching warm golden overhead PJU streetlamps downstream
        float lampZ = mod(worldZ - uScrollDist + 15.0, 30.0) - 15.0;
        float lampX = abs(worldX) - 2.75;
        float lampPool = exp(-(lampZ * lampZ * 0.015 + lampX * lampX * 0.018));

        vec3 silverVapor = vec3(0.38, 0.45, 0.56);
        vec3 goldenLampVapor = vec3(1.18, 0.76, 0.30);
        float downstream = smoothstep(2.0, 8.2, dz);
        vec3 mistCol = mix(silverVapor, goldenLampVapor, lampPool * (0.48 + 0.42 * downstream));
        vec3 lampGlow = vec3(0.95, 0.56, 0.18) * lampPool * downstream * 0.62;

        // 2. Dramatic RIM-LIT crimson taillight scatter along billowing twin plumes (0.5 .. 7.5m behind taillights)
        float dzTail = centerLocal.z - 2.04;
        float tailZEnv = smoothstep(0.15, 0.85, dzTail) * (1.0 - smoothstep(2.4, 7.5, dzTail));
        float dTL = length((centerLocal - uTailL) * vec3(0.58, 0.80, 0.22));
        float dTR = length((centerLocal - uTailR) * vec3(0.58, 0.80, 0.22));
        float tailProximity = clamp(exp(-dTL * dTL * 0.52) + exp(-dTR * dTR * 0.52), 0.0, 1.0) * tailZEnv;

        mistCol = mix(mistCol, vec3(0.72, 0.24, 0.22), clamp(tailProximity * 0.34, 0.0, 0.34));
        vec3 tailRimGlow = vec3(1.75, 0.16, 0.12) * tailProximity * 0.72;

        // 3. Blazing orange-amber + electric-blue firelight across billowing spray during all 6 FLAME_EVENTS!
        vec3 flameGlow = vec3(0.0);
        if (uFlame > 0.005) {
          float flameReach = (1.0 - smoothstep(0.20, 12.5, dz))
                           * exp(-abs(centerLocal.x) * 0.30)
                           * (1.0 - smoothstep(0.15, 3.5, worldY));
          float flameNear = (1.0 - smoothstep(0.15, 5.2, dz))
                          * exp(-abs(centerLocal.x) * 0.46);

          vec3 blazingAmber = vec3(3.85, 1.42, 0.22);
          vec3 electricBlue = vec3(0.68, 2.15, 4.75);
          vec3 fireCoreCol = mix(blazingAmber, electricBlue, uFlameBlue * 0.85);

          mistCol = mix(mistCol, vec3(1.28, 0.60, 0.22), clamp(flameReach * uFlame * 0.68, 0.0, 0.74));
          flameGlow = blazingAmber * flameReach * uFlame * 1.45
                    + fireCoreCol * flameNear * uFlame * 1.65;
        }

        // Camera-facing billboard with deterministic counter-rotating tire-vortex spin
        vec3 camRight = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
        vec3 camUp = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);

        float rot = aTurbulence.z + sideSign * (age * 3.8 + uTime * 1.45);
        float cs = cos(rot);
        float sn = sin(rot);
        vec2 rotXY = vec2(
          position.x * cs - position.y * sn,
          position.x * sn + position.y * cs
        ) * diam;

        vec3 finalPos = centerWorld + camRight * rotXY.x + camUp * rotXY.y;
        vLocalPos = (uCarInvMatrix * vec4(finalPos, 1.0)).xyz;

        // Smooth lifecycle opacity + clean near-lens fade (shows dramatic rooster-tail even in Shot 5 wheel-arch!)
        float lifeIn = smoothstep(0.0, 0.055, age);
        float lifeOut = pow(max(0.0001, 1.0 - smoothstep(0.24, 1.0, age)), 1.24);
        float camDist = length(cameraPosition - centerWorld);
        float camNearFade = smoothstep(1.05, 2.35, camDist);

        // ~1.85x richer billowing backlit wet-vapor visibility across all shots!
        float baseOp = isDiffuser > 0.5
          ? mix(0.172, 0.094, age)
          : mix(0.265, 0.138, age);

        float opacity = baseOp * lifeIn * lifeOut * camNearFade;
        vMisc = vec4(age, seed, opacity, flipX);
        vMistColor = mistCol;
        vTailRimGlow = tailRimGlow;
        vFlameGlow = flameGlow;
        vLampGlow = lampGlow;

        gl_Position = projectionMatrix * viewMatrix * vec4(finalPos, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uMistTex;
      uniform float uTime;

      varying vec2 vUv;
      varying vec4 vMisc; // x=age, y=seed, z=opacity, w=flipX
      varying vec3 vMistColor;
      varying vec3 vTailRimGlow;
      varying vec3 vFlameGlow;
      varying vec3 vLampGlow;
      varying vec3 vLocalPos;

      float hash21(vec2 p) {
        p = fract(p * vec2(123.34, 456.21));
        p += dot(p, p + 45.32);
        return fract(p.x * p.y);
      }

      float vnoise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        vec2 u = f * f * (3.0 - 2.0 * f);
        float a = hash21(i);
        float b = hash21(i + vec2(1.0, 0.0));
        float c = hash21(i + vec2(0.0, 1.0));
        float d = hash21(i + vec2(1.0, 1.0));
        return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
      }

      void main() {
        // Keep rear center of the GR86 (|x| < 0.72, z < 3.35m) CRYSTAL CLEAR!
        // Protects carbon rear diffuser, quad burnt-titanium tips, GR 86 plate & F1 rain light.
        float inRearZ = 1.0 - smoothstep(2.70, 3.65, vLocalPos.z);
        float inCenterX = 1.0 - smoothstep(0.64, 0.94, abs(vLocalPos.x));
        float rearClearMask = 1.0 - (inRearZ * inCenterX * 0.98);
        if (rearClearMask < 0.02) discard;

        float vAge = vMisc.x;
        float vSeed = vMisc.y;
        float vOpacity = vMisc.z;
        float vFlipX = vMisc.w;

        vec2 uvSample = vec2(vFlipX > 0.0 ? vUv.x : (1.0 - vUv.x), vUv.y);
        vec4 tex = texture2D(uMistTex, uvSample);

        // Swirling turbulent water-vapor shredding as plumes billow downstream
        vec2 nUv = vUv * 4.2 + vec2(vSeed * 0.13, -uTime * 1.65 - vAge * 2.8);
        float shred = 0.64 + 0.50 * vnoise(nUv);
        float density = clamp(tex.a * shred, 0.0, 1.0);
        if (density < 0.012) discard;

        // Edge-selective rim factor: taillights rim-light the billowing outer wisps rather than filling a red blob
        float rimWisp = smoothstep(0.04, 0.34, density) * (1.0 - smoothstep(0.42, 0.90, density) * 0.55);
        float underLit = mix(1.16, 0.76, vUv.y);
        float coreDense = smoothstep(0.06, 0.70, density);

        float effOp = vOpacity * rearClearMask;
        float alpha = clamp(density * effOp, 0.0, 0.54);

        vec3 vaporPremul = vMistColor * tex.rgb * underLit * alpha;
        vec3 tailRimPremul = vTailRimGlow * rimWisp * density * effOp * 1.15;
        vec3 lampPremul = vLampGlow * (0.55 + 0.45 * rimWisp) * density * effOp;
        vec3 flamePremul = vFlameGlow * (0.45 + 0.55 * coreDense) * underLit * density * effOp * 1.25;

        gl_FragColor = vec4(vaporPremul + tailRimPremul + lampPremul + flamePremul, alpha * 0.78);
      }
    `,
  });

  const mesh = new THREE.Mesh(geom, mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = 6;
  scene.add(mesh);

  return { mesh, uniforms, wakeXArray };
}

/**
 * SUBSYSTEM 3: Silky Sculpted Twin Volumetric Headlight Projector Cones + Anamorphic Mie Corona
 * Two distinct piercing optical cones (outerLen=36m rEnd=3.85m; innerLen=28m rEnd=1.85m) with
 * silky low-frequency rain-mist drift, top-down overhead attenuation, and crisp anamorphic lens flare.
 */
function buildHeadlightBeams(carAnchor, coronaTexture) {
  const beamGroup = new THREE.Group();
  carAnchor.add(beamGroup);

  const pitchDown = (-2.5 * Math.PI) / 180.0; // -2.5 deg downward pitch along -Z
  const outerLen = 36.0;
  const innerLen = 28.0;

  function createBeamConeGeometry(rStart, rEnd, length) {
    const g = new THREE.CylinderGeometry(rStart, rEnd, length, 40, 16, true);
    // Translate so start (rStart) sits at Y=0 and far end (rEnd) sits at Y=-length
    g.translate(0, -length * 0.5, 0);
    // Rotate +90 deg around X: (0, -length, 0) -> (0, 0, -length)
    g.rotateX(Math.PI * 0.5);
    return g;
  }

  const sharedUniforms = {
    uTime: { value: 0.0 },
    uScrollDist: { value: 0.0 },
  };

  function createBeamMaterial(len, baseOpacity, nearCol, farCol, isCore) {
    return new THREE.ShaderMaterial({
      uniforms: {
        uTime: sharedUniforms.uTime,
        uScrollDist: sharedUniforms.uScrollDist,
        uLen: { value: len },
        uOpacity: { value: baseOpacity },
        uNearCol: { value: new THREE.Color(...nearCol) },
        uFarCol: { value: new THREE.Color(...farCol) },
        uCoreFactor: { value: isCore ? 1.0 : 0.0 },
      },
      transparent: true,
      depthWrite: false,
      depthTest: true,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      toneMapped: false,
      vertexShader: /* glsl */ `
        uniform float uLen;
        varying float vAxial;
        varying vec3 vWorldPos;
        varying vec3 vWorldNormal;
        varying vec3 vOriginW;
        varying vec3 vBeamDirW;

        void main() {
          vAxial = clamp(-position.z / uLen, 0.0, 1.0);

          vec4 wp = modelMatrix * vec4(position, 1.0);
          vWorldPos = wp.xyz;
          vWorldNormal = normalize(mat3(modelMatrix) * normal);
          vOriginW = (modelMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
          vBeamDirW = normalize(mat3(modelMatrix) * vec3(0.0, 0.0, -1.0));

          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform float uTime;
        uniform float uScrollDist;
        uniform float uOpacity;
        uniform vec3 uNearCol;
        uniform vec3 uFarCol;
        uniform float uCoreFactor;

        varying float vAxial;
        varying vec3 vWorldPos;
        varying vec3 vWorldNormal;
        varying vec3 vOriginW;
        varying vec3 vBeamDirW;

        float hash21(vec2 p) {
          p = fract(p * vec2(234.34, 435.345));
          p += dot(p, p + 34.23);
          return fract(p.x * p.y);
        }

        float noise2(vec2 p) {
          vec2 i = floor(p);
          vec2 f = fract(p);
          vec2 u = f * f * (3.0 - 2.0 * f);
          return mix(
            mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
            mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
            u.y
          );
        }

        void main() {
          vec3 toCamPos = cameraPosition - vWorldPos;
          float camDist = length(toCamPos);
          vec3 V = toCamPos / max(camDist, 0.0001);
          vec3 N = normalize(vWorldNormal);

          // Ultra-soft Fresnel silhouette softening (sculpted volumetric light, zero hard edges)
          float ndotv = max(0.0001, abs(dot(N, V)));
          float edgeSoft = pow(max(0.0, smoothstep(0.05, 0.84, ndotv)), 1.90);

          // Subtle oncoming Mie forward-scattering boost without turning into a white wall
          vec3 origVec = cameraPosition - vOriginW;
          vec3 originToCam = origVec / max(length(origVec), 0.0001);
          float headOn = max(0.0, dot(originToCam, vBeamDirW));
          float fresnel = mix(edgeSoft, pow(ndotv, 0.85), pow(headOn, 3.2) * 0.45);

          // Smooth top-down overhead attenuation so aerial shots stay silky-clean & twin-separated
          float topAtten = 1.0 - smoothstep(0.55, 0.92, abs(V.y)) * 0.52;

          // Smooth near-camera lens fade for close whip-flyby shots
          float camNear = smoothstep(1.15, 3.0, camDist);

          // Smooth axial decay: gentle projector start, crisp optical falloff, zero far cutoff
          float lensIn = smoothstep(0.0, 0.032, vAxial);
          float axialDecay = pow(max(0.0, 1.0 - vAxial), 2.10) * exp(-vAxial * (1.20 + 0.45 * uCoreFactor));

          // Clip smoothly at wet asphalt surface (Y = 0) so twin cones skim the wet road cleanly
          float deckClip = smoothstep(-0.06, 0.34, vWorldPos.y);

          // Silky low-frequency drifting rain-mist streaks (ZERO grainy high-freq stipple!)
          vec2 mistUv1 = vec2(vWorldPos.z * 0.075 - uScrollDist * 0.042, vWorldPos.x * 0.16 + uTime * 0.45);
          vec2 mistUv2 = vec2(vWorldPos.z * 0.145 - uScrollDist * 0.078 + 3.7, vWorldPos.y * 0.32 + uTime * 0.68);
          float softMist = 0.86 + 0.16 * (noise2(mistUv1) - 0.5) + 0.10 * (noise2(mistUv2) - 0.5);

          float mieBoost = 1.0 + pow(headOn, 3.8) * (0.48 + 0.28 * uCoreFactor);
          float alpha = uOpacity * lensIn * axialDecay * fresnel * topAtten * camNear * deckClip * softMist * mieBoost;
          if (alpha < 0.002) discard;

          vec3 col = mix(uNearCol, uFarCol, smoothstep(0.0, 0.78, vAxial));
          col *= (1.0 + 0.48 * exp(-vAxial * 8.5) * uCoreFactor);

          gl_FragColor = vec4(col * alpha, alpha);
        }
      `,
    });
  }

  // Tightened, distinct twin optical projector cones
  const innerGeom = createBeamConeGeometry(0.06, 1.85, innerLen);
  const outerGeom = createBeamConeGeometry(0.11, 3.85, outerLen);
  const innerMat = createBeamMaterial(innerLen, 0.21, [1.34, 1.48, 1.72], [0.54, 0.82, 1.26], true);
  const outerMat = createBeamMaterial(outerLen, 0.095, [0.80, 1.02, 1.36], [0.34, 0.58, 0.98], false);

  // Tuned oncoming Mie headlight corona: compact 2:1 horizontal anamorphic blue-white halation
  // Keeps J-DRL amber & dual-projector LED headlamps razor-sharp without obscuring front bumper/grille!
  const coronaGeom = new THREE.PlaneGeometry(1.42, 0.71);
  const coronaUniforms = {
    uTex: { value: coronaTexture },
  };
  const coronaMat = new THREE.ShaderMaterial({
    uniforms: coronaUniforms,
    transparent: true,
    depthWrite: false,
    depthTest: true,
    blending: THREE.AdditiveBlending,
    toneMapped: false,
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      varying float vForwardGlow;

      void main() {
        vUv = uv;
        vec3 originW = (modelMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
        vec3 fwdW = normalize(mat3(modelMatrix) * vec3(0.0, 0.0, -1.0));
        vec3 toCam = cameraPosition - originW;
        float dist = length(toCam);
        vec3 dirCam = toCam / max(dist, 0.0001);

        // Visible cleanly from front-3/4 hero tracking & oncoming whip-flyby, attenuated from steep overhead
        float align = max(0.0, dot(dirCam, fwdW));
        float nearFade = smoothstep(1.0, 2.5, dist);
        float overheadFade = 1.0 - smoothstep(0.50, 0.85, abs(dirCam.y)) * 0.72;
        vForwardGlow = pow(align, 3.0) * nearFade * overheadFade;

        vec3 camRight = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
        vec3 camUp = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
        float scale = mix(0.52, 1.12, pow(align, 2.2)) * (1.0 + clamp(dist * 0.011, 0.0, 0.50));

        vec3 wp = originW + (camRight * position.x + camUp * position.y) * scale;
        gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uTex;
      varying vec2 vUv;
      varying float vForwardGlow;

      void main() {
        if (vForwardGlow < 0.01) discard;
        vec4 s = texture2D(uTex, vUv);
        float a = s.a * vForwardGlow * 0.44;
        if (a < 0.004) discard;
        // Crisp projector core + delicate cinematic anamorphic blue-white halation
        vec3 col = vec3(2.15, 2.48, 3.15) * s.rgb * a;
        gl_FragColor = vec4(col, a);
      }
    `,
  });

  for (let i = 0; i < HEADLIGHTS_LOCAL.length; i++) {
    const [hx, hy, hz] = HEADLIGHTS_LOCAL[i];
    const sideSign = hx < 0 ? -1 : 1;

    const lampNode = new THREE.Group();
    lampNode.position.set(hx, hy, hz);
    lampNode.rotation.set(pitchDown, -sideSign * 0.020, 0.0, 'YXZ');

    const innerMesh = new THREE.Mesh(innerGeom, innerMat);
    innerMesh.renderOrder = 4;
    const outerMesh = new THREE.Mesh(outerGeom, outerMat);
    outerMesh.renderOrder = 4;

    const coronaMesh = new THREE.Mesh(coronaGeom, coronaMat);
    coronaMesh.position.set(0, 0, -0.05);
    coronaMesh.renderOrder = 5;

    lampNode.add(outerMesh);
    lampNode.add(innerMesh);
    lampNode.add(coronaMesh);
    beamGroup.add(lampNode);
  }

  return { beamGroup, sharedUniforms };
}

/**
 * SUBSYSTEM 4: Explosive Quad Burnt-Titanium Exhaust Backfire Flames + 52 Bouncing Sparks + PointLight
 * Anchored at all 4 EXHAUST_TIPS_LOCAL, synchronized with all 6 FLAME_EVENTS.
 * Electric-blue plasma collar -> incandescent white-gold shock diamonds -> turbulent amber-orange tongues!
 */
function buildExhaustFlameSystem(carAnchor, scene) {
  const flameRoot = new THREE.Group();
  carAnchor.add(flameRoot);

  // Sculpted supersonic exhaust jet LatheGeometry (unit length along +Z: 0 -> +1)
  function createJetLathe(baseR, bulgeR, tipR) {
    const pts = [];
    const steps = 24;
    for (let i = 0; i <= steps; i++) {
      const u = i / steps;
      // Fast supersonic Mach expansion out of burnt-titanium tip mouth, tapering into whipping tongue
      const expand = Math.sin(Math.min(1.0, u * 4.8) * Math.PI * 0.5);
      const taper = Math.pow(1.0 - u, 0.68);
      const r = lerp(baseR, bulgeR, expand) * taper + tipR * u * (1.0 - u);
      pts.push(new THREE.Vector2(Math.max(0.004, r), u));
    }
    const g = new THREE.LatheGeometry(pts, 24);
    // Rotate +90 deg around X so Y in [0..1] maps to Z in [0..+1] (rearward)
    g.rotateX(Math.PI * 0.5);
    return g;
  }

  const outerJetGeom = createJetLathe(0.036, 0.068, 0.008);
  const innerJetGeom = createJetLathe(0.026, 0.044, 0.005);

  const sharedFlameUniforms = {
    uTime: { value: 0.0 },
    uFlame: { value: 0.0 },
    uBlueMix: { value: 0.0 },
  };

  function createFlameMaterial(isCore, tipSeed) {
    return new THREE.ShaderMaterial({
      uniforms: {
        uTime: sharedFlameUniforms.uTime,
        uFlame: sharedFlameUniforms.uFlame,
        uBlueMix: sharedFlameUniforms.uBlueMix,
        uTipSeed: { value: tipSeed },
        uIsCore: { value: isCore ? 1.0 : 0.0 },
      },
      transparent: true,
      depthWrite: false,
      depthTest: true,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      toneMapped: false,
      vertexShader: /* glsl */ `
        uniform float uTime;
        uniform float uFlame;
        uniform float uTipSeed;
        uniform float uIsCore;

        varying float vAxial;
        varying float vAngle;
        varying vec3 vViewPos;
        varying vec3 vViewNormal;

        void main() {
          float axial = clamp(position.z, 0.0, 1.0);
          vAxial = axial;
          vAngle = atan(position.y, position.x);

          // High-speed supersonic slipstream whipping of the flame jet
          float whip = pow(axial, 1.32) * mix(0.062, 0.024, uIsCore);
          float wx = sin(axial * 11.5 - uTime * 72.0 + uTipSeed) * whip;
          float wy = cos(axial * 9.8 - uTime * 62.0 + uTipSeed * 1.7) * whip
                   + axial * axial * 0.038; // slight hot-gas buoyancy lift

          // Supersonic shear-layer radial flutter
          float pulse = 1.0 + 0.18 * sin(axial * 19.0 - uTime * 78.0 + uTipSeed * 2.3) * axial;
          vec3 displaced = vec3(position.x * pulse + wx, position.y * pulse + wy, position.z);

          vec4 mvPos = modelViewMatrix * vec4(displaced, 1.0);
          vViewPos = mvPos.xyz;
          vViewNormal = normalize(normalMatrix * normal);

          gl_Position = projectionMatrix * mvPos;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform float uTime;
        uniform float uFlame;
        uniform float uBlueMix;
        uniform float uTipSeed;
        uniform float uIsCore;

        varying float vAxial;
        varying float vAngle;
        varying vec3 vViewPos;
        varying vec3 vViewNormal;

        float hash21(vec2 p) {
          p = fract(p * vec2(127.1, 311.7));
          p += dot(p, p + 34.12);
          return fract(p.x * p.y);
        }

        float noise2(vec2 p) {
          vec2 i = floor(p);
          vec2 f = fract(p);
          vec2 u = f * f * (3.0 - 2.0 * f);
          return mix(
            mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
            mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
            u.y
          );
        }

        float fbm(vec2 p) {
          float v = 0.0;
          float a = 0.55;
          for (int i = 0; i < 3; i++) {
            v += a * noise2(p);
            p = p * 2.12 + vec2(4.1, 2.7);
            a *= 0.5;
          }
          return v;
        }

        void main() {
          vec3 V = normalize(-vViewPos);
          vec3 N = normalize(vViewNormal);
          float fresnel = pow(max(0.0001, abs(dot(N, V))), mix(0.64, 0.52, uIsCore));

          // Fast downstream fire turbulence
          float turb = fbm(vec2(vAngle * 2.0 + uTipSeed, vAxial * 5.6 - uTime * 38.0));
          float fine = noise2(vec2(vAngle * 4.8 - uTipSeed, vAxial * 12.0 - uTime * 60.0));

          // Immediate crisp exit right at the titanium tip mouth + jagged flickering flame-tip erosion
          float mouthIn = smoothstep(0.0, 0.038, vAxial);
          float tailErode = 1.0 - smoothstep(0.28, 1.0, vAxial + (turb - 0.5) * 0.46);

          if (uIsCore > 0.5) {
            // INNER MACH SHOCK-DIAMOND CORE: Electric cobalt-blue plasma collar -> rich gold-amber shock diamonds!
            float diamonds = pow(max(0.0, cos(vAxial * 26.0 - uTime * 48.0 + uTipSeed * 2.0)), 3.2);
            float coreShape = mouthIn * (1.0 - smoothstep(0.14, 0.96, vAxial)) * (0.62 + 0.55 * diamonds);
            float alpha = clamp(coreShape * (0.60 + 0.40 * fresnel) * (0.80 + 0.20 * fine) * clamp(uFlame * 1.15, 0.0, 1.08), 0.0, 1.0);
            if (alpha < 0.01) discard;

            vec3 plasmaBlue = vec3(0.22, 1.45, 5.20);
            vec3 goldCore = vec3(4.40, 1.85, 0.14);
            vec3 hotAmber = vec3(3.85, 0.88, 0.04);

            // Vivid electric cobalt-blue plasma collar at titanium mouth -> gold shock diamonds -> amber tail
            float collarMask = 1.0 - smoothstep(0.05, 0.36, vAxial);
            float blueWeight = clamp(collarMask * (0.78 + 0.22 * uBlueMix) + uBlueMix * 0.45 * (1.0 - smoothstep(0.24, 0.68, vAxial)), 0.0, 1.0);
            vec3 col = mix(goldCore, hotAmber, smoothstep(0.28, 0.90, vAxial));
            col = mix(col, plasmaBlue, blueWeight);
            col *= (1.0 + 0.45 * diamonds);

            gl_FragColor = vec4(col * alpha, alpha);
          } else {
            // OUTER TURBULENT BLAZING ORANGE-AMBER JET with electric cobalt-blue mouth collar (zero white-pink washout!)
            float alpha = clamp(mouthIn * tailErode * (0.38 + 0.62 * fresnel) * (0.62 + 0.58 * turb) * clamp(uFlame * 1.12, 0.0, 1.08), 0.0, 1.0);
            if (alpha < 0.01) discard;

            vec3 blueCollar = vec3(0.16, 1.10, 4.40);
            vec3 brightGold = vec3(4.15, 1.32, 0.05);
            vec3 blazingOrange = vec3(3.55, 0.52, 0.015);
            vec3 crimsonTip = vec3(2.15, 0.11, 0.008);

            vec3 col = mix(brightGold, blazingOrange, smoothstep(0.12, 0.52, vAxial));
            col = mix(col, crimsonTip, smoothstep(0.52, 0.94, vAxial));
            // Electric-blue plasma collar hugging the burnt-titanium exhaust mouth
            float collarBlue = (1.0 - smoothstep(0.03, 0.26, vAxial)) * (0.48 + 0.52 * uBlueMix);
            col = mix(col, blueCollar, clamp(collarBlue, 0.0, 0.90));
            col *= (0.86 + 0.34 * fine);

            gl_FragColor = vec4(col * alpha, alpha);
          }
        }
      `,
    });
  }

  const tipFlames = [];
  const tipSeeds = [0.35, 1.72, 3.09, 4.46];

  for (let i = 0; i < EXHAUST_TIPS_LOCAL.length; i++) {
    const [ex, ey, ez] = EXHAUST_TIPS_LOCAL[i];
    const tipGroup = new THREE.Group();
    tipGroup.position.set(ex, ey, ez);

    const outerMesh = new THREE.Mesh(outerJetGeom, createFlameMaterial(false, tipSeeds[i]));
    outerMesh.renderOrder = 8;

    const innerMesh = new THREE.Mesh(innerJetGeom, createFlameMaterial(true, tipSeeds[i] + 0.8));
    innerMesh.renderOrder = 8;

    tipGroup.add(outerMesh);
    tipGroup.add(innerMesh);
    flameRoot.add(tipGroup);

    tipFlames.push({
      tipGroup,
      outerMesh,
      innerMesh,
      seed: tipSeeds[i],
      // Natural stagger across inner/outer burnt-titanium quad tips
      lenBias: i === 1 || i === 2 ? 1.05 : 0.96,
    });
  }

  // Real dynamic PointLight tucked low & cleanly behind the carbon diffuser (0.0, 0.22, 3.25)
  // Illuminates gritty wet asphalt, diffuser fins & tire spray with ZERO bright orb on bumper!
  const flameLight = new THREE.PointLight(0xff6b1a, 0.0, 16.0, 1.65);
  flameLight.position.set(0.0, 0.22, 3.25);
  carAnchor.add(flameLight);

  // ---- 52 GLOWING BALLISTIC EXHAUST SPARKS BOUNCING CRISPLY OFF WET ASPHALT ----
  const sparkRand = mulberry32(8604);
  const sparkData = [];
  for (let i = 0; i < SPARK_COUNT; i++) {
    const tipIdx = i % EXHAUST_TIPS_LOCAL.length;
    const isBouncer = i % 3 !== 0; // ~67% strike wet asphalt & ricochet crisply; ~33% soar in hot slipstream
    sparkData.push({
      tip: EXHAUST_TIPS_LOCAL[tipIdx],
      delayFrac: sparkRand() * 0.62,
      vz: 15.0 + sparkRand() * 23.0,                                 // fast rearward ejection (+Z)
      vx: (sparkRand() - 0.5) * 5.6,                                 // lateral cone scatter
      vy: isBouncer ? (-0.95 + sparkRand() * 1.45) : (0.55 + sparkRand() * 1.45),
      restitution: 0.46 + sparkRand() * 0.22,                        // crisp wet-asphalt ricochet
      life: 0.26 + sparkRand() * 0.30,                               // spark ember lifetime (seconds)
      width: 0.010 + sparkRand() * 0.011,
      bright: 0.85 + sparkRand() * 0.55,
      seed: sparkRand() * 6.283,
    });
  }

  const baseSparkQuad = new THREE.PlaneGeometry(1, 1);
  const sparkGeom = new THREE.InstancedBufferGeometry();
  sparkGeom.index = baseSparkQuad.index;
  sparkGeom.attributes.position = baseSparkQuad.attributes.position;
  sparkGeom.attributes.uv = baseSparkQuad.attributes.uv;
  sparkGeom.instanceCount = SPARK_COUNT;

  const sparkStartArr = new Float32Array(SPARK_COUNT * 3);
  const sparkEndArr = new Float32Array(SPARK_COUNT * 3);
  const sparkMetaArr = new Float32Array(SPARK_COUNT * 4); // x=alpha, y=ageNorm, z=width, w=bright

  const sparkStartAttr = new THREE.InstancedBufferAttribute(sparkStartArr, 3);
  const sparkEndAttr = new THREE.InstancedBufferAttribute(sparkEndArr, 3);
  const sparkMetaAttr = new THREE.InstancedBufferAttribute(sparkMetaArr, 4);
  sparkStartAttr.setUsage(THREE.DynamicDrawUsage);
  sparkEndAttr.setUsage(THREE.DynamicDrawUsage);
  sparkMetaAttr.setUsage(THREE.DynamicDrawUsage);

  sparkGeom.setAttribute('aStart', sparkStartAttr);
  sparkGeom.setAttribute('aEnd', sparkEndAttr);
  sparkGeom.setAttribute('aMeta', sparkMetaAttr);

  const sparkMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    depthTest: true,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    toneMapped: false,
    vertexShader: /* glsl */ `
      attribute vec3 aStart;
      attribute vec3 aEnd;
      attribute vec4 aMeta;

      varying vec2 vUv;
      varying float vAlpha;
      varying float vAge;
      varying float vBright;

      void main() {
        vUv = uv;
        vAlpha = aMeta.x;
        vAge = aMeta.y;
        vBright = aMeta.w;

        if (vAlpha <= 0.001) {
          gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
          return;
        }

        // Convert car-local start/end into world space via modelMatrix
        vec3 p0 = (modelMatrix * vec4(aStart, 1.0)).xyz;
        vec3 p1 = (modelMatrix * vec4(aEnd, 1.0)).xyz;
        vec3 mid = 0.5 * (p0 + p1);
        vec3 seg = p1 - p0;
        float segLen = max(length(seg), 0.02);
        vec3 dir = seg / segLen;

        vec3 toCam = normalize(cameraPosition - mid);
        vec3 rawSide = cross(dir, toCam);
        float sLen = length(rawSide);
        vec3 side = sLen > 0.005 ? (rawSide / sLen) : vec3(1.0, 0.0, 0.0);

        float width = aMeta.z * (1.0 + clamp(length(cameraPosition - mid) * 0.042, 0.0, 1.9));
        vec3 worldPos = mix(p0, p1, uv.y) + side * (position.x * width);

        gl_Position = projectionMatrix * viewMatrix * vec4(worldPos, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      varying vec2 vUv;
      varying float vAlpha;
      varying float vAge;
      varying float vBright;

      void main() {
        float sx = (vUv.x - 0.5) * 4.6;
        float across = exp(-(sx * sx));
        float along = smoothstep(0.0, 0.56, vUv.y) * (1.0 - smoothstep(0.84, 1.0, vUv.y));
        float a = across * along * vAlpha;
        if (a < 0.004) discard;

        // HDR white-gold ignition -> fiery amber-orange -> cooling ember red
        vec3 whiteGold = vec3(7.2, 5.0, 2.2);
        vec3 orangeHot = vec3(5.2, 1.65, 0.22);
        vec3 emberRed = vec3(2.4, 0.35, 0.05);
        vec3 col = mix(whiteGold, orangeHot, smoothstep(0.0, 0.45, vAge));
        col = mix(col, emberRed, smoothstep(0.45, 1.0, vAge)) * vBright;

        gl_FragColor = vec4(col * a, a);
      }
    `,
  });

  const sparkMesh = new THREE.Mesh(sparkGeom, sparkMat);
  sparkMesh.frustumCulled = false;
  sparkMesh.renderOrder = 9;
  carAnchor.add(sparkMesh);

  function updateSparks(t) {
    // Quick check if any FLAME_EVENTS spark shower is active (persists ~0.44s after flame)
    let anyActive = false;
    for (let i = 0; i < FLAME_EVENTS.length; i++) {
      const ev = FLAME_EVENTS[i];
      if (t >= ev.t0 && t <= ev.t0 + ev.dur + 0.44) {
        anyActive = true;
        break;
      }
    }

    if (!anyActive) {
      sparkMesh.visible = false;
      return;
    }

    sparkMesh.visible = true;
    const g = 11.2;
    const yFloor = 0.022;
    const shutterDt = 0.026; // crisp cinema motion-blur streak integration window

    for (let i = 0; i < SPARK_COUNT; i++) {
      const sp = sparkData[i];

      // Seamlessly supports double-tap backfires (Shot 6 & Shot 8)
      let chosenEv = null;
      let age = -1.0;
      for (let e = FLAME_EVENTS.length - 1; e >= 0; e--) {
        const ev = FLAME_EVENTS[e];
        const a = t - (ev.t0 + sp.delayFrac * ev.dur);
        if (a >= 0.0 && a <= sp.life) {
          chosenEv = ev;
          age = a;
          break;
        }
      }

      if (!chosenEv) {
        sparkMetaArr[i * 4 + 0] = 0.0;
        continue;
      }

      const ageNorm = age / sp.life;
      const evPower = chosenEv.intensity;

      // Exact piecewise ballistic physics with true wet-asphalt parabolic ricochet + micro-skip!
      const y0 = sp.tip[1];
      const dy0 = Math.max(0.0, y0 - yFloor);
      const tHit = (sp.vy + Math.sqrt(sp.vy * sp.vy + 2.0 * g * dy0)) / g;
      const vImpact = Math.abs(sp.vy - g * tHit);
      const vBounce1 = vImpact * sp.restitution;
      const tBounce1Dur = (2.0 * vBounce1) / g;

      const evalPos = (tau) => {
        const drag = 1.0 - Math.exp(-tau * 2.5);
        const dragScale = drag / 2.5;
        const x = sp.tip[0] + sp.vx * dragScale + Math.sin(tau * 18.0 + sp.seed) * 0.035;
        const z = sp.tip[2] + (sp.vz * evPower) * tau + 0.5 * 19.0 * tau * tau;

        let y;
        if (tau <= tHit) {
          y = y0 + sp.vy * tau - 0.5 * g * tau * tau;
        } else {
          const dt1 = tau - tHit;
          if (dt1 <= tBounce1Dur) {
            y = yFloor + vBounce1 * dt1 - 0.5 * g * dt1 * dt1;
          } else {
            const vBounce2 = vBounce1 * 0.45;
            const dt2 = dt1 - tBounce1Dur;
            y = Math.max(yFloor, yFloor + vBounce2 * dt2 - 0.5 * g * dt2 * dt2);
          }
        }
        return [x, y, z];
      };

      const pTail = evalPos(Math.max(0.0, age - shutterDt));
      const pHead = evalPos(age);

      sparkStartArr[i * 3 + 0] = pTail[0];
      sparkStartArr[i * 3 + 1] = pTail[1];
      sparkStartArr[i * 3 + 2] = pTail[2];

      sparkEndArr[i * 3 + 0] = pHead[0];
      sparkEndArr[i * 3 + 1] = pHead[1];
      sparkEndArr[i * 3 + 2] = pHead[2];

      const fade = smoothstep(0.0, 0.07, ageNorm) * Math.pow(1.0 - ageNorm, 1.30);
      sparkMetaArr[i * 4 + 0] = fade * clamp(evPower, 0.72, 1.22);
      sparkMetaArr[i * 4 + 1] = ageNorm;
      sparkMetaArr[i * 4 + 2] = sp.width;
      sparkMetaArr[i * 4 + 3] = sp.bright;
    }

    sparkStartAttr.needsUpdate = true;
    sparkEndAttr.needsUpdate = true;
    sparkMetaAttr.needsUpdate = true;
  }

  return {
    flameRoot,
    tipFlames,
    flameLight,
    sharedFlameUniforms,
    updateSparks,
  };
}

/**
 * SUBSYSTEM 5: Lush Moody Rainy-Night Highway Mist Ambience (64 Ultra-Soft Humid Ribbons)
 * Low-hanging humid mist (Y = 0.4 .. 4.8m) hugging wet viaduct shoulders, median PJU streetlamp
 * shafts, and distant highway horizon. Rich golden sodium haze + cool humid rain-slate scatter
 * (ZERO tacky magenta neon mist!), with clean hero clarity bubble (4.2..9.5m) around the GR86.
 */
function buildHighwayMistSystem(scene, hazeMistTexture) {
  const rand = mulberry32(8605);

  const baseQuad = new THREE.PlaneGeometry(1, 1);
  const geom = new THREE.InstancedBufferGeometry();
  geom.index = baseQuad.index;
  geom.attributes.position = baseQuad.attributes.position;
  geom.attributes.uv = baseQuad.attributes.uv;
  geom.instanceCount = MIST_COUNT;

  const aLayout = new Float32Array(MIST_COUNT * 4); // x=worldX, y=worldY, z=z0 in loop, w=yawTilt
  const aSize = new Float32Array(MIST_COUNT * 4);   // x=width, y=height, z=pitchTilt, w=seed

  for (let i = 0; i < MIST_COUNT; i++) {
    // Stratify evenly along the 240m viaduct loop for seamless layered atmospheric depth
    const z0 = -LOOP_FRONT + ((i + rand()) / MIST_COUNT) * LOOP_LEN;
    const band = i % 4;
    let x;
    let y;
    let w;
    let h;
    let pitch;

    if (band === 0) {
      // Left viaduct shoulder & outer rain-canyon edge
      x = -DECK_HALF_W * (0.62 + rand() * 0.68);
      y = 0.55 + rand() * 3.35;
      w = 13.0 + rand() * 11.5;
      h = 2.2 + rand() * 2.4;
      pitch = 0.16 + rand() * 0.34;
    } else if (band === 1) {
      // Right viaduct shoulder & outer rain-canyon edge (lush backdrop behind hero GR86)
      x = DECK_HALF_W * (0.62 + rand() * 0.68);
      y = 0.55 + rand() * 3.35;
      w = 13.0 + rand() * 11.5;
      h = 2.2 + rand() * 2.4;
      pitch = 0.16 + rand() * 0.34;
    } else if (band === 2) {
      // Median PJU streetlamp shaft haze (Y = 1.5 .. 4.8m)
      x = (rand() - 0.5) * 9.0;
      y = 1.55 + rand() * 3.25;
      w = 11.5 + rand() * 10.5;
      h = 2.4 + rand() * 2.5;
      pitch = 0.14 + rand() * 0.30;
    } else {
      // Low deck-hugging humid horizon mist ribbons (Y = 0.4 .. 2.1m)
      x = (rand() - 0.5) * 23.0;
      y = 0.42 + rand() * 1.68;
      w = 13.5 + rand() * 12.0;
      h = 1.85 + rand() * 1.85;
      pitch = 0.78 + rand() * 0.38;
    }

    aLayout[i * 4 + 0] = x;
    aLayout[i * 4 + 1] = y;
    aLayout[i * 4 + 2] = z0;
    aLayout[i * 4 + 3] = (rand() - 0.5) * 0.72; // gentle yaw angle across viaduct

    aSize[i * 4 + 0] = w;
    aSize[i * 4 + 1] = h;
    aSize[i * 4 + 2] = pitch;
    aSize[i * 4 + 3] = rand() * 6.2831853;
  }

  geom.setAttribute('aLayout', new THREE.InstancedBufferAttribute(aLayout, 4));
  geom.setAttribute('aSize', new THREE.InstancedBufferAttribute(aSize, 4));

  const uniforms = {
    uMistTex: { value: hazeMistTexture },
    uTime: { value: 0.0 },
    uScrollDist: { value: 0.0 },
    uLoopLen: { value: LOOP_LEN },
    uLoopFront: { value: LOOP_FRONT },
    uCarPos: { value: new THREE.Vector3() },
  };

  const mat = new THREE.ShaderMaterial({
    uniforms,
    transparent: true,
    depthWrite: false,
    depthTest: true,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    toneMapped: false,
    vertexShader: /* glsl */ `
      attribute vec4 aLayout;
      attribute vec4 aSize;

      uniform float uTime;
      uniform float uScrollDist;
      uniform float uLoopLen;
      uniform float uLoopFront;
      uniform vec3 uCarPos;

      varying vec2 vUv;
      varying vec3 vColor;
      varying float vAlpha;
      varying float vSeed;

      void main() {
        vUv = uv;
        vSeed = aSize.w;

        // Seamless highway-loop wrapping matching config.js wrapZ()
        float rawZ = aLayout.z + uLoopFront + uScrollDist;
        float worldZ = mod(mod(rawZ, uLoopLen) + uLoopLen, uLoopLen) - uLoopFront;

        // Slow humid night-air lateral drift
        float driftX = sin(uTime * 0.30 + aSize.w) * 1.55;
        vec3 center = vec3(aLayout.x + driftX, aLayout.y, worldZ);

        // Orient mist ribbon with pitch & yaw tilt
        float pitch = aSize.z;
        float yaw = aLayout.w;

        vec3 localP = vec3(position.x * aSize.x, position.y * aSize.y, 0.0);
        // Pitch around X
        float cp = cos(pitch), sp = sin(pitch);
        vec3 p1 = vec3(localP.x, localP.y * cp - localP.z * sp, localP.y * sp + localP.z * cp);
        // Yaw around Y
        float cy = cos(yaw), sy = sin(yaw);
        vec3 p2 = vec3(p1.x * cy + p1.z * sy, p1.y, -p1.x * sy + p1.z * cy);

        // Keep mist ribbon cleanly within Y = 0.16 .. 5.2m above deck
        vec3 worldPos = center + p2;
        worldPos.y = clamp(worldPos.y, 0.16, 5.2);

        // Compute world normal for smooth grazing-angle fade (never shows flat edge-on planes!)
        vec3 n1 = vec3(0.0, -sp, cp);
        vec3 worldNormal = normalize(vec3(n1.x * cy + n1.z * sy, n1.y, -n1.x * sy + n1.z * cy));
        vec3 toCam = cameraPosition - worldPos;
        float camDist = length(toCam);
        float grazing = smoothstep(0.08, 0.52, abs(dot(worldNormal, toCam / max(camDist, 0.001))));

        // Clean hero clarity bubble (4.2..9.5m) around the GR86 so car bodywork stays razor-sharp!
        float distCar = length((worldPos - (uCarPos + vec3(0.0, 0.85, 0.0))) * vec3(1.0, 1.15, 0.85));
        float carClear = smoothstep(4.2, 9.5, distCar);

        // Camera near-fade & distant horizon smooth taper
        float nearFade = smoothstep(5.5, 14.5, camDist);
        float farFade = 1.0 - smoothstep(105.0, 174.0, abs(worldZ));

        // ---- LUSH RAINY-NIGHT HIGHWAY MIST LIGHTING (GOLDEN SODIUM + COOL RAIN-SLATE) ----
        // Rich warm sodium-amber PJU streetlamp haze pools every 30m along center median
        float lampZ = mod(worldPos.z - uScrollDist + 15.0, 30.0) - 15.0;
        float lampX = abs(worldPos.x) - 2.6;
        float lampY = (worldPos.y - 4.2) * 0.24;
        float lampGlow = exp(-(lampZ * lampZ * 0.011 + lampX * lampX * 0.013 + lampY * lampY * 0.22));

        vec3 rainSlate = vec3(0.11, 0.16, 0.24);
        vec3 goldenSodium = vec3(0.86, 0.49, 0.16) * lampGlow;

        // Humid viaduct-shoulder rain-slate & warm distant tower amber scatter (ZERO magenta!)
        float outerEdge = smoothstep(5.5, 14.5, abs(worldPos.x));
        float warmToneMix = 0.30 + 0.38 * (0.5 + 0.5 * sin(aSize.w * 2.1));
        vec3 shoulderScatter = mix(vec3(0.12, 0.18, 0.27), vec3(0.32, 0.22, 0.11), warmToneMix) * outerEdge * 0.62;

        // Subtle cool-white atmospheric wash far ahead of the GR86 headlights
        float dzCar = worldPos.z - uCarPos.z;
        float hx = (worldPos.x - uCarPos.x) * 0.14;
        float aheadCar = (1.0 - smoothstep(-10.0, -3.5, dzCar))
                       * smoothstep(-48.0, -14.0, dzCar)
                       * exp(-(hx * hx));
        vec3 headWash = vec3(0.24, 0.34, 0.48) * aheadCar * 0.50;

        // Slightly richer atmospheric mist depth toward mid/far highway horizon
        float horizonLift = mix(0.84, 1.32, smoothstep(22.0, 86.0, camDist));

        vColor = rainSlate + goldenSodium * 0.88 + shoulderScatter + headWash;
        vAlpha = 0.122 * horizonLift * grazing * carClear * nearFade * farFade;

        gl_Position = projectionMatrix * viewMatrix * vec4(worldPos, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uMistTex;
      uniform float uTime;

      varying vec2 vUv;
      varying vec3 vColor;
      varying float vAlpha;
      varying float vSeed;

      void main() {
        vec2 driftUv = clamp(vUv + vec2(sin(uTime * 0.20 + vSeed) * 0.05, 0.0), 0.0, 1.0);
        float texA = texture2D(uMistTex, driftUv).a;
        // Double elliptical feather guarantees zero visible sheet edges
        vec2 centered = vUv * 2.0 - 1.0;
        float ellip = 1.0 - smoothstep(0.12, 1.0, length(centered));

        float alpha = texA * ellip * vAlpha;
        if (alpha < 0.002) discard;

        gl_FragColor = vec4(vColor * alpha, alpha);
      }
    `,
  });

  const mesh = new THREE.Mesh(geom, mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = 2;
  scene.add(mesh);

  return { mesh, uniforms };
}

/**
 * Main exported builder matching the exact contract with `scene.js`:
 *   export function buildWeather(scene, rainScene = null) -> { update(t, dist, carKin, camera, depthTex = null) }
 *
 * - `rainMesh` (26,000 pouring streaks) and `splashMesh` (3,500 wet-asphalt impact crowns) live inside
 *   `rainScene` (falling back to `scene` if null) so they render razor-crisp AFTER motion blur & bokeh
 *   with exact soft 3D occlusion against `uSceneDepth`.
 * - `sprayMesh`, `beamGroup`, `flameRoot`, `sparkMesh`, and `mistMesh` stay inside `scene`.
 */
export function buildWeather(scene, rainScene = null) {
  const sprayMistTexture = createOrganicMistTexture(8602, true);
  const hazeMistTexture = createOrganicMistTexture(8609, false);
  const coronaTexture = createHeadlightCoronaTexture();

  // Anchor group synced every frame to the hero GR86 world transform
  const carAnchor = new THREE.Group();
  carAnchor.name = 'WeatherCarAnchor';
  scene.add(carAnchor);

  const carInvMatrix = new THREE.Matrix4();
  const useRainScene = Boolean(rainScene);
  const rainTargetScene = rainScene || scene;

  const rainSys = buildRainSystem(rainTargetScene, useRainScene);
  const splashSys = buildRainSplashSystem(rainTargetScene, useRainScene);
  const spraySys = buildSprayWakeSystem(scene, sprayMistTexture);
  const headlightSys = buildHeadlightBeams(carAnchor, coronaTexture);
  const exhaustSys = buildExhaustFlameSystem(carAnchor, scene);
  const mistSys = buildHighwayMistSystem(scene, hazeMistTexture);

  return {
    update(t, dist, carKin, camera, depthTex = null) {
      const flame = carKin.flame || 0.0;
      const blueMix = flame > 0.001 ? getFlameBlueMix(t) : 0.0;
      const hasDepth = Boolean(depthTex);
      const camNear = camera && camera.near ? camera.near : 0.08;
      const camFar = camera && camera.far ? camera.far : 380.0;

      // 1. Sync hero car world transform & inverse matrix for car-local lighting & clarity masks
      carAnchor.position.set(carKin.x, carKin.y, carKin.z);
      carAnchor.rotation.set(carKin.pitch, carKin.yaw, carKin.roll, 'YXZ');
      carAnchor.updateMatrix();
      carAnchor.updateMatrixWorld(true);
      carInvMatrix.copy(carAnchor.matrixWorld).invert();

      // 2. Update 26,000 Razor-Crisp Glassy Pouring Night Rain Streaks (post-DOF rainScene + uSceneDepth)
      rainSys.uniforms.uTime.value = t;
      rainSys.uniforms.uScrollDist.value = dist;
      rainSys.uniforms.uCamPos.value.copy(camera.position);
      rainSys.uniforms.uCarInvMatrix.value.copy(carInvMatrix);
      rainSys.uniforms.uFlame.value = flame;
      rainSys.uniforms.uFlameBlue.value = blueMix;
      rainSys.uniforms.uSceneDepth.value = hasDepth ? depthTex : null;
      rainSys.uniforms.uUseDepth.value = hasDepth ? 1.0 : 0.0;
      rainSys.uniforms.uCamNear.value = camNear;
      rainSys.uniforms.uCamFar.value = camFar;

      // 2B. Update 3,500 Animated Wet-Asphalt Raindrop Impact Crown Splashes (post-DOF rainScene + uSceneDepth)
      splashSys.uniforms.uTime.value = t;
      splashSys.uniforms.uScrollDist.value = dist;
      splashSys.uniforms.uCamPos.value.copy(camera.position);
      splashSys.uniforms.uCarInvMatrix.value.copy(carInvMatrix);
      splashSys.uniforms.uFlame.value = flame;
      splashSys.uniforms.uFlameBlue.value = blueMix;
      splashSys.uniforms.uSceneDepth.value = hasDepth ? depthTex : null;
      splashSys.uniforms.uUseDepth.value = hasDepth ? 1.0 : 0.0;
      splashSys.uniforms.uCamNear.value = camNear;
      splashSys.uniforms.uCamFar.value = camFar;

      // 3. Update 260 Rich Backlit Twin Aerodynamic Tire-Vortex Spray Wake Sprites
      // Sample exact deterministic historical X path over the 32m wake (~0.62s behind car)
      const wakeStepSec = 32.0 / SPEED / (WAKE_SAMPLES - 1);
      for (let k = 0; k < WAKE_SAMPLES; k++) {
        spraySys.wakeXArray[k] = getCarKinematics(t - k * wakeStepSec).x;
      }
      spraySys.uniforms.uTime.value = t;
      spraySys.uniforms.uScrollDist.value = dist;
      spraySys.uniforms.uCarPos.value.set(carKin.x, carKin.y, carKin.z);
      spraySys.uniforms.uCarYaw.value = carKin.yaw;
      spraySys.uniforms.uCarInvMatrix.value.copy(carInvMatrix);
      spraySys.uniforms.uFlame.value = flame;
      spraySys.uniforms.uFlameBlue.value = blueMix;

      // 4. Update Silky Sculpted Volumetric Twin Headlight Rain-Cones
      headlightSys.sharedUniforms.uTime.value = t;
      headlightSys.sharedUniforms.uScrollDist.value = dist;

      // 5. Update Quad Burnt-Titanium Exhaust Backfire Flames + 52 Bouncing Sparks + Dynamic PointLight
      exhaustSys.sharedFlameUniforms.uTime.value = t;
      exhaustSys.sharedFlameUniforms.uFlame.value = flame;
      exhaustSys.sharedFlameUniforms.uBlueMix.value = blueMix;

      if (flame > 0.002) {
        exhaustSys.flameRoot.visible = true;
        const fNorm = clamp(flame / 1.15, 0.0, 1.0);

        for (let i = 0; i < exhaustSys.tipFlames.length; i++) {
          const tf = exhaustSys.tipFlames[i];
          const flutter = 0.88 + 0.12 * Math.sin(t * 76.0 + tf.seed * 4.3);
          const innerFlutter = 0.90 + 0.10 * Math.cos(t * 92.0 + tf.seed);
          // Sculpted supersonic flame jet lengths: outer 0.72..1.48m, inner 0.42..0.85m
          const outerLen = lerp(0.72, 1.48, Math.pow(fNorm, 0.82)) * tf.lenBias * flutter;
          const innerLen = lerp(0.42, 0.85, Math.pow(fNorm, 0.85)) * tf.lenBias * innerFlutter;
          const radScale = 0.84 + 0.38 * fNorm;

          tf.outerMesh.scale.set(radScale, radScale, outerLen);
          tf.innerMesh.scale.set(radScale * 0.96, radScale * 0.96, innerLen);
        }

        // Dynamic diffuser PointLight: intensity = 28.0 * flame, shifting #ff6b1a <-> #42a8ff
        TEMP_COLOR.copy(FLAME_ORANGE).lerp(FLAME_BLUE, blueMix * 0.82);
        exhaustSys.flameLight.color.copy(TEMP_COLOR);
        exhaustSys.flameLight.intensity = 28.0 * flame;
      } else {
        exhaustSys.flameRoot.visible = false;
        exhaustSys.flameLight.intensity = 0.0;
      }

      exhaustSys.updateSparks(t);

      // 6. Update 64 Lush Moody Highway Rain-Mist Ribbons
      mistSys.uniforms.uTime.value = t;
      mistSys.uniforms.uScrollDist.value = dist;
      mistSys.uniforms.uCarPos.value.set(carKin.x, carKin.y, carKin.z);
    },
  };
}

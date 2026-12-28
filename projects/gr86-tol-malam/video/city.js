/**
 * Photorealistic Rainy-Night Metropolitan Skyline (Jakarta "Tol Dalam Kota" SCBD / Sudirman),
 * Studio-Grade Rainy-Night Highway PMREM Environment Map, Stormy Overcast Night Sky Dome,
 * Micro-Scale Architectural Facades with Exponential Rain-Mist Dissolution,
 * Clustered Distant CBD Horizon Silhouettes, and Wet Lower Arterial Streets.
 *
 * 100% deterministic seeded procedural generation (pure functions of t, dist, camera).
 * Export contract: buildCity(scene, renderer) -> { envMap, skyDome, update(t, dist, camera) }.
 */

import * as THREE from 'three';
import {
  LOOP_LEN,
  LOWER_GROUND_Y,
  mulberry32,
  clamp,
  lerp,
  wrapZ,
} from './config.js';

const WRAP_FRONT = 185.0; // primary scrolling Z in [-185, +55)
const TWIN_MAX_Z = 158.0; // periodic twin extends seamlessly through [+55, +158)
const DUMMY_OBJ = new THREE.Object3D();
const ZERO_MAT = new THREE.Matrix4().makeScale(0, 0, 0);
const TMP_COLOR = new THREE.Color();

const MIST_COLOR_HEX = '#0b1526';
const MIST_LOW_COLOR_HEX = '#101d32';

function fract(v) {
  return v - Math.floor(v);
}

// ============================================================================
// 1. STUDIO-GRADE RAINY-NIGHT HIGHWAY PMREM ENVIRONMENT MAP (HERO CAR FOCUS)
// ============================================================================

function buildNightCityEnvMap(renderer) {
  const rng = mulberry32(8611);
  const w = 1024;
  const h = 512;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');

  const drawWrappedRect = (x, y, rw, rh, fill) => {
    ctx.fillStyle = fill;
    ctx.fillRect(x, y, rw, rh);
    if (x < 0) ctx.fillRect(x + w, y, rw, rh);
    if (x + rw > w) ctx.fillRect(x - w, y, rw, rh);
  };

  // --- Base studio-grade overcast rainy-night highway gradient ---
  // Broad luminous stormy rain-sky softbox upper dome + rich wet-asphalt reflection bounce below horizon
  const baseGrad = ctx.createLinearGradient(0, 0, 0, h);
  baseGrad.addColorStop(0.00, '#1a2c47'); // stormy overcast zenith softbox
  baseGrad.addColorStop(0.14, '#263f63'); // rich storm-blue overhead cloud deck
  baseGrad.addColorStop(0.29, '#40628d'); // luminous rain-sky softbox sweeping across hood, roof & wing!
  baseGrad.addColorStop(0.40, '#325178'); // mid overcast urban cloud canopy
  baseGrad.addColorStop(0.47, '#3c628a'); // humid blue-teal metropolitan horizon mist
  baseGrad.addColorStop(0.505, '#597494'); // bright wet horizon atmospheric rim
  baseGrad.addColorStop(0.545, '#3b5370'); // wet asphalt specular bounce directly below horizon
  baseGrad.addColorStop(0.64, '#24354c'); // lower wet road ambient reflection (lights skirts, splitter & wheels!)
  baseGrad.addColorStop(0.78, '#142032');
  baseGrad.addColorStop(1.00, '#0b1220');
  ctx.fillStyle = baseGrad;
  ctx.fillRect(0, 0, w, h);

  // --- Broad sweeping overhead storm-cloud softbox strata (liquid-metallic roof & hood gradients) ---
  for (let i = 0; i < 34; i++) {
    const cx = rng() * w;
    const cy = 24 + rng() * 176;
    const rx = 85 + rng() * 190;
    const ry = 20 + rng() * 54;
    const warmBounce = rng() < 0.36;
    const g = ctx.createRadialGradient(cx, cy, 6, cx, cy, rx);
    if (warmBounce) {
      g.addColorStop(0.0, 'rgba(138, 122, 112, 0.36)');
      g.addColorStop(0.48, 'rgba(84, 96, 124, 0.18)');
      g.addColorStop(1.0, 'rgba(30, 50, 78, 0.0)');
    } else {
      g.addColorStop(0.0, 'rgba(118, 162, 214, 0.44)');
      g.addColorStop(0.52, 'rgba(68, 108, 158, 0.22)');
      g.addColorStop(1.0, 'rgba(26, 44, 71, 0.0)');
    }
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(1.0, ry / rx);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(0, 0, rx, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  // Broad continuous longitudinal overhead sky softbox ribbon along the highway corridor
  const skyRibbon = ctx.createLinearGradient(0, 36, 0, 162);
  skyRibbon.addColorStop(0.0, 'rgba(64, 98, 141, 0.0)');
  skyRibbon.addColorStop(0.45, 'rgba(126, 168, 218, 0.34)');
  skyRibbon.addColorStop(0.55, 'rgba(148, 186, 232, 0.38)');
  skyRibbon.addColorStop(1.0, 'rgba(54, 86, 128, 0.0)');
  ctx.fillStyle = skyRibbon;
  ctx.fillRect(0, 36, w, 126);

  // --- Luminous warm sodium-amber overhead PJU highway light ribbons & soft specular pools ---
  // Highway runs along Z (u = 0.25 is +Z, u = 0.75 is -Z, sweeping overhead across the upper dome)
  const pjuBands = [
    { y: 34,  h: 12, blur: 20, core: '#fff4dc', mid: 'rgba(255, 210, 138, 0.86)', edge: 'rgba(255, 170, 72, 0.0)' },
    { y: 70,  h: 14, blur: 22, core: '#fff4dc', mid: 'rgba(255, 210, 138, 0.88)', edge: 'rgba(255, 170, 72, 0.0)' },
    { y: 112, h: 11, blur: 18, core: '#fff2d2', mid: 'rgba(255, 198, 118, 0.82)', edge: 'rgba(255, 165, 68, 0.0)' },
    { y: 154, h: 9,  blur: 16, core: '#fff4dc', mid: 'rgba(255, 210, 138, 0.72)', edge: 'rgba(255, 170, 72, 0.0)' },
    { y: 188, h: 7,  blur: 12, core: '#e6f2ff', mid: 'rgba(198, 228, 255, 0.52)', edge: 'rgba(120, 170, 220, 0.0)' },
  ];

  for (const band of pjuBands) {
    for (const ax of [0.25 * w, 0.75 * w]) {
      for (let k = -2; k <= 2; k++) {
        const segW = 68 + (2 - Math.abs(k)) * 46;
        const sx = ax + k * 74 - segW * 0.5;
        const g = ctx.createLinearGradient(sx, band.y - band.blur, sx, band.y + band.h + band.blur);
        g.addColorStop(0.0, band.edge);
        g.addColorStop(0.32, band.mid);
        g.addColorStop(0.50, band.core);
        g.addColorStop(0.68, band.mid);
        g.addColorStop(1.0, band.edge);
        drawWrappedRect(sx, band.y - band.blur, segW, band.h + band.blur * 2, g);
      }
    }
  }

  // Focused soft specular PJU lamp reflection pools along both overhead highway arcs (u = 0.25 & 0.75)
  for (const baseU of [0.25, 0.75]) {
    for (let i = 0; i < 13; i++) {
      const frac = i / 12;
      const spread = (frac - 0.5) * 0.26;
      const lx = ((baseU + spread + 1.0) % 1.0) * w;
      const ly = 28 + Math.pow(Math.abs(frac - 0.5) * 2.0, 0.82) * 194;
      const rad = 18 + (1.0 - Math.abs(frac - 0.5) * 2.0) * 26;
      const rg = ctx.createRadialGradient(lx, ly, 2, lx, ly, rad);
      rg.addColorStop(0.00, 'rgba(255, 244, 220, 0.98)');
      rg.addColorStop(0.24, 'rgba(255, 210, 138, 0.82)');
      rg.addColorStop(0.56, 'rgba(255, 170, 72, 0.34)');
      rg.addColorStop(1.00, 'rgba(255, 160, 64, 0.0)');
      ctx.fillStyle = rg;
      ctx.beginPath();
      ctx.arc(lx, ly, rad, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // --- Rich horizontal wet-metropolitan horizon reflections along left/right flanks (y = 195..265) ---
  // Alternating dark architectural shadow breaks with luminous warm-gold sodium bounce,
  // crisp cool-white glass tower reflections, and soft rain-mist blue-teal glow (ZERO cheap neon!).
  for (let i = 0; i < 64; i++) {
    const u = rng();
    const distToHwy = Math.min(Math.abs(u - 0.25), Math.abs(u - 0.75));
    if (distToHwy < 0.055) continue; // preserve luminous highway vanishing corridors
    const bx = u * w;
    const bw = 8 + rng() * 24;
    const bh = 26 + rng() * 68;
    const by = 258 - bh;

    // Dark sculpted architectural gap for metallic bodywork contrast
    const darkG = ctx.createLinearGradient(bx, by, bx, 260);
    darkG.addColorStop(0.0, 'rgba(13, 24, 40, 0.0)');
    darkG.addColorStop(0.22, 'rgba(12, 22, 38, 0.76)');
    darkG.addColorStop(0.92, 'rgba(15, 27, 46, 0.82)');
    darkG.addColorStop(1.0, 'rgba(20, 34, 54, 0.0)');
    drawWrappedRect(bx, by, bw, bh + 4, darkG);

    // Fine horizontal architectural glass sheen rows inside flank towers
    const rows = Math.floor(bh / 4);
    const warmTower = rng() < 0.48;
    for (let r = 1; r < rows; r++) {
      if (rng() < 0.56) continue;
      const wy = by + r * 4;
      const segStart = bx + 1 + rng() * (bw * 0.25);
      const segW = Math.max(3, bw * (0.35 + rng() * 0.52));
      ctx.fillStyle = warmTower
        ? (rng() < 0.72 ? 'rgba(232, 168, 92, 0.78)' : 'rgba(255, 224, 174, 0.88)')
        : (rng() < 0.75 ? 'rgba(198, 228, 255, 0.82)' : 'rgba(232, 244, 255, 0.90)');
      drawWrappedRect(segStart, wy, segW, 1.8, ctx.fillStyle);
    }
  }

  // Broad sweeping horizontal metropolitan reflection ribbons along flanks (y = 195..265)
  const flankBandSpecs = [
    { y: 204, h: 18, col: 'rgba(198, 228, 255, 0.42)' }, // crisp cool-white glass reflection
    { y: 222, h: 20, col: 'rgba(60, 98, 138, 0.52)' },   // humid rain-mist blue-teal glow
    { y: 236, h: 18, col: 'rgba(232, 168, 92, 0.62)' },  // warm-gold sodium metropolitan bounce
    { y: 250, h: 16, col: 'rgba(255, 214, 152, 0.56)' }, // crisp horizon specular ribbon
  ];
  for (const fc of [0.0, 0.5, 1.0]) {
    for (const bs of flankBandSpecs) {
      const spanW = 0.34 * w;
      const sx = fc * w - spanW * 0.5;
      const lg = ctx.createLinearGradient(sx, bs.y, sx + spanW, bs.y);
      lg.addColorStop(0.0, 'rgba(0,0,0,0)');
      lg.addColorStop(0.22, bs.col);
      lg.addColorStop(0.50, bs.col);
      lg.addColorStop(0.78, bs.col);
      lg.addColorStop(1.0, 'rgba(0,0,0,0)');
      drawWrappedRect(sx, bs.y, spanW, bs.h, lg);
    }
  }

  // Alternating refined warm-gold & cool-white architectural specular light pools along horizon flanks
  const refinedFlankColors = ['#e8a85c', '#ffd28a', '#c6e4ff', '#e4f2ff', '#5b88b5'];
  for (const fc of [0.0, 0.5, 1.0]) {
    for (let i = 0; i < 16; i++) {
      const offset = (rng() - 0.5) * 0.34;
      const ux = ((fc + offset + 1.0) % 1.0) * w;
      const rw = 10 + rng() * 26;
      const rh = 18 + rng() * 44;
      const ry = 256 - rh;
      const hex = refinedFlankColors[Math.floor(rng() * refinedFlankColors.length)];
      const alpha = 0.28 + rng() * 0.34;

      const vg = ctx.createLinearGradient(ux, ry, ux, 262);
      vg.addColorStop(0.0, 'rgba(0,0,0,0)');
      vg.addColorStop(0.25, hex);
      vg.addColorStop(0.85, hex);
      vg.addColorStop(1.0, 'rgba(0,0,0,0)');
      ctx.save();
      ctx.globalAlpha = alpha;
      drawWrappedRect(ux - rw * 0.5, ry, rw, rh + 6, vg);
      ctx.restore();

      // Mirrored bright wet-asphalt reflection bounce just below the horizon (y = 260..340)
      const reflH = 34 + rng() * 52;
      const rg = ctx.createLinearGradient(ux, 260, ux, 260 + reflH);
      rg.addColorStop(0.0, hex);
      rg.addColorStop(0.42, hex);
      rg.addColorStop(1.0, 'rgba(0,0,0,0)');
      ctx.save();
      ctx.globalAlpha = alpha * 0.56;
      drawWrappedRect(ux - rw * 0.75, 260, rw * 1.5, reflH, rg);
      ctx.restore();
    }
  }

  // --- Balanced wet-asphalt reflection bounce band (y = 260..340) ---
  // Keeps lower widebody skirts & forged rims luminous WITHOUT turning carbon GT wing underside pale grey!
  const wetBounceBand = ctx.createLinearGradient(0, 256, 0, 344);
  wetBounceBand.addColorStop(0.00, 'rgba(92, 124, 158, 0.32)');
  wetBounceBand.addColorStop(0.24, 'rgba(172, 124, 72, 0.28)');
  wetBounceBand.addColorStop(0.55, 'rgba(52, 78, 108, 0.18)');
  wetBounceBand.addColorStop(1.00, 'rgba(10, 16, 28, 0.0)');
  ctx.fillStyle = wetBounceBand;
  ctx.fillRect(0, 256, w, 88);

  // Restrained wet highway asphalt sodium-amber streaks along +/-Z corridors
  for (const baseU of [0.25, 0.75]) {
    const cx = baseU * w;
    const wg = ctx.createLinearGradient(cx, 256, cx, 385);
    wg.addColorStop(0.00, 'rgba(220, 172, 110, 0.44)');
    wg.addColorStop(0.30, 'rgba(182, 122, 62, 0.26)');
    wg.addColorStop(0.62, 'rgba(72, 102, 134, 0.12)');
    wg.addColorStop(1.00, 'rgba(0, 0, 0, 0.0)');
    drawWrappedRect(cx - 52, 256, 104, 130, wg);
  }

  const envTex = new THREE.CanvasTexture(canvas);
  envTex.mapping = THREE.EquirectangularReflectionMapping;
  envTex.colorSpace = THREE.SRGBColorSpace;
  envTex.needsUpdate = true;

  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();
  const envRT = pmrem.fromEquirectangular(envTex);
  const envMap = envRT.texture;
  envTex.dispose();
  pmrem.dispose();

  return envMap;
}

// ============================================================================
// 2. STORMY RAINY-NIGHT METROPOLITAN SKY DOME (RADIUS = 290 m)
// ============================================================================

function buildSkyDome() {
  const geo = new THREE.SphereGeometry(290, 56, 32);
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
    uniforms: {
      uTime: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      varying vec3 vDir;
      void main() {
        vDir = normalize(position);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      varying vec3 vDir;

      float hash21(vec2 p) {
        p = fract(p * vec2(234.34, 435.345));
        p += dot(p, p + 34.23);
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

      float fbm(vec2 p) {
        float val = 0.0;
        float amp = 0.50;
        mat2 rot = mat2(0.80, -0.60, 0.60, 0.80);
        for (int i = 0; i < 5; i++) {
          val += amp * vnoise(p);
          p = rot * p * 2.02 + vec2(19.1, 11.7);
          amp *= 0.48;
        }
        return val;
      }

      void main() {
        vec3 d = normalize(vDir);
        float elev = clamp(d.y, -1.0, 1.0);
        float up = clamp(elev, 0.0, 1.0);
        float az = atan(d.x, -d.z);

        // Linear-space values calibrated for scene.js ACES Filmic (uExposure ~1.22):
        // Deep moody stormy zenith -> rich humid slate-teal metropolitan rain clouds & subtle sodium horizon bounce
        vec3 zenithCol = vec3(0.0018, 0.0034, 0.0076);
        vec3 midSkyCol = vec3(0.0062, 0.0118, 0.0220);
        vec3 horizCool = vec3(0.0195, 0.0335, 0.0525); // humid slate-teal rain-mist horizon
        vec3 horizWarm = vec3(0.0335, 0.0270, 0.0275); // subtle Jakarta sodium light pollution bounce

        float warmSector = 0.5 + 0.5 * cos(az * 2.0 + 0.45);
        vec3 horizCol = mix(horizCool, horizWarm, warmSector * 0.40);

        vec3 sky = mix(horizCol, midSkyCol, smoothstep(0.0, 0.30, up));
        sky = mix(sky, zenithCol, smoothstep(0.24, 0.86, up));

        // Subtle humid metropolitan light-pollution band hugging the low horizon
        float horizonBand = exp(-pow(abs(elev - 0.028) * 6.2, 2.0));
        vec3 metroGlow = mix(vec3(0.0085, 0.0160, 0.0265), vec3(0.0195, 0.0145, 0.0108), 0.38 + 0.30 * sin(az * 3.0 + 0.4));
        sky += metroGlow * horizonBand * 0.72;

        // Layered overcast rain-cloud decks lit gently from below by Jakarta's humid urban light pollution
        if (elev > -0.04) {
          float projLow = 1.0 / (max(elev, 0.035) + 0.20);
          float projHigh = 1.0 / (max(elev, 0.05) + 0.36);
          vec2 uvLow = d.xz * projLow * 0.95;
          vec2 uvHigh = d.xz * projHigh * 1.45;
          vec2 drift = vec2(uTime * 0.0075, uTime * 0.0038);

          // Low rain-bearing overcast stratus deck
          float lowBase = fbm(uvLow * 1.15 + drift);
          float lowDetail = fbm(uvLow * 2.55 - drift * 1.3 + vec2(5.4, -2.7));
          float lowDeck = smoothstep(0.28, 0.78, lowBase * 0.66 + lowDetail * 0.34);

          // Upper storm cloud veil
          float hiDeck = smoothstep(0.36, 0.80, fbm(uvHigh * 1.65 + drift * 0.55 + vec2(-8.2, 3.9)));

          // Underside metropolitan bounce (cool humid slate + subtle warm city amber near horizon)
          float underside = smoothstep(0.32, 0.76, lowDetail) * (1.0 - smoothstep(0.06, 0.65, up));
          vec3 cloudDark = vec3(0.0026, 0.0048, 0.0098);
          vec3 cloudLitCool = vec3(0.0215, 0.0345, 0.0525);
          vec3 cloudLitWarm = vec3(0.0335, 0.0260, 0.0225);
          vec3 cloudLit = mix(cloudLitCool, cloudLitWarm, 0.36 + 0.32 * cos(az * 2.0 - 0.35));

          vec3 lowCloudCol = mix(cloudDark, cloudLit, underside * 0.85);
          vec3 hiCloudCol = mix(vec3(0.0015, 0.0028, 0.0062), cloudLitCool * 0.55, (1.0 - up) * 0.55);

          float deckVis = smoothstep(-0.015, 0.085, elev) * (1.0 - smoothstep(0.65, 0.98, up) * 0.35);
          sky = mix(sky, hiCloudCol, hiDeck * deckVis * 0.42);
          sky = mix(sky, lowCloudCol, lowDeck * deckVis * 0.78);
        }

        // Gentle atmospheric rain-mist dissolution along the far expressway vanishing vistas
        float vistaMask = exp(-pow(sin(az) * 2.6, 2.0)) * exp(-pow(max(elev, 0.0) * 7.2, 2.0));
        sky += vec3(0.0045, 0.0075, 0.0125) * vistaMask * 0.65;

        // Seamless transition into #0b1526 fog color below horizon
        vec3 belowCol = vec3(0.0034, 0.0075, 0.0194);
        sky = mix(belowCol, sky, smoothstep(-0.10, 0.02, elev));

        gl_FragColor = vec4(clamp(sky, 0.0, 0.25), 1.0);
      }
    `,
  });

  const mesh = new THREE.Mesh(geo, mat);
  mesh.renderOrder = -100;
  mesh.frustumCulled = false;
  return mesh;
}

// ============================================================================
// 3. SHARED EXPONENTIAL RAIN-MIST DISSOLUTION SHADER HELPER
// ============================================================================

function applyRainMistFog(mat, cacheKey) {
  const mistUniforms = {
    uMistColor: { value: new THREE.Color(MIST_COLOR_HEX) },
    uMistLowColor: { value: new THREE.Color(MIST_LOW_COLOR_HEX) },
  };
  mat.fog = true;
  mat.customProgramCacheKey = () => cacheKey;
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uMistColor = mistUniforms.uMistColor;
    shader.uniforms.uMistLowColor = mistUniforms.uMistLowColor;

    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        varying float vCityWorldY;
        varying float vCityCamDist;
        `
      )
      .replace(
        '#include <project_vertex>',
        /* glsl */ `
        #include <project_vertex>
        vec4 cityWorldPos = vec4( transformed, 1.0 );
        #ifdef USE_INSTANCING
          cityWorldPos = instanceMatrix * cityWorldPos;
        #endif
        cityWorldPos = modelMatrix * cityWorldPos;
        vCityWorldY = cityWorldPos.y;
        vCityCamDist = length( mvPosition.xyz );
        `
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        uniform vec3 uMistColor;
        uniform vec3 uMistLowColor;
        varying float vCityWorldY;
        varying float vCityCamDist;
        `
      )
      .replace(
        '#include <fog_fragment>',
        /* glsl */ `
        float distMist = 1.0 - exp( -0.0068 * vCityCamDist );
        float lowAltFactor = 1.0 - smoothstep( -12.5, 28.0, vCityWorldY );
        float lowMist = lowAltFactor * smoothstep( 16.0, 95.0, vCityCamDist ) * 0.44;
        float totalMist = clamp( 1.0 - ( 1.0 - distMist ) * ( 1.0 - lowMist ), 0.0, 0.94 );
        vec3 mistCol = mix( uMistLowColor, uMistColor, smoothstep( -10.0, 42.0, vCityWorldY ) );
        gl_FragColor.rgb = mix( gl_FragColor.rgb, mistCol, totalMist );
        `
      );
  };
}

// ============================================================================
// 4. PHOTOREALISTIC MICRO-SCALE ARCHITECTURAL FACADES (1024x1024, 3 STYLES)
// ============================================================================

function createFacadeTextures(styleIdx, maxAniso) {
  const rng = mulberry32(8620 + styleIdx * 131);
  const size = 1024;

  const diffCanvas = document.createElement('canvas');
  diffCanvas.width = size;
  diffCanvas.height = size;
  const dCtx = diffCanvas.getContext('2d');

  const emisCanvas = document.createElement('canvas');
  emisCanvas.width = size;
  emisCanvas.height = size;
  const eCtx = emisCanvas.getContext('2d');

  const roughCanvas = document.createElement('canvas');
  roughCanvas.width = size;
  roughCanvas.height = size;
  const rCtx = roughCanvas.getContext('2d');

  eCtx.fillStyle = '#000000';
  eCtx.fillRect(0, 0, size, size);

  if (styleIdx === 0) {
    // --- STYLE 0: SCBD/Sudirman Modern Glass Curtain-Wall Corporate Tower (48 floors x 32 fine glass bays) ---
    dCtx.fillStyle = '#0c1624';
    dCtx.fillRect(0, 0, size, size);
    rCtx.fillStyle = '#adadb0'; // matte anodized aluminum spandrels/mullions (~0.68)
    rCtx.fillRect(0, 0, size, size);

    const floors = 48;
    const cols = 32;
    const floorH = size / floors;
    const colW = size / cols;

    for (let f = 0; f < floors; f++) {
      const fy = f * floorH;
      const isMechFloor = (f === 14 || f === 28 || f === 42);

      // Dark architectural horizontal spandrel beam (~37% of floor height)
      dCtx.fillStyle = isMechFloor ? '#090f19' : '#0b1220';
      dCtx.fillRect(0, fy, size, floorH * (isMechFloor ? 0.96 : 0.37));

      if (isMechFloor) {
        // Dark unlit mechanical ventilation louvers
        for (let lv = 0; lv < 4; lv++) {
          dCtx.fillStyle = lv % 2 === 0 ? '#060a12' : '#131d2e';
          dCtx.fillRect(0, fy + 2 + lv * (floorH * 0.21), size, 2);
        }
        rCtx.fillStyle = '#cfcfcf';
        rCtx.fillRect(0, fy, size, floorH);
        continue;
      }

      // Photorealistic late-night corporate occupancy (~18-22% lit overall) via contiguous horizontal office suites
      const floorRoll = rng();
      const litMask = new Uint8Array(cols);
      if (floorRoll < 0.44) {
        // Mostly dark floor with occasional single late-night desk lamp bay
        if (rng() < 0.24) {
          litMask[Math.floor(rng() * cols)] = 1;
        }
      } else if (floorRoll < 0.80) {
        // 1 to 2 compact horizontal office suites (2..5 contiguous bays)
        const suiteCount = rng() < 0.65 ? 1 : 2;
        for (let s = 0; s < suiteCount; s++) {
          const startC = Math.floor(rng() * cols);
          const span = 2 + Math.floor(rng() * 4);
          for (let k = 0; k < span; k++) litMask[(startC + k) % cols] = 1;
        }
      } else {
        // Active late-night corporate suite strip (5..10 contiguous bays)
        const startC = Math.floor(rng() * cols);
        const span = 5 + Math.floor(rng() * 6);
        for (let k = 0; k < span; k++) litMask[(startC + k) % cols] = 1;
      }

      // Refined late-night office color temperatures (muted warm tungsten OR crisp muted cool office)
      const isWarmFloor = rng() < 0.46;
      const palette = isWarmFloor
        ? ['#f2cfa0', '#e6be8c', '#f5dab4']
        : ['#c8def5', '#d6e6f6', '#b5cde8'];

      const winY = fy + floorH * 0.37;
      const winH = floorH * 0.59;

      for (let c = 0; c < cols; c++) {
        const wx = c * colW + 2;
        const ww = colW - 4;

        // Glossy rain-sheen curtain-wall glass roughness (~0.13..0.21)
        const rVal = Math.floor(33 + rng() * 21);
        rCtx.fillStyle = `rgb(${rVal},${rVal},${rVal})`;
        rCtx.fillRect(wx, winY, ww, winH);

        if (litMask[c]) {
          const hex = palette[Math.floor(rng() * palette.length)];
          const bright = 0.46 + rng() * 0.44;

          dCtx.fillStyle = hex;
          dCtx.globalAlpha = 0.52 * bright;
          dCtx.fillRect(wx, winY, ww, winH);
          dCtx.globalAlpha = 1.0;

          // Subtle interior ceiling fixture gradient -> darker lower desk zone
          const eg = eCtx.createLinearGradient(wx, winY, wx, winY + winH);
          eg.addColorStop(0.00, '#f4f7fc');
          eg.addColorStop(0.28, hex);
          eg.addColorStop(0.80, hex);
          eg.addColorStop(1.00, '#2a3342');
          eCtx.save();
          eCtx.globalAlpha = bright;
          eCtx.fillStyle = eg;
          eCtx.fillRect(wx, winY, ww, winH);

          // Subtle partially-pulled blinds or darkened interior structural partition
          if (rng() < 0.36) {
            eCtx.fillStyle = 'rgba(10, 16, 26, 0.44)';
            eCtx.fillRect(wx, winY, ww, winH * (0.24 + rng() * 0.24));
          }
          if (rng() < 0.34) {
            eCtx.fillStyle = 'rgba(8, 13, 22, 0.38)';
            eCtx.fillRect(wx + ww * (0.22 + rng() * 0.45), winY + winH * 0.36, ww * 0.24, winH * 0.64);
          }
          eCtx.restore();
        } else {
          // Deep dark reflective blue-slate glass with subtle sky reflection gradient
          const ug = dCtx.createLinearGradient(wx, winY, wx, winY + winH);
          ug.addColorStop(0.0, '#101d30');
          ug.addColorStop(0.5, '#0c1624');
          ug.addColorStop(1.0, '#070e1a');
          dCtx.fillStyle = ug;
          dCtx.fillRect(wx, winY, ww, winH);

          // Occasional ultra-faint dark interior depth (keeps dark facades richly detailed without glowing)
          if (rng() < 0.08) {
            eCtx.fillStyle = 'rgba(18, 30, 48, 0.16)';
            eCtx.fillRect(wx, winY, ww, winH);
          }
        }
      }

      // Crisp fine anodized aluminum spandrel trim line
      dCtx.fillStyle = '#18253a';
      dCtx.fillRect(0, fy + floorH * 0.34, size, 1.2);
    }

    // Fine vertical curtain-wall mullions + subtle wider structural bay pier every 4 glass bays
    for (let c = 0; c < cols; c++) {
      const mx = c * colW;
      const isMajor = (c % 4 === 0);
      dCtx.fillStyle = isMajor ? '#142034' : '#0f1828';
      dCtx.fillRect(mx, 0, isMajor ? 3 : 2, size);
      dCtx.fillStyle = '#060a12';
      dCtx.fillRect(mx + colW - 1.5, 0, 1.5, size);
    }
  } else if (styleIdx === 1) {
    // --- STYLE 1: Ribbed Architectural Concrete / Granite High-Rise (44 floors x 28 narrow vertical slots) ---
    dCtx.fillStyle = '#171d28';
    dCtx.fillRect(0, 0, size, size);
    rCtx.fillStyle = '#d0d0d0'; // matte rain-wet stone/concrete (~0.81)
    rCtx.fillRect(0, 0, size, size);

    const floors = 44;
    const cols = 28;
    const floorH = size / floors;
    const colW = size / cols;

    for (let f = 0; f < floors; f++) {
      const fy = f * floorH;
      const isMechFloor = (f === 13 || f === 27 || f === 41);
      const isExecBand = (f === 1 || f === 2 || f === 43);

      // Horizontal architectural granite/concrete slab + recessed shadow undercut
      dCtx.fillStyle = '#1e2533';
      dCtx.fillRect(0, fy, size, floorH * 0.38);
      dCtx.fillStyle = '#0c111a';
      dCtx.fillRect(0, fy + floorH * 0.38, size, 2.2);

      if (isMechFloor) {
        dCtx.fillStyle = '#0e131e';
        dCtx.fillRect(0, fy + floorH * 0.38, size, floorH * 0.60);
        for (let c = 0; c < cols; c++) {
          dCtx.fillStyle = '#192130';
          dCtx.fillRect(c * colW + 8, fy + floorH * 0.44, 4, floorH * 0.48);
        }
        continue;
      }

      // Sparse corporate occupancy (~15-19% lit, warm executive corner accents)
      const litMask = new Uint8Array(cols);
      const floorRoll = rng();
      if (isExecBand) {
        const startC = Math.floor(rng() * cols);
        const span = 5 + Math.floor(rng() * 6);
        for (let k = 0; k < span; k++) litMask[(startC + k) % cols] = 1;
      } else if (floorRoll < 0.50) {
        if (rng() < 0.22) litMask[Math.floor(rng() * cols)] = 1;
      } else if (floorRoll < 0.84) {
        const startC = Math.floor(rng() * cols);
        const span = 2 + Math.floor(rng() * 4);
        for (let k = 0; k < span; k++) litMask[(startC + k) % cols] = 1;
      } else {
        const startC = Math.floor(rng() * cols);
        const span = 4 + Math.floor(rng() * 5);
        for (let k = 0; k < span; k++) litMask[(startC + k) % cols] = 1;
      }

      const warmFloor = isExecBand || rng() < 0.54;
      const winY = fy + floorH * 0.42;
      const winH = floorH * 0.54;

      for (let c = 0; c < cols; c++) {
        // Narrow recessed vertical window slot framed by wide structural concrete ribs
        const wx = c * colW + 7;
        const ww = colW - 14;

        rCtx.fillStyle = '#363636'; // recessed dark glass
        rCtx.fillRect(wx, winY, ww, winH);

        if (litMask[c]) {
          const hex = warmFloor
            ? (rng() < 0.6 ? '#f0c896' : '#e2b47c')
            : (rng() < 0.65 ? '#c6d9ee' : '#dce9f6');
          const bright = 0.42 + rng() * 0.44;

          dCtx.fillStyle = hex;
          dCtx.globalAlpha = 0.50 * bright;
          dCtx.fillRect(wx, winY, ww, winH);
          dCtx.globalAlpha = 1.0;

          const eg = eCtx.createLinearGradient(wx, winY, wx, winY + winH);
          eg.addColorStop(0.0, '#f5ecde');
          eg.addColorStop(0.32, hex);
          eg.addColorStop(1.0, '#362e29');
          eCtx.save();
          eCtx.globalAlpha = bright;
          eCtx.fillStyle = eg;
          eCtx.fillRect(wx, winY, ww, winH);

          // Crisp thin vertical mullion inside recessed window slot
          eCtx.fillStyle = 'rgba(10, 14, 22, 0.72)';
          eCtx.fillRect(wx + ww * 0.48, winY, 1.5, winH);
          eCtx.restore();
        } else {
          dCtx.fillStyle = '#090f1a';
          dCtx.fillRect(wx, winY, ww, winH);
        }
      }
    }

    // Ribbed vertical architectural concrete/granite pilasters
    for (let c = 0; c < cols; c++) {
      const px = c * colW;
      dCtx.fillStyle = '#1f2634';
      dCtx.fillRect(px, 0, 5.5, size);
      dCtx.fillStyle = '#0f141f';
      dCtx.fillRect(px + colW - 5.5, 0, 5.5, size);
    }
  } else {
    // --- STYLE 2: Metropolitan Luxury Hotel / Residence Tower (46 floors x 30 recessed balcony bays) ---
    dCtx.fillStyle = '#141923';
    dCtx.fillRect(0, 0, size, size);
    rCtx.fillStyle = '#c8c8c8'; // matte wet architectural concrete (~0.78)
    rCtx.fillRect(0, 0, size, size);

    const floors = 46;
    const cols = 30;
    const floorH = size / floors;
    const colW = size / cols;

    for (let f = 0; f < floors; f++) {
      const fy = f * floorH;
      const isRefugeFloor = (f === 15 || f === 30);

      // Recessed balcony slab + dark overhang shadow
      dCtx.fillStyle = '#1d2432';
      dCtx.fillRect(0, fy, size, floorH * 0.28);
      dCtx.fillStyle = '#0b1019';
      dCtx.fillRect(0, fy + floorH * 0.28, size, 2.2);

      if (isRefugeFloor) {
        dCtx.fillStyle = '#0c111b';
        dCtx.fillRect(0, fy + floorH * 0.28, size, floorH * 0.70);
        continue;
      }

      const winY = fy + floorH * 0.30;
      const winH = floorH * 0.64;

      for (let c = 0; c < cols; c++) {
        // Photorealistic late-night hotel/apartment occupancy (~18% lit units)
        const lit = rng() < 0.18;
        const wx = c * colW + 4.5;
        const ww = colW - 9;

        rCtx.fillStyle = '#3a3a3a';
        rCtx.fillRect(wx, winY, ww, winH);

        if (lit) {
          const isWarm = rng() < 0.82;
          const hex = isWarm
            ? (rng() < 0.45 ? '#ffb86c' : (rng() < 0.55 ? '#ffd9a8' : '#e8a866'))
            : '#b6cde6';
          const bright = 0.40 + rng() * 0.46;

          dCtx.fillStyle = hex;
          dCtx.globalAlpha = 0.52 * bright;
          dCtx.fillRect(wx, winY, ww, winH);
          dCtx.globalAlpha = 1.0;

          const eg = eCtx.createLinearGradient(wx, winY, wx, winY + winH);
          eg.addColorStop(0.0, '#fff0d4');
          eg.addColorStop(0.35, hex);
          eg.addColorStop(0.88, hex);
          eg.addColorStop(1.0, '#2e221a');
          eCtx.save();
          eCtx.globalAlpha = bright;
          eCtx.fillStyle = eg;
          eCtx.fillRect(wx, winY, ww, winH);

          // Partially drawn interior curtain drape
          if (rng() < 0.58) {
            const side = rng() < 0.5 ? 0.0 : 0.64;
            eCtx.fillStyle = 'rgba(14, 14, 20, 0.52)';
            eCtx.fillRect(wx + ww * side, winY, ww * 0.36, winH);
          }
          eCtx.restore();
        } else {
          dCtx.fillStyle = '#090e18';
          dCtx.fillRect(wx, winY, ww, winH);
        }

        // Recessed balcony glass railing shadow across lower 34% of each bay
        const railY = winY + winH * 0.66;
        dCtx.fillStyle = '#0c111c';
        dCtx.fillRect(wx - 1, railY, ww + 2, 1.8);
        eCtx.fillStyle = 'rgba(7, 10, 18, 0.58)';
        eCtx.fillRect(wx, railY, ww, winH * 0.34);
      }
    }

    // Crisp vertical residential bay dividers
    for (let c = 0; c < cols; c++) {
      dCtx.fillStyle = '#1b2130';
      dCtx.fillRect(c * colW, 0, 3.8, size);
    }
  }

  const setupTex = (canvas, isColor) => {
    const tex = new THREE.CanvasTexture(canvas);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.anisotropy = Math.min(16, maxAniso);
    if (isColor) tex.colorSpace = THREE.SRGBColorSpace;
    tex.needsUpdate = true;
    return tex;
  };

  return {
    map: setupTex(diffCanvas, true),
    emissiveMap: setupTex(emisCanvas, true),
    roughnessMap: setupTex(roughCanvas, false),
  };
}

function createFacadeMaterial(styleIdx, maxAniso) {
  const { map, emissiveMap, roughnessMap } = createFacadeTextures(styleIdx, maxAniso);

  // Refined realistic late-night luminance (0.78..0.92, never blown-out glowing boxes!)
  const emisIntensity = styleIdx === 0 ? 0.90 : (styleIdx === 1 ? 0.80 : 0.85);
  const metalness = styleIdx === 0 ? 0.48 : (styleIdx === 1 ? 0.22 : 0.20);
  const envMapIntensity = styleIdx === 0 ? 0.96 : (styleIdx === 1 ? 0.52 : 0.48);

  const mistUniforms = {
    uMistColor: { value: new THREE.Color(MIST_COLOR_HEX) },
    uMistLowColor: { value: new THREE.Color(MIST_LOW_COLOR_HEX) },
  };

  const mat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    map,
    emissive: new THREE.Color(0xffffff),
    emissiveMap,
    emissiveIntensity: emisIntensity,
    roughnessMap,
    roughness: 1.0,
    metalness,
    envMapIntensity,
    fog: true,
  });

  // Per-instance UV aspect scaling + roof masking + per-tower tint + exponential distance & low-altitude rain-mist dissolution
  mat.customProgramCacheKey = () => 'city-facade-rainmist-v2';
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uMistColor = mistUniforms.uMistColor;
    shader.uniforms.uMistLowColor = mistUniforms.uMistLowColor;

    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        attribute vec4 aUvScale;
        attribute vec3 aEmissiveTint;
        varying float vIsRoof;
        varying float vLocalY;
        varying vec3 vEmissiveTint;
        varying float vCityWorldY;
        varying float vCityCamDist;
        `
      )
      .replace(
        '#include <uv_vertex>',
        /* glsl */ `
        #include <uv_vertex>
        vIsRoof = step(0.55, abs(normal.y));
        vLocalY = position.y + 0.5;
        vEmissiveTint = aEmissiveTint;
        float isXFace = step(0.55, abs(normal.x));
        float repU = mix(aUvScale.x, aUvScale.z, isXFace);
        vec2 bldgUv = vec2(uv.x * repU + aUvScale.w, uv.y * aUvScale.y + fract(aUvScale.w * 5.73));
        #ifdef USE_MAP
          vMapUv = bldgUv;
        #endif
        #ifdef USE_EMISSIVEMAP
          vEmissiveMapUv = bldgUv;
        #endif
        #ifdef USE_ROUGHNESSMAP
          vRoughnessMapUv = bldgUv;
        #endif
        `
      )
      .replace(
        '#include <project_vertex>',
        /* glsl */ `
        #include <project_vertex>
        vec4 cityWorldPos = vec4( transformed, 1.0 );
        #ifdef USE_INSTANCING
          cityWorldPos = instanceMatrix * cityWorldPos;
        #endif
        cityWorldPos = modelMatrix * cityWorldPos;
        vCityWorldY = cityWorldPos.y;
        vCityCamDist = length( mvPosition.xyz );
        `
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        uniform vec3 uMistColor;
        uniform vec3 uMistLowColor;
        varying float vIsRoof;
        varying float vLocalY;
        varying vec3 vEmissiveTint;
        varying float vCityWorldY;
        varying float vCityCamDist;
        `
      )
      .replace(
        '#include <map_fragment>',
        /* glsl */ `
        #include <map_fragment>
        if (vIsRoof > 0.5) {
          diffuseColor.rgb = vec3(0.016, 0.022, 0.032);
        } else {
          diffuseColor.rgb *= mix(0.68, 1.0, smoothstep(0.0, 0.14, vLocalY));
        }
        `
      )
      .replace(
        '#include <roughnessmap_fragment>',
        /* glsl */ `
        #include <roughnessmap_fragment>
        if (vIsRoof > 0.5) {
          roughnessFactor = 0.78;
        }
        `
      )
      .replace(
        '#include <emissivemap_fragment>',
        /* glsl */ `
        #include <emissivemap_fragment>
        if (vIsRoof > 0.5) {
          totalEmissiveRadiance = vec3(0.0);
        } else {
          totalEmissiveRadiance *= vEmissiveTint;
        }
        `
      )
      .replace(
        '#include <fog_fragment>',
        /* glsl */ `
        float distMist = 1.0 - exp( -0.0068 * vCityCamDist );
        float lowAltFactor = 1.0 - smoothstep( -12.5, 28.0, vCityWorldY );
        float lowMist = lowAltFactor * smoothstep( 16.0, 95.0, vCityCamDist ) * 0.44;
        float totalMist = clamp( 1.0 - ( 1.0 - distMist ) * ( 1.0 - lowMist ), 0.0, 0.94 );
        vec3 mistCol = mix( uMistLowColor, uMistColor, smoothstep( -10.0, 42.0, vCityWorldY ) );
        gl_FragColor.rgb = mix( gl_FragColor.rgb, mistCol, totalMist );
        `
      );
  };

  return { mat, textures: { map, emissiveMap, roughnessMap } };
}

// ============================================================================
// 5. CUSTOM ARCHITECTURAL UNIT GEOMETRIES (SLANTED CROWN & OCTAGONAL SHAFT)
// ============================================================================

function createSlantedCrownGeometry() {
  const yHi = 0.5;
  const yLo = 0.08;
  const yBot = -0.5;

  const positions = [];
  const normals = [];
  const uvs = [];

  const pushQuad = (a, b, c, d, nx, ny, nz, u0, v0, u1, v1, vTopA = v1, vTopB = v1) => {
    positions.push(...a, ...b, ...c, ...a, ...c, ...d);
    for (let i = 0; i < 6; i++) normals.push(nx, ny, nz);
    uvs.push(u0, v0, u1, v0, u1, vTopB, u0, v0, u1, vTopB, u0, vTopA);
  };

  pushQuad([-0.5, yBot, 0.5], [0.5, yBot, 0.5], [0.5, yLo, 0.5], [-0.5, yHi, 0.5], 0, 0, 1, 0, 0, 1, 1, 1.0, 0.58);
  pushQuad([0.5, yBot, -0.5], [-0.5, yBot, -0.5], [-0.5, yHi, -0.5], [0.5, yLo, -0.5], 0, 0, -1, 0, 0, 1, 1, 0.58, 1.0);
  pushQuad([-0.5, yBot, -0.5], [-0.5, yBot, 0.5], [-0.5, yHi, 0.5], [-0.5, yHi, -0.5], -1, 0, 0, 0, 0, 1, 1, 1.0, 1.0);
  pushQuad([0.5, yBot, 0.5], [0.5, yBot, -0.5], [0.5, yLo, -0.5], [0.5, yLo, 0.5], 1, 0, 0, 0, 0, 1, 0.58, 0.58, 0.58);

  const slopeLen = Math.hypot(1.0, yHi - yLo);
  const rnx = (yHi - yLo) / slopeLen;
  const rny = 1.0 / slopeLen;
  pushQuad([-0.5, yHi, 0.5], [0.5, yLo, 0.5], [0.5, yLo, -0.5], [-0.5, yHi, -0.5], rnx, rny, 0, 0, 0, 1, 1, 1, 1);
  pushQuad([-0.5, yBot, -0.5], [0.5, yBot, -0.5], [0.5, yBot, 0.5], [-0.5, yBot, 0.5], 0, -1, 0, 0, 0, 1, 1, 1, 1);

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  return geo;
}

function createChamferedOctagonGeometry() {
  const geo = new THREE.CylinderGeometry(0.53, 0.56, 1.0, 8, 1, false);
  geo.rotateY(Math.PI / 8);
  return geo;
}

// ============================================================================
// 6. SCROLLING TWIN-SLOT INSTANCED LAYER (ZERO POP-IN, EXACT 240 m LOOP)
// ============================================================================

function createScrollingInstancedLayer(baseGeo, material, items, opts = {}) {
  const {
    useUvScale = false,
    useColor = false,
    loopLen = LOOP_LEN,
    wrapFront = WRAP_FRONT,
    twinMaxZ = TWIN_MAX_Z,
  } = opts;

  const count = items.length;
  const totalSlots = Math.max(1, count * 2);
  const geo = baseGeo.clone();

  if (useUvScale) {
    const uvArr = new Float32Array(totalSlots * 4);
    const tintArr = new Float32Array(totalSlots * 3);
    for (let i = 0; i < count; i++) {
      const it = items[i];
      const u = it.uvScale || [1, 1, 1, 0];
      const et = it.emissiveTint || [1, 1, 1];
      for (let s = 0; s < 2; s++) {
        const idx4 = (i * 2 + s) * 4;
        uvArr[idx4] = u[0];
        uvArr[idx4 + 1] = u[1];
        uvArr[idx4 + 2] = u[2];
        uvArr[idx4 + 3] = u[3];

        const idx3 = (i * 2 + s) * 3;
        tintArr[idx3] = et[0];
        tintArr[idx3 + 1] = et[1];
        tintArr[idx3 + 2] = et[2];
      }
    }
    geo.setAttribute('aUvScale', new THREE.InstancedBufferAttribute(uvArr, 4));
    geo.setAttribute('aEmissiveTint', new THREE.InstancedBufferAttribute(tintArr, 3));
  }

  const mesh = new THREE.InstancedMesh(geo, material, totalSlots);
  mesh.frustumCulled = false;
  if (count === 0) {
    mesh.setMatrixAt(0, ZERO_MAT);
    mesh.visible = false;
    return { mesh, items, update: () => {} };
  }

  const baseMats = new Float32Array(count * 16);
  const z0s = new Float32Array(count);

  for (let i = 0; i < count; i++) {
    const it = items[i];
    DUMMY_OBJ.position.set(it.x, it.y, 0);
    DUMMY_OBJ.rotation.set(it.rotX || 0, it.rotY || 0, it.rotZ || 0);
    DUMMY_OBJ.scale.set(it.sx, it.sy, it.sz);
    DUMMY_OBJ.updateMatrix();
    baseMats.set(DUMMY_OBJ.matrix.elements, i * 16);
    z0s[i] = it.z0;

    mesh.setMatrixAt(i * 2, DUMMY_OBJ.matrix);
    mesh.setMatrixAt(i * 2 + 1, ZERO_MAT);

    if (useColor) {
      const col = it.color || [1, 1, 1];
      TMP_COLOR.setRGB(col[0], col[1], col[2]);
      mesh.setColorAt(i * 2, TMP_COLOR);
      mesh.setColorAt(i * 2 + 1, TMP_COLOR);
    }
  }
  mesh.instanceMatrix.needsUpdate = true;
  if (useColor && mesh.instanceColor) mesh.instanceColor.needsUpdate = true;

  function update(dist) {
    const outArr = mesh.instanceMatrix.array;
    const zZero = ZERO_MAT.elements;
    for (let i = 0; i < count; i++) {
      const z1 = wrapZ(z0s[i], dist, loopLen, wrapFront);
      const srcOff = i * 16;
      const dst1 = (i * 2) * 16;
      const dst2 = (i * 2 + 1) * 16;

      for (let k = 0; k < 16; k++) outArr[dst1 + k] = baseMats[srcOff + k];
      outArr[dst1 + 14] = z1;

      const z2 = z1 + loopLen;
      if (z2 < twinMaxZ) {
        for (let k = 0; k < 16; k++) outArr[dst2 + k] = baseMats[srcOff + k];
        outArr[dst2 + 14] = z2;
      } else {
        for (let k = 0; k < 16; k++) outArr[dst2 + k] = zZero[k];
      }
    }
    mesh.instanceMatrix.needsUpdate = true;
  }

  return { mesh, items, update };
}

// ============================================================================
// 7. ULTRA-SUBTLE RECESSED ARCHITECTURAL CORPORATE FASCIA / MEDIA GLASS (MAX 4)
// ============================================================================

function createArchitecturalFasciaTexture(variant, maxAniso) {
  const w = 512;
  const h = 256;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');

  // Deep smoked architectural glass backing
  const bg = ctx.createLinearGradient(0, 0, 0, h);
  bg.addColorStop(0.0, '#070c14');
  bg.addColorStop(0.5, '#0b121f');
  bg.addColorStop(1.0, '#060a12');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, w, h);

  // Subtle architectural glass mullion joints across the recessed fascia
  ctx.strokeStyle = 'rgba(20, 32, 50, 0.45)';
  ctx.lineWidth = 2;
  for (let x = 64; x < w; x += 64) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, h);
    ctx.stroke();
  }

  if (variant === 0) {
    // --- MENARA SUDIRMAN — Minimal White/Champagne Architectural Corporate Fascia ---
    const wash = ctx.createRadialGradient(130, 128, 10, 180, 128, 220);
    wash.addColorStop(0.0, 'rgba(215, 195, 165, 0.14)');
    wash.addColorStop(1.0, 'rgba(0, 0, 0, 0.0)');
    ctx.fillStyle = wash;
    ctx.fillRect(0, 0, w, h);

    // Fine minimal geometric architectural mark
    ctx.strokeStyle = '#d8c29d';
    ctx.lineWidth = 3;
    ctx.strokeRect(48, 86, 52, 52);
    ctx.beginPath();
    ctx.moveTo(48, 138);
    ctx.lineTo(100, 86);
    ctx.stroke();

    ctx.fillStyle = '#dfe6f0';
    ctx.font = '300 32px Arial, sans-serif';
    ctx.fillText('MENARA SUDIRMAN', 124, 114);
    ctx.fillStyle = '#c9b38e';
    ctx.font = '400 15px Arial, sans-serif';
    ctx.fillText('CENTRAL BUSINESS DISTRICT  •  JAKARTA', 126, 146);
  } else if (variant === 1) {
    // --- SEGITIGA EMAS TOWER — Dark Glass & Fine Warm-Gold Architectural Rule ---
    const wash = ctx.createLinearGradient(0, 0, w, h);
    wash.addColorStop(0.0, 'rgba(195, 165, 120, 0.12)');
    wash.addColorStop(0.6, 'rgba(62, 92, 132, 0.10)');
    wash.addColorStop(1.0, 'rgba(0, 0, 0, 0.0)');
    ctx.fillStyle = wash;
    ctx.fillRect(0, 0, w, h);

    ctx.fillStyle = '#d4b584';
    ctx.fillRect(48, 124, 416, 2);

    ctx.fillStyle = '#e4ebf5';
    ctx.font = '400 30px Arial, sans-serif';
    ctx.fillText('SEGITIGA EMAS', 48, 108);
    ctx.fillStyle = '#a4b7ce';
    ctx.font = '400 15px Arial, sans-serif';
    ctx.fillText('FINANCIAL PLAZA  •  TOWER II', 48, 152);
  } else if (variant === 2) {
    // --- NUSANTARA CAPITAL — Minimal Tokyo/Jakarta Monochrome Glass Crest ---
    ctx.strokeStyle = 'rgba(210, 224, 240, 0.65)';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(74, 82);
    ctx.lineTo(102, 128);
    ctx.lineTo(74, 174);
    ctx.lineTo(46, 128);
    ctx.closePath();
    ctx.stroke();

    ctx.fillStyle = '#e0e9f4';
    ctx.font = '300 31px Arial, sans-serif';
    ctx.fillText('NUSANTARA', 126, 118);
    ctx.fillStyle = '#c8b28c';
    ctx.font = '400 16px Arial, sans-serif';
    ctx.fillText('CAPITAL & ASSET MANAGEMENT', 128, 148);
  } else {
    // --- Subtle Abstract Warm/Cool Ambient Architectural Media Curtain Wall ---
    const waves = [
      { col: 'rgba(218, 176, 118, 0.36)', amp: 26, freq: 2, phase: 0.2, y0: 120, lw: 16 },
      { col: 'rgba(136, 178, 224, 0.32)', amp: 20, freq: 2, phase: 1.8, y0: 138, lw: 12 },
      { col: 'rgba(235, 220, 198, 0.20)', amp: 14, freq: 3, phase: 0.9, y0: 128, lw: 6 },
    ];
    for (const wv of waves) {
      ctx.strokeStyle = wv.col;
      ctx.lineWidth = wv.lw;
      ctx.beginPath();
      for (let x = 0; x <= w; x += 4) {
        const y = wv.y0 + Math.sin((x / w) * Math.PI * 2 * wv.freq + wv.phase) * wv.amp;
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
    }
  }

  // Subtle recessed shadow vignette along panel perimeter
  ctx.strokeStyle = 'rgba(4, 7, 12, 0.72)';
  ctx.lineWidth = 10;
  ctx.strokeRect(5, 5, w - 10, h - 10);

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = variant === 3 ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.anisotropy = Math.min(16, maxAniso);
  tex.needsUpdate = true;
  return tex;
}

// ============================================================================
// 8. CLUSTERED DISTANT CBD HORIZON SKYLINE (OPEN SKY VALLEYS + HEAVY MIST)
// ============================================================================

function buildDistantHorizonSkyline() {
  const rng = mulberry32(8655);
  const group = new THREE.Group();

  // Heavy rain-mist atmospheric dissolution shader with tiny sparse pinpoint office glints
  // (ZERO solid horizontal stripes, blends cleanly into sky dome horizon mist!)
  const distantMat = new THREE.ShaderMaterial({
    fog: false,
    uniforms: {
      uTime: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      attribute vec4 aFaceDims;   // (width, height, depth, seed)
      attribute vec3 aAccentCol;  // subtle parapet accent or (0,0,0)
      varying vec2 vFaceMeters;
      varying float vWorldY;
      varying float vDist;
      varying float vIsRoof;
      varying float vIsTower;
      varying float vLocalY;
      varying float vSeed;
      varying vec3 vAccentCol;
      varying float vWarmSector;

      void main() {
        vec4 worldPos = modelMatrix * instanceMatrix * vec4(position, 1.0);
        vWorldY = worldPos.y;
        vDist = length(worldPos.xz - cameraPosition.xz);
        vIsRoof = step(0.55, abs(normal.y));
        vIsTower = step(3.0, aFaceDims.x);
        vLocalY = position.y + 0.5;
        vSeed = aFaceDims.w;
        vAccentCol = aAccentCol;
        float az = atan(worldPos.x, -worldPos.z);
        vWarmSector = 0.5 + 0.5 * cos(az * 2.0 + 0.45);

        float isXFace = step(0.55, abs(normal.x));
        float faceW = mix(aFaceDims.x, aFaceDims.z, isXFace);
        vFaceMeters = vec2(uv.x * faceW, vLocalY * aFaceDims.y);

        gl_Position = projectionMatrix * viewMatrix * worldPos;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      varying vec2 vFaceMeters;
      varying float vWorldY;
      varying float vDist;
      varying float vIsRoof;
      varying float vIsTower;
      varying float vLocalY;
      varying float vSeed;
      varying vec3 vAccentCol;
      varying float vWarmSector;

      float hash21(vec2 p) {
        p = fract(p * vec2(127.1, 311.7));
        p += dot(p, p + 34.53);
        return fract(p.x * p.y);
      }

      void main() {
        // Deep stormy silhouette tone matching night sky shadows
        vec3 baseSil = mix(vec3(0.0020, 0.0038, 0.0082), vec3(0.0036, 0.0064, 0.0124), smoothstep(0.0, 1.0, vLocalY));

        // Tiny crisp sparse pinpoint distant office glints (real-world meter grid, ZERO barcode stripes!)
        vec2 cellSize = vec2(2.4, 3.6);
        vec2 cellId = floor(vFaceMeters / cellSize);
        vec2 cellUv = fract(vFaceMeters / cellSize);

        float floorHash = hash21(vec2(cellId.y, vSeed * 97.3));
        float cellHash = hash21(cellId + vec2(vSeed * 53.1, vSeed * 19.7));

        // Mechanical dark band every ~13 floors
        float notMech = step(0.5, mod(cellId.y + floor(vSeed * 10.0), 13.0));
        // Only sparse isolated floors & tiny pinpoint office glints (~10-14% overall occupancy)
        float floorActive = step(0.46, floorHash);
        float paneLit = floorActive * step(0.76, cellHash) * notMech;

        // Crisp pinpoint inner pane shape
        float paneMask =
          smoothstep(0.24, 0.38, cellUv.x) * smoothstep(0.76, 0.62, cellUv.x) *
          smoothstep(0.32, 0.44, cellUv.y) * smoothstep(0.70, 0.58, cellUv.y);

        float wallMask = (1.0 - vIsRoof) * vIsTower * smoothstep(-4.0, 14.0, vWorldY);
        float isWarm = step(0.48, hash21(cellId + vec2(13.7, 71.2)));
        vec3 glintCol = mix(vec3(0.62, 0.78, 0.96), vec3(0.96, 0.74, 0.46), isWarm);
        float glintAmp = 0.18 + 0.26 * hash21(cellId + vec2(4.1, 29.3));
        vec3 winGlow = glintCol * (paneLit * paneMask * wallMask * glintAmp);

        // Delicate understated rooftop parapet glow on select flagship silhouettes only
        float crownBand = (1.0 - vIsRoof) * vIsTower * smoothstep(0.972, 0.996, vLocalY);
        vec3 crownGlow = vAccentCol * crownBand * 0.28;

        vec3 col = baseSil + winGlow + crownGlow;

        // Heavy atmospheric rain-mist dissolution (hazeAmt = 0.65..0.92) seamlessly matching skyDome horizon!
        float distHaze = mix(0.65, 0.91, smoothstep(182.0, 268.0, vDist));
        float lowMist = (1.0 - smoothstep(-6.0, 56.0, vWorldY)) * 0.88;
        float hazeAmt = clamp(max(distHaze, lowMist), 0.65, 0.92);

        vec3 mistCool = vec3(0.0124, 0.0224, 0.0362); // matches skyDome #14243a horizon
        vec3 mistWarm = vec3(0.0230, 0.0196, 0.0210); // matches skyDome #242126 subtle warm bounce
        vec3 mistHoriz = mix(mistCool, mistWarm, vWarmSector * 0.38);
        vec3 mistLow = vec3(0.0052, 0.0102, 0.0225);
        vec3 mistCol = mix(mistLow, mistHoriz, smoothstep(-10.0, 48.0, vWorldY));

        col = mix(col, mistCol, hazeAmt);
        // Tiny pinpoint office glints & delicate crowns pierce gently through the dark rain mist
        col += (winGlow * 0.36 + crownGlow * 0.35) * (1.0 - lowMist * 0.65);

        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });

  // Understated architectural crown accents (72% unlit dark silhouettes, 28% subtle warm-white / cool-white)
  const distantAccentPalette = [
    [0.0, 0.0, 0.0],
    [0.0, 0.0, 0.0],
    [0.0, 0.0, 0.0],
    [0.95, 0.80, 0.58], // warm architectural white
    [0.72, 0.84, 0.98], // cool architectural white
  ];

  const staticTowers = [];
  const staticBeacons = [];
  const flankTowers = [];
  const flankBeacons = [];

  const pushDistantTower = (list, beaconList, x, z, w, d, totalH, hasSetback, hasSpire) => {
    const baseY = LOWER_GROUND_Y;
    const accentCol = distantAccentPalette[Math.floor(rng() * distantAccentPalette.length)];
    const seed = rng();

    const mainH = hasSetback ? totalH * (0.68 + rng() * 0.12) : totalH;
    list.push({
      x, y: baseY + mainH * 0.5, z,
      sx: w, sy: mainH, sz: d,
      faceDims: [w, mainH, d, seed],
      accentCol: hasSetback ? [0, 0, 0] : accentCol,
    });

    let topY = baseY + mainH;
    if (hasSetback) {
      const sh = Math.max(12, totalH - mainH);
      const sw = w * (0.52 + rng() * 0.16);
      const sd = d * (0.52 + rng() * 0.16);
      list.push({
        x, y: topY + sh * 0.5, z,
        sx: sw, sy: sh, sz: sd,
        faceDims: [sw, sh, sd, fract(seed + 0.37)],
        accentCol,
      });
      topY += sh;
    }

    if (hasSpire) {
      const spH = 12 + rng() * 20;
      list.push({
        x, y: topY + spH * 0.5, z,
        sx: 1.0, sy: spH, sz: 1.0,
        faceDims: [1.0, spH, 1.0, 0.0],
        accentCol: [0, 0, 0],
      });
      topY += spH;
    }

    // Subtle pulsing red aviation beacons on tall distant peaks only
    if (totalH >= 88.0) {
      beaconList.push({
        x, y: topY + 0.7, z,
        freq: 2.0 + rng() * 1.4,
        phase: rng() * Math.PI * 2,
      });
    }
  };

  // --- 4 Distinct Frontal (-Z) Clustered CBD Peaks with Clear Open Stormy Sky Valleys ---
  const frontClusters = [
    // Left CBD cluster
    { aMin: -0.92, aMax: -0.56, count: 8,  rMin: 205, rMax: 255, hBase: 56, hPeak: 108 },
    // Center-Left iconic Jakarta SCBD / Sudirman cluster
    { aMin: -0.35, aMax: -0.07, count: 10, rMin: 215, rMax: 262, hBase: 64, hPeak: 146 },
    // Center-Right Sudirman / Thamrin cluster (leaves clean open sky valley down Z centerline!)
    { aMin:  0.08, aMax:  0.37, count: 10, rMin: 215, rMax: 262, hBase: 62, hPeak: 142 },
    // Right CBD cluster
    { aMin:  0.58, aMax:  0.94, count: 8,  rMin: 205, rMax: 255, hBase: 55, hPeak: 104 },
  ];

  for (const cl of frontClusters) {
    const aMid = 0.5 * (cl.aMin + cl.aMax);
    const aHalf = 0.5 * (cl.aMax - cl.aMin);
    for (let i = 0; i < cl.count; i++) {
      const frac = cl.count > 1 ? i / (cl.count - 1) : 0.5;
      const angle = lerp(cl.aMin, cl.aMax, frac) + (rng() - 0.5) * 0.025;
      const centerBell = Math.exp(-Math.pow((angle - aMid) / (aHalf * 0.65), 2));
      const rad = lerp(cl.rMin, cl.rMax, rng() * 0.65 + centerBell * 0.35);
      const x = Math.sin(angle) * rad;
      const z = -Math.cos(angle) * rad;
      const h = clamp(lerp(cl.hBase, cl.hPeak, centerBell * 0.68 + rng() * 0.32), 55, 152);
      const w = 13 + rng() * 14;
      const d = 12 + rng() * 13;
      pushDistantTower(staticTowers, staticBeacons, x, z, w, d, h, h > 82 && rng() < 0.72, h > 105 && rng() < 0.55);
    }
  }

  // --- 3 Distinct Rear (+Z) Clustered CBD Peaks (visible in rear-facing wing/wheel rigs & oncoming dive) ---
  const rearClusters = [
    { aMin: -0.88, aMax: -0.48, count: 7, rMin: 208, rMax: 254, hBase: 55, hPeak: 102 },
    { aMin: -0.26, aMax:  0.26, count: 9, rMin: 220, rMax: 262, hBase: 60, hPeak: 128 },
    { aMin:  0.48, aMax:  0.88, count: 7, rMin: 208, rMax: 254, hBase: 55, hPeak: 100 },
  ];

  for (const cl of rearClusters) {
    const aMid = 0.5 * (cl.aMin + cl.aMax);
    const aHalf = 0.5 * (cl.aMax - cl.aMin);
    for (let i = 0; i < cl.count; i++) {
      const frac = cl.count > 1 ? i / (cl.count - 1) : 0.5;
      const angle = lerp(cl.aMin, cl.aMax, frac) + (rng() - 0.5) * 0.03;
      const centerBell = Math.exp(-Math.pow((angle - aMid) / (aHalf * 0.68), 2));
      const rad = lerp(cl.rMin, cl.rMax, rng());
      const x = Math.sin(angle) * rad;
      const z = Math.cos(angle) * rad;
      const h = clamp(lerp(cl.hBase, cl.hPeak, centerBell * 0.65 + rng() * 0.35), 55, 134);
      const w = 13 + rng() * 14;
      const d = 12 + rng() * 13;
      pushDistantTower(staticTowers, staticBeacons, x, z, w, d, h, h > 82 && rng() < 0.65, h > 102 && rng() < 0.45);
    }
  }

  // --- Sparse Slow-Parallax Flanking Distant Clusters (+/-X sides, with open sky valleys!) ---
  const flankLoopLen = 360.0;
  const flankHalf = 180.0;
  for (const side of [-1, 1]) {
    // Two distinct distant clusters per side (leaving wide open stormy sky gaps between them)
    const zClusters = [48, 224];
    for (const zCenter of zClusters) {
      for (let i = 0; i < 6; i++) {
        const z0 = (zCenter + (i - 2.5) * 18.0 + (rng() - 0.5) * 8.0 + flankLoopLen) % flankLoopLen;
        const x = side * (192 + rng() * 28);
        const h = 58 + rng() * 58;
        const w = 14 + rng() * 14;
        const d = 14 + rng() * 14;
        pushDistantTower(flankTowers, flankBeacons, x, z0, w, d, h, h > 85 && rng() < 0.6, h > 98 && rng() < 0.4);
      }
    }
  }

  const buildDistantMesh = (items) => {
    const geo = new THREE.BoxGeometry(1, 1, 1);
    const dimArr = new Float32Array(items.length * 4);
    const accArr = new Float32Array(items.length * 3);
    for (let i = 0; i < items.length; i++) {
      dimArr.set(items[i].faceDims, i * 4);
      accArr.set(items[i].accentCol, i * 3);
    }
    geo.setAttribute('aFaceDims', new THREE.InstancedBufferAttribute(dimArr, 4));
    geo.setAttribute('aAccentCol', new THREE.InstancedBufferAttribute(accArr, 3));

    const mesh = new THREE.InstancedMesh(geo, distantMat, items.length);
    mesh.frustumCulled = false;
    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      DUMMY_OBJ.position.set(it.x, it.y, it.z);
      DUMMY_OBJ.rotation.set(0, 0, 0);
      DUMMY_OBJ.scale.set(it.sx, it.sy, it.sz);
      DUMMY_OBJ.updateMatrix();
      mesh.setMatrixAt(i, DUMMY_OBJ.matrix);
    }
    mesh.instanceMatrix.needsUpdate = true;
    return mesh;
  };

  const staticMesh = buildDistantMesh(staticTowers);
  const flankMesh = buildDistantMesh(flankTowers);
  group.add(staticMesh, flankMesh);

  // Subtle distant pulsing red aviation obstruction beacons fading into dark storm clouds
  const beaconGeo = new THREE.SphereGeometry(0.48, 8, 6);
  const beaconMat = new THREE.MeshBasicMaterial({
    color: 0xffffff,
    toneMapped: false,
    fog: false,
  });

  const buildBeaconMesh = (beacons) => {
    const count = Math.max(1, beacons.length);
    const mesh = new THREE.InstancedMesh(beaconGeo, beaconMat, count);
    mesh.frustumCulled = false;
    if (beacons.length === 0) {
      mesh.setMatrixAt(0, ZERO_MAT);
      mesh.visible = false;
      return mesh;
    }
    for (let i = 0; i < beacons.length; i++) {
      DUMMY_OBJ.position.set(beacons[i].x, beacons[i].y, beacons[i].z);
      DUMMY_OBJ.rotation.set(0, 0, 0);
      DUMMY_OBJ.scale.set(1, 1, 1);
      DUMMY_OBJ.updateMatrix();
      mesh.setMatrixAt(i, DUMMY_OBJ.matrix);
      TMP_COLOR.setRGB(2.9, 0.20, 0.22);
      mesh.setColorAt(i, TMP_COLOR);
    }
    mesh.instanceMatrix.needsUpdate = true;
    mesh.instanceColor.needsUpdate = true;
    return mesh;
  };

  const staticBeaconMesh = buildBeaconMesh(staticBeacons);
  const flankBeaconMesh = buildBeaconMesh(flankBeacons);
  group.add(staticBeaconMesh, flankBeaconMesh);

  const flankBaseMats = new Float32Array(flankTowers.length * 16);
  for (let i = 0; i < flankTowers.length; i++) {
    const it = flankTowers[i];
    DUMMY_OBJ.position.set(it.x, it.y, 0);
    DUMMY_OBJ.rotation.set(0, 0, 0);
    DUMMY_OBJ.scale.set(it.sx, it.sy, it.sz);
    DUMMY_OBJ.updateMatrix();
    flankBaseMats.set(DUMMY_OBJ.matrix.elements, i * 16);
  }

  function update(t, dist, camX, camZ) {
    distantMat.uniforms.uTime.value = t;
    group.position.set(camX * 0.18, 0, camZ * 0.25);

    const fDist = dist * 0.20;
    const fArr = flankMesh.instanceMatrix.array;
    for (let i = 0; i < flankTowers.length; i++) {
      const z = wrapZ(flankTowers[i].z, fDist, flankLoopLen, flankHalf);
      const off = i * 16;
      for (let k = 0; k < 16; k++) fArr[off + k] = flankBaseMats[off + k];
      fArr[off + 14] = z;
    }
    flankMesh.instanceMatrix.needsUpdate = true;

    if (flankBeacons.length > 0) {
      const fbArr = flankBeaconMesh.instanceMatrix.array;
      const fbCol = flankBeaconMesh.instanceColor.array;
      for (let i = 0; i < flankBeacons.length; i++) {
        const b = flankBeacons[i];
        fbArr[i * 16 + 14] = wrapZ(b.z, fDist, flankLoopLen, flankHalf);
        const p = 0.5 + 0.5 * Math.sin(t * b.freq + b.phase);
        const amp = 1.15 + 2.25 * (p * p * p);
        fbCol[i * 3] = amp;
        fbCol[i * 3 + 1] = amp * 0.08;
        fbCol[i * 3 + 2] = amp * 0.09;
      }
      flankBeaconMesh.instanceMatrix.needsUpdate = true;
      flankBeaconMesh.instanceColor.needsUpdate = true;
    }

    if (staticBeacons.length > 0) {
      const sbCol = staticBeaconMesh.instanceColor.array;
      for (let i = 0; i < staticBeacons.length; i++) {
        const b = staticBeacons[i];
        const p = 0.5 + 0.5 * Math.sin(t * b.freq + b.phase);
        const amp = 1.25 + 2.35 * (p * p * p);
        sbCol[i * 3] = amp;
        sbCol[i * 3 + 1] = amp * 0.08;
        sbCol[i * 3 + 2] = amp * 0.09;
      }
      staticBeaconMesh.instanceColor.needsUpdate = true;
    }
  }

  return { group, update };
}

// ============================================================================
// 9. CLEAN LOWER URBAN GROUND PLANE & STREET-LEVEL METROPOLITAN GLOW
// ============================================================================

function buildLowerUrbanCity(maxAniso) {
  const rng = mulberry32(8677);
  const group = new THREE.Group();

  const size = 1024;
  const diffC = document.createElement('canvas');
  diffC.width = size; diffC.height = size;
  const dCtx = diffC.getContext('2d');

  const emisC = document.createElement('canvas');
  emisC.width = size; emisC.height = size;
  const eCtx = emisC.getContext('2d');

  const roughC = document.createElement('canvas');
  roughC.width = size; roughC.height = size;
  const rCtx = roughC.getContext('2d');

  // Dark rain-soaked Jakarta city blocks
  dCtx.fillStyle = '#070b13';
  dCtx.fillRect(0, 0, size, size);
  eCtx.fillStyle = '#000000';
  eCtx.fillRect(0, 0, size, size);
  rCtx.fillStyle = '#a8a8a8';
  rCtx.fillRect(0, 0, size, size);

  // Urban concrete block pads & sidewalks
  dCtx.fillStyle = '#0c121e';
  dCtx.fillRect(140, 140, 340, 340);
  dCtx.fillRect(620, 140, 340, 340);
  dCtx.fillRect(140, 620, 340, 340);
  dCtx.fillRect(620, 620, 340, 340);

  // Rain-slick lower arterial avenues
  const drawRoad = (x, y, w, h) => {
    dCtx.fillStyle = '#05080f';
    dCtx.fillRect(x, y, w, h);
    rCtx.fillStyle = '#2a2a2a';
    rCtx.fillRect(x, y, w, h);
  };
  drawRoad(0, 0, 130, size);
  drawRoad(490, 0, 120, size);
  drawRoad(0, 0, size, 130);
  drawRoad(0, 490, size, 120);

  // Subtle dashed lane markings & zebra crosswalks
  dCtx.fillStyle = 'rgba(160, 174, 198, 0.30)';
  for (let y = 150; y < size; y += 44) {
    if (y > 475 && y < 625) continue;
    dCtx.fillRect(63, y, 4, 22);
    dCtx.fillRect(548, y, 4, 22);
  }
  for (let x = 150; x < size; x += 44) {
    if (x > 475 && x < 625) continue;
    dCtx.fillRect(x, 63, 22, 4);
    dCtx.fillRect(x, 548, 22, 4);
  }
  dCtx.fillStyle = 'rgba(182, 194, 214, 0.28)';
  for (let s = 14; s < 114; s += 16) {
    dCtx.fillRect(s, 132, 8, 18);
    dCtx.fillRect(s + 490, 132, 8, 18);
    dCtx.fillRect(132, s, 18, 8);
    dCtx.fillRect(132, s + 490, 18, 8);
  }

  // Wet puddle specular patches in roughnessMap
  for (let i = 0; i < 65; i++) {
    const px = rng() * size;
    const py = rng() * size;
    const pr = 18 + rng() * 52;
    const rg = rCtx.createRadialGradient(px, py, 2, px, py, pr);
    rg.addColorStop(0.0, 'rgba(18, 18, 18, 0.85)');
    rg.addColorStop(1.0, 'rgba(18, 18, 18, 0.0)');
    rCtx.fillStyle = rg;
    rCtx.beginPath();
    rCtx.arc(px, py, pr, 0, Math.PI * 2);
    rCtx.fill();
  }

  // Subtle realistic warm-sodium & muted warm-white lower streetlamp spill pools (NO garish cyan!)
  const poolCoords = [
    [65, 65, true], [550, 65, true], [65, 550, true], [550, 550, true],
    [65, 310, true], [550, 310, false], [310, 65, true], [790, 65, false],
    [310, 550, false], [790, 550, true], [65, 810, true], [550, 810, true],
  ];
  for (const [px, py, warm] of poolCoords) {
    const rad = 108;
    const g = eCtx.createRadialGradient(px, py, 6, px, py, rad);
    if (warm) {
      g.addColorStop(0.0, 'rgba(235, 158, 72, 0.34)');
      g.addColorStop(0.45, 'rgba(165, 98, 40, 0.12)');
      g.addColorStop(1.0, 'rgba(0, 0, 0, 0.0)');
    } else {
      g.addColorStop(0.0, 'rgba(188, 206, 228, 0.24)');
      g.addColorStop(0.45, 'rgba(92, 118, 148, 0.10)');
      g.addColorStop(1.0, 'rgba(0, 0, 0, 0.0)');
    }
    eCtx.fillStyle = g;
    eCtx.beginPath();
    eCtx.arc(px, py, rad, 0, Math.PI * 2);
    eCtx.fill();
  }

  // Subtle muted warm sidewalk lobby glow borders
  eCtx.strokeStyle = 'rgba(225, 175, 112, 0.15)';
  eCtx.lineWidth = 6;
  eCtx.strokeRect(143, 143, 334, 334);
  eCtx.strokeRect(623, 623, 334, 334);
  eCtx.strokeStyle = 'rgba(168, 194, 224, 0.11)';
  eCtx.strokeRect(623, 143, 334, 334);
  eCtx.strokeRect(143, 623, 334, 334);

  const TILE_WORLD_SIZE = 60.0; // divides LOOP_LEN = 240.0 cleanly (4x)
  const PLANE_SIZE = 440.0;
  const repeat = PLANE_SIZE / TILE_WORLD_SIZE;

  const mkTex = (c, isColor) => {
    const t = new THREE.CanvasTexture(c);
    t.wrapS = THREE.RepeatWrapping;
    t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repeat, repeat);
    t.anisotropy = Math.min(16, maxAniso);
    if (isColor) t.colorSpace = THREE.SRGBColorSpace;
    t.needsUpdate = true;
    return t;
  };

  const groundDiff = mkTex(diffC, true);
  const groundEmis = mkTex(emisC, true);
  const groundRough = mkTex(roughC, false);

  const groundMat = new THREE.MeshStandardMaterial({
    map: groundDiff,
    emissive: new THREE.Color(0xffffff),
    emissiveMap: groundEmis,
    emissiveIntensity: 0.68,
    roughnessMap: groundRough,
    roughness: 1.0,
    metalness: 0.24,
    envMapIntensity: 0.72,
    fog: true,
  });

  const groundGeo = new THREE.PlaneGeometry(PLANE_SIZE, PLANE_SIZE);
  groundGeo.rotateX(-Math.PI / 2);
  const groundMesh = new THREE.Mesh(groundGeo, groundMat);
  groundMesh.position.set(0, LOWER_GROUND_Y, 0);
  group.add(groundMesh);

  // --- Subtle Warm-Amber Lower Streetlamp Chains aligned cleanly with boulevards & clearing slip-road ---
  const lampAvenuesX = [-144.0, -103.5, -61.5, -21.5, 26.2, 65.5, 107.5, 147.0];
  const lampPoles = [];
  const lampBulbs = [];
  const LAMP_SPACING = 24.0;

  for (const ax of lampAvenuesX) {
    for (let z0 = 6.0; z0 < LOOP_LEN; z0 += LAMP_SPACING) {
      const jitterZ = (rng() - 0.5) * 0.7;
      const zWrap = (z0 + jitterZ + LOOP_LEN) % LOOP_LEN;
      lampPoles.push({
        x: ax,
        y: LOWER_GROUND_Y + 3.0,
        z0: zWrap,
        sx: 0.15,
        sy: 6.0,
        sz: 0.15,
      });
      const warmShift = 0.88 + rng() * 0.24;
      lampBulbs.push({
        x: ax + (ax < 0 ? 0.52 : -0.52),
        y: LOWER_GROUND_Y + 6.08,
        z0: zWrap,
        sx: 0.48,
        sy: 0.20,
        sz: 0.30,
        color: [2.42 * warmShift, 1.46 * warmShift, 0.56 * warmShift],
      });
    }
  }

  // Cross-street lower streetlamps along the 60 m superblock cross-streets (Z = 0, 60, 120, 180)
  for (let cz = 0.0; cz < LOOP_LEN; cz += 60.0) {
    for (let x = -148; x <= 148; x += 24) {
      if (x > -20.0 && x < 26.0) continue; // clear viaduct piers & slip-road
      lampPoles.push({ x, y: LOWER_GROUND_Y + 2.9, z0: cz, sx: 0.14, sy: 5.8, sz: 0.14 });
      lampBulbs.push({
        x, y: LOWER_GROUND_Y + 5.88, z0: cz,
        sx: 0.44, sy: 0.18, sz: 0.28,
        color: [2.25, 1.38, 0.55],
      });
    }
  }

  const poleMat = new THREE.MeshStandardMaterial({
    color: 0x161e2b,
    roughness: 0.72,
    metalness: 0.48,
    fog: true,
  });
  const bulbMat = new THREE.MeshBasicMaterial({
    color: 0xffffff,
    toneMapped: false,
    fog: true,
  });

  const unitBox = new THREE.BoxGeometry(1, 1, 1);
  const poleLayer = createScrollingInstancedLayer(unitBox, poleMat, lampPoles);
  const bulbLayer = createScrollingInstancedLayer(unitBox, bulbMat, lampBulbs, { useColor: true });
  group.add(poleLayer.mesh, bulbLayer.mesh);

  // --- Lower Arterial Micro-Traffic Light Pairs (aligned beneath/beside viaduct, clearing slip-road) ---
  const lowerCarLights = [];
  const arterialLanes = [
    { x: -17.4, dir: +1, speedMul: 0.68 },
    { x: -20.2, dir: -1, speedMul: 1.30 },
    { x:  25.4, dir: -1, speedMul: 1.26 },
    { x:  28.0, dir: +1, speedMul: 0.72 },
    { x: -60.2, dir: -1, speedMul: 1.24 },
    { x: -62.8, dir: +1, speedMul: 0.74 },
    { x:  64.2, dir: +1, speedMul: 0.75 },
    { x:  66.8, dir: -1, speedMul: 1.25 },
  ];
  for (const lane of arterialLanes) {
    for (let k = 0; k < 5; k++) {
      const z0 = (k / 5) * LOOP_LEN + rng() * 34;
      const isTail = lane.dir > 0;
      const col = isTail ? [2.95, 0.24, 0.20] : [2.68, 2.38, 1.92];
      lowerCarLights.push({
        x: lane.x - 0.52, y: LOWER_GROUND_Y + 0.70, z0,
        sx: 0.28, sy: 0.18, sz: 0.58, color: col, speedMul: lane.speedMul,
      });
      lowerCarLights.push({
        x: lane.x + 0.52, y: LOWER_GROUND_Y + 0.70, z0,
        sx: 0.28, sy: 0.18, sz: 0.58, color: col, speedMul: lane.speedMul,
      });
    }
  }

  const lowerTrafficMesh = new THREE.InstancedMesh(unitBox, bulbMat, lowerCarLights.length);
  lowerTrafficMesh.frustumCulled = false;
  for (let i = 0; i < lowerCarLights.length; i++) {
    const it = lowerCarLights[i];
    DUMMY_OBJ.position.set(it.x, it.y, it.z0);
    DUMMY_OBJ.rotation.set(0, 0, 0);
    DUMMY_OBJ.scale.set(it.sx, it.sy, it.sz);
    DUMMY_OBJ.updateMatrix();
    lowerTrafficMesh.setMatrixAt(i, DUMMY_OBJ.matrix);
    TMP_COLOR.setRGB(it.color[0], it.color[1], it.color[2]);
    lowerTrafficMesh.setColorAt(i, TMP_COLOR);
  }
  lowerTrafficMesh.instanceMatrix.needsUpdate = true;
  lowerTrafficMesh.instanceColor.needsUpdate = true;
  group.add(lowerTrafficMesh);

  function update(dist) {
    const uvShift = ((dist / TILE_WORLD_SIZE) % 1.0 + 1.0) % 1.0;
    groundDiff.offset.y = uvShift;
    groundEmis.offset.y = uvShift;
    groundRough.offset.y = uvShift;

    poleLayer.update(dist);
    bulbLayer.update(dist);

    const arr = lowerTrafficMesh.instanceMatrix.array;
    for (let i = 0; i < lowerCarLights.length; i++) {
      const it = lowerCarLights[i];
      arr[i * 16 + 14] = wrapZ(it.z0, dist * it.speedMul, LOOP_LEN, WRAP_FRONT);
    }
    lowerTrafficMesh.instanceMatrix.needsUpdate = true;
  }

  return { group, update };
}

// ============================================================================
// 10. MAIN EXPORT: buildCity(scene, renderer)
// ============================================================================

export function buildCity(scene, renderer) {
  const maxAniso = renderer?.capabilities?.getMaxAnisotropy?.() || 16;

  // 1. Studio-Grade Rainy-Night Highway PMREM Environment Map (sculpts hero GR86!)
  const envMap = buildNightCityEnvMap(renderer);
  scene.environment = envMap;

  // 2. Moody Stormy Rainy-Night Sky Dome (radius = 290 m)
  const skyDome = buildSkyDome();
  scene.add(skyDome);

  // 3. Three Photorealistic Micro-Scale Architectural Facade Materials
  const facade0 = createFacadeMaterial(0, maxAniso); // SCBD Glass Curtain-Wall Corporate Tower
  const facade1 = createFacadeMaterial(1, maxAniso); // Ribbed Concrete/Granite High-Rise
  const facade2 = createFacadeMaterial(2, maxAniso); // Metropolitan Luxury Hotel/Residence Tower
  const facadeMats = [facade0.mat, facade1.mat, facade2.mat];

  // Shared architectural structural & accent materials with matching rain-mist dissolution
  const darkMetalMat = new THREE.MeshStandardMaterial({
    color: 0x0f1520,
    roughness: 0.70,
    metalness: 0.42,
    envMapIntensity: 0.48,
  });
  applyRainMistFog(darkMetalMat, 'city-darkmetal-rainmist-v2');

  const spireMat = new THREE.MeshStandardMaterial({
    color: 0x1b2434,
    roughness: 0.56,
    metalness: 0.68,
  });
  applyRainMistFog(spireMat, 'city-spire-rainmist-v2');

  const foliageMat = new THREE.MeshStandardMaterial({
    color: 0x0b1615,
    roughness: 0.86,
    metalness: 0.05,
    envMapIntensity: 0.35,
  });
  applyRainMistFog(foliageMat, 'city-foliage-rainmist-v2');

  // Understated architectural rooftop accents (warm-white / cool-white / subtle amber, hdr 1.35..2.05)
  const crownGlowMat = new THREE.MeshBasicMaterial({
    color: 0xffffff,
    toneMapped: false,
    fog: true,
  });

  // Subtle street-level podium lobby / plaza illumination
  const lobbyGlowMat = new THREE.MeshBasicMaterial({
    color: 0xffffff,
    toneMapped: true,
    fog: true,
  });

  // Delicate pulsing red aviation obstruction beacons (hdr 2.9..4.0 on peak)
  const beaconMat = new THREE.MeshBasicMaterial({
    color: 0xffffff,
    toneMapped: false,
    fog: true,
  });

  // Reusable architectural unit geometries
  const unitBoxGeo = new THREE.BoxGeometry(1, 1, 1);
  const slantedCrownGeo = createSlantedCrownGeometry();
  const octagonGeo = createChamferedOctagonGeometry();
  const spireGeo = new THREE.CylinderGeometry(0.03, 0.19, 1.0, 6, 1);
  const beaconGeo = new THREE.SphereGeometry(0.34, 8, 6);
  const treeCanopyGeo = new THREE.DodecahedronGeometry(0.5, 1);

  // 4. Deterministic Generation of Stepped Metropolitan Skyline with Real Open Sky Gaps
  const rng = mulberry32(8601);

  const boxStyleBuckets = [[], [], []];
  const slantedItems = [];
  const octagonItems = [];
  const darkStructItems = [];
  const spireItems = [];
  const crownTrimItems = [];
  const lobbyItems = [];
  const beaconItems = [];
  const treeCanopyItems = [];
  const fasciaHosts = [];

  // Understated architectural rooftop accent palette (converted accurately from sRGB hex -> linear)
  const archAccentPalette = [
    new THREE.Color('#ffe2b8'), // soft warm-white architectural uplight
    new THREE.Color('#cfe2ff'), // cool architectural white
    new THREE.Color('#f5c07a'), // subtle amber parapet uplight
  ].map((c) => [c.r, c.g, c.b]);

  // Helper: populate an open urban plaza lot (breathes sky open along the highway corridor!)
  const addOpenPlazaLot = (x, z0, lotW, lotD) => {
    // Low raised granite planter / plaza plinth
    darkStructItems.push({
      x,
      y: LOWER_GROUND_Y + 0.35,
      z0,
      sx: lotW * 0.92,
      sy: 0.70,
      sz: lotD * 0.92,
    });

    // Subtle rain-wet tropical/urban street tree canopies
    const treeCount = 3 + Math.floor(rng() * 3);
    for (let k = 0; k < treeCount; k++) {
      const tx = x + (rng() - 0.5) * (lotW * 0.68);
      const tz = (z0 + (rng() - 0.5) * (lotD * 0.68) + LOOP_LEN) % LOOP_LEN;
      const rad = 2.6 + rng() * 2.2;
      const trunkH = 3.2 + rng() * 1.8;
      darkStructItems.push({
        x: tx,
        y: LOWER_GROUND_Y + trunkH * 0.5,
        z0: tz,
        sx: 0.32,
        sy: trunkH,
        sz: 0.32,
      });
      treeCanopyItems.push({
        x: tx,
        y: LOWER_GROUND_Y + trunkH + rad * 0.42,
        z0: tz,
        sx: rad * 1.12,
        sy: rad * 0.78,
        sz: rad * 1.08,
      });
    }

    // Warm plaza pedestrian bollard lights below viaduct
    for (let b = 0; b < 3; b++) {
      const bx = x + (rng() - 0.5) * (lotW * 0.70);
      const bz = (z0 + (rng() - 0.5) * (lotD * 0.70) + LOOP_LEN) % LOOP_LEN;
      lobbyItems.push({
        x: bx,
        y: LOWER_GROUND_Y + 2.2,
        z0: bz,
        sx: 0.32,
        sy: 0.24,
        sz: 0.32,
        color: [0.95, 0.70, 0.40],
      });
    }
  };

  // Helper: low 14-26m commercial podium / parking deck (opens wide moody sky above!)
  const addLowPodiumLot = (side, x, z0, w, d, h) => {
    const styleIdx = rng() < 0.65 ? 1 : 0;
    const uvOff = rng();
    const diffTone = 0.80 + rng() * 0.16;
    const diffCol = [diffTone * 0.96, diffTone, diffTone * 1.02];

    boxStyleBuckets[styleIdx].push({
      x,
      y: LOWER_GROUND_Y + h * 0.5,
      z0,
      sx: w,
      sy: h,
      sz: d,
      color: diffCol,
      uvScale: [w / 15.0, h / 32.0, d / 15.0, uvOff],
      emissiveTint: [0.76, 0.74, 0.70],
    });

    // Dark parapet & rooftop HVAC units
    darkStructItems.push({
      x,
      y: LOWER_GROUND_Y + h + 0.45,
      z0,
      sx: w + 0.30,
      sy: 0.90,
      sz: d + 0.30,
    });
    darkStructItems.push({
      x: x + (rng() - 0.5) * w * 0.24,
      y: LOWER_GROUND_Y + h + 1.8,
      z0,
      sx: w * 0.34,
      sy: 2.0,
      sz: d * 0.34,
    });

    // Subtle warm ground-floor lobby strip facing corridor
    const innerFaceX = x + (side < 0 ? (w * 0.5 + 0.08) : -(w * 0.5 + 0.08));
    if (rng() < 0.75) {
      lobbyItems.push({
        x: innerFaceX,
        y: LOWER_GROUND_Y + 2.3,
        z0,
        sx: 0.16,
        sy: 3.0,
        sz: d * 0.78,
        color: rng() < 0.68 ? [0.92, 0.72, 0.48] : [0.80, 0.88, 0.96],
      });
    }

    // Eligible host for ultra-subtle distant podium corporate architectural fascia (|X| >= 28 m)
    const innerEdgeX = x + (side < 0 ? w * 0.5 : -w * 0.5);
    if (Math.abs(innerEdgeX) >= 28.0 && Math.abs(innerEdgeX) <= 44.0 && h >= 19.0) {
      fasciaHosts.push({
        side,
        innerEdgeX,
        z0,
        maxW: clamp(d * 0.78, 7.2, 9.6),
        mountY: LOWER_GROUND_Y + h - 4.4,
      });
    }
  };

  // Helper: articulated mid-rise (32-62m) or sculpted supertall landmark (85-155m)
  const addSkyscraper = (side, tier, colIdx, x, z0, baseW, baseD, totalH, isSupertall) => {
    const styleRoll = rng();
    const styleIdx = isSupertall
      ? (styleRoll < 0.64 ? 0 : (styleRoll < 0.88 ? 1 : 2))
      : (styleRoll < 0.44 ? 0 : (styleRoll < 0.74 ? 1 : 2));

    const isOctagon = (styleIdx === 0 && isSupertall && rng() < 0.24);
    const hasSlantedCrown = (!isOctagon && totalH > 68 && rng() < 0.30);
    const hasSetback = (!isOctagon && !hasSlantedCrown && (isSupertall || rng() < 0.68));

    const diffTone = 0.82 + rng() * 0.22;
    const diffCol = [diffTone * (0.95 + rng() * 0.08), diffTone, diffTone * (0.97 + rng() * 0.08)];
    const emisBright = 0.74 + rng() * 0.34;
    const warmBias = styleIdx === 2 ? 1.05 : (rng() < 0.42 ? 1.04 : 0.96);
    const emissiveTint = [
      emisBright * warmBias,
      emisBright * 0.99,
      emisBright * (2.0 - warmBias),
    ];
    const uvOff = rng();

    // 1. Commercial Base Podium (strict clearance enforced)
    const podiumH = clamp(14 + rng() * 9, 13, totalH * 0.36);
    const podW = baseW * 1.08;
    const podD = baseD * 1.07;
    const minClear = side < 0 ? 25.5 : 29.5;
    let podX = x;
    if (side < 0 && podX + podW * 0.5 > -minClear) podX = -minClear - podW * 0.5;
    if (side > 0 && podX - podW * 0.5 < minClear) podX = minClear + podW * 0.5;

    boxStyleBuckets[styleIdx === 0 ? 1 : styleIdx].push({
      x: podX,
      y: LOWER_GROUND_Y + podiumH * 0.5,
      z0,
      sx: podW,
      sy: podiumH,
      sz: podD,
      color: [diffCol[0] * 0.84, diffCol[1] * 0.84, diffCol[2] * 0.88],
      uvScale: [podW / 15.0, podiumH / 32.0, podD / 15.0, fract(uvOff + 0.19)],
      emissiveTint: [emissiveTint[0] * 0.86, emissiveTint[1] * 0.86, emissiveTint[2] * 0.86],
    });

    // Dark podium parapet cornice
    darkStructItems.push({
      x: podX,
      y: LOWER_GROUND_Y + podiumH + 0.35,
      z0,
      sx: podW + 0.32,
      sy: 0.70,
      sz: podD + 0.32,
    });

    // Subtle warm lobby illumination at base of Tier 1/2 towers
    if (tier <= 2 && rng() < 0.72) {
      const innerFaceX = podX + (side < 0 ? (podW * 0.5 + 0.08) : -(podW * 0.5 + 0.08));
      lobbyItems.push({
        x: innerFaceX,
        y: LOWER_GROUND_Y + 2.3,
        z0,
        sx: 0.16,
        sy: 3.1,
        sz: podD * 0.76,
        color: rng() < 0.70 ? [0.92, 0.74, 0.50] : [0.80, 0.88, 0.96],
      });
    }

    // Register distant podium fascia candidates (strictly |X| >= 28 m)
    const podInnerEdgeX = podX + (side < 0 ? podW * 0.5 : -podW * 0.5);
    if (colIdx <= 1 && Math.abs(podInnerEdgeX) >= 28.0 && Math.abs(podInnerEdgeX) <= 44.0 && podiumH >= 18.0) {
      fasciaHosts.push({
        side,
        innerEdgeX: podInnerEdgeX,
        z0,
        maxW: clamp(podD * 0.76, 7.2, 9.6),
        mountY: LOWER_GROUND_Y + podiumH - 4.0,
      });
    }

    // 2. Main Tower Shaft (micro-scale uvScale = [w / 15.0, h / 32.0, d / 15.0, off])
    const mainH = hasSetback
      ? (totalH - podiumH) * (0.58 + rng() * 0.14)
      : hasSlantedCrown
      ? (totalH - podiumH) * 0.74
      : (totalH - podiumH);
    const shaftY0 = LOWER_GROUND_Y + podiumH;

    if (isOctagon) {
      const diam = Math.min(baseW, baseD) * 1.04;
      octagonItems.push({
        x,
        y: shaftY0 + mainH * 0.5,
        z0,
        sx: diam,
        sy: mainH,
        sz: diam,
        color: diffCol,
        uvScale: [(diam * 3.14) / 15.0, mainH / 32.0, (diam * 3.14) / 15.0, uvOff],
        emissiveTint,
      });
    } else {
      boxStyleBuckets[styleIdx].push({
        x,
        y: shaftY0 + mainH * 0.5,
        z0,
        sx: baseW,
        sy: mainH,
        sz: baseD,
        color: diffCol,
        uvScale: [baseW / 15.0, mainH / 32.0, baseD / 15.0, uvOff],
        emissiveTint,
      });
    }

    // 3. Sculpted Tapered Setbacks OR Slanted Diagonal Glass Crown
    let topY = shaftY0 + mainH;
    let topW = isOctagon ? Math.min(baseW, baseD) * 0.82 : baseW;
    let topD = isOctagon ? Math.min(baseW, baseD) * 0.82 : baseD;
    let topX = x;
    let topZ0 = z0;

    if (hasSlantedCrown) {
      const crH = Math.max(14, totalH - podiumH - mainH);
      const crW = baseW * 0.94;
      const crD = baseD * 0.94;
      const rotY = side < 0 ? (rng() < 0.65 ? 0 : Math.PI * 0.5) : (rng() < 0.65 ? Math.PI : -Math.PI * 0.5);
      slantedItems.push({
        x,
        y: topY + crH * 0.5,
        z0,
        sx: crW,
        sy: crH,
        sz: crD,
        rotY,
        color: diffCol,
        uvScale: [crW / 15.0, crH / 32.0, crD / 15.0, fract(uvOff + 0.41)],
        emissiveTint,
      });
      topY += crH;
      topW = crW;
      topD = crD;
    } else if (hasSetback) {
      const remH = Math.max(10, totalH - podiumH - mainH);
      const multiTier = isSupertall && totalH > 102 && rng() < 0.68;
      const cr1H = multiTier ? remH * 0.58 : remH;
      const scale1 = 0.68 + rng() * 0.14;
      const cr1W = baseW * scale1;
      const cr1D = baseD * scale1;
      const offX = (rng() - 0.5) * (baseW - cr1W) * 0.36;
      const offZ = (rng() - 0.5) * (baseD - cr1D) * 0.36;
      topX = x + offX;
      topZ0 = (z0 + offZ + LOOP_LEN) % LOOP_LEN;

      boxStyleBuckets[styleIdx].push({
        x: topX,
        y: topY + cr1H * 0.5,
        z0: topZ0,
        sx: cr1W,
        sy: cr1H,
        sz: cr1D,
        color: diffCol,
        uvScale: [cr1W / 15.0, cr1H / 32.0, cr1D / 15.0, fract(uvOff + 0.53)],
        emissiveTint,
      });
      topY += cr1H;
      topW = cr1W;
      topD = cr1D;

      if (multiTier) {
        const cr2H = remH - cr1H;
        const cr2W = cr1W * (0.64 + rng() * 0.12);
        const cr2D = cr1D * (0.64 + rng() * 0.12);
        boxStyleBuckets[styleIdx].push({
          x: topX,
          y: topY + cr2H * 0.5,
          z0: topZ0,
          sx: cr2W,
          sy: cr2H,
          sz: cr2D,
          color: diffCol,
          uvScale: [cr2W / 15.0, cr2H / 32.0, cr2D / 15.0, fract(uvOff + 0.77)],
          emissiveTint,
        });
        topY += cr2H;
        topW = cr2W;
        topD = cr2D;
      }
    }

    // 4. Rooftop HVAC Penthouse, Parapet & Helipad Edge Markers (rich aerial drone detail!)
    if (!hasSlantedCrown && rng() < 0.88) {
      const phH = 2.4 + rng() * 3.8;
      const phW = topW * (0.38 + rng() * 0.22);
      const phD = topD * (0.38 + rng() * 0.22);
      darkStructItems.push({
        x: topX,
        y: topY + phH * 0.5,
        z0: topZ0,
        sx: phW,
        sy: phH,
        sz: phD,
      });

      // Subtle rooftop helipad perimeter marker pips on select flat supertall landmarks
      if (isSupertall && !isOctagon && topW > 6.5 && topD > 6.5 && rng() < 0.36) {
        const padHalf = Math.min(topW, topD) * 0.34;
        const padY = topY + 0.35;
        const corners = [
          [-padHalf, -padHalf],
          [ padHalf, -padHalf],
          [-padHalf,  padHalf],
          [ padHalf,  padHalf],
        ];
        for (const [cxOff, czOff] of corners) {
          crownTrimItems.push({
            x: topX + cxOff,
            y: padY,
            z0: (topZ0 + czOff + LOOP_LEN) % LOOP_LEN,
            sx: 0.28,
            sy: 0.18,
            sz: 0.28,
            color: [0.95 * 1.45, 0.74 * 1.45, 0.38 * 1.45],
          });
        }
      }
    }

    // 5. Understated Architectural Rooftop Accents ONLY (~28% of landmark towers, ZERO vertical neon strips!)
    if (totalH > 62 && rng() < 0.28) {
      const baseRgb = archAccentPalette[Math.floor(rng() * archAccentPalette.length)];
      const hdr = 1.35 + rng() * 0.70; // elegant 1.35..2.05 architectural uplight (zero garish bloom!)
      const bandY = hasSlantedCrown ? (shaftY0 + mainH + 0.18) : (topY - 0.42);
      const bandW = hasSlantedCrown ? baseW + 0.18 : topW + 0.18;
      const bandD = hasSlantedCrown ? baseD + 0.18 : topD + 0.18;
      crownTrimItems.push({
        x: hasSlantedCrown ? x : topX,
        y: bandY,
        z0: hasSlantedCrown ? z0 : topZ0,
        sx: bandW,
        sy: 0.32,
        sz: bandD,
        color: [baseRgb[0] * hdr, baseRgb[1] * hdr, baseRgb[2] * hdr],
      });
    }

    // 6. Communication Spires & Twin Masts on Tall Landmark Towers
    let pinnacleY = topY;
    const hasSpire = (isSupertall && totalH > 88 && rng() < 0.56);
    if (hasSpire) {
      const spH = 12 + rng() * 22;
      spireItems.push({
        x: topX,
        y: topY + spH * 0.5,
        z0: topZ0,
        sx: 1.0,
        sy: spH,
        sz: 1.0,
      });
      pinnacleY = topY + spH;

      // Twin communication mast on iconic supertall peaks
      if (totalH > 108 && rng() < 0.52) {
        spireItems.push({
          x: topX + topW * 0.22,
          y: topY + spH * 0.38,
          z0: topZ0,
          sx: 0.74,
          sy: spH * 0.76,
          sz: 0.74,
        });
      }
    }

    // 7. Delicate Pulsing Red Aviation Obstruction Beacons on Tall Spires & Rooftop Penthouses
    if (totalH > 68.0) {
      beaconItems.push({
        x: topX,
        y: pinnacleY + 0.48,
        z0: topZ0,
        sx: 1.0,
        sy: 1.0,
        sz: 1.0,
        color: [3.4, 0.22, 0.24],
        pulseFreq: 2.2 + rng() * 1.4,
        pulsePhase: rng() * Math.PI * 2,
        peakAmp: 2.9 + rng() * 1.1, // 2.9..4.0 HDR pinpoint night halation
      });

      if (totalH > 106.0 && !hasSlantedCrown && !isOctagon) {
        beaconItems.push({
          x: topX + (side < 0 ? topW * 0.42 : -topW * 0.42),
          y: topY + 0.55,
          z0: (topZ0 + topD * 0.42) % LOOP_LEN,
          sx: 0.84,
          sy: 0.84,
          sz: 0.84,
          color: [3.1, 0.20, 0.22],
          pulseFreq: 2.2 + rng() * 1.4,
          pulsePhase: rng() * Math.PI * 2,
          peakAmp: 2.9 + rng() * 0.9,
        });
      }
    }
  };

  // --- Stepped Metropolitan Skyline Columns (Generous Highway Setbacks & Wide Boulevards) ---
  // Left side (-X): inner edge <= -25.5 m (starting at cx = -32.5 m out to -155 m)
  const leftCols = [
    { cx: -32.5,  tier: 1, wMin: 9.4,  wMax: 11.4 },
    { cx: -48.5,  tier: 1, wMin: 9.8,  wMax: 12.2 },
    // Wide Boulevard L1 at X = -61.5
    { cx: -73.0,  tier: 2, wMin: 10.6, wMax: 13.2 },
    { cx: -90.0,  tier: 2, wMin: 10.8, wMax: 13.4 },
    // Wide Boulevard L2 at X = -103.5
    { cx: -116.0, tier: 2, wMin: 10.8, wMax: 13.6 },
    { cx: -134.5, tier: 3, wMin: 11.0, wMax: 13.8 },
    { cx: -153.5, tier: 3, wMin: 10.4, wMax: 12.8 },
  ];

  // Right side (+X): inner edge >= +29.5 m (clears slip-road cleanly, starting at cx = +36.5 m out to +158 m)
  const rightCols = [
    { cx:  36.5,  tier: 1, wMin: 9.4,  wMax: 11.4 },
    { cx:  52.5,  tier: 1, wMin: 9.8,  wMax: 12.2 },
    // Wide Boulevard R1 at X = +65.5
    { cx:  77.0,  tier: 2, wMin: 10.6, wMax: 13.2 },
    { cx:  94.0,  tier: 2, wMin: 10.8, wMax: 13.4 },
    // Wide Boulevard R2 at X = +107.5
    { cx: 120.0,  tier: 2, wMin: 10.8, wMax: 13.6 },
    { cx: 138.5,  tier: 3, wMin: 11.0, wMax: 13.8 },
    { cx: 156.5,  tier: 3, wMin: 10.4, wMax: 12.8 },
  ];

  // 4 superblocks of 60 m along Z (cross-streets at Z = 0, 60, 120, 180) x 4 lots = 16 rows
  const blockLotZ = [11.2, 23.8, 36.2, 48.8];

  for (const [side, cols] of [[-1, leftCols], [1, rightCols]]) {
    const minEdge = side < 0 ? 25.5 : 29.5;
    for (let colIdx = 0; colIdx < cols.length; colIdx++) {
      const col = cols[colIdx];
      for (let blk = 0; blk < 4; blk++) {
        for (let lot = 0; lot < 4; lot++) {
          const w = lerp(col.wMin, col.wMax, rng());
          const d = lerp(8.8, 10.8, rng());
          const xJitter = (rng() - 0.5) * 1.1;
          const zJitter = (rng() - 0.5) * 0.8;
          let x = col.cx + xJitter;

          const halfPodW = w * 1.08 * 0.5;
          if (side < 0 && x + halfPodW > -minEdge) x = -minEdge - halfPodW - 0.15;
          if (side > 0 && x - halfPodW < minEdge) x = minEdge + halfPodW + 0.15;

          const z0 = (blk * 60.0 + blockLotZ[lot] + zJitter + LOOP_LEN) % LOOP_LEN;

          // Organic metropolitan massing: ~22% sky-opening plazas / low podiums, ~48% mid-rise, ~30% supertalls
          const clusterWave = 0.5 + 0.5 * Math.sin((z0 / LOOP_LEN) * Math.PI * 4.0 + colIdx * 0.85 + (side > 0 ? 1.55 : 0.0));
          const massRoll = rng();

          // Slightly higher open-gap rate on inner frontage (colIdx === 0) so the highway breathes open sky!
          const gapCutoff = colIdx === 0 ? 0.26 : 0.21;
          if (massRoll < gapCutoff) {
            if (massRoll < gapCutoff * 0.44) {
              addOpenPlazaLot(x, z0, w, d);
            } else {
              const lowH = lerp(14.0, 26.0, rng());
              addLowPodiumLot(side, x, z0, w, d, lowH);
            }
            continue;
          }

          // Sculpted supertall landmark clusters (85..155m) concentrated in natural CBD waves & Tier 1/2
          const supertallProb = col.tier === 1 ? 0.30 : (col.tier === 2 ? 0.36 : 0.18);
          const isSupertall = (rng() < supertallProb * (0.65 + 0.70 * clusterWave));

          if (isSupertall) {
            const totalH = clamp(lerp(85.0, 155.0, rng() * 0.70 + clusterWave * 0.30), 85.0, 155.0);
            addSkyscraper(side, col.tier, colIdx, x, z0, w, d, totalH, true);
          } else {
            const totalH = clamp(lerp(32.0, 62.0, rng() * 0.78 + clusterWave * 0.22), 32.0, 62.0);
            addSkyscraper(side, col.tier, colIdx, x, z0, w, d, totalH, false);
          }
        }
      }
    }
  }

  // Batched scrolling InstancedMesh layers
  const scrollingLayers = [
    createScrollingInstancedLayer(unitBoxGeo, facadeMats[0], boxStyleBuckets[0], { useUvScale: true, useColor: true }),
    createScrollingInstancedLayer(unitBoxGeo, facadeMats[1], boxStyleBuckets[1], { useUvScale: true, useColor: true }),
    createScrollingInstancedLayer(unitBoxGeo, facadeMats[2], boxStyleBuckets[2], { useUvScale: true, useColor: true }),
    createScrollingInstancedLayer(slantedCrownGeo, facadeMats[0], slantedItems, { useUvScale: true, useColor: true }),
    createScrollingInstancedLayer(octagonGeo, facadeMats[0], octagonItems, { useUvScale: true, useColor: true }),
    createScrollingInstancedLayer(unitBoxGeo, darkMetalMat, darkStructItems),
    createScrollingInstancedLayer(spireGeo, spireMat, spireItems),
    createScrollingInstancedLayer(unitBoxGeo, crownGlowMat, crownTrimItems, { useColor: true }),
    createScrollingInstancedLayer(unitBoxGeo, lobbyGlowMat, lobbyItems, { useColor: true }),
    createScrollingInstancedLayer(treeCanopyGeo, foliageMat, treeCanopyItems),
  ];

  const beaconLayer = createScrollingInstancedLayer(beaconGeo, beaconMat, beaconItems, { useColor: true });

  const cityGroup = new THREE.Group();
  for (const layer of scrollingLayers) cityGroup.add(layer.mesh);
  cityGroup.add(beaconLayer.mesh);
  scene.add(cityGroup);

  // 5. At Most 4 Ultra-Subtle Recessed Corporate Architectural Fascia Panels (|X| >= 28 m, ZERO neon bezels!)
  const fasciaTextures = [0, 1, 2, 3].map((v) => createArchitecturalFasciaTexture(v, maxAniso));
  const fasciaMaterials = fasciaTextures.map((tex, idx) => {
    const m = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      map: tex,
      emissive: new THREE.Color(0xffffff),
      emissiveMap: tex,
      emissiveIntensity: 0.72, // understated photorealistic architectural glow
      roughness: 0.22,
      metalness: 0.18,
      envMapIntensity: 0.75,
    });
    applyRainMistFog(m, `city-fascia-rainmist-v2-${idx}`);
    return m;
  });

  const fasciaRecessMat = new THREE.MeshStandardMaterial({
    color: 0x090e16,
    roughness: 0.60,
    metalness: 0.55,
  });
  applyRainMistFog(fasciaRecessMat, 'city-fasciarecess-rainmist-v2');

  const pickSparseHosts = (sideVal, wantCount) => {
    const cand = fasciaHosts
      .filter((h) => h.side === sideVal)
      .sort((a, b) => a.z0 - b.z0);
    if (cand.length <= wantCount) return cand;
    const picked = [];
    for (let i = 0; i < wantCount; i++) {
      const idx = Math.floor(((i + 0.35) * cand.length) / wantCount) % cand.length;
      picked.push(cand[idx]);
    }
    return picked;
  };

  // Strictly at most 4 subtle architectural corporate fascia panels total (2 left, 2 right)
  const chosenFasciaHosts = [
    ...pickSparseHosts(-1, 2),
    ...pickSparseHosts(1, 2),
  ].slice(0, 4);

  const fasciaEntries = [];
  const fasciaGroup = new THREE.Group();

  const buildFasciaUnit = (host, idx) => {
    const variant = idx % 4;
    const bw = clamp(host.maxW, 7.4, 9.6);
    const bh = bw * 0.46;
    const bx = host.innerEdgeX + (host.side < 0 ? 0.18 : -0.18);
    const by = host.mountY;

    const g = new THREE.Group();
    g.position.set(bx, by, host.z0);
    g.rotation.y = host.side < 0 ? Math.PI * 0.5 : -Math.PI * 0.5;

    // Clean recessed dark smoked-metal surround (NO glowing neon border strips!)
    const recess = new THREE.Mesh(new THREE.BoxGeometry(bw + 0.34, bh + 0.34, 0.22), fasciaRecessMat);
    recess.position.z = -0.12;
    g.add(recess);

    // Flush subtle dark-glass corporate architectural fascia
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(bw, bh), fasciaMaterials[variant]);
    panel.position.z = 0.01;
    g.add(panel);

    return g;
  };

  for (let i = 0; i < chosenFasciaHosts.length; i++) {
    const host = chosenFasciaHosts[i];
    const primary = buildFasciaUnit(host, i);
    const twin = buildFasciaUnit(host, i);
    twin.visible = false;
    fasciaGroup.add(primary, twin);
    fasciaEntries.push({
      z0: host.z0,
      primary,
      twin,
    });
  }
  scene.add(fasciaGroup);

  // 6. Clustered Distant CBD Horizon Skyline Ring (190 m .. 265 m, open stormy sky valleys)
  const distantHorizon = buildDistantHorizonSkyline();
  scene.add(distantHorizon.group);

  // 7. Clean Lower Urban Ground Plane & Street-Level Glow (Y = LOWER_GROUND_Y = -12.5 m)
  const lowerUrban = buildLowerUrbanCity(maxAniso);
  scene.add(lowerUrban.group);

  // ============================================================================
  // DETERMINISTIC PER-FRAME UPDATE: update(t, dist, camera)
  // ============================================================================

  function update(t, dist, camera) {
    const camX = camera?.position?.x ?? 0;
    const camZ = camera?.position?.z ?? 0;

    // 1. Stormy night sky dome follows camera horizontally & gently drifts overcast clouds
    skyDome.position.set(camX, 0, camZ);
    skyDome.material.uniforms.uTime.value = t;

    // 2. Scroll metropolitan towers, open plazas, penthouses & understated accents cleanly across [-185, +158)
    for (let i = 0; i < scrollingLayers.length; i++) {
      scrollingLayers[i].update(dist);
    }

    // 3. Scroll & gently pulse delicate red aviation obstruction beacons (peak 2.9..4.0 HDR)
    beaconLayer.update(dist);
    if (beaconItems.length > 0 && beaconLayer.mesh.instanceColor) {
      const bColArr = beaconLayer.mesh.instanceColor.array;
      for (let i = 0; i < beaconItems.length; i++) {
        const b = beaconItems[i];
        const wave = 0.5 + 0.5 * Math.sin(t * b.pulseFreq + b.pulsePhase);
        const amp = 1.15 + (b.peakAmp - 1.15) * (wave * wave * wave);
        const r = amp;
        const g = amp * 0.068;
        const bl = amp * 0.078;
        for (let s = 0; s < 2; s++) {
          const idx3 = (i * 2 + s) * 3;
          bColArr[idx3] = r;
          bColArr[idx3 + 1] = g;
          bColArr[idx3 + 2] = bl;
        }
      }
      beaconLayer.mesh.instanceColor.needsUpdate = true;
    }

    // 4. Scroll the <= 4 subtle recessed architectural fascia panels in lockstep with host podiums
    for (let i = 0; i < fasciaEntries.length; i++) {
      const e = fasciaEntries[i];
      const z1 = wrapZ(e.z0, dist, LOOP_LEN, WRAP_FRONT);
      e.primary.position.z = z1;
      const z2 = z1 + LOOP_LEN;
      if (z2 < TWIN_MAX_Z) {
        e.twin.position.z = z2;
        e.twin.visible = true;
      } else {
        e.twin.visible = false;
      }
    }
    // Gentle drift on subtle abstract media glass panel (variant 3)
    fasciaTextures[3].offset.x = (t * 0.04) % 1.0;

    // 5. Update clustered distant CBD horizon & slow-parallax flank clusters
    distantHorizon.update(t, dist, camX, camZ);

    // 6. Update lower urban wet asphalt scroll, lower streetlamps & lower arterial traffic
    lowerUrban.update(dist);
  }

  // Initialize exact t=0, dist=0 state immediately
  update(0, 0, null);

  return {
    envMap,
    skyDome,
    update,
  };
}

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';

import {
  WIDTH, HEIGHT, DURATION, SPEED, WHEEL_RADIUS,
  clamp, lerp, smoothstep, easeInOutCubic, getCarKinematics,
} from './config.js';
import { buildHighway } from './highway.js';
import { buildCity } from './city.js';
import { buildWeather } from './weather.js';

// ============================================================================
// RENDERER & HDR MOTION-BLUR + VELOCITY STREAK + BOKEH + BLOOM PIPELINE
// ============================================================================
const SUB_SAMPLES = 6;
const SHUTTER_HALF = 0.0125; // silky physical spinning-wheel & world shutter drag at 187 km/h
const SHOT_CUTS = [0.0, 1.79, 3.63, 5.46, 6.42, 7.30, 9.22, 10.95, 13.01, 14.80, DURATION];

const renderer = new THREE.WebGLRenderer({
  antialias: true,
  powerPreference: 'high-performance',
  preserveDrawingBuffer: true,
});
renderer.setSize(WIDTH, HEIGHT, false);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = false;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NoToneMapping; // ACES Filmic applied cleanly in final grade shader pass
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const FOG_COL = new THREE.Color('#0b1526');
scene.background = FOG_COL.clone();
scene.fog = new THREE.FogExp2('#0b1526', 0.0066);

// Dedicated post-DOF depth-occluded rain + wet-asphalt splash overlay scene (never smeared by motion blur or bokeh!)
const rainScene = new THREE.Scene();

const camera = new THREE.PerspectiveCamera(46, WIDTH / HEIGHT, 0.08, 380);

// Linear HalfFloat HDR targets for multi-sample shutter accumulation, velocity blur, DOF & crisp rain overlay
const rtOpts = {
  type: THREE.HalfFloatType,
  minFilter: THREE.LinearFilter,
  magFilter: THREE.LinearFilter,
  format: THREE.RGBAFormat,
  depthBuffer: true,
  stencilBuffer: false,
};
const depthTex = new THREE.DepthTexture(WIDTH, HEIGHT);
depthTex.type = THREE.UnsignedIntType;
const subTarget = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, { ...rtOpts, depthTexture: depthTex });
const accumTarget = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, { ...rtOpts, depthBuffer: false });
const motionTarget = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, { ...rtOpts, depthBuffer: false });
const postDofTarget = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, { ...rtOpts, depthBuffer: false });

const bloomPass = new UnrealBloomPass(
  new THREE.Vector2(WIDTH, HEIGHT),
  0.38, // dreamy rainy-night optical halation
  0.54, // cinematic bloom spread
  3.20  // strict HDR threshold >= 2.75 (AGENTS.md §2) -> only real light emitters bloom, ZERO white bloom spots on paint/glass!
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
      gl_FragColor = vec4(texture2D(tDiffuse, vUv).rgb * uWeight, 1.0);
    }
  `,
  blending: THREE.AdditiveBlending,
  depthTest: false,
  depthWrite: false,
  transparent: true,
});
const accumQuad = new THREE.Mesh(fsGeo, accumMat);

// Per-Pixel 187 km/h Directional World & Camera Velocity Motion Blur Pass (keeps Hero Toyota GR86 100% tack-sharp!)
const motionMat = new THREE.ShaderMaterial({
  uniforms: {
    tDiffuse: { value: accumTarget.texture },
    tDepth: { value: depthTex },
    uInvViewProj: { value: new THREE.Matrix4() },
    uPrevViewProj: { value: new THREE.Matrix4() },
    uCarInvMatrix: { value: new THREE.Matrix4() },
    uWorldShiftZ: { value: SPEED * 0.022 },
    uVelSign: { value: 1.0 },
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
    uniform sampler2D tDepth;
    uniform mat4 uInvViewProj;
    uniform mat4 uPrevViewProj;
    uniform mat4 uCarInvMatrix;
    uniform float uWorldShiftZ;
    uniform float uVelSign;
    varying vec2 vUv;

    float hash12(vec2 p) {
      vec3 p3 = fract(vec3(p.xyx) * 0.1031);
      p3 += dot(p3, p3.yzx + 33.33);
      return fract((p3.x + p3.y) * p3.z);
    }

    // Reconstruct world position from screen UV & hardware depth
    vec3 reconstructWorld(vec2 uv, float rawZ) {
      vec4 ndc = vec4(uv * 2.0 - 1.0, rawZ * 2.0 - 1.0, 1.0);
      vec4 w4 = uInvViewProj * ndc;
      return w4.xyz / max(abs(w4.w), 1e-5);
    }

    // Exact oriented bounding-box test for the Hero Toyota GR86 (Y > 0.055 keeps asphalt under tires streaking!)
    float getHeroCarMask(vec3 worldPos) {
      vec3 cl = (uCarInvMatrix * vec4(worldPos, 1.0)).xyz;
      float inX = step(abs(cl.x), 1.08);
      float inY = step(0.055, cl.y) * step(cl.y, 1.44);
      float inZ = step(-2.34, cl.z) * step(cl.z, 2.36);
      return inX * inY * inZ;
    }

    void main() {
      vec3 centerCol = max(texture2D(tDiffuse, vUv).rgb, vec3(0.0));
      float rawZ = texture2D(tDepth, vUv).x;

      // Sky dome stays crisp or gently panned without extreme world Z stretch
      vec3 W = reconstructWorld(vUv, rawZ);
      float isHeroCar = getHeroCarMask(W);
      if (isHeroCar > 0.5) {
        gl_FragColor = vec4(centerCol, 1.0);
        return;
      }

      // Compute exact world-space motion of scrolling Tol Dalam Kota (+Z at SPEED m/s) + camera pan/whip
      float isSky = step(0.9996, rawZ);
      vec3 W_prev = W - vec3(0.0, 0.0, uWorldShiftZ * (1.0 - isSky));
      vec4 prevClip = uPrevViewProj * vec4(W_prev, 1.0);
      if (prevClip.w <= 0.05) {
        gl_FragColor = vec4(centerCol, 1.0);
        return;
      }

      vec2 prevUv = (prevClip.xy / prevClip.w) * 0.5 + 0.5;
      vec2 velUv = (vUv - prevUv) * uVelSign;

      // Clamp maximum screen-space speed streak (~3.6% of frame width -> visceral 187 km/h drag while keeping puddles & shorelines crisp!)
      float velLen = length(velUv);
      const float MAX_VEL = 0.036;
      if (velLen > MAX_VEL) {
        velUv *= (MAX_VEL / velLen);
        velLen = MAX_VEL;
      }
      if (velLen < 0.0010) {
        gl_FragColor = vec4(centerCol, 1.0);
        return;
      }

      // 14-tap symmetric directional linear-HDR motion blur with strict hero-car silhouette guard!
      float jitter = (hash12(gl_FragCoord.xy) - 0.5) * (1.0 / 14.0);
      vec3 acc = centerCol * 1.15;
      float wSum = 1.15;

      for (int i = 0; i < 14; i++) {
        float t = ((float(i) + 0.5) / 14.0 - 0.5) + jitter;
        vec2 tapUv = clamp(vUv + velUv * t, 0.001, 0.999);
        float tapZ = texture2D(tDepth, tapUv).x;
        vec3 tapW = reconstructWorld(tapUv, tapZ);
        // Never smear the sharp hero Toyota GR86 into the streaking road or buildings behind it!
        float tapCar = getHeroCarMask(tapW);
        float w = (1.0 - tapCar) * (1.0 - abs(t) * 0.65);
        vec3 tapCol = max(texture2D(tDiffuse, tapUv).rgb, vec3(0.0));
        acc += tapCol * w;
        wSum += w;
      }

      gl_FragColor = vec4(acc / max(wSum, 0.0001), 1.0);
    }
  `,
  depthTest: false,
  depthWrite: false,
});
const motionQuad = new THREE.Mesh(fsGeo, motionMat);

// Pass A: 24-Tap Golden-Angle Vogel Disk Bokeh DOF + Subtle Radial CA (outputs Linear HDR into postDofTarget!)
const dofMat = new THREE.ShaderMaterial({
  uniforms: {
    tDiffuse: { value: motionTarget.texture },
    tDepth: { value: depthTex },
    uResolution: { value: new THREE.Vector2(WIDTH, HEIGHT) },
    uCamNear: { value: camera.near },
    uCamFar: { value: camera.far },
    uFocusDist: { value: 4.5 },
    uDofStrength: { value: 1.0 },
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
    uniform sampler2D tDepth;
    uniform vec2 uResolution;
    uniform float uCamNear;
    uniform float uCamFar;
    uniform float uFocusDist;
    uniform float uDofStrength;
    varying vec2 vUv;

    float hash12(vec2 p) {
      vec3 p3 = fract(vec3(p.xyx) * 0.1031);
      p3 += dot(p3, p3.yzx + 33.33);
      return fract((p3.x + p3.y) * p3.z);
    }

    float readLinearDepth(vec2 uv) {
      float z = texture2D(tDepth, clamp(uv, 0.001, 0.999)).x;
      float ndc = z * 2.0 - 1.0;
      return (2.0 * uCamNear * uCamFar) / max(0.0001, uCamFar + uCamNear - ndc * (uCamFar - uCamNear));
    }

    float computeCoc(float depth) {
      // Keep the entire ~4.4m Toyota GR86 hero focal zone 100% tack-sharp!
      float focalZone = max(2.65, uFocusDist * 0.36);
      float bgCoc = clamp((depth - (uFocusDist + focalZone)) / max(9.5, uFocusDist * 2.4), 0.0, 1.0);
      float fgCoc = clamp(((uFocusDist - focalZone * 0.72) - depth) / max(2.2, uFocusDist * 0.55), 0.0, 0.65);
      return max(bgCoc, fgCoc) * uDofStrength;
    }

    void main() {
      // Subtle radial chromatic dispersion on outer lens edge (center car stays 100% crisp)
      vec2 d = vUv - 0.5;
      float r2 = dot(d, d);
      vec2 ca = d * r2 * 0.0038;
      float cr = texture2D(tDiffuse, clamp(vUv + ca, 0.001, 0.999)).r;
      float cg = texture2D(tDiffuse, vUv).g;
      float cb = texture2D(tDiffuse, clamp(vUv - ca, 0.001, 0.999)).b;
      vec3 sharpCol = max(vec3(cr, cg, cb), vec3(0.0));

      // True photographic Depth-of-Field (24-tap Golden-Angle Vogel Disk bokeh in Linear HDR space — silky, zero stipple!)
      float centerDepth = readLinearDepth(vUv);
      float centerCoc = computeCoc(centerDepth);

      vec3 col = sharpCol;
      if (centerCoc > 0.025) {
        vec2 texel = 1.0 / uResolution;
        // Creamy f/2.2 50mm night-rain cinema bokeh (4.4 px max disk -> buttery smooth, zero stipple!)
        float radiusPx = centerCoc * 4.4;
        vec3 acc = sharpCol * 0.85;
        float wSum = 0.85;
        float rotOff = hash12(gl_FragCoord.xy) * 6.2831853;
        const float GOLDEN_ANGLE = 2.39996323;

        for (int i = 0; i < 24; i++) {
          float fi = float(i) + 0.5;
          float rad = sqrt(fi / 24.0) * radiusPx;
          float ang = fi * GOLDEN_ANGLE + rotOff;
          vec2 tapUv = clamp(vUv + vec2(cos(ang), sin(ang)) * rad * texel, 0.001, 0.999);

          float tapDepth = readLinearDepth(tapUv);
          float tapCoc = computeCoc(tapDepth);

          // Prevent sharp hero car silhouette from bleeding into the soft bokeh background!
          float fgReject = (tapDepth < centerDepth - 1.15 && tapCoc < 0.12) ? 0.04 : 1.0;
          vec3 tapCol = max(texture2D(tDiffuse, tapUv).rgb, vec3(0.0));

          // Gentle HDR bokeh highlight bloom so distant streetlamps & city lights form creamy night orbs
          float tapLum = dot(tapCol, vec3(0.2126, 0.7152, 0.0722));
          float bokehWeight = (0.90 + 0.45 * smoothstep(0.85, 2.8, tapLum)) * fgReject;
          acc += tapCol * bokehWeight;
          wSum += bokehWeight;
        }
        vec3 bokehCol = acc / max(wSum, 0.0001);
        col = mix(sharpCol, bokehCol, smoothstep(0.025, 0.18, centerCoc));
      }

      gl_FragColor = vec4(max(col, vec3(0.0)), 1.0);
    }
  `,
  depthTest: false,
  depthWrite: false,
});
const dofQuad = new THREE.Mesh(fsGeo, dofMat);

// Pass C: Wet Camera-Lens Perimeter Raindrop Refraction + ACES Filmic + Wet-Night Grade + Vignette + sRGB Grain + Letterbox
const gradeMat = new THREE.ShaderMaterial({
  uniforms: {
    tDiffuse: { value: postDofTarget.texture },
    uResolution: { value: new THREE.Vector2(WIDTH, HEIGHT) },
    uExposure: { value: 1.18 },
    uFade: { value: 1.0 },
    uTime: { value: 0.0 },
    uFlame: { value: 0.0 },
    uLetterbox: { value: 0.042 }, // subtle 2.05:1 cinema widescreen edge feel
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
    uniform vec2 uResolution;
    uniform float uExposure;
    uniform float uFade;
    uniform float uTime;
    uniform float uFlame;
    uniform float uLetterbox;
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

    float hash12(vec2 p) {
      vec3 p3 = fract(vec3(p.xyx) * 0.1031);
      p3 += dot(p3, p3.yzx + 33.33);
      return fract((p3.x + p3.y) * p3.z);
    }

    vec2 hash22(vec2 p) {
      vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
      p3 += dot(p3, p3.yzx + 33.33);
      return fract((p3.xx + p3.yz) * p3.zy);
    }

    // Deterministic organic tear-shaped rainwater bead clinging to outer camera lens glass
    vec3 evalLensDropLayer(vec2 uv, float aspect, float scale, float time, float seedOff, float occupancy, float maxRad) {
      vec2 st = vec2(uv.x * aspect, uv.y) * scale;
      float colId = floor(st.x);
      float colRand = hash12(vec2(colId, seedOff));

      // Subtle downward gravity stick-slip trickle per column (moves cells seamlessly without edge pops!)
      float driftSpeed = 0.09 + 0.14 * colRand;
      float tTrickle = time * driftSpeed + colRand * 19.3;
      float stickSlip = tTrickle + 0.18 * sin(tTrickle * 3.1 + sin(tTrickle * 1.7));
      st.y += stickSlip;

      vec2 cellId = floor(st);
      vec2 gv = fract(st);

      // ~30% deterministic occupancy so outer-lens water beads stay tasteful & never messy
      float occ = hash12(cellId + vec2(seedOff * 17.3, seedOff * 9.1));
      if (occ > occupancy) {
        return vec3(0.0);
      }

      vec2 rnd = hash22(cellId + vec2(seedOff * 3.7, seedOff * 11.9));
      vec2 rnd2 = hash22(cellId * 1.73 + vec2(seedOff * 13.1, 5.7));

      // High-speed 187 km/h wind micro-jitter keeping bead safely inside cell interior
      vec2 windJitter = vec2(
        sin(time * 23.0 + rnd.x * 41.0),
        cos(time * 19.0 + rnd.y * 37.0)
      ) * 0.011;
      vec2 center = vec2(mix(0.32, 0.68, rnd.x), mix(0.34, 0.66, rnd.y)) + windJitter;

      float radius = mix(maxRad * 0.52, maxRad, rnd2.x);
      vec2 q = gv - center;

      // Tear-shaped rainwater profile: plumper lower belly, gently tapered upper tail
      vec2 qTear = vec2(q.x, q.y * 0.78);
      float topTaper = 1.0 + clamp(q.y / max(radius, 0.001), -1.0, 1.2) * 0.24;
      qTear.x *= topTaper;

      // Subtle organic surface-tension irregularity
      float ang = atan(qTear.y, qTear.x + 1e-6);
      float wobble = 1.0
        + 0.055 * sin(ang * 3.0 + rnd2.y * 6.2831853)
        + 0.035 * cos(ang * 2.0 - rnd.x * 6.2831853);
      float dist = length(qTear) / max(radius * wobble, 0.001);

      if (dist >= 1.0) {
        return vec3(0.0);
      }

      float domeH = sqrt(max(0.0, 1.0 - dist * dist));
      float mask = smoothstep(1.0, 0.30, dist);
      vec2 normal2d = (qTear / max(radius, 0.001)) * mask * (0.40 + 0.60 * domeH);
      return vec3(normal2d, mask);
    }

    void main() {
      vec2 p = vUv * 2.0 - 1.0;
      vec2 d = vUv - 0.5;
      float aspect = uResolution.x / max(uResolution.y, 1.0);

      // Ultra-subtle defocused wet-lens moisture strictly at far outer corners (ZERO metallic grey pellets!)
      float edgeMask = smoothstep(0.76, 1.18, length(p * vec2(0.95, 1.08)));
      vec3 col = max(texture2D(tDiffuse, vUv).rgb, vec3(0.0));

      if (edgeMask > 0.005) {
        vec3 drop1 = evalLensDropLayer(vUv, aspect, 8.5, uTime, 1.9, 0.11, 0.16);
        float dropMask = clamp(drop1.z * edgeMask, 0.0, 1.0);

        if (dropMask > 0.002) {
          vec2 dropNormal = drop1.xy * edgeMask;
          vec2 refrUv = clamp(vUv - dropNormal * 0.012, 0.001, 0.999);
          // Pure defocused optical refraction (slightly brightened like a wet glass lens — ZERO dark grey outline!)
          vec3 refrCol = 0.5 * max(texture2D(tDiffuse, refrUv).rgb, vec3(0.0))
                       + 0.25 * max(texture2D(tDiffuse, clamp(refrUv + vec2(0.003, 0.004), 0.001, 0.999)).rgb, vec3(0.0))
                       + 0.25 * max(texture2D(tDiffuse, clamp(refrUv - vec2(0.003, 0.004), 0.001, 0.999)).rgb, vec3(0.0));
          col = mix(col, refrCol * 1.12, dropMask * 0.52);
        }
      }

      col *= uExposure;
      col = acesFilm(col);

      // Rich wet-night cinema grade: deep midnight-teal/indigo shadows, crisp neutral-silver wet highlights,
      // warm golden sodium streetlamp glow & vibrant crimson taillights / amber-blue exhaust flames
      float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
      vec3 shadowTint = vec3(0.87, 0.96, 1.12);
      vec3 midTint    = vec3(0.99, 1.00, 1.02);
      vec3 highTint   = vec3(1.03, 1.01, 0.98);
      vec3 gradeTint  = mix(shadowTint, midTint, smoothstep(0.04, 0.34, lum));
      gradeTint       = mix(gradeTint, highTint, smoothstep(0.40, 0.85, lum));
      col *= gradeTint;

      // Subtle anamorphic warmth on sodium streetlamps, crimson LEDs & exhaust flames while keeping car titanium crisp
      float warmMask = smoothstep(0.06, 0.36, col.r - col.b) * smoothstep(0.10, 0.68, lum);
      col += vec3(0.028, 0.014, 0.002) * warmMask;
      col = mix(vec3(lum), col, 1.15);

      // Subtle warm glow lift on exhaust backfire peaks
      col += vec3(0.045, 0.018, 0.006) * uFlame * smoothstep(0.12, 0.78, 1.0 - length(d));

      // Gentle filmic S-curve contrast
      col = mix(col, col * col * (3.0 - 2.0 * col), 0.15);

      // Tasteful anamorphic cinema vignette: keeps central hero car 100% luminous while framing corners darkly
      float distVig = length(p * vec2(0.84, 0.98));
      float vig = 1.0 - smoothstep(0.38, 1.35, distVig) * 0.56;
      col *= vig;

      // Apply fade in linear space, convert to perceptual sRGB FIRST, then apply ultra-fine cinema grain
      col *= uFade;
      vec3 srgb = linearToSRGB(clamp(col, 0.0, 1.0));
      float bar = step(uLetterbox, vUv.y) * step(vUv.y, 1.0 - uLetterbox);
      float grain = (hash12(gl_FragCoord.xy + fract(uTime * 17.3) * 200.0) - 0.5) * 0.013;
      srgb = (srgb + grain * uFade) * bar;

      gl_FragColor = vec4(clamp(srgb, 0.0, 1.0), 1.0);
    }
  `,
  depthTest: false,
  depthWrite: false,
});
const gradeQuad = new THREE.Mesh(fsGeo, gradeMat);

// ============================================================================
// SCENE LIGHTING RIG (NIGHT RAIN URBAN TOLL HIGHWAY + STUDIO HERO SCULPTING)
// ============================================================================
const hemiLight = new THREE.HemisphereLight('#5c82b8', '#221a14', 1.35);
scene.add(hemiLight);

// Crisp cool silver-blue sky rim tracing roof, hood, carbon GT wing & left widebody shoulder
const rimDir = new THREE.DirectionalLight('#a8d0ff', 1.55);
rimDir.position.set(-18, 24, -26);
scene.add(rimDir);

// Warm golden highway/city bounce sculpting the open right side of the car
const warmCityFill = new THREE.DirectionalLight('#ffba6b', 1.25);
warmCityFill.position.set(24, 15, 16);
scene.add(warmCityFill);

// Cool front key sculpting widebody splitter, hood vents, honeycomb grille & forged front wheel
const frontKeyDir = new THREE.DirectionalLight('#c4dcff', 0.95);
frontKeyDir.position.set(12, 9, -24);
scene.add(frontKeyDir);

// ============================================================================
// HERO CAR CONTAINER & ATTACHED AUTOMOTIVE STUDIO TRACKING LIGHTS
// ============================================================================
const heroRoot = new THREE.Group();
scene.add(heroRoot);

// Dual LED headlamp road projection cones
const carHeadLightL = new THREE.SpotLight('#e6f2ff', 72.0, 62.0, Math.PI * 0.25, 0.65, 1.32);
carHeadLightL.position.set(-0.65, 0.60, -1.96);
carHeadLightL.target.position.set(-0.85, 0.0, -25.0);
heroRoot.add(carHeadLightL, carHeadLightL.target);

const carHeadLightR = new THREE.SpotLight('#e6f2ff', 72.0, 62.0, Math.PI * 0.25, 0.65, 1.32);
carHeadLightR.position.set(0.65, 0.60, -1.96);
carHeadLightR.target.position.set(0.85, 0.0, -25.0);
heroRoot.add(carHeadLightR, carHeadLightR.target);

// Soft overhead-right-front cool-warm key sculpting wet roof, widebody fenders, hood louvers & swan-neck wing
const heroOverheadSculpt = new THREE.SpotLight('#e8eef8', 7.2, 16.0, Math.PI * 0.42, 0.96, 1.5);
heroOverheadSculpt.position.set(3.2, 7.2, -2.0);
heroOverheadSculpt.target.position.set(0.0, 0.65, 0.3);
heroRoot.add(heroOverheadSculpt, heroOverheadSculpt.target);

// Soft low right-side grazing fill illuminating forged 18" rims, red 6-piston GR calipers, bolted overfenders & carbon skirt
const heroRightWheelRim = new THREE.SpotLight('#f2dec2', 4.6, 11.0, Math.PI * 0.40, 0.96, 1.6);
heroRightWheelRim.position.set(4.6, 0.72, 0.45);
heroRightWheelRim.target.position.set(0.75, 0.40, 0.3);
heroRoot.add(heroRightWheelRim, heroRightWheelRim.target);

// ============================================================================
// BUILD SUBSYSTEMS (CITY, HIGHWAY, WEATHER) & LOAD HERO TOYOTA GR86 GLB
// ============================================================================
const city = buildCity(scene, renderer);
const highway = buildHighway(scene, renderer);
const weather = buildWeather(scene, rainScene);

const wheels = [];
let f1LedMat = null;

async function loadHeroCar() {
  const loader = new GLTFLoader();
  const gltf = await loader.loadAsync('/models/toyota_gr86_custom.glb');
  const car = gltf.scene;
  const maxAniso = Math.min(16, renderer.capabilities.getMaxAnisotropy());

  const matSet = new Set();
  car.traverse((obj) => {
    if (obj.name === 'Wheel_FL' || obj.name === 'Wheel_FR' || obj.name === 'Wheel_RL' || obj.name === 'Wheel_RR') {
      wheels.push(obj);
    }
    if (obj.isMesh && obj.material) {
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      for (const m of mats) {
        if (matSet.has(m)) continue;
        matSet.add(m);
        // Set max anisotropy on all GLB texture maps (AGENTS.md §2)
        for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'emissiveMap']) {
          if (m[k]) {
            m[k].anisotropy = maxAniso;
            m[k].needsUpdate = true;
          }
        }
        const n = m.name || '';
        // Studio-grade automotive wet night-rain clearcoat brilliance on liquid titanium body, carbon, forged rims & titanium
        if (n === 'Cat') {
          if (m.color) {
            m.color.multiplyScalar(1.45);
            m.color.r = Math.min(m.color.r, 0.40);
            m.color.g = Math.min(m.color.g, 0.40);
            m.color.b = Math.min(m.color.b, 0.40);
          }
          m.metalness = 0.86;
          m.roughness = 0.21;
          m.clearcoat = 1.0;
          m.clearcoatRoughness = 0.055;
          m.envMapIntensity = 2.35;
        } else if (n === 'Carbon') {
          if (m.color) {
            m.color.multiplyScalar(0.92);
            m.color.r = Math.min(m.color.r, 0.20);
            m.color.g = Math.min(m.color.g, 0.20);
            m.color.b = Math.min(m.color.b, 0.20);
          }
          m.roughness = 0.28;
          m.clearcoat = 0.52;
          m.clearcoatRoughness = 0.08;
          m.envMapIntensity = 0.88;
        } else if (n === 'Velg_Lip' || n === 'Velg_Gunmetal' || n === 'Krom' || n === 'Knalpot_Titanium') {
          m.envMapIntensity = 2.20;
          m.roughness = Math.max(0.14, Math.min(m.roughness, 0.22));
        } else if (n === 'Kaliper_Merah') {
          m.envMapIntensity = 1.8;
          m.emissive = new THREE.Color('#3a0406');
          m.emissiveIntensity = 0.45;
        } else if (n === 'Kaca' || n === 'Kaca_Depan') {
          m.envMapIntensity = 0.72;
          m.roughness = 0.16;
          if ('clearcoat' in m) m.clearcoat = 0.0;
        } else if (n === 'Lensa_Bening' || n === 'Lensa_Asap') {
          m.envMapIntensity = 1.9;
        } else if (n === 'DRL_Amber') {
          m.emissive = new THREE.Color('#ff8810');
          m.emissiveIntensity = 5.2;
          m.toneMapped = false;
        } else if (n === 'LED_Putih') {
          m.emissive = new THREE.Color('#e6f4ff');
          m.emissiveIntensity = 6.5;
          m.toneMapped = false;
        } else if (n === 'LED_Merah') {
          m.emissive = new THREE.Color('#ff0c18');
          m.emissiveIntensity = 5.6;
          m.toneMapped = false;
        } else if (n === 'LED_F1') {
          m.emissive = new THREE.Color('#ff1018');
          m.emissiveIntensity = 5.6;
          m.toneMapped = false;
          f1LedMat = m;
        } else if (n === 'Layar_Meter' || n === 'Layar_Tengah') {
          m.emissiveIntensity = 2.0;
        } else {
          m.envMapIntensity = 1.45;
        }
        m.needsUpdate = true;
      }
    }
  });

  heroRoot.add(car);
  console.log(`Loaded GR86 hero GLB: ${wheels.length} wheel pivots, ${matSet.size} materials`);
}

// ============================================================================
// 8-SHOT CINEMA CHOREOGRAPHY (INSPIRED BY Download (39).mp4 — NIGHT RAIN TOL!)
// ============================================================================
const _pos = new THREE.Vector3();
const _tgt = new THREE.Vector3();
const _up = new THREE.Vector3(0, 1, 0);
const _localPos = new THREE.Vector3();
const _localTgt = new THREE.Vector3();

function computeCameraState(t, carKin) {
  const cx = carKin.x;
  const cy = carKin.y;
  let fov = 46;
  let rollDeg = 0;
  let exposure = 1.18;

  if (t < 1.79) {
    // SHOT 1 (0.00 - 1.79s): Intimate Low Rear-Right Hero Chase
    const u = easeInOutCubic(t / 1.79);
    _pos.set(
      cx + lerp(1.50, 2.05, u) + Math.sin(t * 2.2) * 0.08,
      lerp(1.22, 0.96, u) + Math.sin(t * 2.8) * 0.03,
      lerp(4.15, 3.60, u)
    );
    _tgt.set(cx - 0.14, 0.64, -1.20);
    fov = lerp(45, 42, u);
    rollDeg = lerp(-4.5, -7.0, u);
    exposure = 1.24;
  } else if (t < 3.63) {
    // SHOT 2 (1.79 - 3.63s): Low Right-Side Tracking + Beat-Drop Flame Roar (t=2.28s)
    const u = (t - 1.79) / 1.84;
    _pos.set(
      cx + lerp(3.95, 3.65, u),
      lerp(0.74, 0.66, u) + Math.sin(t * 3.8) * 0.012,
      lerp(2.10, 2.85, u)
    );
    _tgt.set(cx - 0.08, 0.62, 0.65);
    fov = 40;
    rollDeg = lerp(1.2, -1.0, u);
    exposure = 1.24;
  } else if (t < 5.46) {
    // SHOT 3 (3.63 - 5.46s): High Trailing Aerial Drone ABOVE 10.65m Streetlamp Arms (ZERO Pole/Arm Obstruction!)
    const u = (t - 3.63) / 1.83;
    _pos.set(
      cx + lerp(2.6, 1.2, u),
      lerp(12.2, 16.2, u),
      lerp(9.0, 13.8, u)
    );
    _tgt.set(cx, 0.50, lerp(-3.5, -7.8, u));
    fov = 42;
    rollDeg = lerp(2.0, -1.5, u);
    exposure = 1.28;
  } else if (t < 6.42) {
    // SHOT 4 (5.46 - 6.42s): Clean Quarter-Window / Roof Rig Framing Swan-Neck Carbon GT Wing
    const u = (t - 5.46) / 0.96;
    const vibX = Math.sin(t * 46.0) * 0.0020;
    const vibY = Math.cos(t * 53.0) * 0.0020;
    _localPos.set(0.84 + vibX, 1.26 + vibY, -0.22 + u * 0.08);
    _localTgt.set(-0.10, 1.02, 2.38);
    heroRoot.updateMatrixWorld(true);
    _pos.copy(_localPos).applyMatrix4(heroRoot.matrixWorld);
    _tgt.copy(_localTgt).applyMatrix4(heroRoot.matrixWorld);
    fov = 48;
    rollDeg = 9.5;
    exposure = 1.30;
  } else if (t < 7.30) {
    // SHOT 5 (6.42 - 7.30s): Clean Widebody Wheel-Arch Rig Showing Forged Rim, Red Caliper & Bolted Overfender
    const u = (t - 6.42) / 0.88;
    const vibX = Math.sin(t * 58.0) * 0.0022;
    const vibY = Math.cos(t * 64.0) * 0.0022;
    _localPos.set(1.40 + vibX, 0.56 + vibY, -0.10 + u * 0.08);
    _localTgt.set(0.78, 0.44, 1.72);
    heroRoot.updateMatrixWorld(true);
    _pos.copy(_localPos).applyMatrix4(heroRoot.matrixWorld);
    _tgt.copy(_localTgt).applyMatrix4(heroRoot.matrixWorld);
    fov = 48;
    rollDeg = -6.0;
    exposure = 1.34;
  } else if (t < 9.22) {
    // SHOT 6 (7.30 - 9.22s): Low Right-Side Hero 3/4 + Double Exhaust Backfire Roar (t=7.45s & 8.22s)
    const u = (t - 7.30) / 1.92;
    _pos.set(
      cx + lerp(4.05, 3.70, u),
      lerp(0.70, 0.76, u),
      lerp(2.45, 3.15, u)
    );
    _tgt.set(cx - 0.08, 0.60, 0.75);
    fov = 40;
    rollDeg = lerp(-1.2, 1.4, u);
    exposure = 1.24;
  } else if (t < 10.95) {
    // SHOT 7A (9.22 - 10.95s): Tight Banking FPV Rear Chase Weaving Past Mitsubishi Pajero Sport (t=10.12s flame)
    const u = (t - 9.22) / 1.73;
    _pos.set(
      cx + lerp(-1.25, 1.75, easeInOutCubic(u)),
      lerp(1.22, 0.92, u) + Math.sin(u * Math.PI) * 0.28,
      lerp(4.15, 3.55, u)
    );
    _tgt.set(cx + lerp(0.15, -0.12, u), 0.60, -1.40);
    fov = 48;
    rollDeg = lerp(-13.0, 11.5, easeInOutCubic(u));
    exposure = 1.26;
  } else if (t < 13.01) {
    // SHOT 7B (10.95 - 13.01s): Intimate Low Front-Right 3/4 Hero Tracking Shot (J-DRL Amber, LED Headlamps, FMIC Grille & Carbon Hood Vents)
    const u = (t - 10.95) / 2.06;
    _pos.set(
      cx + lerp(2.90, 2.35, u),
      lerp(0.86, 0.68, u) + Math.sin(t * 3.5) * 0.015,
      lerp(-4.55, -3.65, u)
    );
    _tgt.set(cx - 0.08, 0.56, 0.25);
    fov = 40;
    rollDeg = lerp(-2.2, 1.2, u);
    exposure = 1.28;
  } else if (t < 14.80) {
    // SHOT 8A (13.01 - 14.80s): Dramatic Right-Flank Oncoming Whip-Flyby (ZERO Median Clipping!)
    const u = (t - 13.01) / 1.79;
    const passZ = lerp(-19.5, 7.5, Math.pow(u, 1.08));
    const sideX = lerp(4.8, 2.15, smoothstep(0.0, 0.65, u)) + smoothstep(0.65, 1.0, u) * 0.85;
    const hY = lerp(5.8, 0.82, Math.pow(u, 0.72));
    _pos.set(cx + sideX, hY, passZ);
    _tgt.set(cx, 0.58, lerp(-0.5, 0.5, u));
    fov = lerp(44, 52, Math.pow(u, 1.2));
    rollDeg = lerp(-14.0, 18.0, easeInOutCubic(u));
    exposure = 1.26;
  } else {
    // SHOT 8B (14.80 - DURATION): Epic Sustained Rainy Night Flame Finale (t=14.92s & 15.62s)
    const u = (t - 14.80) / (DURATION - 14.80);
    _pos.set(
      cx + lerp(3.35, 3.85, u),
      lerp(0.80, 0.72, u),
      lerp(3.65, 4.35, u)
    );
    _tgt.set(cx - 0.12, 0.58, lerp(-0.5, -1.5, u));
    fov = 42;
    rollDeg = lerp(1.8, 0.6, u);
    exposure = 1.24;
  }

  return { pos: _pos, tgt: _tgt, fov, rollRad: THREE.MathUtils.degToRad(rollDeg), exposure };
}

function updateWorldAt(t) {
  const carKin = getCarKinematics(t);

  // Position & orient hero GR86 cleanly at Y = carKin.y (exact Z_min = 0.000m on road!)
  heroRoot.position.set(carKin.x, carKin.y, carKin.z);
  heroRoot.rotation.set(carKin.pitch, carKin.yaw, carKin.roll, 'YXZ');

  // Spin all 4 isolated Wheel_* pivots forward toward -Z (negative X rotation)
  const spinAngle = -(carKin.dist / WHEEL_RADIUS);
  for (const w of wheels) {
    w.rotation.x = spinAngle;
  }

  // F1 triangular rain light motorsport strobe pulse (4.5 Hz)
  if (f1LedMat) {
    const strobe = (Math.sin(t * Math.PI * 9.0) > 0.0) ? 6.5 : 1.6;
    f1LedMat.emissiveIntensity = strobe;
  }

  // Compute cinema camera for this exact sub-sample timestamp
  const cam = computeCameraState(t, carKin);
  camera.fov = cam.fov;
  camera.position.copy(cam.pos);
  _up.set(0, 1, 0);
  camera.up.copy(_up);
  camera.lookAt(cam.tgt);
  if (Math.abs(cam.rollRad) > 1e-4) {
    camera.rotateZ(cam.rollRad);
  }
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);

  // Update city, highway (+ wet Reflector uniforms & traffic), and weather (rain, splashes, spray, beams, exhaust flames)
  city.update(t, carKin.dist, camera);
  highway.update(t, carKin.dist, carKin, camera);
  weather.update(t, carKin.dist, carKin, camera, depthTex);

  return { carKin, exposure: cam.exposure };
}

// ============================================================================
// DETERMINISTIC FRAME RENDERER: window.seek(t)
// ============================================================================
const _currViewProj = new THREE.Matrix4();
const _invViewProj = new THREE.Matrix4();
const _prevViewProj = new THREE.Matrix4();
const _carInvMat = new THREE.Matrix4();
const _prevCam = new THREE.PerspectiveCamera(46, WIDTH / HEIGHT, 0.08, 380);

function getShotBounds(t) {
  for (let i = 0; i < SHOT_CUTS.length - 1; i++) {
    if (t < SHOT_CUTS[i + 1] || i === SHOT_CUTS.length - 2) {
      return [SHOT_CUTS[i], SHOT_CUTS[i + 1]];
    }
  }
  return [0.0, DURATION];
}

function renderFrame(t) {
  // Clear HDR accumulation target
  renderer.setRenderTarget(accumTarget);
  renderer.setClearColor(0x000000, 0);
  renderer.clear(true, false, false);

  // Render 6 physical shutter sub-samples clamped inside the active beat-cut shot with center-near sample LAST so depthTex aligns cleanly!
  const [frameShotStart, frameShotEnd] = getShotBounds(t);
  const frameShotMax = frameShotEnd >= DURATION ? DURATION : Math.max(frameShotStart, frameShotEnd - 0.0001);
  const subFracs = SUB_SAMPLES === 6
    ? [-1.0, 1.0, -0.60, 0.60, -0.20, 0.20]
    : (SUB_SAMPLES === 4 ? [-1.0, 1.0, -0.3333, 0.3333] : [0.0]);
  let lastMeta = null;
  let lastTSub = t;
  for (let s = 0; s < subFracs.length; s++) {
    const tSub = clamp(t + subFracs[s] * SHUTTER_HALF, frameShotStart, frameShotMax);
    lastTSub = tSub;
    lastMeta = updateWorldAt(tSub);

    // Render scene into HalfFloat HDR subTarget (with DepthTexture for velocity motion blur & DOF!)
    renderer.setRenderTarget(subTarget);
    renderer.setClearColor(FOG_COL, 1);
    renderer.clear(true, true, false);
    renderer.render(scene, camera);

    // Accumulate weighted sub-frame into accumTarget (true rotational wheel blur + world shutter drag!)
    renderer.setRenderTarget(accumTarget);
    fsScene.children.length = 0;
    fsScene.add(accumQuad);
    renderer.render(fsScene, fsCam);
  }

  // Apply high-threshold HDR UnrealBloomPass directly on accumulated HDR buffer
  bloomPass.render(renderer, null, accumTarget, 0, false);

  // Compute exact cut-safe camera matrices for per-pixel 187 km/h directional velocity motion blur!
  camera.updateMatrixWorld(true);
  heroRoot.updateMatrixWorld(true);
  _currViewProj.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
  _invViewProj.copy(_currViewProj).invert();
  _carInvMat.copy(heroRoot.matrixWorld).invert();

  const DT_VEL = 0.022; // ~1.14m high-speed shutter streak at 52 m/s (187 km/h)
  const [shotStart, shotEnd] = getShotBounds(lastTSub);
  const goBack = (lastTSub - shotStart) >= 0.016;
  const velSign = goBack ? 1.0 : -1.0;
  const tRef = goBack ? Math.max(shotStart + 0.0001, lastTSub - DT_VEL) : Math.min(shotEnd - 0.0001, lastTSub + DT_VEL);
  const dtActual = Math.max(0.002, Math.abs(lastTSub - tRef));
  const refKin = getCarKinematics(tRef);

  // Temporarily evaluate camera pose at tRef without perturbing scene state
  const savedPos = heroRoot.position.clone();
  const savedRot = heroRoot.rotation.clone();
  heroRoot.position.set(refKin.x, refKin.y, refKin.z);
  heroRoot.rotation.set(refKin.pitch, refKin.yaw, refKin.roll, 'YXZ');
  heroRoot.updateMatrixWorld(true);
  const prevCamState = computeCameraState(tRef, refKin);
  _prevCam.fov = prevCamState.fov;
  _prevCam.position.copy(prevCamState.pos);
  _prevCam.up.set(0, 1, 0);
  _prevCam.lookAt(prevCamState.tgt);
  if (Math.abs(prevCamState.rollRad) > 1e-4) _prevCam.rotateZ(prevCamState.rollRad);
  _prevCam.updateProjectionMatrix();
  _prevCam.updateMatrixWorld(true);
  _prevViewProj.multiplyMatrices(_prevCam.projectionMatrix, _prevCam.matrixWorldInverse);
  // Restore heroRoot exact transform
  heroRoot.position.copy(savedPos);
  heroRoot.rotation.copy(savedRot);
  heroRoot.updateMatrixWorld(true);

  // Pass 1: Per-pixel 14-tap 187 km/h Directional Motion Blur -> motionTarget (GR86 stays 100% tack-sharp!)
  motionMat.uniforms.uInvViewProj.value.copy(_invViewProj);
  motionMat.uniforms.uPrevViewProj.value.copy(_prevViewProj);
  motionMat.uniforms.uCarInvMatrix.value.copy(_carInvMat);
  motionMat.uniforms.uWorldShiftZ.value = SPEED * dtActual * velSign;
  motionMat.uniforms.uVelSign.value = velSign;

  renderer.setRenderTarget(motionTarget);
  fsScene.children.length = 0;
  fsScene.add(motionQuad);
  renderer.render(fsScene, fsCam);

  // Lock optical Depth-of-Field focus dynamically onto the Toyota GR86 center!
  const carFocusX = lastMeta ? lastMeta.carKin.x : 2.65;
  const carFocusY = (lastMeta ? lastMeta.carKin.y : 0.0) + 0.62;
  const focusDist = Math.hypot(
    camera.position.x - carFocusX,
    camera.position.y - carFocusY,
    camera.position.z - 0.0
  );
  // Stronger creamy f/2.2 lens focus on close/intimate hero shots, gentle tilt-shift on high aerial Shot 3
  const dofStrength = camera.position.y > 7.5 ? 0.38 : 1.0;

  // Pass 2A: 24-Tap Optical Bokeh DOF + Radial CA -> postDofTarget (Linear HDR)
  dofMat.uniforms.uFocusDist.value = focusDist;
  dofMat.uniforms.uDofStrength.value = dofStrength;

  renderer.setRenderTarget(postDofTarget);
  fsScene.children.length = 0;
  fsScene.add(dofQuad);
  renderer.render(fsScene, fsCam);

  // Pass 2B: Crisp Depth-Occluded 3D Rain Streaks & Wet-Asphalt Crown Splashes directly onto postDofTarget (Linear HDR)
  if (lastMeta) {
    weather.update(lastTSub, lastMeta.carKin.dist, lastMeta.carKin, camera, depthTex);
  }
  renderer.setRenderTarget(postDofTarget);
  renderer.autoClear = false;
  renderer.render(rainScene, camera);
  renderer.autoClear = true;

  // Pass 2C: Wet Perimeter Camera-Lens Drops + ACES Filmic + Wet-Night Cinema Grade + Vignette + Perceptual sRGB Grain -> screen
  const fadeIn = smoothstep(0.0, 0.30, t);
  const fadeOut = 1.0 - smoothstep(DURATION - 0.55, DURATION, t);
  gradeMat.uniforms.uExposure.value = lastMeta ? lastMeta.exposure : 1.18;
  gradeMat.uniforms.uFade.value = fadeIn * fadeOut;
  gradeMat.uniforms.uTime.value = t;
  gradeMat.uniforms.uFlame.value = lastMeta ? lastMeta.carKin.flame : 0.0;

  renderer.setRenderTarget(null);
  fsScene.children.length = 0;
  fsScene.add(gradeQuad);
  renderer.render(fsScene, fsCam);
}

window.seek = (t) => {
  renderFrame(clamp(Number(t) || 0, 0, DURATION));
};

// Interactive debug keyboard preview when opened directly in browser (?headless=1 disables loop)
const IS_HEADLESS = new URLSearchParams(window.location.search).get('headless') === '1';

async function init() {
  try {
    await Promise.all([
      loadHeroCar(),
      highway.loadTrafficModels ? highway.loadTrafficModels() : Promise.resolve(),
    ]);
    renderFrame(0.0);
    window.__READY__ = true;

    if (!IS_HEADLESS) {
      let t = 0;
      let playing = true;
      window.addEventListener('keydown', (e) => {
        if (e.code === 'Space') playing = !playing;
        if (e.code === 'ArrowRight') { t = (t + 0.25) % DURATION; renderFrame(t); }
        if (e.code === 'ArrowLeft') { t = (t - 0.25 + DURATION) % DURATION; renderFrame(t); }
      });
      const step = () => {
        if (playing) {
          t = (t + 1 / 30) % DURATION;
          renderFrame(t);
        }
        setTimeout(step, 33);
      };
      step();
    }
  } catch (err) {
    console.error('INIT_ERROR:', err);
    window.__INIT_ERROR__ = String(err?.stack || err);
  }
}

init();

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const ASSETS = {
  ferrari: { path: '../../references/ferrari.glb', scale: 1.0, rotY: Math.PI * 0.16, pos: new THREE.Vector3(0.95, 0, -0.35) },
  skyline: { path: '../../models/skyline_r34/skyline_r34.glb', scale: 1.0, rotY: Math.PI * 0.16, pos: new THREE.Vector3(0.95, 0, -0.35) },
  walle: { path: '../../models/walle/walle.glb', scale: 1.35, rotY: Math.PI * 0.14, pos: new THREE.Vector3(0.85, 0, -0.15) },
  rb20: { path: '../../models/rb20/rb20.glb', scale: 0.95, rotY: Math.PI * 0.16, pos: new THREE.Vector3(1.1, 0, -0.45) },
};

const PRESETS = {
  1: { pos: new THREE.Vector3(-0.35, 1.52, 6.65), target: new THREE.Vector3(0.55, 0.82, -0.25) },
  2: { pos: new THREE.Vector3(-1.55, 0.72, 4.95), target: new THREE.Vector3(0.35, 0.75, -0.15) },
  3: { pos: new THREE.Vector3(-1.35, 1.32, 2.35), target: new THREE.Vector3(-1.35, 1.05, 0.45) },
};

const params = new URLSearchParams(window.location.search);
const state = {
  rawMode: params.get('raw') === '1',
  asset: params.get('asset') || 'ferrari',
  preset: Number(params.get('preset') || '1'),
  time: 0,
  manualSeek: false,
};

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.08;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x1f1924, 0.032);

const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.05, 120);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.495;

function applyPreset(id) {
  const p = PRESETS[id] || PRESETS[1];
  camera.position.copy(p.pos);
  controls.target.copy(p.target);
  controls.update();
}
applyPreset(state.preset);

// Dramatic golden-hour / virtual-production cyclorama sky dome
const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  depthWrite: false,
  uniforms: {
    uHorizon: { value: new THREE.Color('#ee914a') },
    uZenith: { value: new THREE.Color('#131b30') },
    uGround: { value: new THREE.Color('#16141a') },
    uSunDir: { value: new THREE.Vector3(-0.55, 0.16, -0.82).normalize() },
  },
  vertexShader: `
    varying vec3 vDir;
    void main() {
      vDir = normalize(position);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: `
    varying vec3 vDir;
    uniform vec3 uHorizon, uZenith, uGround, uSunDir;
    void main() {
      float h = clamp(vDir.y, -1.0, 1.0);
      vec3 col = h >= 0.0
        ? mix(uHorizon, uZenith, pow(h, 0.52))
        : mix(uHorizon * 0.35, uGround, clamp(-h * 3.0, 0.0, 1.0));
      float sun = max(dot(normalize(vDir), uSunDir), 0.0);
      col += vec3(1.0, 0.72, 0.38) * pow(sun, 22.0) * 0.65;
      col += vec3(1.0, 0.90, 0.72) * pow(sun, 220.0) * 0.95;
      gl_FragColor = vec4(col, 1.0);
    }
  `,
});
scene.add(new THREE.Mesh(new THREE.SphereGeometry(55, 48, 24), skyMat));

// Studio floor + toggleable Shadow Catcher plane
const baseFloor = new THREE.Mesh(
  new THREE.CircleGeometry(30, 64),
  new THREE.MeshStandardMaterial({ color: '#1b1d24', roughness: 0.42, metalness: 0.18 })
);
baseFloor.rotation.x = -Math.PI / 2;
baseFloor.position.y = -0.004;
baseFloor.receiveShadow = true;
scene.add(baseFloor);

const grid = new THREE.GridHelper(24, 24, '#5a4a4e', '#2c2934');
grid.position.y = -0.001;
grid.material.transparent = true;
grid.material.opacity = 0.28;
scene.add(grid);

const shadowCatcher = new THREE.Mesh(
  new THREE.PlaneGeometry(24, 24),
  new THREE.ShadowMaterial({ opacity: 0.58 })
);
shadowCatcher.rotation.x = -Math.PI / 2;
shadowCatcher.position.y = 0.001;
shadowCatcher.receiveShadow = true;
scene.add(shadowCatcher);

// Lights matching the sunset sky dome
const sunLight = new THREE.DirectionalLight('#ffd19a', 3.4);
sunLight.position.set(-5.5, 4.2, -5.0);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.near = 0.5;
sunLight.shadow.camera.far = 22;
sunLight.shadow.camera.left = -6;
sunLight.shadow.camera.right = 6;
sunLight.shadow.camera.top = 6;
sunLight.shadow.camera.bottom = -6;
sunLight.shadow.bias = -0.0005;
scene.add(sunLight);

const fillLight = new THREE.HemisphereLight('#8ab4ff', '#3a2b24', 0.9);
scene.add(fillLight);

const rimLight = new THREE.SpotLight('#ff9a52', 26, 20, Math.PI * 0.35, 0.55, 1.2);
rimLight.position.set(-2.6, 3.4, -3.6);
scene.add(rimLight);

// Subtle background truss / virtual LED frame hints
const archMat = new THREE.MeshStandardMaterial({ color: '#141720', roughness: 0.5, metalness: 0.6 });
const pillarL = new THREE.Mesh(new THREE.BoxGeometry(0.18, 4.6, 0.18), archMat);
pillarL.position.set(-4.6, 2.3, -4.6);
const pillarR = pillarL.clone();
pillarR.position.set(4.6, 2.3, -4.6);
scene.add(pillarL, pillarR);

// Built-in animated green-screen actor canvas (uneven green + tracking X markers + green bounce spill)
const actorCanvas = document.createElement('canvas');
actorCanvas.width = 512;
actorCanvas.height = 640;
const actx = actorCanvas.getContext('2d');
const demoTex = new THREE.CanvasTexture(actorCanvas);
demoTex.colorSpace = THREE.SRGBColorSpace;

function drawMarker(ctx, x, y, r = 13) {
  ctx.save();
  ctx.lineWidth = 6;
  ctx.strokeStyle = '#091b0a';
  ctx.beginPath(); ctx.moveTo(x - r, y - r); ctx.lineTo(x + r, y + r); ctx.moveTo(x + r, y - r); ctx.lineTo(x - r, y + r); ctx.stroke();
  ctx.lineWidth = 3;
  ctx.strokeStyle = '#eaffeb';
  ctx.beginPath(); ctx.moveTo(x - r, y - r); ctx.lineTo(x + r, y + r); ctx.moveTo(x + r, y - r); ctx.lineTo(x - r, y + r); ctx.stroke();
  ctx.restore();
}

function renderDemoActor(t) {
  const w = actorCanvas.width;
  const h = actorCanvas.height;
  // Unevenly lit green screen studio cyclorama
  const gGrad = actx.createRadialGradient(w * 0.5, h * 0.42, 40, w * 0.5, h * 0.45, h * 0.65);
  gGrad.addColorStop(0, '#1bd433');
  gGrad.addColorStop(0.7, '#11b526');
  gGrad.addColorStop(1, '#0c8b1b');
  actx.fillStyle = gGrad;
  actx.fillRect(0, 0, w, h);

  // Corner tracking markers ("X")
  drawMarker(actx, 54, 58);
  drawMarker(actx, w - 54, 58);
  drawMarker(actx, 54, h - 72);
  drawMarker(actx, w - 54, h - 72);

  const bob = Math.sin(t * 2.2) * 5;
  const wave = Math.sin(t * 2.8) * 0.24;

  // Standing cyber-pilot / director figure
  actx.save();
  actx.translate(w * 0.5, h * 0.94);

  // Legs
  actx.fillStyle = '#1b202b';
  actx.fillRect(-52, -230, 38, 224);
  actx.fillRect(14, -230, 38, 224);
  // Boots
  actx.fillStyle = '#0e1118';
  actx.beginPath(); actx.roundRect(-62, -24, 56, 26, 8); actx.fill();
  actx.beginPath(); actx.roundRect(10, -24, 56, 26, 8); actx.fill();

  // Left arm (relaxed)
  actx.save();
  actx.translate(-76, -390 + bob);
  actx.rotate(0.18 + Math.sin(t * 1.4) * 0.05);
  actx.fillStyle = '#252c3b';
  actx.beginPath(); actx.roundRect(-24, 0, 38, 175, 18); actx.fill();
  actx.restore();

  // Right arm (subtle waving gesture toward camera/car)
  actx.save();
  actx.translate(74, -390 + bob);
  actx.rotate(-0.55 + wave);
  actx.fillStyle = '#2d3648';
  actx.beginPath(); actx.roundRect(-14, 0, 38, 165, 18); actx.fill();
  // Orange cuff detail
  actx.fillStyle = '#e58842';
  actx.fillRect(-13, 132, 36, 10);
  actx.restore();

  // Torso jacket with realistic key shading & studio readability
  const coatGrad = actx.createLinearGradient(-90, 0, 90, 0);
  coatGrad.addColorStop(0, '#3e6242');   // subtle left green bounce spill
  coatGrad.addColorStop(0.15, '#3b4a68');
  coatGrad.addColorStop(0.65, '#596b8c');
  coatGrad.addColorStop(0.90, '#786870');
  coatGrad.addColorStop(1, '#3d6640');   // subtle right green bounce spill
  actx.fillStyle = coatGrad;
  actx.beginPath();
  actx.moveTo(-78, -408 + bob);
  actx.quadraticCurveTo(0, -432 + bob, 78, -408 + bob);
  actx.lineTo(66, -210 + bob);
  actx.lineTo(-66, -210 + bob);
  actx.closePath();
  actx.fill();

  // Jacket lapel / center zipper highlight
  actx.strokeStyle = '#9aa8bf';
  actx.lineWidth = 4;
  actx.beginPath(); actx.moveTo(0, -416 + bob); actx.lineTo(0, -212 + bob); actx.stroke();

  // Chest strap & orange badge
  actx.strokeStyle = '#1b2333';
  actx.lineWidth = 10;
  actx.beginPath(); actx.moveTo(-48, -402 + bob); actx.lineTo(42, -230 + bob); actx.stroke();
  actx.fillStyle = '#f59e42';
  actx.fillRect(-46, -346 + bob, 28, 14);

  // Helmet / head
  const hGrad = actx.createRadialGradient(16, -495 + bob, 8, 0, -482 + bob, 68);
  hGrad.addColorStop(0, '#eef2f7');
  hGrad.addColorStop(0.55, '#8e9cb2');
  hGrad.addColorStop(0.88, '#415c48'); // green rim spill
  hGrad.addColorStop(1, '#2a6634');
  actx.fillStyle = hGrad;
  actx.beginPath();
  actx.ellipse(0, -484 + bob, 58, 66, 0, 0, Math.PI * 2);
  actx.fill();

  // Reflective cyan visor
  const vGrad = actx.createLinearGradient(-44, -504 + bob, 44, -468 + bob);
  vGrad.addColorStop(0, '#0a2540');
  vGrad.addColorStop(0.5, '#1b6d9e');
  vGrad.addColorStop(1, '#7de0ff');
  actx.fillStyle = vGrad;
  actx.beginPath();
  actx.ellipse(6, -482 + bob, 44, 21, -0.05, 0, Math.PI * 2);
  actx.fill();

  actx.restore();
  demoTex.needsUpdate = true;
}

renderDemoActor(0.35);

// YCbCr Green-Screen Key + Despill + Edge Light-Wrap Shader
const keyMat = new THREE.ShaderMaterial({
  transparent: true,
  side: THREE.DoubleSide,
  depthWrite: true,
  uniforms: {
    uMap: { value: demoTex },
    uKeyColor: { value: new THREE.Color('#14c72a') },
    uSimilarity: { value: 0.24 },
    uSmoothness: { value: 0.09 },
    uDespill: { value: 0.90 },
    uLightWrap: { value: 0.55 },
    uWrapColor: { value: new THREE.Color('#ffaa5c') },
    uRawMode: { value: state.rawMode ? 1.0 : 0.0 },
  },
  vertexShader: `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: `
    varying vec2 vUv;
    uniform sampler2D uMap;
    uniform vec3 uKeyColor, uWrapColor;
    uniform float uSimilarity, uSmoothness, uDespill, uLightWrap, uRawMode;

    vec2 rgb2cbcr(vec3 c) {
      float cb = -0.168736 * c.r - 0.331264 * c.g + 0.5 * c.b + 0.5;
      float cr =  0.5 * c.r - 0.418688 * c.g - 0.081312 * c.b + 0.5;
      return vec2(cb, cr);
    }

    void main() {
      vec4 tex = texture2D(uMap, vUv);
      if (uRawMode > 0.5) {
        gl_FragColor = vec4(tex.rgb, 1.0);
        return;
      }
      // Key in perceptual sRGB space so dark neutral cloth stays opaque while green screens cleanly
      vec3 srgb = pow(max(tex.rgb, 0.0), vec3(1.0 / 2.2));
      vec3 keySrgb = pow(max(uKeyColor, 0.0), vec3(1.0 / 2.2));
      float greenExcess = srgb.g - max(srgb.r, srgb.b);
      vec2 chroma = rgb2cbcr(srgb);
      vec2 keyChroma = rgb2cbcr(keySrgb);
      float dist = distance(chroma, keyChroma);
      float alphaCbCr = smoothstep(uSimilarity, uSimilarity + max(uSmoothness, 0.001), dist);
      float alphaDiff = 1.0 - smoothstep(0.14, 0.34, greenExcess);
      float alpha = max(alphaCbCr, alphaDiff);
      if (alpha < 0.02) discard;

      // Analytical green despill (in sRGB-balanced linear space)
      vec3 col = tex.rgb;
      float avgRB = 0.5 * (col.r + col.b);
      float spillAmt = max(col.g - max(col.r, col.b), 0.0);
      col.g = mix(col.g, min(col.g, avgRB + 0.01), uDespill);
      col += vec3(spillAmt * 0.06, 0.0, spillAmt * 0.04) * uDespill;

      // Edge light-wrap from warm sunset sky behind actor
      float edgeMask = 1.0 - smoothstep(0.08, 0.92, alpha);
      col += uWrapColor * edgeMask * uLightWrap * 0.85;

      // Match dusk scene warmth slightly
      col *= mix(vec3(0.86, 0.88, 0.96), vec3(1.06, 0.96, 0.86), vUv.x * 0.5 + 0.25);

      gl_FragColor = vec4(col, alpha);
    }
  `,
});

const actorPlane = new THREE.Mesh(new THREE.PlaneGeometry(1.68, 2.10), keyMat);
actorPlane.position.set(-1.35, 1.05, 0.52);
actorPlane.rotation.y = 0.22;
actorPlane.name = 'GreenScreenActor';
scene.add(actorPlane);

// Soft ground contact shadow blob under actor (hidden in raw mode)
const contactTexCanvas = document.createElement('canvas');
contactTexCanvas.width = 128; contactTexCanvas.height = 128;
const cctx = contactTexCanvas.getContext('2d');
const cgrad = cctx.createRadialGradient(64, 64, 6, 64, 64, 60);
cgrad.addColorStop(0, 'rgba(0,0,0,0.62)');
cgrad.addColorStop(1, 'rgba(0,0,0,0)');
cctx.fillStyle = cgrad; cctx.fillRect(0, 0, 128, 128);
const actorShadow = new THREE.Mesh(
  new THREE.PlaneGeometry(1.35, 0.90),
  new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(contactTexCanvas), transparent: true, depthWrite: false })
);
actorShadow.rotation.x = -Math.PI / 2;
actorShadow.position.set(-1.35, 0.005, 0.52);
scene.add(actorShadow);

// GLTF + Draco loader
const dracoLoader = new DRACOLoader();
dracoLoader.setDecoderPath('../../vendor/three/examples/jsm/libs/draco/gltf/');
const gltfLoader = new GLTFLoader();
gltfLoader.setDRACOLoader(dracoLoader);

let heroGroup = null;
async function loadAsset(key) {
  const spec = ASSETS[key] || ASSETS.ferrari;
  window.__ready = false;
  if (heroGroup) {
    scene.remove(heroGroup);
    heroGroup = null;
  }
  const gltf = await gltfLoader.loadAsync(spec.path);
  const root = gltf.scene;
  root.scale.setScalar(spec.scale);
  root.rotation.y = spec.rotY;
  root.updateMatrixWorld(true);

  const box = new THREE.Box3().setFromObject(root);
  root.position.set(
    spec.pos.x - (box.min.x + box.max.x) * 0.5,
    -box.min.y,
    spec.pos.z - (box.min.z + box.max.z) * 0.5
  );
  root.traverse((obj) => {
    if (obj.isMesh) {
      obj.castShadow = true;
      obj.receiveShadow = true;
      if (obj.material) {
        const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
        for (const m of mats) {
          if (m.map) m.map.anisotropy = Math.min(16, renderer.capabilities.getMaxAnisotropy());
          if (key === 'ferrari' && m.name === 'Body_Color') {
            m.metalness = 0.35; m.roughness = 0.22;
            if ('clearcoat' in m) { m.clearcoat = 1.0; m.clearcoatRoughness = 0.04; }
          }
        }
      }
    }
  });
  scene.add(root);
  heroGroup = root;
  state.asset = key;
  renderer.render(scene, camera);
  window.__ready = true;
}

// UI wiring
const hud = document.getElementById('hud');
const modeLabel = document.getElementById('modeLabel');
const toggleRawBtn = document.getElementById('toggleRawBtn');
const assetSelect = document.getElementById('assetSelect');
const sourceSelect = document.getElementById('sourceSelect');
const fileInput = document.getElementById('fileInput');
const shadowToggle = document.getElementById('shadowToggle');

if (params.get('hud') === '0') hud.classList.add('hidden');
assetSelect.value = state.asset;

function syncRawUI() {
  keyMat.uniforms.uRawMode.value = state.rawMode ? 1.0 : 0.0;
  actorShadow.visible = !state.rawMode;
  if (state.rawMode) {
    modeLabel.textContent = 'Raw Green Screen ("Ijo-Ijo")';
    toggleRawBtn.textContent = 'Mode: Raw Green Screen ("Ijo-Ijo")';
    toggleRawBtn.className = 'raw';
  } else {
    modeLabel.textContent = 'Keyed + Despill + LightWrap';
    toggleRawBtn.textContent = 'Mode: Keyed CGI Composite';
    toggleRawBtn.className = 'active';
  }
}
syncRawUI();

toggleRawBtn.addEventListener('click', () => { state.rawMode = !state.rawMode; syncRawUI(); });
assetSelect.addEventListener('change', () => loadAsset(assetSelect.value));
shadowToggle.addEventListener('change', () => { shadowCatcher.visible = shadowToggle.checked; });

function bindSlider(id, valId, uniformKey) {
  const s = document.getElementById(id);
  const v = document.getElementById(valId);
  s.addEventListener('input', () => {
    const num = Number(s.value);
    v.textContent = num.toFixed(2);
    keyMat.uniforms[uniformKey].value = num;
  });
}
bindSlider('simSlider', 'simVal', 'uSimilarity');
bindSlider('smoothSlider', 'smoothVal', 'uSmoothness');
bindSlider('despillSlider', 'despillVal', 'uDespill');
bindSlider('wrapSlider', 'wrapVal', 'uLightWrap');

document.querySelectorAll('button[data-preset]').forEach((b) => {
  b.addEventListener('click', () => applyPreset(Number(b.dataset.preset)));
});

let externalMediaEl = null;
function stopExternalMedia() {
  if (externalMediaEl && externalMediaEl.srcObject) {
    externalMediaEl.srcObject.getTracks().forEach((tr) => tr.stop());
  }
  externalMediaEl = null;
}

sourceSelect.addEventListener('change', async () => {
  stopExternalMedia();
  if (sourceSelect.value === 'demo') {
    keyMat.uniforms.uMap.value = demoTex;
  } else if (sourceSelect.value === 'webcam') {
    const video = document.createElement('video');
    video.autoplay = true; video.muted = true; video.playsInline = true;
    video.srcObject = await navigator.mediaDevices.getUserMedia({ video: true });
    externalMediaEl = video;
    keyMat.uniforms.uMap.value = new THREE.VideoTexture(video);
  }
});

fileInput.addEventListener('change', () => {
  const file = fileInput.files?.[0];
  if (!file) return;
  stopExternalMedia();
  const url = URL.createObjectURL(file);
  if (file.type.startsWith('video/')) {
    const video = document.createElement('video');
    video.src = url; video.loop = true; video.muted = true; video.playsInline = true;
    video.play();
    externalMediaEl = video;
    const vt = new THREE.VideoTexture(video);
    vt.colorSpace = THREE.SRGBColorSpace;
    keyMat.uniforms.uMap.value = vt;
  } else {
    new THREE.TextureLoader().load(url, (tex) => {
      tex.colorSpace = THREE.SRGBColorSpace;
      keyMat.uniforms.uMap.value = tex;
    });
  }
});

window.addEventListener('keydown', (e) => {
  if (e.key === 'h' || e.key === 'H') hud.classList.toggle('hidden');
  if (e.key === '1' || e.key === '2' || e.key === '3') applyPreset(Number(e.key));
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// Deterministic hooks for headless capture / verification
window.seek = (t) => {
  state.manualSeek = true;
  state.time = Number(t) || 0;
  renderDemoActor(state.time);
  controls.update();
  renderer.render(scene, camera);
};

window.setStageState = async (opts = {}) => {
  if (typeof opts.rawMode === 'boolean') { state.rawMode = opts.rawMode; syncRawUI(); }
  if (typeof opts.hud === 'boolean') hud.classList.toggle('hidden', !opts.hud);
  if (opts.preset) applyPreset(Number(opts.preset));
  if (opts.asset && opts.asset !== state.asset) await loadAsset(opts.asset);
  if (typeof opts.t === 'number') renderDemoActor(opts.t);
  renderer.render(scene, camera);
};

let startMs = performance.now();
function animate() {
  requestAnimationFrame(animate);
  if (!state.manualSeek && sourceSelect.value === 'demo' && !externalMediaEl) {
    renderDemoActor((performance.now() - startMs) * 0.001);
  }
  controls.update();
  renderer.render(scene, camera);
}

loadAsset(state.asset).then(() => {
  animate();
});

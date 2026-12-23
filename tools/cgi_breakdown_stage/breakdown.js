import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const ASSETS = {
  ferrari: { path: '../../references/ferrari.glb', scale: 1.0, rotY: Math.PI * 0.68 },
  skyline: { path: '../../models/skyline_r34/skyline_r34.glb', scale: 1.0, rotY: Math.PI * 0.22 },
  walle: { path: '../../models/walle/walle.glb', scale: 1.35, rotY: Math.PI * 0.18 },
  rb20: { path: '../../models/rb20/rb20.glb', scale: 0.95, rotY: Math.PI * 0.22 },
};

const PASTEL_COLORS = ['#52c78f', '#73b870', '#3dae9e', '#d67094', '#857adc', '#5ca8e0', '#e6945c', '#dbc761'];
const MINT_COLORS = ['#2ea86b', '#57cc8f', '#85e0ad', '#298a70', '#42bda3', '#6bb380'];

const PASS_NAMES = {
  wireframe: 'Wireframe',
  zebra: 'Zebra Reflection',
  clay: 'Grey Clay',
  pastel: 'Pastel Part-ID Clay',
  mint: 'Mint-Green Clay',
  matcap: 'MatCap Sculpt Clay',
  final: 'Final PBR',
};

const params = new URLSearchParams(window.location.search);
const state = {
  asset: params.get('asset') || 'ferrari',
  mode: params.get('mode') || '5band',
  leftPass: params.get('left') || 'mint',
  rightPass: params.get('right') || 'final',
  wipe: 0.50,
  tilt: 0.14,
  explode: 0.0,
  autoReel: false,
  manualSeek: false,
  time: 0,
};

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.72;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color('#11151d');
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.45;

const camera = new THREE.PerspectiveCamera(38, window.innerWidth / window.innerHeight, 0.05, 100);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.495;

// Balanced studio softbox lighting (sculpted contrast, zero highlight blowout)
const keyLight = new THREE.DirectionalLight('#fff5e8', 1.65);
keyLight.position.set(4.5, 6.0, 5.0);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(2048, 2048);
keyLight.shadow.camera.left = -5; keyLight.shadow.camera.right = 5;
keyLight.shadow.camera.top = 5; keyLight.shadow.camera.bottom = -5;
keyLight.shadow.bias = -0.0005;
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight('#a8c8ff', 0.55);
fillLight.position.set(-5.0, 3.2, 2.5);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight('#ffffff', 0.85);
rimLight.position.set(-1.5, 4.0, -5.5);
scene.add(rimLight);

scene.add(new THREE.HemisphereLight('#8aa4d0', '#181c22', 0.30));

const floor = new THREE.Mesh(
  new THREE.CircleGeometry(28, 64),
  new THREE.MeshStandardMaterial({ color: '#1d222c', roughness: 0.72, metalness: 0.08 })
);
floor.rotation.x = -Math.PI / 2;
floor.position.y = -0.002;
floor.receiveShadow = true;
scene.add(floor);

// Procedural Sculpting MatCap Texture (warm terracotta-grey clay sphere with rim highlight)
function createMatCapTexture() {
  const s = 256;
  const c = document.createElement('canvas');
  c.width = s; c.height = s;
  const g = c.getContext('2d');
  const base = g.createRadialGradient(s * 0.38, s * 0.30, 8, s * 0.5, s * 0.5, s * 0.5);
  base.addColorStop(0.0, '#ffe8dc');
  base.addColorStop(0.28, '#c78c76');
  base.addColorStop(0.68, '#7a4f44');
  base.addColorStop(0.92, '#3a2a2c');
  base.addColorStop(1.0, '#9fb6c8'); // soft studio rim
  g.fillStyle = base;
  g.fillRect(0, 0, s, s);
  const spec = g.createRadialGradient(s * 0.34, s * 0.24, 2, s * 0.34, s * 0.24, s * 0.16);
  spec.addColorStop(0, 'rgba(255,250,245,0.65)');
  spec.addColorStop(1, 'rgba(255,250,245,0.0)');
  g.fillStyle = spec;
  g.fillRect(0, 0, s, s);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

const zebraMat = new THREE.ShaderMaterial({
  side: THREE.DoubleSide,
  vertexShader: `
    varying vec3 vWorldNormal;
    varying vec3 vWorldPos;
    void main() {
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vWorldPos = wp.xyz;
      vWorldNormal = normalize(mat3(modelMatrix) * normal);
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `,
  fragmentShader: `
    varying vec3 vWorldNormal;
    varying vec3 vWorldPos;
    void main() {
      vec3 N = normalize(vWorldNormal);
      vec3 V = normalize(cameraPosition - vWorldPos);
      vec3 R = reflect(-V, N);
      float s = sin(R.y * 22.0);
      float stripe = smoothstep(-0.10, 0.10, s);
      vec3 col = mix(vec3(0.03, 0.035, 0.045), vec3(0.95, 0.96, 0.98), stripe);
      gl_FragColor = vec4(col, 1.0);
    }
  `,
});

const clayMat = new THREE.MeshStandardMaterial({ color: '#c4c8cf', roughness: 0.72, metalness: 0.0, side: THREE.DoubleSide });
const matcapMat = new THREE.MeshMatcapMaterial({ matcap: createMatCapTexture(), side: THREE.DoubleSide });
const wireBaseMat = new THREE.MeshBasicMaterial({ color: '#0c1018', polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
const wireOverlayMat = new THREE.MeshBasicMaterial({ color: '#6ee0ff', wireframe: true, transparent: true, opacity: 0.72 });

const pastelMats = PASTEL_COLORS.map((hex) => new THREE.MeshStandardMaterial({ color: hex, roughness: 0.65, metalness: 0.0, side: THREE.DoubleSide }));
const mintMats = MINT_COLORS.map((hex) => new THREE.MeshStandardMaterial({ color: hex, roughness: 0.64, metalness: 0.0, side: THREE.DoubleSide }));

// Multi-target offscreen render targets
const makeRT = () => new THREE.WebGLRenderTarget(
  Math.max(1, Math.floor(window.innerWidth * renderer.getPixelRatio())),
  Math.max(1, Math.floor(window.innerHeight * renderer.getPixelRatio())),
  { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }
);
const rts = [makeRT(), makeRT(), makeRT(), makeRT(), makeRT()];

const compMat = new THREE.ShaderMaterial({
  uniforms: {
    t0: { value: rts[0].texture },
    t1: { value: rts[1].texture },
    t2: { value: rts[2].texture },
    t3: { value: rts[3].texture },
    t4: { value: rts[4].texture },
    uMode: { value: 0 }, // 0=5band, 1=2layer, 2=single
    uWipe: { value: 0.5 },
    uTilt: { value: 0.14 },
  },
  vertexShader: `
    varying vec2 vUv;
    void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }
  `,
  fragmentShader: `
    varying vec2 vUv;
    uniform sampler2D t0, t1, t2, t3, t4;
    uniform int uMode;
    uniform float uWipe, uTilt;

    void main() {
      float u = clamp(vUv.x + uTilt * (vUv.y - 0.5), 0.0, 1.0);
      vec3 col;
      float line = 0.0;
      if (uMode == 2) {
        col = texture2D(t0, vUv).rgb;
      } else if (uMode == 1) {
        float w = uWipe;
        col = u < w ? texture2D(t0, vUv).rgb : texture2D(t1, vUv).rgb;
        line = 1.0 - smoothstep(0.0, 0.0022, abs(u - w));
      } else {
        float d = u;
        float b1 = 0.27, b2 = 0.36, b3 = 0.45, b4 = 0.54;
        if (d < b1) col = texture2D(t0, vUv).rgb;
        else if (d < b2) col = texture2D(t1, vUv).rgb;
        else if (d < b3) col = texture2D(t2, vUv).rgb;
        else if (d < b4) col = texture2D(t3, vUv).rgb;
        else col = texture2D(t4, vUv).rgb;
        line = max(line, 1.0 - smoothstep(0.0, 0.0020, abs(u - b1)));
        line = max(line, 1.0 - smoothstep(0.0, 0.0020, abs(u - b2)));
        line = max(line, 1.0 - smoothstep(0.0, 0.0020, abs(u - b3)));
        line = max(line, 1.0 - smoothstep(0.0, 0.0020, abs(u - b4)));
      }
      col = mix(col, vec3(0.45, 0.94, 0.80), line * 0.92);
      gl_FragColor = vec4(col, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }
  `,
});
const compScene = new THREE.Scene();
const compQuad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), compMat);
compQuad.frustumCulled = false;
compScene.add(compQuad);
const compCam = new THREE.Camera();

const dracoLoader = new DRACOLoader();
dracoLoader.setDecoderPath('../../vendor/three/examples/jsm/libs/draco/gltf/');
const gltfLoader = new GLTFLoader();
gltfLoader.setDRACOLoader(dracoLoader);

let heroRoot = null;
let heroMeshes = [];
let wireOverlays = [];
let modelRadius = 2.0;

function applyCameraPreset(id) {
  const r = modelRadius;
  const target = new THREE.Vector3(r * 0.25, r * 0.26, 0);
  if (id === 2) camera.position.set(r * 2.55, r * 0.52, r * 0.08);
  else if (id === 3) camera.position.set(r * 0.20, r * 0.56, r * 2.55);
  else if (id === 4) camera.position.set(-r * 1.65, r * 0.95, -r * 1.95);
  else camera.position.set(r * 1.75, r * 0.85, r * 1.95);
  controls.target.copy(target);
  controls.update();
}

function updateExplode(amount) {
  state.explode = amount;
  if (!heroRoot) return;
  for (const item of heroMeshes) {
    item.mesh.position.copy(item.origPos).addScaledVector(item.explodeDirLocal, amount * modelRadius * 0.36);
  }
}

async function loadAsset(key) {
  window.__ready = false;
  if (heroRoot) {
    scene.remove(heroRoot);
    wireOverlays = [];
    heroMeshes = [];
    heroRoot = null;
  }
  const spec = ASSETS[key] || ASSETS.ferrari;
  const gltf = await gltfLoader.loadAsync(spec.path);
  const root = gltf.scene;
  root.scale.setScalar(spec.scale);
  root.rotation.y = spec.rotY;
  root.updateMatrixWorld(true);

  const box = new THREE.Box3().setFromObject(root);
  const size = box.getSize(new THREE.Vector3());
  const centerWorld = box.getCenter(new THREE.Vector3());
  root.position.set(-centerWorld.x, -box.min.y, -centerWorld.z);
  root.updateMatrixWorld(true);

  const groundedBox = new THREE.Box3().setFromObject(root);
  const groundedCenter = groundedBox.getCenter(new THREE.Vector3());
  modelRadius = Math.max(size.x, size.y, size.z, 1.5) * 0.62;

  const foundMeshes = [];
  root.traverse((o) => {
    if (o.isMesh && o.geometry) foundMeshes.push(o);
  });

  const list = [];
  for (const o of foundMeshes) {
    o.castShadow = true;
    o.receiveShadow = true;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    mats.forEach((m) => {
      if (m.map) m.map.anisotropy = Math.min(16, renderer.capabilities.getMaxAnisotropy());
      if (key === 'ferrari' && m.name === 'Body_Color') {
        m.metalness = 0.32; m.roughness = 0.22;
        if ('clearcoat' in m) { m.clearcoat = 1.0; m.clearcoatRoughness = 0.03; }
      }
    });
    // Geometry center in world space (fixes sub-meshes whose local origin is 0,0,0)
    const mb = new THREE.Box3().setFromObject(o);
    const mc = mb.getCenter(new THREE.Vector3());
    const dirW = mc.clone().sub(groundedCenter);
    if (dirW.lengthSq() < 1e-6) dirW.set(0, 1, 0);
    else dirW.normalize();
    const upBias = Math.max(0, (mc.y - groundedCenter.y) / Math.max(size.y * 0.5, 0.1));
    dirW.set(dirW.x, dirW.y * 0.65 + 0.35 + upBias * 0.45, dirW.z).normalize();

    // Convert direction vector into parent's local frame (ignoring translation)
    const invParent = new THREE.Matrix4().copy(o.parent.matrixWorld).invert();
    const dirLocal = dirW.clone().transformDirection(invParent).normalize();

    // Wireframe overlay child added AFTER traverse to prevent infinite recursion
    const wf = new THREE.Mesh(o.geometry, wireOverlayMat);
    wf.visible = false;
    wf.renderOrder = 2;
    o.add(wf);
    wireOverlays.push(wf);

    list.push({
      mesh: o,
      origMat: o.material,
      origPos: o.position.clone(),
      explodeDirLocal: dirLocal,
      idx: list.length,
    });
  }
  heroMeshes = list;
  heroRoot = root;
  scene.add(root);
  state.asset = key;
  updateExplode(state.explode);
  applyCameraPreset(1);
  renderFrame();
  window.__ready = true;
}

function renderSinglePass(passName, target) {
  const prevBg = scene.background;
  const prevFloorVis = floor.visible;
  if (passName === 'wireframe' || passName === 'zebra') {
    scene.background = new THREE.Color('#0c1018');
    floor.visible = false;
  } else {
    scene.background = new THREE.Color('#0e121a');
    floor.visible = true;
  }

  for (const wf of wireOverlays) wf.visible = (passName === 'wireframe');
  for (const item of heroMeshes) {
    if (passName === 'wireframe') item.mesh.material = wireBaseMat;
    else if (passName === 'zebra') item.mesh.material = zebraMat;
    else if (passName === 'clay') item.mesh.material = clayMat;
    else if (passName === 'pastel') item.mesh.material = pastelMats[item.idx % pastelMats.length];
    else if (passName === 'mint') item.mesh.material = mintMats[item.idx % mintMats.length];
    else if (passName === 'matcap') item.mesh.material = matcapMat;
    else item.mesh.material = item.origMat;
  }

  renderer.setRenderTarget(target);
  renderer.render(scene, camera);

  // Restore
  for (const wf of wireOverlays) wf.visible = false;
  scene.background = prevBg;
  floor.visible = prevFloorVis;
}

function renderFrame() {
  if (!heroRoot) return;
  compMat.uniforms.uWipe.value = state.wipe;
  compMat.uniforms.uTilt.value = state.tilt;

  if (state.mode === '5band') {
    compMat.uniforms.uMode.value = 0;
    const bandPasses = ['wireframe', 'zebra', 'clay', 'pastel', 'final'];
    bandPasses.forEach((p, i) => renderSinglePass(p, rts[i]));
  } else if (state.mode === '2layer') {
    compMat.uniforms.uMode.value = 1;
    renderSinglePass(state.leftPass, rts[0]);
    renderSinglePass(state.rightPass, rts[1]);
  } else {
    compMat.uniforms.uMode.value = 2;
    renderSinglePass(state.leftPass, rts[0]);
  }

  renderer.setRenderTarget(null);
  renderer.render(compScene, compCam);
}

// UI wiring
const hud = document.getElementById('hud');
const modeLabel = document.getElementById('modeLabel');
const bandLabels = document.getElementById('bandLabels');
const assetSelect = document.getElementById('assetSelect');
const modeSelect = document.getElementById('modeSelect');
const leftPass = document.getElementById('leftPass');
const rightPass = document.getElementById('rightPass');
const wipeSlider = document.getElementById('wipeSlider');
const wipeVal = document.getElementById('wipeVal');
const tiltSlider = document.getElementById('tiltSlider');
const tiltVal = document.getElementById('tiltVal');
const explodeSlider = document.getElementById('explodeSlider');
const explodeVal = document.getElementById('explodeVal');
const reelBtn = document.getElementById('reelBtn');

if (params.get('hud') === '0') hud.classList.add('hidden');
assetSelect.value = state.asset;
modeSelect.value = state.mode;
leftPass.value = state.leftPass;
rightPass.value = state.rightPass;

function syncLabels() {
  bandLabels.classList.toggle('hidden', state.mode !== '5band');
  if (state.mode === '5band') modeLabel.textContent = '5-Band Full Wipe';
  else if (state.mode === '2layer') modeLabel.textContent = `${PASS_NAMES[state.leftPass]} → ${PASS_NAMES[state.rightPass]}`;
  else modeLabel.textContent = PASS_NAMES[state.leftPass];
  wipeVal.textContent = `${Math.round(state.wipe * 100)}%`;
  tiltVal.textContent = state.tilt.toFixed(2);
  explodeVal.textContent = `${Math.round(state.explode * 100)}%`;
}
syncLabels();

assetSelect.addEventListener('change', () => loadAsset(assetSelect.value));
modeSelect.addEventListener('change', () => { state.mode = modeSelect.value; syncLabels(); renderFrame(); });
leftPass.addEventListener('change', () => { state.leftPass = leftPass.value; syncLabels(); renderFrame(); });
rightPass.addEventListener('change', () => { state.rightPass = rightPass.value; syncLabels(); renderFrame(); });
wipeSlider.addEventListener('input', () => { state.wipe = Number(wipeSlider.value) / 100; syncLabels(); renderFrame(); });
tiltSlider.addEventListener('input', () => { state.tilt = Number(tiltSlider.value); syncLabels(); renderFrame(); });
explodeSlider.addEventListener('input', () => { updateExplode(Number(explodeSlider.value) / 100); syncLabels(); renderFrame(); });
reelBtn.addEventListener('click', () => {
  state.autoReel = !state.autoReel;
  reelBtn.textContent = `Auto-Animate Reel: ${state.autoReel ? 'ON' : 'OFF'}`;
  reelBtn.classList.toggle('active', state.autoReel);
});
document.querySelectorAll('button[data-preset]').forEach((b) => {
  b.addEventListener('click', () => { applyCameraPreset(Number(b.dataset.preset)); renderFrame(); });
});

window.addEventListener('keydown', (e) => {
  if (e.key === 'h' || e.key === 'H') hud.classList.toggle('hidden');
  if (['1', '2', '3', '4'].includes(e.key)) { applyCameraPreset(Number(e.key)); renderFrame(); }
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  const w = Math.max(1, Math.floor(window.innerWidth * renderer.getPixelRatio()));
  const h = Math.max(1, Math.floor(window.innerHeight * renderer.getPixelRatio()));
  rts.forEach((rt) => rt.setSize(w, h));
  renderFrame();
});

// Deterministic hooks for CDP capture & MP4 export
window.seek = (t) => {
  state.manualSeek = true;
  state.time = Number(t) || 0;
  controls.update();
  renderFrame();
};

window.setBreakdownState = async (opts = {}) => {
  if (opts.asset && opts.asset !== state.asset) await loadAsset(opts.asset);
  if (opts.mode) { state.mode = opts.mode; modeSelect.value = opts.mode; }
  if (opts.leftPass) { state.leftPass = opts.leftPass; leftPass.value = opts.leftPass; }
  if (opts.rightPass) { state.rightPass = opts.rightPass; rightPass.value = opts.rightPass; }
  if (typeof opts.wipe === 'number') { state.wipe = opts.wipe; wipeSlider.value = String(Math.round(opts.wipe * 100)); }
  if (typeof opts.tilt === 'number') { state.tilt = opts.tilt; tiltSlider.value = String(opts.tilt); }
  if (typeof opts.explode === 'number') { updateExplode(opts.explode); explodeSlider.value = String(Math.round(opts.explode * 100)); }
  if (typeof opts.hud === 'boolean') hud.classList.toggle('hidden', !opts.hud);
  if (opts.preset) applyCameraPreset(Number(opts.preset));
  syncLabels();
  renderFrame();
};

let lastMs = performance.now();
function animate() {
  requestAnimationFrame(animate);
  const now = performance.now();
  const dt = Math.min(0.05, (now - lastMs) * 0.001);
  lastMs = now;
  if (!state.manualSeek && state.autoReel && heroRoot) {
    state.time += dt;
    heroRoot.rotation.y += dt * 0.45;
    state.wipe = 0.5 + 0.42 * Math.sin(state.time * 0.85);
    wipeSlider.value = String(Math.round(state.wipe * 100));
    updateExplode(0.22 + 0.22 * Math.sin(state.time * 0.55 - Math.PI * 0.5));
    explodeSlider.value = String(Math.round(state.explode * 100));
    syncLabels();
  }
  controls.update();
  renderFrame();
}

loadAsset(state.asset).then(() => animate());

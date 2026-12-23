import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const DEMO_ASSETS = {
  toycar: { label: 'ToyCar (CC0)', url: '../references/ToyCar.glb', normalizeSize: 3.8, rotationY: 0.55 },
  robot: { label: 'RobotExpressive (CC0)', url: '../references/RobotExpressive.glb', normalizeSize: 3.0, rotationY: 0.2 },
  rover: { label: 'Procedural Rover', url: null, normalizeSize: 3.8, rotationY: 0.55 },
};

const PASTEL_COLORS = ['#52c78f', '#73b870', '#3dae9e', '#d67094', '#857adc', '#5ca8e0', '#e6945c', '#dbc761'];
const MINT_COLORS = ['#2ea86b', '#57cc8f', '#85e0ad', '#298a70', '#42bda3', '#6bb380'];
const PASS_LABELS = {
  wireframe: 'WIREFRAME TOPOLOGY',
  zebra: 'ZEBRA CURVATURE',
  clay: 'GREY CLAY + AO',
  pastel: 'PASTEL PART-ID CLAY',
  mint: 'MINT-GREEN CLAY',
  matcap: 'MATCAP SCULPT CLAY',
  final: 'FINAL PBR BEAUTY',
};

const params = new URLSearchParams(window.location.search);
const isRenderMode = params.get('render') === '1';
if (isRenderMode) document.body.classList.add('render-mode');
if (params.get('hud') === '0') document.body.classList.add('hud-hidden');

// State
let project = null;
let selectedShotIdx = 0;
let currentTime = 0;
let playing = false;
let loop = true;
let freeCam = false;
let manualSeek = false;
let modeOverride = params.get('mode') || 'auto'; // auto | previs | clay | final
let customLook = {
  breakdown: 'single',
  leftPass: 'mint',
  rightPass: 'final',
  wipe: 0.5,
  tilt: 0.14,
  explode: 0.0,
  burnIn: true,
  proxyCage: true,
};

// Renderer & Scene
const canvas = document.getElementById('webgl');
const viewportEl = document.getElementById('viewport');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isRenderMode ? 1 : 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.78;

const scene = new THREE.Scene();
scene.background = new THREE.Color('#10141c');
scene.fog = new THREE.Fog('#10141c', 11, 26);
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.50;

const camera = new THREE.PerspectiveCamera(38, 16 / 9, 0.05, 120);
camera.position.set(4.6, 2.1, 4.9);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.495;

// Studio 3-point softbox lighting
const keyLight = new THREE.DirectionalLight('#fff5e8', 1.75);
keyLight.position.set(5.0, 6.5, 5.2);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(2048, 2048);
keyLight.shadow.camera.left = -6; keyLight.shadow.camera.right = 6;
keyLight.shadow.camera.top = 6; keyLight.shadow.camera.bottom = -6;
keyLight.shadow.bias = -0.0005;
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight('#9ec4ff', 0.60);
fillLight.position.set(-5.0, 3.0, 2.8);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight('#ffffff', 0.90);
rimLight.position.set(-1.5, 4.2, -5.8);
scene.add(rimLight);

scene.add(new THREE.HemisphereLight('#8aa4d0', '#181c22', 0.32));

const floor = new THREE.Mesh(
  new THREE.CircleGeometry(30, 64),
  new THREE.MeshStandardMaterial({ color: '#1b2029', roughness: 0.70, metalness: 0.10 })
);
floor.rotation.x = -Math.PI / 2;
floor.position.y = -0.002;
floor.receiveShadow = true;
scene.add(floor);

const grid = new THREE.GridHelper(18, 18, '#2d4b42', '#1d2430');
grid.position.y = 0.001;
grid.material.transparent = true;
grid.material.opacity = 0.55;
scene.add(grid);

// Shared diagnostic materials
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
  base.addColorStop(1.0, '#9fb6c8');
  g.fillStyle = base; g.fillRect(0, 0, s, s);
  const spec = g.createRadialGradient(s * 0.34, s * 0.24, 2, s * 0.34, s * 0.24, s * 0.16);
  spec.addColorStop(0, 'rgba(255,250,245,0.65)');
  spec.addColorStop(1, 'rgba(255,250,245,0.0)');
  g.fillStyle = spec; g.fillRect(0, 0, s, s);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

const zebraMat = new THREE.ShaderMaterial({
  side: THREE.DoubleSide,
  vertexShader: `
    varying vec3 vWN; varying vec3 vWP;
    void main() {
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vWP = wp.xyz; vWN = normalize(mat3(modelMatrix) * normal);
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `,
  fragmentShader: `
    varying vec3 vWN; varying vec3 vWP;
    void main() {
      vec3 R = reflect(-normalize(cameraPosition - vWP), normalize(vWN));
      float s = smoothstep(-0.10, 0.10, sin(R.y * 22.0));
      gl_FragColor = vec4(mix(vec3(0.03, 0.035, 0.045), vec3(0.95, 0.96, 0.98), s), 1.0);
    }
  `,
});
const clayMat = new THREE.MeshStandardMaterial({ color: '#c0c5cd', roughness: 0.72, metalness: 0.0, side: THREE.DoubleSide });
const matcapMat = new THREE.MeshMatcapMaterial({ matcap: createMatCapTexture(), side: THREE.DoubleSide });
const wireBaseMat = new THREE.MeshBasicMaterial({ color: '#0c1018', polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
const wireOverlayMat = new THREE.MeshBasicMaterial({ color: '#6ee0ff', wireframe: true, transparent: true, opacity: 0.72 });
const pastelMats = PASTEL_COLORS.map((h) => new THREE.MeshStandardMaterial({ color: h, roughness: 0.65, metalness: 0.0, side: THREE.DoubleSide }));
const mintMats = MINT_COLORS.map((h) => new THREE.MeshStandardMaterial({ color: h, roughness: 0.64, metalness: 0.0, side: THREE.DoubleSide }));

// Offscreen multi-pass targets
const makeRT = (w, h) => new THREE.WebGLRenderTarget(Math.max(1, w), Math.max(1, h), { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
let rts = [makeRT(1280, 720), makeRT(1280, 720), makeRT(1280, 720), makeRT(1280, 720), makeRT(1280, 720)];

const compMat = new THREE.ShaderMaterial({
  uniforms: {
    t0: { value: rts[0].texture },
    t1: { value: rts[1].texture },
    t2: { value: rts[2].texture },
    t3: { value: rts[3].texture },
    t4: { value: rts[4].texture },
    uMode: { value: 0 }, // 0=single, 1=2layer, 2=5band
    uWipe: { value: 0.5 },
    uTilt: { value: 0.14 },
  },
  vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: `
    varying vec2 vUv;
    uniform sampler2D t0, t1, t2, t3, t4;
    uniform int uMode;
    uniform float uWipe, uTilt;
    void main() {
      float u = clamp(vUv.x + uTilt * (vUv.y - 0.5), 0.0, 1.0);
      vec3 col;
      float line = 0.0;
      if (uMode == 0) {
        col = texture2D(t0, vUv).rgb;
      } else if (uMode == 1) {
        col = u < uWipe ? texture2D(t0, vUv).rgb : texture2D(t1, vUv).rgb;
        line = 1.0 - smoothstep(0.0, 0.0024, abs(u - uWipe));
      } else {
        float b1 = 0.27, b2 = 0.39, b3 = 0.50, b4 = 0.61;
        if (u < b1) col = texture2D(t0, vUv).rgb;
        else if (u < b2) col = texture2D(t1, vUv).rgb;
        else if (u < b3) col = texture2D(t2, vUv).rgb;
        else if (u < b4) col = texture2D(t3, vUv).rgb;
        else col = texture2D(t4, vUv).rgb;
        line = max(line, 1.0 - smoothstep(0.0, 0.0022, abs(u - b1)));
        line = max(line, 1.0 - smoothstep(0.0, 0.0022, abs(u - b2)));
        line = max(line, 1.0 - smoothstep(0.0, 0.0022, abs(u - b3)));
        line = max(line, 1.0 - smoothstep(0.0, 0.0022, abs(u - b4)));
      }
      col = mix(col, vec3(0.45, 0.94, 0.80), line * 0.95);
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

// Asset containers
let heroRoot = null;
let heroMeshes = [];
let wireOverlays = [];
let proxyGroup = null;
let proxyCage = null;
let modelRadius = 2.0;

const dracoLoader = new DRACOLoader();
dracoLoader.setDecoderPath('../vendor/three/examples/jsm/libs/draco/gltf/');
const gltfLoader = new GLTFLoader();
gltfLoader.setDRACOLoader(dracoLoader);

function buildProceduralRover() {
  const g = new THREE.Group();
  const paint = new THREE.MeshStandardMaterial({ color: '#cf342b', roughness: 0.24, metalness: 0.35 });
  const glass = new THREE.MeshStandardMaterial({ color: '#1b2838', roughness: 0.08, metalness: 0.25 });
  const dark = new THREE.MeshStandardMaterial({ color: '#1f252e', roughness: 0.65 });
  const rim = new THREE.MeshStandardMaterial({ color: '#c8d0dc', roughness: 0.22, metalness: 0.88 });

  const hull = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.62, 3.7), paint);
  hull.position.set(0, 0.56, 0); hull.name = 'Hull';
  const cab = new THREE.Mesh(new THREE.BoxGeometry(1.38, 0.48, 1.85), glass);
  cab.position.set(0, 1.08, -0.2); cab.name = 'Cabin';
  const wing = new THREE.Mesh(new THREE.BoxGeometry(1.68, 0.08, 0.32), dark);
  wing.position.set(0, 1.08, -1.72); wing.name = 'Wing';
  const split = new THREE.Mesh(new THREE.BoxGeometry(1.72, 0.08, 0.3), dark);
  split.position.set(0, 0.26, 1.82); split.name = 'Splitter';
  g.add(hull, cab, wing, split);

  for (const [n, x, z] of [['FL', -0.84, 1.18], ['FR', 0.84, 1.18], ['RL', -0.84, -1.18], ['RR', 0.84, -1.18]]) {
    const tire = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 0.26, 28), dark);
    tire.rotation.z = Math.PI / 2; tire.position.set(x, 0.35, z); tire.name = `Wheel_${n}`;
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.28, 18), rim);
    hub.rotation.z = Math.PI / 2; hub.position.set(x, 0.35, z); hub.name = `Rim_${n}`;
    g.add(tire, hub);
  }
  return g;
}

function buildProxyForBounds(size, center) {
  const g = new THREE.Group();
  const hullMat = new THREE.MeshStandardMaterial({ color: project?.asset?.proxyColor || '#56d698', roughness: 0.78, metalness: 0.0 });
  const cabMat = new THREE.MeshStandardMaterial({ color: '#2b8a64', roughness: 0.78, metalness: 0.0 });
  const wheelMat = new THREE.MeshStandardMaterial({ color: '#2a3442', roughness: 0.85, metalness: 0.0 });

  const hullH = size.y * 0.54;
  const wheelR = Math.min(size.y * 0.27, Math.max(size.x, size.z) * 0.12);
  const hull = new THREE.Mesh(new THREE.BoxGeometry(size.x * 0.96, hullH, size.z * 0.98), hullMat);
  hull.position.set(center.x, wheelR * 0.55 + hullH * 0.5, center.z);
  hull.castShadow = hull.receiveShadow = true;

  const cab = new THREE.Mesh(new THREE.BoxGeometry(size.x * 0.74, size.y * 0.38, size.z * 0.52), cabMat);
  cab.position.set(center.x, wheelR * 0.55 + hullH + size.y * 0.18, center.z - size.z * 0.05);
  cab.castShadow = cab.receiveShadow = true;
  g.add(hull, cab);

  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      const cyl = new THREE.Mesh(new THREE.CylinderGeometry(wheelR, wheelR, Math.max(0.16, size.x * 0.13), 18), wheelMat);
      cyl.rotation.z = Math.PI / 2;
      cyl.position.set(center.x + sx * size.x * 0.44, wheelR, center.z + sz * size.z * 0.30);
      cyl.castShadow = cyl.receiveShadow = true;
      g.add(cyl);
    }
  }

  const cage = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.BoxGeometry(size.x, size.y, size.z)),
    new THREE.LineBasicMaterial({ color: '#f5b84c', transparent: true, opacity: 0.75 })
  );
  cage.position.set(center.x, size.y * 0.5, center.z);
  g.add(cage);
  proxyCage = cage;
  g.visible = false;
  return g;
}

async function loadAssetSource(sourceObj) {
  window.__ready = false;
  if (heroRoot) scene.remove(heroRoot);
  if (proxyGroup) scene.remove(proxyGroup);
  heroMeshes = []; wireOverlays = []; heroRoot = null; proxyGroup = null;

  let root;
  if (sourceObj.url) {
    const gltf = await gltfLoader.loadAsync(sourceObj.url);
    root = gltf.scene;
  } else {
    root = buildProceduralRover();
  }

  root.rotation.y = sourceObj.rotationY ?? 0.5;
  root.updateMatrixWorld(true);
  const rawBox = new THREE.Box3().setFromObject(root);
  const rawSize = rawBox.getSize(new THREE.Vector3());
  const maxRaw = Math.max(rawSize.x, rawSize.y, rawSize.z, 0.001);
  const targetSize = sourceObj.normalizeSize ?? 3.8;
  const s = (targetSize / maxRaw) * (sourceObj.scale ?? 1.0);
  root.scale.setScalar(s);
  root.updateMatrixWorld(true);

  const box = new THREE.Box3().setFromObject(root);
  const center = box.getCenter(new THREE.Vector3());
  root.position.set(-center.x, -box.min.y, -center.z);
  root.updateMatrixWorld(true);

  const gBox = new THREE.Box3().setFromObject(root);
  const gSize = gBox.getSize(new THREE.Vector3());
  const gCenter = gBox.getCenter(new THREE.Vector3());
  modelRadius = Math.max(gSize.x, gSize.y, gSize.z, 1.5) * 0.55;

  // Collect meshes BEFORE attaching wireframe overlays (prevents infinite traverse recursion)
  const foundMeshes = [];
  root.traverse((o) => {
    if (o.isMesh && o.geometry && !/Icosphere/i.test(o.name)) {
      foundMeshes.push(o);
    }
  });

  foundMeshes.forEach((o, idx) => {
    o.castShadow = o.receiveShadow = true;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    mats.forEach((m) => {
      if (m.map) m.map.anisotropy = Math.min(16, renderer.capabilities.getMaxAnisotropy());
    });
    const mb = new THREE.Box3().setFromObject(o);
    const mc = mb.getCenter(new THREE.Vector3());
    const dirW = mc.clone().sub(gCenter);
    if (dirW.lengthSq() < 1e-6) dirW.set(0, 1, 0);
    else dirW.normalize();
    const upBias = Math.max(0, (mc.y - gCenter.y) / Math.max(gSize.y * 0.5, 0.1));
    dirW.set(dirW.x, dirW.y * 0.35 + upBias * 0.18, dirW.z).normalize();
    const invParent = new THREE.Matrix4().copy(o.parent.matrixWorld).invert();
    const dirLocal = dirW.clone().transformDirection(invParent).normalize();
    const pScale = new THREE.Vector3();
    o.parent.getWorldScale(pScale);
    const invParentScale = 1.0 / Math.max(Math.abs(pScale.x), 1e-4);

    const wf = new THREE.Mesh(o.geometry, wireOverlayMat);
    wf.visible = false;
    wf.renderOrder = 2;
    o.add(wf);
    wireOverlays.push(wf);

    heroMeshes.push({ mesh: o, origMat: o.material, origPos: o.position.clone(), explodeDirLocal: dirLocal, invParentScale, idx });
  });

  heroRoot = root;
  proxyGroup = buildProxyForBounds(gSize, new THREE.Vector3(gCenter.x, 0, gCenter.z));
  scene.add(heroRoot);
  scene.add(proxyGroup);
  applyTimelineAt(currentTime);
  window.__ready = true;
}

// Helpers
const easeInOutCubic = (x) => {
  const t = Math.max(0, Math.min(1, x));
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
};
const lerp = (a, b, t) => a + (b - a) * t;
const lerpV = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
const fmtTC = (sec, fps) => {
  const total = Math.max(0, Math.floor(sec * fps));
  const fr = total % fps;
  const s = Math.floor(total / fps) % 60;
  const m = Math.floor(total / (fps * 60)) % 60;
  const pad = (v) => String(v).padStart(2, '0');
  return `00:${pad(m)}:${pad(s)}:${pad(fr)}`;
};

function findShot(t) {
  if (!project?.shots?.length) return { shot: null, idx: 0, localT: 0 };
  for (let i = 0; i < project.shots.length; i++) {
    const s = project.shots[i];
    if (t >= s.start && (t < s.end || i === project.shots.length - 1)) {
      const u = easeInOutCubic((t - s.start) / Math.max(s.end - s.start, 0.001));
      return { shot: s, idx: i, localT: u };
    }
  }
  const s = project.shots[project.shots.length - 1];
  return { shot: s, idx: project.shots.length - 1, localT: 1 };
}

function renderPassToTarget(passName, target, showProxy) {
  const prevBg = scene.background;
  const prevFloor = floor.visible;
  const prevGrid = grid.visible;

  if (heroRoot) heroRoot.visible = !showProxy;
  if (proxyGroup) proxyGroup.visible = showProxy;
  if (proxyCage) proxyCage.visible = showProxy && customLook.proxyCage;

  if (passName === 'wireframe' || passName === 'zebra') {
    scene.background = new THREE.Color('#0c1018');
    floor.visible = false;
    grid.visible = false;
  } else {
    scene.background = new THREE.Color('#10141c');
    floor.visible = true;
    grid.visible = showProxy;
  }

  if (!showProxy) {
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
  }

  renderer.setRenderTarget(target);
  renderer.render(scene, camera);

  for (const wf of wireOverlays) wf.visible = false;
  scene.background = prevBg;
  floor.visible = prevFloor;
  grid.visible = prevGrid;
}

function setExplode(amount) {
  if (!heroRoot) return;
  for (const item of heroMeshes) {
    item.mesh.position.copy(item.origPos).addScaledVector(item.explodeDirLocal, amount * modelRadius * 0.28 * item.invParentScale);
  }
}

function applyTimelineAt(t) {
  if (!project || !heroRoot) return;
  const dur = project.video.duration || 8.0;
  const fps = project.video.fps || 30;
  currentTime = Math.max(0, Math.min(dur, t));
  const { shot, idx, localT } = findShot(currentTime);
  selectedShotIdx = idx;

  // Camera interpolation (unless user enabled free orbit)
  if (!freeCam && shot) {
    const p = lerpV(shot.camStart, shot.camEnd, localT);
    const tg = lerpV(shot.targetStart, shot.targetEnd, localT);
    camera.position.set(p[0], p[1], p[2]);
    controls.target.set(tg[0], tg[1], tg[2]);
    camera.fov = shot.fov || 38;
    camera.updateProjectionMatrix();
    controls.update();
  }

  // Decide effective mode/pass
  const effectiveMode = modeOverride === 'auto' ? (shot?.mode || 'final') : modeOverride;
  let showProxy = false;
  let breakdown = customLook.breakdown;
  let leftPass = customLook.leftPass;
  let rightPass = customLook.rightPass;
  let wipe = customLook.wipe;
  let explode = customLook.explode;
  let showBurnIn = customLook.burnIn;

  if (modeOverride === 'auto' && shot) {
    showProxy = shot.mode === 'previs';
    breakdown = shot.breakdown || 'single';
    leftPass = shot.leftPass || shot.pass || 'final';
    rightPass = shot.rightPass || 'final';
    wipe = lerp(shot.wipeStart ?? 0.5, shot.wipeEnd ?? 0.5, localT);
    explode = lerp(shot.explodeStart ?? 0.0, shot.explodeEnd ?? 0.0, localT);
    showBurnIn = isRenderMode ? false : (shot.burnIn ?? true);
  } else if (modeOverride === 'previs') {
    showProxy = true;
    breakdown = 'single';
    leftPass = 'mint';
    explode = 0;
    showBurnIn = true;
  } else if (modeOverride === 'clay') {
    showProxy = false;
    breakdown = customLook.breakdown;
    if (leftPass === 'final') leftPass = 'pastel';
    if (shot && modeOverride === 'clay' && customLook.explode === 0) {
      explode = lerp(shot.explodeStart ?? 0, shot.explodeEnd ?? 0, localT);
    }
    showBurnIn = isRenderMode ? true : customLook.burnIn;
  } else if (modeOverride === 'final') {
    showProxy = false;
    breakdown = 'single';
    leftPass = 'final';
    explode = 0;
    showBurnIn = false;
  }

  if (params.get('burnin') === '1') showBurnIn = true;
  if (params.get('burnin') === '0') showBurnIn = false;

  setExplode(explode);
  compMat.uniforms.uWipe.value = wipe;
  compMat.uniforms.uTilt.value = customLook.tilt;

  if (breakdown === '5band' && !showProxy) {
    compMat.uniforms.uMode.value = 2;
    ['wireframe', 'zebra', 'clay', 'pastel', 'final'].forEach((p, i) => renderPassToTarget(p, rts[i], false));
  } else if (breakdown === '2layer' && !showProxy) {
    compMat.uniforms.uMode.value = 1;
    renderPassToTarget(leftPass, rts[0], false);
    renderPassToTarget(rightPass, rts[1], false);
  } else {
    compMat.uniforms.uMode.value = 0;
    renderPassToTarget(showProxy ? 'mint' : leftPass, rts[0], showProxy);
  }

  renderer.setRenderTarget(null);
  renderer.render(compScene, compCam);

  // Update Burn-In HUD & Timeline readout
  const burnEl = document.getElementById('burnIn');
  burnEl.classList.toggle('hidden', !showBurnIn);
  document.getElementById('bandLabels').classList.toggle('hidden', !(breakdown === '5band' && !showProxy));

  const totalFrames = Math.round(dur * fps);
  const frameNum = Math.min(totalFrames, Math.floor(currentTime * fps));
  const lensMm = Math.round(18 / Math.tan(THREE.MathUtils.degToRad((camera.fov || 38) * 0.5)));

  document.getElementById('biTag').textContent = showProxy ? 'CLAY2FINAL · PREVIS PLAYBLAST' : effectiveMode === 'final' ? 'CLAY2FINAL · FINAL RENDER' : 'CLAY2FINAL · CLAY / BREAKDOWN';
  document.getElementById('biProject').textContent = project.name || 'Untitled Project';
  document.getElementById('biModeBadge').textContent = showProxy ? 'PREVIS PROXY' : effectiveMode.toUpperCase();
  document.getElementById('biShot').textContent = shot?.id || 'SHOT';
  document.getElementById('biShotName').textContent = shot?.name || '';
  document.getElementById('biPass').textContent = showProxy ? '1:1 PROXY BLOCKING' : breakdown === '5band' ? '5-BAND BREAKDOWN' : breakdown === '2layer' ? `${PASS_LABELS[leftPass]} → ${PASS_LABELS[rightPass]}` : (PASS_LABELS[leftPass] || leftPass);
  document.getElementById('biStats').textContent = `FR ${String(frameNum).padStart(4, '0')} / ${String(totalFrames).padStart(4, '0')} · TC ${fmtTC(currentTime, fps)} · ${lensMm}mm`;

  document.getElementById('tlTime').textContent = `${currentTime.toFixed(2)}s / ${dur.toFixed(2)}s`;
  document.getElementById('tlFrame').textContent = `FR ${String(frameNum).padStart(4, '0')}`;
  document.getElementById('tlPlayhead').style.left = `${(currentTime / dur) * 100}%`;
}

// Resize handling
function resizeViewport(forceW, forceH) {
  const w = forceW || viewportEl.clientWidth || window.innerWidth;
  const h = forceH || viewportEl.clientHeight || window.innerHeight;
  camera.aspect = w / Math.max(1, h);
  camera.updateProjectionMatrix();
  renderer.setSize(w, h, !forceW);
  const pr = renderer.getPixelRatio();
  rts.forEach((rt) => rt.setSize(Math.max(1, Math.floor(w * pr)), Math.max(1, Math.floor(h * pr))));
}
window.addEventListener('resize', () => { resizeViewport(); applyTimelineAt(currentTime); });

// UI Construction
function renderShotUI() {
  if (!project) return;
  const listEl = document.getElementById('shotList');
  const tlEl = document.getElementById('tlShots');
  const dur = project.video.duration || 8.0;
  listEl.innerHTML = '';
  tlEl.innerHTML = '';

  project.shots.forEach((s, i) => {
    const item = document.createElement('div');
    item.className = 'shot-item' + (i === selectedShotIdx ? ' active' : '');
    item.innerHTML = `<span><b>${s.id}</b> · ${s.name}</span><span class="sm">${s.start.toFixed(1)}–${s.end.toFixed(1)}s</span>`;
    item.onclick = () => { selectedShotIdx = i; syncShotEditor(); currentTime = s.start; applyTimelineAt(currentTime); renderShotUI(); };
    listEl.appendChild(item);

    const bar = document.createElement('div');
    bar.className = `tl-shot ${s.mode || 'final'}`;
    bar.style.left = `${(s.start / dur) * 100}%`;
    bar.style.width = `${Math.max(2, ((s.end - s.start) / dur) * 100)}%`;
    bar.textContent = `${s.id} · ${s.name}`;
    bar.onclick = (e) => { e.stopPropagation(); selectedShotIdx = i; syncShotEditor(); currentTime = s.start; applyTimelineAt(currentTime); renderShotUI(); };
    tlEl.appendChild(bar);
  });
  syncShotEditor();
}

function syncShotEditor() {
  const s = project?.shots?.[selectedShotIdx];
  if (!s) return;
  document.getElementById('edShotName').value = s.name;
  document.getElementById('edShotStart').value = s.start;
  document.getElementById('edShotEnd').value = s.end;
  document.getElementById('edShotFov').value = s.fov;
  document.getElementById('edShotMode').value = s.mode || 'final';
  document.getElementById('edExplodeEnd').value = s.explodeEnd ?? 0;
  document.getElementById('edWipeEnd').value = s.wipeEnd ?? 0.5;
}

function bindShotEditor() {
  const update = (fn) => { const s = project?.shots?.[selectedShotIdx]; if (!s) return; fn(s); renderShotUI(); applyTimelineAt(currentTime); };
  document.getElementById('edShotName').addEventListener('change', (e) => update((s) => { s.name = e.target.value; }));
  document.getElementById('edShotStart').addEventListener('change', (e) => update((s) => { s.start = Number(e.target.value); }));
  document.getElementById('edShotEnd').addEventListener('change', (e) => update((s) => { s.end = Number(e.target.value); project.video.duration = Math.max(...project.shots.map((x) => x.end)); }));
  document.getElementById('edShotFov').addEventListener('change', (e) => update((s) => { s.fov = Number(e.target.value); }));
  document.getElementById('edShotMode').addEventListener('change', (e) => update((s) => { s.mode = e.target.value; }));
  document.getElementById('edExplodeEnd').addEventListener('change', (e) => update((s) => { s.explodeEnd = Number(e.target.value); }));
  document.getElementById('edWipeEnd').addEventListener('change', (e) => update((s) => { s.wipeEnd = Number(e.target.value); }));

  const r3 = (v) => [Number(v.x.toFixed(2)), Number(v.y.toFixed(2)), Number(v.z.toFixed(2))];
  document.getElementById('btnCapStart').onclick = () => update((s) => { s.camStart = r3(camera.position); s.targetStart = r3(controls.target); s.fov = Math.round(camera.fov); });
  document.getElementById('btnCapEnd').onclick = () => update((s) => { s.camEnd = r3(camera.position); s.targetEnd = r3(controls.target); });
  document.getElementById('btnAddShot').onclick = () => {
    const last = project.shots[project.shots.length - 1];
    const st = last ? last.end : 0;
    const id = `SHOT ${String(project.shots.length + 1).padStart(2, '0')}`;
    project.shots.push({
      id, name: 'New Shot', start: st, end: st + 2.0, mode: 'clay', pass: 'pastel', breakdown: 'single',
      leftPass: 'pastel', rightPass: 'final', wipeStart: 0.5, wipeEnd: 0.5, explodeStart: 0, explodeEnd: 0.2,
      fov: 38, camStart: r3(camera.position), camEnd: r3(camera.position), targetStart: r3(controls.target), targetEnd: r3(controls.target), burnIn: true,
    });
    project.video.duration = st + 2.0;
    selectedShotIdx = project.shots.length - 1;
    renderShotUI();
  };
}

function bindUI() {
  // Tabs
  document.querySelectorAll('.tab').forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll('.tab').forEach((t) => t.classList.remove('active'));
      document.querySelectorAll('.tab-panel').forEach((p) => p.classList.remove('active'));
      btn.classList.add('active');
      document.getElementById(`panel-${btn.dataset.tab}`).classList.add('active');
    };
  });

  // Top mode pills
  document.querySelectorAll('.pill').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.mode === modeOverride);
    btn.onclick = () => {
      modeOverride = btn.dataset.mode;
      document.querySelectorAll('.pill').forEach((b) => b.classList.toggle('active', b === btn));
      applyTimelineAt(currentTime);
    };
  });

  // Look sliders & selects
  const syncLook = () => {
    customLook.breakdown = document.getElementById('lkBreakdown').value;
    customLook.leftPass = document.getElementById('lkLeft').value;
    customLook.rightPass = document.getElementById('lkRight').value;
    customLook.wipe = Number(document.getElementById('slWipe').value) / 100;
    customLook.tilt = Number(document.getElementById('slTilt').value);
    customLook.explode = Number(document.getElementById('slExplode').value) / 100;
    customLook.burnIn = document.getElementById('chkBurnIn').checked;
    customLook.proxyCage = document.getElementById('chkProxyCage').checked;
    freeCam = document.getElementById('chkLockCam').checked;
    document.getElementById('valWipe').textContent = `${Math.round(customLook.wipe * 100)}%`;
    document.getElementById('valTilt').textContent = customLook.tilt.toFixed(2);
    document.getElementById('valExplode').textContent = `${Math.round(customLook.explode * 100)}%`;
    applyTimelineAt(currentTime);
  };
  ['lkBreakdown', 'lkLeft', 'lkRight', 'slWipe', 'slTilt', 'slExplode', 'chkBurnIn', 'chkProxyCage', 'chkLockCam'].forEach((id) => {
    document.getElementById(id).addEventListener('input', syncLook);
    document.getElementById(id).addEventListener('change', syncLook);
  });

  // Asset selector
  document.getElementById('demoAssetSelect').addEventListener('change', async (e) => {
    const spec = DEMO_ASSETS[e.target.value];
    if (spec) {
      project.asset.label = spec.label;
      project.name = `Showcase Reel — ${spec.label}`;
      await loadAssetSource(spec);
    }
  });

  // Local file picker & drag-drop
  const filePicker = document.getElementById('filePicker');
  document.getElementById('btnLoadFile').onclick = () => filePicker.click();
  async function handleFile(file) {
    if (!file) return;
    if (file.name.endsWith('.json')) {
      const txt = await file.text();
      project = JSON.parse(txt);
      renderShotUI();
      if (project.asset?.glb) await loadAssetSource({ url: project.asset.glb, normalizeSize: project.asset.normalizeSize, rotationY: project.asset.rotationY });
    } else {
      const url = URL.createObjectURL(file);
      project.asset.label = file.name;
      project.name = `Local Model — ${file.name}`;
      await loadAssetSource({ url, normalizeSize: 3.8, rotationY: 0.45 });
    }
  }
  filePicker.addEventListener('change', () => handleFile(filePicker.files?.[0]));
  const dropHint = document.getElementById('dropHint');
  viewportEl.addEventListener('dragover', (e) => { e.preventDefault(); dropHint.classList.remove('hidden'); });
  viewportEl.addEventListener('dragleave', () => dropHint.classList.add('hidden'));
  viewportEl.addEventListener('drop', (e) => { e.preventDefault(); dropHint.classList.add('hidden'); handleFile(e.dataTransfer.files?.[0]); });

  // Export JSON
  document.getElementById('btnExportJson').onclick = () => {
    const blob = new Blob([JSON.stringify(project, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'project.json';
    a.click();
  };

  // Copy CLI commands
  document.getElementById('btnCopyCli').onclick = () => {
    const text = ['cmdDoctor', 'cmdPrevis', 'cmdClay', 'cmdFinal'].map((id) => document.getElementById(id).textContent).join('\n');
    navigator.clipboard?.writeText(text);
    const btn = document.getElementById('btnCopyCli');
    btn.textContent = 'Copied!';
    setTimeout(() => { btn.textContent = 'Copy Pipeline Commands'; }, 1400);
  };

  // Quick Browser WebM Recorder
  document.getElementById('btnRecordWebm').onclick = () => {
    const btn = document.getElementById('btnRecordWebm');
    const stream = canvas.captureStream(project.video.fps || 30);
    const rec = new MediaRecorder(stream, { mimeType: 'video/webm;codecs=vp9' });
    const chunks = [];
    rec.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    rec.onstop = () => {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob(chunks, { type: 'video/webm' }));
      a.download = `clay2final_${modeOverride}.webm`;
      a.click();
      btn.textContent = 'Record WebM';
      btn.disabled = false;
    };
    btn.textContent = 'Recording...';
    btn.disabled = true;
    currentTime = 0; playing = true;
    rec.start();
    setTimeout(() => { playing = false; rec.stop(); }, (project.video.duration || 8.0) * 1000 + 150);
  };

  // Timeline transport
  const btnPlay = document.getElementById('btnPlay');
  btnPlay.onclick = () => { playing = !playing; btnPlay.textContent = playing ? 'Pause' : 'Play'; };
  document.getElementById('btnPrevFrame').onclick = () => { playing = false; btnPlay.textContent = 'Play'; applyTimelineAt(currentTime - 1 / (project.video.fps || 30)); };
  document.getElementById('btnNextFrame').onclick = () => { playing = false; btnPlay.textContent = 'Play'; applyTimelineAt(currentTime + 1 / (project.video.fps || 30)); };
  document.getElementById('btnLoop').onclick = (e) => { loop = !loop; e.target.classList.toggle('active', loop); };

  const tlTrack = document.getElementById('tlTrack');
  let scrubbing = false;
  const scrubAt = (ev) => {
    const rect = tlTrack.getBoundingClientRect();
    const frac = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
    applyTimelineAt(frac * (project.video.duration || 8.0));
  };
  tlTrack.addEventListener('pointerdown', (e) => { scrubbing = true; playing = false; btnPlay.textContent = 'Play'; scrubAt(e); });
  window.addEventListener('pointermove', (e) => { if (scrubbing) scrubAt(e); });
  window.addEventListener('pointerup', () => { scrubbing = false; });

  window.addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;
    if (e.key === ' ') { e.preventDefault(); playing = !playing; btnPlay.textContent = playing ? 'Pause' : 'Play'; }
    if (e.key === 'h' || e.key === 'H') { document.body.classList.toggle('hud-hidden'); resizeViewport(); applyTimelineAt(currentTime); }
  });

  bindShotEditor();
}

// Deterministic Render API (used by cli/clay2final.mjs headless CDP)
window.seek = (t) => {
  manualSeek = true;
  playing = false;
  applyTimelineAt(Number(t) || 0);
};
window.setRenderConfig = async (cfg = {}) => {
  if (typeof cfg.mode === 'string') {
    modeOverride = cfg.mode;
    document.querySelectorAll('.pill').forEach((b) => b.classList.toggle('active', b.dataset.mode === modeOverride));
  }
  if (cfg.breakdown) { customLook.breakdown = cfg.breakdown; document.getElementById('lkBreakdown').value = cfg.breakdown; }
  if (cfg.leftPass) { customLook.leftPass = cfg.leftPass; document.getElementById('lkLeft').value = cfg.leftPass; }
  if (cfg.rightPass) { customLook.rightPass = cfg.rightPass; document.getElementById('lkRight').value = cfg.rightPass; }
  if (typeof cfg.wipe === 'number') customLook.wipe = cfg.wipe;
  if (typeof cfg.explode === 'number') customLook.explode = cfg.explode;
  if (typeof cfg.burnIn === 'boolean') customLook.burnIn = cfg.burnIn;
  if (cfg.width && cfg.height) resizeViewport(cfg.width, cfg.height);
  if (typeof cfg.t === 'number') applyTimelineAt(cfg.t);
  else applyTimelineAt(currentTime);
};
window.getProjectInfo = () => project;

async function boot() {
  const projUrl = params.get('project') || '../examples/showcase-reel/project.json';
  const res = await fetch(projUrl);
  project = await res.json();
  resizeViewport();
  bindUI();
  renderShotUI();

  // Resolve asset path relative to project URL
  const assetParam = params.get('asset');
  let spec;
  if (assetParam && DEMO_ASSETS[assetParam]) {
    spec = DEMO_ASSETS[assetParam];
  } else {
    const resolvedGlb = new URL(project.asset.glb, new URL(projUrl, window.location.href)).href;
    spec = { ...project.asset, url: resolvedGlb };
  }
  await loadAssetSource(spec);
  if (params.get('t')) applyTimelineAt(Number(params.get('t')));

  let lastMs = performance.now();
  function animate() {
    requestAnimationFrame(animate);
    const now = performance.now();
    const dt = Math.min(0.05, (now - lastMs) * 0.001);
    lastMs = now;
    if (!manualSeek && playing && project) {
      const dur = project.video.duration || 8.0;
      let next = currentTime + dt;
      if (next > dur) {
        if (loop) next %= dur;
        else { next = dur; playing = false; document.getElementById('btnPlay').textContent = 'Play'; }
      }
      applyTimelineAt(next);
    } else if (!manualSeek && freeCam) {
      controls.update();
      applyTimelineAt(currentTime);
    }
  }
  animate();
}

boot().catch((err) => {
  console.error('clay2final boot error:', err);
  document.getElementById('biShotName').textContent = 'Boot Error: ' + err.message;
});

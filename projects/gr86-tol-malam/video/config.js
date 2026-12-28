/**
 * Shared deterministic contract for Toyota GR86 Custom — Tol Dalam Kota Night Rain.
 * ALL modules (highway.js, city.js, weather.js, scene.js) import constants & helpers from here.
 *
 * Coordinate System (Three.js Y-up, 1 unit = 1 meter):
 *   - Car travels forward toward -Z at SPEED m/s (world scrolls toward +Z by `dist = t * SPEED`).
 *   - Ground surface of the elevated toll carriageway is at EXACT Y = 0.000 m.
 *   - Elevated dual-carriageway width: X in [-12.6, +12.6] m.
 *     - Center Jersey median wall: X in [-0.55, +0.55] m (streetlamp poles at X = 0).
 *     - Hero direction carriageway (travel toward -Z): X in [+0.60, +12.40] m:
 *         Lane 1 (Fast):   X center = +2.45 m (X = 0.70 .. 4.20)
 *         Lane 2 (Middle): X center = +5.95 m (X = 4.20 .. 7.70)
 *         Lane 3 (Slow):   X center = +9.45 m (X = 7.70 .. 11.20)
 *         Shoulder:        X = +11.20 .. +12.45 m
 *     - Opposite direction carriageway (travel toward +Z): X in [-12.40, -0.60] m:
 *         Opp Fast:   X center = -2.45 m
 *         Opp Middle: X center = -5.95 m
 *         Opp Slow:   X center = -9.45 m
 *   - Urban skyline towers flank both sides for |X| >= 18.5 m out to 170 m, with lower arterial ground at Y = -12.5 m.
 */

export const WIDTH = 1280;
export const HEIGHT = 720;
export const FPS = 30;
export const DURATION = 502 / 30;   // exact 16.7333s matching Download (39).mp4 audio (audio_ref39_sync.wav)
export const SPEED = 52.0;          // ~187 km/h high-speed night highway run
export const WHEEL_RADIUS = 0.317;  // exact loaded tire radius of toyota_gr86_custom.glb

export const LOOP_LEN = 240.0;      // seamless highway & city repeat length (divisible by 30m lamps & 120m gantries)
export const LOOP_FRONT = 175.0;    // objects live in Z in [-175, +65]

export const DECK_HALF_W = 12.6;
export const MEDIAN_HALF_W = 0.52;
export const LOWER_GROUND_Y = -12.5;

// Exact quad burnt-titanium exhaust tip positions in car-local Three.js coords
// (Blender s=3.438 -> Three.js z = s - 1.2875 = +2.1505, y = 0.198, x = +-0.485 / +-0.600)
export const EXHAUST_TIPS_LOCAL = [
  [-0.600, 0.198, 2.155],
  [-0.485, 0.198, 2.170],
  [ 0.485, 0.198, 2.170],
  [ 0.600, 0.198, 2.155],
];

// Exact headlight & taillight positions in car-local Three.js coords
export const HEADLIGHTS_LOCAL = [
  [-0.65, 0.58, -1.94],
  [ 0.65, 0.58, -1.94],
];
export const TAILLIGHTS_LOCAL = [
  [-0.66, 0.78, 2.04],
  [ 0.66, 0.78, 2.04],
];

// Exact rear tire contact patches in car-local Three.js coords (for rooster-tail water spray)
export const REAR_TIRES_LOCAL = [
  [-0.83, 0.08, 1.32],
  [ 0.83, 0.08, 1.32],
];

// Synchronized exhaust flame backfire events (aligned precisely to Download (39).mp4 beats & finale!)
export const FLAME_EVENTS = [
  { t0: 2.28, dur: 0.52, intensity: 1.05 }, // Shot 2 upshift flame roar (matches Download 39 0:02.3-0:02.8)
  { t0: 7.45, dur: 0.42, intensity: 0.96 }, // Shot 6 double backfire pop #1
  { t0: 8.22, dur: 0.56, intensity: 1.10 }, // Shot 6 double backfire roar #2 (matches Download 39 0:08.2-0:08.7)
  { t0: 10.12, dur: 0.34, intensity: 0.86 }, // Shot 7A FPV overtake pop
  { t0: 14.92, dur: 0.64, intensity: 1.12 }, // Shot 8B finale sustained flame roar #1
  { t0: 15.62, dur: 0.82, intensity: 1.18 }, // Shot 8B finale massive blue-orange flame roar #2 (matches Download 39 0:15-0:16.5!)
];

export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function clamp(x, a, b) {
  return Math.max(a, Math.min(b, x));
}

export function lerp(a, b, t) {
  return a + (b - a) * t;
}

export function smoothstep(e0, e1, x) {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
}

export function easeInOutCubic(t) {
  t = clamp(t, 0, 1);
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

export function wrapZ(z0, dist, loopLen = LOOP_LEN, loopFront = LOOP_FRONT) {
  const raw = z0 + loopFront + dist;
  return (((raw % loopLen) + loopLen) % loopLen) - loopFront;
}

/**
 * Deterministic hero GR86 lateral lane position X(t) and yaw/roll across the 16.8s run.
 * Keeps the car safely inside the 3-lane carriageway (X in [2.3, 6.2]) while weaving
 * dynamically around traffic in Shot 7!
 */
export function getCarKinematics(t) {
  // Base fast lane X = 2.65, smooth assertive weave into middle lane (5.55) at t=8.8..11.2, back to 2.75 for finale
  const weaveOut = smoothstep(8.7, 9.75, t);
  const weaveBack = smoothstep(10.75, 11.95, t);
  const x = 2.65 + 2.85 * (weaveOut - weaveBack) + Math.sin(t * 0.65) * 0.14;

  // Approximate derivative dx/dt for natural yaw & body roll
  const dt = 0.02;
  const x2 = 2.65 + 2.85 * (smoothstep(8.7, 9.75, t + dt) - smoothstep(10.75, 11.95, t + dt)) + Math.sin((t + dt) * 0.65) * 0.14;
  const vx = (x2 - x) / dt;
  const yaw = -Math.atan2(vx, SPEED) * 1.45; // nose points into lane weave
  const roll = clamp(-vx * 0.011, -0.045, 0.045);

  // Subtle expansion-joint suspension ripple every 30m + shift pitch kick on flame events
  const dist = t * SPEED;
  const jointPhase = (dist % 30.0);
  const jointBump = Math.exp(-jointPhase * 2.2) * Math.sin(jointPhase * 18.0) * 0.008;
  const flame = getFlameEnvelope(t);
  const pitch = 0.006 * flame + jointBump * 0.35 + Math.sin(t * 9.5) * 0.0025;
  const heave = Math.max(0.0, jointBump) + Math.sin(t * 7.2) * 0.003;

  return { x, y: heave, z: 0.0, vx, yaw, pitch, roll, dist, flame };
}

/** Returns combined backfire flame intensity in [0..1.15] at time t. */
export function getFlameEnvelope(t) {
  let peak = 0.0;
  for (const ev of FLAME_EVENTS) {
    if (t >= ev.t0 && t <= ev.t0 + ev.dur) {
      const u = (t - ev.t0) / ev.dur;
      // Fast explosive ignition attack, flickering stutter tail
      const env = Math.pow(smoothstep(0.0, 0.14, u), 0.7) * (1.0 - smoothstep(0.32, 1.0, u));
      const flicker = 0.72 + 0.28 * Math.sin(u * 38.0 + ev.t0 * 17.0);
      peak = Math.max(peak, env * flicker * ev.intensity);
    }
  }
  return peak;
}

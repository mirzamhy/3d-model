// Deterministic joint controls for walle.glb (no clocks: same input, same pose).
//   const rig = createWalleRig(gltf.scene);
//   rig.pose({ headYaw: 0.3, armL: { lift: 0.6, grip: 0.5 } });
//   rig.drive(distance);               // metres, positive = forward
//   rig.drive(leftDist, rightDist);    // turn by using different distances
// Angles are radians. WALL-E faces +Z in Three.js; L is on the -X side.
import * as THREE from 'three';

const X = new THREE.Vector3(1, 0, 0);
const Y = new THREE.Vector3(0, 1, 0);
const Z = new THREE.Vector3(0, 0, 1);
const ROLLERS = ['FrontRoller', 'RearSprocket', 'TopRoller', 'MidRoller'];
const LINKS = 44;

export function createWalleRig(root) {
  const rest = new Map();
  const joint = (name) => {
    const o = root.getObjectByName(name);
    if (!o) throw new Error(`walle.glb is missing joint ${name}`);
    if (!rest.has(o)) rest.set(o, { o, p: o.position.clone(), q: o.quaternion.clone() });
    return rest.get(o);
  };
  const dq = new THREE.Quaternion();
  const rotate = (name, ...axisAngles) => {
    const j = joint(name);
    j.o.quaternion.copy(j.q);
    for (const [axis, angle] of axisAngles) j.o.quaternion.multiply(dq.setFromAxisAngle(axis, angle));
  };

  const treads = {};
  for (const s of ['L', 'R']) {
    const chains = ['Shoe', 'Grouser', 'HingePin'].map((part) =>
      Array.from({ length: LINKS }, (_, i) => joint(`Tread_${s}_${part}_${String(i).padStart(2, '0')}`)));
    let length = 0;
    chains[0].forEach((a, i) => { length += a.p.distanceTo(chains[0][(i + 1) % LINKS].p); });
    treads[s] = { chains, pitch: length / LINKS };
  }

  function driveSide(s, dist) {
    const { chains, pitch } = treads[s];
    const steps = dist / pitch;
    const whole = Math.floor(steps);
    const frac = steps - whole;
    const shift = ((whole % LINKS) + LINKS) % LINKS;
    for (const chain of chains) {
      chain.forEach((link, i) => {
        const a = chain[(i + shift) % LINKS];
        const b = chain[(i + shift + 1) % LINKS];
        link.o.position.lerpVectors(a.p, b.p, frac);
        link.o.quaternion.slerpQuaternions(a.q, b.q, frac);
      });
    }
    for (const r of ROLLERS) {
      const name = `Tread_${s}_Spin_${r}`;
      rotate(name, [X, dist / joint(name).o.userData.radius]);
    }
  }

  function poseArm(s, { lift = 0, swing = 0, slide = 0, twist = 0, grip = 0 } = {}) {
    const side = s === 'L' ? -1 : 1;
    const rail = joint(`Arm_${s}_Slide`);
    rail.o.position.copy(rail.p);
    rail.o.position.z += THREE.MathUtils.clamp(slide, -0.35, 0.08); // rail stops
    rotate(`Arm_${s}_Shoulder`, [Y, side * swing], [X, -lift]); // lift > 0 = up, swing > 0 = outward
    rotate(`Hand_${s}_Wrist`, [Y, twist]);
    rotate(`Hand_${s}_Fingers`, [Y, grip * 0.3]); // grip: 0 = rest, 1 = closed, negative = open
    rotate(`Hand_${s}_Thumb`, [Y, -grip * 0.3]);
  }

  return {
    drive(left, right = left) {
      driveSide('L', left);
      driveSide('R', right);
    },
    // Every value defaults to 0, so pose({}) returns to the rest pose.
    pose({
      bodyPitch = 0, bodyRoll = 0, neckYaw = 0,
      headPitch = 0, headYaw = 0, headRoll = 0,
      eyeTilt = 0, armL = {}, armR = {},
    } = {}) {
      rotate('Body_Pivot', [X, bodyPitch], [Z, bodyRoll]);
      rotate('Neck_Yaw', [Y, neckYaw]);
      rotate('Head_Pivot', [Y, headYaw], [X, headPitch], [Z, headRoll]); // headPitch > 0 = look down
      rotate('Eye_L_Pivot', [Z, eyeTilt]); // eyeTilt > 0 = outer ends drop (sad)
      rotate('Eye_R_Pivot', [Z, -eyeTilt]);
      poseArm('L', armL);
      poseArm('R', armR);
    },
  };
}

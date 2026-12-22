// Pose language. Everything is written as hand/foot targets in metres; the rig's IK does the joints.
//   hip [x,y,z] offset from standing   hr [pitch,yaw,roll] hips   sp [p,y,r] torso twist   hd [p,y,r] head
//   W [x,y,z] way the weapon in the right hand points (left out: wherever the fist takes it)
//   L/R hand [x,y,z,(space)]   Le/Re elbow swing (0 down, 90 out)   Lz/Rz elbow forward (1) or a little behind (left out)   Lr/Rr palm roll   f [l,r] fist 0..1
//   l/r foot [x,y,z,(space)]   lp/rp foot pitch (+ = heel up)   ly/ry foot yaw outwards   lk/rk knee outwards
//   lf/rf 1 = foot flat to the floor, 0 = follows the shin.  Character faces +Z, own left is +X.
import * as THREE from 'three';
import { eq } from './rig.js';

export const GUARD = {
  hip: [0, -0.07, 0], hr: [6, -18, 0], sp: [8, -8, 0], hd: [0, 0, 0], look: 0.85,
  L: [0.16, 1.35, 0.38], R: [-0.17, 1.29, 0.24], Le: 22, Re: 30, Lr: 30, Rr: 20, Lb: 0, Rb: 0, f: [1, 1],
  l: [0.13, 0, 0.2], r: [-0.16, 0, -0.22], lp: 0, rp: 24, ly: 4, ry: 34, lk: 10, rk: 22, lf: 1, rf: 1, o: 0, c: 0.15,
};
export const P = (over, base = GUARD) => ({ ...base, ...over });
const mx = (a) => (a.length > 3 ? [-a[0], a[1], a[2], a[3].replace(/L$/, '#').replace(/R$/, 'L').replace(/#$/, 'R')] : [-a[0], a[1], a[2]]);
export function mirrorPose(p) {
  const q = { ...p, hip: mx(p.hip), hr: [p.hr[0], -p.hr[1], -p.hr[2]], sp: [p.sp[0], -p.sp[1], -p.sp[2]], hd: [p.hd[0], -p.hd[1], -p.hd[2]], f: [p.f[1], p.f[0]] };
  for (const [a, b] of [['L', 'R'], ['l', 'r']]) { q[a] = mx(p[b]); q[b] = mx(p[a]); }
  for (const [a, b] of [['Le', 'Re'], ['Lz', 'Rz'], ['Lr', 'Rr'], ['Lb', 'Rb'], ['lp', 'rp'], ['ly', 'ry'], ['lk', 'rk'], ['lf', 'rf']]) { q[a] = p[b]; q[b] = p[a]; }
  return q;
}
export const mirrorAnim = (a) => ({ ...a, k: a.k.map(([t, p, e]) => [t, mirrorPose(p), e]), side: a.side ? (a.side === 'L' ? 'R' : a.side === 'R' ? 'L' : a.side === 'l' ? 'r' : 'l') : a.side });

const EASE = { s: (t) => t * t * (3 - 2 * t), l: (t) => t, o: (t) => 1 - (1 - t) ** 3, i: (t) => t * t * t, b: (t) => { const c = 1.9; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2; }, x: (t) => 1 - (1 - t) ** 5 };
export const makeState = () => ({
  hip: new THREE.Vector3(), hipQ: new THREE.Quaternion(), spQ: new THREE.Quaternion(), hdQ: new THREE.Quaternion(), tool: { d: new THREE.Vector3(0, 1, 0), w: 0, at: null, aw: 0 }, look: 1, open: 0, shut: 0, root: [0, 0, 0, 0],
  hand: [0, 1].map(() => ({ a: null, b: null, t: 0, pole: 0, fore: -0.35, roll: 0, bend: 0, fist: 1 })), foot: [0, 1].map(() => ({ a: null, b: null, t: 0, pitch: 0, yaw: 0, pole: 0, flat: 1 })),
});
const q1 = new THREE.Quaternion(), T = (a) => ({ p: a, sp: a[3] });
// frame: 60 fps animation time
export function evalAnim(anim, frame, S) {
  const K = anim.k; let i = 0; while (i < K.length - 1 && K[i + 1][0] <= frame) i++;
  const A = K[i], B = K[Math.min(i + 1, K.length - 1)], a = A[1], b = B[1], span = B[0] - A[0];
  const t = span > 0 ? EASE[B[2] || 's'](Math.min(1, Math.max(0, (frame - A[0]) / span))) : 0, L = (x, y) => x + (y - x) * t;
  S.hip.set(L(a.hip[0], b.hip[0]), L(a.hip[1], b.hip[1]), L(a.hip[2], b.hip[2]));
  eq(...a.hr, S.hipQ).slerp(eq(...b.hr, q1), t); eq(...a.sp, S.spQ).slerp(eq(...b.sp, q1), t); eq(...a.hd, S.hdQ).slerp(eq(...b.hd, q1), t);
  S.look = L(a.look, b.look); S.open = L(a.o, b.o); S.shut = L(a.c, b.c);
  const h = (s, k, n) => { const H = S.hand[s]; H.a = T(a[k]); H.b = T(b[k]); H.t = t; H.pole = L(a[k + 'e'], b[k + 'e']); H.fore = L(a[k + 'z'] ?? -0.35, b[k + 'z'] ?? -0.35); H.roll = L(a[k + 'r'], b[k + 'r']); H.bend = L(a[k + 'b'], b[k + 'b']); H.fist = L(a.f[n], b.f[n]); };
  h(0, 'L', 0); h(1, 'R', 1);
  const f = (s, k) => { const F = S.foot[s]; F.a = T(a[k]); F.b = T(b[k]); F.t = t; F.pitch = L(a[k + 'p'], b[k + 'p']); F.yaw = L(a[k + 'y'], b[k + 'y']); F.pole = L(a[k + 'k'], b[k + 'k']); F.flat = L(a[k + 'f'], b[k + 'f']); };
  f(0, 'l'); f(1, 'r');
  const U = S.tool, wa = a.W || b.W, wb = b.W || a.W; U.at = null; U.aw = 0; U.w = L(a.W ? 1 : 0, b.W ? 1 : 0); if (wa) U.d.set(L(wa[0], wb[0]), L(wa[1], wb[1]), L(wa[2], wb[2]));
  const ra = a.rt || [0, 0, 0, 0], rb = b.rt || [0, 0, 0, 0]; for (let n = 0; n < 4; n++) S.root[n] = L(ra[n] || 0, rb[n] || 0); // [x, z, yaw°, y]
  return S;
}

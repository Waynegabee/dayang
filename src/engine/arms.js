import * as THREE from 'three';

// Hands and elbows against the fighter's own body. A pose says where each hand goes and which way its elbow points, as if the body stood upright; once it turns or leans, a guarding hand can end up inside the neck and an elbow inside the chest.
// keepOff() brings such a hand out to the surface, placeElbow() swings such an elbow round to the nearest place a body allows. Poses that need no help are left alone.
const MOST = 1.75, near = (a) => a - 2 * Math.PI * Math.round(a / (2 * Math.PI)); // a shoulder turns 100°
const _q = new THREE.Quaternion(), _i = new THREE.Quaternion(), V = () => new THREE.Vector3(), _v = V(), _d = V(), _e = V(), _t = V(), _a = V(), _b = V(), _o = V();
/** chest, belly, neck and head as ellipsoids: [bone, centre y, centre z, radius x, y, z] in the bone's own frame. How deep and how wide chest and belly are is measured on the mesh, clothes included (at least 10 cm to front and back: an apron has no back; at least 17 cm to each side) */
export function girth(parts, rest) {
  const at = { 1: [], 2: [] }, mid = { 1: -0.04, 2: 0 }, side = { 1: [], 2: [] };
  for (const p of parts) { const { position: { array: P }, skinIndex: { array: S }, skinWeight: { array: W } } = p.geo.attributes; for (let i = 0; i < P.length / 3; i += 3) for (let j = i * 4; j < i * 4 + 4; j++) if (W[j] > 140 && at[S[j]] && Math.abs(P[i * 3]) < 0.12) at[S[j]].push(P[i * 3 + 2] - rest[S[j]][2]);
    for (let i = 0; i < P.length / 3; i += 3) { let t = 0; for (let j = i * 4; j < i * 4 + 4; j++) if (S[j] < 3) t += W[j]; if (t > 170) for (const b of [1, 2]) if (Math.abs(P[i * 3 + 1] - rest[b][1] - mid[b]) < 0.05) side[b].push(Math.abs(P[i * 3])); } }
  const half = (b) => { const a = side[b].sort((x, y) => x - y); return Math.max(0.17, (a[(a.length * 0.97) | 0] ?? 0) - 0.02); };
  const deep = (b) => { const a = at[b].sort((x, y) => x - y), lo = Math.min(a[(a.length * 0.04) | 0] ?? 0, -0.1), hi = Math.max(a[(a.length * 0.96) | 0] ?? 0, 0.1); return [(lo + hi) / 2, (hi - lo) / 2]; }, [c2, r2] = deep(2), [c1, r1] = deep(1);
  return [[2, 0, c2, half(2), 0.27, r2], [1, -0.04, c1, half(1), 0.2, r1], [3, 0.04, 0.015, 0.06, 0.09, 0.065], [4, 0.085, 0.045, 0.092, 0.125, 0.105]];
}
/** gq, gp: rotation and position of every bone; A: the clavicle, followed by upper arm, forearm and hand; T: where the hand goes (moved here); w: 0 leaves it, 1 clears the body. True if it had to move */
export function keepOff(body, gq, gp, A, T, w) {
  const sg = A < 8 ? 1 : -1; let hit = false; _d.copy(gp[A + 3]).sub(gp[A + 2]).normalize();
  _i.copy(gq[2]).invert(); _v.copy(T).sub(gp[2]).applyQuaternion(_i); _a.copy(gp[A + 1]).sub(gp[2]).applyQuaternion(_i); const back = _a.z + 0.16 - Math.hypot(_v.x - _a.x, _v.y - _a.y) - _v.z; // the nearer to its own shoulder, the further in front of it a hand has to be: nobody can hold one right behind the shoulder
  if (back > 0) { T.addScaledVector(_v.set(0, 0, 1).applyQuaternion(gq[2]), back * w); hit = w > 0; }
  for (const [b, cy, cz, rx, ry, rz] of body) for (const [o, m] of [[0.07, 0.04], [0, 0.025]]) { // the fist, then the wrist, with their own thickness
    _v.copy(T).addScaledVector(_d, o).sub(gp[b]).applyQuaternion(_i.copy(gq[b]).invert()); const X = rx + m, Y = ry + m, Z = rz + m, x = _v.x / X, y = (_v.y - cy) / Y, z = (_v.z - cz) / Z; if (x * x + y * y + z * z >= 1) continue;
    const ox = -0.35 * sg, oz = -0.5, vx = x - ox, vz = z - oz, a = Math.max(1e-4, vx * vx + y * y + vz * vz), h = ox * vx + oz * vz, k = (Math.sqrt(h * h - a * (ox * ox + oz * oz - 1)) - h) / a - 1; // away from a point at the back and on the other side: it comes out in front, on its own side
    T.addScaledVector(_v.set(vx * X * k, y * Y * k, vz * Z * k).applyQuaternion(gq[b]), w); hit = w > 0;
  }
  return hit;
}
/** pole: the way the pose wants the elbow to point. It says little when the arm itself points that way or the opposite, and then the least twisted place wins */
export function placeElbow(l, body, gq, gp, A, pole, dt) {
  const S = gp[A + 1], E = gp[A + 2], H = gp[A + 3], u = l.axis, d = _d.copy(H).sub(S).normalize(), q = _q.copy(_i.copy(gq[A]).invert()).multiply(gq[A + 1]), v = _v.set(q.x, q.y, q.z), w = q.w; _e.copy(d).applyQuaternion(_i);
  const a0 = v.dot(u), b0 = w * _e.dot(u) + _t.crossVectors(_e, v).dot(u), e0 = _e.dot(v), turn = (f) => { const c = Math.cos(f / 2), s = Math.sin(f / 2); return near(2 * Math.atan2(a0 * c + b0 * s, w * c - e0 * s)); }; // twist of the upper arm once the elbow has gone round by f
  const a = _a.copy(E).sub(S), r = a.dot(d), b = _b.crossVectors(d, a.addScaledVector(d, -r)), o = _o.copy(S).addScaledVector(d, r); // the circle the elbow can move on: o + a cos f + b sin f
  const at = body.map(([i, cy, cz, rx, ry, rz]) => { _i.copy(gq[i]).invert(); const to = (p, c) => { _t.copy(p); if (c) _t.sub(gp[i]); _t.applyQuaternion(_i); return [_t.x / (rx + 0.03), (_t.y - c * cy) / (ry + 0.03), (_t.z - c * cz) / (rz + 0.03)]; }; return [to(o, 1), to(a, 0), to(b, 0), to(H, 1), to(S, 1)]; });
  const bad = (f) => {
    const C = Math.cos(f), Z = Math.sin(f), over = Math.abs(turn(f)) - MOST; let n = over > 0 ? (over / 0.35) ** 2 : 0;
    for (const [o, a, b, h, s] of at) { let x = 0, y = 0, z = 0; for (let k = 0; k < 3; k++) { const e = o[k] + a[k] * C + b[k] * Z; x += e * e; y += ((e + h[k]) / 2) ** 2; z += (0.35 * s[k] + 0.65 * e) ** 2; } n += 4 * (Math.max(0, 1 - x) + Math.max(0, 1 - y) + Math.max(0, 1 - z)); } // elbow, middle of the forearm, lower half of the upper arm
    return n;
  };
  const flow = dt < 0.1 && l.elbow, was = flow ? Math.atan2(l.elbow.dot(b), l.elbow.dot(a)) : 0, on = flow && Math.abs(l.roll) > 0.02; let f = 0;
  const along = pole.dot(d) / pole.length(), sure = 0.5 * (1 - along * along);
  if (on || along < -0.93 || bad(0) > 0.02) {
    const [[o, a, b]] = at, sg = A < 8 ? 1 : -1, cost = (f) => bad(f) + Math.max(0, 0.55 - sg * (o[0] + a[0] * Math.cos(f) + b[0] * Math.sin(f))) ** 2 + sure * (1 - Math.cos(f)) + 0.3 * (turn(f) / MOST) ** 2 + (on ? 0.25 * (1 - Math.cos(f - was)) : 0); let best = cost(0);
    for (let k = 1; k < 36; k++) { const c = cost(k * Math.PI / 18); if (c < best) { best = c; f = k * Math.PI / 18; } }
    for (let h = 0.09; h > 0.004; h /= 2) for (const g of [f - h, f + h]) { const c = cost(g); if (c < best) { best = c; f = g; } }
    f = near(f); if (flow) f = near(was + THREE.MathUtils.clamp(near(f - was), -dt * 25, dt * 25)); // no jumps: at most 24° a frame
  }
  l.roll = f; (l.elbow ||= V()).copy(a).multiplyScalar(Math.cos(f)).addScaledVector(b, Math.sin(f)); if (!f) return;
  _q.setFromAxisAngle(d, f); gq[A + 1].premultiply(_q); gq[A + 2].premultiply(_q); E.sub(S).applyQuaternion(_q).add(S);
}

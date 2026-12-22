import * as THREE from 'three';

// Upper arms and thighs turn about their own length. With all of that twist in one ring of vertices at the shoulder or hip, skin and cloth are wrung inside out there.
// So each of these limbs gets three more bones at its root (driven by untwist), with none, one third and two thirds of the twist.
export const LIMBS = [[6, 7], [12, 13], [17, 18], [21, 22]], TURNS = 3; // [bone, next joint]: uarmL, uarmR, thighL, thighR
/** hands the weight on such a limb out along its length: no twist at the root, all of it near the elbow or knee */
export function spreadTwist(geo, H) {
  const P = geo.attributes.position.array, S = geo.attributes.skinIndex.array, W = geo.attributes.skinWeight.array, first = H.rest.length + H.bones.length, limb = new Map(LIMBS.map(([a, b], k) => { const p = H.rest[a], d = H.rest[b].map((v, j) => v - p[j]), l = d[0] ** 2 + d[1] ** 2 + d[2] ** 2; return [a, { p, d: d.map((v) => v / l), k }]; }));
  for (let i = 0; i < P.length / 3; i++) {
    const o = i * 4; if (![0, 1, 2, 3].some((j) => W[o + j] && limb.has(S[o + j]))) continue; const w = [];
    for (let j = 0; j < 4; j++) {
      const v = W[o + j], L = limb.get(S[o + j]); if (!v) continue; if (!L) { w.push([S[o + j], v]); continue; }
      const t = TURNS * THREE.MathUtils.clamp((L.d[0] * (P[i * 3] - L.p[0]) + L.d[1] * (P[i * 3 + 1] - L.p[1]) + L.d[2] * (P[i * 3 + 2] - L.p[2]) - 0.08) / 0.84, 0, 1), r = Math.min(TURNS - 1, Math.floor(t)), b = first + L.k * TURNS + r;
      w.push([b, v * (1 + r - t)], [r + 1 < TURNS ? b + 1 : S[o + j], v * (t - r)]);
    }
    w.sort((a, b) => b[1] - a[1]); w.length = Math.min(4, w.length); const sum = w.reduce((a, b) => a + b[1], 0); let rest = 255;
    for (let j = 3; j >= 0; j--) { const e = w[j]; S[o + j] = e ? e[0] : 0; W[o + j] = e ? (j ? Math.round((e[1] / sum) * 255) : rest) : 0; rest -= W[o + j]; }
  }
  return geo;
}
/** poses the extra bones: they follow the limb with none, one third and two thirds of its twist */
export function untwist(limbs, dt) {
  const full = 2 * Math.PI;
  for (const l of limbs) {
    let a = 2 * Math.atan2(l.q.x * l.axis.x + l.q.y * l.axis.y + l.q.z * l.axis.z, l.q.w); a += full * Math.round((l.turn - a) / full); // the turn nearest to the last one, so that nothing flips over at half a turn
    l.slip -= Math.sign(l.slip) * Math.min(Math.abs(l.slip), dt * 8); if (Math.abs(a) > 0.6 * full) { l.slip += Math.sign(a); a -= Math.sign(a) * full; } l.turn = a; // too far round: the same turn the other way; the bones in between slide over there in an eighth of a second
    l.to.forEach((b, k) => { const s = full * (k / TURNS - 1); b.quaternion.setFromAxisAngle(l.axis, a * (k / TURNS - 1) + l.slip * (s - full * Math.round(s / full))).premultiply(l.q); });
  }
}

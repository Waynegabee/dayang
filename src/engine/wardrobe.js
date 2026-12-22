// The player's own fighter: takes items out of assets/chars/me.bin (tools/blender/me_pack.py), moves them to the chosen body and tints them.
// All ten bodies share one topology, and every item was made on the same one, so an item follows the displacement of the body vertices nearest to it (shoes average over many, so that a sole does not follow single toes).
import * as THREE from 'three';
import { open, inflate, geometry, textures, shared, u16, un } from './baked.js';
import { spreadTwist } from './twist.js';
const K = 6, CELL = 0.035, clamp = THREE.MathUtils.clamp;
let file; const me = () => (file ??= open('me').then(async (B) => {
  const { n, du, geo } = B.H.body, raw = await inflate(B.at(geo)), f = (k, u) => { const r = u16(raw, k * n * 6, n * 3), o = new Float32Array(n * 3); for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) o[i * 3 + j] = un(r[j * n + i]) * u; return o; };
  const V = f(0, B.H.unit), D = { m: [], f: [] }; for (let i = 0; i < 5; i++) { D.m[i] = f(1 + i, du); D.f[i] = f(6 + i, du); }
  return { B, n, D, V: { m: V, f: V.map((v, i) => v + D.f[1][i]) }, raw: new Map(), near: new Map(), tex: new Map() };
}).catch((e) => { file = null; throw e; }));
const once = (map, k, f) => { if (!map.has(k)) map.set(k, f()); return map.get(k); };

/** the K nearest points of V for every point of P, with weights */
function nearest(P, V, k = K, soft = 0.004) {
  const n = V.length / 3, m = P.length / 3, lo = [9, 9, 9], hi = [-9, -9, -9]; for (let i = 0; i < n * 3; i++) { lo[i % 3] = Math.min(lo[i % 3], V[i]); hi[i % 3] = Math.max(hi[i % 3], V[i]); }
  const S = lo.map((l, j) => Math.floor((hi[j] - l) / CELL) + 1), at = (i) => (Math.floor((V[i * 3] - lo[0]) / CELL) * S[1] + Math.floor((V[i * 3 + 1] - lo[1]) / CELL)) * S[2] + Math.floor((V[i * 3 + 2] - lo[2]) / CELL);
  const start = new Uint32Array(S[0] * S[1] * S[2] + 1), list = new Uint32Array(n); for (let i = 0; i < n; i++) start[at(i) + 1]++; for (let i = 1; i < start.length; i++) start[i] += start[i - 1]; const fill = start.slice(); for (let i = 0; i < n; i++) list[fill[at(i)]++] = i;
  const I = new Uint32Array(m * k), W = new Float32Array(m * k), d = new Float64Array(k), id = new Uint32Array(k);
  for (let i = 0; i < m; i++) {
    const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], cx = Math.floor((x - lo[0]) / CELL), cy = Math.floor((y - lo[1]) / CELL), cz = Math.floor((z - lo[2]) / CELL); d.fill(1e9);
    for (let r = 0; r < 40 && !(d[k - 1] <= ((r - 1) * CELL) ** 2 && r); r++) for (let a = Math.max(0, cx - r); a <= Math.min(S[0] - 1, cx + r); a++) for (let b = Math.max(0, cy - r); b <= Math.min(S[1] - 1, cy + r); b++) {
      const rim = Math.abs(a - cx) === r || Math.abs(b - cy) === r;
      for (let c = cz - r; c <= cz + r; c += rim || !r ? 1 : 2 * r) { if (c < 0 || c >= S[2]) continue; const q = (a * S[1] + b) * S[2] + c;
        for (let s = start[q]; s < start[q + 1]; s++) { const v = list[s], e = (V[v * 3] - x) ** 2 + (V[v * 3 + 1] - y) ** 2 + (V[v * 3 + 2] - z) ** 2; if (e < d[k - 1]) { let j = k - 1; while (j && d[j - 1] > e) { d[j] = d[j - 1]; id[j] = id[j - 1]; j--; } d[j] = e; id[j] = v; } } }
    }
    let t = 0; for (let j = 0; j < k; j++) t += W[i * k + j] = 1 / (Math.sqrt(d[j]) + soft) ** 2; for (let j = 0; j < k; j++) { W[i * k + j] /= t; I[i * k + j] = id[j]; }
  }
  return { I, W, k };
}
const spread = ({ I, W, k }, F, out) => { for (let i = 0; i < out.length / 3; i++) for (let j = 0; j < k; j++) { const w = W[i * k + j], v = I[i * k + j] * 3; out[i * 3] += w * F[v]; out[i * 3 + 1] += w * F[v + 1]; out[i * 3 + 2] += w * F[v + 2]; } return out; };
/** new positions; normals turn by as much as the faces around them turned */
function reshape(g, P1) {
  const P0 = g.attributes.position.array, N = g.attributes.normal.array, I = g.index.array, F = [new Float32Array(N.length), new Float32Array(N.length)];
  for (let t = 0; t < I.length; t += 3) for (let s = 0; s < 2; s++) {
    const P = s ? P1 : P0, a = I[t] * 3, b = I[t + 1] * 3, c = I[t + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
    for (const i of [a, b, c]) { F[s][i] += x; F[s][i + 1] += y; F[s][i + 2] += z; }
  }
  for (let i = 0; i < N.length; i += 3) { const [A, B] = F, a = Math.hypot(A[i], A[i + 1], A[i + 2]) || 1, b = Math.hypot(B[i], B[i + 1], B[i + 2]) || 1; let x = N[i] + B[i] / b - A[i] / a, y = N[i + 1] + B[i + 1] / b - A[i + 1] / a, z = N[i + 2] + B[i + 2] / b - A[i + 2] / a; const l = Math.hypot(x, y, z) || 1; N[i] = x / l; N[i + 1] = y / l; N[i + 2] = z / l; }
  g.setAttribute('position', new THREE.BufferAttribute(P1, 3));
}
/** the copies of a body vertex (both sides of a texture seam, head and body) get one normal again: trim() sinks the skin along it, and the seam would open */
function weld(skins, n) {
  const S = new Float32Array(n * 3), each = (f) => skins.forEach(({ geo, bi }) => { const N = geo.attributes.normal.array; bi.forEach((b, i) => { if (b < n) f(N, i * 3, b * 3); }); });
  each((N, i, b) => { for (let k = 0; k < 3; k++) S[b + k] += N[i + k]; }); each((N, i, b) => { const l = Math.hypot(S[b], S[b + 1], S[b + 2]) || 1; for (let k = 0; k < 3; k++) N[i + k] = S[b + k] / l; });
}
/** pushes g out of the garments below it; rigid pieces (chain links) move as a whole, cloth bends */
function layOver(g, under, gap, rigid) {
  const P = g.attributes.position.array.slice(), n = P.length / 3, I = g.index.array, v = [], m = []; for (const u of under) { const p = u.attributes.position.array, q = u.attributes.normal.array; for (let i = 0; i < p.length; i += 3) if (q[i + 1] > 0.5 || q[i] * p[i] + q[i + 2] * (p[i + 2] + 0.02) > -0.02) { v.push(p[i], p[i + 1], p[i + 2]); m.push(q[i], q[i + 1], q[i + 2]); } } // not the inside of a collar
  const V = Float32Array.from(v), M = Float32Array.from(m);
  const near = nearest(P, V, 4), Q = spread(near, V, new Float32Array(n * 3)), R = spread(near, M, new Float32Array(n * 3)); let push = new Float32Array(n);
  for (let i = 0; i < n; i++) { const j = i * 3, l = Math.hypot(R[j], R[j + 1], R[j + 2]) || 1; for (let k = 0; k < 3; k++) R[j + k] /= l; const s = (P[j] - Q[j]) * R[j] + (P[j + 1] - Q[j + 1]) * R[j + 1] + (P[j + 2] - Q[j + 2]) * R[j + 2]; push[i] = Math.hypot(P[j] - Q[j], P[j + 1] - Q[j + 1], P[j + 2] - Q[j + 2]) < 0.07 ? Math.max(0, gap - s) : 0; }
  const root = Uint32Array.from({ length: n }, (_, i) => i), find = (i) => { while (root[i] !== i) i = root[i] = root[root[i]]; return i; };
  if (rigid) { for (let t = 0; t < I.length; t += 3) { root[find(I[t + 1])] = find(I[t]); root[find(I[t + 2])] = find(I[t]); } const most = new Map(); for (let i = 0; i < n; i++) { const r = find(i), m = once(most, r, () => [0, 0, 0, 0]); m[0] = Math.max(m[0], push[i]); for (let k = 0; k < 3; k++) m[k + 1] += R[i * 3 + k]; } for (let i = 0; i < n; i++) { const m = most.get(find(i)), l = Math.hypot(m[1], m[2], m[3]) || 1; for (let k = 0; k < 3; k++) P[i * 3 + k] += (m[0] * m[k + 1]) / l; } }
  else { const key = new Map(), w = Uint32Array.from(push, (_, i) => once(key, P[i * 3] + ',' + P[i * 3 + 1] + ',' + P[i * 3 + 2], () => i)); // both sides of a seam move alike
    for (let it = 0; it < 14; it++) { const s = new Float32Array(n), c = new Float32Array(n); for (let t = 0; t < I.length; t += 3) { const [a, b, e] = [w[I[t]], w[I[t + 1]], w[I[t + 2]]], m = push[a] + push[b] + push[e]; for (const i of [a, b, e]) { s[i] += m / 3; c[i]++; } } const q = push; push = q.map((_, j) => { const i = w[j], v = q[i]; return it < 10 ? Math.max(v, c[i] ? s[i] / c[i] : 0) : c[i] ? (v + s[i] / c[i]) / 2 : v; }); } for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) P[i * 3 + k] += push[i] * R[i * 3 + k]; }
  reshape(g, P);
}
/** widens a band around the head until it lies on the hair or towel below it; every column of the band moves as one, and stiff keeps the front (a lens) in shape */
function around(gs, under, gap, stiff) {
  const N = 72, bin = (x, z) => Math.floor(((Math.atan2(x, z) / Math.PI + 1) / 2) * N) % N, each = (g, f) => { const P = g.attributes.position.array; for (let i = 0; i < P.length; i += 3) f(P[i], P[i + 1], P[i + 2]); };
  let a = 9, b = -9; gs.forEach((g) => each(g, (x, y, z) => { a = Math.min(a, z); b = Math.max(b, z); })); const c = (a + b) / 2, top = new Float32Array(N).fill(-9), low = new Float32Array(N).fill(9), inn = new Float32Array(N).fill(9), out = new Float32Array(N);
  gs.forEach((g) => each(g, (x, y, z) => { const k = bin(x, z - c); top[k] = Math.max(top[k], y); })); gs.forEach((g) => each(g, (x, y, z) => { const k = bin(x, z - c); if (y > top[k] - 0.045) { low[k] = Math.min(low[k], y); inn[k] = Math.min(inn[k], Math.hypot(x, z - c)); } }));
  under.forEach((g) => each(g, (x, y, z) => { const k = bin(x, z - c), r = Math.hypot(x, z - c); if (y > low[k] + (stiff ? 0.012 : 0) && y < top[k] && r < inn[k] + 0.03) out[k] = Math.max(out[k], r); })); // what sticks out further is a visor
  const at = (q, k) => q[(k + N) % N]; let push = out.map((r, k) => (inn[k] < 9 && r ? Math.max(0, r - inn[k] + gap) : 0)); if (stiff) { const F = Math.round(N * 0.14), m = Math.max(...Array.from({ length: 2 * F + 1 }, (_, i) => at(push, N / 2 - F + i))); for (let i = -F; i <= F; i++) push[N / 2 + i] = m; }
  push = push.map((v, k) => Math.max(v, at(push, k - 1), at(push, k + 1))); for (let r = 0; r < 3; r++) push = push.map((v, k) => Math.max(v * 0.7, (at(push, k - 1) + 2 * v + at(push, k + 1)) / 4));
  for (const g of gs) { const P = g.attributes.position.array.slice(); for (let i = 0; i < P.length; i += 3) { const x = P[i], z = P[i + 2] - c, l = Math.hypot(x, z) || 1, t = ((Math.atan2(x, z) / Math.PI + 1) / 2) * N - 0.5, k = Math.floor(t), d = at(push, k) * (1 - t + k) + at(push, k + 1) * (t - k); P[i] += (d * x) / l; P[i + 2] += (d * z) / l; } reshape(g, P); }
}
const OVER = { acc_headband: ['hair_bob', 'hair_towel'], acc_goggles: ['hair_towel', 'hair_cap'] };
/** skin under clothing is left out, except for a margin next to every opening. The margin is sunk a little, and deeper where the pack says that it would come through the cloth in a fighting pose */
function trim(skins, hid, sink, V, ROWS) {
  const ring = Uint8Array.from(hid, (h) => (h ? 9 : 0)), SINK = [0, 40, 70, 100, 120, 120, 120, 120, 120], DEEP = 140, NEAR = 3; // as in tools/blender/export.py, in tenths of a millimetre
  for (let r = 1; r <= ROWS; r++) for (const { geo, bi } of skins) { const I = geo.index.array; for (let t = 0; t < I.length; t += 3) { const v = [bi[I[t]], bi[I[t + 1]], bi[I[t + 2]]]; if (v.some((q) => ring[q] < r)) for (const q of v) if (ring[q] === 9) ring[q] = r; } }
  for (const { geo, bi } of skins) {
    const I = geo.index.array, o = [], P = geo.attributes.position.array, N = geo.attributes.normal.array;
    for (let t = 0; t < I.length; t += 3) { const v = [bi[I[t]], bi[I[t + 1]], bi[I[t + 2]]]; if (v.some((q) => !ring[q]) || v.every((q) => ring[q] <= ROWS && (sink[q] <= DEEP || (ring[q] <= NEAR && V[q * 3 + 1] > 1.12)))) o.push(I[t], I[t + 1], I[t + 2]); } geo.setIndex(new THREE.BufferAttribute(new Uint16Array(o), 1));
    bi.forEach((b, i) => { const d = ring[b] > 0 && ring[b] <= ROWS ? Math.min(ring[b] > 1 ? DEEP : 80, Math.max(SINK[ring[b]], sink[b])) / 1e4 : 0; for (let k = 0; d && k < 3; k++) P[i * 3 + k] -= N[i * 3 + k] * d; });
  }
}
/** cloth: evens out a displacement over the mesh, so that neighbours that follow different limbs (armpit, crotch) are not torn apart */
function even(P, I, d, rounds = 8) {
  const n = P.length / 3, key = new Map(), w = new Uint32Array(n); for (let i = 0; i < n; i++) w[i] = once(key, P[i * 3] + ',' + P[i * 3 + 1] + ',' + P[i * 3 + 2], () => key.size);
  const m = key.size, nb = Array.from({ length: m }, () => new Set()); for (let t = 0; t < I.length; t += 3) for (let a = 0; a < 3; a++) { const p = w[I[t + a]], q = w[I[t + ((a + 1) % 3)]]; if (p !== q) { nb[p].add(q); nb[q].add(p); } }
  let D = new Float32Array(m * 3); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) D[w[i] * 3 + k] = d[i * 3 + k];
  for (let r = 0; r < rounds; r++) { const E = D.slice(); for (let i = 0; i < m; i++) if (nb[i].size) for (let k = 0; k < 3; k++) { let s = 0; for (const j of nb[i]) s += D[j * 3 + k]; E[i * 3 + k] = 0.5 * D[i * 3 + k] + (0.5 * s) / nb[i].size; } D = E; }
  return P.map((v, j) => v + D[w[(j / 3) | 0] * 3 + (j % 3)]);
}
/** a top over trousers, on a grid of directions around the hips and heights: the top is widened until it lies outside the trousers, whose waist then ends 5 cm above the hem and is
    drawn in towards that edge, so that it does not come through in motion. Where the top is open in front nothing is cut, and nothing at all under an open shirt, which swings away from the body. */
function tuck(tops, legs, open) {
  const N = 96, ROW = 0.01, HEM = 0.05, each = (gs, f) => { for (const g of gs) { const P = g.attributes.position.array; for (let i = 0; i < P.length / 3; i++) f(P[i * 3], P[i * 3 + 1], P[i * 3 + 2], i); } }, body = (x) => Math.abs(x) < 0.3;
  let a = 9, b = -9, waist = 0, foot = 9; each(legs, (x, y, z) => { waist = Math.max(waist, y); if (y > 0.9) { a = Math.min(a, z); b = Math.max(b, z); } }); each(tops, (x, y) => { if (body(x)) foot = Math.min(foot, y); }); if (foot > waist) return;
  const c = (a + b) / 2, y0 = foot - 0.03, up = Math.ceil((waist - y0) / ROW), H = up + 14, col = (x, z) => ((Math.atan2(x, z - c) / Math.PI + 1) / 2) * N, cell = (x, y, z) => { const r = Math.floor((y - y0) / ROW); return r >= 0 && r < H && body(x) ? r * N + (Math.floor(col(x, z)) % N) : -1; };
  const grid = (gs, pick, empty) => { const G = new Float32Array(N * H).fill(empty); each(gs, (x, y, z) => { const q = cell(x, y, z); if (q >= 0) G[q] = pick(G[q], Math.hypot(x, z - c)); }); return G; };
  const wide = (G, pick, n) => G.map((v, q) => { const r = (q / N) | 0, k = q % N; for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) if (r + i >= 0 && r + i < H) v = pick(v, G[(r + i) * N + ((k + j + N) % N)]); return v; });
  const leg = wide(grid(legs, Math.max, 0), Math.max, 1), inn = grid(tops, Math.min, 9); let push = wide(inn.map((t, q) => (t < 9 && leg[q] ? Math.max(0, leg[q] + 0.006 - t) : 0)), Math.max, 2);
  for (let q = N; q < push.length; q++) push[q] = Math.max(push[q], push[q - N] - 0.0035); // above the waist the cloth slopes back to the body
  const blur = (G, n) => { for (let t = 0; t < n; t++) G = G.map((v, q) => { const r = (q / N) | 0, k = q % N; return (2 * v + G[r * N + ((k + 1) % N)] + G[r * N + ((k + N - 1) % N)] + G[Math.min(H - 1, r + 1) * N + k] + G[Math.max(0, r - 1) * N + k]) / 6; }); return G; }; push = blur(push, 4);
  const out = wide(grid(tops, Math.max, 0), Math.max, 1).map((v, q) => (v ? v + push[q] : 0)), run = (G, pick) => G.map((v, q) => { for (let i = -4; i <= 4; i++) { const p = q + i * N; if (p >= 0 && p < G.length && G[p]) v = pick(v, G[p]); } return v; }), taut = run(run(out, Math.max), Math.min);
  const fill = blur(out.map((v, q) => (v ? Math.max(0, taut[q] - v - 0.006) : 0)), 3); push = push.map((v, q) => v + fill[q]); // cloth hangs across the hollow between a belly and the waistband
  for (const g of tops) { const P = g.attributes.position.array.slice(); let any = false; each([g], (x, y, z, i) => {
    const v = clamp((y - y0) / ROW - 0.5, 0, H - 1), r = Math.min(H - 2, Math.floor(v)), h = col(x, z) - 0.5 + N, k = Math.floor(h), f = h - k, at = (r) => push[r * N + (k % N)] * (1 - f) + push[r * N + ((k + 1) % N)] * f, d = body(x) && v < H - 1 ? at(r) * (1 - v + r) + at(r + 1) * (v - r) : 0, l = Math.hypot(x, z - c) || 1;
    if (d > 0) { P[i * 3] += (d * x) / l; P[i * 3 + 2] += (d * (z - c)) / l; any = true; } }); if (any) reshape(g, P); }
  if (open) return;
  const top = wide(grid(tops, Math.min, 9), Math.min, 1), hem = new Float32Array(N).fill(9), full = new Uint8Array(N); each(tops, (x, y, z) => { if (body(x)) { const k = Math.floor(col(x, z)) % N; hem[k] = Math.min(hem[k], y); if (y > waist - 0.03 && y < waist + 0.06) full[k] = 1; } });
  const low = hem.map((h, k) => { for (let j = -2; j <= 2; j++) { const q = (k + j + N) % N; h = Math.max(h, full[q] ? hem[q] : 9); } return h; });
  for (const g of legs) { const P = g.attributes.position.array.slice(), I = g.index.array, over = new Float32Array(P.length / 3), o = []; each([g], (x, y, z, i) => { const u = (over[i] = y - low[Math.floor(col(x, z)) % N]); if (u < -0.012) return;
      const q = cell(x, y, z), l = Math.hypot(x, z - c) || 1, w = clamp((u + 0.012) / 0.012, 0, 1), d = w * clamp(Math.max(0.01 * clamp(u / HEM, 0, 1), q >= 0 && top[q] < 9 ? l - top[q] + 0.005 : 0), 0, 0.05); P[i * 3] -= (d * x) / l; P[i * 3 + 2] -= (d * (z - c)) / l; });
    for (let t = 0; t < I.length; t += 3) if (Math.min(over[I[t]], over[I[t + 1]], over[I[t + 2]]) < HEM) o.push(I[t], I[t + 1], I[t + 2]); if (o.length < I.length) g.setIndex(new THREE.BufferAttribute(new I.constructor(o), 1)); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); }
}
/** the sports top under an open shirt: only what shows between the front edges is left in place. Behind them it is drawn in towards the body, and further back left out: an arm brought forward pulls the side of the shirt into the chest, and the top would come through */
function behindFront(g, shirt) {
  const R = 0.13, ROW = 0.02, H = 90, edge = [0, 1].map(() => new Float32Array(H).fill(9)), side = (x) => (x < 0 ? 0 : 1), row = (y) => clamp(Math.floor(y / ROW), 0, H - 1), P = g.attributes.position.array.slice(), I = g.index.array, far = new Float32Array(P.length / 3), o = [];
  for (const s of shirt) { const Q = s.attributes.position.array; for (let i = 0; i < Q.length; i += 3) if (Math.abs(Q[i]) < 0.25) { const e = edge[side(Q[i])], r = row(Q[i + 1]); e[r] = Math.min(e[r], Math.abs(Math.atan2(Q[i], Q[i + 2]))); } }
  for (let i = 0; i < far.length; i++) { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], e = edge[side(x)], r = row(y), a = Math.max(...[r - 1, r, r + 1].map((q) => (e[q] < 9 ? e[q] : 0))), d = (far[i] = (Math.abs(Math.atan2(x, z)) - a) * R), t = clamp((d - 0.02) / 0.05, 0, 1), l = Math.hypot(x, z) || 1, m = 0.026 * t * t * (3 - 2 * t); P[i * 3] -= (m * x) / l; P[i * 3 + 2] -= (m * z) / l; }
  for (let t = 0; t < I.length; t += 3) if (Math.min(far[I[t]], far[I[t + 1]], far[I[t + 2]]) < 0.1) o.push(I[t], I[t + 1], I[t + 2]);
  reshape(g, P); g.setIndex(new THREE.BufferAttribute(new I.constructor(o), 1));
}
const OPEN = new Set(['top_aloha']); // open shirts: a woman wears the sports top under them
const lin = (c) => new THREE.Color(c).toArray();
/** w: { sex, build, skin, hair, top, bottom (colours), items (names) } from customLook() */
export async function loadWardrobe(w) {
  const F = await me(), { B, n } = F, H = B.H, items = w.items.map((k) => (w.sex === 'f' && H.items[k + '_f'] ? k + '_f' : k)), top = items.find((k) => k.startsWith('top_')), bra = w.sex === 'f' && (!top || OPEN.has(top)) ? ['top_bra'] : []; // …_f: the woman's own version
  const names = ['skin_' + w.sex, ...bra, ...items].filter((k) => H.items[k]), ink = { skin: lin(w.skin), hair: lin(w.hair), top: lin(w.top), bottom: lin(w.bottom) };
  const hold = [...new Set(names.flatMap((k) => H.items[k].parts.map((p) => p.m.tex)).filter((t) => H.tex[t]))].map((t) => { const e = once(F.tex, t, () => ({ t, uses: 0, job: textures(B, [t]) })); e.uses++; return e; });
  const [raws, com, ...own] = await Promise.all([Promise.all(names.map((k) => once(F.raw, k, () => inflate(B.at(H.items[k].geo))))), shared(), ...hold.map((e) => e.job)]), T = Object.assign({}, com, ...own);
  const D = F.D[w.sex][w.build], move = {}, hid = new Uint8Array(n), sink = new Uint8Array(n), parts = [], skins = [], geos = {}; let scalp;
  for (const on of 'mf') { const D0 = F.D[on][1]; move[on] = on === w.sex && w.build === 1 ? null : D.map((v, i) => v - D0[i]); }
  names.forEach((k, q) => {
    const it = H.items[k], raw = raws[q], M = move[it.on]; geos[k] = [];
    if (it.hide !== undefined) for (let i = 0; i < n; i++) { hid[i] |= (raw[it.hide + (i >> 3)] >> (i & 7)) & 1; sink[i] = Math.max(sink[i], raw[it.sink + i]); }
    if (it.scalp !== undefined) scalp = raw.subarray(it.scalp, it.scalp + n);
    it.parts.forEach((p, i) => {
      const geo = geometry(p, raw, H.unit), P = geo.attributes.position.array, bi = p.bi !== undefined && u16(raw, p.bi, p.nv), m = { ...p.m, tex: T[p.m.tex], vcol: p.c !== undefined }; geos[k].push(geo); if (bi) skins.push({ geo, bi, m });
      if (M && bi) reshape(geo, P.map((v, j) => { const b = bi[(j / 3) | 0]; return b < n ? v + M[b * 3 + (j % 3)] : v; })); else if (M && !k.startsWith('skin_')) { const near = once(F.near, k + i, () => (k.startsWith('shoes_') ? nearest(P, F.V[it.on], 60, 0.03) : nearest(P, F.V[it.on]))); reshape(geo, /^(top|bottom)_|neckTowel/.test(k) ? even(P, geo.index.array, spread(near, M, new Float32Array(P.length))) : spread(near, M, P.slice())); }
      if (m.tint) { m.mul = ink[m.tint].map((v, j) => v / (m.tint0?.[j] ?? 0.6)); m.mask = !m.alpha && !!m.tex; }
      if (k === 'acc_neckTowel') m.lift = 0.02; // drawn as if this much (metres) nearer to the camera, so that a loose shirt does not show through it
      parts.push({ name: p.name, geo, morphs: p.morphs?.map((x) => x.name), mat: m });
    });
  });
  if (geos.top_bra && move.f) geos.top_bra.forEach((g) => layOver(g, skins.map((q) => q.geo), 0.004, false)); // moved to another body its lower edge lags behind a belly
  if (geos.top_bra && OPEN.has(top)) geos.top_bra.forEach((g) => behindFront(g, geos[top]));
  const V = F.V[w.sex], leg = names.some((k) => k.startsWith('bottom_')), chest = w.sex === 'm' || names.some((k) => k.startsWith('top_')); // never undressed: without trousers (or a top on a woman) that part of the body is left out
  if (!leg || !chest) for (let i = 0; i < n; i++) { const x = Math.abs(V[i * 3]), y = V[i * 3 + 1]; if ((!leg && y > 0.1 && y < 1.06 && x < 0.3) || (!chest && y > 0.95 && y < 1.46 && x < 0.24)) hid[i] = 1; }
  if (move[w.sex]) weld(skins, n);
  trim(skins, hid, sink, V, names.some((k) => H.items[k].wide) ? 8 : 4);
  if (scalp) for (const { geo, bi, m } of skins) { // stubble and hairlines: the scalp takes on the hair colour, darkened because short hair shades itself
    const C = Float32Array.from(bi, (b) => (b < n ? scalp[b] / 255 : 0)); if (C.some((v) => v)) { geo.setAttribute('aScalp', new THREE.BufferAttribute(C, 1)); m.scalp = ink.hair.map((v) => 0.02 + 0.5 * v); }
  }
  const legs = names.filter((k) => k.startsWith('bottom_')).flatMap((k) => geos[k]); if (geos[top] && legs.length) tuck(geos[top], legs, OPEN.has(top));
  const worn = [...(geos[top] || []), ...(geos.top_bra || [])]; if (worn.length) { geos.acc_neckTowel?.forEach((g) => layOver(g, worn, 0.007, false)); geos.acc_chain?.forEach((g) => layOver(g, worn, 0.003, true)); }
  for (const k in OVER) for (const h of OVER[k]) if (geos[k] && geos[h]) around(geos[k], geos[h], 0.0015, k === 'acc_goggles');
  const S = H.sex[w.sex], free = () => { parts.forEach((p) => p.geo.dispose()); hold.forEach((e) => e.uses--); const idle = [...F.tex.values()].filter((e) => !e.uses); idle.slice(0, Math.max(0, idle.length - 8)).forEach((e) => { F.tex.delete(e.t); e.job.then((x) => Object.values(x[e.t]).forEach((t) => { t.dispose(); t.image?.close?.(); })); }); };
  const body = { bones: H.bones, parent: H.parent, rest: S.rest[w.build], xrest: S.xrest[w.build], eye: S.eye }; parts.forEach((p) => spreadTwist(p.geo, body)); return { baked: { uses: 1, free, parts, H: body } };
}

// Turns a character spec into skinned geometry layers (skin, clothes, hair, shoes...) sculpted as SDFs.
import * as THREE from 'three';
import { Sculpt, cone, ell, rbox, torus, mesh, smin, smax, sstep, clamp, noise3, lerp } from './sdf.js';

export const SK = {
  hips: [0, 0.96, 0], spine: [0, 1.08, 0], chest: [0, 1.24, -0.01], neck: [0, 1.47, -0.02], head: [0, 1.565, 0],
  clav: [0.04, 1.42, 0], sh: [0.19, 1.42, -0.015], ua: 0.28, fa: 0.26, k1: 0.085, k2: 0.038,
  hip: [0.095, 0.93, 0], knee: [0.122, 0.50, 0.005], ankle: [0.145, 0.085, -0.01], toe: [0.145, 0.03, 0.11],
};
const Q = Math.SQRT1_2, D = [Q, -Q, 0];
const along = (t, s = 1) => [s * (SK.sh[0] + D[0] * t), SK.sh[1] + D[1] * t, SK.sh[2]];
export const BONES = ['hips', 'spine', 'chest', 'neck', 'head', 'clavL', 'uarmL', 'farmL', 'handL', 'fin1L', 'fin2L', 'clavR', 'uarmR', 'farmR', 'handR', 'fin1R', 'fin2R', 'thighL', 'shinL', 'footL', 'toeL', 'thighR', 'shinR', 'footR', 'toeR'];
export const BI = Object.fromEntries(BONES.map((b, i) => [b, i]));
export const PARENT = [-1, 0, 1, 2, 3, 2, 5, 6, 7, 8, 9, 2, 11, 12, 13, 14, 15, 0, 17, 18, 19, 0, 21, 22, 23];
export const REST = (() => {
  const m = (p, s) => [p[0] * s, p[1], p[2]], r = [];
  r.push(SK.hips, SK.spine, SK.chest, SK.neck, SK.head);
  for (const s of [1, -1]) r.push(m(SK.clav, s), m(SK.sh, s), along(SK.ua, s), along(SK.ua + SK.fa, s), along(SK.ua + SK.fa + SK.k1, s), along(SK.ua + SK.fa + SK.k1 + SK.k2, s));
  for (const s of [1, -1]) r.push(m(SK.hip, s), m(SK.knee, s), m(SK.ankle, s), m(SK.toe, s));
  return r;
})();

// analytic skin weights: the same function drives skin and every clothing layer so they deform together
function weightsAt(x, y, z, fat, out) {
  const s = x >= 0 ? 0 : 1, ax = Math.abs(x);
  const rx = ax - SK.sh[0], ry = y - SK.sh[1], rz = z - SK.sh[2];
  const al = rx * Q - ry * Q, px = rx - al * Q, py = ry + al * Q, perp = Math.sqrt(px * px + py * py + rz * rz);
  const lim = 0.085 + 0.03 * fat, under = Math.max(0, -(rx + ry) * Q) * (1 - sstep(0.17, 0.27, al)); // ribs next to the armpit stay with the torso
  let arm = sstep(-0.085, 0.035, al) * (1 - sstep(lim - 0.012, lim + 0.085, perp + under * 0.75));
  if (al > 0.3 && perp < 0.17) arm = 1;
  const w = out; w.length = 0; const push = (b, v) => { if (v > 0.002) w.push([b, v]); };
  const A = s ? 11 : 5;
  if (arm > 0) {
    const e = sstep(SK.ua - 0.05, SK.ua + 0.05, al), h = sstep(SK.ua + SK.fa - 0.025, SK.ua + SK.fa + 0.02, al);
    const K1 = SK.ua + SK.fa + SK.k1, K2 = K1 + SK.k2, thumb = rz > 0.0462 ? 1 : 0;
    const f1 = thumb ? 0 : sstep(K1 - 0.012, K1 + 0.008, al), f2 = thumb ? 0 : sstep(K2 - 0.008, K2 + 0.008, al);
    push(A + 1, arm * (1 - e)); push(A + 2, arm * e * (1 - h)); push(A + 3, arm * h * (1 - f1)); push(A + 4, arm * f1 * (1 - f2)); push(A + 5, arm * f2);
  }
  const rest = 1 - arm; if (rest <= 0.002) return w;
  const leg = 1 - sstep(0.84, 0.97, y);
  if (leg > 0) {
    const L = sstep(-0.02, 0.02, x), k = 1 - sstep(0.445, 0.555, y), a = 1 - sstep(0.075, 0.135, y), t = a * sstep(0.075, 0.115, z);
    for (const [b, v] of [[17, L], [21, 1 - L]]) { const q = rest * leg * v; push(b, q * (1 - k)); push(b + 1, q * k * (1 - a)); push(b + 2, q * a * (1 - t)); push(b + 3, q * t); }
  }
  const tor = rest * (1 - leg); if (tor <= 0.002) return w;
  const a1 = sstep(0.98, 1.09, y), a2 = sstep(1.12, 1.25, y), yh = y + Math.max(0, z) * 0.35;
  const a3 = sstep(1.445, 1.51, yh) * (1 - sstep(0.08, 0.13, ax) * (1 - sstep(1.5, 1.53, y))), a4 = sstep(1.53, 1.585, yh);
  const cl = sstep(0.05, 0.15, ax) * sstep(1.32, 1.42, y) * 0.75;
  push(0, tor * (1 - a1)); push(1, tor * a1 * (1 - a2));
  const c = tor * a2 * (1 - a3); push(2, c * (1 - cl)); push(A, c * cl);
  push(3, tor * a3 * (1 - a4)); push(4, tor * a3 * a4);
  return w;
}

const C = (h) => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; };
const mix = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];

function torso(S, o, g = 0, soft = 0) {
  const { B, M, Be, F } = o, k = 0.05 + soft;
  S.add(ell([0, 0.955, -0.008], [0.148 + 0.03 * B + 0.008 * F + g, 0.105 + g, 0.103 + 0.02 * B + g]), 0.01);
  S.add(ell([0, 1.09, 0], [0.128 + 0.04 * B - 0.018 * F + 0.02 * Be + g, 0.14, 0.092 + 0.022 * B + 0.03 * Be + g]), k);
  S.add(ell([0, 1.265, -0.014], [0.166 + 0.034 * B - 0.032 * F + g, 0.175 + g, 0.112 + 0.025 * B + g]), k);
  if (Be > 0.05) S.add(ell([0, 1.07, 0.045], [0.125 + 0.03 * B + g, 0.13, 0.065 + 0.085 * Be + g]), 0.05);
  if (F > 0.5) S.both((s) => ell([s * 0.068, 1.285, 0.075], [0.066 + g, 0.064 + g, 0.055 + g]), 0.035 + soft);
  else S.both((s) => ell([s * 0.078, 1.318, 0.078 + 0.012 * B], [0.082 + g, 0.054 + g, 0.036 + 0.014 * M + g], 0, s * 0.18), 0.028 + soft);
  S.both((s) => ell([s * (0.128 + 0.02 * B - 0.02 * F), 1.25, -0.035], [0.05 + 0.02 * M - 0.01 * F + g, 0.13, 0.055 + g]), 0.045);
  S.both((s) => cone([s * 0.035, 1.505, -0.035], [s * 0.155, 1.448, -0.022], 0.038 + 0.018 * M + g, 0.036 + 0.012 * B + g), 0.045);
  S.both((s) => ell([s * (0.2 + 0.012 * B), 1.402, -0.012], [0.058 + 0.024 * B + 0.006 * M + g, 0.066 + 0.018 * B + g, 0.062 + 0.02 * B + g]), 0.04);
  S.both((s) => ell([s * 0.07, 0.925, -0.062], [0.08 + 0.01 * B + g, 0.085 + g, 0.066 + 0.012 * F + g]), 0.04);
}
function arms(S, o, g = 0, from = 0, to = 1) {
  const { B, M } = o, L = SK.ua + SK.fa, a = Math.max(0, from * L), b = to * L;
  const fa = o.F ? 0.87 : 1, r = (t) => fa * (t < SK.ua ? lerp(0.05 + 0.022 * B, 0.041 + 0.012 * B, t / SK.ua) : lerp(0.043 + 0.014 * B, 0.028 + 0.006 * B, (t - SK.ua) / SK.fa));
  if (a < SK.ua) S.both((s) => cone(along(a, s), along(Math.min(b, SK.ua), s), r(a) + g, r(Math.min(b, SK.ua)) + g), 0.035);
  if (b > SK.ua) S.both((s) => cone(along(Math.max(a, SK.ua), s), along(b, s), r(SK.ua + 0.001) + g, r(b) + g), 0.02);
  if (g < 0.012) {
    S.both((s) => { const c = along(0.145, s); return ell([c[0], c[1], c[2] + 0.02], [0.085, 0.034 + 0.014 * B + 0.006 * M, 0.034 + 0.016 * M + 0.012 * B], 0, -s * Math.PI / 4); }, 0.02);
    S.both((s) => { const c = along(0.13, s); return ell([c[0], c[1], c[2] - 0.022], [0.09, 0.036 + 0.014 * B, 0.03 + 0.014 * M + 0.012 * B], 0, -s * Math.PI / 4); }, 0.02);
    S.both((s) => { const c = along(SK.ua + 0.07, s); return ell([c[0], c[1], c[2] + 0.006], [0.085, 0.04 + 0.014 * B, 0.044 + 0.012 * M + 0.01 * B], 0, -s * Math.PI / 4); }, 0.025);
  }
}
function abs(S, o) { if (o.M > 0.45 && o.Be < 0.3 && !o.F) for (const y of [1.055, 1.11, 1.165]) S.both((s) => ell([s * 0.031, y, 0.086 + 0.022 * o.B + 0.03 * o.Be], [0.031, 0.026, 0.004 + 0.006 * o.M]), 0.02); }
function legs(S, o, g = 0, yEnd = 0.09) {
  const { B, M, F } = o;
  const H = (s) => [s * 0.09, 0.9, 0], K = (s) => [s * 0.122, 0.5, 0.005], A = (s) => [s * 0.145, Math.max(0.09, yEnd), -0.01];
  S.both((s) => cone(H(s), K(s), 0.08 + 0.02 * B + 0.005 * F + g, 0.054 + 0.012 * B + g), 0.025);
  S.both((s) => ell([s * 0.114, 0.72, 0.028], [0.062 + 0.012 * B + g, 0.17, 0.056 + 0.014 * M + 0.01 * B + g]), 0.03);
  if (yEnd < 0.45) {
    S.both((s) => cone(K(s), A(s), 0.05 + 0.01 * B + g, 0.034 + 0.005 * B + g), 0.02);
    S.both((s) => ell([s * 0.129, 0.375, -0.03], [0.046 + 0.01 * B + g, 0.105, 0.046 + 0.01 * M + 0.008 * B + g]), 0.025);
    S.both((s) => ell([s * 0.122, 0.505, 0.03], [0.036 + g, 0.042, 0.03 + g]), 0.02);
  }
}

// head is sculpted in local units (chin y=0, crown y=.25) and placed on the skull bone
const HS = 1.19, HY = 1.546;
const hd = (x, y, z) => [x * HS, HY + y * HS, z * HS + 0.004];
const hr = (r) => r.map((v) => v * HS);
function headSculpt(S, o, f) {
  const { B, F } = o, jw = f.jaw ?? 0.5, ns = f.nose ?? 0.5, bw = F ? 0.15 : (f.brow ?? 0.6), ck = f.cheek ?? 0.5, ch = f.chin ?? 0.5;
  S.add(cone([0, 1.44, -0.03], [0, 1.6, -0.012], 0.058 + 0.02 * B - 0.012 * F, 0.053 + 0.014 * B - 0.01 * F), 0.045);
  if (!F) S.both((s) => cone([s * 0.018, 1.45, 0.012], [s * 0.052, 1.6, -0.025], 0.014, 0.018), 0.018);
  S.add(ell(hd(0, 0.158, -0.012), hr([0.077, 0.09, 0.097])), 0.03);
  const gx = F ? 0.035 + 0.006 * jw : 0.041 + 0.009 * jw, gy = F ? 0.058 : 0.05; // jaw corner
  S.add(ell(hd(0, 0.104, 0.024), hr([F ? 0.055 : 0.057 + 0.004 * jw, 0.08, 0.061])), 0.026);
  S.both((s) => cone(hd(s * gx, gy, -0.004), hd(s * 0.013, 0.019, 0.056), (0.0165 + 0.003 * jw) * HS, (0.0125 + 0.003 * ch) * HS), 0.022);
  S.both((s) => cone(hd(s * gx, gy, -0.004), hd(s * 0.05, 0.112, -0.012), (0.0165 + 0.003 * jw) * HS, 0.011 * HS), 0.034);
  S.add(ell(hd(0, 0.017, 0.06), hr([(F ? 0.014 : 0.019) + 0.01 * ch, 0.016, 0.0175 + 0.006 * ch])), 0.02);
  S.both((s) => ell(hd(s * 0.043, 0.1, 0.045), hr([0.018, 0.013, 0.016 + 0.005 * ck])), 0.034);
  S.add(cone(hd(-0.036, 0.142, 0.068), hd(0.036, 0.142, 0.068), 0.013 * HS + 0.006 * bw, 0.013 * HS + 0.006 * bw), 0.022);
  S.subBoth((s) => ell(hd(s * 0.032, 0.121, 0.099), hr([0.021, 0.0125, 0.017])), 0.014);
  S.add(cone(hd(0, 0.134, 0.082), hd(0, 0.092, 0.1 + 0.01 * ns), 0.0075 * HS, (0.0105 + 0.004 * ns) * HS), 0.014);
  S.both((s) => ell(hd(s * (0.0125 + 0.004 * ns), 0.086, 0.09), hr([0.0095, 0.0085, 0.011])), 0.008);
  const lp = f.lips ?? 0.5;
  S.add(ell(hd(0, 0.054, 0.07), hr([0.027, 0.021, 0.02])), 0.018);
  S.add(cone(hd(-0.017, 0.0605, 0.0835), hd(0.017, 0.0605, 0.0835), 0.0038 + 0.003 * lp, 0.0038 + 0.003 * lp), 0.007);
  S.add(cone(hd(-0.013, 0.0485, 0.082), hd(0.013, 0.0485, 0.082), 0.0044 + 0.0034 * lp, 0.0044 + 0.0034 * lp), 0.008);
  S.sub(cone(hd(-0.023, 0.0548, 0.0905), hd(0.023, 0.0548, 0.0905), 0.0026, 0.0026), 0.004);
  S.both((s) => ell(hd(s * 0.079, 0.112, -0.008), hr([0.0095, 0.03, 0.019]), 0.2, -s * 0.22), 0.012);
  S.subBoth((s) => ell(hd(s * 0.09, 0.116, 0), hr([0.007, 0.018, 0.0105]), 0.2, -s * 0.22), 0.006);
}

function handField(o, glove) { // evaluated in bind space for |x|; x mirrored outside
  const g = glove ? 0.0045 : 0, H = new Sculpt(), m = 1.16;
  const c = (a, b, r1, r2) => cone(a.map((v) => v * m), b.map((v) => v * m), r1 * m + g, r2 * m + g);
  H.add(rbox([0.045 * m, 0, 0], [0.045 * m, 0.0155 * m + g, 0.038 * m + g], 0.0135), 0.01); // local axes: u, w(back of hand), v(thumb)
  H.add(c([-0.02, 0, 0], [0.02, 0, 0], 0.024, 0.023), 0.02);
  for (let i = 0; i < 4; i++) {
    const v = 0.0285 - i * 0.0185, L = [0.073, 0.081, 0.075, 0.058][i];
    H.add(c([0.074, 0.001, v], [0.082 + L, -0.004, v * 0.93], 0.0102, 0.0084), 0.004);
    H.add(ell([0.078 * m, 0.0075 * m, v * m], [0.012 * m, 0.009 * m, 0.0085 * m]), 0.006);
  }
  H.add(c([0.012, -0.006, 0.026], [0.045, -0.022, 0.045], 0.0155, 0.013), 0.014);
  H.add(c([0.045, -0.022, 0.045], [0.074, -0.043, 0.036], 0.0122, 0.0102), 0.006);
  const f = H.field(), W = along(SK.ua + SK.fa);
  return (x, y, z) => { const rx = Math.abs(x) - W[0], ry = y - W[1]; return f(rx * Q - ry * Q, rx * Q + ry * Q, z - W[2]); };
}

function hairField(h, o) {
  const S = new Sculpt(), t = h.type, F = o.F;
  const cap = (g, zb = 0) => S.add(ell(hd(0, 0.16, -0.014 + zb), hr([0.08 + g, 0.093 + g, 0.1 + g])), 0.01);
  const face = (y0, w = 0.062) => S.sub(rbox(hd(0, y0 - 0.1, 0.09), hr([w, 0.1, 0.062]), 0.03), 0.012);
  let disp = () => 0;
  const strands = (amp, fr) => (x, y, z) => amp * Math.sin(Math.atan2(x, z + 0.1) * fr + noise3(x * 30, y * 14, z * 30) * 2.2);
  if (t === 'buzz') { cap(0.003); face(0.178); S.sub(rbox(hd(0, -0.02, 0), hr([0.2, 0.115, 0.2]), 0.01), 0.01); }
  if (t === 'fade') { cap(0.004); S.add(ell(hd(0, 0.212, 0.008), hr([0.068, 0.045, 0.092])), 0.02); face(0.182); S.sub(rbox(hd(0, 0, 0), hr([0.2, 0.12, 0.2]), 0.01), 0.01); disp = strands(0.0025, 34); }
  if (t === 'spike') { cap(0.005); face(0.182); for (let i = 0; i < 9; i++) for (const r of [0, 1]) { const a = (i / 9) * 6.28 + r * 0.35, q = r ? 0.055 : 0.026; S.add(cone(hd(Math.cos(a) * q, 0.225, Math.sin(a) * q - 0.005), hd(Math.cos(a) * (q + 0.02), 0.272 - r * 0.018, Math.sin(a) * (q + 0.024) + 0.006), 0.021, 0.004), 0.012); } S.sub(rbox(hd(0, -0.005, 0), hr([0.2, 0.115, 0.2]), 0.01), 0.01); }
  if (t === 'slick') { cap(0.009, -0.004); S.add(ell(hd(0, 0.215, 0.02), hr([0.066, 0.042, 0.085])), 0.03); S.add(ell(hd(0, 0.09, -0.085), hr([0.055, 0.06, 0.03])), 0.03); face(0.19); S.sub(rbox(hd(0, -0.05, 0.03), hr([0.2, 0.14, 0.05]), 0.01), 0.01); disp = (x, y, z) => 0.0026 * Math.sin(x * 420 + noise3(x * 20, y * 9, z * 9) * 2); }
  if (t === 'bun') { cap(0.007); face(0.186, 0.058); S.add(ell(hd(0, 0.2, -0.112), hr([0.042, 0.042, 0.038])), 0.012); S.sub(rbox(hd(0, -0.03, 0.04), hr([0.2, 0.125, 0.07]), 0.01), 0.01); disp = strands(0.0022, 40); }
  if (t === 'twin') { cap(0.009); face(0.17, 0.056); S.both((s) => ell(hd(s * 0.068, 0.232, -0.03), hr([0.036, 0.036, 0.036])), 0.008); S.both((s) => cone(hd(s * 0.07, 0.16, 0.052), hd(s * 0.071, 0.07, 0.05), 0.012, 0.005), 0.01); S.add(cone(hd(-0.045, 0.186, 0.082), hd(0.045, 0.186, 0.082), 0.016, 0.016), 0.012); S.sub(rbox(hd(0, -0.05, -0.02), hr([0.2, 0.115, 0.075]), 0.01), 0.01); disp = strands(0.0025, 44); }
  if (t === 'bob') { cap(0.013); S.both((s) => cone(hd(s * 0.078, 0.16, 0), hd(s * 0.082, 0.03, 0.012), 0.027, 0.018), 0.02); S.add(ell(hd(0, 0.09, -0.07), hr([0.075, 0.085, 0.045])), 0.02); face(0.178, 0.056); disp = strands(0.003, 46); }
  if (t === 'mohawk') { cap(0.002); face(0.18); S.sub(rbox(hd(0, 0, 0), hr([0.2, 0.12, 0.2]), 0.01), 0.01); S.add(ell(hd(0, 0.235, -0.02), hr([0.019, 0.055, 0.105])), 0.006); disp = (x, y, z) => 0.003 * Math.sin(z * 260 + y * 60); }
  if (t === 'pony') { cap(0.007); face(0.186, 0.058); S.add(cone(hd(0, 0.2, -0.1), hd(0, 0.06, -0.15), 0.028, 0.012), 0.012); S.sub(rbox(hd(0, -0.03, 0.04), hr([0.2, 0.125, 0.07]), 0.01), 0.01); disp = strands(0.0025, 40); }
  if (t === 'cap') { cap(0.012); S.sub(rbox(hd(0, 0.02, 0), hr([0.2, 0.135, 0.2]), 0.004), 0.004); S.add(rbox(hd(0, 0.166, 0.125), hr([0.064, 0.0065, 0.056]), 0.006, 0.22), 0.012); S.add(ell(hd(0, 0.262, -0.014), hr([0.01, 0.006, 0.01])), 0.004); }
  if (t === 'towel') { S.add(ell(hd(0, 0.168, -0.012), hr([0.087, 0.094, 0.106])), 0.01); S.sub(rbox(hd(0, 0.03, 0), hr([0.2, 0.133, 0.2]), 0.006), 0.006); S.add(torus(hd(0, 0.168, -0.012), 0.086 * HS, 0.013, [1, 1, 1.18]), 0.012); S.add(ell(hd(0.02, 0.165, -0.125), hr([0.03, 0.018, 0.016])), 0.01); S.add(cone(hd(0.02, 0.16, -0.128), hd(0.05, 0.1, -0.135), 0.014, 0.008), 0.008); disp = (x, y, z) => 0.003 * Math.sin(y * 170 + x * 90 + noise3(x * 25, y * 25, z * 25) * 3); }
  if (!S.ops.length) return null;
  const f = S.field(); return (x, y, z) => f(x, y, z) - disp(x, y, z);
}

const folds = (amp) => (x, y, z) => amp * (Math.sin(y * 62 + x * 34 + noise3(x * 9, y * 7, z * 9) * 5) * 0.6 + noise3(x * 16, y * 11, z * 16) * 0.8);

export function layerDefs(spec, simple = false) {
  const o = { B: spec.bulk ?? 0.4, M: spec.muscle ?? 0.6, Be: spec.belly ?? 0, F: spec.sex === 'f' ? 1 : 0 };
  const face = spec.face || {};
  const top = spec.top || { type: 'none' }, bot = spec.bottom || { type: 'jeans', color: '#334' }, shoe = spec.shoes || { type: 'sneaker', color: '#eee', sole: '#fff' };
  const hide = [];

  // ---- clothing fields ----
  const layers = [];
  const clip = (f, ...c) => (x, y, z) => { let d = f(x, y, z); for (const k of c) d = smax(d, k(x, y, z), 0.011); return d; };
  const below = (y0) => (x, y) => y0 - y, above = (y0) => (x, y) => y - y0;
  const neckHole = (r, y, z = 0.012) => { const e = ell([0, y, z], [r, 0.075, r]); return (x, yy, zz) => -e(x, yy, zz); };
  if (top.type !== 'none') {
    const S = new Sculpt(), T = top.type;
    const g = { tank: 0.009, tee: 0.015, aloha: 0.02, hoodie: 0.028, jacket: 0.026, suit: 0.022, jersey: 0.02 }[T] ?? 0.015;
    torso(S, o, g, T === 'tank' ? 0.01 : 0.03); if (T !== 'tank') S.add(cone([0, 1.36, -0.03], [0, 1.47, -0.03], 0.075 + 0.022 * o.B + g, 0.062 + 0.02 * o.B - 0.01 * o.F + g), 0.03);
    if (T !== 'tank') S.add(ell([0, 0.98, 0.004], [0.152 + 0.035 * o.B + g + 0.01 * o.Be, 0.13, 0.108 + 0.03 * o.B + 0.06 * o.Be + g]), 0.03);
    const L = SK.ua + SK.fa;
    if (T === 'tee' || T === 'aloha' || T === 'jersey') S.both((s) => cone(along(0.0, s), along(0.17, s), (o.F ? 0.88 : 1) * (0.064 + 0.024 * o.B) + g, (o.F ? 0.86 : 1) * (0.068 + 0.02 * o.B) + g), 0.03);
    if (T === 'hoodie' || T === 'jacket' || T === 'suit') {
      S.both((s) => cone(along(0, s), along(SK.ua, s), (o.F ? 0.88 : 1) * (0.06 + 0.022 * o.B) + g, (o.F ? 0.88 : 1) * (0.05 + 0.012 * o.B) + g), 0.03);
      S.both((s) => cone(along(SK.ua, s), along(L - 0.02, s), 0.05 + 0.012 * o.B + g, 0.037 + 0.008 * o.B + g * 0.8), 0.02);
      if (T !== 'suit') S.both((s) => cone(along(L - 0.045, s), along(L - 0.02, s), 0.045 + g * 0.4, 0.04 + g * 0.4), 0.006);
    }
    if (T === 'hoodie') { S.add(torus([0, 1.475, -0.035], 0.092 + 0.02 * o.B, 0.034, [1, 1, 0.95]), 0.03); S.add(ell([0, 1.44, -0.125], [0.1, 0.075, 0.045]), 0.03); }
    if (T === 'jacket' || T === 'suit') S.add(torus([0, 1.478, -0.028], 0.08 + 0.018 * o.B, 0.019, [1, 1, 0.95]), 0.014);
    if (T === 'aloha') S.add(torus([0, 1.474, -0.02], 0.082 + 0.016 * o.B, 0.014, [1, 1, 0.95]), 0.012);
    let f = S.field(); if (T === 'tank') { const K = new Sculpt(); torso(K, o); arms(K, o); abs(K, o); const kf = K.field(), f9 = f; f = (x, y, z) => Math.min(f9(x, y, z), kf(x, y, z) - 0.0075); }
    const w = folds(T === 'tank' ? 0.0016 : 0.0042), base = f;
    f = (x, y, z) => base(x, y, z) - w(x, y, z) * sstep(0, 0.1, 1.4 - y + Math.abs(x) * 0.6);
    const hem = { tank: 0.965, tee: 0.905, aloha: 0.9, hoodie: 0.93, jacket: 0.945, suit: 0.86, jersey: 0.88 }[T];
    const cs = [below(hem)];
    if (T === 'tank') {
      const ax0 = 0.136 + 0.022 * o.B, Ar = new Sculpt(); arms(Ar, o, 0, 0.13); const af = Ar.field(); cs.push((x, y, z) => (Math.abs(x) > 0.16 ? 0.004 - af(x, y, z) : -0.05), (x) => Math.abs(x) - 0.262, neckHole(0.098, 1.475, 0.03), (x, y) => -smax(ax0 - Math.abs(x), 1.275 - y, 0.05));
    } else if (T === 'tee' || T === 'jersey') cs.push(neckHole(0.084 + 0.012 * o.B, T === 'jersey' ? 1.5 : 1.518, 0.022));
    else cs.push(neckHole(0.066 + 0.014 * o.B, 1.525));
    if (T === 'tee' || T === 'aloha' || T === 'jersey') cs.push((x, y) => (Math.abs(x) > 0.236 + 0.02 * o.B ? (Math.abs(x) - SK.sh[0]) * Q - (y - SK.sh[1]) * Q - 0.165 : -0.05));
    if (T === 'jacket' || T === 'aloha' || T === 'suit') { // open front
      const open = T === 'suit' ? (y) => 0.012 + 0.085 * sstep(1.1, 1.45, y) + 0.05 * sstep(1.0, 0.86, y) : (y) => 0.05 + 0.02 * sstep(1.2, 1.45, y) + 0.03 * sstep(1.1, 0.9, y);
      cs.push((x, y, z) => (z > 0 ? open(y) - Math.abs(x) : -0.05));
    }
    if (T === 'suit' || (T === 'jacket' && top.inner)) {
      const I = new Sculpt(); torso(I, o, 0.009, 0.02); let fi = I.field();
      fi = clip(fi, below(0.95), neckHole(0.06 + 0.013 * o.B, 1.525), (x, y, z) => -(Math.hypot((Math.abs(x) - 0.25) / 1, (y - 1.4) / 1.75, z / 1.6) - 0.1));
      const ic = C(top.inner || '#f3efe6'), tie = top.tie && C(top.tie);
      layers.push({ name: 'inner', f: fi, col: (x, y, z) => (tie && z > 0 && Math.abs(x) < 0.02 + 0.012 * sstep(1.4, 1.1, y) && y < 1.46 ? tie : ic), res: 0.011, mat: { rough: 0.8, bump: 'knit' } });
    }
    f = clip(f, ...cs);
    const c1 = C(top.color), c2 = C(top.color2 || top.color), hemY = hem;
    const col = (x, y, z) => {
      const al = (Math.abs(x) - SK.sh[0]) * Q - (y - SK.sh[1]) * Q;
      if (T === 'hoodie' && (y < hemY + 0.045 || (al > L - 0.06 && Math.abs(x) > 0.35))) return mix(c1, [0, 0, 0], 0.18);
      if (T === 'jacket' && (y < hemY + 0.05 || (al > L - 0.055 && Math.abs(x) > 0.35) || (y > 1.47 && Math.abs(x) < 0.13))) return c2;
      if (T === 'jacket' && al > 0.02 && Math.abs(x) > 0.2) return top.sleeve ? C(top.sleeve) : c1;
      if ((T === 'tee' || T === 'tank' || T === 'jersey') && (Math.abs(y - hemY) < 0.012 || (al > 0.15 && Math.abs(x) > 0.236))) return c2;
      if (T === 'jersey' && Math.abs(x) > 0.13 && al < 0) return c2;
      return c1;
    };
    layers.push({ name: 'top', f, col, res: 0.0125, mat: { rough: top.rough ?? 0.86, bump: top.bump || (T === 'suit' ? 'fine' : 'knit'), pattern: top.pattern, pscale: top.pscale, decalF: top.decalF, decalB: top.decalB, sheen: T === 'jacket' ? 0.4 : 0.1 } });
    hide.push(f);
  }
  { // bottoms
    const T = bot.type, S = new Sculpt(), g = { jeans: 0.016, cargo: 0.028, shorts: 0.03, trousers: 0.016, waders: 0.03, boxing: 0.034, leggings: 0.005 }[T] ?? 0.016;
    const yE = { shorts: 0.47, boxing: 0.56 }[T] ?? 0.1;
    S.add(ell([0, 0.955, -0.008], [0.15 + 0.03 * o.B + 0.008 * o.F + g * 0.6, 0.12, 0.106 + 0.02 * o.B + g * 0.6 + 0.02 * o.Be]), 0.01);
    S.both((s) => ell([s * 0.07, 0.925, -0.062], [0.08 + 0.01 * o.B + g * 0.6, 0.085 + g * 0.6, 0.066 + 0.012 * o.F + g * 0.6]), 0.04);
    S.both((s) => cone([s * 0.096, 0.88, 0], [s * 0.122, 0.5, 0.005], 0.08 + 0.02 * o.B + g * 0.8, 0.06 + 0.012 * o.B + g), 0.022);
    S.both((s) => ell([s * 0.116, 0.72, 0.022], [0.06 + 0.012 * o.B + g, 0.17, 0.058 + 0.012 * o.M + 0.01 * o.B + g]), 0.022);
    if (yE < 0.4) {
      const cr = (T === 'cargo' || T === 'waders' ? 0.066 : T === 'leggings' ? 0.036 : 0.058) + 0.008 * o.B;
      S.both((s) => cone([s * 0.122, 0.5, 0.005], [s * 0.144, 0.12, -0.006], 0.06 + 0.012 * o.B + g * 0.9, cr), 0.03);
      if (T !== 'leggings') S.both((s) => torus([s * 0.144, 0.135, -0.002], cr - 0.014, 0.02), 0.02);
      if (T === 'cargo') S.both((s) => rbox([s * (0.186 + 0.02 * o.B), 0.62, 0.0], [0.022, 0.075, 0.06], 0.014, 0, 0), 0.012);
    }
    S.sub(cone([0, 0.8, 0], [0, 0.4, 0], 0.003, 0.03, [1, 1, 9]), 0.03);
    if (T === 'waders') { torso(S, { ...o, M: 0 }, 0.03, 0.05); }
    if (bot.tied) { S.add(torus([0, 0.99, 0.0], 0.158 + 0.03 * o.B, 0.026, [1, 1, 0.78]), 0.02); S.add(ell([0.02, 0.985, 0.135], [0.045, 0.03, 0.03]), 0.012); S.both((s) => cone([0.02 + s * 0.02, 0.975, 0.14], [0.02 + s * 0.055, 0.79, 0.135], 0.024, 0.03), 0.015); }
    const w0 = S.field(), amp = T === 'leggings' ? 0.0006 : 0.0045, wf = folds(amp);
    let f = (x, y, z) => w0(x, y, z) - wf(x, y, z) - (yE < 0.4 && T !== 'leggings' ? 0.005 * Math.sin(y * 95 + noise3(x * 12, y * 6, z * 12) * 4) * (1 - sstep(0.16, 0.34, y)) : 0);
    f = T === 'waders' ? clip(f, above(1.3), below(0.1), (x, y, z) => (y > 1.12 ? Math.abs(x) - (0.2 - 0.09 * sstep(1.12, 1.3, y) + (z < 0 ? -0.02 : 0)) : -1), (x, y, z) => (y > 1.06 && z < 0 ? 0.02 - (1.16 - y) * 0.5 : -1))
      : clip(f, above(bot.tied ? 1.02 : 1.005), below(yE - (yE < 0.4 ? 0.012 : 0)));
    const c1 = C(bot.color), c2 = C(bot.color2 || bot.color), belt = C(bot.belt || '#1a1613');
    const col = (x, y, z) => {
      if (bot.tied && y > 0.955) return c1;
      if (T !== 'waders' && T !== 'boxing' && y > 0.955) return mix(c1, belt, sstep(0.96, 0.973, y));
      if (T === 'boxing' && y > 0.94) return mix(c1, c2, sstep(0.948, 0.962, y));
      if ((T === 'shorts' || T === 'boxing') && y < yE + 0.034) return mix(c2, c1, sstep(yE + 0.016, yE + 0.03, y));
      if (bot.stripe && Math.abs(x) - 0.03 * sstep(0.9, 0.2, y) > 0.14 && Math.abs(z) < 0.022) return c2;
      return c1;
    };
    layers.push({ name: 'bottom', f, col, res: 0.0125, mat: { rough: T === 'waders' ? 0.38 : 0.9, bump: bot.bump || (T === 'jeans' ? 'denim' : T === 'waders' ? 'none' : 'fine'), pattern: bot.pattern, pscale: bot.pscale } });
    hide.push(f);
  }
  if (spec.apron) {
    const S = new Sculpt(); torso(S, o, 0.034, 0.06);
    S.add(ell([0, 0.9, 0.0], [0.17 + 0.03 * o.B, 0.18, 0.13 + 0.03 * o.B + 0.03 * o.Be]), 0.04);
    S.add(cone([0, 0.86, 0.03], [0, 0.6, 0.035], 0.165 + 0.025 * o.B, 0.185 + 0.02 * o.B, [1, 1, 0.72]), 0.05);
    const f0 = S.field(), fo = folds(0.004);
    const f = clip((x, y, z) => Math.abs(f0(x, y, z) - fo(x, y, z) + 0.004) - 0.0095, (x, y, z) => (0.02 - z) * 0.8, below(0.56), above(1.33), (x, y) => (Math.abs(x) - lerp(0.26, 0.088, sstep(1.0, 1.3, y))) * 0.75);
    const c1 = C(spec.apron.color);
    layers.push({ name: 'apron', f, col: () => c1, res: 0.0105, mat: { rough: spec.apron.rough ?? 0.4, bump: 'none', decalF: spec.apron.decal } });
  }
  if (spec.apron) { const S = new Sculpt(); S.add(torus([0, 1.0, 0], 0.172 + 0.034 * o.B, 0.013, [1, 1, 0.76]), 0.01); S.both((s) => ell([s * 0.045, 1.0, -0.15 - 0.02 * o.B], [0.045, 0.024, 0.014], 0, s * 0.3), 0.01); const c = C(spec.apron.color2 || '#1a1a1a'); layers.push({ name: 'ties', f: S.field(), col: () => c, res: 0.0095, box: [[-0.26, 0.94, -0.21], [0.26, 1.06, 0.22]], mat: { rough: 0.85, bump: 'none' } }); }
  { // shoes
    const T = shoe.type, S = new Sculpt(), boot = T === 'boots';
    const foot = (s) => s * 0.145;
    S.both((s) => ell([foot(s), 0.058, 0.03], [0.047, 0.046, 0.115]), 0.01);
    S.both((s) => ell([foot(s), 0.05, 0.1], [0.05, 0.042, 0.066]), 0.03);
    S.both((s) => ell([foot(s), 0.062, -0.042], [0.041, 0.056, 0.048]), 0.03);
    S.both((s) => cone([foot(s), 0.07, 0.0], [foot(s), boot ? 0.27 : T === 'high' ? 0.15 : 0.108, -0.014], 0.047, boot ? 0.068 : 0.049), 0.03);
    S.both((s) => cone([foot(s), 0.09, 0.012], [foot(s), 0.074, 0.075], 0.032, 0.026), 0.02);
    const sole = (s) => rbox([foot(s), 0.017, 0.03], [0.052 + (T === 'sneaker' || T === 'high' ? 0.003 : 0), 0.019, 0.142], 0.017);
    S.both(sole, 0.004);
    let f = S.field(); const f1 = f;
    f = (x, y, z) => { const c = z - 0.05, l = c > 0 && c < 0.07 && y > 0.08 && Math.abs(Math.abs(x) - 0.145) < 0.026 ? 0.0028 * Math.max(0, Math.sin(z * 330)) : 0; return Math.max(f1(x, y, z) - l, -y); };
    const c1 = C(shoe.color), c2 = C(shoe.sole || '#eee'), c3 = C(shoe.color2 || shoe.color);
    const col = (x, y, z) => (y < 0.034 ? (y < 0.008 ? mix(c2, [0, 0, 0], 0.5) : c2) : z > 0.115 ? c3 : z < -0.055 ? c3 : z > 0.045 && y > 0.078 && Math.abs(Math.abs(x) - 0.145) < 0.02 ? mix(c2, c1, 0.2) : c1);
    layers.push({ name: 'shoes', f, col, res: 0.0095, mat: { rough: boot || T === 'leather' ? 0.3 : 0.55, bump: 'none' } });
  }
  const hf = spec.hair && hairField(spec.hair, o);
  if (hf) { const c1 = C(spec.hair.color), c2 = C(spec.hair.color2 || spec.hair.color); layers.push({ name: 'hair', f: hf, col: (x, y, z) => (spec.hair.type === 'cap' && z > 0.115 ? c2 : mix(c1, c2, spec.hair.color2 ? sstep(HY + 0.2, HY + 0.27, y) : 0)), res: simple ? 0.012 : 0.0062, bone: 4, mat: { rough: spec.hair.type === 'towel' || spec.hair.type === 'cap' ? 0.9 : 0.5, bump: spec.hair.type === 'towel' ? 'knit' : 'none' } }); }
  if (!simple) {
    const br = spec.brows || {}, S = new Sculpt(), th = (br.thick ?? 0.5), an = br.angle ?? 0.5;
    S.both((s) => cone(hd(s * 0.014, 0.1375 - 0.004 * an, 0.0905), hd(s * 0.036, 0.1445 + 0.003 * an, 0.0862), 0.0032 + 0.003 * th, 0.003 + 0.0025 * th), 0.002);
    S.both((s) => cone(hd(s * 0.036, 0.1445 + 0.003 * an, 0.0862), hd(s * 0.0525, 0.1395, 0.069), 0.003 + 0.0024 * th, 0.0024), 0.003);
    const bc = C(br.color || spec.hair?.color || '#1a1410');
    layers.push({ name: 'brows', f: S.field(), col: () => bc, res: 0.0036, bone: 4, mat: { rough: 0.8, bump: 'none' } });
    if (spec.beard) {
      const G = new Sculpt(), t = spec.beard.type;
      if (t === 'full' || t === 'goatee') { G.add(ell(hd(0, 0.012, 0.052), hr([t === 'full' ? 0.045 : 0.027, 0.034, 0.04])), 0.02); if (t === 'full') { G.both((s) => cone(hd(s * 0.045, 0.03, 0.03), hd(s * 0.067, 0.1, 0.005), 0.024, 0.012), 0.025); } G.sub(ell(hd(0, 0.055, 0.1), hr([0.027, 0.013, 0.03])), 0.006); }
      if (t !== 'goatee' || spec.beard.stache) G.both((s) => cone(hd(s * 0.003, 0.0725, 0.0945), hd(s * 0.03, 0.0605, 0.079), 0.0062, 0.0035), 0.004);
      const g0 = G.field(), bc2 = C(spec.beard.color || '#1a1410');
      layers.push({ name: 'beard', f: (x, y, z) => g0(x, y, z) - 0.0018 * Math.sin(x * 500 + y * 260 + noise3(x * 40, y * 40, z * 40) * 3), col: () => bc2, res: 0.0055, bone: 4, mat: { rough: 0.8, bump: 'none' } });
    }
  }

  // ---- skin ----
  const S = new Sculpt(); torso(S, o); arms(S, o); legs(S, o);
  abs(S, o);
  headSculpt(S, o, face);
  const sf = S.field(), hnd = handField(o, spec.hands?.type === 'gloves');
  const skin = C(spec.skin || '#c68a62'), red = mix(skin, C('#b8432f'), 0.32), dark = mix(skin, [0.05, 0.02, 0.01], 0.45);
  const stub = spec.stubble ? C('#2b2724') : null, lipC = mix(skin, C(o.F ? '#b03a3a' : '#8d4038'), o.F ? 0.62 : 0.4);
  const skinCol = (x, y, z) => {
    let c = skin; const ly = (y - HY) / HS, lx = x / HS, lz = (z - 0.004) / HS;
    if (y > 1.5) {
      const mouth = Math.hypot(lx / 0.0235, (ly - 0.0545) / 0.0112); if (lz > 0.06 && mouth < 1.2) c = mix(c, lipC, 1 - sstep(0.75, 1.2, mouth));
      if (lz > 0.07 && Math.abs(ly - 0.0545) < 0.0022 && Math.abs(lx) < 0.023) c = mix(c, [0.08, 0.02, 0.02], 0.75);
      const ck = Math.hypot((Math.abs(lx) - 0.046) / 0.026, (ly - 0.083) / 0.022); c = mix(c, red, (1 - sstep(0.2, 1.2, ck)) * 0.4 * (lz > 0.02 ? 1 : 0));
      const n = Math.hypot(lx / 0.018, (ly - 0.09) / 0.016); if (lz > 0.085) c = mix(c, red, (1 - sstep(0.3, 1.2, n)) * 0.35);
      const e = Math.hypot((Math.abs(lx) - 0.032) / 0.026, (ly - 0.12) / 0.018); if (lz > 0.05) c = mix(c, dark, (1 - sstep(0.5, 1.25, e)) * 0.5);
      if (stub && ly < 0.078 && lz > -0.02 && mouth > 1) c = mix(c, stub, 0.32 * sstep(0.082, 0.05, ly) * (0.8 + 0.4 * noise3(x * 300, y * 300, z * 300)));
      if (spec.scar && Math.abs(lx - 0.04 - (ly - 0.12) * 0.25) < 0.0022 && ly > 0.075 && ly < 0.16 && lz > 0.03) c = mix(c, C('#e9b8a4'), 0.8);
      if (spec.hair && ['buzz', 'fade', 'mohawk'].includes(spec.hair.type) && ly > 0.105 && lz < 0.045 && Math.abs(lx) > 0.03) c = mix(c, C(spec.hair.color), 0.5 * sstep(0.105, 0.15, ly));
    }
    return c;
  };
  const hr0 = simple ? 0.014 : 0.0056;
  layers.push({ name: 'skin', f: sf, box: [[-0.62, bot.type === 'shorts' || bot.type === 'boxing' ? 0.06 : 0.8, -0.22], [0.62, 1.502, 0.3]], col: skinCol, res: 0.0125, cull: true, mat: { rough: 0.52, bump: 'skin', skin: true, tattoo: spec.tattoo }, noHand: true });
  layers.push({ name: 'head', f: sf, col: skinCol, res: hr0, box: [[-0.15, 1.488, -0.16], [0.15, 1.88, 0.18]], mat: { rough: 0.5, bump: 'skin', skin: true, face: true } });
  const wr = spec.hands || { type: 'bare' }, hc = wr.type === 'bare' ? skin : C(wr.color);
  const Lw = SK.ua + SK.fa;
  const hcol = (x, y, z) => { const al = (Math.abs(x) - SK.sh[0]) * Q - (y - SK.sh[1]) * Q; if (wr.type === 'bare') return al > Lw + 0.09 ? mix(skin, red, 0.4) : skin; if (wr.type === 'wraps') return al > Lw + 0.128 ? skin : mix(hc, [0.3, 0.25, 0.2], 0.16 * (Math.sin(al * 420 + z * 60) > 0.2 ? 1 : 0)); return al > Lw + 0.12 && wr.cut ? skin : hc; };
  layers.push({ name: 'hands', f: hnd, col: hcol, res: simple ? 0.016 : 0.0058, box: [[0.55, 0.78, -0.08], [0.78, 1.1, 0.075]], mirror: true, mat: { rough: wr.type === 'gloves' ? 0.42 : wr.type === 'wraps' ? 0.95 : 0.55, bump: wr.type === 'wraps' ? 'knit' : 'none' } });

  return layers.filter((L) => !(simple && (L.name === 'brows' || L.name === 'inner'))).map((L) => ({ ...L, hide }));
}
const BOX = { hair: [[-0.15, 1.56, -0.24], [0.15, 1.92, 0.25]], brows: [[-0.09, 1.66, 0.02], [0.09, 1.76, 0.14]], beard: [[-0.12, 1.5, -0.04], [0.12, 1.69, 0.16]], shoes: [[-0.22, -0.03, -0.13], [0.22, 0.36, 0.21]], bottom: [[-0.32, 0.06, -0.24], [0.32, 1.36, 0.3]], top: [[-0.68, 0.82, -0.26], [0.68, 1.6, 0.3]], inner: [[-0.3, 0.92, -0.24], [0.3, 1.52, 0.28]], apron: [[-0.28, 0.54, -0.2], [0.28, 1.36, 0.32]], skin: [[-0.62, 0.03, -0.2], [0.62, 1.53, 0.28]] };
export function meshLayer(L, spec, simple = false) {
  const res = L.res * (simple ? 1.9 : 1), box = L.box || BOX[L.name], W = [], fat = spec.bulk ?? 0.4;
  const m = mesh(L.f, box[0], box[1], res, { project: simple || !['head', 'hands', 'skin'].includes(L.name) ? 1 : 2 });
  if (L.mirror) { // duplicate for the right side
    const n = m.pos.length / 3, P = new Float32Array(n * 6), N = new Float32Array(n * 6), I = m.ind.slice();
    P.set(m.pos); N.set(m.nor);
    for (let i = 0; i < n * 3; i++) { const sg = i % 3 ? 1 : -1; P[n * 3 + i] = sg * m.pos[i]; N[n * 3 + i] = sg * m.nor[i]; }
    for (let i = 0; i < m.ind.length; i += 3) I.push(m.ind[i] + n, m.ind[i + 2] + n, m.ind[i + 1] + n);
    m.pos = P; m.nor = N; m.ind = I;
  }
  let ind = m.ind; const n = m.pos.length / 3;
  if (L.cull) {
    const hid = new Uint8Array(n);
    for (let i = 0; i < n; i++) for (const h of L.hide) if (h(m.pos[i * 3], m.pos[i * 3 + 1], m.pos[i * 3 + 2]) < -0.005) { hid[i] = 1; break; }
    const keep = []; for (let i = 0; i < ind.length; i += 3) if (!(hid[ind[i]] && hid[ind[i + 1]] && hid[ind[i + 2]])) keep.push(ind[i], ind[i + 1], ind[i + 2]); ind = keep;
  }
  const col = new Float32Array(n * 3), si = new Uint16Array(n * 4), sw = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) {
    const x = m.pos[i * 3], y = m.pos[i * 3 + 1], z = m.pos[i * 3 + 2], c = L.col(x, y, z);
    col[i * 3] = c[0]; col[i * 3 + 1] = c[1]; col[i * 3 + 2] = c[2];
    if (L.bone !== undefined) { si[i * 4] = L.bone; sw[i * 4] = 1; continue; }
    weightsAt(x, y, z, fat, W); W.sort((a, b) => b[1] - a[1]); let t = 0; const nn = Math.min(4, W.length); for (let j = 0; j < nn; j++) t += W[j][1];
    for (let j = 0; j < nn; j++) { si[i * 4 + j] = W[j][0]; sw[i * 4 + j] = W[j][1] / t; }
  }
  return { name: L.name, pos: m.pos, nor: m.nor, col, si, sw, ind: new Uint32Array(ind) };
}
// geometry-only copy of a spec (textures cannot cross to a worker)
export function plainSpec(spec) { const strip = (o) => { if (Array.isArray(o)) return o.map(strip); if (o && typeof o === 'object') { const r = {}; for (const k in o) if (!['pattern', 'decalF', 'decalB', 'decal', 'tattoo'].includes(k)) r[k] = strip(o[k]); return r; } return o; }; return strip(spec); }
export const HEAD = { hd, HS, HY };

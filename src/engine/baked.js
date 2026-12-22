// Fighters built in Blender (tools/blender): loads assets/chars/<id>.bin into ready-to-skin layers.
import * as THREE from 'three';
import { spreadTwist } from './twist.js';
const URLS = Object.fromEntries(Object.entries(import.meta.glob('../../assets/chars/*.bin', { query: '?url', import: 'default', eager: true })).map(([k, v]) => [k.match(/([^/]+)\.bin$/)[1], v]));
// dev only: ?bins=/blender_src/pack/x reads packed fighters from another folder
const DEV = import.meta.env?.DEV && new URLSearchParams(globalThis.location?.search || '').get('bins'); if (DEV) for (const k of ['tuna', 'scale', 'wrench', 'ice', 'basil', 'lucky', 'drum', 'landlord', 'me_m', 'me_f', 'shared', 'me']) URLS[k] = `${DEV}/${k}.bin`;
export const isBaked = (id) => !!URLS[id] && !/[?&]sdf\b/.test(globalThis.location?.search || '');
const cache = new Map(), KEEP = 4;
export async function inflate(u8) { return new Uint8Array(await new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer()); }
export async function texture(bytes, srgb) {
  const bmp = await createImageBitmap(new Blob([bytes], { type: bytes[0] === 82 ? 'image/webp' : 'image/avif' }), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const t = new THREE.Texture(bmp); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = 8; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t;
}
// Decodes one mesh written by part() in tools/blender/export.py: triangles as distances to the newest vertex, positions / uvs / normals as differences from a guess made across the shared edge.
export const un = (z) => (z >> 1) ^ -(z & 1); export function u16(raw, o, l) { const r = new Uint16Array(l); for (let i = 0; i < l; i++) r[i] = raw[o + i] | (raw[o + l + i] << 8); return r; }
export function geometry(p, raw, unit) {
  const n = p.nv, m = p.ni, g = new THREE.BufferGeometry(), lohi = (o, l) => u16(raw, o, l);
  const code = lohi(p.i, m), I = new Uint16Array(m); for (let i = 0, hw = 0; i < m; i++) { I[i] = hw - code[i]; if (!code[i]) hw++; }
  const rp = lohi(p.p, n * 3), rt = lohi(p.uv, n * 2), Q = new Int32Array(n * 3), T = new Uint16Array(n * 2), O = new Int32Array(n * 2);
  const cap = 2 ** Math.ceil(Math.log2(m + 8)), keys = new Uint32Array(cap), opp = new Uint16Array(cap), slot = (a, c) => { const k = a < c ? a * 65536 + c : c * 65536 + a; let h = (Math.imul(k, 0x9e3779b1) >>> 8) & (cap - 1); while (keys[h] && keys[h] !== k) h = (h + 1) & (cap - 1); at = h; return k; }; let at = 0, seen = 0;
  const vert = (e, a, c) => { // a, c: the edge facing e
    let k = -1; if (a < seen && c < seen) { slot(a, c); if (keys[at]) k = opp[at]; } if (k < 0) a = a < seen ? a : c < seen ? c : e - 1;
    for (let j = 0; j < 3; j++) { const q = k >= 0 ? Q[a * 3 + j] + Q[c * 3 + j] - Q[k * 3 + j] : a < 0 ? 0 : Q[a * 3 + j]; Q[e * 3 + j] = (q + un(rp[j * n + e])) & 65535; }
    for (let j = 0; j < 2; j++) { const q = k >= 0 ? T[a * 2 + j] + T[c * 2 + j] - T[k * 2 + j] : a < 0 ? 0 : T[a * 2 + j], o = k >= 0 ? (O[a * 2 + j] + O[c * 2 + j]) >> 1 : a < 0 ? 0 : O[a * 2 + j]; T[e * 2 + j] = q + un(rt[j * n + e]); O[e * 2 + j] = ((o + un(raw[p.n + j * n + e])) << 24) >> 24; }
  };
  for (let t = 0; t < m; t += 3) {
    const x = I[t], y = I[t + 1], z = I[t + 2]; if (x >= seen) vert(x, y, z); if (y >= seen) vert(y, z, x); if (z >= seen) vert(z, x, y);
    keys[at = (slot(y, z), at)] = slot(y, z); opp[at] = x; keys[at = (slot(z, x), at)] = slot(z, x); opp[at] = y; keys[at = (slot(x, y), at)] = slot(x, y); opp[at] = z; seen = Math.max(seen, x + 1, y + 1, z + 1);
  }
  const P = new Float32Array(n * 3), N = new Float32Array(n * 3), skin = p.b !== undefined, S = new Uint16Array(skin ? n * 4 : 0), W = new Uint8Array(skin ? n * 4 : 0); // scenery has no bones
  for (let i = 0; i < n; i++) {
    for (let j = 0; j < 3; j++) P[i * 3 + j] = p.lo[j] + Q[i * 3 + j] * unit; if (skin) for (let j = 0; j < 4; j++) { S[i * 4 + j] = raw[p.b + j * n + i]; W[i * 4 + j] = raw[p.w + j * n + i]; }
    let a = O[i * 2] / 127, b = O[i * 2 + 1] / 127; const c = 1 - Math.abs(a) - Math.abs(b); if (c < 0) [a, b] = [(1 - Math.abs(b)) * (a < 0 ? -1 : 1), (1 - Math.abs(a)) * (b < 0 ? -1 : 1)]; const l = Math.hypot(a, b, c); N[i * 3] = a / l; N[i * 3 + 1] = b / l; N[i * 3 + 2] = c / l;
  }
  const A = (k, v, s, q) => g.setAttribute(k, new THREE.BufferAttribute(v, s, q)), U = new Float32Array(n * 2); for (let i = 0; i < n * 2; i++) U[i] = T[i] / 16384;
  A('position', P, 3); A('normal', N, 3); A('uv', U, 2); if (skin) { A('skinIndex', S, 4); A('skinWeight', W, 4, true); } g.setIndex(new THREE.BufferAttribute(I, 1));
  if (p.c !== undefined) { const C = new Float32Array(n * 3); for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) C[i * 3 + j] = (raw[p.c + j * n + i] / 255) ** 2.2; A('color', C, 3); }
  if (p.morphs) {
    g.morphTargetsRelative = true; const mp = [], mn = [];
    for (const q of p.morphs) { const l = q.n, d = lohi(q.i, l), v = lohi(q.p, l * 3), X = new Float32Array(n * 3), Y = new Float32Array(n * 3); for (let i = 0, k = 0; i < l; i++) { k += d[i]; for (let j = 0; j < 3; j++) { X[k * 3 + j] = (un(v[j * l + i]) / 4095) * q.s; Y[k * 3 + j] = un(raw[q.d + j * l + i]) / 63; } } const a = new THREE.BufferAttribute(X, 3); a.name = q.name; mp.push(a); mn.push(new THREE.BufferAttribute(Y, 3)); }
    g.morphAttributes.position = mp; g.morphAttributes.normal = mn;
  }
  return g;
}
export async function open(id) { const r = await fetch(URLS[id]); if (!r.ok) throw new Error(`${id}: ${r.status}`); const buf = await r.arrayBuffer(), l = new DataView(buf).getUint32(0, true), base = 4 + l; return { H: JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, l))), at: ([o, n]) => new Uint8Array(buf, base + o, n) }; }
export const textures = async (B, names) => Object.fromEntries(await Promise.all(names.map(async (k) => [k, Object.fromEntries(await Promise.all(Object.entries(B.H.tex[k]).map(async ([c, r]) => [c, await texture(B.at(r), c === 'color')])))])));
let common; export const shared = () => (common ??= open('shared').then((B) => textures(B, Object.keys(B.H.tex))).catch((e) => { common = null; throw e; })); // hair strands and towel cloth, used by several fighters, never unloaded
async function load(id) {
  const B = await open(id), H = B.H, [raw, tex] = await Promise.all([inflate(B.at(H.geo)), textures(B, Object.keys(H.tex))]), com = H.parts.some((p) => p.m.tex && !tex[p.m.tex]) ? await shared() : {};
  return { id, H, tex, uses: 0, parts: H.parts.map((p) => ({ name: p.name, geo: spreadTwist(geometry(p, raw, H.unit), H), morphs: p.morphs?.map((m) => m.name), mat: { ...p.m, vcol: p.c !== undefined, tex: tex[p.m.tex] || com[p.m.tex] } })) };
}
export async function loadBaked(id) {
  if (!cache.has(id)) { const j = load(id); cache.set(id, j); j.catch(() => cache.delete(id)); }
  const c = await cache.get(id); c.uses++; cache.delete(id); cache.set(id, Promise.resolve(c)); // most recently used goes last
  for (const [k, v] of [...cache]) { if (cache.size <= KEEP) break; const o = await v; if (o.uses <= 0) { cache.delete(k); o.parts.forEach((p) => p.geo.dispose()); Object.values(o.tex).forEach((s) => Object.values(s).forEach((t) => { t.dispose(); t.image?.close?.(); })); } }
  return { baked: c };
}

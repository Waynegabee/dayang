// Arenas built in Blender (tools/blender/env). assets/env/<arena>.bin holds the meshes, painted signs and baked light, t_<name>.bin one texture set used by several arenas.
// Everything is merged into a few draw calls. Only the key light is live here, all other light comes out of the pack.
import * as THREE from 'three';
import { inflate, geometry, texture, un, u16 } from '../engine/baked.js';
const URLS = Object.fromEntries(Object.entries(import.meta.glob('../../assets/env/*.bin', { query: '?url', import: 'default', eager: true })).map(([k, v]) => [k.match(/([^/]+)\.bin$/)[1], v]));
// dev only: ?envs=/blender_src/env/x reads packs from another folder, ?oldenv shows the scenery without Blender
const Q = new URLSearchParams(globalThis.location?.search || ''), DEV = import.meta.env?.DEV && Q.get('envs');
export const hasEnv = (id) => !Q.has('oldenv') && !!(DEV || URLS[id]);
async function fetchBin(n) { for (const u of [DEV && `${DEV}/${n}.bin`, URLS[n]]) { if (!u) continue; const r = await fetch(u); if (r.ok && !/html/.test(r.headers.get('content-type') || '')) return r.arrayBuffer(); } throw new Error(`no pack ${n}`); }
// one broken pixel would spread over the blurred copies of the floor's mirror image
THREE.ShaderChunk.opaque_fragment = THREE.ShaderChunk.opaque_fragment.replace('gl_FragColor = vec4( outgoingLight,', 'outgoingLight = mix( vec3( 0. ), clamp( outgoingLight, 0., 90. ), lessThan( abs( outgoingLight ), vec3( 1e6 ) ) );\ngl_FragColor = vec4( outgoingLight,');

const SOUND = { crates: 'crates', freezer: 'shutter_hit', tank: 'shutter_hit', toolcart: 'metal_crash', shutter: 'shutter_hit', tyres: 'crates', lift: 'shutter_hit', stall: 'crates', claw: 'shutter_hit', stools: 'stool', car: 'car_hood', car2: 'car_hood', planters: 'crates', signs: 'crates' };
const [STATIC, PROP, PIECE, PANEL, SPIN] = [0, 1, 2, 3, 4], tiles = new Map(), sets = new Map(), KEEP = 2;
const flat = (t) => { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.anisotropy = 1; return t; };
/** texture set, kept for the whole session: several arenas share it */
function tile(name) { if (!tiles.has(name)) { const j = fetchBin(`t_${name}`).then(async (b) => { const n = new Uint32Array(b, 0, 3); let o = 12; const L = []; for (const l of n) { L.push(new Uint8Array(b, o, l)); o += l; } const [color, normal, orm] = await Promise.all(L.map((u, i) => texture(u, !i))); return { color, normal, orm }; }); tiles.set(name, j); j.catch(() => tiles.delete(name)); } return tiles.get(name); }

// ---------- shader parts shared by scenery and floor
const NOISE = `
  float h31(vec3 p){ p=fract(p*vec3(.1031,.11369,.13787)); p+=dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
  float n3(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }`;
/** three's light code without point lights and sky light: gE, the baked light, takes their place */
export const keyOnly = (s) => {
  const C = THREE.ShaderChunk; s.fragmentShader = s.fragmentShader
    .replace('#include <lights_fragment_begin>', C.lights_fragment_begin.replaceAll('NUM_POINT_LIGHTS > 0 ) && defined( RE_Direct )', '0 > 1 )').replace('NUM_HEMI_LIGHTS > 0', '0 > 1').replace('getAmbientLightIrradiance( ambientLightColor )', 'gE'))
    .replace('#include <lights_fragment_maps>', C.lights_fragment_maps.replace('irradiance += getIBLIrradiance( geometryNormal );', '') + '\n#ifdef USE_ENVMAP\n radiance *= uDim * mix( 1., clamp( dot( gE, vec3( .3, .59, .11 ) ) / ( uAvg * uDim + 1e-4 ), .1, 1.7 ), .8 ); // dark corners mirror less\n#endif');
};
function material(m, E, tex, lintel) {
  const side = m.two ? THREE.DoubleSide : THREE.FrontSide, col = new THREE.Color(...m.tint), decal = m.alpha && /^decal/.test(m.name), cut = m.alpha && !decal, art = m.art ? E.art : null;
  let mat;
  if (m.glow) { mat = new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(m.glow), map: art || tex?.color || null, side, fog: !!m.fog, alphaTest: cut ? 0.5 : 0 }); mat.userData.base = mat.color.clone(); }
  else mat = new THREE.MeshStandardMaterial({ color: col, map: art || tex?.color || null, normalMap: tex?.normal || null, normalScale: new THREE.Vector2(m.bump, -m.bump), roughnessMap: tex?.orm || null, metalnessMap: tex?.orm || null, roughness: m.rough, metalness: m.metal, envMap: E.probe, envMapIntensity: m.env, side, fog: !!m.fog, alphaTest: cut ? 0.5 : 0, alphaToCoverage: cut, transparent: decal || !!m.glass, depthWrite: !decal && !m.glass, opacity: m.glass || 1, polygonOffset: decal, polygonOffsetFactor: -2, polygonOffsetUnits: -2, premultipliedAlpha: !!m.glass });
  mat.name = m.name; if (m.glass) mat.userData.glass = true; const key = `env${+!!m.glow}${+!!tex}${+!!m.glass}${+!!m.paint}${lintel || 0}`; mat.customProgramCacheKey = () => key;
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, E.u, { uPaint: { value: m.paint } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 aL; attribute vec4 aV; attribute vec3 aC; varying vec2 vL; varying vec4 vV; varying vec3 vTc, vWp; uniform float uVtop;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvL=aL; vV=vec4(aV.rgb*aV.rgb*aV.a*aV.a*uVtop,step(.002,aV.a)); vTc=pow(aC,vec3(2.2)); vWp=(modelMatrix*vec4(transformed,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec2 vL; varying vec4 vV; varying vec3 vTc, vWp; uniform sampler2D tLight; uniform float uTop, uDim, uAvg, uPaint; vec3 gE; ${NOISE}`)
      .replace('#include <color_fragment>', `#include <color_fragment>\n${lintel ? `if(vWp.y>${lintel.toFixed(3)}) discard;` : ''} diffuseColor.rgb*=vTc; ${m.paint ? 'diffuseColor.rgb*=1.+uPaint*(n3(vWp*.8)*.62+n3(vWp*2.9+9.)*.38-.55)*1.5;' : ''}`);
    if (m.glow) return;
    s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>\n{ vec3 t=texture2D(tLight,vL).rgb; gE=mix(t*t*uTop,vV.rgb,vV.a)*uDim; ${tex ? 'gE*=texelRoughness.r;' : ''} }`); keyOnly(s);
    if (m.glass) s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', '{ float a=opacity; gl_FragColor=vec4(max(totalSpecular,vec3(0.))+totalDiffuse*a,a); }').replace('#include <premultiplied_alpha_fragment>', '');
  };
  return mat;
}
// ---------- decoding
const running = (raw, o, n, k) => { const z = u16(raw, o, n * k), r = new Uint16Array(n * k); for (let j = 0; j < k; j++) for (let i = 0, a = 0; i < n; i++) r[i * k + j] = a = (a + un(z[j * n + i])) & 65535; return r; };
function decode(h, raw) {
  const g = geometry(h, raw, h.u), n = h.nv, P = g.attributes.position.array, N = g.attributes.normal.array, U = g.attributes.uv.array; for (let i = 0; i < n * 2; i++) U[i] = h.t[i & 1] + (U[i] * 16384 / 65535) * h.t[2 + (i & 1)];
  const C = h.c !== undefined ? new Uint8Array(n * 3) : null; if (C) for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) C[i * 3 + j] = raw[h.c + j * n + i]; return { n, P, N, U, C, L: h.l !== undefined ? running(raw, h.l, n, 2) : null, I: g.index.array };
}
/** one geometry out of many placed meshes. at: matrix to take away again (pieces that move on their own) */
function merge(E, list, at) {
  let n = 0, m = 0; for (const it of list) { const g = E.mesh(it[0]); n += g.n; m += g.I.length; }
  const P = new Float32Array(n * 3), N = new Int8Array(n * 4), U = new Float32Array(n * 2), L = new Uint16Array(n * 2), V = new Uint8Array(n * 4), C = new Uint8Array(n * 4).fill(255), I = n > 65535 ? new Uint32Array(m) : new Uint16Array(m), M = new THREE.Matrix4(), K = new THREE.Matrix3(); let o = 0, q = 0;
  for (const it of list) {
    const g = E.mesh(it[0]), mt = E.H.mats[it[1]], s = mt.art ? 1 : 1 / mt.scale, dv = mt.art ? 1 : 0; M.copy(E.matrix(it[6])); if (at) M.premultiply(at); K.getNormalMatrix(M); const e = M.elements, k = K.elements, flip = M.determinant() < 0;
    for (let i = 0; i < g.n; i++) {
      const x = g.P[i * 3], y = g.P[i * 3 + 1], z = g.P[i * 3 + 2], a = g.N[i * 3], b = g.N[i * 3 + 1], c = g.N[i * 3 + 2], j = (o + i) * 3, w = (o + i) * 4; P[j] = e[0] * x + e[4] * y + e[8] * z + e[12]; P[j + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; P[j + 2] = e[2] * x + e[6] * y + e[10] * z + e[14];
      const u = k[0] * a + k[3] * b + k[6] * c, v = k[1] * a + k[4] * b + k[7] * c, t = k[2] * a + k[5] * b + k[8] * c, l = 127 / (Math.hypot(u, v, t) || 1); N[w] = Math.round(u * l); N[w + 1] = Math.round(v * l); N[w + 2] = Math.round(t * l); U[(o + i) * 2] = g.U[i * 2] * s; U[(o + i) * 2 + 1] = g.U[i * 2 + 1] * s + dv; if (g.C) { C[w] = g.C[i * 3]; C[w + 1] = g.C[i * 3 + 1]; C[w + 2] = g.C[i * 3 + 2]; }
    }
    if (it[7] === 1) { const r = E.rects.subarray(it[8] * 4, it[8] * 4 + 4); for (let i = 0; i < g.n; i++) { L[(o + i) * 2] = (r[0] + g.L[i * 2] / 65535 * r[2]) * 65535; L[(o + i) * 2 + 1] = (r[1] + g.L[i * 2 + 1] / 65535 * r[3]) * 65535; } } else if (it[7] === 2) for (let j = 0; j < 3; j++) for (let i = 0, a = 0; i < g.n; i++) { a = (a + un(E.raw[it[8] + j * g.n + i])) & 255; V[(o + i) * 4 + j] = a; V[(o + i) * 4 + 3] = it[10] ?? 255; }
    for (let i = 0; i < g.I.length; i += 3) { I[q + i] = o + g.I[i]; I[q + i + 1] = o + g.I[i + (flip ? 2 : 1)]; I[q + i + 2] = o + g.I[i + (flip ? 1 : 2)]; } o += g.n; q += g.I.length;
  }
  const G = new THREE.BufferGeometry(), A = (k, a, s, z) => G.setAttribute(k, new THREE.BufferAttribute(a, s, z)); A('position', P, 3); A('normal', N, 4, true); A('uv', U, 2); A('aL', L, 2, true); A('aV', V, 4, true); A('aC', C, 4, true); G.setIndex(new THREE.BufferAttribute(I, 1)); return G;
}
/** plan of the scenery: squares of 6 cm, in each of them one bit for every 12 cm of height up to 2.4 m. Says where there is no room for a spectator or for the camera */
const GRID = 352, SQ = 1 / 16, LEV = 0.12;
function plan(parts) {
  const B = new Uint32Array(GRID * GRID), at = (v) => Math.floor(v / SQ) + GRID / 2;
  for (const { geo, m } of parts) {
    if (/^(sky|city|shore)/.test(m.name)) continue; const P = geo.attributes.position.array, I = geo.index.array;
    for (let t = 0; t < I.length; t += 3) {
      const a = I[t] * 3, b = I[t + 1] * 3, c = I[t + 2] * 3, y0 = Math.min(P[a + 1], P[b + 1], P[c + 1]), y1 = Math.max(P[a + 1], P[b + 1], P[c + 1]); if (y1 < 0.04 || y0 > 2.4) continue;
      const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], n = Math.min(400, Math.ceil(Math.max(Math.hypot(ux, uy, uz), Math.hypot(vx, vy, vz), Math.hypot(ux - vx, uy - vy, uz - vz)) / 0.05));
      for (let i = 0; i <= n; i++) for (let j = 0; j <= n - i; j++) { const u = i / n, v = j / n, y = P[a + 1] + uy * u + vy * v; if (y < 0 || y >= 2.4) continue; const x = at(P[a] + ux * u + vx * v), z = at(P[a + 2] + uz * u + vz * v); if (x >= 0 && z >= 0 && x < GRID && z < GRID) B[z * GRID + x] |= 1 << (y / LEV); }
    }
  }
  /** is anything within r of this spot between two heights? */
  return (x, z, r, y0, y1) => { const k = Math.ceil(r / SQ), cx = at(x), cz = at(z), hi = Math.min(19, Math.floor(y1 / LEV)), m = ((2 << hi) - 1) & ~((1 << Math.max(0, Math.floor(y0 / LEV))) - 1); for (let j = -k; j <= k; j++) for (let i = -k; i <= k; i++) if (Math.hypot(i, j) * SQ <= r && cx + i >= 0 && cz + j >= 0 && cx + i < GRID && cz + j < GRID && B[(cz + j) * GRID + cx + i] & m) return true; return false; };
}
const group = (list, key) => { const m = new Map(); for (const it of list) { const k = key(it); m.get(k)?.push(it) ?? m.set(k, [it]); } return m; };
class Env {
  constructor(H, raw, B) {
    this.H = H; this.raw = raw; this.B = B; this.meshes = []; const xf = new Float32Array(raw.buffer, raw.byteOffset + H.xf[0], H.xf[1] * 12); this.rects = new Float32Array(raw.buffer, raw.byteOffset + H.rects[0], Math.max(1, H.rects[1]) * 4); const M = new THREE.Matrix4();
    this.matrix = (i) => { const e = xf.subarray(i * 12, i * 12 + 12); return M.set(e[0], e[3], e[6], e[9], e[1], e[4], e[7], e[10], e[2], e[5], e[8], e[11], 0, 0, 0, 1); }; this.mesh = (i) => (this.meshes[i] ??= decode(H.meshes[i], raw));
  }
  async load(renderer) {
    const { H, B } = this, part = (k) => H.files[k] && new Uint8Array(B, this.base + H.files[k][0], H.files[k][1]), [light, art, paint, probe, ...T] = await Promise.all([...['light', 'art', 'paint', 'probe'].map((k) => part(k) && texture(part(k), k === 'art' || k === 'paint')), ...H.tiles.map((t) => tile(t).catch((e) => console.warn(e.message)))]); this.B = null;
    const tex = Object.fromEntries(H.tiles.map((t, i) => [t, T[i]])); Object.assign(this, { light: flat(light), art, paint: paint && flat(paint), floorTile: tex[H.floor.tile] }); if (paint) { paint.generateMipmaps = true; paint.minFilter = THREE.LinearMipmapLinearFilter; paint.anisotropy = 16; }
    if (probe) { const m = new THREE.ShaderMaterial({ side: THREE.BackSide, uniforms: { t: { value: flat(probe) }, k: { value: H.ptop } }, vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec3 d; uniform sampler2D t; uniform float k; void main(){ vec3 n=normalize(d),c=texture2D(t,vec2(atan(n.z,n.x)*.15915494+.5,.5-asin(clamp(n.y,-1.,1.))*.31830989)).rgb; gl_FragColor=vec4(c*c*k,1.); }' }), s = new THREE.Scene(), b = new THREE.Mesh(new THREE.SphereGeometry(5, 48, 32), m), g = new THREE.PMREMGenerator(renderer); s.add(b); this.pmrem = g.fromScene(s, 0, 0.1, 20); this.probe = this.pmrem.texture; g.dispose(); b.geometry.dispose(); m.dispose(); probe.dispose(); probe.image?.close?.(); }
    this.u = { tLight: { value: this.light }, uTop: { value: H.top }, uVtop: { value: H.vtop }, uDim: { value: 1 }, uAvg: { value: Math.max(0.02, (H.pavg || 0.3) * Math.PI) } };
    const lintel = H.look.lintel || 2.62, mats = H.mats.map((m) => material(m, this, tex[m.tile])), clip = H.mats.map((m, i) => (H.items.some((it) => it[1] === i && it[2] === PANEL) ? material(m, this, tex[m.tile], lintel) : null)); this.mats = [...mats, ...clip.filter(Boolean)]; this.flick = mats.filter((m, i) => H.mats[i].flick).map((m, i) => ({ m, k: H.mats[mats.indexOf(m)].flick, s: i * 7.3 }));
    const by = (list, at) => [...group(list, (it) => `${it[1]}|${it[4]}`).values()].map((l) => ({ geo: merge(this, l, at), mat: (l[0][2] === PANEL ? clip : mats)[l[0][1]], cast: !!l[0][4], m: H.mats[l[0][1]] })), role = (r) => H.items.filter((it) => it[2] === r), segs = (r) => new Map([...group(role(r), (it) => it[3])].map(([k, l]) => [k, l]));
    this.still = by(role(STATIC)); this.props = new Map([...segs(PROP)].map(([k, l]) => [k, by(l)])); this.panels = new Map([...segs(PANEL)].map(([k, l]) => [k, by(l)])); this.whole = new Map([...segs(PIECE)].map(([k, l]) => [k, by(l)]));
    const own = (l, mid) => { const m = this.matrix(l[0][6]).clone(), half = new THREE.Vector3(); if (mid) { const b = new THREE.Box3(); for (const it of l) { const g = this.mesh(it[0]); for (let i = 0; i < g.n; i++) b.expandByPoint(_v.fromArray(g.P, i * 3)); } m.multiply(new THREE.Matrix4().makeTranslation(b.getCenter(_v))); half.copy(b.getSize(_v)).multiplyScalar(0.5); } const p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(); m.decompose(p, q, s); half.multiply(s); m.compose(p, q, s.setScalar(1)); return { p, q, half, L: by(l, m.clone().invert()), rpm: l[0][9] }; }; // moves about its middle, its size stays in the mesh
    this.pieces = new Map([...segs(PIECE)].map(([k, l]) => [k, [...group(l, (it) => it[5]).values()].map((p) => own(p, true))])); this.spins = [...group(role(SPIN), (it) => it[5]).values()].map((l) => own(l)); this.meshes = []; this.raw = null; this.blocked = plan([...this.still, ...[...this.props.values(), ...this.whole.values()].flat()]); return this;
  }
  put(list, to) { for (const { geo, mat, cast, m } of list) { const o = new THREE.Mesh(geo, mat); o.castShadow = cast && !m.glow && !m.glass; o.receiveShadow = !m.glow; o.renderOrder = m.glass ? 3 : mat.transparent ? 1 : 0; o.userData.kept = true; to.add(o); } return to; }
  /** a piece that comes loose leaves behind the light it was baked with (bright from the lamp it stood under, black where it touched its neighbour) and takes the average of the place */
  loosen(g) {
    if (!this.mean) { const c = new THREE.Color(this.H.look.hemi[0]), l = c.r * 0.3 + c.g * 0.59 + c.b * 0.11, e = [c.r, c.g, c.b].map((v) => (0.4 + 0.6 * v / l) * this.u.uAvg.value * 2 / this.H.vtop), k = Math.min(255, Math.ceil(Math.sqrt(Math.max(...e)) * 255)); this.mean = [...e.map((v) => Math.min(255, Math.round(Math.sqrt(v) / (k / 255) * 255))), k]; }
    g.traverse((o) => { const G = o.geometry, V = G?.attributes.aV; if (!V || G.userData.baked) return; if (!G.userData.loose) { const a = new Uint8Array(V.count * 4); for (let i = 0; i < a.length; i++) a[i] = this.mean[i & 3]; G.userData.loose = new THREE.BufferAttribute(a, 4, true); } G.userData.baked = V; G.setAttribute('aV', G.userData.loose); });
  }
  /** scenery for one visit. Geometry and materials are shared between visits */
  enter(A) {
    for (const p of [...this.pieces.values()].flat()) for (const { geo } of p.L) if (geo.userData.baked) { geo.setAttribute('aV', geo.userData.baked); geo.userData.baked = null; }
    const G = this.put(this.still, new THREE.Group()); A.g.add(G); this.turn = this.spins.map((s) => { const g = this.put(s.L, new THREE.Group()); g.position.copy(s.p); g.quaternion.copy(s.q); G.add(g); return [g, s.rpm * Math.PI / 30]; });
    for (const s of A.def.segs) {
      const L = this.props.get(s.id), W = this.whole.get(s.id), C = this.panels.get(s.id); if (!L && !W && !C) continue; const g = new THREE.Group(), o = { g, P: [], s: SOUND[s.prop] || 'crates', still: true }; A.g.add(g); if (L) this.put(L, g);
      if (W) { o.whole = this.put(W, new THREE.Group()); g.add(o.whole); o.P = this.pieces.get(s.id).map((p) => { const q = this.put(p.L, new THREE.Group()); q.position.copy(p.p); q.quaternion.copy(p.q); q.userData.half = p.half; q.visible = false; g.add(q); return q; }); }
      if (C) { o.panel = this.put(C, new THREE.Group()); g.add(o.panel); o.panel.userData.lift = (y) => { o.panel.position.y = y; }; o.panel.userData.lift(2.02); } A.props.set(s.id, o);
    }
    this.u.uDim.value = 1; return this.H;
  }
  update(dt, t) { for (const [g, w] of this.turn) g.rotateZ(w * dt); for (const f of this.flick) { const n = Math.sin(t * 31 + f.s) * Math.sin(t * 13.7 + f.s * 2) * Math.sin(t * 2.3 + f.s * 3); f.m.color.copy(f.m.userData.base).multiplyScalar(n > 0.35 ? 1 - f.k * 0.85 : 1 - f.k * 0.06 * Math.abs(n)); } }
  dispose() { for (const l of [this.still, ...this.props.values(), ...this.panels.values(), ...this.whole.values(), ...[...this.pieces.values()].flat().map((p) => p.L), ...this.spins.map((s) => s.L)]) for (const p of l) p.geo.dispose(); this.mats.forEach((m) => m.dispose()); for (const t of [this.light, this.art, this.paint]) { t?.dispose(); t?.image?.close?.(); } this.pmrem?.dispose(); }
}
const _v = new THREE.Vector3();
let gear = null;
/** what fighters pick up and hit with (tools/blender/env/gear.py), lit live like the fighters: { stool, broom, wok }, each with its grip at the origin, y along the weapon, z its face. Empty without a pack */
export function loadGear() {
  return (gear ??= (async () => {
    if (!hasEnv('gear')) return {}; const { H, raw } = await unpack('gear'), E = new Env(H, raw), T = Object.fromEntries(await Promise.all([...new Set(H.items.map((it) => H.mats[it[1]].tile))].filter(Boolean).map(async (t) => [t, await tile(t)]))), out = {};
    ['stool', 'broom', 'wok'].forEach((k, s) => {
      const g = (out[k] = new THREE.Group()), at = new THREE.Matrix4().makeTranslation(-3 * s, -3, 0);
      for (const l of group(H.items.filter((it) => it[3] === s), (it) => it[1]).values()) {
        const geo = merge(E, l, at), m = H.mats[l[0][1]], t = T[m.tile], C = geo.attributes.aC.array, V = geo.attributes.aV.array, col = new Float32Array(C.length / 4 * 3); for (let i = 0; i < C.length / 4; i++) for (let j = 0; j < 3; j++) col[i * 3 + j] = (C[i * 4 + j] / 255) ** 2.2 * (0.35 + 0.65 * (V[i * 4 + j] / 255) ** 2); // hollows stay darker
        for (const n of ['aC', 'aV', 'aL']) geo.deleteAttribute(n); geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
        const o = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: new THREE.Color(...m.tint), vertexColors: true, map: t?.color || null, normalMap: t?.normal || null, normalScale: new THREE.Vector2(m.bump, -m.bump), roughnessMap: t?.orm || null, metalnessMap: t?.orm || null, roughness: m.rough * (m.metal ? 0.75 : 1), metalness: m.metal * 0.6 })); o.castShadow = o.receiveShadow = true; g.add(o);
      }
    }); return out;
  })().catch((e) => { console.warn(`gear: ${e.message}`); return {}; }));
}
async function unpack(id) { const B = await fetchBin(id), l = new DataView(B).getUint32(0, true), H = JSON.parse(new TextDecoder().decode(await inflate(new Uint8Array(B, 4, l)))), base = 4 + ((l + 3) & ~3); return { B, H, base, raw: await inflate(new Uint8Array(B, base + H.files.geo[0], H.files.geo[1])) }; }
/** the arena's scenery, or null when it has no pack or the pack cannot be read: then the scenery drawn by the game itself is used */
export async function loadEnv(id, renderer) {
  if (!hasEnv(id)) return null;
  if (!sets.has(id)) sets.set(id, (async () => { const { B, H, base, raw } = await unpack(id), E = new Env(H, raw, B); E.base = base; return E.load(renderer); })());
  const j = sets.get(id); sets.delete(id); sets.set(id, j); // most recently used goes last
  try { const E = await j; for (const [k, v] of [...sets]) { if (sets.size <= KEEP) break; sets.delete(k); v.then((e) => e.dispose(), () => {}); } return E; } catch (e) { sets.delete(id); console.warn(`scenery ${id}: ${e.message}`); return null; }
}

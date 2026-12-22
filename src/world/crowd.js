// Spectators: sixteen people made in Blender out of the game's own wardrobe (tools/blender/crowd), every one of them drawn several times.
// The fighters' rig poses them when the pack is loaded; the bone matrices of all their moves go into one texture, from which the vertex shader reads the move an instance is in and the one it changes to.
import * as THREE from 'three';
import { open, inflate, textures, un, u16 } from '../engine/baked.js';
import { Rig } from '../engine/rig.js';
import { girth } from '../engine/arms.js';
import { evalAnim, makeState } from '../engine/poses.js';
import { REL } from '../engine/moves.js';
import { rng } from './textures.js';

const up = (o) => ({ ...REL, hr: [0, 0, 0], sp: [0, 0, 0], look: 0, ly: 14, ry: 14, ...o }), loop = (...k) => [...k, [k[0][2] ?? 1, k[0][1]]].map(([t, p]) => [t, up(p)]);
/** [rows in the texture, length in seconds, keys on a scale from 0 to 1]; calm ones first */
const CLIPS = {
  sway: [20, 5, [[0, { hip: [0.03, -0.02, 0], hr: [0, 0, 3], hd: [2, 16, 0], L: [0.25, 0.91, 0.04], R: [-0.25, 0.92, 0.05], Le: 24, Re: 24 }], [0.5, { hip: [-0.03, -0.02, 0], hr: [0, 0, -3], hd: [0, -14, 0], L: [0.25, 0.92, 0.07], R: [-0.25, 0.91, 0.03], Le: 24, Re: 24 }], [1]]],
  fold: [16, 4.6, [[0, { hip: [0.02, -0.02, 0], L: [-0.13, 1.17, 0.23], R: [0.12, 1.12, 0.26], Le: 48, Re: 48, Lz: 0.4, Rz: 0.4, f: [0.35, 0.35], hd: [3, 10, 0], sp: [-3, 0, 0] }], [0.5, { hip: [-0.02, -0.02, 0], L: [-0.13, 1.18, 0.23], R: [0.12, 1.13, 0.26], Le: 48, Re: 48, Lz: 0.4, Rz: 0.4, f: [0.35, 0.35], hd: [0, -12, 3], sp: [-4, 0, 0] }], [1]]],
  hips: [16, 5, [[0, { hip: [-0.03, -0.02, 0], hr: [0, 0, -3], L: [0.235, 1.0, 0.03], R: [-0.235, 1.0, 0.03], Le: 72, Re: 72, f: [0.5, 0.5], hd: [2, -10, 0] }], [0.5, { hip: [-0.02, -0.03, 0], hr: [0, 0, -2], L: [0.235, 1.0, 0.03], R: [-0.235, 1.0, 0.03], Le: 74, Re: 70, f: [0.5, 0.5], hd: [4, 14, 0], sp: [3, 0, 0] }], [1]]],
  pocket: [16, 4.8, [[0, { hip: [0.03, -0.02, 0], hr: [0, 0, 3], L: [0.205, 0.93, 0.1], R: [-0.205, 0.93, 0.1], Le: 52, Re: 52, f: [0.6, 0.6], hd: [4, 6, 0], sp: [4, 0, 0] }], [0.5, { hip: [-0.02, -0.02, 0], hr: [0, 0, -2], L: [0.205, 0.93, 0.1], R: [-0.205, 0.93, 0.1], Le: 52, Re: 52, f: [0.6, 0.6], hd: [0, -14, 0], sp: [3, 0, 0] }], [1]]],
  film: [16, 5, [[0, { hip: [0, -0.02, 0], L: [0.24, 0.93, 0.05], Le: 26, R: [-0.17, 1.73, 0.36], Re: 40, Rr: 165, Rb: -10, f: [0.4, 0.3], hd: [-6, -6, 0], sp: [-2, 8, 0] }], [0.5, { hip: [0.015, -0.02, 0], L: [0.24, 0.92, 0.06], Le: 26, R: [-0.14, 1.77, 0.35], Re: 40, Rr: 165, Rb: -10, f: [0.4, 0.3], hd: [-8, -4, 0], sp: [-3, -2, 0] }], [1]]],
  fists: [18, 0.86, [[0, { hip: [0, -0.1, 0], L: [0.3, 1.66, 0.16], R: [-0.3, 1.62, 0.18], Le: 60, Re: 60, f: [0.74, 0.74], hd: [-4, 0, 0], sp: [4, 0, 0] }], [0.4, { hip: [0, 0.05, 0], l: [0.12, 0.05, 0.02], r: [-0.14, 0.05, -0.02], lp: 34, rp: 34, L: [0.27, 2.04, 0.08], R: [-0.27, 2.0, 0.1], Le: 60, Re: 60, f: [0.74, 0.74], hd: [-10, 0, 0], sp: [-6, 0, 0] }], [1]]],
  pump: [18, 0.95, [[0, { hip: [0.02, -0.07, 0], L: [0.24, 1.08, 0.16], R: [-0.3, 1.52, 0.2], Re: 60, f: [0.6, 0.74], sp: [4, -14, 0], hd: [-2, 8, 0] }], [0.42, { hip: [0, -0.01, 0.03], L: [0.27, 1.02, 0.1], R: [-0.24, 2.03, 0.12], Re: 60, f: [0.6, 0.74], sp: [-6, 14, 0], hd: [-9, -4, 0], rp: 20 }], [1]]],
  clap: [14, 0.46, [[0, { hip: [0, -0.03, 0], L: [0.15, 1.38, 0.33], R: [-0.15, 1.36, 0.33], Le: 14, Re: 14, Lr: 0, Rr: 0, Lb: 0, Rb: 0, f: [0, 0], hd: [-4, 0, 0] }], [0.5, { hip: [0, -0.02, 0], L: [0.045, 1.4, 0.36], R: [-0.045, 1.38, 0.36], Le: 14, Re: 14, Lr: 0, Rr: 0, f: [0, 0], hd: [-2, 0, 0] }], [1]]],
  point: [18, 1.2, [[0, { hip: [0, -0.04, 0.05], hr: [8, 0, 0], L: [0.22, 1.02, 0.08], R: [-0.24, 1.34, 0.46], Le: 24, Re: 40, f: [0.6, 0.7], sp: [8, 18, 0], hd: [-8, -10, 0], l: [0.13, 0, 0.16] }], [0.4, { hip: [0, -0.05, 0.1], hr: [12, 0, 0], L: [0.24, 0.98, 0.02], R: [-0.19, 1.36, 0.72], Le: 24, Re: 40, f: [0.6, 0.7], sp: [10, 26, 0], hd: [-12, -16, 0], l: [0.13, 0, 0.16], rp: 24 }], [1]]],
  shout: [16, 1.5, [[0, { hip: [0, -0.04, 0.02], hr: [6, 0, 0], L: [0.11, 1.345, 0.27], R: [-0.11, 1.345, 0.27], Le: 30, Re: 30, Lr: 0, Rr: 0, f: [0.12, 0.12], sp: [4, 0, 0], hd: [-6, 0, 0], o: 1 }], [0.35, { hip: [0, -0.07, 0.07], hr: [12, 0, 0], L: [0.11, 1.315, 0.375], R: [-0.11, 1.315, 0.375], Le: 30, Re: 30, Lr: 0, Rr: 0, f: [0.12, 0.12], sp: [12, 0, 0], hd: [-14, 0, 0], o: 1 }], [1]]],
  ooh: [16, 2.4, [[0, { hip: [0, -0.06, -0.04], L: [0.16, 1.69, -0.06], R: [-0.16, 1.69, -0.06], Le: 88, Re: 88, Lr: 120, Rr: 120, f: [0.25, 0.25], sp: [-8, 0, 0], hd: [-6, 0, 0], o: 1 }], [0.5, { hip: [0, -0.1, -0.05], L: [0.16, 1.65, -0.01], R: [-0.16, 1.65, -0.01], Le: 80, Re: 80, Lr: 120, Rr: 120, f: [0.25, 0.25], sp: [2, 0, 0], hd: [6, 0, 0], o: 1 }], [1]]],
  hold: [14, 0.7, [[0, { hip: [0, -0.1, 0.1], hr: [14, 0, 0], sp: [10, 0, 0], L: [0.17, 1.28, 0.62], R: [-0.17, 1.26, 0.62], Le: 45, Re: 45, f: [0.7, 0.7], l: [0.15, 0, 0.26], r: [-0.16, 0, -0.18], rp: 34, hd: [-10, 0, 0] }], [0.5, { hip: [0, -0.12, 0.04], hr: [10, 0, 0], sp: [8, 6, 0], L: [0.16, 1.22, 0.54], R: [-0.17, 1.24, 0.56], Le: 45, Re: 45, f: [0.8, 0.8], l: [0.15, 0, 0.26], r: [-0.16, 0, -0.18], rp: 34, hd: [-8, 6, 0] }], [1]]],
};
const REACH = new Set(['clap', 'hold', 'point', 'shout', 'film']); // moves with the hands out in front
const ALWAYS = ['ooh', 'hold'], ROWS = Object.values(CLIPS).map((c) => c[0]), TINTS = ['#8f4038', '#a3803f', '#3e5f73', '#4b6451', '#b9b3a2', '#2c2e33', '#604538', '#74808a', '#51404f', '#96593a', '#7c8455', '#c4c0b6', '#35495f'];
const MOUTH = { fists: 1, pump: 0.95, shout: 1, ooh: 0.8, point: 0.75, hold: 0.7, clap: 0.4 }; // how far the mouth opens in a move
const TOPS = 'tee aloha hoodie tank tee jacket aloha tee tank tee hoodie jacket hoodie jacket hoodie tarp'.split(' '), STRIKING = [1, 6, 4, 10, 13]; // what the sixteen wear (people.json); these five are remembered most easily: flowers, the number 88, dark glasses
const SHOES = ['#ffffff', '#2b2b2f', '#8a5f42', '#46536e', '#a8412f', '#6f7a5c', '#b8b2a4', '#3a3a3c'];
const HAND = 14, PHONE = 3; // vertices with these numbers belong to the telephone: 3 its body, 4 the lamp, 5 the screen
const lin = (h) => new THREE.Color(h).toArray(), S2 = Math.SQRT1_2;

/** one person's mesh as written by paint.py, plus a telephone in the right hand */
function person(p, raw, unit) {
  const n = p.nv, code = u16(raw, p.i, p.ni), I = new Uint16Array(p.ni + 48), P = new Int16Array((n + 32) * 4), U = new Uint16Array((n + 32) * 2), N = new Int8Array((n + 32) * 4), B = new Uint8Array((n + 32) * 4), W = new Uint8Array((n + 32) * 4), rp = u16(raw, p.p, n * 3), ru = u16(raw, p.uv, n * 2);
  for (let i = 0, hw = 0; i < p.ni; i++) { I[i] = hw - code[i]; if (!code[i]) hw++; }
  for (let k = 0; k < 3; k++) for (let i = 0, a = 0, b = 0; i < n; i++) { P[i * 4 + k] = a += un(rp[k * n + i]); N[i * 4 + k] = b += raw[p.n + k * n + i]; }
  for (let k = 0; k < 2; k++) for (let i = 0, a = 0; i < n; i++) U[i * 2 + k] = a += un(ru[k * n + i]);
  for (let i = 0; i < n; i++) { P[i * 4 + 3] = raw[p.f + i]; for (let k = 0; k < 4; k++) { B[i * 4 + k] = raw[p.b + k * n + i]; W[i * 4 + k] = raw[p.w + k * n + i]; } }
  const D = [-S2, -S2, 0], Q = [S2, -S2, 0], Z = [0, 0, 1], c = p.rest[HAND].map((v, k) => v + D[k] * 0.125 + Q[k] * 0.036), box = [[0.076, 0.0045, 0.036, 0, 0, 0, PHONE], [0.006, 0.0002, 0.006, 0.06, -0.0048, 0.022, PHONE + 1]]; let v = n, q = p.ni; // half sizes along the hand, out of the palm and to the thumb, then the middle
  for (const [a, b, e, x, y, z, f] of box) for (const [i, s] of f === PHONE ? [[0, 1], [0, -1], [1, 1], [1, -1], [2, 1], [2, -1]] : [[1, -1]]) {
    const ax = [D, Q, Z], h = [a, b, e], j = (i + 1) % 3, k = (i + 2) % 3; for (const [g, l] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const w = [x, y, z]; w[i] += s * h[i]; w[j] += g * h[j] * s; w[k] += l * h[k]; for (let m = 0; m < 3; m++) { P[v * 4 + m] = (c[m] + ax[0][m] * w[0] + ax[1][m] * w[1] + ax[2][m] * w[2]) / unit; N[v * 4 + m] = ax[i][m] * s * 127; } P[v * 4 + 3] = f === PHONE && i === 1 && s > 0 ? PHONE + 2 : f; B[v * 4] = HAND; W[v * 4] = 255; v++; }
    I.set([v - 4, v - 3, v - 2, v - 4, v - 2, v - 1], q); q += 6;
  }
  const g = new THREE.BufferGeometry(), A = (k, a, s, o) => g.setAttribute(k, new THREE.BufferAttribute(a.subarray(0, v * s), s, o)); A('position', P, 4); A('normal', N, 4, true); A('uv', U, 2, true); A('aBone', B, 4); A('aWeight', W, 4, true); g.setIndex(new THREE.BufferAttribute(I.subarray(0, q), 1)); return g;
}
/** plays the person's moves on the fighters' rig and writes the bone matrices (rows of 3 x 4, relative to a point one metre up) */
function record(p, H, g, unit, out, row, width) {
  const body = { bones: H.bones, parent: H.parent, rest: p.rest, xrest: p.xrest, eye: p.eye }, rig = new Rig({ baked: { uses: 1, H: body, parts: [] } }, { height: 1 }, null), S = makeState(), at = {}, half = THREE.DataUtils.toHalfFloat;
  rig.girth = girth([{ geo: { attributes: { position: { array: Float32Array.from({ length: p.nv * 3 }, (_, i) => g.attributes.position.array[((i / 3) | 0) * 4 + (i % 3)] * unit) }, skinIndex: { array: g.attributes.aBone.array.subarray(0, p.nv * 4) }, skinWeight: { array: g.attributes.aWeight.array.subarray(0, p.nv * 4) } } } }], p.rest);
  for (const c of new Set([...p.calm, ...p.wild, ...ALWAYS])) {
    const [rows, dur, keys] = CLIPS[c], anim = { k: loop(...keys.slice(0, -1).map((k, i) => (i ? k : [...k, 1]))).map(([t, q]) => [t * 100, q, 's']) }; at[c] = { row, rows, dur, m: MOUTH[c] || 0 };
    for (let r = -4; r < rows; r++) { evalAnim(anim, ((r + rows - 1) % (rows - 1)) / (rows - 1) * 100, S); rig.solve(S, 0.05, null, null); if (r < 0) continue; const M = rig.skel.boneMatrices; let o = (row + r) * width * 4; for (let b = 0; b < width / 3; b++) for (let k = 0; k < 3; k++) { const m = b * 16 + k; out[o++] = half(M[m]); out[o++] = half(M[m + 4]); out[o++] = half(M[m + 8]); out[o++] = half(M[m + 12] + M[m + 4] - (k === 1 ? 1 : 0)); } } row += rows;
  }
  rig.dispose(); return { at, row };
}
let pack = null;
export function loadCrowd() {
  return (pack ??= (async () => {
    const F = await open('crowd'), H = F.H, [raw, T] = await Promise.all([inflate(F.at(H.geo)), textures(F, ['crowd'])]), width = (H.people[0].rest.length + H.bones.length + 12) * 3, rows = H.people.reduce((n, p) => n + [...new Set([...p.calm, ...p.wild, ...ALWAYS])].reduce((a, c) => a + CLIPS[c][0], 0), 0), M = new Uint16Array(width * rows * 4), people = []; let row = 0;
    for (const p of H.people) { const g = person(p, raw, H.unit), r = record(p, H, g, H.unit, M, row, width); row = r.row; people.push({ g, at: r.at, calm: p.calm, wild: p.wild, lips: p.eye[1] - (p.sex === 'f' ? 0.0788 : 0.0836), tall: [1.05, 1, 1.04, 0.99, 0.92][p.build] * (p.sex === 'f' ? 0.96 : 1) }); if (people.length % 4 === 0) await new Promise((f) => setTimeout(f)); }
    const bones = new THREE.DataTexture(M, width, rows, THREE.RGBAFormat, THREE.HalfFloatType); bones.minFilter = bones.magFilter = THREE.LinearFilter; bones.needsUpdate = true; return { people, bones, tex: T.crowd, unit: H.unit, width, rows };
  })().catch((e) => { pack = null; throw e; }));
}

const _c = new THREE.Vector3(), _z = new THREE.Vector3(), _Y = new THREE.Vector3(0, 1, 0), _q = new THREE.Quaternion(), _M = new THREE.Matrix4();
export class Crowd {
  constructor({ people, bones, tex, unit, width, rows }, places, parent) {
    this.t = 0; this.hype = 0.2; this.kick = 0; this.meshes = []; this.all = []; this.rows = rows; const r = (this.r = rng(77)), by = people.map(() => []), M = new THREE.Matrix4(), q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0);
    const best = (n, cost) => { let b = 0, m = 1e9; for (let k = 0; k < n; k++) { const c = cost(k) + r() * 0.02; if (c < m) { m = c; b = k; } } return b; }, near = (p, f) => this.all.reduce((s, o) => s + f(o) / ((o.x - p.x) ** 2 + (o.z - p.z) ** 2 + 0.2), 0), rgb = TINTS.map((t) => new THREE.Color(t).convertLinearToSRGB());
    places.forEach((p) => { // doubles stand as far apart as they can, and neighbours do not wear the same thing in the same colour
      const k = best(people.length, (k) => near(p, (o) => (o.k === k ? 1 : 0) + (TOPS[o.k] === TOPS[k] ? 0.3 : 0)) + by[k].length * (STRIKING.includes(k) ? 0.09 : 0.03)), tint = best(TINTS.length, (t) => near(p, (o) => Math.max(0, 1 - Math.hypot(rgb[t].r - rgb[o.tint].r, rgb[t].g - rgb[o.tint].g, rgb[t].b - rgb[o.tint].b) / 0.3)) * 0.6);
      const o = { x: p.x, y: p.y || 0, z: p.z, k, tint, yaw: p.yaw + (r() - 0.5) * 0.5, s: r(), i: by[k].length, tight: p.tight }; by[k].push(o); this.all.push(o); });
    const mat = (this.mat = new THREE.MeshStandardMaterial({ map: tex.color, normalMap: tex.normal, roughness: 0.86 })), u = { uBones: { value: bones }, uSize: { value: new THREE.Vector2(1 / width, 1 / rows) } };
    mat.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, u);
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
        uniform highp sampler2D uBones; uniform vec2 uSize; attribute vec4 aPos, aBone, aWeight, aPlay, aLook, aFace; varying vec3 vTint, vRest, vShoe; varying vec2 vPart, vLips; vec4 m0, m1, m2;
        void add(float b, float w, float y){ float x = (b * 3. + .5) * uSize.x; m0 += w * texture2D(uBones, vec2(x, y)); m1 += w * texture2D(uBones, vec2(x + uSize.x, y)); m2 += w * texture2D(uBones, vec2(x + 2. * uSize.x, y)); }
        void pose(float row, float w){ float y = (row + .5) * uSize.y; for (int i = 0; i < 4; i++) if (aWeight[i] > 0.) add(aBone[i], aWeight[i] * w, y); }`)
        .replace('#include <beginnormal_vertex>', `m0 = m1 = m2 = vec4(0.); pose(aPlay.x, 1. - aPlay.z); if (aPlay.z > 0.) pose(aPlay.y, aPlay.z); // two moves at once while it changes from one to the other
        vec3 objectNormal = normalize(vec3(dot(m0.xyz, normal.xyz), dot(m1.xyz, normal.xyz), dot(m2.xyz, normal.xyz)));`)
        .replace('#include <begin_vertex>', `vRest = aPos.xyz * ${unit}; vShoe = aFace.rgb; vLips = vec2(vRest.y - aFace.a, clamp(fract(aPlay.w) * 2.5, 0., 1.)); // what follows the point in aPlay.w says how wide the mouth is open
        vec4 p4 = vec4(vRest - vec3(0., 1., 0.), 1.); if (aPos.w > .5 && aPos.w < 1.5) p4.y -= .027 * vLips.y * smoothstep(-.085, -.055, vLips.x) * (1. - smoothstep(-.006, .006, vLips.x)) * smoothstep(.05, .11, vRest.z) * (1. - smoothstep(.03, .07, abs(vRest.x))); // the jaw drops
        vec3 transformed = vec3(dot(m0, p4), dot(m1, p4) + 1., dot(m2, p4)) * step(aPos.w > 2.5 ? 1.5 : .5, aPlay.w); vTint = aLook.rgb; vPart = vec2(aPos.w, aLook.a);`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vTint, vRest, vShoe; varying vec2 vPart, vLips;')
        .replace('#include <map_fragment>', `vec4 tx = texture2D(map, vMapUv); diffuseColor.rgb = vPart.x > 2.5 ? vec3(.012) : tx.rgb * mix(vec3(1.), vTint, tx.a) * vPart.y;
          if (vPart.x < .5 && vRest.y < .1) diffuseColor.rgb *= mix(vec3(1.), vShoe, smoothstep(.1, .28, dot(tx.rgb, vec3(.333))) * smoothstep(.02, .03, vRest.y)); // light shoes come in several colours, the soles stay light
          if (vLips.y > .02 && vPart.x > .5 && vPart.x < 1.5 && vRest.z > .08) { vec2 q = vec2(vRest.x / (.0255 - .003 * vLips.y), (vLips.x + .0005) / (.0015 + .0078 * vLips.y)); float a = 1. - smoothstep(.7, 1.05, dot(q, q)); vec3 c = mix(vec3(.022, .005, .005), vec3(.2, .045, .04), 1. - smoothstep(-.8, -.35, q.y)); c = mix(c, vec3(.4, .37, .33), smoothstep(.5, .62, q.y) * (1. - smoothstep(.6, .8, abs(q.x)))); diffuseColor.rgb = mix(diffuseColor.rgb, c * vPart.y, a); } // open mouth: dark, the tongue below, the upper teeth above`) // the alpha channel says where the shirt takes on the colour of the instance
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vPart.x > 2.5 ? .35 : mix(roughness, .58, clamp(vPart.x, 0., 1.));')
        .replace('#include <emissivemap_fragment>', 'if (vPart.x > 3.5) totalEmissiveRadiance += vPart.x > 4.5 ? vec3(.35, .5, .7) : vec3(9., 9.5, 10.);');
    };
    const c = new THREE.Vector3(), z = new THREE.Vector3(); people.forEach((o, k) => {
      const L = by[k]; if (!L.length) return; const g = new THREE.BufferGeometry(), face = new Float32Array(L.length * 4); for (const n in o.g.attributes) g.setAttribute(n, o.g.attributes[n]); g.setAttribute('aPos', o.g.attributes.position); g.setIndex(o.g.index); const m = new THREE.InstancedMesh(g, mat, L.length), look = new Float32Array(L.length * 4), play = new THREE.InstancedBufferAttribute(new Float32Array(L.length * 4), 4); play.setUsage(THREE.DynamicDrawUsage);
      L.forEach((p, i) => { const s = (p.size = o.tall * (0.97 + r() * 0.06)); p.m = m; m.setMatrixAt(i, M.compose(c.set(p.x, p.y, p.z), q.setFromAxisAngle(Y, p.yaw), z.set(s, s, s))); const t = lin(TINTS[p.tint]); face.set([...lin(SHOES[Math.floor(r() * SHOES.length)]), o.lips], i * 4); look.set([...t.map((v) => v / 0.6), 0.62 + r() * 0.16], i * 4); // a little darker than the fighters, who have to stand out
        Object.assign(p, { o, a: null, b: null, ta: 0, tb: 0, mix: 0, vis: 1, wait: 0, wild: false, play }); this.go(p, this.act(p, false), 0); p.ta = r() * p.a.dur; });
      g.setAttribute('aLook', new THREE.InstancedBufferAttribute(look, 4)); g.setAttribute('aPlay', play); g.setAttribute('aFace', new THREE.InstancedBufferAttribute(face, 4)); m.frustumCulled = false; m.receiveShadow = true; m.userData.kept = false; parent.add(m); this.meshes.push(m);
    });
    // soft dark spots under their feet: neither the baked light nor the key light knows of the crowd
    const spot = new THREE.PlaneGeometry(1.2, 1).rotateX(-Math.PI / 2), sm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3, vertexShader: 'attribute float aVis; varying vec2 v; varying float k; void main(){ v = uv * 2. - 1.; k = aVis; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 v; varying float k; void main(){ float a = max(0., 1. - dot(v, v)), f = 1. - smoothstep(.3, 1., length(vec2(abs(v.x) - .19, v.y + .07) / vec2(.18, .36))); gl_FragColor = vec4(0., 0., 0., k * (1. - (1. - .6 * a * a) * (1. - .75 * f))); }' });
    this.feet = new THREE.InstancedMesh(spot, sm, this.all.length); this.vis = new THREE.InstancedBufferAttribute(new Float32Array(this.all.length), 1); this.vis.setUsage(THREE.DynamicDrawUsage); spot.setAttribute('aVis', this.vis); this.all.forEach((p, i) => this.feet.setMatrixAt((p.n = i), M.compose(c.set(p.x, p.y + 0.008, p.z), q.setFromAxisAngle(Y, p.yaw), z.set(1, 1, 1)))); this.feet.frustumCulled = false; this.feet.renderOrder = 1; parent.add(this.feet); this.meshes.push(this.feet);
    this.update(0, this.hype, 6);
  }
  /** one of the moves the person has for this mood; without the ones that need room in front when there is none */
  act(p, wild) { let L = wild ? p.o.wild : p.o.calm; if (p.tight) { const f = L.filter((n) => !REACH.has(n)); L = f.length ? f : wild ? ['ooh'] : p.o.calm; } return L[Math.floor(this.r() * L.length)]; }
  /** changes to another move within d seconds */
  go(p, name, d) { const c = p.o.at[name]; p.film = name === 'film'; if (!p.a || !d) { p.a = c; p.ta = 0; p.b = null; p.mix = 0; return; } if (p.b && p.mix > 0.5) { p.a = p.b; p.ta = p.tb; } p.b = c; p.tb = this.r() * c.dur * 0.3; p.mix = 0.001; p.d = d; }
  // whole people step out of the shot when they would stand between the camera and the fight; the gap between the two limits stops flicker
  clear(cam, focus) { const e = cam.matrixWorldInverse.elements; for (const p of this.all) { const d = -(e[2] * p.x + e[6] * (p.y + 1) + e[10] * p.z + e[14]); p.vis = p.vis ? (d < focus - 0.95 ? 0 : 1) : d > focus - 0.5 ? 1 : 0; } this.write(); }
  update(dt, hype, focus, cam) {
    this.t += dt; this.hype += (hype - this.hype) * Math.min(1, dt * 1.5); this.kick = Math.max(0, this.kick - dt * 0.7);
    for (const p of this.all) {
      p.wait -= dt; const w = Math.sin(this.t * (0.5 + p.s * 0.6) + p.s * 40) * 0.5 + 0.5, th = 1 - Math.min(1, this.hype * 1.1 + this.kick * (0.6 + 0.6 * p.s)), wild = p.wild ? w > th - 0.12 : w > th + 0.04; // how high the mood has to be differs from one to the next, and changes slowly
      if (p.wait <= 0) { if (wild !== p.wild || p.once) { p.wild = wild; p.once = false; this.go(p, this.act(p, wild), wild ? 0.3 : 0.6); p.wait = 1.1 + this.r(); } else if (this.r() < dt * 0.12) { this.go(p, this.act(p, wild), 0.5); p.wait = 1.5; } }
      if (p.to) { p.to.t -= dt; p.to.k = Math.min(1, Math.max(0, p.to.k + (p.to.t > 0 ? dt * 6 : -dt * 2.2))); this.stand(p); if (!p.to.k) p.to = null; }
      p.ta += dt; if (p.b) { p.tb += dt; p.mix += dt / p.d; if (p.mix >= 1) { p.a = p.b; p.ta = p.tb; p.b = null; p.mix = 0; } }
    }
    if (cam) this.clear(cam, focus); else this.write();
  }
  write() { const row = (c, t) => c.row + ((t / c.dur) % 1) * (c.rows - 1); for (const p of this.all) { const a = p.play.array, i = p.i * 4, m = p.mix; a[i] = row(p.a, p.ta); a[i + 1] = p.b ? row(p.b, p.tb) : 0; a[i + 2] = p.b ? m * m * (3 - 2 * m) : 0; a[i + 3] = p.vis * ((p.film ? 2 : 1) + 0.4 * (p.a.m + ((p.b ? p.b.m : p.a.m) - p.a.m) * m) * (0.68 + 0.32 * Math.sin(this.t * (5 + 4 * p.s) + p.s * 60))); } this.all.forEach((p, i) => (this.vis.array[i] = p.vis)); this.vis.needsUpdate = true; for (const m of this.meshes) if (m.geometry.attributes.aPlay) m.geometry.attributes.aPlay.needsUpdate = true; }
  /** the mood jumps; at the hardest blows some put their hands to their heads */
  spike(v) { this.kick = Math.min(1, Math.max(this.kick, v)); if (v > 0.75) for (const p of this.all) if (this.r() < 0.22) { this.go(p, 'ooh', 0.18); p.once = true; p.wait = 1.1 + this.r() * 0.9; } }
  /** where somebody stands: his own place, or a step towards the fighter he holds */
  stand(p) { const { x, z, yaw, k } = p.to, e = k * k * (3 - 2 * k); _q.setFromAxisAngle(_Y, p.yaw + Math.atan2(Math.sin(yaw - p.yaw), Math.cos(yaw - p.yaw)) * e); p.m.setMatrixAt(p.i, _M.compose(_c.set(p.x + x * e, p.y, p.z + z * e), _q, _z.setScalar(p.size))); this.feet.setMatrixAt(p.n, _M.compose(_c.setY(p.y + 0.008), _q, _z.setScalar(1))); p.m.instanceMatrix.needsUpdate = this.feet.instanceMatrix.needsUpdate = true; }
  /** the two nearest, not from the same side, step up and take hold of a fighter */
  hold(x, z, t = 1.2) {
    const L = this.all.map((p) => ({ p, d: Math.hypot(x - p.x, z - p.z), a: Math.atan2(x - p.x, z - p.z) })).filter((o) => o.p.y < 0.05 && !o.p.tight).sort((a, b) => a.d - b.d), one = L[0], two = L.find((o) => one && Math.abs(Math.sin((o.a - one.a) / 2)) > 0.26 && o.d < one.d + 0.8) || L[1];
    for (const o of [one, two]) if (o) { const m = Math.min(0.9, Math.max(0, o.d - 0.66)), p = o.p; p.to = { x: Math.sin(o.a) * m, z: Math.cos(o.a) * m, yaw: o.a, k: p.to?.k || 0, t }; this.go(p, 'hold', 0.14); p.once = true; p.wait = t; }
  }
  dispose() { this.meshes.forEach((m) => { m.geometry.dispose(); m.dispose(); m.removeFromParent(); }); this.mat.dispose(); this.feet.material.dispose(); }
}

// Spectators: a few low-res sculpts baked in two poses, instanced, animated in the vertex shader.
import * as THREE from 'three';
import { sculpt } from '../engine/build.js';
import { Rig } from '../engine/rig.js';
import { evalAnim, makeState } from '../engine/poses.js';
import { REL } from '../engine/moves.js';
import { rng } from './textures.js';
import { HEAD, REST, BI } from '../engine/body.js';
const HB = BI.head;
const SPECS = [
  { bulk: 0.4, muscle: 0.4, skin: '#c48d63', face: { jaw: 0.8, nose: 0.4, chin: 0.7 }, hair: { type: 'fade', color: '#16110f' }, top: { type: 'tee', color: '#ffffff' }, bottom: { type: 'jeans', color: '#262c38' } },
  { bulk: 0.75, muscle: 0.3, belly: 0.7, skin: '#b87b52', face: { jaw: 1, nose: 0.8, cheek: 1, chin: 0.2 }, hair: { type: 'cap', color: '#8e2f27' }, top: { type: 'tank', color: '#ffffff' }, bottom: { type: 'shorts', color: '#3a3830' } },
  { sex: 'f', bulk: 0.2, muscle: 0.4, skin: '#d6a27a', height: 0.93, hair: { type: 'bob', color: '#1d1512' }, top: { type: 'hoodie', color: '#ffffff' }, bottom: { type: 'leggings', color: '#1c1c20' } },
  { bulk: 0.35, muscle: 0.5, skin: '#a86f48', face: { jaw: 0.2, nose: 1, cheek: 0.2, chin: 0.9 }, hair: { type: 'slick', color: '#b9b6ae' }, top: { type: 'aloha', color: '#ffffff' }, bottom: { type: 'cargo', color: '#35382e' } },
  { bulk: 0.15, muscle: 0.4, skin: '#d2a077', height: 0.97, face: { jaw: 0.1, nose: 0.5, cheek: 0.3, chin: 0.4 }, hair: { type: 'spike', color: '#2a1c14' }, top: { type: 'hoodie', color: '#ffffff' }, bottom: { type: 'jeans', color: '#39404e' } },
  { sex: 'f', bulk: 0.4, muscle: 0.3, belly: 0.2, skin: '#cc966b', height: 0.9, hair: { type: 'bun', color: '#4a4038' }, top: { type: 'aloha', color: '#ffffff' }, bottom: { type: 'trousers', color: '#3b3340' } },
];
const up = (o) => ({ ...REL, look: 0, ...o });
const POSES = [
  [up({ L: [0.12, 1.12, 0.24], R: [-0.12, 1.16, 0.26], Le: 55, Re: 55 }), up({ L: [0.34, 1.98, 0.08], R: [-0.34, 1.94, 0.1], Le: 60, Re: 60, f: [1, 1], sp: [-6, 0, 0], hd: [-8, 0, 0], o: 1 })],
  [up({}), up({ L: [0.16, 1.72, 0.42], R: [-0.14, 1.7, 0.44], Le: 50, Re: 50, f: [0.2, 0.2], o: 1 })],
  [up({ L: [0.05, 1.5, 0.42], R: [-0.05, 1.5, 0.42], Le: 40, Re: 40, f: [0.7, 0.7] }), up({ L: [0.05, 1.86, 0.38], R: [-0.4, 1.8, 0.1], Le: 40, Re: 60, f: [0.7, 1] })],
  [up({ R: [-0.1, 1.2, 0.3] }), up({ R: [-0.3, 2.02, 0.14], Re: 60, L: [0.3, 1.1, 0.2], sp: [-4, 10, 0], o: 1, f: [0.5, 1] })],
  [up({ L: [0.12, 1.16, 0.22], R: [-0.3, 0.96, 0.1], f: [0.6, 0.5] }), up({ L: [0.32, 1.92, 0.12], Le: 60, R: [-0.16, 1.2, 0.3], f: [1, 0.6], sp: [-4, -10, 0], o: 1 })],
  [up({ L: [0.04, 1.24, 0.3], R: [-0.04, 1.24, 0.3], f: [0, 0] }), up({ L: [0.14, 1.5, 0.4], R: [-0.14, 1.5, 0.4], f: [0, 0], o: 1, sp: [8, 0, 0] })],
];
let baked = null;
function bake(rig, pose, S) {
  evalAnim({ k: [[0, pose]] }, 0, S); rig.solve(S, 10, null, null); const out = [], v = new THREE.Vector3();
  for (const m of rig.meshes) { const P = m.geometry.attributes.position, a = new Float32Array(P.count * 3); for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); m.applyBoneTransform(i, v); v.toArray(a, i * 3); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(a, 3)); const N = new Float32Array(P.count * 3), w = new THREE.Vector3(), Nn = m.geometry.attributes.normal; for (let i = 0; i < P.count; i++) { w.fromBufferAttribute(P, i); v.fromBufferAttribute(Nn, i).multiplyScalar(0.01).add(w); m.applyBoneTransform(i, v); m.applyBoneTransform(i, w); v.sub(w).normalize().toArray(N, i * 3); } // analytic normals, so head and body meet without a seam
    if (m.name === 'skin' || m.name === 'body') for (let i = 0; i < P.count; i++) { const y = P.getY(i); if (y > 0.55 && y < 1.36 && Math.abs(P.getX(i)) < 0.2) for (let k = 0; k < 3; k++) a[i * 3 + k] -= N[i * 3 + k] * 0.022; } out.push([a, N]); }
  // two eyes with pupils per head so faces read at a distance
  const ey = new THREE.SphereGeometry(0.0145, 7, 6), n = ey.attributes.position.count, ea = new Float32Array(n * 12), en = new Float32Array(n * 12); [[1, 0], [-1, 0], [1, 1], [-1, 1]].forEach(([s, pu], k) => { for (let i = 0; i < n; i++) { v.fromBufferAttribute(ey.attributes.position, i); v.y *= 0.74; if (pu) v.multiplyScalar(0.56); const h = HEAD.hd(s * 0.0315, 0.1215, pu ? 0.0885 : 0.0805); v.x += h[0] - REST[HB][0]; v.y += h[1] - REST[HB][1]; v.z += h[2] - REST[HB][2]; v.applyMatrix4(rig.bones[HB].matrixWorld); v.toArray(ea, (k * n + i) * 3); en[(k * n + i) * 3 + 2] = 1; } }); out.push([ea, en]); const inv = new THREE.Matrix4().copy(rig.root.matrixWorld).invert(), hgt = rig.root.scale.y; for (let i = 0; i < n * 4; i++) v.fromArray(ea, i * 3).applyMatrix4(inv).toArray(ea, i * 3); for (const [a] of out) for (let i = 0; i < a.length; i++) a[i] *= hgt; out.eye = ey; return out;
}
export function loadCrowd() {
  return (baked ??= Promise.all(SPECS.map(async (spec, k) => {
    const rig = new Rig(await sculpt(spec, { simple: true }), spec, null), S = makeState(), A = bake(rig, POSES[k][0], S), B = bake(rig, POSES[k][1], S); const E = A.eye, en = E.attributes.position.count, eI = E.index.array; let n = en * 4, ni = eI.length * 4; for (const m of rig.meshes) { n += m.geometry.attributes.position.count; ni += m.geometry.index.count; }
    const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), p2 = new Float32Array(n * 3), n2 = new Float32Array(n * 3), col = new Float32Array(n * 4), ind = new Uint32Array(ni); let o = 0, oi = 0;
    rig.meshes.forEach((m, i) => { const c = m.geometry.attributes.color.array, q = c.length / 3; pos.set(A[i][0], o * 3); nor.set(A[i][1], o * 3); p2.set(B[i][0], o * 3); n2.set(B[i][1], o * 3); for (let j = 0; j < q; j++) { const sh = B[i][0][j * 3 + 1] < 0.13 ? 0.4 : 1; col[(o + j) * 4] = c[j * 3] * sh; col[(o + j) * 4 + 1] = c[j * 3 + 1] * sh; col[(o + j) * 4 + 2] = c[j * 3 + 2] * sh; col[(o + j) * 4 + 3] = m.name === 'top' ? 1 : 0; } const I = m.geometry.index.array; for (let j = 0; j < I.length; j++) ind[oi + j] = I[j] + o; o += q; oi += I.length; }); const ei = rig.meshes.length; pos.set(A[ei][0], o * 3); nor.set(A[ei][1], o * 3); p2.set(B[ei][0], o * 3); n2.set(B[ei][1], o * 3); for (let k = 0; k < 4; k++) for (let j = 0; j < eI.length; j++) ind[oi++] = eI[j] + o + k * en; for (let j = 0; j < en * 2; j++) for (let k = 0; k < 3; k++) col[(o + j) * 4 + k] = [0.62, 0.58, 0.52][k];
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setAttribute('pos2', new THREE.BufferAttribute(p2, 3)); g.setAttribute('nor2', new THREE.BufferAttribute(n2, 3)); g.setAttribute('col', new THREE.BufferAttribute(col, 4)); g.setIndex(new THREE.BufferAttribute(ind, 1)); rig.dispose(); return g;
  })));
}
const TINTS = ['#b8443a', '#d8a23a', '#3e6f8e', '#4a7a5a', '#d9d2c0', '#2b2d33', '#7a4a3a', '#8b97a3', '#5a3d5c', '#c9743a'];
export class Crowd {
  constructor(geos, places, parent) {
    this.u = { uT: { value: 0 }, uHype: { value: 0.2 }, uFocus: { value: 6 }, uSpike: { value: 0 } }; this.meshes = []; const r = rng(77), by = geos.map(() => []); places.forEach((p, i) => by[(i * 7 + Math.floor(r() * 5)) % geos.length].push(p));
    const mat = new THREE.MeshStandardMaterial({ roughness: 0.85, side: THREE.DoubleSide });
    mat.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.u);
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
attribute float aV;
        attribute vec3 pos2, nor2; attribute vec4 col; attribute vec4 aI; varying vec3 vC; varying float vD; uniform float uT, uHype, uSpike;
        float cw(){ float s=aI.x; float w=sin(uT*(1.1+s*1.3)+s*40.)*.5+.5; float th=1.-clamp(uHype*1.1+uSpike*(.6+.6*s),0.,1.); return smoothstep(th-.12,th+.22,w+.02)*(.75+.25*sin(uT*(7.+3.*s)+s*20.)); }`)
        .replace('#include <beginnormal_vertex>', 'float CW=cw(); vec3 objectNormal = normalize(mix(normal,nor2,CW));')
        .replace('#include <begin_vertex>', `vec3 transformed = mix(position,pos2,CW); float s0=aI.x; float hop=max(0.,sin(uT*(5.+4.*s0)+s0*30.))*CW*.09; transformed.y+=hop; transformed.x+=sin(uT*(.7+s0)+s0*17.)*.03*position.y; transformed.z+=sin(uT*(.9+s0*.6)+s0*9.)*.03*position.y; transformed*=aV; vC=mix(col.rgb, col.rgb*vec3(aI.yzw), col.a);`)
        ;
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vC;')
        .replace('#include <color_fragment>', `diffuseColor.rgb*=vC;`);
    };
    this.mat = mat; const M = new THREE.Matrix4(), q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
    geos.forEach((g0, k) => { const L = by[k]; if (!L.length) return; const g = g0.clone(); const a = new Float32Array(L.length * 4), m = new THREE.InstancedMesh(g, mat, L.length); L.forEach((p, i) => { q.setFromAxisAngle(Y, p.yaw + (r() - 0.5) * 0.5); const s = 0.94 + r() * 0.12; M.compose(new THREE.Vector3(p.x, p.y || 0, p.z), q, new THREE.Vector3(s, s, s)); m.setMatrixAt(i, M); c.set(TINTS[Math.floor(r() * TINTS.length)]); a.set([r(), c.r, c.g, c.b], i * 4); }); g.setAttribute('aI', new THREE.InstancedBufferAttribute(a, 4)); const vis = new THREE.InstancedBufferAttribute(new Float32Array(L.length).fill(1), 1); vis.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aV', vis); m.userData = { vis, L }; m.frustumCulled = false; m.receiveShadow = true; parent.add(m); this.meshes.push(m); });
  }
  // whole people step out of the shot when they would stand between the camera and the fight; the gap between the two limits stops flicker
  clear(cam, focus) { const e = cam.matrixWorldInverse.elements; for (const m of this.meshes) { const { vis, L } = m.userData; let ch = false; for (let i = 0; i < L.length; i++) { const p = L[i], d = -(e[2] * p.x + e[6] * ((p.y || 0) + 1) + e[10] * p.z + e[14]), v = vis.array[i], n = v ? (d < focus - 0.95 ? 0 : 1) : d > focus - 0.5 ? 1 : 0; if (n !== v) { vis.array[i] = n; ch = true; } } if (ch) vis.needsUpdate = true; } }
  update(dt, hype, focus, cam) { if (cam) this.clear(cam, focus); this.u.uT.value += dt; this.u.uHype.value += (hype - this.u.uHype.value) * Math.min(1, dt * 1.5); this.u.uSpike.value = Math.max(0, this.u.uSpike.value - dt * 0.7); this.u.uFocus.value = focus; }
  spike(v) { this.u.uSpike.value = Math.min(1, Math.max(this.u.uSpike.value, v)); }
  dispose() { this.meshes.forEach((m) => { m.geometry.dispose(); m.removeFromParent(); }); this.mat.dispose(); }
}

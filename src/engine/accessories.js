import * as THREE from 'three';
import { HEAD } from './body.js';
const std = (c, r = 0.5, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m });
let eyeTex = {};
function eyeTexture(col) {
  if (eyeTex[col]) return eyeTex[col];
  const c = document.createElement('canvas'); c.width = 256; c.height = 128; const g = c.getContext('2d');
  g.fillStyle = '#e8e2d8'; g.fillRect(0, 0, 256, 128); const x = 64, y = 64;
  g.fillStyle = '#120d0a'; g.beginPath(); g.arc(x, y, 17.5, 0, 7); g.fill(); g.fillStyle = col; g.beginPath(); g.arc(x, y, 15, 0, 7); g.fill();
  g.fillStyle = '#0a0706'; g.beginPath(); g.arc(x, y, 7.5, 0, 7); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(x + 5, y - 6, 3.2, 0, 7); g.fill();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return (eyeTex[col] = t);
}
export function buildFace(spec, bone, rest) {
  const { hd, HS } = HEAD, at = (o, p) => { o.position.set(p[0] - rest[0], p[1] - rest[1], p[2] - rest[2]); bone.add(o); return o; };
  const F = { eyes: [], lids: [], low: [] }, r = 0.0152 * HS, fem = spec.sex === 'f', skin = new THREE.Color(spec.skin || '#c68a62').multiplyScalar(0.8), an = spec.brows?.angle ?? 0.5;
  for (const s of [1, -1]) {
    const e = new THREE.Mesh(new THREE.SphereGeometry(r, 20, 14), new THREE.MeshStandardMaterial({ map: eyeTexture(spec.eyes || '#3b2415'), roughness: 0.18 }));
    at(e, hd(s * 0.0315, 0.1212, 0.0702)); F.eyes.push(e);
    const lm = std(skin, 0.6), up = new THREE.Mesh(new THREE.SphereGeometry(r * 1.1, 18, 10, 0, Math.PI * 2, 0, Math.PI * 0.5), lm); at(up, hd(s * 0.0315, 0.1212, 0.0702)); up.rotation.order = 'ZXY'; up.userData.z = -s * (0.05 + 0.2 * an) * (fem ? 0.4 : 1); F.lids.push(up);
    const lo = new THREE.Mesh(new THREE.SphereGeometry(r * 1.07, 18, 10, 0, Math.PI * 2, Math.PI * 0.5, Math.PI * 0.5), lm); at(lo, hd(s * 0.0315, 0.1212, 0.0702)); lo.rotation.x = -0.28; F.low.push(lo);
    { const la = new THREE.Mesh(new THREE.TorusGeometry(r * 1.11, fem ? 0.0019 : 0.0011, 6, 20, Math.PI * 0.86), std('#120c0a', 0.7)); la.rotation.set(Math.PI / 2, 0, Math.PI * 0.07); up.add(la); }
  }
  const mg = new THREE.Group(), mo = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 12), std('#1d0506', 0.6)); mo.scale.set(0.0185 * HS, 0.0115 * HS, 0.0075 * HS); mg.add(mo);
  const te = new THREE.Mesh(new THREE.BoxGeometry(0.03 * HS, 0.0055 * HS, 0.006), std('#efe8da', 0.35)); te.position.set(0, 0.0058 * HS, 0.0056 * HS); mg.add(te);
  at(mg, hd(0, 0.0535, 0.0848)); F.mouth = mg; F.open = 0; F.shut = 0.15; F.blink = 0; F.nextBlink = 2; mg.scale.set(1, 0.01, 0.5);
  F.update = (dt, open, close) => {
    F.open += (open - F.open) * Math.min(1, dt * 22); F.shut += (close - F.shut) * Math.min(1, dt * 22);
    F.nextBlink -= dt; if (F.nextBlink < 0) { F.blink = 1; F.nextBlink = 1.5 + Math.random() * 3; } F.blink = Math.max(0, F.blink - dt * 8);
    const c = Math.max(F.shut, F.blink > 0.3 ? 1 : 0); F.lids.forEach((l) => l.rotation.set(-0.5 + 0.78 * c, 0, l.userData.z * (1 - c))); F.low.forEach((l) => (l.rotation.x = 0.56 - 0.3 * c));
    mg.visible = F.open > 0.05; mg.scale.set(1, 0.15 + F.open * 1.1, 0.5 + 0.5 * F.open);
  };
  F.update(1, 0, 0.15); return F;
}
export function buildAccessories(spec, bone, rest) {
  const { hd, HS } = HEAD, acc = spec.acc || [];
  const add = (b, o, p) => { const r = rest(b); o.position.set(p[0] - r[0], p[1] - r[1], p[2] - r[2]); bone(b).add(o); return o; };
  const gold = () => std('#e0a93a', 0.24, 1), steel = () => std('#c9ced2', 0.28, 1);
  const B = spec.bulk ?? 0.4, belly = spec.belly || 0;
  for (const a of acc) {
    const [k, col] = a.split(':');
    if (k === 'chain') {
      const n = 62, g = new THREE.TorusGeometry(0.0082, 0.003, 6, 10), m = new THREE.InstancedMesh(g, gold(), n), M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
      for (let i = 0; i < n; i++) { const t = (i / n) * Math.PI * 2, fr = Math.max(0, Math.cos(t)), x = Math.sin(t) * (0.094 + 0.014 * B), z = Math.cos(t) * (0.082 + 0.012 * B) - 0.018 + fr * 0.058, y = 1.487 - fr * fr * 0.125 + 0.0; e.set(i % 2 ? 0 : 1.57, t, 0.5, 'YXZ'); M.compose(new THREE.Vector3(x, y - 1.24, z + 0.01), q.setFromEuler(e), new THREE.Vector3(1.25, 1, 1)); m.setMatrixAt(i, M); }
      bone('chest').add(m);
    }
    if (k === 'glasses') {
      const m = std(col === 'dark' ? '#0c0c0e' : '#20242a', 0.12, 0.3), g = new THREE.Group();
      for (const s of [1, -1]) { const l = new THREE.Mesh(new THREE.SphereGeometry(0.0245 * HS, 18, 10), m); l.scale.set(1, 0.72, 0.28); l.position.set(s * 0.033 * HS, 0, 0); l.rotation.y = s * 0.3; g.add(l); const t = new THREE.Mesh(new THREE.BoxGeometry(0.003, 0.005, 0.1), gold()); t.position.set(s * 0.078 * HS, 0.002, -0.055); t.rotation.y = -s * 0.1; g.add(t); }
      const br = new THREE.Mesh(new THREE.CylinderGeometry(0.0022, 0.0022, 0.03, 6), gold()); br.rotation.z = 1.57; g.add(br); add('head', g, hd(0, 0.1235, 0.0995));
    }
    if (k === 'goggles') { const g = new THREE.Group(), str = new THREE.Mesh(new THREE.TorusGeometry(0.094 * HS, 0.008, 6, 40), std('#17171a', 0.8)); str.scale.set(0.93, 1.15, 1.7); str.rotation.x = 1.57 - 0.12; g.add(str); for (const s of [1, -1]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(0.027, 0.029, 0.024, 18), std('#2c2f33', 0.4, 0.6)); c.rotation.x = 1.35; c.position.set(s * 0.034, 0.008, 0.103); g.add(c); const l = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.027, 18), std('#d98a1e', 0.1, 0.4)); l.rotation.x = 1.35; l.position.copy(c.position); g.add(l); } add('head', g, hd(0, 0.176, -0.008)); }
    if (k === 'watch') { const g = new THREE.Group(), t = new THREE.Mesh(new THREE.TorusGeometry(0.036 + 0.006 * B, 0.007, 8, 22), gold()); g.add(t); const f = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.016, 0.01, 16), gold()); f.rotation.z = Math.PI / 2; f.position.set(0.04, 0, 0); g.add(f); g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(Math.SQRT1_2, -Math.SQRT1_2, 0)); add('farmL', g, [0.19 + Math.SQRT1_2 * 0.505, 1.42 - Math.SQRT1_2 * 0.505, -0.015]); }
    if (k === 'neckTowel') { const m = std(col || '#e9e4d6', 0.95); m.side = 2; const c = new THREE.CatmullRomCurve3([[-0.1, 1.24, 0.135], [-0.105, 1.38, 0.115], [-0.085, 1.485, 0.03], [0, 1.5, -0.09], [0.085, 1.485, 0.03], [0.105, 1.38, 0.115], [0.1, 1.2, 0.137]].map((p) => new THREE.Vector3(p[0] * (1 + 0.12 * B), p[1] - 1.24, p[2] + 0.03 * B + 0.04 * belly + 0.01))); const N = 46, ps = [], ix = []; for (let i = 0; i <= N; i++) { const pt = c.getPoint(i / N), T = c.getTangent(i / N), out = new THREE.Vector3(pt.x, 0.1 * (1 - Math.abs(pt.x) * 8), pt.z + 0.02).normalize(), wd = new THREE.Vector3().crossVectors(T, out).normalize(); for (const [w, h] of [[-0.036, 0], [-0.03, 0.013], [0.03, 0.013], [0.036, 0]]) ps.push(...pt.clone().addScaledVector(wd, w).addScaledVector(out, h + 0.002 * Math.sin(i * 1.1)).toArray()); if (i < N) for (let k = 0; k < 4; k++) { const q = i * 4 + k, r = i * 4 + ((k + 1) % 4); ix.push(q, r, q + 4, r, r + 4, q + 4); } } const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.Float32BufferAttribute(ps, 3)); tg.setIndex(ix); tg.computeVertexNormals(); const t = new THREE.Mesh(tg, m); bone('chest').add(t); }
    if (k === 'keys') { const g = new THREE.Group(), r = new THREE.Mesh(new THREE.TorusGeometry(0.036, 0.004, 6, 24), steel()); g.add(r); for (let i = 0; i < 7; i++) { const kk = new THREE.Group(), h = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.004, 10), i % 3 ? steel() : gold()); h.rotation.x = 1.57; kk.add(h); const b = new THREE.Mesh(new THREE.BoxGeometry(0.007, 0.05, 0.003), h.material); b.position.y = -0.033; kk.add(b); const a2 = -1.57 + (i - 3) * 0.24; kk.position.set(Math.cos(a2) * 0.036, Math.sin(a2) * 0.036, (i % 2) * 0.006); kk.rotation.z = (i - 3) * 0.2; g.add(kk); } add('hips', g, [0.17 + 0.03 * B, 0.92, 0.075]); g.rotation.y = 0.9; }
    if (k === 'earring') for (const s of [1, -1]) { const t = new THREE.Mesh(new THREE.TorusGeometry(0.013, 0.0024, 6, 18), gold()); add('head', t, hd(s * 0.083, 0.074, 0)); t.rotation.y = 1.4; }
    if (k === 'hairpin') { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.003, 0.0045, 0.17, 8), std(col || '#c0392b', 0.4)); add('head', p, hd(0, 0.2, -0.112)); p.rotation.z = 1.2; }
    if (k === 'pencil') { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.0036, 0.0036, 0.12, 6), std('#e2b11d', 0.6)); add('head', p, hd(0.089, 0.135, 0.012)); p.rotation.x = 1.45; }
    if (k === 'plaster') { const p = new THREE.Mesh(new THREE.BoxGeometry(0.034, 0.011, 0.004), std('#e6c39a', 0.9)); add('head', p, hd(0, 0.112, 0.1015)); p.rotation.x = -0.5; }
    if (k === 'headband') { const t = new THREE.Mesh(new THREE.TorusGeometry(0.094 * HS, 0.0115, 8, 44), std(col || '#c8102e', 0.9)); t.scale.set(0.9, 1.14, 1.5); t.rotation.x = 1.57 - 0.1; add('head', t, hd(0, 0.172, -0.011)); }
  }
}

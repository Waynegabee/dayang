// Dev-only viewer: ?m=cast | ?m=anim&a=<name>&c=<fighter> | ?m=throw&a=<name>  → contact sheets for checking poses
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { sculpt } from '../src/engine/build.js';
import { Rig } from '../src/engine/rig.js'; import { isBaked, loadBaked } from '../src/engine/baked.js'; import { loadWardrobe } from '../src/engine/wardrobe.js';
import { evalAnim, makeState, GUARD } from '../src/engine/poses.js';
import { ROSTER, byId, customLook, defaultCustom } from '../src/game/roster.js';
const q = new URLSearchParams(location.search), W = innerWidth, H = innerHeight;
await document.fonts.load('40px "WDXL Lubrifont TC"', '打烊');
const r = new THREE.WebGLRenderer({ canvas: gl, antialias: true, preserveDrawingBuffer: true }); r.setSize(W, H); r.shadowMap.enabled = true; r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.0; r.setScissorTest(true);
const scene = new THREE.Scene(); scene.background = new THREE.Color('#3b4240'); const pm = new THREE.PMREMGenerator(r); scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.45;
const key = new THREE.DirectionalLight('#fff0d8', 2.6); key.position.set(2, 4, 3); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4 }); key.shadow.bias = -0.0004; key.shadow.normalBias = 0.01; scene.add(key);
const fl = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshStandardMaterial({ color: '#565e5b', roughness: 0.9 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; scene.add(fl);
const cam = new THREE.PerspectiveCamera(28, 1, 0.1, 60), mk = async (id) => { const c = id.match(/^me(?![_a-z])(.*)/), s = c || id === 'custom' ? customLook({ ...defaultCustom(), ...Object.fromEntries((c?.[1] || '').split(';').filter(Boolean).map((x) => x.split(':')).map(([k, v]) => [k, isNaN(v) ? v : +v])) }) : byId(id)?.look() || { height: 1 }; return new Rig(!isBaked(c ? 'me' : id) ? await sculpt(s) : c ? await loadWardrobe(s.wear) : await loadBaked(id), s, scene); }; // the custom fighter: c=me;sex:f;build:2;hair:5 (indices into CUSTOM)
const S = makeState(), S2 = makeState(), mode = q.get('m') || 'cast'; window.lab = { scene, cam, r };
const cell = (i, cols, rows, fn) => { const w = W / cols, h = H / rows, x = (i % cols) * w, y = H - (Math.floor(i / cols) + 1) * h; r.setViewport(x, y, w, h); r.setScissor(x, y, w, h); cam.aspect = w / h; fn(); cam.updateProjectionMatrix(); r.render(scene, cam); };
if (mode === 'hands') { // ?m=hands&c=<id>&f=0,0.5,1 → close-ups of both sides of the left hand for each fist amount
  const g = await mk(q.get('c') || 'ice'), fs = (q.get('f') || '0,0.5,1').split(',').map(Number), P = new THREE.Vector3(), C = new THREE.Vector3();
  fs.forEach((f, i) => { evalAnim({ k: [[0, { ...GUARD, L: [0.5, 1.2, 0.35], Lr: 0, f: [f, f] }]] }, 0, S); S.hand[0].fist = S.hand[1].fist = f; g.solve(S, 1, null, null); g.worldPos('fin1L', P); [[0.35, 0.12, 0.45], [-0.45, 0.05, 0.3], [0.2, 0.5, 0.1]].forEach((o, j) => cell(j * fs.length + i, fs.length, 3, () => { cam.position.copy(P).add(C.set(...o)); cam.lookAt(P); })); });
} else if (mode === 'cast') {
  const ids = (q.get('c') || ROSTER.map((x) => x.id).join(',')).split(','), yaw = +(q.get('yaw') || 25) * Math.PI / 180, zoom = q.get('z');
  for (const [i, id] of ids.entries()) { const g = await mk(id); evalAnim({ k: [[0, GUARD]] }, 0, S); g.solve(S, 1, null, null); g.root.rotation.y = q.get('spin') ? i * 6.283 / ids.length : yaw; g.root.updateMatrixWorld(true);
    cell(i, ids.length, 1, () => { if (zoom === 'bust') { cam.position.set(0, 1.5, 2.6); cam.lookAt(0, 1.38, 0); } else if (zoom === 'face') { cam.position.set(0.08, 1.62 * g.scale, 1.5); cam.lookAt(0.06, 1.55 * g.scale, 0); } else { cam.position.set(0, 1.35, 5.6 * (zoom || 1)); cam.lookAt(0, 0.95, 0); } }); g.dispose(); }
} else {
  const M = { ...(await import('../src/engine/moves.js')), ...(await import('../src/engine/pairs.js')) }; const names = q.get('a').split(','), a = await mk(q.get('c') || 'wrench'), pair = mode === 'throw', b = pair ? await mk(q.get('v') || 'ice') : null, cols = +(q.get('n') || 8);
  names.forEach((nm, row) => {
    const T = pair ? M.PAIRS[nm] : null, A = pair ? { k: T.a } : M.ANIMS[nm]; if (!A) return console.error('no anim', nm); const end = pair ? T.d : A.d; const f0 = +(q.get('f0') || 0), f1 = +(q.get('f1') || end);
    for (let i = 0; i < cols; i++) {
      const f = f0 + ((f1 - f0) * i) / (cols - 1);
      if (pair) { evalAnim({ k: T.v }, f, S2); const R = S2.root; b.root.position.set(R[0], R[3], R[1]); b.root.rotation.y = Math.PI + R[2] * Math.PI / 180; b.root.updateMatrixWorld(true); }
      evalAnim(A, f, S); const R = S.root; a.root.position.set(R[0], R[3], R[1]); a.root.rotation.y = R[2] * Math.PI / 180; a.root.updateMatrixWorld(true);
      for (let k = 0; k < 2; k++) { if (pair) { b.solve(S2, 1, a, null); } a.solve(S, 1, b, null); }
      cell(row * cols + i, cols, names.length, () => { const y = +(q.get('yaw') || 90) * Math.PI / 180, d = +(q.get('z') || (pair ? 6.4 : 5.2)), cz = pair ? 0.5 : 0.1; const h = +(q.get('y') || 0.95); cam.position.set(Math.sin(y) * d, h + 0.35, cz + Math.cos(y) * d); cam.lookAt(0, h, cz); });
    }
  });
}
document.title = 'ready';

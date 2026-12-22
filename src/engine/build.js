// Spreads character sculpting over a small worker pool; falls back to the main thread if workers are blocked.
import MeshWorker from './mesh.worker.js?worker&inline';
import { layerDefs, meshLayer, plainSpec } from './body.js';
let pool = null, next = 0; const wait = new Map();
function start() {
  pool = []; const n = Math.min(8, Math.max(2, (navigator.hardwareConcurrency || 4) - 1));
  try { for (let i = 0; i < n; i++) { const w = new MeshWorker(); w.jobs = 0; w.onmessage = ({ data }) => { w.jobs--; const j = wait.get(data.id); wait.delete(data.id); j.ok(data.m); }; w.onerror = (e) => { e.preventDefault?.(); w.dead = true; for (const [id, j] of wait) if (j.w === w) { wait.delete(id); j.ok(j.local()); } }; pool.push(w); } } catch { pool = []; }
}
const HEAVY = { skin: 0, bottom: 1, top: 2, head: 3, hair: 4, apron: 5, shoes: 6, hands: 7 };
const memo = new Map();
export function sculpt(spec, { simple = false, keep = true } = {}) {
  if (!pool) start();
  const plain = plainSpec(spec), key = JSON.stringify(plain) + simple, defs = layerDefs(plain, simple);
  if (!memo.has(key)) {
    if (memo.size > 14) memo.delete(memo.keys().next().value);
    memo.set(key, Promise.all([...defs].sort((a, b) => (HEAVY[a.name] ?? 9) - (HEAVY[b.name] ?? 9)).map((L) => new Promise((ok) => {
      const local = () => meshLayer(L, plain, simple), live = pool.filter((w) => !w.dead); if (!live.length) return setTimeout(() => ok(local()), 0);
      const w = live.reduce((a, b) => (b.jobs < a.jobs ? b : a)), id = next++; w.jobs++; wait.set(id, { ok, w, local }); w.postMessage({ id, spec: plain, name: L.name, simple });
    }))));
  }
  return memo.get(key).then((ms) => { const full = layerDefs(spec, simple); return ms.map((m) => ({ ...m, mat: full.find((l) => l.name === m.name).mat })); });
}

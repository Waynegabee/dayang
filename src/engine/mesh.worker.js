import { layerDefs, meshLayer } from './body.js';
const cache = new Map();
self.onmessage = ({ data: { id, spec, name, simple } }) => {
  const key = JSON.stringify(spec) + simple; if (!cache.has(key)) { if (cache.size > 6) cache.clear(); cache.set(key, layerDefs(spec, simple)); }
  const m = meshLayer(cache.get(key).find((l) => l.name === name), spec, simple);
  self.postMessage({ id, m }, [m.pos.buffer, m.nor.buffer, m.col.buffer, m.si.buffer, m.sw.buffer, m.ind.buffer]);
};

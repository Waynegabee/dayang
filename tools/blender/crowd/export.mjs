// node tools/blender/crowd/export.mjs [ids]: writes the people of people.json, dressed by the game itself, to blender_src/crowd/<id>.{json,bin} (needs the dev server on 5188)
import puppeteer from 'puppeteer-core'; import fs from 'node:fs';
const here = new URL('.', import.meta.url), out = new URL('../../../blender_src/crowd/', here), only = process.argv[2]?.split(','), people = JSON.parse(fs.readFileSync(new URL('people.json', here), 'utf8')).filter((p) => !only || only.includes(p.id)); fs.mkdirSync(out, { recursive: true });
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, protocolTimeout: 90000 }), p = await b.newPage(); p.on('pageerror', (e) => console.log('ERR', e.message));
await p.goto('http://localhost:5188/env-lab.html?idle'); await p.waitForFunction('1');
for (const o of people) {
  const r = await p.evaluate(async (o) => {
    const { loadWardrobe } = await import('/src/engine/wardrobe.js'), W = (await loadWardrobe({ ...o, top: '#cbcbcb' })).baked, chunks = []; let at = 0;
    const put = (a) => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength), q = at; chunks.push(u); at += u.length; const pad = -at & 3; if (pad) { chunks.push(new Uint8Array(pad)); at += pad; } return [q, a.length]; };
    const names = new Map(); { const { open } = await import('/src/engine/baked.js'), H = (await open('me')).H; for (const k in H.items) for (const q of H.items[k].parts) names.set(q.name, q.m.tex); }
    const parts = W.parts.map(({ name, geo, mat }) => { const A = geo.attributes, G = (k) => A[k] && put(A[k].array); return { name, tex: names.get(name) ?? null, kind: mat.kind, alpha: !!mat.alpha, tint: mat.tint || null, mul: mat.mul || null, mask: !!mat.mask, color: mat.color || null, scalp: mat.scalp || null, pos: G('position'), nor: G('normal'), uv: G('uv'), si: G('skinIndex'), sw: G('skinWeight'), col: G('color'), sc: G('aScalp'), idx: put(Uint32Array.from(geo.index.array)) }; });
    const u = new Uint8Array(at); let q = 0; for (const c of chunks) { u.set(c, q); q += c.length; } let s = ''; for (let i = 0; i < at; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768));
    const { bones, parent, rest, xrest, eye } = W.H; return { h: { parts, bones, parent, rest, xrest, eye }, b: btoa(s) };
  }, o);
  fs.writeFileSync(new URL(o.id + '.bin', out), Buffer.from(r.b, 'base64')); fs.writeFileSync(new URL(o.id + '.json', out), JSON.stringify({ ...o, ...r.h })); console.log(o.id, r.h.parts.map((q) => `${q.name}:${q.idx[1] / 3}`).join(' '));
}
await b.close();

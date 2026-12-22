// node tools/shot.mjs out.jpg url [w h]   — many "out url" pairs run in parallel with --multi
import puppeteer from 'puppeteer-core';
const a = process.argv.slice(2), W = +(process.env.W || 1600), H = +(process.env.H || 900);
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, protocolTimeout: 60000, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio', '--autoplay-policy=no-user-gesture-required'] });
const jobs = []; for (let i = 0; i < a.length; i += 2) jobs.push([a[i], a[i + 1]]);
await Promise.all(jobs.map(async ([out, url]) => {
  const p = await b.newPage(); await p.setViewport({ width: W, height: H }); p.on('pageerror', (e) => console.log(out, 'PAGEERR', e.message.slice(0, 300))); const seen = new Set(); p.on('console', (m) => { const t = m.text().slice(0, 400), k = t.replace(/0x[0-9a-f]+/g, '').slice(0, 60); if (!['error', 'warn'].includes(m.type()) || seen.has(k) || /X4000|PCFSoft/.test(t)) return; seen.add(k); console.log(out.split('/').pop(), m.type(), t); });
  let bad; const fail = new Promise((r) => (bad = r)); p.on('pageerror', bad); p.on('response', (r) => r.status() >= 500 && bad()); await p.goto(url); await Promise.race([fail, p.waitForFunction("document.title==='ready'", { timeout: 30000, polling: 200 }).catch(() => console.log(out, 'not ready'))]);
  const d = await p.evaluate(() => document.getElementById('gl').toDataURL('image/jpeg', 0.82)); (await import('node:fs')).writeFileSync(out, Buffer.from(d.split(',')[1], 'base64'));
}));
await b.close();

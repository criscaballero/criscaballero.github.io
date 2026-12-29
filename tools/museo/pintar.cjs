// Pinta los cuadros y los guarda en obras/. Uso: node tools/museo/pintar.cjs [clave…]
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const raiz = path.join(__dirname, '../..'), tipo = { js: 'text/javascript', html: 'text/html', webp: 'image/webp', woff2: 'font/woff2' };
(async () => {
  const s = http.createServer((q, r) => { const f = path.join(raiz, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(raiz) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': tipo[f.split('.').pop()] || 'text/plain' }); fs.createReadStream(f).pipe(r); }).listen(0);
  await new Promise(r => s.on('listening', r)); const n = await chromium.launch(), p = await n.newPage(); p.on('pageerror', e => console.log('ERROR', e.message));
  await p.goto(`http://localhost:${s.address().port}/tools/museo/taller.html`); await p.waitForFunction(() => window.obra);
  for (const k of process.argv.length > 2 ? process.argv.slice(2) : await p.evaluate(() => window.claves)) { const d = await p.evaluate(k => window.obra(k), k), b = Buffer.from(d.split(',')[1], 'base64'); fs.writeFileSync(path.join(__dirname, 'obras', k + '.webp'), b); console.log(k, Math.round(b.length / 1024) + ' KB'); }
  await n.close(); s.close();
})();

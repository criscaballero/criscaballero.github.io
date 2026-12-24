// Fotografías fijas de cada parada, para la carga y para equipos sin 3D.
// node tools/mundo/estampas.js <hora> <carpeta de salida> [vistas,separadas,por,comas] [d|m|''] [escala]  (sirve el repo en http://localhost:8123)
const { chromium } = require('playwright'), fs = require('fs');
(async () => {
  const [hora, sal, lista, f, k = 1] = process.argv.slice(2), V = (lista || 'inicio,ttd,ey,arena,lab,uc3m,biblioteca,singapur,vacante,hobbies,prosper,post').split(',');
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  await Promise.all((f ? [f] : ['d', 'm']).map(async f => {
    const p = await (await b.newContext({ viewport: f === 'd' ? { width: 1600 * k, height: 1000 * k } : { width: 620 * k, height: 1100 * k }, isMobile: f === 'm' })).newPage();
    await p.addInitScript(h => sessionStorage.setItem('cc_hora', h), hora); await p.goto('http://localhost:8123/?3d=1&q=2'); await p.waitForFunction('window.__cc&&__cc.mundo', null, { timeout: 40000 });
    for (const v of V) {
      const u = await p.evaluate(async ([v, f]) => { const m = __cc.mundo; m.para(); if (v === 'inicio' || !window._t) { window._t = 40; } const d = f === 'm' ? [0, v === 'inicio' ? -.2 : -.1] : [v === 'inicio' ? .17 : .24, 0]; m.guia(v, v, 1, d); m.salta(); m.foto(_t += .1); m.foto(_t += .1); return document.getElementById('lienzo').toDataURL('image/png'); }, [v, f]);
      fs.writeFileSync(`${sal}/${v}-${hora}${f === 'm' ? '-m' : ''}.png`, Buffer.from(u.split(',')[1], 'base64'));
    }
  })); await b.close();
})();

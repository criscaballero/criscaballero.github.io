// Miniaturas de los dos vídeos, imagen para redes (og.jpg) e icono.
// node tools/mundo/miniaturas.js <carpeta de salida> [video|og]   (sirve el repo en http://localhost:8123)
const { chromium } = require('playwright'), fs = require('fs'), RAIZ = require('path').join(__dirname, '../..');
(async () => {
  const [sal, solo] = process.argv.slice(2), b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const abre = async (w, h) => { const p = await (await b.newContext({ viewport: { width: w, height: h }, locale: 'es-ES' })).newPage(); await p.addInitScript(() => sessionStorage.setItem('cc_hora', 'atardecer')); await p.goto('http://localhost:8123/?3d=1&q=2'); await p.waitForFunction('window.__cc&&__cc.mundo', null, { timeout: 40000 }); return p; };
  const guarda = (n, u) => fs.writeFileSync(`${sal}/${n}`, Buffer.from(u.split(',')[1], 'base64'));
  await Promise.all([(async () => {
    if (solo === 'og') return;
    const p = await abre(960, 540);
    for (const [n, t, x, z] of [['video-vortex', 28.5, -10, -41], ['video-lpt', 35.5, -3, -43]]) guarda(n + '.png', await p.evaluate(async ([t, x, z]) => { const m = __cc.mundo; m.para(); m.control((dt, T, c) => { c.position.set(x, 8.5, z); c.up.set(0, 1, 0); c.lookAt(1, 8.2, -66); c.fov = 40; c.updateProjectionMatrix(); return { foco: 27, dof: 40 }; }); for (let i = 0; i < 24; i++) m.foto(t + i * .02); return document.getElementById('lienzo').toDataURL(); }, [t, x, z]));
  })(), (async () => {
    if (solo === 'video') return;
    const p = await abre(1200, 630), u = await p.evaluate(async () => { const m = __cc.mundo; m.para(); m.guia('inicio', 'inicio', 1, [.2, .02]); m.salta(); m.foto(40); m.foto(40.1); return document.getElementById('lienzo').toDataURL(); });
    const foto = fs.readFileSync(RAIZ + '/assets/foto.webp').toString('base64'), letra = fs.readFileSync(RAIZ + '/assets/fuentes/mona-sans.woff2').toString('base64'), q = await (await b.newContext({ viewport: { width: 1200, height: 630 } })).newPage();
    await q.setContent(`<style>@font-face{font-family:M;src:url(data:font/woff2;base64,${letra});font-weight:200 900;font-stretch:75% 125%}body{margin:0;width:1200px;height:630px;background:url(${u}) center/cover;font-family:M;color:#fff;position:relative;overflow:hidden}body::before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#12183a 0,rgba(18,24,58,.93) 34%,rgba(18,24,58,.5) 50%,transparent 66%)}div{position:absolute;left:64px;bottom:60px}img{width:118px;height:118px;border-radius:50%;box-shadow:0 0 0 4px #12183a,0 0 0 7px #ffc93c}h1{font-size:84px;line-height:.98;letter-spacing:-.03em;font-weight:800;font-stretch:112%;margin:30px 0 22px}p{font-size:32px;line-height:1.28;font-weight:560;margin:0}</style><div><img src="data:image/webp;base64,${foto}"><h1>Cristina<br>Caballero Rivas</h1><p>Data &amp; backend engineer.<br>I make complex systems observable.</p></div>`);
    await q.evaluate(() => document.fonts.ready); await q.waitForTimeout(300); await q.screenshot({ path: `${sal}/og.jpg`, quality: 90 });
    await q.setViewportSize({ width: 180, height: 180 }); await q.setContent(`<style>body{margin:0;background:#12183a}svg{display:block;width:180px;height:180px}</style>${fs.readFileSync(RAIZ + '/assets/icono.svg', 'utf8').replace('rx="12"', '')}`); await q.screenshot({ path: `${sal}/icono-180.png` });
  })()]); await b.close();
})();

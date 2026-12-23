// Demos interactivas de la página. Todas son simulaciones que corren en el navegador.
import { t, el, num, quieto, lienzo, color } from './comun.js';

// ---------- rompe el pipeline ----------
export function pipeline(sitio) {
  const SEN = [['retraso', 'lag'], ['frescura', 'freshness'], ['cobertura', 'coverage'], ['duplicados', 'duplicates'], ['errores', 'errors'], ['volumen', 'volume'], ['esquema', 'schema'], ['drift', 'drift'], ['latencia', 'latency'], ['reinicios', 'restarts']].map(([a, b]) => t(a, b));
  const F = {
    atasco: { nombre: t('Atascar un job', 'Stall a job'), nodo: 1, sen: [0, 1, 8, 9], seg: 38, dato: t('sin avanzar', 'stalled'),
      con: t('El job 17 de 24 dejó de avanzar. Kafka acumula retraso detrás de él.', 'Job 17 of 24 stopped moving. Kafka is piling up lag behind it.'), sin: t('Era el job 17. Se encontró mirando los registros de los 24, uno a uno.', 'It was job 17. Found by reading the logs of all 24, one by one.') },
    perdida: { nombre: t('Perder registros', 'Drop records'), nodo: 2, sen: [2, 5, 4], seg: 21, dato: t('faltan docs', 'missing docs'),
      con: t('La traza del registro 8f3a se corta en el job 9. Lo descarta un filtro nuevo.', 'The trace of record 8f3a ends at job 9. A new filter is discarding it.'), sin: t('Un filtro nuevo del job 9 descartaba datos. Nadie lo notó hasta el informe.', 'A new filter in job 9 was discarding data. Nobody noticed until the report.') },
    formato: { nombre: t('Cambiar el formato', 'Change the format'), nodo: 0, sen: [6, 7, 4], seg: 12, dato: t('formato nuevo', 'new format'),
      con: t('El campo «precio» llega como texto desde hace 12 segundos.', 'The "price" field has been arriving as text for 12 seconds.'), sin: t('El campo «precio» llegaba como texto. Las gráficas llevaban horas mal.', 'The "price" field was arriving as text. Charts had been wrong for hours.') },
  };
  const lang2 = () => document.documentElement.lang; let roto = null, t0 = 0, vivo = false, raf = 0;
  const nodos = ['Kafka', 'Flink', 'Elasticsearch'].map(n => { const d = el('span', { class: 'tele' }); return { d, e: el('div', { class: 'nodo' }, el('b', {}, n), d) }; }), sen = SEN.map(s => el('i', { title: s })), lee1 = el('p', { class: 'con', role: 'status' });
  const cara = tit => { const r = el('div', { class: 'reloj' }, '—'), p = el('p'), e = el('div', {}, el('b', {}, tit), r, p); return { e, r, p }; }, A = cara(t('Con observabilidad', 'With observability')), B = cara(t('Sin ella', 'Without it'));
  const bot = Object.entries(F).map(([k, f]) => el('button', { type: 'button', class: 'opcion', 'aria-pressed': 'false', onclick: () => rompe(k) }, f.nombre)), rep = el('button', { type: 'button', class: 'opcion', hidden: true, onclick: () => rompe(null) }, t('Reparar', 'Repair'));
  const reloj = s => s < 60 ? `${Math.round(s)} s` : s < 3600 ? `${Math.floor(s / 60)} min` : `${Math.floor(s / 3600)} h ${String(Math.floor(s / 60) % 60).padStart(2, '0')} min`;
  function rompe(k) { roto = k; t0 = performance.now(); bot.forEach((b, i) => b.setAttribute('aria-pressed', Object.keys(F)[i] === k)); rep.hidden = !k; for (const c of [A, B]) { c.e.classList.remove('ya', 'tarde'); c.r.textContent = '—'; c.p.textContent = ''; } sen.forEach(s => s.classList.remove('mal')); nodos.forEach(n => n.e.classList.remove('mal')); lee1.textContent = k ? '' : t('10 de 10 señales en verde', '10 of 10 signals green'); if (!k) { A.p.textContent = t('Elige un fallo.', 'Pick a failure.'); B.p.textContent = ''; } }
  let ult = 0;
  function cuadro(a) {
    raf = vivo ? requestAnimationFrame(cuadro) : 0; const f = F[roto], s = roto ? (a - t0) / 1000 * (quieto() ? 20 : 1) : 0;
    if (a - ult > 260) { ult = a; const r = (b, v) => b + (Math.random() - .5) * v, at = roto === 'atasco' && s > .4 ? Math.min(1, s / 4) : 0; const tx = [at ? num(at * 48200) + t(' en cola', ' queued') : num(r(12400, 500)) + ' msg/s', num(r(12380, 500) * (1 - at)) + ' reg/s', num(r(12370, 500) * (1 - at) * (roto === 'perdida' ? .81 : 1)) + ' docs/s']; if (lang2() === 'en') tx[1] = tx[1].replace('reg/s', 'rec/s'); nodos.forEach((n, i) => { n.d.textContent = f && s > .5 && i === f.nodo ? f.dato : tx[i]; n.e.classList.toggle('mal', !!f && s > .5 && i === f.nodo); }); }
    if (!f) return; f.sen.forEach((i, j) => { if (s > .7 + j * .3) sen[i].classList.add('mal'); }); if (s > 1.8 && !lee1.textContent) lee1.textContent = t(`${f.sen.length} de 10 señales en rojo: `, `${f.sen.length} of 10 signals red: `) + f.sen.map(i => SEN[i]).join(', ');
    const ka = Math.min(1, Math.max(0, (s - .5) / 2.6)), kb = Math.min(1, Math.max(0, (s - .5) / 8)); A.r.textContent = reloj(ka * f.seg); B.r.textContent = reloj(kb < .1 ? kb / .1 * 600 : 600 + (kb - .1) / .9 * 11200);
    if (ka >= 1 && !A.e.classList.contains('ya')) { A.e.classList.add('ya'); A.p.textContent = f.con; } else if (ka < 1) A.p.textContent = t('Siguiendo la traza…', 'Following the trace…');
    const x = kb < .3 ? t('Todavía no ha avisado nadie.', 'Nobody has raised it yet.') : kb < .55 ? t('Alguien dice que faltan datos.', 'Someone says data is missing.') : kb < 1 ? t('Leyendo los registros de 24 jobs…', 'Reading the logs of 24 jobs…') : f.sin; if (B.p.textContent !== x) B.p.textContent = x; if (kb >= 1) B.e.classList.add('ya', 'tarde');
  }
  sitio.replaceChildren(el('div', { class: 'flujo' }, nodos.map(n => n.e)), el('div', { class: 'senales', style: 'margin:.9rem 0 .5rem', 'aria-hidden': 'true' }, sen), lee1, el('div', { class: 'fila', style: 'margin:1rem 0 1.2rem' }, bot, rep), el('div', { class: 'cara' }, A.e, B.e)); rompe(null);
  new IntersectionObserver(e => { vivo = e[0].isIntersecting; if (vivo && !raf) raf = requestAnimationFrame(cuadro); }).observe(sitio);
}

// ---------- 989 ms contra 3 ms, a velocidad real ----------
export function latencia(sitio) {
  const fila = (n, c) => { const i = el('i'), v = el('span', { class: 'tele' }, '0 ms'); return { i, v, e: [el('b', {}, n), el('div', { class: 'tubo ' + c }, i), v] }; }, A = fila(t('Antes', 'Before'), ''), B = fila(t('Después', 'After'), 'r'); let raf = 0;
  const b = el('button', { type: 'button', class: 'opcion', onclick: corre }, t('Comparar', 'Compare'));
  function corre() { cancelAnimationFrame(raf); const t0 = performance.now(); b.disabled = true; const c = a => { const d = Math.max(0, a - t0); for (const [f, m] of [[A, 989], [B, 3]]) { const x = Math.min(d, m); f.i.style.transform = `scaleX(${Math.max(x / 989, x ? .008 : 0)})`; f.v.textContent = Math.round(x) + ' ms'; } if (d < 989) raf = requestAnimationFrame(c); else b.disabled = false; }; raf = requestAnimationFrame(c); }
  sitio.replaceChildren(el('h3', {}, t('Reservar una cita, a velocidad real', 'Booking an appointment, in real time')), el('p', { style: 'margin:.35rem 0 .9rem' }, t('Bajamos una cadena de reserva de unos 989 ms a unos 3 ms. En una llamada, un segundo de silencio se nota.', 'We cut a booking chain from about 989 ms to about 3 ms. On a phone call, one second of silence is noticeable.')), el('div', { class: 'carrera' }, A.e, B.e), el('div', { class: 'fila', style: 'margin-top:.9rem' }, b));
  const o = new IntersectionObserver(e => { if (e[0].isIntersecting) { o.disconnect(); if (quieto()) { A.i.style.transform = 'none'; B.i.style.transform = 'scaleX(.008)'; A.v.textContent = '989 ms'; B.v.textContent = '3 ms'; } else setTimeout(corre, 500); } }, { threshold: 1 }); o.observe(b);
}

// ---------- ordena la ruta ----------
export function rutas(sitio) {
  const N = 9; let P = [], yo = [], mejor = null, ve = null, anim = 0; const KM = 3.4; // ancho del mapa en km
  const d = (a, b) => Math.hypot(P[a][0] - P[b][0], (P[a][1] - P[b][1]) * .62) * KM, largo = r => r.slice(1).reduce((s, x, i) => s + d(r[i], x), 0);
  function nueva() { for (;;) { P = Array.from({ length: N }, () => [.07 + Math.random() * .86, .1 + Math.random() * .8]); let ok = true; for (let i = 0; i < N; i++) for (let j = 0; j < i; j++) if (d(i, j) < .42) ok = false; if (ok) break; } yo = [0]; mejor = ve = null; anim = 0; mira(); }
  function vecino() { const r = [0], q = new Set(P.keys()); q.delete(0); while (q.size) { const u = r.at(-1), n = [...q].reduce((a, b) => d(u, a) < d(u, b) ? a : b); r.push(n); q.delete(n); } return r; }
  function optima() { // programación dinámica exacta: con 9 paradas es instantánea
    const M = 1 << (N - 1), D = Array.from({ length: M }, () => Array(N).fill(Infinity)), Q = D.map(() => Array(N).fill(-1)); for (let i = 1; i < N; i++) D[1 << (i - 1)][i] = d(0, i);
    for (let m = 1; m < M; m++) for (let i = 1; i < N; i++) if (D[m][i] < Infinity) for (let j = 1; j < N; j++) if (!(m >> (j - 1) & 1)) { const k = m | 1 << (j - 1), v = D[m][i] + d(i, j); if (v < D[k][j]) { D[k][j] = v; Q[k][j] = i; } }
    let m = M - 1, i = 1; for (let j = 2; j < N; j++) if (D[m][j] < D[m][i]) i = j; const r = []; while (i > 0) { r.unshift(i); const p = Q[m][i]; m ^= 1 << (i - 1); i = p; } return [0, ...r];
  }
  const L = lienzo(w => Math.round(w * .62), (g, W, H) => {
    const no = document.documentElement.dataset.hora !== 'dia', X = i => P[i][0] * W, Y = i => P[i][1] * H; g.fillStyle = no ? '#1e2651' : '#e9ecf4'; g.fillRect(0, 0, W, H); g.fillStyle = no ? '#17385c' : '#bcd8ea'; g.beginPath(); g.moveTo(0, H * .8); g.bezierCurveTo(W * .3, H * .62, W * .55, H * 1.02, W, H * .74); g.lineTo(W, H * .86); g.bezierCurveTo(W * .55, H * 1.12, W * .3, H * .75, 0, H * .93); g.fill(); g.fillStyle = no ? '#1d4a46' : '#c9e3c4'; g.beginPath(); g.roundRect(W * .58, H * .12, W * .2, H * .24, 6); g.fill();
    g.strokeStyle = no ? '#2f3a72' : '#fff'; g.lineWidth = Math.max(3, W * .009); g.beginPath(); for (const x of [.14, .33, .52, .82]) { g.moveTo(W * x, 0); g.lineTo(W * (x + .05), H); } for (const y of [.2, .45, .66]) { g.moveTo(0, H * y); g.lineTo(W, H * (y - .06)); } g.stroke();
    const traza = (r, c, w, k = 1) => { if (r.length < 2) return; g.strokeStyle = c; g.lineWidth = w; g.lineJoin = g.lineCap = 'round'; let q = largo(r) * k; g.beginPath(); g.moveTo(X(r[0]), Y(r[0])); for (let i = 1; i < r.length && q > 0; i++) { const a = r[i - 1], b = r[i], s = d(a, b), u = Math.min(1, q / s); g.lineTo(X(a) + (X(b) - X(a)) * u, Y(a) + (Y(b) - Y(a)) * u); q -= s; } g.stroke(); };
    if (ve) { if (yo.length === N) { g.globalAlpha = .35; traza(yo, color('tinta'), 3); g.globalAlpha = 1; } traza(ve, no ? '#ffc93c' : '#c92e6d', 4.5, anim); } else traza(yo, no ? '#ffc93c' : '#2742c8', 4.5);
    const o = ve || yo; for (let i = 0; i < N; i++) { const n = o.indexOf(i), r = Math.max(12, W * .024); g.beginPath(); g.arc(X(i), Y(i), r, 0, 7); g.fillStyle = n >= 0 ? (no ? '#ffc93c' : '#12183a') : (no ? '#12183a' : '#fff'); g.fill(); g.lineWidth = 2; g.strokeStyle = no ? '#ffc93c' : '#12183a'; g.stroke(); if (n >= 0) { g.fillStyle = no ? '#12183a' : '#fff'; g.font = `700 ${r * 1.05}px "Mona Sans",sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(n + 1, X(i), Y(i) + 1); } }
  });
  L.c.setAttribute('role', 'img'); L.c.setAttribute('aria-label', t('Mapa con 9 paradas para ordenar', 'Map with 9 stops to order')); L.c.style.cursor = 'pointer';
  const tx = el('p', { class: 'resumen', role: 'status', style: 'margin:.9rem 0' }), b1 = el('button', { type: 'button', class: 'opcion', onclick: resuelve }, t('Ver la ruta más corta', 'Show the shortest route')), b2 = el('button', { type: 'button', class: 'opcion', onclick: () => { nueva(); L.redibuja(); } }, t('Otra ciudad', 'Another city'));
  const km = v => num(v, 2) + ' km';
  function mira() { b1.disabled = !!ve; if (!mejor) tx.textContent = yo.length === 1 ? t('Toca las paradas en el orden en que irías. Sales de la 1.', 'Tap the stops in the order you would go. You start at 1.') : t(`${yo.length} de 9 paradas, ${km(largo(yo))}`, `${yo.length} of 9 stops, ${km(largo(yo))}`); }
  function resuelve() { mejor = optima(); const v = vecino(), a = largo(mejor), b = largo(v), c = yo.length === N ? largo(yo) : 0; ve = mejor; mira(); const pc = x => num((x / a - 1) * 100) + ' %';
    tx.textContent = (c ? (c < a * 1.0001 ? t(`Clavada: ${km(c)}, no se puede hacer mejor.`, `Spot on: ${km(c)}, it can't be done better.`) : t(`La tuya mide ${km(c)}. La más corta, ${km(a)}: te sobra un ${pc(c)}.`, `Yours is ${km(c)}. The shortest is ${km(a)}: ${pc(c)} extra.`)) : t(`La más corta mide ${km(a)}.`, `The shortest is ${km(a)}.`)) + ' ' + (b > a * 1.001 ? t(`Ir siempre a la parada más cercana daría ${km(b)}.`, `Always going to the nearest stop would take ${km(b)}.`) : t('Aquí basta con ir siempre a la parada más cercana.', 'Here, always going to the nearest stop is enough.'));
    const t0 = performance.now(), f = x => { anim = quieto() ? 1 : Math.min(1, (x - t0) / 1500); L.redibuja(); if (anim < 1) requestAnimationFrame(f); }; requestAnimationFrame(f); }
  L.c.addEventListener('click', e => { if (ve) { ve = mejor = null; yo = [0]; } const r = L.c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height; let q = -1, m = .09; P.forEach((p, i) => { const s = Math.hypot(p[0] - x, (p[1] - y) * .62); if (s < m) { m = s; q = i; } }); if (q < 0) return; const n = yo.indexOf(q); if (n < 0) yo.push(q); else if (n === yo.length - 1 && n > 0) yo.pop(); mira(); L.redibuja(); if (yo.length === N) resuelve(); });
  sitio.replaceChildren(L.c, tx, el('div', { class: 'fila' }, b1, b2)); nueva();
}

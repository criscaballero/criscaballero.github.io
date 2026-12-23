// Demos interactivas de la página. Todas son simulaciones que corren en el navegador.
import { t, el, num, quieto } from './comun.js';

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

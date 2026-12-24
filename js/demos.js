// Demos interactivas de la página. Todas son simulaciones que corren en el navegador.
import { t, el, num, quieto } from './comun.js';

// ---------- 989 ms contra 3 ms, a velocidad real ----------
export function latencia(sitio) {
  const fila = (n, c) => { const i = el('i'), v = el('span', { class: 'tele' }, '0 ms'); return { i, v, e: [el('b', {}, n), el('div', { class: 'tubo ' + c }, i), v] }; }, A = fila(t('Antes', 'Before'), ''), B = fila(t('Después', 'After'), 'r'); let raf = 0;
  const b = el('button', { type: 'button', class: 'opcion', onclick: corre }, t('Comparar', 'Compare'));
  function corre() { cancelAnimationFrame(raf); const t0 = performance.now(); b.disabled = true; const c = a => { const d = Math.max(0, a - t0); for (const [f, m] of [[A, 989], [B, 3]]) { const x = Math.min(d, m); f.i.style.transform = `scaleX(${Math.max(x / 989, x ? .008 : 0)})`; f.v.textContent = Math.round(x) + ' ms'; } if (d < 989) raf = requestAnimationFrame(c); else b.disabled = false; }; raf = requestAnimationFrame(c); }
  sitio.replaceChildren(el('h3', {}, t('Reservar una cita, a velocidad real', 'Booking an appointment, in real time')), el('p', { style: 'margin:.35rem 0 .9rem' }, t('Bajamos una cadena de reserva de unos 989 ms a unos 3 ms. En una llamada, un segundo de silencio se nota.', 'We cut a booking chain from about 989 ms to about 3 ms. On a phone call, one second of silence is noticeable.')), el('div', { class: 'carrera' }, A.e, B.e), el('div', { class: 'fila', style: 'margin-top:.9rem' }, b));
  const o = new IntersectionObserver(e => { if (e[0].isIntersecting) { o.disconnect(); if (quieto()) { A.i.style.transform = 'none'; B.i.style.transform = 'scaleX(.008)'; A.v.textContent = '989 ms'; B.v.textContent = '3 ms'; } else setTimeout(corre, 500); } }, { threshold: 1 }); o.observe(b);
}

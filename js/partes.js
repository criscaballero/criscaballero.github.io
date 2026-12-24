// Pone en marcha lo interactivo de un trozo de página: vídeos, copiar, demos, juegos y el formulario.
import { t, $, $$, el, lang } from './comun.js';

const ruta = l => l === 'en' ? '/en/' : '/';
// el formulario se envía de forma normal y vuelve a la página
export function enviar(e) {
  const f = e.target, v = n => (f.elements[n]?.value || '').trim(), st = $('.estado', f), di = (x, ok) => { st.textContent = x; st.className = 'estado ' + (ok ? 'bien' : 'mal'); };
  if (v('_honey')) return e.preventDefault();
  if (!v('mensaje')) { e.preventDefault(); di(t('Escribe un mensaje antes de enviarlo.', 'Write a message before sending it.')); return f.elements.mensaje.focus(); }
  if (v('email') && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v('email'))) { e.preventDefault(); di(t('Revisa tu correo: parece que le falta algo.', 'Check your email address: something seems to be missing.')); return f.elements.email.focus(); }
  const oculto = { _subject: 'Web · ' + (v('asunto') || t('Nuevo mensaje', 'New message')), _template: 'table', _captcha: 'false', _next: location.origin + ruta(lang()) + '?enviado=1#post', idioma: lang() };
  for (const n in oculto) { let i = f.elements[n]; if (!i) f.append(i = el('input', { type: 'hidden', name: n })); i.value = oculto[n]; } di(t('Enviando…', 'Sending…'), true);
}
export const monta = async d => { const s = $('.aqui', d) || d; if (d.dataset.demo === 'encaje') (await import('./encaje.js')).encaje(d); else if (d.dataset.demo) (await import('./demos.js'))[d.dataset.demo](s); else (await import({ carrera: './carrera.js', subasta: './empresas.js', llamada: './empresas.js', grafo: './empresas.js' }[d.dataset.juego] || './juegos.js'))[d.dataset.juego](s); };
export function botones(r) {
  $$('.video[data-video] button', r).forEach(b => b.onclick = () => { const v = b.parentElement; v.replaceChildren(el('iframe', { src: `https://www.youtube-nocookie.com/embed/${v.dataset.video}?autoplay=1&rel=0`, title: v.dataset.titulo, allow: 'autoplay; encrypted-media; picture-in-picture; fullscreen', allowfullscreen: true })); });
  $$('[data-abre]', r).forEach(d => $('button', d).onclick = async () => { const c = el('div', { 'data-juego': d.dataset.abre }); d.replaceWith(c); await monta(c); $('.boton', c)?.focus({ preventScroll: true }); });
  $$('[data-copiar]', r).forEach(b => b.onclick = async () => { const o = b.textContent; try { await navigator.clipboard.writeText(b.dataset.copiar); b.textContent = t('Copiado', 'Copied'); } catch { const q = document.createRange(); q.selectNodeContents(b.previousElementSibling); getSelection().removeAllRanges(); getSelection().addRange(q); b.textContent = t('Seleccionado', 'Selected'); } setTimeout(() => b.textContent = o, 1800); });
  $$('form.carta', r).forEach(f => { f.onsubmit = enviar; f.noValidate = true; });
}
// para las copias que se abren dentro del paseo: los enlaces a otra sección salen a la página
export function activa(r, salir) { botones(r); $$('[data-demo],[data-juego]', r).forEach(monta); $$('a[href^="#"]', r).forEach(a => a.onclick = e => { e.preventDefault(); salir(a.hash.slice(1)); }); }

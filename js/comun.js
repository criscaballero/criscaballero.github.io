// Utilidades compartidas
export const lang = () => document.documentElement.lang === 'en' ? 'en' : 'es';
export const t = (es, en) => lang() === 'en' ? en : es;
export const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
export const lee = (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch { return d; } };
export const guarda = (k, v) => { try { localStorage.setItem(k, v); } catch { /* sin almacenamiento */ } };
export const quieto = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
export const num = (v, d = 0) => new Intl.NumberFormat(lang() === 'en' ? 'en-GB' : 'es-ES', { minimumFractionDigits: d, maximumFractionDigits: d }).format(v);
export function el(tag, at = {}, ...hijos) {
  const e = document.createElement(tag);
  for (const k in at) { if (k.startsWith('on')) e.addEventListener(k.slice(2), at[k]); else if (k === 'html') e.innerHTML = at[k]; else if (at[k] !== false && at[k] != null) e.setAttribute(k, at[k] === true ? '' : at[k]); }
  e.append(...hijos.flat().filter(h => h != null && h !== false)); return e;
}
// lienzo nítido que se redibuja al cambiar de tamaño, de tema o de idioma
export function lienzo(alto, pinta) {
  const c = el('canvas', { class: 'lienzo2' }), g = c.getContext('2d'); let W = 0, H = 0;
  const redibuja = () => { if (!W) return; g.setTransform(c.width / W, 0, 0, c.width / W, 0, 0); g.clearRect(0, 0, W, H); pinta(g, W, H); };
  const mide = () => { const w = c.clientWidth; if (!w) return; W = w; H = typeof alto === 'function' ? alto(w) : alto; const d = Math.min(devicePixelRatio || 1, 2); c.style.height = H + 'px'; c.width = Math.round(W * d); c.height = Math.round(H * d); redibuja(); };
  new ResizeObserver(mide).observe(c); new MutationObserver(() => setTimeout(redibuja, 60)).observe(document.documentElement, { attributes: true, attributeFilter: ['data-hora'] });
  return { c, redibuja, get W() { return W; }, get H() { return H; } };
}
export const color = n => getComputedStyle(document.documentElement).getPropertyValue('--' + n).trim();

"""Genera index.html (español) y en/index.html (inglés) a partir de pagina.html.
En la plantilla, [[texto||text]] separa los dos idiomas.
Uso: python3 tools/web/generar.py"""
import re, pathlib, datetime
raiz = pathlib.Path(__file__).resolve().parents[2]; t = (raiz / 'tools/web/pagina.html').read_text('utf8')
par = re.compile(r'\[\[((?:(?!\]\]).)*?)\|\|((?:(?!\]\]).)*?)\]\]', re.S)

for i, sal in ((1, 'index.html'), (2, 'en/index.html')):
    h = par.sub(lambda m: m[i], t); assert '[[' not in h, 'par sin cerrar'
    p = raiz / sal; p.parent.mkdir(exist_ok=True); p.write_text(h, 'utf8'); print(sal, len(h))
hoy = datetime.date.today().isoformat(); alt = ''.join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="https://criscaballero.github.io/{u}"/>' for l, u in (('es', ''), ('en', 'en/'), ('x-default', '')))
(raiz / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">' + ''.join(f'\n  <url>\n    <loc>https://criscaballero.github.io/{u}</loc>{alt}\n    <lastmod>{hoy}</lastmod>\n  </url>' for u in ('', 'en/')) + '\n</urlset>\n', 'utf8')

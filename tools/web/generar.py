"""Genera index.html (español) y en/index.html (inglés) a partir de pagina.html, y la versión sencilla (el diseño de la web anterior) en cv/ y en/cv/ a partir de anterior.html.
En las plantillas, [[texto||text]] separa los dos idiomas.
Uso: python3 tools/web/generar.py"""
import re, pathlib, datetime
raiz = pathlib.Path(__file__).resolve().parents[2]; T = {n: (raiz / f'tools/web/{n}.html').read_text('utf8') for n in ('pagina', 'anterior')}
par = re.compile(r'\[\[((?:(?!\]\]).)*?)\|\|((?:(?!\]\]).)*?)\]\]', re.S)

for i, sal in ((1, 'index.html'), (2, 'en/index.html')):
    for s, n in ((sal, 'pagina'), (sal.replace('index', 'cv/index'), 'anterior')):
        x = par.sub(lambda m: m[i], T[n]); assert '[[' not in x, 'par sin cerrar'; p = raiz / s; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(x, 'utf8'); print(s, len(x))
hoy = datetime.date.today().isoformat(); B = 'https://criscaballero.github.io/'
def entradas(es, en): alt = ''.join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{B}{u}"/>' for l, u in (('es', es), ('en', en), ('x-default', es))); return ''.join(f'\n  <url>\n    <loc>{B}{u}</loc>{alt}\n    <lastmod>{hoy}</lastmod>\n  </url>' for u in (es, en))
(raiz / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">' + entradas('', 'en/') + entradas('cv/', 'en/cv/') + '\n</urlset>\n', 'utf8')

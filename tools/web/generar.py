"""Genera index.html (español) y en/index.html (inglés) a partir de pagina.html, y con el mismo texto la versión sencilla en cv/ y en/cv/.
En la plantilla, [[texto||text]] separa los dos idiomas. Lo que va en <!--cv ... --> solo sale en la versión sencilla.
Uso: python3 tools/web/generar.py"""
import re, pathlib, datetime
from sencilla import sencilla
raiz = pathlib.Path(__file__).resolve().parents[2]; t = (raiz / 'tools/web/pagina.html').read_text('utf8')
par = re.compile(r'\[\[((?:(?!\]\]).)*?)\|\|((?:(?!\]\]).)*?)\]\]', re.S)

for i, sal in ((1, 'index.html'), (2, 'en/index.html')):
    h = par.sub(lambda m: m[i], t); assert '[[' not in h, 'par sin cerrar'
    web = re.sub(r'\n *<!--cv .*?-->', '', h, flags=re.S); cv = sencilla(re.sub(r'<!--cv (.*?)-->', r'\1', h, flags=re.S), i == 2)
    for s, x in ((sal, web), (sal.replace('index', 'cv/index'), cv)): p = raiz / s; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(x, 'utf8'); print(s, len(x))
hoy = datetime.date.today().isoformat(); B = 'https://criscaballero.github.io/'
def entradas(es, en): alt = ''.join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{B}{u}"/>' for l, u in (('es', es), ('en', en), ('x-default', es))); return ''.join(f'\n  <url>\n    <loc>{B}{u}</loc>{alt}\n    <lastmod>{hoy}</lastmod>\n  </url>' for u in (es, en))
(raiz / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">' + entradas('', 'en/') + entradas('cv/', 'en/cv/') + '\n</urlset>\n', 'utf8')

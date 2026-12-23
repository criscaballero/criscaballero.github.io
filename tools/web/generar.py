"""Genera index.html (español) y en/index.html (inglés) a partir de pagina.html.
En la plantilla, [[texto||text]] separa los dos idiomas. <!--codigo:clave--> pone los fragmentos de codigo.json, coloreados.
Uso: python3 tools/web/generar.py"""
import re, pathlib, datetime, json, html
raiz = pathlib.Path(__file__).resolve().parents[2]; t = (raiz / 'tools/web/pagina.html').read_text('utf8')
par = re.compile(r'\[\[((?:(?!\]\]).)*?)\|\|((?:(?!\]\]).)*?)\]\]', re.S)

# ---------- fragmentos de código ----------
COD = json.loads((raiz / 'tools/web/codigo.json').read_text('utf8'))
CLAVES = 'and|as|async|await|break|class|continue|def|elif|else|except|False|finally|for|from|if|import|in|is|lambda|None|not|or|raise|return|self|True|try|while|with|yield'
PIEZA = re.compile(r'(?P<s>[rbf]?""".*?"""|[rbf]?"[^"\n]*"|[rbf]?\'[^\'\n]*\')|(?P<c>#[^\n]*)|(?<=def )(?P<f>\w+)|\b(?P<k>' + CLAVES + r')\b|\b(?P<n>\d[\d_.]*)\b', re.S)
def pinta(x):
    s, p = '', 0
    for m in PIEZA.finditer(x): s += html.escape(x[p:m.start()], False) + f'<i class="{m.lastgroup}">{html.escape(m[0], False)}</i>'; p = m.end()
    return s + html.escape(x[p:], False)
def codigo(k, i):
    c = COD[k]; s = ''
    for n, a in enumerate(c['archivos']):
        x = (raiz / 'tools/web/codigo' / a['texto']).read_text('utf8').rstrip('\n'); l0, l1 = a['lineas']; assert len(x.split('\n')) == l1 - l0 + 1, a['texto']
        s += f'<details name="codigo-{k}"><summary><b>{a["ruta"].split("/")[-1]}</b><span>{a["que"][i]}</span></summary><pre tabindex="0" role="group" aria-label="{a["ruta"]}"><code translate="no" lang="en">{pinta(x)}</code></pre>'
        if not c.get("privado"): s += f'<p><a href="https://github.com/{c["repo"]}/blob/{c["commit"]}/{a["ruta"]}#L{l0}-L{l1}" target="_blank" rel="noopener">{("Archivo completo en GitHub", "Full file on GitHub")[i]}</a></p>'
        s += '</details>'
    return f'<div class="codigo">{s}</div>'

for i, sal in ((1, 'index.html'), (2, 'en/index.html')):
    h = par.sub(lambda m: m[i], t); assert '[[' not in h, 'par sin cerrar'
    h = re.sub(r'<!--codigo:(\w+)-->', lambda m: codigo(m[1], i - 1), h)
    p = raiz / sal; p.parent.mkdir(exist_ok=True); p.write_text(h, 'utf8'); print(sal, len(h))
hoy = datetime.date.today().isoformat(); alt = ''.join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="https://criscaballero.github.io/{u}"/>' for l, u in (('es', ''), ('en', 'en/'), ('x-default', '')))
(raiz / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">' + ''.join(f'\n  <url>\n    <loc>https://criscaballero.github.io/{u}</loc>{alt}\n    <lastmod>{hoy}</lastmod>\n  </url>' for u in ('', 'en/')) + '\n</urlset>\n', 'utf8')

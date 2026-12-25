"""Graba la voz de la llamada de Prosper AI (assets/voz/) con las frases de js/empresas.js, para no depender del lector del navegador.
Usa Kokoro, un modelo de voz abierto (Apache 2.0): pip install kokoro-onnx soundfile, y ffmpeg.
Uso: python3 tools/web/voz.py kokoro-v1.0.onnx voices-v1.0.bin"""
import re, sys, pathlib, subprocess, tempfile, soundfile
from kokoro_onnx import Kokoro
raiz = pathlib.Path(__file__).resolve().parents[2]; sale = raiz / 'assets/voz'; sale.mkdir(exist_ok=True); k = Kokoro(sys.argv[1], sys.argv[2])
VOZ = {'es': ('ef_dora', 'es', .94), 'en': ('bf_emma', 'en-gb', .96)}
# las horas, dichas como las diría una persona
DICHO = {'es': {'a las 10:00': 'a las diez de la mañana', 'a las 17:30': 'a las cinco y media de la tarde'}, 'en': {'at 10:00': 'at ten in the morning', 'at 17:30': 'at half past five in the afternoon'}}
frases = re.findall(r"^    (\w+): \{ a: t\('(.+?)', '(.+?)'\), h:", (raiz / 'js/empresas.js').read_text('utf8'), re.M); assert len(frases) == 8, len(frases)
for n, es, en in frases:
    for l, s in (('es', es), ('en', en)):
        for a, b in DICHO[l].items(): s = s.replace(a, b)
        v, lengua, vel = VOZ[l]; x, hz = k.create(s, voice=v, speed=vel, lang=lengua)
        with tempfile.NamedTemporaryFile(suffix='.wav') as f:
            soundfile.write(f.name, x, hz); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f.name, '-af', 'loudnorm=I=-18:TP=-2', '-ar', '44100', '-ac', '1', '-b:a', '64k', str(sale / f'{l}-{n}.mp3')], check=True)
        print(l, n, round(len(x) / hz, 1), 's', s)

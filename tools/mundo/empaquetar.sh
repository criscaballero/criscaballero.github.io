#!/bin/bash
# Comprime el modelo y las texturas y los deja en assets/. Uso: ./empaquetar.sh <trabajo> <node_modules>
set -e
T=$1; NM=$2; A="$(cd "$(dirname "$0")/../.." && pwd)/assets/mundo"; mkdir -p "$A"
# las salas: modelo, mapa y su luz. "salas" como tercer argumento empaqueta solo esto
q() { ffmpeg -v error -y -i "$1" ${4:+-vf scale=$4:$4:flags=lanczos} -c:v libwebp -quality "$3" -compression_level 6 "$2"; }
mkdir -p "$A/salas"; for f in "$T"/salas/*.png; do k=$(basename "$f" .png); "$NM/.bin/gltfpack" -i "$T/salas/$k.glb" -o "$A/salas/$k.glb" -cc -kn -km -vp 14 -vn 8 -vc 8 -vtf -kv; cp "$T/salas/$k.json" "$A/salas/"; q "$f" "$A/salas/$k.webp" 86; done
[ "$3" = salas ] && exit 0
"$NM/.bin/gltfpack" -i "$T/mundo.glb" -o "$A/mundo.glb" -cc -kn -km -vp 16 -vn 8 -vc 8 -vtf -kv
cp "$T/alturas.png" "$T/costa.png" "$T/paso.png" "$T/mundo.json" "$A/"
for n in ladrillo ladrillo_claro hormigon estuco asfalto acera plaza cesped tierra arena grava teja madera chapa piedra; do q "$T/tex/$n.png" "$A/$n.webp" 80; [ -f "$T/tex/${n}_n.png" ] && [ $n != ladrillo_claro ] && q "$T/tex/${n}_n.png" "$A/${n}_n.webp" 78 256; done
q "$T/tex/hojas.png" "$A/hojas.webp" 82 768; q "$T/tex/agua_n.png" "$A/agua_n.webp" 88; q "$T/tex/macro.png" "$A/macro.webp" 80 256
for h in dia atardecer noche; do for a in suelo edif; do [ -f "$T/luz_${a}_$h.png" ] && q "$T/luz_${a}_$h.png" "$A/luz_${a}_$h.webp" 84 && q "$T/luz_${a}_$h.png" "$A/luz_${a}_${h}_m.webp" 80 1024; done; done
du -ch "$A"/* | tail -1

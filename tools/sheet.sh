#!/bin/bash
# tools/sheet.sh name cols cellW cellH url...   renders each fight-lab query in parallel and tiles them
S="${SHOTS:-shots}"; mkdir -p "$S"; N=$1; C=$2; CW=$3; CH=$4; shift 4; A=(); i=0; for q in "$@"; do A+=("$S/$N$i.jpg" "http://localhost:5188/fight-lab.html?shot&$q"); i=$((i+1)); done
W=${W:-1280} H=${H:-720} node tools/shot.mjs "${A[@]}" 2>&1 | cut -c1-420
python - "$S" "$N" "$i" "$C" "$CW" "$CH" <<'P'
import sys; from PIL import Image
S,N,n,C,w,h=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:]); o=Image.new('RGB',(C*w,-(-n//C)*h))
for i in range(n): o.paste(Image.open(f'{S}/{N}{i}.jpg').resize((w,h)),((i%C)*w,(i//C)*h))
o.save(f'{S}/{N}.jpg',quality=86)
P

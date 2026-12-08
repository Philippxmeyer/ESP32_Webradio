#!/usr/bin/env python3
"""Create the final Rev B review sheet and update the distributable archive."""
from pathlib import Path
import zipfile,json,hashlib,shutil
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'preview'
# Correctly report the short SMD ground neck retained by FreeRouting.
p=ROOT/'README.txt';s=p.read_text().replace('+5V/GND-Bahnen 0.90 mm;', '+5V 0.90 mm, GND 0.675..0.90 mm plus planes;');p.write_text(s)
p=ROOT/'tools/package_board.py';s=p.read_text().replace('+5V/GND-Bahnen 0.90 mm;', '+5V 0.90 mm, GND 0.675..0.90 mm plus planes;');p.write_text(s)
# Preserve the previous public preview path as an alias of the new Mini variant.
shutil.copy2(OUT/'assembly-mini.png',OUT/'assembly.png')
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';large=ImageFont.truetype(font,34);small=ImageFont.truetype(font,22);label=ImageFont.truetype(font,25)
canvas=Image.new('RGB',(1800,1590),'#e9edf2');draw=ImageDraw.Draw(canvas)
draw.text((32,14),'Webradio | Revision B | 60 x 54 mm',font=large,fill='#142537')
panels=[('assembly-devkit.png','ESP32-S3: 44-polige TH-Aufnahme'),('assembly-mini.png','ESP32-S3 Mini: 18 aeussere SMD-Pads'),('assembly-bottom.png','Unterseite: XH-4 / XH-5 mit Orientierung'),('pcb-top.png','Gemeinsame Aufnahme ohne ESP32-Modul')]
for i,(file,title) in enumerate(panels):
 x=(i%2)*900;y=64+(i//2)*742
 draw.text((x+22,y+8),title,font=label,fill='#142537')
 img=Image.open(OUT/file).convert('RGB');img=ImageOps.contain(img,(880,684),Image.Resampling.LANCZOS)
 canvas.paste(img,(x+(900-img.width)//2,y+50+(684-img.height)//2))
draw.text((28,1552),'KiCad-Render; vereinfachte ESP32-Modelle. Jeweils nur einen ESP32 bestuecken.',font=small,fill='#34465a')
canvas.save(OUT/'rev-b-overview.png')
# Write a source manifest and verify the actual delivered PCB and pictures.
manifest={}
for name in ['Webradio-S3.kicad_pcb','Webradio-S3.kicad_sch','DRC.json','ERC.json','preview/assembly-mini.png','preview/assembly-devkit.png','preview/assembly-bottom.png','preview/rev-b-overview.png','fabrication/Webradio-S3-B_Silkscreen.gbo']:
 p=ROOT/name;assert p.is_file() and p.stat().st_size>0;manifest[name]=hashlib.sha256(p.read_bytes()).hexdigest()
(ROOT/'delivery-manifest.json').write_text(json.dumps({'revision':'B','sha256':manifest},indent=2)+'\n')
stale={'preview/assembly.kicad_pcb','preview/assembly.kicad_pro','preview/assembly-render.log','routing/rev-b-placed-drc.json'}
archive=ROOT/'Webradio-S3-KiCad.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(ROOT.rglob('*')):
  if not p.is_file() or p==archive:continue
  rel=p.relative_to(ROOT).as_posix()
  if rel in stale or rel.endswith('-amazon.html') or p.name.startswith('core') or p.suffix in ['.lck','.pyc','.kicad_prl'] or '__pycache__' in p.parts:continue
  z.write(p,Path('Webradio-S3')/p.relative_to(ROOT))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for name in manifest:assert z.read('Webradio-S3/'+name)==(ROOT/name).read_bytes()
print('Rev B archive verified:',archive,archive.stat().st_size,'bytes',flush=True)

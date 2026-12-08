#!/usr/bin/env python3
"""Native KiCad exports; simple VRML assembly envelopes, not production STEP models."""
from pathlib import Path
import pcbnew as k
import subprocess, ctypes as C, re, json, math, zipfile
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]; NAME='Webradio-S3'; OUT=ROOT/'preview';MODELS=ROOT/'models';MODELS.mkdir(exist_ok=True)
def run(cmd,log):
 print('Running',cmd[1:3],flush=True)
 with (OUT/log).open('w') as f:subprocess.run(list(map(str,cmd)),cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
b=k.LoadBoard(str(ROOT/f'{NAME}.kicad_pcb'))
# Export a routing view without copper pours to expose both routed layers.
for zone in list(b.Zones()):
 if not zone.GetIsRuleArea():b.Remove(zone)
k.SaveBoard(str(OUT/'routing-view.kicad_pcb'),b)
run(['kicad-cli','pcb','export','svg','--layers','F.Cu,B.Cu,F.Silkscreen,Edge.Cuts','--mode-single','--page-size-mode','2','--exclude-drawing-sheet','-o',OUT/'routing.svg',OUT/'routing-view.kicad_pcb'],'svg-export.log')
svg=(OUT/'routing.svg').read_text()
svg=re.sub(r'width="[^"]+" height="[^"]+" viewBox="[^"]+"', 'width="70mm" height="57mm" viewBox="-1 -1 70 57"',svg,count=1)
svg=svg.replace('<desc>','<rect width="100%" height="100%" fill="#121e2c"/><desc>',1)
# Restore readable white silkscreen in the plot while keeping native copper colors.
svg=svg.replace('#C2C2C2','#E7EEF4')
(OUT/'routing.svg').write_text(svg)
# Simplified physical assembly models, coordinates in mm; VRML units are 0.1 inch.
black=(.035,.04,.05);green=(.025,.18,.13);gold=(.72,.55,.18);silver=(.58,.62,.65);blue=(.03,.22,.38)
def box(x,y,z,dx,dy,dz,color):
 a=[v/2.54 for v in (x,-y,z,dx,dy,dz)];return f'Transform {{ translation {a[0]} {a[1]} {a[2]} children [ Shape {{ appearance Appearance {{ material Material {{ diffuseColor {color[0]} {color[1]} {color[2]} }} }} geometry Box {{ size {a[3]} {a[4]} {a[5]} }} }} ] }}\n'
def cyl(x,y,z,r,h,color):
 n=48;pts=[]
 for height in [-h/2,h/2]:
  for i in range(n):
   angle=2*math.pi*i/n;pts.append(f"{(x+r*math.cos(angle))/2.54} {(-y+r*math.sin(angle))/2.54} {(z+height)/2.54}")
 faces=[f"{i} {(i+1)%n} {(i+1)%n+n} {i+n} -1" for i in range(n)]
 faces+=[' '.join(str(i+n) for i in range(n))+' -1',' '.join(str(i) for i in reversed(range(n)))+' -1']
 return 'Shape { appearance Appearance { material Material { diffuseColor '+ ' '.join(map(str,color))+' } } geometry IndexedFaceSet { solid TRUE coord Coordinate { point [ '+ ', '.join(pts)+' ] } coordIndex [ '+ ', '.join(faces)+' ] } }\n'
def save(name,s):
 (MODELS/name).write_text('#VRML V2.0 utf8\n# Simplified assembly envelope; generated for Webradio S3.\n'+s)
s=''
for y in [0,15.24]:
 s+=box(10.16,y,4.2,22.86,2.54,8.4,black)
 for i in range(9):s+=box(i*2.54,y,-.7,.6,.6,2,gold)
s+=box(10.16,7.62,9.1,23.5,18,1.2,black)
s+=box(.2,7.62,11.4,6.6,8.6,3.4,silver)
s+=box(11.8,7.6,10.3,8.5,8.5,1.2,(.18,.2,.22))
s+=box(20.3,7.62,10.2,1.6,6.5,1.1,(.74,.44,.47))
for i in range(9):
 for y in [0,15.24]:s+=box(i*2.54,y,9.75,1.5,2,.1,gold)
for y in [3,12.3]:s+=box(6.7,y,10.1,1.7,2.6,.9,silver)
save('S3-SuperMini.wrl',s)
s=box(0,7.62,4.2,2.54,17.78,8.4,black)+box(6.985,7.62,9.1,19.05,17.78,1.2,blue)
s+=box(5.08,7.62,10.2,3,3,1,black)+box(13.2,7.62,13,6.5,7,6,(.09,.34,.19))
for y in [5.87,9.37]:s+=cyl(13.2,y,16.2,1.3,.35,silver)
for i in range(7):s+=box(0,i*2.54,9.75,1.6,1.6,.1,gold)
save('MAX98357A.wrl',s)
for count in [4,5]:
 s=box(0,(count-1)*1.27,1.25,2.54,count*2.54,2.5,black)
 for i in range(count):s+=box(0,i*2.54,2.9,.65,.65,9,gold)
 save(f'Header-{count}.wrl',s)
s=box(2.54,0,4.9,10.16,8.5,9.8,(.08,.35,.23))
for x in [0,5.08]:s+=cyl(x,0,9.95,1.4,.4,silver)+box(x,0,-.8,1,1,3,silver)
save('Power-terminal.wrl',s)
s=cyl(1.75,0,6.2,4,11,(.08,.1,.13))+cyl(1.75,0,11.8,3.8,.15,silver)
for x in [0,3.5]:s+=box(x,0,-.5,.6,.6,2,silver)
save('Bulk-capacitor.wrl',s)
s=box(0,0,.7,2,1.25,1.4,(.5,.34,.18))
for x in [-.8,.8]:s+=box(x,0,.7,.4,1.3,1.45,silver)
save('0805.wrl',s)
# Assemble and render each mutually exclusive ESP32 population separately.
for variant in ['mini','devkit']:
 subprocess.run(['python3','-B',str(ROOT/'tools'/'attach_models.py'),variant],check=True)
 run(['kicad-cli','pcb','render','--width','1800','--height','1400','--quality','high','--background','opaque','--rotate','335,0,340','--zoom','0.8','--output',OUT/f'assembly-{variant}.png',OUT/f'assembly-{variant}.kicad_pcb'],f'assembly-{variant}-render.log')
run(['kicad-cli','pcb','render','--width','1800','--height','1400','--quality','high','--background','opaque','--side','bottom','--rotate','25,0,20','--zoom','0.8','--output',OUT/'assembly-bottom.png',OUT/'assembly-mini.kicad_pcb'],'assembly-bottom-render.log')
# Native bare-board views display the actual plated holes, silkscreen and copper fills.
for side in ['top','bottom']:
 run(['kicad-cli','pcb','render','--width','1600','--height','1100','--quality','basic','--background','opaque','--side',side,'--output',OUT/f'pcb-{side}.png',ROOT/f'{NAME}.kicad_pcb'],f'pcb-{side}-render.log')
print('Finished native KiCad previews',flush=True)

rsvg=C.CDLL('librsvg-2.so.2');cairo=C.CDLL('libcairo.so.2');gobj=C.CDLL('libgobject-2.0.so.0')
rsvg.rsvg_handle_new_from_data.argtypes=[C.c_char_p,C.c_size_t,C.c_void_p];rsvg.rsvg_handle_new_from_data.restype=C.c_void_p
cairo.cairo_image_surface_create.argtypes=[C.c_int,C.c_int,C.c_int];cairo.cairo_image_surface_create.restype=C.c_void_p
cairo.cairo_create.argtypes=[C.c_void_p];cairo.cairo_create.restype=C.c_void_p
class Rect(C.Structure):_fields_=[('x',C.c_double),('y',C.c_double),('width',C.c_double),('height',C.c_double)]
rsvg.rsvg_handle_render_document.argtypes=[C.c_void_p,C.c_void_p,C.POINTER(Rect),C.c_void_p];rsvg.rsvg_handle_render_document.restype=C.c_bool
cairo.cairo_surface_write_to_png.argtypes=[C.c_void_p,C.c_char_p]
cairo.cairo_destroy.argtypes=[C.c_void_p];cairo.cairo_surface_destroy.argtypes=[C.c_void_p];gobj.g_object_unref.argtypes=[C.c_void_p]
data=svg.encode();h=rsvg.rsvg_handle_new_from_data(data,len(data),None);surf=cairo.cairo_image_surface_create(0,1800,1200);ctx=cairo.cairo_create(surf)
assert rsvg.rsvg_handle_render_document(h,ctx,C.byref(Rect(20,20,1760,1160)),None)
cairo.cairo_surface_write_to_png(surf,str(OUT/'routing.png').encode());cairo.cairo_destroy(ctx);cairo.cairo_surface_destroy(surf);gobj.g_object_unref(h)

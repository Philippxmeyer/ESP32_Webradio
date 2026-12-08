#!/home/pi/cad-env/bin/python
"""CadQuery 2.8 assembly envelopes for Rev B. All dimensions in mm.
Origin and XY match U1 (100,108) on the carrier; +Z is above the carrier.
TH: 2x22/2.54 mm, 22.86 mm row spacing, 8.4 mm female sockets.
SMD: 23.50x18.00 mm S3-Zero at (0,2.43), 0.1 mm solder stand-off.
Sources: references/ESP32-S3-DevKitC.kicad_mod and waveshare-s3-zero-2d.jpg.
Models are simplified placement aids; not manufacturer geometry or printable parts.
"""
from pathlib import Path
import cadquery as cq,json
assert cq.__version__=='2.8.0'
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'models'
black=(.035,.04,.05);green=(.025,.18,.13);gold=(.72,.55,.18);silver=(.58,.62,.65);blue=(.03,.22,.38)
def box(x,y,z,dx,dy,dz):return cq.Workplane('XY').box(dx,dy,dz).translate((x,y,z)).val()
def export(name,parts):
 compound=cq.Compound.makeCompound([p for p,c in parts]);assert compound.isValid()
 for suffix in ['step','stl']:
  path=OUT/(name+'.'+suffix);cq.exporters.export(compound,str(path));assert path.is_file() and path.stat().st_size>0
 restored=cq.importers.importStep(str(OUT/(name+'.step'))).val();assert restored.isValid()
 expected=compound.BoundingBox();actual=restored.BoundingBox()
 assert max(abs(getattr(expected,k)-getattr(actual,k)) for k in ['xmin','xmax','ymin','ymax','zmin','zmax'])<1e-5
 assert abs(restored.Volume()-compound.Volume())<max(1e-5,compound.Volume()*1e-7)
 wrl=['#VRML V2.0 utf8','# Simplified CadQuery 2.8 assembly envelope; 0.1 inch VRML units.']
 for shape,color in parts:
  vertices,faces=shape.tessellate(.12,.2)
  coords=', '.join(f'{v.x/2.54:g} {-v.y/2.54:g} {v.z/2.54:g}' for v in vertices)
  indices=', '.join(f'{a} {c} {b} -1' for a,b,c in faces)
  wrl.append('Shape { appearance Appearance { material Material { diffuseColor '+ ' '.join(map(str,color))+' } } geometry IndexedFaceSet { solid TRUE coord Coordinate { point [ '+coords+' ] } coordIndex [ '+indices+' ] } }')
 (OUT/(name+'.wrl')).write_text('\n'.join(wrl)+'\n')
 return {'name':name,'valid':True,'bounds_mm':{k:getattr(expected,k) for k in ['xmin','xmax','ymin','ymax','zmin','zmax']},'step_roundtrip':'passed'}
parts=[]
for y in [0,22.86]:
 parts.append((box(29.83,y,4.2,55.88,2.54,8.4),black))
 for i in range(22):parts.append((box(3.16+i*2.54,y,-.6,.6,.6,2),gold))
parts.append((box(25.85,11.43,9.1,63.8,25.36,1.2),green))
for y in [6,17]:parts.append((box(-3,y,11.4,6.6,7.3,3.4),silver))
parts.append((box(40,11.43,11.5,19,17.8,3.6),silver))
parts.append((box(53.5,11.43,10.05,7,17.8,.7),black))
for x in [51,52.4,53.8,55.2]:parts.append((box(x,11.43,10.45,.5,14,.1),gold))
reports=[export('S3-DevKitC-TH',parts)]
parts=[(box(11.75,11.43,.7,23.5,18,1.2),blue),(box(2.5,11.43,2.9,7,8.6,3.4),silver)]
chip=box(14,11.43,1.9,8,8,1.2).rotate((14,11.43,0),(14,11.43,1),45)
parts.extend([(chip,black),(box(22.15,11.43,1.9,1.8,7.2,1.2),(.74,.44,.47))])
for y in [2.65,20.21]:
 for i in range(9):parts.append((box(1.59+i*2.54,y,1.35,1.7,2.4,.1),gold))
reports.append(export('S3-Zero-SMD',parts))
(OUT/'module-model-validation.json').write_text(json.dumps(reports,indent=2)+'\n')
print(json.dumps(reports),flush=True)

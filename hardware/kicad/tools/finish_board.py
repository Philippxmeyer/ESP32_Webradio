#!/usr/bin/env python3
"""Run FreeRouting, import the SES, refill ground, validate and export actual KiCad renders."""
from pathlib import Path
import pcbnew as k
import subprocess, json, re, sys, os
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]; NAME='Webradio-S3'
V=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def run(cmd,log=None):
 print('Running:', ' '.join(map(str,cmd)),flush=True)
 if log:
  with (ROOT/log).open('w') as f:subprocess.run(list(map(str,cmd)),cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
 else:subprocess.run(list(map(str,cmd)),cwd=ROOT,check=True)
if '--route' in sys.argv:
 run(['freerouting','-de',ROOT/'routing'/f'{NAME}.dsn','-do',ROOT/'routing'/f'{NAME}.ses','--router.autorouter.max_passes=30','--router.max_threads=2'],'routing/freerouting.log')
b=k.LoadBoard(str(ROOT/'routing'/f'{NAME}-placed.kicad_pcb'))
assert k.ImportSpecctraSES(b,str(ROOT/'routing'/f'{NAME}.ses'))
# Preserve the imported route as evidence, before ground fills.
k.SaveBoard(str(ROOT/'routing'/f'{NAME}-freerouted.kicad_pcb'),b)
# Restore the board's 0.30 mm signal width on short FreeRouting neck-downs.
# KiCad DRC below verifies that the widened segments retain all clearances.
repairs=[]
for track in b.GetTracks():
 if track.GetClass()!='PCB_VIA' and track.GetWidth()<k.FromMM(.25):
  repairs.append({'net':track.GetNetname(),'old_width_mm':k.ToMM(track.GetWidth()),'new_width_mm':.3,'length_mm':k.ToMM(track.GetLength())});track.SetWidth(k.FromMM(.3))
# Keep the widened ENC_DT corner centred in the 0.86 mm corridor.
# Merge the old 0.15 mm neck-down nodes onto its adjoining horizontal segment.
node_repairs=[]
for track in b.GetTracks():
 if track.GetClass()!='PCB_VIA' and track.GetNetname()=='ENC_DT':
  for getter,setter in [(track.GetStart,track.SetStart),(track.GetEnd,track.SetEnd)]:
   pos=getter()
   if abs(k.ToMM(pos.y)-126.5262)<.00001 and 120.9<k.ToMM(pos.x)<121.5:
    node_repairs.append({'net':'ENC_DT','x_mm':k.ToMM(pos.x),'old_y_mm':126.5262,'new_y_mm':126.43});setter(V(k.ToMM(pos.x),126.43))
(ROOT/'routing'/'postprocess.json').write_text(json.dumps({'width_repairs':repairs,'corner_repairs':node_repairs},indent=2)+'\n')
# Match KiCad's local net names and explicit no-connect nets to the schematic.
run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',ROOT/'routing'/f'{NAME}.net.xml',ROOT/f'{NAME}.kicad_sch'])
xml=ET.parse(ROOT/'routing'/f'{NAME}.net.xml').getroot()
fps={f.GetReference():f for f in b.GetFootprints()}
for net in xml.findall('./nets/net'):
 name=net.get('name');base=name.lstrip('/')
 n=b.FindNet(base)
 if n:n.SetNetname(name)
 else:n=k.NETINFO_ITEM(b,name);b.Add(n)
 for node in net.findall('node'):
  ref=node.get('ref');num=node.get('pin')
  if ref in fps:
   for pad in fps[ref].Pads():
    if pad.GetNumber()==num:pad.SetNet(n)
for comp in xml.findall('./components/comp'):
 ref=comp.get('ref')
 if ref in fps:
  path=k.KIID_PATH();path.push_back(k.KIID(comp.findtext('tstamps')));fps[ref].SetPath(path)
# Solid connection on the S3 ground socket avoids an isolated thermal spoke.
for pad in fps['U1'].Pads():
 if pad.GetNumber() in ['22','23','24','44','102']:pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
gnd=b.FindNet('/GND')
for layer in [k.F_Cu,k.B_Cu]:
 z=k.ZONE(b);z.SetLayer(layer);z.SetNet(gnd);z.SetLocalClearance(k.FromMM(.3));z.SetThermalReliefGap(k.FromMM(.3));z.SetThermalReliefSpokeWidth(k.FromMM(.35));z.SetMinThickness(k.FromMM(.25));z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
 poly=z.Outline();poly.NewOutline()
 for x,y in [(101,101),(159,101),(159,153),(101,153)]:poly.Append(k.FromMM(x),k.FromMM(y))
 b.Add(z)
filler=k.ZONE_FILLER(b);filler.Fill(b.Zones())
k.SaveBoard(str(ROOT/f'{NAME}.kicad_pcb'),b)
(ROOT/'preview').mkdir(exist_ok=True)
run(['kicad-cli','pcb','drc','--format','json','--schematic-parity','-o',ROOT/'DRC.json',ROOT/f'{NAME}.kicad_pcb'],'routing/kicad-drc.log')
run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',ROOT/'routing'/f'{NAME}.net.xml',ROOT/f'{NAME}.kicad_sch'])
run(['kicad-cli','sch','export','pdf','-o',ROOT/f'{NAME}-schematic.pdf',ROOT/f'{NAME}.kicad_sch'])
run(['kicad-cli','pcb','export','svg','--layers','F.Cu,B.Cu,F.Silkscreen,Edge.Cuts','--mode-single','--page-size-mode','2','--exclude-drawing-sheet','-o',ROOT/'preview'/'routing.svg',ROOT/f'{NAME}.kicad_pcb'])
report=json.loads((ROOT/'DRC.json').read_text());print('DRC:',{key:len(report.get(key,[])) for key in ['violations','unconnected_items','schematic_parity']},flush=True)
print('Tracks:',len(list(b.GetTracks())), 'vias:',sum(t.GetClass()=='PCB_VIA' for t in b.GetTracks()),flush=True)

if any(report.get(key,[]) for key in ['violations','unconnected_items','schematic_parity']):
 raise RuntimeError('Final KiCad DRC did not pass; inspect DRC.json before fabrication.')

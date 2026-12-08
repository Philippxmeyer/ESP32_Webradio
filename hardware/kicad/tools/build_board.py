#!/usr/bin/env python3
"""Build the Webradio carrier in KiCad 9; deterministic component placement."""
from pathlib import Path
import pcbnew as k
import json, uuid, csv, re
ROOT=Path(__file__).resolve().parents[1]
NAME='Webradio-S3'
LIB=ROOT/'Webradio.pretty'; LIB.mkdir(exist_ok=True)
OUT=ROOT/'routing'; OUT.mkdir(exist_ok=True)
V=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y))
mm=k.FromMM
b=k.BOARD(); b.SetCopperLayerCount(2)
ds=b.GetDesignSettings(); ds.m_MinClearance=mm(.25); ds.m_CopperEdgeClearance=mm(.3); ds.m_TrackMinWidth=mm(.25); ds.m_ViasMinSize=mm(.6); ds.m_HoleClearance=mm(.25)
nc=ds.m_NetSettings.GetDefaultNetclass(); nc.SetClearance(mm(.25)); nc.SetTrackWidth(mm(.3)); nc.SetViaDiameter(mm(.7)); nc.SetViaDrill(mm(.35))
nets={}
for name in ['GND','+5V','+3V3','I2S_BCLK','I2S_LRCLK','I2S_DIN','OLED_SCL','OLED_SDA','ENC_SW','ENC_DT','ENC_CLK']:
 n=k.NETINFO_ITEM(b,name); b.Add(n); nets[name]=n
for cname,width,names in [('Power',.9,['GND','+5V']),('LogicPower',.5,['+3V3'])]:
 n=k.NETCLASS(cname); n.SetClearance(mm(.25));n.SetTrackWidth(mm(width));n.SetViaDiameter(mm(.9));n.SetViaDrill(mm(.45)); ds.m_NetSettings.SetNetclass(cname,n)
 for name in names:ds.m_NetSettings.SetNetclassPatternAssignment(name,cname)
ds.m_NetSettings.RecomputeEffectiveNetclasses()
components=[]
def text(s,x,y,size=.85,layer=k.F_SilkS,angle=0):
 t=k.PCB_TEXT(b); t.SetText(s);t.SetPosition(V(x,y));t.SetTextSize(V(size,size));t.SetTextThickness(mm(.13));t.SetLayer(layer);t.SetMirrored(layer==k.B_SilkS);t.SetTextAngle(k.EDA_ANGLE(angle,k.DEGREES_T));b.Add(t);return t
def line(parent,a,z,layer=k.F_SilkS,width=.12):
 s=k.PCB_SHAPE(parent);s.SetShape(k.SHAPE_T_SEGMENT);s.SetStart(V(*a));s.SetEnd(V(*z));s.SetLayer(layer);s.SetWidth(mm(width));parent.Add(s)
def rect(parent,x1,y1,x2,y2,layer,width=.12):
 for a,z in [((x1,y1),(x2,y1)),((x2,y1),(x2,y2)),((x2,y2),(x1,y2)),((x1,y2),(x1,y1))]:line(parent,a,z,layer,width)
def custom(name,points,body):
 f=k.FOOTPRINT(b);f.SetFPID(k.LIB_ID('Webradio',name));f.SetAttributes(k.FP_THROUGH_HOLE)
 for num,x,y in points:
  p=k.PAD(f);p.SetNumber(str(num));p.SetPosition(V(x,y));p.SetSize(V(1.7,1.7));p.SetDrillSize(V(1,1));p.SetAttribute(k.PAD_ATTRIB_PTH);p.SetShape(k.PAD_SHAPE_RECT if num==1 else k.PAD_SHAPE_CIRCLE);p.SetLayerSet(k.PAD.PTHMask());f.Add(p)
 rect(f,*body,k.F_Fab,.1)
 # The module body overlaps the sockets by design. One courtyard describes the assembly.
 rect(f,body[0]-.5,body[1]-.5,body[2]+.5,body[3]+.5,k.F_CrtYd,.05)
 return f
# Combined alternative footprint: 44-pin DevKitC-1 TH, or S3-Zero outer pads SMD.
# DevKit dimensions/pin numbering follow Espressif's official footprint.
# Native DevKit USB end is rotated to the left; pitch 2.54, row spacing 22.86.
th=[(i+1,56.5-2.54*i,0) for i in range(22)]
th += [(44-i,56.5-2.54*i,22.86) for i in range(22)]
s3=custom('ESP32_S3_DevKitC_TH_or_Zero_SMD',th,(-6.05,-1.25,57.75,24.11))
# Mini local board outline: x 0..23.50, y 2.43..20.43.
# Solder lands extend beyond the castellated edges; there are no Mini drill holes.
for row in [0,1]:
 for i in range(9):
  pad=k.PAD(s3);pad.SetNumber(str(101+i+9*row));pad.SetPosition(V(1.59+2.54*i,20.26 if row==0 else 2.60));pad.SetSize(V(1.7,2.8));pad.SetAttribute(k.PAD_ATTRIB_SMD);pad.SetShape(k.PAD_SHAPE_ROUNDRECT);pad.SetRoundRectRadiusRatio(.12);pad.SetLayerSet(k.PAD.SMDMask());s3.Add(pad)
s3.SetAttributes(0)  # One mixed TH/SMD footprint; alternatives must not be fitted together.
rect(s3,-.25,2.18,23.75,20.68,k.F_Fab,.1)
# Socket outlines stay outside the Mini solder lands.
rect(s3,2,-1.1,57.6,1.1,k.F_SilkS)
rect(s3,2,21.76,57.6,23.96,k.F_SilkS)
# No separate courtyard overlaps: both mutually exclusive modules belong to U1.
# MAX98357A exact JP1 geometry from Adafruit Eagle source: pin1 VIN,2 GND,3 SD,4 GAIN,5 DIN,6 BCLK,7 LRC.
# Socket row vertical, module and speaker terminal to the right.
amp=custom('Adafruit_MAX98357A_Socket',[(i+1,0,2.54*i) for i in range(7)],(-2.54,-1.27,16.51,16.51))
rect(amp,-1.25,-1.2,1.25,16.44,k.F_SilkS)
def add(f,ref,value,x,y,pinmap,desc,rot=0):
 f.SetReference(ref);f.SetValue(value);f.SetPosition(V(x,y));f.SetOrientationDegrees(rot)
 f.Reference().SetVisible(False);f.Value().SetVisible(False)
 for p in f.Pads():
  if p.GetNumber() in pinmap and pinmap[p.GetNumber()]:p.SetNet(nets[pinmap[p.GetNumber()]])
 b.Add(f);components.append({'ref':ref,'value':value,'footprint':f.GetFPID().GetUniStringLibId(),'pins':pinmap,'description':desc,'x':x,'y':y,'rotation':rot});return f
def stock(lib,name,*args,**kwargs):
 f=k.FootprintLoad('/usr/share/kicad/footprints/'+lib+'.pretty',name)
 if not f:raise RuntimeError(name)
 f.SetFPID(k.LIB_ID(lib,name))
 return add(f,*args,**kwargs)
th_names=['3V3','3V3','EN','GPIO4','GPIO5','GPIO6','GPIO7','GPIO15','GPIO16','GPIO17','GPIO18','GPIO8','GPIO3','GPIO46','GPIO9','GPIO10','GPIO11','GPIO12','GPIO13','GPIO14','5V','GND']
th_names += ['GND','GND','GPIO19','GPIO20','GPIO21','GPIO47','GPIO48','GPIO45','GPIO0','GPIO35','GPIO36','GPIO37','GPIO38','GPIO39','GPIO40','GPIO41','GPIO42','GPIO2','GPIO1','GPIO44','GPIO43','GND']
mini_names=['5V','GND','3V3','GPIO1','GPIO2','GPIO3','GPIO4','GPIO5','GPIO6','GPIO43','GPIO44','GPIO13','GPIO12','GPIO11','GPIO10','GPIO9','GPIO8','GPIO7']
net_by_name={'5V':'+5V','GND':'GND','3V3':'+3V3','GPIO4':'ENC_CLK','GPIO5':'ENC_DT','GPIO6':'ENC_SW','GPIO8':'OLED_SDA','GPIO9':'OLED_SCL','GPIO11':'I2S_DIN','GPIO12':'I2S_BCLK','GPIO13':'I2S_LRCLK'}
physical_s3=[(str(i+1),'TH_'+name) for i,name in enumerate(th_names)] + [(str(101+i),'SMD_'+name) for i,name in enumerate(mini_names)]
pinmap={str(i+1):net_by_name[name] for i,name in enumerate(th_names) if name in net_by_name}
pinmap.update({str(101+i):net_by_name[name] for i,name in enumerate(mini_names) if name in net_by_name})
add(s3,'U1','S3 DevKitC TH OR S3-Zero SMD',100,108,pinmap,'ONE ONLY: ARCELI DevKitC-1 2x22 TH, OR Heemol ESP32-S3-Zero outer 18 pads SMD; USB left')
add(amp,'U2','MAX98357A Adafruit #3006',137,135.5,{'1':'+5V','2':'GND','5':'I2S_DIN','6':'I2S_BCLK','7':'I2S_LRCLK'},'Adafruit mono breakout; SD/MODE and GAIN left open for onboard defaults; speaker at breakout terminal')
j2=stock('Connector_JST','JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical','J2','OLED XH-4 / BOTTOM',109,136,{'1':'GND','2':'+3V3','3':'OLED_SCL','4':'OLED_SDA'},'Bottom: JST B4B-XH-A; mating XHP-4; pin 1 GND, 2 3V3, 3 SCL, 4 SDA')
j2.Flip(j2.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM);components[-1]['side']='bottom'
j3=stock('Connector_JST','JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical','J3','ENCODER XH-5 / BOTTOM',123,136,{'1':'GND','2':'+3V3','3':'ENC_SW','4':'ENC_DT','5':'ENC_CLK'},'Bottom: JST B5B-XH-A; mating XHP-5; pin 1 GND, 2 3V3, 3 SW, 4 DT, 5 CLK')
j3.Flip(j3.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM);components[-1]['side']='bottom'
stock('TerminalBlock_Phoenix','TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal','J1','5V IN',110,145.5,{'1':'+5V','2':'GND'},'Regulated 5 V DC power input; 2 A recommended')
stock('Capacitor_THT','CP_Radial_D8.0mm_P3.50mm','C1','470uF 10V',125,146,{'1':'+5V','2':'GND'},'Bulk supply capacitor, radial 8 mm diameter')
stock('Capacitor_SMD','C_0805_2012Metric','C2','100nF 16V',132,140,{'1':'+5V','2':'GND'},'Local amplifier bypass, X7R')
stock('Capacitor_SMD','C_0805_2012Metric','C3','10uF 10V',132,151.8,{'1':'+5V','2':'GND'},'Local amplifier supply, X5R/X7R')
stock('Capacitor_SMD','C_0805_2012Metric','C4','10uF 10V',104.7,140,{'1':'+3V3','2':'GND'},'3.3 V peripheral supply bypass')
for i,(x,y) in enumerate([(103,103),(157,103),(103,151),(157,151)],1):
 stock('MountingHole','MountingHole_2.7mm_M2.5','H'+str(i),'M2.5',x,y,{},'Non-plated mounting hole; M2.5 nylon screw')
# 60 x 54 mm outline; an edge notch leaves the DevKit antenna free of FR4.
pts=[(101.5,100),(158.5,100),(160,101.5),(160,110.5),(150,110.5),(150,129),(160,129),(160,152.5),(158.5,154),(101.5,154),(100,152.5),(100,101.5)]
for i,a in enumerate(pts):line(b,a,pts[(i+1)%len(pts)],k.Edge_Cuts,.05)
# Internal antenna aperture beneath the S3-Zero ceramic antenna.
cut=[(120.5,113.2),(126.5,113.2),(126.5,125.6),(120.5,125.6)]
for i,a in enumerate(cut):line(b,a,cut[(i+1)%len(cut)],k.Edge_Cuts,.05)
# RF keep-outs apply to both copper layers. The unused Mini underside lands
# have no carrier pads; prevent top copper beneath these pads and USB shell.
def keepout(points,both=True,no_pads=True):
 layers=k.LSET();layers.AddLayer(k.F_Cu)
 if both:layers.AddLayer(k.B_Cu)
 z=k.ZONE(b);z.SetIsRuleArea(True);z.SetLayerSet(layers);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(both);z.SetDoNotAllowCopperPour(True);z.SetDoNotAllowPads(no_pads);z.SetDoNotAllowFootprints(False)
 poly=z.Outline();poly.NewOutline()
 for x,y in points:poly.Append(mm(x),mm(y))
 b.Add(z)
keepout([(119.5,112.8),(132,112.8),(132,126),(119.5,126)])
keepout([(149,110),(160,110),(160,129.5),(149,129.5)])
keepout([(100.4,112.35),(119.3,112.35),(119.3,125.2),(100.4,125.2)],both=False)
# Escape the Mini 3V3 pad into the bottom layer before auto-routing.
# This via is outside the module's unused backside contact strip.
track=k.PCB_TRACK(b);track.SetStart(V(106.67,128.26));track.SetEnd(V(106.67,126));track.SetWidth(mm(.5));track.SetLayer(k.F_Cu);track.SetNet(nets['+3V3']);track.SetLocked(True);b.Add(track)
via=k.PCB_VIA(b);via.SetPosition(V(106.67,126));via.SetWidth(k.F_Cu,mm(.7));via.SetDrill(mm(.35));via.SetLayerPair(k.F_Cu,k.B_Cu);via.SetNet(nets['+3V3']);via.SetLocked(True);b.Add(via)
text('WEBRADIO / S3',119,102.2,1.1)
text('MONO  |  REV B',119,104.1,.75)
text('U1: NUR EIN MODUL',136,117,.85)
text('DEVKIT TH / MINI SMD',136,119,.7)
text('USB <',106,118,.8)
text('MINI SMD',110,121,.75)
text('ANT',154.5,119,.7,k.Dwgs_User)
text('U2  MAX98357A',145,139,.75)
text('SPK +/- >',145,143,.85)
text('C2',132,138,.65)
text('C3',131.5,149.8,.65)
text('C4',102.2,140,.65)
text('C1  470u / 10V',126,140,.7)
text('J2  OLED / XH-4',112.75,128.5,.75,k.B_SilkS)
text('J3  ROTARY / XH-5',128,128.5,.75,k.B_SilkS)
for i,label in enumerate(['G','3V','SC','SD']):text(label,109+i*2.5,139.5,.65,k.B_SilkS)
for i,label in enumerate(['G','3V','SW','DT','CK']):text(label,123+i*2.5,139.5,.65,k.B_SilkS)
# JST lock side is -Y in the native footprint (+Y in the native WRL).
# TOP_BOTTOM flipping moves it toward the lower carrier edge (+Y).
for cx in [112.75,129.25]:
 text('RASTSEITE',cx,142.4,.65,k.B_SilkS)
 line(b,(cx,141.6),(cx,138.9),k.B_SilkS,.13)
 line(b,(cx,138.9),(cx-.4,139.5),k.B_SilkS,.13)
 line(b,(cx,138.9),(cx+.4,139.5),k.B_SilkS,.13)
# The library already includes an asymmetric housing outline and pin-1 corner.
# Add explicit pin-1 text below the first contact, outside the body.
text('1=GND',108.9,141,.65,k.B_SilkS)
text('1=GND',122.9,141,.65,k.B_SilkS)
text('J1  5V / 2A',113,138.5,.75)
text('+',110,141.5,.9);text('GND',115.08,141.5,.65)
text('60 x 54 mm / 2 layers / 1.6 mm FR4',130,158,1,k.Dwgs_User)
text('ONE ESP32 ONLY: 44-pin DevKitC TH OR 18-pad S3-Zero SMD.',130,160,1,k.Dwgs_User)
text('USB and J1 share 5V: disconnect J1 during USB programming.',130,162,1,k.Dwgs_User)
for f in [s3,amp]:
 # Save reusable library footprints without board-specific nets.
 c=k.FOOTPRINT(f);c.SetPosition(V(0,0));c.SetReference('REF**');c.SetValue(c.GetFPID().GetLibItemName())
 for p in c.Pads():p.SetNetCode(0)
 k.PCB_IO_MGR.PluginFind(k.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(LIB),c)
(ROOT/'fp-lib-table').write_text('(fp_lib_table\n (version 7)\n (lib (name "Webradio")(type "KiCad")(uri "${KIPRJMOD}/Webradio.pretty")(options "")(descr "Webradio socketed modules"))\n)\n')
k.SaveBoard(str(OUT/(NAME+'-placed.kicad_pcb')),b)
k.SaveBoard(str(ROOT/(NAME+'.kicad_pcb')),b)
# Export real Specctra design for FreeRouting.
assert k.ExportSpecctraDSN(b,str(OUT/(NAME+'.dsn')))
# Explicit project constraints and net classes, also used by KiCad DRC.
proj={'meta':{'filename':NAME+'.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.25,'min_copper_edge_clearance':.3,'min_track_width':.25,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_hole_clearance':.25,'min_silk_clearance':.1,'min_text_height':.6,'min_text_thickness':.1},'rule_severities':{'silk_over_copper':'warning','silk_overlap':'warning'}}},'net_settings':{'classes':[{'name':name,'clearance':.25,'track_width':width,'via_diameter':via,'via_drill':drill,'diff_pair_width':.3,'diff_pair_gap':.25,'diff_pair_via_gap':.25,'microvia_diameter':.3,'microvia_drill':.1,'bus_width':12,'wire_width':6,'line_style':0,'pcb_color':'rgba(0, 0, 0, 0.000)','schematic_color':'rgba(0, 0, 0, 0.000)'} for name,width,via,drill in [('Default',.3,.7,.35),('Power',.9,.9,.45),('LogicPower',.5,.7,.35)]],'netclass_patterns':[{'netclass':'Power','pattern':s} for s in ['GND','+5V']]+[{'netclass':'LogicPower','pattern':'+3V3'}],'schematic':{},'text_variables':{}}}
(ROOT/(NAME+'.kicad_pro')).write_text(json.dumps(proj,indent=2)+'\n')
(ROOT/'components.json').write_text(json.dumps(components,indent=2)+'\n')
with (ROOT/'BOM.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Reference','Value','Footprint','Notes'])
 for c in components:w.writerow([c['ref'],c['value'],c['footprint'],c['description']])
# Self-contained schematic with block symbols and named net labels.
uid=lambda:str(uuid.uuid4())
rootid=uid(); libsyms=[]; instances=[]; labels=[]; ncs=[]
locations={'H1':(240,35),'H2':(265,35),'H3':(240,55),'H4':(265,55),'U1':(60.96,69.85),'U2':(130,53),'J1':(55,135),'J2':(205,55),'J3':(205,95),'C1':(115,120),'C2':(155,120),'C3':(195,120),'C4':(235,120)}
for c in components:
 ref=c['ref']
 if ref.startswith('H'):pins=[]
 elif ref=='U1':pins=physical_s3
 elif ref=='U2':pins=[(str(i+1),s) for i,s in enumerate(['VIN','GND','SD_MODE','GAIN','DIN','BCLK','LRC'])]
 elif ref=='J1':pins=[('1','+5V'),('2','GND')]
 elif ref=='J2':pins=[(str(i+1),s) for i,s in enumerate(['GND','VCC','SCL','SDA'])]
 elif ref=='J3':pins=[(str(i+1),s) for i,s in enumerate(['GND','VCC','SW','DT','CLK'])]
 else:pins=[('1','+' if ref=='C1' else '1'),('2','-' if ref=='C1' else '2')]
 symname='Block_'+ref; count=len(pins); rows=(count+1)//2 if ref=='U1' else count;half=max(0,(rows-1)*1.27); h=half+3.81
 extent=17.78 if ref=='U1' else 10.16;pin_x=extent+5.08
 geom=f'(symbol "{symname}_0_1" (rectangle (start {-extent} {h}) (end {extent} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))'
 ps=[]
 for i,(num,pname) in enumerate(pins):
  right=ref=='U1' and i>=rows;iy=i-rows if right else i
  y=half-iy*2.54; ps.append(f'(pin passive line (at {pin_x if right else -pin_x} {y} {180 if right else 0}) (length 5.08) (name "{pname}" (effects (font (size 1 1)))) (number "{num}" (effects (font (size 1 1)))))')
 libsyms.append(f'(symbol "Webradio:{symname}" (pin_names (offset 1.016)) (in_bom yes) (on_board yes) (property "Reference" "{ref[0]}" (at 0 {h+2.54} 0) (effects (font (size 1.27 1.27)))) (property "Value" "{c["value"]}" (at 0 {-h-2.54} 0) (effects (font (size 1.27 1.27)))) {geom} (symbol "{symname}_1_1" {" ".join(ps)}))')
 x,y=locations[ref];x=round(x/1.27)*1.27;y=round(y/1.27)*1.27;sid=uid()
 instances.append(f'(symbol (lib_id "Webradio:{symname}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{sid}") (property "Reference" "{ref}" (at {x} {y-h-2.54} 0) (effects (font (size 1.27 1.27)))) (property "Value" "{c["value"]}" (at {x} {y+h+2.54} 0) (effects (font (size 1.27 1.27)))) (property "Footprint" "{c["footprint"]}" (at {x} {y} 0) (effects (font (size 1 1)) hide)) (instances (project "{NAME}" (path "/{rootid}" (reference "{ref}") (unit 1)))))')
 if ref.startswith('H'):
  libsyms[-1]=libsyms[-1].replace('(in_bom yes)','(in_bom no)');instances[-1]=instances[-1].replace('(in_bom yes)','(in_bom no)')
 for i,(num,pname) in enumerate(pins):
  right=ref=='U1' and i>=rows;iy=i-rows if right else i
  py=y-half+iy*2.54;px=x+(pin_x if right else -pin_x);net=c['pins'].get(num)
  if net:
   # Right-justified labels extend away from symbol pins.
   labels.append(f'(label "{net}" (at {px} {py} 0) (effects (font (size 1 1)) (justify {"left" if right else "right"} bottom)) (uuid "{uid()}"))')
  else:ncs.append(f'(no_connect (at {px} {py}) (uuid "{uid()}"))')
notes=[]
for txt,x,y in [('WEBRADIO S3 / MONO CARRIER / REV B',30,20),('U2 speaker connects to SPK+ / SPK- on the amplifier breakout.',110,83),('SD_MODE and GAIN use the Adafruit onboard defaults.',110,88),('Use regulated 5 V / 2 A. Disconnect J1 while USB is connected.',30,155),('OLED pin order: GND, 3V3, SCL, SDA. Encoder: GND, 3V3, SW, DT, CLK.',30,160),('Fit one module only: DevKitC-1 TH (44) OR S3-Zero SMD (101-118).',30,165)]:
 notes.append(f'(text "{txt}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{uid()}"))')
# Geometries are generated separately to keep the root lib_symbols self-contained.
sch=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{rootid}") (paper "A4") (title_block (title "Webradio S3 carrier") (date "2026-12-03") (rev "B")) (lib_symbols {" ".join(libsyms)}) {" ".join(instances+labels+ncs+notes)} (sheet_instances (path "/" (page "1"))))\n'
(ROOT/(NAME+'.kicad_sch')).write_text(sch)
print('Created',ROOT, 'footprints',len(list(b.GetFootprints())), 'nets',len(nets))

# Local tables make this project independent of the user's global library setup.
libs=['Connector_JST','Capacitor_SMD','Capacitor_THT','MountingHole','TerminalBlock_Phoenix']
table='(fp_lib_table (version 7)\n (lib (name "Webradio")(type "KiCad")(uri "${KIPRJMOD}/Webradio.pretty")(options "")(descr "Webradio modules"))\n'
for lib in libs:table+=f' (lib (name "{lib}")(type "KiCad")(uri "${{KICAD9_FOOTPRINT_DIR}}/{lib}.pretty")(options "")(descr "KiCad standard library"))\n'
(ROOT/'fp-lib-table').write_text(table+')\n')
symbols=[a.replace('"Webradio:Block_', '"Block_',1) for a in libsyms]
(ROOT/'Webradio.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+ ' '.join(symbols)+')\n')
(ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Webradio")(type "KiCad")(uri "${KIPRJMOD}/Webradio.kicad_sym")(options "")(descr "Webradio carrier blocks")))\n')

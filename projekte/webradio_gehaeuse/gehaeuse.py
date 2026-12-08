#!/home/pi/cad-env/bin/python
"""Webradio enclosure, CadQuery 2.8.0, dimensions mm, 2026-12-03.
Coordinates: X right, Y up on FRONT, Z rearward. Front outside Z=0.
Body prints front DOWN (unchanged coordinates), open rear upwards.
Lids exported outside DOWN, brackets flat DOWN; assembly uses transformed copies.
180 x 108 x 96 body incl lids; 4 mm outside walls, 6 mm sealed divider.
User screenshot: SQUARE flange 52.6, depth 28.5, magnet diameter 39.4.
No speaker hole pitch assumed. Corner clamp clears round basket by 0.7 mm/side.
Foam 1 mm nominal / 0.7 compressed, flange 1.6 ASSUMED; clamp Z adjustable.
OLED BerryBase OLED-12864-B SH1106 I2C, PCB 36x34 nominal; 0.4 mm/side pocket.
Encoder QWORK KY-040 PCB31x19; shaft/body positions ASSUMED from images.
No panel nut required: two bars clamp bare PCB edge to supporting lands.
PCB Rev B 60x54, hole pitch54x48 exact from hardware/kicad/build_board.py.
PCB rotated180 degrees in XY and component side toward front; USB points right.
Screw pilot2.5 = plastic-cutting M3, NOT modeled machine thread. Lid clearance3.4.
Rear speaker gasket groove2.2 wide x1.5 deep for soft CLOSED-CELL 2x2 strip.
At hard stop Z92 gasket compressed25%. Groove inside all lid screw holes.
All speaker fastener bores blind. Cable feedthrough must be potted with RTV.
Geometric CAD seal check uses ideal plugs; it cannot prove FDM airtightness.
"""
from pathlib import Path
from dataclasses import dataclass,asdict
import math,json,hashlib,argparse
import cadquery as cq
assert cq.__version__=='2.8.0'
ROOT=Path(__file__).resolve().parent
@dataclass(frozen=True)
class Params:
    width:float=180
    height:float=108
    depth:float=92
    lid:float=4
    wall:float=4
    partition_x:float=94
    partition_t:float=6
    baffle:float=10
    grille:float=2
    speaker_x:float=49
    speaker_y:float=54
    speaker_size:float=52.6
    speaker_depth:float=28.5
    speaker_aperture:float=51.5
    speaker_clamp_clearance:float=54
    speaker_clamp_z:float=12.4
    pilot:float=2.5
    encoder_x:float=132
    encoder_y:float=30
    encoder_seat_z:float=10
    oled_x:float=135
    oled_y:float=77
    oled_seat_z:float=6
P=Params()
SP_SCREWS=[(P.speaker_x+dx,P.speaker_y+dy) for dx in [-31,31] for dy in [-25,25]]
REAR_SP=[(5,5),(50,5),(95,5),(5,54),(95,54),(5,103),(50,103),(95,103)]
REAR_EL=[(105,5),(175,5),(105,103),(175,103),(175,43)]
PCB_HOLES=[(111,30),(165,30),(111,78),(165,78)]
ENC_SCREWS=[(x,y) for x in [117,157] for y in [20.5,39.5]]
OLED_SCREWS=[(x,y) for x in [117.5,152.5] for y in [55,99]]

def box(x0,y0,z0,dx,dy,dz):
    return cq.Solid.makeBox(dx,dy,dz,cq.Vector(x0,y0,z0))
def cyl(x,y,z,d,h):
    return cq.Solid.makeCylinder(d/2,h,cq.Vector(x,y,z))
def rounded(x0,y0,z,w,h,d,r):
    return cq.Workplane('XY').rect(w,h).extrude(d).edges('|Z').fillet(r).val().translate((x0+w/2,y0+h/2,z))
def ring_rect(x0,y0,z,w,h,t,d):
    return box(x0,y0,z,w,h,d).cut(box(x0+t,y0+t,z-1,w-2*t,h-2*t,d+2))
def multi_cut(shape,tools):
    return shape.cut(*tools).clean()
def roof_feed():
    # Full circle retained; roof60 degrees from vertical, axisX.
    r=2.25;a=math.radians(60)
    t=cq.Workplane('YZ',origin=(93,30,45)).polyline([(-r*math.cos(a),r*math.sin(a)),(0,r/math.sin(a)),(r*math.cos(a),r*math.sin(a))]).close().extrude(8).val()
    return cq.Solid.makeCylinder(r,8,cq.Vector(93,30,45),cq.Vector(1,0,0)).fuse(t)
def gasket_groove():
    return ring_rect(8.9,8.9,90.5,82.2,90.2,2.2,1.6)

def make_body():
    s=rounded(0,0,0,P.width,P.height,P.depth,6)
    # Cavities grow smaller near rear: 45 degree supported gasket rim.
    for xmin,xmax in [(4,94),(100,176)]:
        s=s.cut(box(xmin,4,10,xmax-xmin,100,68))
        ramp=cq.Workplane('XY',origin=((xmin+xmax)/2,54,78)).rect(xmax-xmin,100).workplane(offset=8).rect(xmax-xmin-16,84).loft().val()
        s=s.cut(ramp).cut(box(xmin+8,12,86,xmax-xmin-16,84,8))
    # recessed speaker grille, seat at10, 8 mm free membrane space behind grille.
    s=s.cut(cyl(P.speaker_x,P.speaker_y,2,P.speaker_aperture,8.01))
    grille_holes=[]
    for dy in range(-20,21,5):
        length=2*math.sqrt(23**2-(abs(dy)+1.5)**2)
        grille_holes.append(cq.Workplane('XY').center(P.speaker_x,P.speaker_y+dy).slot2D(length,3).extrude(2.1).val())
    s=multi_cut(s,grille_holes)
    # Speaker clamp screws terminate3 mm above exterior front.
    s=multi_cut(s,[cyl(x,y,3,P.pilot,7.01) for x,y in SP_SCREWS])
    # Low stops leave clamp adjustable; 0.4 mm flange clearance per side.
    for dx in [-27.8,27.8]:
        for dy in [-27.8,27.8]:
            s=s.fuse(box(P.speaker_x+dx-1.1,P.speaker_y+dy-1.1,10,2.2,2.2,1.1))
    # OLED window / glass clearance pocket and four supporting bare-PCB corners.
    s=s.cut(box(119,68,-.1,32,18,10.2))
    s=s.cut(box(116.6,59.6,2.4,36.8,34.8,7.7))
    for x in [117,150]:
        for y in [60,91]:s=s.fuse(box(x,y,2.4,3,3,3.6))
    # Encoder housing clearance leaves2.4 panel; smooth shaft sleeve passes9.6.
    s=s.cut(box(122,22,2.4,20,16,7.7)).cut(cyl(132,30,-.1,9.6,10.2))
    # Free OLED clamp channels; ends have hard stops at the assembled bar plane.
    for x in [117.5,152.5]:
        s=s.cut(box(x-2.15,50.6,6,4.3,52.8,4.1))
    for x,y in OLED_SCREWS:s=s.fuse(cyl(x,y,6,6.8,2))
    for x,y in ENC_SCREWS:s=s.fuse(cyl(x,y,10,7,1.8))
    # Rear bars anchor in solid front; their M3 bores remain blind.
    for holes,seat in [(ENC_SCREWS,11.8),(OLED_SCREWS,8)]:
        for x,y in holes:
            # plane seat can be below baffle, expose it locally.
            # End stop already built to the intended bar plane.
            s=s.cut(cyl(x,y,2.5,P.pilot,seat-2.5+.01))
    # Cable between chambers: one potted two-wire opening, no other penetration.
    s=s.cut(roof_feed())
    s=s.cut(gasket_groove())
    s=multi_cut(s,[cyl(x,y,82,P.pilot,10.01) for x,y in REAR_SP+REAR_EL])
    # USB service opening: pitched roof, max60 degrees against buildZ.
    usb=cq.Workplane('YZ',origin=(175.9,0,0)).polyline([(46,55),(80,55),(80,77),(63,86.815),(46,77)]).close().extrude(5).val()
    s=s.cut(usb).clean()
    return s

def speaker_frame():
    s=rounded(P.speaker_x-35,P.speaker_y-35,0,70,70,3,5)
    s=s.cut(cyl(P.speaker_x,P.speaker_y,-1,P.speaker_clamp_clearance,5))
    return multi_cut(s,[cyl(x,y,-1,3.4,5) for x,y in SP_SCREWS])
def speaker_lid():
    # left outline follows body corners, other corners small radius.
    base=rounded(0,0,0,180,108,4,6).intersect(box(0,0,-1,99.8,108,6))
    return multi_cut(base,[cyl(x,y,-1,3.4,6) for x,y in REAR_SP])
def electronics_lid():
    # Print outside down. After rotation: posts extend fromZ92 toZ78.
    base=rounded(0,0,0,180,108,4,6).intersect(box(100.2,0,-1,79.8,108,6))
    for x,y in PCB_HOLES:base=base.fuse(cyl(x,y,4,6,14))
    base=multi_cut(base,[cyl(x,y,11,2.1,7.1) for x,y in PCB_HOLES])
    base=multi_cut(base,[cyl(x,y,-1,3.4,6) for x,y in REAR_EL])
    base=base.cut(cyl(143,17,-1,6.5,6))
    # two anchored zip-tie loops; 3 mm bridge in printZ.
    for x in [137,149]:
        lug=box(x-3,13,4,6,8,7).cut(box(x-1.5,12.9,5.5,3,8.2,3))
        base=base.fuse(lug)
    return base.clean().mirror('XZ',(0,54,0))
def clamp_bar(x0,y0,w,h,screws):
    s=rounded(x0,y0,0,w,h,3,1)
    return multi_cut(s,[cyl(x,y,-1,3.4,5) for x,y in screws])
def make_parts():
    d={'01_gehaeuse':make_body(),'02_lautsprecherdeckel':speaker_lid(),'03_elektronikdeckel':electronics_lid(),'04_lautsprecher_klemmrahmen':speaker_frame()}
    for i,y in enumerate([20.5,39.5]):d[f'05_encoder_klemmleiste_{i+1}']=clamp_bar(113,y-2,48,4,[(117,y),(157,y)])
    for i,x in enumerate([117.5,152.5]):d[f'06_oled_klemmleiste_{i+1}']=clamp_bar(x-1.75,51,3.5,52,[(x,55),(x,99)])
    # Coupons are actual functional body cutouts, not lookalike simplified fits.
    d['07_passprobe_lautsprecher']=d['01_gehaeuse'].intersect(box(10,15,-.1,78,78,16.1)).clean()
    d['08_passprobe_encoder']=d['01_gehaeuse'].intersect(box(112,17,-.1,50,26,16.1)).translate((-112,-17,0)).clean()
    d['09_passprobe_oled']=d['01_gehaeuse'].intersect(box(112,51,-.1,47,52,16.1)).translate((-112,-51,0)).clean()
    return d

def assembly(parts):
    d={k:v for k,v in parts.items() if not k.startswith(('07','08','09'))}
    d['02_lautsprecherdeckel']=d['02_lautsprecherdeckel'].translate((0,0,92))
    d['03_elektronikdeckel']=d['03_elektronikdeckel'].rotate((0,54,0),(1,54,0),180).translate((0,0,96))
    d['04_lautsprecher_klemmrahmen']=d['04_lautsprecher_klemmrahmen'].translate((0,0,P.speaker_clamp_z))
    for i in [1,2]:d[f'05_encoder_klemmleiste_{i}']=d[f'05_encoder_klemmleiste_{i}'].translate((0,0,11.8))
    for i in [1,2]:d[f'06_oled_klemmleiste_{i}']=d[f'06_oled_klemmleiste_{i}'].translate((0,0,8))
    return d

def envelopes():
    """Simplified keepouts, not vendor models. No claim for undocumented terminals."""
    # rear speaker magnet/basket conservatively modeled as full cylinder.
    flange=box(22.7,27.7,10.7,52.6,52.6,1.6)
    speaker=flange.fuse(cyl(49,54,12.3,52.6,26.9))
    pcb=box(108,27,76.4,60,54,1.6)
    devkit=cq.importers.importStep(str(ROOT/'source_models/S3-DevKitC-TH.step')).val()
    # original module relativeU1, transform native coordinates to x168-u, y73-v, z76.4-w.
    # This is a180 degree rotation aroundY followed by translation, then mirrorY.
    devkit=devkit.rotate((0,0,0),(0,1,0),180).translate((168,0,76.4)).mirror('XZ').translate((0,73,0))
    # Mainboard was rotated180 inX/Y; top points-Z. Native mapping requires Y reversed.
    # transformed module now x168-u, y73-v; z76.4-w.
    mini=cq.importers.importStep(str(ROOT/'source_models/S3-Zero-SMD.step')).val()
    mini=mini.rotate((0,0,0),(0,1,0),180).translate((168,0,76.4)).mirror('XZ').translate((0,73,0))
    oled=box(117,60,6,36,34,1.6)
    enc=box(121,20.5,10,31,19,1.6).fuse(box(125,24,4,14,12,6))
    return {'Lautsprecher_Huelle':speaker,'Traegerplatine':pcb,'DevKit_Huelle':devkit,'Mini_Huelle':mini,'OLED_PCB':oled,'KY040_Huelle':enc}

def mesh_check(path):
    import vtk
    r=vtk.vtkSTLReader();r.SetFileName(str(path));r.Update()
    clean=vtk.vtkCleanPolyData();clean.SetInputConnection(r.GetOutputPort());clean.Update()
    e=vtk.vtkFeatureEdges();e.SetInputConnection(clean.GetOutputPort());e.BoundaryEdgesOn();e.NonManifoldEdgesOn();e.FeatureEdgesOff();e.ManifoldEdgesOff();e.Update()
    assert e.GetOutput().GetNumberOfCells()==0,f'Open/nonmanifold mesh: {path}'
    return {'triangles':clean.GetOutput().GetNumberOfCells(),'open_or_nonmanifold_edges':0}
def exact_bounds(s):
    # Ignore cached render tessellation when comparing trimmed curved surfaces.
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    b=Bnd_Box();BRepBndLib.AddOptimal_s(s.wrapped,b,False,False)
    return cq.BoundBox(b)

def export_pair(name,s,folder):
    assert s.isValid() and len(s.Solids())==1,(name,'invalid/multibody')
    assert all(sh.Closed() for sh in s.Shells()),(name,'open shell')
    result={'solid_count':1,'valid':True,'volume_mm3':s.Volume()}
    bb=exact_bounds(s);result['bounds_mm']={a:getattr(bb,a) for a in ['xmin','xmax','ymin','ymax','zmin','zmax']}
    for ext in ['step','stl']:
        f=folder/(name+'.'+ext);cq.exporters.export(s,str(f),tolerance=.055,angularTolerance=.15)
        assert f.is_file() and f.stat().st_size>0,f
        result[ext+'_bytes']=f.stat().st_size
    reloaded=cq.importers.importStep(str(folder/(name+'.step'))).val()
    assert reloaded.isValid() and len(reloaded.Solids())==1
    assert abs(reloaded.Volume()-s.Volume())<max(.001,s.Volume()*1e-7)
    rb=exact_bounds(reloaded);assert all(abs(getattr(bb,a)-getattr(rb,a))<1e-5 for a in result['bounds_mm'])
    result['step_roundtrip']='passed';result['mesh']=mesh_check(folder/(name+'.stl'))
    return result

def validate(parts):
    asm=assembly(parts);env=envelopes();checks={}
    for key in ['Lautsprecher_Huelle','OLED_PCB','KY040_Huelle','Traegerplatine','DevKit_Huelle','Mini_Huelle']:
        volume=sum(max(0,env[key].intersect(s).Volume()) for s in asm.values())
        checks[key+'_interference_mm3']=volume
        assert volume<.001,(key,volume)
    for a,b in [('Traegerplatine','OLED_PCB'),('Traegerplatine','KY040_Huelle'),('DevKit_Huelle','OLED_PCB'),('Lautsprecher_Huelle','Traegerplatine')]:
        assert env[a].intersect(env[b]).Volume()<.001
    keys=list(asm)
    for i,a in enumerate(keys):
        for b in keys[i+1:]:assert asm[a].intersect(asm[b]).Volume()<.001,(a,b)
    # ideal seals fill speaker aperture, potted feed, groove. Rear lid touches hard stop.
    sealed=parts['01_gehaeuse'].fuse(asm['02_lautsprecherdeckel'],cyl(49,54,9,55,3),roof_feed(),gasket_groove()).clean()
    air=box(-5,-5,-5,190,118,106).cut(sealed).clean()
    cavities=[s for s in air.Solids() if s.isInside(cq.Vector(49,54,65))]
    assert len(cavities)==1
    cavity=cavities[0];bb=cavity.BoundingBox()
    assert bb.xmin>=3.999 and bb.xmax<=94.001 and bb.zmax<=92.001,'Speaker cavity leaks into exterior/electronics'
    # Leak sensitivity: without potted feed, pressure air must reach exterior.
    open_seal=parts['01_gehaeuse'].fuse(asm['02_lautsprecherdeckel'],cyl(49,54,9,55,3),gasket_groove()).clean()
    leak_air=box(-5,-5,-5,190,118,106).cut(open_seal)
    leaking=[s for s in leak_air.Solids() if s.isInside(cq.Vector(49,54,65))]
    assert len(leaking)==1 and leaking[0].BoundingBox().xmax>180
    checks['open_feed_leak_detected']=True
    # Screw centerlines and USB plug swept envelopes are functional checks.
    for key,points in [('02_lautsprecherdeckel',REAR_SP),('03_elektronikdeckel',REAR_EL)]:
        for x,y in points:
            assert asm[key].intersect(cyl(x,y,91.9,3.2,4.2)).Volume()<.001,(key,'screw alignment',x,y)
    for y,z in [(67,65),(56,65),(61.57,73.5)]:
        plug=box(173.8,y-5.5,z-3,12,11,6)
        assert asm['01_gehaeuse'].intersect(plug).Volume()<.001,('USB sweep',y,z)
    checks['lid_screw_alignment']='passed'
    checks['USB_plug_clearance_both_variants']='passed, simplified11x6mm plug body'
    geometric=cavity.Volume()/1e6
    # Subtract clamp and deliberately conservative square full speaker envelope beyond ideal cap.
    occupied=env['Lautsprecher_Huelle'].intersect(cavity).Volume()+asm['04_lautsprecher_klemmrahmen'].intersect(cavity).Volume()
    conservative=geometric-occupied/1e6
    assert .55<conservative<.8
    checks.update({'ideal_seal_topology':'one isolated speaker air volume; no path to exterior or electronics','speaker_geometric_air_l':geometric,'speaker_conservative_net_l':conservative,'driver_displacement':'conservative envelope; real basket air not subtracted precisely','outer_mm':[180,108,96],'external_wall_mm':4,'divider_mm':6,'gasket_groove_mm':[2.2,1.5],'gasket_nominal_mm':[2,2],'speaker_grille_clearance_to_flange_mm':8.7,'blind_speaker_pilot_floor_mm':3,'rear_pilot_depth_mm':10,'pcb_underboard_gap_mm':14,'hardware_fit':'not physically tested','airtightness':'requires sealant, closed-cell gaskets and leak test; mesh closure alone is not airtightness','limits':['speaker flange thickness assumed1.6mm','encoder sleeve9.6 and body height/offset assumed; fit coupon supplied','OLED glass alignment/stack not specified by vendor; fit coupon supplied','Fs Qts Vas not published; no claimed F3/Qtc']})
    return checks,asm,env

def write_gasket():
    # 1:1 A4 SVG cutting template with independent50 mm calibration bar.
    svg='''<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297"><g fill="none" stroke="black" stroke-width="0.25"><rect x="20" y="20" width="82.2" height="90.2"/><rect x="22.2" y="22.2" width="77.8" height="85.8"/><rect x="20" y="130" width="54" height="54" rx="2"/><circle cx="47" cy="157" r="25.75"/><path d="M20 205h50m-50 -2v4m50 -4v4"/></g><g font-family="sans-serif" font-size="3.5"><text x="20" y="15">Deckel: Nutumriss (2x2 mm Dichtschnur empfohlen)</text><text x="20" y="192">Speaker: 1 mm geschlossenzelliger Schaum, Rand RTV abdichten</text><text x="20" y="215">50 mm Kontrollmass - 100% / keine Seitenanpassung</text></g></svg>'''
    (ROOT/'exports/dichtungen_1zu1.svg').write_text(svg)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--export',action='store_true');args=ap.parse_args()
    if not args.export:ap.print_help();return
    out=ROOT/'exports';out.mkdir(exist_ok=True)
    parts=make_parts();print('Geometry built',flush=True)
    checks,asm,env=validate(parts);print(json.dumps(checks),flush=True)
    report={'cadquery':cq.__version__,'parameters':asdict(P),'checks':checks,'parts':{}}
    for name,s in parts.items():
        report['parts'][name]=export_pair(name,s,out);print('Export verified:',name,flush=True)
    a=cq.Assembly(name='Webradio180')
    for name,s in asm.items():
        color=(.12,.15,.19) if name.startswith('01') else (.58,.31,.12) if name.startswith(('02','03')) else (.35,.4,.45)
        a.add(s,name=name,color=cq.Color(*color))
    for name,s in env.items():
        if name!='Mini_Huelle':a.add(s,name=name,color=cq.Color(.15,.55,.3,.65))
    a.export(str(out/'montage.step'))
    assert (out/'montage.step').stat().st_size>0
    assert cq.importers.importStep(str(out/'montage.step')).val().isValid()
    write_gasket()
    (out/'pruefbericht.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
    print('All checks passed',flush=True)
if __name__=='__main__':main()

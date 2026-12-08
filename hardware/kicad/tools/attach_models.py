from pathlib import Path
import pcbnew as k
import sys
variant=sys.argv[1] if len(sys.argv)>1 else "mini"
ROOT=Path(__file__).resolve().parents[1]; NAME='Webradio-S3'; OUT=ROOT/'preview';MODELS=ROOT/'models'
assembly_board=k.LoadBoard(str(ROOT/f'{NAME}.kicad_pcb'))
for f in assembly_board.GetFootprints():
 ref=f.GetReference();model={'U1':('S3-DevKitC-TH.wrl' if variant=='devkit' else 'S3-Zero-SMD.wrl'),'U2':'MAX98357A.wrl','J1':'Power-terminal.wrl','J2':'JST-XH-4.wrl','J3':'JST-XH-5.wrl','C1':'Bulk-capacitor.wrl'}.get(ref)
 if ref in ['C2','C3','C4']:model='0805.wrl'
 f.Models().clear()
 if model:
  m=k.FP_3DMODEL();m.m_Filename="${KIPRJMOD}/../models/"+model;f.Add3DModel(m)
k.SaveBoard(str(OUT/('assembly-'+variant+'.kicad_pcb')),assembly_board)

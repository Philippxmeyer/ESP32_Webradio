#!/home/pi/cad-env/bin/python
"""Render exact STEP geometry with VTK; simplified hardware in green, no photo claims."""
from pathlib import Path
import json,zipfile,hashlib,math,os
os.environ.setdefault("VTK_DEFAULT_OPENGL_WINDOW", "vtkOSOpenGLRenderWindow")
import cadquery as cq
import vtk
import pyvista as pv
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from gehaeuse import ROOT,assembly,envelopes,box,cyl
OUT=ROOT/'previews';OUT.mkdir(exist_ok=True)

def render(name,items,position,target=(90,54,45),zoom=1):
    plotter=pv.Plotter(off_screen=True,window_size=(1800,1260))
    plotter.set_background((.94,.95,.97))
    for shape,color in items:
        vertices,triangles=shape.tessellate(.1,.18)
        vertices=np.array([(v.x,v.y,v.z) for v in vertices])
        faces=np.column_stack((np.full(len(triangles),3),np.asarray(triangles))).ravel()
        mesh=pv.PolyData(vertices,faces)
        plotter.add_mesh(mesh,color=color,smooth_shading=True,split_sharp_edges=True,
                         feature_angle=55,ambient=.22,diffuse=.75,specular=.18,specular_power=25)
    plotter.camera_position=[position,target,(0,1,0)]
    plotter.enable_parallel_projection()
    plotter.reset_camera();plotter.camera.zoom(zoom)
    plotter.enable_anti_aliasing('ssaa')
    path=OUT/name
    plotter.show(screenshot=str(path),auto_close=False)
    render_window=plotter.render_window
    backend=render_window.GetClassName()
    assert backend in ['vtkEGLRenderWindow','vtkOSOpenGLRenderWindow'],backend
    capabilities=render_window.ReportCapabilities()
    versions={'vtk':vtk.vtkVersion.GetVTKVersion(),'pyvista':pv.__version__,'off_screen':True,
              'window_class':backend,'capabilities':capabilities,'png':name}
    (OUT/(Path(name).stem+'-renderer.json')).write_text(json.dumps(versions,indent=2))
    plotter.close()
    assert path.is_file() and path.stat().st_size>0
    with Image.open(path) as im:
        im.verify()
    print('Rendered:',name,backend,flush=True)

def main():
    raw={f.stem:cq.importers.importStep(str(f)).val() for f in (ROOT/'exports').glob('0*.step')}
    asm=assembly(raw);env=envelopes()
    charcoal=(.23,.28,.33);copper=(.66,.35,.15);silver=(.55,.59,.63);green=(.1,.42,.25)
    items=[(s,charcoal if k.startswith('01') else copper if k.startswith(('02','03')) else silver) for k,s in asm.items()]
    # Illustrative screen/knob geometry fills the actual openings, excluded from print exports.
    screen=box(118,67,2.5,34,20,.5)
    items += [(screen,(.005,.025,.04)),(cyl(132,30,-18,14,17),(.07,.08,.09))]
    # Illustrative membrane behind the grille; not a dimensioned vendor model.
    items += [(cyl(49,54,7,48,.5),(.045,.05,.055)),(cyl(49,54,6.8,29,.1),(.48,.49,.50))]
    # Simple cyan bars stand for screen content, not a firmware screenshot.
    for y,w in [(81,23),(77,18),(73,26)]:items.append((box(122,y,2.3,w,1,.1),(.1,.75,.9)))
    render('ansicht_vorne.png',items,(290,190,-300),zoom=1.15)
    opened=[(s,charcoal if k.startswith('01') else silver) for k,s in asm.items() if not k.startswith(('02','03'))]
    opened += [(s,green if 'PCB' in k or 'platine' in k else silver) for k,s in env.items() if k!='Mini_Huelle']
    render('ansicht_innen.png',opened,(230,200,360),zoom=1.1)
    # Cutaway includes the real rim/groove and shows full speaker compartment volume.
    cut=asm['01_gehaeuse'].cut(box(-2,70,-2,185,45,100))
    section=[(cut,charcoal),(asm['02_lautsprecherdeckel'].cut(box(-2,70,90,105,45,10)),copper)]
    section += [(s,silver) for k,s in env.items() if k=='Lautsprecher_Huelle']
    section += [(asm['04_lautsprecher_klemmrahmen'],silver)]
    render('schnitt_lautsprecher.png',section,(230,220,-240),(65,45,45),1.1)
    make_plate(raw)
    make_guide()
    files=[]
    for folder in ['exports','previews','source_models']:
        files += sorted(f for f in (ROOT/folder).glob('*') if f.name!='lieferumfang.json')
    files += [ROOT/'gehaeuse.py',ROOT/'praesentation.py',ROOT/'montage_druck.html']
    manifest={str(f.relative_to(ROOT)): {'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in files if f.is_file()}
    (ROOT/'exports/lieferumfang.json').write_text(json.dumps(manifest,indent=2))
    with zipfile.ZipFile(ROOT/'Webradio-Gehaeuse.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in files+[ROOT/'exports/lieferumfang.json']:
            if f.is_file():z.write(f,str(f.relative_to(ROOT)))
    print('Preview, guide and ZIP complete',flush=True)

def make_plate(parts):
    # True dimensioned orthographic overview; SVG, no external scripts.
    svg='''<svg xmlns="http://www.w3.org/2000/svg" width="1050" height="780" viewBox="0 0 210 156"><rect width="210" height="156" fill="#f4f6f9"/><g transform="translate(195 125) scale(-1 -1)" fill="none" stroke="#243648" stroke-width="0.5"><rect width="180" height="108" rx="6"/><path d="M94 0v108m6-108v108" stroke-dasharray="2 2"/><circle cx="49" cy="54" r="25.75"/><rect x="119" y="68" width="32" height="18"/><circle cx="132" cy="30" r="4.8"/><path d="M0 -7h180M0 -10v6m180 -6v6M-7 0v108m-3 0h6m-6-108h6"/></g><g font-family="sans-serif" fill="#243648" text-anchor="middle"><text x="105" y="140" font-size="4">180 mm</text><text x="6" y="71" font-size="4" transform="rotate(-90 6 71)">108 mm</text><text x="146" y="91" font-size="3.5">Lautsprecher</text><text x="146" y="97" font-size="3">geschlossen / ca. 0,64 l</text><text x="60" y="35" font-size="3.5">OLED 1,3 Zoll</text><text x="63" y="111" font-size="3.5">KY-040</text><text x="105" y="151" font-size="3.5">Tiefe 96 mm mit Deckeln / Frontansicht / Masse in mm</text></g></svg>'''
    (OUT/'masse.svg').write_text(svg)

def make_guide():
    report=json.loads((ROOT/'exports/pruefbericht.json').read_text());v=report['checks']['speaker_conservative_net_l']
    html='''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Webradio – Gehäuse / Druck und Montage</title>
<style>body{font:17px/1.6 system-ui,sans-serif;color:#213247;background:#f4f6f9;margin:0}main{max-width:1060px;margin:auto;padding:35px}h1{font-size:42px;line-height:1.15}h2{margin-top:42px}a{color:#087483}img{max-width:100%;border-radius:16px}table{width:100%;border-collapse:collapse;background:white}td,th{padding:10px;text-align:left;border-bottom:1px solid #dfe5ec}.note{border-left:5px solid #b87535;padding:15px 20px;background:#fff}.grid{display:grid;grid-template-columns:1fr 1fr;gap:20px}code{font-size:.86em} @media(max-width:700px){.grid{display:block}main{padding:18px}h1{font-size:32px}}@media print{body{background:white}main{padding:0}h2{break-after:avoid}img{max-height:90mm;object-fit:contain}a{color:inherit}}</style>
<main><p>WEBRADIO S3 · GEHÄUSE V1 · 03.12.2026</p><h1>Ein Radio.<br>Zwei getrennte Kammern.</h1><p>Gehäuse 180 × 108 × 96 mm ohne vorstehenden Drehknopf · abgedichtete Lautsprecherkammer · separat zugängliche Elektronik</p><img src="previews/ansicht_vorne.png" alt="CAD-Ansicht des Radios von vorn"><p><a href="Webradio-Gehaeuse.zip">Komplettes Paket</a> · <a href="exports/montage.step">CAD-Montage STEP</a> · <a href="exports/pruefbericht.json">Geometrieprüfbericht</a></p>
<p class="note"><strong>Stand:</strong> konstruiert und geometrisch geprüft, noch nicht gedruckt oder an realer Hardware erprobt. Zuerst die drei kleinen Passproben drucken. Der Lautsprecher-Screenshot ist maßgeblich: quadratischer Rahmen 52,6 mm, Tiefe 28,5 mm, Magnet Ø39,4 mm. Die abweichende Textangabe 53 × 22 mm wurde nicht verwendet.</p>
<h2>Bauteile und Einbaumaße</h2><table><tr><th>Bauteil</th><th>Auslegung</th></tr><tr><td>Lautsprecher des Nutzers</td><td>ALMOCN, 4 Ω / 3 W, ASIN B09ZL4YCZ8. 52,6 mm quadratisch, 28,5 mm tief laut Nutzerbild. Ohne angenommene Lochabstände: Klemmrahmen greift auf feste Metallecken. Runder Korb hat Ø54 mm Freiraum.</td></tr><tr><td>Drehencoder des Nutzers</td><td>QWORK KY-040, ASIN B09R41C1HR. Produktbild: PCB 31 × 19 mm, Höhe 22 mm, mitgelieferter Knopf Ø14 × 17 mm. Glatte Hülse: zwei Klemmleisten halten die PCB, keine Überwurfmutter vorausgesetzt.</td></tr><tr><td>Ausgewähltes OLED</td><td><a href="https://www.berrybase.de/1.3-128x64-oled-display-sh1106-iic-i2c-interface-einfarbig-blau">BerryBase OLED-12864-B</a>, 1,3″ / 128 × 64 / SH1106 / I²C, ca. 36 × 34 mm. Sichtfenster 32 × 18 mm. Direkte 4-Draht-Anbindung, kein Umlöten von SPI vorgesehen.</td></tr><tr><td>Trägerplatine</td><td>Vorhandene Rev B 60 × 54 × 1,6 mm; M2,5-Lochraster 54 × 48 mm. Auf Rückdeckel montiert, Bauteilseite zur Front. 14 mm Freiraum zur Unterseite für JST-XH und Kabel. USB zeigt rechts; Öffnung reicht für beide ESP32-Varianten.</td></tr></table>
<p>Encoder-Achsversatz (11 mm ab linker PCB-Kante), Hülsendurchmesser (9,2 mm nominal, Öffnung 9,6 mm), Encoder-Aufbauhöhe (PCB-Sitz Z10) und OLED-Glasposition sind anhand der Fotos angenommene Maße. Auch die Lautsprecher-Flanschdicke von 1,6 mm ist eine Annahme. Sie sind im Python-Modell benannt; die Passproben prüfen genau diese Stellen. Bei abweichendem Modul vor dem großen Druck anpassen. Klemmleisten nur auf unbestückte Platinenränder drücken, dünne isolierende Schaumstreifen verwenden.</p>
<h2>Geschlossenes Lautsprechervolumen</h2><div class="grid"><div><p><strong>Konservatives Nettovolumen: NETV Liter.</strong> Das CAD-Luftvolumen berücksichtigt Rückwandrand und Einbauten; für den Lautsprecher wird vorsichtig die volle zylindrische Außenhülle abgezogen. Der offene Korb verdrängt tatsächlich weniger Luft. Etwa 0,64 Liter ist der Ausgangswert für diesen kleinen Breitbänder.</p><p>Ohne veröffentlichte Fs-, Qts- und Vas-Werte ist weder eine rechnerisch optimale Abstimmung noch eine untere Grenzfrequenz zugesichert. Es gibt keinen Bassreflexkanal. Bei späteren Messwerten gilt für ein ideales geschlossenes Gehäuse Vb = Vas / ((Qtc / Qts)² − 1), sofern Qtc größer als Qts ist.</p></div><img src="previews/schnitt_lautsprecher.png" alt="Schnitt durch Lautsprecherkammer"></div>
<p>Außenwände 4 mm, durchgehende Trennwand 6 mm, Frontbaffle 10 mm. Das Gitter liegt 8,7 mm vor dem angenommenen vorderen Flanschsitz. Auf ausreichenden Freigang der tatsächlichen Membran achten. Zur Reduktion von Resonanzen dünn Polyesterwatte an Rück- und Seitenwand befestigen; Korb, Membran und Anschlussfahnen frei halten.</p>
<h2>Drucken</h2><p>Startwerte: PETG oder PLA+, 0,20 mm Schichthöhe, 5–6 Wandlinien mit 0,4-mm-Düse, mindestens 6 Boden-/Deckschichten, 25–35 % Füllung. Düse, Flow und erste Schicht müssen kalibriert sein. Maße sind Konstruktionsmaße, keine nachgewiesenen Druckpassungen. Deckeldichtflächen bei Bedarf auf ebener Unterlage leicht planschleifen.</p>
<table><tr><th>Datei (jeweils STEP + STL)</th><th>Menge / Drucklage</th></tr><tr><td><a href="exports/01_gehaeuse.stl">01_gehaeuse</a></td><td>1×, Front nach unten, offene Rückseite nach oben. 180 × 108 mm Auflage, 92 mm hoch.</td></tr><tr><td><a href="exports/02_lautsprecherdeckel.stl">02_lautsprecherdeckel</a></td><td>1×, flach wie exportiert. 99,8 × 108 × 4 mm.</td></tr><tr><td><a href="exports/03_elektronikdeckel.stl">03_elektronikdeckel</a></td><td>1×, Außenseite unten, Platinenstützen oben. STL bereits korrekt orientiert.</td></tr><tr><td><a href="exports/04_lautsprecher_klemmrahmen.stl">04_lautsprecher_klemmrahmen</a></td><td>1×, flach, 70 × 70 × 3 mm.</td></tr><tr><td>05_encoder_klemmleiste_1 / _2</td><td>Je 1×, flach, 48 × 4 × 3 mm.</td></tr><tr><td>06_oled_klemmleiste_1 / _2</td><td>Je 1×, flach, 3,5 × 52 × 3 mm.</td></tr><tr><td>07_passprobe_lautsprecher / 08_passprobe_encoder / 09_passprobe_oled</td><td>Vorab je 1×; mit den echten Klemmteilen testen. Im finalen Radio werden die Proben nicht verbaut.</td></tr></table>
<p>Die geschrägten Rückwandränder bauen mit 45° gegen die Druckrichtung auf; das USB-Dach mit 60°. Das kleine Kabeldurchführungsdach ist ebenfalls auf 60° ausgelegt. Die Kabelbinderösen haben nur 3 mm freie Brücke. Das ist eine Konstruktion für supportarmen Druck; im Slicer insbesondere die Enden der OLED-Auflageflächen kontrollieren. Kein Support in die Dichtnut setzen.</p>
<h2>Zusätzliche Teile</h2><table><tr><th>Teil</th><th>Menge / Zweck</th></tr><tr><td>Kunststoffgeeignete gewindeformende Schrauben Ø3 × 12 mm, flacher Kopf</td><td>13× für Deckel (8 Lautsprecher / 5 Elektronik). Bohrungen Ø2,5 mm, 10 mm tief, 8 mm Eingriff; keine Senkkopfschrauben.</td></tr><tr><td>Ø3 × 10 mm, flacher Kopf</td><td>8×: 4 Lautsprecherrahmen, 4 Encoderleisten. Kunststoffgewinde vorher vorsichtig formen; nicht durchbohren.</td></tr><tr><td>Ø3 × 8 mm, flacher Kopf</td><td>4× OLED-Leisten. Nicht durch den 2,5-mm-Blindlochboden drehen.</td></tr><tr><td>Nylon-/kunststoffgeeignete Schrauben Ø2,5 × 6 mm</td><td>4× Trägerplatine in Ø2,1-mm-Piloten, etwa 4,4 mm Eingriff. Keine Metallgewindeeinsätze vorgesehen.</td></tr><tr><td>Geschlossenzellige weiche Dichtschnur 2 × 2 mm</td><td>Ca. 345 mm für Lautsprecherdeckel; Nut 2,2 × 1,5 mm. Stoß verkleben oder aus einem Stück schneiden. 25 % Kompression am harten Anschlag.</td></tr><tr><td>Geschlossenzelliger Schaum 1 mm</td><td>Lautsprecherauflage 54 × 54 mm, Innenausschnitt Ø51,5 mm; plus schmale Schutzstreifen an PCB-Klemmstellen.</td></tr><tr><td>Neutralvernetzendes, elektronikgeeignetes RTV-Silikon</td><td>Lautsprecheraußenrand, mögliche offene Flanschlöcher, Dichtschnurstoß und Kabeldurchführung luftdicht vergießen. Aushärtezeit des Produkts beachten.</td></tr><tr><td>Zwei Kabelbinder, weiche Kabeltülle passend für Ø6,5 mm, 4 Gummifüße</td><td>5-V-Zuleitung durch Elektronikdeckel; Binderösen als Zugentlastung. Klebefüße an Gehäuseunterseite Y=0, keine Löcher in Lautsprecherkammer bohren.</td></tr></table>
<p><a href="exports/dichtungen_1zu1.svg">Dichtungsschablone 1:1</a>: mit 100 % ausdrucken, Kontrollstrecke muss 50 mm messen. Gedrucktes TPU ist nicht als alleinige luftdichte Dichtung vorgesehen.</p>
<h2>Montage und Abdichtung</h2><ol><li>Passproben prüfen: Flansch liegt frei auf festem Rand, Sicke/Membran berührt die Ø51,5-mm-Öffnung nicht. Klemmrahmen muss über den Korb passen und auf feste Metallecken drücken. Encoder muss frei drehen und klicken, Knopf darf die Front nicht berühren. OLED vollständig sichtbar und ohne Glasdruck. Unbestätigte Maße gegebenenfalls im Modell korrigieren.</li><li>Gehäuse drucken und innen auf Poren/Lücken prüfen. Innenflächen der Lautsprecherkammer einschließlich Trennwand und Front bei Bedarf dünn mit geeignetem Epoxid versiegeln. Dichtnut und Montageflächen frei halten. FDM-Wände sind auch bei geschlossenem STL nicht automatisch luftdicht.</li><li>Schaumdichtung zwischen Frontbaffle und Lautsprecher legen; umlaufenden Außenrand des Metallflansches mit einer kleinen RTV-Fuge abdichten. Auch freie Original-Befestigungslöcher schließen. Sicke und Belüftungsöffnungen des Korbs sauber lassen. Rahmen auf feste Metallecken setzen und mit vier Schrauben gleichmäßig leicht anziehen. Bei anderer Flanschdicke Rahmenhöhe/Schaum anpassen.</li><li>SPK+ und SPK− vom MAX98357A durch das einzige Ø4,5-mm-Loch mit Dach in der Trennwand (Y30/Z45) führen. Jede Ader und den ganzen Lochquerschnitt mit RTV abdichten, Adern nicht nur gemeinsam ummanteln: Zwischenräume sind sonst Luftwege. Keinen Lautsprecherpol mit GND verbinden.</li><li>OLED und Encoder mit isolierenden Schaumstreifen unter den Klemmleisten montieren. Schrauben anziehen, bis die Endanschläge tragen; nicht die PCB verbiegen. Bei der Encoder-Passprobe gegebenenfalls dünne Distanzlagen unterlegen. An J2: 1 GND, 2 3V3, 3 SCL, 4 SDA. Am Display nach Pinbeschriftung verdrahten. Config.h: OLED_SH1106=true, Adresse0x3C vor Inbetriebnahme prüfen. J3: 1 GND, 2 3V3, 3 SW, 4 DT, 5 CLK; an KY-040 GND/+ /SW/DT/CLK anschließen.</li><li>Trägerplatine auf Elektronikdeckel schrauben; Bauteile zur Front, JST-XH zur Rückwand, USB rechts. Wahlweise ein ESP32-DevKitC oder ein S3-Zero bestücken. Kabel zu OLED/Encoder in Elektronikkammer führen. Anschlussfahnen des Lautsprechers brauchen zusätzliche Aderbögen; nicht am Korb festklemmen.</li><li>Externe geregelte 5-V-/2-A-Zuleitung durch die Deckeltülle führen, an den zwei Ösen zugentlasten, mit J1 verbinden. Unter der Trägerplatine 14 mm für gesteckte XH und Kabel reserviert; Biegeradien praktisch prüfen. J1 bei USB-Programmierung abklemmen, weil J1 und USB-VBUS verbunden sind.</li><li>Nach Aushärten weiche 2×2-mm-Dichtschnur in die Nut legen, Stoß luftdicht schließen. Lautsprecherdeckel mit acht Schrauben über Kreuz bis zum gleichmäßigen Anschlag schließen. Elektronikdeckel separat mit fünf Schrauben montieren.</li></ol><img src="previews/ansicht_innen.png" alt="CAD-Ansicht der geöffneten Rückseite"><p>Grüne/graue Hardwareflächen sind vereinfachte Prüfhüllen, keine druckbaren Elektronikmodelle. Die Montage-STEP dient zur Kontrolle; einzelne STL-Dateien sind bereits in Drucklage.</p>
<h2>Dichtheit prüfen</h2><p>Nach vollständigem Aushärten Membran sehr vorsichtig nur minimal bewegen und auf langsamen Druckausgleich sowie Zischen an Fugen achten. Ergänzend leisen Tieftonsweep etwa 80–250 Hz bei kleiner Lautstärke abspielen und mit einem dünnen Papierstreifen an Deckel, Flansch und Kabeldurchführung nach Luftbewegung suchen. Bei Leck nachdichten; keinen hohen Luftdruck oder Staubsauger verwenden. Druckabfall-/Messmikrofontest und Hörtest wurden noch nicht durchgeführt.</p>
<h2>Prüfungen und Grenzen</h2><p>Alle Einzelteile: ein gültiger geschlossener Festkörper; STEP-Rückimport mit Maß- und Volumenvergleich; STL ohne offene oder nichtmanifold Kanten. Montage gegen vereinfachte Lautsprecher-, Encoder-, OLED- und DevKit-Hüllen geprüft. Ein ideal abgedichtetes CAD-Modell ergibt genau einen vom Außenraum und von der Elektronik getrennten Lautsprecher-Luftraum. Diese Topologieprüfung ersetzt keine reale Dichtheitsprüfung.</p><p>Parameter und Quellen: <a href="gehaeuse.py">gehaeuse.py</a>, <a href="source_models/quellen.json">Quellen/Annahmen</a>, <a href="source_models/lautsprecher_nutzer.png">maßgeblicher Screenshot</a>. Vorhandene Firmware und KiCad-Dateien wurden nicht geändert. Elektronik wurde noch nicht gefertigt; Exemplarstreuung und Steckerkabel müssen beim Aufbau kontrolliert werden.</p><img src="previews/masse.svg" alt="Bemaßte Frontansicht"><h2>Neu erzeugen</h2><p>Aus dem Firmware-Projektordner:</p><pre><code>/home/pi/cad-env/bin/python -B projekte/webradio_gehaeuse/gehaeuse.py --export
/home/pi/cad-env/bin/python -B projekte/webradio_gehaeuse/praesentation.py</code></pre><p>CadQuery 2.8.0; PyVista mit off_screen=True und VTK/OSMesa, alternativ VTK_DEFAULT_OPENGL_WINDOW=vtkEGLRenderWindow für EGL. Ausgaben relativ zum Skriptordner. Die Generatoren überschreiben ihre eigenen Exporte und Vorschauen. Das ZIP enthält Quellmodelle, Prüfergebnisse, STEP/STL, Dichtungsschablone und diese Anleitung.</p></main></html>'''
    html=html.replace('NETV',f'{v:.3f}'.replace('.',','))
    (ROOT/'montage_druck.html').write_text(html)
if __name__=='__main__':main()

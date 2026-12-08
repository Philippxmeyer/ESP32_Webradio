WEBRADIO S3 / REV B / 2026-12-03

Oeffnen: Webradio-S3.kicad_pro (KiCad 9).
Fertigungsquelle: Webradio-S3.kicad_pcb. Schaltplan auch als PDF.
60 x 54 mm, 2 Kupferlagen, 1.6 mm FR4, 4 Bohrungen fuer M2.5.
Rev A ist unveraendert unter hardware/revisions/Webradio-S3-RevA.zip gesichert.

U1 IST EINE ALTERNATIVE BESTUECKUNG: NUR EINEN ESP32 EINBAUEN.
A: ARCELI ESP32-S3-DevKitC-1 N16R8, ASIN B0CP3YCP57, mit 2x22 TH-Pins.
   Zwei 1x22-Buchsenleisten, Raster 2.54 mm, Reihenabstand 22.86 mm.
   Der USB-Bereich steht links ca. 6 mm ueber die Traegerplatine hinaus.
B: Heemol ESP32-S3 Mini / S3-Zero, ASIN B0G2XKK6P6, direkt als SMD
   auf die 18 aeusseren Randpads loeten. KEINE Mini-Pinleisten einsetzen.
   Mini-Platine 23.50 x 18.00 mm; Randpad-Raster 2.54 mm.
   Die 8 inneren Rueckseitenpads bleiben ohne Anschluss auf dem Traeger.
   USB zeigt ebenfalls nach links. TH-Pads 1..44, Mini-SMD-Pads 101..118.
Beide Aufnahmen liegen in U1 ueberlappend und fuehren dieselben Radio-GPIOs.
Die Mini-Pinfolge unterscheidet sich vom Nologo SuperMini aus Rev A.
Die Versorgung beider Aufnahmen ist gemeinsam; keine Doppelbestueckung.

DISPLAY UND ROTARY AUF DER UNTERSEITE:
J2: JST B4B-XH-A, Gegenstecker XHP-4, 2.50 mm Raster.
    Pin 1 GND, 2 +3V3, 3 SCL/GPIO9, 4 SDA/GPIO8.
J3: JST B5B-XH-A, Gegenstecker XHP-5, 2.50 mm Raster.
    Pin 1 GND, 2 +3V3, 3 SW/GPIO6, 4 DT/GPIO5, 5 CLK/GPIO4.
Pin 1 ist am quadratischen Pad, am Bibliothekszeichen und an '1=GND'
erkennbar. RASTSEITE mit Pfeil kennzeichnet die Verriegelungsseite;
sie zeigt zur unteren Platinenkante. Der asymmetrische Gehaeuseumriss
wird auf B.Silkscreen ausgegeben. Die Unterseitenansicht ist gespiegelt
zur Draufsicht, daher Pin-Nummern/Markierungen statt links/rechts verwenden.
Unter der Platine ca. 10 mm fuer gesteckte XH-Gehaeuse plus Kabelraum vorsehen.

J1: geregelte 5 V / 2 A, Schraubklemme 5.08 mm, Pin 1 +5V, Pin 2 GND.
J1 und USB-VBUS teilen die 5V-Schiene: J1 beim USB-Programmieren abklemmen.
U2: Adafruit MAX98357A #3006 als 1x7-Steckmodul; Lautsprecher direkt
an dessen SPK+ und SPK-. Keinen Lautsprecheranschluss mit GND verbinden.
SD/MODE und GAIN nutzen die Adafruit-Standardbeschaltung.
I2S: BCLK GPIO12, LRC GPIO13, DIN GPIO11. Aktuelle Config.h bleibt gueltig.
C1: 470 uF / mindestens 10 V, D8 mm, Raster 3.5 mm; Polung beachten.
C2: 100 nF / 16 V, 0805 X7R.
C3/C4: 10 uF / mindestens 10 V, 0805 X5R/X7R.

Zwei Antennenaussparungen halten FR4 von der jeweiligen Antenne fern;
Kupfersperren liegen auf beiden Lagen. Unter ungenutzten Mini-Kontakten
sperrt ein weiterer Bereich Kupfer auf der Oberseite. Ein gezielter
0.50-mm-Fanout bringt Mini-3V3 auf die Unterseite.
FreeRouting hat die weiteren Netze geroutet. Zwei kurze ENC_DT-
Verengungen wurden auf 0.30 mm verbreitert und die Ecke um 0.0962 mm
zentriert; diese Nacharbeit ist in routing/postprocess.json protokolliert.
KiCad fuellt anschliessend die Masseflaechen auf beiden Lagen.
Signale mindestens 0.30 mm, +3V3 0.50 mm, +5V 0.90 mm, GND 0.675..0.90 mm plus planes;
Abstand mindestens 0.25 mm. Finale DRC, offene Netze, Schaltplanabgleich
und ERC muessen alle 0 melden. validation.json enthaelt die Nachweise
sowie die gepruefte Zuordnung beider Modulvarianten zur Config.h.

Vor Fertigung einen 1:1-Ausdruck mit beiden tatsaechlichen Modulen
abgleichen, besonders Reihenabstand und Pinfolge des ARCELI-Boards.
Die Platine wurde noch nicht gefertigt oder elektrisch erprobt.

preview/assembly-mini.png und assembly-devkit.png zeigen die beiden
alternativen Bestueckungen. assembly-bottom.png zeigt die XH-Unterseite.
Die Modulmodelle sind vereinfachte CadQuery-2.8-Huellmodelle, keine
originalen Hersteller-STEPs. STEP/STL und Rueckimportpruefung liegen
in models/. XH-Modelle stammen aus der KiCad-Bibliothek mit Lizenzkopf.
preview/assembly-*.kicad_pcb sind nur Darstellungskopien.
preview/pcb-top.png, pcb-bottom.png: native KiCad-Platinenansichten.
preview/routing.png: Rot oben, Blau unten; Masseflaechen ausgeblendet.
Fertigungsdaten einschliesslich B.Silkscreen: fabrication/ und Gerber-ZIP.
Routingnachweis: routing/ mit DSN, SES, importierter PCB und Protokoll.

Reproduzieren, im Firmware-Projektordner:
python3 -B hardware/kicad/tools/build_board.py
python3 -B hardware/kicad/tools/finish_board.py --route
/home/pi/cad-env/bin/python -B hardware/kicad/tools/module_models.py
python3 -B hardware/kicad/tools/present_board.py
python3 -B hardware/kicad/tools/package_board.py
python3 -B hardware/kicad/tools/pack_results.py
Benoetigt KiCad 9/pcbnew, Standard-Footprints, FreeRouting 2.6,
CadQuery 2.8.0, Python 3, librsvg und libcairo fuer die PNG-Konvertierung.

Vom Nutzer ausgewaehlte Produkte:
https://amzn.eu/d/0iOsSEVM -> https://www.amazon.de/dp/B0CP3YCP57
https://amzn.eu/d/0i8BFhhA -> https://www.amazon.de/dp/B0G2XKK6P6
Die Mini-Produktfotos zeigen die S3-Zero-Bauform; sie liegen in references/.
Technische Herstellerquellen:
https://github.com/espressif/kicad-libraries/blob/main/footprints/Espressif.pretty/ESP32-S3-DevKitC.kicad_mod
https://documentation.espressif.com/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html
https://docs.waveshare.com/ESP32-S3-Zero
https://files.waveshare.com/wiki/ESP32-S3-Zero/ESP32-S3-Zero-2D-size.jpg
https://www.jst-mfg.com/product/pdf/eng/eXH.pdf
https://github.com/KiCad/kicad-packages3D/tree/master/Connector_JST.3dshapes
https://github.com/adafruit/Adafruit-MAX98357-I2S-Amp-Breakout
Herstellerzeichnungen und vorhandene Adafruit-Lizenz/Attribution in references/.

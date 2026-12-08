# Konstruktionsanweisungen und Projekterfahrungen

Stand: 30.11.2026. Ergänzt die [AGENTS.md](AGENTS.md).
Diese Hinweise bei neuen Modellen und bei Änderungen bestehender Bauteile anwenden.
Konkrete aktuelle Nutzerangaben haben Vorrang. Beispielmaße sind Startwerte aus den
genannten Projekten, keine allgemeinen Fertigungstoleranzen.

## Projektstruktur und Vorgaben für neue Projekte

- Jedes eigenständige Bauteil beziehungsweise zusammengehörige Vorhaben erhält
  einen eigenen Ordner unter `projekte/<projektname>/`. Kurze, eindeutige Namen
  in Kleinbuchstaben mit Unterstrichen verwenden, ohne Leerzeichen oder Umlaute.
  Varianten desselben Bauteils im selben Projekt halten.
- Im Hauptordner bleiben die gemeinsamen Vorgaben (`AGENTS.md`, diese Datei),
  `requirements.txt`, `.gitignore` und die vorhandene lokale Umgebung `.venv/`.
  Neue projektspezifische Dateien nicht im Hauptordner ablegen.
- Python-Modelle, zugehörige Analyse-, Vorschau- und Prüfskripte liegen direkt im
  jeweiligen Projektordner. Darunter die folgenden Unterordner nach Bedarf
  anlegen:

  ```text
  projekte/<projektname>/
  ├── <modell>.py          # Parametrisches Modell und dokumentierte Maße
  ├── test_<modell>.py     # Gegebenenfalls Geometrie- und Passungsprüfungen
  ├── source_models/      # Unveränderte importierte Quellen / Benutzerfassungen
  ├── exports/            # STEP, STL, ergänzende 3MF und Prüfberichte (JSON)
  └── previews/           # Vorschaubilder und Vergleiche
  ```

- CadQuery **2.8.0** und `/home/pi/cad-env/bin/python` verwenden; die gemeinsame
  Abhängigkeit ist in `requirements.txt` festgehalten. Die vorhandene `.venv/`
  ist kein Projekt und muss nicht in Projektordner kopiert werden.
- Standardpfade aus `Path(__file__).resolve().parent` ableiten. Damit bleiben
  Quellen, Exporte und Vorschauen beim jeweiligen Projekt, auch wenn das Skript
  vom Hauptordner aus gestartet wird. Benötigte Ausgabeordner vor dem Schreiben
  anlegen. Explizit übergebene relative Ausgabepfade beziehen sich auf das
  Arbeitsverzeichnis; dies bei der Benutzung berücksichtigen.
- Vor dem Konstruieren Zweck, Maße in mm, Koordinatensystem, Drucklage,
  Funktionsmaße, Spiel/Toleranzen und Herkunft der Vorgaben im Modell dokumentieren.
  Bei importierten Modellen die maßgebliche Quelldatei und gegebenenfalls ihre
  Prüfsumme festhalten. Benutzerquellen erhalten und Varianten eindeutig benennen.
- Fertige Modelle als gleichnamiges STEP/STL-Paar in den Projektordner `exports/`
  exportieren; nach **jedem** Export Existenz und Dateigröße größer null prüfen.
  Ergänzende 3MF-Dateien ersetzen dieses Paar nicht. Die weiteren Prüfungen im
  Abschnitt „Prüfung und Ablage“ gelten weiterhin.
- Neue bestätigte Druck- oder Montageerfahrungen mit Datum und Projekt hier
  ergänzen. Projektspezifische Maße als solche kennzeichnen.

### Bisherige Projekte

| Projektordner | Inhalt und Einstieg |
| --- | --- |
| [LEGO-GoPro-Adapter](projekte/lego_gopro_adapter/) | Grundmodell, Rippenanalyse, supportfreie Variante und ausgearbeitete Benutzerfassung; zuletzt ausgearbeitete Exporte: `exports/lego_gopro_adapter_4x4_fertig.step` und `.stl`. |
| [Pedal-Endkappe](projekte/pedal_endkappe/) | Parametrische Endkappe mit T40-Aufnahme, Geometrieprüfungen, T40/T50-Vergleich und STEP/STL/3MF-Dateien. |
| [Schneckengetriebe 144:1](projekte/schneckengetriebe_144_1/) | Eingängige Schnecke für bestätigte Ø5-mm-NEMA-17-Welle, Rad mit 144 Zähnen und Ø12-mm-Klemmnabe; Modul 1,25, Achsabstand 102,5 mm. Einstieg `schneckengetriebe.py`, Montage/Druck in `montage_druckhinweise.html`. Kleine LEGO-Technic-Drucktestvariante: `lego_drucktest.py`, 24:1, Modul 1,25, Achsabstand 24 mm = 3 × 8 mm, Kreuzachsaufnahmen und Achsprobe; Anleitung `lego_druckhinweise.html`. Druck und Belastung noch nicht bestätigt. |

Aktuelle Maßvorgabe für den gerundeten LEGO-Drucktest, 30.11.2026: Der Nutzer
verlangt **drei Höheneinheiten statt drei Breiteneinheiten**, also
**3 × 9,6 = 28,8 mm Achsabstand**. Aktuelle Variante `lego_rundprofil_h3.py`,
Anleitung `lego_h3_druckhinweise.html`, Dateien mit Präfix `lego_h3_`.
Modul 1,25 und 24:1 bleiben erhalten: Radteilkreis Ø30, Schneckenteilkreis
Ø27,6, Schnecke außen Ø29,2 mm. Bauhöhe ist in der Montage Y; Querraster
bleibt 8 mm. Ältere 24-mm-Varianten dienen dem Vergleich. Keine neue
Druck- oder Belastungsbestätigung ableiten.

Beispiele ab `/home/pi/CAD-Query`:

```bash
# Endkappe prüfen, ohne die vorhandenen Exportdateien zu überschreiben:
/home/pi/cad-env/bin/python -m unittest discover -s projekte/pedal_endkappe -v

# Endkappe bei gewünschtem Neu-Export im Projektordner ausgeben:
/home/pi/cad-env/bin/python projekte/pedal_endkappe/pedal_end_cap.py --export

# Ausgearbeitete Adapterfassung aus der gesicherten Benutzerquelle neu erzeugen:
/home/pi/cad-env/bin/python projekte/lego_gopro_adapter/finish_lego_gopro_adapter.py
```

Die Exportbefehle erzeugen die jeweiligen Dateien neu. Frühere Adaptergeneratoren
erzeugen ältere Varianten; insbesondere die Benutzerfassung nicht durch deren
Ausgabe ersetzen. Ihre gesicherte Quelle liegt in `source_models/` des Adapters.

Aufräumstand 29.11.2026: Vorhandene Modelle, Quellen und Vorschaubilder wurden in
die Projektordner verschoben und per SHA256 auf unveränderten Inhalt geprüft.
In vorhandenen JSON-Prüfberichten wurden ausschließlich die Dateipfade angepasst;
ihre Prüfergebnisse stammen weiterhin aus den bisherigen Konstruktionsläufen.

## Bestätigte Druckerfahrung

- **30.11.2026, Schneckengetriebe / LEGO-Drucktest:** Der Nutzer meldet,
  dass die spitzen Gänge der bisherigen Schnecke sich nicht in der benötigten
  Genauigkeit drucken lassen. Die bisherige axiale 20°-Trapezform hat etwa
  70° Überhang gegen die Vertikale. Für die Überarbeitung Gänge deutlich
  runden und den Überhang reduzieren; das passende Schneckenrad mit anpassen.
  Die Rückmeldung bestätigt keine erfolgreiche Passung oder Belastbarkeit
  der alten beziehungsweise der überarbeiteten Getriebevariante. Die neue
  Rundprofil-Variante steht in `projekte/schneckengetriebe_144_1/lego_rundprofil.py`:
  Cosinusgänge, 1,60 mm radiale Ganghöhe, sanfter Endanlauf, weiterhin Modul
  1,25 / 24:1 / 24 mm Achsabstand. Der maximale äußere Überhang wurde am
  exportierten Schnecken-STL mit etwa 54,5° gemessen; dies ist eine CAD-/Netz-
  Prüfung und noch keine neue Druckbestätigung. Das neue Rad mit verwenden.

- Der Nutzer hat den selbst modifizierten LEGO-GoPro-Adapter erfolgreich gedruckt
  und ausdrücklich bestätigt: **60° Überhang lassen sich gut drucken.**
- Winkel hier immer **gegen die Vertikale beziehungsweise Z-Druckrichtung** angeben:
  0° bedeutet senkrechte Wand, 90° waagerechte Unterseite. 60° Überhang entsprechen
  einer Dachneigung von 30° gegen die Horizontale.
- Für vergleichbare Konstruktionen bis 60° als erprobten Richtwert nutzen.
  Nicht allein wegen einer pauschalen 45°-Annahme unnötig hohe Lochdächer oder
  große Gehäuse konstruieren. Bei unbekannten Druckbedingungen keinen identischen
  Druckerfolg behaupten.
- Druckermodell, Material, Düse, Schichthöhe und belastbare maximale Brückenlänge
  sind hier nicht dokumentiert. Solche Angaben nicht erfinden.
- Die Druckbestätigung gilt für die Benutzerfassung. Spätere CAD-Änderungen sind
  erst dann druckerprobt, wenn der Nutzer dies bestätigt; eine Geometrieprüfung
  ersetzt diese Rückmeldung nicht.

## Drucklage, Brücken und Rippen

- Die beabsichtigte Drucklage früh festlegen und im Modell dokumentieren.
  Bei den bisherigen Teilen ist die Auflagefläche Z=0, der Aufbau erfolgt nach +Z.
- Freie Brücken möglichst kurz halten. Bereits bei der Konstruktion die erste
  Schicht über einem Hohlraum betrachten, nicht nur die Dicke der fertigen Decke.
- Zwischen einer beidseitig getragenen Brücke, einem einseitigen Überhang und
  einem frei in der Luft beginnenden Detail unterscheiden. Ein kleiner
  Überhangwinkel allein beweist noch keine druckbare Schichtfolge.
- Rippen zwischen den Funktionsflächen platzieren, an Wände oder Rohre anbinden
  und möglichst vom Druckbett beziehungsweise bereits getragenem Material aufbauen.
  Versteckte Stützrippen nicht erst frei im Hohlraum beginnen lassen.
- Freiräume mit den vollständig eingesetzten Gegenstücken prüfen. Bei LEGO die
  ganzen Noppen einschließlich Einsteckhöhe berücksichtigen; Rippen dürfen weder
  Noppen noch deren Einsteckweg blockieren.
- Am LEGO-GoPro-Adapter wurden sechs 1,2 mm starke, 6,4 mm hohe Rippen entlang
  X/Y = −8, 0, +8 mm eingesetzt. Die neun Rohrbohrungen blieben offen. Zu Noppen
  Ø4,8 mm blieb mindestens 1,0 mm Rippenabstand; auch gegen eine vergrößerte
  Noppenhülle Ø5,0 × 2,0 mm waren die Rippen kollisionsfrei.
- Dieses Raster verkürzte die längsten geometrischen Brückensehnen in X/Y von
  28,8 auf 6,8 mm und bei 45° von etwa 11,6 auf 8,2 mm. Diese Werte als
  Konstruktionsvergleich verwenden, nicht als allgemeines Druckerlimit.
  Die tatsächliche Brückenrichtung und Bahnlänge hängen vom Slicer ab.
- Auch Sacklöcher für Werkzeuge auf Brücken prüfen: Durchhängende Deckschichten
  können den nutzbaren Eingriff verkürzen oder den Bit blockieren.

## Horizontale Löcher und Muttertaschen

- Bei horizontalen Schraubenlöchern eine kreisförmige Unterkontur mit tangential
  anschließenden Dachschrägen verwenden, wenn dadurch Support vermieden wird.
  Den vollen erforderlichen Schraubenkreis erhalten; das Loch nicht zugunsten
  eines druckbaren Dachs verengen.
- Beim Adapter bleibt Ø5,3 mm für M5 frei. Das endgültige Dach ist auf 60°
  Überhang gegen die Vertikale ausgelegt.
- Für eine solche Tropfenkontur mit Radius r und Überhangwinkel α gelten im
  Lochquerschnitt relativ zur Lochmitte: Tangentialpunkte
  `(±r·cos(α), r·sin(α))`, Dachspitze `(0, r/sin(α))`.
  Die zweite Koordinate zeigt nach +Z. Für die Konstruktion in Python Winkel
  korrekt von Grad in Bogenmaß umrechnen.
- Sechskanttaschen für horizontale Muttern bevorzugt mit einer Spitze nach oben
  und einer nach unten ausrichten. Die oberen Sechskantflächen haben dann 60°
  Überhang gegen die Vertikale. Auf Basis der bestätigten Druckerfahrung ist
  dafür nicht automatisch ein zusätzlicher 45°-Dachfreiraum erforderlich.
- Ein außen vorstehendes Muttergehäuse bei Bedarf mit einer bleibenden Rippe
  bis zur Basis tragen. Einführöffnung, Schraubenzugang und Schwenkraum der
  benachbarten Bauteile freihalten.
- Im Adapter ist eine normale M5-Mutter **SW8 × 4 mm** vorgesehen. Die Tasche
  misst **SW8,3 × 4,2 mm Tiefe**. Diese Tasche nicht unverändert für Hutmuttern
  oder selbstsichernde Muttern verwenden.
- Einführkanten und äußere Gehäusekanten verrunden, den verdrehsicheren Sitz und
  den axialen Anschlag erhalten. Nach dem Verrunden die komplette Mutter erneut
  auf Kollision prüfen, besonders an den Sechskantecken und am Taschengrund.
- Geometrisch geprüfte Beispielwerte der ausgearbeiteten Adapterfassung: Außenkante
  R0,6 mm, Einführkante R0,3 mm, weicher Gehäuseübergang mit nominell 1,0 mm.
  Letzterer wurde als glatter Loft angenähert und ist kein exakter Radiusfillet.

## Passungen, Werkzeugprofile und Gewinde

- Nennmaß, vorhandene Grundzugabe und neu hinzugefügtes Spiel getrennt
  parametrisieren. Immer angeben, ob ein Spiel über den Durchmesser beziehungsweise
  gegenüberliegende Flächen oder **pro Seite** gemeint ist.
- Nutzergrenzen für zusätzliche Zugaben nicht mit der bereits vorhandenen Zugabe
  verrechnen oder stillschweigend aufheben. Umgekehrt eine projektspezifische
  Grenze nicht pauschal auf alle künftigen Passungen übertragen.
- Beispiel Pedal-Endkappe: Die T40-Aufnahme hat bereits +0,10 mm Grundzugabe;
  hinzu kommen +0,08 mm im Arbeitsprofil und +0,10 mm am Eingang, jeweils über
  das Gesamtprofil. Gesamtzugaben sind deshalb +0,18 beziehungsweise +0,20 mm,
  entsprechend 0,09 beziehungsweise 0,10 mm normalem Abstand pro Wand.
- Bei dieser Endkappe ist die zusätzliche Zugabe auf +0,10 mm begrenzt.
  Der erweiterte Eingang ist 0,30 mm tief und lässt von 4,50 mm Aufnahmetiefe
  noch 4,20 mm geraden Werkzeugeingriff übrig. Die Trennwand zur gegenüberliegenden
  Aufnahme beträgt 2,50 mm. Diese Funktionsmaße bei Änderungen prüfen.
- Werkzeugaufnahmen mit ihrer tatsächlichen Kontur modellieren. Beim T40-Profil
  werden zwölf tangential verbundene Kreisbögen verwendet; eine nur ähnlich
  aussehende polygonale oder sinusförmige Kontur ist kein gleichwertiger Ersatz.
- Gewinde mit richtiger Steigung, Händigkeit und einer echten Schraubenlinie
  modellieren. Eine verdrehte ebene Kontur allein bildet kein korrektes Gewinde.
- Beispiel Endkappe: rechtsgängige, angenäherte M14×1-Geometrie, Außendurchmesser
  13,85 mm als Konstruktionsmaß mit 0,15 mm Durchmesseruntermaß. Nicht als
  nachgewiesene ISO-Gewindepassung bezeichnen oder das Untermaß ungeprüft auf
  andere Gewinde übertragen.
- Kalibrierung und Materialverhalten können Konstruktionsspiel aufbrauchen.
  Geometrisches Spiel und bestätigte Druck-/Montagepassung getrennt dokumentieren.

## Änderungen an vorhandenen Modellen

- Wenn der Nutzer eine STEP-Datei selbst bearbeitet hat, diese Fassung zuerst
  importieren und untersuchen. Ein älteres Generatorskript kann einen überholten
  Stand erzeugen und darf Nutzeränderungen nicht unbemerkt ersetzen.
- Die maßgebliche Quelldatei anhand des Auftrags und des Inhalts bestimmen;
  Zeitstempel und Dateinamen sind Hinweise, kein alleiniger Nachweis.
- Die bearbeitete Quelle erhalten, nötigenfalls als eindeutig benannte Kopie
  mit Prüfsumme sichern, und die neue Fassung unter eigenem Namen ausgeben.
- Erprobte Form, Funktionsflächen und Passungen gezielt weiterentwickeln.
  Nicht für eine kleine Änderung das gesamte Bauteil mit anderen Maßen neu bauen.
- Radien, Rippen und Einführhilfen als Parameter dokumentieren. Bei importierten
  Flächen Kanten anhand von Lage und Funktion auswählen; nicht ausschließlich
  auf zufällige Kantenindizes verlassen.
- Falls ein exakter Fillet im CAD-Kern scheitert, einen geometrisch sauberen
  Übergang konstruieren und eine Näherung ausdrücklich kennzeichnen. Danach
  auch die angrenzenden Montagefreiräume und die Druckbarkeit erneut prüfen.

## Prüfung und Ablage

- Auf einen gültigen, zusammenhängenden Festkörper und geschlossene
  Begrenzungsschalen prüfen, soweit das Bauteil als Einzelteil vorgesehen ist.
- Funktionsmaße, Mindestwandstärken, Sacklochtiefen und Montagekollisionen prüfen.
  Ein schönes Vorschaubild genügt nicht als Passungsnachweis.
- Bei kollisionsfreien Konstruktionen Gegenstücke als Prüfvolumen einsetzen:
  Schraube, Mutter, Werkzeugprofil, GoPro-Laschen und LEGO-Noppen.
  Gewollte Klemmung von unbeabsichtigten Kollisionen unterscheiden.
- Verrundungen und Übergänge können neue Überhänge erzeugen. Die fertige
  Geometrie prüfen; nicht nur den Winkel des ursprünglichen Skizzenprofils.
- STEP und STL wie in AGENTS.md vorgegeben exportieren; nach jedem Export
  Existenz und eine Dateigröße größer null prüfen. STEP erneut importieren und
  Topologie, Maße und relevante Montagefreiräume vergleichen. Beim STL auf ein
  geschlossenes Netz achten.
- Numerische Volumenabweichungen beim STEP-Rückimport gekrümmter oder getrimmter
  Flächen mit passenden Toleranzen und zusätzlichen Geometrieprüfungen bewerten.
  Einen fehlgeschlagenen Vergleich nicht allein durch größere Grenzwerte lösen.
- Quellen und Parameter im Python-Modell dokumentieren, Exporte in
  `projekte/<projektname>/exports/`, Ansichten und Vergleiche in dessen `previews/`
  ablegen. Importierte Originale in dessen `source_models/` erhalten.
  Prüfergebnisse bei Bedarf als JSON neben den Exporten speichern.

## Lokale Referenzen

- [Fertige Adapterfassung und Weiterbearbeitung der Benutzer-STEP](projekte/lego_gopro_adapter/finish_lego_gopro_adapter.py)
- [Rippenaufbau und Vergleich der Brückenspannweiten](projekte/lego_gopro_adapter/analyze_lego_gopro_ribs.py)
- [Adapter-Grundmaße und Montageprüfung](projekte/lego_gopro_adapter/lego_gopro_adapter.py)
- [Pedal-Endkappe mit T40-Aufnahme und Gewinde](projekte/pedal_endkappe/pedal_end_cap.py)
- [Geometrie- und Passungsprüfungen der Endkappe](projekte/pedal_endkappe/test_pedal_end_cap.py)

Neue bestätigte Druck- und Montageerfahrungen hier mit Datum und Projekt ergänzen.
Dabei zwischen Nutzerbestätigung, CAD-Prüfung und noch ungetesteter Annahme
unterscheiden. Veraltete Empfehlungen bei neuen Erkenntnissen berichtigen.

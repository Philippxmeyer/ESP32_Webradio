# Spotify auf dem ESP32-Webradio

Die Spotify-Wiedergabe verwendet eine **Spotify-Connect-Bridge auf einem
dauerhaft laufenden Linux-Rechner**, zum Beispiel einem Raspberry Pi.
Die bestehende Firmware spielt deren lokalen MP3-Stream ab. Das funktioniert
mit dem vorhandenen ESP32- und ESP32-S3-Audiopfad, Mono/Stereo, Stummschaltung
und der gespeicherten Senderliste.

```text
Spotify-App -- Spotify Connect --> librespot auf Raspberry Pi/PC
                                      |
                                PCM -> FFmpeg -> HTTP-MP3
                                                   |
                                       ESP32 -> I2S -> Lautsprecher
```

## Voraussetzungen und Zugang

- Spotify-Premium-Konto und angemeldete Spotify-App auf Smartphone oder PC.
- Raspberry Pi/PC mit Linux (Little Endian), Python 3.9+, FFmpeg mit
  `libmp3lame` und librespot 0.8.0 mit Pipe-Ausgabe und `libmdns`.
- App, Bridge und Radio im selben Heimnetz; Internetzugang fuer App/Bridge.
  Bei der ersten Verbindung die native Spotify-App verwenden.
- Eine feste LAN-IP bzw. DHCP-Reservierung fuer den Bridge-Rechner.

**Die Anmeldung erfolgt in der Spotify-App:** Unter „Mit einem Geraet verbinden“
die Bridge **Webradio** auswaehlen. Der ESP32 benoetigt weder Spotify-Passwort
noch Client-ID, Client-Secret, Developer-App oder einen manuell kopierten Token.
librespot speichert wiederverwendbare Anmeldedaten im Cache des Linux-Benutzers.
Dieser Ordner liegt ausserhalb des Projekts und wird mit Modus 0700 angelegt.
Nicht weitergeben oder ins Repository uebernehmen.

librespot ist ein unabhaengiger Spotify-Client. Die Anbindung ist keine
zertifizierte Spotify-Firmware; Spotify-Aenderungen koennen Aktualisierungen
von librespot erfordern. Premium und Discovery-Anmeldung sind in der
[librespot-Dokumentation](https://github.com/librespot-org/librespot/wiki/Options#authentication)
beschrieben. Spotify-Weblinks wie `https://open.spotify.com/track/...` oder
`spotify:playlist:...` enthalten keinen vom Radio abspielbaren Audiostream.

## 1. Bridge installieren und starten

Alle folgenden Befehle **auf dem Linux-Rechner**, im Sketch-Verzeichnis mit
`ESP32_Webradio.ino` ausfuehren.

Python und FFmpeg auf Raspberry Pi OS/Debian installieren:

```bash
sudo apt-get update
sudo apt-get install python3 ffmpeg build-essential pkg-config libssl-dev
```

Fuer librespot eine aktuelle Rust-Umgebung mit Cargo installieren, wie in der
[offiziellen Bauanleitung](https://github.com/librespot-org/librespot/blob/v0.8.0/COMPILING.md)
beschrieben (Version 0.8.0 benoetigt mindestens Rust 1.85).
Danach die festgelegte Version mit dem reinen Rust-Discovery-Backend bauen:

```bash
cargo install librespot --version 0.8.0 --locked --no-default-features --features native-tls,with-libmdns
"$HOME/.cargo/bin/librespot" --version
ffmpeg -hide_banner -h encoder=libmp3lame
```

Die Pipe-Ausgabe ist in librespot auch ohne ein zusaetzliches Audiobackend
enthalten; die Bridge benoetigt keine Soundkarte am Raspberry Pi.

Bridge im Terminal starten und laufen lassen:

```bash
python3 tools/spotify_bridge.py --librespot "$HOME/.cargo/bin/librespot" --name Webradio
```

Standard: TCP-Port **8090**, MP3 mit **128 kBit/s**, 44,1 kHz, Stereo.
Die Stream-Adresse lautet beispielsweise
`http://192.168.1.50:8090/spotify.mp3`, wenn der Rechner die LAN-IP
`192.168.1.50` besitzt. Mit `hostname -I` die passende LAN-IP ermitteln.
**Die IP des Bridge-Rechners verwenden, nicht die des ESP32; kein localhost
oder 127.0.0.1.** Eine IP ist hier zuverlaessiger als ein `.local`-Name im Decoder.

Weitere Optionen zeigt `python3 tools/spotify_bridge.py --help`.
Beispiel mit anderem Port und Cache:

```bash
python3 tools/spotify_bridge.py --librespot "$HOME/.cargo/bin/librespot" --port 8091 --name "Radio Kueche" --cache "$HOME/.local/state/radio-kueche-spotify"
```

Jede Bridge-Instanz braucht einen eigenen HTTP-Port und Cache.
Ein bereits laufendes Raspotify/librespot darf denselben Geraetenamen nicht
parallel verwenden; die hier gestartete Instanz liefert den Audiostream.

## 2. Spotify am Radio einrichten

1. Aktuelle Firmware mit der erweiterten Weboberflaeche kompilieren/hochladen.
   Ein bereits vorhandener Sketch kann die Bridge auch direkt ueber
   **Sender hinzufuegen** verwenden.
2. `http://webradio.local/` bzw. den eingestellten Hostnamen oder die IP des
   ESP32 im Browser oeffnen. Die Weboberflaeche benoetigt keinen Login im Heimnetz.
3. **Spotify einrichten** oeffnen und die Stream-URL der Bridge eingeben.
4. **Sender vorbereiten** oeffnet den Sendereditor mit **Spotify** und der
   Bridge-URL. Gewuenschte Gruppe/Position waehlen, **Uebernehmen**, dann
   **Aenderungen speichern**. Erst damit liegt der Eintrag dauerhaft im NVS.
   Ein Eintrag mit derselben URL wird zum Bearbeiten geoeffnet.
5. Am Radio kurz auf den Encoder druecken, zur gewaehlten Gruppe und zu
   **Spotify** drehen und per kurzem Druck bestaetigen.
6. In der Spotify-App Musik starten und unter **Mit einem Geraet verbinden**
   **Webradio** bzw. den eingestellten Bridge-Namen auswaehlen.

Die Bridge sendet bereits vor der ersten Spotify-Wiedergabe Stille.
Daher kann der Radio-Status „Wiedergabe“ anzeigen, obwohl in Spotify noch
kein Titel laeuft. Er bezeichnet die HTTP-Verbindung, nicht den Spotify-Status.

## 3. Taeglicher Workflow

| Aktion | Bedienung |
|---|---|
| Spotify hoeren | Am Encoder Sender Spotify waehlen; in der Spotify-App die Bridge Webradio auswaehlen |
| Titel/Playlist, Pause, Weiter/Zurueck | In der Spotify-App |
| Lautstaerke | Encoder am Radio; zusaetzlich wirkt die Spotify-Lautstaerke auf der Bridge |
| Stummschaltung | Encoder mindestens 800 ms druecken; wie bisher durch Druck/Drehung aufheben |
| Zurueck zum Internetradio | Am Encoder einen gewuenschten Radiosender bestaetigen |
| Spotify danach wieder hoeren | Erneut Sender Spotify waehlen und in der App Wiedergabe starten |
| Bridge im Terminal beenden | Strg+C |

Beim Wechsel auf einen Radiosender wird die Spotify-App **nicht automatisch
pausiert**. Bei Bedarf dort ebenfalls pausieren.
Die MP3-Uebertragung und der Audiopuffer erzeugen eine Verzoegerung von
typischerweise mehreren Sekunden; auch Pause und Lautstaerkeaenderungen
in Spotify kommen entsprechend spaeter am Lautsprecher an.
Die lokale Encoder-Lautstaerke wirkt direkt im Radio.

Der Bridge-Stream uebertraegt derzeit **keine Titel-/Interpreten-Metadaten**.
Auf dem OLED stehen der Sendername Spotify, technische Streamdaten und
gegebenenfalls „Keine Titelinfos“. Titel und Cover bleiben in der Spotify-App.

Bei Pause liefert die Bridge weiter Stille, damit Decoder und HTTP-Verbindung
bestehen bleiben. Bei Bridge-Neustart oder WLAN-Ausfall greift die vorhandene
Wiederverbindung des Radios (Wiederholintervall bis zu zehn Sekunden nach
einem gescheiterten Versuch). Nach Neustart der Bridge kann eine erneute
Geraeteauswahl in der Spotify-App notwendig sein.

## Optional: automatischer Start mit systemd

Die Vorlage `tools/webradio-spotify.service` ist ein **Benutzerdienst**.
Den absoluten Projektpfad in `ExecStart` anpassen, falls noetig.
Sie verwendet den zuvor installierten librespot unter `%h/.cargo/bin/`.

```bash
mkdir -p "$HOME/.config/systemd/user"
cp tools/webradio-spotify.service "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable --now webradio-spotify
systemctl --user status webradio-spotify
journalctl --user -u webradio-spotify -f
```

Damit der Benutzerdienst ohne interaktive Anmeldung laeuft, einmal ausfuehren:

```bash
sudo loginctl enable-linger "$USER"
```

Stoppen: `systemctl --user stop webradio-spotify`.
Dauerhaft abschalten: `systemctl --user disable --now webradio-spotify`.
Die Vorlage wird durch diese Code-Ergaenzung nicht automatisch installiert
oder aktiviert.

## Zugriff und Abmelden

Der HTTP-Stream ist fuer das vertrauenswuerdige lokale Heimnetz gedacht und
hat keinen eigenen Login. Geraete mit Zugriff auf TCP 8090 koennen mithoeren.
Keine Router-Portweiterleitung einrichten. Fuer Spotify-Discovery wird
mDNS/UDP 5353 sowie der von librespot angekuendigte lokale Connect-TCP-Port
benoetigt. Client-Isolation/Gast-WLAN/VLANs koennen die Erkennung verhindern.

Zum Kontowechsel die Bridge stoppen, den standardmaessigen Cache-Ordner
`~/.local/state/webradio-spotify` entfernen (bei `--cache` den entsprechenden
Ordner) und die Bridge neu starten. Dann in der Spotify-App mit dem neuen
Premium-Konto **Webradio** auswaehlen. Bei Nutzung des Benutzerdienstes
vorher den Dienst stoppen und danach wieder starten.
Keine Cache-Dateien, Tokens oder Passwoerter per HTTP veroeffentlichen.

## Diagnose und Abnahme

1. **Transport ohne Spotify testen:** Laufende Bridge stoppen und
   `python3 tools/spotify_bridge.py --test-tone` starten.
   Sender Spotify am Radio waehlen: Es muss ein leiser 440-Hz-Ton hoerbar sein.
   Dafuer ist kein Spotify-Konto und kein librespot erforderlich.
   Test mit Strg+C beenden, dann Bridge normal starten.
2. `curl --fail http://192.168.1.50:8090/health` muss JSON mit
   `"ready": true` und im Normalbetrieb `"mode": "spotify"` liefern.
   „ready“ prueft die lokalen Prozesse, keine erfolgreiche Spotify-Anmeldung.
3. In der nativen Spotify-App **Webradio** waehlen, Wiedergabe und Pause,
   naechsten Titel, Encoder-Lautstaerke und Stummschaltung pruefen.
4. Auf einen Radiosender und zurueck wechseln. WLAN am Radio unterbrechen,
   wiederherstellen und Wiedergabe pruefen; danach Bridge neu starten.
5. Radio neu starten: gespeicherter Spotify-Sender und Lautstaerke muessen
   erhalten bleiben.

| Problem | Pruefung |
|---|---|
| Webradio fehlt in Spotify | Bridge-Log, Premium, gleiches LAN, native App und mDNS/Client-Isolation pruefen |
| Prozess beendet sich | Terminal bzw. journalctl pruefen; librespot 0.8.0, Pipe/libmdns und FFmpeg/libmp3lame pruefen |
| Audio bleibt stumm | Richtigen Sender und Spotify-Ziel pruefen; beide Lautstaerken und Stummschaltung pruefen |
| Stream verbindet nicht | LAN-IP/Port/Firewall pruefen; /health und Testton testen; Bridge muss weiterlaufen |
| /health liefert 503 | Audio-Pipeline beendet; Log pruefen und Bridge neu starten |
| /spotify.mp3 liefert 503 | Pipeline ausgefallen oder vier gleichzeitige Hoerer erreicht |
| Aussetzer/Verzoegerung | Testton, WLAN-Empfang und seriellen Pufferfuellstand pruefen; Bridge verwendet begrenzte Warteschlangen und trennt zu langsame Hoerer |

Die Bridge haelt maximal vier gleichzeitige Stream-Verbindungen und insgesamt
zwoelf HTTP-Verbindungen. Beendete Audioprozesse fuehren zu Exitcode 1;
systemd startet dann die komplette Pipeline neu. Sie speichert keine Musikdateien.
Anmeldedaten bleiben ausschliesslich im librespot-Cache.

Entwicklerpruefung: `python3 -m unittest discover -s tests -p 'test_spotify*.py' -v`.
Der Integrationstest mit echtem FFmpeg wird uebersprungen, falls FFmpeg fehlt.

Quellen: [librespot 0.8.0](https://github.com/librespot-org/librespot/tree/v0.8.0),
[Pipe-Ausgabe](https://github.com/librespot-org/librespot/blob/v0.8.0/playback/src/audio_backend/pipe.rs),
[Zugang und Optionen](https://github.com/librespot-org/librespot/wiki/Options).

## Gepruefter Stand (14.11.2026)

- Elf automatisierte Python-Pruefungen bestanden, einschliesslich echtem FFmpeg
  (7.1.5): HTTP/MP3 mit zwei Empfaengern und erneuter Decodierung,
  Verbindungsgrenzen, langsame Empfaenger, Prozessausfall, Pausen/Stille und
  ueber mehrere Lesevorgaenge verteilte PCM-Samples.
- Chromium-Pruefung bestanden: 320/390/768/1440 Pixel ohne horizontalen
  Ueberlauf, URL-Fehler, Abbrechen, Vorbereiten/Speichern/Neuladen,
  vorhandene Bridge-Eintraege, Flashfehler und volle Senderliste.
  Ausfuehrbar mit `tests/test_spotify_ui.cjs`; benoetigt Playwright/Chromium.
  Beispiel: `npm install --prefix .build-tests/spotify playwright`, dann
  `NODE_PATH="$PWD/.build-tests/spotify/node_modules" node tests/test_spotify_ui.cjs`.
  Chromium bei Bedarf ueber die zugehoerige Playwright-CLI installieren.
  Vorschauen liegen unter `.build-tests/spotify/ui/`.
- Vollstaendige Builds mit Arduino-ESP32 3.3.12 und der vorhandenen lokalen
  Audiobibliothek, jeweils `huge_app`: ESP32 **1.504.852 Bytes Flash,
  61.016 Bytes statischer RAM**; ESP32-S3 **1.478.069 Bytes Flash,
  60.304 Bytes statischer RAM**.
- Ein Spotify-Konto wurde nicht verbunden und keine Firmware hochgeladen.
  Spotify-Login, reale Musik sowie Wiedergabe, Pause und Wiederverbindung
  am angeschlossenen Radio sind noch an Hardware zu pruefen.

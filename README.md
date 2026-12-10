# tageslaenge.py

Ein Jahresdiagramm der Tageslänge auf einer A4-Seite im Querformat: Sonnenauf- und -untergang, Dämmerung, wahrer Mittag, Tagundnachtgleichen, Sonnenwenden und Sommerzeit-Umstellungen für einen Ort und ein Jahr.

Programm: Claude.ai (Anthropic), Prompt: F. Meier

## Beispiele

**Bern 2027** (`--ort Bern --jahr 2027`):

![Tageslänge Bern 2027](beispiele/beispiel_bern.png)

**Tromsø 2027** mit Mitternachtssonne und Polarnacht (`--ort Tromsø --jahr 2027 --tz ort`):

![Tageslänge Tromsø 2027](beispiele/beispiel_tromsoe.png)

## Inhalt der Grafik

| Element | Darstellung |
|---|---|
| Sonnenauf- und -untergang, idealer Horizont (h = −0°50′) | rote, kräftige Linie |
| Bürgerliche Dämmerung (h = −6°) | gestrichelt |
| Nautische Dämmerung (h = −12°) | strichpunktiert |
| Astronomische Dämmerung (h = −18°) | fein gepunktet |
| Wahrer Mittag (Sonnenhöchststand) | orange, strichpunktiert |
| Tag / bürgerl. / naut. / astron. Dämmerung / Nacht | Flächen von Hellgelb bis Dunkelblau |
| Tagundnachtgleichen, Sonnenwenden | senkrechte Linie mit Datum und Uhrzeit, bei den Sonnenwenden zusätzlich die Tageslänge |
| Sommerzeit-Umstellungen | rote gestrichelte Linie; die Kurven springen dort um eine Stunde |
| Tageslänge am 1., 11. und 21. | Beschriftung am oberen Rand (h:mm) |

**Achsen:** Waagrecht liegt das Jahr mit allen Monaten. Graue Linien markieren den 11. und 21., dunkle Linien die Monatsgrenzen. Senkrecht steht die Uhrzeit von 0:00 (unten) bis 24:00 (oben), mit einer Linie pro Stunde.

**Kopfzeile:** Titel, Ort, Koordinaten in Grad/Minuten und die Zeitzone. Bei Orten in der Schweiz kommt die LV95-Koordinate dazu.

**Fusszeile:** Skriptname, Version, Autorenschaft, Erstellungsdatum und das Berechnungsverfahren.

Der Seitenrand beträgt 8 mm und ist damit druckersicher. Zum Drucken «Skalieren 100 %» wählen, nicht «An Seite anpassen».

## Installation

Benötigt wird Python 3.9 oder neuer und matplotlib (numpy wird automatisch mitinstalliert):

```
pip3 install -r requirements.txt
```

Unter Windows installiert die `requirements.txt` zusätzlich `tzdata` (Zeitzonen-Datenbank) und `tzlocal` (Erkennung der Systemzeitzone).

## Aufruf

```
python3 tageslaenge.py --ort Bern --jahr 2027
python3 tageslaenge.py --ort Tromsø --tz ort -o tromsoe.png
python3 tageslaenge.py --koord "46°57'N, 7°27'E" --name Bern -o bern.svg
python3 tageslaenge.py --koord "2600000 1200000" --name Bern --tz UTC
python3 tageslaenge.py --lat 46.948 --lon 7.447 --titel "Sonnenstand Bern"
python3 tageslaenge.py --liste
```

### Optionen

| Option | Bedeutung | Standard |
|---|---|---|
| `--ort NAME` | Ortsname, siehe «Ortssuche» | – |
| `--koord TEXT` | Koordinate als Text, siehe «Koordinatenformate» | – |
| `--lat`, `--lon` | Breite und Länge einzeln, dezimal oder in Grad/Min/Sek | – |
| `--name TEXT` | Ortsbezeichnung im Titel | gefundener Name bzw. Koordinate |
| `--jahr JJJJ` | Jahr (bestimmt Schaltjahr und Sommerzeit) | laufendes Jahr |
| `--tz ZONE` | Zeitzone, z. B. `Europe/Zurich`, `UTC`; `ort` = Zeitzone aus der Ortsliste | Zeitzone des Systems |
| `--titel TEXT` | Titel der Grafik | `Tageslänge <Jahr>` |
| `-o`, `--datei` | Ausgabedatei; das Format ergibt sich aus der Endung `.pdf`, `.png` oder `.svg` | `Tageslaenge_<Ort>_<Jahr>.pdf` |
| `--dpi N` | Auflösung für PNG | 300 |
| `--dienst` | Ortssuche: `auto`, `liste`, `nominatim`, `swisstopo` | `auto` |
| `--liste` | eingebaute Ortsliste anzeigen | – |
| `--version`, `--help` | Version bzw. Hilfe | – |

Der Ort wird entweder mit `--ort`, mit `--koord` oder mit `--lat` und `--lon` angegeben.

### Koordinatenformate

Breite zuerst; Norden und Osten sind positiv:

```
46.948, 7.447
46,948, 7,447
46°57'N 7°27'E
46 56 53 N, 7 26 51 E
33°52'S, 151°12'O            (O = Ost)
-33.87; 151.21
```

Schweizer Landeskoordinaten (Ost vor Nord, Hochkommas erlaubt):

```
2600000 1200000              (LV95)
2'600'000 / 1'200'000        (LV95)
600000 200000                (LV03)
```

### Ortssuche

Mit `--dienst auto` wird in dieser Reihenfolge gesucht:

1. **Eingebaute Liste** mit rund 60 Orten in der Schweiz, in Europa und weltweit; Schreibvarianten wie Genf/Genève/Geneva werden erkannt. Funktioniert offline, und nur hier ist auch die Zeitzone hinterlegt (`--tz ort`).
2. **OpenStreetMap Nominatim** – weltweit, ohne Anmeldung, höchstens eine Anfrage pro Sekunde.
3. **swisstopo GeoAdmin** – Schweizer Gemeinden und Ortsnamen; gezielt mit `--dienst swisstopo`.

Bricht die Online-Suche auf dem Mac mit einem Zertifikatsfehler ab und stammt Python vom Installer von python.org, einmal «Install Certificates.command» im Python-Ordner unter Programme ausführen.

### Zeitzone und Sommerzeit

Ohne `--tz` verwendet das Programm die Zeitzone des Systems (auf dem Mac aus `/etc/localtime`). Die Sommerzeit-Regeln stammen aus der Zeitzonen-Datenbank. Bei `UTC` und bei Zonen ohne Sommerzeit gibt es keinen Sprung.

## Berechnung

- **Sonnenstand:** NOAA-Algorithmus nach J. Meeus, Genauigkeit etwa ±1 Minute.
- **Auf- und Untergang:** Sonnenmitte bei −0°50′, das heisst Standardrefraktion und Sonnenradius bei idealem Horizont. Höhe über Meer und Geländerelief werden nicht berücksichtigt.
- **Tagundnachtgleichen und Sonnenwenden:** Meeus, «Astronomical Algorithms», Kapitel 27, mit ΔT-Korrektur. Die Abweichung zum US Naval Observatory liegt bei etwa einer Minute.
- **Polargebiete:** Mitternachtssonne, Polarnacht und Dämmerung, die nie endet, werden korrekt dargestellt. Die Kurven sind dort unterbrochen, die Tageslänge beträgt 24:00 bzw. 0:00.
- **Südhalbkugel:** Die Bezeichnungen der Jahreszeitenpunkte werden vertauscht (März = Herbst-Tagundnachtgleiche).

## Lizenz und Autorenschaft

Das Programm wurde von Claude.ai (Anthropic) nach einem Prompt von F. Meier erstellt.

MIT-Lizenz, Copyright (c) 2026 F. Meier – siehe [LICENSE](LICENSE). Nutzung, Änderung und Weitergabe sind frei, sofern der Copyright- und Lizenzhinweis erhalten bleibt. Es gibt keine Gewährleistung.

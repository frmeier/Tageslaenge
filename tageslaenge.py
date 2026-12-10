#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tageslaenge.py – Jahresdiagramm von Sonnenauf-/-untergang und Dämmerung

Zeichnet für einen Ort und ein Jahr auf einer A4-Seite (quer):
  * Sonnenauf- und -untergang bei idealem Horizont (h = −0°50′)
  * Bürgerliche (−6°), nautische (−12°) und astronomische (−18°) Dämmerung
  * Wahrer Mittag (Sonnenhöchststand)
  * Tageslänge am 1., 11. und 21. jedes Monats
  * Tagundnachtgleichen, Sonnenwenden, Sommerzeit-Umstellungen

Ausgabeformat (PDF, PNG oder SVG) aus der Dateiendung.

Abhängigkeiten: Python ≥ 3.9, matplotlib (bringt numpy mit).
Unter Windows zusätzlich: pip install tzdata   (optional: tzlocal)

Beispiele:
  python3 tageslaenge.py --ort Bern --jahr 2027
  python3 tageslaenge.py --ort Tromsø --tz ort -o tromsoe.png
  python3 tageslaenge.py --koord "46°57'N, 7°27'E" --name Bern
  python3 tageslaenge.py --koord "2600000 1200000" --name "Bern (LV95)"
  python3 tageslaenge.py --lat 46.948 --lon 7.447 --tz UTC -o bern_utc.svg

Programm: Claude.ai (Anthropic), Prompt: F. Meier

SPDX-License-Identifier: MIT
Copyright (c) 2026 F. Meier – Lizenztext siehe Datei LICENSE
"""

import argparse
import calendar
import datetime as dt
import json
import math
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # pragma: no cover
    sys.exit("Fehler: Python 3.9 oder neuer wird benötigt (Modul zoneinfo).")

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import matplotlib.patheffects as pe  # noqa: E402
from matplotlib.transforms import blended_transform_factory  # noqa: E402

VERSION = "1.1.2"
AUTOR = "Programm: Claude.ai (Anthropic) · Prompt: F. Meier (https://github.com/frmeier/Tageslaenge/)"

# --------------------------------------------------------------------------
# Darstellung
# --------------------------------------------------------------------------
MM = 1 / 25.4                     # mm → Zoll
SEITE_B, SEITE_H = 297.0, 210.0   # A4 quer in mm
RAND = 8.0                        # druckersicherer Rand in mm

H_SONNE = -50.0 / 60.0            # Sonnenmitte bei Auf-/Untergang (Refraktion + Radius)
H_BUERG = -6.0
H_NAUT = -12.0
H_ASTRO = -18.0

# Flächenfarben: Index 0 = Nacht … 4 = Tag
FARBEN = ["#3b4f7a",   # Nacht
          "#6f8dbd",   # astronomische Dämmerung
          "#a3bde0",   # nautische Dämmerung
          "#d6e5f5",   # bürgerliche Dämmerung
          "#fff1a8"]   # Tag

MONATE = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun",
          "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]

# --------------------------------------------------------------------------
# Eingebaute Ortsliste: Name → (Breite, Länge, Zeitzone, [Alias…])
# --------------------------------------------------------------------------
ORTE = {
    # Schweiz
    "Zürich": (47.3769, 8.5417, "Europe/Zurich", ["Zurich", "Zuerich"]),
    "Bern": (46.9481, 7.4474, "Europe/Zurich", ["Berne"]),
    "Basel": (47.5596, 7.5886, "Europe/Zurich", ["Bâle"]),
    "Genf": (46.2044, 6.1432, "Europe/Zurich", ["Genève", "Geneva", "Geneve"]),
    "Lausanne": (46.5197, 6.6323, "Europe/Zurich", []),
    "Luzern": (47.0502, 8.3093, "Europe/Zurich", ["Lucerne"]),
    "St. Gallen": (47.4245, 9.3767, "Europe/Zurich", ["St.Gallen", "Sankt Gallen"]),
    "Winterthur": (47.5001, 8.7502, "Europe/Zurich", []),
    "Lugano": (46.0037, 8.9511, "Europe/Zurich", []),
    "Bellinzona": (46.1955, 9.0240, "Europe/Zurich", []),
    "Chur": (46.8508, 9.5320, "Europe/Zurich", []),
    "Biel": (47.1368, 7.2468, "Europe/Zurich", ["Bienne", "Biel/Bienne"]),
    "Thun": (46.7580, 7.6280, "Europe/Zurich", []),
    "Sitten": (46.2331, 7.3606, "Europe/Zurich", ["Sion"]),
    "Neuenburg": (46.9900, 6.9293, "Europe/Zurich", ["Neuchâtel", "Neuchatel"]),
    "Freiburg (CH)": (46.8065, 7.1620, "Europe/Zurich", ["Fribourg"]),
    "Schaffhausen": (47.6973, 8.6349, "Europe/Zurich", []),
    "Aarau": (47.3925, 8.0444, "Europe/Zurich", []),
    "Solothurn": (47.2088, 7.5323, "Europe/Zurich", []),
    "Zug": (47.1662, 8.5155, "Europe/Zurich", []),
    "Davos": (46.8027, 9.8360, "Europe/Zurich", []),
    "Zermatt": (46.0207, 7.7491, "Europe/Zurich", []),
    # Europa
    "Berlin": (52.5200, 13.4050, "Europe/Berlin", []),
    "München": (48.1351, 11.5820, "Europe/Berlin", ["Muenchen", "Munich"]),
    "Hamburg": (53.5511, 9.9937, "Europe/Berlin", []),
    "Wien": (48.2082, 16.3738, "Europe/Vienna", ["Vienna"]),
    "Paris": (48.8566, 2.3522, "Europe/Paris", []),
    "London": (51.5074, -0.1278, "Europe/London", []),
    "Edinburgh": (55.9533, -3.1883, "Europe/London", []),
    "Amsterdam": (52.3676, 4.9041, "Europe/Amsterdam", []),
    "Rom": (41.9028, 12.4964, "Europe/Rome", ["Roma", "Rome"]),
    "Mailand": (45.4642, 9.1900, "Europe/Rome", ["Milano", "Milan"]),
    "Madrid": (40.4168, -3.7038, "Europe/Madrid", []),
    "Lissabon": (38.7223, -9.1393, "Europe/Lisbon", ["Lisboa", "Lisbon"]),
    "Athen": (37.9838, 23.7275, "Europe/Athens", ["Athens"]),
    "Kopenhagen": (55.6761, 12.5683, "Europe/Copenhagen", ["Copenhagen"]),
    "Oslo": (59.9139, 10.7522, "Europe/Oslo", []),
    "Stockholm": (59.3293, 18.0686, "Europe/Stockholm", []),
    "Helsinki": (60.1699, 24.9384, "Europe/Helsinki", []),
    "Reykjavík": (64.1466, -21.9426, "Atlantic/Reykjavik", ["Reykjavik"]),
    "Tromsø": (69.6492, 18.9553, "Europe/Oslo", ["Tromso", "Tromsoe"]),
    "Longyearbyen": (78.2232, 15.6267, "Arctic/Longyearbyen", ["Spitzbergen"]),
    "Moskau": (55.7558, 37.6173, "Europe/Moscow", ["Moscow"]),
    "Istanbul": (41.0082, 28.9784, "Europe/Istanbul", []),
    # Welt
    "Kairo": (30.0444, 31.2357, "Africa/Cairo", ["Cairo"]),
    "Nairobi": (-1.2921, 36.8219, "Africa/Nairobi", []),
    "Kapstadt": (-33.9249, 18.4241, "Africa/Johannesburg", ["Cape Town"]),
    "New York": (40.7128, -74.0060, "America/New_York", []),
    "Los Angeles": (34.0522, -118.2437, "America/Los_Angeles", []),
    "Anchorage": (61.2181, -149.9003, "America/Anchorage", []),
    "Rio de Janeiro": (-22.9068, -43.1729, "America/Sao_Paulo", ["Rio"]),
    "Buenos Aires": (-34.6037, -58.3816, "America/Argentina/Buenos_Aires", []),
    "Ushuaia": (-54.8019, -68.3030, "America/Argentina/Ushuaia", []),
    "Tokio": (35.6762, 139.6503, "Asia/Tokyo", ["Tokyo"]),
    "Peking": (39.9042, 116.4074, "Asia/Shanghai", ["Beijing"]),
    "Singapur": (1.3521, 103.8198, "Asia/Singapore", ["Singapore"]),
    "Delhi": (28.6139, 77.2090, "Asia/Kolkata", ["New Delhi", "Neu-Delhi"]),
    "Sydney": (-33.8688, 151.2093, "Australia/Sydney", []),
    "Auckland": (-36.8485, 174.7633, "Pacific/Auckland", []),
}


def _norm(s):
    s = unicodedata.normalize("NFKD", s.strip().lower())
    return "".join(c for c in s if not unicodedata.combining(c)).replace("ø", "o")


def ort_aus_liste(name):
    n = _norm(name)
    for key, (lat, lon, tz, alias) in ORTE.items():
        if n == _norm(key) or n in (_norm(a) for a in alias):
            return key, lat, lon, tz
    return None


# --------------------------------------------------------------------------
# Ortssuche über Webservices
# --------------------------------------------------------------------------
USER_AGENT = f"tageslaenge.py/{VERSION} (Privatgebrauch)"


def _http_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def ort_nominatim(name):
    """OpenStreetMap Nominatim (weltweit, max. 1 Anfrage/s)."""
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": name, "format": "jsonv2", "limit": 1, "accept-language": "de"})
    res = _http_json(url)
    if not res:
        return None
    r = res[0]
    label = r.get("name") or r.get("display_name", name).split(",")[0]
    return label, float(r["lat"]), float(r["lon"]), None


def ort_swisstopo(name):
    """swisstopo GeoAdmin-Suche (Schweizer Gemeinden und Ortsnamen)."""
    url = "https://api3.geo.admin.ch/rest/services/api/SearchServer?" + urllib.parse.urlencode(
        {"searchText": name, "type": "locations", "origins": "gg25,gazetteer",
         "sr": "4326", "limit": 1})
    res = _http_json(url).get("results", [])
    if not res:
        return None
    a = res[0]["attrs"]
    label = re.sub(r"<[^>]+>", "", a.get("label", name)).strip()
    label = re.sub(r"\s*\([A-Z]{2}\)$", "", label)  # Kantonskürzel entfernen
    return label, float(a["lat"]), float(a["lon"]), "Europe/Zurich"


def ort_suchen(name, dienst):
    if dienst in ("auto", "liste"):
        r = ort_aus_liste(name)
        if r or dienst == "liste":
            return r, "eingebaute Liste"
    folge = {"auto": [ort_nominatim, ort_swisstopo],
             "nominatim": [ort_nominatim],
             "swisstopo": [ort_swisstopo]}[dienst]
    fehler = []
    for f in folge:
        try:
            r = f(name)
            if r:
                return r, "OpenStreetMap Nominatim" if f is ort_nominatim else "swisstopo"
        except Exception as e:  # Netzwerk, JSON …
            fehler.append(f"{f.__name__}: {e}")
    if fehler:
        print("Hinweis: Ortssuche fehlgeschlagen – " + "; ".join(fehler), file=sys.stderr)
    return None, None


# --------------------------------------------------------------------------
# Koordinaten: Einlesen (dezimal, Grad/Min/Sek, CH LV95/LV03) und Anzeige
# --------------------------------------------------------------------------
def parse_winkel(text, achse):
    """Einzelner Winkel: '46.95', '46,95', '-7.4', '46°57'N', '46 57 30 N', 'O 7°26.8''."""
    t = text.strip().upper()
    neg = False
    m = re.search(r"[NSEWO]", t)
    if m:
        h = m.group(0)
        if achse == "lat" and h not in "NS" or achse == "lon" and h not in "EWO":
            raise ValueError(f"Himmelsrichtung '{h}' passt nicht zu {'Breite' if achse == 'lat' else 'Länge'}")
        neg = h in "SW"
        t = re.sub(r"[NSEWO]", " ", t)
    t = t.strip()
    if t.startswith("-"):
        neg = not neg
        t = t[1:]
    t = t.lstrip("+")
    zahlen = re.findall(r"\d+(?:[.,]\d+)?", t)
    if not 1 <= len(zahlen) <= 3:
        raise ValueError(f"Winkel '{text}' nicht lesbar")
    w = [float(z.replace(",", ".")) for z in zahlen]
    wert = w[0] + (w[1] / 60 if len(w) > 1 else 0) + (w[2] / 3600 if len(w) > 2 else 0)
    if neg:
        wert = -wert
    grenze = 90 if achse == "lat" else 180
    if abs(wert) > grenze:
        raise ValueError(f"Winkel '{text}' ausserhalb ±{grenze}°")
    return wert


def ch_nach_wgs84(e, n):
    """LV95 oder LV03 → WGS84 (Näherungsformeln swisstopo, Genauigkeit ≈ 1 m)."""
    if e > 1_000_000:          # LV95
        y, x = (e - 2_600_000) / 1e6, (n - 1_200_000) / 1e6
    else:                      # LV03
        y, x = (e - 600_000) / 1e6, (n - 200_000) / 1e6
    lam = 2.6779094 + 4.728982 * y + 0.791484 * y * x + 0.1306 * y * x * x - 0.0436 * y ** 3
    phi = 16.9023892 + 3.238272 * x - 0.270978 * y * y - 0.002528 * x * x \
        - 0.0447 * y * y * x - 0.0140 * x ** 3
    return phi * 100 / 36, lam * 100 / 36


def wgs84_nach_lv95(lat, lon):
    p = (lat * 3600 - 169028.66) / 10000
    l = (lon * 3600 - 26782.5) / 10000
    e = 2600072.37 + 211455.93 * l - 10938.51 * l * p - 0.36 * l * p * p - 44.54 * l ** 3
    n = 1200147.07 + 308807.95 * p + 3745.25 * l * l + 76.63 * p * p \
        - 194.56 * l * l * p + 119.79 * p ** 3
    return e, n


def ist_in_ch(lat, lon):
    return 45.8 <= lat <= 47.85 and 5.9 <= lon <= 10.5


def parse_koord(text):
    """'lat, lon' in beliebigem Winkelformat oder CH-Koordinaten 'E N' (LV95/LV03)."""
    t = text.strip()
    # CH-Koordinaten: zwei grosse Zahlen, keine Grad-/Richtungszeichen
    if not re.search(r"[°NSEWOnsewo]", t):
        sauber = re.sub(r"(?<=\d)['’_](?=\d)", "", t)
        zahlen = re.findall(r"\d+(?:\.\d+)?", sauber)
        if len(zahlen) == 2 and all(float(z) > 1000 for z in zahlen):
            a, b = map(float, zahlen)
            e, n = (a, b) if a > b else (b, a)   # E ist immer grösser als N
            ok95 = 2_480_000 <= e <= 2_840_000 and 1_070_000 <= n <= 1_300_000
            ok03 = 480_000 <= e <= 840_000 and 70_000 <= n <= 300_000
            if not (ok95 or ok03):
                raise ValueError("CH-Koordinaten ausserhalb des LV95/LV03-Bereichs")
            return ch_nach_wgs84(e, n)
    # zwei Winkel trennen
    if ";" in t:
        teile = t.split(";")
    elif t.count(",") == 1:
        teile = t.split(",")
    elif re.search(r",\s+", t):
        teile = re.split(r",\s+", t, maxsplit=1)
    elif re.search(r"[NSns]", t):
        m = re.search(r"[NSns]", t)
        if m.start() == 0 or not t[:m.start()].strip():   # 'N 46 57 E 7 27'
            m2 = re.search(r"[EWOewo]", t)
            teile = [t[:m2.start()], t[m2.start():]]
        else:
            teile = [t[:m.end()], t[m.end():]]
    else:
        teile = t.split()
        if len(teile) != 2:
            raise ValueError(f"Koordinate '{text}' nicht eindeutig – bitte 'Breite, Länge' angeben")
    if len(teile) != 2:
        raise ValueError(f"Koordinate '{text}' nicht lesbar")
    return parse_winkel(teile[0], "lat"), parse_winkel(teile[1], "lon")


def fmt_gm(wert, achse):
    """Grad/Minuten-Anzeige, z. B. 46°57′ N."""
    h = ("N" if wert >= 0 else "S") if achse == "lat" else ("E" if wert >= 0 else "W")
    m_tot = round(abs(wert) * 60)
    return f"{m_tot // 60}°{m_tot % 60:02d}′ {h}"


# --------------------------------------------------------------------------
# Zeitzone
# --------------------------------------------------------------------------
def lokale_zeitzone():
    tzname = os.environ.get("TZ", "").lstrip(":")
    if tzname:
        try:
            ZoneInfo(tzname)
            return tzname
        except Exception:
            pass
    try:  # macOS / Linux: /etc/localtime → …/zoneinfo/Europe/Zurich
        ziel = os.path.realpath("/etc/localtime")
        if "zoneinfo/" in ziel:
            name = ziel.split("zoneinfo/", 1)[1]
            ZoneInfo(name)
            return name
    except Exception:
        pass
    try:  # Windows: optional über tzlocal
        import tzlocal
        return str(tzlocal.get_localzone_name())
    except Exception:
        pass
    print("Hinweis: lokale Zeitzone nicht ermittelbar, verwende UTC (Option --tz).",
          file=sys.stderr)
    return "UTC"


def lade_zone(name):
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        extra = " Unter Windows zuerst 'pip install tzdata' ausführen." if os.name == "nt" else ""
        sys.exit(f"Fehler: Zeitzone '{name}' unbekannt.{extra}")


# --------------------------------------------------------------------------
# Sonnenstand (NOAA-Algorithmus nach Meeus, Genauigkeit ≈ 1 Minute)
# --------------------------------------------------------------------------
def sonne(jd):
    """Deklination [rad], Zeitgleichung [min], scheinbare ekliptikale Länge [°]."""
    T = (jd - 2451545.0) / 36525.0
    L0 = np.mod(280.46646 + T * (36000.76983 + T * 0.0003032), 360.0)
    M = np.radians(357.52911 + T * (35999.05029 - 0.0001537 * T))
    e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T)
    C = (np.sin(M) * (1.914602 - T * (0.004817 + 0.000014 * T))
         + np.sin(2 * M) * (0.019993 - 0.000101 * T) + np.sin(3 * M) * 0.000289)
    om = np.radians(125.04 - 1934.136 * T)
    lam = L0 + C - 0.00569 - 0.00478 * np.sin(om)
    eps0 = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60
    eps = np.radians(eps0 + 0.00256 * np.cos(om))
    dek = np.arcsin(np.sin(eps) * np.sin(np.radians(lam)))
    y = np.tan(eps / 2) ** 2
    L0r = np.radians(L0)
    zgl = 4 * np.degrees(y * np.sin(2 * L0r) - 2 * e * np.sin(M)
                         + 4 * e * y * np.sin(M) * np.cos(2 * L0r)
                         - 0.5 * y * y * np.sin(4 * L0r) - 1.25 * e * e * np.sin(2 * M))
    return dek, zgl, np.mod(lam, 360.0)


def jd_aus_ts(ts):
    return ts / 86400.0 + 2440587.5


def hoehe(ts, lat, lon):
    """Geometrische Sonnenhöhe [°] zum UTC-Zeitstempel ts (Sekunden)."""
    dek, zgl, _ = sonne(jd_aus_ts(ts))
    wahre_zeit = np.mod(ts, 86400.0) / 60.0 + zgl + 4.0 * lon
    ha = np.radians(wahre_zeit / 4.0 - 180.0)
    la = math.radians(lat)
    cz = math.sin(la) * np.sin(dek) + math.cos(la) * np.cos(dek) * np.cos(ha)
    return np.degrees(np.arcsin(np.clip(cz, -1.0, 1.0)))


_MEEUS_A = [485, 203, 199, 182, 156, 136, 77, 74, 70, 58, 52, 50, 45, 44, 29, 18, 17, 16,
            14, 12, 12, 12, 9, 8]
_MEEUS_B = [324.96, 337.23, 342.08, 27.85, 73.14, 171.52, 222.54, 296.72, 243.58, 119.81,
            297.17, 21.02, 247.54, 325.15, 60.93, 155.12, 288.79, 198.04, 199.76, 95.39,
            287.11, 320.81, 227.73, 15.45]
_MEEUS_C = [1934.136, 32964.467, 20.186, 445267.112, 45036.886, 22518.443, 65928.934,
            3034.906, 9037.513, 33718.147, 150.678, 2281.226, 29929.562, 31555.956, 4443.417,
            67555.328, 4562.452, 62894.029, 31436.921, 14577.848, 31931.756, 34777.259,
            1222.114, 16859.074]
_MEEUS_JDE0 = {0: (2451623.80984, 365242.37404, 0.05169, -0.00411, -0.00057),
               90: (2451716.56767, 365241.62603, 0.00325, 0.00888, -0.00030),
               180: (2451810.21715, 365242.01767, -0.11575, 0.00337, 0.00078),
               270: (2451900.05952, 365242.74049, -0.06223, -0.00823, 0.00032)}


def jahrpunkt_ts(jahr, ziel):
    """Tagundnachtgleiche/Sonnenwende nach Meeus, Kap. 27 (ca. 1 min) -> UTC-Zeitstempel."""
    Y = (jahr - 2000) / 1000.0
    k = _MEEUS_JDE0[ziel]
    jde0 = k[0] + k[1] * Y + k[2] * Y ** 2 + k[3] * Y ** 3 + k[4] * Y ** 4
    T = (jde0 - 2451545.0) / 36525.0
    W = math.radians(35999.373 * T - 2.47)
    dl = 1 + 0.0334 * math.cos(W) + 0.0007 * math.cos(2 * W)
    S = sum(a * math.cos(math.radians(b + c * T))
            for a, b, c in zip(_MEEUS_A, _MEEUS_B, _MEEUS_C))
    jde = jde0 + 0.00001 * S / dl
    t = jahr - 2000                                  # Delta T (TT - UT), Espenak/Meeus
    delta_t = 62.92 + 0.32217 * t + 0.005589 * t * t if 2005 <= jahr <= 2050 else 69.0
    return (jde - 2440587.5) * 86400.0 - delta_t


# --------------------------------------------------------------------------
# Berechnung für das ganze Jahr
# --------------------------------------------------------------------------
STUFEN = [H_SONNE, H_BUERG, H_NAUT, H_ASTRO]


def berechne(jahr, lat, lon, tz):
    n = 366 if calendar.isleap(jahr) else 365
    tage = [dt.date(jahr, 1, 1) + dt.timedelta(i) for i in range(n)]
    utc0 = np.array([calendar.timegm(d.timetuple()) for d in tage], dtype=float)

    # wahrer Mittag (UTC), zweimal verfeinert
    mittag = utc0 + (12.0 - lon / 15.0) * 3600.0
    for _ in range(2):
        _, zgl, _ = sonne(jd_aus_ts(mittag))
        mittag = utc0 + (720.0 - 4.0 * lon - zgl) * 60.0

    # Minutenraster ±12 h um den wahren Mittag
    off = np.arange(-720, 721) * 60.0
    tt = mittag[:, None] + off[None, :]
    E = hoehe(tt, lat, lon)
    mi = 720

    def wand(ts):
        """UTC-Zeitstempel → Uhrzeit in Stunden (Zeitzone tz)."""
        d = dt.datetime.fromtimestamp(ts, tz)
        return d.hour + d.minute / 60.0 + d.second / 3600.0

    ereignisse = {}
    for h in STUFEN:
        auf = np.full(n, np.nan)
        unter = np.full(n, np.nan)
        dauer = np.zeros(n)
        for i in range(n):
            s = E[i] - h
            if s[mi] <= 0:          # Sonne erreicht die Höhe nicht
                continue
            vor = np.where((s[:mi] <= 0) & (s[1:mi + 1] > 0))[0]
            nach = np.where((s[mi:-1] > 0) & (s[mi + 1:] <= 0))[0] + mi
            if len(vor):
                k = vor[-1]
                t_auf = tt[i, k] + (-s[k]) / (s[k + 1] - s[k]) * 60.0
                auf[i] = wand(t_auf)
            else:
                t_auf = tt[i, 0]
            if len(nach):
                k = nach[0]
                t_unter = tt[i, k] + s[k] / (s[k] - s[k + 1]) * 60.0
                unter[i] = wand(t_unter)
            else:
                t_unter = tt[i, -1]
            dauer[i] = (t_unter - t_auf) / 3600.0
        ereignisse[h] = (auf, unter, dauer)

    mittag_wand = np.array([wand(t) for t in mittag])
    offset = np.array([dt.datetime.fromtimestamp(t, tz).utcoffset().total_seconds()
                       for t in mittag])

    # Flächenraster in Uhrzeit (Minutenmitte), Sommerzeit stundenweise berücksichtigt
    minuten = np.arange(1440) + 0.5
    ts_raster = np.empty((n, 1440))
    for i, d in enumerate(tage):
        offs_h = np.array([dt.datetime(d.year, d.month, d.day, hh, tzinfo=tz)
                           .utcoffset().total_seconds() for hh in range(24)])
        ts_raster[i] = utc0[i] + minuten * 60.0 - offs_h[(minuten // 60).astype(int)]
    Er = hoehe(ts_raster, lat, lon)
    kat = sum((Er > h).astype(int) for h in STUFEN)  # 0 = Nacht … 4 = Tag

    # Tagundnachtgleichen / Sonnenwenden
    nord = lat >= 0
    namen = {0: ("Frühlings-Tagundnachtgleiche" if nord else "Herbst-Tagundnachtgleiche", 3, 20),
             90: ("Sommersonnenwende" if nord else "Wintersonnenwende", 6, 21),
             180: ("Herbst-Tagundnachtgleiche" if nord else "Frühlings-Tagundnachtgleiche", 9, 22),
             270: ("Wintersonnenwende" if nord else "Sommersonnenwende", 12, 21)}
    jahrpunkte = []
    start_lokal = dt.datetime(jahr, 1, 1, tzinfo=tz)
    for ziel, (name, _mo, _ta) in namen.items():
        ts = jahrpunkt_ts(jahr, ziel)
        lok = dt.datetime.fromtimestamp(ts, tz)
        x = (lok - start_lokal).total_seconds() / 86400.0
        jahrpunkte.append((ziel, name, lok, x))

    # Sommerzeit-Umstellungen
    umstellungen = []
    for i in range(1, n):
        if offset[i] != offset[i - 1]:
            d = tage[i]
            mittag_lok = dt.datetime(d.year, d.month, d.day, 12, tzinfo=tz)
            beginn = (mittag_lok.dst() or dt.timedelta(0)) > dt.timedelta(0)
            umstellungen.append((i, d, beginn, (offset[i] - offset[i - 1]) / 3600.0))

    return dict(n=n, tage=tage, ereignisse=ereignisse, mittag=mittag_wand,
                offset=offset, kat=kat, jahrpunkte=jahrpunkte, umstellungen=umstellungen)


# --------------------------------------------------------------------------
# Zeichnen
# --------------------------------------------------------------------------
def kurve_mit_luecken(werte, offset):
    """Linie bei Sommerzeit-Sprung, fehlenden Werten und Mitternachtsübergang unterbrechen."""
    x = np.arange(len(werte)) + 0.5
    y = np.array(werte, dtype=float)
    xs, ys = [], []
    for i in range(len(y)):
        if i > 0 and (offset[i] != offset[i - 1]
                      or (not np.isnan(y[i]) and not np.isnan(y[i - 1])
                          and abs(y[i] - y[i - 1]) > 2.0)):
            xs.append(np.nan)
            ys.append(np.nan)
        xs.append(x[i])
        ys.append(y[i])
    return np.array(xs), np.array(ys)


def hhmm(stunden):
    m = int(round(stunden * 60))
    return f"{m // 60}:{m % 60:02d}"


def extrema(werte, offset, fenster=12):
    """Echte Wendepunkte einer Tageskurve (Jahr zyklisch betrachtet).

    Ein Tag gilt als Maximum bzw. Minimum, wenn er im Fenster ±fenster Tage der
    grösste bzw. kleinste Wert ist und das Fenster keine Lücke enthält
    (Sommerzeit-Sprung, fehlender Wert, Mitternachtsübergang).
    Rückgabe: Liste von (Index, 'max'/'min').
    """
    y = np.asarray(werte, dtype=float)
    n = len(y)
    # Bruch zwischen Tag i-1 und i (zyklisch)
    bruch = np.zeros(n, dtype=bool)
    for i in range(n):
        j = i - 1
        bruch[i] = (offset[i] != offset[j] or np.isnan(y[i]) or np.isnan(y[j])
                    or abs(y[i] - y[j]) > 2.0)
    res = []
    for i in range(n):
        if np.isnan(y[i]):
            continue
        idx = [(i + k) % n for k in range(-fenster, fenster + 1)]
        if any(bruch[(i + k) % n] for k in range(-fenster + 1, fenster + 1)):
            continue
        w = y[idx]
        if y[i] == w.max() and np.argmax(w) == fenster:
            res.append((i, "max"))
        elif y[i] == w.min() and np.argmin(w) == fenster:
            res.append((i, "min"))
    return res


def zeichne(daten, args, ort_name, lat, lon, tzname, tz, datei):
    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "svg.fonttype": "none"})
    fig = plt.figure(figsize=(SEITE_B * MM, SEITE_H * MM))

    def fx(mm):
        return mm / SEITE_B

    def fy(mm):
        return mm / SEITE_H

    ax_l, ax_r = RAND + 13.0, SEITE_B - RAND - 9.0
    ax_u, ax_o = RAND + 31.0, SEITE_H - RAND - 24.0
    ax = fig.add_axes([fx(ax_l), fy(ax_u), fx(ax_r - ax_l), fy(ax_o - ax_u)])
    n = daten["n"]

    # Flächen
    cmap = ListedColormap(FARBEN)
    ax.imshow(daten["kat"].T, origin="lower", aspect="auto", cmap=cmap,
              vmin=-0.5, vmax=4.5, extent=[0, n, 0, 24], interpolation="nearest",
              zorder=0, rasterized=True)

    # Stundenlinien
    for h in range(1, 24):
        ax.axhline(h, color="#000000", lw=0.25, alpha=0.35, zorder=1)

    # Tagesmarken 1./11./21. und Monatsgrenzen
    tage = daten["tage"]
    ticks, ticklabels, laenge_lab = [], [], []
    dauer_sonne = daten["ereignisse"][H_SONNE][2]
    for i, d in enumerate(tage):
        if d.day in (1, 11, 21):
            ticks.append(i)
            ticklabels.append(str(d.day))
            laenge_lab.append(hhmm(dauer_sonne[i]))
            if d.day == 1:
                if i > 0:
                    ax.axvline(i, color="#222222", lw=0.8, zorder=2)
            else:
                ax.axvline(i, color="#555555", lw=0.35, alpha=0.7, zorder=1)

    senkrecht = []   # senkrechte Beschriftungen (für Kollisionsprüfung)

    # Sommerzeit-Umstellungen
    for i, d, beginn, delta in daten["umstellungen"]:
        ax.axvline(i, color="#b00000", lw=0.9, ls=(0, (4, 2)), zorder=3)
        text = (f"Beginn Sommerzeit {d.day}.{d.month}." if beginn
                else f"Ende Sommerzeit {d.day}.{d.month}.")
        text += f" ({delta:+.0f} h)"
        senkrecht.append(ax.text(i + 1.2, 23.85, text, rotation=90, va="top", ha="left", fontsize=6.5,
                color="#b00000", zorder=6,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.8)))

    # Tagundnachtgleichen / Sonnenwenden
    for ziel, name, lok, x in daten["jahrpunkte"]:
        ax.axvline(x, color="#6a3d00", lw=0.9, ls=(0, (1, 1.5)), zorder=3)
        txt = f"{name} {lok.day}.{lok.month}. {lok:%H:%M}"
        idx = min(int(x), n - 1)
        if ziel in (90, 270):
            txt += f" · Tageslänge {hhmm(dauer_sonne[idx])}"
        senkrecht.append(ax.text(x + 1.2, 0.15, txt, rotation=90, va="bottom", ha="left", fontsize=6.5,
                color="#4a2a00", zorder=6,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.8)))

    # Kurven
    stil = {H_SONNE: dict(color="#c03000", lw=1.8, ls="-"),
            H_BUERG: dict(color="#1d3c78", lw=1.0, ls=(0, (5, 2.5))),
            H_NAUT: dict(color="#13275a", lw=0.8, ls=(0, (6, 2, 1, 2))),
            H_ASTRO: dict(color="#ffffff", lw=0.9, ls=(0, (1, 1.8)),
                          path_effects=[pe.withStroke(linewidth=1.9, foreground="#0a1430")])}
    off = daten["offset"]
    for h in STUFEN:
        auf, unter, _ = daten["ereignisse"][h]
        for werte in (auf, unter):
            x, y = kurve_mit_luecken(werte, off)
            ax.plot(x, y, zorder=4, solid_capstyle="butt", **stil[h])
    # Extrema von Sonnenauf- und -untergang, Beschriftung jeweils im Tagbereich
    renderer = fig.canvas.get_renderer()
    ax_box = ax.get_window_extent(renderer)
    abstand = 1.0 * MM * fig.dpi          # 1 mm Mindestabstand zum Rahmen in Pixeln
    hindernisse = [t.get_window_extent(renderer) for t in senkrecht]
    auf, unter, _ = daten["ereignisse"][H_SONNE]
    for werte, richtung in ((auf, +1), (unter, -1)):
        for i, _art in extrema(werte, off):
            d = tage[i]
            x0, y0 = i + 0.5, werte[i]
            ax.plot(x0, y0, "o", ms=4.5, color=stil[H_SONNE]["color"],
                    mec="white", mew=0.6, zorder=5)
            t = ax.text(x0, y0 + richtung * 0.3, f"{d.day}.{d.month}. {hhmm(y0)}",
                        va="bottom" if richtung > 0 else "top", fontsize=6.5,
                        color="#8a2000", zorder=6)
            # zentriert, sonst links bzw. rechts vom Punkt – erste Lage ohne Überlappung
            for ha, dx in (("center", 0.0), ("right", 1.5), ("left", -1.5)):
                t.set_ha(ha)
                t.set_x(x0 + dx)
                bb = t.get_window_extent(renderer)
                innen = bb.x0 >= ax_box.x0 + abstand and bb.x1 <= ax_box.x1 - abstand
                if innen and not any(bb.overlaps(h) for h in hindernisse):
                    break
            else:  # nichts passt: zentriert lassen und unten nach innen schieben
                t.set_ha("center")
                t.set_x(x0)
            # Mindestabstand zum Rahmen sicherstellen (Pixel → Tage umrechnen)
            bb = t.get_window_extent(renderer)
            px_pro_tag = ax_box.width / n
            if bb.x0 < ax_box.x0 + abstand:
                t.set_x(t.get_position()[0] + (ax_box.x0 + abstand - bb.x0) / px_pro_tag)
            elif bb.x1 > ax_box.x1 - abstand:
                t.set_x(t.get_position()[0] - (bb.x1 - ax_box.x1 + abstand) / px_pro_tag)
            hindernisse.append(t.get_window_extent(renderer))

    x, y = kurve_mit_luecken(daten["mittag"], off)
    ax.plot(x, y, color="#e07b00", lw=1.0, ls=(0, (8, 2, 2, 2)), zorder=4)

    # Achsen
    ax.set_xlim(0, n)
    ax.set_ylim(0, 24)
    ax.set_yticks(range(25))
    ax.set_yticklabels([f"{h}:00" for h in range(25)], fontsize=7)
    ax.tick_params(axis="y", which="both", right=True, labelright=True, length=2.5)
    ax.set_xticks(ticks)
    ax.set_xticklabels(ticklabels, fontsize=6.5)
    ax.tick_params(axis="x", length=2.5, pad=1.5)
    ax.set_ylabel(f"Uhrzeit ({tzname})", fontsize=8, labelpad=2)
    trans = blended_transform_factory(ax.transData, ax.transAxes)
    for mo in range(12):
        i0 = (dt.date(daten["tage"][0].year, mo + 1, 1) - tage[0]).days
        i1 = n if mo == 11 else (dt.date(tage[0].year, mo + 2, 1) - tage[0]).days
        ax.text((i0 + i1) / 2, -0.048, MONATE[mo], transform=trans, ha="center", va="top",
                fontsize=9, fontweight="bold")

    oben = ax.secondary_xaxis("top")
    oben.set_xticks(ticks)
    oben.set_xticklabels(laenge_lab, fontsize=6, rotation=90)
    oben.tick_params(length=2.5, pad=1.2)
    oben.set_xlabel("Tageslänge (Sonnenaufgang bis -untergang, h:mm) am 1., 11. und 21.",
                    fontsize=7, labelpad=2)
    for s in ax.spines.values():
        s.set_linewidth(0.8)

    # Legende
    fl = [Patch(fc=FARBEN[4], ec="#888", lw=0.4, label="Tag"),
          Patch(fc=FARBEN[3], ec="#888", lw=0.4, label="Bürgerliche Dämmerung (0°50′ … 6°)"),
          Patch(fc=FARBEN[2], ec="#888", lw=0.4, label="Nautische Dämmerung (6° … 12°)"),
          Patch(fc=FARBEN[1], ec="#888", lw=0.4, label="Astronomische Dämmerung (12° … 18°)"),
          Patch(fc=FARBEN[0], ec="#888", lw=0.4, label="Nacht (Sonne tiefer als 18°)")]
    li = [Line2D([], [], label="Sonnenauf-/-untergang, idealer Horizont (h = −0°50′)", **stil[H_SONNE]),
          Line2D([], [], label="Bürgerliche Dämmerung (h = −6°)", **stil[H_BUERG]),
          Line2D([], [], label="Nautische Dämmerung (h = −12°)", **stil[H_NAUT]),
          Line2D([], [], label="Astronomische Dämmerung (h = −18°)", **stil[H_ASTRO]),
          Line2D([], [], color="#e07b00", lw=1.0, ls=(0, (8, 2, 2, 2)), label="Wahrer Mittag"),
          Line2D([], [], color="#6a3d00", lw=0.9, ls=(0, (1, 1.5)),
                 label="Tagundnachtgleiche / Sonnenwende"),
          ]
    if daten["umstellungen"]:
        li.append(Line2D([], [], color="#b00000", lw=0.9, ls=(0, (4, 2)),
                         label="Sommerzeit-Umstellung"))
    leg = fig.legend(handles=li + fl, loc="lower center", ncol=4, fontsize=6.5, frameon=False,
                     bbox_to_anchor=(0.5, fy(RAND + 4.0)), handlelength=3.2,
                     columnspacing=1.6, handletextpad=0.6, borderaxespad=0, labelspacing=0.35)
    leg.set_in_layout(False)

    # Kopfzeile
    titel = args.titel or f"Tageslänge {args.jahr}"
    fig.text(fx(RAND), fy(SEITE_H - RAND), titel, fontsize=16, fontweight="bold",
             ha="left", va="top")
    koord = f"{fmt_gm(lat, 'lat')}, {fmt_gm(lon, 'lon')}"
    if ist_in_ch(lat, lon):
        e, nn = wgs84_nach_lv95(lat, lon)
        e_s = f"{round(e):,}".replace(",", "'")
        n_s = f"{round(nn):,}".replace(",", "'")
        koord = f"{fmt_gm(lat, 'lat')}, {fmt_gm(lon, 'lon')}  ·  LV95 {e_s} / {n_s}"
    abk = list(dict.fromkeys(dt.datetime(args.jahr, m, 1, 12, tzinfo=tz).tzname() for m in (1, 7)))
    zone = f"Zeitzone {tzname}" + (f" ({'/'.join(abk)})" if abk and abk != [tzname] else "")
    fig.text(fx(SEITE_B - RAND), fy(SEITE_H - RAND), f"{ort_name}", fontsize=13,
             fontweight="bold", ha="right", va="top")
    fig.text(fx(SEITE_B - RAND), fy(SEITE_H - RAND - 6.5), f"{koord}  ·  {zone}",
             fontsize=8.5, ha="right", va="top")

    # Fusszeile
    skript = os.path.basename(sys.argv[0]) or "tageslaenge.py"
    heute = dt.date.today()
    fig.text(fx(RAND), fy(RAND), f"{skript} v{VERSION}  ·  {AUTOR}", fontsize=6.5,
             ha="left", va="bottom", color="#444")
    fig.text(fx(SEITE_B - RAND), fy(RAND),
             f"Erstellt {heute.day}.{heute.month}.{heute.year} · Berechnung nach NOAA/Meeus "
             f"(ca. ±1 min), idealer Horizont, Standardrefraktion",
             fontsize=6.5, ha="right", va="bottom", color="#444")

    endung = os.path.splitext(datei)[1].lower()
    fig.savefig(datei, format=endung[1:], dpi=args.dpi)
    plt.close(fig)


# --------------------------------------------------------------------------
# Hauptprogramm
# --------------------------------------------------------------------------
def main():
    p = argparse.ArgumentParser(
        description="Jahresdiagramm von Sonnenauf-/-untergang und Dämmerung (A4 quer).",
        epilog="Koordinatenformate: 46.948, 7.447 | 46°57'N 7°27'E | 46 56 53 N, 7 26 51 E | "
               "CH: 2600000 1200000 (LV95) oder 600000 200000 (LV03). "
               "Ausgabeformat aus der Dateiendung: .pdf, .png, .svg")
    g = p.add_argument_group("Ort (eine Variante wählen)")
    g.add_argument("--ort", help="Ortsname, z. B. Bern (eingebaute Liste, sonst Webservice)")
    g.add_argument("--koord", help="Koordinate als Text, z. B. \"46°57'N, 7°27'E\" oder CH-Koordinate")
    g.add_argument("--lat", help="geogr. Breite, dezimal oder Grad/Min/Sek (N positiv)")
    g.add_argument("--lon", help="geogr. Länge, dezimal oder Grad/Min/Sek (E positiv)")
    p.add_argument("--name", help="Ortsbezeichnung im Titel (übersteuert)")
    p.add_argument("--dienst", choices=["auto", "liste", "nominatim", "swisstopo"], default="auto",
                   help="Ortssuche: auto = Liste, dann Nominatim, dann swisstopo (Standard)")
    p.add_argument("--jahr", type=int, default=dt.date.today().year,
                   help="Jahr (Standard: laufendes Jahr)")
    p.add_argument("--tz", help="Zeitzone, z. B. Europe/Zurich oder UTC; 'ort' = Zeitzone aus der "
                                "Ortsliste (Standard: Zeitzone des Systems)")
    p.add_argument("--titel", help="Titel (Standard: 'Tageslänge <Jahr>')")
    p.add_argument("-o", "--datei", help="Ausgabedatei .pdf/.png/.svg "
                                         "(Standard: Tageslaenge_<Ort>_<Jahr>.pdf)")
    p.add_argument("--dpi", type=int, default=300, help="Auflösung für PNG (Standard 300)")
    p.add_argument("--liste", action="store_true", help="eingebaute Ortsliste anzeigen")
    p.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    args = p.parse_args()

    if args.liste:
        for k, (la, lo, tz, al) in ORTE.items():
            zus = f"  ({', '.join(al)})" if al else ""
            print(f"{k:<16} {fmt_gm(la, 'lat'):>11} {fmt_gm(lo, 'lon'):>12}  {tz}{zus}")
        return

    ort_tz = None
    try:
        if args.ort:
            res, quelle = ort_suchen(args.ort, args.dienst)
            if not res:
                sys.exit(f"Fehler: Ort '{args.ort}' nicht gefunden. "
                         f"Alternativ --koord oder --lat/--lon verwenden.")
            ort_name, lat, lon, ort_tz = res
            print(f"Ort: {ort_name} ({lat:.4f}, {lon:.4f}) – Quelle: {quelle}")
        elif args.koord:
            lat, lon = parse_koord(args.koord)
            ort_name = None
        elif args.lat and args.lon:
            lat, lon = parse_winkel(args.lat, "lat"), parse_winkel(args.lon, "lon")
            ort_name = None
        else:
            p.error("Ort fehlt: --ort, --koord oder --lat/--lon angeben.")
    except ValueError as e:
        sys.exit(f"Fehler: {e}")

    ort_name = args.name or ort_name or f"{fmt_gm(lat, 'lat')}, {fmt_gm(lon, 'lon')}"

    if args.tz and args.tz.lower() == "ort":
        if not ort_tz:
            sys.exit("Fehler: --tz ort geht nur mit Orten, deren Zeitzone bekannt ist "
                     "(eingebaute Liste, swisstopo).")
        tzname = ort_tz
    else:
        tzname = args.tz or lokale_zeitzone()
    tz = lade_zone(tzname)

    datei = args.datei
    if not datei:
        stamm = re.sub(r"[^\w.-]+", "_", _norm(ort_name) if args.ort or args.name else "Ort")
        datei = f"Tageslaenge_{stamm.strip('_')}_{args.jahr}.pdf"
    endung = os.path.splitext(datei)[1].lower()
    if endung not in (".pdf", ".png", ".svg"):
        sys.exit("Fehler: Dateiendung muss .pdf, .png oder .svg sein.")

    daten = berechne(args.jahr, lat, lon, tz)
    zeichne(daten, args, ort_name, lat, lon, tzname, tz, datei)
    print(f"Geschrieben: {datei}")


if __name__ == "__main__":
    main()

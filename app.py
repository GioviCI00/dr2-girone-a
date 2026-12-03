import base64

import html as html_lib

import json

import os

import re

from pathlib import Path

from urllib.error import HTTPError

from urllib.parse import quote

from urllib.request import Request, urlopen



import pandas as pd

import streamlit as st

import streamlit.components.v1 as components



st.set_page_config(

    page_title="DR2 Puglia — Classifiche e Calendario",

    page_icon="🏀",

    layout="wide",

)



# ==========================================

# CONFIGURAZIONE

# ==========================================



DATA_VERSION = "2026-11-28-v26-manual-standings-dnd"

OUR_TEAM = "New Virtus Basket Toritto"

HIGHLIGHT_TEAM = "AGS DIL. TORITTO"

STAFF_PASSWORD = os.environ.get("DR2_STAFF_PASSWORD", "dr2puglia")



DEFAULT_GITHUB_OWNER = "GioviCI00"

DEFAULT_GITHUB_REPO = "dr2-girone-a"

DEFAULT_GITHUB_BRANCH = "main"

GITHUB_RAW_BASE = os.environ.get(

    "DR2_GITHUB_RAW_BASE",

    f"https://raw.githubusercontent.com/{DEFAULT_GITHUB_OWNER}/{DEFAULT_GITHUB_REPO}/{DEFAULT_GITHUB_BRANCH}",

).strip()



OVERRIDES_PATH = "modifiche_partita.json"

DETAILS_PATH = "dettagli_partite.json"

STANDINGS_ORDER_PATH = "ordine_classifica.json"

LOCAL_OVERRIDES_FILE = Path(OVERRIDES_PATH)

LOCAL_DETAILS_FILE = Path(DETAILS_PATH)

LOCAL_STANDINGS_ORDER_FILE = Path(STANDINGS_ORDER_PATH)



GIRONI_TEAMS: dict[str, list[dict[str, str]]] = {

    "Girone A": [

        {"squadra": "ASD MAGIC BARI", "logo": "Magic Bari.png"},

        {"squadra": "ASD POL. BASKET BITRITTO", "logo": "basket bitritto.png"},

        {"squadra": "ASD VI.G.OR BASKET SAN SEVERO", "logo": "Vigor San Severo.png"},

        {"squadra": "ASD VIRTUS FOGGIA", "logo": "Virtus Foggia.png"},

        {"squadra": "ECOFAN CERIGNOLA MEDITERRANEA 92", "logo": "Mediterranea Cerignola.png"},

        {"squadra": "FORTITUDO BASKET APRICENA", "logo": "Fortitudo Basket Apricena.png"},

        {"squadra": "GINNASTICA ANGIULLI BARI", "logo": "Angiulli Basket Bari.png"},

        {"squadra": "PALLACANESTRO OLIMPIA CORATO", "logo": "Olimpia Corato.png"},

        {"squadra": "POL. DIL. NUOVA MATTEOTTI CORATO", "logo": "Nuova Matteotti Corato.png"},

        {"squadra": "POLISPORTIVA ORSA CAPURSO SSD ARL", "logo": "orsa capurso.png"},

        {"squadra": "AGS DIL. TORITTO", "logo": "A.G.S.D. TORITTO.png"},

    ],

    "Girone B": [

        {"squadra": "ASD ATLETICA BASKET PUTIGNANO", "logo": "Atletica Basket Putignano.png"},

        {"squadra": "ASD BASKET FASANO", "logo": "ASD Basket Fasano.png"},

        {"squadra": "ASD CLUB GIGANTI CISTERNINO", "logo": "Club Giganti Cisternino.png"},

        {"squadra": "ASD DREAM BASKET ALTAMURA", "logo": "Dream Basket Altamura.png"},

        {"squadra": "ASD MESSAPICA BASKET CEGLIE", "logo": "Messapica Bk Ceglie.png"},

        {"squadra": "ASD MURGIA BASKET SANTERAMO", "logo": "Murgia Basket Santeramo.png"},

        {"squadra": "ASD SCUOLA BASKET MARTINESE", "logo": "SBM Martina Franca.png"},

        {"squadra": "DOMITI LA PINTA BASKET PULSANO", "logo": "Domiti La Pinta ASD Pulsano.png"},

        {"squadra": "MASSERIA SEMERARO NEW SPORTING MOTTOLA", "logo": "New Sporting Mottola.png"},

        {"squadra": "POL. OLYMPIA CLUB RUTIGLIANO", "logo": "olympia rutigliano.png"},

        {"squadra": "SUPPORT_O TARANTO", "logo": "Support_o Taranto.png"},

    ],

    "Girone C": [

        {"squadra": "A.POL.DIL.AURORA BRINDISI", "logo": "Aurora Brindisi.png"},

        {"squadra": "ALL STAR BASKET FRANCAVILLA", "logo": "All Star Francavilla.png"},

        {"squadra": "ASD ASSI BASKET BRINDISI", "logo": "ASSI Brindisi.png"},

        {"squadra": "ASD BASKET TRICASE", "logo": "Basket Tricase.png"},

        {"squadra": "ASD BELLFIKA MESAGNE", "logo": "Bellfika Mesagne.png"},

        {"squadra": "ASD MAGIC GALATINA", "logo": "Magic Galatina.png"},

        {"squadra": "ASD NEW BASKET CARMIANO", "logo": "New Basket Carmiano.png"},

        {"squadra": "ASD POLISPORTIVA MANDURIA", "logo": "Basket Manduria.png"},

        {"squadra": "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", "logo": "Virtus Brindisi.png"},

        {"squadra": "DIERRE ARREDAMENTI CALIMERA BASKET", "logo": "Calimera Zero21.png"},

        {"squadra": "SENSI PALLACANESTRO LUPA LECCE", "logo": "Pallacanestro Lupa Lecce.png"},

    ],

}



TEAM_COLORS: dict[str, dict[str, str]] = {

    # Girone A

    "AGS DIL. TORITTO": {"label": "Bianco - Blu", "primary": "#f8fafc", "secondary": "#1d4ed8", "text": "#0f172a"},

    "ASD VI.G.OR BASKET SAN SEVERO": {"label": "Bianco - Rosso", "primary": "#f8fafc", "secondary": "#dc2626", "text": "#0f172a"},

    "POLISPORTIVA ORSA CAPURSO SSD ARL": {"label": "Nero - Arancione", "primary": "#111827", "secondary": "#f97316", "text": "#ffffff"},

    "ASD POL. BASKET BITRITTO": {"label": "Bianco - Verde", "primary": "#f8fafc", "secondary": "#16a34a", "text": "#0f172a"},

    "GINNASTICA ANGIULLI BARI": {"label": "Azzurro - Bianco", "primary": "#0284c7", "secondary": "#f8fafc", "text": "#ffffff"},

    "ASD MAGIC BARI": {"label": "Bianco", "primary": "#f8fafc", "secondary": "#334155", "text": "#0f172a"},

    "ECOFAN CERIGNOLA MEDITERRANEA 92": {"label": "Bianco - Azzurro", "primary": "#f8fafc", "secondary": "#0284c7", "text": "#0f172a"},

    "POL. DIL. NUOVA MATTEOTTI CORATO": {"label": "Bianco - Blu", "primary": "#f8fafc", "secondary": "#1d4ed8", "text": "#0f172a"},

    "FORTITUDO BASKET APRICENA": {"label": "Bianco - Blu", "primary": "#f8fafc", "secondary": "#1d4ed8", "text": "#0f172a"},

    "PALLACANESTRO OLIMPIA CORATO": {"label": "Bianco - Rosso", "primary": "#f8fafc", "secondary": "#dc2626", "text": "#0f172a"},

    "ASD VIRTUS FOGGIA": {"label": "Bianco - Azzurro", "primary": "#f8fafc", "secondary": "#0284c7", "text": "#0f172a"},

    # Girone B

    "ASD SCUOLA BASKET MARTINESE": {"label": "Bianco - Verde", "primary": "#f8fafc", "secondary": "#16a34a", "text": "#0f172a"},

    "POL. OLYMPIA CLUB RUTIGLIANO": {"label": "Granata - Bianco", "primary": "#881337", "secondary": "#f8fafc", "text": "#ffffff"},

    "ASD DREAM BASKET ALTAMURA": {"label": "Bianco", "primary": "#f8fafc", "secondary": "#334155", "text": "#0f172a"},

    "ASD MESSAPICA BASKET CEGLIE": {"label": "Giallo - Blu", "primary": "#facc15", "secondary": "#1d4ed8", "text": "#0f172a"},

    "ASD MURGIA BASKET SANTERAMO": {"label": "Bianco - Azzurro", "primary": "#f8fafc", "secondary": "#0284c7", "text": "#0f172a"},

    "ASD ATLETICA BASKET PUTIGNANO": {"label": "Arancione - Nero", "primary": "#ea580c", "secondary": "#111827", "text": "#ffffff"},

    "MASSERIA SEMERARO NEW SPORTING MOTTOLA": {"label": "Blu - Giallo", "primary": "#1d4ed8", "secondary": "#facc15", "text": "#ffffff"},

    "SUPPORT_O TARANTO": {"label": "Bianco - Blu", "primary": "#f8fafc", "secondary": "#1d4ed8", "text": "#0f172a"},

    "ASD CLUB GIGANTI CISTERNINO": {"label": "Giallo - Blu", "primary": "#facc15", "secondary": "#1d4ed8", "text": "#0f172a"},

    "DOMITI LA PINTA BASKET PULSANO": {"label": "Blu - Bianco", "primary": "#1d4ed8", "secondary": "#f8fafc", "text": "#ffffff"},

    "ASD BASKET FASANO": {"label": "Bianco - Azzurro", "primary": "#f8fafc", "secondary": "#0284c7", "text": "#0f172a"},

    # Girone C

    "ASD ASSI BASKET BRINDISI": {"label": "Rosso - Bianco", "primary": "#dc2626", "secondary": "#f8fafc", "text": "#ffffff"},

    "ALL STAR BASKET FRANCAVILLA": {"label": "Bianco - Arancione", "primary": "#f8fafc", "secondary": "#ea580c", "text": "#0f172a"},

    "ASD NEW BASKET CARMIANO": {"label": "Rosso - Blu", "primary": "#dc2626", "secondary": "#1d4ed8", "text": "#ffffff"},

    "ASD BASKET TRICASE": {"label": "Verde - Bianco", "primary": "#16a34a", "secondary": "#f8fafc", "text": "#ffffff"},

    "A.POL.DIL.AURORA BRINDISI": {"label": "Giallo - Blu", "primary": "#facc15", "secondary": "#1d4ed8", "text": "#0f172a"},

    "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI": {"label": "Giallo - Nero", "primary": "#facc15", "secondary": "#111827", "text": "#0f172a"},

    "ASD MAGIC GALATINA": {"label": "Bianco", "primary": "#f8fafc", "secondary": "#334155", "text": "#0f172a"},

    "ASD BELLFIKA MESAGNE": {"label": "Blu - Bianco", "primary": "#1d4ed8", "secondary": "#f8fafc", "text": "#ffffff"},

    "DIERRE ARREDAMENTI CALIMERA BASKET": {"label": "Giallo - Blu", "primary": "#facc15", "secondary": "#1d4ed8", "text": "#0f172a"},

    "ASD POLISPORTIVA MANDURIA": {"label": "Verde - Nero", "primary": "#16a34a", "secondary": "#111827", "text": "#ffffff"},

    "SENSI PALLACANESTRO LUPA LECCE": {"label": "Rosso - Giallo", "primary": "#dc2626", "secondary": "#facc15", "text": "#ffffff"},

}





def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:

    h = hex_color.strip().lstrip("#")

    if len(h) == 3:

        h = "".join(c * 2 for c in h)

    if len(h) != 6:

        return (29, 78, 216)

    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))





def _rgba(hex_color: str, alpha: float) -> str:

    r, g, b = _hex_to_rgb(hex_color)

    return f"rgba({r}, {g}, {b}, {alpha:.2f})"





def _get_team_palette(team_name: str) -> dict[str, str]:

    clean = str(team_name or "").strip()

    base = TEAM_COLORS.get(

        clean,

        {"label": "Blu - Oro", "primary": "#1d4ed8", "secondary": "#fbbf24", "text": "#ffffff"},

    )

    prim = base["primary"]

    sec = base["secondary"]

    txt = base["text"]

    is_white_prim = prim.lower() in ("#f8fafc", "#ffffff")

    rich_main = sec if is_white_prim else prim

    rich_accent = prim if is_white_prim else sec

    visible_accent = "#f8fafc" if rich_accent.lower() in ("#111827", "#334155") else rich_accent

    visible_main = "#38bdf8" if rich_main.lower() in ("#111827", "#334155") else rich_main

    return {

        "label": base["label"],

        "primary": prim,

        "secondary": sec,

        "text": txt,

        "rich_main": rich_main,

        "rich_accent": rich_accent,

        "visible_main": visible_main,

        "visible_accent": visible_accent,

    }





DEFAULT_GAMES_RAW = [

    # ==========================================

    # GIRONE A (Giornate 1-22 + Risultati G1-G3)

    # ==========================================

    ("A01_1867", "Girone A", 1, "Sab 07/11/2026 19:00", "POL. DIL. NUOVA MATTEOTTI CORATO", "PALLACANESTRO OLIMPIA CORATO", 72, 67, "Giocata"),

    ("A01_1868", "Girone A", 1, "Dom 08/11/2026 18:30", "FORTITUDO BASKET APRICENA", "ECOFAN CERIGNOLA MEDITERRANEA 92", 50, 76, "Giocata"),

    ("A01_1869", "Girone A", 1, "Dom 08/11/2026 18:00", "GINNASTICA ANGIULLI BARI", "ASD MAGIC BARI", 68, 50, "Giocata"),

    ("A01_1870", "Girone A", 1, "Sab 07/11/2026 18:30", "ASD VIRTUS FOGGIA", "POLISPORTIVA ORSA CAPURSO SSD ARL", 78, 87, "Giocata"),

    ("A01_1871", "Girone A", 1, "Dom 08/11/2026 18:30", "ASD POL. BASKET BITRITTO", "AGS DIL. TORITTO", 62, 81, "Giocata"),



    ("A02_1872", "Girone A", 2, "Sab 14/11/2026 18:00", "ASD VI.G.OR BASKET SAN SEVERO", "ASD VIRTUS FOGGIA", 69, 65, "Giocata"),

    ("A02_1873", "Girone A", 2, "Dom 15/11/2026 20:15", "PALLACANESTRO OLIMPIA CORATO", "FORTITUDO BASKET APRICENA", 50, 56, "Giocata"),

    ("A02_1874", "Girone A", 2, "Dom 15/11/2026 19:00", "ECOFAN CERIGNOLA MEDITERRANEA 92", "POL. DIL. NUOVA MATTEOTTI CORATO", 49, 59, "Giocata"),

    ("A02_1875", "Girone A", 2, "Dom 15/11/2026 19:00", "AGS DIL. TORITTO", "GINNASTICA ANGIULLI BARI", 85, 96, "Giocata"),

    ("A02_1876", "Girone A", 2, "Dom 15/11/2026 17:30", "ASD MAGIC BARI", "ASD POL. BASKET BITRITTO", 56, 48, "Giocata"),



    ("A03_1877", "Girone A", 3, "Sab 21/11/2026 19:30", "GINNASTICA ANGIULLI BARI", "ECOFAN CERIGNOLA MEDITERRANEA 92", 86, 75, "Giocata"),

    ("A03_1878", "Girone A", 3, "Dom 22/11/2026 18:30", "FORTITUDO BASKET APRICENA", "ASD MAGIC BARI", 69, 79, "Giocata"),

    ("A03_1879", "Girone A", 3, "Dom 22/11/2026 18:00", "POLISPORTIVA ORSA CAPURSO SSD ARL", "ASD VI.G.OR BASKET SAN SEVERO", 78, 75, "Giocata"),

    ("A03_1880", "Girone A", 3, "Sab 21/11/2026 19:00", "POL. DIL. NUOVA MATTEOTTI CORATO", "AGS DIL. TORITTO", 64, 77, "Giocata"),

    ("A03_1881", "Girone A", 3, "Dom 22/11/2026 18:30", "ASD POL. BASKET BITRITTO", "PALLACANESTRO OLIMPIA CORATO", 51, 50, "Giocata"),



    ("A04_1882", "Girone A", 4, "Dom 29/11/2026 17:30", "ASD MAGIC BARI", "POL. DIL. NUOVA MATTEOTTI CORATO", 0, 0, "Da giocare"),

    ("A04_1883", "Girone A", 4, "Dom 29/11/2026 19:00", "AGS DIL. TORITTO", "FORTITUDO BASKET APRICENA", 0, 0, "Da giocare"),

    ("A04_1884", "Girone A", 4, "Sab 28/11/2026 18:30", "ASD VIRTUS FOGGIA", "GINNASTICA ANGIULLI BARI", 0, 0, "Da giocare"),

    ("A04_1885", "Girone A", 4, "Dom 29/11/2026 18:00", "POLISPORTIVA ORSA CAPURSO SSD ARL", "PALLACANESTRO OLIMPIA CORATO", 0, 0, "Da giocare"),

    ("A04_1886", "Girone A", 4, "Sab 28/11/2026 19:45", "ASD VI.G.OR BASKET SAN SEVERO", "ASD POL. BASKET BITRITTO", 0, 0, "Da giocare"),



    ("A05_1887", "Girone A", 5, "Dom 06/12/2026 17:30", "ASD MAGIC BARI", "POLISPORTIVA ORSA CAPURSO SSD ARL", 0, 0, "Da giocare"),

    ("A05_1888", "Girone A", 5, "Dom 06/12/2026 19:00", "ECOFAN CERIGNOLA MEDITERRANEA 92", "AGS DIL. TORITTO", 0, 0, "Da giocare"),

    ("A05_1889", "Girone A", 5, "Dom 06/12/2026 20:15", "PALLACANESTRO OLIMPIA CORATO", "ASD VI.G.OR BASKET SAN SEVERO", 0, 0, "Da giocare"),

    ("A05_1890", "Girone A", 5, "Dom 06/12/2026 18:30", "ASD POL. BASKET BITRITTO", "ASD VIRTUS FOGGIA", 0, 0, "Da giocare"),

    ("A05_1891", "Girone A", 5, "Sab 05/12/2026 19:30", "GINNASTICA ANGIULLI BARI", "POL. DIL. NUOVA MATTEOTTI CORATO", 0, 0, "Da giocare"),



    ("A06_1892", "Girone A", 6, "Dom 13/12/2026 18:30", "FORTITUDO BASKET APRICENA", "ASD POL. BASKET BITRITTO", 0, 0, "Da giocare"),

    ("A06_1893", "Girone A", 6, "Dom 13/12/2026 20:15", "PALLACANESTRO OLIMPIA CORATO", "ASD MAGIC BARI", 0, 0, "Da giocare"),

    ("A06_1894", "Girone A", 6, "Sab 12/12/2026 19:00", "POL. DIL. NUOVA MATTEOTTI CORATO", "ASD VI.G.OR BASKET SAN SEVERO", 0, 0, "Da giocare"),

    ("A06_1895", "Girone A", 6, "Dom 13/12/2026 18:00", "POLISPORTIVA ORSA CAPURSO SSD ARL", "GINNASTICA ANGIULLI BARI", 0, 0, "Da giocare"),

    ("A06_1896", "Girone A", 6, "Gio 17/12/2026 20:00", "ASD VIRTUS FOGGIA", "ECOFAN CERIGNOLA MEDITERRANEA 92", 0, 0, "Da giocare"),



    ("A07_1897", "Girone A", 7, "Sab 19/12/2026 18:00", "ASD VI.G.OR BASKET SAN SEVERO", "FORTITUDO BASKET APRICENA", 0, 0, "Da giocare"),

    ("A07_1898", "Girone A", 7, "Dom 20/12/2026 19:00", "ECOFAN CERIGNOLA MEDITERRANEA 92", "PALLACANESTRO OLIMPIA CORATO", 0, 0, "Da giocare"),

    ("A07_1899", "Girone A", 7, "Dom 20/12/2026 18:30", "ASD POL. BASKET BITRITTO", "POL. DIL. NUOVA MATTEOTTI CORATO", 0, 0, "Da giocare"),

    ("A07_1900", "Girone A", 7, "Dom 20/12/2026 19:00", "AGS DIL. TORITTO", "POLISPORTIVA ORSA CAPURSO SSD ARL", 0, 0, "Da giocare"),

    ("A07_1901", "Girone A", 7, "Dom 20/12/2026 17:30", "ASD MAGIC BARI", "ASD VIRTUS FOGGIA", 0, 0, "Da giocare"),



    ("A08_1902", "Girone A", 8, "Dom 10/01/2027 18:30", "FORTITUDO BASKET APRICENA", "GINNASTICA ANGIULLI BARI", 0, 0, "Da giocare"),

    ("A08_1903", "Girone A", 8, "Dom 10/01/2027 19:00", "AGS DIL. TORITTO", "ASD VI.G.OR BASKET SAN SEVERO", 0, 0, "Da giocare"),

    ("A08_1904", "Girone A", 8, "Dom 10/01/2027 19:00", "ECOFAN CERIGNOLA MEDITERRANEA 92", "ASD MAGIC BARI", 0, 0, "Da giocare"),

    ("A08_1905", "Girone A", 8, "Sab 09/01/2027 19:00", "POL. DIL. NUOVA MATTEOTTI CORATO", "POLISPORTIVA ORSA CAPURSO SSD ARL", 0, 0, "Da giocare"),

    ("A08_1906", "Girone A", 8, "Dom 10/01/2027 20:15", "PALLACANESTRO OLIMPIA CORATO", "ASD VIRTUS FOGGIA", 0, 0, "Da giocare"),



    ("A09_1907", "Girone A", 9, "Sab 16/01/2027 18:00", "ASD VI.G.OR BASKET SAN SEVERO", "ASD MAGIC BARI", 0, 0, "Da giocare"),

    ("A09_1908", "Girone A", 9, "Sab 16/01/2027 18:30", "ASD VIRTUS FOGGIA", "AGS DIL. TORITTO", 0, 0, "Da giocare"),

    ("A09_1909", "Girone A", 9, "Dom 17/01/2027 18:00", "POLISPORTIVA ORSA CAPURSO SSD ARL", "ECOFAN CERIGNOLA MEDITERRANEA 92", 0, 0, "Da giocare"),

    ("A09_1910", "Girone A", 9, "Sab 16/01/2027 19:30", "GINNASTICA ANGIULLI BARI", "ASD POL. BASKET BITRITTO", 0, 0, "Da giocare"),

    ("A09_1911", "Girone A", 9, "Sab 16/01/2027 17:00", "POL. DIL. NUOVA MATTEOTTI CORATO", "FORTITUDO BASKET APRICENA", 0, 0, "Da giocare"),



    ("A10_1912", "Girone A", 10, "Dom 24/01/2027 19:00", "AGS DIL. TORITTO", "PALLACANESTRO OLIMPIA CORATO", 0, 0, "Da giocare"),

    ("A10_1913", "Girone A", 10, "Dom 24/01/2027 19:00", "ECOFAN CERIGNOLA MEDITERRANEA 92", "ASD POL. BASKET BITRITTO", 0, 0, "Da giocare"),

    ("A10_1914", "Girone A", 10, "Dom 24/01/2027 18:00", "POLISPORTIVA ORSA CAPURSO SSD ARL", "FORTITUDO BASKET APRICENA", 0, 0, "Da giocare"),

    ("A10_1915", "Girone A", 10, "Sab 23/01/2027 19:30", "GINNASTICA ANGIULLI BARI", "ASD VI.G.OR BASKET SAN SEVERO", 0, 0, "Da giocare"),

    ("A10_1916", "Girone A", 10, "Sab 23/01/2027 18:30", "ASD VIRTUS FOGGIA", "POL. DIL. NUOVA MATTEOTTI CORATO", 0, 0, "Da giocare"),



    ("A11_1917", "Girone A", 11, "Dom 31/01/2027 17:30", "ASD MAGIC BARI", "AGS DIL. TORITTO", 0, 0, "Da giocare"),

    ("A11_1918", "Girone A", 11, "Dom 31/01/2027 18:30", "ASD POL. BASKET BITRITTO", "POLISPORTIVA ORSA CAPURSO SSD ARL", 0, 0, "Da giocare"),

    ("A11_1919", "Girone A", 11, "Dom 31/01/2027 18:30", "FORTITUDO BASKET APRICENA", "ASD VIRTUS FOGGIA", 0, 0, "Da giocare"),

    ("A11_1920", "Girone A", 11, "Dom 31/01/2027 20:15", "PALLACANESTRO OLIMPIA CORATO", "GINNASTICA ANGIULLI BARI", 0, 0, "Da giocare"),

    ("A11_1921", "Girone A", 11, "Sab 30/01/2027 18:00", "ASD VI.G.OR BASKET SAN SEVERO", "ECOFAN CERIGNOLA MEDITERRANEA 92", 0, 0, "Da giocare"),



    ("A12_1922", "Girone A", 12, "Dom 07/02/2027 18:00", "POLISPORTIVA ORSA CAPURSO SSD ARL", "ASD VIRTUS FOGGIA", 0, 0, "Da giocare"),

    ("A12_1923", "Girone A", 12, "Dom 07/02/2027 19:00", "ECOFAN CERIGNOLA MEDITERRANEA 92", "FORTITUDO BASKET APRICENA", 0, 0, "Da giocare"),

    ("A12_1924", "Girone A", 12, "Dom 07/02/2027 17:30", "ASD MAGIC BARI", "GINNASTICA ANGIULLI BARI", 0, 0, "Da giocare"),

    ("A12_1925", "Girone A", 12, "Sab 06/02/2027 19:00", "AGS DIL. TORITTO", "ASD POL. BASKET BITRITTO", 0, 0, "Da giocare"),

    ("A12_1926", "Girone A", 12, "Dom 07/02/2027 20:15", "PALLACANESTRO OLIMPIA CORATO", "POL. DIL. NUOVA MATTEOTTI CORATO", 0, 0, "Da giocare"),



    ("A13_1927", "Girone A", 13, "Sab 13/02/2027 18:30", "ASD VIRTUS FOGGIA", "ASD VI.G.OR BASKET SAN SEVERO", 0, 0, "Da giocare"),

    ("A13_1928", "Girone A", 13, "Sab 13/02/2027 19:30", "GINNASTICA ANGIULLI BARI", "AGS DIL. TORITTO", 0, 0, "Da giocare"),

    ("A13_1929", "Girone A", 13, "Sab 13/02/2027 19:00", "POL. DIL. NUOVA MATTEOTTI CORATO", "ECOFAN CERIGNOLA MEDITERRANEA 92", 0, 0, "Da giocare"),

    ("A13_1930", "Girone A", 13, "Dom 14/02/2027 20:15", "ASD POL. BASKET BITRITTO", "ASD MAGIC BARI", 0, 0, "Da giocare"),

    ("A13_1931", "Girone A", 13, "Dom 14/02/2027 18:30", "FORTITUDO BASKET APRICENA", "PALLACANESTRO OLIMPIA CORATO", 0, 0, "Da giocare"),



    ("A14_1932", "Girone A", 14, "Sab 20/02/2027 18:00", "ASD VI.G.OR BASKET SAN SEVERO", "POLISPORTIVA ORSA CAPURSO SSD ARL", 0, 0, "Da giocare"),

    ("A14_1933", "Girone A", 14, "Dom 21/02/2027 19:00", "AGS DIL. TORITTO", "POL. DIL. NUOVA MATTEOTTI CORATO", 0, 0, "Da giocare"),

    ("A14_1934", "Girone A", 14, "Dom 21/02/2027 20:15", "PALLACANESTRO OLIMPIA CORATO", "ASD POL. BASKET BITRITTO", 0, 0, "Da giocare"),

    ("A14_1935", "Girone A", 14, "Dom 21/02/2027 19:00", "ECOFAN CERIGNOLA MEDITERRANEA 92", "GINNASTICA ANGIULLI BARI", 0, 0, "Da giocare"),

    ("A14_1936", "Girone A", 14, "Dom 21/02/2027 17:30", "ASD MAGIC BARI", "FORTITUDO BASKET APRICENA", 0, 0, "Da giocare"),



    ("A15_1937", "Girone A", 15, "Sab 27/02/2027 20:00", "POL. DIL. NUOVA MATTEOTTI CORATO", "ASD MAGIC BARI", 0, 0, "Da giocare"),

    ("A15_1938", "Girone A", 15, "Dom 28/02/2027 18:30", "FORTITUDO BASKET APRICENA", "AGS DIL. TORITTO", 0, 0, "Da giocare"),

    ("A15_1939", "Girone A", 15, "Dom 28/02/2027 20:15", "ASD POL. BASKET BITRITTO", "ASD VI.G.OR BASKET SAN SEVERO", 0, 0, "Da giocare"),

    ("A15_1940", "Girone A", 15, "Dom 28/02/2027 20:15", "PALLACANESTRO OLIMPIA CORATO", "POLISPORTIVA ORSA CAPURSO SSD ARL", 0, 0, "Da giocare"),

    ("A15_1941", "Girone A", 15, "Sab 27/02/2027 19:30", "GINNASTICA ANGIULLI BARI", "ASD VIRTUS FOGGIA", 0, 0, "Da giocare"),



    ("A16_1942", "Girone A", 16, "Sab 06/03/2027 18:00", "ASD VI.G.OR BASKET SAN SEVERO", "PALLACANESTRO OLIMPIA CORATO", 0, 0, "Da giocare"),

    ("A16_1943", "Girone A", 16, "Dom 07/03/2027 18:00", "POLISPORTIVA ORSA CAPURSO SSD ARL", "ASD MAGIC BARI", 0, 0, "Da giocare"),

    ("A16_1944", "Girone A", 16, "Dom 07/03/2027 19:00", "AGS DIL. TORITTO", "ECOFAN CERIGNOLA MEDITERRANEA 92", 0, 0, "Da giocare"),

    ("A16_1945", "Girone A", 16, "Sab 06/03/2027 17:00", "POL. DIL. NUOVA MATTEOTTI CORATO", "GINNASTICA ANGIULLI BARI", 0, 0, "Da giocare"),

    ("A16_1946", "Girone A", 16, "Sab 06/03/2027 18:30", "ASD VIRTUS FOGGIA", "ASD POL. BASKET BITRITTO", 0, 0, "Da giocare"),



    ("A17_1947", "Girone A", 17, "Sab 13/03/2027 19:30", "GINNASTICA ANGIULLI BARI", "POLISPORTIVA ORSA CAPURSO SSD ARL", 0, 0, "Da giocare"),

    ("A17_1948", "Girone A", 17, "Dom 14/03/2027 19:00", "ECOFAN CERIGNOLA MEDITERRANEA 92", "ASD VIRTUS FOGGIA", 0, 0, "Da giocare"),

    ("A17_1949", "Girone A", 17, "Sab 13/03/2027 18:00", "ASD VI.G.OR BASKET SAN SEVERO", "POL. DIL. NUOVA MATTEOTTI CORATO", 0, 0, "Da giocare"),

    ("A17_1950", "Girone A", 17, "Dom 14/03/2027 17:30", "ASD MAGIC BARI", "PALLACANESTRO OLIMPIA CORATO", 0, 0, "Da giocare"),

    ("A17_1951", "Girone A", 17, "Dom 14/03/2027 18:30", "ASD POL. BASKET BITRITTO", "FORTITUDO BASKET APRICENA", 0, 0, "Da giocare"),



    ("A18_1952", "Girone A", 18, "Dom 21/03/2027 18:30", "ASD VIRTUS FOGGIA", "ASD MAGIC BARI", 0, 0, "Da giocare"),

    ("A18_1953", "Girone A", 18, "Dom 21/03/2027 18:00", "POLISPORTIVA ORSA CAPURSO SSD ARL", "AGS DIL. TORITTO", 0, 0, "Da giocare"),

    ("A18_1954", "Girone A", 18, "Dom 21/03/2027 18:30", "FORTITUDO BASKET APRICENA", "ASD VI.G.OR BASKET SAN SEVERO", 0, 0, "Da giocare"),

    ("A18_1955", "Girone A", 18, "Sab 20/03/2027 19:00", "POL. DIL. NUOVA MATTEOTTI CORATO", "ASD POL. BASKET BITRITTO", 0, 0, "Da giocare"),

    ("A18_1956", "Girone A", 18, "Dom 21/03/2027 20:15", "PALLACANESTRO OLIMPIA CORATO", "ECOFAN CERIGNOLA MEDITERRANEA 92", 0, 0, "Da giocare"),



    ("A19_1957", "Girone A", 19, "Sab 03/04/2027 18:30", "ASD VIRTUS FOGGIA", "PALLACANESTRO OLIMPIA CORATO", 0, 0, "Da giocare"),

    ("A19_1958", "Girone A", 19, "Sab 03/04/2027 18:00", "ASD VI.G.OR BASKET SAN SEVERO", "AGS DIL. TORITTO", 0, 0, "Da giocare"),

    ("A19_1959", "Girone A", 19, "Dom 04/04/2027 17:30", "ASD MAGIC BARI", "ECOFAN CERIGNOLA MEDITERRANEA 92", 0, 0, "Da giocare"),

    ("A19_1960", "Girone A", 19, "Sab 03/04/2027 19:30", "GINNASTICA ANGIULLI BARI", "FORTITUDO BASKET APRICENA", 0, 0, "Da giocare"),

    ("A19_1961", "Girone A", 19, "Dom 04/04/2027 18:00", "POLISPORTIVA ORSA CAPURSO SSD ARL", "POL. DIL. NUOVA MATTEOTTI CORATO", 0, 0, "Da giocare"),



    ("A20_1962", "Girone A", 20, "Dom 11/04/2027 19:00", "ECOFAN CERIGNOLA MEDITERRANEA 92", "POLISPORTIVA ORSA CAPURSO SSD ARL", 0, 0, "Da giocare"),

    ("A20_1963", "Girone A", 20, "Dom 11/04/2027 17:30", "ASD MAGIC BARI", "ASD VI.G.OR BASKET SAN SEVERO", 0, 0, "Da giocare"),

    ("A20_1964", "Girone A", 20, "Dom 11/04/2027 18:30", "FORTITUDO BASKET APRICENA", "POL. DIL. NUOVA MATTEOTTI CORATO", 0, 0, "Da giocare"),

    ("A20_1965", "Girone A", 20, "Dom 11/04/2027 19:00", "AGS DIL. TORITTO", "ASD VIRTUS FOGGIA", 0, 0, "Da giocare"),

    ("A20_1966", "Girone A", 20, "Dom 11/04/2027 18:30", "ASD POL. BASKET BITRITTO", "GINNASTICA ANGIULLI BARI", 0, 0, "Da giocare"),



    ("A21_1967", "Girone A", 21, "Dom 18/04/2027 20:15", "PALLACANESTRO OLIMPIA CORATO", "AGS DIL. TORITTO", 0, 0, "Da giocare"),

    ("A21_1968", "Girone A", 21, "Dom 18/04/2027 18:30", "ASD POL. BASKET BITRITTO", "ECOFAN CERIGNOLA MEDITERRANEA 92", 0, 0, "Da giocare"),

    ("A21_1969", "Girone A", 21, "Sab 17/04/2027 18:00", "ASD VI.G.OR BASKET SAN SEVERO", "GINNASTICA ANGIULLI BARI", 0, 0, "Da giocare"),

    ("A21_1970", "Girone A", 21, "Dom 18/04/2027 18:30", "FORTITUDO BASKET APRICENA", "POLISPORTIVA ORSA CAPURSO SSD ARL", 0, 0, "Da giocare"),

    ("A21_1971", "Girone A", 21, "Sab 17/04/2027 19:00", "POL. DIL. NUOVA MATTEOTTI CORATO", "ASD VIRTUS FOGGIA", 0, 0, "Da giocare"),



    ("A22_1972", "Girone A", 22, "Sab 24/04/2027 18:00", "POLISPORTIVA ORSA CAPURSO SSD ARL", "ASD POL. BASKET BITRITTO", 0, 0, "Da giocare"),

    ("A22_1973", "Girone A", 22, "Dom 25/04/2027 19:00", "AGS DIL. TORITTO", "ASD MAGIC BARI", 0, 0, "Da giocare"),

    ("A22_1974", "Girone A", 22, "Dom 25/04/2027 19:00", "ECOFAN CERIGNOLA MEDITERRANEA 92", "ASD VI.G.OR BASKET SAN SEVERO", 0, 0, "Da giocare"),

    ("A22_1975", "Girone A", 22, "Sab 24/04/2027 18:30", "ASD VIRTUS FOGGIA", "FORTITUDO BASKET APRICENA", 0, 0, "Da giocare"),

    ("A22_1976", "Girone A", 22, "Sab 24/04/2027 19:30", "GINNASTICA ANGIULLI BARI", "PALLACANESTRO OLIMPIA CORATO", 0, 0, "Da giocare"),



    # ==========================================

    # GIRONE B (Giornate 1-22 + Risultati G1-G3)

    # ==========================================

    ("B01_2109", "Girone B", 1, "Sab 07/11/2026 18:45", "ASD SCUOLA BASKET MARTINESE", "ASD DREAM BASKET ALTAMURA", 41, 62, "Giocata"),

    ("B01_2110", "Girone B", 1, "Dom 08/11/2026 17:30", "ASD MURGIA BASKET SANTERAMO", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", 70, 59, "Giocata"),

    ("B01_2111", "Girone B", 1, "Dom 08/11/2026 18:00", "SUPPORT_O TARANTO", "DOMITI LA PINTA BASKET PULSANO", 71, 59, "Giocata"),

    ("B01_2112", "Girone B", 1, "Sab 07/11/2026 19:00", "ASD BASKET FASANO", "ASD ATLETICA BASKET PUTIGNANO", 49, 63, "Giocata"),

    ("B01_2113", "Girone B", 1, "Sab 07/11/2026 19:00", "ASD CLUB GIGANTI CISTERNINO", "ASD MESSAPICA BASKET CEGLIE", 69, 57, "Giocata"),



    ("B02_2114", "Girone B", 2, "Sab 14/11/2026 20:00", "ASD MESSAPICA BASKET CEGLIE", "POL. OLYMPIA CLUB RUTIGLIANO", 65, 85, "Giocata"),

    ("B02_2115", "Girone B", 2, "Dom 15/11/2026 18:00", "ASD DREAM BASKET ALTAMURA", "ASD BASKET FASANO", 66, 59, "Giocata"),

    ("B02_2116", "Girone B", 2, "Sab 14/11/2026 18:00", "ASD ATLETICA BASKET PUTIGNANO", "ASD SCUOLA BASKET MARTINESE", 55, 34, "Giocata"),

    ("B02_2117", "Girone B", 2, "Dom 15/11/2026 18:30", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", "SUPPORT_O TARANTO", 64, 55, "Giocata"),

    ("B02_2118", "Girone B", 2, "Dom 15/11/2026 18:00", "DOMITI LA PINTA BASKET PULSANO", "ASD MURGIA BASKET SANTERAMO", 59, 56, "Giocata"),



    ("B03_2119", "Girone B", 3, "Dom 22/11/2026 18:00", "ASD BASKET FASANO", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", 75, 61, "Giocata"),

    ("B03_2120", "Girone B", 3, "Sab 21/11/2026 18:45", "ASD SCUOLA BASKET MARTINESE", "DOMITI LA PINTA BASKET PULSANO", 54, 57, "Giocata"),

    ("B03_2121", "Girone B", 3, "Dom 22/11/2026 18:00", "POL. OLYMPIA CLUB RUTIGLIANO", "ASD CLUB GIGANTI CISTERNINO", 76, 54, "Giocata"),

    ("B03_2122", "Girone B", 3, "Dom 22/11/2026 18:00", "SUPPORT_O TARANTO", "ASD DREAM BASKET ALTAMURA", 65, 70, "Giocata"),

    ("B03_2123", "Girone B", 3, "Dom 22/11/2026 17:30", "ASD MURGIA BASKET SANTERAMO", "ASD ATLETICA BASKET PUTIGNANO", 54, 57, "Giocata"),



    ("B04_2124", "Girone B", 4, "Sab 28/11/2026 19:00", "ASD CLUB GIGANTI CISTERNINO", "ASD DREAM BASKET ALTAMURA", 0, 0, "Da giocare"),

    ("B04_2125", "Girone B", 4, "Sab 28/11/2026 20:00", "ASD MESSAPICA BASKET CEGLIE", "ASD MURGIA BASKET SANTERAMO", 0, 0, "Da giocare"),

    ("B04_2126", "Girone B", 4, "Dom 29/11/2026 18:00", "DOMITI LA PINTA BASKET PULSANO", "ASD BASKET FASANO", 0, 0, "Da giocare"),

    ("B04_2127", "Girone B", 4, "Dom 29/11/2026 18:30", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", "ASD SCUOLA BASKET MARTINESE", 0, 0, "Da giocare"),

    ("B04_2128", "Girone B", 4, "Dom 29/11/2026 18:00", "POL. OLYMPIA CLUB RUTIGLIANO", "SUPPORT_O TARANTO", 0, 0, "Da giocare"),



    ("B05_2129", "Girone B", 5, "Dom 06/12/2026 17:30", "ASD MURGIA BASKET SANTERAMO", "ASD SCUOLA BASKET MARTINESE", 0, 0, "Da giocare"),

    ("B05_2130", "Girone B", 5, "Gio 03/12/2026 20:30", "ASD DREAM BASKET ALTAMURA", "POL. OLYMPIA CLUB RUTIGLIANO", 0, 0, "Da giocare"),

    ("B05_2131", "Girone B", 5, "Dom 06/12/2026 18:00", "SUPPORT_O TARANTO", "ASD MESSAPICA BASKET CEGLIE", 0, 0, "Da giocare"),

    ("B05_2132", "Girone B", 5, "Dom 06/12/2026 18:30", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", "ASD CLUB GIGANTI CISTERNINO", 0, 0, "Da giocare"),

    ("B05_2133", "Girone B", 5, "Sab 05/12/2026 18:00", "ASD ATLETICA BASKET PUTIGNANO", "DOMITI LA PINTA BASKET PULSANO", 0, 0, "Da giocare"),



    ("B06_2134", "Girone B", 6, "Sab 12/12/2026 18:45", "ASD SCUOLA BASKET MARTINESE", "POL. OLYMPIA CLUB RUTIGLIANO", 0, 0, "Da giocare"),

    ("B06_2135", "Girone B", 6, "Sab 12/12/2026 19:00", "ASD BASKET FASANO", "SUPPORT_O TARANTO", 0, 0, "Da giocare"),

    ("B06_2136", "Girone B", 6, "Dom 13/12/2026 18:00", "ASD DREAM BASKET ALTAMURA", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", 0, 0, "Da giocare"),

    ("B06_2137", "Girone B", 6, "Sab 12/12/2026 20:00", "ASD MESSAPICA BASKET CEGLIE", "ASD ATLETICA BASKET PUTIGNANO", 0, 0, "Da giocare"),

    ("B06_2138", "Girone B", 6, "Sab 12/12/2026 19:00", "ASD CLUB GIGANTI CISTERNINO", "ASD MURGIA BASKET SANTERAMO", 0, 0, "Da giocare"),



    ("B07_2139", "Girone B", 7, "Sab 19/12/2026 18:00", "ASD ATLETICA BASKET PUTIGNANO", "ASD DREAM BASKET ALTAMURA", 0, 0, "Da giocare"),

    ("B07_2140", "Girone B", 7, "Dom 20/12/2026 18:30", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", "ASD MESSAPICA BASKET CEGLIE", 0, 0, "Da giocare"),

    ("B07_2141", "Girone B", 7, "Sab 19/12/2026 19:30", "DOMITI LA PINTA BASKET PULSANO", "ASD CLUB GIGANTI CISTERNINO", 0, 0, "Da giocare"),

    ("B07_2142", "Girone B", 7, "Dom 20/12/2026 18:00", "SUPPORT_O TARANTO", "ASD SCUOLA BASKET MARTINESE", 0, 0, "Da giocare"),

    ("B07_2143", "Girone B", 7, "Dom 20/12/2026 18:00", "POL. OLYMPIA CLUB RUTIGLIANO", "ASD BASKET FASANO", 0, 0, "Da giocare"),



    ("B08_2144", "Girone B", 8, "Sab 09/01/2027 19:00", "ASD BASKET FASANO", "ASD MURGIA BASKET SANTERAMO", 0, 0, "Da giocare"),

    ("B08_2145", "Girone B", 8, "Sab 09/01/2027 18:00", "ASD ATLETICA BASKET PUTIGNANO", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", 0, 0, "Da giocare"),

    ("B08_2146", "Girone B", 8, "Sab 09/01/2027 18:45", "ASD SCUOLA BASKET MARTINESE", "ASD CLUB GIGANTI CISTERNINO", 0, 0, "Da giocare"),

    ("B08_2147", "Girone B", 8, "Dom 10/01/2027 18:00", "DOMITI LA PINTA BASKET PULSANO", "POL. OLYMPIA CLUB RUTIGLIANO", 0, 0, "Da giocare"),

    ("B08_2148", "Girone B", 8, "Dom 10/01/2027 18:00", "ASD DREAM BASKET ALTAMURA", "ASD MESSAPICA BASKET CEGLIE", 0, 0, "Da giocare"),



    ("B09_2149", "Girone B", 9, "Sab 16/01/2027 20:00", "ASD MESSAPICA BASKET CEGLIE", "DOMITI LA PINTA BASKET PULSANO", 0, 0, "Da giocare"),

    ("B09_2150", "Girone B", 9, "Dom 17/01/2027 18:00", "POL. OLYMPIA CLUB RUTIGLIANO", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", 0, 0, "Da giocare"),

    ("B09_2151", "Girone B", 9, "Sab 16/01/2027 19:00", "ASD CLUB GIGANTI CISTERNINO", "ASD ATLETICA BASKET PUTIGNANO", 0, 0, "Da giocare"),

    ("B09_2152", "Girone B", 9, "Dom 17/01/2027 18:30", "ASD MURGIA BASKET SANTERAMO", "SUPPORT_O TARANTO", 0, 0, "Da giocare"),

    ("B09_2153", "Girone B", 9, "Sab 16/01/2027 18:45", "ASD SCUOLA BASKET MARTINESE", "ASD BASKET FASANO", 0, 0, "Da giocare"),



    ("B10_2154", "Girone B", 10, "Sab 23/01/2027 19:00", "ASD CLUB GIGANTI CISTERNINO", "ASD BASKET FASANO", 0, 0, "Da giocare"),

    ("B10_2155", "Girone B", 10, "Dom 24/01/2027 18:00", "DOMITI LA PINTA BASKET PULSANO", "ASD DREAM BASKET ALTAMURA", 0, 0, "Da giocare"),

    ("B10_2156", "Girone B", 10, "Sab 23/01/2027 19:30", "ASD ATLETICA BASKET PUTIGNANO", "SUPPORT_O TARANTO", 0, 0, "Da giocare"),

    ("B10_2157", "Girone B", 10, "Ven 22/01/2027 21:00", "ASD MESSAPICA BASKET CEGLIE", "ASD SCUOLA BASKET MARTINESE", 0, 0, "Da giocare"),

    ("B10_2158", "Girone B", 10, "Dom 24/01/2027 18:30", "ASD MURGIA BASKET SANTERAMO", "POL. OLYMPIA CLUB RUTIGLIANO", 0, 0, "Da giocare"),



    ("B11_2159", "Girone B", 11, "Dom 31/01/2027 18:00", "ASD DREAM BASKET ALTAMURA", "ASD MURGIA BASKET SANTERAMO", 0, 0, "Da giocare"),

    ("B11_2160", "Girone B", 11, "Dom 31/01/2027 18:00", "SUPPORT_O TARANTO", "ASD CLUB GIGANTI CISTERNINO", 0, 0, "Da giocare"),

    ("B11_2161", "Girone B", 11, "Dom 31/01/2027 18:00", "ASD BASKET FASANO", "ASD MESSAPICA BASKET CEGLIE", 0, 0, "Da giocare"),

    ("B11_2162", "Girone B", 11, "Dom 31/01/2027 18:00", "POL. OLYMPIA CLUB RUTIGLIANO", "ASD ATLETICA BASKET PUTIGNANO", 0, 0, "Da giocare"),

    ("B11_2163", "Girone B", 11, "Dom 31/01/2027 18:30", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", "DOMITI LA PINTA BASKET PULSANO", 0, 0, "Da giocare"),



    ("B12_2164", "Girone B", 12, "Sab 06/02/2027 20:00", "ASD MESSAPICA BASKET CEGLIE", "ASD CLUB GIGANTI CISTERNINO", 0, 0, "Da giocare"),

    ("B12_2165", "Girone B", 12, "Dom 07/02/2027 18:00", "DOMITI LA PINTA BASKET PULSANO", "SUPPORT_O TARANTO", 0, 0, "Da giocare"),

    ("B12_2166", "Girone B", 12, "Sab 06/02/2027 18:00", "ASD ATLETICA BASKET PUTIGNANO", "ASD BASKET FASANO", 0, 0, "Da giocare"),

    ("B12_2167", "Girone B", 12, "Dom 07/02/2027 18:30", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", "ASD MURGIA BASKET SANTERAMO", 0, 0, "Da giocare"),

    ("B12_2168", "Girone B", 12, "Dom 07/02/2027 18:00", "ASD DREAM BASKET ALTAMURA", "ASD SCUOLA BASKET MARTINESE", 0, 0, "Da giocare"),



    ("B13_2169", "Girone B", 13, "Sab 13/02/2027 19:00", "ASD BASKET FASANO", "ASD DREAM BASKET ALTAMURA", 0, 0, "Da giocare"),

    ("B13_2170", "Girone B", 13, "Dom 14/02/2027 18:30", "ASD MURGIA BASKET SANTERAMO", "DOMITI LA PINTA BASKET PULSANO", 0, 0, "Da giocare"),

    ("B13_2171", "Girone B", 13, "Sab 13/02/2027 18:45", "ASD SCUOLA BASKET MARTINESE", "ASD ATLETICA BASKET PUTIGNANO", 0, 0, "Da giocare"),

    ("B13_2172", "Girone B", 13, "Dom 14/02/2027 18:00", "POL. OLYMPIA CLUB RUTIGLIANO", "ASD MESSAPICA BASKET CEGLIE", 0, 0, "Da giocare"),

    ("B13_2173", "Girone B", 13, "Dom 14/02/2027 18:00", "SUPPORT_O TARANTO", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", 0, 0, "Da giocare"),



    ("B14_2174", "Girone B", 14, "Dom 21/02/2027 18:00", "ASD DREAM BASKET ALTAMURA", "SUPPORT_O TARANTO", 0, 0, "Da giocare"),

    ("B14_2175", "Girone B", 14, "Dom 21/02/2027 18:00", "DOMITI LA PINTA BASKET PULSANO", "ASD SCUOLA BASKET MARTINESE", 0, 0, "Da giocare"),

    ("B14_2176", "Girone B", 14, "Sab 20/02/2027 18:00", "ASD ATLETICA BASKET PUTIGNANO", "ASD MURGIA BASKET SANTERAMO", 0, 0, "Da giocare"),

    ("B14_2177", "Girone B", 14, "Sab 20/02/2027 19:00", "ASD CLUB GIGANTI CISTERNINO", "POL. OLYMPIA CLUB RUTIGLIANO", 0, 0, "Da giocare"),

    ("B14_2178", "Girone B", 14, "Dom 21/02/2027 18:30", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", "ASD BASKET FASANO", 0, 0, "Da giocare"),



    ("B15_2179", "Girone B", 15, "Dom 28/02/2027 18:30", "ASD MURGIA BASKET SANTERAMO", "ASD MESSAPICA BASKET CEGLIE", 0, 0, "Da giocare"),

    ("B15_2180", "Girone B", 15, "Sab 27/02/2027 18:45", "ASD SCUOLA BASKET MARTINESE", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", 0, 0, "Da giocare"),

    ("B15_2181", "Girone B", 15, "Dom 28/02/2027 18:00", "ASD DREAM BASKET ALTAMURA", "ASD CLUB GIGANTI CISTERNINO", 0, 0, "Da giocare"),

    ("B15_2182", "Girone B", 15, "Dom 28/02/2027 18:00", "SUPPORT_O TARANTO", "POL. OLYMPIA CLUB RUTIGLIANO", 0, 0, "Da giocare"),

    ("B15_2183", "Girone B", 15, "Dom 28/02/2027 18:00", "ASD BASKET FASANO", "DOMITI LA PINTA BASKET PULSANO", 0, 0, "Da giocare"),



    ("B16_2184", "Girone B", 16, "Dom 07/03/2027 18:00", "POL. OLYMPIA CLUB RUTIGLIANO", "ASD DREAM BASKET ALTAMURA", 0, 0, "Da giocare"),

    ("B16_2185", "Girone B", 16, "Sab 06/03/2027 18:45", "ASD SCUOLA BASKET MARTINESE", "ASD MURGIA BASKET SANTERAMO", 0, 0, "Da giocare"),

    ("B16_2186", "Girone B", 16, "Ven 05/03/2027 19:00", "ASD MESSAPICA BASKET CEGLIE", "SUPPORT_O TARANTO", 0, 0, "Da giocare"),

    ("B16_2187", "Girone B", 16, "Dom 07/03/2027 18:00", "DOMITI LA PINTA BASKET PULSANO", "ASD ATLETICA BASKET PUTIGNANO", 0, 0, "Da giocare"),

    ("B16_2188", "Girone B", 16, "Sab 06/03/2027 19:00", "ASD CLUB GIGANTI CISTERNINO", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", 0, 0, "Da giocare"),



    ("B17_2189", "Girone B", 17, "Dom 14/03/2027 18:00", "POL. OLYMPIA CLUB RUTIGLIANO", "ASD SCUOLA BASKET MARTINESE", 0, 0, "Da giocare"),

    ("B17_2190", "Girone B", 17, "Dom 14/03/2027 18:30", "ASD MURGIA BASKET SANTERAMO", "ASD CLUB GIGANTI CISTERNINO", 0, 0, "Da giocare"),

    ("B17_2191", "Girone B", 17, "Dom 14/03/2027 18:00", "SUPPORT_O TARANTO", "ASD BASKET FASANO", 0, 0, "Da giocare"),

    ("B17_2192", "Girone B", 17, "Gio 11/03/2027 21:00", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", "ASD DREAM BASKET ALTAMURA", 0, 0, "Da giocare"),

    ("B17_2193", "Girone B", 17, "Sab 13/03/2027 18:00", "ASD ATLETICA BASKET PUTIGNANO", "ASD MESSAPICA BASKET CEGLIE", 0, 0, "Da giocare"),



    ("B18_2194", "Girone B", 18, "Sab 20/03/2027 19:00", "ASD CLUB GIGANTI CISTERNINO", "DOMITI LA PINTA BASKET PULSANO", 0, 0, "Da giocare"),

    ("B18_2195", "Girone B", 18, "Sab 20/03/2027 18:45", "ASD SCUOLA BASKET MARTINESE", "SUPPORT_O TARANTO", 0, 0, "Da giocare"),

    ("B18_2196", "Girone B", 18, "Ven 19/03/2027 21:00", "ASD MESSAPICA BASKET CEGLIE", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", 0, 0, "Da giocare"),

    ("B18_2197", "Girone B", 18, "Dom 21/03/2027 18:00", "ASD BASKET FASANO", "POL. OLYMPIA CLUB RUTIGLIANO", 0, 0, "Da giocare"),

    ("B18_2198", "Girone B", 18, "Dom 21/03/2027 18:00", "ASD DREAM BASKET ALTAMURA", "ASD ATLETICA BASKET PUTIGNANO", 0, 0, "Da giocare"),



    ("B19_2199", "Girone B", 19, "Dom 04/04/2027 18:30", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", "ASD ATLETICA BASKET PUTIGNANO", 0, 0, "Da giocare"),

    ("B19_2200", "Girone B", 19, "Dom 04/04/2027 18:30", "ASD MURGIA BASKET SANTERAMO", "ASD BASKET FASANO", 0, 0, "Da giocare"),

    ("B19_2201", "Girone B", 19, "Dom 04/04/2027 18:00", "POL. OLYMPIA CLUB RUTIGLIANO", "DOMITI LA PINTA BASKET PULSANO", 0, 0, "Da giocare"),

    ("B19_2202", "Girone B", 19, "Sab 03/04/2027 20:00", "ASD MESSAPICA BASKET CEGLIE", "ASD DREAM BASKET ALTAMURA", 0, 0, "Da giocare"),

    ("B19_2203", "Girone B", 19, "Sab 03/04/2027 19:00", "ASD CLUB GIGANTI CISTERNINO", "ASD SCUOLA BASKET MARTINESE", 0, 0, "Da giocare"),



    ("B20_2204", "Girone B", 20, "Dom 11/04/2027 18:00", "DOMITI LA PINTA BASKET PULSANO", "ASD MESSAPICA BASKET CEGLIE", 0, 0, "Da giocare"),

    ("B20_2205", "Girone B", 20, "Dom 11/04/2027 18:00", "SUPPORT_O TARANTO", "ASD MURGIA BASKET SANTERAMO", 0, 0, "Da giocare"),

    ("B20_2206", "Girone B", 20, "Sab 10/04/2027 19:00", "ASD BASKET FASANO", "ASD SCUOLA BASKET MARTINESE", 0, 0, "Da giocare"),

    ("B20_2207", "Girone B", 20, "Dom 11/04/2027 18:30", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", "POL. OLYMPIA CLUB RUTIGLIANO", 0, 0, "Da giocare"),

    ("B20_2208", "Girone B", 20, "Sab 10/04/2027 18:00", "ASD ATLETICA BASKET PUTIGNANO", "ASD CLUB GIGANTI CISTERNINO", 0, 0, "Da giocare"),



    ("B21_2209", "Girone B", 21, "Dom 18/04/2027 18:00", "DOMITI LA PINTA BASKET PULSANO", "ASD DREAM BASKET ALTAMURA", 0, 0, "Da giocare"),

    ("B21_2210", "Girone B", 21, "Dom 18/04/2027 18:00", "POL. OLYMPIA CLUB RUTIGLIANO", "ASD MURGIA BASKET SANTERAMO", 0, 0, "Da giocare"),

    ("B21_2211", "Girone B", 21, "Sab 17/04/2027 18:45", "ASD SCUOLA BASKET MARTINESE", "ASD MESSAPICA BASKET CEGLIE", 0, 0, "Da giocare"),

    ("B21_2212", "Girone B", 21, "Sab 17/04/2027 19:00", "ASD CLUB GIGANTI CISTERNINO", "ASD BASKET FASANO", 0, 0, "Da giocare"),

    ("B21_2213", "Girone B", 21, "Dom 18/04/2027 18:00", "SUPPORT_O TARANTO", "ASD ATLETICA BASKET PUTIGNANO", 0, 0, "Da giocare"),



    ("B22_2214", "Girone B", 22, "Dom 25/04/2027 18:00", "DOMITI LA PINTA BASKET PULSANO", "MASSERIA SEMERARO NEW SPORTING MOTTOLA", 0, 0, "Da giocare"),

    ("B22_2215", "Girone B", 22, "Dom 25/04/2027 18:30", "ASD MURGIA BASKET SANTERAMO", "ASD DREAM BASKET ALTAMURA", 0, 0, "Da giocare"),

    ("B22_2216", "Girone B", 22, "Sab 24/04/2027 20:00", "ASD MESSAPICA BASKET CEGLIE", "ASD BASKET FASANO", 0, 0, "Da giocare"),

    ("B22_2217", "Girone B", 22, "Sab 24/04/2027 18:00", "ASD ATLETICA BASKET PUTIGNANO", "POL. OLYMPIA CLUB RUTIGLIANO", 0, 0, "Da giocare"),

    ("B22_2218", "Girone B", 22, "Sab 24/04/2027 19:00", "ASD CLUB GIGANTI CISTERNINO", "SUPPORT_O TARANTO", 0, 0, "Da giocare"),



    # ==========================================

    # GIRONE C (Giornate 1-22 + Risultati G1-G3)

    # ==========================================

    ("C01_2219", "Girone C", 1, "Dom 08/11/2026 18:00", "ASD BASKET TRICASE", "A.POL.DIL.AURORA BRINDISI", 51, 57, "Giocata"),

    ("C01_2220", "Girone C", 1, "Sab 07/11/2026 18:00", "ALL STAR BASKET FRANCAVILLA", "ASD BELLFIKA MESAGNE", 72, 67, "Giocata"),

    ("C01_2221", "Girone C", 1, "Dom 08/11/2026 18:30", "DIERRE ARREDAMENTI CALIMERA BASKET", "ASD MAGIC GALATINA", 77, 51, "Giocata"),

    ("C01_2222", "Girone C", 1, "Dom 08/11/2026 18:00", "ASD ASSI BASKET BRINDISI", "ASD NEW BASKET CARMIANO", 73, 47, "Giocata"),

    ("C01_2223", "Girone C", 1, "Dom 08/11/2026 18:30", "SENSI PALLACANESTRO LUPA LECCE", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", 91, 75, "Giocata"),



    ("C02_2224", "Girone C", 2, "Sab 14/11/2026 18:00", "ASD NEW BASKET CARMIANO", "ALL STAR BASKET FRANCAVILLA", 89, 70, "Giocata"),

    ("C02_2225", "Girone C", 2, "Sab 14/11/2026 18:30", "ASD MAGIC GALATINA", "ASD BASKET TRICASE", 100, 58, "Giocata"),

    ("C02_2226", "Girone C", 2, "Sab 14/11/2026 16:30", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", "ASD POLISPORTIVA MANDURIA", 57, 63, "Giocata"),

    ("C02_2227", "Girone C", 2, "Dom 15/11/2026 18:00", "ASD BELLFIKA MESAGNE", "ASD ASSI BASKET BRINDISI", 75, 71, "Giocata"),

    ("C02_2228", "Girone C", 2, "Sab 14/11/2026 18:00", "A.POL.DIL.AURORA BRINDISI", "DIERRE ARREDAMENTI CALIMERA BASKET", 37, 60, "Giocata"),



    ("C03_2229", "Girone C", 3, "Sab 21/11/2026 18:00", "ALL STAR BASKET FRANCAVILLA", "ASD MAGIC GALATINA", 91, 78, "Giocata"),

    ("C03_2230", "Girone C", 3, "Sab 21/11/2026 18:00", "A.POL.DIL.AURORA BRINDISI", "ASD ASSI BASKET BRINDISI", 64, 95, "Giocata"),

    ("C03_2231", "Girone C", 3, "Dom 22/11/2026 18:30", "DIERRE ARREDAMENTI CALIMERA BASKET", "ASD BELLFIKA MESAGNE", 52, 57, "Giocata"),

    ("C03_2232", "Girone C", 3, "Dom 22/11/2026 18:00", "ASD POLISPORTIVA MANDURIA", "SENSI PALLACANESTRO LUPA LECCE", 53, 59, "Giocata"),

    ("C03_2233", "Girone C", 3, "Dom 22/11/2026 18:00", "ASD BASKET TRICASE", "ASD NEW BASKET CARMIANO", 28, 81, "Giocata"),



    ("C04_2234", "Girone C", 4, "Dom 29/11/2026 17:00", "ASD BELLFIKA MESAGNE", "ASD BASKET TRICASE", 0, 0, "Da giocare"),

    ("C04_2235", "Girone C", 4, "Dom 29/11/2026 18:00", "ASD POLISPORTIVA MANDURIA", "ALL STAR BASKET FRANCAVILLA", 0, 0, "Da giocare"),

    ("C04_2236", "Girone C", 4, "Sab 28/11/2026 18:00", "ASD NEW BASKET CARMIANO", "DIERRE ARREDAMENTI CALIMERA BASKET", 0, 0, "Da giocare"),

    ("C04_2237", "Girone C", 4, "Sab 28/11/2026 16:30", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", "ASD ASSI BASKET BRINDISI", 0, 0, "Da giocare"),

    ("C04_2238", "Girone C", 4, "Sab 28/11/2026 16:30", "SENSI PALLACANESTRO LUPA LECCE", "ASD MAGIC GALATINA", 0, 0, "Da giocare"),



    ("C05_2239", "Girone C", 5, "Dom 06/12/2026 18:30", "DIERRE ARREDAMENTI CALIMERA BASKET", "ASD ASSI BASKET BRINDISI", 0, 0, "Da giocare"),

    ("C05_2240", "Girone C", 5, "Sab 05/12/2026 18:30", "ASD MAGIC GALATINA", "ASD POLISPORTIVA MANDURIA", 0, 0, "Da giocare"),

    ("C05_2241", "Girone C", 5, "Sab 05/12/2026 18:00", "A.POL.DIL.AURORA BRINDISI", "ASD BELLFIKA MESAGNE", 0, 0, "Da giocare"),

    ("C05_2242", "Girone C", 5, "Sab 05/12/2026 18:30", "SENSI PALLACANESTRO LUPA LECCE", "ASD NEW BASKET CARMIANO", 0, 0, "Da giocare"),

    ("C05_2243", "Girone C", 5, "Sab 05/12/2026 18:00", "ALL STAR BASKET FRANCAVILLA", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", 0, 0, "Da giocare"),



    ("C06_2244", "Girone C", 6, "Sab 12/12/2026 16:30", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", "A.POL.DIL.AURORA BRINDISI", 0, 0, "Da giocare"),

    ("C06_2245", "Girone C", 6, "Dom 13/12/2026 18:30", "DIERRE ARREDAMENTI CALIMERA BASKET", "ASD POLISPORTIVA MANDURIA", 0, 0, "Da giocare"),

    ("C06_2246", "Girone C", 6, "Dom 13/12/2026 18:00", "ASD MAGIC GALATINA", "ASD NEW BASKET CARMIANO", 0, 0, "Da giocare"),

    ("C06_2247", "Girone C", 6, "Dom 13/12/2026 18:00", "ASD BASKET TRICASE", "ALL STAR BASKET FRANCAVILLA", 0, 0, "Da giocare"),

    ("C06_2248", "Girone C", 6, "Sab 12/12/2026 18:00", "ASD ASSI BASKET BRINDISI", "SENSI PALLACANESTRO LUPA LECCE", 0, 0, "Da giocare"),



    ("C07_2249", "Girone C", 7, "Sab 19/12/2026 18:00", "ALL STAR BASKET FRANCAVILLA", "DIERRE ARREDAMENTI CALIMERA BASKET", 0, 0, "Da giocare"),

    ("C07_2250", "Girone C", 7, "Dom 20/12/2026 20:00", "ASD NEW BASKET CARMIANO", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", 0, 0, "Da giocare"),

    ("C07_2251", "Girone C", 7, "Ven 18/12/2026 20:30", "ASD POLISPORTIVA MANDURIA", "ASD BASKET TRICASE", 0, 0, "Da giocare"),

    ("C07_2252", "Girone C", 7, "Sab 19/12/2026 18:30", "SENSI PALLACANESTRO LUPA LECCE", "ASD BELLFIKA MESAGNE", 0, 0, "Da giocare"),

    ("C07_2253", "Girone C", 7, "Sab 19/12/2026 18:00", "A.POL.DIL.AURORA BRINDISI", "ASD MAGIC GALATINA", 0, 0, "Da giocare"),



    ("C08_2254", "Girone C", 8, "Dom 10/01/2027 18:00", "ASD POLISPORTIVA MANDURIA", "ASD BELLFIKA MESAGNE", 0, 0, "Da giocare"),

    ("C08_2255", "Girone C", 8, "Sab 09/01/2027 18:00", "A.POL.DIL.AURORA BRINDISI", "ASD NEW BASKET CARMIANO", 0, 0, "Da giocare"),

    ("C08_2256", "Girone C", 8, "Dom 10/01/2027 18:00", "ASD BASKET TRICASE", "ASD ASSI BASKET BRINDISI", 0, 0, "Da giocare"),

    ("C08_2257", "Girone C", 8, "Dom 10/01/2027 18:30", "DIERRE ARREDAMENTI CALIMERA BASKET", "SENSI PALLACANESTRO LUPA LECCE", 0, 0, "Da giocare"),

    ("C08_2258", "Girone C", 8, "Sab 09/01/2027 18:30", "ASD MAGIC GALATINA", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", 0, 0, "Da giocare"),



    ("C09_2259", "Girone C", 9, "Sab 16/01/2027 18:30", "SENSI PALLACANESTRO LUPA LECCE", "A.POL.DIL.AURORA BRINDISI", 0, 0, "Da giocare"),

    ("C09_2260", "Girone C", 9, "Sab 16/01/2027 16:30", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", "ASD BELLFIKA MESAGNE", 0, 0, "Da giocare"),

    ("C09_2261", "Girone C", 9, "Dom 17/01/2027 18:00", "ASD POLISPORTIVA MANDURIA", "ASD NEW BASKET CARMIANO", 0, 0, "Da giocare"),

    ("C09_2262", "Girone C", 9, "Sab 16/01/2027 18:00", "ASD ASSI BASKET BRINDISI", "ALL STAR BASKET FRANCAVILLA", 0, 0, "Da giocare"),

    ("C09_2263", "Girone C", 9, "Dom 17/01/2027 18:30", "DIERRE ARREDAMENTI CALIMERA BASKET", "ASD BASKET TRICASE", 0, 0, "Da giocare"),



    ("C10_2264", "Girone C", 10, "Sab 23/01/2027 16:30", "SENSI PALLACANESTRO LUPA LECCE", "ASD BASKET TRICASE", 0, 0, "Da giocare"),

    ("C10_2265", "Girone C", 10, "Sab 23/01/2027 18:00", "ASD ASSI BASKET BRINDISI", "ASD POLISPORTIVA MANDURIA", 0, 0, "Da giocare"),

    ("C10_2266", "Girone C", 10, "Dom 24/01/2027 17:00", "ASD BELLFIKA MESAGNE", "ASD MAGIC GALATINA", 0, 0, "Da giocare"),

    ("C10_2267", "Girone C", 10, "Sab 23/01/2027 18:00", "A.POL.DIL.AURORA BRINDISI", "ALL STAR BASKET FRANCAVILLA", 0, 0, "Da giocare"),

    ("C10_2268", "Girone C", 10, "Sab 23/01/2027 16:30", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", "DIERRE ARREDAMENTI CALIMERA BASKET", 0, 0, "Da giocare"),



    ("C11_2269", "Girone C", 11, "Dom 31/01/2027 20:00", "ASD NEW BASKET CARMIANO", "ASD BELLFIKA MESAGNE", 0, 0, "Da giocare"),

    ("C11_2270", "Girone C", 11, "Sab 30/01/2027 18:00", "ALL STAR BASKET FRANCAVILLA", "SENSI PALLACANESTRO LUPA LECCE", 0, 0, "Da giocare"),

    ("C11_2271", "Girone C", 11, "Dom 31/01/2027 18:00", "ASD POLISPORTIVA MANDURIA", "A.POL.DIL.AURORA BRINDISI", 0, 0, "Da giocare"),

    ("C11_2272", "Girone C", 11, "Dom 31/01/2027 18:00", "ASD MAGIC GALATINA", "ASD ASSI BASKET BRINDISI", 0, 0, "Da giocare"),

    ("C11_2273", "Girone C", 11, "Dom 31/01/2027 18:00", "ASD BASKET TRICASE", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", 0, 0, "Da giocare"),



    ("C12_2274", "Girone C", 12, "Sab 06/02/2027 18:00", "A.POL.DIL.AURORA BRINDISI", "ASD BASKET TRICASE", 0, 0, "Da giocare"),

    ("C12_2275", "Girone C", 12, "Sab 06/02/2027 16:30", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", "SENSI PALLACANESTRO LUPA LECCE", 0, 0, "Da giocare"),

    ("C12_2276", "Girone C", 12, "Dom 07/02/2027 18:00", "ASD NEW BASKET CARMIANO", "ASD ASSI BASKET BRINDISI", 0, 0, "Da giocare"),

    ("C12_2277", "Girone C", 12, "Dom 07/02/2027 18:00", "ASD BELLFIKA MESAGNE", "ALL STAR BASKET FRANCAVILLA", 0, 0, "Da giocare"),

    ("C12_2278", "Girone C", 12, "Sab 06/02/2027 18:30", "ASD MAGIC GALATINA", "DIERRE ARREDAMENTI CALIMERA BASKET", 0, 0, "Da giocare"),



    ("C13_2279", "Girone C", 13, "Sab 13/02/2027 18:00", "ALL STAR BASKET FRANCAVILLA", "ASD NEW BASKET CARMIANO", 0, 0, "Da giocare"),

    ("C13_2280", "Girone C", 13, "Dom 14/02/2027 18:00", "ASD BASKET TRICASE", "ASD MAGIC GALATINA", 0, 0, "Da giocare"),

    ("C13_2281", "Girone C", 13, "Dom 14/02/2027 18:30", "DIERRE ARREDAMENTI CALIMERA BASKET", "A.POL.DIL.AURORA BRINDISI", 0, 0, "Da giocare"),

    ("C13_2282", "Girone C", 13, "Sab 13/02/2027 18:00", "ASD ASSI BASKET BRINDISI", "ASD BELLFIKA MESAGNE", 0, 0, "Da giocare"),

    ("C13_2283", "Girone C", 13, "Dom 14/02/2027 18:00", "ASD POLISPORTIVA MANDURIA", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", 0, 0, "Da giocare"),



    ("C14_2284", "Girone C", 14, "Dom 21/02/2027 18:00", "ASD NEW BASKET CARMIANO", "ASD BASKET TRICASE", 0, 0, "Da giocare"),

    ("C14_2285", "Girone C", 14, "Sab 20/02/2027 18:00", "A.POL.DIL.AURORA BRINDISI", "ASD ASSI BASKET BRINDISI", 0, 0, "Da giocare"),

    ("C14_2286", "Girone C", 14, "Dom 21/02/2027 17:00", "ASD BELLFIKA MESAGNE", "DIERRE ARREDAMENTI CALIMERA BASKET", 0, 0, "Da giocare"),

    ("C14_2287", "Girone C", 14, "Sab 20/02/2027 18:30", "ASD MAGIC GALATINA", "ALL STAR BASKET FRANCAVILLA", 0, 0, "Da giocare"),

    ("C14_2288", "Girone C", 14, "Sab 20/02/2027 18:30", "SENSI PALLACANESTRO LUPA LECCE", "ASD POLISPORTIVA MANDURIA", 0, 0, "Da giocare"),



    ("C15_2289", "Girone C", 15, "Dom 28/02/2027 18:00", "ASD ASSI BASKET BRINDISI", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", 0, 0, "Da giocare"),

    ("C15_2290", "Girone C", 15, "Dom 28/02/2027 18:00", "ASD BASKET TRICASE", "ASD BELLFIKA MESAGNE", 0, 0, "Da giocare"),

    ("C15_2291", "Girone C", 15, "Dom 28/02/2027 18:00", "ASD MAGIC GALATINA", "SENSI PALLACANESTRO LUPA LECCE", 0, 0, "Da giocare"),

    ("C15_2292", "Girone C", 15, "Sab 27/02/2027 18:00", "ALL STAR BASKET FRANCAVILLA", "ASD POLISPORTIVA MANDURIA", 0, 0, "Da giocare"),

    ("C15_2293", "Girone C", 15, "Sab 27/02/2027 18:30", "DIERRE ARREDAMENTI CALIMERA BASKET", "ASD NEW BASKET CARMIANO", 0, 0, "Da giocare"),



    ("C16_2294", "Girone C", 16, "Dom 07/03/2027 18:00", "ASD POLISPORTIVA MANDURIA", "ASD MAGIC GALATINA", 0, 0, "Da giocare"),

    ("C16_2295", "Girone C", 16, "Dom 07/03/2027 17:00", "ASD BELLFIKA MESAGNE", "A.POL.DIL.AURORA BRINDISI", 0, 0, "Da giocare"),

    ("C16_2296", "Girone C", 16, "Dom 07/03/2027 18:00", "ASD NEW BASKET CARMIANO", "SENSI PALLACANESTRO LUPA LECCE", 0, 0, "Da giocare"),

    ("C16_2297", "Girone C", 16, "Sab 06/03/2027 16:30", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", "ALL STAR BASKET FRANCAVILLA", 0, 0, "Da giocare"),

    ("C16_2298", "Girone C", 16, "Sab 06/03/2027 18:00", "ASD ASSI BASKET BRINDISI", "DIERRE ARREDAMENTI CALIMERA BASKET", 0, 0, "Da giocare"),



    ("C17_2299", "Girone C", 17, "Sab 13/03/2027 18:00", "ALL STAR BASKET FRANCAVILLA", "ASD BASKET TRICASE", 0, 0, "Da giocare"),

    ("C17_2300", "Girone C", 17, "Dom 14/03/2027 18:30", "SENSI PALLACANESTRO LUPA LECCE", "ASD ASSI BASKET BRINDISI", 0, 0, "Da giocare"),

    ("C17_2301", "Girone C", 17, "Dom 14/03/2027 18:00", "ASD POLISPORTIVA MANDURIA", "DIERRE ARREDAMENTI CALIMERA BASKET", 0, 0, "Da giocare"),

    ("C17_2302", "Girone C", 17, "Sab 13/03/2027 18:00", "A.POL.DIL.AURORA BRINDISI", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", 0, 0, "Da giocare"),

    ("C17_2303", "Girone C", 17, "Sab 13/03/2027 18:00", "ASD NEW BASKET CARMIANO", "ASD MAGIC GALATINA", 0, 0, "Da giocare"),



    ("C18_2304", "Girone C", 18, "Dom 21/03/2027 17:00", "ASD BELLFIKA MESAGNE", "SENSI PALLACANESTRO LUPA LECCE", 0, 0, "Da giocare"),

    ("C18_2305", "Girone C", 18, "Dom 21/03/2027 18:30", "DIERRE ARREDAMENTI CALIMERA BASKET", "ALL STAR BASKET FRANCAVILLA", 0, 0, "Da giocare"),

    ("C18_2306", "Girone C", 18, "Sab 20/03/2027 16:30", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", "ASD NEW BASKET CARMIANO", 0, 0, "Da giocare"),

    ("C18_2307", "Girone C", 18, "Dom 21/03/2027 18:00", "ASD BASKET TRICASE", "ASD POLISPORTIVA MANDURIA", 0, 0, "Da giocare"),

    ("C18_2308", "Girone C", 18, "Sab 20/03/2027 18:30", "ASD MAGIC GALATINA", "A.POL.DIL.AURORA BRINDISI", 0, 0, "Da giocare"),



    ("C19_2309", "Girone C", 19, "Dom 04/04/2027 18:30", "SENSI PALLACANESTRO LUPA LECCE", "DIERRE ARREDAMENTI CALIMERA BASKET", 0, 0, "Da giocare"),

    ("C19_2310", "Girone C", 19, "Sab 03/04/2027 18:00", "A.POL.DIL.AURORA BRINDISI", "ASD NEW BASKET CARMIANO", 0, 0, "Da giocare"),

    ("C19_2311", "Girone C", 19, "Sab 03/04/2027 16:30", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", "ASD MAGIC GALATINA", 0, 0, "Da giocare"),

    ("C19_2312", "Girone C", 19, "Sab 03/04/2027 16:30", "ASD BELLFIKA MESAGNE", "ASD POLISPORTIVA MANDURIA", 0, 0, "Da giocare"),

    ("C19_2313", "Girone C", 19, "Sab 03/04/2027 18:00", "ASD ASSI BASKET BRINDISI", "ASD BASKET TRICASE", 0, 0, "Da giocare"),



    ("C20_2314", "Girone C", 20, "Sab 10/04/2027 18:00", "A.POL.DIL.AURORA BRINDISI", "SENSI PALLACANESTRO LUPA LECCE", 0, 0, "Da giocare"),

    ("C20_2315", "Girone C", 20, "Dom 11/04/2027 18:00", "DIERRE ARREDAMENTI CALIMERA BASKET", "ASD BASKET TRICASE", 0, 0, "Da giocare"),

    ("C20_2316", "Girone C", 20, "Dom 11/04/2027 17:00", "ASD BELLFIKA MESAGNE", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", 0, 0, "Da giocare"),

    ("C20_2317", "Girone C", 20, "Sab 10/04/2027 18:00", "ASD NEW BASKET CARMIANO", "ASD POLISPORTIVA MANDURIA", 0, 0, "Da giocare"),

    ("C20_2318", "Girone C", 20, "Sab 10/04/2027 18:00", "ALL STAR BASKET FRANCAVILLA", "ASD ASSI BASKET BRINDISI", 0, 0, "Da giocare"),



    ("C21_2319", "Girone C", 21, "Sab 17/04/2027 18:30", "ASD MAGIC GALATINA", "ASD BELLFIKA MESAGNE", 0, 0, "Da giocare"),

    ("C21_2320", "Girone C", 21, "Dom 18/04/2027 18:30", "DIERRE ARREDAMENTI CALIMERA BASKET", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", 0, 0, "Da giocare"),

    ("C21_2321", "Girone C", 21, "Dom 18/04/2027 18:00", "SENSI PALLACANESTRO LUPA LECCE", "ASD BASKET TRICASE", 0, 0, "Da giocare"),

    ("C21_2322", "Girone C", 21, "Dom 18/04/2027 18:00", "ASD POLISPORTIVA MANDURIA", "ASD ASSI BASKET BRINDISI", 0, 0, "Da giocare"),

    ("C21_2323", "Girone C", 21, "Sab 17/04/2027 18:00", "ALL STAR BASKET FRANCAVILLA", "A.POL.DIL.AURORA BRINDISI", 0, 0, "Da giocare"),



    ("C22_2324", "Girone C", 22, "Sab 24/04/2027 18:00", "ASD MAGIC GALATINA", "ASD ASSI BASKET BRINDISI", 0, 0, "Da giocare"),

    ("C22_2325", "Girone C", 22, "Sab 24/04/2027 16:30", "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI", "ASD BASKET TRICASE", 0, 0, "Da giocare"),

    ("C22_2326", "Girone C", 22, "Sab 24/04/2027 18:00", "A.POL.DIL.AURORA BRINDISI", "ASD POLISPORTIVA MANDURIA", 0, 0, "Da giocare"),

    ("C22_2327", "Girone C", 22, "Sab 24/04/2027 18:30", "SENSI PALLACANESTRO LUPA LECCE", "ALL STAR BASKET FRANCAVILLA", 0, 0, "Da giocare"),

    ("C22_2328", "Girone C", 22, "Dom 25/04/2027 17:00", "ASD BELLFIKA MESAGNE", "ASD NEW BASKET CARMIANO", 0, 0, "Da giocare"),

]





def _normalize_jersey_str(explicit_num: object = None, name: str = "") -> str:

    """Restituisce il numero di maglia normalizzato ('00', '0'..'99') oppure '' se assente/non valido."""

    try:

        if explicit_num is not None and not isinstance(explicit_num, (list, tuple, dict, set, bool)):

            if not (isinstance(explicit_num, float) and pd.isna(explicit_num)):

                raw = str(explicit_num).strip().lstrip("#").strip()

                if raw == "00":

                    return "00"

                if raw != "":

                    if re.fullmatch(r"\d{1,2}", raw):

                        val = int(raw)

                        if 0 <= val <= 99:

                            return str(val)

                    else:

                        parsed = pd.to_numeric(raw, errors="coerce")

                        if pd.notna(parsed):

                            val = int(float(parsed))

                            if 0 <= val <= 99:

                                return str(val)

    except Exception:

        pass



    try:

        m = re.match(r"^\s*#?(00|\d{1,2})\b", str(name or ""))

        if m:

            tok = m.group(1)

            if tok == "00":

                return "00"

            val = int(tok)

            if 0 <= val <= 99:

                return str(val)

    except Exception:

        pass



    return ""





def _jersey_sort_key(num_val: object) -> float:

    """Chiave numerica di ordinamento che distingue '0' (-0.5) da '00' (0.0) e '1'..'99'."""

    j = _normalize_jersey_str(num_val)

    if j == "":

        return 999.0

    if j == "0":

        return -0.5

    if j == "00":

        return 0.0

    try:

        return float(int(j))

    except Exception:

        return 999.0





def _extract_jersey_number(name: str, explicit_num: object = None) -> str:

    """Estrae o valida un numero di maglia ('00', '0'-'99'); restituisce '' se assente."""

    return _normalize_jersey_str(explicit_num, name)





def _format_jersey_display(num_val: object, empty_placeholder: str = "—") -> str:

    """Formatta in modo sicuro un numero di maglia (distinguendo '0' -> '#0' e '00' -> '#00')."""

    placeholder = str(empty_placeholder) if empty_placeholder is not None else "—"

    j = _normalize_jersey_str(num_val)

    if j != "":

        return f"#{j}"

    return placeholder





def _format_plus_minus(pm_val: int) -> str:

    val = int(pm_val)

    if val > 0:

        return f"+{val}"

    return str(val)





def _p_row(

    giocatore: str,

    numero: int | str | None = None,

    pts: int = 0,

    minuti: str = "0",

    sf: bool = False,

    falli_c: int = 0,

    falli_s: int = 0,

    t2_r: int = 0,

    t2_t: int = 0,

    sc: int = 0,

    t3_r: int = 0,

    t3_t: int = 0,

    tl_r: int = 0,

    tl_t: int = 0,

    rim_o: int = 0,

    rim_d: int = 0,

    st_d: int = 0,

    st_s: int = 0,

    pal_p: int = 0,

    pal_r: int = 0,

    ass: int = 0,

    eff: int = 0,

    plus_minus: int = 0,

) -> dict:

    resolved_num = _extract_jersey_number(str(giocatore), numero)

    return {

        "Giocatore": str(giocatore),

        "NUM": resolved_num,

        "PUN": int(pts),

        "MIN": str(minuti),

        "SF": bool(sf),

        "F_C": int(falli_c),

        "F_S": int(falli_s),

        "2PT_R": int(t2_r),

        "2PT_T": int(t2_t),

        "SC": int(sc),

        "3PT_R": int(t3_r),

        "3PT_T": int(t3_t),

        "TL_R": int(tl_r),

        "TL_T": int(tl_t),

        "RIM_O": int(rim_o),

        "RIM_D": int(rim_d),

        "ST_D": int(st_d),

        "ST_S": int(st_s),

        "PAL_P": int(pal_p),

        "PAL_R": int(pal_r),

        "ASS": int(ass),

        "EFF": int(eff),

        "PM": int(plus_minus),

    }





DEFAULT_ROUND3_DETAILS: dict[str, dict] = {

    "A03_1880": {

        "coach_home": "",

        "coach_away": "",

        "quarters_home": [19, 15, 15, 15],

        "quarters_away": [29, 14, 11, 23],

        "ot_home": 0,

        "ot_away": 0,

        "home_players": [

            _p_row("Maldera N.", pts=6),

            _p_row("D'Imperio M.", pts=14),

            _p_row("Turturo J.", pts=6),

            _p_row("Lavacca G.", pts=12),

            _p_row("Eremita A.", pts=10),

            _p_row("Ricci R.", pts=6),

            _p_row("Lovero L.", pts=10),

        ],

        "away_players": [

            _p_row("Provaroni F.", numero="0", pts=3, minuti="13:03", sf=True, falli_c=1, t3_r=1, t3_t=1),

            _p_row("Derosa L.", pts=23, minuti="35:42", sf=True, falli_c=4, t2_r=7, t2_t=10, tl_r=9, tl_t=12),

            _p_row("Desiante V.", pts=5, minuti="15:24", sf=True, falli_c=3, t2_r=1, t2_t=1, t3_r=1, t3_t=1),

            _p_row("D'Erasmo F.", pts=15, minuti="30:18", sf=True, falli_c=4, t2_r=4, t2_t=4, tl_r=7, tl_t=10),

            _p_row("Housni Z.", pts=9, minuti="36:17", sf=True, falli_c=2, t2_r=4, t2_t=6, tl_r=1, tl_t=3),

            _p_row("Silletti D.", pts=8, minuti="30:33", sf=True, t3_r=2, t3_t=2, tl_r=2, tl_t=2),

            _p_row("Micunco M.", pts=2, minuti="02:27", sf=True, falli_c=2, t2_r=1, t2_t=1),

            _p_row("Colangelo A.", pts=12, minuti="29:52", sf=True, falli_c=4, t2_r=3, t2_t=3, t3_r=1, t3_t=1, tl_r=3, tl_t=3),

            _p_row("Dario Iacobone", pts=0, minuti="03:53", falli_c=1),

            _p_row("Fraccalvieri A.", pts=0, minuti="02:31", falli_c=1),

            _p_row("Antonio Vero (N.E.)", pts=0),

            _p_row("Gianpiero Calabrese (N.E.)", pts=0),

        ],

    },

    "A03_1877": {

        "coach_home": "",

        "coach_away": "",

        "quarters_home": [21, 13, 28, 24],

        "quarters_away": [17, 23, 14, 21],

        "ot_home": 0,

        "ot_away": 0,

        "home_players": [

            _p_row("Ruotolo A.", pts=15),

            _p_row("Mastromarco P.", pts=2),

            _p_row("Mariani G.", pts=25, t3_r=4),

            _p_row("Natali F.", pts=1),

            _p_row("Ruotolo L.", pts=19, t3_r=3),

            _p_row("Riganti A.", pts=18),

            _p_row("Germanà A.", pts=6),

        ],

        "away_players": [

            _p_row("Daniello M. G.", pts=2),

            _p_row("Tricarico F.", pts=9),

            _p_row("Russo R.", pts=2),

            _p_row("Khelfat N.", pts=8),

            _p_row("Rinaldi P.", pts=21),

            _p_row("Marano A.", pts=12),

            _p_row("Pepe S.", pts=14),

            _p_row("Kharebava N.", pts=5),

            _p_row("Russo W.", pts=2),

        ],

    },

    "A03_1879": {

        "coach_home": "",

        "coach_away": "",

        "quarters_home": [19, 23, 24, 12],

        "quarters_away": [20, 12, 23, 20],

        "ot_home": 0,

        "ot_away": 0,

        "home_players": [

            _p_row("Centrone L.", pts=10),

            _p_row("Iacovelli A.", pts=15),

            _p_row("Panessa A.", pts=6),

            _p_row("Rutigliano A.", pts=3),

            _p_row("Maietta G.", pts=17, t3_r=5),

            _p_row("De Meo N.", pts=6),

            _p_row("Larocchia A.", pts=16),

            _p_row("Mazzarano M.", pts=3),

            _p_row("Pastore A.", pts=2),

        ],

        "away_players": [

            _p_row("Barletta F.", pts=5),

            _p_row("Fuiano M.", pts=7),

            _p_row("Miale A. M.", pts=6),

            _p_row("Santagata C. A.", pts=2),

            _p_row("Miglio E.", pts=8),

            _p_row("Cicculli V.", pts=2),

            _p_row("Mazzeo R.", pts=22),

            _p_row("Scarponi I.", pts=23, t3_r=6),

        ],

    },

    "A03_1878": {

        "coach_home": "",

        "coach_away": "",

        "quarters_home": [13, 22, 24, 10],

        "quarters_away": [15, 22, 18, 24],

        "ot_home": 0,

        "ot_away": 0,

        "home_players": [

            _p_row("Di Gennaro Davide Paolo Pio Sbo", pts=9),

            _p_row("Ferrara Ferrara Alessandro Pio", pts=11),

            _p_row("Guida Michele", pts=7),

            _p_row("Tarantella Emanuele", pts=16),

            _p_row("De Capua Alessandro", pts=9),

            _p_row("Tartaglione Renato", pts=8),

            _p_row("Di Santo Francesco", pts=5),

            _p_row("Conte Antonio", pts=4),

            _p_row("Caratù Guido", pts=0),

            _p_row("Di Lella Stefano", pts=0),

            _p_row("Franciosi Davide", pts=0),

            _p_row("Franciosi Simone", pts=0),

            _p_row("Rinaldi Cristian", pts=0),

        ],

        "away_players": [

            _p_row("Carlucci A.", pts=9),

            _p_row("D'Errico M.", pts=9),

            _p_row("Montemurro D.", pts=4),

            _p_row("Lorusso D.", pts=6),

            _p_row("Manigrasso A.", pts=25),

            _p_row("Merlo N.", pts=12),

            _p_row("Gaeta R.", pts=2),

            _p_row("Grittani G.", pts=3),

            _p_row("Genchi R.", pts=3),

            _p_row("Stamerra S.", pts=3),

            _p_row("Emiliano M.", pts=1),

            _p_row("Vaccaro V. A.", pts=2),

        ],

    },

    "A03_1881": {

        "coach_home": "",

        "coach_away": "",

        "quarters_home": [7, 16, 13, 15],

        "quarters_away": [16, 11, 10, 13],

        "ot_home": 0,

        "ot_away": 0,

        "home_players": [

            _p_row("Cannarella R.", pts=16),

            _p_row("Chieco S.", pts=2),

            _p_row("Bozzi G.", pts=9),

            _p_row("Sicolo M.", pts=8),

            _p_row("Santeramo M.", pts=2),

            _p_row("Panebianco S.", pts=4),

            _p_row("Piccaluga R.", pts=3),

            _p_row("Urso M.", pts=7),

        ],

        "away_players": [

            _p_row("De Marco G.", pts=4),

            _p_row("Colonna F.", pts=6),

            _p_row("Sciscioli P.", pts=2),

            _p_row("Catano K.", pts=5),

            _p_row("Ferrante D.", pts=2),

            _p_row("Cantatore E.", pts=9),

            _p_row("Di Vittorio S.", pts=6),

            _p_row("Mangione N.", pts=7),

            _p_row("Lasorsa C.", pts=9),

        ],

    },

}



# ==========================================

# PERSISTENZA SU GITHUB

# ==========================================





def _get_github_config() -> dict[str, str]:

    token = ""

    owner = DEFAULT_GITHUB_OWNER

    repo = DEFAULT_GITHUB_REPO

    branch = DEFAULT_GITHUB_BRANCH



    try:

        if "GITHUB_TOKEN" in st.secrets:

            token = str(st.secrets["GITHUB_TOKEN"]).strip()

        if "GITHUB_OWNER" in st.secrets and str(st.secrets["GITHUB_OWNER"]).strip():

            owner = str(st.secrets["GITHUB_OWNER"]).strip()

        if "GITHUB_REPO" in st.secrets and str(st.secrets["GITHUB_REPO"]).strip():

            repo = str(st.secrets["GITHUB_REPO"]).strip()

        if "GITHUB_BRANCH" in st.secrets and str(st.secrets["GITHUB_BRANCH"]).strip():

            branch = str(st.secrets["GITHUB_BRANCH"]).strip()

    except Exception:

        pass



    token = token or os.environ.get("GITHUB_TOKEN", "").strip()

    owner = os.environ.get("GITHUB_OWNER", owner).strip() or DEFAULT_GITHUB_OWNER

    repo = os.environ.get("GITHUB_REPO", repo).strip() or DEFAULT_GITHUB_REPO

    branch = os.environ.get("GITHUB_BRANCH", branch).strip() or DEFAULT_GITHUB_BRANCH



    if "/" in repo:

        parts = [p for p in repo.split("/") if p]

        if len(parts) >= 2:

            owner, repo = parts[0], parts[1]



    return {"token": token, "owner": owner, "repo": repo, "branch": branch}





def _github_get_json_file(cfg: dict[str, str], file_path: str) -> tuple[dict, str | None]:

    if not cfg["token"]:

        return {}, None

    url = (

        f"https://api.github.com/repos/{cfg['owner']}/{cfg['repo']}/contents/{file_path}"

        f"?ref={quote(cfg['branch'], safe='')}"

    )

    req = Request(

        url,

        headers={

            "Authorization": f"Bearer {cfg['token']}",

            "Accept": "application/vnd.github+json",

            "X-GitHub-Api-Version": "2022-11-28",

            "User-Agent": "dr2-puglia-app",

        },

        method="GET",

    )

    try:

        with urlopen(req, timeout=10) as resp:

            payload = json.loads(resp.read().decode("utf-8"))

            sha = payload.get("sha")

            raw_b64 = payload.get("content", "")

            decoded = base64.b64decode(raw_b64).decode("utf-8") if raw_b64 else "{}"

            parsed = json.loads(decoded)

            return (parsed if isinstance(parsed, dict) else {}), sha

    except HTTPError as err:

        if err.code == 404:

            return {}, None

        raise





def _github_put_json_file(cfg: dict[str, str], file_path: str, data: dict, commit_msg: str) -> tuple[bool, str]:

    content_str = json.dumps(data, indent=2, ensure_ascii=False) + "\n"

    if not cfg["token"]:

        return (

            False,

            "GITHUB_TOKEN non trovato nei Secrets: modifica salvata solo temporaneamente in sessione.",

        )



    try:

        _, current_sha = _github_get_json_file(cfg, file_path)

        content_b64 = base64.b64encode(content_str.encode("utf-8")).decode("ascii")

        body: dict[str, str] = {

            "message": commit_msg,

            "content": content_b64,

            "branch": cfg["branch"],

        }

        if current_sha:

            body["sha"] = current_sha



        url = f"https://api.github.com/repos/{cfg['owner']}/{cfg['repo']}/contents/{file_path}"

        req = Request(

            url,

            data=json.dumps(body).encode("utf-8"),

            headers={

                "Authorization": f"Bearer {cfg['token']}",

                "Accept": "application/vnd.github+json",

                "Content-Type": "application/json",

                "X-GitHub-Api-Version": "2022-11-28",

                "User-Agent": "dr2-puglia-app",

            },

            method="PUT",

        )

        with urlopen(req, timeout=12) as resp:

            _ = resp.read()

        return True, "Modifica salvata in modo permanente su GitHub!"

    except HTTPError as err:

        detail = ""

        try:

            detail = err.read().decode("utf-8")

        except Exception:

            pass

        return (

            False,

            f"Errore GitHub ({err.code}): verifica che GITHUB_REPO sia 'dr2-girone-a' e che il token abbia permesso Contents: Read and write. {detail}",

        )

    except Exception as exc:

        return False, f"Errore durante il salvataggio su GitHub: {exc}"





def load_game_overrides() -> dict[str, dict]:

    cfg = _get_github_config()

    if cfg["token"]:

        try:

            data, _ = _github_get_json_file(cfg, OVERRIDES_PATH)

            LOCAL_OVERRIDES_FILE.write_text(

                json.dumps(data, indent=2, ensure_ascii=False),

                encoding="utf-8",

            )

            return data

        except Exception:

            pass



    if LOCAL_OVERRIDES_FILE.is_file():

        try:

            data = json.loads(LOCAL_OVERRIDES_FILE.read_text(encoding="utf-8"))

            return data if isinstance(data, dict) else {}

        except Exception:

            return {}

    return {}





def save_game_override_persistent(match_id: str, values: dict) -> tuple[bool, str, dict[str, dict]]:

    cfg = _get_github_config()

    overrides = load_game_overrides()

    overrides[str(match_id)] = values

    LOCAL_OVERRIDES_FILE.write_text(

        json.dumps(overrides, indent=2, ensure_ascii=False) + "\n",

        encoding="utf-8",

    )

    ok, msg = _github_put_json_file(cfg, OVERRIDES_PATH, overrides, f"Aggiorna partita {match_id}")

    return ok, msg, overrides





def load_standings_order_store() -> dict[str, list[str]]:

    cfg = _get_github_config()

    if cfg["token"]:

        try:

            data, _ = _github_get_json_file(cfg, STANDINGS_ORDER_PATH)

            if isinstance(data, dict):

                LOCAL_STANDINGS_ORDER_FILE.write_text(

                    json.dumps(data, indent=2, ensure_ascii=False) + "\n",

                    encoding="utf-8",

                )

                return {str(k): [str(x) for x in v] for k, v in data.items() if isinstance(v, list)}

        except Exception:

            pass



    if LOCAL_STANDINGS_ORDER_FILE.is_file():

        try:

            data = json.loads(LOCAL_STANDINGS_ORDER_FILE.read_text(encoding="utf-8"))

            if isinstance(data, dict):

                return {str(k): [str(x) for x in v] for k, v in data.items() if isinstance(v, list)}

        except Exception:

            return {}

    return {}





def save_standings_order_persistent(

    girone: str, ordered_teams: list[str] | None

) -> tuple[bool, str, dict[str, list[str]]]:

    cfg = _get_github_config()

    store = st.session_state.get("standings_order_store")

    if not isinstance(store, dict):

        store = load_standings_order_store()

    store = dict(store)



    if ordered_teams:

        store[str(girone)] = [str(t) for t in ordered_teams]

        commit_msg = f"Aggiorna ordine classifica manuale {girone}"

    else:

        store.pop(str(girone), None)

        commit_msg = f"Ripristina ordine classifica automatico {girone}"



    LOCAL_STANDINGS_ORDER_FILE.write_text(

        json.dumps(store, indent=2, ensure_ascii=False) + "\n",

        encoding="utf-8",

    )

    ok, msg = _github_put_json_file(cfg, STANDINGS_ORDER_PATH, store, commit_msg)

    return ok, msg, store





def load_match_details_store() -> dict[str, dict]:

    merged: dict[str, dict] = {k: json.loads(json.dumps(v)) for k, v in DEFAULT_ROUND3_DETAILS.items()}

    cfg = _get_github_config()

    remote_data: dict[str, dict] = {}

    if cfg["token"]:

        try:

            data, _ = _github_get_json_file(cfg, DETAILS_PATH)

            if isinstance(data, dict):

                remote_data = data

                LOCAL_DETAILS_FILE.write_text(

                    json.dumps(data, indent=2, ensure_ascii=False) + "\n",

                    encoding="utf-8",

                )

        except Exception:

            pass



    if not remote_data and LOCAL_DETAILS_FILE.is_file():

        try:

            data = json.loads(LOCAL_DETAILS_FILE.read_text(encoding="utf-8"))

            if isinstance(data, dict):

                remote_data = data

        except Exception:

            remote_data = {}



    for mid, mdata in remote_data.items():

        if isinstance(mdata, dict):

            merged[str(mid)] = mdata

    return merged





def save_match_detail_persistent(match_id: str, detail_payload: dict) -> tuple[bool, str, dict[str, dict]]:

    cfg = _get_github_config()

    store = st.session_state.get("match_details_store")

    if not isinstance(store, dict):

        store = load_match_details_store()

    store[str(match_id)] = detail_payload

    LOCAL_DETAILS_FILE.write_text(

        json.dumps(store, indent=2, ensure_ascii=False) + "\n",

        encoding="utf-8",

    )

    ok, msg = _github_put_json_file(cfg, DETAILS_PATH, store, f"Aggiorna dettagli partita {match_id}")

    return ok, msg, store





def apply_overrides_to_df(df: pd.DataFrame, overrides: dict[str, dict]) -> pd.DataFrame:

    out = df.copy()

    if not overrides:

        return out

    for idx, row in out.iterrows():

        gid = str(row["ID_Partita"])

        if gid in overrides:

            ov = overrides[gid]

            if "Data" in ov:

                out.loc[idx, "Data"] = str(ov["Data"])

            if "Stato" in ov:

                out.loc[idx, "Stato"] = str(ov["Stato"])

            if "Punti_Casa" in ov:

                out.loc[idx, "Punti_Casa"] = int(ov["Punti_Casa"])

            if "Punti_Trasferta" in ov:

                out.loc[idx, "Punti_Trasferta"] = int(ov["Punti_Trasferta"])

    return out





# ==========================================

# STILI GRAFICI

# ==========================================



GLOBAL_UI_CSS = """

<style>

.stApp {

    background-color: #070d16;

    color: #f1f5f9;

}

section[data-testid="stSidebar"] {

    background-color: #0b1320;

    border-right: 1px solid rgba(148, 163, 184, 0.14);

}

.topbar-card {

    background: linear-gradient(120deg, #0d2240 0%, #133b6e 55%, #194d8c 100%);

    border: 1px solid rgba(255, 255, 255, 0.14);

    border-radius: 14px;

    padding: 18px 22px;

    margin-bottom: 18px;

    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);

}

.topbar-title {

    font-size: 24px;

    font-weight: 900;

    color: #ffffff;

    letter-spacing: -0.3px;

    margin: 0;

}

.topbar-sub {

    font-size: 13px;

    color: #bae6fd;

    margin-top: 4px;

    font-weight: 600;

}

</style>

"""



STANDINGS_CSS = """

<style>

.board-box {

    background: linear-gradient(180deg, #0b192c 0%, #0f2440 100%);

    padding: 16px;

    border-radius: 14px;

    border: 1px solid rgba(148, 163, 184, 0.2);

    margin-bottom: 18px;

    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.28);

}

.board-head {

    display: grid;

    grid-template-columns: 44px 44px minmax(170px, 1.35fr) 36px 36px 36px 52px 52px 54px 54px 54px 60px 134px 48px;

    gap: 8px;

    padding: 0 10px 10px 10px;

    border-bottom: 1px solid rgba(255, 255, 255, 0.12);

    margin-bottom: 8px;

    color: #fbbf24;

    font-weight: 800;

    font-size: 12px;

    letter-spacing: 0.4px;

    text-align: center;

}

.board-head .left { text-align: left; }

.zone-tag {

    font-size: 10.5px;

    font-weight: 800;

    letter-spacing: 0.6px;

    text-transform: uppercase;

    margin: 10px 0 5px 4px;

    display: inline-block;

    padding: 2px 10px;

    border-radius: 6px;

}

.zone-promo { background: #15803d; color: #ffffff; }

.zone-po { background: #b45309; color: #ffffff; }

.zone-pout { background: #b91c1c; color: #ffffff; }

.board-row {

    display: grid;

    grid-template-columns: 44px 44px minmax(170px, 1.35fr) 36px 36px 36px 52px 52px 54px 54px 54px 60px 134px 48px;

    gap: 8px;

    align-items: center;

    background: rgba(15, 28, 48, 0.88);

    border: 1px solid rgba(255, 255, 255, 0.1);

    border-radius: 10px;

    padding: 8px 10px;

    margin-bottom: 6px;

    color: #ffffff;

    transition: transform 0.12s ease, border-color 0.12s ease, background 0.12s ease;

}

.board-row:hover {

    background: rgba(23, 43, 74, 0.96);

    border-color: rgba(251, 191, 36, 0.45);

    transform: translateY(-1px);

}

.board-row.row-promo { border-left: 5px solid #22c55e; }

.board-row.row-po { border-left: 5px solid #f59e0b; }

.board-row.row-pout { border-left: 5px solid #ef4444; }

.board-row.row-qual { border-left: 5px solid #22c55e; }

.board-row.row-out { border-left: 5px solid #ef4444; }

.b-pos {

    font-size: 17px;

    font-weight: 900;

    text-align: center;

    color: #fbbf24;

}

.b-logo {

    width: 36px;

    height: 36px;

    object-fit: contain;

    background: #ffffff;

    border-radius: 8px;

    padding: 2px;

    margin: 0 auto;

    display: block;

}

a.team-link {

    color: #ffffff !important;

    text-decoration: none !important;

    font-weight: 800;

    font-size: 13.5px;

    text-transform: uppercase;

}

a.team-link:hover {

    color: #fbbf24 !important;

    text-decoration: underline !important;

}

.b-sub {

    font-size: 11px;

    font-weight: 700;

    color: #93c5fd;

    margin-top: 2px;

}

.b-val {

    text-align: center;

    font-weight: 700;

    font-size: 13.5px;

    color: #e2e8f0;

}

.streak-track {

    display: inline-flex;

    align-items: center;

    gap: 4px;

    background: #090e17;

    border: 1px solid rgba(255, 255, 255, 0.12);

    border-radius: 8px;

    padding: 4px 10px 4px 6px;

    min-width: 118px;

    justify-content: flex-start;

}

.streak-item {

    position: relative;

    display: inline-flex;

    align-items: center;

    justify-content: center;

}

a.streak-link {

    text-decoration: none !important;

    display: inline-flex;

}

.streak-box {

    display: inline-flex;

    align-items: center;

    justify-content: center;

    width: 20px;

    height: 20px;

    border-radius: 4px;

    font-size: 11px;

    font-weight: 900;

    color: #ffffff;

    line-height: 1;

    cursor: pointer;

    transition: transform 0.12s ease, filter 0.12s ease;

}

.streak-item:hover .streak-box {

    transform: translateY(-2px);

    filter: brightness(1.15);

}

.streak-w {

    background: #16a34a;

    border: 1px solid #22c55e;

}

.streak-l {

    background: #dc2626;

    border: 1px solid #ef4444;

}

.streak-tooltip {

    visibility: hidden;

    opacity: 0;

    pointer-events: none;

    position: absolute;

    bottom: calc(100% + 8px);

    left: 50%;

    transform: translateX(-50%);

    z-index: 9999;

    min-width: 210px;

    max-width: 290px;

    background: #0f172a;

    border: 1px solid rgba(255, 255, 255, 0.2);

    border-radius: 9px;

    padding: 7px 10px;

    box-shadow: 0 10px 24px rgba(0, 0, 0, 0.5);

    text-align: center;

    white-space: normal;

    transition: opacity 0.14s ease, visibility 0.14s ease;

}

.streak-tooltip::after {

    content: "";

    position: absolute;

    top: 100%;

    left: 50%;

    transform: translateX(-50%);

    border-width: 6px;

    border-style: solid;

    border-color: #0f172a transparent transparent transparent;

}

.streak-item:hover .streak-tooltip {

    visibility: visible;

    opacity: 1;

}

.tt-top {

    display: flex;

    align-items: center;

    justify-content: center;

    gap: 6px;

    font-size: 11px;

    font-weight: 700;

    color: #94a3b8;

    margin-bottom: 3px;

}

.tt-badge-w {

    background: rgba(22, 163, 74, 0.25);

    color: #4ade80;

    border-radius: 4px;

    padding: 1px 5px;

    font-size: 10px;

    font-weight: 900;

}

.tt-badge-l {

    background: rgba(220, 38, 38, 0.25);

    color: #f87171;

    border-radius: 4px;

    padding: 1px 5px;

    font-size: 10px;

    font-weight: 900;

}

.tt-match {

    font-size: 11.5px;

    font-weight: 800;

    color: #f8fafc;

    line-height: 1.3;

}

.tt-score {

    color: #fbbf24;

    font-weight: 900;

    margin: 0 4px;

}

.streak-empty {

    color: #64748b;

    font-size: 12px;

    font-weight: 700;

    padding: 0 4px;

}

.b-pts {

    text-align: center;

    font-weight: 900;

    font-size: 16px;

    color: #fbbf24;

}

.badge-ok {

    display: inline-block;

    background: #16a34a;

    color: #ffffff;

    font-size: 10px;

    font-weight: 800;

    padding: 2px 7px;

    border-radius: 5px;

    margin-left: 6px;

}

.badge-no {

    display: inline-block;

    background: rgba(239, 68, 68, 0.22);

    border: 1px solid #ef4444;

    color: #fecaca;

    font-size: 10px;

    font-weight: 800;

    padding: 2px 7px;

    border-radius: 5px;

    margin-left: 6px;

}

.board-head-thirds, .board-row-thirds {

    grid-template-columns: 52px 52px 1fr 50px 50px 50px 66px 156px 62px !important;

}

.board-row.row-highlight-team {

    background: linear-gradient(90deg, rgba(29, 78, 216, 0.34) 0%, rgba(15, 28, 48, 0.94) 100%);

    border-color: rgba(96, 165, 250, 0.75);

    box-shadow: 0 0 0 1px rgba(96, 165, 250, 0.35);

}



/* Classifica Marcatori */

.scorers-head {

    display: grid;

    grid-template-columns: 46px 42px minmax(160px, 1.25fr) minmax(175px, 1.35fr) 44px 44px 58px 54px 54px 66px 64px 64px;

    gap: 8px;

    padding: 0 10px 10px 10px;

    border-bottom: 1px solid rgba(255, 255, 255, 0.14);

    margin-bottom: 8px;

    color: #fbbf24;

    font-weight: 800;

    font-size: 11.5px;

    letter-spacing: 0.4px;

    text-align: center;

}

.scorers-head .left { text-align: left; }

.scorer-row {

    display: grid;

    grid-template-columns: 46px 42px minmax(160px, 1.25fr) minmax(175px, 1.35fr) 44px 44px 58px 54px 54px 66px 64px 64px;

    gap: 8px;

    align-items: center;

    background: rgba(15, 28, 48, 0.88);

    border: 1px solid rgba(255, 255, 255, 0.1);

    border-radius: 10px;

    padding: 8px 10px;

    margin-bottom: 6px;

    color: #ffffff;

    transition: transform 0.12s ease, border-color 0.12s ease, background 0.12s ease;

}

.scorer-row:hover {

    background: rgba(23, 43, 74, 0.96);

    border-color: rgba(251, 191, 36, 0.5);

    transform: translateY(-1px);

}

.scorer-row.top-1 {

    border-left: 5px solid #fbbf24;

    background: linear-gradient(90deg, rgba(251, 191, 36, 0.16) 0%, rgba(15, 28, 48, 0.92) 100%);

}

.scorer-row.top-2 {

    border-left: 5px solid #cbd5e1;

}

.scorer-row.top-3 {

    border-left: 5px solid #d97706;

}

.scorer-row.toritto-player {

    box-shadow: inset 0 0 0 1px rgba(96, 165, 250, 0.45);

}

a.scorer-player-link {

    color: #ffffff !important;

    text-decoration: none !important;

    font-weight: 900;

    font-size: 13.5px;

}

a.scorer-player-link:hover {

    color: #fbbf24 !important;

    text-decoration: underline !important;

}

a.scorer-team-link {

    color: #93c5fd !important;

    text-decoration: none !important;

    font-weight: 700;

    font-size: 11.5px;

    text-transform: uppercase;

}

a.scorer-team-link:hover {

    color: #fbbf24 !important;

    text-decoration: underline !important;

}

.sc-num-pill {

    display: inline-block;

    background: rgba(15, 23, 42, 0.9);

    border: 1px solid rgba(251, 191, 36, 0.4);

    color: #fbbf24;

    border-radius: 5px;

    padding: 1px 6px;

    font-size: 11px;

    font-weight: 900;

    margin-right: 6px;

}



/* Pannello Livello del Girone & Analisi Tecnica */

.lvl-kpi-grid {

    display: grid;

    grid-template-columns: repeat(4, minmax(0, 1fr));

    gap: 12px;

    margin: 6px 0 16px 0;

}

@media (max-width: 850px) {

    .lvl-kpi-grid {

        grid-template-columns: repeat(2, minmax(0, 1fr));

    }

}

.lvl-kpi-card {

    background: linear-gradient(145deg, #0c1a2f 0%, #132847 100%);

    border: 1px solid rgba(148, 163, 184, 0.24);

    border-top: 3px solid #fbbf24;

    border-radius: 12px;

    padding: 13px 15px;

    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.28);

}

.lvl-kpi-card.green { border-top-color: #22c55e; }

.lvl-kpi-card.blue { border-top-color: #38bdf8; }

.lvl-kpi-card.purple { border-top-color: #a855f7; }

.lvl-kpi-lbl {

    font-size: 10.5px;

    font-weight: 800;

    letter-spacing: 0.6px;

    text-transform: uppercase;

    color: #94a3b8;

}

.lvl-kpi-val {

    font-size: 22px;

    font-weight: 900;

    color: #ffffff;

    margin-top: 4px;

    line-height: 1.1;

}

.lvl-kpi-sub {

    font-size: 11px;

    font-weight: 700;

    color: #93c5fd;

    margin-top: 5px;

    white-space: nowrap;

    overflow: hidden;

    text-overflow: ellipsis;

}

.lvl-section-box {

    background: linear-gradient(180deg, #0b1627 0%, #0e1d33 100%);

    border: 1px solid rgba(148, 163, 184, 0.22);

    border-radius: 14px;

    padding: 16px 18px;

    margin-bottom: 14px;

    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.28);

}

.lvl-sec-hdr {

    display: flex;

    align-items: center;

    justify-content: space-between;

    flex-wrap: wrap;

    gap: 8px;

    padding-bottom: 10px;

    margin-bottom: 12px;

    border-bottom: 1px solid rgba(148, 163, 184, 0.16);

}

.lvl-sec-title {

    font-size: 13px;

    font-weight: 900;

    letter-spacing: 0.5px;

    text-transform: uppercase;

    color: #fbbf24;

}

.lvl-sec-hint {

    font-size: 11px;

    font-weight: 700;

    color: #94a3b8;

}

.q-diff-table {

    width: 100%;

    border-collapse: collapse;

    font-size: 12.5px;

    color: #f1f5f9;

}

.q-diff-table th {

    background: #132540;

    color: #fbbf24;

    font-size: 11px;

    font-weight: 800;

    text-transform: uppercase;

    letter-spacing: 0.5px;

    padding: 9px 10px;

    text-align: center;

    border-bottom: 1px solid rgba(148, 163, 184, 0.25);

}

.q-diff-table th.left { text-align: left; }

.q-diff-table td {

    padding: 8px 10px;

    text-align: center;

    border-bottom: 1px solid rgba(148, 163, 184, 0.12);

    font-weight: 700;

}

.q-diff-table td.team-cell {

    text-align: left;

    font-weight: 800;

    color: #f8fafc;

    display: flex;

    align-items: center;

    gap: 8px;

}

.q-diff-table td.team-cell img {

    width: 24px;

    height: 24px;

    object-fit: contain;

    background: #ffffff;

    border-radius: 6px;

    padding: 2px;

}

.q-diff-table tr:hover td {

    background: rgba(30, 58, 95, 0.45);

}

.q-pill-pos {

    display: inline-block;

    min-width: 52px;

    padding: 2px 8px;

    border-radius: 6px;

    background: rgba(22, 163, 74, 0.22);

    border: 1px solid rgba(74, 222, 128, 0.45);

    color: #4ade80;

    font-weight: 900;

}

.q-pill-neg {

    display: inline-block;

    min-width: 52px;

    padding: 2px 8px;

    border-radius: 6px;

    background: rgba(220, 38, 38, 0.22);

    border: 1px solid rgba(248, 113, 113, 0.45);

    color: #f87171;

    font-weight: 900;

}

.q-pill-zero {

    display: inline-block;

    min-width: 52px;

    padding: 2px 8px;

    border-radius: 6px;

    background: rgba(148, 163, 184, 0.16);

    color: #cbd5e1;

    font-weight: 800;

}

</style>

"""



CALENDAR_CSS = """

<style>

.cal-filter-banner {

    background: linear-gradient(135deg, #0c192d 0%, #132746 100%);

    border: 1px solid rgba(148, 163, 184, 0.26);

    border-left: 4px solid #fbbf24;

    border-radius: 14px;

    padding: 13px 16px;

    margin-bottom: 12px;

    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.26);

    display: flex;

    align-items: center;

    justify-content: space-between;

    flex-wrap: wrap;

    gap: 10px;

}

.cal-filter-title {

    font-size: 13px;

    font-weight: 900;

    letter-spacing: 0.6px;

    text-transform: uppercase;

    color: #fbbf24;

}

.cal-filter-sub {

    font-size: 11.5px;

    font-weight: 600;

    color: #cbd5e1;

    margin-top: 2px;

}

.cal-filter-pills {

    display: flex;

    align-items: center;

    gap: 8px;

    flex-wrap: wrap;

}

.cal-pill {

    background: rgba(15, 23, 42, 0.85);

    border: 1px solid rgba(251, 191, 36, 0.35);

    color: #f8fafc;

    border-radius: 999px;

    padding: 4px 11px;

    font-size: 11px;

    font-weight: 800;

}

.cal-pill span {

    color: #fbbf24;

    font-weight: 900;

}

div[data-testid="stMultiSelect"] > label {

    font-size: 12px !important;

    font-weight: 800 !important;

    text-transform: uppercase !important;

    letter-spacing: 0.5px !important;

    color: #93c5fd !important;

    margin-bottom: 4px !important;

}

div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div {

    background-color: #0e1a2e !important;

    border: 1px solid rgba(148, 163, 184, 0.35) !important;

    border-radius: 11px !important;

    min-height: 44px !important;

    box-shadow: inset 0 1px 3px rgba(0, 0, 0, 0.3) !important;

}

div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div:focus-within {

    border-color: #fbbf24 !important;

    box-shadow: 0 0 0 1px #fbbf24 !important;

}

div[data-testid="stMultiSelect"] span[data-baseweb="tag"] {

    background: linear-gradient(90deg, #1d4ed8 0%, #1e40af 100%) !important;

    border: 1px solid rgba(147, 197, 253, 0.45) !important;

    border-radius: 7px !important;

    color: #ffffff !important;

    font-weight: 700 !important;

}

.cal-phase-hdr {

    background: linear-gradient(90deg, #10243e 0%, #193861 100%);

    border: 1px solid rgba(148, 163, 184, 0.25);

    border-left: 4px solid #fbbf24;

    border-radius: 10px;

    padding: 9px 14px;

    margin-top: 8px;

    margin-bottom: 12px;

    font-size: 12.5px;

    font-weight: 900;

    letter-spacing: 0.6px;

    color: #f8fafc;

    text-transform: uppercase;

}

.cal-board {

    background: #0d1624;

    border: 1px solid rgba(148, 163, 184, 0.22);

    border-radius: 12px;

    overflow: hidden;

    margin-bottom: 16px;

    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.28);

}

.cal-board-head {

    display: grid;

    grid-template-columns: 128px 1fr 94px 1fr;

    gap: 8px;

    align-items: center;

    padding: 9px 12px;

    background: linear-gradient(90deg, #13243b 0%, #1a3150 100%);

    border-bottom: 1px solid rgba(148, 163, 184, 0.22);

    color: #cbd5e1;

    font-size: 10.5px;

    font-weight: 800;

    letter-spacing: 0.5px;

    text-transform: uppercase;

}

.cal-board-head .c-center { text-align: center; color: #fbbf24; }

.cal-board-head .c-right { text-align: right; }

.cal-board-head .c-left { text-align: left; }

a.cal-row-link {

    text-decoration: none !important;

    color: inherit !important;

    display: block;

}

.cal-row-card {

    display: grid;

    grid-template-columns: 128px 1fr 94px 1fr;

    gap: 8px;

    align-items: center;

    padding: 11px 12px;

    background: #0e1726;

    border-bottom: 1px solid rgba(148, 163, 184, 0.12);

    transition: background 0.14s ease, transform 0.12s ease;

    cursor: pointer;

}

.cal-row-card:nth-child(even) {

    background: #111c2e;

}

.cal-row-card:hover {

    background: #182942;

}

.cal-row-card:last-child {

    border-bottom: none;

}

.cal-round-col {

    line-height: 1.25;

}

.cal-round-league {

    font-size: 10px;

    font-weight: 700;

    color: #94a3b8;

}

.cal-round-num {

    font-size: 11px;

    font-weight: 900;

    color: #fbbf24;

}

.cal-round-date {

    font-size: 11px;

    font-weight: 800;

    color: #f8fafc;

    margin-top: 1px;

}

.cal-side-home {

    display: flex;

    align-items: center;

    justify-content: flex-end;

    gap: 7px;

    text-align: right;

    min-width: 0;

}

.cal-side-away {

    display: flex;

    align-items: center;

    justify-content: flex-start;

    gap: 7px;

    text-align: left;

    min-width: 0;

}

.cal-side-name {

    font-size: 12px;

    font-weight: 700;

    color: #cbd5e1;

    line-height: 1.18;

}

.cal-side-name.win {

    color: #ffffff;

    font-weight: 900;

}

.cal-side-logo {

    width: 30px;

    height: 30px;

    object-fit: contain;

    background: #ffffff;

    border-radius: 50%;

    padding: 2px;

    border: 1px solid rgba(148, 163, 184, 0.35);

    flex-shrink: 0;

}

.cal-score-box {

    text-align: center;

    line-height: 1.15;

}

.cal-score-line {

    font-size: 17px;

    font-weight: 900;

    letter-spacing: 0.4px;

    white-space: nowrap;

}

.cal-pts-win { color: #f8fafc; }

.cal-pts-lose { color: #94a3b8; }

.cal-pts-vs { color: #fbbf24; font-size: 14px; }

.cal-state-sub {

    font-size: 9px;

    font-weight: 800;

    letter-spacing: 0.6px;

    color: #94a3b8;

    margin-top: 2px;

    text-transform: uppercase;

}

.cal-state-sub.done { color: #4ade80; }

.cal-state-sub.todo { color: #7dd3fc; }

@media (max-width: 820px) {

    .cal-board-head { display: none; }

    .cal-row-card {

        grid-template-columns: 1fr auto 1fr;

        gap: 8px;

        padding: 12px;

    }

    .cal-round-col {

        grid-column: 1 / -1;

        display: flex;

        justify-content: space-between;

        align-items: center;

        padding-bottom: 6px;

        border-bottom: 1px solid rgba(148, 163, 184, 0.12);

    }

    .cal-side-name { font-size: 11.5px; }

    .cal-side-logo { width: 28px; height: 28px; }

    .cal-score-line { font-size: 16px; }

}

</style>

"""



TEAMS_GRID_CSS = """

<style>

.teams-row-4 {

    display: grid;

    grid-template-columns: repeat(4, minmax(0, 1fr));

    gap: 20px;

    margin-bottom: 24px;

}

.teams-row-3 {

    display: grid;

    grid-template-columns: repeat(3, minmax(0, 1fr));

    gap: 20px;

    max-width: 76%;

    margin: 0 auto 26px auto;

}

@media (max-width: 1100px) {

    .teams-row-4, .teams-row-3 {

        grid-template-columns: repeat(2, minmax(0, 1fr));

        max-width: 100%;

    }

}

@media (max-width: 580px) {

    .teams-row-4, .teams-row-3 {

        grid-template-columns: 1fr;

        max-width: 100%;

    }

}

a.team-tile-link {

    text-decoration: none !important;

    color: inherit !important;

    display: flex;

    flex-direction: column;

    align-items: center;

}

.team-square-card {

    width: 100%;

    aspect-ratio: 1 / 1;

    background: radial-gradient(circle at 50% 34%, rgba(37, 99, 235, 0.34) 0%, rgba(13, 29, 52, 0.96) 58%, #091323 100%);

    border: 1.5px solid rgba(148, 163, 184, 0.3);

    border-radius: 20px;

    padding: 14px;

    display: flex;

    flex-direction: column;

    align-items: center;

    justify-content: space-between;

    text-align: center;

    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.42);

    transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease, background 0.18s ease;

    cursor: pointer;

    position: relative;

    overflow: hidden;

}

.team-square-card::before {

    content: "";

    position: absolute;

    top: 0;

    left: 0;

    right: 0;

    height: 4px;

    background: linear-gradient(90deg, #1d4ed8 0%, #fbbf24 50%, #1d4ed8 100%);

    opacity: 0.75;

}

a.team-tile-link:hover .team-square-card {

    transform: translateY(-6px);

    border-color: #fbbf24;

    background: radial-gradient(circle at 50% 34%, rgba(251, 191, 36, 0.25) 0%, rgba(18, 40, 71, 0.98) 60%, #0b172a 100%);

    box-shadow: 0 16px 34px rgba(251, 191, 36, 0.24);

}

.ts-watermark {

    position: absolute;

    top: 42%;

    left: 50%;

    transform: translate(-50%, -50%) scale(1.85);

    width: 75%;

    height: 75%;

    object-fit: contain;

    opacity: 0.06;

    pointer-events: none;

    filter: grayscale(30%);

    z-index: 0;

}

.ts-top-row {

    width: 100%;

    display: flex;

    align-items: center;

    justify-content: space-between;

    font-size: 11.5px;

    font-weight: 900;

    z-index: 2;

}

.ts-pos-pill {

    background: rgba(251, 191, 36, 0.2);

    color: #fbbf24;

    border: 1px solid rgba(251, 191, 36, 0.5);

    border-radius: 999px;

    padding: 3px 10px;

}

.ts-pts-pill {

    background: rgba(15, 23, 42, 0.88);

    color: #bae6fd;

    border: 1px solid rgba(148, 163, 184, 0.3);

    border-radius: 999px;

    padding: 3px 10px;

}

.ts-logo-stage {

    flex: 1;

    width: 100%;

    display: flex;

    align-items: center;

    justify-content: center;

    padding: 6px 0;

    z-index: 2;

}

.ts-logo-box {

    width: 118px;

    height: 118px;

    background: #ffffff;

    border-radius: 22px;

    padding: 9px;

    display: flex;

    align-items: center;

    justify-content: center;

    border: 2.5px solid rgba(255, 255, 255, 0.9);

    box-shadow: 0 10px 24px rgba(0, 0, 0, 0.42), 0 0 0 5px rgba(255, 255, 255, 0.08);

    transition: transform 0.18s ease, box-shadow 0.18s ease;

}

a.team-tile-link:hover .ts-logo-box {

    transform: scale(1.06);

    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.5), 0 0 0 5px rgba(251, 191, 36, 0.28);

}

.ts-logo-box img {

    width: 100%;

    height: 100%;

    object-fit: contain;

}

.ts-bottom-panel {

    width: 100%;

    background: rgba(8, 14, 24, 0.84);

    border: 1px solid rgba(148, 163, 184, 0.22);

    border-radius: 12px;

    padding: 8px 10px;

    z-index: 2;

    backdrop-filter: blur(4px);

}

.ts-metrics-row {

    display: flex;

    align-items: center;

    justify-content: space-between;

    font-size: 11.5px;

    font-weight: 800;

    color: #e2e8f0;

    margin-bottom: 6px;

}

.ts-rec-w { color: #4ade80; font-weight: 900; }

.ts-rec-l { color: #f87171; font-weight: 900; }

.ts-diff-pos { color: #4ade80; font-weight: 900; }

.ts-diff-neg { color: #f87171; font-weight: 900; }

.ts-diff-zero { color: #94a3b8; font-weight: 800; }

.ts-streak-pills {

    display: flex;

    align-items: center;

    justify-content: center;

    gap: 5px;

}

.ts-mini-w {

    display: inline-flex;

    align-items: center;

    justify-content: center;

    width: 20px;

    height: 20px;

    border-radius: 5px;

    font-size: 10.5px;

    font-weight: 900;

    background: #16a34a;

    color: #ffffff;

    border: 1px solid #22c55e;

}

.ts-mini-l {

    display: inline-flex;

    align-items: center;

    justify-content: center;

    width: 20px;

    height: 20px;

    border-radius: 5px;

    font-size: 10.5px;

    font-weight: 900;

    background: #dc2626;

    color: #ffffff;

    border: 1px solid #ef4444;

}

.ts-mini-none {

    font-size: 10.5px;

    color: #94a3b8;

    font-weight: 700;

}

.ts-caption-below {

    margin-top: 10px;

    font-size: 13px;

    font-weight: 900;

    color: #f8fafc;

    text-align: center;

    text-transform: uppercase;

    line-height: 1.25;

    letter-spacing: 0.2px;

    transition: color 0.15s ease;

}

a.team-tile-link:hover .ts-caption-below {

    color: #fbbf24;

}

</style>

"""



MATCH_DETAIL_CSS = """

<style>

.md-hero {

    background: linear-gradient(135deg, #09182b 0%, #102a4c 55%, #163b69 100%);

    border: 1px solid rgba(148, 163, 184, 0.24);

    border-radius: 14px;

    padding: 22px 20px;

    margin-bottom: 16px;

    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);

    overflow: hidden;

}

.md-grid {

    display: grid;

    grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);

    gap: 16px;

    align-items: center;

    text-align: center;

    width: 100%;

}

.md-team-block {

    display: flex;

    flex-direction: column;

    align-items: center;

    justify-content: flex-start;

    gap: 9px;

    min-width: 0;

    width: 100%;

}

.md-logo-box {

    width: 72px;

    height: 72px;

    background: #ffffff;

    border-radius: 16px;

    padding: 8px;

    display: flex;

    align-items: center;

    justify-content: center;

    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35);

    flex-shrink: 0;

}

.md-logo-box img {

    max-width: 100%;

    max-height: 100%;

    object-fit: contain;

}

.md-team-name {

    font-size: 14px;

    font-weight: 800;

    color: #f8fafc;

    text-transform: uppercase;

    line-height: 1.25;

    word-break: break-word;

    max-width: 100%;

    padding: 0 4px;

}

.md-center {

    display: flex;

    flex-direction: column;

    align-items: center;

    justify-content: center;

    gap: 4px;

    padding: 0 10px;

    flex-shrink: 0;

    white-space: nowrap;

}

.md-date {

    font-size: 12px;

    font-weight: 700;

    color: #bae6fd;

}

.md-score {

    font-size: clamp(30px, 3.6vw, 44px);

    font-weight: 900;

    color: #ffffff;

    letter-spacing: 1.5px;

    line-height: 1.1;

    white-space: nowrap;

}

.md-status {

    font-size: 11px;

    font-weight: 800;

    letter-spacing: 1.2px;

    color: #fbbf24;

    text-transform: uppercase;

}

@media (max-width: 680px) {

    .md-grid {

        grid-template-columns: 1fr;

        gap: 12px;

    }

    .md-logo-box {

        width: 58px;

        height: 58px;

    }

    .md-score {

        font-size: 32px;

    }

}

.md-sec-card {

    background: linear-gradient(180deg, #0d1828 0%, #0a121f 100%);

    border: 1px solid rgba(148, 163, 184, 0.2);

    border-radius: 14px;

    padding: 18px;

    margin-bottom: 16px;

    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25);

}

.md-sec-title {

    font-size: 13px;

    font-weight: 900;

    letter-spacing: 0.8px;

    text-transform: uppercase;

    color: #fbbf24;

    margin-bottom: 14px;

    display: flex;

    align-items: center;

    justify-content: space-between;

}

.md-res-table {

    width: 100%;

    border-collapse: collapse;

    color: #f1f5f9;

    font-size: 13.5px;

}

.md-res-table th {

    text-align: center;

    color: #94a3b8;

    font-size: 11.5px;

    font-weight: 800;

    text-transform: uppercase;

    padding: 9px 10px;

    border-bottom: 1px solid rgba(148, 163, 184, 0.22);

    background: rgba(15, 23, 42, 0.65);

}

.md-res-table th.team-col, .md-res-table td.team-col {

    text-align: left;

    font-weight: 800;

}

.md-res-table td {

    text-align: center;

    padding: 10px;

    border-bottom: 1px solid rgba(148, 163, 184, 0.1);

}

.md-res-table td.tot-col {

    font-weight: 900;

    color: #fbbf24;

    font-size: 15px;

}

.lba-box-card {

    margin-bottom: 20px;

    border-radius: 14px;

    overflow: hidden;

    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);

    border: 1px solid rgba(148, 163, 184, 0.28);

    background: #ffffff;

}

.lba-team-banner {

    display: flex;

    align-items: center;

    justify-content: space-between;

    gap: 14px;

    background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);

    color: #ffffff;

    padding: 14px 18px;

    border-bottom: 2px solid #f59e0b;

}

.lba-banner-left {

    display: flex;

    align-items: center;

    gap: 14px;

}

.lba-team-logo {

    width: 46px;

    height: 46px;

    object-fit: contain;

    background: #ffffff;

    border-radius: 10px;

    padding: 4px;

    box-shadow: 0 3px 10px rgba(0, 0, 0, 0.25);

}

.lba-team-title {

    font-size: 18px;

    font-weight: 900;

    color: #ffffff;

    letter-spacing: -0.2px;

    text-transform: uppercase;

    line-height: 1.15;

}

.lba-team-coach {

    font-size: 12px;

    font-weight: 600;

    color: #cbd5e1;

    margin-top: 3px;

}

.lba-tag-pill {

    font-size: 10.5px;

    font-weight: 800;

    text-transform: uppercase;

    letter-spacing: 0.6px;

    padding: 4px 10px;

    border-radius: 999px;

    background: rgba(251, 191, 36, 0.16);

    color: #fbbf24;

    border: 1px solid rgba(251, 191, 36, 0.45);

    white-space: nowrap;

}

.lba-table-wrap {

    width: 100%;

    overflow-x: auto;

    background: #ffffff;

}

table.lba-box {

    width: 100%;

    border-collapse: collapse;

    font-size: 12px;

    color: #1e293b;

}

table.lba-box.full-stats {

    min-width: 900px;

}

table.lba-box.compact-stats {

    min-width: 580px;

}

table.lba-box th.grp-hdr {

    background: #1e293b;

    color: #f8fafc;

    font-weight: 800;

    font-size: 10px;

    letter-spacing: 0.6px;

    padding: 6px 6px;

    text-align: center;

    border-right: 1px solid #334155;

}

table.lba-box th.grp-empty {

    background: #1e293b;

    border-right: 1px solid #334155;

}

table.lba-box th.sub-hdr {

    background: #f8fafc;

    color: #334155;

    font-weight: 800;

    font-size: 10px;

    padding: 7px 6px;

    text-align: center;

    border-bottom: 2px solid #cbd5e1;

    border-right: 1px solid #e2e8f0;

}

table.lba-box th.sub-hdr.left-col {

    text-align: left;

    padding-left: 12px;

}

table.lba-box th.sub-hdr.pts-col {

    color: #d97706;

}

table.lba-box td {

    padding: 7px 6px;

    text-align: center;

    border-bottom: 1px solid #e2e8f0;

    border-right: 1px solid #f1f5f9;

    font-weight: 500;

}

table.lba-box td.player-name {

    text-align: left;

    padding-left: 12px;

    font-weight: 700;

    color: #0f172a;

    white-space: nowrap;

}

.num-badge {

    display: inline-block;

    min-width: 24px;

    padding: 1px 6px;

    border-radius: 5px;

    background: #f1f5f9;

    color: #0f172a;

    font-weight: 800;

    font-size: 11px;

    margin-right: 6px;

    border: 1px solid #cbd5e1;

}

table.lba-box td.pts-val {

    font-weight: 900;

    color: #d97706;

}

table.lba-box td.pct-val {

    font-weight: 800;

    color: #d97706;

}

table.lba-box td.sf-check {

    color: #15803d;

    font-weight: 900;

}

table.lba-box td.pm-pos {

    color: #15803d;

    font-weight: 800;

}

table.lba-box td.pm-neg {

    color: #dc2626;

    font-weight: 800;

}

table.lba-box tr:nth-child(even) td {

    background: #fcfcfd;

}

table.lba-box tr.total-row td {

    background: #e2e8f0;

    font-weight: 900;

    color: #0f172a;

    border-top: 2px solid #94a3b8;

    font-size: 12.5px;

}

table.lba-box tr.total-row td.pts-val,

table.lba-box tr.total-row td.pct-val {

    color: #b45309;

}

.formation-3col {

    display: grid;

    grid-template-columns: minmax(215px, 1fr) minmax(420px, 600px) minmax(215px, 1fr);

    gap: 14px;

    align-items: center;

}

@media (max-width: 1100px) {

    .formation-3col {

        grid-template-columns: 1fr;

    }

}

.roster-side-card {

    background: #0d1624;

    border: 1px solid rgba(148, 163, 184, 0.22);

    border-radius: 12px;

    padding: 12px 14px;

    height: 100%;

}

.roster-side-head {

    display: flex;

    align-items: center;

    gap: 8px;

    padding-bottom: 8px;

    margin-bottom: 8px;

    border-bottom: 1px solid rgba(148, 163, 184, 0.18);

    font-size: 12px;

    font-weight: 900;

    color: #f8fafc;

    text-transform: uppercase;

}

.roster-side-head img {

    width: 24px;

    height: 24px;

    object-fit: contain;

    background: #ffffff;

    border-radius: 5px;

    padding: 2px;

}

.roster-group-lbl {

    font-size: 10px;

    font-weight: 800;

    letter-spacing: 0.6px;

    text-transform: uppercase;

    color: #fbbf24;

    margin-bottom: 6px;

}

.roster-player-line {

    display: flex;

    align-items: center;

    gap: 7px;

    padding: 4px 6px;

    border-radius: 6px;

    font-size: 12px;

    font-weight: 700;

    color: #f1f5f9;

    margin-bottom: 3px;

    background: rgba(15, 23, 42, 0.75);

}

.roster-player-line.starter {

    border-left: 3px solid #22c55e;

}

.roster-num-pill {

    min-width: 24px;

    text-align: center;

    font-size: 11px;

    font-weight: 900;

    color: #fbbf24;

    background: rgba(30, 41, 59, 0.95);

    border-radius: 4px;

    padding: 1px 4px;

}

.roster-divider {

    border: none;

    border-top: 1px dashed rgba(148, 163, 184, 0.35);

    margin: 8px 0;

}

.court-compact-wrap {

    display: flex;

    flex-direction: column;

    align-items: center;

    width: 100%;

}

.court-stage {

    position: relative;

    width: 100%;

    max-width: 600px;

    aspect-ratio: 28 / 15;

    min-height: 270px;

    border-radius: 14px;

    overflow: hidden;

    border: 1.5px solid rgba(148, 163, 184, 0.32);

    background: radial-gradient(circle at center, #1c2b45 0%, #101929 100%);

    box-shadow: 0 12px 26px rgba(0, 0, 0, 0.45), inset 0 0 28px rgba(0, 0, 0, 0.45);

}

.court-svg-bg {

    position: absolute;

    inset: 0;

    width: 100%;

    height: 100%;

    z-index: 1;

}

.court-players-layer {

    position: relative;

    z-index: 2;

    display: grid;

    grid-template-columns: 1fr 1fr;

    height: 100%;

    padding: 12px 10px;

    gap: 10px;

}

.half-court-col {

    display: flex;

    flex-direction: column;

    justify-content: space-between;

    align-items: center;

}

.half-row-top, .half-row-bot {

    display: flex;

    justify-content: center;

    gap: 12px;

    flex-wrap: wrap;

}

.half-row-mid {

    display: flex;

    justify-content: center;

}

.jersey-card {

    display: flex;

    flex-direction: column;

    align-items: center;

    gap: 2px;

    transition: transform 0.16s ease;

}

.jersey-card:hover {

    transform: translateY(-3px) scale(1.08);

}

.jersey-svg-wrap {

    width: 44px;

    height: 46px;

    display: flex;

    align-items: center;

    justify-content: center;

    filter: drop-shadow(0 5px 8px rgba(0, 0, 0, 0.52));

}

.jersey-name {

    background: rgba(9, 15, 27, 0.88);

    color: #f8fafc;

    border: 1px solid rgba(255, 255, 255, 0.18);

    border-radius: 6px;

    padding: 1px 7px;

    font-size: 10px;

    font-weight: 800;

    text-transform: uppercase;

    letter-spacing: 0.3px;

    max-width: 96px;

    white-space: nowrap;

    overflow: hidden;

    text-overflow: ellipsis;

    box-shadow: 0 3px 8px rgba(0, 0, 0, 0.35);

}

.hist-grid {

    display: grid;

    grid-template-columns: 1fr 1fr;

    gap: 16px;

}

@media (max-width: 850px) {

    .hist-grid {

        grid-template-columns: 1fr;

    }

}

.hist-col {

    background: #0d1624;

    border: 1px solid rgba(148, 163, 184, 0.2);

    border-radius: 12px;

    padding: 14px;

}

.hist-col-head {

    display: flex;

    align-items: center;

    gap: 10px;

    padding-bottom: 10px;

    margin-bottom: 10px;

    border-bottom: 1px solid rgba(148, 163, 184, 0.18);

    font-size: 13px;

    font-weight: 900;

    color: #ffffff;

    text-transform: uppercase;

}

.hist-col-head img {

    width: 28px;

    height: 28px;

    object-fit: contain;

    background: #ffffff;

    border-radius: 6px;

    padding: 2px;

}

.hist-item {

    display: grid;

    grid-template-columns: 62px 1fr auto;

    gap: 8px;

    align-items: center;

    padding: 8px 10px;

    border-radius: 8px;

    background: rgba(15, 23, 42, 0.85);

    border: 1px solid rgba(148, 163, 184, 0.12);

    margin-bottom: 7px;

    font-size: 12px;

}

.hist-badge-w {

    background: rgba(22, 163, 74, 0.22);

    color: #4ade80;

    border: 1px solid rgba(74, 222, 128, 0.45);

    border-radius: 5px;

    padding: 2px 6px;

    font-weight: 900;

    font-size: 10.5px;

    text-align: center;

}

.hist-badge-l {

    background: rgba(220, 38, 38, 0.22);

    color: #f87171;

    border: 1px solid rgba(248, 113, 113, 0.45);

    border-radius: 5px;

    padding: 2px 6px;

    font-weight: 900;

    font-size: 10.5px;

    text-align: center;

}

.hist-score {

    font-weight: 900;

    color: #fbbf24;

    white-space: nowrap;

}

.team-hero {

    background: linear-gradient(135deg, #09182b 0%, #10325c 100%);

    border: 1px solid rgba(148, 163, 184, 0.24);

    border-radius: 14px;

    padding: 20px;

    margin-bottom: 16px;

    display: flex;

    align-items: center;

    gap: 18px;

}

.team-hero-title {

    font-size: 23px;

    font-weight: 900;

    color: #ffffff;

    text-transform: uppercase;

}

.team-hero-sub {

    font-size: 13px;

    font-weight: 700;

    color: #bae6fd;

    margin-top: 2px;

}

.kpi-grid {

    display: grid;

    grid-template-columns: repeat(auto-fit, minmax(115px, 1fr));

    gap: 10px;

    margin-bottom: 16px;

}

.kpi-card {

    background: #0d1624;

    border: 1px solid rgba(148, 163, 184, 0.18);

    border-radius: 10px;

    padding: 12px;

    text-align: center;

}

.kpi-label {

    font-size: 11px;

    font-weight: 800;

    color: #94a3b8;

    text-transform: uppercase;

}

.kpi-val {

    font-size: 20px;

    font-weight: 900;

    color: #fbbf24;

    margin-top: 2px;

}



/* Stili dedicati pagina Scouting */

.sc-comp-grid {

    display: grid;

    grid-template-columns: repeat(4, minmax(0, 1fr));

    gap: 12px;

    margin-bottom: 18px;

}

@media (max-width: 900px) {

    .sc-comp-grid {

        grid-template-columns: repeat(2, minmax(0, 1fr));

    }

}

.sc-comp-card {

    background: linear-gradient(155deg, #0d1b31 0%, #132949 100%);

    border: 1px solid rgba(148, 163, 184, 0.24);

    border-radius: 13px;

    padding: 13px 15px;

    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.28);

}

.sc-comp-title {

    font-size: 10.5px;

    font-weight: 800;

    text-transform: uppercase;

    letter-spacing: 0.6px;

    color: #94a3b8;

    margin-bottom: 8px;

}

.sc-duel-row {

    display: flex;

    align-items: center;

    justify-content: space-between;

    gap: 8px;

}

.sc-duel-side {

    display: flex;

    flex-direction: column;

}

.sc-duel-side.right {

    text-align: right;

}

.sc-duel-tag {

    font-size: 10px;

    font-weight: 800;

    color: #93c5fd;

    text-transform: uppercase;

}

.sc-duel-num {

    font-size: 19px;

    font-weight: 900;

    color: #f8fafc;

    line-height: 1.15;

}

.sc-duel-num.better {

    color: #4ade80;

}

.sc-duel-vs {

    font-size: 11px;

    font-weight: 900;

    color: #fbbf24;

    background: rgba(15, 23, 42, 0.8);

    border-radius: 6px;

    padding: 2px 6px;

}

.sc-duel-delta {

    margin-top: 7px;

    padding-top: 6px;

    border-top: 1px solid rgba(148, 163, 184, 0.14);

    font-size: 11px;

    font-weight: 800;

    color: #cbd5e1;

    text-align: center;

}

.sc-lineup-card {

    background: linear-gradient(180deg, #0c1729 0%, #102038 100%);

    border: 1px solid rgba(148, 163, 184, 0.24);

    border-radius: 14px;

    overflow: hidden;

    box-shadow: 0 10px 24px rgba(0, 0, 0, 0.32);

    height: 100%;

}

.sc-lineup-head {

    padding: 12px 15px;

    display: flex;

    align-items: center;

    gap: 10px;

    border-bottom: 2px solid #fbbf24;

    background: #0f1e35;

}

.sc-lineup-head img {

    width: 32px;

    height: 32px;

    object-fit: contain;

    background: #ffffff;

    border-radius: 8px;

    padding: 3px;

}

.sc-lineup-team {

    font-size: 13.5px;

    font-weight: 900;

    color: #ffffff;

    text-transform: uppercase;

}

.sc-lineup-body {

    padding: 14px 15px;

}

.sc-split-bar-wrap {

    margin-bottom: 14px;

}

.sc-split-labels {

    display: flex;

    justify-content: space-between;

    font-size: 11.5px;

    font-weight: 800;

    margin-bottom: 5px;

}

.sc-split-track {

    width: 100%;

    height: 10px;

    border-radius: 999px;

    background: #1e293b;

    overflow: hidden;

    display: flex;

    border: 1px solid rgba(148, 163, 184, 0.25);

}

.sc-split-fill-s {

    background: linear-gradient(90deg, #f59e0b 0%, #fbbf24 100%);

    height: 100%;

}

.sc-split-fill-b {

    background: linear-gradient(90deg, #2563eb 0%, #38bdf8 100%);

    height: 100%;

}

.sc-starter-list {

    display: flex;

    flex-direction: column;

    gap: 6px;

    margin-top: 8px;

}

.sc-starter-row {

    display: grid;

    grid-template-columns: 36px 1fr auto auto auto;

    gap: 8px;

    align-items: center;

    background: rgba(15, 23, 42, 0.85);

    border: 1px solid rgba(148, 163, 184, 0.16);

    border-left: 3px solid #fbbf24;

    border-radius: 8px;

    padding: 6px 9px;

    font-size: 12px;

}

.sc-st-num {

    font-weight: 900;

    color: #fbbf24;

    font-size: 11.5px;

}

.sc-st-name {

    font-weight: 800;

    color: #f8fafc;

    overflow: hidden;

    text-overflow: ellipsis;

    white-space: nowrap;

}

.sc-st-chip {

    background: rgba(30, 41, 59, 0.95);

    border-radius: 5px;

    padding: 2px 6px;

    font-size: 10.5px;

    font-weight: 800;

    color: #cbd5e1;

}

.sc-st-chip.pts {

    color: #fbbf24;

    background: rgba(251, 191, 36, 0.15);

}

.sc-best-lu-box {

    margin-top: 12px;

    background: rgba(251, 191, 36, 0.08);

    border: 1px solid rgba(251, 191, 36, 0.35);

    border-radius: 9px;

    padding: 9px 11px;

    font-size: 11.5px;

    color: #f8fafc;

}

.sc-q-grid {

    display: grid;

    grid-template-columns: repeat(4, minmax(0, 1fr));

    gap: 12px;

    margin-bottom: 18px;

}

@media (max-width: 900px) {

    .sc-q-grid {

        grid-template-columns: repeat(2, minmax(0, 1fr));

    }

}

.sc-q-card {

    background: linear-gradient(160deg, #0d182b 0%, #12233d 100%);

    border: 1px solid rgba(148, 163, 184, 0.24);

    border-radius: 12px;

    padding: 12px 14px;

    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.28);

}

.sc-q-hdr {

    font-size: 12px;

    font-weight: 900;

    color: #fbbf24;

    text-transform: uppercase;

    letter-spacing: 0.6px;

    padding-bottom: 7px;

    margin-bottom: 9px;

    border-bottom: 1px solid rgba(148, 163, 184, 0.16);

    text-align: center;

}

.sc-q-team-row {

    display: flex;

    align-items: center;

    justify-content: space-between;

    gap: 6px;

    padding: 5px 7px;

    border-radius: 7px;

    background: rgba(15, 23, 42, 0.78);

    margin-bottom: 6px;

    font-size: 11.5px;

}

.sc-q-team-row:last-child {

    margin-bottom: 0;

}

.sc-q-tname {

    font-weight: 800;

    color: #e2e8f0;

    overflow: hidden;

    text-overflow: ellipsis;

    white-space: nowrap;

    max-width: 115px;

}

.sc-q-vals {

    font-weight: 700;

    color: #94a3b8;

    font-size: 11px;

    white-space: nowrap;

}

</style>

"""



TEAM_PAGE_CSS = """

<style>

.tp-stats-card {

    background: #ffffff;

    border-radius: 14px;

    overflow: hidden;

    border: 1px solid rgba(148, 163, 184, 0.28);

    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.32);

    margin-bottom: 20px;

}

.tp-stats-head {

    background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);

    color: #ffffff;

    padding: 12px 16px;

    font-size: 13px;

    font-weight: 900;

    letter-spacing: 0.6px;

    text-transform: uppercase;

    border-bottom: 2px solid #f59e0b;

    display: flex;

    justify-content: space-between;

    align-items: center;

}

.tp-table-wrap {

    width: 100%;

    overflow-x: auto;

    background: #ffffff;

}

table.tp-stats-table {

    width: 100%;

    border-collapse: collapse;

    font-size: 12px;

    color: #1e293b;

    min-width: 780px;

}

table.tp-stats-table th {

    background: #f8fafc;

    color: #334155;

    font-weight: 800;

    font-size: 10.5px;

    text-transform: uppercase;

    padding: 8px 7px;

    border-bottom: 2px solid #cbd5e1;

    border-right: 1px solid #e2e8f0;

    text-align: center;

    white-space: nowrap;

}

table.tp-stats-table th.left-col {

    text-align: left;

    padding-left: 12px;

}

table.tp-stats-table th.hi-col {

    color: #d97706;

}

table.tp-stats-table td {

    padding: 7px 7px;

    text-align: center;

    border-bottom: 1px solid #e2e8f0;

    border-right: 1px solid #f1f5f9;

    font-weight: 600;

}

table.tp-stats-table td.num-col {

    font-weight: 900;

    color: #0f172a;

    background: #f8fafc;

}

table.tp-stats-table td.name-col {

    text-align: left;

    padding-left: 12px;

    font-weight: 800;

    color: #0f172a;

    white-space: nowrap;

}

table.tp-stats-table td.pts-col {

    font-weight: 900;

    color: #d97706;

}

table.tp-stats-table tr:nth-child(even) td {

    background: #fcfcfd;

}

table.tp-stats-table tr:nth-child(even) td.num-col {

    background: #f1f5f9;

}

a.tp-player-link {

    color: #0f172a !important;

    text-decoration: none !important;

    font-weight: 800;

    border-bottom: 1.5px dashed rgba(217, 119, 6, 0.55);

    transition: color 0.14s ease, border-color 0.14s ease;

}

a.tp-player-link:hover {

    color: #d97706 !important;

    border-bottom-color: #d97706;

}

.pm-hero-card {

    background: linear-gradient(135deg, #09182b 0%, #132d52 100%);

    border: 1px solid rgba(251, 191, 36, 0.35);

    border-radius: 14px;

    padding: 14px 18px;

    margin-bottom: 14px;

    display: flex;

    align-items: center;

    justify-content: space-between;

    gap: 12px;

}

.pm-name-title {

    font-size: 20px;

    font-weight: 900;

    color: #ffffff;

    line-height: 1.2;

}

.pm-jersey-tag {

    color: #fbbf24;

    font-weight: 900;

    margin-right: 6px;

}

.pm-team-sub {

    display: flex;

    align-items: center;

    gap: 8px;

    margin-top: 6px;

    font-size: 11.5px;

    font-weight: 800;

    color: #93c5fd;

    text-transform: uppercase;

}

.pm-team-sub img {

    width: 24px;

    height: 24px;

    object-fit: contain;

    background: #ffffff;

    border-radius: 6px;

    padding: 2px;

}

.pm-kpi-grid {

    display: grid;

    grid-template-columns: repeat(4, minmax(0, 1fr));

    gap: 10px;

    margin-bottom: 12px;

}

@media (max-width: 680px) {

    .pm-kpi-grid {

        grid-template-columns: repeat(2, minmax(0, 1fr));

    }

}

.pm-kpi-box {

    background: #0d1624;

    border: 1px solid rgba(148, 163, 184, 0.22);

    border-radius: 10px;

    padding: 10px 12px;

}

.pm-kpi-lbl {

    font-size: 10.5px;

    font-weight: 800;

    color: #94a3b8;

    text-transform: uppercase;

}

.pm-kpi-val {

    font-size: 21px;

    font-weight: 900;

    color: #f8fafc;

    margin-top: 2px;

}

.pm-kpi-val.gold {

    color: #fbbf24;

}

.pm-extra-bar {

    background: rgba(15, 23, 42, 0.85);

    border: 1px solid rgba(148, 163, 184, 0.18);

    border-radius: 9px;

    padding: 8px 12px;

    font-size: 11.5px;

    font-weight: 700;

    color: #cbd5e1;

    margin-bottom: 14px;

}

.pm-hist-section-title {

    font-size: 12px;

    font-weight: 900;

    letter-spacing: 0.6px;

    text-transform: uppercase;

    color: #fbbf24;

    margin: 6px 0 10px 0;

}

.pm-game-card {

    background: #0e1726;

    border: 1px solid rgba(148, 163, 184, 0.22);

    border-radius: 12px;

    overflow: hidden;

    margin-bottom: 10px;

    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.28);

}

.pm-game-row {

    display: grid;

    grid-template-columns: 112px 1fr 86px 1fr;

    gap: 8px;

    align-items: center;

    padding: 10px 12px;

    background: linear-gradient(90deg, #101b2e 0%, #142238 100%);

}

.pm-game-footer {

    background: #09101c;

    border-top: 1px solid rgba(148, 163, 184, 0.14);

    padding: 7px 12px;

    display: flex;

    align-items: center;

    justify-content: space-between;

    flex-wrap: wrap;

    gap: 6px;

    font-size: 11.5px;

    color: #cbd5e1;

}

.pm-stat-pills {

    display: flex;

    align-items: center;

    gap: 6px;

    flex-wrap: wrap;

}

.pm-stat-chip {

    background: rgba(30, 41, 59, 0.9);

    border: 1px solid rgba(148, 163, 184, 0.25);

    border-radius: 6px;

    padding: 2px 7px;

    font-size: 11px;

    font-weight: 800;

    color: #e2e8f0;

}

.pm-stat-chip.pts {

    background: rgba(251, 191, 36, 0.16);

    border-color: rgba(251, 191, 36, 0.48);

    color: #fbbf24;

    font-weight: 900;

}

</style>

"""





@st.cache_data(show_spinner=False)

def build_games_df(version: str = DATA_VERSION) -> pd.DataFrame:

    _ = version

    return pd.DataFrame(

        [

            {

                "ID_Partita": gid,

                "Girone": girone,

                "Giornata": int(giornata),

                "Data": data_ora,

                "Casa": casa,

                "Trasferta": trasferta,

                "Punti_Casa": int(pts_casa),

                "Punti_Trasferta": int(pts_trasf),

                "Stato": stato,

            }

            for gid, girone, giornata, data_ora, casa, trasferta, pts_casa, pts_trasf, stato in DEFAULT_GAMES_RAW

        ]

    )





def load_full_games_df() -> pd.DataFrame:

    base_df = build_games_df(DATA_VERSION).copy()

    overrides = load_game_overrides()

    st.session_state["game_overrides"] = overrides

    return apply_overrides_to_df(base_df, overrides)





@st.cache_data(show_spinner=False)

def resolve_logo_src(logo_filename: str, github_base: str) -> str:

    clean_name = (logo_filename or "").strip()

    if not clean_name:

        return ""

    if github_base:

        return f"{github_base.rstrip('/')}/{quote(clean_name, safe='._-')}"

    for candidate in (Path(clean_name), Path("loghi") / clean_name, Path("assets") / clean_name):

        if candidate.is_file():

            ext = candidate.suffix.lower().lstrip(".")

            mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext or 'png'}"

            encoded = base64.b64encode(candidate.read_bytes()).decode("ascii")

            return f"data:{mime};base64,{encoded}"

    return ""





@st.cache_data(show_spinner=False)

def build_team_logo_html_map(github_base: str) -> dict[str, str]:

    mapping: dict[str, str] = {}

    for teams in GIRONI_TEAMS.values():

        for t in teams:

            src = resolve_logo_src(t["logo"], github_base)

            squadra = t["squadra"]

            mapping[f"raw_src::{squadra}"] = src

            mapping[f"board::{squadra}"] = (

                f'<img class="b-logo" src="{src}" alt="{squadra}" loading="lazy" />'

                if src

                else '<div class="b-pos">🏀</div>'

            )

            mapping[f"cal::{squadra}"] = (

                f'<img class="cal-logo" src="{src}" alt="" loading="lazy" />'

                if src

                else "🏀"

            )

            mapping[f"hero::{squadra}"] = (

                f'<div class="md-logo-box"><img src="{src}" alt="{squadra}" /></div>'

                if src

                else '<div class="md-logo-box"><span style="font-size:32px;">🏀</span></div>'

            )

            mapping[f"lba::{squadra}"] = (

                f'<img class="lba-team-logo" src="{src}" alt="{squadra}" />'

                if src

                else '<div class="lba-team-logo" style="display:flex;align-items:center;justify-content:center;font-size:22px;">🏀</div>'

            )

    return mapping





def _find_team_girone(team_name: str) -> str | None:

    for g_name, items in GIRONI_TEAMS.items():

        for item in items:

            if item["squadra"] == team_name:

                return g_name

    return None





def _format_tooltip_data(g) -> dict[str, str]:

    tokens = str(g.Data).strip().split()

    date_part = tokens[1] if len(tokens) >= 3 else (tokens[0] if len(tokens) >= 1 else "")

    return {

        "date": date_part,

        "home": str(g.Casa),

        "away": str(g.Trasferta),

        "score": f"{int(g.Punti_Casa)} - {int(g.Punti_Trasferta)}",

    }





def _render_streak_html(events: list[dict], max_items: int = 5) -> str:

    recent = events[-max_items:]

    if not recent:

        return '<div class="streak-track"><span class="streak-empty">—</span></div>'

    items = []

    for ev in recent:

        res = ev["res"]

        gid = quote(str(ev["game_id"]), safe="")

        tip = ev.get("tooltip_data", {})

        date_str = str(tip.get("date", "")).replace("<", "&lt;").replace(">", "&gt;")

        home_str = str(tip.get("home", "")).replace("<", "&lt;").replace(">", "&gt;")

        away_str = str(tip.get("away", "")).replace("<", "&lt;").replace(">", "&gt;")

        score_str = str(tip.get("score", "")).replace("<", "&lt;").replace(">", "&gt;")



        cls = "streak-w" if res == "W" else "streak-l"

        badge_cls = "tt-badge-w" if res == "W" else "tt-badge-l"

        esito_txt = "VITTORIA" if res == "W" else "SCONFITTA"



        items.append(

            f'<div class="streak-item">'

            f'<div class="streak-tooltip">'

            f'<div class="tt-top"><span>{date_str}</span><span class="{badge_cls}">{esito_txt}</span></div>'

            f'<div class="tt-match">{home_str}<span class="tt-score">{score_str}</span>{away_str}</div>'

            f'</div>'

            f'<a class="streak-link" href="?match={gid}" target="_self">'

            f'<span class="streak-box {cls}">{res}</span>'

            f'</a>'

            f'</div>'

        )

    return f'<div class="streak-track">{"".join(items)}</div>'





def _h2h_points_for_group(group_teams: list[str], played_games: list[tuple]) -> dict[str, int]:

    h2h_pts = {team: 0 for team in group_teams}

    team_set = set(group_teams)

    for g in played_games:

        home = str(g.Casa)

        away = str(g.Trasferta)

        if home in team_set and away in team_set:

            p_home = int(g.Punti_Casa)

            p_away = int(g.Punti_Trasferta)

            if p_home > p_away:

                h2h_pts[home] += 2

            elif p_away > p_home:

                h2h_pts[away] += 2

    return h2h_pts





def _rank_tied_group(group_rows: list[dict], played_games: list[tuple]) -> list[dict]:

    if len(group_rows) <= 1:

        return group_rows

    group_names = [r["squadra"] for r in group_rows]

    h2h_pts = _h2h_points_for_group(group_names, played_games)

    return sorted(

        group_rows,

        key=lambda r: (-h2h_pts.get(r["squadra"], 0), -r["diff"], r["squadra"]),

    )





def _compute_quarter_differentials_by_team(girone: str, games_df: pd.DataFrame) -> dict[str, dict]:

    teams = [t["squadra"] for t in GIRONI_TEAMS.get(girone, [])]

    q_stats = {

        sq: {

            "games_with_q": 0,

            "q_pf": [0, 0, 0, 0],

            "q_ps": [0, 0, 0, 0],

            "q_diff_avg": [0.0, 0.0, 0.0, 0.0],

        }

        for sq in teams

    }

    played = games_df[

        (games_df["Girone"] == girone)

        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

    ]

    for g in played.itertuples(index=False):

        gid = str(g.ID_Partita)

        home = str(g.Casa)

        away = str(g.Trasferta)

        det = _get_match_detail(gid)

        qh = det.get("quarters_home", [0, 0, 0, 0])

        qa = det.get("quarters_away", [0, 0, 0, 0])

        if sum(qh) == 0 and sum(qa) == 0:

            continue

        if home in q_stats:

            q_stats[home]["games_with_q"] += 1

            for i in range(4):

                q_stats[home]["q_pf"][i] += int(qh[i])

                q_stats[home]["q_ps"][i] += int(qa[i])

        if away in q_stats:

            q_stats[away]["games_with_q"] += 1

            for i in range(4):

                q_stats[away]["q_pf"][i] += int(qa[i])

                q_stats[away]["q_ps"][i] += int(qh[i])



    for sq, d in q_stats.items():

        n = d["games_with_q"]

        if n > 0:

            d["q_diff_avg"] = [round((d["q_pf"][i] - d["q_ps"][i]) / n, 1) for i in range(4)]

    return q_stats





def _apply_custom_standings_order(girone: str, auto_rows: list[dict]) -> list[dict]:

    """Applica l'eventuale ordinamento manuale salvato per il girone mantenendo intatte tutte le metriche."""

    store = st.session_state.get("standings_order_store")

    if not isinstance(store, dict):

        store = load_standings_order_store()

        st.session_state["standings_order_store"] = store



    custom_list = store.get(girone)

    if not custom_list or not isinstance(custom_list, list):

        return auto_rows



    by_team = {r["squadra"]: r for r in auto_rows}

    ordered: list[dict] = []

    seen: set[str] = set()

    for sq in custom_list:

        if sq in by_team and sq not in seen:

            ordered.append(by_team[sq])

            seen.add(sq)

    for r in auto_rows:

        if r["squadra"] not in seen:

            ordered.append(r)

            seen.add(r["squadra"])

    return ordered





def compute_standings(

    girone: str, games_df: pd.DataFrame, ignore_manual_order: bool = False

) -> list[dict]:

    teams = GIRONI_TEAMS.get(girone, [])

    stats: dict[str, dict] = {

        item["squadra"]: {

            "girone": girone,

            "squadra": item["squadra"],

            "p": 0,

            "w": 0,

            "l": 0,

            "pf": 0,

            "ps": 0,

            "diff": 0,

            "pf_g": 0.0,

            "ps_g": 0.0,

            "home_w": 0,

            "home_l": 0,

            "away_w": 0,

            "away_l": 0,

            "vs50_w": 0,

            "vs50_l": 0,

            "streak_events": [],

            "pts": 0,

        }

        for item in teams

    }



    g_played = games_df[

        (games_df["Girone"] == girone)

        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

    ].sort_values(by=["Giornata", "ID_Partita"])



    played_tuples = list(g_played.itertuples(index=False))



    for g in played_tuples:

        home = str(g.Casa)

        away = str(g.Trasferta)

        p_home = int(g.Punti_Casa)

        p_away = int(g.Punti_Trasferta)

        gid = str(g.ID_Partita)

        tip_data = _format_tooltip_data(g)



        if home not in stats or away not in stats:

            continue



        stats[home]["p"] += 1

        stats[away]["p"] += 1

        stats[home]["pf"] += p_home

        stats[home]["ps"] += p_away

        stats[away]["pf"] += p_away

        stats[away]["ps"] += p_home



        if p_home > p_away:

            stats[home]["w"] += 1

            stats[home]["home_w"] += 1

            stats[away]["l"] += 1

            stats[away]["away_l"] += 1

            stats[home]["pts"] += 2

            stats[home]["streak_events"].append({"res": "W", "game_id": gid, "tooltip_data": tip_data})

            stats[away]["streak_events"].append({"res": "L", "game_id": gid, "tooltip_data": tip_data})

        elif p_away > p_home:

            stats[away]["w"] += 1

            stats[away]["away_w"] += 1

            stats[home]["l"] += 1

            stats[home]["home_l"] += 1

            stats[away]["pts"] += 2

            stats[away]["streak_events"].append({"res": "W", "game_id": gid, "tooltip_data": tip_data})

            stats[home]["streak_events"].append({"res": "L", "game_id": gid, "tooltip_data": tip_data})



    above_50_teams = {

        sq for sq, r in stats.items() if r["p"] > 0 and (r["w"] / r["p"]) >= 0.5

    }

    for g in played_tuples:

        home = str(g.Casa)

        away = str(g.Trasferta)

        p_home = int(g.Punti_Casa)

        p_away = int(g.Punti_Trasferta)

        if home not in stats or away not in stats:

            continue

        if away in above_50_teams:

            if p_home > p_away:

                stats[home]["vs50_w"] += 1

            elif p_away > p_home:

                stats[home]["vs50_l"] += 1

        if home in above_50_teams:

            if p_away > p_home:

                stats[away]["vs50_w"] += 1

            elif p_home > p_away:

                stats[away]["vs50_l"] += 1



    for r in stats.values():

        r["diff"] = r["pf"] - r["ps"]

        r["pf_g"] = round(r["pf"] / r["p"], 1) if r["p"] > 0 else 0.0

        r["ps_g"] = round(r["ps"] / r["p"], 1) if r["p"] > 0 else 0.0



    by_pts: dict[int, list[dict]] = {}

    for r in stats.values():

        by_pts.setdefault(r["pts"], []).append(r)



    ordered_rows: list[dict] = []

    for pts_val in sorted(by_pts.keys(), reverse=True):

        ordered_rows.extend(_rank_tied_group(by_pts[pts_val], played_tuples))



    if ignore_manual_order:

        return ordered_rows

    return _apply_custom_standings_order(girone, ordered_rows)





def compute_thirds_standings(games_df: pd.DataFrame) -> list[dict]:

    thirds = []

    for g_name in ("Girone A", "Girone B", "Girone C"):

        board = compute_standings(g_name, games_df)

        if len(board) >= 3:

            thirds.append(board[2])

    return sorted(thirds, key=lambda r: (-r["pts"], -r["diff"], r["squadra"]))





def _render_league_level_panel(

    girone: str,

    rows: list[dict],

    logo_html_map: dict[str, str],

    games_df: pd.DataFrame | None = None,

) -> None:

    with st.expander(f"📊 Livello del Girone & Analisi Tecnica — {girone}", expanded=False):

        if not rows or sum(r["p"] for r in rows) == 0:

            st.info("Dati insufficienti per elaborare l'analisi tecnica del girone.")

            return



        df_lvl = pd.DataFrame(rows)

        tot_games = int(df_lvl["p"].sum() // 2)

        tot_home_w = int(df_lvl["home_w"].sum())

        tot_away_w = int(df_lvl["away_w"].sum())

        home_win_pct = round((tot_home_w / tot_games) * 100, 1) if tot_games > 0 else 0.0

        away_win_pct = round(100.0 - home_win_pct, 1) if tot_games > 0 else 0.0

        active_df = df_lvl[df_lvl["p"] > 0].copy()

        avg_league_pts = round(active_df["pf_g"].mean(), 1) if not active_df.empty else 0.0

        best_off = active_df.sort_values(by="pf_g", ascending=False).iloc[0]

        best_def = active_df.sort_values(by="ps_g", ascending=True).iloc[0]



        kpi_cards_html = (

            '<div class="lvl-kpi-grid">'

            '<div class="lvl-kpi-card">'

            '<div class="lvl-kpi-lbl">Media Punti / Squadra</div>'

            f'<div class="lvl-kpi-val">{avg_league_pts:.1f} <span style="font-size:13px;color:#fbbf24;">PT/G</span></div>'

            f'<div class="lvl-kpi-sub">{tot_games} partite disputate nel girone</div>'

            '</div>'

            '<div class="lvl-kpi-card green">'

            '<div class="lvl-kpi-lbl">Fattore Campo (Casa)</div>'

            f'<div class="lvl-kpi-val" style="color:#4ade80;">{home_win_pct:.1f}%</div>'

            f'<div class="lvl-kpi-sub">{tot_home_w} vittorie interne • {tot_away_w} esterne ({away_win_pct:.1f}%)</div>'

            '</div>'

            '<div class="lvl-kpi-card blue">'

            '<div class="lvl-kpi-lbl">Miglior Attacco</div>'

            f'<div class="lvl-kpi-val" style="color:#38bdf8;">{best_off["pf_g"]:.1f} <span style="font-size:13px;">PF/G</span></div>'

            f'<div class="lvl-kpi-sub" title="{html_lib.escape(str(best_off["squadra"]))}">{html_lib.escape(str(best_off["squadra"]))}</div>'

            '</div>'

            '<div class="lvl-kpi-card purple">'

            '<div class="lvl-kpi-lbl">Miglior Difesa</div>'

            f'<div class="lvl-kpi-val" style="color:#c084fc;">{best_def["ps_g"]:.1f} <span style="font-size:13px;">PS/G</span></div>'

            f'<div class="lvl-kpi-sub" title="{html_lib.escape(str(best_def["squadra"]))}">{html_lib.escape(str(best_def["squadra"]))}</div>'

            '</div>'

            '</div>'

        )

        st.markdown(kpi_cards_html, unsafe_allow_html=True)



        # Grafico Attacco vs Difesa con legenda e layout pulito

        st.markdown(

            '<div class="lvl-section-box">'

            '<div class="lvl-sec-hdr">'

            '<span class="lvl-sec-title">⚔️ Efficienza Offensiva vs Difensiva (PF/G vs PS/G)</span>'

            '<span class="lvl-sec-hint">In basso a destra: attacco prolifico + difesa solida</span>'

            '</div>',

            unsafe_allow_html=True,

        )

        chart_df = active_df[["squadra", "pf_g", "ps_g", "diff"]].rename(

            columns={

                "squadra": "Squadra",

                "pf_g": "Attacco (PF/G)",

                "ps_g": "Difesa (PS/G)",

                "diff": "Differenziale",

            }

        )

        st.scatter_chart(

            chart_df,

            x="Attacco (PF/G)",

            y="Difesa (PS/G)",

            color="Squadra",

            use_container_width=True,

            height=340,

        )

        st.markdown("</div>", unsafe_allow_html=True)



        # Tabella Differenziale Medio per Quarto con ordinamento

        if games_df is not None:

            q_map = _compute_quarter_differentials_by_team(girone, games_df)

            q_records = []

            for r in rows:

                sq = r["squadra"]

                qd = q_map.get(sq, {})

                n_q = int(qd.get("games_with_q", 0))

                avgs = qd.get("q_diff_avg", [0.0, 0.0, 0.0, 0.0])

                q_records.append(

                    {

                        "squadra": sq,

                        "n_q": n_q,

                        "q1": avgs[0] if n_q else None,

                        "q2": avgs[1] if n_q else None,

                        "q3": avgs[2] if n_q else None,

                        "q4": avgs[3] if n_q else None,

                        "tot_q": round(sum(avgs), 1) if n_q else None,

                    }

                )



            st.markdown(

                '<div class="lvl-section-box">'

                '<div class="lvl-sec-hdr">'

                '<span class="lvl-sec-title">⏱️ Differenziale Medio per Quarto (da tabellini con parziali)</span>'

                '<span class="lvl-sec-hint">Clicca un intestazione o usa il selettore per ordinare</span>'

                '</div>',

                unsafe_allow_html=True,

            )

            qs1, qs2 = st.columns([2.2, 1.2])

            with qs1:

                q_sort_by = st.selectbox(

                    "Ordina tabella parziali per",

                    [

                        "Posizione Classifica",

                        "Squadra (A-Z)",

                        "Gare con Parziali",

                        "1° Quarto (Q1 Diff/G)",

                        "2° Quarto (Q2 Diff/G)",

                        "3° Quarto (Q3 Diff/G)",

                        "4° Quarto (Q4 Diff/G)",

                        "Saldo Complessivo Quarti",

                    ],

                    index=0,

                    key=f"q_diff_sort_{girone}",

                )

            with qs2:

                q_sort_dir = st.selectbox(

                    "Direzione",

                    ["Decrescente", "Crescente"],

                    index=0,

                    key=f"q_diff_dir_{girone}",

                )

            q_desc = q_sort_dir == "Decrescente"



            def _q_val_sort(val: float | None) -> float:

                if val is None:

                    return -9999.0 if q_desc else 9999.0

                return float(val)



            if q_sort_by == "Squadra (A-Z)":

                q_records = sorted(q_records, key=lambda x: x["squadra"], reverse=q_desc)

            elif q_sort_by == "Gare con Parziali":

                q_records = sorted(q_records, key=lambda x: x["n_q"], reverse=q_desc)

            elif q_sort_by == "1° Quarto (Q1 Diff/G)":

                q_records = sorted(q_records, key=lambda x: _q_val_sort(x["q1"]), reverse=q_desc)

            elif q_sort_by == "2° Quarto (Q2 Diff/G)":

                q_records = sorted(q_records, key=lambda x: _q_val_sort(x["q2"]), reverse=q_desc)

            elif q_sort_by == "3° Quarto (Q3 Diff/G)":

                q_records = sorted(q_records, key=lambda x: _q_val_sort(x["q3"]), reverse=q_desc)

            elif q_sort_by == "4° Quarto (Q4 Diff/G)":

                q_records = sorted(q_records, key=lambda x: _q_val_sort(x["q4"]), reverse=q_desc)

            elif q_sort_by == "Saldo Complessivo Quarti":

                q_records = sorted(q_records, key=lambda x: _q_val_sort(x["tot_q"]), reverse=q_desc)



            def _fmt_q_pill(v: float | None) -> str:

                if v is None:

                    return '<span class="q-pill-zero">—</span>'

                if v > 0:

                    return f'<span class="q-pill-pos">{v:+.1f}</span>'

                if v < 0:

                    return f'<span class="q-pill-neg">{v:+.1f}</span>'

                return '<span class="q-pill-zero">0.0</span>'



            q_trs = []

            for rec_q in q_records:

                sq = rec_q["squadra"]

                l_src = logo_html_map.get(f"raw_src::{sq}", "")

                l_img = f'<img src="{l_src}" alt="" />' if l_src else "<span>🏀</span>"

                q_trs.append(

                    "<tr>"

                    f'<td class="team-cell">{l_img}<span>{html_lib.escape(sq)}</span></td>'

                    f'<td>{rec_q["n_q"]}</td>'

                    f'<td>{_fmt_q_pill(rec_q["q1"])}</td>'

                    f'<td>{_fmt_q_pill(rec_q["q2"])}</td>'

                    f'<td>{_fmt_q_pill(rec_q["q3"])}</td>'

                    f'<td>{_fmt_q_pill(rec_q["q4"])}</td>'

                    f'<td>{_fmt_q_pill(rec_q["tot_q"])}</td>'

                    "</tr>"

                )



            st.markdown(

                '<div style="overflow-x:auto;">'

                '<table class="q-diff-table">'

                '<thead><tr>'

                '<th class="left">Squadra</th>'

                '<th>Gare con Parziali</th>'

                '<th>Q1 Diff/G</th>'

                '<th>Q2 Diff/G</th>'

                '<th>Q3 Diff/G</th>'

                '<th>Q4 Diff/G</th>'

                '<th>Totale Quarti</th>'

                '</tr></thead>'

                f'<tbody>{"".join(q_trs)}</tbody>'

                '</table></div></div>',

                unsafe_allow_html=True,

            )





def _render_drag_drop_standings_editor(

    girone: str,

    rows: list[dict],

    logo_html_map: dict[str, str],

) -> None:

    """Componente drag-and-drop HTML5 per riordinare manualmente le squadre in classifica."""

    state_key = f"dnd_working_rows_{girone}"

    if state_key not in st.session_state or len(st.session_state[state_key]) != len(rows):

        st.session_state[state_key] = [r["squadra"] for r in rows]



    row_by_sq = {r["squadra"]: r for r in rows}

    working_teams = [sq for sq in st.session_state[state_key] if sq in row_by_sq]

    for r in rows:

        if r["squadra"] not in working_teams:

            working_teams.append(r["squadra"])

    st.session_state[state_key] = working_teams



    items_payload = []

    for sq in working_teams:

        r = row_by_sq[sq]

        diff_val = int(r["diff"])

        items_payload.append(

            {

                "squadra": sq,

                "logo": logo_html_map.get(f"raw_src::{sq}", ""),

                "p": int(r["p"]),

                "w": int(r["w"]),

                "l": int(r["l"]),

                "diff": f"+{diff_val}" if diff_val > 0 else str(diff_val),

                "pts": int(r["pts"]),

            }

        )



    widget_id = f"dnd_standings_{re.sub(r'[^a-zA-Z0-9]', '_', girone)}"

    items_json = json.dumps(items_payload, ensure_ascii=False)



    dnd_html = f"""

    <!DOCTYPE html>

    <html>

    <head>

    <meta charset="utf-8" />

    <style>

      * {{ box-sizing: border-box; font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}

      body {{

        margin: 0;

        padding: 4px 2px 10px 2px;

        background: transparent;

        color: #f8fafc;

      }}

      .dnd-wrap {{

        background: linear-gradient(180deg, #0b192c 0%, #0f2440 100%);

        border: 1.5px solid rgba(251, 191, 36, 0.45);

        border-radius: 14px;

        padding: 12px 14px;

      }}

      .dnd-bar {{

        display: flex;

        align-items: center;

        justify-content: space-between;

        flex-wrap: wrap;

        gap: 8px;

        margin-bottom: 10px;

        padding-bottom: 8px;

        border-bottom: 1px solid rgba(148, 163, 184, 0.2);

      }}

      .dnd-hint {{

        font-size: 12px;

        font-weight: 800;

        color: #fbbf24;

      }}

      .dnd-order-box {{

        display: flex;

        align-items: center;

        gap: 6px;

        background: #070d16;

        border: 1px solid rgba(148, 163, 184, 0.35);

        border-radius: 8px;

        padding: 4px 8px;

      }}

      .dnd-order-box input {{

        background: transparent;

        border: none;

        color: #e2e8f0;

        font-size: 11px;

        font-weight: 700;

        width: 260px;

        outline: none;

      }}

      .dnd-copy-btn {{

        background: #1d4ed8;

        color: #ffffff;

        border: none;

        border-radius: 6px;

        padding: 4px 9px;

        font-size: 11px;

        font-weight: 800;

        cursor: pointer;

      }}

      .dnd-copy-btn:hover {{ background: #2563eb; }}

      .dnd-list {{

        list-style: none;

        margin: 0;

        padding: 0;

        display: flex;

        flex-direction: column;

        gap: 6px;

      }}

      .dnd-item {{

        display: grid;

        grid-template-columns: 34px 40px 36px 1fr 78px 66px 64px 72px;

        gap: 8px;

        align-items: center;

        background: rgba(15, 28, 48, 0.94);

        border: 1px solid rgba(148, 163, 184, 0.24);

        border-radius: 10px;

        padding: 7px 10px;

        cursor: grab;

        user-select: none;

        transition: transform 0.12s ease, border-color 0.12s ease, background 0.12s ease, box-shadow 0.12s ease;

      }}

      .dnd-item:hover {{

        border-color: #fbbf24;

        background: rgba(25, 46, 79, 0.98);

      }}

      .dnd-item.dragging {{

        opacity: 0.45;

        cursor: grabbing;

        border: 1.5px dashed #fbbf24;

      }}

      .dnd-item.drag-over {{

        border-top: 3px solid #22c55e;

        transform: translateY(2px);

      }}

      .dnd-grip {{

        color: #94a3b8;

        font-size: 16px;

        font-weight: 900;

        text-align: center;

        cursor: grab;

      }}

      .dnd-pos {{

        font-size: 16px;

        font-weight: 900;

        color: #fbbf24;

        text-align: center;

      }}

      .dnd-logo {{

        width: 32px;

        height: 32px;

        object-fit: contain;

        background: #ffffff;

        border-radius: 7px;

        padding: 2px;

        display: block;

        margin: 0 auto;

      }}

      .dnd-name {{

        font-size: 13px;

        font-weight: 800;

        color: #ffffff;

        text-transform: uppercase;

        white-space: nowrap;

        overflow: hidden;

        text-overflow: ellipsis;

      }}

      .dnd-stat {{

        text-align: center;

        font-size: 12px;

        font-weight: 700;

        color: #cbd5e1;

      }}

      .dnd-pts {{

        text-align: center;

        font-size: 15px;

        font-weight: 900;

        color: #fbbf24;

      }}

      .dnd-arrows {{

        display: flex;

        justify-content: center;

        gap: 4px;

      }}

      .dnd-arr-btn {{

        background: rgba(30, 41, 59, 0.95);

        border: 1px solid rgba(148, 163, 184, 0.35);

        color: #f8fafc;

        border-radius: 6px;

        width: 26px;

        height: 24px;

        font-size: 11px;

        font-weight: 900;

        cursor: pointer;

      }}

      .dnd-arr-btn:hover {{

        border-color: #fbbf24;

        color: #fbbf24;

      }}

    </style>

    </head>

    <body>

      <div class="dnd-wrap" id="{widget_id}">

        <div class="dnd-bar">

          <div class="dnd-hint">✋ Trascina le righe verso l'alto o il basso (oppure usa ▲ ▼) per riordinare la classifica</div>

          <div class="dnd-order-box">

            <input id="order-code" type="text" readonly title="Sequenza posizioni attuale" />

            <button class="dnd-copy-btn" type="button" onclick="copyOrder()">Copia sequenza</button>

          </div>

        </div>

        <ul class="dnd-list" id="dnd-list"></ul>

      </div>



      <script>

        const INITIAL_ITEMS = {items_json};

        let items = JSON.parse(JSON.stringify(INITIAL_ITEMS));

        let dragSrcIdx = null;



        function syncStreamlitHeight() {{

          try {{

            window.parent.postMessage({{

              isStreamlitMessage: true,

              type: "streamlit:setFrameHeight",

              height: document.body.scrollHeight + 8

            }}, "*");

          }} catch (e) {{}}

        }}



        function updateOrderInput() {{

          const inp = document.getElementById("order-code");

          if (inp) {{

            inp.value = items.map(it => it.squadra).join(" | ");

          }}

        }}



        function copyOrder() {{

          const inp = document.getElementById("order-code");

          if (!inp) return;

          inp.select();

          inp.setSelectionRange(0, 99999);

          try {{ navigator.clipboard.writeText(inp.value); }} catch (e) {{ document.execCommand("copy"); }}

          const btn = document.querySelector(".dnd-copy-btn");

          if (btn) {{

            const old = btn.innerText;

            btn.innerText = "Copiata!";

            setTimeout(() => {{ btn.innerText = old; }}, 1400);

          }}

        }}



        function moveItem(fromIdx, toIdx) {{

          if (toIdx < 0 || toIdx >= items.length || fromIdx === toIdx) return;

          const [moved] = items.splice(fromIdx, 1);

          items.splice(toIdx, 0, moved);

          renderList();

        }}



        function renderList() {{

          const ul = document.getElementById("dnd-list");

          ul.innerHTML = "";

          items.forEach((it, idx) => {{

            const li = document.createElement("li");

            li.className = "dnd-item";

            li.draggable = true;

            li.dataset.index = idx;



            const logoHtml = it.logo

              ? `<img class="dnd-logo" src="${{it.logo}}" alt="" />`

              : `<div class="dnd-pos">🏀</div>`;



            li.innerHTML = `

              <div class="dnd-grip" title="Trascina">⋮⋮</div>

              <div class="dnd-pos">${{idx + 1}}°</div>

              <div>${{logoHtml}}</div>

              <div class="dnd-name" title="${{it.squadra}}">${{it.squadra}}</div>

              <div class="dnd-stat">${{it.p}}G (${{it.w}}V-${{it.l}}P)</div>

              <div class="dnd-stat">Diff ${{it.diff}}</div>

              <div class="dnd-pts">${{it.pts}} PT</div>

              <div class="dnd-arrows">

                <button type="button" class="dnd-arr-btn" title="Sposta su" onclick="moveItem(${{idx}}, ${{idx - 1}})">▲</button>

                <button type="button" class="dnd-arr-btn" title="Sposta giù" onclick="moveItem(${{idx}}, ${{idx + 1}})">▼</button>

              </div>

            `;



            li.addEventListener("dragstart", (e) => {{

              dragSrcIdx = idx;

              li.classList.add("dragging");

              e.dataTransfer.effectAllowed = "move";

              e.dataTransfer.setData("text/plain", String(idx));

            }});



            li.addEventListener("dragend", () => {{

              li.classList.remove("dragging");

              document.querySelectorAll(".dnd-item").forEach(el => el.classList.remove("drag-over"));

            }});



            li.addEventListener("dragover", (e) => {{

              e.preventDefault();

              e.dataTransfer.dropEffect = "move";

              li.classList.add("drag-over");

            }});



            li.addEventListener("dragleave", () => {{

              li.classList.remove("drag-over");

            }});



            li.addEventListener("drop", (e) => {{

              e.preventDefault();

              li.classList.remove("drag-over");

              const targetIdx = idx;

              if (dragSrcIdx !== null && dragSrcIdx !== targetIdx) {{

                moveItem(dragSrcIdx, targetIdx);

              }}

              dragSrcIdx = null;

            }});



            ul.appendChild(li);

          }});

          updateOrderInput();

          syncStreamlitHeight();

        }}



        renderList();

      </script>

    </body>

    </html>

    """



    est_height = 95 + len(items_payload) * 54

    components.html(dnd_html, height=est_height, scrolling=False)



    st.caption(

        "Dopo aver trascinato le squadre nell'ordine desiderato qui sopra, clicca **Copia sequenza**, incollala nel campo sottostante e premi **Salva Ordine Classifica**."

    )

    seq_input_key = f"seq_paste_input_{girone}"

    pasted_seq = st.text_input(

        "Sequenza squadre incolla qui (separata da | )",

        value=" | ".join(working_teams),

        key=seq_input_key,

        label_visibility="collapsed",

    )



    c_save, c_reset = st.columns([1.4, 1.4])

    with c_save:

        if st.button(f"💾 Salva Ordine Classifica ({girone})", type="primary", use_container_width=True, key=f"save_dnd_{girone}"):

            raw_parts = [p.strip() for p in str(pasted_seq).split("|") if p.strip()]

            valid_teams = [r["squadra"] for r in rows]

            valid_map = {sq.upper(): sq for sq in valid_teams}

            resolved_order: list[str] = []

            seen_sq: set[str] = set()

            for part in raw_parts:

                matched = valid_map.get(part.upper())

                if matched and matched not in seen_sq:

                    resolved_order.append(matched)

                    seen_sq.add(matched)

            for sq in valid_teams:

                if sq not in seen_sq:

                    resolved_order.append(sq)

                    seen_sq.add(sq)



            st.session_state[state_key] = resolved_order

            ok, msg, new_store = save_standings_order_persistent(girone, resolved_order)

            st.session_state["standings_order_store"] = new_store

            st.session_state[f"dnd_edit_mode_{girone}"] = False

            if ok:

                st.success(msg)

            else:

                st.warning(msg)

            st.rerun()



    with c_reset:

        if st.button(f"🔄 Ripristina Calcolo Automatico ({girone})", use_container_width=True, key=f"reset_dnd_{girone}"):

            ok, msg, new_store = save_standings_order_persistent(girone, None)

            st.session_state["standings_order_store"] = new_store

            st.session_state.pop(state_key, None)

            st.session_state[f"dnd_edit_mode_{girone}"] = False

            if ok:

                st.success(msg)

            else:

                st.warning(msg)

            st.rerun()





def render_standings_board(

    girone: str,

    rows: list[dict],

    logo_html_map: dict[str, str],

    games_df: pd.DataFrame | None = None,

) -> None:

    store = st.session_state.get("standings_order_store")

    if not isinstance(store, dict):

        store = load_standings_order_store()

        st.session_state["standings_order_store"] = store

    is_custom_order = bool(store.get(girone))



    edit_key = f"dnd_edit_mode_{girone}"

    is_editing = bool(st.session_state.get(edit_key, False))



    top_c1, top_c2 = st.columns([2.6, 1.4])

    with top_c1:

        if is_custom_order:

            st.caption("📌 Ordinamento manuale attivo per questo girone (posizioni ufficiali personalizzate).")

    with top_c2:

        if st.session_state.get("staff_authenticated"):

            btn_lbl = "✖️ Chiudi Riordino Manuale" if is_editing else "✋ Riordina Classifica (Drag & Drop)"

            if st.button(btn_lbl, key=f"toggle_dnd_{girone}", use_container_width=True):

                st.session_state[edit_key] = not is_editing

                st.rerun()



    if is_editing and st.session_state.get("staff_authenticated"):

        _render_drag_drop_standings_editor(girone, rows, logo_html_map)

        return



    chunks: list[str] = ['<div class="board-box">']

    chunks.append(

        '<div class="board-head">'

        '<div>POS</div><div>LOGO</div><div class="left">SQUADRA</div>'

        '<div>G</div><div>V</div><div>P</div><div>PF</div><div>PS</div>'

        '<div>PF/G</div><div>PS/G</div><div>DIFF</div><div>VS &ge;50%</div><div>ULTIME 5</div><div>PT</div>'

        '</div>'

    )



    for idx, r in enumerate(rows, start=1):

        if idx == 1:

            chunks.append('<div class="zone-tag zone-promo">1° Posto • Promozione Diretta</div>')

            row_cls = "row-promo"

        elif idx == 2:

            chunks.append('<div class="zone-tag zone-po">2° - 5° Posto • Playoff (+ Miglior 3ª)</div>')

            row_cls = "row-po"

        elif idx == 6:

            chunks.append('<div class="zone-tag zone-pout">6° - 11° Posto • Playout</div>')

            row_cls = "row-pout"

        elif idx in (3, 4, 5):

            row_cls = "row-po"

        else:

            row_cls = "row-pout"



        squadra = r["squadra"]

        if squadra == HIGHLIGHT_TEAM:

            row_cls = f"{row_cls} row-highlight-team"



        team_href = f"?team={quote(squadra, safe='')}"

        logo_tag = logo_html_map.get(f"board::{squadra}", '<div class="b-pos">🏀</div>')

        streak_html = _render_streak_html(r["streak_events"], max_items=5)

        diff_str = f"+{r['diff']}" if r["diff"] > 0 else str(r["diff"])

        vs50_str = f"{r['vs50_w']}-{r['vs50_l']}"

        sub_info = f"Casa {r['home_w']}-{r['home_l']} • Trasf {r['away_w']}-{r['away_l']}"



        chunks.append(

            f'<div class="board-row {row_cls}">'

            f'<div class="b-pos">{idx}°</div>'

            f'<div><a href="{team_href}" target="_self">{logo_tag}</a></div>'

            f'<div><a class="team-link" href="{team_href}" target="_self">{squadra}</a><div class="b-sub">{sub_info}</div></div>'

            f'<div class="b-val">{r["p"]}</div>'

            f'<div class="b-val">{r["w"]}</div>'

            f'<div class="b-val">{r["l"]}</div>'

            f'<div class="b-val">{r["pf"]}</div>'

            f'<div class="b-val">{r["ps"]}</div>'

            f'<div class="b-val">{r["pf_g"]:.1f}</div>'

            f'<div class="b-val">{r["ps_g"]:.1f}</div>'

            f'<div class="b-val">{diff_str}</div>'

            f'<div class="b-val">{vs50_str}</div>'

            f'<div style="display:flex;justify-content:center;">{streak_html}</div>'

            f'<div class="b-pts">{r["pts"]}</div>'

            f'</div>'

        )



    chunks.append("</div>")

    st.markdown("".join(chunks), unsafe_allow_html=True)



    _render_league_level_panel(girone, rows, logo_html_map, games_df=games_df)





def render_thirds_board(thirds: list[dict], logo_html_map: dict[str, str]) -> None:

    chunks: list[str] = ['<div class="board-box">']

    chunks.append(

        '<div class="board-head board-head-thirds">'

        '<div>POS</div><div>LOGO</div><div class="left">SQUADRA (3ª CLASSIFICATA)</div>'

        '<div>G</div><div>V</div><div>P</div><div>DIFF</div><div>ULTIME 5</div><div>PT</div>'

        '</div>'

    )



    for idx, r in enumerate(thirds, start=1):

        is_qual = idx == 1

        row_cls = "row-qual" if is_qual else "row-out"

        badge = '<span class="badge-ok">QUALIFICATA PLAYOFF</span>' if is_qual else '<span class="badge-no">PLAYOUT</span>'

        squadra = r["squadra"]

        if squadra == HIGHLIGHT_TEAM:

            row_cls = f"{row_cls} row-highlight-team"

        team_href = f"?team={quote(squadra, safe='')}"

        logo_tag = logo_html_map.get(f"board::{squadra}", '<div class="b-pos">🏀</div>')

        streak_html = _render_streak_html(r["streak_events"], max_items=5)

        diff_str = f"+{r['diff']}" if r["diff"] > 0 else str(r["diff"])



        chunks.append(

            f'<div class="board-row board-row-thirds {row_cls}">'

            f'<div class="b-pos">{idx}°</div>'

            f'<div><a href="{team_href}" target="_self">{logo_tag}</a></div>'

            f'<div><a class="team-link" href="{team_href}" target="_self">{squadra}</a>{badge}<div class="b-sub">{r["girone"]}</div></div>'

            f'<div class="b-val">{r["p"]}</div>'

            f'<div class="b-val">{r["w"]}</div>'

            f'<div class="b-val">{r["l"]}</div>'

            f'<div class="b-val">{diff_str}</div>'

            f'<div style="display:flex;justify-content:center;">{streak_html}</div>'

            f'<div class="b-pts">{r["pts"]}</div>'

            f'</div>'

        )



    chunks.append("</div>")

    st.markdown("".join(chunks), unsafe_allow_html=True)





def _norm_player_key(name: str) -> str:

    clean = re.sub(r"^\s*#?(00|\d{1,2})\s+", "", str(name or "").strip())

    clean = re.sub(r"\s*\(N\.?E\.?\)\s*$", "", clean, flags=re.IGNORECASE)

    return re.sub(r"\s+", " ", clean).strip().lower()





def _clean_player_display(name: str) -> str:

    clean = re.sub(r"^\s*#?(00|\d{1,2})\s+", "", str(name or "").strip())

    clean = re.sub(r"\s*\(N\.?E\.?\)\s*$", "", clean, flags=re.IGNORECASE)

    return re.sub(r"\s+", " ", clean).strip()





def _parse_minutes_to_float(min_str: object) -> float:

    s = str(min_str or "").strip()

    if not s or s in ("0", "00:00", "-", "—"):

        return 0.0

    if ":" in s:

        parts = s.split(":")

        try:

            return float(int(parts[0])) + float(int(parts[1])) / 60.0

        except Exception:

            return 0.0

    try:

        return float(s.replace(",", "."))

    except Exception:

        return 0.0





def _compute_scorers_standings(girone: str, games_df: pd.DataFrame) -> list[dict]:

    played = games_df[

        (games_df["Girone"] == girone)

        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

    ].sort_values(by=["Giornata", "ID_Partita"])



    agg: dict[tuple[str, str], dict] = {}

    for g in played.itertuples(index=False):

        gid = str(g.ID_Partita)

        det = _get_match_detail(gid)

        for side_team, players_list in (

            (str(g.Casa), det.get("home_players", [])),

            (str(g.Trasferta), det.get("away_players", [])),

        ):

            for p in players_list:

                raw_name = str(p.get("Giocatore", "")).strip()

                if not raw_name:

                    continue

                is_ne = bool(re.search(r"\(N\.?E\.?\)", raw_name, flags=re.IGNORECASE))

                pts = int(p.get("PUN", 0) or 0)

                min_f = _parse_minutes_to_float(p.get("MIN", "0"))

                if is_ne and pts == 0 and min_f == 0:

                    continue



                p_key = _norm_player_key(raw_name)

                if not p_key:

                    continue

                disp_name = _clean_player_display(raw_name)

                num_val = _extract_jersey_number(raw_name, p.get("NUM"))



                entry = agg.setdefault(

                    (side_team, p_key),

                    {

                        "player_name": disp_name,

                        "player_key": p_key,

                        "squadra": side_team,

                        "num": num_val,

                        "pg": 0,

                        "pts": 0,

                        "t2_r": 0,

                        "t3_r": 0,

                        "tl_r": 0,

                        "tl_t": 0,

                        "min_tot": 0.0,

                        "min_games": 0,

                    },

                )

                if num_val and not entry["num"]:

                    entry["num"] = num_val

                if len(disp_name) > len(entry["player_name"]):

                    entry["player_name"] = disp_name

                entry["pg"] += 1

                entry["pts"] += pts

                entry["t2_r"] += int(p.get("2PT_R", 0) or 0)

                entry["t3_r"] += int(p.get("3PT_R", 0) or 0)

                entry["tl_r"] += int(p.get("TL_R", 0) or 0)

                entry["tl_t"] += int(p.get("TL_T", 0) or 0)

                if min_f > 0:

                    entry["min_tot"] += min_f

                    entry["min_games"] += 1



    rows = []

    for item in agg.values():

        pg = item["pg"]

        pts = item["pts"]

        ppg = round(pts / pg, 1) if pg > 0 else 0.0

        min_avg = round(item["min_tot"] / item["min_games"], 1) if item["min_games"] > 0 else 0.0

        item["ppg"] = ppg

        item["min_avg"] = min_avg

        rows.append(item)



    return sorted(

        rows,

        key=lambda r: (-r["pts"], -r["ppg"], r["pg"], r["player_name"]),

    )





def render_scorers_board(

    girone: str,

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

) -> None:

    scorers = _compute_scorers_standings(girone, games_df)

    if not scorers:

        st.info(f"Nessun dato individuale disponibile per i marcatori del **{girone}**.")

        return



    c_search, c_team, c_sort = st.columns([1.4, 1.3, 1.1])

    with c_search:

        q_player = st.text_input(

            "Cerca giocatore",

            placeholder="Es. Derosa, Mariani, Scarponi...",

            key=f"sc_search_{girone}",

        ).strip().lower()

    with c_team:

        team_opts = ["Tutte le squadre"] + sorted({r["squadra"] for r in scorers})

        sel_team = st.selectbox("Filtra per squadra", team_opts, key=f"sc_team_{girone}")

    with c_sort:

        sort_mode = st.selectbox(

            "Ordina per",

            ["Punti Totali (PTS)", "Media Punti (PT/G)", "Triple Realizzate (3P)"],

            key=f"sc_sort_{girone}",

        )



    filtered = scorers

    if q_player:

        filtered = [r for r in filtered if q_player in r["player_name"].lower()]

    if sel_team != "Tutte le squadre":

        filtered = [r for r in filtered if r["squadra"] == sel_team]



    if sort_mode == "Media Punti (PT/G)":

        filtered = sorted(filtered, key=lambda r: (-r["ppg"], -r["pts"], r["player_name"]))

    elif sort_mode == "Triple Realizzate (3P)":

        filtered = sorted(filtered, key=lambda r: (-r["t3_r"], -r["pts"], r["player_name"]))



    chunks: list[str] = ['<div class="board-box">']

    chunks.append(

        '<div class="scorers-head">'

        '<div>POS</div><div>LOGO</div><div class="left">GIOCATORE</div><div class="left">SQUADRA</div>'

        '<div>PG</div><div>MIN/G</div><div>2P R</div><div>3P R</div><div>TL</div>'

        '<div>PT/G</div><div>TOT PT</div><div>DETTAGLI</div>'

        '</div>'

    )



    for idx, r in enumerate(filtered, start=1):

        row_cls = ""

        if idx == 1:

            row_cls = "top-1"

        elif idx == 2:

            row_cls = "top-2"

        elif idx == 3:

            row_cls = "top-3"

        if r["squadra"] == HIGHLIGHT_TEAM:

            row_cls = f"{row_cls} toritto-player".strip()



        sq = r["squadra"]

        logo_tag = logo_html_map.get(f"board::{sq}", '<div class="b-pos">🏀</div>')

        team_href = f"?team={quote(sq, safe='')}"

        player_href = f"?team={quote(sq, safe='')}&player={quote(r['player_name'], safe='')}"

        j_disp = _format_jersey_display(r.get("num"), "")

        num_badge = f'<span class="sc-num-pill">{j_disp}</span>' if j_disp else ""

        min_str = f"{r['min_avg']:.1f}'" if r["min_avg"] > 0 else "—"

        tl_str = f"{r['tl_r']}/{r['tl_t']}" if r["tl_t"] > 0 else (str(r["tl_r"]) if r["tl_r"] > 0 else "0")

        medal = "🥇 " if idx == 1 else ("🥈 " if idx == 2 else ("🥉 " if idx == 3 else ""))



        chunks.append(

            f'<div class="scorer-row {row_cls}">'

            f'<div class="b-pos">{medal}{idx}°</div>'

            f'<div><a href="{team_href}" target="_self">{logo_tag}</a></div>'

            f'<div>{num_badge}<a class="scorer-player-link" href="{player_href}" target="_self">{html_lib.escape(r["player_name"])}</a></div>'

            f'<div><a class="scorer-team-link" href="{team_href}" target="_self">{html_lib.escape(sq)}</a></div>'

            f'<div class="b-val">{r["pg"]}</div>'

            f'<div class="b-val">{min_str}</div>'

            f'<div class="b-val">{r["t2_r"]}</div>'

            f'<div class="b-val">{r["t3_r"]}</div>'

            f'<div class="b-val">{tl_str}</div>'

            f'<div class="b-val" style="color:#93c5fd;font-weight:900;">{r["ppg"]:.1f}</div>'

            f'<div class="b-pts">{r["pts"]}</div>'

            f'<div style="text-align:center;"><a href="{player_href}" target="_self" style="color:#fbbf24;font-size:11px;font-weight:800;text-decoration:none;">Scheda →</a></div>'

            f'</div>'

        )



    chunks.append("</div>")

    st.markdown("".join(chunks), unsafe_allow_html=True)





# ==========================================

# DETTAGLIO PARTITA E SCHEDA SQUADRA

# ==========================================





def _format_score_with_plus_minus(score_val: int, diff_val: int) -> str:

    if diff_val > 0:

        return f"{score_val} (+{diff_val})"

    return f"{score_val} ({diff_val})"





def _normalize_player_row(raw: dict) -> dict:

    gioc = str(raw.get("Giocatore", "")).strip()

    num = _extract_jersey_number(gioc, raw.get("NUM"))

    return {

        "Giocatore": gioc,

        "NUM": num,

        "PUN": int(raw.get("PUN", 0) or 0),

        "MIN": str(raw.get("MIN", "0") or "0"),

        "SF": bool(raw.get("SF", False)),

        "F_C": int(raw.get("F_C", 0) or 0),

        "F_S": int(raw.get("F_S", 0) or 0),

        "2PT_R": int(raw.get("2PT_R", 0) or 0),

        "2PT_T": int(raw.get("2PT_T", 0) or 0),

        "SC": int(raw.get("SC", 0) or 0),

        "3PT_R": int(raw.get("3PT_R", 0) or 0),

        "3PT_T": int(raw.get("3PT_T", 0) or 0),

        "TL_R": int(raw.get("TL_R", 0) or 0),

        "TL_T": int(raw.get("TL_T", 0) or 0),

        "RIM_O": int(raw.get("RIM_O", 0) or 0),

        "RIM_D": int(raw.get("RIM_D", 0) or 0),

        "ST_D": int(raw.get("ST_D", 0) or 0),

        "ST_S": int(raw.get("ST_S", 0) or 0),

        "PAL_P": int(raw.get("PAL_P", 0) or 0),

        "PAL_R": int(raw.get("PAL_R", 0) or 0),

        "ASS": int(raw.get("ASS", 0) or 0),

        "EFF": int(raw.get("EFF", 0) or 0),

        "PM": int(raw.get("PM", 0) or 0),

    }





def _get_match_detail(match_id: str) -> dict:

    store = st.session_state.get("match_details_store")

    if not isinstance(store, dict):

        store = load_match_details_store()

        st.session_state["match_details_store"] = store



    raw = store.get(str(match_id), {})

    qh = list(raw.get("quarters_home", [0, 0, 0, 0]))

    qa = list(raw.get("quarters_away", [0, 0, 0, 0]))

    while len(qh) < 4:

        qh.append(0)

    while len(qa) < 4:

        qa.append(0)

    return {

        "coach_home": str(raw.get("coach_home", "")),

        "coach_away": str(raw.get("coach_away", "")),

        "quarters_home": [int(x) for x in qh[:4]],

        "quarters_away": [int(x) for x in qa[:4]],

        "ot_home": int(raw.get("ot_home", 0)),

        "ot_away": int(raw.get("ot_away", 0)),

        "home_players": [_normalize_player_row(p) for p in raw.get("home_players", [])],

        "away_players": [_normalize_player_row(p) for p in raw.get("away_players", [])],

    }





def _pct_str(made: int, att: int) -> str:

    if att <= 0:

        return "-"

    return f"{round((made / att) * 100)}%"





def _has_extended_boxscore_stats(players: list[dict]) -> bool:

    for p in players:

        if str(p.get("MIN", "0")).strip() not in ("", "0", "0:00", "00:00"):

            return True

        if bool(p.get("SF", False)):

            return True

        for col in (

            "F_C", "F_S", "2PT_R", "2PT_T", "SC", "3PT_R", "3PT_T",

            "TL_R", "TL_T", "RIM_O", "RIM_D", "ST_D", "ST_S",

            "PAL_P", "PAL_R", "ASS", "EFF", "PM",

        ):

            if int(p.get(col, 0)) != 0:

                return True

    return False





def _render_lba_boxscore(

    team_name: str,

    coach_name: str,

    players: list[dict],

    total_pts: int,

    logo_html_map: dict[str, str],

) -> None:

    logo_tag = logo_html_map.get(f"lba::{team_name}", "")

    coach_line = (

        f'<div class="lba-team-coach">Coach: <strong>{coach_name}</strong></div>'

        if coach_name.strip()

        else '<div class="lba-team-coach">Tabellino Ufficiale</div>'

    )



    if not players:

        st.markdown(

            f'<div class="lba-box-card">'

            f'<div class="lba-team-banner"><div class="lba-banner-left">{logo_tag}'

            f'<div><div class="lba-team-title">{team_name}</div>{coach_line}</div></div></div>'

            f'<div style="padding:14px 16px;color:#475569;font-size:12.5px;font-weight:600;">'

            f'Tabellino individuale non ancora inserito per questa gara.</div></div>',

            unsafe_allow_html=True,

        )

        return



    is_full = _has_extended_boxscore_stats(players)



    if not is_full:

        rows_html = []

        tot_pun = 0

        for p in players:

            pun = int(p.get("PUN", 0))

            tot_pun += pun

            gioc = str(p.get("Giocatore", ""))

            j_disp = _format_jersey_display(p.get("NUM"), "")

            num_badge = f'<span class="num-badge">{j_disp}</span>' if j_disp else ""

            rows_html.append(

                f"<tr>"

                f'<td class="player-name">{num_badge}{gioc}</td>'

                f'<td class="pts-val">{pun}</td>'

                f"</tr>"

            )

        final_pts = tot_pun if tot_pun > 0 else total_pts

        rows_html.append(

            f'<tr class="total-row">'

            f'<td class="player-name">TOTALE SQUADRA</td>'

            f'<td class="pts-val">{final_pts}</td>'

            f"</tr>"

        )

        st.markdown(

            f'<div class="lba-box-card">'

            f'<div class="lba-team-banner">'

            f'<div class="lba-banner-left">{logo_tag}'

            f'<div><div class="lba-team-title">{team_name}</div>{coach_line}</div></div>'

            f'<div class="lba-tag-pill">Tabellino Punti</div>'

            f'</div>'

            f'<div class="lba-table-wrap">'

            f'<table class="lba-box compact-stats">'

            f"<thead><tr>"

            f'<th class="sub-hdr left-col">GIOCATORE</th>'

            f'<th class="sub-hdr pts-col" style="width:120px;">PUNTI</th>'

            f"</tr></thead>"

            f'<tbody>{"".join(rows_html)}</tbody>'

            f"</table></div></div>",

            unsafe_allow_html=True,

        )

        return



    rows_html = []

    tot_pun = tot_fc = tot_fs = 0

    tot_2r = tot_2t = tot_sc = 0

    tot_3r = tot_3t = 0

    tot_tlr = tot_tlt = 0

    tot_ro = tot_rd = 0

    tot_std = tot_sts = 0

    tot_pp = tot_pr = tot_ass = tot_eff = 0



    for p in players:

        pun = int(p.get("PUN", 0))

        fc = int(p.get("F_C", 0))

        fs = int(p.get("F_S", 0))

        r2 = int(p.get("2PT_R", 0))

        t2 = int(p.get("2PT_T", 0))

        sc = int(p.get("SC", 0))

        r3 = int(p.get("3PT_R", 0))

        t3 = int(p.get("3PT_T", 0))

        tlr = int(p.get("TL_R", 0))

        tlt = int(p.get("TL_T", 0))

        ro = int(p.get("RIM_O", 0))

        rd = int(p.get("RIM_D", 0))

        std = int(p.get("ST_D", 0))

        sts = int(p.get("ST_S", 0))

        pp = int(p.get("PAL_P", 0))

        pr = int(p.get("PAL_R", 0))

        ass = int(p.get("ASS", 0))

        eff = int(p.get("EFF", 0))

        pm = int(p.get("PM", 0))



        tot_pun += pun

        tot_fc += fc

        tot_fs += fs

        tot_2r += r2

        tot_2t += t2

        tot_sc += sc

        tot_3r += r3

        tot_3t += t3

        tot_tlr += tlr

        tot_tlt += tlt

        tot_ro += ro

        tot_rd += rd

        tot_std += std

        tot_sts += sts

        tot_pp += pp

        tot_pr += pr

        tot_ass += ass

        tot_eff += eff



        sf_mark = "✓" if p.get("SF") else "-"

        sf_cls = "sf-check" if p.get("SF") else ""

        pm_cls = "pm-pos" if pm > 0 else ("pm-neg" if pm < 0 else "")

        pm_str = f"+{pm}" if pm > 0 else str(pm)

        j_disp = _format_jersey_display(p.get("NUM"), "")

        num_badge = f'<span class="num-badge">{j_disp}</span>' if j_disp else ""



        rows_html.append(

            f"<tr>"

            f'<td class="player-name">{num_badge}{p.get("Giocatore", "")}</td>'

            f'<td class="pts-val">{pun}</td>'

            f'<td>{p.get("MIN", "0")}</td>'

            f'<td class="{sf_cls}">{sf_mark}</td>'

            f"<td>{fc}</td><td>{fs}</td>"

            f"<td>{r2}</td><td>{t2}</td><td class=\"pct-val\">{_pct_str(r2, t2)}</td><td>{sc}</td>"

            f"<td>{r3}</td><td>{t3}</td><td class=\"pct-val\">{_pct_str(r3, t3)}</td>"

            f"<td>{tlr}</td><td>{tlt}</td><td class=\"pct-val\">{_pct_str(tlr, tlt)}</td>"

            f"<td>{ro}</td><td>{rd}</td><td>{ro + rd}</td>"

            f"<td>{std}</td><td>{sts}</td>"

            f"<td>{pp}</td><td>{pr}</td><td>{ass}</td><td>{eff}</td>"

            f'<td class="{pm_cls}">{pm_str}</td>'

            f"</tr>"

        )



    final_pts = tot_pun if tot_pun > 0 else total_pts

    rows_html.append(

        f'<tr class="total-row">'

        f'<td class="player-name">TOTALE</td>'

        f'<td class="pts-val">{final_pts}</td>'

        f"<td>200</td><td>-</td>"

        f"<td>{tot_fc}</td><td>{tot_fs}</td>"

        f"<td>{tot_2r}</td><td>{tot_2t}</td><td class=\"pct-val\">{_pct_str(tot_2r, tot_2t)}</td><td>{tot_sc}</td>"

        f"<td>{tot_3r}</td><td>{tot_3t}</td><td class=\"pct-val\">{_pct_str(tot_3r, tot_3t)}</td>"

        f"<td>{tot_tlr}</td><td>{tot_tlt}</td><td class=\"pct-val\">{_pct_str(tot_tlr, tot_tlt)}</td>"

        f"<td>{tot_ro}</td><td>{tot_rd}</td><td>{tot_ro + tot_rd}</td>"

        f"<td>{tot_std}</td><td>{tot_sts}</td>"

        f"<td>{tot_pp}</td><td>{tot_pr}</td><td>{tot_ass}</td><td>{tot_eff}</td>"

        f"<td>-</td>"

        f"</tr>"

    )



    st.markdown(

        f'<div class="lba-box-card">'

        f'<div class="lba-team-banner">'

        f'<div class="lba-banner-left">{logo_tag}'

        f'<div><div class="lba-team-title">{team_name}</div>{coach_line}</div></div>'

        f'<div class="lba-tag-pill">Statistiche Complete</div>'

        f'</div>'

        f'<div class="lba-table-wrap">'

        f'<table class="lba-box full-stats">'

        f"<thead>"

        f"<tr>"

        f'<th class="grp-empty" colspan="4"></th>'

        f'<th class="grp-hdr" colspan="2">FALLI</th>'

        f'<th class="grp-hdr" colspan="4">TIRI 2P</th>'

        f'<th class="grp-hdr" colspan="3">TIRI 3P</th>'

        f'<th class="grp-hdr" colspan="3">TIRI LIBERI</th>'

        f'<th class="grp-hdr" colspan="3">RIMBALZI</th>'

        f'<th class="grp-hdr" colspan="2">STOPPATE</th>'

        f'<th class="grp-empty" colspan="5"></th>'

        f"</tr>"

        f"<tr>"

        f'<th class="sub-hdr left-col">GIOCATORE</th>'

        f'<th class="sub-hdr pts-col">PUN</th>'

        f'<th class="sub-hdr">MIN</th>'

        f'<th class="sub-hdr">SF</th>'

        f'<th class="sub-hdr">C</th><th class="sub-hdr">S</th>'

        f'<th class="sub-hdr">R</th><th class="sub-hdr">T</th><th class="sub-hdr">%</th><th class="sub-hdr">SC</th>'

        f'<th class="sub-hdr">R</th><th class="sub-hdr">T</th><th class="sub-hdr">%</th>'

        f'<th class="sub-hdr">R</th><th class="sub-hdr">T</th><th class="sub-hdr">%</th>'

        f'<th class="sub-hdr">O</th><th class="sub-hdr">D</th><th class="sub-hdr">T</th>'

        f'<th class="sub-hdr">D</th><th class="sub-hdr">S</th>'

        f'<th class="sub-hdr">PP</th><th class="sub-hdr">PR</th><th class="sub-hdr">ASS</th><th class="sub-hdr">EFF</th><th class="sub-hdr">+/-</th>'

        f"</tr>"

        f"</thead>"

        f'<tbody>{"".join(rows_html)}</tbody>'

        f"</table></div></div>",

        unsafe_allow_html=True,

    )





def _format_jersey_label(raw_name: str) -> str:

    clean = re.sub(r"^\s*#?(00|\d{1,2})\s+", "", str(raw_name).strip())

    clean = re.sub(r"\s*\(N\.?E\.?\)\s*$", "", clean, flags=re.IGNORECASE)

    parts = [p for p in clean.split() if p]

    if not parts:

        return "PLAYER"

    if len(parts) >= 2 and len(parts[-1]) <= 2 and parts[-1].endswith("."):

        return " ".join(parts[:-1])[:12].upper()

    if len(parts) >= 2:

        return parts[0][:12].upper()

    return parts[0][:12].upper()





def _jersey_svg(palette: dict[str, str], number_text: str) -> str:

    body = palette["rich_main"]

    trim = palette["visible_accent"]

    num_fill = "#ffffff" if body.lower() not in ("#f8fafc", "#ffffff", "#facc15") else "#0f172a"

    safe_num = html_lib.escape(str(number_text or "🏀")[:3])

    return (

        f'<svg viewBox="0 0 64 68" width="44" height="46" xmlns="http://www.w3.org/2000/svg">'

        f'<path d="M18 4 L25 4 C26 11 38 11 39 4 L46 4 L54 16 L49 23 L46 21 L46 62 C46 64 44 65 42 65 L22 65 C20 65 18 64 18 62 L18 21 L15 23 L10 16 Z" '

        f'fill="{body}" stroke="{trim}" stroke-width="2.6" stroke-linejoin="round" />'

        f'<path d="M24.5 4.5 C26 11.5 38 11.5 39.5 4.5" fill="none" stroke="{trim}" stroke-width="2.2" />'

        f'<line x1="19.5" y1="22" x2="19.5" y2="63" stroke="{trim}" stroke-width="1.6" stroke-opacity="0.7" />'

        f'<line x1="44.5" y1="22" x2="44.5" y2="63" stroke="{trim}" stroke-width="1.6" stroke-opacity="0.7" />'

        f'<text x="32" y="44" text-anchor="middle" font-family="system-ui, sans-serif" font-weight="900" font-size="18" fill="{num_fill}">{safe_num}</text>'

        f'</svg>'

    )





def _render_formation_card(

    home_team: str,

    away_team: str,

    home_players: list[dict],

    away_players: list[dict],

    logo_html_map: dict[str, str],

) -> None:

    def _split_roster(players: list[dict]) -> tuple[list[dict], list[dict]]:

        starters = [p for p in players if p.get("SF")]

        bench = [p for p in players if not p.get("SF")]

        if not starters and players:

            starters = players[:5]

            bench = players[5:]

        elif len(starters) > 5:

            bench = starters[5:] + bench

            starters = starters[:5]

        return starters, bench



    h_starters, h_bench = _split_roster(home_players)

    a_starters, a_bench = _split_roster(away_players)



    def _side_roster_html(team: str, starters: list[dict], bench: list[dict]) -> str:

        src = logo_html_map.get(f"raw_src::{team}", "")

        img_tag = f'<img src="{src}" alt="" />' if src else "<span>🏀</span>"

        pal = _get_team_palette(team)

        if not starters and not bench:

            return (

                f'<div class="roster-side-card">'

                f'<div class="roster-side-head">{img_tag}<span>{html_lib.escape(team)}</span></div>'

                f'<div style="font-size:11.5px;color:#94a3b8;font-weight:600;">Roster non ancora inserito.</div>'

                f'</div>'

            )



        lines: list[str] = [

            f'<div class="roster-side-card">',

            f'<div class="roster-side-head">{img_tag}<span>{html_lib.escape(team)}</span></div>',

            f'<div style="font-size:10.5px;color:#93c5fd;font-weight:700;margin-bottom:7px;">Colori: {html_lib.escape(pal["label"])}</div>',

            f'<div class="roster-group-lbl">Quintetto Base ({len(starters)})</div>',

        ]

        for idx_s, p in enumerate(starters, start=1):

            j_num = _extract_jersey_number(p.get("Giocatore", ""), p.get("NUM")) or "—"

            clean_nm = re.sub(r"^\s*#?(00|\d{1,2})\s+", "", str(p.get("Giocatore", "")).strip())

            lines.append(

                f'<div class="roster-player-line starter">'

                f'<span class="roster-num-pill">{html_lib.escape(j_num)}</span>'

                f'<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{html_lib.escape(clean_nm)}</span>'

                f'</div>'

            )

        if bench:

            lines.append('<hr class="roster-divider" />')

            lines.append(f'<div class="roster-group-lbl" style="color:#94a3b8;">Panchina ({len(bench)})</div>')

            for idx_b, p in enumerate(bench, start=len(starters) + 1):

                j_num = _extract_jersey_number(p.get("Giocatore", ""), p.get("NUM")) or "—"

                clean_nm = re.sub(r"^\s*#?(00|\d{1,2})\s+", "", str(p.get("Giocatore", "")).strip())

                lines.append(

                    f'<div class="roster-player-line">'

                    f'<span class="roster-num-pill">{html_lib.escape(j_num)}</span>'

                    f'<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{html_lib.escape(clean_nm)}</span>'

                    f'</div>'

                )

        lines.append("</div>")

        return "".join(lines)



    def _half_court_players_html(team: str, starters: list[dict], is_left: bool) -> str:

        pal = _get_team_palette(team)

        if not starters:

            return '<div class="half-court-col"><div style="color:#94a3b8;font-size:11px;font-weight:700;margin:auto;">Quintetto N/D</div></div>'



        cards = []

        for i, p in enumerate(starters[:5], start=1):

            j_num = _extract_jersey_number(p.get("Giocatore", ""), p.get("NUM")) or str(i)

            lbl = html_lib.escape(_format_jersey_label(p.get("Giocatore", "")))

            svg = _jersey_svg(pal, j_num)

            cards.append(

                f'<div class="jersey-card">'

                f'<div class="jersey-svg-wrap">{svg}</div>'

                f'<div class="jersey-name">{lbl}</div>'

                f'</div>'

            )



        if is_left:

            top_grp = "".join(cards[0:2])

            mid_grp = cards[2] if len(cards) > 2 else ""

            bot_grp = "".join(cards[3:5])

        else:

            top_grp = "".join(cards[3:5]) if len(cards) > 3 else "".join(cards[0:2])

            mid_grp = cards[2] if len(cards) > 2 else ""

            bot_grp = "".join(cards[0:2]) if len(cards) > 3 else ""



        return (

            f'<div class="half-court-col">'

            f'<div class="half-row-top">{top_grp}</div>'

            f'<div class="half-row-mid">{mid_grp}</div>'

            f'<div class="half-row-bot">{bot_grp}</div>'

            f'</div>'

        )



    court_svg = """

    <svg class="court-svg-bg" viewBox="0 0 560 300" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">

      <rect x="8" y="8" width="544" height="284" rx="8" fill="none" stroke="rgba(255,255,255,0.48)" stroke-width="2"/>

      <line x1="280" y1="8" x2="280" y2="292" stroke="rgba(255,255,255,0.48)" stroke-width="2"/>

      <circle cx="280" cy="150" r="38" fill="none" stroke="rgba(255,255,255,0.48)" stroke-width="2"/>

      <circle cx="280" cy="150" r="4" fill="rgba(251,191,36,0.85)"/>

      <rect x="8" y="96" width="112" height="108" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.42)" stroke-width="1.8"/>

      <circle cx="120" cy="150" r="34" fill="none" stroke="rgba(255,255,255,0.38)" stroke-width="1.6" stroke-dasharray="4 4"/>

      <path d="M 8 34 L 54 34 A 126 126 0 0 1 54 266 L 8 266" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="1.8"/>

      <line x1="24" y1="132" x2="24" y2="168" stroke="#fbbf24" stroke-width="2.5"/>

      <circle cx="33" cy="150" r="6" fill="none" stroke="#fbbf24" stroke-width="2"/>

      <rect x="440" y="96" width="112" height="108" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.42)" stroke-width="1.8"/>

      <circle cx="440" cy="150" r="34" fill="none" stroke="rgba(255,255,255,0.38)" stroke-width="1.6" stroke-dasharray="4 4"/>

      <path d="M 552 34 L 506 34 A 126 126 0 0 0 506 266 L 552 266" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="1.8"/>

      <line x1="536" y1="132" x2="536" y2="168" stroke="#fbbf24" stroke-width="2.5"/>

      <circle cx="527" cy="150" r="6" fill="none" stroke="#fbbf24" stroke-width="2"/>

    </svg>

    """



    html_block = (

        '<div class="md-sec-card">'

        '<div class="md-sec-title"><span>🏀 Formazione & Quintetti in Campo</span>'

        '<span style="font-size:11px;color:#94a3b8;font-weight:700;">Colori sociali ufficiali</span></div>'

        '<div class="formation-3col">'

        f'{_side_roster_html(home_team, h_starters, h_bench)}'

        '<div class="court-compact-wrap">'

        '<div class="court-stage">'

        f'{court_svg}'

        '<div class="court-players-layer">'

        f'{_half_court_players_html(home_team, h_starters, is_left=True)}'

        f'{_half_court_players_html(away_team, a_starters, is_left=False)}'

        '</div>'

        '</div>'

        '</div>'

        f'{_side_roster_html(away_team, a_starters, a_bench)}'

        '</div>'

        '</div>'

    )

    st.markdown(html_block, unsafe_allow_html=True)





def _render_team_history_column(

    team_name: str,

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

) -> str:

    src = logo_html_map.get(f"raw_src::{team_name}", "")

    img_tag = f'<img src="{src}" alt="" />' if src else "<span>🏀</span>"

    t_games = games_df[

        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))

        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

    ].sort_values(by=["Giornata", "ID_Partita"], ascending=False)



    items = [f'<div class="hist-col"><div class="hist-col-head">{img_tag}<span>{team_name}</span></div>']

    if t_games.empty:

        items.append('<div style="color:#94a3b8;font-size:12px;">Nessuna partita disputata finora.</div>')

    else:

        for g in t_games.itertuples(index=False):

            is_home = g.Casa == team_name

            opp = g.Trasferta if is_home else g.Casa

            pts_for = int(g.Punti_Casa if is_home else g.Punti_Trasferta)

            pts_ag = int(g.Punti_Trasferta if is_home else g.Punti_Casa)

            won = pts_for > pts_ag

            badge = '<span class="hist-badge-w">VINTA</span>' if won else '<span class="hist-badge-l">PERSA</span>'

            where = "Casa" if is_home else "Trasf."

            gid = quote(str(g.ID_Partita), safe="")

            items.append(

                f'<a href="?match={gid}" target="_self" style="text-decoration:none;color:inherit;">'

                f'<div class="hist-item">'

                f'{badge}'

                f'<div><div style="font-weight:800;color:#f8fafc;">vs {opp}</div>'

                f'<div style="font-size:10.5px;color:#94a3b8;">{g.Giornata}ª Giornata • {where}</div></div>'

                f'<div class="hist-score">{pts_for} - {pts_ag}</div>'

                f'</div></a>'

            )

    items.append("</div>")

    return "".join(items)





def _compute_team_scouting_profile(

    team_name: str,

    girone: str,

    games_df: pd.DataFrame,

    standings_rows: list[dict],

) -> dict:

    pos = next((i for i, r in enumerate(standings_rows, start=1) if r["squadra"] == team_name), 0)

    row_st = next((r for r in standings_rows if r["squadra"] == team_name), None)



    played = games_df[

        (games_df["Girone"] == girone)

        & ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))

        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

    ].sort_values(by=["Giornata", "ID_Partita"])



    tot_games = len(played)

    pts_for_list: list[int] = []

    pts_ag_list: list[int] = []

    q_for = [0, 0, 0, 0]

    q_ag = [0, 0, 0, 0]

    q_games = 0



    starter_pts = 0

    bench_pts = 0

    box_games = 0



    players_agg: dict[str, dict] = {}

    lineup_combo_stats: dict[tuple[str, ...], dict] = {}



    for g in played.itertuples(index=False):

        gid = str(g.ID_Partita)

        is_home = str(g.Casa) == team_name

        pf = int(g.Punti_Casa if is_home else g.Punti_Trasferta)

        pa = int(g.Punti_Trasferta if is_home else g.Punti_Casa)

        pts_for_list.append(pf)

        pts_ag_list.append(pa)



        det = _get_match_detail(gid)

        qh = det.get("quarters_home", [0, 0, 0, 0])

        qa = det.get("quarters_away", [0, 0, 0, 0])

        if sum(qh) > 0 or sum(qa) > 0:

            q_games += 1

            my_q = qh if is_home else qa

            opp_q = qa if is_home else qh

            for i in range(4):

                q_for[i] += int(my_q[i])

                q_ag[i] += int(opp_q[i])



        my_players = det.get("home_players", []) if is_home else det.get("away_players", [])

        if my_players:

            box_games += 1

            starters_in_game = [p for p in my_players if p.get("SF")]

            if not starters_in_game:

                starters_in_game = my_players[:5]

            starter_keys = {_norm_player_key(p.get("Giocatore", "")) for p in starters_in_game}



            lu_names = tuple(

                sorted(_clean_player_display(p.get("Giocatore", "")) for p in starters_in_game[:5])

            )

            if len(lu_names) == 5:

                lu_rec = lineup_combo_stats.setdefault(

                    lu_names, {"players": list(lu_names), "games": 0, "wins": 0, "diff": 0, "pts": 0}

                )

                lu_rec["games"] += 1

                if pf > pa:

                    lu_rec["wins"] += 1

                lu_rec["diff"] += (pf - pa)

                lu_rec["pts"] += pf



            for p in my_players:

                raw_nm = str(p.get("Giocatore", "")).strip()

                if not raw_nm:

                    continue

                is_ne = bool(re.search(r"\(N\.?E\.?\)", raw_nm, flags=re.IGNORECASE))

                pts = int(p.get("PUN", 0) or 0)

                min_f = _parse_minutes_to_float(p.get("MIN", "0"))

                if is_ne and pts == 0 and min_f == 0:

                    continue



                pk = _norm_player_key(raw_nm)

                disp = _clean_player_display(raw_nm)

                num_s = _extract_jersey_number(raw_nm, p.get("NUM"))

                is_st = bool(p.get("SF")) or (pk in starter_keys)



                if is_st:

                    starter_pts += pts

                else:

                    bench_pts += pts



                rec = players_agg.setdefault(

                    pk,

                    {

                        "name": disp,

                        "num": num_s,

                        "pg": 0,

                        "starts": 0,

                        "pts": 0,

                        "min_tot": 0.0,

                        "min_g": 0,

                        "t3_r": 0,

                        "t2_r": 0,

                        "tl_r": 0,

                        "tl_t": 0,

                        "rim_tot": 0,

                        "ass": 0,

                        "eff": 0,

                        "pm": 0,

                        "has_pm": False,

                    },

                )

                if num_s and not rec["num"]:

                    rec["num"] = num_s

                if len(disp) > len(rec["name"]):

                    rec["name"] = disp

                rec["pg"] += 1

                if is_st:

                    rec["starts"] += 1

                rec["pts"] += pts

                if min_f > 0:

                    rec["min_tot"] += min_f

                    rec["min_g"] += 1

                rec["t3_r"] += int(p.get("3PT_R", 0) or 0)

                rec["t2_r"] += int(p.get("2PT_R", 0) or 0)

                rec["tl_r"] += int(p.get("TL_R", 0) or 0)

                rec["tl_t"] += int(p.get("TL_T", 0) or 0)

                rec["rim_tot"] += int(p.get("RIM_O", 0) or 0) + int(p.get("RIM_D", 0) or 0)

                rec["ass"] += int(p.get("ASS", 0) or 0)

                rec["eff"] += int(p.get("EFF", 0) or 0)

                pm_val = int(p.get("PM", 0) or 0)

                if pm_val != 0:

                    rec["has_pm"] = True

                rec["pm"] += pm_val



    players_list = []

    for rec in players_agg.values():

        pg = rec["pg"]

        rec["ppg"] = round(rec["pts"] / pg, 1) if pg > 0 else 0.0

        rec["min_avg"] = round(rec["min_tot"] / rec["min_g"], 1) if rec["min_g"] > 0 else 0.0

        rec["rpg"] = round(rec["rim_tot"] / pg, 1) if pg > 0 else 0.0

        rec["apg"] = round(rec["ass"] / pg, 1) if pg > 0 else 0.0

        rec["pm_avg"] = round(rec["pm"] / pg, 1) if pg > 0 else 0.0

        players_list.append(rec)



    prob_starters = sorted(

        players_list,

        key=lambda x: (-x["starts"], -x["min_avg"], -x["ppg"], x["name"]),

    )[:5]



    best_lineup = None

    if lineup_combo_stats:

        best_lineup = sorted(

            lineup_combo_stats.values(),

            key=lambda c: (-c["wins"], -c["diff"], -c["games"]),

        )[0]



    tot_box_pts = starter_pts + bench_pts

    starter_share = round((starter_pts / tot_box_pts) * 100, 1) if tot_box_pts > 0 else 0.0

    bench_share = round(100.0 - starter_share, 1) if tot_box_pts > 0 else 0.0



    q_avg_for = [round(q_for[i] / q_games, 1) if q_games > 0 else 0.0 for i in range(4)]

    q_avg_ag = [round(q_ag[i] / q_games, 1) if q_games > 0 else 0.0 for i in range(4)]

    q_avg_diff = [round(q_avg_for[i] - q_avg_ag[i], 1) for i in range(4)]



    return {

        "team": team_name,

        "pos": pos,

        "standings": row_st,

        "tot_games": tot_games,

        "pf_g": round(sum(pts_for_list) / tot_games, 1) if tot_games > 0 else 0.0,

        "ps_g": round(sum(pts_ag_list) / tot_games, 1) if tot_games > 0 else 0.0,

        "diff_g": round((sum(pts_for_list) - sum(pts_ag_list)) / tot_games, 1) if tot_games > 0 else 0.0,

        "q_games": q_games,

        "q_avg_for": q_avg_for,

        "q_avg_ag": q_avg_ag,

        "q_avg_diff": q_avg_diff,

        "box_games": box_games,

        "starter_pts": starter_pts,

        "bench_pts": bench_pts,

        "starter_share": starter_share,

        "bench_share": bench_share,

        "prob_starters": prob_starters,

        "best_lineup": best_lineup,

        "players": sorted(players_list, key=lambda x: (-x["pts"], -x["ppg"], x["name"])),

    }





def _render_scouting_tab(

    home_team: str,

    away_team: str,

    girone: str,

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

) -> None:

    st_rows = compute_standings(girone, games_df)

    prof_h = _compute_team_scouting_profile(home_team, girone, games_df, st_rows)

    prof_a = _compute_team_scouting_profile(away_team, girone, games_df, st_rows)



    st_h = prof_h["standings"] or {}

    st_a = prof_a["standings"] or {}



    def _duel_card(title: str, val_h: str, val_a: str, num_h: float, num_a: float, lower_is_better: bool = False, delta_txt: str = "") -> str:

        if lower_is_better:

            h_better = num_h < num_a

            a_better = num_a < num_h

        else:

            h_better = num_h > num_a

            a_better = num_a > num_h

        cls_h = "better" if h_better else ""

        cls_a = "better" if a_better else ""

        return (

            f'<div class="sc-comp-card">'

            f'<div class="sc-comp-title">{html_lib.escape(title)}</div>'

            f'<div class="sc-duel-row">'

            f'<div class="sc-duel-side"><span class="sc-duel-tag">Casa ({prof_h["pos"]}°)</span><span class="sc-duel-num {cls_h}">{val_h}</span></div>'

            f'<div class="sc-duel-vs">VS</div>'

            f'<div class="sc-duel-side right"><span class="sc-duel-tag">Trasf ({prof_a["pos"]}°)</span><span class="sc-duel-num {cls_a}">{val_a}</span></div>'

            f'</div>'

            f'<div class="sc-duel-delta">{html_lib.escape(delta_txt)}</div>'

            f'</div>'

        )



    diff_off = round(prof_h["pf_g"] - prof_a["pf_g"], 1)

    diff_def = round(prof_h["ps_g"] - prof_a["ps_g"], 1)

    diff_net = round(prof_h["diff_g"] - prof_a["diff_g"], 1)

    rec_h_str = f'{st_h.get("w", 0)}V - {st_h.get("l", 0)}P'

    rec_a_str = f'{st_a.get("w", 0)}V - {st_a.get("l", 0)}P'



    comp_html = (

        '<div class="sc-comp-grid">'

        + _duel_card(

            "Record & Punti Classifica",

            f'{st_h.get("pts", 0)} PT',

            f'{st_a.get("pts", 0)} PT',

            float(st_h.get("pts", 0)),

            float(st_a.get("pts", 0)),

            delta_txt=f"Casa {rec_h_str} • Trasf {rec_a_str}",

        )

        + _duel_card(

            "Potenziale Offensivo (PF/G)",

            f'{prof_h["pf_g"]:.1f}',

            f'{prof_a["pf_g"]:.1f}',

            prof_h["pf_g"],

            prof_a["pf_g"],

            delta_txt=f"Scarto attacco: {diff_off:+.1f} pt/g",

        )

        + _duel_card(

            "Solidità Difensiva (PS/G)",

            f'{prof_h["ps_g"]:.1f}',

            f'{prof_a["ps_g"]:.1f}',

            prof_h["ps_g"],

            prof_a["ps_g"],

            lower_is_better=True,

            delta_txt=f"Scarto difesa: {diff_def:+.1f} pt/g",

        )

        + _duel_card(

            "Differenziale Medio (Net/G)",

            f'{prof_h["diff_g"]:+.1f}',

            f'{prof_a["diff_g"]:+.1f}',

            prof_h["diff_g"],

            prof_a["diff_g"],

            delta_txt=f"Saldo netto: {diff_net:+.1f} pt/g",

        )

        + "</div>"

    )

    st.markdown(comp_html, unsafe_allow_html=True)



    # Analisi Quintetti Base & Impatto Panchina

    c_lu1, c_lu2 = st.columns(2)



    def _render_lineup_panel(col, prof: dict) -> None:

        with col:

            sq = prof["team"]

            src = logo_html_map.get(f"raw_src::{sq}", "")

            img_tag = f'<img src="{src}" alt="" />' if src else "<span>🏀</span>"

            s_pct = prof["starter_share"]

            b_pct = prof["bench_share"]

            s_pg = round(prof["starter_pts"] / prof["box_games"], 1) if prof["box_games"] > 0 else 0.0

            b_pg = round(prof["bench_pts"] / prof["box_games"], 1) if prof["box_games"] > 0 else 0.0



            st_rows_html = []

            for p in prof["prob_starters"]:

                j_disp = _format_jersey_display(p.get("num"), "#—")

                min_s = f'{p["min_avg"]:.1f}\'' if p["min_avg"] > 0 else f'{p["starts"]} start'

                st_rows_html.append(

                    f'<div class="sc-starter-row">'

                    f'<span class="sc-st-num">{j_disp}</span>'

                    f'<span class="sc-st-name" title="{html_lib.escape(p["name"])}">{html_lib.escape(p["name"])}</span>'

                    f'<span class="sc-st-chip">{min_s}</span>'

                    f'<span class="sc-st-chip">{p["t3_r"]}×3P</span>'

                    f'<span class="sc-st-chip pts">{p["ppg"]:.1f} PT/G</span>'

                    f'</div>'

                )



            if not st_rows_html:

                st_rows_html.append(

                    '<div style="color:#94a3b8;font-size:12px;padding:6px 0;">Nessun tabellino individuale ancora registrato.</div>'

                )



            best_lu = prof["best_lineup"]

            best_lu_html = ""

            if best_lu:

                lu_names_str = " • ".join(best_lu["players"])

                best_lu_html = (

                    f'<div class="sc-best-lu-box">'

                    f'<div style="font-weight:900;color:#fbbf24;font-size:10.5px;text-transform:uppercase;margin-bottom:3px;">'

                    f'⭐ Quintetto Tipo Rilevato ({best_lu["wins"]}V-{best_lu["games"] - best_lu["wins"]}P • Diff {best_lu["diff"]:+d})</div>'

                    f'<div style="font-weight:700;color:#e2e8f0;line-height:1.3;">{html_lib.escape(lu_names_str)}</div>'

                    f'</div>'

                )



            panel = (

                f'<div class="sc-lineup-card">'

                f'<div class="sc-lineup-head">{img_tag}<div class="sc-lineup-team">{html_lib.escape(sq)}</div></div>'

                f'<div class="sc-lineup-body">'

                f'<div class="sc-split-bar-wrap">'

                f'<div class="sc-split-labels">'

                f'<span style="color:#fbbf24;">Quintetto: {s_pct:.0f}% ({s_pg:.1f} pt/g)</span>'

                f'<span style="color:#38bdf8;">Panchina: {b_pct:.0f}% ({b_pg:.1f} pt/g)</span>'

                f'</div>'

                f'<div class="sc-split-track">'

                f'<div class="sc-split-fill-s" style="width:{s_pct}%;"></div>'

                f'<div class="sc-split-fill-b" style="width:{b_pct}%;"></div>'

                f'</div>'

                f'</div>'

                f'<div style="font-size:11px;font-weight:900;color:#94a3b8;text-transform:uppercase;letter-spacing:0.5px;">Top 5 Giocatori Chiave / Probabile Quintetto</div>'

                f'<div class="sc-starter-list">{"".join(st_rows_html)}</div>'

                f'{best_lu_html}'

                f'</div>'

                f'</div>'

            )

            st.markdown(panel, unsafe_allow_html=True)



    _render_lineup_panel(c_lu1, prof_h)

    _render_lineup_panel(c_lu2, prof_a)



    # Analisi Andamento per Quarto (Q1 - Q4)

    st.markdown(

        '<div class="md-sec-card" style="margin-top:16px;">'

        '<div class="md-sec-title"><span>⏱️ Analisi Rendimento per Quarto (Medie PF / PS / Differenziale)</span>'

        '<span style="font-size:11px;color:#94a3b8;font-weight:700;">Individua i momenti critici della gara</span></div>',

        unsafe_allow_html=True,

    )

    q_cards = ['<div class="sc-q-grid">']

    for qi in range(4):

        dh = prof_h["q_avg_diff"][qi]

        da = prof_a["q_avg_diff"][qi]

        pill_h = f'<span class="q-pill-pos">{dh:+.1f}</span>' if dh > 0 else (f'<span class="q-pill-neg">{dh:+.1f}</span>' if dh < 0 else '<span class="q-pill-zero">0.0</span>')

        pill_a = f'<span class="q-pill-pos">{da:+.1f}</span>' if da > 0 else (f'<span class="q-pill-neg">{da:+.1f}</span>' if da < 0 else '<span class="q-pill-zero">0.0</span>')

        q_cards.append(

            f'<div class="sc-q-card">'

            f'<div class="sc-q-hdr">{qi + 1}° Quarto</div>'

            f'<div class="sc-q-team-row">'

            f'<span class="sc-q-tname" title="{html_lib.escape(home_team)}">{html_lib.escape(home_team)}</span>'

            f'<span class="sc-q-vals">{prof_h["q_avg_for"][qi]:.1f} - {prof_h["q_avg_ag"][qi]:.1f}</span>'

            f'{pill_h}'

            f'</div>'

            f'<div class="sc-q-team-row">'

            f'<span class="sc-q-tname" title="{html_lib.escape(away_team)}">{html_lib.escape(away_team)}</span>'

            f'<span class="sc-q-vals">{prof_a["q_avg_for"][qi]:.1f} - {prof_a["q_avg_ag"][qi]:.1f}</span>'

            f'{pill_a}'

            f'</div>'

            f'</div>'

        )

    q_cards.append("</div></div>")

    st.markdown("".join(q_cards), unsafe_allow_html=True)



    # Roster & Key Players Compare

    st.markdown(

        '<div class="md-sec-card">'

        '<div class="md-sec-title"><span>📋 Confronto Roster & Giocatori da Marcare</span>'

        '<span style="font-size:11px;color:#94a3b8;font-weight:700;">Clicca su un giocatore per aprire la scheda</span></div>',

        unsafe_allow_html=True,

    )

    rc1, rc2 = st.columns(2)

    for col_box, prof in ((rc1, prof_h), (rc2, prof_a)):

        with col_box:

            sq = prof["team"]

            trs = []

            for idx_p, p in enumerate(prof["players"], start=1):

                j_disp = _format_jersey_display(p.get("num"), "—")

                p_href = f"?team={quote(sq, safe='')}&player={quote(p['name'], safe='')}"

                min_s = f'{p["min_avg"]:.1f}\'' if p["min_avg"] > 0 else "—"

                pm_s = _format_plus_minus(int(round(p["pm_avg"]))) if p["has_pm"] else "—"

                trs.append(

                    f"<tr>"

                    f'<td class="num-col">{j_disp}</td>'

                    f'<td class="name-col"><a class="tp-player-link" href="{p_href}" target="_self">{html_lib.escape(p["name"])}</a></td>'

                    f"<td>{p['pg']}</td>"

                    f"<td>{min_s}</td>"

                    f'<td class="pts-col">{p["ppg"]:.1f}</td>'

                    f"<td>{p['t3_r']}</td>"

                    f"<td>{pm_s}</td>"

                    f"</tr>"

                )

            if not trs:

                trs.append('<tr><td colspan="7" style="color:#64748b;padding:12px;">Nessun giocatore registrato.</td></tr>')



            st.markdown(

                f'<div class="tp-stats-card" style="margin-bottom:8px;">'

                f'<div class="tp-stats-head"><span>{html_lib.escape(sq)}</span><span>{len(prof["players"])} Giocatori</span></div>'

                f'<div class="tp-table-wrap">'

                f'<table class="tp-stats-table" style="min-width:440px;">'

                f"<thead><tr>"

                f"<th>#</th><th class='left-col'>Giocatore</th><th>PG</th><th>MIN/G</th><th class='hi-col'>PT/G</th><th>3P R</th><th>+/-</th>"

                f"</tr></thead>"

                f'<tbody>{"".join(trs)}</tbody>'

                f"</table></div></div>",

                unsafe_allow_html=True,

            )

    st.markdown("</div>", unsafe_allow_html=True)





def render_match_detail_page(match_id: str, games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:

    st.markdown(MATCH_DETAIL_CSS, unsafe_allow_html=True)

    sub = games_df[games_df["ID_Partita"] == match_id]

    if sub.empty:

        st.warning("Partita non trovata.")

        if st.button("← Torna alla dashboard"):

            st.query_params.clear()

            st.rerun()

        return



    g = sub.iloc[0]

    girone = str(g["Girone"])

    home_team = str(g["Casa"])

    away_team = str(g["Trasferta"])

    stato = str(g["Stato"]).strip()

    is_played = stato.lower() == "giocata"

    p_home = int(g["Punti_Casa"])

    p_away = int(g["Punti_Trasferta"])



    if st.button("← Torna alle Classifiche e Calendario"):

        st.query_params.clear()

        st.rerun()



    home_href = f"?team={quote(home_team, safe='')}"

    away_href = f"?team={quote(away_team, safe='')}"

    home_logo = logo_html_map.get(f"hero::{home_team}", "")

    away_logo = logo_html_map.get(f"hero::{away_team}", "")

    score_display = f"{p_home} - {p_away}" if is_played else "VS"

    status_display = "FINALE" if is_played else stato.upper()



    st.markdown(

        f'<div class="md-hero">'

        f'<div class="md-grid">'

        f'<a href="{home_href}" target="_self" style="text-decoration:none;">'

        f'<div class="md-team-block">{home_logo}<div class="md-team-name">{home_team}</div></div></a>'

        f'<div class="md-center">'

        f'<div class="md-date">{girone} • {g["Giornata"]}ª Giornata • {g["Data"]}</div>'

        f'<div class="md-score">{score_display}</div>'

        f'<div class="md-status">{status_display}</div>'

        f'</div>'

        f'<a href="{away_href}" target="_self" style="text-decoration:none;">'

        f'<div class="md-team-block">{away_logo}<div class="md-team-name">{away_team}</div></div></a>'

        f'</div></div>',

        unsafe_allow_html=True,

    )



    detail = _get_match_detail(match_id)



    tab_riepilogo, tab_scouting, tab_storico, tab_modifica = st.tabs(

        ["📊 Riepilogo Partita", "🔍 Scouting Pre-Gara", "📅 Storico Squadre", "✏️ Modifica Dati Partita (Staff)"]

    )



    with tab_riepilogo:

        qh = detail["quarters_home"]

        qa = detail["quarters_away"]

        ot_h = detail["ot_home"]

        ot_a = detail["ot_away"]



        if is_played and sum(qh) == 0 and sum(qa) == 0:

            q_cells_h = ["-", "-", "-", "-"]

            q_cells_a = ["-", "-", "-", "-"]

            ot_cell_h = "-"

            ot_cell_a = "-"

        else:

            q_cells_h = [_format_score_with_plus_minus(qh[i], qh[i] - qa[i]) for i in range(4)]

            q_cells_a = [_format_score_with_plus_minus(qa[i], qa[i] - qh[i]) for i in range(4)]

            ot_cell_h = _format_score_with_plus_minus(ot_h, ot_h - ot_a) if (ot_h or ot_a) else "-"

            ot_cell_a = _format_score_with_plus_minus(ot_a, ot_a - ot_h) if (ot_h or ot_a) else "-"



        tot_h_str = str(p_home) if is_played else "-"

        tot_a_str = str(p_away) if is_played else "-"



        st.markdown(

            f'<div class="md-sec-card">'

            f'<div class="md-sec-title"><span>Risultati per Quarto</span></div>'

            f'<div style="overflow-x:auto;">'

            f'<table class="md-res-table">'

            f'<thead><tr><th class="team-col">Squadra</th><th>Q1</th><th>Q2</th><th>Q3</th><th>Q4</th><th>OT</th><th>TOT</th></tr></thead>'

            f'<tbody>'

            f'<tr><td class="team-col">{home_team}</td><td>{q_cells_h[0]}</td><td>{q_cells_h[1]}</td><td>{q_cells_h[2]}</td><td>{q_cells_h[3]}</td><td>{ot_cell_h}</td><td class="tot-col">{tot_h_str}</td></tr>'

            f'<tr><td class="team-col">{away_team}</td><td>{q_cells_a[0]}</td><td>{q_cells_a[1]}</td><td>{q_cells_a[2]}</td><td>{q_cells_a[3]}</td><td>{ot_cell_a}</td><td class="tot-col">{tot_a_str}</td></tr>'

            f'</tbody></table></div></div>',

            unsafe_allow_html=True,

        )



        _render_lba_boxscore(

            home_team,

            detail["coach_home"],

            detail["home_players"],

            p_home,

            logo_html_map,

        )

        _render_lba_boxscore(

            away_team,

            detail["coach_away"],

            detail["away_players"],

            p_away,

            logo_html_map,

        )



        _render_formation_card(

            home_team,

            away_team,

            detail["home_players"],

            detail["away_players"],

            logo_html_map,

        )



    with tab_scouting:

        _render_scouting_tab(home_team, away_team, girone, games_df, logo_html_map)



    with tab_storico:

        h_col = _render_team_history_column(home_team, games_df, logo_html_map)

        a_col = _render_team_history_column(away_team, games_df, logo_html_map)

        st.markdown(f'<div class="hist-grid">{h_col}{a_col}</div>', unsafe_allow_html=True)



    with tab_modifica:

        if not st.session_state.get("staff_authenticated"):

            st.info("Per modificare tabellino, quarti o risultato accedi come Staff dalla barra laterale a sinistra.")

        else:

            st.markdown("#### 1. Risultato, Data, Allenatori e Parziali dei Quarti")

            with st.form(f"md_edit_header_{match_id}"):

                c1, c2, c3, c4 = st.columns([1.4, 1.0, 0.8, 0.8])

                with c1:

                    new_data = st.text_input("Data e Ora", value=str(g["Data"]))

                with c2:

                    stato_opts = ["Giocata", "Da giocare", "Rinviata"]

                    idx_s = stato_opts.index(stato) if stato in stato_opts else 1

                    new_stato = st.selectbox("Stato", stato_opts, index=idx_s)

                with c3:

                    new_ph = st.number_input(f"Punti {home_team}", min_value=0, max_value=200, value=p_home, step=1)

                with c4:

                    new_pa = st.number_input(f"Punti {away_team}", min_value=0, max_value=200, value=p_away, step=1)



                ca1, ca2 = st.columns(2)

                with ca1:

                    new_coach_h = st.text_input(f"Allenatore {home_team}", value=detail["coach_home"])

                with ca2:

                    new_coach_a = st.text_input(f"Allenatore {away_team}", value=detail["coach_away"])



                st.markdown("**Parziali per Quarto (punti segnati nel singolo periodo)**")

                qh_cols = st.columns(5)

                new_qh = []

                for idx_q in range(4):

                    with qh_cols[idx_q]:

                        new_qh.append(

                            int(

                                st.number_input(

                                    f"Casa Q{idx_q + 1}",

                                    min_value=0,

                                    max_value=80,

                                    value=int(detail["quarters_home"][idx_q]),

                                    step=1,

                                    key=f"qh_{match_id}_{idx_q}",

                                )

                            )

                        )

                with qh_cols[4]:

                    new_oth = int(

                        st.number_input(

                            "Casa OT",

                            min_value=0,

                            max_value=60,

                            value=int(detail["ot_home"]),

                            step=1,

                            key=f"oth_{match_id}",

                        )

                    )



                qa_cols = st.columns(5)

                new_qa = []

                for idx_q in range(4):

                    with qa_cols[idx_q]:

                        new_qa.append(

                            int(

                                st.number_input(

                                    f"Trasf Q{idx_q + 1}",

                                    min_value=0,

                                    max_value=80,

                                    value=int(detail["quarters_away"][idx_q]),

                                    step=1,

                                    key=f"qa_{match_id}_{idx_q}",

                                )

                            )

                        )

                with qa_cols[4]:

                    new_ota = int(

                        st.number_input(

                            "Trasf OT",

                            min_value=0,

                            max_value=60,

                            value=int(detail["ot_away"]),

                            step=1,

                            key=f"ota_{match_id}",

                        )

                    )



                save_hdr = st.form_submit_button("💾 Salva Risultato e Quarti", type="primary")

                if save_hdr:

                    ok1, msg1, new_ov = save_game_override_persistent(

                        match_id,

                        {

                            "Data": new_data.strip(),

                            "Stato": new_stato,

                            "Punti_Casa": int(new_ph),

                            "Punti_Trasferta": int(new_pa),

                        },

                    )

                    st.session_state["game_overrides"] = new_ov

                    updated_det = dict(detail)

                    updated_det["coach_home"] = new_coach_h.strip()

                    updated_det["coach_away"] = new_coach_a.strip()

                    updated_det["quarters_home"] = new_qh

                    updated_det["quarters_away"] = new_qa

                    updated_det["ot_home"] = new_oth

                    updated_det["ot_away"] = new_ota

                    ok2, msg2, new_store = save_match_detail_persistent(match_id, updated_det)

                    st.session_state["match_details_store"] = new_store

                    if ok1 and ok2:

                        st.success("Risultato e parziali salvati permanentemente!")

                    else:

                        st.warning(f"{msg1} {msg2}")

                    st.rerun()



            st.markdown("---")

            st.markdown("#### 2. Tabellini Individuali Giocatori")

            st.caption("Aggiungi o modifica righe direttamente nelle tabelle sottostanti e clicca Salva Tabellini.")



            cols_order = [

                "NUM", "Giocatore", "PUN", "MIN", "SF", "F_C", "F_S",

                "2PT_R", "2PT_T", "SC", "3PT_R", "3PT_T",

                "TL_R", "TL_T", "RIM_O", "RIM_D", "ST_D", "ST_S",

                "PAL_P", "PAL_R", "ASS", "EFF", "PM",

            ]



            def _to_editor_df(plist: list[dict]) -> pd.DataFrame:

                if not plist:

                    return pd.DataFrame(columns=cols_order)

                df_p = pd.DataFrame([_normalize_player_row(x) for x in plist])

                return df_p[cols_order]



            st.markdown(f"**Tabellino {home_team}**")

            ed_home = st.data_editor(

                _to_editor_df(detail["home_players"]),

                num_rows="dynamic",

                use_container_width=True,

                key=f"ed_home_{match_id}",

            )



            st.markdown(f"**Tabellino {away_team}**")

            ed_away = st.data_editor(

                _to_editor_df(detail["away_players"]),

                num_rows="dynamic",

                use_container_width=True,

                key=f"ed_away_{match_id}",

            )



            if st.button("💾 Salva Tabellini Giocatori", type="primary", key=f"save_box_{match_id}"):

                def _clean_records(df_ed: pd.DataFrame) -> list[dict]:

                    cleaned = []

                    for rec in df_ed.fillna(0).to_dict(orient="records"):

                        name = str(rec.get("Giocatore", "")).strip()

                        if not name or name == "0":

                            continue

                        cleaned.append(_normalize_player_row(rec))

                    return cleaned



                latest_det = _get_match_detail(match_id)

                latest_det["home_players"] = _clean_records(ed_home)

                latest_det["away_players"] = _clean_records(ed_away)

                ok_b, msg_b, new_store = save_match_detail_persistent(match_id, latest_det)

                st.session_state["match_details_store"] = new_store

                if ok_b:

                    st.success(msg_b)

                else:

                    st.warning(msg_b)

                st.rerun()





def _aggregate_team_player_stats(

    team_name: str,

    girone: str,

    games_df: pd.DataFrame,

) -> list[dict]:

    played = games_df[

        (games_df["Girone"] == girone)

        & ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))

        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

    ].sort_values(by=["Giornata", "ID_Partita"])



    agg: dict[str, dict] = {}

    for g in played.itertuples(index=False):

        gid = str(g.ID_Partita)

        is_home = str(g.Casa) == team_name

        det = _get_match_detail(gid)

        plist = det.get("home_players", []) if is_home else det.get("away_players", [])



        for p in plist:

            raw_nm = str(p.get("Giocatore", "")).strip()

            if not raw_nm:

                continue

            is_ne = bool(re.search(r"\(N\.?E\.?\)", raw_nm, flags=re.IGNORECASE))

            pts = int(p.get("PUN", 0) or 0)

            min_f = _parse_minutes_to_float(p.get("MIN", "0"))

            if is_ne and pts == 0 and min_f == 0:

                continue



            pk = _norm_player_key(raw_nm)

            disp = _clean_player_display(raw_nm)

            num_s = _extract_jersey_number(raw_nm, p.get("NUM"))



            rec = agg.setdefault(

                pk,

                {

                    "name": disp,

                    "player_key": pk,

                    "num": num_s,

                    "pg": 0,

                    "pts": 0,

                    "min_tot": 0.0,

                    "min_g": 0,

                    "t2_r": 0,

                    "t2_t": 0,

                    "t3_r": 0,

                    "t3_t": 0,

                    "tl_r": 0,

                    "tl_t": 0,

                    "rim_o": 0,

                    "rim_d": 0,

                    "ass": 0,

                    "pal_p": 0,

                    "pal_r": 0,

                    "f_c": 0,

                    "eff": 0,

                    "pm": 0,

                    "has_pm": False,

                    "games": [],

                },

            )

            if num_s and not rec["num"]:

                rec["num"] = num_s

            if len(disp) > len(rec["name"]):

                rec["name"] = disp



            rec["pg"] += 1

            rec["pts"] += pts

            if min_f > 0:

                rec["min_tot"] += min_f

                rec["min_g"] += 1

            rec["t2_r"] += int(p.get("2PT_R", 0) or 0)

            rec["t2_t"] += int(p.get("2PT_T", 0) or 0)

            rec["t3_r"] += int(p.get("3PT_R", 0) or 0)

            rec["t3_t"] += int(p.get("3PT_T", 0) or 0)

            rec["tl_r"] += int(p.get("TL_R", 0) or 0)

            rec["tl_t"] += int(p.get("TL_T", 0) or 0)

            rec["rim_o"] += int(p.get("RIM_O", 0) or 0)

            rec["rim_d"] += int(p.get("RIM_D", 0) or 0)

            rec["ass"] += int(p.get("ASS", 0) or 0)

            rec["pal_p"] += int(p.get("PAL_P", 0) or 0)

            rec["pal_r"] += int(p.get("PAL_R", 0) or 0)

            rec["f_c"] += int(p.get("F_C", 0) or 0)

            rec["eff"] += int(p.get("EFF", 0) or 0)

            pm_val = int(p.get("PM", 0) or 0)

            if pm_val != 0:

                rec["has_pm"] = True

            rec["pm"] += pm_val



            rec["games"].append(

                {

                    "game_id": gid,

                    "giornata": int(g.Giornata),

                    "data": str(g.Data),

                    "casa": str(g.Casa),

                    "trasferta": str(g.Trasferta),

                    "p_casa": int(g.Punti_Casa),

                    "p_trasf": int(g.Punti_Trasferta),

                    "pts": pts,

                    "min": str(p.get("MIN", "0")),

                    "t2_r": int(p.get("2PT_R", 0) or 0),

                    "t2_t": int(p.get("2PT_T", 0) or 0),

                    "t3_r": int(p.get("3PT_R", 0) or 0),

                    "t3_t": int(p.get("3PT_T", 0) or 0),

                    "tl_r": int(p.get("TL_R", 0) or 0),

                    "tl_t": int(p.get("TL_T", 0) or 0),

                    "rim_tot": int(p.get("RIM_O", 0) or 0) + int(p.get("RIM_D", 0) or 0),

                    "ass": int(p.get("ASS", 0) or 0),

                    "pm": pm_val,

                }

            )



    out = []

    for rec in agg.values():

        pg = rec["pg"]

        rec["ppg"] = round(rec["pts"] / pg, 1) if pg > 0 else 0.0

        rec["min_avg"] = round(rec["min_tot"] / rec["min_g"], 1) if rec["min_g"] > 0 else 0.0

        rec["rpg"] = round((rec["rim_o"] + rec["rim_d"]) / pg, 1) if pg > 0 else 0.0

        rec["apg"] = round(rec["ass"] / pg, 1) if pg > 0 else 0.0

        rec["pm_avg"] = round(rec["pm"] / pg, 1) if pg > 0 else 0.0

        out.append(rec)



    return sorted(out, key=lambda r: (_jersey_sort_key(r["num"]), -r["pts"], r["name"]))





def _render_player_detail_view(

    player_rec: dict,

    team_name: str,

    logo_html_map: dict[str, str],

) -> None:

    if st.button(f"← Torna al Roster di {team_name}"):

        st.query_params["team"] = team_name

        if "player" in st.query_params:

            del st.query_params["player"]

        st.rerun()



    src = logo_html_map.get(f"raw_src::{team_name}", "")

    img_tag = f'<img src="{src}" alt="" />' if src else "<span>🏀</span>"

    j_disp = _format_jersey_display(player_rec.get("num"), "")

    j_tag = f'<span class="pm-jersey-tag">{j_disp}</span>' if j_disp else ""



    st.markdown(

        f'<div class="pm-hero-card">'

        f'<div>'

        f'<div class="pm-name-title">{j_tag}{html_lib.escape(player_rec["name"])}</div>'

        f'<div class="pm-team-sub">{img_tag}<span>{html_lib.escape(team_name)}</span></div>'

        f'</div>'

        f'<div style="text-align:right;">'

        f'<div style="font-size:11px;color:#94a3b8;font-weight:800;text-transform:uppercase;">Gare Disputate</div>'

        f'<div style="font-size:24px;font-weight:900;color:#fbbf24;">{player_rec["pg"]}</div>'

        f'</div>'

        f'</div>',

        unsafe_allow_html=True,

    )



    min_s = f'{player_rec["min_avg"]:.1f}\'' if player_rec["min_avg"] > 0 else "—"

    pm_s = _format_plus_minus(int(round(player_rec["pm_avg"]))) if player_rec["has_pm"] else "—"



    st.markdown(

        f'<div class="pm-kpi-grid">'

        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Media Punti</div><div class="pm-kpi-val gold">{player_rec["ppg"]:.1f}</div></div>'

        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Punti Totali</div><div class="pm-kpi-val">{player_rec["pts"]}</div></div>'

        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Minuti / Gara</div><div class="pm-kpi-val">{min_s}</div></div>'

        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">+/- Medio</div><div class="pm-kpi-val">{pm_s}</div></div>'

        f'</div>',

        unsafe_allow_html=True,

    )



    extra_parts = [

        f"Tiri 2P: {player_rec['t2_r']}/{player_rec['t2_t']} ({_pct_str(player_rec['t2_r'], player_rec['t2_t'])})"

        if player_rec["t2_t"] > 0

        else f"Tiri 2P realizzati: {player_rec['t2_r']}",

        f"Tiri 3P: {player_rec['t3_r']}/{player_rec['t3_t']} ({_pct_str(player_rec['t3_r'], player_rec['t3_t'])})"

        if player_rec["t3_t"] > 0

        else f"Tiri 3P realizzati: {player_rec['t3_r']}",

        f"Tiri Liberi: {player_rec['tl_r']}/{player_rec['tl_t']} ({_pct_str(player_rec['tl_r'], player_rec['tl_t'])})"

        if player_rec["tl_t"] > 0

        else f"Tiri Liberi realizzati: {player_rec['tl_r']}",

        f"Rimbalzi/G: {player_rec['rpg']:.1f}",

        f"Assist/G: {player_rec['apg']:.1f}",

    ]

    st.markdown(f'<div class="pm-extra-bar">{" • ".join(extra_parts)}</div>', unsafe_allow_html=True)

    st.markdown('<div class="pm-hist-section-title">📅 Storico Partite Giocate</div>', unsafe_allow_html=True)



    for gm in sorted(player_rec["games"], key=lambda x: -x["giornata"]):

        gid = quote(str(gm["game_id"]), safe="")

        chips = [f'<span class="pm-stat-chip pts">{gm["pts"]} PT</span>']

        if str(gm["min"]).strip() not in ("", "0", "00:00"):

            chips.append(f'<span class="pm-stat-chip">MIN {html_lib.escape(str(gm["min"]))}</span>')

        if gm["t2_r"] or gm["t2_t"]:

            chips.append(f'<span class="pm-stat-chip">2P {gm["t2_r"]}/{gm["t2_t"]}</span>' if gm["t2_t"] else f'<span class="pm-stat-chip">2P {gm["t2_r"]}</span>')

        if gm["t3_r"] or gm["t3_t"]:

            chips.append(f'<span class="pm-stat-chip">3P {gm["t3_r"]}/{gm["t3_t"]}</span>' if gm["t3_t"] else f'<span class="pm-stat-chip">3P {gm["t3_r"]}</span>')

        if gm["tl_r"] or gm["tl_t"]:

            chips.append(f'<span class="pm-stat-chip">TL {gm["tl_r"]}/{gm["tl_t"]}</span>' if gm["tl_t"] else f'<span class="pm-stat-chip">TL {gm["tl_r"]}</span>')

        if gm["rim_tot"]:

            chips.append(f'<span class="pm-stat-chip">RIM {gm["rim_tot"]}</span>')

        if gm["ass"]:

            chips.append(f'<span class="pm-stat-chip">ASS {gm["ass"]}</span>')

        if gm["pm"] != 0:

            chips.append(f'<span class="pm-stat-chip">+/- {_format_plus_minus(gm["pm"])}</span>')



        st.markdown(

            f'<div class="pm-game-card">'

            f'<a href="?match={gid}" target="_self" style="text-decoration:none;color:inherit;">'

            f'<div class="pm-game-row">'

            f'<div style="font-size:11px;font-weight:800;color:#fbbf24;">{gm["giornata"]}ª Giornata<div style="color:#94a3b8;font-size:10px;">{html_lib.escape(gm["data"])}</div></div>'

            f'<div style="text-align:right;font-weight:800;color:#f8fafc;font-size:12px;">{html_lib.escape(gm["casa"])}</div>'

            f'<div style="text-align:center;font-weight:900;color:#fbbf24;font-size:15px;">{gm["p_casa"]} - {gm["p_trasf"]}</div>'

            f'<div style="text-align:left;font-weight:800;color:#f8fafc;font-size:12px;">{html_lib.escape(gm["trasferta"])}</div>'

            f'</div>'

            f'</a>'

            f'<div class="pm-game-footer">'

            f'<div class="pm-stat-pills">{"".join(chips)}</div>'

            f'<a href="?match={gid}" target="_self" style="color:#fbbf24;font-weight:800;text-decoration:none;font-size:11px;">Tabellino gara →</a>'

            f'</div>'

            f'</div>',

            unsafe_allow_html=True,

        )





def render_team_detail_page(

    team_name: str,

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

    player_param: str = "",

) -> None:

    st.markdown(MATCH_DETAIL_CSS + CALENDAR_CSS + TEAM_PAGE_CSS, unsafe_allow_html=True)

    girone = _find_team_girone(team_name)

    if not girone:

        st.warning("Squadra non trovata.")

        if st.button("← Torna alla dashboard"):

            st.query_params.clear()

            st.rerun()

        return



    if st.button("← Torna alle Classifiche e Calendario"):

        st.query_params.clear()

        st.rerun()



    standings = compute_standings(girone, games_df)

    pos = next((i for i, r in enumerate(standings, start=1) if r["squadra"] == team_name), 0)

    row_st = next((r for r in standings if r["squadra"] == team_name), None)



    hero_logo = logo_html_map.get(f"hero::{team_name}", "")

    pal = _get_team_palette(team_name)

    st.markdown(

        f'<div class="team-hero">{hero_logo}'

        f'<div><div class="team-hero-title">{team_name}</div>'

        f'<div class="team-hero-sub">{girone} • {pos}° in Classifica • Colori sociali: {pal["label"]}</div></div></div>',

        unsafe_allow_html=True,

    )



    if row_st:

        diff_s = f"+{row_st['diff']}" if row_st["diff"] > 0 else str(row_st["diff"])

        st.markdown(

            f'<div class="kpi-grid">'

            f'<div class="kpi-card"><div class="kpi-label">Punti</div><div class="kpi-val">{row_st["pts"]}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Gare</div><div class="kpi-val">{row_st["p"]}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Vinte</div><div class="kpi-val">{row_st["w"]}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Perse</div><div class="kpi-val">{row_st["l"]}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">PF / Gara</div><div class="kpi-val">{row_st["pf_g"]:.1f}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">PS / Gara</div><div class="kpi-val">{row_st["ps_g"]:.1f}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Diff. Punti</div><div class="kpi-val">{diff_s}</div></div>'

            f'</div>',

            unsafe_allow_html=True,

        )



    agg_players = _aggregate_team_player_stats(team_name, girone, games_df)

    if player_param.strip():

        target_pk = _norm_player_key(player_param)

        matched_p = next(

            (

                p

                for p in agg_players

                if p["player_key"] == target_pk or p["name"].lower() == player_param.strip().lower()

            ),

            None,

        )

        if matched_p:

            _render_player_detail_view(matched_p, team_name, logo_html_map)

            return



    tab_roster, tab_cal_sq = st.tabs(["📊 Roster & Statistiche Stagionali", "📅 Calendario & Risultati Squadra"])



    with tab_roster:

        if not agg_players:

            st.info("Nessun tabellino individuale disponibile per i giocatori di questa squadra.")

        else:

            trs = []

            for p in agg_players:

                j_disp = _format_jersey_display(p.get("num"), "—")

                p_href = f"?team={quote(team_name, safe='')}&player={quote(p['name'], safe='')}"

                min_s = f'{p["min_avg"]:.1f}\'' if p["min_avg"] > 0 else "—"

                t2_s = f'{p["t2_r"]}/{p["t2_t"]}' if p["t2_t"] > 0 else str(p["t2_r"])

                t3_s = f'{p["t3_r"]}/{p["t3_t"]}' if p["t3_t"] > 0 else str(p["t3_r"])

                tl_s = f'{p["tl_r"]}/{p["tl_t"]}' if p["tl_t"] > 0 else str(p["tl_r"])

                pm_s = _format_plus_minus(int(round(p["pm_avg"]))) if p["has_pm"] else "—"

                trs.append(

                    f"<tr>"

                    f'<td class="num-col">{j_disp}</td>'

                    f'<td class="name-col"><a class="tp-player-link" href="{p_href}" target="_self">{html_lib.escape(p["name"])}</a></td>'

                    f"<td>{p['pg']}</td>"

                    f"<td>{min_s}</td>"

                    f'<td class="pts-col">{p["pts"]}</td>'

                    f'<td class="pts-col">{p["ppg"]:.1f}</td>'

                    f"<td>{t2_s}</td>"

                    f"<td>{t3_s}</td>"

                    f"<td>{tl_s}</td>"

                    f"<td>{p['rpg']:.1f}</td>"

                    f"<td>{p['apg']:.1f}</td>"

                    f"<td>{pm_s}</td>"

                    f"</tr>"

                )

            st.markdown(

                f'<div class="tp-stats-card">'

                f'<div class="tp-stats-head"><span>Giocatori a Referto ({len(agg_players)})</span><span>Clicca su un giocatore per lo storico gare</span></div>'

                f'<div class="tp-table-wrap">'

                f'<table class="tp-stats-table">'

                f"<thead><tr>"

                f"<th>#</th><th class='left-col'>Giocatore</th><th>PG</th><th>MIN/G</th>"

                f"<th class='hi-col'>PTS</th><th class='hi-col'>PT/G</th>"

                f"<th>2P</th><th>3P</th><th>TL</th><th>RIM/G</th><th>ASS/G</th><th>+/-</th>"

                f"</tr></thead>"

                f'<tbody>{"".join(trs)}</tbody>'

                f"</table></div></div>",

                unsafe_allow_html=True,

            )



    with tab_cal_sq:

        t_games = games_df[

            (games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name)

        ].sort_values(by=["Giornata", "ID_Partita"])

        render_calendar_cards(t_games, logo_html_map)





# ==========================================

# CALENDARIO E GRIGLIA SQUADRE

# ==========================================





def _split_date_time(raw_dt: str) -> tuple[str, str]:

    tokens = str(raw_dt).strip().split()

    if len(tokens) >= 3:

        return f"{tokens[0]} {tokens[1]}", tokens[2]

    if len(tokens) == 2:

        return tokens[0], tokens[1]

    return raw_dt, ""





def _build_calendar_rows_html(df_slice: pd.DataFrame, logo_html_map: dict[str, str]) -> str:

    rows: list[str] = [

        '<div class="cal-board">'

        '<div class="cal-board-head">'

        '<div class="c-left">Giornata &amp; Data</div>'

        '<div class="c-right">Squadra Casa</div>'

        '<div class="c-center">Risultato</div>'

        '<div class="c-left">Squadra Trasferta</div>'

        '</div>'

    ]

    for g in df_slice.itertuples(index=False):

        stato = str(g.Stato).strip()

        is_played = stato.lower() == "giocata"

        p_home = int(g.Punti_Casa)

        p_away = int(g.Punti_Trasferta)

        home_win = is_played and p_home > p_away

        away_win = is_played and p_away > p_home



        h_name_cls = "win" if home_win else ""

        a_name_cls = "win" if away_win else ""



        h_src = logo_html_map.get(f"raw_src::{g.Casa}", "")

        a_src = logo_html_map.get(f"raw_src::{g.Trasferta}", "")

        h_logo = f'<img class="cal-side-logo" src="{h_src}" alt="" loading="lazy" />' if h_src else '<div class="cal-side-logo">🏀</div>'

        a_logo = f'<img class="cal-side-logo" src="{a_src}" alt="" loading="lazy" />' if a_src else '<div class="cal-side-logo">🏀</div>'



        date_str, time_str = _split_date_time(str(g.Data))

        when_label = f"{date_str} • {time_str}" if time_str else date_str



        if is_played:

            h_pts_cls = "cal-pts-win" if home_win else "cal-pts-lose"

            a_pts_cls = "cal-pts-win" if away_win else "cal-pts-lose"

            score_line = f'<span class="{h_pts_cls}">{p_home}</span> <span style="color:#64748b;">-</span> <span class="{a_pts_cls}">{p_away}</span>'

            state_cls = "done"

            state_txt = "FINALE"

        else:

            score_line = '<span class="cal-pts-vs">VS</span>'

            state_cls = "todo"

            state_txt = stato.upper()



        gid = quote(str(g.ID_Partita), safe="")

        rows.append(

            f'<a class="cal-row-link" href="?match={gid}" target="_self">'

            f'<div class="cal-row-card">'

            f'<div class="cal-round-col">'

            f'<div class="cal-round-league">DR2 • {g.Girone}</div>'

            f'<div class="cal-round-num">{g.Giornata}ª Giornata</div>'

            f'<div class="cal-round-date">{when_label}</div>'

            f'</div>'

            f'<div class="cal-side-home">'

            f'<span class="cal-side-name {h_name_cls}">{g.Casa}</span>'

            f'{h_logo}'

            f'</div>'

            f'<div class="cal-score-box">'

            f'<div class="cal-score-line">{score_line}</div>'

            f'<div class="cal-state-sub {state_cls}">{state_txt}</div>'

            f'</div>'

            f'<div class="cal-side-away">'

            f'{a_logo}'

            f'<span class="cal-side-name {a_name_cls}">{g.Trasferta}</span>'

            f'</div>'

            f'</div>'

            f'</a>'

        )

    rows.append("</div>")

    return "".join(rows)





def render_calendar_cards(df_cal: pd.DataFrame, logo_html_map: dict[str, str]) -> None:

    if df_cal.empty:

        st.info("Nessuna partita corrispondente ai filtri selezionati.")

        return



    andata_df = df_cal[df_cal["Giornata"] <= 11].sort_values(by=["Giornata", "ID_Partita"])

    ritorno_df = df_cal[df_cal["Giornata"] >= 12].sort_values(by=["Giornata", "ID_Partita"])



    if not andata_df.empty and not ritorno_df.empty:

        st.markdown('<div class="cal-phase-hdr">📅 Fase Andata (1ª – 11ª Giornata)</div>', unsafe_allow_html=True)

        st.markdown(_build_calendar_rows_html(andata_df, logo_html_map), unsafe_allow_html=True)

        st.markdown('<div class="cal-phase-hdr">🔄 Fase Ritorno (12ª – 22ª Giornata)</div>', unsafe_allow_html=True)

        st.markdown(_build_calendar_rows_html(ritorno_df, logo_html_map), unsafe_allow_html=True)

    else:

        st.markdown(_build_calendar_rows_html(df_cal.sort_values(by=["Giornata", "ID_Partita"]), logo_html_map), unsafe_allow_html=True)





def render_teams_cards_grid(girone: str, games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:

    st.markdown(TEAMS_GRID_CSS, unsafe_allow_html=True)

    standings = compute_standings(girone, games_df)



    def _build_tile(pos: int, r: dict) -> str:

        sq = r["squadra"]

        href = f"?team={quote(sq, safe='')}"

        src = logo_html_map.get(f"raw_src::{sq}", "")

        logo_inner = f'<img src="{src}" alt="{sq}" loading="lazy" />' if src else '<span style="font-size:44px;">🏀</span>'

        watermark = f'<img class="ts-watermark" src="{src}" alt="" />' if src else ""



        diff_v = int(r["diff"])

        diff_cls = "ts-diff-pos" if diff_v > 0 else ("ts-diff-neg" if diff_v < 0 else "ts-diff-zero")

        diff_str = f"+{diff_v}" if diff_v > 0 else str(diff_v)



        recent = r["streak_events"][-5:]

        if recent:

            pills = "".join(

                f'<span class="{"ts-mini-w" if ev["res"] == "W" else "ts-mini-l"}">{ev["res"]}</span>'

                for ev in recent

            )

        else:

            pills = '<span class="ts-mini-none">Nessuna gara</span>'



        return (

            f'<a class="team-tile-link" href="{href}" target="_self">'

            f'<div class="team-square-card">'

            f'{watermark}'

            f'<div class="ts-top-row">'

            f'<span class="ts-pos-pill">{pos}° Posto</span>'

            f'<span class="ts-pts-pill">{r["pts"]} PT</span>'

            f'</div>'

            f'<div class="ts-logo-stage">'

            f'<div class="ts-logo-box">{logo_inner}</div>'

            f'</div>'

            f'<div class="ts-bottom-panel">'

            f'<div class="ts-metrics-row">'

            f'<span><span class="ts-rec-w">{r["w"]}V</span> - <span class="ts-rec-l">{r["l"]}P</span></span>'

            f'<span class="{diff_cls}">Diff {diff_str}</span>'

            f'</div>'

            f'<div class="ts-streak-pills">{pills}</div>'

            f'</div>'

            f'</div>'

            f'<div class="ts-caption-below">{sq}</div>'

            f'</a>'

        )



    rows_chunks = [standings[0:4], standings[4:8], standings[8:11]]

    html_parts: list[str] = []

    pos_counter = 1

    for grp in rows_chunks:

        if not grp:

            continue

        grid_cls = "teams-row-4" if len(grp) == 4 else "teams-row-3"

        html_parts.append(f'<div class="{grid_cls}">')

        for r in grp:

            html_parts.append(_build_tile(pos_counter, r))

            pos_counter += 1

        html_parts.append("</div>")



    st.markdown("".join(html_parts), unsafe_allow_html=True)





# ==========================================

# APPLICAZIONE PRINCIPALE

# ==========================================





def main() -> None:

    st.markdown(GLOBAL_UI_CSS, unsafe_allow_html=True)



    if "staff_authenticated" not in st.session_state:

        st.session_state["staff_authenticated"] = False

    if "match_details_store" not in st.session_state:

        st.session_state["match_details_store"] = load_match_details_store()

    if "standings_order_store" not in st.session_state:

        st.session_state["standings_order_store"] = load_standings_order_store()



    games_df = load_full_games_df()

    logo_html_map = build_team_logo_html_map(GITHUB_RAW_BASE)



    with st.sidebar:

        st.markdown("### 🏀 DR2 Puglia 2026/27")

        st.caption(f"Focus: **{OUR_TEAM}**")

        st.markdown("---")

        st.markdown("#### 🔒 Area Staff")

        if not st.session_state["staff_authenticated"]:

            pwd = st.text_input("Password Staff", type="password", key="staff_pwd_input")

            if st.button("Accedi", use_container_width=True):

                if pwd == STAFF_PASSWORD:

                    st.session_state["staff_authenticated"] = True

                    st.rerun()

                else:

                    st.error("Password non corretta.")

        else:

            st.success("Modalità Staff attiva")

            if st.button("Esci", use_container_width=True):

                st.session_state["staff_authenticated"] = False

                st.rerun()



    st.markdown(

        '<div class="topbar-card">'

        '<div class="topbar-title">🏀 Campionato DR2 Puglia 2026/2027 — Classifiche &amp; Calendario</div>'

        '<div class="topbar-sub">Gironi A, B e C • Classifica Avulsa 3ª Posto • Tabellini Ufficiali &amp; Scouting</div>'

        '</div>',

        unsafe_allow_html=True,

    )



    qp = st.query_params

    match_param = str(qp.get("match", "")).strip()

    team_param = str(qp.get("team", "")).strip()

    player_param = str(qp.get("player", "")).strip()



    if match_param:

        render_match_detail_page(match_param, games_df, logo_html_map)

        return



    if team_param:

        render_team_detail_page(team_param, games_df, logo_html_map, player_param=player_param)

        return



    st.markdown(STANDINGS_CSS + CALENDAR_CSS, unsafe_allow_html=True)



    tab_a, tab_b, tab_c, tab_3rd, tab_cal, tab_sq = st.tabs(

        [

            "🏆 Girone A",

            "🏆 Girone B",

            "🏆 Girone C",

            "⚖️ Classifica 3ª Posto",

            "📅 Calendario",

            "🛡️ Squadre",

        ]

    )



    with tab_a:

        sub_cl_a, sub_sc_a = st.tabs(["📊 Classifica Squadre", "🏀 Classifica Marcatori"])

        with sub_cl_a:

            render_standings_board(

                "Girone A",

                compute_standings("Girone A", games_df),

                logo_html_map,

                games_df=games_df,

            )

        with sub_sc_a:

            render_scorers_board("Girone A", games_df, logo_html_map)



    with tab_b:

        sub_cl_b, sub_sc_b = st.tabs(["📊 Classifica Squadre", "🏀 Classifica Marcatori"])

        with sub_cl_b:

            render_standings_board(

                "Girone B",

                compute_standings("Girone B", games_df),

                logo_html_map,

                games_df=games_df,

            )

        with sub_sc_b:

            render_scorers_board("Girone B", games_df, logo_html_map)



    with tab_c:

        sub_cl_c, sub_sc_c = st.tabs(["📊 Classifica Squadre", "🏀 Classifica Marcatori"])

        with sub_cl_c:

            render_standings_board(

                "Girone C",

                compute_standings("Girone C", games_df),

                logo_html_map,

                games_df=games_df,

            )

        with sub_sc_c:

            render_scorers_board("Girone C", games_df, logo_html_map)



    with tab_3rd:

        st.markdown("#### Confronto Miglior 3ª Classificata (Accesso ai Playoff)")

        st.caption("La 1ª classificata di questa graduatoria accede direttamente ai Playoff; le altre due disputano i Playout.")

        render_thirds_board(compute_thirds_standings(games_df), logo_html_map)



    with tab_cal:

        all_gironi = ["Girone A", "Girone B", "Girone C"]

        all_giornate = sorted(games_df["Giornata"].unique().tolist())



        f1, f2, f3, f4 = st.columns([1.1, 1.3, 1.0, 1.0])

        with f1:

            sel_gironi = st.multiselect("Girone", all_gironi, default=["Girone A"], key="cal_gironi")

        active_gironi = sel_gironi if sel_gironi else all_gironi

        teams_pool = sorted(

            {

                t["squadra"]

                for g in active_gironi

                for t in GIRONI_TEAMS.get(g, [])

            }

        )

        with f2:

            sel_teams = st.multiselect("Squadra", teams_pool, default=[], key="cal_teams")

        with f3:

            sel_giornate = st.multiselect("Giornata", all_giornate, default=[], key="cal_giornate")

        with f4:

            sel_stati = st.multiselect("Stato", ["Giocata", "Da giocare", "Rinviata"], default=[], key="cal_stati")



        df_f = games_df[games_df["Girone"].isin(active_gironi)].copy()

        if sel_teams:

            df_f = df_f[df_f["Casa"].isin(sel_teams) | df_f["Trasferta"].isin(sel_teams)]

        if sel_giornate:

            df_f = df_f[df_f["Giornata"].isin(sel_giornate)]

        if sel_stati:

            df_f = df_f[df_f["Stato"].isin(sel_stati)]



        st.markdown(

            f'<div class="cal-filter-banner">'

            f'<div><div class="cal-filter-title">📅 Calendario Ufficiale DR2 Puglia</div>'

            f'<div class="cal-filter-sub">Clicca su qualsiasi incontro per aprire tabellino, quarti e scouting pre-gara</div></div>'

            f'<div class="cal-filter-pills"><div class="cal-pill">Gare visualizzate: <span>{len(df_f)}</span></div></div>'

            f'</div>',

            unsafe_allow_html=True,

        )

        render_calendar_cards(df_f, logo_html_map)



    with tab_sq:

        sq_girone = st.selectbox("Seleziona Girone", ["Girone A", "Girone B", "Girone C"], key="sq_girone_sel")

        render_teams_cards_grid(sq_girone, games_df, logo_html_map)





if __name__ == "__main__":

    main()

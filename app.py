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



DATA_VERSION = "2026-11-28-v26-standings-drag-drop"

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





def load_standings_custom_order() -> dict[str, list[str]]:

    """Carica l'eventuale ordine personalizzato della classifica per ciascun girone."""

    cfg = _get_github_config()

    if cfg["token"]:

        try:

            data, _ = _github_get_json_file(cfg, STANDINGS_ORDER_PATH)

            if isinstance(data, dict):

                clean = {

                    str(k): [str(x) for x in v]

                    for k, v in data.items()

                    if isinstance(v, list)

                }

                LOCAL_STANDINGS_ORDER_FILE.write_text(

                    json.dumps(clean, indent=2, ensure_ascii=False) + "\n",

                    encoding="utf-8",

                )

                return clean

        except Exception:

            pass



    if LOCAL_STANDINGS_ORDER_FILE.is_file():

        try:

            data = json.loads(LOCAL_STANDINGS_ORDER_FILE.read_text(encoding="utf-8"))

            if isinstance(data, dict):

                return {

                    str(k): [str(x) for x in v]

                    for k, v in data.items()

                    if isinstance(v, list)

                }

        except Exception:

            return {}

    return {}





def save_standings_custom_order_persistent(

    girone: str, ordered_teams: list[str] | None

) -> tuple[bool, str, dict[str, list[str]]]:

    """Salva (o resetta se ordered_teams è None) l'ordine manuale della classifica su GitHub e localmente."""

    cfg = _get_github_config()

    store = st.session_state.get("standings_custom_order")

    if not isinstance(store, dict):

        store = load_standings_custom_order()

    store = dict(store)



    if ordered_teams is None:

        store.pop(girone, None)

        commit_msg = f"Ripristina ordine automatico classifica {girone}"

    else:

        store[girone] = [str(x) for x in ordered_teams]

        commit_msg = f"Aggiorna ordine manuale classifica {girone}"



    LOCAL_STANDINGS_ORDER_FILE.write_text(

        json.dumps(store, indent=2, ensure_ascii=False) + "\n",

        encoding="utf-8",

    )

    ok, msg = _github_put_json_file(cfg, STANDINGS_ORDER_PATH, store, commit_msg)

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

.manual-order-pill {

    display: inline-block;

    background: rgba(245, 158, 11, 0.18);

    border: 1px solid rgba(251, 191, 36, 0.55);

    color: #fbbf24;

    font-size: 11px;

    font-weight: 800;

    padding: 3px 10px;

    border-radius: 999px;

    margin-left: 8px;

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





def _apply_custom_standings_order(girone: str, rows: list[dict]) -> list[dict]:

    """Applica l'eventuale ordinamento manuale salvato per il girone mantenendo intatti tutti i dati."""

    custom_store = st.session_state.get("standings_custom_order")

    if not isinstance(custom_store, dict):

        return rows

    custom_list = custom_store.get(girone)

    if not isinstance(custom_list, list) or not custom_list:

        return rows



    by_team = {r["squadra"]: r for r in rows}

    ordered: list[dict] = []

    seen: set[str] = set()

    for sq in custom_list:

        if sq in by_team and sq not in seen:

            ordered.append(by_team[sq])

            seen.add(sq)

    for r in rows:

        if r["squadra"] not in seen:

            ordered.append(r)

    return ordered





def compute_standings(girone: str, games_df: pd.DataFrame, apply_custom_order: bool = True) -> list[dict]:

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



    if apply_custom_order:

        return _apply_custom_standings_order(girone, ordered_rows)

    return ordered_rows





def compute_thirds_standings(games_df: pd.DataFrame) -> list[dict]:

    thirds = []

    for g_name in ("Girone A", "Girone B", "Girone C"):

        board = compute_standings(g_name, games_df, apply_custom_order=True)

        if len(board) >= 3:

            thirds.append(board[2])

    return sorted(thirds, key=lambda r: (-r["pts"], -r["diff"], r["squadra"]))





def _render_drag_drop_standings_editor(

    girone: str,

    rows: list[dict],

    logo_html_map: dict[str, str],

) -> None:

    """Pannello interattivo con Drag & Drop HTML5 + ponte Streamlit per riordinare la classifica."""

    with st.container(border=True):

        st.markdown(f"#### 🔀 Riordina Manualmente la Classifica — {girone}")

        st.caption(

            "Trascina e rilascia (Drag & Drop) le righe delle squadre per correggere l'ordine di classifica "

            "(es. scontri diretti particolari o classifiche avulse). Clicca poi su «Salva Nuovo Ordine»."

        )



        # Componente HTML5 Drag & Drop che aggiorna un campo nascosto o ritorna l'elenco via Streamlit Component

        items_payload = []

        for idx, r in enumerate(rows, start=1):

            sq = str(r["squadra"])

            items_payload.append(

                {

                    "squadra": sq,

                    "pts": int(r["pts"]),

                    "w": int(r["w"]),

                    "l": int(r["l"]),

                    "diff": int(r["diff"]),

                    "logo": logo_html_map.get(f"raw_src::{sq}", ""),

                }

            )



        items_json = json.dumps(items_payload, ensure_ascii=False)

        widget_height = max(440, len(items_payload) * 48 + 44)



        dnd_html = f"""

        <!DOCTYPE html>

        <html>

        <head>

        <meta charset="utf-8" />

        <style>

            * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }}

            body {{ background: transparent; color: #f8fafc; padding: 4px; }}

            .dnd-list {{

                display: flex;

                flex-direction: column;

                gap: 6px;

                user-select: none;

            }}

            .dnd-item {{

                display: grid;

                grid-template-columns: 32px 38px 34px 1fr auto;

                gap: 10px;

                align-items: center;

                background: #0f1d33;

                border: 1px solid rgba(148, 163, 184, 0.28);

                border-radius: 10px;

                padding: 7px 12px;

                cursor: grab;

                transition: transform 0.12s ease, border-color 0.12s ease, background 0.12s ease, box-shadow 0.12s ease;

            }}

            .dnd-item:hover {{

                background: #172b4a;

                border-color: rgba(251, 191, 36, 0.6);

            }}

            .dnd-item.dragging {{

                opacity: 0.48;

                border: 1.5px dashed #fbbf24;

                cursor: grabbing;

            }}

            .dnd-item.drag-over {{

                border-top: 3px solid #fbbf24;

                transform: translateY(1px);

            }}

            .dnd-grip {{

                color: #94a3b8;

                font-size: 16px;

                font-weight: 900;

                text-align: center;

                letter-spacing: -1px;

            }}

            .dnd-pos {{

                font-size: 15px;

                font-weight: 900;

                color: #fbbf24;

                text-align: center;

            }}

            .dnd-logo {{

                width: 28px;

                height: 28px;

                object-fit: contain;

                background: #ffffff;

                border-radius: 6px;

                padding: 2px;

            }}

            .dnd-name {{

                font-size: 13px;

                font-weight: 800;

                color: #ffffff;

                text-transform: uppercase;

                overflow: hidden;

                text-overflow: ellipsis;

                white-space: nowrap;

            }}

            .dnd-meta {{

                font-size: 11.5px;

                font-weight: 800;

                color: #93c5fd;

                white-space: nowrap;

            }}

            .dnd-meta span {{

                color: #fbbf24;

                font-weight: 900;

                margin-left: 6px;

            }}

        </style>

        </head>

        <body>

            <div id="dnd-container" class="dnd-list"></div>

            <script>

                const initialItems = {items_json};

                const container = document.getElementById("dnd-container");

                let dragSrcEl = null;



                function sendOrderToStreamlit() {{

                    const ordered = Array.from(container.querySelectorAll(".dnd-item")).map(el => el.dataset.team);

                    window.parent.postMessage({{

                        isStreamlitMessage: true,

                        type: "streamlit:setComponentValue",

                        value: ordered

                    }}, "*");

                }}



                function refreshPositions() {{

                    Array.from(container.querySelectorAll(".dnd-item")).forEach((el, idx) => {{

                        el.querySelector(".dnd-pos").textContent = (idx + 1) + "°";

                    }});

                }}



                function renderList(items) {{

                    container.innerHTML = "";

                    items.forEach((it, idx) => {{

                        const row = document.createElement("div");

                        row.className = "dnd-item";

                        row.draggable = true;

                        row.dataset.team = it.squadra;



                        const diffStr = it.diff > 0 ? "+" + it.diff : String(it.diff);

                        const logoHtml = it.logo

                            ? `<img class="dnd-logo" src="${{it.logo}}" alt="" />`

                            : `<div class="dnd-logo" style="display:flex;align-items:center;justify-content:center;font-size:15px;">🏀</div>`;



                        row.innerHTML = `

                            <div class="dnd-grip" title="Trascina per spostare">⋮⋮</div>

                            <div class="dnd-pos">${{idx + 1}}°</div>

                            ${{logoHtml}}

                            <div class="dnd-name">${{it.squadra}}</div>

                            <div class="dnd-meta">${{it.w}}V-${{it.l}}P • Diff ${{diffStr}} <span>${{it.pts}} PT</span></div>

                        `;



                        row.addEventListener("dragstart", (e) => {{

                            dragSrcEl = row;

                            row.classList.add("dragging");

                            e.dataTransfer.effectAllowed = "move";

                            e.dataTransfer.setData("text/plain", it.squadra);

                        }});



                        row.addEventListener("dragover", (e) => {{

                            e.preventDefault();

                            e.dataTransfer.dropEffect = "move";

                            if (row !== dragSrcEl) {{

                                row.classList.add("drag-over");

                            }}

                        }});



                        row.addEventListener("dragleave", () => {{

                            row.classList.remove("drag-over");

                        }});



                        row.addEventListener("drop", (e) => {{

                            e.preventDefault();

                            row.classList.remove("drag-over");

                            if (dragSrcEl && dragSrcEl !== row) {{

                                const all = Array.from(container.children);

                                const srcIdx = all.indexOf(dragSrcEl);

                                const tgtIdx = all.indexOf(row);

                                if (srcIdx < tgtIdx) {{

                                    container.insertBefore(dragSrcEl, row.nextSibling);

                                }} else {{

                                    container.insertBefore(dragSrcEl, row);

                                }}

                                refreshPositions();

                                sendOrderToStreamlit();

                            }}

                        }});



                        row.addEventListener("dragend", () => {{

                            row.classList.remove("dragging");

                            Array.from(container.querySelectorAll(".dnd-item")).forEach(el => el.classList.remove("drag-over"));

                        }});



                        container.appendChild(row);

                    }});

                }}



                renderList(initialItems);

                window.parent.postMessage({{

                    isStreamlitMessage: true,

                    type: "streamlit:setFrameHeight",

                    height: {widget_height}

                }}, "*");

            </script>

        </body>

        </html>

        """



        dragged_order = components.html(dnd_html, height=widget_height, scrolling=False)

        draft_key = f"standings_dnd_draft_{girone}"

        if isinstance(dragged_order, list) and len(dragged_order) == len(rows):

            st.session_state[draft_key] = [str(x) for x in dragged_order]

        elif draft_key not in st.session_state:

            st.session_state[draft_key] = [str(r["squadra"]) for r in rows]



        act1, act2, act3 = st.columns([1.3, 1.5, 1.0])

        with act1:

            if st.button("💾 Salva Nuovo Ordine", key=f"save_dnd_{girone}", type="primary", use_container_width=True):

                final_order = st.session_state.get(draft_key, [str(r["squadra"]) for r in rows])

                ok, msg, updated_store = save_standings_custom_order_persistent(girone, final_order)

                st.session_state["standings_custom_order"] = updated_store

                st.session_state[f"show_standings_dnd_{girone}"] = False

                if ok:

                    st.success(msg)

                else:

                    st.warning(msg)

                st.rerun()

        with act2:

            if st.button("🔄 Ripristina Calcolo Automatico", key=f"reset_dnd_{girone}", use_container_width=True):

                ok, msg, updated_store = save_standings_custom_order_persistent(girone, None)

                st.session_state["standings_custom_order"] = updated_store

                if draft_key in st.session_state:

                    del st.session_state[draft_key]

                st.session_state[f"show_standings_dnd_{girone}"] = False

                if ok:

                    st.success(msg)

                else:

                    st.warning(msg)

                st.rerun()

        with act3:

            if st.button("Annulla", key=f"cancel_dnd_{girone}", use_container_width=True):

                if draft_key in st.session_state:

                    del st.session_state[draft_key]

                st.session_state[f"show_standings_dnd_{girone}"] = False

                st.rerun()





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



            def _fmt_q_pill(val: float | None) -> str:

                if val is None:

                    return '<span class="q-pill-zero">—</span>'

                if val > 0:

                    return f'<span class="q-pill-pos">+{val:.1f}</span>'

                if val < 0:

                    return f'<span class="q-pill-neg">{val:.1f}</span>'

                return '<span class="q-pill-zero">0.0</span>'



            t_rows_html = []

            for rec in q_records:

                sq = rec["squadra"]

                logo_src = logo_html_map.get(f"raw_src::{sq}", "")

                logo_tag = f'<img src="{logo_src}" alt="" />' if logo_src else "<span>🏀</span>"

                t_rows_html.append(

                    f'<tr>'

                    f'<td class="team-cell">{logo_tag}<span>{html_lib.escape(sq)}</span></td>'

                    f'<td>{rec["n_q"]}</td>'

                    f'<td>{_fmt_q_pill(rec["q1"])}</td>'

                    f'<td>{_fmt_q_pill(rec["q2"])}</td>'

                    f'<td>{_fmt_q_pill(rec["q3"])}</td>'

                    f'<td>{_fmt_q_pill(rec["q4"])}</td>'

                    f'<td>{_fmt_q_pill(rec["tot_q"])}</td>'

                    f'</tr>'

                )



            st.markdown(

                f'<div style="overflow-x:auto;">'

                f'<table class="q-diff-table">'

                f'<thead><tr>'

                f'<th class="left">Squadra</th>'

                f'<th>Gare</th>'

                f'<th>1° Quarto</th>'

                f'<th>2° Quarto</th>'

                f'<th>3° Quarto</th>'

                f'<th>4° Quarto</th>'

                f'<th>Saldo Tot</th>'

                f'</tr></thead>'

                f'<tbody>{"".join(t_rows_html)}</tbody>'

                f'</table></div></div>',

                unsafe_allow_html=True,

            )





def render_standings_board(

    girone_title: str,

    rows: list[dict],

    logo_html_map: dict[str, str],

    thirds_mode: bool = False,

    games_df: pd.DataFrame | None = None,

) -> None:

    st.markdown(STANDINGS_CSS, unsafe_allow_html=True)



    # Barra azioni classifica: toggle Modifica Ordine (Drag & Drop) + stato ordine manuale

    if not thirds_mode:

        custom_store = st.session_state.get("standings_custom_order")

        is_manual_order = isinstance(custom_store, dict) and bool(custom_store.get(girone_title))

        dnd_state_key = f"show_standings_dnd_{girone_title}"

        is_dnd_open = bool(st.session_state.get(dnd_state_key, False))



        hdr_c1, hdr_c2 = st.columns([2.6, 1.4])

        with hdr_c1:

            if is_manual_order:

                st.markdown(

                    '<div style="margin-bottom:8px;">'

                    '<span class="manual-order-pill">✋ Ordine Classifica Manuale Attivo</span>'

                    '</div>',

                    unsafe_allow_html=True,

                )

        with hdr_c2:

            btn_label = "✖ Chiudi Riordino Classifica" if is_dnd_open else "🔀 Riordina Classifica (Drag & Drop)"

            if st.button(btn_label, key=f"toggle_dnd_btn_{girone_title}", use_container_width=True):

                st.session_state[dnd_state_key] = not is_dnd_open

                st.rerun()



        if st.session_state.get(dnd_state_key, False):

            _render_drag_drop_standings_editor(girone_title, rows, logo_html_map)



    if thirds_mode:

        html_parts = [

            '<div class="board-box">',

            '<div class="board-head board-head-thirds">'

            '<div>POS</div><div>LOGO</div><div class="left">SQUADRA / GIRONE</div>'

            '<div>G</div><div>V</div><div>P</div><div>DIFF</div><div>ULTIME 5</div><div>PT</div>'

            '</div>',

        ]

        for idx, r in enumerate(rows, start=1):

            qualifies = idx <= 2

            row_cls = "row-qual" if qualifies else "row-out"

            if r["squadra"] == HIGHLIGHT_TEAM:

                row_cls += " row-highlight-team"

            badge = (

                '<span class="badge-ok">QUALIFICATA PLAYOFF</span>'

                if qualifies

                else '<span class="badge-no">NON QUALIFICATA</span>'

            )

            diff_str = f"+{r['diff']}" if r["diff"] > 0 else str(r["diff"])

            streak_html = _render_streak_html(r["streak_events"])

            team_q = quote(r["squadra"], safe="")

            logo_tag = logo_html_map.get(f"board::{r['squadra']}", '<div class="b-pos">🏀</div>')



            html_parts.append(

                f'<div class="board-row board-row-thirds {row_cls}">'

                f'<div class="b-pos">{idx}°</div>'

                f'<div>{logo_tag}</div>'

                f'<div><a class="team-link" href="?team={team_q}" target="_self">{r["squadra"]}</a>{badge}'

                f'<div class="b-sub">{r["girone"]} • PF: {r["pf"]} | PS: {r["ps"]}</div></div>'

                f'<div class="b-val">{r["p"]}</div>'

                f'<div class="b-val">{r["w"]}</div>'

                f'<div class="b-val">{r["l"]}</div>'

                f'<div class="b-val">{diff_str}</div>'

                f'<div class="b-val">{streak_html}</div>'

                f'<div class="b-pts">{r["pts"]}</div>'

                f'</div>'

            )

        html_parts.append("</div>")

        st.markdown("".join(html_parts), unsafe_allow_html=True)

        return



    html_parts = [

        '<div class="board-box">',

        '<div class="board-head">'

        '<div>POS</div><div>LOGO</div><div class="left">SQUADRA</div>'

        '<div>G</div><div>V</div><div>P</div><div>PF/G</div><div>PS/G</div>'

        '<div>CASA</div><div>TRASF</div><div>VS &ge;.500</div>'

        '<div>DIFF</div><div>ULTIME 5</div><div>PT</div>'

        '</div>',

    ]



    for idx, r in enumerate(rows, start=1):

        if idx == 1:

            html_parts.append('<div class="zone-tag zone-promo">1° Posto • Promozione Diretta in DR1</div>')

        elif idx == 2:

            html_parts.append('<div class="zone-tag zone-po">2° - 3° Posto • Playoff (3°: le migliori 2 dei 3 gironi)</div>')

        elif idx == 10:

            html_parts.append('<div class="zone-tag zone-pout">10° - 11° Posto • Playout Salvezza</div>')



        row_cls = ""

        if idx == 1:

            row_cls = "row-promo"

        elif idx in (2, 3):

            row_cls = "row-po"

        elif idx >= 10:

            row_cls = "row-pout"



        if r["squadra"] == HIGHLIGHT_TEAM:

            row_cls = f"{row_cls} row-highlight-team".strip()



        diff_str = f"+{r['diff']}" if r["diff"] > 0 else str(r["diff"])

        streak_html = _render_streak_html(r["streak_events"])

        team_q = quote(r["squadra"], safe="")

        logo_tag = logo_html_map.get(f"board::{r['squadra']}", '<div class="b-pos">🏀</div>')

        home_rec = f"{r['home_w']}-{r['home_l']}"

        away_rec = f"{r['away_w']}-{r['away_l']}"

        vs50_rec = f"{r['vs50_w']}-{r['vs50_l']}"



        html_parts.append(

            f'<div class="board-row {row_cls}">'

            f'<div class="b-pos">{idx}°</div>'

            f'<div>{logo_tag}</div>'

            f'<div><a class="team-link" href="?team={team_q}" target="_self">{r["squadra"]}</a>'

            f'<div class="b-sub">PF: {r["pf"]} | PS: {r["ps"]}</div></div>'

            f'<div class="b-val">{r["p"]}</div>'

            f'<div class="b-val">{r["w"]}</div>'

            f'<div class="b-val">{r["l"]}</div>'

            f'<div class="b-val">{r["pf_g"]:.1f}</div>'

            f'<div class="b-val">{r["ps_g"]:.1f}</div>'

            f'<div class="b-val">{home_rec}</div>'

            f'<div class="b-val">{away_rec}</div>'

            f'<div class="b-val">{vs50_rec}</div>'

            f'<div class="b-val">{diff_str}</div>'

            f'<div class="b-val">{streak_html}</div>'

            f'<div class="b-pts">{r["pts"]}</div>'

            f'</div>'

        )



    html_parts.append("</div>")

    st.markdown("".join(html_parts), unsafe_allow_html=True)



    _render_league_level_panel(girone_title, rows, logo_html_map, games_df=games_df)





def _compute_girone_scorers(girone: str, games_df: pd.DataFrame) -> list[dict]:

    """Aggrega i punti e le statistiche di tutti i giocatori del girone dalle partite giocate."""

    played = games_df[

        (games_df["Girone"] == girone)

        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

    ].sort_values(by=["Giornata", "ID_Partita"])



    agg: dict[tuple[str, str], dict] = {}

    for g in played.itertuples(index=False):

        gid = str(g.ID_Partita)

        home = str(g.Casa)

        away = str(g.Trasferta)

        det = _get_match_detail(gid)



        for team_name, p_list in ((home, det.get("home_players", [])), (away, det.get("away_players", []))):

            if not isinstance(p_list, list):

                continue

            for p in p_list:

                if not isinstance(p, dict):

                    continue

                raw_name = str(p.get("Giocatore", "")).strip()

                if not raw_name:

                    continue

                is_ne = "(N.E.)" in raw_name.upper() or "(NE)" in raw_name.upper()

                clean_name = re.sub(r"\s*\(N\.?E\.?\)", "", raw_name, flags=re.IGNORECASE).strip()

                if not clean_name:

                    continue



                num = _extract_jersey_number(clean_name, p.get("NUM"))

                pts = int(p.get("PUN", 0) or 0)

                t2_r = int(p.get("2PT_R", 0) or 0)

                t3_r = int(p.get("3PT_R", 0) or 0)

                tl_r = int(p.get("TL_R", 0) or 0)

                mins_str = str(p.get("MIN", "0")).strip()



                played_match = (not is_ne) and (

                    pts > 0

                    or t2_r > 0

                    or t3_r > 0

                    or tl_r > 0

                    or (mins_str not in ("", "0", "0:00", "00:00"))

                    or bool(p.get("SF", False))

                    or int(p.get("F_C", 0) or 0) > 0

                    or int(p.get("RIM_O", 0) or 0) > 0

                    or int(p.get("RIM_D", 0) or 0) > 0

                    or int(p.get("ASS", 0) or 0) > 0

                )

                if not played_match:

                    continue



                key = (team_name, clean_name.lower())

                if key not in agg:

                    agg[key] = {

                        "giocatore": clean_name,

                        "squadra": team_name,

                        "num": num,

                        "pg": 0,

                        "pts": 0,

                        "high": 0,

                        "t2_r": 0,

                        "t3_r": 0,

                        "tl_r": 0,

                    }

                rec = agg[key]

                if not rec["num"] and num:

                    rec["num"] = num

                rec["pg"] += 1

                rec["pts"] += pts

                if pts > rec["high"]:

                    rec["high"] = pts

                rec["t2_r"] += t2_r

                rec["t3_r"] += t3_r

                rec["tl_r"] += tl_r



    out = []

    for rec in agg.values():

        pg = max(1, rec["pg"])

        rec["ppg"] = round(rec["pts"] / pg, 1)

        out.append(rec)



    return sorted(out, key=lambda r: (-r["pts"], -r["ppg"], -r["high"], r["giocatore"]))





def render_scorers_board(

    girone_title: str,

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

) -> None:

    st.markdown(STANDINGS_CSS, unsafe_allow_html=True)

    scorers = _compute_girone_scorers(girone_title, games_df)



    if not scorers:

        st.info(

            f"Nessun dato marcatori disponibile per il **{girone_title}**. "

            "I punti dei giocatori vengono estratti automaticamente dai tabellini delle partite giocate."

        )

        return



    teams_in_girone = ["Tutte le squadre"] + [t["squadra"] for t in GIRONI_TEAMS.get(girone_title, [])]

    f1, f2, f3 = st.columns([1.6, 1.4, 1.0])

    with f1:

        team_filter = st.selectbox(

            "Filtra per squadra",

            teams_in_girone,

            index=0,

            key=f"scorers_team_{girone_title}",

        )

    with f2:

        search_player = st.text_input(

            "Cerca giocatore",

            placeholder="Es. Derosa, Mariani, Scarponi...",

            key=f"scorers_search_{girone_title}",

        )

    with f3:

        sort_by = st.selectbox(

            "Ordina classifica per",

            ["Punti Totali (PT)", "Media Punti (PT/G)", "Best Game (MAX)", "Triple Segnate (3PT)"],

            index=0,

            key=f"scorers_sort_{girone_title}",

        )



    filtered = scorers

    if team_filter != "Tutte le squadre":

        filtered = [r for r in filtered if r["squadra"] == team_filter]

    if search_player.strip():

        q = search_player.strip().lower()

        filtered = [r for r in filtered if q in r["giocatore"].lower()]



    if sort_by == "Media Punti (PT/G)":

        filtered = sorted(filtered, key=lambda r: (-r["ppg"], -r["pts"], r["giocatore"]))

    elif sort_by == "Best Game (MAX)":

        filtered = sorted(filtered, key=lambda r: (-r["high"], -r["pts"], r["giocatore"]))

    elif sort_by == "Triple Segnate (3PT)":

        filtered = sorted(filtered, key=lambda r: (-r["t3_r"], -r["pts"], r["giocatore"]))



    if not filtered:

        st.warning("Nessun giocatore corrisponde ai filtri selezionati.")

        return



    html_parts = [

        '<div class="board-box">',

        '<div class="scorers-head">'

        '<div>POS</div><div>LOGO</div><div class="left">GIOCATORE</div><div class="left">SQUADRA</div>'

        '<div>PG</div><div>MAX</div><div>2PT</div><div>3PT</div><div>TL</div>'

        '<div>PT/G</div><div>PT TOT</div><div>SCHEDA</div>'

        '</div>',

    ]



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



        medal = "🥇" if idx == 1 else ("🥈" if idx == 2 else ("🥉" if idx == 3 else f"{idx}°"))

        num_pill = f'<span class="sc-num-pill">#{r["num"]}</span>' if r["num"] else ""

        logo_tag = logo_html_map.get(f"board::{r['squadra']}", '<div class="b-pos">🏀</div>')

        team_q = quote(r["squadra"], safe="")

        player_q = quote(r["giocatore"], safe="")



        html_parts.append(

            f'<div class="scorer-row {row_cls}">'

            f'<div class="b-pos">{medal}</div>'

            f'<div>{logo_tag}</div>'

            f'<div>{num_pill}<a class="scorer-player-link" href="?team={team_q}&player={player_q}" target="_self">{html_lib.escape(r["giocatore"])}</a></div>'

            f'<div><a class="scorer-team-link" href="?team={team_q}" target="_self">{html_lib.escape(r["squadra"])}</a></div>'

            f'<div class="b-val">{r["pg"]}</div>'

            f'<div class="b-val">{r["high"]}</div>'

            f'<div class="b-val">{r["t2_r"]}</div>'

            f'<div class="b-val">{r["t3_r"]}</div>'

            f'<div class="b-val">{r["tl_r"]}</div>'

            f'<div class="b-val" style="color:#93c5fd;font-weight:900;">{r["ppg"]:.1f}</div>'

            f'<div class="b-pts">{r["pts"]}</div>'

            f'<div class="b-val"><a class="scorer-team-link" href="?team={team_q}&player={player_q}" target="_self">Apri →</a></div>'

            f'</div>'

        )



    html_parts.append("</div>")

    st.markdown("".join(html_parts), unsafe_allow_html=True)





def _format_calendar_date_compact(raw_date: str) -> str:

    tokens = str(raw_date).strip().split()

    if len(tokens) >= 3:

        day_lbl = tokens[0][:3]

        d_parts = tokens[1].split("/")

        short_d = f"{d_parts[0]}/{d_parts[1]}" if len(d_parts) >= 2 else tokens[1]

        return f"{day_lbl} {short_d} • {tokens[2]}"

    return str(raw_date)





def render_calendar_list(

    games_subset: pd.DataFrame,

    logo_html_map: dict[str, str],

    empty_msg: str = "Nessuna partita trovata per la selezione.",

    context_label: str = "DR2 Puglia",

) -> None:

    st.markdown(CALENDAR_CSS, unsafe_allow_html=True)

    if games_subset.empty:

        st.info(empty_msg)

        return



    rows_html = [

        '<div class="cal-board">'

        '<div class="cal-board-head">'

        '<div class="c-left">Giornata &amp; Data</div>'

        '<div class="c-right">Squadra Casa</div>'

        '<div class="c-center">Risultato</div>'

        '<div class="c-left">Squadra Ospite</div>'

        '</div>'

    ]



    for g in games_subset.itertuples(index=False):

        gid = quote(str(g.ID_Partita), safe="")

        is_played = str(g.Stato).strip().lower() == "giocata"

        p_home = int(g.Punti_Casa)

        p_away = int(g.Punti_Trasferta)

        home_win = is_played and p_home > p_away

        away_win = is_played and p_away > p_home



        home_cls = "cal-side-name win" if home_win else "cal-side-name"

        away_cls = "cal-side-name win" if away_win else "cal-side-name"



        if is_played:

            h_pts_cls = "cal-pts-win" if home_win else "cal-pts-lose"

            a_pts_cls = "cal-pts-win" if away_win else "cal-pts-lose"

            score_html = (

                f'<div class="cal-score-line">'

                f'<span class="{h_pts_cls}">{p_home}</span>'

                f' <span style="color:#64748b;">-</span> '

                f'<span class="{a_pts_cls}">{p_away}</span>'

                f'</div>'

                f'<div class="cal-state-sub done">FINALE</div>'

            )

        else:

            score_html = (

                '<div class="cal-score-line"><span class="cal-pts-vs">VS</span></div>'

                '<div class="cal-state-sub todo">IN PROGRAMMA</div>'

            )



        src_home = logo_html_map.get(f"raw_src::{g.Casa}", "")

        src_away = logo_html_map.get(f"raw_src::{g.Trasferta}", "")

        logo_home = (

            f'<img class="cal-side-logo" src="{src_home}" alt="" loading="lazy" />'

            if src_home

            else '<span style="font-size:20px;">🏀</span>'

        )

        logo_away = (

            f'<img class="cal-side-logo" src="{src_away}" alt="" loading="lazy" />'

            if src_away

            else '<span style="font-size:20px;">🏀</span>'

        )

        compact_dt = _format_calendar_date_compact(str(g.Data))



        rows_html.append(

            f'<a class="cal-row-link" href="?match={gid}" target="_self">'

            f'<div class="cal-row-card">'

            f'<div class="cal-round-col">'

            f'<div class="cal-round-league">{context_label} • {g.Girone}</div>'

            f'<div class="cal-round-num">Giornata {int(g.Giornata)}</div>'

            f'<div class="cal-round-date">{compact_dt}</div>'

            f'</div>'

            f'<div class="cal-side-home">'

            f'<span class="{home_cls}">{g.Casa}</span>'

            f'{logo_home}'

            f'</div>'

            f'<div class="cal-score-box">{score_html}</div>'

            f'<div class="cal-side-away">'

            f'{logo_away}'

            f'<span class="{away_cls}">{g.Trasferta}</span>'

            f'</div>'

            f'</div>'

            f'</a>'

        )



    rows_html.append("</div>")

    st.markdown("".join(rows_html), unsafe_allow_html=True)





def _get_match_detail(match_id: str) -> dict:

    store = st.session_state.get("match_details_store", {})

    raw = store.get(match_id)

    if not isinstance(raw, dict):

        return {

            "coach_home": "",

            "coach_away": "",

            "quarters_home": [0, 0, 0, 0],

            "quarters_away": [0, 0, 0, 0],

            "ot_home": 0,

            "ot_away": 0,

            "home_players": [],

            "away_players": [],

        }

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

        "home_players": list(raw.get("home_players", [])),

        "away_players": list(raw.get("away_players", [])),

    }





def _extract_starters_from_players(players: list[dict]) -> list[dict]:

    if not players:

        return []

    active = [p for p in players if "(N.E.)" not in str(p.get("Giocatore", "")).upper()]

    pool = active if active else players

    starters = [p for p in pool if bool(p.get("SF", False))]

    if len(starters) < 5:

        already = {str(p.get("Giocatore", "")) for p in starters}

        for p in pool:

            if str(p.get("Giocatore", "")) not in already:

                starters.append(p)

                if len(starters) == 5:

                    break

    return starters[:5]





def _render_jersey_card_html(player: dict | None, idx: int, palette: dict[str, str], side: str) -> str:

    if player is None:

        num_txt = "—"

        surname = "—"

    else:

        raw_name = str(player.get("Giocatore", "")).strip()

        num_extracted = _extract_jersey_number(raw_name, player.get("NUM"))

        num_txt = num_extracted if num_extracted else str(idx + 1)

        clean_name = re.sub(r"^\s*#?(00|\d{1,2})\b\s*", "", raw_name)

        clean_name = re.sub(r"\s*\(N\.?E\.?\)", "", clean_name, flags=re.IGNORECASE).strip()

        parts = clean_name.split()

        if len(parts) >= 2 and len(parts[-1]) <= 3 and parts[-1].endswith("."):

            surname = " ".join(parts[:-1])

        else:

            surname = parts[0] if parts else clean_name



    fill_col = palette["primary"]

    trim_col = palette["secondary"]

    num_col = palette["text"]

    if fill_col.lower() == trim_col.lower():

        trim_col = "#fbbf24"

    grad_id = f"jg_{side}_{idx}_{abs(hash(surname)) % 9999}"



    jersey_svg = (

        f'<svg viewBox="0 0 80 84" width="44" height="46" xmlns="http://www.w3.org/2000/svg">'

        f'<defs><linearGradient id="{grad_id}" x1="0" y1="0" x2="0" y2="1">'

        f'<stop offset="0%" stop-color="{fill_col}" />'

        f'<stop offset="100%" stop-color="{fill_col}" stop-opacity="0.90" />'

        f'</linearGradient></defs>'

        f'<path d="M22 6 L31 6 C33 14 47 14 49 6 L58 6 L66 23 L59 31 L59 76 C59 79 56 81 53 81 L27 81 C24 81 21 79 21 76 L21 31 L14 23 Z" '

        f'fill="url(#{grad_id})" stroke="{trim_col}" stroke-width="3.2" stroke-linejoin="round" />'

        f'<path d="M31 6 C33 15 47 15 49 6" fill="none" stroke="{trim_col}" stroke-width="2.5" />'

        f'<line x1="22" y1="68" x2="58" y2="68" stroke="{trim_col}" stroke-width="2.2" opacity="0.85" />'

        f'<text x="40" y="51" text-anchor="middle" fill="{num_col}" '

        f'font-family="system-ui, -apple-system, sans-serif" font-size="22" font-weight="900">{num_txt}</text>'

        f'</svg>'

    )

    return (

        f'<div class="jersey-card">'

        f'<div class="jersey-svg-wrap">{jersey_svg}</div>'

        f'<div class="jersey-name">{surname}</div>'

        f'</div>'

    )





def _render_team_roster_side_html(team_name: str, logo_src: str, players: list[dict], starters: list[dict]) -> str:

    logo_tag = f'<img src="{logo_src}" alt="" />' if logo_src else "<span>🏀</span>"

    if not players:

        return (

            f'<div class="roster-side-card">'

            f'<div class="roster-side-head">{logo_tag}<span>{team_name}</span></div>'

            f'<div style="color:#94a3b8;font-size:12px;">Roster non ancora inserito.</div>'

            f'</div>'

        )



    starter_names = {str(p.get("Giocatore", "")) for p in starters}

    bench = [p for p in players if str(p.get("Giocatore", "")) not in starter_names]



    def _row_line(p: dict, is_starter: bool) -> str:

        raw_name = str(p.get("Giocatore", "")).strip()

        num_str = _extract_jersey_number(raw_name, p.get("NUM"))

        clean_name = re.sub(r"^\s*#?(00|\d{1,2})\b\s*", "", raw_name)

        num_badge = f'<span class="roster-num-pill">#{num_str}</span>' if num_str else '<span class="roster-num-pill">—</span>'

        cls = "roster-player-line starter" if is_starter else "roster-player-line"

        return f'<div class="{cls}">{num_badge}<span>{clean_name}</span></div>'



    starters_html = "".join(_row_line(p, True) for p in starters)

    bench_html = "".join(_row_line(p, False) for p in bench) if bench else '<div style="color:#64748b;font-size:11.5px;">Nessuna riserva registrata</div>'



    return (

        f'<div class="roster-side-card">'

        f'<div class="roster-side-head">{logo_tag}<span>{team_name}</span></div>'

        f'<div class="roster-group-lbl">⭐ Quintetto Base</div>'

        f'{starters_html}'

        f'<hr class="roster-divider" />'

        f'<div class="roster-group-lbl" style="color:#93c5fd;">🪑 Panchina</div>'

        f'{bench_html}'

        f'</div>'

    )





def _render_court_formation_html(

    home_team: str,

    away_team: str,

    home_players: list[dict],

    away_players: list[dict],

    logo_html_map: dict[str, str],

) -> str:

    pal_h = _get_team_palette(home_team)

    pal_a = _get_team_palette(away_team)

    starters_h = _extract_starters_from_players(home_players)

    starters_a = _extract_starters_from_players(away_players)



    h_slots = [starters_h[i] if i < len(starters_h) else None for i in range(5)]

    a_slots = [starters_a[i] if i < len(starters_a) else None for i in range(5)]



    home_side_html = (

        f'<div class="half-court-col">'

        f'<div class="half-row-top">{_render_jersey_card_html(h_slots[0], 0, pal_h, "h")}{_render_jersey_card_html(h_slots[1], 1, pal_h, "h")}</div>'

        f'<div class="half-row-mid">{_render_jersey_card_html(h_slots[2], 2, pal_h, "h")}</div>'

        f'<div class="half-row-bot">{_render_jersey_card_html(h_slots[3], 3, pal_h, "h")}{_render_jersey_card_html(h_slots[4], 4, pal_h, "h")}</div>'

        f'</div>'

    )

    away_side_html = (

        f'<div class="half-court-col">'

        f'<div class="half-row-top">{_render_jersey_card_html(a_slots[0], 0, pal_a, "a")}{_render_jersey_card_html(a_slots[1], 1, pal_a, "a")}</div>'

        f'<div class="half-row-mid">{_render_jersey_card_html(a_slots[2], 2, pal_a, "a")}</div>'

        f'<div class="half-row-bot">{_render_jersey_card_html(a_slots[3], 3, pal_a, "a")}{_render_jersey_card_html(a_slots[4], 4, pal_a, "a")}</div>'

        f'</div>'

    )



    court_svg = (

        '<svg class="court-svg-bg" viewBox="0 0 840 450" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">'

        '<defs>'

        '<linearGradient id="courtLeftTint" x1="0" y1="0" x2="1" y2="0">'

        f'<stop offset="0%" stop-color="{_rgba(pal_h["visible_main"], 0.16)}" />'

        '<stop offset="100%" stop-color="rgba(16, 25, 41, 0)" />'

        '</linearGradient>'

        '<linearGradient id="courtRightTint" x1="0" y1="0" x2="1" y2="0">'

        '<stop offset="0%" stop-color="rgba(16, 25, 41, 0)" />'

        f'<stop offset="100%" stop-color="{_rgba(pal_a["visible_main"], 0.16)}" />'

        '</linearGradient>'

        '</defs>'

        '<rect x="0" y="0" width="420" height="450" fill="url(#courtLeftTint)" />'

        '<rect x="420" y="0" width="420" height="450" fill="url(#courtRightTint)" />'

        '<rect x="14" y="14" width="812" height="422" rx="8" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="2" />'

        '<line x1="420" y1="14" x2="420" y2="436" stroke="rgba(255,255,255,0.24)" stroke-width="2" />'

        '<circle cx="420" cy="225" r="54" fill="none" stroke="rgba(255,255,255,0.24)" stroke-width="2" />'

        '<rect x="14" y="151" width="168" height="148" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.22)" stroke-width="2" />'

        '<circle cx="182" cy="225" r="54" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="2" />'

        '<path d="M14 42 L95 42 A 198 198 0 0 1 95 408 L14 408" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="2" />'

        '<rect x="658" y="151" width="168" height="148" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.22)" stroke-width="2" />'

        '<circle cx="658" cy="225" r="54" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="2" />'

        '<path d="M826 42 L745 42 A 198 198 0 0 0 745 408 L826 408" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="2" />'

        '</svg>'

    )



    home_roster_col = _render_team_roster_side_html(

        home_team, logo_html_map.get(f"raw_src::{home_team}", ""), home_players, starters_h

    )

    away_roster_col = _render_team_roster_side_html(

        away_team, logo_html_map.get(f"raw_src::{away_team}", ""), away_players, starters_a

    )



    return (

        f'<div class="formation-3col">'

        f'{home_roster_col}'

        f'<div class="court-compact-wrap">'

        f'<div class="court-stage">{court_svg}<div class="court-players-layer">{home_side_html}{away_side_html}</div></div>'

        f'</div>'

        f'{away_roster_col}'

        f'</div>'

    )





def _render_recent_history_html(

    home_team: str,

    away_team: str,

    current_match_id: str,

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

) -> str:

    def _build_col(team_name: str) -> str:

        logo_src = logo_html_map.get(f"raw_src::{team_name}", "")

        logo_tag = f'<img src="{logo_src}" alt="" />' if logo_src else "<span>🏀</span>"

        played = games_df[

            (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

            & (games_df["ID_Partita"] != current_match_id)

            & ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))

        ].sort_values(by=["Giornata", "ID_Partita"], ascending=False).head(5)



        if played.empty:

            items_html = '<div style="color:#94a3b8;font-size:12.5px;padding:8px 2px;">Nessuna gara precedente disputata.</div>'

        else:

            rows = []

            for g in played.itertuples(index=False):

                is_home = str(g.Casa) == team_name

                opp = str(g.Trasferta) if is_home else str(g.Casa)

                t_pts = int(g.Punti_Casa) if is_home else int(g.Punti_Trasferta)

                o_pts = int(g.Punti_Trasferta) if is_home else int(g.Punti_Casa)

                won = t_pts > o_pts

                badge = '<span class="hist-badge-w">VINTA</span>' if won else '<span class="hist-badge-l">PERSA</span>'

                where_lbl = "Casa" if is_home else "Trasf."

                gid = quote(str(g.ID_Partita), safe="")

                rows.append(

                    f'<a href="?match={gid}" target="_self" style="text-decoration:none;color:inherit;">'

                    f'<div class="hist-item">'

                    f'{badge}'

                    f'<div><div style="font-weight:800;color:#f8fafc;">vs {opp}</div>'

                    f'<div style="font-size:10.5px;color:#94a3b8;">Giornata {int(g.Giornata)} • {where_lbl}</div></div>'

                    f'<div class="hist-score">{t_pts} - {o_pts}</div>'

                    f'</div></a>'

                )

            items_html = "".join(rows)



        return (

            f'<div class="hist-col">'

            f'<div class="hist-col-head">{logo_tag}<span>{team_name}</span></div>'

            f'{items_html}'

            f'</div>'

        )



    return f'<div class="hist-grid">{_build_col(home_team)}{_build_col(away_team)}</div>'





def _has_advanced_stats(players: list[dict]) -> bool:

    for p in players:

        if (

            int(p.get("2PT_T", 0)) > 0

            or int(p.get("3PT_T", 0)) > 0

            or int(p.get("TL_T", 0)) > 0

            or int(p.get("RIM_O", 0)) > 0

            or int(p.get("RIM_D", 0)) > 0

            or int(p.get("ASS", 0)) > 0

            or int(p.get("F_C", 0)) > 0

            or str(p.get("MIN", "0")) not in ("0", "", "0:00")

        ):

            return True

    return False





def _render_lba_boxscore_html(

    team_name: str,

    coach_name: str,

    players: list[dict],

    logo_html: str,

    total_pts_fallback: int,

) -> str:

    pal = _get_team_palette(team_name)

    accent_bar = pal["visible_main"]

    banner_style = (

        f"background: linear-gradient(90deg, #0b1322 0%, #15253d 65%, {_rgba(pal['rich_main'], 0.45)} 100%);"

        f"border-bottom: 3px solid {accent_bar};"

    )

    coach_line = (

        f'<div class="lba-team-coach">Coach: <strong style="color:#f8fafc;">{coach_name}</strong></div>'

        if coach_name.strip()

        else '<div class="lba-team-coach">Tabellino Ufficiale Gara</div>'

    )

    banner_html = (

        f'<div class="lba-team-banner" style="{banner_style}">'

        f'<div class="lba-banner-left">'

        f'{logo_html}'

        f'<div><div class="lba-team-title">{team_name}</div>{coach_line}</div>'

        f'</div>'

        f'<span class="lba-tag-pill">Box Score</span>'

        f'</div>'

    )



    if not players:

        return (

            f'<div class="lba-box-card">'

            f'{banner_html}'

            f'<div style="padding:14px 18px;color:#475569;font-size:13px;">'

            f'Tabellino analitico giocatori non ancora inserito per questa squadra (Totale squadra: <strong>{total_pts_fallback} pt</strong>).'

            f'</div>'

            f'</div>'

        )



    full_mode = _has_advanced_stats(players)



    if not full_mode:

        body_rows = []

        tot_pun = 0

        for p in players:

            raw_name = str(p.get("Giocatore", ""))

            num_str = _extract_jersey_number(raw_name, p.get("NUM"))

            clean_name = re.sub(r"^\s*#?(00|\d{1,2})\b\s*", "", raw_name)

            num_badge = f'<span class="num-badge">#{num_str}</span>' if num_str else ""

            pun = int(p.get("PUN", 0))

            tot_pun += pun

            t2_r = int(p.get("2PT_R", 0))

            t3_r = int(p.get("3PT_R", 0))

            tl_r = int(p.get("TL_R", 0))

            body_rows.append(

                f"<tr>"

                f"<td class='player-name'>{num_badge}{clean_name}</td>"

                f"<td class='pts-val'>{pun}</td>"

                f"<td>{t2_r if t2_r > 0 else '—'}</td>"

                f"<td>{t3_r if t3_r > 0 else '—'}</td>"

                f"<td>{tl_r if tl_r > 0 else '—'}</td>"

                f"</tr>"

            )



        tot_display = tot_pun if tot_pun > 0 else total_pts_fallback

        return (

            f'<div class="lba-box-card">'

            f'{banner_html}'

            f'<div class="lba-table-wrap">'

            f'<table class="lba-box compact-stats">'

            f'<thead>'

            f'<tr>'

            f'<th class="grp-empty"></th>'

            f'<th class="grp-hdr">PUNTI</th>'

            f'<th class="grp-hdr" colspan="3">CANESTRI REALIZZATI</th>'

            f'</tr>'

            f'<tr>'

            f'<th class="sub-hdr left-col">GIOCATORE</th>'

            f'<th class="sub-hdr pts-col">PUN</th>'

            f'<th class="sub-hdr">2PT</th>'

            f'<th class="sub-hdr">3PT</th>'

            f'<th class="sub-hdr">TL</th>'

            f'</tr>'

            f'</thead>'

            f'<tbody>'

            f'{"".join(body_rows)}'

            f'<tr class="total-row">'

            f'<td class="player-name">TOTALE SQUADRA</td>'

            f'<td class="pts-val">{tot_display}</td>'

            f'<td>—</td><td>—</td><td>—</td>'

            f'</tr>'

            f'</tbody></table></div></div>'

        )



    tot = {

        "PUN": 0, "F_C": 0, "F_S": 0,

        "2PT_R": 0, "2PT_T": 0, "SC": 0,

        "3PT_R": 0, "3PT_T": 0,

        "TL_R": 0, "TL_T": 0,

        "RIM_O": 0, "RIM_D": 0,

        "ST_D": 0, "ST_S": 0,

        "PAL_P": 0, "PAL_R": 0,

        "ASS": 0, "EFF": 0,

    }



    def _pct(r: int, t: int) -> str:

        if t <= 0:

            return "0%"

        return f"{round((r / t) * 100)}%"



    body_rows = []

    for p in players:

        raw_name = str(p.get("Giocatore", ""))

        num_str = _extract_jersey_number(raw_name, p.get("NUM"))

        clean_name = re.sub(r"^\s*#?(00|\d{1,2})\b\s*", "", raw_name)

        num_badge = f'<span class="num-badge">#{num_str}</span>' if num_str else ""



        pun = int(p.get("PUN", 0))

        mins = str(p.get("MIN", "0"))

        sf = "✓" if bool(p.get("SF", False)) else ""

        fc = int(p.get("F_C", 0))

        fs = int(p.get("F_S", 0))

        t2r = int(p.get("2PT_R", 0))

        t2t = int(p.get("2PT_T", 0))

        sc = int(p.get("SC", 0))

        t3r = int(p.get("3PT_R", 0))

        t3t = int(p.get("3PT_T", 0))

        tlr = int(p.get("TL_R", 0))

        tlt = int(p.get("TL_T", 0))

        ro = int(p.get("RIM_O", 0))

        rd = int(p.get("RIM_D", 0))

        rtot = ro + rd

        std = int(p.get("ST_D", 0))

        sts = int(p.get("ST_S", 0))

        pp = int(p.get("PAL_P", 0))

        pr = int(p.get("PAL_R", 0))

        ass = int(p.get("ASS", 0))

        eff = int(p.get("EFF", 0))

        pm = int(p.get("PM", 0))



        for k, v in [

            ("PUN", pun), ("F_C", fc), ("F_S", fs),

            ("2PT_R", t2r), ("2PT_T", t2t), ("SC", sc),

            ("3PT_R", t3r), ("3PT_T", t3t),

            ("TL_R", tlr), ("TL_T", tlt),

            ("RIM_O", ro), ("RIM_D", rd),

            ("ST_D", std), ("ST_S", sts),

            ("PAL_P", pp), ("PAL_R", pr),

            ("ASS", ass), ("EFF", eff),

        ]:

            tot[k] += v



        pm_cls = "pm-pos" if pm > 0 else ("pm-neg" if pm < 0 else "")

        pm_txt = _format_plus_minus(pm)



        body_rows.append(

            f"<tr>"

            f"<td class='player-name'>{num_badge}{clean_name}</td>"

            f"<td class='pts-val'>{pun}</td>"

            f"<td>{mins}</td>"

            f"<td class='sf-check'>{sf}</td>"

            f"<td>{fc}</td><td>{fs}</td>"

            f"<td>{t2r}</td><td>{t2t}</td><td class='pct-val'>{_pct(t2r, t2t)}</td><td>{sc}</td>"

            f"<td>{t3r}</td><td>{t3t}</td><td class='pct-val'>{_pct(t3r, t3t)}</td>"

            f"<td>{tlr}</td><td>{tlt}</td><td class='pct-val'>{_pct(tlr, tlt)}</td>"

            f"<td>{ro}</td><td>{rd}</td><td><strong>{rtot}</strong></td>"

            f"<td>{std}</td><td>{sts}</td>"

            f"<td>{pp}</td><td>{pr}</td>"

            f"<td>{ass}</td><td><strong>{eff}</strong></td><td class='{pm_cls}'>{pm_txt}</td>"

            f"</tr>"

        )



    tot_rtot = tot["RIM_O"] + tot["RIM_D"]

    tot_pun_display = tot["PUN"] if tot["PUN"] > 0 else total_pts_fallback



    return (

        f'<div class="lba-box-card">'

        f'{banner_html}'

        f'<div class="lba-table-wrap">'

        f'<table class="lba-box full-stats">'

        f'<thead>'

        f'<tr>'

        f'<th class="grp-empty" colspan="4"></th>'

        f'<th class="grp-hdr" colspan="2">FALLI</th>'

        f'<th class="grp-hdr" colspan="4">TIRI DA 2</th>'

        f'<th class="grp-hdr" colspan="3">TIRI DA 3</th>'

        f'<th class="grp-hdr" colspan="3">TIRI LIBERI</th>'

        f'<th class="grp-hdr" colspan="3">RIMBALZI</th>'

        f'<th class="grp-hdr" colspan="2">STOPPATE</th>'

        f'<th class="grp-hdr" colspan="2">PALLE</th>'

        f'<th class="grp-empty" colspan="3"></th>'

        f'</tr>'

        f'<tr>'

        f'<th class="sub-hdr left-col">GIOCATORE</th>'

        f'<th class="sub-hdr pts-col">PUN</th>'

        f'<th class="sub-hdr">MIN</th>'

        f'<th class="sub-hdr">SF</th>'

        f'<th class="sub-hdr">C</th><th class="sub-hdr">S</th>'

        f'<th class="sub-hdr">R</th><th class="sub-hdr">T</th><th class="sub-hdr">%</th><th class="sub-hdr">SC</th>'

        f'<th class="sub-hdr">R</th><th class="sub-hdr">T</th><th class="sub-hdr">%</th>'

        f'<th class="sub-hdr">R</th><th class="sub-hdr">T</th><th class="sub-hdr">%</th>'

        f'<th class="sub-hdr">O</th><th class="sub-hdr">D</th><th class="sub-hdr">TOT</th>'

        f'<th class="sub-hdr">D</th><th class="sub-hdr">S</th>'

        f'<th class="sub-hdr">P</th><th class="sub-hdr">R</th>'

        f'<th class="sub-hdr">ASS</th><th class="sub-hdr">EFF</th><th class="sub-hdr">+/-</th>'

        f'</tr>'

        f'</thead>'

        f'<tbody>'

        f'{"".join(body_rows)}'

        f'<tr class="total-row">'

        f'<td class="player-name">TOTALE</td>'

        f'<td class="pts-val">{tot_pun_display}</td>'

        f'<td>200:00</td><td></td>'

        f'<td>{tot["F_C"]}</td><td>{tot["F_S"]}</td>'

        f'<td>{tot["2PT_R"]}</td><td>{tot["2PT_T"]}</td><td class="pct-val">{_pct(tot["2PT_R"], tot["2PT_T"])}</td><td>{tot["SC"]}</td>'

        f'<td>{tot["3PT_R"]}</td><td>{tot["3PT_T"]}</td><td class="pct-val">{_pct(tot["3PT_R"], tot["3PT_T"])}</td>'

        f'<td>{tot["TL_R"]}</td><td>{tot["TL_T"]}</td><td class="pct-val">{_pct(tot["TL_R"], tot["TL_T"])}</td>'

        f'<td>{tot["RIM_O"]}</td><td>{tot["RIM_D"]}</td><td>{tot_rtot}</td>'

        f'<td>{tot["ST_D"]}</td><td>{tot["ST_S"]}</td>'

        f'<td>{tot["PAL_P"]}</td><td>{tot["PAL_R"]}</td>'

        f'<td>{tot["ASS"]}</td><td>{tot["EFF"]}</td><td>—</td>'

        f'</tr>'

        f'</tbody></table></div></div>'

    )





def _players_to_editor_df(players: list[dict]) -> pd.DataFrame:

    cols = [

        "Giocatore", "NUM", "PUN", "MIN", "SF", "F_C", "F_S",

        "2PT_R", "2PT_T", "SC", "3PT_R", "3PT_T", "TL_R", "TL_T",

        "RIM_O", "RIM_D", "ST_D", "ST_S", "PAL_P", "PAL_R", "ASS", "EFF", "PM",

    ]

    if not players:

        return pd.DataFrame(columns=cols)

    rows = []

    for p in players:

        raw_name = str(p.get("Giocatore", ""))

        num_val = _extract_jersey_number(raw_name, p.get("NUM"))

        clean_name = re.sub(r"^\s*#?(00|\d{1,2})\b\s*", "", raw_name)

        rows.append(

            {

                "Giocatore": clean_name,

                "NUM": num_val,

                "PUN": int(p.get("PUN", 0)),

                "MIN": str(p.get("MIN", "0")),

                "SF": bool(p.get("SF", False)),

                "F_C": int(p.get("F_C", 0)),

                "F_S": int(p.get("F_S", 0)),

                "2PT_R": int(p.get("2PT_R", 0)),

                "2PT_T": int(p.get("2PT_T", 0)),

                "SC": int(p.get("SC", 0)),

                "3PT_R": int(p.get("3PT_R", 0)),

                "3PT_T": int(p.get("3PT_T", 0)),

                "TL_R": int(p.get("TL_R", 0)),

                "TL_T": int(p.get("TL_T", 0)),

                "RIM_O": int(p.get("RIM_O", 0)),

                "RIM_D": int(p.get("RIM_D", 0)),

                "ST_D": int(p.get("ST_D", 0)),

                "ST_S": int(p.get("ST_S", 0)),

                "PAL_P": int(p.get("PAL_P", 0)),

                "PAL_R": int(p.get("PAL_R", 0)),

                "ASS": int(p.get("ASS", 0)),

                "EFF": int(p.get("EFF", 0)),

                "PM": int(p.get("PM", 0)),

            }

        )

    df_ed = pd.DataFrame(rows, columns=cols)

    df_ed["NUM"] = df_ed["NUM"].fillna("").astype(str)

    df_ed["Giocatore"] = df_ed["Giocatore"].fillna("").astype(str)

    df_ed["MIN"] = df_ed["MIN"].fillna("0").astype(str)

    return df_ed





def _editor_df_to_players(df: pd.DataFrame) -> list[dict]:

    out = []

    if df is None or df.empty:

        return out

    for _, row in df.iterrows():

        name = str(row.get("Giocatore", "")).strip()

        if not name or name.lower() == "nan":

            continue



        def _i(col: str) -> int:

            v = row.get(col, 0)

            if pd.isna(v):

                return 0

            try:

                return int(float(v))

            except Exception:

                return 0



        num_clean = _normalize_jersey_str(row.get("NUM", ""), name)

        out.append(

            _p_row(

                giocatore=name,

                numero=num_clean,

                pts=_i("PUN"),

                minuti=str(row.get("MIN", "0") or "0").strip(),

                sf=bool(row.get("SF", False)) if not pd.isna(row.get("SF", False)) else False,

                falli_c=_i("F_C"),

                falli_s=_i("F_S"),

                t2_r=_i("2PT_R"),

                t2_t=_i("2PT_T"),

                sc=_i("SC"),

                t3_r=_i("3PT_R"),

                t3_t=_i("3PT_T"),

                tl_r=_i("TL_R"),

                tl_t=_i("TL_T"),

                rim_o=_i("RIM_O"),

                rim_d=_i("RIM_D"),

                st_d=_i("ST_D"),

                st_s=_i("ST_S"),

                pal_p=_i("PAL_P"),

                pal_r=_i("PAL_R"),

                ass=_i("ASS"),

                eff=_i("EFF"),

                plus_minus=_i("PM"),

            )

        )

    return out





# ==========================================

# ANALISI STATISTICA SQUADRA E GIOCATORI

# ==========================================





def _parse_minutes_to_float(min_val: object) -> float:

    s = str(min_val or "").strip()

    if not s or s in ("0", "0:00", "00:00", "—"):

        return 0.0

    if ":" in s:

        parts = s.split(":")

        try:

            return float(int(parts[0])) + (float(int(parts[1])) / 60.0)

        except Exception:

            return 0.0

    try:

        return float(s.replace(",", "."))

    except Exception:

        return 0.0





def _compute_team_player_aggregates(team_name: str, games_df: pd.DataFrame) -> tuple[list[dict], list[dict]]:

    """Aggrega statistiche per giocatore e partite giocate dalla squadra con parziali/tabellini."""

    played = games_df[

        (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

        & ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))

    ].sort_values(by=["Giornata", "ID_Partita"])



    player_map: dict[str, dict] = {}

    match_logs: list[dict] = []



    for g in played.itertuples(index=False):

        gid = str(g.ID_Partita)

        is_home = str(g.Casa) == team_name

        opp = str(g.Trasferta) if is_home else str(g.Casa)

        t_pts = int(g.Punti_Casa) if is_home else int(g.Punti_Trasferta)

        o_pts = int(g.Punti_Trasferta) if is_home else int(g.Punti_Casa)

        won = t_pts > o_pts



        det = _get_match_detail(gid)

        qh = det.get("quarters_home", [0, 0, 0, 0])

        qa = det.get("quarters_away", [0, 0, 0, 0])

        t_q = qh if is_home else qa

        o_q = qa if is_home else qh

        ot_t = int(det.get("ot_home", 0) if is_home else det.get("ot_away", 0))

        ot_o = int(det.get("ot_away", 0) if is_home else det.get("ot_home", 0))



        players_list = det.get("home_players", []) if is_home else det.get("away_players", [])



        match_logs.append(

            {

                "id": gid,

                "giornata": int(g.Giornata),

                "data": str(g.Data),

                "casa": str(g.Casa),

                "trasferta": str(g.Trasferta),

                "punti_casa": int(g.Punti_Casa),

                "punti_trasferta": int(g.Punti_Trasferta),

                "is_home": is_home,

                "opp": opp,

                "t_pts": t_pts,

                "o_pts": o_pts,

                "won": won,

                "t_q": t_q,

                "o_q": o_q,

                "ot_t": ot_t,

                "ot_o": ot_o,

                "players": players_list,

            }

        )



        for p in players_list:

            raw_name = str(p.get("Giocatore", "")).strip()

            if not raw_name:

                continue

            is_ne = "(N.E.)" in raw_name.upper()

            clean_name = re.sub(r"^\s*#?(00|\d{1,2})\b\s*", "", raw_name)

            clean_name = re.sub(r"\s*\(N\.?E\.?\)", "", clean_name, flags=re.IGNORECASE).strip()

            if not clean_name:

                continue



            num_str = _extract_jersey_number(raw_name, p.get("NUM"))

            pun = int(p.get("PUN", 0))

            mins_f = _parse_minutes_to_float(p.get("MIN", "0"))

            sf = bool(p.get("SF", False))

            fc = int(p.get("F_C", 0))

            fs = int(p.get("F_S", 0))

            t2r = int(p.get("2PT_R", 0))

            t2t = int(p.get("2PT_T", 0))

            t3r = int(p.get("3PT_R", 0))

            t3t = int(p.get("3PT_T", 0))

            tlr = int(p.get("TL_R", 0))

            tlt = int(p.get("TL_T", 0))

            ro = int(p.get("RIM_O", 0))

            rd = int(p.get("RIM_D", 0))

            ass = int(p.get("ASS", 0))

            pp = int(p.get("PAL_P", 0))

            pr = int(p.get("PAL_R", 0))

            std = int(p.get("ST_D", 0))

            eff = int(p.get("EFF", 0))

            pm = int(p.get("PM", 0))



            played_this_game = not is_ne and (

                pun > 0

                or mins_f > 0

                or sf

                or fc > 0

                or fs > 0

                or t2t > 0

                or t3t > 0

                or tlt > 0

                or t2r > 0

                or t3r > 0

                or tlr > 0

                or (ro + rd) > 0

                or ass > 0

                or pp > 0

                or pr > 0

                or std > 0

                or eff != 0

                or pm != 0

                or not _has_advanced_stats(players_list)

            )



            key = clean_name.lower()

            if key not in player_map:

                player_map[key] = {

                    "Giocatore": clean_name,

                    "NUM": num_str,

                    "PG": 0,

                    "SF": 0,

                    "MIN_TOT": 0.0,

                    "PUN": 0,

                    "MAX_PUN": 0,

                    "2PT_R": 0,

                    "2PT_T": 0,

                    "3PT_R": 0,

                    "3PT_T": 0,

                    "TL_R": 0,

                    "TL_T": 0,

                    "RIM_O": 0,

                    "RIM_D": 0,

                    "ASS": 0,

                    "PAL_P": 0,

                    "PAL_R": 0,

                    "ST_D": 0,

                    "F_C": 0,

                    "F_S": 0,

                    "EFF": 0,

                    "PM": 0,

                    "games_detail": [],

                }



            rec = player_map[key]

            if not rec["NUM"] and num_str:

                rec["NUM"] = num_str



            if played_this_game:

                rec["PG"] += 1

                rec["SF"] += 1 if sf else 0

                rec["MIN_TOT"] += mins_f

                rec["PUN"] += pun

                rec["MAX_PUN"] = max(rec["MAX_PUN"], pun)

                rec["2PT_R"] += t2r

                rec["2PT_T"] += t2t

                rec["3PT_R"] += t3r

                rec["3PT_T"] += t3t

                rec["TL_R"] += tlr

                rec["TL_T"] += tlt

                rec["RIM_O"] += ro

                rec["RIM_D"] += rd

                rec["ASS"] += ass

                rec["PAL_P"] += pp

                rec["PAL_R"] += pr

                rec["ST_D"] += std

                rec["F_C"] += fc

                rec["F_S"] += fs

                rec["EFF"] += eff

                rec["PM"] += pm

                rec["games_detail"].append(

                    {

                        "id": gid,

                        "giornata": int(g.Giornata),

                        "data": str(g.Data),

                        "casa": str(g.Casa),

                        "trasferta": str(g.Trasferta),

                        "punti_casa": int(g.Punti_Casa),

                        "punti_trasferta": int(g.Punti_Trasferta),

                        "is_home": is_home,

                        "opp": opp,

                        "score": f"{t_pts}-{o_pts}",

                        "won": won,

                        "MIN": str(p.get("MIN", "0")),

                        "PUN": pun,

                        "2PT": f"{t2r}/{t2t}" if t2t > 0 else (str(t2r) if t2r > 0 else "—"),

                        "3PT": f"{t3r}/{t3t}" if t3t > 0 else (str(t3r) if t3r > 0 else "—"),

                        "TL": f"{tlr}/{tlt}" if tlt > 0 else (str(tlr) if tlr > 0 else "—"),

                        "RIM": ro + rd,

                        "ASS": ass,

                        "EFF": eff,

                        "PM": pm,

                    }

                )



    agg_list = []

    for rec in player_map.values():

        pg = rec["PG"]

        rec["RIM_TOT"] = rec["RIM_O"] + rec["RIM_D"]

        rec["PPG"] = round(rec["PUN"] / pg, 1) if pg > 0 else 0.0

        rec["RPG"] = round(rec["RIM_TOT"] / pg, 1) if pg > 0 else 0.0

        rec["APG"] = round(rec["ASS"] / pg, 1) if pg > 0 else 0.0

        rec["MPG"] = round(rec["MIN_TOT"] / pg, 1) if pg > 0 else 0.0

        rec["EFF_G"] = round(rec["EFF"] / pg, 1) if pg > 0 else 0.0

        rec["2PT_PCT"] = round((rec["2PT_R"] / rec["2PT_T"]) * 100) if rec["2PT_T"] > 0 else 0

        rec["3PT_PCT"] = round((rec["3PT_R"] / rec["3PT_T"]) * 100) if rec["3PT_T"] > 0 else 0

        rec["TL_PCT"] = round((rec["TL_R"] / rec["TL_T"]) * 100) if rec["TL_T"] > 0 else 0

        agg_list.append(rec)



    agg_list.sort(key=lambda x: (-x["PUN"], -x["PPG"], x["Giocatore"]))

    return agg_list, match_logs





def _render_player_detail_card(

    player_rec: dict,

    team_name: str,

    logo_html_map: dict[str, str],

) -> None:

    """Scheda giocatore completa con log partite nel formato calendario ufficiale."""

    team_logo_src = logo_html_map.get(f"raw_src::{team_name}", "")

    team_logo_tag = f'<img src="{team_logo_src}" alt="" />' if team_logo_src else "<span>🏀</span>"

    num_badge = (

        f'<span class="pm-jersey-tag">#{player_rec["NUM"]}</span>'

        if str(player_rec.get("NUM", "")).strip() != ""

        else ""

    )



    hero_html = (

        f'<div class="pm-hero-card">'

        f'<div>'

        f'<div class="pm-name-title">{num_badge}{player_rec["Giocatore"]}</div>'

        f'<div class="pm-team-sub">{team_logo_tag}<span>{team_name}</span></div>'

        f'</div>'

        f'<div style="text-align:right;">'

        f'<div style="font-size:10.5px;font-weight:800;color:#94a3b8;text-transform:uppercase;">Best Game</div>'

        f'<div style="font-size:20px;font-weight:900;color:#4ade80;">{player_rec["MAX_PUN"]} PT</div>'

        f'</div>'

        f'</div>'

    )



    kpi_html = (

        f'<div class="pm-kpi-grid">'

        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Presenze / Quintetto</div><div class="pm-kpi-val">{player_rec["PG"]} ({player_rec["SF"]} SF)</div></div>'

        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Media Punti</div><div class="pm-kpi-val gold">{player_rec["PPG"]:.1f}</div></div>'

        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Punti Totali</div><div class="pm-kpi-val">{player_rec["PUN"]}</div></div>'

        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Minuti / Gara</div><div class="pm-kpi-val">{player_rec["MPG"]:.1f}</div></div>'

        f'</div>'

    )



    extra_html = (

        f'<div class="pm-extra-bar">'

        f'<strong>Totali Stagionali:</strong> &nbsp;'

        f'Rimbalzi: <strong>{player_rec["RIM_TOT"]}</strong> ({player_rec["RPG"]:.1f}/g) &nbsp;•&nbsp; '

        f'Assist: <strong>{player_rec["ASS"]}</strong> ({player_rec["APG"]:.1f}/g) &nbsp;•&nbsp; '

        f'2PT: <strong>{player_rec["2PT_R"]}/{player_rec["2PT_T"]}</strong> ({player_rec["2PT_PCT"]}%) &nbsp;•&nbsp; '

        f'3PT: <strong>{player_rec["3PT_R"]}/{player_rec["3PT_T"]}</strong> ({player_rec["3PT_PCT"]}%) &nbsp;•&nbsp; '

        f'TL: <strong>{player_rec["TL_R"]}/{player_rec["TL_T"]}</strong> ({player_rec["TL_PCT"]}%) &nbsp;•&nbsp; '

        f'Valutazione: <strong>{player_rec["EFF"]}</strong>'

        f'</div>'

    )



    st.markdown(hero_html + kpi_html + extra_html, unsafe_allow_html=True)



    g_logs = player_rec.get("games_detail", [])

    st.markdown('<div class="pm-hist-section-title">📅 Partite Giocate (clicca per aprire il tabellino)</div>', unsafe_allow_html=True)



    if not g_logs:

        st.info("Nessuna partita registrata a referto per questo giocatore.")

        return



    cards_html = []

    for gl in reversed(g_logs):

        gid = quote(str(gl["id"]), safe="")

        casa_name = str(gl.get("casa", ""))

        trasf_name = str(gl.get("trasferta", ""))

        p_home = int(gl.get("punti_casa", 0))

        p_away = int(gl.get("punti_trasferta", 0))

        home_win = p_home > p_away

        away_win = p_away > p_home



        home_cls = "cal-side-name win" if home_win else "cal-side-name"

        away_cls = "cal-side-name win" if away_win else "cal-side-name"

        h_pts_cls = "cal-pts-win" if home_win else "cal-pts-lose"

        a_pts_cls = "cal-pts-win" if away_win else "cal-pts-lose"



        src_home = logo_html_map.get(f"raw_src::{casa_name}", "")

        src_away = logo_html_map.get(f"raw_src::{trasf_name}", "")

        logo_home = (

            f'<img class="cal-side-logo" src="{src_home}" alt="" loading="lazy" />'

            if src_home

            else '<span style="font-size:20px;">🏀</span>'

        )

        logo_away = (

            f'<img class="cal-side-logo" src="{src_away}" alt="" loading="lazy" />'

            if src_away

            else '<span style="font-size:20px;">🏀</span>'

        )

        compact_dt = _format_calendar_date_compact(str(gl.get("data", "")))

        outcome_badge = (

            '<span style="color:#4ade80;font-weight:900;">VINTA</span>'

            if gl.get("won")

            else '<span style="color:#f87171;font-weight:900;">PERSA</span>'

        )



        chips = [f'<span class="pm-stat-chip pts">🏀 {gl["PUN"]} PT</span>']

        if str(gl.get("MIN", "0")) not in ("0", "", "0:00"):

            chips.append(f'<span class="pm-stat-chip">⏱️ {gl["MIN"]}</span>')

        if str(gl.get("2PT", "—")) != "—":

            chips.append(f'<span class="pm-stat-chip">2PT: {gl["2PT"]}</span>')

        if str(gl.get("3PT", "—")) != "—":

            chips.append(f'<span class="pm-stat-chip">3PT: {gl["3PT"]}</span>')

        if str(gl.get("TL", "—")) != "—":

            chips.append(f'<span class="pm-stat-chip">TL: {gl["TL"]}</span>')

        if int(gl.get("RIM", 0)) > 0:

            chips.append(f'<span class="pm-stat-chip">RIM: {gl["RIM"]}</span>')

        if int(gl.get("ASS", 0)) > 0:

            chips.append(f'<span class="pm-stat-chip">ASS: {gl["ASS"]}</span>')

        if int(gl.get("EFF", 0)) != 0:

            chips.append(f'<span class="pm-stat-chip">VAL: {gl["EFF"]}</span>')

        if int(gl.get("PM", 0)) != 0:

            chips.append(f'<span class="pm-stat-chip">+/-: {_format_plus_minus(int(gl["PM"]))}</span>')



        cards_html.append(

            f'<a class="cal-row-link" href="?match={gid}" target="_self">'

            f'<div class="pm-game-card">'

            f'<div class="pm-game-row">'

            f'<div class="cal-round-col">'

            f'<div class="cal-round-num">Giornata {int(gl["giornata"])}</div>'

            f'<div class="cal-round-date">{compact_dt}</div>'

            f'</div>'

            f'<div class="cal-side-home">'

            f'<span class="{home_cls}">{casa_name}</span>'

            f'{logo_home}'

            f'</div>'

            f'<div class="cal-score-box">'

            f'<div class="cal-score-line">'

            f'<span class="{h_pts_cls}">{p_home}</span>'

            f' <span style="color:#64748b;">-</span> '

            f'<span class="{a_pts_cls}">{p_away}</span>'

            f'</div>'

            f'<div class="cal-state-sub">{outcome_badge}</div>'

            f'</div>'

            f'<div class="cal-side-away">'

            f'{logo_away}'

            f'<span class="{away_cls}">{trasf_name}</span>'

            f'</div>'

            f'</div>'

            f'<div class="pm-game-footer">'

            f'<div class="pm-stat-pills">{"".join(chips)}</div>'

            f'<span style="color:#93c5fd;font-weight:800;font-size:11px;">Apri tabellino →</span>'

            f'</div>'

            f'</div>'

            f'</a>'

        )



    st.markdown("".join(cards_html), unsafe_allow_html=True)





@st.dialog("📊 Scheda Giocatore e Partite Giocate", width="large")

def _open_player_modal(

    player_rec: dict,

    team_name: str,

    logo_html_map: dict[str, str],

) -> None:

    st.markdown(CALENDAR_CSS + TEAM_PAGE_CSS, unsafe_allow_html=True)

    _render_player_detail_card(player_rec, team_name, logo_html_map)





# ==========================================

# PAGINA DETTAGLIO PARTITA

# ==========================================





def render_match_detail_page(

    match_id: str,

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

    is_staff: bool,

) -> None:

    st.markdown(MATCH_DETAIL_CSS, unsafe_allow_html=True)



    m_rows = games_df[games_df["ID_Partita"] == match_id]

    if m_rows.empty:

        st.error("Partita non trovata.")

        if st.button("← Torna al Calendario"):

            st.query_params.clear()

            st.rerun()

        return



    g = m_rows.iloc[0]

    girone = str(g["Girone"])

    giornata = int(g["Giornata"])

    data_str = str(g["Data"])

    casa = str(g["Casa"])

    trasferta = str(g["Trasferta"])

    p_casa = int(g["Punti_Casa"])

    p_trasf = int(g["Punti_Trasferta"])

    stato = str(g["Stato"])

    is_played = stato.strip().lower() == "giocata"



    if st.button(f"← Torna a {girone}", key="back_from_match"):

        st.query_params.clear()

        st.rerun()



    detail = _get_match_detail(match_id)

    qh = detail["quarters_home"]

    qa = detail["quarters_away"]

    ot_h = detail["ot_home"]

    ot_a = detail["ot_away"]



    score_center = f"{p_casa} - {p_trasf}" if is_played else "VS"

    status_label = "FINALE" if is_played else "IN PROGRAMMA"



    pal_home = _get_team_palette(casa)

    pal_away = _get_team_palette(trasferta)

    hero_style = (

        f"background: linear-gradient(125deg, {_rgba(pal_home['rich_main'], 0.36)} 0%, "

        f"#0c1d34 45%, #0c1d34 55%, {_rgba(pal_away['rich_main'], 0.36)} 100%);"

        f"border-top: 3px solid {pal_home['visible_main']};"

        f"border-bottom: 3px solid {pal_away['visible_main']};"

    )

    casa_q = quote(casa, safe="")

    trasf_q = quote(trasferta, safe="")



    hero_html = (

        f'<div class="md-hero" style="{hero_style}">'

        f'<div class="md-grid">'

        f'<div class="md-team-block">'

        f'<a href="?team={casa_q}" target="_self" style="text-decoration:none;display:flex;flex-direction:column;align-items:center;gap:8px;max-width:100%;">'

        f'{logo_html_map.get(f"hero::{casa}", "")}'

        f'<div class="md-team-name">{casa}</div>'

        f'</a>'

        f'</div>'

        f'<div class="md-center">'

        f'<div class="md-date">{girone} • Giornata {giornata} • {data_str}</div>'

        f'<div class="md-score">{score_center}</div>'

        f'<div class="md-status">{status_label}</div>'

        f'</div>'

        f'<div class="md-team-block">'

        f'<a href="?team={trasf_q}" target="_self" style="text-decoration:none;display:flex;flex-direction:column;align-items:center;gap:8px;max-width:100%;">'

        f'{logo_html_map.get(f"hero::{trasferta}", "")}'

        f'<div class="md-team-name">{trasferta}</div>'

        f'</a>'

        f'</div>'

        f'</div>'

        f'</div>'

    )

    st.markdown(hero_html, unsafe_allow_html=True)



    if is_played:

        q1_h = str(qh[0]) if sum(qh) > 0 else "—"

        q2_h = str(qh[1]) if sum(qh) > 0 else "—"

        q3_h = str(qh[2]) if sum(qh) > 0 else "—"

        q4_h = str(qh[3]) if sum(qh) > 0 else "—"

        q1_a = str(qa[0]) if sum(qa) > 0 else "—"

        q2_a = str(qa[1]) if sum(qa) > 0 else "—"

        q3_a = str(qa[2]) if sum(qa) > 0 else "—"

        q4_a = str(qa[3]) if sum(qa) > 0 else "—"

        has_ot = (ot_h > 0) or (ot_a > 0)

        ot_th = "<th>OT</th>" if has_ot else ""

        ot_td_h = f"<td>{ot_h}</td>" if has_ot else ""

        ot_td_a = f"<td>{ot_a}</td>" if has_ot else ""



        res_html = (

            f'<div class="md-sec-card">'

            f'<div class="md-sec-title"><span>📋 Risultato e Parziali per Quarto</span></div>'

            f'<table class="md-res-table">'

            f'<thead><tr><th class="team-col">Squadra</th><th>1° Q</th><th>2° Q</th><th>3° Q</th><th>4° Q</th>{ot_th}<th>TOT</th></tr></thead>'

            f'<tbody>'

            f'<tr><td class="team-col">{casa}</td><td>{q1_h}</td><td>{q2_h}</td><td>{q3_h}</td><td>{q4_h}</td>{ot_td_h}<td class="tot-col">{p_casa}</td></tr>'

            f'<tr><td class="team-col">{trasferta}</td><td>{q1_a}</td><td>{q2_a}</td><td>{q3_a}</td><td>{q4_a}</td>{ot_td_a}<td class="tot-col">{p_trasf}</td></tr>'

            f'</tbody></table>'

            f'</div>'

        )

        st.markdown(res_html, unsafe_allow_html=True)



        box_home_html = _render_lba_boxscore_html(

            casa, detail["coach_home"], detail["home_players"], logo_html_map.get(f"lba::{casa}", ""), p_casa

        )

        box_away_html = _render_lba_boxscore_html(

            trasferta, detail["coach_away"], detail["away_players"], logo_html_map.get(f"lba::{trasferta}", ""), p_trasf

        )

        st.markdown(box_home_html + box_away_html, unsafe_allow_html=True)



        court_html = _render_court_formation_html(

            casa, trasferta, detail["home_players"], detail["away_players"], logo_html_map

        )

        st.markdown(

            f'<div class="md-sec-card">'

            f'<div class="md-sec-title">'

            f'<span>🏀 Formazione in Campo (Quintetto Base)</span>'

            f'<span style="font-size:11px;color:#93c5fd;font-weight:700;">Maglie Ufficiali dei Club</span>'

            f'</div>'

            f'{court_html}'

            f'</div>',

            unsafe_allow_html=True,

        )

    else:

        st.info("Partita non ancora disputata. Parziali e tabellino saranno disponibili dopo la gara.")



    hist_html = _render_recent_history_html(casa, trasferta, match_id, games_df, logo_html_map)

    st.markdown(

        f'<div class="md-sec-card">'

        f'<div class="md-sec-title"><span>🕒 Ultimi 5 Risultati in Campionato</span></div>'

        f'{hist_html}'

        f'</div>',

        unsafe_allow_html=True,

    )



    if is_staff:

        st.divider()

        with st.expander("🛠️ Staff — Modifica Risultato, Parziali e Tabellino Giocatori", expanded=not is_played):

            c1, c2, c3, c4 = st.columns([1.4, 0.8, 0.8, 1.0])

            with c1:

                new_date = st.text_input("Data e Ora", value=data_str, key=f"md_dt_{match_id}")

            with c2:

                new_p_casa = st.number_input(

                    f"Punti {casa[:16]}", min_value=0, max_value=250, value=p_casa, step=1, key=f"md_pc_{match_id}"

                )

            with c3:

                new_p_trasf = st.number_input(

                    f"Punti {trasferta[:16]}", min_value=0, max_value=250, value=p_trasf, step=1, key=f"md_pt_{match_id}"

                )

            with c4:

                new_stato = st.selectbox(

                    "Stato",

                    ["Giocata", "Da giocare"],

                    index=0 if stato.strip().lower() == "giocata" else 1,

                    key=f"md_st_{match_id}",

                )



            st.markdown("##### Parziali per Quarto & Allenatori")

            qc1, qc2 = st.columns(2)

            with qc1:

                st.caption(f"**{casa}**")

                coach_h_in = st.text_input("Coach Casa", value=detail["coach_home"], key=f"md_ch_{match_id}")

                h_cols = st.columns(5)

                qh1 = h_cols[0].number_input("1°Q C", min_value=0, max_value=80, value=qh[0], key=f"qh1_{match_id}")

                qh2 = h_cols[1].number_input("2°Q C", min_value=0, max_value=80, value=qh[1], key=f"qh2_{match_id}")

                qh3 = h_cols[2].number_input("3°Q C", min_value=0, max_value=80, value=qh[2], key=f"qh3_{match_id}")

                qh4 = h_cols[3].number_input("4°Q C", min_value=0, max_value=80, value=qh[3], key=f"qh4_{match_id}")

                oth = h_cols[4].number_input("OT C", min_value=0, max_value=60, value=ot_h, key=f"oth_{match_id}")

            with qc2:

                st.caption(f"**{trasferta}**")

                coach_a_in = st.text_input("Coach Ospite", value=detail["coach_away"], key=f"md_ca_{match_id}")

                a_cols = st.columns(5)

                qa1 = a_cols[0].number_input("1°Q O", min_value=0, max_value=80, value=qa[0], key=f"qa1_{match_id}")

                qa2 = a_cols[1].number_input("2°Q O", min_value=0, max_value=80, value=qa[1], key=f"qa2_{match_id}")

                qa3 = a_cols[2].number_input("3°Q O", min_value=0, max_value=80, value=qa[2], key=f"qa3_{match_id}")

                qa4 = a_cols[3].number_input("4°Q O", min_value=0, max_value=80, value=qa[3], key=f"qa4_{match_id}")

                ota = a_cols[4].number_input("OT O", min_value=0, max_value=60, value=ot_a, key=f"ota_{match_id}")



            editor_col_cfg = {

                "Giocatore": st.column_config.TextColumn("Giocatore", width="medium"),

                "NUM": st.column_config.TextColumn("N°", width="small", help="Numero maglia: 0, 00, 1..99"),

                "PUN": st.column_config.NumberColumn("PUN", min_value=0, max_value=120, step=1),

                "MIN": st.column_config.TextColumn("MIN", width="small"),

                "SF": st.column_config.CheckboxColumn("SF"),

                "F_C": st.column_config.NumberColumn("FC", min_value=0, max_value=5, step=1),

                "F_S": st.column_config.NumberColumn("FS", min_value=0, max_value=20, step=1),

                "2PT_R": st.column_config.NumberColumn("2R", min_value=0, max_value=50, step=1),

                "2PT_T": st.column_config.NumberColumn("2T", min_value=0, max_value=50, step=1),

                "SC": st.column_config.NumberColumn("SC", min_value=0, max_value=20, step=1),

                "3PT_R": st.column_config.NumberColumn("3R", min_value=0, max_value=40, step=1),

                "3PT_T": st.column_config.NumberColumn("3T", min_value=0, max_value=40, step=1),

                "TL_R": st.column_config.NumberColumn("TLR", min_value=0, max_value=40, step=1),

                "TL_T": st.column_config.NumberColumn("TLT", min_value=0, max_value=40, step=1),

                "RIM_O": st.column_config.NumberColumn("RO", min_value=0, max_value=40, step=1),

                "RIM_D": st.column_config.NumberColumn("RD", min_value=0, max_value=40, step=1),

                "ST_D": st.column_config.NumberColumn("STD", min_value=0, max_value=20, step=1),

                "ST_S": st.column_config.NumberColumn("STS", min_value=0, max_value=20, step=1),

                "PAL_P": st.column_config.NumberColumn("PP", min_value=0, max_value=30, step=1),

                "PAL_R": st.column_config.NumberColumn("PR", min_value=0, max_value=30, step=1),

                "ASS": st.column_config.NumberColumn("ASS", min_value=0, max_value=30, step=1),

                "EFF": st.column_config.NumberColumn("EFF", min_value=-50, max_value=120, step=1),

                "PM": st.column_config.NumberColumn("+/-", min_value=-80, max_value=80, step=1),

            }



            st.markdown(f"##### Tabellino Giocatori — {casa}")

            df_home_ed = st.data_editor(

                _players_to_editor_df(detail["home_players"]),

                num_rows="dynamic",

                use_container_width=True,

                column_config=editor_col_cfg,

                key=f"ed_home_{match_id}",

            )



            st.markdown(f"##### Tabellino Giocatori — {trasferta}")

            df_away_ed = st.data_editor(

                _players_to_editor_df(detail["away_players"]),

                num_rows="dynamic",

                use_container_width=True,

                column_config=editor_col_cfg,

                key=f"ed_away_{match_id}",

            )



            if st.button("💾 Salva Tutto su GitHub", key=f"save_all_md_{match_id}", type="primary"):

                ok_ov, msg_ov, new_ov = save_game_override_persistent(

                    match_id,

                    {

                        "Data": new_date.strip(),

                        "Punti_Casa": int(new_p_casa),

                        "Punti_Trasferta": int(new_p_trasf),

                        "Stato": new_stato,

                    },

                )

                st.session_state["game_overrides"] = new_ov



                detail_payload = {

                    "coach_home": coach_h_in.strip(),

                    "coach_away": coach_a_in.strip(),

                    "quarters_home": [int(qh1), int(qh2), int(qh3), int(qh4)],

                    "quarters_away": [int(qa1), int(qa2), int(qa3), int(qa4)],

                    "ot_home": int(oth),

                    "ot_away": int(ota),

                    "home_players": _editor_df_to_players(df_home_ed),

                    "away_players": _editor_df_to_players(df_away_ed),

                }

                ok_det, msg_det, new_store = save_match_detail_persistent(match_id, detail_payload)

                st.session_state["match_details_store"] = new_store



                if ok_ov and ok_det:

                    st.success("Risultato, parziali e tabellini salvati su GitHub!")

                    st.rerun()

                else:

                    st.warning(f"{msg_ov} | {msg_det}")





# ==========================================

# PAGINA DETTAGLIO SQUADRA

# ==========================================





def render_team_detail_page(

    team_name: str,

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

) -> None:

    st.markdown(STANDINGS_CSS + MATCH_DETAIL_CSS + TEAM_PAGE_CSS, unsafe_allow_html=True)



    girone = _find_team_girone(team_name)

    if not girone:

        st.error("Squadra non trovata.")

        if st.button("← Torna alle Classifiche"):

            st.query_params.clear()

            st.rerun()

        return



    if st.button(f"← Torna a {girone}", key="back_from_team"):

        st.query_params.clear()

        st.rerun()



    standings = compute_standings(girone, games_df, apply_custom_order=True)

    team_row = next((r for r in standings if r["squadra"] == team_name), None)

    pos = next((i for i, r in enumerate(standings, start=1) if r["squadra"] == team_name), 0)



    pal = _get_team_palette(team_name)

    hero_style = (

        f"background: linear-gradient(125deg, {_rgba(pal['rich_main'], 0.42)} 0%, #09182b 65%, #0d2240 100%);"

        f"border-left: 6px solid {pal['visible_main']};"

        f"border-bottom: 2px solid {pal['visible_accent']};"

    )

    logo_src = logo_html_map.get(f"raw_src::{team_name}", "")

    logo_img = (

        f'<div class="md-logo-box"><img src="{logo_src}" alt="{team_name}" /></div>'

        if logo_src

        else '<div class="md-logo-box"><span style="font-size:32px;">🏀</span></div>'

    )

    st.markdown(

        f'<div class="team-hero" style="{hero_style}">'

        f'{logo_img}'

        f'<div><div class="team-hero-title">{team_name}</div>'

        f'<div class="team-hero-sub">{girone} • {pos}° in Classifica • Colori: {pal["label"]}</div></div>'

        f'</div>',

        unsafe_allow_html=True,

    )



    if team_row:

        diff_str = f"+{team_row['diff']}" if team_row["diff"] > 0 else str(team_row["diff"])

        st.markdown(

            f'<div class="kpi-grid">'

            f'<div class="kpi-card"><div class="kpi-label">Punti</div><div class="kpi-val">{team_row["pts"]}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Record</div><div class="kpi-val">{team_row["w"]}V - {team_row["l"]}P</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">PF / Gara</div><div class="kpi-val">{team_row["pf_g"]:.1f}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">PS / Gara</div><div class="kpi-val">{team_row["ps_g"]:.1f}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Casa</div><div class="kpi-val">{team_row["home_w"]}-{team_row["home_l"]}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Trasferta</div><div class="kpi-val">{team_row["away_w"]}-{team_row["away_l"]}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Differenza</div><div class="kpi-val">{diff_str}</div></div>'

            f'</div>',

            unsafe_allow_html=True,

        )



    player_aggs, match_logs = _compute_team_player_aggregates(team_name, games_df)



    # Apertura automatica pop-up giocatore se passato da query param ?player=...

    selected_player_qp = st.query_params.get("player", "")

    if selected_player_qp and player_aggs:

        target_rec = next(

            (p for p in player_aggs if p["Giocatore"].lower() == str(selected_player_qp).strip().lower()),

            None,

        )

        if target_rec:

            _open_player_modal(target_rec, team_name, logo_html_map)

            if st.button("✖ Chiudi Scheda Giocatore", key="close_player_qp_btn"):

                st.query_params["team"] = team_name

                if "player" in st.query_params:

                    del st.query_params["player"]

                st.rerun()



    # Tabella Roster & Statistiche Individuali Giocatori

    st.markdown("### 👥 Roster e Statistiche Individuali")

    if not player_aggs:

        st.info("Nessun dato individuale disponibile: inserisci i tabellini nelle partite disputate per visualizzare le statistiche dei giocatori.")

    else:

        ctrl1, ctrl2 = st.columns([1.4, 2.2])

        with ctrl1:

            stat_mode = st.radio(

                "Visualizza valori",

                ["Totali Stagionali", "Medie a Partita"],

                horizontal=True,

                key=f"tp_stat_mode_{team_name}",

            )

        with ctrl2:

            sort_choice = st.selectbox(

                "Ordina roster per",

                [

                    "Punti Totali",

                    "Media Punti (PT/G)",

                    "Numero Maglia",

                    "Rimbalzi Totali",

                    "Assist",

                    "Triple Segnate (3PT)",

                    "Valutazione (EFF)",

                    "Nome Giocatore (A-Z)",

                ],

                index=0,

                key=f"tp_sort_{team_name}",

            )



        sorted_players = list(player_aggs)

        if sort_choice == "Media Punti (PT/G)":

            sorted_players.sort(key=lambda x: (-x["PPG"], -x["PUN"], x["Giocatore"]))

        elif sort_choice == "Numero Maglia":

            sorted_players.sort(key=lambda x: (_jersey_sort_key(x["NUM"]), x["Giocatore"]))

        elif sort_choice == "Rimbalzi Totali":

            sorted_players.sort(key=lambda x: (-x["RIM_TOT"], -x["PUN"]))

        elif sort_choice == "Assist":

            sorted_players.sort(key=lambda x: (-x["ASS"], -x["PUN"]))

        elif sort_choice == "Triple Segnate (3PT)":

            sorted_players.sort(key=lambda x: (-x["3PT_R"], -x["PUN"]))

        elif sort_choice == "Valutazione (EFF)":

            sorted_players.sort(key=lambda x: (-x["EFF"], -x["PUN"]))

        elif sort_choice == "Nome Giocatore (A-Z)":

            sorted_players.sort(key=lambda x: x["Giocatore"].lower())



        is_avg = stat_mode == "Medie a Partita"

        t_rows = []

        team_q = quote(team_name, safe="")

        for p in sorted_players:

            p_q = quote(p["Giocatore"], safe="")

            num_disp = _format_jersey_display(p["NUM"], "—")

            pts_val = f"{p['PPG']:.1f}" if is_avg else str(p["PUN"])

            min_val = f"{p['MPG']:.1f}" if is_avg else (f"{round(p['MIN_TOT'])}'" if p["MIN_TOT"] > 0 else "—")

            rim_val = f"{p['RPG']:.1f}" if is_avg else str(p["RIM_TOT"])

            ass_val = f"{p['APG']:.1f}" if is_avg else str(p["ASS"])

            eff_val = f"{p['EFF_G']:.1f}" if is_avg else str(p["EFF"])

            t2_str = f"{p['2PT_R']}/{p['2PT_T']} ({p['2PT_PCT']}%)" if p["2PT_T"] > 0 else (str(p["2PT_R"]) if p["2PT_R"] > 0 else "—")

            t3_str = f"{p['3PT_R']}/{p['3PT_T']} ({p['3PT_PCT']}%)" if p["3PT_T"] > 0 else (str(p["3PT_R"]) if p["3PT_R"] > 0 else "—")

            tl_str = f"{p['TL_R']}/{p['TL_T']} ({p['TL_PCT']}%)" if p["TL_T"] > 0 else (str(p["TL_R"]) if p["TL_R"] > 0 else "—")



            t_rows.append(

                f"<tr>"

                f"<td class='num-col'>{num_disp}</td>"

                f"<td class='name-col'><a class='tp-player-link' href='?team={team_q}&player={p_q}' target='_self'>{p['Giocatore']}</a></td>"

                f"<td>{p['PG']}</td>"

                f"<td>{p['SF']}</td>"

                f"<td>{min_val}</td>"

                f"<td class='pts-col'>{pts_val}</td>"

                f"<td>{p['MAX_PUN']}</td>"

                f"<td>{t2_str}</td>"

                f"<td>{t3_str}</td>"

                f"<td>{tl_str}</td>"

                f"<td>{rim_val}</td>"

                f"<td>{ass_val}</td>"

                f"<td>{eff_val}</td>"

                f"</tr>"

            )



        pts_col_lbl = "PT/G" if is_avg else "PT"

        min_col_lbl = "MIN/G" if is_avg else "MIN"

        rim_col_lbl = "RIM/G" if is_avg else "RIM"

        ass_col_lbl = "ASS/G" if is_avg else "ASS"

        eff_col_lbl = "VAL/G" if is_avg else "VAL"



        table_html = (

            f'<div class="tp-stats-card">'

            f'<div class="tp-stats-head">'

            f'<span>📊 Tabella Statistiche Squadra ({stat_mode})</span>'

            f'<span style="font-size:11px;color:#fbbf24;font-weight:700;">Clicca sul nome di un giocatore per aprire la sua scheda</span>'

            f'</div>'

            f'<div class="tp-table-wrap">'

            f'<table class="tp-stats-table">'

            f'<thead><tr>'

            f'<th>N°</th><th class="left-col">Giocatore</th><th>PG</th><th>SF</th>'

            f'<th>{min_col_lbl}</th><th class="hi-col">{pts_col_lbl}</th><th>MAX</th>'

            f'<th>2PT</th><th>3PT</th><th>TL</th>'

            f'<th>{rim_col_lbl}</th><th>{ass_col_lbl}</th><th>{eff_col_lbl}</th>'

            f'</tr></thead>'

            f'<tbody>{"".join(t_rows)}</tbody>'

            f'</table></div></div>'

        )

        st.markdown(table_html, unsafe_allow_html=True)



        # Bottone rapido per aprire la scheda pop-up di un giocatore anche senza ricaricare URL

        with st.container():

            qp_c1, qp_c2 = st.columns([2.2, 1.0])

            with qp_c1:

                chosen_p_name = st.selectbox(

                    "Seleziona un giocatore per aprire subito la scheda dettagliata",

                    [f"{_format_jersey_display(p['NUM'], '') + ' ' if _format_jersey_display(p['NUM'], '') else ''}{p['Giocatore']} ({p['PUN']} PT in {p['PG']} gare)" for p in sorted_players],

                    index=0,

                    key=f"quick_modal_sel_{team_name}",

                )

            with qp_c2:

                st.markdown("<div style='height:26px;'></div>", unsafe_allow_html=True)

                if st.button("📋 Apri Scheda Giocatore", key=f"open_modal_btn_{team_name}", use_container_width=True):

                    sel_idx = [

                        f"{_format_jersey_display(p['NUM'], '') + ' ' if _format_jersey_display(p['NUM'], '') else ''}{p['Giocatore']} ({p['PUN']} PT in {p['PG']} gare)"

                        for p in sorted_players

                    ].index(chosen_p_name)

                    _open_player_modal(sorted_players[sel_idx], team_name, logo_html_map)



    # Analisi Avanzata Squadra

    st.markdown("### 📈 Analisi Avanzata Squadra")

    if not match_logs:

        st.info("Nessuna partita disputata finora per elaborare i grafici avanzati.")

    else:

        tab_trend, tab_quarters, tab_home_away = st.tabs(

            ["📉 Andamento Punti & Differenziale", "⏱️ Rendimento per Quarto", "🏠 Confronto Casa vs Trasferta"]

        )



        with tab_trend:

            trend_df = pd.DataFrame(

                [

                    {

                        "Giornata": f"G{m['giornata']} vs {m['opp'][:14]}",

                        "Punti Fatti": m["t_pts"],

                        "Punti Subiti": m["o_pts"],

                        "Differenziale": m["t_pts"] - m["o_pts"],

                    }

                    for m in match_logs

                ]

            ).set_index("Giornata")

            st.line_chart(trend_df[["Punti Fatti", "Punti Subiti"]], use_container_width=True, height=260)

            st.bar_chart(trend_df[["Differenziale"]], use_container_width=True, height=200)



        with tab_quarters:

            q_logs = [m for m in match_logs if sum(m["t_q"]) > 0 or sum(m["o_q"]) > 0]

            if not q_logs:

                st.info("Parziali per quarto non ancora disponibili per le partite giocate da questa squadra.")

            else:

                q_pf = [round(sum(m["t_q"][i] for m in q_logs) / len(q_logs), 1) for i in range(4)]

                q_ps = [round(sum(m["o_q"][i] for m in q_logs) / len(q_logs), 1) for i in range(4)]

                q_df = pd.DataFrame(

                    {

                        "Quarto": ["1° Quarto", "2° Quarto", "3° Quarto", "4° Quarto"],

                        "Media Punti Fatti": q_pf,

                        "Media Punti Subiti": q_ps,

                        "Differenziale Medio": [round(q_pf[i] - q_ps[i], 1) for i in range(4)],

                    }

                ).set_index("Quarto")

                st.bar_chart(q_df[["Media Punti Fatti", "Media Punti Subiti"]], use_container_width=True, height=260)

                st.dataframe(q_df.reset_index(), use_container_width=True, hide_index=True)



        with tab_home_away:

            h_logs = [m for m in match_logs if m["is_home"]]

            a_logs = [m for m in match_logs if not m["is_home"]]

            ha_rows = []

            if h_logs:

                ha_rows.append(

                    {

                        "Contesto": "Casa",

                        "Gare": len(h_logs),

                        "Vittorie": sum(1 for m in h_logs if m["won"]),

                        "PF / Gara": round(sum(m["t_pts"] for m in h_logs) / len(h_logs), 1),

                        "PS / Gara": round(sum(m["o_pts"] for m in h_logs) / len(h_logs), 1),

                    }

                )

            if a_logs:

                ha_rows.append(

                    {

                        "Contesto": "Trasferta",

                        "Gare": len(a_logs),

                        "Vittorie": sum(1 for m in a_logs if m["won"]),

                        "PF / Gara": round(sum(m["t_pts"] for m in a_logs) / len(a_logs), 1),

                        "PS / Gara": round(sum(m["o_pts"] for m in a_logs) / len(a_logs), 1),

                    }

                )

            if ha_rows:

                ha_df = pd.DataFrame(ha_rows)

                st.dataframe(ha_df, use_container_width=True, hide_index=True)

                st.bar_chart(ha_df.set_index("Contesto")[["PF / Gara", "PS / Gara"]], use_container_width=True, height=230)



    team_games = games_df[

        (games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name)

    ].sort_values(by=["Giornata", "ID_Partita"])



    st.markdown("### 📅 Calendario e Risultati della Squadra")

    render_calendar_list(team_games, logo_html_map, context_label=f"Calendario {team_name}")





# ==========================================

# PAGINA SCOUTING AVVERSARIO

# ==========================================





def _compute_team_scouting_profile(team_name: str, games_df: pd.DataFrame) -> dict:

    """Calcola metriche tecniche avanzate di scouting per una squadra."""

    girone = _find_team_girone(team_name) or ""

    standings = compute_standings(girone, games_df, apply_custom_order=True) if girone else []

    st_row = next((r for r in standings if r["squadra"] == team_name), None)

    pos = next((i for i, r in enumerate(standings, start=1) if r["squadra"] == team_name), 0)



    player_aggs, match_logs = _compute_team_player_aggregates(team_name, games_df)



    # Analisi per quarto

    q_logs = [m for m in match_logs if sum(m["t_q"]) > 0 or sum(m["o_q"]) > 0]

    q_pf = [round(sum(m["t_q"][i] for m in q_logs) / len(q_logs), 1) for i in range(4)] if q_logs else [0.0] * 4

    q_ps = [round(sum(m["o_q"][i] for m in q_logs) / len(q_logs), 1) for i in range(4)] if q_logs else [0.0] * 4

    q_diff = [round(q_pf[i] - q_ps[i], 1) for i in range(4)]



    # Produzione Quintetto vs Panchina e quintetto più utilizzato

    starter_pts = 0

    bench_pts = 0

    total_logged_pts = 0

    starter_appearances: dict[str, dict] = {}

    lineup_counts: dict[tuple[str, ...], int] = {}



    for m in match_logs:

        p_list = m.get("players", [])

        if not p_list:

            continue

        starters = _extract_starters_from_players(p_list)

        starter_names_clean = []

        starter_raw_set = {str(s.get("Giocatore", "")) for s in starters}



        for p in p_list:

            raw_n = str(p.get("Giocatore", "")).strip()

            clean_n = re.sub(r"^\s*#?(00|\d{1,2})\b\s*", "", raw_n)

            clean_n = re.sub(r"\s*\(N\.?E\.?\)", "", clean_n, flags=re.IGNORECASE).strip()

            pun = int(p.get("PUN", 0))

            total_logged_pts += pun

            if raw_n in starter_raw_set:

                starter_pts += pun

                if clean_n:

                    starter_names_clean.append(clean_n)

                    rec = starter_appearances.setdefault(

                        clean_n,

                        {

                            "Giocatore": clean_n,

                            "NUM": _extract_jersey_number(raw_n, p.get("NUM")),

                            "starts": 0,

                        },

                    )

                    rec["starts"] += 1

                    if not rec["NUM"]:

                        rec["NUM"] = _extract_jersey_number(raw_n, p.get("NUM"))

            else:

                bench_pts += pun



        if len(starter_names_clean) == 5:

            lu_key = tuple(sorted(starter_names_clean))

            lineup_counts[lu_key] = lineup_counts.get(lu_key, 0) + 1



    starter_share = round((starter_pts / total_logged_pts) * 100, 1) if total_logged_pts > 0 else 0.0

    bench_share = round(100.0 - starter_share, 1) if total_logged_pts > 0 else 0.0



    # Arricchisci i top starter con le medie stagionali

    agg_by_name = {p["Giocatore"]: p for p in player_aggs}

    probable_starters = sorted(

        starter_appearances.values(),

        key=lambda x: (-x["starts"], -agg_by_name.get(x["Giocatore"], {}).get("PPG", 0.0)),

    )[:5]

    for st_item in probable_starters:

        full_p = agg_by_name.get(st_item["Giocatore"], {})

        st_item["PPG"] = full_p.get("PPG", 0.0)

        st_item["PG"] = full_p.get("PG", st_item["starts"])



    most_used_lineup = None

    most_used_lineup_count = 0

    if lineup_counts:

        most_used_lineup, most_used_lineup_count = max(lineup_counts.items(), key=lambda kv: kv[1])



    # Top tiri da 3 e tiratori liberi

    top_3pt = sorted([p for p in player_aggs if p["3PT_R"] > 0], key=lambda x: (-x["3PT_R"], -x["3PT_PCT"]))[:3]

    top_ft = sorted([p for p in player_aggs if p["TL_T"] > 0], key=lambda x: (-x["TL_T"], -x["TL_PCT"]))[:3]



    # Margini vittoria/sconfitta

    win_margins = [m["t_pts"] - m["o_pts"] for m in match_logs if m["won"]]

    loss_margins = [m["o_pts"] - m["t_pts"] for m in match_logs if not m["won"]]

    avg_win_margin = round(sum(win_margins) / len(win_margins), 1) if win_margins else 0.0

    avg_loss_margin = round(sum(loss_margins) / len(loss_margins), 1) if loss_margins else 0.0



    return {

        "squadra": team_name,

        "girone": girone,

        "pos": pos,

        "st_row": st_row,

        "player_aggs": player_aggs,

        "match_logs": match_logs,

        "q_logs_count": len(q_logs),

        "q_pf": q_pf,

        "q_ps": q_ps,

        "q_diff": q_diff,

        "starter_pts": starter_pts,

        "bench_pts": bench_pts,

        "starter_share": starter_share,

        "bench_share": bench_share,

        "probable_starters": probable_starters,

        "most_used_lineup": most_used_lineup,

        "most_used_lineup_count": most_used_lineup_count,

        "top_3pt": top_3pt,

        "top_ft": top_ft,

        "avg_win_margin": avg_win_margin,

        "avg_loss_margin": avg_loss_margin,

    }





def _generate_tactical_keys(our_prof: dict, opp_prof: dict) -> list[tuple[str, str]]:

    """Genera consigli tattici automatici per lo staff basati sui numeri reali delle due squadre."""

    keys: list[tuple[str, str]] = []

    our_row = our_prof.get("st_row") or {}

    opp_row = opp_prof.get("st_row") or {}

    opp_name = opp_prof["squadra"]

    our_name = our_prof["squadra"]



    if our_row and opp_row and our_row.get("p", 0) > 0 and opp_row.get("p", 0) > 0:

        if opp_row["pf_g"] >= 74.0:

            keys.append(

                (

                    "🔥 Ritmo e Transizione Difensiva",

                    f"{opp_name} viaggia a **{opp_row['pf_g']:.1f} punti/gara** (attacco ad alto ritmo). "

                    f"Priorità assoluta al rientro difensivo, controllo del rimbalzo e limitazione dei tiri nei primi 8 secondi dell'azione.",

                )

            )

        elif opp_row["ps_g"] <= 62.0:

            keys.append(

                (

                    "🛡️ Attacco contro Difesa Schierata",

                    f"{opp_name} concede appena **{opp_row['ps_g']:.1f} punti/gara**. "

                    f"Evitare forzature nei primi secondi e cercare vantaggi dal ribaltamento di lato e dai tagli dal lato debole.",

                )

            )



        if our_row["pf_g"] > opp_row["ps_g"] + 4:

            keys.append(

                (

                    "⚡ Vantaggio Offensivo",

                    f"La nostra media punti (**{our_row['pf_g']:.1f} PT/G**) supera di **{our_row['pf_g'] - opp_row['ps_g']:.1f} pt** "

                    f"quanto concede mediamente {opp_name} (**{opp_row['ps_g']:.1f} PS/G**): alzare i possessi può spezzare l'inerzia.",

                )

            )



    if opp_prof["q_logs_count"] > 0:

        best_q_idx = max(range(4), key=lambda i: opp_prof["q_diff"][i])

        worst_q_idx = min(range(4), key=lambda i: opp_prof["q_diff"][i])

        if opp_prof["q_diff"][best_q_idx] > 1.5:

            keys.append(

                (

                    f"⏱️ Attenzione al {best_q_idx + 1}° Quarto Avversario",

                    f"Il **{best_q_idx + 1}° quarto** è il parziale migliore di {opp_name} "

                    f"(differenziale medio **+{opp_prof['q_diff'][best_q_idx]:.1f} pt**, {opp_prof['q_pf'][best_q_idx]:.1f} fatti vs {opp_prof['q_ps'][best_q_idx]:.1f} subiti).",

                )

            )

        if opp_prof["q_diff"][worst_q_idx] < -1.5:

            keys.append(

                (

                    f"🎯 Finestra per l'Allungo nel {worst_q_idx + 1}° Quarto",

                    f"Nel **{worst_q_idx + 1}° quarto** {opp_name} soffre maggiormente "

                    f"(saldo medio **{opp_prof['q_diff'][worst_q_idx]:.1f} pt**): momento ideale per alzare la pressione difensiva.",

                )

            )



    if opp_prof["starter_share"] >= 72.0:

        keys.append(

            (

                "🔋 Rotazioni Cortissime & Falli",

                f"Il quintetto base di {opp_name} produce il **{opp_prof['starter_share']:.1f}%** dei punti totali "

                f"(solo **{opp_prof['bench_share']:.1f}%** dalla panchina). Attaccare dal palleggio i loro titolari per caricarli di falli può essere decisivo.",

            )

        )

    elif opp_prof["bench_share"] >= 38.0 and opp_prof["bench_pts"] > 0:

        keys.append(

            (

                "🪑 Impatto della Second Unit Avversaria",

                f"La panchina di {opp_name} porta in dote il **{opp_prof['bench_share']:.1f}%** del fatturato offensivo: "

                f"mantenere alta l'intensità difensiva anche durante le rotazioni.",

            )

        )



    if opp_prof["top_3pt"]:

        sniper = opp_prof["top_3pt"][0]

        keys.append(

            (

                "🎯 Perimetro & Close-Out",

                f"Sorvegliato speciale dall'arco: **{sniper['Giocatore']}** ({sniper['3PT_R']} triple segnate). "

                f"Negare ricezioni comode sul perimetro e contestare ogni uscita dai blocchi.",

            )

        )



    if not keys:

        keys.append(

            (

                "📋 Piano Partita Equilibrato",

                f"Confronto bilanciato tra {our_name} e {opp_name}: controllo dei rimbalzi difensivi, gestione delle palle perse "

                f"e disciplina nei finali punto a punto saranno i fattori determinanti.",

            )

        )



    return keys[:4]





def render_scouting_page(

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

    is_staff: bool,

) -> None:

    st.markdown(STANDINGS_CSS + MATCH_DETAIL_CSS + TEAM_PAGE_CSS + SCOUTING_CSS, unsafe_allow_html=True)



    st.markdown(

        '<div class="topbar-card" style="background: linear-gradient(120deg, #0b1b33 0%, #16335e 55%, #1e40af 100%);">'

        '<div class="topbar-title">🔍 Scouting &amp; Match Analysis</div>'

        '<div class="topbar-sub">Analisi dettagliata degli avversari • Confronto diretto con AGS DIL. TORITTO • Tendenze e Quintetti</div>'

        '</div>',

        unsafe_allow_html=True,

    )



    if not is_staff:

        st.info("ℹ️ Sezione consultabile liberamente con tutti i dati statistici aggiornati dal campionato.")



    # Selettori Girone e Squadre da confrontare

    all_gironi = ["Girone A", "Girone B", "Girone C"]

    s_c1, s_c2, s_c3 = st.columns([1.0, 1.5, 1.5])

    with s_c1:

        scout_girone = st.selectbox("Girone Avversario", all_gironi, index=0, key="scout_girone_sel")



    teams_in_g = [t["squadra"] for t in GIRONI_TEAMS[scout_girone]]

    default_opp_idx = 0

    for idx_t, sq_name in enumerate(teams_in_g):

        if sq_name != HIGHLIGHT_TEAM:

            default_opp_idx = idx_t

            break



    with s_c2:

        opp_team = st.selectbox(

            "Squadra Avversaria da Analizzare",

            teams_in_g,

            index=default_opp_idx,

            key="scout_opp_sel",

        )



    all_teams_flat = [t["squadra"] for g_items in GIRONI_TEAMS.values() for t in g_items]

    default_ref_idx = all_teams_flat.index(HIGHLIGHT_TEAM) if HIGHLIGHT_TEAM in all_teams_flat else 0

    with s_c3:

        ref_team = st.selectbox(

            "Confronta con (Squadra Riferimento)",

            all_teams_flat,

            index=default_ref_idx,

            key="scout_ref_sel",

        )



    opp_prof = _compute_team_scouting_profile(opp_team, games_df)

    ref_prof = _compute_team_scouting_profile(ref_team, games_df)



    # Banner Hero Head-to-Head

    pal_ref = _get_team_palette(ref_team)

    pal_opp = _get_team_palette(opp_team)

    ref_row = ref_prof.get("st_row") or {"pts": 0, "w": 0, "l": 0, "pf_g": 0.0, "ps_g": 0.0, "diff": 0}

    opp_row = opp_prof.get("st_row") or {"pts": 0, "w": 0, "l": 0, "pf_g": 0.0, "ps_g": 0.0, "diff": 0}



    h2h_games = games_df[

        ((games_df["Casa"] == ref_team) & (games_df["Trasferta"] == opp_team))

        | ((games_df["Casa"] == opp_team) & (games_df["Trasferta"] == ref_team))

    ].sort_values(by=["Giornata", "ID_Partita"])



    next_h2h = h2h_games[h2h_games["Stato"].astype(str).str.strip().str.lower() != "giocata"]

    if not next_h2h.empty:

        ng = next_h2h.iloc[0]

        h2h_badge_txt = f"PROSSIMO INCROCIO: Giornata {int(ng['Giornata'])} • {ng['Data']}"

    elif not h2h_games.empty:

        lg = h2h_games.iloc[-1]

        h2h_badge_txt = f"ULTIMO INCROCIO (G{int(lg['Giornata'])}): {lg['Casa']} {int(lg['Punti_Casa'])}-{int(lg['Punti_Trasferta'])} {lg['Trasferta']}"

    else:

        h2h_badge_txt = "CONFRONTO INTER-GIRONE"



    hero_h2h_style = (

        f"background: linear-gradient(125deg, {_rgba(pal_ref['rich_main'], 0.38)} 0%, "

        f"#0b172a 48%, #0b172a 52%, {_rgba(pal_opp['rich_main'], 0.38)} 100%);"

        f"border-top: 3px solid {pal_ref['visible_main']};"

        f"border-bottom: 3px solid {pal_opp['visible_main']};"

    )

    ref_q = quote(ref_team, safe="")

    opp_q = quote(opp_team, safe="")



    st.markdown(

        f'<div class="md-hero" style="{hero_h2h_style}">'

        f'<div class="md-grid">'

        f'<div class="md-team-block">'

        f'<a href="?team={ref_q}" target="_self" style="text-decoration:none;display:flex;flex-direction:column;align-items:center;gap:8px;">'

        f'{logo_html_map.get(f"hero::{ref_team}", "")}'

        f'<div class="md-team-name">{ref_team}</div>'

        f'<div style="font-size:11.5px;font-weight:800;color:#93c5fd;">{ref_prof["pos"]}° • {ref_row["pts"]} PT ({ref_row["w"]}V-{ref_row["l"]}P)</div>'

        f'</a></div>'

        f'<div class="md-center">'

        f'<div class="md-date" style="color:#fbbf24;">{h2h_badge_txt}</div>'

        f'<div class="md-score" style="font-size:32px;">HEAD TO HEAD</div>'

        f'<div class="md-status">REPORT TECNICO PRE-GARA</div>'

        f'</div>'

        f'<div class="md-team-block">'

        f'<a href="?team={opp_q}" target="_self" style="text-decoration:none;display:flex;flex-direction:column;align-items:center;gap:8px;">'

        f'{logo_html_map.get(f"hero::{opp_team}", "")}'

        f'<div class="md-team-name">{opp_team}</div>'

        f'<div style="font-size:11.5px;font-weight:800;color:#93c5fd;">{opp_prof["pos"]}° • {opp_row["pts"]} PT ({opp_row["w"]}V-{opp_row["l"]}P)</div>'

        f'</a></div>'

        f'</div></div>',

        unsafe_allow_html=True,

    )



    # 4 Card KPI Confronto Diretto

    def _duel_card(title: str, v_ref: float, v_opp: float, higher_is_better: bool = True, suffix: str = "") -> str:

        ref_better = (v_ref > v_opp) if higher_is_better else (v_ref < v_opp)

        opp_better = (v_opp > v_ref) if higher_is_better else (v_opp < v_ref)

        ref_cls = "sc-duel-num better" if ref_better else "sc-duel-num"

        opp_cls = "sc-duel-num better" if opp_better else "sc-duel-num"

        delta = round(v_ref - v_opp, 1)

        delta_str = f"+{delta}{suffix}" if delta > 0 else f"{delta}{suffix}"

        return (

            f'<div class="sc-comp-card">'

            f'<div class="sc-comp-title">{title}</div>'

            f'<div class="sc-duel-row">'

            f'<div class="sc-duel-side"><span class="sc-duel-tag">Noi</span><span class="{ref_cls}">{v_ref}{suffix}</span></div>'

            f'<span class="sc-duel-vs">VS</span>'

            f'<div class="sc-duel-side right"><span class="sc-duel-tag">Avversario</span><span class="{opp_cls}">{v_opp}{suffix}</span></div>'

            f'</div>'

            f'<div class="sc-duel-delta">Differenza: <strong>{delta_str}</strong></div>'

            f'</div>'

        )



    ref_win_pct = round((ref_row["w"] / ref_row["p"]) * 100, 1) if ref_row.get("p", 0) > 0 else 0.0

    opp_win_pct = round((opp_row["w"] / opp_row["p"]) * 100, 1) if opp_row.get("p", 0) > 0 else 0.0



    duels_html = (

        '<div class="sc-comp-grid">'

        + _duel_card("Attacco (Punti Fatti / Gara)", ref_row["pf_g"], opp_row["pf_g"], higher_is_better=True)

        + _duel_card("Difesa (Punti Subiti / Gara)", ref_row["ps_g"], opp_row["ps_g"], higher_is_better=False)

        + _duel_card("Differenziale Punti Totale", float(ref_row["diff"]), float(opp_row["diff"]), higher_is_better=True)

        + _duel_card("% Vittorie in Stagione", ref_win_pct, opp_win_pct, higher_is_better=True, suffix="%")

        + "</div>"

    )

    st.markdown(duels_html, unsafe_allow_html=True)



    # Chiavi Tattiche del Match

    tactical_keys = _generate_tactical_keys(ref_prof, opp_prof)

    st.markdown("### 🎯 Chiavi Tattiche & Piano Partita")

    tk_cols = st.columns(2)

    for idx_k, (k_title, k_desc) in enumerate(tactical_keys):

        with tk_cols[idx_k % 2]:

            st.markdown(

                f'<div class="lvl-section-box" style="margin-bottom:12px;">'

                f'<div style="font-size:13px;font-weight:900;color:#fbbf24;margin-bottom:6px;">{k_title}</div>'

                f'<div style="font-size:12.5px;color:#e2e8f0;line-height:1.45;">{k_desc}</div>'

                f'</div>',

                unsafe_allow_html=True,

            )



    # Sezione 2: Produzione Quintetto vs Panchina + Probabile Quintetto Base

    st.markdown("### 🧩 Quintetto Base & Rotazioni (Titolari vs Panchina)")



    def _render_lineup_card_html(prof: dict, palette: dict[str, str], role_lbl: str) -> str:

        sq = prof["squadra"]

        logo_src = logo_html_map.get(f"raw_src::{sq}", "")

        logo_tag = f'<img src="{logo_src}" alt="" />' if logo_src else "<span>🏀</span>"

        s_pct = prof["starter_share"]

        b_pct = prof["bench_share"]

        s_pts = prof["starter_pts"]

        b_pts = prof["bench_pts"]



        starters = prof.get("probable_starters", [])

        if not starters:

            starters_html = '<div style="color:#94a3b8;font-size:12px;">Dati quintetto base non ancora disponibili dai tabellini.</div>'

        else:

            rows_st = []

            for st_p in starters:

                num_txt = f"#{st_p['NUM']}" if st_p.get("NUM") else "—"

                rows_st.append(

                    f'<div class="sc-starter-row">'

                    f'<span class="sc-st-num">{num_txt}</span>'

                    f'<span class="sc-st-name">{html_lib.escape(st_p["Giocatore"])}</span>'

                    f'<span class="sc-st-chip">{st_p["starts"]}/{st_p["PG"]} SF</span>'

                    f'<span class="sc-st-chip pts">{st_p["PPG"]:.1f} PT/G</span>'

                    f'</div>'

                )

            starters_html = f'<div class="sc-starter-list">{"".join(rows_st)}</div>'



        lu_note = ""

        if prof.get("most_used_lineup"):

            lu_names = ", ".join(prof["most_used_lineup"])

            lu_note = (

                f'<div class="sc-best-lu-box">'

                f'<strong style="color:#fbbf24;">⭐ Quintetto più schierato ({prof["most_used_lineup_count"]}x):</strong> '

                f'{html_lib.escape(lu_names)}'

                f'</div>'

            )



        return (

            f'<div class="sc-lineup-card">'

            f'<div class="sc-lineup-head" style="border-bottom-color:{palette["visible_main"]};">'

            f'{logo_tag}'

            f'<div>'

            f'<div style="font-size:10px;font-weight:800;color:#93c5fd;text-transform:uppercase;">{role_lbl}</div>'

            f'<div class="sc-lineup-team">{html_lib.escape(sq)}</div>'

            f'</div>'

            f'</div>'

            f'<div class="sc-lineup-body">'

            f'<div class="sc-split-bar-wrap">'

            f'<div class="sc-split-labels">'

            f'<span style="color:#fbbf24;">Quintetto: {s_pct:.1f}% ({s_pts} PT)</span>'

            f'<span style="color:#38bdf8;">Panchina: {b_pct:.1f}% ({b_pts} PT)</span>'

            f'</div>'

            f'<div class="sc-split-track">'

            f'<div class="sc-split-fill-s" style="width:{s_pct}%;"></div>'

            f'<div class="sc-split-fill-b" style="width:{b_pct}%;"></div>'

            f'</div>'

            f'</div>'

            f'<div style="font-size:11px;font-weight:800;color:#94a3b8;text-transform:uppercase;margin-bottom:6px;">Probabile Starting Five</div>'

            f'{starters_html}'

            f'{lu_note}'

            f'</div>'

            f'</div>'

        )



    lu_col1, lu_col2 = st.columns(2)

    with lu_col1:

        st.markdown(_render_lineup_card_html(ref_prof, pal_ref, "Squadra Riferimento"), unsafe_allow_html=True)

    with lu_col2:

        st.markdown(_render_lineup_card_html(opp_prof, pal_opp, "Avversario"), unsafe_allow_html=True)



    # Sezione 3: Confronto Andamento per Quarto

    st.markdown("### ⏱️ Analisi Parziali per Quarto (Punti Fatti / Subiti / Saldo)")

    q_cards_html = ['<div class="sc-q-grid">']

    for q_idx in range(4):

        r_diff = ref_prof["q_diff"][q_idx]

        o_diff = opp_prof["q_diff"][q_idx]

        r_pill = f'<span class="q-pill-pos">+{r_diff:.1f}</span>' if r_diff > 0 else (f'<span class="q-pill-neg">{r_diff:.1f}</span>' if r_diff < 0 else '<span class="q-pill-zero">0.0</span>')

        o_pill = f'<span class="q-pill-pos">+{o_diff:.1f}</span>' if o_diff > 0 else (f'<span class="q-pill-neg">{o_diff:.1f}</span>' if o_diff < 0 else '<span class="q-pill-zero">0.0</span>')



        q_cards_html.append(

            f'<div class="sc-q-card">'

            f'<div class="sc-q-hdr">{q_idx + 1}° Quarto</div>'

            f'<div class="sc-q-team-row">'

            f'<span class="sc-q-tname" title="{html_lib.escape(ref_team)}">{html_lib.escape(ref_team)}</span>'

            f'<span class="sc-q-vals">{ref_prof["q_pf"][q_idx]:.1f}-{ref_prof["q_ps"][q_idx]:.1f}</span>'

            f'{r_pill}'

            f'</div>'

            f'<div class="sc-q-team-row">'

            f'<span class="sc-q-tname" title="{html_lib.escape(opp_team)}">{html_lib.escape(opp_team)}</span>'

            f'<span class="sc-q-vals">{opp_prof["q_pf"][q_idx]:.1f}-{opp_prof["q_ps"][q_idx]:.1f}</span>'

            f'{o_pill}'

            f'</div>'

            f'</div>'

        )

    q_cards_html.append("</div>")

    st.markdown("".join(q_cards_html), unsafe_allow_html=True)



    # Sezione 4: Giocatori Chiave dell'Avversario

    st.markdown(f"### 🌟 Giocatori Chiave & Pericoli Offensivi — {opp_team}")

    opp_players = opp_prof.get("player_aggs", [])

    if not opp_players:

        st.info(f"Nessun tabellino individuale ancora inserito per {opp_team}.")

    else:

        top_opp_scorers = opp_players[:6]

        t_rows = []

        for idx_p, p in enumerate(top_opp_scorers, start=1):

            p_q = quote(p["Giocatore"], safe="")

            num_disp = _format_jersey_display(p["NUM"], "—")

            t2_str = f"{p['2PT_R']}/{p['2PT_T']} ({p['2PT_PCT']}%)" if p["2PT_T"] > 0 else (str(p["2PT_R"]) if p["2PT_R"] > 0 else "—")

            t3_str = f"{p['3PT_R']}/{p['3PT_T']} ({p['3PT_PCT']}%)" if p["3PT_T"] > 0 else (str(p["3PT_R"]) if p["3PT_R"] > 0 else "—")

            tl_str = f"{p['TL_R']}/{p['TL_T']} ({p['TL_PCT']}%)" if p["TL_T"] > 0 else (str(p["TL_R"]) if p["TL_R"] > 0 else "—")



            t_rows.append(

                f"<tr>"

                f"<td class='num-col'>{idx_p}°</td>"

                f"<td class='num-col'>{num_disp}</td>"

                f"<td class='name-col'><a class='tp-player-link' href='?team={opp_q}&player={p_q}' target='_self'>{html_lib.escape(p['Giocatore'])}</a></td>"

                f"<td>{p['PG']}</td>"

                f"<td class='pts-col'>{p['PPG']:.1f}</td>"

                f"<td><strong>{p['PUN']}</strong></td>"

                f"<td>{p['MAX_PUN']}</td>"

                f"<td>{t2_str}</td>"

                f"<td>{t3_str}</td>"

                f"<td>{tl_str}</td>"

                f"<td>{p['RPG']:.1f}</td>"

                f"<td>{p['APG']:.1f}</td>"

                f"</tr>"

            )



        st.markdown(

            f'<div class="tp-stats-card">'

            f'<div class="tp-stats-head">'

            f'<span>🎯 Top 6 Realizzatori — {html_lib.escape(opp_team)}</span>'

            f'<span style="font-size:11px;color:#fbbf24;font-weight:700;">Clicca su un giocatore per aprire il suo log partite</span>'

            f'</div>'

            f'<div class="tp-table-wrap">'

            f'<table class="tp-stats-table">'

            f'<thead><tr>'

            f'<th>Rank</th><th>N°</th><th class="left-col">Giocatore</th><th>PG</th>'

            f'<th class="hi-col">PT/G</th><th>PT TOT</th><th>MAX</th>'

            f'<th>2PT</th><th>3PT</th><th>TL</th><th>RIM/G</th><th>ASS/G</th>'

            f'</tr></thead>'

            f'<tbody>{"".join(t_rows)}</tbody>'

            f'</table></div></div>',

            unsafe_allow_html=True,

        )



    # Sezione 5: Precedenti Diretti & Ultime 5 Gare

    st.markdown("### 🕒 Precedenti Diretti & Ultime 5 Partite")

    if not h2h_games.empty:

        st.caption(f"Scontri diretti stagionali tra **{ref_team}** e **{opp_team}**:")

        render_calendar_list(h2h_games, logo_html_map, context_label="Scontro Diretto")



    st.markdown(

        _render_recent_history_html(ref_team, opp_team, "", games_df, logo_html_map),

        unsafe_allow_html=True,

    )





# ==========================================

# PAGINA SQUADRE (GRIGLIA 4 - 4 - 3)

# ==========================================





def render_teams_grid_page(games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:

    st.markdown(TEAMS_GRID_CSS, unsafe_allow_html=True)



    girone_sel = st.radio(

        "Seleziona Girone",

        ["Girone A", "Girone B", "Girone C"],

        horizontal=True,

        key="teams_grid_girone",

    )



    board = compute_standings(girone_sel, games_df, apply_custom_order=True)

    pos_map = {r["squadra"]: idx for idx, r in enumerate(board, start=1)}

    row_map = {r["squadra"]: r for r in board}



    teams_ordered = [r["squadra"] for r in board]

    row_chunks = [teams_ordered[0:4], teams_ordered[4:8], teams_ordered[8:11]]



    html_out = []

    for chunk in row_chunks:

        grid_cls = "teams-row-4" if len(chunk) == 4 else "teams-row-3"

        html_out.append(f'<div class="{grid_cls}">')

        for squadra in chunk:

            r = row_map.get(squadra, {"pts": 0, "w": 0, "l": 0, "diff": 0, "streak_events": []})

            pos = pos_map.get(squadra, 0)

            src = logo_html_map.get(f"raw_src::{squadra}", "")

            team_q = quote(squadra, safe="")



            pal = _get_team_palette(squadra)

            card_bg = (

                f"background: radial-gradient(circle at 50% 34%, {_rgba(pal['visible_main'], 0.36)} 0%, "

                f"{_rgba(pal['rich_main'], 0.24)} 45%, #091323 88%);"

                f"border-color: {_rgba(pal['visible_main'], 0.62)};"

            )

            top_stripe_style = f"border-top: 4px solid {pal['visible_main']};"

            logo_border_style = f"border-color: {pal['visible_main']};"



            watermark_tag = f'<img class="ts-watermark" src="{src}" alt="" />' if src else ""

            logo_tag = (

                f'<img src="{src}" alt="{squadra}" loading="lazy" />'

                if src

                else '<span style="font-size:44px;">🏀</span>'

            )



            diff_val = int(r["diff"])

            diff_str = f"+{diff_val}" if diff_val > 0 else str(diff_val)

            diff_cls = "ts-diff-pos" if diff_val > 0 else ("ts-diff-neg" if diff_val < 0 else "ts-diff-zero")



            recent = r.get("streak_events", [])[-5:]

            if recent:

                pills = "".join(

                    f'<span class="ts-mini-w">V</span>' if ev["res"] == "W" else f'<span class="ts-mini-l">P</span>'

                    for ev in recent

                )

            else:

                pills = '<span class="ts-mini-none">Nessuna gara</span>'



            html_out.append(

                f'<a class="team-tile-link" href="?team={team_q}" target="_self">'

                f'<div class="team-square-card" style="{card_bg} {top_stripe_style}">'

                f'{watermark_tag}'

                f'<div class="ts-top-row">'

                f'<span class="ts-pos-pill">{pos}° POS</span>'

                f'<span class="ts-pts-pill">{r["pts"]} PT</span>'

                f'</div>'

                f'<div class="ts-logo-stage"><div class="ts-logo-box" style="{logo_border_style}">{logo_tag}</div></div>'

                f'<div class="ts-bottom-panel">'

                f'<div class="ts-metrics-row">'

                f'<span><span class="ts-rec-w">{r["w"]}V</span> - <span class="ts-rec-l">{r["l"]}P</span></span>'

                f'<span class="{diff_cls}">Diff {diff_str}</span>'

                f'</div>'

                f'<div class="ts-streak-pills">{pills}</div>'

                f'</div>'

                f'</div>'

                f'<div class="ts-caption-below">{squadra}</div>'

                f'</a>'

            )

        html_out.append("</div>")



    st.markdown("".join(html_out), unsafe_allow_html=True)





# ==========================================

# MAIN APP

# ==========================================





def main() -> None:

    st.markdown(GLOBAL_UI_CSS, unsafe_allow_html=True)



    games_df = load_full_games_df()

    if "match_details_store" not in st.session_state:

        st.session_state["match_details_store"] = load_match_details_store()

    if "standings_custom_order" not in st.session_state:

        st.session_state["standings_custom_order"] = load_standings_custom_order()



    logo_html_map = build_team_logo_html_map(GITHUB_RAW_BASE)



    with st.sidebar:

        st.markdown(f"### 🏀 {OUR_TEAM}")

        st.caption("DR2 Puglia • Stagione 2026/2027")

        st.divider()



        menu_choice = st.radio(

            "Navigazione",

            [

                "🏆 Classifiche",

                "🎯 Classifica Marcatori",

                "📅 Calendario e Risultati",

                "🛡️ Squadre",

                "🔍 Scouting",

                "🛠️ Area Staff (Inserisci Risultati)",

            ],

            index=0,

        )



        st.divider()

        if "staff_auth" not in st.session_state:

            st.session_state["staff_auth"] = False



        if not st.session_state["staff_auth"]:

            with st.expander("🔐 Accesso Staff"):

                pwd = st.text_input("Password", type="password", key="sb_pwd")

                if st.button("Accedi", key="sb_login"):

                    if pwd == STAFF_PASSWORD:

                        st.session_state["staff_auth"] = True

                        st.rerun()

                    else:

                        st.error("Password non corretta.")

        else:

            st.success("Modalità Staff attiva")

            if st.button("Esci da Staff", key="sb_logout"):

                st.session_state["staff_auth"] = False

                st.rerun()



    selected_match = st.query_params.get("match", "")

    selected_team = st.query_params.get("team", "")



    if selected_match:

        render_match_detail_page(

            selected_match, games_df, logo_html_map, bool(st.session_state.get("staff_auth", False))

        )

        return



    if selected_team:

        render_team_detail_page(selected_team, games_df, logo_html_map)

        return



    if menu_choice == "🏆 Classifiche":

        st.markdown(

            '<div class="topbar-card">'

            '<div class="topbar-title">🏆 Classifiche DR2 Puglia</div>'

            '<div class="topbar-sub">Stagione Regolare 2026/2027 • Gironi A, B, C &amp; Classifica Avulsa Terze</div>'

            '</div>',

            unsafe_allow_html=True,

        )

        tab_a, tab_b, tab_c, tab_3 = st.tabs(

            ["Girone A", "Girone B", "Girone C", "🏅 Classifica Terze (Playoff)"]

        )

        with tab_a:

            render_standings_board("Girone A", compute_standings("Girone A", games_df), logo_html_map, games_df=games_df)

        with tab_b:

            render_standings_board("Girone B", compute_standings("Girone B", games_df), logo_html_map, games_df=games_df)

        with tab_c:

            render_standings_board("Girone C", compute_standings("Girone C", games_df), logo_html_map, games_df=games_df)

        with tab_3:

            st.caption("Le prime 2 terze classificate su 3 accedono ai Playoff insieme alle seconde di ciascun girone.")

            render_standings_board(

                "Classifica Terze", compute_thirds_standings(games_df), logo_html_map, thirds_mode=True

            )



    elif menu_choice == "🎯 Classifica Marcatori":

        st.markdown(

            '<div class="topbar-card">'

            '<div class="topbar-title">🎯 Classifica Marcatori DR2 Puglia</div>'

            '<div class="topbar-sub">Top Scorer dei Gironi A, B e C • Aggiornata automaticamente dai tabellini ufficiali</div>'

            '</div>',

            unsafe_allow_html=True,

        )

        sc_a, sc_b, sc_c = st.tabs(["Girone A", "Girone B", "Girone C"])

        with sc_a:

            render_scorers_board("Girone A", games_df, logo_html_map)

        with sc_b:

            render_scorers_board("Girone B", games_df, logo_html_map)

        with sc_c:

            render_scorers_board("Girone C", games_df, logo_html_map)



    elif menu_choice == "📅 Calendario e Risultati":

        st.markdown(

            '<div class="topbar-card">'

            '<div class="topbar-title">📅 Calendario e Risultati</div>'

            '<div class="topbar-sub">Clicca su qualsiasi partita per aprire la scheda con parziali, quintetti e tabellino</div>'

            '</div>',

            unsafe_allow_html=True,

        )

        cal_girone = st.radio(

            "Seleziona Girone",

            ["Girone A", "Girone B", "Girone C"],

            horizontal=True,

            key="cal_girone_radio",

        )

        g_df = games_df[games_df["Girone"] == cal_girone].copy()

        all_rounds = sorted(g_df["Giornata"].unique().tolist())

        all_teams = sorted([t["squadra"] for t in GIRONI_TEAMS[cal_girone]])



        if st.session_state.get("cal_prev_girone") != cal_girone:

            st.session_state["cal_prev_girone"] = cal_girone

            st.session_state["cal_ms_teams"] = []

            st.session_state["cal_ms_rounds"] = []

            st.session_state["cal_ms_states"] = []



        sel_teams_peek = st.session_state.get("cal_ms_teams", [])

        sel_rounds_peek = st.session_state.get("cal_ms_rounds", [])

        sel_states_peek = st.session_state.get("cal_ms_states", [])

        tot_active_filters = len(sel_teams_peek) + len(sel_rounds_peek) + len(sel_states_peek)



        st.markdown(

            f'<div class="cal-filter-banner">'

            f'<div>'

            f'<div class="cal-filter-title">🎛️ Filtri Rapidi — {cal_girone}</div>'

            f'<div class="cal-filter-sub">Combina una o più squadre, giornate o stati partita. Lascia vuoto per mostrare tutto.</div>'

            f'</div>'

            f'<div class="cal-filter-pills">'

            f'<div class="cal-pill">Squadre: <span>{len(sel_teams_peek) if sel_teams_peek else "Tutte"}</span></div>'

            f'<div class="cal-pill">Giornate: <span>{len(sel_rounds_peek) if sel_rounds_peek else "Tutte"}</span></div>'

            f'<div class="cal-pill">Stato: <span>{len(sel_states_peek) if sel_states_peek else "Tutti"}</span></div>'

            f'</div>'

            f'</div>',

            unsafe_allow_html=True,

        )



        f1, f2, f3, f4 = st.columns([1.45, 1.25, 1.05, 0.55])

        with f1:

            sel_teams = st.multiselect(

                "🛡️ Squadre",

                options=all_teams,

                default=[],

                placeholder="Tutte le squadre (es. AGS DIL. TORITTO...)",

                key="cal_ms_teams",

            )

        with f2:

            sel_rounds = st.multiselect(

                "📆 Giornate",

                options=all_rounds,

                default=[],

                format_func=lambda x: f"Giornata {x}",

                placeholder="Tutte le giornate...",

                key="cal_ms_rounds",

            )

        with f3:

            sel_states = st.multiselect(

                "📌 Stato Partita",

                options=["Giocata", "Da giocare"],

                default=[],

                placeholder="Tutti gli stati...",

                key="cal_ms_states",

            )

        with f4:

            st.markdown("<div style='height: 27px;'></div>", unsafe_allow_html=True)

            if st.button(

                "↺ Reset",

                key="cal_reset_filters",

                disabled=(tot_active_filters == 0),

                use_container_width=True,

                help="Azzera tutti i filtri selezionati",

            ):

                st.session_state["cal_ms_teams"] = []

                st.session_state["cal_ms_rounds"] = []

                st.session_state["cal_ms_states"] = []

                st.rerun()



        if sel_teams:

            g_df = g_df[g_df["Casa"].isin(sel_teams) | g_df["Trasferta"].isin(sel_teams)]

        if sel_rounds:

            g_df = g_df[g_df["Giornata"].isin(sel_rounds)]

        if sel_states:

            norm_states = [s.strip().lower() for s in sel_states]

            g_df = g_df[g_df["Stato"].astype(str).str.strip().str.lower().isin(norm_states)]



        andata_df = g_df[g_df["Giornata"] <= 11].sort_values(by=["Giornata", "ID_Partita"])

        ritorno_df = g_df[g_df["Giornata"] >= 12].sort_values(by=["Giornata", "ID_Partita"])



        if not andata_df.empty:

            st.markdown(

                f'<div class="cal-phase-hdr">🏀 Girone di Andata (Giornate 1 - 11) • {len(andata_df)} gare</div>',

                unsafe_allow_html=True,

            )

            render_calendar_list(andata_df, logo_html_map, context_label="Stagione Regolare")



        if not ritorno_df.empty:

            st.markdown(

                f'<div class="cal-phase-hdr">🔄 Girone di Ritorno (Giornate 12 - 22) • {len(ritorno_df)} gare</div>',

                unsafe_allow_html=True,

            )

            render_calendar_list(ritorno_df, logo_html_map, context_label="Stagione Regolare")



        if andata_df.empty and ritorno_df.empty:

            st.info("Nessuna partita corrisponde ai filtri selezionati.")



    elif menu_choice == "🛡️ Squadre":

        st.markdown(

            '<div class="topbar-card">'

            '<div class="topbar-title">🛡️ Squadre Partecipanti DR2 Puglia</div>'

            '<div class="topbar-sub">Clicca su un club per aprire il profilo con classifica, statistiche e calendario completo</div>'

            '</div>',

            unsafe_allow_html=True,

        )

        render_teams_grid_page(games_df, logo_html_map)



    elif menu_choice == "🔍 Scouting":

        render_scouting_page(

            games_df,

            logo_html_map,

            bool(st.session_state.get("staff_auth", False)),

        )



    else:

        st.markdown(

            '<div class="topbar-card">'

            '<div class="topbar-title">🛠️ Area Staff — Gestione Risultati</div>'

            '<div class="topbar-sub">Aggiorna risultati e tabellini con salvataggio permanente su GitHub</div>'

            '</div>',

            unsafe_allow_html=True,

        )

        if not st.session_state.get("staff_auth", False):

            st.warning("Effettua il login dal menu laterale (Password Staff) per modificare i risultati.")

            return



        sel_g = st.selectbox("Girone", ["Girone A", "Girone B", "Girone C"], key="adm_girone")

        g_sub = games_df[games_df["Girone"] == sel_g].sort_values(by=["Giornata", "ID_Partita"])

        sel_r = st.selectbox("Giornata", sorted(g_sub["Giornata"].unique().tolist()), key="adm_round")

        round_games = g_sub[g_sub["Giornata"] == sel_r]



        for g in round_games.itertuples(index=False):

            gid = str(g.ID_Partita)

            with st.container(border=True):

                c1, c2, c3, c4, c5 = st.columns([2.2, 1.2, 0.8, 0.8, 1.0])

                c1.markdown(f"**{g.Casa}** vs **{g.Trasferta}**")

                dt_in = c2.text_input("Data", value=str(g.Data), key=f"adm_dt_{gid}")

                pc_in = c3.number_input("Casa", min_value=0, max_value=250, value=int(g.Punti_Casa), key=f"adm_pc_{gid}")

                pt_in = c4.number_input("Ospite", min_value=0, max_value=250, value=int(g.Punti_Trasferta), key=f"adm_pt_{gid}")

                st_in = c5.selectbox(

                    "Stato",

                    ["Giocata", "Da giocare"],

                    index=0 if str(g.Stato).strip().lower() == "giocata" else 1,

                    key=f"adm_st_{gid}",

                )

                b1, b2 = st.columns([1, 3])

                if b1.button("💾 Salva", key=f"adm_save_{gid}"):

                    ok, msg, new_ov = save_game_override_persistent(

                        gid,

                        {

                            "Data": dt_in.strip(),

                            "Punti_Casa": int(pc_in),

                            "Punti_Trasferta": int(pt_in),

                            "Stato": st_in,

                        },

                    )

                    st.session_state["game_overrides"] = new_ov

                    if ok:

                        st.success(msg)

                        st.rerun()

                    else:

                        st.warning(msg)

                b2.markdown(f"[Apri scheda completa per parziali e tabellini →](?match={quote(gid, safe='')})")





if __name__ == "__main__":

    main()

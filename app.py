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





def load_standings_order_overrides() -> dict[str, list[str]]:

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





def save_standings_order_persistent(

    girone: str, ordered_teams: list[str] | None

) -> tuple[bool, str, dict[str, list[str]]]:

    cfg = _get_github_config()

    current = st.session_state.get("standings_order_overrides")

    if not isinstance(current, dict):

        current = load_standings_order_overrides()

    updated = dict(current)

    if ordered_teams:

        updated[str(girone)] = [str(x) for x in ordered_teams]

        commit_msg = f"Aggiorna ordine manuale classifica {girone}"

    else:

        updated.pop(str(girone), None)

        commit_msg = f"Ripristina ordine automatico classifica {girone}"



    LOCAL_STANDINGS_ORDER_FILE.write_text(

        json.dumps(updated, indent=2, ensure_ascii=False) + "\n",

        encoding="utf-8",

    )

    ok, msg = _github_put_json_file(cfg, STANDINGS_ORDER_PATH, updated, commit_msg)

    return ok, msg, updated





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

.manual-order-badge {

    display: inline-flex;

    align-items: center;

    gap: 6px;

    background: rgba(251, 191, 36, 0.16);

    border: 1px solid rgba(251, 191, 36, 0.48);

    color: #fbbf24;

    border-radius: 999px;

    padding: 3px 11px;

    font-size: 11px;

    font-weight: 800;

    margin-bottom: 8px;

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





def _apply_manual_standings_order(girone: str, rows: list[dict]) -> list[dict]:

    """Applica l'eventuale ordinamento manuale salvato per il girone senza alterare i dati statistici."""

    order_map = st.session_state.get("standings_order_overrides")

    if not isinstance(order_map, dict):

        order_map = load_standings_order_overrides()

        st.session_state["standings_order_overrides"] = order_map

    custom_seq = order_map.get(girone)

    if not isinstance(custom_seq, list) or not custom_seq:

        return rows

    rank_idx = {str(sq): idx for idx, sq in enumerate(custom_seq)}

    fallback_start = len(custom_seq)

    return sorted(

        rows,

        key=lambda r: rank_idx.get(str(r["squadra"]), fallback_start),

    )





def compute_standings(girone: str, games_df: pd.DataFrame, apply_manual: bool = True) -> list[dict]:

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



    if apply_manual:

        return _apply_manual_standings_order(girone, ordered_rows)

    return ordered_rows





def compute_thirds_standings(games_df: pd.DataFrame) -> list[dict]:

    thirds = []

    for g_name in ("Girone A", "Girone B", "Girone C"):

        board = compute_standings(g_name, games_df, apply_manual=True)

        if len(board) >= 3:

            thirds.append(board[2])

    return sorted(thirds, key=lambda r: (-r["pts"], -r["diff"], r["squadra"]))





def _render_drag_and_drop_standings_editor(

    girone: str,

    rows: list[dict],

    logo_html_map: dict[str, str],

) -> None:

    """Mostra un pannello interattivo con trascinamento Drag & Drop per riordinare manualmente la classifica."""

    state_key = f"dnd_working_order_{girone}"

    current_teams = [str(r["squadra"]) for r in rows]

    if state_key not in st.session_state or set(st.session_state[state_key]) != set(current_teams):

        st.session_state[state_key] = list(current_teams)



    working_order: list[str] = list(st.session_state[state_key])

    stats_by_team = {str(r["squadra"]): r for r in rows}



    # Sincronizza l'ordine dal componente HTML/JS quando l'utente trascina e rilascia una riga

    dnd_bridge_key = f"dnd_bridge_input_{girone}"

    raw_bridge = st.session_state.get(dnd_bridge_key, "")

    if isinstance(raw_bridge, str) and raw_bridge.strip().startswith("["):

        try:

            parsed_seq = json.loads(raw_bridge)

            if (

                isinstance(parsed_seq, list)

                and len(parsed_seq) == len(working_order)

                and set(parsed_seq) == set(working_order)

                and parsed_seq != working_order

            ):

                working_order = [str(x) for x in parsed_seq]

                st.session_state[state_key] = working_order

        except Exception:

            pass



    with st.container(border=True):

        st.markdown(f"#### ✋ Riordino Manuale Classifica — {girone}")

        st.caption(

            "Trascina e rilascia le squadre per sistemare l'ordine ufficiale (oppure usa le frecce ⬆️/⬇️). "

            "Al termine clicca su **Salva Ordine Classifica**."

        )



        # Costruzione widget Drag & Drop HTML5 interattivo

        items_payload = []

        for idx, sq in enumerate(working_order, start=1):

            r = stats_by_team.get(sq, {})

            items_payload.append(

                {

                    "pos": idx,

                    "squadra": sq,

                    "logo": logo_html_map.get(f"raw_src::{sq}", ""),

                    "pts": int(r.get("pts", 0)),

                    "w": int(r.get("w", 0)),

                    "l": int(r.get("l", 0)),

                    "diff": int(r.get("diff", 0)),

                }

            )



        items_json = json.dumps(items_payload, ensure_ascii=False)

        widget_html = f"""

        <!DOCTYPE html>

        <html>

        <head>

        <meta charset="utf-8" />

        <style>

            * {{ box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }}

            body {{

                margin: 0;

                padding: 4px 2px;

                background: transparent;

                color: #f8fafc;

            }}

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

                background: linear-gradient(90deg, #0f1e36 0%, #162b4d 100%);

                border: 1px solid rgba(148, 163, 184, 0.28);

                border-radius: 10px;

                padding: 8px 12px;

                cursor: grab;

                transition: transform 0.12s ease, border-color 0.12s ease, background 0.12s ease;

            }}

            .dnd-item:hover {{

                border-color: #fbbf24;

                background: linear-gradient(90deg, #162b4d 0%, #1e3a66 100%);

            }}

            .dnd-item.dragging {{

                opacity: 0.45;

                border: 1.5px dashed #fbbf24;

                cursor: grabbing;

            }}

            .dnd-item.drag-over {{

                border-top: 3px solid #fbbf24;

                transform: translateY(2px);

            }}

            .dnd-grip {{

                font-size: 16px;

                color: #94a3b8;

                text-align: center;

                font-weight: 900;

            }}

            .dnd-pos {{

                font-size: 15px;

                font-weight: 900;

                color: #fbbf24;

                text-align: center;

                background: rgba(15, 23, 42, 0.75);

                border-radius: 6px;

                padding: 3px 0;

            }}

            .dnd-logo {{

                width: 30px;

                height: 30px;

                object-fit: contain;

                background: #ffffff;

                border-radius: 7px;

                padding: 2px;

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

            .dnd-meta {{

                display: flex;

                align-items: center;

                gap: 8px;

                font-size: 12px;

                font-weight: 800;

                color: #cbd5e1;

                white-space: nowrap;

            }}

            .dnd-pts {{

                background: rgba(251, 191, 36, 0.18);

                border: 1px solid rgba(251, 191, 36, 0.5);

                color: #fbbf24;

                border-radius: 6px;

                padding: 2px 8px;

                font-weight: 900;

            }}

        </style>

        </head>

        <body>

        <div id="dnd-container" class="dnd-list"></div>

        <script>

            const initialItems = {items_json};

            const container = document.getElementById("dnd-container");

            let dragSrcEl = null;



            function syncOrderToStreamlit() {{

                const names = Array.from(container.querySelectorAll(".dnd-item")).map(el => el.dataset.team);

                Array.from(container.querySelectorAll(".dnd-item")).forEach((el, i) => {{

                    const posEl = el.querySelector(".dnd-pos");

                    if (posEl) posEl.textContent = (i + 1) + "°";

                }});

                try {{

                    const parentDoc = window.parent.document;

                    const inputs = parentDoc.querySelectorAll('input[aria-label="dnd_bridge_{girone}"]');

                    if (inputs && inputs.length > 0) {{

                        const inp = inputs[0];

                        const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, "value").set;

                        nativeInputValueSetter.call(inp, JSON.stringify(names));

                        inp.dispatchEvent(new Event("input", {{ bubbles: true }}));

                        inp.dispatchEvent(new Event("change", {{ bubbles: true }}));

                    }}

                }} catch (e) {{}}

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

                        <div class="dnd-grip" title="Trascina per spostare">☰</div>

                        <div class="dnd-pos">${{idx + 1}}°</div>

                        ${{logoHtml}}

                        <div class="dnd-name">${{it.squadra}}</div>

                        <div class="dnd-meta">

                            <span>${{it.w}}V-${{it.l}}P</span>

                            <span>Diff ${{diffStr}}</span>

                            <span class="dnd-pts">${{it.pts}} PT</span>

                        </div>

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

                            const dstIdx = all.indexOf(row);

                            if (srcIdx < dstIdx) {{

                                container.insertBefore(dragSrcEl, row.nextSibling);

                            }} else {{

                                container.insertBefore(dragSrcEl, row);

                            }}

                            syncOrderToStreamlit();

                        }}

                    }});



                    row.addEventListener("dragend", () => {{

                        row.classList.remove("dragging");

                        Array.from(container.children).forEach(el => el.classList.remove("drag-over"));

                    }});



                    container.appendChild(row);

                }});

            }}



            renderList(initialItems);

        </script>

        </body>

        </html>

        """



        list_height = max(56 * len(working_order) + 16, 260)

        components.html(widget_html, height=list_height, scrolling=False)



        # Input bridge sincronizzato dal drag & drop (nascosto visivamente ma attivo per Streamlit)

        st.markdown(

            f"""

            <style>

            div[data-testid="stTextInput"]:has(input[aria-label="dnd_bridge_{girone}"]) {{

                position: absolute;

                width: 1px;

                height: 1px;

                overflow: hidden;

                opacity: 0;

                pointer-events: none;

            }}

            </style>

            """,

            unsafe_allow_html=True,

        )

        st.text_input(

            f"dnd_bridge_{girone}",

            value=json.dumps(working_order, ensure_ascii=False),

            key=dnd_bridge_key,

            label_visibility="collapsed",

        )



        # Controlli rapidi alternativi (utile anche da smartphone/touchscreen)

        with st.expander("📲 Spostamento rapido con pulsanti (alternativa per smartphone/touch)", expanded=False):

            sel_move_team = st.selectbox(

                "Scegli squadra da spostare",

                options=working_order,

                format_func=lambda sq: f"{working_order.index(sq) + 1}° • {sq}",

                key=f"touch_sel_{girone}",

            )

            cur_idx = working_order.index(sel_move_team)

            mv1, mv2, mv3 = st.columns([1, 1, 1.4])

            with mv1:

                if st.button("⬆️ Sposta Su", key=f"mv_up_{girone}", disabled=(cur_idx == 0), use_container_width=True):

                    new_ord = list(working_order)

                    new_ord[cur_idx - 1], new_ord[cur_idx] = new_ord[cur_idx], new_ord[cur_idx - 1]

                    st.session_state[state_key] = new_ord

                    st.session_state[dnd_bridge_key] = json.dumps(new_ord, ensure_ascii=False)

                    st.rerun()

            with mv2:

                if st.button("⬇️ Sposta Giù", key=f"mv_down_{girone}", disabled=(cur_idx >= len(working_order) - 1), use_container_width=True):

                    new_ord = list(working_order)

                    new_ord[cur_idx + 1], new_ord[cur_idx] = new_ord[cur_idx], new_ord[cur_idx + 1]

                    st.session_state[state_key] = new_ord

                    st.session_state[dnd_bridge_key] = json.dumps(new_ord, ensure_ascii=False)

                    st.rerun()

            with mv3:

                target_pos = st.number_input(

                    "Posizione diretta",

                    min_value=1,

                    max_value=len(working_order),

                    value=cur_idx + 1,

                    step=1,

                    key=f"mv_pos_{girone}",

                )

                if int(target_pos) != cur_idx + 1:

                    new_ord = [x for x in working_order if x != sel_move_team]

                    new_ord.insert(int(target_pos) - 1, sel_move_team)

                    st.session_state[state_key] = new_ord

                    st.session_state[dnd_bridge_key] = json.dumps(new_ord, ensure_ascii=False)

                    st.rerun()



        b_save, b_reset, b_close = st.columns([1.4, 1.4, 1.0])

        with b_save:

            if st.button("💾 Salva Ordine Classifica", key=f"save_dnd_{girone}", type="primary", use_container_width=True):

                latest_raw = st.session_state.get(dnd_bridge_key, "")

                final_order = list(st.session_state[state_key])

                if isinstance(latest_raw, str) and latest_raw.strip().startswith("["):

                    try:

                        parsed = json.loads(latest_raw)

                        if isinstance(parsed, list) and set(parsed) == set(current_teams):

                            final_order = [str(x) for x in parsed]

                    except Exception:

                        pass

                ok, msg, updated_orders = save_standings_order_persistent(girone, final_order)

                st.session_state["standings_order_overrides"] = updated_orders

                st.session_state[state_key] = final_order

                st.session_state[f"show_dnd_editor_{girone}"] = False

                if ok:

                    st.success("Ordine classifica salvato permanentemente!")

                else:

                    st.warning(msg)

                st.rerun()

        with b_reset:

            if st.button("🔄 Ripristina Calcolo Automatico", key=f"reset_dnd_{girone}", use_container_width=True):

                ok, msg, updated_orders = save_standings_order_persistent(girone, None)

                st.session_state["standings_order_overrides"] = updated_orders

                if state_key in st.session_state:

                    del st.session_state[state_key]

                if dnd_bridge_key in st.session_state:

                    del st.session_state[dnd_bridge_key]

                st.session_state[f"show_dnd_editor_{girone}"] = False

                if ok:

                    st.success("Classifica ripristinata al calcolo automatico!")

                else:

                    st.warning(msg)

                st.rerun()

        with b_close:

            if st.button("Chiudi", key=f"close_dnd_{girone}", use_container_width=True):

                st.session_state[f"show_dnd_editor_{girone}"] = False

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



        # Sezione 1: Indice Efficienza Offensiva (PF/G) vs Difensiva (PS/G)

        st.markdown(

            '<div class="lvl-section-box">'

            '<div class="lvl-sec-hdr">'

            '<span class="lvl-sec-title">⚖️ Indice Offensivo (PF/G) vs Difensivo (PS/G)</span>'

            '<span class="lvl-sec-hint">In alto a sinistra = Attacco forte & Difesa solida</span>'

            '</div>',

            unsafe_allow_html=True,

        )



        pts_scatter = []

        for r in rows:

            if r["p"] == 0:

                continue

            sq = str(r["squadra"])

            pal = _get_team_palette(sq)

            is_toritto = sq == HIGHLIGHT_TEAM

            short_lbl = sq.replace("ASD ", "").replace("POL. ", "").replace("SSD ARL", "").strip()

            if len(short_lbl) > 18:

                short_lbl = short_lbl[:17] + "…"

            pts_scatter.append(

                {

                    "Squadra": sq,

                    "Etichetta": f"★ {short_lbl}" if is_toritto else short_lbl,

                    "PF_G": float(r["pf_g"]),

                    "PS_G": float(r["ps_g"]),

                    "Diff": int(r["diff"]),

                    "Record": f"{r['w']}V - {r['l']}P",

                    "Colore": "#fbbf24" if is_toritto else pal["visible_main"],

                    "Bordo": "#ffffff" if is_toritto else "#0f172a",

                    "Size": 18 if is_toritto else 13,

                }

            )

        sc_df = pd.DataFrame(pts_scatter)



        import plotly.graph_objects as go



        fig_eff = go.Figure()

        fig_eff.add_hline(

            y=avg_league_pts,

            line_dash="dot",

            line_color="rgba(148,163,184,0.45)",

            annotation_text=f"Media Girone ({avg_league_pts} PT)",

            annotation_position="bottom right",

            annotation_font_color="#94a3b8",

        )

        fig_eff.add_vline(

            x=avg_league_pts,

            line_dash="dot",

            line_color="rgba(148,163,184,0.45)",

        )

        fig_eff.add_trace(

            go.Scatter(

                x=sc_df["PS_G"],

                y=sc_df["PF_G"],

                mode="markers+text",

                text=sc_df["Etichetta"],

                textposition="top center",

                textfont=dict(size=10.5, color="#f8fafc", family="sans-serif"),

                marker=dict(

                    size=sc_df["Size"],

                    color=sc_df["Colore"],

                    line=dict(width=2, color=sc_df["Bordo"]),

                ),

                customdata=sc_df[["Squadra", "Record", "Diff"]],

                hovertemplate=(

                    "<b>%{customdata[0]}</b><br>"

                    "Record: %{customdata[1]} (Diff: %{customdata[2]:+d})<br>"

                    "Attacco (PF/G): <b>%{y:.1f}</b><br>"

                    "Difesa (PS/G): <b>%{x:.1f}</b><extra></extra>"

                ),

            )

        )

        fig_eff.update_layout(

            height=410,

            margin=dict(l=20, r=20, t=22, b=36),

            paper_bgcolor="rgba(0,0,0,0)",

            plot_bgcolor="rgba(15,23,42,0.75)",

            font=dict(color="#e2e8f0"),

            xaxis=dict(

                title="Punti Subiti a Partita (PS/G) — Sinistra = Difesa Migliore",

                gridcolor="rgba(148,163,184,0.14)",

                zeroline=False,

            ),

            yaxis=dict(

                title="Punti Fatti a Partita (PF/G) — Alto = Attacco Migliore",

                gridcolor="rgba(148,163,184,0.14)",

                zeroline=False,

            ),

            showlegend=False,

        )

        st.plotly_chart(fig_eff, use_container_width=True, key=f"eff_scatter_{girone}")

        st.markdown("</div>", unsafe_allow_html=True)



        # Sezione 2: Rendimento Casa vs Trasferta

        st.markdown(

            '<div class="lvl-section-box">'

            '<div class="lvl-sec-hdr">'

            '<span class="lvl-sec-title">🏠 Rendimento Casa vs Trasferta</span>'

            '<span class="lvl-sec-hint">Vittorie interne ed esterne per squadra</span>'

            '</div>',

            unsafe_allow_html=True,

        )

        hw_df = df_lvl.copy()

        hw_df["Short"] = hw_df["squadra"].apply(

            lambda s: str(s).replace("ASD ", "").replace("POL. ", "").replace("SSD ARL", "").strip()

        )

        fig_ha = go.Figure()

        fig_ha.add_trace(

            go.Bar(

                name="Vittorie Casa",

                x=hw_df["Short"],

                y=hw_df["home_w"],

                marker_color="#22c55e",

                text=hw_df["home_w"],

                textposition="auto",

            )

        )

        fig_ha.add_trace(

            go.Bar(

                name="Vittorie Trasferta",

                x=hw_df["Short"],

                y=hw_df["away_w"],

                marker_color="#38bdf8",

                text=hw_df["away_w"],

                textposition="auto",

            )

        )

        fig_ha.update_layout(

            barmode="group",

            height=330,

            margin=dict(l=16, r=16, t=14, b=65),

            paper_bgcolor="rgba(0,0,0,0)",

            plot_bgcolor="rgba(15,23,42,0.75)",

            font=dict(color="#e2e8f0", size=11),

            xaxis=dict(tickangle=-28, gridcolor="rgba(148,163,184,0.1)"),

            yaxis=dict(title="Vittorie", dtick=1, gridcolor="rgba(148,163,184,0.14)"),

            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),

        )

        st.plotly_chart(fig_ha, use_container_width=True, key=f"ha_bar_{girone}")

        st.markdown("</div>", unsafe_allow_html=True)



        # Sezione 3: Differenziale Medio per Quarto (Q1, Q2, Q3, Q4)

        if games_df is not None:

            q_stats = _compute_quarter_differentials_by_team(girone, games_df)

            has_any_q = any(d["games_with_q"] > 0 for d in q_stats.values())

            st.markdown(

                '<div class="lvl-section-box">'

                '<div class="lvl-sec-hdr">'

                '<span class="lvl-sec-title">⏱️ Differenziale Medio per Quarto (Q1 – Q4)</span>'

                '<span class="lvl-sec-hint">Media scarto punti (PF - PS) nei singoli quarti registrati</span>'

                '</div>',

                unsafe_allow_html=True,

            )

            if not has_any_q:

                st.caption("Nessun parziale quarto inserito al momento per questo girone.")

            else:

                q_rows_html = []

                for r in rows:

                    sq = str(r["squadra"])

                    qd = q_stats.get(sq, {"games_with_q": 0, "q_diff_avg": [0.0, 0.0, 0.0, 0.0]})

                    n_q = int(qd["games_with_q"])

                    logo_src = logo_html_map.get(f"raw_src::{sq}", "")

                    logo_img = f'<img src="{logo_src}" alt="" />' if logo_src else "🏀"

                    cells = []

                    for val in qd["q_diff_avg"]:

                        if n_q == 0:

                            cells.append('<td><span class="q-pill-zero">—</span></td>')

                        elif val > 0:

                            cells.append(f'<td><span class="q-pill-pos">+{val:.1f}</span></td>')

                        elif val < 0:

                            cells.append(f'<td><span class="q-pill-neg">{val:.1f}</span></td>')

                        else:

                            cells.append('<td><span class="q-pill-zero">0.0</span></td>')

                    row_bg = ' style="background:rgba(29,78,216,0.22);"' if sq == HIGHLIGHT_TEAM else ""

                    q_rows_html.append(

                        f"<tr{row_bg}>"

                        f'<td class="team-cell">{logo_img}<span>{html_lib.escape(sq)}</span></td>'

                        f"<td>{n_q}</td>"

                        f"{''.join(cells)}"

                        "</tr>"

                    )

                table_q_html = (

                    '<div style="overflow-x:auto;">'

                    '<table class="q-diff-table">'

                    "<thead><tr>"

                    '<th class="left">Squadra</th>'

                    "<th>G. Reg.</th>"

                    "<th>1° Quarto</th>"

                    "<th>2° Quarto</th>"

                    "<th>3° Quarto</th>"

                    "<th>4° Quarto</th>"

                    "</tr></thead>"

                    f"<tbody>{''.join(q_rows_html)}</tbody>"

                    "</table></div>"

                )

                st.markdown(table_q_html, unsafe_allow_html=True)

            st.markdown("</div>", unsafe_allow_html=True)





def render_standings_board(

    girone: str,

    rows: list[dict],

    logo_html_map: dict[str, str],

    games_df: pd.DataFrame | None = None,

) -> None:

    is_staff = bool(st.session_state.get("staff_authenticated", False))

    order_map = st.session_state.get("standings_order_overrides")

    if not isinstance(order_map, dict):

        order_map = load_standings_order_overrides()

        st.session_state["standings_order_overrides"] = order_map

    has_manual_order = bool(order_map.get(girone))



    # Barra azioni classifica per Staff o badge informativo se attivo ordine manuale

    if is_staff or has_manual_order:

        top_c1, top_c2 = st.columns([3.2, 1.3])

        with top_c1:

            if has_manual_order:

                st.markdown(

                    '<div class="manual-order-badge">📌 Ordine classifica personalizzato attivo (modificato manualmente dallo Staff)</div>',

                    unsafe_allow_html=True,

                )

        with top_c2:

            if is_staff:

                editor_open = bool(st.session_state.get(f"show_dnd_editor_{girone}", False))

                btn_label = "❌ Chiudi Riordino" if editor_open else "✋ Riordina Classifica"

                if st.button(btn_label, key=f"toggle_dnd_{girone}", use_container_width=True):

                    st.session_state[f"show_dnd_editor_{girone}"] = not editor_open

                    st.rerun()



    if is_staff and st.session_state.get(f"show_dnd_editor_{girone}", False):

        _render_drag_and_drop_standings_editor(girone, rows, logo_html_map)



    html_parts = [

        '<div class="board-box">',

        '<div class="board-head">',

        "<div>POS</div><div></div><div class='left'>SQUADRA</div>",

        "<div>G</div><div>V</div><div>P</div>",

        "<div>PF/G</div><div>PS/G</div><div>DIFF</div>",

        "<div>CASA</div><div>TRASF</div><div>VS &gt;50%</div>",

        "<div>STRISCIA</div><div>PT</div>",

        "</div>",

    ]

    for idx, r in enumerate(rows, start=1):

        if idx == 1:

            html_parts.append('<div class="zone-tag zone-promo">Promozione diretta in DR1</div>')

            zone_cls = "row-promo"

        elif idx == 2:

            html_parts.append('<div class="zone-tag zone-po">Play-Off Promozione (2ª + Miglior 3ª)</div>')

            zone_cls = "row-po"

        elif idx == 3:

            zone_cls = "row-po"

        elif idx == 4:

            html_parts.append('<div class="zone-tag zone-pout">Zona Playout / Salvezza</div>')

            zone_cls = "row-pout"

        else:

            zone_cls = "row-pout"



        squadra = r["squadra"]

        hi_cls = " row-highlight-team" if squadra == HIGHLIGHT_TEAM else ""

        team_q = quote(squadra, safe="")

        logo_html = logo_html_map.get(f"board::{squadra}", '<div class="b-pos">🏀</div>')

        streak_html = _render_streak_html(r["streak_events"])

        diff_val = r["diff"]

        diff_str = f"+{diff_val}" if diff_val > 0 else str(diff_val)

        diff_color = "#4ade80" if diff_val > 0 else ("#f87171" if diff_val < 0 else "#e2e8f0")



        html_parts.append(

            f'<div class="board-row {zone_cls}{hi_cls}">'

            f'<div class="b-pos">{idx}°</div>'

            f"<div>{logo_html}</div>"

            f'<div><a class="team-link" href="?team={team_q}" target="_self">{squadra}</a></div>'

            f'<div class="b-val">{r["p"]}</div>'

            f'<div class="b-val" style="color:#4ade80;">{r["w"]}</div>'

            f'<div class="b-val" style="color:#f87171;">{r["l"]}</div>'

            f'<div class="b-val">{r["pf_g"]:.1f}</div>'

            f'<div class="b-val">{r["ps_g"]:.1f}</div>'

            f'<div class="b-val" style="color:{diff_color};font-weight:900;">{diff_str}</div>'

            f'<div class="b-val">{r["home_w"]}-{r["home_l"]}</div>'

            f'<div class="b-val">{r["away_w"]}-{r["away_l"]}</div>'

            f'<div class="b-val">{r["vs50_w"]}-{r["vs50_l"]}</div>'

            f'<div style="display:flex;justify-content:center;">{streak_html}</div>'

            f'<div class="b-pts">{r["pts"]}</div>'

            f"</div>"

        )

    html_parts.append("</div>")

    st.markdown("".join(html_parts), unsafe_allow_html=True)



    _render_league_level_panel(girone, rows, logo_html_map, games_df=games_df)





def render_thirds_board(thirds: list[dict], logo_html_map: dict[str, str]) -> None:

    html_parts = [

        '<div class="board-box">',

        '<div class="board-head board-head-thirds">',

        "<div>POS</div><div></div><div class='left'>3ª CLASSIFICATA</div>",

        "<div>G</div><div>V</div><div>P</div><div>DIFF</div><div>STRISCIA</div><div>PT</div>",

        "</div>",

    ]

    for idx, r in enumerate(thirds, start=1):

        qual = idx == 1

        row_cls = "row-qual" if qual else "row-out"

        badge = '<span class="badge-ok">QUALIFICATA PLAY-OFF</span>' if qual else '<span class="badge-no">NON QUALIFICATA</span>'

        squadra = r["squadra"]

        hi_cls = " row-highlight-team" if squadra == HIGHLIGHT_TEAM else ""

        team_q = quote(squadra, safe="")

        logo_html = logo_html_map.get(f"board::{squadra}", '<div class="b-pos">🏀</div>')

        streak_html = _render_streak_html(r["streak_events"])

        diff_val = r["diff"]

        diff_str = f"+{diff_val}" if diff_val > 0 else str(diff_val)



        html_parts.append(

            f'<div class="board-row board-row-thirds {row_cls}{hi_cls}">'

            f'<div class="b-pos">{idx}°</div>'

            f"<div>{logo_html}</div>"

            f'<div><a class="team-link" href="?team={team_q}" target="_self">{squadra}</a>{badge}'

            f'<div class="b-sub">3ª {r["girone"]}</div></div>'

            f'<div class="b-val">{r["p"]}</div>'

            f'<div class="b-val" style="color:#4ade80;">{r["w"]}</div>'

            f'<div class="b-val" style="color:#f87171;">{r["l"]}</div>'

            f'<div class="b-val">{diff_str}</div>'

            f'<div style="display:flex;justify-content:center;">{streak_html}</div>'

            f'<div class="b-pts">{r["pts"]}</div>'

            f"</div>"

        )

    html_parts.append("</div>")

    st.markdown("".join(html_parts), unsafe_allow_html=True)





def render_top_scorers_tab(games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:

    st.markdown("### 🏀 Classifica Marcatori — Serie DR2 Puglia")

    st.caption(

        "Statistiche calcolate automaticamente dai tabellini ufficiali registrati. "

        "Clicca sul nome di un giocatore per aprire il suo storico partite e le medie dettagliate."

    )



    f1, f2, f3, f4 = st.columns([1.2, 1.3, 1.2, 1.1])

    with f1:

        girone_filter = st.selectbox(

            "Girone",

            ["Tutti i Gironi", "Girone A", "Girone B", "Girone C"],

            index=0,

            key="scorers_girone_filter",

        )

    with f2:

        if girone_filter == "Tutti i Gironi":

            all_teams_opt = ["Tutte le Squadre"] + sorted(

                [t["squadra"] for items in GIRONI_TEAMS.values() for t in items]

            )

        else:

            all_teams_opt = ["Tutte le Squadre"] + sorted(

                [t["squadra"] for t in GIRONI_TEAMS.get(girone_filter, [])]

            )

        team_filter = st.selectbox(

            "Squadra",

            all_teams_opt,

            index=0,

            key="scorers_team_filter",

        )

    with f3:

        sort_mode = st.selectbox(

            "Ordina per",

            [

                "Punti Totali (PUN)",

                "Media Punti / Partita (PPG)",

                "Triple Segnate (3PT)",

                "Tiri Liberi Segnati (TL)",

            ],

            index=0,

            key="scorers_sort_mode",

        )

    with f4:

        search_player = st.text_input(

            "Cerca giocatore",

            value="",

            placeholder="Es. Derosa, Mariani...",

            key="scorers_search_input",

        ).strip().lower()



    played_df = games_df[

        games_df["Stato"].astype(str).str.strip().str.lower() == "giocata"

    ].copy()

    if girone_filter != "Tutti i Gironi":

        played_df = played_df[played_df["Girone"] == girone_filter]



    agg: dict[tuple[str, str], dict] = {}

    for g in played_df.itertuples(index=False):

        gid = str(g.ID_Partita)

        g_girone = str(g.Girone)

        det = _get_match_detail(gid)

        for side_team, p_list in (

            (str(g.Casa), det.get("home_players", [])),

            (str(g.Trasferta), det.get("away_players", [])),

        ):

            if team_filter != "Tutte le Squadre" and side_team != team_filter:

                continue

            for p in p_list:

                raw_name = str(p.get("Giocatore", "")).strip()

                if not raw_name:

                    continue

                is_ne = "(N.E.)" in raw_name.upper() or "(NE)" in raw_name.upper()

                clean_name = re.sub(r"\s*\(N\.?E\.?\)", "", raw_name, flags=re.IGNORECASE).strip()

                if not clean_name:

                    continue

                key = (side_team, clean_name)

                if key not in agg:

                    agg[key] = {

                        "squadra": side_team,

                        "girone": g_girone,

                        "giocatore": clean_name,

                        "num": "",

                        "gp": 0,

                        "pts": 0,

                        "t2_r": 0,

                        "t3_r": 0,

                        "tl_r": 0,

                        "high": 0,

                    }

                rec = agg[key]

                j_num = _normalize_jersey_str(p.get("NUM", ""), raw_name)

                if j_num != "" and rec["num"] == "":

                    rec["num"] = j_num



                pts = int(p.get("PUN", 0) or 0)

                t2 = int(p.get("2PT_R", 0) or 0)

                t3 = int(p.get("3PT_R", 0) or 0)

                tl = int(p.get("TL_R", 0) or 0)



                if not is_ne:

                    rec["gp"] += 1

                    rec["pts"] += pts

                    rec["t2_r"] += t2

                    rec["t3_r"] += t3

                    rec["tl_r"] += tl

                    if pts > rec["high"]:

                        rec["high"] = pts



    rows = [r for r in agg.values() if r["gp"] > 0]

    if search_player:

        rows = [

            r

            for r in rows

            if search_player in r["giocatore"].lower() or search_player in r["squadra"].lower()

        ]



    for r in rows:

        r["ppg"] = round(r["pts"] / r["gp"], 1) if r["gp"] > 0 else 0.0



    if sort_mode == "Media Punti / Partita (PPG)":

        rows.sort(key=lambda r: (-r["ppg"], -r["pts"], r["giocatore"]))

    elif sort_mode == "Triple Segnate (3PT)":

        rows.sort(key=lambda r: (-r["t3_r"], -r["pts"], r["giocatore"]))

    elif sort_mode == "Tiri Liberi Segnati (TL)":

        rows.sort(key=lambda r: (-r["tl_r"], -r["pts"], r["giocatore"]))

    else:

        rows.sort(key=lambda r: (-r["pts"], -r["ppg"], r["giocatore"]))



    if not rows:

        st.info("Nessun marcatore trovato con i filtri selezionati.")

        return



    top_pts = max(rows, key=lambda r: (r["pts"], r["ppg"]))

    top_ppg = max(rows, key=lambda r: (r["ppg"], r["pts"]))

    top_3pt = max(rows, key=lambda r: (r["t3_r"], r["pts"]))

    top_high = max(rows, key=lambda r: (r["high"], r["pts"]))



    k1, k2, k3, k4 = st.columns(4)

    with k1:

        st.metric("👑 Capocannoniere (PUN)", top_pts["giocatore"], f"{top_pts['pts']} PT ({top_pts['gp']} G)")

    with k2:

        st.metric("🔥 Miglior Media (PPG)", top_ppg["giocatore"], f"{top_ppg['ppg']:.1f} PT/G")

    with k3:

        st.metric("🎯 Re delle Triple (3PT)", top_3pt["giocatore"], f"{top_3pt['t3_r']} Triple")

    with k4:

        st.metric("💥 High Score Partita", top_high["giocatore"], f"{top_high['high']} PT in 1 gara")



    html_parts = [

        '<div class="board-box">',

        '<div class="scorers-head">',

        "<div>POS</div><div></div><div class='left'>GIOCATORE</div><div class='left'>SQUADRA</div>",

        "<div>GIR</div><div>G</div><div>PUN</div><div>PPG</div>",

        "<div>2PT</div><div>3PT</div><div>TL</div><div>HIGH</div>",

        "</div>",

    ]



    for idx, r in enumerate(rows[:100], start=1):

        rank_cls = " top-1" if idx == 1 else (" top-2" if idx == 2 else (" top-3" if idx == 3 else ""))

        tor_cls = " toritto-player" if r["squadra"] == HIGHLIGHT_TEAM else ""

        logo_html = logo_html_map.get(f"board::{r['squadra']}", '<div class="b-pos">🏀</div>')

        num_badge = f'<span class="sc-num-pill">#{r["num"]}</span>' if r["num"] != "" else ""

        p_q = quote(r["giocatore"], safe="")

        t_q = quote(r["squadra"], safe="")

        gir_short = r["girone"].replace("Girone ", "")

        high_str = f"{r['high']}" if r["high"] > 0 else "—"



        html_parts.append(

            f'<div class="scorer-row{rank_cls}{tor_cls}">'

            f'<div class="b-pos">{idx}°</div>'

            f"<div>{logo_html}</div>"

            f'<div>{num_badge}<a class="scorer-player-link" href="?team={t_q}&player={p_q}" target="_self">{html_lib.escape(r["giocatore"])}</a></div>'

            f'<div><a class="scorer-team-link" href="?team={t_q}" target="_self">{html_lib.escape(r["squadra"])}</a></div>'

            f'<div class="b-val" style="color:#93c5fd;">{gir_short}</div>'

            f'<div class="b-val">{r["gp"]}</div>'

            f'<div class="b-pts">{r["pts"]}</div>'

            f'<div class="b-val" style="color:#4ade80;font-weight:900;">{r["ppg"]:.1f}</div>'

            f'<div class="b-val">{r["t2_r"]}</div>'

            f'<div class="b-val" style="color:#38bdf8;">{r["t3_r"]}</div>'

            f'<div class="b-val">{r["tl_r"]}</div>'

            f'<div class="b-val" style="color:#fbbf24;">{high_str}</div>'

            f"</div>"

        )



    html_parts.append("</div>")

    st.markdown("".join(html_parts), unsafe_allow_html=True)





def _format_cal_date_and_time(raw_data: str) -> tuple[str, str]:

    tokens = str(raw_data or "").strip().split()

    if len(tokens) >= 3:

        return tokens[1], f"ore {tokens[2]}"

    if len(tokens) == 2:

        return tokens[0], f"ore {tokens[1]}"

    return str(raw_data or ""), ""





def _render_calendar_match_card(g, logo_html_map: dict[str, str]) -> str:

    gid = quote(str(g.ID_Partita), safe="")

    giornata = int(g.Giornata)

    girone_lbl = str(g.Girone)

    date_lbl, time_lbl = _format_cal_date_and_time(str(g.Data))

    casa = str(g.Casa)

    trasferta = str(g.Trasferta)

    stato = str(g.Stato).strip()

    is_played = stato.lower() == "giocata"

    p_casa = int(g.Punti_Casa)

    p_trasf = int(g.Punti_Trasferta)



    home_src = logo_html_map.get(f"raw_src::{casa}", "")

    away_src = logo_html_map.get(f"raw_src::{trasferta}", "")

    home_logo = f'<img class="cal-side-logo" src="{home_src}" alt="" loading="lazy" />' if home_src else "🏀"

    away_logo = f'<img class="cal-side-logo" src="{away_src}" alt="" loading="lazy" />' if away_src else "🏀"



    home_win = is_played and p_casa > p_trasf

    away_win = is_played and p_trasf > p_casa

    home_name_cls = "cal-side-name win" if home_win else "cal-side-name"

    away_name_cls = "cal-side-name win" if away_win else "cal-side-name"



    if is_played:

        h_pts_cls = "cal-pts-win" if home_win else "cal-pts-lose"

        a_pts_cls = "cal-pts-win" if away_win else "cal-pts-lose"

        score_html = f'<span class="{h_pts_cls}">{p_casa}</span> <span style="color:#64748b;">-</span> <span class="{a_pts_cls}">{p_trasf}</span>'

        sub_html = '<div class="cal-state-sub done">FINALE</div>'

    else:

        score_html = '<span class="cal-pts-vs">VS</span>'

        sub_html = f'<div class="cal-state-sub todo">{html_lib.escape(time_lbl) if time_lbl else "DA GIOCARE"}</div>'



    return (

        f'<a class="cal-row-link" href="?match={gid}" target="_self">'

        f'<div class="cal-row-card">'

        f'<div class="cal-round-col">'

        f'<div class="cal-round-league">DR2 Puglia • {html_lib.escape(girone_lbl)}</div>'

        f'<div class="cal-round-num">Giornata {giornata}</div>'

        f'<div class="cal-round-date">{html_lib.escape(date_lbl)}</div>'

        f"</div>"

        f'<div class="cal-side-home">'

        f'<span class="{home_name_cls}">{html_lib.escape(casa)}</span>'

        f"{home_logo}"

        f"</div>"

        f'<div class="cal-score-box">'

        f'<div class="cal-score-line">{score_html}</div>'

        f"{sub_html}"

        f"</div>"

        f'<div class="cal-side-away">'

        f"{away_logo}"

        f'<span class="{away_name_cls}">{html_lib.escape(trasferta)}</span>'

        f"</div>"

        f"</div>"

        f"</a>"

    )





def _render_calendar_table_block(df_sub: pd.DataFrame, logo_html_map: dict[str, str]) -> None:

    if df_sub.empty:

        return

    rows_html = [_render_calendar_match_card(g, logo_html_map) for g in df_sub.itertuples(index=False)]

    board_html = (

        '<div class="cal-board">'

        '<div class="cal-board-head">'

        '<div class="c-left">Giornata &amp; Data</div>'

        '<div class="c-right">Squadra Casa</div>'

        '<div class="c-center">Risultato</div>'

        '<div class="c-left">Squadra Trasferta</div>'

        "</div>"

        f"{''.join(rows_html)}"

        "</div>"

    )

    st.markdown(board_html, unsafe_allow_html=True)





def render_calendar_tab(games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:

    st.markdown("### 📅 Calendario Completo — Divisione Regionale 2 Puglia")



    st.markdown(

        '<div class="cal-filter-banner">'

        '<div>'

        '<div class="cal-filter-title">🔎 Filtra Giornate e Squadre</div>'

        '<div class="cal-filter-sub">Seleziona più giornate o squadre contemporaneamente per consultare subito le partite</div>'

        "</div>"

        '<div class="cal-filter-pills">'

        '<span class="cal-pill">Andata: <span>G1 – G11</span></span>'

        '<span class="cal-pill">Ritorno: <span>G12 – G22</span></span>'

        "</div>"

        "</div>",

        unsafe_allow_html=True,

    )



    f1, f2, f3 = st.columns([1.0, 1.35, 1.45])

    with f1:

        girone_sel = st.selectbox(

            "Girone",

            ["Girone A", "Girone B", "Girone C", "Tutti i Gironi"],

            index=0,

            key="cal_girone_filter",

        )



    df_view = games_df.copy()

    if girone_sel != "Tutti i Gironi":

        df_view = df_view[df_view["Girone"] == girone_sel]

        team_options = sorted([t["squadra"] for t in GIRONI_TEAMS.get(girone_sel, [])])

    else:

        team_options = sorted(

            [t["squadra"] for items in GIRONI_TEAMS.values() for t in items]

        )



    giornate_avail = sorted(df_view["Giornata"].unique().tolist())



    with f2:

        selected_giornate = st.multiselect(

            "Giornate (selezione multipla)",

            options=giornate_avail,

            default=[],

            format_func=lambda g_num: f"Giornata {g_num} ({'Andata' if g_num <= 11 else 'Ritorno'})",

            placeholder="Tutte le giornate (1–22)...",

            key="cal_giornate_multiselect",

        )



    with f3:

        selected_teams = st.multiselect(

            "Squadre (selezione multipla)",

            options=team_options,

            default=[],

            placeholder="Tutte le squadre del girone...",

            key="cal_teams_multiselect",

        )



    if selected_giornate:

        df_view = df_view[df_view["Giornata"].isin(selected_giornate)]

    if selected_teams:

        team_set = set(selected_teams)

        df_view = df_view[

            df_view["Casa"].isin(team_set) | df_view["Trasferta"].isin(team_set)

        ]



    df_view = df_view.sort_values(by=["Giornata", "Girone", "ID_Partita"])



    if df_view.empty:

        st.info("Nessuna partita trovata con i filtri selezionati.")

        return



    tot_shown = len(df_view)

    played_shown = int((df_view["Stato"].astype(str).str.strip().str.lower() == "giocata").sum())

    st.caption(

        f"Visualizzate **{tot_shown}** partite ({played_shown} giocate, {tot_shown - played_shown} da giocare). "

        "Clicca su una partita per aprire il tabellino completo."

    )



    if selected_giornate or selected_teams:

        _render_calendar_table_block(df_view, logo_html_map)

        return



    andata_df = df_view[df_view["Giornata"] <= 11]

    ritorno_df = df_view[df_view["Giornata"] >= 12]



    if not andata_df.empty:

        st.markdown('<div class="cal-phase-hdr">🏀 Girone di Andata (Giornate 1 – 11)</div>', unsafe_allow_html=True)

        _render_calendar_table_block(andata_df, logo_html_map)



    if not ritorno_df.empty:

        st.markdown('<div class="cal-phase-hdr">🔄 Girone di Ritorno (Giornate 12 – 22)</div>', unsafe_allow_html=True)

        _render_calendar_table_block(ritorno_df, logo_html_map)





# ==========================================

# LOGICA DETTAGLIO PARTITA & TABELLINO LBA

# ==========================================





def _normalize_player_row(raw: dict) -> dict:

    gioc = str(raw.get("Giocatore", "")).strip()

    explicit_num = raw.get("NUM", raw.get("#", raw.get("Numero", "")))

    resolved_num = _extract_jersey_number(gioc, explicit_num)

    cleaned_name = re.sub(r"^\s*#?(?:00|\d{1,2})\s+", "", gioc).strip() or gioc

    return {

        "Giocatore": cleaned_name,

        "NUM": resolved_num,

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

    qh = raw.get("quarters_home", [0, 0, 0, 0])

    qa = raw.get("quarters_away", [0, 0, 0, 0])

    qh = [int(qh[i]) if i < len(qh) else 0 for i in range(4)]

    qa = [int(qa[i]) if i < len(qa) else 0 for i in range(4)]

    return {

        "coach_home": str(raw.get("coach_home", "") or ""),

        "coach_away": str(raw.get("coach_away", "") or ""),

        "quarters_home": qh,

        "quarters_away": qa,

        "ot_home": int(raw.get("ot_home", 0) or 0),

        "ot_away": int(raw.get("ot_away", 0) or 0),

        "home_players": [_normalize_player_row(p) for p in raw.get("home_players", []) if isinstance(p, dict)],

        "away_players": [_normalize_player_row(p) for p in raw.get("away_players", []) if isinstance(p, dict)],

    }





def _has_advanced_boxscore(players: list[dict]) -> bool:

    for p in players:

        if any(

            int(p.get(k, 0) or 0) > 0

            for k in ("2PT_T", "3PT_T", "TL_T", "RIM_O", "RIM_D", "ASS", "F_C", "F_S", "PAL_P", "PAL_R", "ST_D", "ST_S")

        ):

            return True

        if str(p.get("MIN", "0")).strip() not in ("", "0", "0:00", "00:00"):

            return True

        if bool(p.get("SF", False)):

            return True

    return False





def _pct_str(made: int, att: int) -> str:

    if att <= 0:

        return "0%"

    return f"{round((made / att) * 100)}%"





def _render_lba_team_table(

    team_name: str,

    coach_name: str,

    players: list[dict],

    logo_html_map: dict[str, str],

) -> None:

    logo_html = logo_html_map.get(f"lba::{team_name}", "")

    coach_html = f'<div class="lba-team-coach">Coach: {html_lib.escape(coach_name)}</div>' if coach_name.strip() else ""

    banner_html = (

        f'<div class="lba-team-banner">'

        f'<div class="lba-banner-left">{logo_html}'

        f'<div><div class="lba-team-title">{html_lib.escape(team_name)}</div>{coach_html}</div>'

        f"</div>"

        f'<div class="lba-tag-pill">Tabellino Ufficiale</div>'

        f"</div>"

    )



    if not players:

        st.markdown(

            f'<div class="lba-box-card">{banner_html}'

            '<div style="padding:18px;color:#475569;font-size:13px;font-weight:700;">'

            "Tabellino giocatori non ancora disponibile per questa gara."

            "</div></div>",

            unsafe_allow_html=True,

        )

        return



    full_mode = _has_advanced_boxscore(players)



    if not full_mode:

        rows_html = []

        tot_pts = 0

        tot_3pt = 0

        for p in players:

            pts = int(p["PUN"])

            t3 = int(p["3PT_R"])

            tot_pts += pts

            tot_3pt += t3

            num_badge = f'<span class="num-badge">{_format_jersey_display(p["NUM"])}</span>' if str(p["NUM"]).strip() else ""

            rows_html.append(

                "<tr>"

                f'<td class="player-name">{num_badge}{html_lib.escape(p["Giocatore"])}</td>'

                f'<td class="pts-val">{pts}</td>'

                f"<td>{t3 if t3 > 0 else '—'}</td>"

                "</tr>"

            )

        rows_html.append(

            '<tr class="total-row">'

            '<td class="player-name">TOTALE SQUADRA</td>'

            f'<td class="pts-val">{tot_pts}</td>'

            f"<td>{tot_3pt}</td>"

            "</tr>"

        )

        table_html = (

            f'<div class="lba-box-card">{banner_html}'

            '<div class="lba-table-wrap"><table class="lba-box compact-stats">'

            "<thead><tr>"

            '<th class="sub-hdr left-col">GIOCATORE</th>'

            '<th class="sub-hdr pts-col">PUN</th>'

            '<th class="sub-hdr">3PT SEGNATI</th>'

            "</tr></thead>"

            f"<tbody>{''.join(rows_html)}</tbody>"

            "</table></div></div>"

        )

        st.markdown(table_html, unsafe_allow_html=True)

        return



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

    rows_html = []

    for p in players:

        for k in tot:

            tot[k] += int(p.get(k, 0) or 0)



        t2_r, t2_t = int(p["2PT_R"]), int(p["2PT_T"])

        t3_r, t3_t = int(p["3PT_R"]), int(p["3PT_T"])

        tl_r, tl_t = int(p["TL_R"]), int(p["TL_T"])

        tot_r = t2_r + t3_r

        tot_t = t2_t + t3_t

        rim_o, rim_d = int(p["RIM_O"]), int(p["RIM_D"])

        rim_tot = rim_o + rim_d

        pm_val = int(p["PM"])

        pm_cls = "pm-pos" if pm_val > 0 else ("pm-neg" if pm_val < 0 else "")

        pm_txt = _format_plus_minus(pm_val)

        sf_txt = "✓" if p["SF"] else ""

        num_badge = f'<span class="num-badge">{_format_jersey_display(p["NUM"])}</span>' if str(p["NUM"]).strip() else ""



        rows_html.append(

            "<tr>"

            f'<td class="player-name">{num_badge}{html_lib.escape(p["Giocatore"])}</td>'

            f'<td class="pts-val">{int(p["PUN"])}</td>'

            f"<td>{html_lib.escape(str(p['MIN']))}</td>"

            f'<td class="sf-check">{sf_txt}</td>'

            f"<td>{int(p['F_C'])}</td>"

            f"<td>{int(p['F_S'])}</td>"

            f"<td>{t2_r}/{t2_t}</td>"

            f'<td class="pct-val">{_pct_str(t2_r, t2_t)}</td>'

            f"<td>{int(p['SC'])}</td>"

            f"<td>{t3_r}/{t3_t}</td>"

            f'<td class="pct-val">{_pct_str(t3_r, t3_t)}</td>'

            f"<td>{tot_r}/{tot_t}</td>"

            f'<td class="pct-val">{_pct_str(tot_r, tot_t)}</td>'

            f"<td>{tl_r}/{tl_t}</td>"

            f'<td class="pct-val">{_pct_str(tl_r, tl_t)}</td>'

            f"<td>{rim_o}</td>"

            f"<td>{rim_d}</td>"

            f"<td><b>{rim_tot}</b></td>"

            f"<td>{int(p['ST_D'])}</td>"

            f"<td>{int(p['ST_S'])}</td>"

            f"<td>{int(p['PAL_P'])}</td>"

            f"<td>{int(p['PAL_R'])}</td>"

            f"<td>{int(p['ASS'])}</td>"

            f"<td><b>{int(p['EFF'])}</b></td>"

            f'<td class="{pm_cls}">{pm_txt}</td>'

            "</tr>"

        )



    tot_fg_r = tot["2PT_R"] + tot["3PT_R"]

    tot_fg_t = tot["2PT_T"] + tot["3PT_T"]

    tot_rim = tot["RIM_O"] + tot["RIM_D"]

    rows_html.append(

        '<tr class="total-row">'

        '<td class="player-name">TOTALE</td>'

        f'<td class="pts-val">{tot["PUN"]}</td>'

        "<td>200</td>"

        "<td>—</td>"

        f"<td>{tot['F_C']}</td>"

        f"<td>{tot['F_S']}</td>"

        f"<td>{tot['2PT_R']}/{tot['2PT_T']}</td>"

        f'<td class="pct-val">{_pct_str(tot["2PT_R"], tot["2PT_T"])}</td>'

        f"<td>{tot['SC']}</td>"

        f"<td>{tot['3PT_R']}/{tot['3PT_T']}</td>"

        f'<td class="pct-val">{_pct_str(tot["3PT_R"], tot["3PT_T"])}</td>'

        f"<td>{tot_fg_r}/{tot_fg_t}</td>"

        f'<td class="pct-val">{_pct_str(tot_fg_r, tot_fg_t)}</td>'

        f"<td>{tot['TL_R']}/{tot['TL_T']}</td>"

        f'<td class="pct-val">{_pct_str(tot["TL_R"], tot["TL_T"])}</td>'

        f"<td>{tot['RIM_O']}</td>"

        f"<td>{tot['RIM_D']}</td>"

        f"<td>{tot_rim}</td>"

        f"<td>{tot['ST_D']}</td>"

        f"<td>{tot['ST_S']}</td>"

        f"<td>{tot['PAL_P']}</td>"

        f"<td>{tot['PAL_R']}</td>"

        f"<td>{tot['ASS']}</td>"

        f"<td>{tot['EFF']}</td>"

        "<td>—</td>"

        "</tr>"

    )



    table_html = (

        f'<div class="lba-box-card">{banner_html}'

        '<div class="lba-table-wrap"><table class="lba-box full-stats">'

        "<thead>"

        "<tr>"

        '<th class="grp-empty" colspan="4"></th>'

        '<th class="grp-hdr" colspan="2">FALLI</th>'

        '<th class="grp-hdr" colspan="3">2 PUNTI</th>'

        '<th class="grp-hdr" colspan="2">3 PUNTI</th>'

        '<th class="grp-hdr" colspan="2">TOTALE</th>'

        '<th class="grp-hdr" colspan="2">TIRI LIBERI</th>'

        '<th class="grp-hdr" colspan="3">RIMBALZI</th>'

        '<th class="grp-hdr" colspan="2">STOPPATE</th>'

        '<th class="grp-hdr" colspan="2">PALLE</th>'

        '<th class="grp-empty" colspan="3"></th>'

        "</tr>"

        "<tr>"

        '<th class="sub-hdr left-col">GIOCATORE</th>'

        '<th class="sub-hdr pts-col">PUN</th>'

        '<th class="sub-hdr">MIN</th>'

        '<th class="sub-hdr">SF</th>'

        '<th class="sub-hdr">C</th>'

        '<th class="sub-hdr">S</th>'

        '<th class="sub-hdr">R/T</th>'

        '<th class="sub-hdr">%</th>'

        '<th class="sub-hdr">SC</th>'

        '<th class="sub-hdr">R/T</th>'

        '<th class="sub-hdr">%</th>'

        '<th class="sub-hdr">R/T</th>'

        '<th class="sub-hdr">%</th>'

        '<th class="sub-hdr">R/T</th>'

        '<th class="sub-hdr">%</th>'

        '<th class="sub-hdr">O</th>'

        '<th class="sub-hdr">D</th>'

        '<th class="sub-hdr">TOT</th>'

        '<th class="sub-hdr">D</th>'

        '<th class="sub-hdr">S</th>'

        '<th class="sub-hdr">P</th>'

        '<th class="sub-hdr">R</th>'

        '<th class="sub-hdr">ASS</th>'

        '<th class="sub-hdr">EFF</th>'

        '<th class="sub-hdr">+/-</th>'

        "</tr>"

        "</thead>"

        f"<tbody>{''.join(rows_html)}</tbody>"

        "</table></div></div>"

    )

    st.markdown(table_html, unsafe_allow_html=True)





def _select_starting_five(players: list[dict]) -> list[dict]:

    active = [p for p in players if "(N.E.)" not in p["Giocatore"].upper()]

    if not active:

        active = list(players)

    sf_marked = [p for p in active if p.get("SF")]

    if len(sf_marked) >= 5:

        return sf_marked[:5]

    chosen = list(sf_marked)

    chosen_names = {p["Giocatore"] for p in chosen}

    remaining = sorted(

        [p for p in active if p["Giocatore"] not in chosen_names],

        key=lambda x: (-int(x.get("PUN", 0)), x["Giocatore"]),

    )

    for p in remaining:

        if len(chosen) >= 5:

            break

        chosen.append(p)

    return chosen





def _short_surname(full_name: str) -> str:

    clean = re.sub(r"\(N\.E\.\)", "", full_name, flags=re.IGNORECASE).strip()

    parts = [tok for tok in clean.split() if tok]

    if not parts:

        return ""

    if len(parts) >= 2 and len(parts[-1]) <= 2 and parts[-1].endswith("."):

        return " ".join(parts[:-1])

    return parts[0]





def _render_jersey_badge(player: dict, fallback_num: int, team_name: str) -> str:

    pal = _get_team_palette(team_name)

    num_txt = _normalize_jersey_str(player.get("NUM", ""))

    if num_txt == "":

        num_txt = str(fallback_num)

    surname = html_lib.escape(_short_surname(player.get("Giocatore", "")))

    return (

        '<div class="jersey-card">'

        '<div class="jersey-svg-wrap">'

        '<svg viewBox="0 0 64 68" width="44" height="46" xmlns="http://www.w3.org/2000/svg">'

        '<path d="M18 4 L25 4 C26 11 38 11 39 4 L46 4 L55 17 L48 24 L46 21 L46 62 C46 64 44 65 42 65 L22 65 C20 65 18 64 18 62 L18 21 L16 24 L9 17 Z" '

        f'fill="{pal["primary"]}" stroke="{pal["secondary"]}" stroke-width="3.2" stroke-linejoin="round" />'

        f'<path d="M25 4 C26 11 38 11 39 4" fill="none" stroke="{pal["secondary"]}" stroke-width="2.4" />'

        f'<line x1="20" y1="58" x2="44" y2="58" stroke="{pal["secondary"]}" stroke-width="2.5" />'

        f'<text x="32" y="42" text-anchor="middle" fill="{pal["text"]}" font-size="18" font-weight="900" font-family="sans-serif">{html_lib.escape(num_txt)}</text>'

        "</svg>"

        "</div>"

        f'<div class="jersey-name">{surname}</div>'

        "</div>"

    )





def _render_roster_side_column(

    team_name: str,

    players: list[dict],

    starters: list[dict],

    logo_html_map: dict[str, str],

) -> str:

    pal = _get_team_palette(team_name)

    logo_src = logo_html_map.get(f"raw_src::{team_name}", "")

    logo_img = f'<img src="{logo_src}" alt="" />' if logo_src else "🏀"

    starter_names = {p["Giocatore"] for p in starters}

    bench = [p for p in players if p["Giocatore"] not in starter_names]



    def _line(p: dict, is_starter: bool) -> str:

        n_txt = _format_jersey_display(p.get("NUM", ""), "•")

        cls = "roster-player-line starter" if is_starter else "roster-player-line"

        border_style = f' style="border-left: 3.5px solid {pal["visible_main"]};"' if is_starter else ""

        return (

            f'<div class="{cls}"{border_style}>'

            f'<span class="roster-num-pill">{html_lib.escape(n_txt)}</span>'

            f'<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{html_lib.escape(p["Giocatore"])}</span>'

            f"</div>"

        )



    st_html = "".join(_line(p, True) for p in starters) if starters else '<div style="color:#94a3b8;font-size:11.5px;">Quintetto non definito</div>'

    bn_html = "".join(_line(p, False) for p in bench) if bench else '<div style="color:#94a3b8;font-size:11.5px;">Nessuna riserva registrata</div>'



    return (

        f'<div class="roster-side-card" style="border-top: 3px solid {pal["visible_main"]};">'

        f'<div class="roster-side-head">{logo_img}'

        f'<div style="min-width:0;">'

        f'<div style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{html_lib.escape(team_name)}</div>'

        f'<div style="font-size:10px;font-weight:700;color:#93c5fd;margin-top:2px;">Divisa: {html_lib.escape(pal["label"])}</div>'

        f'</div></div>'

        f'<div class="roster-group-lbl" style="color:{pal["visible_main"]};">Quintetto Base</div>'

        f"{st_html}"

        '<hr class="roster-divider" />'

        '<div class="roster-group-lbl" style="color:#94a3b8;">Panchina</div>'

        f"{bn_html}"

        "</div>"

    )





def _render_formation_court(

    casa: str,

    trasferta: str,

    home_players: list[dict],

    away_players: list[dict],

    logo_html_map: dict[str, str],

) -> None:

    st.markdown('<div class="md-sec-card"><div class="md-sec-title"><span>🏀 Formazione &amp; Quintetti Base</span></div>', unsafe_allow_html=True)

    if not home_players and not away_players:

        st.info("Inserisci i tabellini giocatori dall'Area Staff per visualizzare i quintetti sul parquet.")

        st.markdown("</div>", unsafe_allow_html=True)

        return



    h5 = _select_starting_five(home_players)

    a5 = _select_starting_five(away_players)



    def _half_html(five: list[dict], team_name: str, default_nums: list[int]) -> str:

        badges = [

            _render_jersey_badge(five[i], default_nums[i], team_name)

            for i in range(min(5, len(five)))

        ]

        top_row = "".join(badges[:2])

        mid_row = badges[2] if len(badges) >= 3 else ""

        bot_row = "".join(badges[3:5])

        return (

            '<div class="half-court-col">'

            f'<div class="half-row-top">{top_row}</div>'

            f'<div class="half-row-mid">{mid_row}</div>'

            f'<div class="half-row-bot">{bot_row}</div>'

            "</div>"

        )



    left_col_html = _render_roster_side_column(casa, home_players, h5, logo_html_map)

    right_col_html = _render_roster_side_column(trasferta, away_players, a5, logo_html_map)



    court_html = (

        '<div class="formation-3col">'

        f"{left_col_html}"

        '<div class="court-compact-wrap">'

        '<div class="court-stage">'

        '<svg class="court-svg-bg" viewBox="0 0 840 450" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">'

        '<rect x="12" y="12" width="816" height="426" rx="10" fill="none" stroke="rgba(226,232,240,0.45)" stroke-width="3" />'

        '<line x1="420" y1="12" x2="420" y2="438" stroke="rgba(226,232,240,0.45)" stroke-width="3" />'

        '<circle cx="420" cy="225" r="54" fill="none" stroke="rgba(226,232,240,0.45)" stroke-width="3" />'

        '<circle cx="420" cy="225" r="6" fill="rgba(251,191,36,0.7)" />'

        '<rect x="12" y="152" width="142" height="146" fill="rgba(29,78,216,0.18)" stroke="rgba(226,232,240,0.45)" stroke-width="2.5" />'

        '<circle cx="154" cy="225" r="52" fill="none" stroke="rgba(226,232,240,0.45)" stroke-width="2.5" />'

        '<path d="M 12 48 L 112 48 A 188 188 0 0 1 112 402 L 12 402" fill="none" stroke="rgba(251,191,36,0.52)" stroke-width="2.5" />'

        '<circle cx="52" cy="225" r="10" fill="none" stroke="#f97316" stroke-width="3" />'

        '<line x1="38" y1="204" x2="38" y2="246" stroke="#f8fafc" stroke-width="3.5" />'

        '<rect x="686" y="152" width="142" height="146" fill="rgba(220,38,38,0.18)" stroke="rgba(226,232,240,0.45)" stroke-width="2.5" />'

        '<circle cx="686" cy="225" r="52" fill="none" stroke="rgba(226,232,240,0.45)" stroke-width="2.5" />'

        '<path d="M 828 48 L 728 48 A 188 188 0 0 0 728 402 L 828 402" fill="none" stroke="rgba(251,191,36,0.52)" stroke-width="2.5" />'

        '<circle cx="788" cy="225" r="10" fill="none" stroke="#f97316" stroke-width="3" />'

        '<line x1="802" y1="204" x2="802" y2="246" stroke="#f8fafc" stroke-width="3.5" />'

        "</svg>"

        '<div class="court-players-layer">'

        f"{_half_html(h5, casa, [4, 7, 10, 12, 15])}"

        f"{_half_html(a5, trasferta, [5, 8, 11, 13, 21])}"

        "</div>"

        "</div>"

        "</div>"

        f"{right_col_html}"

        "</div>"

    )

    st.markdown(court_html, unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)





def _render_team_history_comparison(

    casa: str,

    trasferta: str,

    girone: str,

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

) -> None:

    played_df = games_df[

        (games_df["Girone"] == girone)

        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

    ].sort_values(by=["Giornata", "ID_Partita"], ascending=[False, False])



    def _team_col_html(team: str) -> str:

        src = logo_html_map.get(f"raw_src::{team}", "")

        img = f'<img src="{src}" alt="{team}" />' if src else "🏀"

        sub = played_df[(played_df["Casa"] == team) | (played_df["Trasferta"] == team)].head(5)

        items = []

        for g in sub.itertuples(index=False):

            is_home = str(g.Casa) == team

            opp = str(g.Trasferta) if is_home else str(g.Casa)

            pf = int(g.Punti_Casa) if is_home else int(g.Punti_Trasferta)

            ps = int(g.Punti_Trasferta) if is_home else int(g.Punti_Casa)

            won = pf > ps

            b_cls = "hist-badge-w" if won else "hist-badge-l"

            b_txt = f"G{int(g.Giornata)} • {'V' if won else 'P'}"

            where_tag = "(C)" if is_home else "(T)"

            gid = quote(str(g.ID_Partita), safe="")

            items.append(

                f'<a href="?match={gid}" target="_self" style="text-decoration:none;color:inherit;">'

                f'<div class="hist-item">'

                f'<span class="{b_cls}">{b_txt}</span>'

                f'<span style="color:#e2e8f0;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{where_tag} vs {html_lib.escape(opp)}</span>'

                f'<span class="hist-score">{pf} - {ps}</span>'

                f"</div></a>"

            )

        if not items:

            items.append('<div style="color:#94a3b8;font-size:12px;">Nessuna partita giocata finora.</div>')

        return f'<div class="hist-col"><div class="hist-col-head">{img}<span>{html_lib.escape(team)}</span></div>{"".join(items)}</div>'



    st.markdown(

        '<div class="md-sec-card"><div class="md-sec-title"><span>📈 Ultime 5 Partite delle Due Squadre</span></div>'

        f'<div class="hist-grid">{_team_col_html(casa)}{_team_col_html(trasferta)}</div></div>',

        unsafe_allow_html=True,

    )





def _compute_team_scouting_profile(team_name: str, girone: str, games_df: pd.DataFrame) -> dict:

    played = games_df[

        (games_df["Girone"] == girone)

        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

        & ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))

    ].sort_values(by=["Giornata", "ID_Partita"])



    tot_games = 0

    wins = 0

    pf_tot = 0

    ps_tot = 0

    q_pf = [0, 0, 0, 0]

    q_ps = [0, 0, 0, 0]

    q_games = 0



    starter_pts_tot = 0

    bench_pts_tot = 0

    boxscore_games = 0



    player_agg: dict[str, dict] = {}

    lineup_agg: dict[tuple[str, ...], dict] = {}



    for g in played.itertuples(index=False):

        gid = str(g.ID_Partita)

        is_home = str(g.Casa) == team_name

        pf = int(g.Punti_Casa) if is_home else int(g.Punti_Trasferta)

        ps = int(g.Punti_Trasferta) if is_home else int(g.Punti_Casa)

        tot_games += 1

        if pf > ps:

            wins += 1

        pf_tot += pf

        ps_tot += ps



        det = _get_match_detail(gid)

        qh = det.get("quarters_home", [0, 0, 0, 0])

        qa = det.get("quarters_away", [0, 0, 0, 0])

        if sum(qh) > 0 or sum(qa) > 0:

            q_games += 1

            for i in range(4):

                q_pf[i] += int(qh[i]) if is_home else int(qa[i])

                q_ps[i] += int(qa[i]) if is_home else int(qh[i])



        plist = det.get("home_players", []) if is_home else det.get("away_players", [])

        if plist:

            boxscore_games += 1

            starters_this_game = _select_starting_five(plist)

            starter_names = {p["Giocatore"] for p in starters_this_game}

            s_pts = sum(int(p.get("PUN", 0) or 0) for p in plist if p["Giocatore"] in starter_names)

            b_pts = sum(int(p.get("PUN", 0) or 0) for p in plist if p["Giocatore"] not in starter_names)

            starter_pts_tot += s_pts

            bench_pts_tot += b_pts



            lu_key = tuple(sorted(starter_names))

            if len(lu_key) == 5:

                if lu_key not in lineup_agg:

                    lineup_agg[lu_key] = {"games": 0, "wins": 0, "diff_sum": 0, "s_pts_sum": 0}

                lineup_agg[lu_key]["games"] += 1

                if pf > ps:

                    lineup_agg[lu_key]["wins"] += 1

                lineup_agg[lu_key]["diff_sum"] += (pf - ps)

                lineup_agg[lu_key]["s_pts_sum"] += s_pts



            for p in plist:

                raw_n = str(p.get("Giocatore", "")).strip()

                if not raw_n:

                    continue

                is_ne = "(N.E.)" in raw_n.upper() or "(NE)" in raw_n.upper()

                clean_n = re.sub(r"\s*\(N\.?E\.?\)", "", raw_n, flags=re.IGNORECASE).strip()

                if not clean_n:

                    continue

                if clean_n not in player_agg:

                    player_agg[clean_n] = {

                        "name": clean_n,

                        "num": "",

                        "gp": 0,

                        "starts": 0,

                        "pts": 0,

                        "t3": 0,

                        "tl": 0,

                        "rim": 0,

                        "ass": 0,

                        "eff": 0,

                    }

                rec = player_agg[clean_n]

                j_num = _normalize_jersey_str(p.get("NUM", ""), raw_n)

                if j_num != "" and rec["num"] == "":

                    rec["num"] = j_num

                if not is_ne:

                    rec["gp"] += 1

                    if raw_n in starter_names or clean_n in starter_names:

                        rec["starts"] += 1

                    rec["pts"] += int(p.get("PUN", 0) or 0)

                    rec["t3"] += int(p.get("3PT_R", 0) or 0)

                    rec["tl"] += int(p.get("TL_R", 0) or 0)

                    rec["rim"] += int(p.get("RIM_O", 0) or 0) + int(p.get("RIM_D", 0) or 0)

                    rec["ass"] += int(p.get("ASS", 0) or 0)

                    rec["eff"] += int(p.get("EFF", 0) or 0)



    players_list = list(player_agg.values())

    for r in players_list:

        r["ppg"] = round(r["pts"] / r["gp"], 1) if r["gp"] > 0 else 0.0



    prob_starters = sorted(

        [r for r in players_list if r["gp"] > 0],

        key=lambda x: (-x["starts"], -x["ppg"], -x["pts"], x["name"]),

    )[:5]



    best_lineup = None

    if lineup_agg:

        best_key, best_val = max(

            lineup_agg.items(),

            key=lambda kv: (kv[1]["wins"], kv[1]["diff_sum"], kv[1]["s_pts_sum"]),

        )

        best_lineup = {

            "players": list(best_key),

            "games": best_val["games"],

            "wins": best_val["wins"],

            "avg_diff": round(best_val["diff_sum"] / best_val["games"], 1) if best_val["games"] > 0 else 0.0,

        }



    tot_box_pts = starter_pts_tot + bench_pts_tot

    starter_share = round((starter_pts_tot / tot_box_pts) * 100, 1) if tot_box_pts > 0 else 0.0

    bench_share = round(100.0 - starter_share, 1) if tot_box_pts > 0 else 0.0



    q_summary = []

    for i in range(4):

        avg_f = round(q_pf[i] / q_games, 1) if q_games > 0 else 0.0

        avg_s = round(q_ps[i] / q_games, 1) if q_games > 0 else 0.0

        q_summary.append(

            {

                "q": f"Q{i + 1}",

                "pf": avg_f,

                "ps": avg_s,

                "diff": round(avg_f - avg_s, 1),

            }

        )



    return {

        "team": team_name,

        "games": tot_games,

        "wins": wins,

        "losses": tot_games - wins,

        "pf_g": round(pf_tot / tot_games, 1) if tot_games > 0 else 0.0,

        "ps_g": round(ps_tot / tot_games, 1) if tot_games > 0 else 0.0,

        "diff_g": round((pf_tot - ps_tot) / tot_games, 1) if tot_games > 0 else 0.0,

        "q_games": q_games,

        "quarters": q_summary,

        "boxscore_games": boxscore_games,

        "starter_share": starter_share,

        "bench_share": bench_share,

        "prob_starters": prob_starters,

        "best_lineup": best_lineup,

        "top_scorers": sorted(

            [r for r in players_list if r["gp"] > 0],

            key=lambda x: (-x["ppg"], -x["pts"], x["name"]),

        ),

    }





def _render_scouting_tab(

    casa: str,

    trasferta: str,

    girone: str,

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

) -> None:

    prof_h = _compute_team_scouting_profile(casa, girone, games_df)

    prof_a = _compute_team_scouting_profile(trasferta, girone, games_df)



    st.markdown(

        '<div class="md-sec-card"><div class="md-sec-title">'

        '<span>🎯 Scouting Pre-Partita &amp; Match-Up</span>'

        '<span style="font-size:11px;color:#93c5fd;">Confronto statistico stagionale</span>'

        '</div>',

        unsafe_allow_html=True,

    )



    if prof_h["games"] == 0 and prof_a["games"] == 0:

        st.info("Nessuna partita giocata finora nel girone per elaborare lo scouting pre-gara.")

        st.markdown("</div>", unsafe_allow_html=True)

        return



    h_short = html_lib.escape(_short_surname(casa) if len(casa) > 16 else casa)

    a_short = html_lib.escape(_short_surname(trasferta) if len(trasferta) > 16 else trasferta)



    # 1. KPI Confronto Diretto

    def _duel_card(title: str, h_val: float, a_val: float, higher_is_better: bool = True, suffix: str = "") -> str:

        if higher_is_better:

            h_win = h_val > a_val

            a_win = a_val > h_val

        else:

            h_win = h_val < a_val

            a_win = a_val < h_val

        delta = round(h_val - a_val, 1)

        delta_str = f"{delta:+.1f}{suffix}" if delta != 0 else f"0.0{suffix}"

        return (

            '<div class="sc-comp-card">'

            f'<div class="sc-comp-title">{title}</div>'

            '<div class="sc-duel-row">'

            '<div class="sc-duel-side">'

            f'<span class="sc-duel-tag">{h_short}</span>'

            f'<span class="sc-duel-num {"better" if h_win else ""}">{h_val:.1f}{suffix}</span>'

            '</div>'

            '<span class="sc-duel-vs">VS</span>'

            '<div class="sc-duel-side right">'

            f'<span class="sc-duel-tag">{a_short}</span>'

            f'<span class="sc-duel-num {"better" if a_win else ""}">{a_val:.1f}{suffix}</span>'

            '</div>'

            '</div>'

            f'<div class="sc-duel-delta">Differenziale Casa/Trasf: {delta_str}</div>'

            '</div>'

        )



    duel_html = (

        '<div class="sc-comp-grid">'

        + _duel_card("Attacco (Punti Fatti / G)", prof_h["pf_g"], prof_a["pf_g"], True)

        + _duel_card("Difesa (Punti Subiti / G)", prof_h["ps_g"], prof_a["ps_g"], False)

        + _duel_card("Differenziale Medio / G", prof_h["diff_g"], prof_a["diff_g"], True)

        + _duel_card("Impatto Quintetto (% Punti)", prof_h["starter_share"], prof_a["starter_share"], True, "%")

        + "</div>"

    )

    st.markdown(duel_html, unsafe_allow_html=True)



    # 2. Analisi Quintetti Base & Impatto Panchina

    st.markdown("#### 👥 Quintetti Base Probabili & Impatto Panchina")

    col_l1, col_l2 = st.columns(2)



    def _render_lineup_box(prof: dict, col_obj) -> None:

        with col_obj:

            sq = prof["team"]

            pal = _get_team_palette(sq)

            src = logo_html_map.get(f"raw_src::{sq}", "")

            img = f'<img src="{src}" alt="" />' if src else "🏀"

            s_pct = prof["starter_share"]

            b_pct = prof["bench_share"]



            starters_rows = []

            for p in prof["prob_starters"]:

                num_s = _format_jersey_display(p["num"], "•")

                starters_rows.append(

                    '<div class="sc-starter-row">'

                    f'<span class="sc-st-num">{html_lib.escape(num_s)}</span>'

                    f'<span class="sc-st-name">{html_lib.escape(p["name"])}</span>'

                    f'<span class="sc-st-chip pts">{p["ppg"]:.1f} PPG</span>'

                    f'<span class="sc-st-chip">{p["t3"]} 3PT</span>'

                    f'<span class="sc-st-chip">{p["starts"]}/{p["gp"]} SF</span>'

                    "</div>"

                )

            if not starters_rows:

                starters_rows.append('<div style="color:#94a3b8;font-size:12px;">Nessun dato individuale disponibile.</div>')



            best_lu_html = ""

            if prof["best_lineup"]:

                blu = prof["best_lineup"]

                names_joined = " • ".join(_short_surname(n) for n in blu["players"])

                best_lu_html = (

                    '<div class="sc-best-lu-box">'

                    f'<div style="font-weight:900;color:#fbbf24;margin-bottom:3px;">🏆 Quintetto più efficace ({blu["wins"]}/{blu["games"]} V • Diff {blu["avg_diff"]:+.1f})</div>'

                    f'<div style="color:#e2e8f0;">{html_lib.escape(names_joined)}</div>'

                    "</div>"

                )



            card_html = (

                f'<div class="sc-lineup-card" style="border-top: 3px solid {pal["visible_main"]};">'

                f'<div class="sc-lineup-head">{img}<div class="sc-lineup-team">{html_lib.escape(sq)}</div></div>'

                '<div class="sc-lineup-body">'

                '<div class="sc-split-bar-wrap">'

                '<div class="sc-split-labels">'

                f'<span style="color:#fbbf24;">Quintetto Base: {s_pct:.1f}%</span>'

                f'<span style="color:#38bdf8;">Panchina: {b_pct:.1f}%</span>'

                "</div>"

                '<div class="sc-split-track">'

                f'<div class="sc-split-fill-s" style="width:{s_pct}%;"></div>'

                f'<div class="sc-split-fill-b" style="width:{b_pct}%;"></div>'

                "</div></div>"

                '<div style="font-size:11px;font-weight:800;text-transform:uppercase;color:#94a3b8;margin-bottom:6px;">Probabile Starting Five (per presenze &amp; PPG)</div>'

                f'<div class="sc-starter-list">{"".join(starters_rows)}</div>'

                f"{best_lu_html}"

                "</div></div>"

            )

            st.markdown(card_html, unsafe_allow_html=True)



    _render_lineup_box(prof_h, col_l1)

    _render_lineup_box(prof_a, col_l2)



    # 3. Andamento per Quarto (Q1 - Q4)

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    st.markdown("#### ⏱️ Andamento Medio per Quarto (Q1 – Q4)")

    if prof_h["q_games"] == 0 and prof_a["q_games"] == 0:

        st.caption("Nessun parziale quarto registrato finora per queste due squadre.")

    else:

        q_cards = []

        for idx in range(4):

            qh = prof_h["quarters"][idx]

            qa = prof_a["quarters"][idx]

            dh = f"{qh['diff']:+.1f}"

            da = f"{qa['diff']:+.1f}"

            dh_cls = "q-pill-pos" if qh["diff"] > 0 else ("q-pill-neg" if qh["diff"] < 0 else "q-pill-zero")

            da_cls = "q-pill-pos" if qa["diff"] > 0 else ("q-pill-neg" if qa["diff"] < 0 else "q-pill-zero")

            q_cards.append(

                '<div class="sc-q-card">'

                f'<div class="sc-q-hdr">{idx + 1}° Quarto</div>'

                '<div class="sc-q-team-row">'

                f'<span class="sc-q-tname" title="{html_lib.escape(casa)}">{h_short}</span>'

                f'<span class="sc-q-vals">{qh["pf"]:.1f}-{qh["ps"]:.1f}</span>'

                f'<span class="{dh_cls}" style="min-width:44px;text-align:center;font-size:11px;">{dh}</span>'

                '</div>'

                '<div class="sc-q-team-row">'

                f'<span class="sc-q-tname" title="{html_lib.escape(trasferta)}">{a_short}</span>'

                f'<span class="sc-q-vals">{qa["pf"]:.1f}-{qa["ps"]:.1f}</span>'

                f'<span class="{da_cls}" style="min-width:44px;text-align:center;font-size:11px;">{da}</span>'

                '</div>'

                '</div>'

            )

        st.markdown(f'<div class="sc-q-grid">{"".join(q_cards)}</div>', unsafe_allow_html=True)



    # 4. Top Players a Confronto (PPG)

    st.markdown("#### 🌟 Top Giocatori per Media Punti (PPG)")

    c_top1, c_top2 = st.columns(2)

    for prof_obj, target_col in ((prof_h, c_top1), (prof_a, c_top2)):

        with target_col:

            top_list = prof_obj["top_scorers"][:6]

            if not top_list:

                st.caption(f"Nessun dato giocatori registrato per {prof_obj['team']}.")

                continue

            df_tp = pd.DataFrame(

                [

                    {

                        "#": _format_jersey_display(r["num"]),

                        "Giocatore": r["name"],

                        "G": r["gp"],

                        "PUN": r["pts"],

                        "PPG": r["ppg"],

                        "3PT": r["t3"],

                        "TL": r["tl"],

                    }

                    for r in top_list

                ]

            )

            st.dataframe(df_tp, use_container_width=True, hide_index=True)



    st.markdown("</div>", unsafe_allow_html=True)





def render_match_detail_page(match_id: str, games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:

    st.markdown(MATCH_DETAIL_CSS, unsafe_allow_html=True)

    sub = games_df[games_df["ID_Partita"] == match_id]

    if sub.empty:

        st.error("Partita non trovata.")

        if st.button("← Torna alle Classifiche"):

            st.query_params.clear()

            st.rerun()

        return



    g = sub.iloc[0]

    casa = str(g["Casa"])

    trasferta = str(g["Trasferta"])

    girone = str(g["Girone"])

    giornata = int(g["Giornata"])

    data_str = str(g["Data"])

    stato = str(g["Stato"]).strip()

    is_played = stato.lower() == "giocata"

    p_casa = int(g["Punti_Casa"])

    p_trasf = int(g["Punti_Trasferta"])



    if st.button("← Torna a Classifiche e Calendario", key="back_from_match"):

        st.query_params.clear()

        st.rerun()



    detail = _get_match_detail(match_id)

    qh = detail["quarters_home"]

    qa = detail["quarters_away"]

    ot_h = detail["ot_home"]

    ot_a = detail["ot_away"]



    home_logo = logo_html_map.get(f"hero::{casa}", '<div class="md-logo-box">🏀</div>')

    away_logo = logo_html_map.get(f"hero::{trasferta}", '<div class="md-logo-box">🏀</div>')

    score_big = f"{p_casa} - {p_trasf}" if is_played else "VS"

    status_label = "FINALE" if is_played else "DA GIOCARE"



    hero_html = (

        f'<div class="md-hero">'

        f'<div class="md-grid">'

        f'<div class="md-team-block">{home_logo}<div class="md-team-name">{html_lib.escape(casa)}</div></div>'

        f'<div class="md-center">'

        f'<div class="md-date">{html_lib.escape(girone)} • Giornata {giornata} • {html_lib.escape(data_str)}</div>'

        f'<div class="md-score">{score_big}</div>'

        f'<div class="md-status">{status_label}</div>'

        f"</div>"

        f'<div class="md-team-block">{away_logo}<div class="md-team-name">{html_lib.escape(trasferta)}</div></div>'

        f"</div></div>"

    )

    st.markdown(hero_html, unsafe_allow_html=True)



    t_det1, t_det2 = st.tabs(["📊 Tabellini & Andamento", "🎯 Scouting & Confronto"])



    with t_det1:

        has_ot = ot_h > 0 or ot_a > 0

        ot_th = "<th>OT</th>" if has_ot else ""

        ot_td_h = f"<td>{ot_h}</td>" if has_ot else ""

        ot_td_a = f"<td>{ot_a}</td>" if has_ot else ""

        q_disp_h = [str(v) if (is_played and (sum(qh) > 0 or v > 0)) else "—" for v in qh]

        q_disp_a = [str(v) if (is_played and (sum(qa) > 0 or v > 0)) else "—" for v in qa]



        res_html = (

            '<div class="md-sec-card"><div class="md-sec-title"><span>📋 Risultato &amp; Parziali Quarti</span></div>'

            '<table class="md-res-table">'

            f"<thead><tr><th class='team-col'>Squadra</th><th>Q1</th><th>Q2</th><th>Q3</th><th>Q4</th>{ot_th}<th>Totale</th></tr></thead>"

            "<tbody>"

            f"<tr><td class='team-col'>{html_lib.escape(casa)}</td><td>{q_disp_h[0]}</td><td>{q_disp_h[1]}</td><td>{q_disp_h[2]}</td><td>{q_disp_h[3]}</td>{ot_td_h}<td class='tot-col'>{p_casa if is_played else '—'}</td></tr>"

            f"<tr><td class='team-col'>{html_lib.escape(trasferta)}</td><td>{q_disp_a[0]}</td><td>{q_disp_a[1]}</td><td>{q_disp_a[2]}</td><td>{q_disp_a[3]}</td>{ot_td_a}<td class='tot-col'>{p_trasf if is_played else '—'}</td></tr>"

            "</tbody></table></div>"

        )

        st.markdown(res_html, unsafe_allow_html=True)



        _render_lba_team_table(casa, detail["coach_home"], detail["home_players"], logo_html_map)

        _render_lba_team_table(trasferta, detail["coach_away"], detail["away_players"], logo_html_map)



        _render_formation_court(casa, trasferta, detail["home_players"], detail["away_players"], logo_html_map)



        _render_team_history_comparison(casa, trasferta, girone, games_df, logo_html_map)



    with t_det2:

        _render_scouting_tab(casa, trasferta, girone, games_df, logo_html_map)





# ==========================================

# PAGINA SQUADRA + POP-UP DETTAGLIO GIOCATORE

# ==========================================





def _collect_player_season_profile(

    team_name: str,

    player_name: str,

    games_df: pd.DataFrame,

) -> dict:

    target_clean = re.sub(r"\s*\(N\.?E\.?\)", "", str(player_name or ""), flags=re.IGNORECASE).strip()

    team_games = games_df[

        (games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name)

    ].sort_values(by=["Giornata", "ID_Partita"], ascending=[False, False])



    jersey_num = ""

    gp = 0

    ne_count = 0

    starts = 0

    tot_pts = 0

    tot_2pt_r = 0

    tot_2pt_t = 0

    tot_3pt_r = 0

    tot_3pt_t = 0

    tot_tl_r = 0

    tot_tl_t = 0

    tot_rim_o = 0

    tot_rim_d = 0

    tot_ass = 0

    tot_fc = 0

    tot_fs = 0

    tot_pal_p = 0

    tot_pal_r = 0

    tot_st_d = 0

    tot_st_s = 0

    tot_eff = 0

    has_adv = False

    match_logs: list[dict] = []



    for g in team_games.itertuples(index=False):

        gid = str(g.ID_Partita)

        stato = str(g.Stato).strip()

        if stato.lower() != "giocata":

            continue

        is_home = str(g.Casa) == team_name

        det = _get_match_detail(gid)

        plist = det["home_players"] if is_home else det["away_players"]

        if _has_advanced_boxscore(plist):

            has_adv = True



        matched_row = None

        for p in plist:

            raw_n = str(p.get("Giocatore", "")).strip()

            clean_n = re.sub(r"\s*\(N\.?E\.?\)", "", raw_n, flags=re.IGNORECASE).strip()

            if clean_n.lower() == target_clean.lower():

                matched_row = p

                break



        if matched_row is None:

            continue



        raw_n = str(matched_row.get("Giocatore", "")).strip()

        is_ne = "(N.E.)" in raw_n.upper() or "(NE)" in raw_n.upper()

        p_num = _normalize_jersey_str(matched_row.get("NUM", ""), raw_n)

        if p_num != "" and jersey_num == "":

            jersey_num = p_num



        pts = int(matched_row.get("PUN", 0) or 0)

        t2_r = int(matched_row.get("2PT_R", 0) or 0)

        t2_t = int(matched_row.get("2PT_T", 0) or 0)

        t3_r = int(matched_row.get("3PT_R", 0) or 0)

        t3_t = int(matched_row.get("3PT_T", 0) or 0)

        tl_r = int(matched_row.get("TL_R", 0) or 0)

        tl_t = int(matched_row.get("TL_T", 0) or 0)

        rim_o = int(matched_row.get("RIM_O", 0) or 0)

        rim_d = int(matched_row.get("RIM_D", 0) or 0)

        ass = int(matched_row.get("ASS", 0) or 0)

        fc = int(matched_row.get("F_C", 0) or 0)

        fs = int(matched_row.get("F_S", 0) or 0)

        pal_p = int(matched_row.get("PAL_P", 0) or 0)

        pal_r = int(matched_row.get("PAL_R", 0) or 0)

        st_d = int(matched_row.get("ST_D", 0) or 0)

        st_s = int(matched_row.get("ST_S", 0) or 0)

        eff = int(matched_row.get("EFF", 0) or 0)

        pm = int(matched_row.get("PM", 0) or 0)

        min_str = str(matched_row.get("MIN", "0") or "0")

        sf = bool(matched_row.get("SF", False))



        if is_ne:

            ne_count += 1

        else:

            gp += 1

            if sf:

                starts += 1

            tot_pts += pts

            tot_2pt_r += t2_r

            tot_2pt_t += t2_t

            tot_3pt_r += t3_r

            tot_3pt_t += t3_t

            tot_tl_r += tl_r

            tot_tl_t += tl_t

            tot_rim_o += rim_o

            tot_rim_d += rim_d

            tot_ass += ass

            tot_fc += fc

            tot_fs += fs

            tot_pal_p += pal_p

            tot_pal_r += pal_r

            tot_st_d += st_d

            tot_st_s += st_s

            tot_eff += eff



        match_logs.append(

            {

                "game": g,

                "is_ne": is_ne,

                "pts": pts,

                "min": min_str,

                "sf": sf,

                "t2_r": t2_r,

                "t2_t": t2_t,

                "t3_r": t3_r,

                "t3_t": t3_t,

                "tl_r": tl_r,

                "tl_t": tl_t,

                "rim_tot": rim_o + rim_d,

                "ass": ass,

                "fc": fc,

                "fs": fs,

                "eff": eff,

                "pm": pm,

            }

        )



    ppg = round(tot_pts / gp, 1) if gp > 0 else 0.0

    rpg = round((tot_rim_o + tot_rim_d) / gp, 1) if gp > 0 else 0.0

    apg = round(tot_ass / gp, 1) if gp > 0 else 0.0

    eff_pg = round(tot_eff / gp, 1) if gp > 0 else 0.0



    return {

        "name": target_clean,

        "team": team_name,

        "num": jersey_num,

        "gp": gp,

        "ne_count": ne_count,

        "starts": starts,

        "tot_pts": tot_pts,

        "ppg": ppg,

        "tot_2pt_r": tot_2pt_r,

        "tot_2pt_t": tot_2pt_t,

        "tot_3pt_r": tot_3pt_r,

        "tot_3pt_t": tot_3pt_t,

        "tot_tl_r": tot_tl_r,

        "tot_tl_t": tot_tl_t,

        "tot_rim": tot_rim_o + tot_rim_d,

        "rpg": rpg,

        "tot_ass": tot_ass,

        "apg": apg,

        "tot_fc": tot_fc,

        "tot_fs": tot_fs,

        "tot_pal_p": tot_pal_p,

        "tot_pal_r": tot_pal_r,

        "tot_st_d": tot_st_d,

        "tot_st_s": tot_st_s,

        "tot_eff": tot_eff,

        "eff_pg": eff_pg,

        "has_adv": has_adv,

        "logs": match_logs,

    }





@st.dialog("Scheda Statistica Giocatore", width="large")

def _show_player_detail_dialog(

    team_name: str,

    player_name: str,

    games_df: pd.DataFrame,

    logo_html_map: dict[str, str],

) -> None:

    st.markdown(CALENDAR_CSS + TEAM_PAGE_CSS, unsafe_allow_html=True)

    prof = _collect_player_season_profile(team_name, player_name, games_df)



    team_src = logo_html_map.get(f"raw_src::{team_name}", "")

    team_logo_img = f'<img src="{team_src}" alt="" />' if team_src else "🏀"

    num_prefix = f'<span class="pm-jersey-tag">{_format_jersey_display(prof["num"])}</span>' if prof["num"] != "" else ""



    hero_html = (

        '<div class="pm-hero-card">'

        '<div>'

        f'<div class="pm-name-title">{num_prefix}{html_lib.escape(prof["name"])}</div>'

        f'<div class="pm-team-sub">{team_logo_img}<span>{html_lib.escape(team_name)}</span></div>'

        '</div>'

        f'<div style="text-align:right;font-size:11.5px;font-weight:800;color:#bae6fd;">'

        f'Presenze: <span style="color:#fbbf24;font-size:14px;">{prof["gp"]}</span>'

        f'{f" ({prof.get(\'ne_count\', 0)} N.E.)" if prof["ne_count"] > 0 else ""}' # NO, ancora \

        '</div>'

        '</div>'

    )

    st.markdown(hero_html, unsafe_allow_html=True)



    if prof["has_adv"]:

        kpi_html = (

            '<div class="pm-kpi-grid">'

            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Punti / Partita</div><div class="pm-kpi-val gold">{prof["ppg"]:.1f}</div></div>'

            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Punti Totali</div><div class="pm-kpi-val">{prof["tot_pts"]}</div></div>'

            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Rimbalzi / Partita</div><div class="pm-kpi-val">{prof["rpg"]:.1f}</div></div>'

            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Assist / Partita</div><div class="pm-kpi-val">{prof["apg"]:.1f}</div></div>'

            '</div>'

            '<div class="pm-extra-bar">'

            f'2PT: <b>{prof["tot_2pt_r"]}/{prof["tot_2pt_t"]}</b> ({_pct_str(prof["tot_2pt_r"], prof["tot_2pt_t"])}) &nbsp;•&nbsp; '

            f'3PT: <b>{prof["tot_3pt_r"]}/{prof["tot_3pt_t"]}</b> ({_pct_str(prof["tot_3pt_r"], prof["tot_3pt_t"])}) &nbsp;•&nbsp; '

            f'TL: <b>{prof["tot_tl_r"]}/{prof["tot_tl_t"]}</b> ({_pct_str(prof["tot_tl_r"], prof["tot_tl_t"])}) &nbsp;•&nbsp; '

            f'Falli C/S: <b>{prof["tot_fc"]}/{prof["tot_fs"]}</b> &nbsp;•&nbsp; '

            f'Palle P/R: <b>{prof["tot_pal_p"]}/{prof["tot_pal_r"]}</b> &nbsp;•&nbsp; '

            f'EFF: <b>{prof["tot_eff"]}</b>'

            '</div>'

        )

    else:

        kpi_html = (

            '<div class="pm-kpi-grid">'

            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Punti / Partita</div><div class="pm-kpi-val gold">{prof["ppg"]:.1f}</div></div>'

            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Punti Totali</div><div class="pm-kpi-val">{prof["tot_pts"]}</div></div>'

            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Partite Giocate</div><div class="pm-kpi-val">{prof["gp"]}</div></div>'

            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Triple Segnate</div><div class="pm-kpi-val">{prof["tot_3pt_r"]}</div></div>'

            '</div>'

        )

    st.markdown(kpi_html, unsafe_allow_html=True)



    st.markdown('<div class="pm-hist-section-title">📅 Storico Partite Giocate</div>', unsafe_allow_html=True)



    if not prof["logs"]:

        st.info("Nessuna partita giocata registrata finora per questo giocatore.")

    else:

        cards_html = []

        for entry in prof["logs"]:

            g = entry["game"]

            gid = quote(str(g.ID_Partita), safe="")

            giornata = int(g.Giornata)

            date_lbl, _ = _format_cal_date_and_time(str(g.Data))

            casa = str(g.Casa)

            trasferta = str(g.Trasferta)

            p_casa = int(g.Punti_Casa)

            p_trasf = int(g.Punti_Trasferta)

            home_src = logo_html_map.get(f"raw_src::{casa}", "")

            away_src = logo_html_map.get(f"raw_src::{trasferta}", "")

            home_logo = f'<img class="cal-side-logo" src="{home_src}" alt="" />' if home_src else "🏀"

            away_logo = f'<img class="cal-side-logo" src="{away_src}" alt="" />' if away_src else "🏀"



            home_win = p_casa > p_trasf

            away_win = p_trasf > p_casa

            h_name_cls = "cal-side-name win" if home_win else "cal-side-name"

            a_name_cls = "cal-side-name win" if away_win else "cal-side-name"

            h_pts_cls = "cal-pts-win" if home_win else "cal-pts-lose"

            a_pts_cls = "cal-pts-win" if away_win else "cal-pts-lose"



            if entry["is_ne"]:

                pills_html = '<span class="pm-stat-chip">N.E. (Non Entrato)</span>'

            else:

                pills = [f'<span class="pm-stat-chip pts">{entry["pts"]} PT</span>']

                if str(entry["min"]).strip() not in ("", "0", "0:00", "00:00"):

                    pills.append(f'<span class="pm-stat-chip">MIN {html_lib.escape(entry["min"])}</span>')

                if entry["sf"]:

                    pills.append('<span class="pm-stat-chip" style="color:#4ade80;">Quintetto</span>')

                if entry["t2_t"] > 0 or entry["t2_r"] > 0:

                    pills.append(f'<span class="pm-stat-chip">2PT {entry["t2_r"]}/{entry["t2_t"]}</span>')

                if entry["t3_t"] > 0 or entry["t3_r"] > 0:

                    t3_txt = f"{entry['t3_r']}/{entry['t3_t']}" if entry["t3_t"] > 0 else f"{entry['t3_r']}"

                    pills.append(f'<span class="pm-stat-chip">3PT {t3_txt}</span>')

                if entry["tl_t"] > 0 or entry["tl_r"] > 0:

                    pills.append(f'<span class="pm-stat-chip">TL {entry["tl_r"]}/{entry["tl_t"]}</span>')

                if entry["rim_tot"] > 0:

                    pills.append(f'<span class="pm-stat-chip">RIM {entry["rim_tot"]}</span>')

                if entry["ass"] > 0:

                    pills.append(f'<span class="pm-stat-chip">ASS {entry["ass"]}</span>')

                if entry["fc"] > 0:

                    pills.append(f'<span class="pm-stat-chip">FC {entry["fc"]}</span>')

                if entry["eff"] != 0:

                    pills.append(f'<span class="pm-stat-chip">EFF {entry["eff"]}</span>')

                if entry["pm"] != 0:

                    pills.append(f'<span class="pm-stat-chip">+/- {_format_plus_minus(entry["pm"])}</span>')

                pills_html = "".join(pills)



            cards_html.append(

                '<div class="pm-game-card">'

                f'<a href="?match={gid}" target="_self" style="text-decoration:none;color:inherit;">'

                '<div class="pm-game-row">'

                '<div class="cal-round-col">'

                f'<div class="cal-round-num">Giornata {giornata}</div>'

                f'<div class="cal-round-date">{html_lib.escape(date_lbl)}</div>'

                '</div>'

                f'<div class="cal-side-home"><span class="{h_name_cls}">{html_lib.escape(casa)}</span>{home_logo}</div>'

                f'<div class="cal-score-box"><div class="cal-score-line"><span class="{h_pts_cls}">{p_casa}</span> <span style="color:#64748b;">-</span> <span class="{a_pts_cls}">{p_trasf}</span></div></div>'

                f'<div class="cal-side-away">{away_logo}<span class="{a_name_cls}">{html_lib.escape(trasferta)}</span></div>'

                '</div></a>'

                '<div class="pm-game-footer">'

                '<span style="font-weight:800;color:#94a3b8;text-transform:uppercase;font-size:10.5px;">Prestazione:</span>'

                f'<div class="pm-stat-pills">{pills_html}</div>'

                '</div>'

                '</div>'

            )

        st.markdown("".join(cards_html), unsafe_allow_html=True)



    if st.button("Chiudi Scheda Giocatore", key="close_player_dialog_btn", use_container_width=True):

        if "player" in st.query_params:

            del st.query_params["player"]

        st.rerun()





def _aggregate_team_roster_stats(team_name: str, games_df: pd.DataFrame) -> list[dict]:

    team_games = games_df[

        (

            (games_df["Casa"] == team_name)

            | (games_df["Trasferta"] == team_name)

        )

        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")

    ].sort_values(by=["Giornata", "ID_Partita"])



    agg: dict[str, dict] = {}

    for g in team_games.itertuples(index=False):

        gid = str(g.ID_Partita)

        is_home = str(g.Casa) == team_name

        det = _get_match_detail(gid)

        plist = det["home_players"] if is_home else det["away_players"]

        for p in plist:

            raw_name = str(p.get("Giocatore", "")).strip()

            if not raw_name:

                continue

            is_ne = "(N.E.)" in raw_name.upper() or "(NE)" in raw_name.upper()

            clean_name = re.sub(r"\s*\(N\.?E\.?\)", "", raw_name, flags=re.IGNORECASE).strip()

            if not clean_name:

                continue



            if clean_name not in agg:

                agg[clean_name] = {

                    "Giocatore": clean_name,

                    "NUM": "",

                    "G": 0,

                    "NE": 0,

                    "SF": 0,

                    "PUN": 0,

                    "F_C": 0,

                    "F_S": 0,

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

                    "ST_S": 0,

                    "EFF": 0,

                }



            rec = agg[clean_name]

            p_num = _normalize_jersey_str(p.get("NUM", ""), raw_name)

            if p_num != "" and rec["NUM"] == "":

                rec["NUM"] = p_num



            if is_ne:

                rec["NE"] += 1

            else:

                rec["G"] += 1

                if p.get("SF"):

                    rec["SF"] += 1

                for k in (

                    "PUN", "F_C", "F_S", "2PT_R", "2PT_T",

                    "3PT_R", "3PT_T", "TL_R", "TL_T",

                    "RIM_O", "RIM_D", "ASS", "PAL_P", "PAL_R",

                    "ST_D", "ST_S", "EFF",

                ):

                    rec[k] += int(p.get(k, 0) or 0)



    def _sort_key(item: dict) -> tuple:

        num_str = _normalize_jersey_str(item.get("NUM", ""))

        if num_str != "":

            return (0, _jersey_sort_key(num_str), item["Giocatore"])

        return (1, 999.0, item["Giocatore"])



    return sorted(agg.values(), key=_sort_key)





def _render_team_roster_stats_table(team_name: str, roster_stats: list[dict]) -> None:

    st.markdown(TEAM_PAGE_CSS, unsafe_allow_html=True)

    if not roster_stats:

        st.markdown(

            '<div class="tp-stats-card">'

            '<div class="tp-stats-head"><span>📊 Roster &amp; Statistiche Giocatori</span></div>'

            '<div style="padding:18px;color:#475569;font-size:13px;font-weight:700;">'

            "Nessuna statistica giocatore disponibile al momento per questa squadra."

            "</div></div>",

            unsafe_allow_html=True,

        )

        return



    has_adv = any(

        (r["2PT_T"] + r["3PT_T"] + r["TL_T"] + r["RIM_O"] + r["RIM_D"] + r["ASS"] + r["F_C"]) > 0

        for r in roster_stats

    )

    team_q = quote(team_name, safe="")



    rows_html = []

    for r in roster_stats:

        gp = int(r["G"])

        ppg = f"{(r['PUN'] / gp):.1f}" if gp > 0 else "0.0"

        num_disp = _format_jersey_display(r["NUM"])

        gp_disp = f"{gp}" + (f" (+{r['NE']} NE)" if r["NE"] > 0 else "")

        p_q = quote(r["Giocatore"], safe="")

        player_link_html = (

            f'<a class="tp-player-link" href="?team={team_q}&player={p_q}" target="_self">'

            f'{html_lib.escape(r["Giocatore"])}</a>'

        )

        if not has_adv:

            rows_html.append(

                "<tr>"

                f'<td class="num-col">{html_lib.escape(num_disp)}</td>'

                f'<td class="name-col">{player_link_html}</td>'

                f"<td>{gp_disp}</td>"

                f'<td class="pts-col">{r["PUN"]}</td>'

                f"<td><b>{ppg}</b></td>"

                f"<td>{r['3PT_R']}</td>"

                "</tr>"

            )

        else:

            rim_tot = r["RIM_O"] + r["RIM_D"]

            rpg = f"{(rim_tot / gp):.1f}" if gp > 0 else "0.0"

            apg = f"{(r['ASS'] / gp):.1f}" if gp > 0 else "0.0"

            rows_html.append(

                "<tr>"

                f'<td class="num-col">{html_lib.escape(num_disp)}</td>'

                f'<td class="name-col">{player_link_html}</td>'

                f"<td>{gp_disp}</td>"

                f'<td class="pts-col">{r["PUN"]}</td>'

                f"<td><b>{ppg}</b></td>"

                f"<td>{r['2PT_R']}/{r['2PT_T']}</td>"

                f"<td>{r['3PT_R']}/{r['3PT_T']}</td>"

                f"<td>{r['TL_R']}/{r['TL_T']}</td>"

                f"<td>{rim_tot} ({rpg})</td>"

                f"<td>{r['ASS']} ({apg})</td>"

                f"<td>{r['F_C']}</td>"

                f"<td>{r['F_S']}</td>"

                f"<td>{r['EFF']}</td>"

                "</tr>"

            )



    if not has_adv:

        thead_html = (

            "<tr>"

            "<th>#</th>"

            '<th class="left-col">GIOCATORE (CLICCA PER STORICO)</th>'

            "<th>G</th>"

            '<th class="hi-col">PUN TOT</th>'

            "<th>MEDIA PPG</th>"

            "<th>3PT SEGNATI</th>"

            "</tr>"

        )

    else:

        thead_html = (

            "<tr>"

            "<th>#</th>"

            '<th class="left-col">GIOCATORE (CLICCA PER STORICO)</th>'

            "<th>G</th>"

            '<th class="hi-col">PUN TOT</th>'

            "<th>PPG</th>"

            "<th>2PT R/T</th>"

            "<th>3PT R/T</th>"

            "<th>TL R/T</th>"

            "<th>RIM (RPG)</th>"

            "<th>ASS (APG)</th>"

            "<th>FC</th>"

            "<th>FS</th>"

            "<th>EFF</th>"

            "</tr>"

        )



    table_html = (

        '<div class="tp-stats-card">'

        f'<div class="tp-stats-head"><span>📊 Roster &amp; Statistiche Giocatori ({len(roster_stats)} atleti)</span>'

        '<span style="font-size:11px;color:#fbbf24;">Clicca sul nome per storico partite • Ordinati per # Maglia</span></div>'

        '<div class="tp-table-wrap"><table class="tp-stats-table">'

        f"<thead>{thead_html}</thead>"

        f"<tbody>{''.join(rows_html)}</tbody>"

        "</table></div></div>"

    )

    st.markdown(table_html, unsafe_allow_html=True)





def render_team_detail_page(team_name: str, games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:

    st.markdown(MATCH_DETAIL_CSS + CALENDAR_CSS + TEAM_PAGE_CSS, unsafe_allow_html=True)

    girone = _find_team_girone(team_name)

    if not girone:

        st.error("Squadra non trovata.")

        if st.button("← Torna alle Classifiche"):

            st.query_params.clear()

            st.rerun()

        return



    selected_player = str(st.query_params.get("player", "")).strip()

    if selected_player:

        _show_player_detail_dialog(team_name, selected_player, games_df, logo_html_map)



    if st.button("← Torna a Classifiche e Calendario", key="back_from_team"):

        st.query_params.clear()

        st.rerun()



    standings = compute_standings(girone, games_df, apply_manual=True)

    pos = next((i for i, r in enumerate(standings, start=1) if r["squadra"] == team_name), 0)

    row_stats = next((r for r in standings if r["squadra"] == team_name), None)



    logo_hero = logo_html_map.get(f"hero::{team_name}", '<div class="md-logo-box">🏀</div>')

    hero_html = (

        f'<div class="team-hero">{logo_hero}'

        f'<div><div class="team-hero-title">{html_lib.escape(team_name)}</div>'

        f'<div class="team-hero-sub">{html_lib.escape(girone)} • {pos}° posto in classifica • {row_stats["pts"] if row_stats else 0} Punti</div>'

        f"</div></div>"

    )

    st.markdown(hero_html, unsafe_allow_html=True)



    if row_stats:

        diff_val = row_stats["diff"]

        diff_str = f"+{diff_val}" if diff_val > 0 else str(diff_val)

        kpi_html = (

            '<div class="kpi-grid">'

            f'<div class="kpi-card"><div class="kpi-label">Giocate</div><div class="kpi-val">{row_stats["p"]}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Vinte</div><div class="kpi-val" style="color:#4ade80;">{row_stats["w"]}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Perse</div><div class="kpi-val" style="color:#f87171;">{row_stats["l"]}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">PF / G</div><div class="kpi-val">{row_stats["pf_g"]:.1f}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">PS / G</div><div class="kpi-val">{row_stats["ps_g"]:.1f}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Diff Canestri</div><div class="kpi-val">{diff_str}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Casa</div><div class="kpi-val">{row_stats["home_w"]}-{row_stats["home_l"]}</div></div>'

            f'<div class="kpi-card"><div class="kpi-label">Trasferta</div><div class="kpi-val">{row_stats["away_w"]}-{row_stats["away_l"]}</div></div>'

            "</div>"

        )

        st.markdown(kpi_html, unsafe_allow_html=True)



    st.markdown("#### 👕 Roster & Statistiche Giocatori")

    roster_stats = _aggregate_team_roster_stats(team_name, games_df)

    _render_team_roster_stats_table(team_name, roster_stats)



    st.markdown("#### 📅 Tutte le Partite della Squadra (Andata e Ritorno)")

    team_games = games_df[

        (games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name)

    ].sort_values(by=["Giornata", "ID_Partita"])

    _render_calendar_table_block(team_games, logo_html_map)





# ==========================================

# TAB SQUADRE (GRIGLIA LOGHI GRANDI 4-4-3)

# ==========================================





def _render_team_square_card(

    r: dict,

    pos: int,

    logo_html_map: dict[str, str],

) -> str:

    squadra = str(r["squadra"])

    team_q = quote(squadra, safe="")

    src = logo_html_map.get(f"raw_src::{squadra}", "")



    watermark_html = f'<img class="ts-watermark" src="{src}" alt="" loading="lazy" />' if src else ""

    logo_inner = f'<img src="{src}" alt="{html_lib.escape(squadra)}" loading="lazy" />' if src else '<span style="font-size:48px;">🏀</span>'



    diff_val = int(r["diff"])

    diff_str = f"+{diff_val}" if diff_val > 0 else str(diff_val)

    diff_cls = "ts-diff-pos" if diff_val > 0 else ("ts-diff-neg" if diff_val < 0 else "ts-diff-zero")



    recent = r.get("streak_events", [])[-5:]

    if recent:

        pills = "".join(

            f'<span class="{"ts-mini-w" if ev["res"] == "W" else "ts-mini-l"}">{ev["res"]}</span>'

            for ev in recent

        )

    else:

        pills = '<span class="ts-mini-none">Nessuna gara</span>'



    return (

        f'<a class="team-tile-link" href="?team={team_q}" target="_self">'

        '<div class="team-square-card">'

        f"{watermark_html}"

        '<div class="ts-top-row">'

        f'<span class="ts-pos-pill">{pos}° Posto</span>'

        f'<span class="ts-pts-pill">{r["pts"]} PT</span>'

        "</div>"

        '<div class="ts-logo-stage">'

        f'<div class="ts-logo-box">{logo_inner}</div>'

        "</div>"

        '<div class="ts-bottom-panel">'

        '<div class="ts-metrics-row">'

        f'<span>Record: <span class="ts-rec-w">{r["w"]}V</span>-<span class="ts-rec-l">{r["l"]}P</span></span>'

        f'<span>Diff: <span class="{diff_cls}">{diff_str}</span></span>'

        "</div>"

        f'<div class="ts-streak-pills">{pills}</div>'

        "</div>"

        "</div>"

        f'<div class="ts-caption-below">{html_lib.escape(squadra)}</div>'

        "</a>"

    )





def render_teams_tab(games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:

    st.markdown(TEAMS_GRID_CSS, unsafe_allow_html=True)

    st.markdown("### 🏟️ Squadre Partecipanti — Serie DR2 Puglia")

    st.caption(

        "Seleziona un girone e clicca sul riquadro di una squadra per aprire la sua scheda completa con statistiche, calendario e andamento."

    )



    girone_sel = st.radio(

        "Seleziona il Girone:",

        ["Girone A", "Girone B", "Girone C"],

        horizontal=True,

        key="teams_tab_girone_radio",

    )



    standings = compute_standings(girone_sel, games_df, apply_manual=True)

    if not standings:

        st.info("Nessuna squadra disponibile per questo girone.")

        return



    row1 = standings[:4]

    row2 = standings[4:8]

    row3 = standings[8:11]



    html_blocks = []

    if row1:

        cards1 = "".join(_render_team_square_card(r, idx, logo_html_map) for idx, r in enumerate(row1, start=1))

        html_blocks.append(f'<div class="teams-row-4">{cards1}</div>')

    if row2:

        cards2 = "".join(_render_team_square_card(r, idx, logo_html_map) for idx, r in enumerate(row2, start=5))

        html_blocks.append(f'<div class="teams-row-4">{cards2}</div>')

    if row3:

        cards3 = "".join(_render_team_square_card(r, idx, logo_html_map) for idx, r in enumerate(row3, start=9))

        html_blocks.append(f'<div class="teams-row-3">{cards3}</div>')



    st.markdown("".join(html_blocks), unsafe_allow_html=True)





# ==========================================

# AREA STAFF (MODIFICA RISULTATI + TABELLINO)

# ==========================================





def _players_list_to_editor_df(players: list[dict]) -> pd.DataFrame:

    cols = [

        "NUM", "Giocatore", "PUN", "MIN", "SF", "F_C", "F_S",

        "2PT_R", "2PT_T", "SC", "3PT_R", "3PT_T",

        "TL_R", "TL_T", "RIM_O", "RIM_D", "ST_D", "ST_S",

        "PAL_P", "PAL_R", "ASS", "EFF", "PM",

    ]

    if not players:

        return pd.DataFrame(columns=cols)

    rows = []

    for p in players:

        rows.append({c: p.get(c, "" if c in ("Giocatore", "NUM") else ("0" if c == "MIN" else (False if c == "SF" else 0))) for c in cols})

    return pd.DataFrame(rows, columns=cols)





def _editor_df_to_players_list(df_ed: pd.DataFrame) -> list[dict]:

    out = []

    if df_ed is None or df_ed.empty:

        return out

    for _, row in df_ed.iterrows():

        raw_name = row.get("Giocatore", "")

        if raw_name is None or (isinstance(raw_name, float) and pd.isna(raw_name)):

            continue

        name = str(raw_name).strip()

        if not name or name.lower() == "nan":

            continue

        num_str = _extract_jersey_number(name, row.get("NUM", ""))

        cleaned_name = re.sub(r"^\s*#?(?:00|\d{1,2})\s+", "", name).strip() or name

        min_raw = row.get("MIN", "0")

        min_str = "0" if (min_raw is None or (isinstance(min_raw, float) and pd.isna(min_raw)) or str(min_raw).strip() == "") else str(min_raw).strip()



        def _int_val(col_name: str) -> int:

            v = row.get(col_name, 0)

            if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == "":

                return 0

            try:

                return int(float(v))

            except Exception:

                return 0



        out.append(

            _p_row(

                giocatore=cleaned_name,

                numero=num_str,

                pts=_int_val("PUN"),

                minuti=min_str,

                sf=bool(row.get("SF", False)) if not (isinstance(row.get("SF", False), float) and pd.isna(row.get("SF", False))) else False,

                falli_c=_int_val("F_C"),

                falli_s=_int_val("F_S"),

                t2_r=_int_val("2PT_R"),

                t2_t=_int_val("2PT_T"),

                sc=_int_val("SC"),

                t3_r=_int_val("3PT_R"),

                t3_t=_int_val("3PT_T"),

                tl_r=_int_val("TL_R"),

                tl_t=_int_val("TL_T"),

                rim_o=_int_val("RIM_O"),

                rim_d=_int_val("RIM_D"),

                st_d=_int_val("ST_D"),

                st_s=_int_val("ST_S"),

                pal_p=_int_val("PAL_P"),

                pal_r=_int_val("PAL_R"),

                ass=_int_val("ASS"),

                eff=_int_val("EFF"),

                plus_minus=_int_val("PM"),

            )

        )

    return out





def _get_player_column_config() -> dict:

    return {

        "NUM": st.column_config.TextColumn("# Maglia", width="small", help="Numero di maglia (es. 0, 00, 7, 23)"),

        "Giocatore": st.column_config.TextColumn("Giocatore", width="medium"),

        "PUN": st.column_config.NumberColumn("PUN", min_value=0, max_value=100, step=1),

        "MIN": st.column_config.TextColumn("MIN", width="small"),

        "SF": st.column_config.CheckboxColumn("SF", help="Quintetto Base"),

        "F_C": st.column_config.NumberColumn("FC", min_value=0, max_value=5, step=1),

        "F_S": st.column_config.NumberColumn("FS", min_value=0, max_value=20, step=1),

        "2PT_R": st.column_config.NumberColumn("2PT R", min_value=0, max_value=50, step=1),

        "2PT_T": st.column_config.NumberColumn("2PT T", min_value=0, max_value=50, step=1),

        "SC": st.column_config.NumberColumn("SC", min_value=0, max_value=20, step=1),

        "3PT_R": st.column_config.NumberColumn("3PT R", min_value=0, max_value=30, step=1),

        "3PT_T": st.column_config.NumberColumn("3PT T", min_value=0, max_value=30, step=1),

        "TL_R": st.column_config.NumberColumn("TL R", min_value=0, max_value=30, step=1),

        "TL_T": st.column_config.NumberColumn("TL T", min_value=0, max_value=30, step=1),

        "RIM_O": st.column_config.NumberColumn("RIM O", min_value=0, max_value=30, step=1),

        "RIM_D": st.column_config.NumberColumn("RIM D", min_value=0, max_value=30, step=1),

        "ST_D": st.column_config.NumberColumn("ST D", min_value=0, max_value=15, step=1),

        "ST_S": st.column_config.NumberColumn("ST S", min_value=0, max_value=15, step=1),

        "PAL_P": st.column_config.NumberColumn("PAL P", min_value=0, max_value=20, step=1),

        "PAL_R": st.column_config.NumberColumn("PAL R", min_value=0, max_value=20, step=1),

        "ASS": st.column_config.NumberColumn("ASS", min_value=0, max_value=30, step=1),

        "EFF": st.column_config.NumberColumn("EFF", min_value=-30, max_value=80, step=1),

        "PM": st.column_config.NumberColumn("+/-", min_value=-60, max_value=60, step=1),

    }





def _roster_from_previous_games(team_name: str, exclude_match_id: str, games_df: pd.DataFrame) -> list[dict]:

    team_games = games_df[

        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))

        & (games_df["ID_Partita"] != exclude_match_id)

    ].sort_values(by=["Giornata", "ID_Partita"], ascending=[False, False])



    seen_names: set[str] = set()

    roster: list[dict] = []

    for g in team_games.itertuples(index=False):

        gid = str(g.ID_Partita)

        det = _get_match_detail(gid)

        plist = det["home_players"] if str(g.Casa) == team_name else det["away_players"]

        for p in plist:

            raw_n = str(p.get("Giocatore", "")).strip()

            clean_n = re.sub(r"\s*\(N\.?E\.?\)", "", raw_n, flags=re.IGNORECASE).strip()

            if not clean_n or clean_n in seen_names:

                continue

            seen_names.add(clean_n)

            p_num = _normalize_jersey_str(p.get("NUM", ""), raw_n)

            roster.append(_p_row(giocatore=clean_n, numero=p_num, pts=0))



    def _sort_key(item: dict) -> tuple:

        num_str = _normalize_jersey_str(item.get("NUM", ""))

        if num_str != "":

            return (0, _jersey_sort_key(num_str), item["Giocatore"])

        return (1, 999.0, item["Giocatore"])



    return sorted(roster, key=_sort_key)





def _sync_roster_numbers_across_team_matches(

    team_name: str,

    players_with_numbers: list[dict],

    games_df: pd.DataFrame,

) -> tuple[int, bool, str]:

    num_map: dict[str, str] = {}

    for p in players_with_numbers:

        clean_n = re.sub(r"\s*\(N\.?E\.?\)", "", str(p.get("Giocatore", "")), flags=re.IGNORECASE).strip()

        j_num = _normalize_jersey_str(p.get("NUM", ""), clean_n)

        if clean_n and j_num != "":

            num_map[clean_n.lower()] = j_num



    if not num_map:

        return 0, True, "Nessun numero da sincronizzare."



    store = st.session_state.get("match_details_store")

    if not isinstance(store, dict):

        store = load_match_details_store()



    team_games = games_df[

        (games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name)

    ]



    updated_matches = 0

    for g in team_games.itertuples(index=False):

        gid = str(g.ID_Partita)

        det = _get_match_detail(gid)

        is_home = str(g.Casa) == team_name

        side_key = "home_players" if is_home else "away_players"

        plist = det.get(side_key, [])

        if not plist:

            continue



        changed = False

        new_plist = []

        for p in plist:

            p_copy = dict(p)

            clean_n = re.sub(r"\s*\(N\.?E\.?\)", "", str(p_copy.get("Giocatore", "")), flags=re.IGNORECASE).strip()

            if clean_n.lower() in num_map:

                target_num = num_map[clean_n.lower()]

                if _normalize_jersey_str(p_copy.get("NUM", "")) != target_num:

                    p_copy["NUM"] = target_num

                    changed = True

            new_plist.append(p_copy)



        if changed:

            det[side_key] = new_plist

            store[gid] = det

            updated_matches += 1



    if updated_matches > 0:

        st.session_state["match_details_store"] = store

        LOCAL_DETAILS_FILE.write_text(

            json.dumps(store, indent=2, ensure_ascii=False) + "\n",

            encoding="utf-8",

        )

        cfg = _get_github_config()

        ok, msg = _github_put_json_file(

            cfg,

            DETAILS_PATH,

            store,

            f"Sincronizza numeri maglia {team_name}",

        )

        return updated_matches, ok, msg



    return 0, True, "Numeri già allineati su tutte le gare."





def render_staff_sidebar(games_df: pd.DataFrame) -> None:

    st.sidebar.markdown("## 🔐 Area Staff")

    st.sidebar.caption("Accesso riservato per aggiornare risultati, tabellini e riordinare manualmente le classifiche.")



    if "staff_authenticated" not in st.session_state:

        st.session_state["staff_authenticated"] = False



    if not st.session_state["staff_authenticated"]:

        pwd = st.sidebar.text_input("Password Staff", type="password", key="staff_pwd_input")

        if st.sidebar.button("Accedi", use_container_width=True):

            if pwd == STAFF_PASSWORD:

                st.session_state["staff_authenticated"] = True

                st.rerun()

            else:

                st.sidebar.error("Password errata.")

        return



    st.sidebar.success("Accesso Staff attivo")

    st.sidebar.info("💡 Nella scheda **Classifiche** ora trovi anche il pulsante **✋ Riordina Classifica** per trascinare le squadre.")

    if st.sidebar.button("Esci da Area Staff", use_container_width=True):

        st.session_state["staff_authenticated"] = False

        st.rerun()



    st.sidebar.divider()

    st.sidebar.markdown("### ✏️ Modifica Partita e Tabellino")



    girone_edit = st.sidebar.selectbox(

        "Seleziona Girone",

        ["Girone A", "Girone B", "Girone C"],

        key="staff_girone_sel",

    )



    df_g = games_df[games_df["Girone"] == girone_edit].sort_values(by=["Giornata", "ID_Partita"])

    giornate = sorted(df_g["Giornata"].unique().tolist())

    giornata_edit = st.sidebar.selectbox(

        "Seleziona Giornata",

        giornate,

        format_func=lambda x: f"Giornata {x}",

        key="staff_giornata_sel",

    )



    df_day = df_g[df_g["Giornata"] == giornata_edit]

    match_options = {

        row["ID_Partita"]: f"{row['Casa']} vs {row['Trasferta']}"

        for _, row in df_day.iterrows()

    }

    selected_id = st.sidebar.selectbox(

        "Seleziona Partita",

        options=list(match_options.keys()),

        format_func=lambda mid: match_options[mid],

        key="staff_match_sel",

    )



    if st.sidebar.button("📂 Apri Editor Completo Tabellino", type="primary", use_container_width=True):

        st.session_state["staff_modal_match_id"] = selected_id

        st.rerun()



    row_sel = df_day[df_day["ID_Partita"] == selected_id].iloc[0]

    with st.sidebar.form(key=f"quick_form_{selected_id}"):

        st.markdown(f"**{row_sel['Casa']}** vs **{row_sel['Trasferta']}**")

        new_data = st.text_input("Data e Ora", value=str(row_sel["Data"]))

        stato_options = ["Da giocare", "Giocata"]

        curr_stato = str(row_sel["Stato"]).strip()

        stato_idx = stato_options.index(curr_stato) if curr_stato in stato_options else 0

        new_stato = st.selectbox("Stato Partita", stato_options, index=stato_idx)

        c1, c2 = st.columns(2)

        with c1:

            new_p_casa = st.number_input("Punti Casa", min_value=0, max_value=200, value=int(row_sel["Punti_Casa"]), step=1)

        with c2:

            new_p_trasf = st.number_input("Punti Trasf.", min_value=0, max_value=200, value=int(row_sel["Punti_Trasferta"]), step=1)



        if st.form_submit_button("💾 Salva Risultato Rapido", use_container_width=True):

            payload = {

                "Data": new_data.strip(),

                "Stato": new_stato,

                "Punti_Casa": int(new_p_casa),

                "Punti_Trasferta": int(new_p_trasf),

            }

            ok, msg, updated_overrides = save_game_override_persistent(selected_id, payload)

            st.session_state["game_overrides"] = updated_overrides

            if ok:

                st.sidebar.success(msg)

            else:

                st.sidebar.warning(msg)

            st.rerun()





def render_staff_full_editor_panel(match_id: str, games_df: pd.DataFrame) -> None:

    sub = games_df[games_df["ID_Partita"] == match_id]

    if sub.empty:

        return

    g = sub.iloc[0]

    casa = str(g["Casa"])

    trasferta = str(g["Trasferta"])

    detail = _get_match_detail(match_id)



    with st.container(border=True):

        top_c1, top_c2 = st.columns([4, 1])

        with top_c1:

            st.markdown(f"### 🛠️ Editor Completo Gara: **{casa}** vs **{trasferta}** (`{match_id}`)")

        with top_c2:

            if st.button("❌ Chiudi Editor", use_container_width=True):

                del st.session_state["staff_modal_match_id"]

                st.rerun()



        st.markdown("#### 1. Risultato Finale e Parziali Quarti")

        r1, r2, r3, r4 = st.columns([1.4, 1.1, 1, 1])

        with r1:

            ed_data = st.text_input("Data e Ora", value=str(g["Data"]), key=f"ed_data_{match_id}")

        with r2:

            stato_opts = ["Da giocare", "Giocata"]

            curr_st = str(g["Stato"]).strip()

            ed_stato = st.selectbox("Stato", stato_opts, index=stato_opts.index(curr_st) if curr_st in stato_opts else 0, key=f"ed_stato_{match_id}")

        with r3:

            ed_pc = st.number_input(f"Totale {casa}", min_value=0, max_value=200, value=int(g["Punti_Casa"]), step=1, key=f"ed_pc_{match_id}")

        with r4:

            ed_pt = st.number_input(f"Totale {trasferta}", min_value=0, max_value=200, value=int(g["Punti_Trasferta"]), step=1, key=f"ed_pt_{match_id}")



        qh_cols = st.columns(5)

        qh_vals = []

        for idx in range(4):

            with qh_cols[idx]:

                qh_vals.append(

                    st.number_input(f"Q{idx+1} Casa", min_value=0, max_value=80, value=int(detail["quarters_home"][idx]), step=1, key=f"qh_{idx}_{match_id}")

                )

        with qh_cols[4]:

            ot_h_val = st.number_input("OT Casa", min_value=0, max_value=60, value=int(detail["ot_home"]), step=1, key=f"oth_{match_id}")



        qa_cols = st.columns(5)

        qa_vals = []

        for idx in range(4):

            with qa_cols[idx]:

                qa_vals.append(

                    st.number_input(f"Q{idx+1} Trasf.", min_value=0, max_value=80, value=int(detail["quarters_away"][idx]), step=1, key=f"qa_{idx}_{match_id}")

                )

        with qa_cols[4]:

            ot_a_val = st.number_input("OT Trasf.", min_value=0, max_value=60, value=int(detail["ot_away"]), step=1, key=f"ota_{match_id}")



        st.markdown("#### 2. Allenatori e Tabellini Giocatori")

        c_coach1, c_coach2 = st.columns(2)

        with c_coach1:

            ed_coach_h = st.text_input(f"Coach {casa}", value=detail["coach_home"], key=f"ch_{match_id}")

        with c_coach2:

            ed_coach_a = st.text_input(f"Coach {trasferta}", value=detail["coach_away"], key=f"ca_{match_id}")



        # --- TABELLINO CASA ---

        hc_title, hc_btn1, hc_btn2 = st.columns([2.2, 1.2, 1.3])

        with hc_title:

            st.markdown(f"**Tabellino {casa}**")

        with hc_btn1:

            if st.button(f"📥 Carica Roster Stagionale", key=f"load_r_h_{match_id}", use_container_width=True):

                loaded_h = _roster_from_previous_games(casa, match_id, games_df)

                if loaded_h:

                    st.session_state[f"prefill_hp_{match_id}"] = loaded_h

                    st.success(f"Caricati {len(loaded_h)} giocatori con numeri maglia!")

                    st.rerun()

                else:

                    st.warning("Nessun roster precedente trovato per questa squadra.")

        with hc_btn2:

            if st.button(f"🔄 Applica Numeri a Tutte le Gare", key=f"sync_num_h_{match_id}", use_container_width=True):

                curr_list_h = st.session_state.get(f"prefill_hp_{match_id}", detail["home_players"])

                cnt, ok_s, msg_s = _sync_roster_numbers_across_team_matches(casa, curr_list_h, games_df)

                if cnt > 0:

                    st.success(f"Numeri sincronizzati su {cnt} partite!")

                else:

                    st.info(msg_s)



        base_hp_list = st.session_state.get(f"prefill_hp_{match_id}", detail["home_players"])

        df_hp_init = _players_list_to_editor_df(base_hp_list)

        edited_hp_df = st.data_editor(

            df_hp_init,

            num_rows="dynamic",

            use_container_width=True,

            key=f"ed_hp_{match_id}",

            column_config=_get_player_column_config(),

        )



        # --- TABELLINO TRASFERTA ---

        ac_title, ac_btn1, ac_btn2 = st.columns([2.2, 1.2, 1.3])

        with ac_title:

            st.markdown(f"**Tabellino {trasferta}**")

        with ac_btn1:

            if st.button(f"📥 Carica Roster Stagionale", key=f"load_r_a_{match_id}", use_container_width=True):

                loaded_a = _roster_from_previous_games(trasferta, match_id, games_df)

                if loaded_a:

                    st.session_state[f"prefill_ap_{match_id}"] = loaded_a

                    st.success(f"Caricati {len(loaded_a)} giocatori con numeri maglia!")

                    st.rerun()

                else:

                    st.warning("Nessun roster precedente trovato per questa squadra.")

        with ac_btn2:

            if st.button(f"🔄 Applica Numeri a Tutte le Gare", key=f"sync_num_a_{match_id}", use_container_width=True):

                curr_list_a = st.session_state.get(f"prefill_ap_{match_id}", detail["away_players"])

                cnt, ok_s, msg_s = _sync_roster_numbers_across_team_matches(trasferta, curr_list_a, games_df)

                if cnt > 0:

                    st.success(f"Numeri sincronizzati su {cnt} partite!")

                else:

                    st.info(msg_s)



        base_ap_list = st.session_state.get(f"prefill_ap_{match_id}", detail["away_players"])

        df_ap_init = _players_list_to_editor_df(base_ap_list)

        edited_ap_df = st.data_editor(

            df_ap_init,

            num_rows="dynamic",

            use_container_width=True,

            key=f"ed_ap_{match_id}",

            column_config=_get_player_column_config(),

        )



        if st.button("💾 SALVA TUTTO SU GITHUB (RISULTATO, QUARTI E TABELLINI)", type="primary", use_container_width=True):

            game_payload = {

                "Data": ed_data.strip(),

                "Stato": ed_stato,

                "Punti_Casa": int(ed_pc),

                "Punti_Trasferta": int(ed_pt),

            }

            hp_saved = _editor_df_to_players_list(edited_hp_df)

            ap_saved = _editor_df_to_players_list(edited_ap_df)

            detail_payload = {

                "coach_home": ed_coach_h.strip(),

                "coach_away": ed_coach_a.strip(),

                "quarters_home": [int(v) for v in qh_vals],

                "quarters_away": [int(v) for v in qa_vals],

                "ot_home": int(ot_h_val),

                "ot_away": int(ot_a_val),

                "home_players": hp_saved,

                "away_players": ap_saved,

            }

            ok1, msg1, updated_ov = save_game_override_persistent(match_id, game_payload)

            ok2, msg2, updated_det = save_match_detail_persistent(match_id, detail_payload)

            st.session_state["game_overrides"] = updated_ov

            st.session_state["match_details_store"] = updated_det

            st.session_state[f"prefill_hp_{match_id}"] = hp_saved

            st.session_state[f"prefill_ap_{match_id}"] = ap_saved



            if ok1 and ok2:

                st.success("Risultato, parziali e tabellini salvati in modo permanente su GitHub!")

            else:

                st.warning(f"{msg1} | {msg2}")

            st.rerun()





# ==========================================

# MAIN APP

# ==========================================





def main() -> None:

    st.markdown(GLOBAL_UI_CSS + STANDINGS_CSS + CALENDAR_CSS, unsafe_allow_html=True)



    games_df = load_full_games_df()

    logo_html_map = build_team_logo_html_map(GITHUB_RAW_BASE)



    render_staff_sidebar(games_df)



    st.markdown(

        f"""

        <div class="topbar-card">

            <div class="topbar-title">🏀 Serie DR2 Puglia — Classifiche, Calendario e Statistiche</div>

            <div class="topbar-sub">Stagione 2026/2027 • Focus: {OUR_TEAM} ({HIGHLIGHT_TEAM})</div>

        </div>

        """,

        unsafe_allow_html=True,

    )



    if st.session_state.get("staff_authenticated") and st.session_state.get("staff_modal_match_id"):

        render_staff_full_editor_panel(str(st.session_state["staff_modal_match_id"]), games_df)



    selected_match = str(st.query_params.get("match", "")).strip()

    selected_team = str(st.query_params.get("team", "")).strip()



    if selected_match:

        render_match_detail_page(selected_match, games_df, logo_html_map)

        return



    if selected_team:

        render_team_detail_page(selected_team, games_df, logo_html_map)

        return



    tab_classifiche, tab_marcatori, tab_calendario, tab_squadre = st.tabs(

        ["🏆 Classifiche", "🔥 Classifica Marcatori", "📅 Calendario Completo", "🏟️ Squadre"]

    )



    with tab_classifiche:

        g_tabs = st.tabs(["Girone A", "Girone B", "Girone C", "🏅 Classifica Migliori Terze"])

        with g_tabs[0]:

            render_standings_board("Girone A", compute_standings("Girone A", games_df), logo_html_map, games_df=games_df)

        with g_tabs[1]:

            render_standings_board("Girone B", compute_standings("Girone B", games_df), logo_html_map, games_df=games_df)

        with g_tabs[2]:

            render_standings_board("Girone C", compute_standings("Girone C", games_df), logo_html_map, games_df=games_df)

        with g_tabs[3]:

            st.markdown("#### 🏅 Raffronto Migliori Terze Classificate (Accesso ai Play-Off)")

            st.caption("La migliore 3ª classificata tra i tre gironi accede direttamente ai Play-Off Promozione.")

            render_thirds_board(compute_thirds_standings(games_df), logo_html_map)



    with tab_marcatori:

        render_top_scorers_tab(games_df, logo_html_map)



    with tab_calendario:

        render_calendar_tab(games_df, logo_html_map)



    with tab_squadre:

        render_teams_tab(games_df, logo_html_map)





if __name__ == "__main__":

    main()

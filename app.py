import base64
import html as html_lib
import json
import math
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

import pandas as pd
import streamlit as st
import altair as alt

try:
    from streamlit_sortables import sort_items as _sort_items
except ImportError:
    _sort_items = None

st.set_page_config(
    page_title="DR2 Puglia — Classifiche e Calendario",
    page_icon="🏀",
    layout="wide",
)

# ==========================================
# CONFIGURAZIONE
# ==========================================

DATA_VERSION = "2026-12-03-v27-dr2-power-rating"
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
STANDINGS_ORDER_PATH = "ordine_classifiche.json"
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
/* Tabella DR2 Power Rating */
.pr-table-wrap {
    width: 100%;
    overflow-x: auto;
    background: linear-gradient(180deg, #0b1627 0%, #0e1d33 100%);
    border: 1px solid rgba(148, 163, 184, 0.24);
    border-radius: 14px;
    margin: 12px 0 18px 0;
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.3);
}
table.pr-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
    color: #f1f5f9;
    min-width: 640px;
}
table.pr-table th {
    background: #132540;
    color: #fbbf24;
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    padding: 11px 12px;
    text-align: center;
    border-bottom: 1px solid rgba(148, 163, 184, 0.25);
}
table.pr-table th.left { text-align: left; }
table.pr-table td {
    padding: 9px 12px;
    text-align: center;
    border-bottom: 1px solid rgba(148, 163, 184, 0.12);
    font-weight: 700;
}
table.pr-table tr:hover td {
    background: rgba(30, 58, 95, 0.45);
}
table.pr-table tr.pr-highlight td {
    background: rgba(29, 78, 216, 0.24);
}
table.pr-table td.pr-team {
    text-align: left;
    font-weight: 800;
    color: #ffffff;
    display: flex;
    align-items: center;
    gap: 10px;
}
table.pr-table td.pr-team img {
    width: 26px;
    height: 26px;
    object-fit: contain;
    background: #ffffff;
    border-radius: 6px;
    padding: 2px;
}
.pr-val-badge {
    display: inline-block;
    background: rgba(15, 23, 42, 0.9);
    border: 1px solid rgba(251, 191, 36, 0.45);
    color: #fbbf24;
    font-weight: 900;
    padding: 3px 10px;
    border-radius: 7px;
    font-size: 13.5px;
}
.pr-stars {
    color: #fbbf24;
    letter-spacing: 1.5px;
    font-size: 14px;
}
.pr-delta-pos {
    display: inline-block;
    min-width: 56px;
    padding: 2px 8px;
    border-radius: 6px;
    background: rgba(22, 163, 74, 0.22);
    border: 1px solid rgba(74, 222, 128, 0.45);
    color: #4ade80;
    font-weight: 900;
}
.pr-delta-neg {
    display: inline-block;
    min-width: 56px;
    padding: 2px 8px;
    border-radius: 6px;
    background: rgba(220, 38, 38, 0.22);
    border: 1px solid rgba(248, 113, 113, 0.45);
    color: #f87171;
    font-weight: 900;
}
.pr-delta-zero {
    display: inline-block;
    min-width: 56px;
    padding: 2px 8px;
    border-radius: 6px;
    background: rgba(148, 163, 184, 0.16);
    color: #94a3b8;
    font-weight: 800;
}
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
    grid-template-columns: 46px 46px minmax(180px, 1.3fr) 42px 42px 42px 58px 74px 142px 54px !important;
    min-width: 780px;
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


def load_standings_orders() -> dict[str, list[str]]:
    """Carica gli ordinamenti manuali dei gironi da GitHub o dal file locale."""
    cfg = _get_github_config()
    if cfg["token"]:
        try:
            data, _ = _github_get_json_file(cfg, STANDINGS_ORDER_PATH)
            LOCAL_STANDINGS_ORDER_FILE.write_text(
                json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            return {
                str(k): [str(x) for x in v]
                for k, v in data.items() if isinstance(v, list)
            }
        except Exception:
            pass

    if LOCAL_STANDINGS_ORDER_FILE.is_file():
        try:
            data = json.loads(LOCAL_STANDINGS_ORDER_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {
                    str(k): [str(x) for x in v]
                    for k, v in data.items() if isinstance(v, list)
                }
        except Exception:
            pass
    return {}


def save_standings_orders(orders: dict[str, list[str]]) -> tuple[bool, str]:
    """Salva l'ordine manuale in locale e, se configurato, su GitHub."""
    clean = {
        str(k): [str(x) for x in v]
        for k, v in orders.items() if isinstance(v, list)
    }
    LOCAL_STANDINGS_ORDER_FILE.write_text(
        json.dumps(clean, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8"
    )
    cfg = _get_github_config()
    if not cfg["token"]:
        return False, "Ordine salvato solo in questa installazione: configura GITHUB_TOKEN per sincronizzarlo su GitHub."
    return _github_put_json_file(
        cfg, STANDINGS_ORDER_PATH, clean, "Aggiorna ordine manuale classifiche"
    )


def _apply_manual_standings_order(girone: str, rows: list[dict]) -> list[dict]:
    """Applica l'ordine manuale senza alterare statistiche o risultati."""
    orders = st.session_state.get("standings_orders")
    if not isinstance(orders, dict):
        orders = {}
    requested = orders.get(girone, [])
    if not requested:
        return rows
    by_team = {str(r["squadra"]): r for r in rows}
    ordered = [by_team[name] for name in requested if name in by_team]
    used = {str(r["squadra"]) for r in ordered}
    ordered.extend(r for r in rows if str(r["squadra"]) not in used)
    return ordered


def _render_standings_order_editor(girone: str, rows: list[dict]) -> None:
    """Pannello staff per riordinare la classifica con trascinamento."""
    with st.expander("🛠️ Modifica manualmente l'ordine della classifica", expanded=False):
        if not st.session_state.get("staff_authenticated", False):
            st.caption("Funzione riservata allo staff.")
            password = st.text_input(
                "Password staff", type="password", key=f"standings_order_password_{girone}"
            )
            if st.button("Sblocca riordino", key=f"unlock_standings_order_{girone}"):
                if password == STAFF_PASSWORD:
                    st.session_state["staff_authenticated"] = True
                    st.success("Modifica sbloccata.")
                    st.rerun()
                else:
                    st.error("Password non corretta.")
            return

        if _sort_items is None:
            st.error(
                "Per attivare il drag & drop installa la dipendenza: "
                "`pip install streamlit-sortables` (aggiungila anche a requirements.txt)."
            )
            return

        st.caption(
            "Trascina le squadre nella posizione desiderata. "
            "L'ordine manuale modifica solo il posizionamento, non i dati statistici."
        )
        current_names = [str(r["squadra"]) for r in rows]
        saved_orders = st.session_state.get("standings_orders", {})
        initial_names = saved_orders.get(girone) or current_names
        initial_names = [n for n in initial_names if n in current_names]
        initial_names += [n for n in current_names if n not in initial_names]

        edited_names = _sort_items(
            initial_names, direction="vertical", key=f"drag_standings_{girone}"
        )
        col_save, col_reset = st.columns(2)
        with col_save:
            if st.button("💾 Salva nuovo ordine", key=f"save_standings_order_{girone}", use_container_width=True):
                if isinstance(edited_names, list) and set(edited_names) == set(current_names):
                    orders = dict(st.session_state.get("standings_orders", {}))
                    orders[girone] = edited_names
                    st.session_state["standings_orders"] = orders
                    ok, message = save_standings_orders(orders)
                    if ok:
                        st.success(message)
                    else:
                        st.warning(message)
                    st.rerun()
                else:
                    st.error("Ordine non valido: tutte le squadre devono essere presenti una sola volta.")
        with col_reset:
            if st.button("↩️ Ripristina ordine automatico", key=f"reset_standings_order_{girone}", use_container_width=True):
                orders = dict(st.session_state.get("standings_orders", {}))
                orders.pop(girone, None)
                st.session_state["standings_orders"] = orders
                ok, message = save_standings_orders(orders)
                if ok:
                    st.success("Ordine automatico ripristinato.")
                else:
                    st.warning(message)
                st.rerun()



# ==========================================
# DR2 POWER RATING — ELO ADATTATO AL BASKET
# ==========================================

DR2_RATING_INITIAL = 1500.0
DR2_RATING_K = 24.0
DR2_HOME_ADVANTAGE = 50.0
DR2_RATING_SCALE = 400.0


def _dr2_expected_home(rating_home: float, rating_away: float) -> float:
    """Probabilità attesa di vittoria della squadra di casa."""
    exponent = (rating_home + DR2_HOME_ADVANTAGE - rating_away) / DR2_RATING_SCALE
    exponent = max(-8.0, min(8.0, exponent))
    return 1.0 / (1.0 + (10.0 ** (-exponent)))


def _dr2_margin_multiplier(points_home: int, points_away: int) -> float:
    """Correttivo contenuto per il margine: massimo +25%."""
    margin = abs(int(points_home) - int(points_away))
    return 1.0 + min(0.25, math.log1p(margin) / 20.0)


def dr2_rating_stars(rating: float) -> int:
    """Converte il Rating individuale in una scala da 1 a 5 stelle."""
    value = float(rating)
    if value < 1350:
        return 1
    if value < 1450:
        return 2
    if value < 1550:
        return 3
    if value < 1650:
        return 4
    return 5


def _dr2_stars_text(stars: int) -> str:
    return ("★" * max(0, min(5, int(stars)))) + ("☆" * (5 - max(0, min(5, int(stars)))))


def compute_dr2_power_ratings(games_df: pd.DataFrame) -> dict:
    """
    Ricalcola l'intero storico dai risultati correnti.
    Le partite della stessa giornata usano tutte i Rating a inizio giornata:
    l'ordine di inserimento dei risultati non influenza gli aggiornamenti.
    """
    teams_by_group = {
        group: [item["squadra"] for item in team_items]
        for group, team_items in GIRONI_TEAMS.items()
    }
    ratings = {
        team: DR2_RATING_INITIAL
        for team_list in teams_by_group.values()
        for team in team_list
    }
    history = {
        team: [{"giornata": 0, "rating": DR2_RATING_INITIAL}]
        for team in ratings
    }
    last_delta = {team: 0.0 for team in ratings}
    played_count = {team: 0 for team in ratings}

    if games_df is None or games_df.empty:
        return {
            "ratings": ratings, "history": history,
            "last_delta": last_delta, "played_count": played_count,
            "rounds_played": 0,
        }

    required = {"Girone", "Giornata", "Casa", "Trasferta", "Punti_Casa", "Punti_Trasferta", "Stato"}
    if not required.issubset(set(games_df.columns)):
        return {
            "ratings": ratings, "history": history,
            "last_delta": last_delta, "played_count": played_count,
            "rounds_played": 0,
        }

    played = games_df[
        games_df["Stato"].astype(str).str.strip().str.casefold().eq("giocata")
    ].copy()
    if played.empty:
        return {
            "ratings": ratings, "history": history,
            "last_delta": last_delta, "played_count": played_count,
            "rounds_played": 0,
        }

    played["_round"] = pd.to_numeric(played["Giornata"], errors="coerce")
    played["_home_score"] = pd.to_numeric(played["Punti_Casa"], errors="coerce")
    played["_away_score"] = pd.to_numeric(played["Punti_Trasferta"], errors="coerce")
    played = played.dropna(subset=["_round", "_home_score", "_away_score"])
    played = played[
        (played["_home_score"] >= 0)
        & (played["_away_score"] >= 0)
        & (played["_home_score"] != played["_away_score"])
    ]
    played = played.sort_values(
        by=["_round", "Girone", "Casa", "Trasferta"], kind="stable"
    )

    rounds = sorted(int(x) for x in played["_round"].unique())
    for round_no in rounds:
        round_games = played[played["_round"] == round_no]
        round_start_ratings = ratings.copy()
        round_deltas = {team: 0.0 for team in ratings}
        round_played = {team: 0 for team in ratings}

        for _, game in round_games.iterrows():
            group = str(game["Girone"])
            home = str(game["Casa"]).strip()
            away = str(game["Trasferta"]).strip()
            if home not in ratings or away not in ratings:
                continue
            if home not in teams_by_group.get(group, []) or away not in teams_by_group.get(group, []):
                continue

            score_home = int(game["_home_score"])
            score_away = int(game["_away_score"])
            expected_home = _dr2_expected_home(
                round_start_ratings[home], round_start_ratings[away]
            )
            actual_home = 1.0 if score_home > score_away else 0.0
            multiplier = _dr2_margin_multiplier(score_home, score_away)
            change = DR2_RATING_K * multiplier * (actual_home - expected_home)

            round_deltas[home] += change
            round_deltas[away] -= change
            round_played[home] += 1
            round_played[away] += 1

        for team, delta in round_deltas.items():
            if round_played[team]:
                ratings[team] = round_start_ratings[team] + delta
                last_delta[team] = delta
                played_count[team] += round_played[team]
                history[team].append({
                    "giornata": round_no,
                    "rating": round(ratings[team], 1),
                })

    return {
        "ratings": {team: round(value, 1) for team, value in ratings.items()},
        "history": history,
        "last_delta": {team: round(value, 1) for team, value in last_delta.items()},
        "played_count": played_count,
        "rounds_played": len(rounds),
    }


def _dr2_group_difficulty(rows: list[dict], rating_data: dict) -> dict:
    """
    Indice provvisorio di difficoltà competitiva interna.
    Non misura la qualità assoluta del girone: misura quanto è aperta
    la corsa alle posizioni alte sulla base dei Rating delle squadre attive.
    """
    ratings = rating_data.get("ratings", {})
    active = [r for r in rows if int(r.get("p", 0)) > 0]
    active.sort(
        key=lambda r: (
            -int(r.get("pts", 0)),
            -int(r.get("diff", 0)),
            -int(r.get("pf", 0)),
            str(r.get("squadra", "")),
        )
    )
    contenders = active[1:5]
    if len(contenders) < 2:
        return {"score": None, "stars": None, "label": "Dati ancora insufficienti"}

    contender_ratings = [
        float(ratings.get(r["squadra"], DR2_RATING_INITIAL))
        for r in contenders
    ]
    spread = max(contender_ratings) - min(contender_ratings)
    spread_score = max(0.0, 100.0 - min(250.0, spread) / 2.5)

    second_rating = float(ratings.get(active[1]["squadra"], DR2_RATING_INITIAL))
    fifth_rating = float(ratings.get(active[min(4, len(active) - 1)]["squadra"], DR2_RATING_INITIAL))
    gap_score = max(0.0, 100.0 - min(250.0, abs(second_rating - fifth_rating)) / 2.5)

    close_teams = sum(
        1 for r in active
        if abs(float(ratings.get(r["squadra"], DR2_RATING_INITIAL)) - second_rating) <= 100
    )
    density_score = min(100.0, close_teams / 4.0 * 100.0)

    score = round(0.45 * spread_score + 0.35 * gap_score + 0.20 * density_score)
    stars = max(1, min(5, int(math.ceil(score / 20.0))))
    return {
        "score": score,
        "stars": stars,
        "label": "Corsa playoff equilibrata" if score >= 60 else "Gerarchie relativamente definite",
        "active_teams": len(active),
    }


def _render_dr2_power_rating(girone: str, rows: list[dict], games_df: pd.DataFrame) -> None:
    """Mostra Rating, stelle, variazioni e andamento storico del girone."""
    rating_data = compute_dr2_power_ratings(games_df)
    ratings = rating_data["ratings"]
    deltas = rating_data["last_delta"]
    history = rating_data["history"]
    played_count = rating_data["played_count"]

    st.markdown("#### 🏀 DR2 Power Rating")
    st.caption(
        "Rating Elo adattato al basket • Base 1.500 • K=24 • Vantaggio casa=50 • "
        "aggiornamento simultaneo per giornata. Le stelle descrivono il Rating, non la posizione in classifica."
    )

    difficulty = _dr2_group_difficulty(rows, rating_data)
    col_strength, col_difficulty, col_rounds = st.columns(3)
    with col_strength:
        st.metric("Forza tecnica assoluta del girone", "N/D")
        st.caption("In attesa di partite intergirone: i gironi sono ancora statisticamente scollegati.")
    with col_difficulty:
        if difficulty["score"] is None:
            st.metric("Difficoltà competitiva", "N/D")
            st.caption(difficulty["label"])
        else:
            st.metric(
                "Difficoltà competitiva",
                f'{difficulty["score"]}/100',
                f'{_dr2_stars_text(difficulty["stars"])}',
            )
            st.caption(difficulty["label"] + " • indice provvisorio")
    with col_rounds:
        st.metric("Giornate con risultati", rating_data["rounds_played"])
        st.caption("Il Rating viene ricostruito dai tabellini salvati.")

    st.caption(
        "Indice difficoltà: 45% equilibrio dei Rating tra le squadre in zona playoff, "
        "35% distanza tra 2ª e 5ª in termini di Rating, 20% numero di squadre entro "
        "100 punti Rating dalla 2ª. Le stelle vanno da 1 (corsa meno equilibrata) a 5 "
        "(corsa molto equilibrata); il dato è provvisorio soprattutto nelle prime giornate."
    )
    st.info(
        "Con i soli incontri interni, ogni girone resta su una scala relativa autonoma: "
        "la media dei Rating rimane 1.500. Per questo non assegno ancora un punteggio "
        "di forza tecnica confrontabile tra Gironi A, B e C. I Rating delle squadre "
        "sono utili nel proprio girone, ma il confronto tra migliori terze è provvisorio "
        "finché non saranno disponibili incroci intergirone."
    )

    rating_rows = []
    # Ordine sportivo della tabella indipendente dal riordino manuale della classifica.
    ordered = sorted(
        rows,
        key=lambda r: (
            -int(r.get("pts", 0)),
            -int(r.get("diff", 0)),
            -int(r.get("pf", 0)),
            str(r.get("squadra", "")),
        ),
    )
    for position, row in enumerate(ordered, start=1):
        team = str(row["squadra"])
        value = float(ratings.get(team, DR2_RATING_INITIAL))
        delta = float(deltas.get(team, 0.0))
        rating_rows.append({
            "Pos.": position,
            "Squadra": team,
            "Rating": value,
            "Stelle": _dr2_stars_text(dr2_rating_stars(value)),
            "Δ ultima giornata": f"{delta:+.1f}" if played_count.get(team, 0) else "—",
            "Gare": int(played_count.get(team, 0)),
        })

    if rating_rows:
        st.dataframe(
            pd.DataFrame(rating_rows),
            hide_index=True,
            use_container_width=True,
            column_config={
                "Rating": st.column_config.NumberColumn(format="%.1f"),
            },
        )

    selected_team = st.selectbox(
        "Andamento Rating della squadra",
        [str(r["squadra"]) for r in ordered],
        key=f"dr2_rating_team_{girone}",
    )
    selected_history = history.get(selected_team, [])
    if len(selected_history) > 1:
        chart = pd.DataFrame(selected_history).rename(
            columns={"giornata": "Giornata", "rating": "Rating"}
        ).set_index("Giornata")
        st.line_chart(chart, use_container_width=True, height=220)
    else:
        st.caption("Lo storico apparirà dopo che la squadra avrà disputato almeno una partita valida.")

    st.caption(
        "Scala stelle squadre: <1.350 = ★ · 1.350–1.449 = ★★ · "
        "1.450–1.549 = ★★★ · 1.550–1.649 = ★★★★ · ≥1.650 = ★★★★★. "
        "La difficoltà competitiva è un indice interno provvisorio, non una previsione matematica della qualificazione."
    )


def compute_standings(girone: str, games_df: pd.DataFrame) -> list[dict]:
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

    return _apply_manual_standings_order(girone, ordered_rows)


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

        if games_df is not None:
            _render_dr2_power_rating(girone, rows, games_df)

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


def render_standings(
    girone: str,
    rows: list[dict],
    thirds_board: list[dict],
    logo_html_map: dict[str, str],
    games_df: pd.DataFrame | None = None,
) -> None:
    st.markdown(STANDINGS_CSS, unsafe_allow_html=True)
    playout_start = max(len(rows) - 3, 5)
    best_third = thirds_board[0] if thirds_board else None

    st.subheader(f"Classifica — {girone}")
    _render_standings_order_editor(girone, rows)
    st.caption("Clicca sul nome di una squadra per aprire la scheda squadra oppure passa sul quadratino W/L per i dettagli gara.")

    html = [
        '<div class="board-box" style="overflow-x:auto;">',
        '<div class="board-head" style="min-width:960px;">'
        '<div>POS</div><div>LOGO</div><div class="left">SQUADRA</div>'
        '<div>P</div><div>W</div><div>L</div>'
        '<div>PF/G</div><div>PS/G</div><div>CASA</div><div>TRASF</div><div>vs ≥50%</div>'
        '<div>DIFF</div><div>STREAK</div><div>PTS</div>'
        '</div>',
    ]

    for pos, r in enumerate(rows, start=1):
        row_cls = ""
        is_best_third = (
            pos == 3
            and best_third is not None
            and best_third["squadra"] == r["squadra"]
            and best_third["girone"] == girone
        )

        if pos == 1:
            html.append('<div class="zone-tag zone-promo">Promozione Diretta (1° Posto)</div>')
            row_cls = "row-promo"
        elif pos == 2 or is_best_third:
            label_po = "Play-off (Migliore Terza)" if is_best_third else "Play-off (2° Posto)"
            html.append(f'<div class="zone-tag zone-po">{label_po}</div>')
            row_cls = "row-po"
        elif pos == playout_start:
            html.append('<div class="zone-tag zone-pout">Play-out (Ultime 4)</div>')

        if pos >= playout_start:
            row_cls = "row-pout"

        if str(r["squadra"]).strip().upper() == HIGHLIGHT_TEAM.upper():
            row_cls = f"{row_cls} row-highlight-team".strip()

        diff_val = r["diff"]
        diff_str = f"+{diff_val}" if diff_val > 0 else str(diff_val)
        streak_html = _render_streak_html(r.get("streak_events", []))
        team_encoded = quote(str(r["squadra"]), safe="")
        logo_tag = logo_html_map.get(f"board::{r['squadra']}", '<div class="b-pos">🏀</div>')
        casa_rec = f"{r.get('home_w', 0)}-{r.get('home_l', 0)}"
        trasf_rec = f"{r.get('away_w', 0)}-{r.get('away_l', 0)}"
        vs50_rec = f"{r.get('vs50_w', 0)}-{r.get('vs50_l', 0)}"

        html.append(
            f'<div class="board-row {row_cls}" style="min-width:960px;">'
            f'<div class="b-pos">{pos}</div>'
            f'<div><a href="?team={team_encoded}" target="_self">{logo_tag}</a></div>'
            f'<div><a class="team-link" href="?team={team_encoded}" target="_self">{r["squadra"]}</a></div>'
            f'<div class="b-val">{r["p"]}</div>'
            f'<div class="b-val">{r["w"]}</div>'
            f'<div class="b-val">{r["l"]}</div>'
            f'<div class="b-val" style="color:#4ade80;">{r.get("pf_g", 0.0):.1f}</div>'
            f'<div class="b-val" style="color:#fca5a5;">{r.get("ps_g", 0.0):.1f}</div>'
            f'<div class="b-val">{casa_rec}</div>'
            f'<div class="b-val">{trasf_rec}</div>'
            f'<div class="b-val" style="color:#93c5fd;">{vs50_rec}</div>'
            f'<div class="b-val">{diff_str}</div>'
            f'<div style="text-align:center;">{streak_html}</div>'
            f'<div class="b-pts">{r["pts"]}</div>'
            f'</div>'
        )

    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)

    _render_league_level_panel(girone, rows, logo_html_map, games_df=games_df)

    if thirds_board:
        st.subheader("Mini-Classifica Terze Classificate (Migliore Terza ai Play-off)")
        st.caption(
            "* Rating indicativo: i gironi non sono ancora collegati da partite intergirone, "
            "quindi i valori non costituiscono ancora un confronto assoluto affidabile. "
            "La qualificazione ufficiale continua a seguire i criteri della classifica."
        )
        third_rating_map = (
            compute_dr2_power_ratings(games_df)["ratings"] if games_df is not None else {}
        )
        t_html = [
            '<div class="board-box">',
            '<div class="board-head board-head-thirds">'
            '<div>#</div><div>LOGO</div><div class="left">TERZA CLASSIFICATA</div>'
            '<div>P</div><div>W</div><div>L</div><div>DIFF</div><div>RATING*</div><div>STREAK</div><div>PTS</div>'
            '</div>',
        ]
        for idx, t in enumerate(thirds_board, start=1):
            qual = idx == 1
            r_cls = "row-qual" if qual else "row-out"
            badge = '<span class="badge-ok">PLAY-OFF</span>' if qual else '<span class="badge-no">FUORI</span>'
            diff_val = t["diff"]
            diff_str = f"+{diff_val}" if diff_val > 0 else str(diff_val)
            streak_html = _render_streak_html(t.get("streak_events", []))
            team_encoded = quote(str(t["squadra"]), safe="")
            logo_tag = logo_html_map.get(f"board::{t['squadra']}", '<div class="b-pos">🏀</div>')

            t_html.append(
                f'<div class="board-row board-row-thirds {r_cls}">'
                f'<div class="b-pos">{idx}</div>'
                f'<div><a href="?team={team_encoded}" target="_self">{logo_tag}</a></div>'
                f'<div>'
                f'<a class="team-link" href="?team={team_encoded}" target="_self">{t["squadra"]}</a>'
                f'<div class="b-sub">{t["girone"]}{badge}</div>'
                f'</div>'
                f'<div class="b-val">{t["p"]}</div>'
                f'<div class="b-val">{t["w"]}</div>'
                f'<div class="b-val">{t["l"]}</div>'
                f'<div class="b-val">{diff_str}</div>'
                f'<div class="b-val">{third_rating_map.get(t["squadra"], DR2_RATING_INITIAL):.1f}</div>'
                f'<div style="text-align:center;">{streak_html}</div>'
                f'<div class="b-pts">{t["pts"]}</div>'
                '</div>'
            )
        t_html.append("</div>")
        st.markdown("".join(t_html), unsafe_allow_html=True)


def render_teams_grid(girone: str, games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:
    st.markdown(TEAMS_GRID_CSS, unsafe_allow_html=True)
    st.subheader(f"Squadre — {girone}")
    st.caption("Clicca su uno dei riquadri squadra per aprire la scheda completa con statistiche, calendario e tabellini.")

    board = compute_standings(girone, games_df)
    pos_map = {r["squadra"]: idx for idx, r in enumerate(board, start=1)}
    stats_map = {r["squadra"]: r for r in board}
    teams_list = sorted(GIRONI_TEAMS.get(girone, []), key=lambda x: x["squadra"])

    row_slices = [
        ("teams-row-4", teams_list[0:4]),
        ("teams-row-4", teams_list[4:8]),
        ("teams-row-3", teams_list[8:11]),
    ]

    for row_cls, chunk in row_slices:
        if not chunk:
            continue
        cards_html = [f'<div class="{row_cls}">']
        for item in chunk:
            sq = item["squadra"]
            sq_enc = quote(sq, safe="")
            st_row = stats_map.get(sq, {"pts": 0, "p": 0, "w": 0, "l": 0, "diff": 0, "streak_events": []})
            pos_val = pos_map.get(sq, "-")
            pts_val = int(st_row.get("pts", 0))
            p_val = int(st_row.get("p", 0))
            w_val = int(st_row.get("w", 0))
            l_val = int(st_row.get("l", 0))
            diff_val = int(st_row.get("diff", 0))
            if diff_val > 0:
                diff_html = f'<span class="ts-diff-pos">+{diff_val}</span>'
            elif diff_val < 0:
                diff_html = f'<span class="ts-diff-neg">{diff_val}</span>'
            else:
                diff_html = '<span class="ts-diff-zero">0</span>'

            logo_src = logo_html_map.get(f"raw_src::{sq}", "")
            watermark_html = f'<img class="ts-watermark" src="{logo_src}" alt="" />' if logo_src else ""
            logo_inner = (
                f'<img src="{logo_src}" alt="{sq}" loading="lazy" />'
                if logo_src
                else '<span style="font-size:48px;">🏀</span>'
            )

            events = st_row.get("streak_events", [])[-5:]
            if events:
                pills = "".join(
                    f'<span class="{"ts-mini-w" if e["res"] == "W" else "ts-mini-l"}">{e["res"]}</span>'
                    for e in events
                )
            else:
                pills = '<span class="ts-mini-none">Nessuna gara giocata</span>'

            sq_pal = _get_team_palette(sq)
            sq_card_style = (
                f'style="background:radial-gradient(circle at 50% 34%, {_rgba(sq_pal["rich_main"], 0.38)} 0%, rgba(13, 29, 52, 0.96) 58%, #091323 100%);'
                f'border-color:{_rgba(sq_pal["visible_main"], 0.45)};"'
            )

            cards_html.append(
                f'<a class="team-tile-link" href="?team={sq_enc}" target="_self">'
                f'<div class="team-square-card" {sq_card_style}>'
                f'{watermark_html}'
                f'<div class="ts-top-row">'
                f'<span class="ts-pos-pill">#{pos_val} CLASSIFICA</span>'
                f'<span class="ts-pts-pill">{pts_val} PT</span>'
                f'</div>'
                f'<div class="ts-logo-stage">'
                f'<div class="ts-logo-box">{logo_inner}</div>'
                f'</div>'
                f'<div class="ts-bottom-panel">'
                f'<div class="ts-metrics-row">'
                f'<span>{p_val}G • <span class="ts-rec-w">{w_val}V</span> - <span class="ts-rec-l">{l_val}P</span></span>'
                f'<span>DIFF {diff_html}</span>'
                f'</div>'
                f'<div class="ts-streak-pills">{pills}</div>'
                f'</div>'
                f'</div>'
                f'<div class="ts-caption-below">{sq}</div>'
                f'</a>'
            )
        cards_html.append("</div>")
        st.markdown("".join(cards_html), unsafe_allow_html=True)


def build_round_html(
    round_num: int,
    round_games: pd.DataFrame,
    logo_html_map: dict[str, str],
    is_ritorno: bool = False,
    girone_label: str = "DR2 Puglia",
) -> str:
    display_num = round_num - 11 if is_ritorno and round_num > 11 else round_num
    phase_label = "RITORNO" if is_ritorno else "ANDATA"

    parts = [
        '<div class="cal-board">',
        '<div class="cal-board-head">'
        '<div class="c-left">GIORNATA</div>'
        '<div class="c-right">SQUADRA DI CASA</div>'
        '<div class="c-center">RISULTATO</div>'
        '<div class="c-left">SQUADRA OSPITE</div>'
        "</div>",
    ]

    if round_games.empty:
        parts.append(
            '<div class="cal-row-card">'
            f'<div class="cal-round-col"><div class="cal-round-num">{display_num}ª Giornata • {phase_label}</div><div class="cal-round-date">—</div></div>'
            '<div class="cal-side-home"><span class="cal-side-name">Nessuna gara</span></div>'
            '<div class="cal-score-box"><div class="cal-score-line cal-pts-vs">-</div></div>'
            '<div class="cal-side-away"><span class="cal-side-name">corrispondente ai filtri</span></div>'
            "</div>"
        )
    else:
        for g in round_games.itertuples(index=False):
            gid_encoded = quote(str(g.ID_Partita), safe="")
            is_played = str(g.Stato).strip().lower() == "giocata"

            tokens = str(g.Data).strip().split()
            if len(tokens) >= 3:
                date_str, time_str = tokens[1], tokens[2]
            elif len(tokens) == 2:
                date_str, time_str = tokens[0], tokens[1]
            else:
                date_str, time_str = str(g.Data).strip(), ""

            home_name = str(g.Casa)
            away_name = str(g.Trasferta)
            home_pts = int(g.Punti_Casa)
            away_pts = int(g.Punti_Trasferta)

            h_logo_src = logo_html_map.get(f"raw_src::{home_name}", "")
            a_logo_src = logo_html_map.get(f"raw_src::{away_name}", "")
            h_logo = f'<img class="cal-side-logo" src="{h_logo_src}" alt="" loading="lazy" />' if h_logo_src else "🏀"
            a_logo = f'<img class="cal-side-logo" src="{a_logo_src}" alt="" loading="lazy" />' if a_logo_src else "🏀"

            if is_played:
                h_win = home_pts > away_pts
                a_win = away_pts > home_pts
                h_cls = "cal-pts-win" if h_win else "cal-pts-lose"
                a_cls = "cal-pts-win" if a_win else "cal-pts-lose"
                score_html = (
                    f'<div class="cal-score-line">'
                    f'<span class="{h_cls}">{home_pts}</span>'
                    f'<span style="color:#64748b;margin:0 3px;">-</span>'
                    f'<span class="{a_cls}">{away_pts}</span>'
                    f"</div>"
                    f'<div class="cal-state-sub done">CONCLUSA</div>'
                )
            else:
                h_win = False
                a_win = False
                sub_txt = time_str if time_str else "DA GIOCARE"
                score_html = (
                    '<div class="cal-score-line cal-pts-vs">VS</div>'
                    f'<div class="cal-state-sub todo">{sub_txt}</div>'
                )

            parts.append(
                f'<a class="cal-row-link" href="?match={gid_encoded}" target="_self">'
                '<div class="cal-row-card">'
                '<div class="cal-round-col">'
                f'<div class="cal-round-league">{girone_label}</div>'
                f'<div class="cal-round-num">{display_num}ª Giornata • {phase_label}</div>'
                f'<div class="cal-round-date">{date_str}</div>'
                "</div>"
                '<div class="cal-side-home">'
                f'<span class="cal-side-name {"win" if h_win else ""}">{home_name}</span>'
                f"{h_logo}"
                "</div>"
                f'<div class="cal-score-box">{score_html}</div>'
                '<div class="cal-side-away">'
                f"{a_logo}"
                f'<span class="cal-side-name {"win" if a_win else ""}">{away_name}</span>'
                "</div>"
                "</div>"
                "</a>"
            )

    parts.append("</div>")
    return "".join(parts)


def _fmt_pct(made: int, att: int) -> str:
    if att <= 0:
        return "0"
    val = (made / att) * 100.0
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.1f}"


def _parse_minutes_to_int(min_str: str) -> int:
    s = str(min_str or "").strip()
    if not s or s == "-":
        return 0
    if ":" in s:
        try:
            m_part, s_part = s.split(":", 1)
            return int(float(m_part)) + (1 if int(float(s_part)) >= 30 else 0)
        except Exception:
            return 0
    try:
        return int(float(s))
    except Exception:
        return 0


def _parse_minutes_to_seconds(min_str: str) -> int:
    s = str(min_str or "").strip()
    if not s or s in ("-", "0"):
        return 0
    if ":" in s:
        try:
            m_part, s_part = s.split(":", 1)
            return int(float(m_part)) * 60 + int(float(s_part))
        except Exception:
            return 0
    try:
        return int(float(s)) * 60
    except Exception:
        return 0


def _extract_surname(full_name: str) -> str:
    cleaned = re.sub(r"\s*\(N\.E\.\)\s*$", "", str(full_name or ""), flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"^\s*#?(00|\d{1,2})\s*[-–.]?\s*", "", cleaned).strip()
    if not cleaned:
        return ""
    parts = cleaned.split()
    if len(parts) == 1:
        return parts[0]
    if len(parts[-1]) <= 2 and len(parts[0]) > 2:
        return parts[0]
    return parts[-1]


def _normalize_player_rows(rows: list | None) -> list[dict]:
    if not isinstance(rows, list):
        return []
    out: list[dict] = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        name = str(item.get("Giocatore", "")).strip()
        if not name:
            continue

        pts_val = item.get("PUN", item.get("PTS", 0))
        t2_r_val = item.get("2PT_R", item.get("2PT", 0))
        t2_t_val = item.get("2PT_T", max(int(pd.to_numeric(t2_r_val, errors="coerce") or 0), 0))
        t3_r_val = item.get("3PT_R", item.get("3PT", 0))
        t3_t_val = item.get("3PT_T", max(int(pd.to_numeric(t3_r_val, errors="coerce") or 0), 0))
        tl_r_val = item.get("TL_R", 0)
        tl_sbag_val = item.get("TL_SBAG", 0)
        tl_t_val = item.get(
            "TL_T",
            int(pd.to_numeric(tl_r_val, errors="coerce") or 0) + int(pd.to_numeric(tl_sbag_val, errors="coerce") or 0),
        )
        fc_val = item.get("F_C", item.get("FALLI", 0))
        sf_val = item.get("SF", item.get("QUINTETTO", False))
        num_val = _extract_jersey_number(name, item.get("NUM", None))

        eff_raw = item.get("EFF", item.get("VAL", 0))
        pm_raw = item.get("PM", item.get("OER", 0))

        out.append(
            {
                "Giocatore": name,
                "NUM": num_val,
                "PUN": int(pd.to_numeric(pts_val, errors="coerce") or 0),
                "MIN": str(item.get("MIN", "0") or "0").strip(),
                "SF": bool(sf_val),
                "F_C": int(pd.to_numeric(fc_val, errors="coerce") or 0),
                "F_S": int(pd.to_numeric(item.get("F_S", 0), errors="coerce") or 0),
                "2PT_R": int(pd.to_numeric(t2_r_val, errors="coerce") or 0),
                "2PT_T": int(pd.to_numeric(t2_t_val, errors="coerce") or 0),
                "SC": int(pd.to_numeric(item.get("SC", 0), errors="coerce") or 0),
                "3PT_R": int(pd.to_numeric(t3_r_val, errors="coerce") or 0),
                "3PT_T": int(pd.to_numeric(t3_t_val, errors="coerce") or 0),
                "TL_R": int(pd.to_numeric(tl_r_val, errors="coerce") or 0),
                "TL_T": int(pd.to_numeric(tl_t_val, errors="coerce") or 0),
                "RIM_O": int(pd.to_numeric(item.get("RIM_O", 0), errors="coerce") or 0),
                "RIM_D": int(pd.to_numeric(item.get("RIM_D", 0), errors="coerce") or 0),
                "ST_D": int(pd.to_numeric(item.get("ST_D", 0), errors="coerce") or 0),
                "ST_S": int(pd.to_numeric(item.get("ST_S", 0), errors="coerce") or 0),
                "PAL_P": int(pd.to_numeric(item.get("PAL_P", 0), errors="coerce") or 0),
                "PAL_R": int(pd.to_numeric(item.get("PAL_R", 0), errors="coerce") or 0),
                "ASS": int(pd.to_numeric(item.get("ASS", 0), errors="coerce") or 0),
                "EFF": int(pd.to_numeric(eff_raw, errors="coerce") or 0),
                "PM": int(round(float(pd.to_numeric(pm_raw, errors="coerce") or 0))),
            }
        )
    return out


def _get_match_detail(match_id: str) -> dict:
    store = st.session_state.setdefault("match_details_store", {})
    raw = store.get(match_id)
    if isinstance(raw, dict):
        qh = list(raw.get("quarters_home", [0, 0, 0, 0]))[:4]
        qa = list(raw.get("quarters_away", [0, 0, 0, 0]))[:4]
        while len(qh) < 4:
            qh.append(0)
        while len(qa) < 4:
            qa.append(0)
        return {
            "coach_home": str(raw.get("coach_home", "") or ""),
            "coach_away": str(raw.get("coach_away", "") or ""),
            "quarters_home": [int(x) for x in qh],
            "quarters_away": [int(x) for x in qa],
            "ot_home": int(raw.get("ot_home", 0) or 0),
            "ot_away": int(raw.get("ot_away", 0) or 0),
            "home_players": _normalize_player_rows(raw.get("home_players")),
            "away_players": _normalize_player_rows(raw.get("away_players")),
            "notes": str(raw.get("notes", "") or ""),
        }
    return {
        "coach_home": "",
        "coach_away": "",
        "quarters_home": [0, 0, 0, 0],
        "quarters_away": [0, 0, 0, 0],
        "ot_home": 0,
        "ot_away": 0,
        "home_players": [],
        "away_players": [],
        "notes": "",
    }


def _get_team_known_roster(team_name: str, games_df: pd.DataFrame) -> list[dict]:
    """Ricava l'elenco unico dei giocatori già inseriti nei tabellini della squadra (preservando '0' e '00')."""
    roster_map: dict[str, dict] = {}
    team_games = games_df[
        (games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name)
    ].sort_values(by=["Giornata", "ID_Partita"])
    for g in team_games.itertuples(index=False):
        gid = str(g.ID_Partita)
        det = _get_match_detail(gid)
        plist = det["home_players"] if str(g.Casa) == team_name else det["away_players"]
        for p in plist:
            pname = str(p.get("Giocatore", "")).strip()
            if not pname:
                continue
            key = pname.lower()
            j_num = _normalize_jersey_str(p.get("NUM"), pname)
            if key not in roster_map:
                roster_map[key] = {"Giocatore": pname, "NUM": j_num}
            else:
                roster_map[key]["Giocatore"] = pname
                if j_num != "":
                    roster_map[key]["NUM"] = j_num

    return sorted(
        roster_map.values(),
        key=lambda x: (_jersey_sort_key(x.get("NUM")), str(x.get("Giocatore", "")).lower()),
    )


def _players_to_editor_df(player_list: list[dict], full_stats: bool = True, min_rows: int = 8) -> pd.DataFrame:
    rows = _normalize_player_rows(player_list)
    while len(rows) < min_rows:
        rows.append(_p_row(""))
    df = pd.DataFrame(rows)
    df["NUM"] = df["NUM"].apply(lambda x: _normalize_jersey_str(x))
    if full_stats:
        front_cols = ["NUM", "Giocatore"]
        rest_cols = [c for c in df.columns if c not in front_cols and c not in ("SC", "ASS")]
        return df[front_cols + rest_cols]
    compact_cols = ["NUM", "Giocatore", "PUN", "MIN", "SF", "F_C", "2PT_R", "3PT_R", "TL_R", "TL_T"]
    return df[compact_cols]


def _editor_df_to_players(df: pd.DataFrame, existing_players: list[dict] | None = None) -> list[dict]:
    if df is None or df.empty:
        return []
    existing_by_name = {
        str(p.get("Giocatore", "")).strip().lower(): p
        for p in _normalize_player_rows(existing_players)
    }
    out: list[dict] = []
    for row_dict in df.to_dict(orient="records"):
        name = str(row_dict.get("Giocatore", "") or "").strip()
        if not name:
            continue
        prev = existing_by_name.get(name.lower(), {})

        def _val(col: str, default=0):
            if col in row_dict and row_dict[col] is not None and not (isinstance(row_dict[col], float) and pd.isna(row_dict[col])):
                return row_dict[col]
            return prev.get(col, default)

        r2_val = int(pd.to_numeric(_val("2PT_R", 0), errors="coerce") or 0)
        t2_val = int(pd.to_numeric(_val("2PT_T", r2_val), errors="coerce") or 0)
        if t2_val < r2_val:
            t2_val = r2_val

        r3_val = int(pd.to_numeric(_val("3PT_R", 0), errors="coerce") or 0)
        t3_val = int(pd.to_numeric(_val("3PT_T", r3_val), errors="coerce") or 0)
        if t3_val < r3_val:
            t3_val = r3_val

        tl_r_val = int(pd.to_numeric(_val("TL_R", 0), errors="coerce") or 0)
        tl_t_val = int(pd.to_numeric(_val("TL_T", tl_r_val), errors="coerce") or 0)
        if tl_t_val < tl_r_val:
            tl_t_val = tl_r_val

        raw_num = row_dict.get("NUM", None)
        norm_num = _normalize_jersey_str(raw_num, name)
        if norm_num == "" and prev.get("NUM") is not None:
            norm_num = _normalize_jersey_str(prev.get("NUM"), name)

        sf_raw = _val("SF", False)
        sf_bool = False if (sf_raw is None or (isinstance(sf_raw, float) and pd.isna(sf_raw))) else bool(sf_raw)

        out.append(
            _p_row(
                giocatore=name,
                numero=norm_num,
                pts=int(pd.to_numeric(_val("PUN", 0), errors="coerce") or 0),
                minuti=str(_val("MIN", "0") or "0").strip(),
                sf=sf_bool,
                falli_c=int(pd.to_numeric(_val("F_C", 0), errors="coerce") or 0),
                falli_s=int(pd.to_numeric(_val("F_S", 0), errors="coerce") or 0),
                t2_r=r2_val,
                t2_t=t2_val,
                sc=int(pd.to_numeric(_val("SC", 0), errors="coerce") or 0),
                t3_r=r3_val,
                t3_t=t3_val,
                tl_r=tl_r_val,
                tl_t=tl_t_val,
                rim_o=int(pd.to_numeric(_val("RIM_O", 0), errors="coerce") or 0),
                rim_d=int(pd.to_numeric(_val("RIM_D", 0), errors="coerce") or 0),
                st_d=int(pd.to_numeric(_val("ST_D", 0), errors="coerce") or 0),
                st_s=int(pd.to_numeric(_val("ST_S", 0), errors="coerce") or 0),
                pal_p=int(pd.to_numeric(_val("PAL_P", 0), errors="coerce") or 0),
                pal_r=int(pd.to_numeric(_val("PAL_R", 0), errors="coerce") or 0),
                ass=int(pd.to_numeric(_val("ASS", 0), errors="coerce") or 0),
                eff=int(pd.to_numeric(_val("EFF", 0), errors="coerce") or 0),
                plus_minus=int(round(float(pd.to_numeric(_val("PM", 0), errors="coerce") or 0))),
            )
        )
    return out


def _sort_boxscore_players(players: list[dict], sort_stat: str = "Ordine originale", descending: bool = True) -> list[dict]:
    if not players or sort_stat == "Ordine originale":
        return players

    def _num_sort_val(p: dict) -> float:
        j = _normalize_jersey_str(p.get("NUM"))
        if j == "":
            return -99.0 if descending else 999999.0
        if j == "0":
            return -0.5
        if j == "00":
            return 0.0
        try:
            return float(int(j))
        except ValueError:
            return -99.0 if descending else 999999.0

    def _pct_val(made: int, att: int) -> float:
        return (made / att * 100.0) if att > 0 else -1.0

    key_map = {
        "Numero maglia (NUM)": _num_sort_val,
        "Giocatore (A-Z)": lambda p: str(p.get("Giocatore", "")).lower(),
        "Punti (PUN)": lambda p: int(p.get("PUN", 0)),
        "Minuti (MIN)": lambda p: _parse_minutes_to_int(str(p.get("MIN", "0"))),
        "Falli commessi (F_C)": lambda p: int(p.get("F_C", 0)),
        "Falli subiti (F_S)": lambda p: int(p.get("F_S", 0)),
        "Tiri da 2 segnati (2PT R)": lambda p: int(p.get("2PT_R", 0)),
        "Tiri da 2 tentati (2PT T)": lambda p: int(p.get("2PT_T", 0)),
        "Tiri da 2 % (2PT %)": lambda p: _pct_val(int(p.get("2PT_R", 0)), int(p.get("2PT_T", 0))),
        "Tiri da 3 segnati (3PT R)": lambda p: int(p.get("3PT_R", 0)),
        "Tiri da 3 tentati (3PT T)": lambda p: int(p.get("3PT_T", 0)),
        "Tiri da 3 % (3PT %)": lambda p: _pct_val(int(p.get("3PT_R", 0)), int(p.get("3PT_T", 0))),
        "Tiri liberi segnati (TL R)": lambda p: int(p.get("TL_R", 0)),
        "Tiri liberi tentati (TL T)": lambda p: int(p.get("TL_T", 0)),
        "Tiri liberi % (TL %)": lambda p: _pct_val(int(p.get("TL_R", 0)), int(p.get("TL_T", 0))),
        "Rimbalzi offensivi (RIM O)": lambda p: int(p.get("RIM_O", 0)),
        "Rimbalzi difensivi (RIM D)": lambda p: int(p.get("RIM_D", 0)),
        "Rimbalzi totali (RIM TOT)": lambda p: int(p.get("RIM_O", 0)) + int(p.get("RIM_D", 0)),
        "Stoppate date (ST D)": lambda p: int(p.get("ST_D", 0)),
        "Stoppate subite (ST S)": lambda p: int(p.get("ST_S", 0)),
        "Palle perse (PAL P)": lambda p: int(p.get("PAL_P", 0)),
        "Palle recuperate (PAL R)": lambda p: int(p.get("PAL_R", 0)),
        "Efficienza (EFF)": lambda p: int(p.get("EFF", 0)),
        "Plus/Minus (+/-)": lambda p: int(p.get("PM", 0)),
    }

    key_fn = key_map.get(sort_stat)
    if key_fn is None:
        return players
    return sorted(players, key=key_fn, reverse=descending)


def render_lba_boxscore(
    team_name: str,
    coach_name: str,
    players: list[dict],
    logo_html_map: dict[str, str],
    full_stats: bool = True,
    sort_stat: str = "Ordine originale",
    sort_desc: bool = True,
) -> None:
    norm_players = _sort_boxscore_players(_normalize_player_rows(players), sort_stat=sort_stat, descending=sort_desc)
    logo_tag = logo_html_map.get(
        f"lba::{team_name}",
        '<div class="lba-team-logo" style="display:flex;align-items:center;justify-content:center;font-size:22px;">🏀</div>',
    )
    allenatore_txt = coach_name.strip() if coach_name.strip() else "—"
    badge_txt = "STATISTICHE DETTAGLIATE" if full_stats else "TABELLINO ESSENZIALE"
    table_cls = "lba-box full-stats" if full_stats else "lba-box compact-stats"

    if full_stats:
        header_html = (
            "<tr>"
            '<th class="grp-empty" colspan="4"></th>'
            '<th class="grp-hdr" colspan="2">FALLI</th>'
            '<th class="grp-hdr" colspan="3">TIRI DA 2</th>'
            '<th class="grp-hdr" colspan="3">TIRI DA 3</th>'
            '<th class="grp-hdr" colspan="3">TIRI LIBERI</th>'
            '<th class="grp-hdr" colspan="3">RIMBALZI</th>'
            '<th class="grp-hdr" colspan="2">STOPPATE</th>'
            '<th class="grp-hdr" colspan="2">PALLE</th>'
            '<th class="grp-hdr" colspan="2">INDICI</th>'
            "</tr>"
            "<tr>"
            '<th class="sub-hdr left-col">GIOCATORE</th>'
            '<th class="sub-hdr pts-col">PUN</th>'
            '<th class="sub-hdr">MIN</th>'
            '<th class="sub-hdr">SF</th>'
            '<th class="sub-hdr">C</th>'
            '<th class="sub-hdr">S</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">T</th>'
            '<th class="sub-hdr pts-col">%</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">T</th>'
            '<th class="sub-hdr pts-col">%</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">T</th>'
            '<th class="sub-hdr pts-col">%</th>'
            '<th class="sub-hdr">O</th>'
            '<th class="sub-hdr">D</th>'
            '<th class="sub-hdr">T</th>'
            '<th class="sub-hdr">D</th>'
            '<th class="sub-hdr">S</th>'
            '<th class="sub-hdr">P</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">EFF</th>'
            '<th class="sub-hdr">+/-</th>'
            "</tr>"
        )
    else:
        header_html = (
            "<tr>"
            '<th class="grp-empty" colspan="4"></th>'
            '<th class="grp-hdr" colspan="1">FALLI</th>'
            '<th class="grp-hdr" colspan="1">TIRI DA 2</th>'
            '<th class="grp-hdr" colspan="1">TIRI DA 3</th>'
            '<th class="grp-hdr" colspan="3">TIRI LIBERI</th>'
            "</tr>"
            "<tr>"
            '<th class="sub-hdr left-col">GIOCATORE</th>'
            '<th class="sub-hdr pts-col">PUN</th>'
            '<th class="sub-hdr">MIN</th>'
            '<th class="sub-hdr">SF</th>'
            '<th class="sub-hdr">C</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">T</th>'
            '<th class="sub-hdr pts-col">%</th>'
            "</tr>"
        )

    rows_html: list[str] = []
    tot_pun = tot_min = tot_fc = tot_fs = 0
    tot_2r = tot_2t = tot_3r = tot_3t = tot_tlr = tot_tlt = 0
    tot_ro = tot_rd = tot_std = tot_sts = tot_pp = tot_pr = tot_eff = 0

    for p in norm_players:
        pun = p["PUN"]
        min_s = p["MIN"] if p["MIN"] else "0"
        sf_mark = "✓" if p["SF"] else ""
        fc, fs = p["F_C"], p["F_S"]
        r2, t2 = p["2PT_R"], p["2PT_T"]
        r3, t3 = p["3PT_R"], p["3PT_T"]
        tlr, tlt = p["TL_R"], p["TL_T"]
        ro, rd = p["RIM_O"], p["RIM_D"]
        rt = ro + rd
        std, sts = p["ST_D"], p["ST_S"]
        pp, pr = p["PAL_P"], p["PAL_R"]
        eff_v = p["EFF"]
        pm_v = p["PM"]
        pm_str = _format_plus_minus(pm_v)
        pm_cls = "pm-pos" if pm_v > 0 else ("pm-neg" if pm_v < 0 else "")

        tot_pun += pun
        tot_min += _parse_minutes_to_int(min_s)
        tot_fc += fc
        tot_fs += fs
        tot_2r += r2
        tot_2t += t2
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
        tot_eff += eff_v

        j_disp = _format_jersey_display(p.get("NUM"), empty_placeholder="")
        num_badge = f'<span class="num-badge">{j_disp}</span>' if j_disp else ""
        safe_name = html_lib.escape(p["Giocatore"])
        player_url = f"?team={quote(str(team_name), safe='')}&player={quote(str(p['Giocatore']), safe='')}"
        player_cell = (
            f'<td class="player-name">{num_badge}'
            f'<a class="tp-player-link" href="{player_url}" target="_self">{safe_name}</a></td>'
        )

        if full_stats:
            rows_html.append(
                "<tr>"
                f"{player_cell}"
                f'<td class="pts-val">{pun}</td>'
                f"<td>{min_s}</td>"
                f'<td class="sf-check">{sf_mark}</td>'
                f"<td>{fc}</td>"
                f"<td>{fs}</td>"
                f"<td>{r2}</td>"
                f"<td>{t2}</td>"
                f'<td class="pct-val">{_fmt_pct(r2, t2)}</td>'
                f"<td>{r3}</td>"
                f"<td>{t3}</td>"
                f'<td class="pct-val">{_fmt_pct(r3, t3)}</td>'
                f"<td>{tlr}</td>"
                f"<td>{tlt}</td>"
                f'<td class="pct-val">{_fmt_pct(tlr, tlt)}</td>'
                f"<td>{ro}</td>"
                f"<td>{rd}</td>"
                f"<td>{rt}</td>"
                f"<td>{std}</td>"
                f"<td>{sts}</td>"
                f"<td>{pp}</td>"
                f"<td>{pr}</td>"
                f"<td>{eff_v}</td>"
                f'<td class="{pm_cls}">{pm_str}</td>'
                "</tr>"
            )
        else:
            rows_html.append(
                "<tr>"
                f"{player_cell}"
                f'<td class="pts-val">{pun}</td>'
                f"<td>{min_s}</td>"
                f'<td class="sf-check">{sf_mark}</td>'
                f"<td>{fc}</td>"
                f"<td>{r2}</td>"
                f"<td>{r3}</td>"
                f"<td>{tlr}</td>"
                f"<td>{tlt}</td>"
                f'<td class="pct-val">{_fmt_pct(tlr, tlt)}</td>'
                "</tr>"
            )

    if full_stats:
        total_row_html = (
            '<tr class="total-row">'
            '<td class="player-name">Totale</td>'
            f'<td class="pts-val">{tot_pun}</td>'
            f"<td>{tot_min}</td>"
            "<td></td>"
            f"<td>{tot_fc}</td>"
            f"<td>{tot_fs}</td>"
            f"<td>{tot_2r}</td>"
            f"<td>{tot_2t}</td>"
            f'<td class="pct-val">{_fmt_pct(tot_2r, tot_2t)}</td>'
            f"<td>{tot_3r}</td>"
            f"<td>{tot_3t}</td>"
            f'<td class="pct-val">{_fmt_pct(tot_3r, tot_3t)}</td>'
            f"<td>{tot_tlr}</td>"
            f"<td>{tot_tlt}</td>"
            f'<td class="pct-val">{_fmt_pct(tot_tlr, tot_tlt)}</td>'
            f"<td>{tot_ro}</td>"
            f"<td>{tot_rd}</td>"
            f"<td>{tot_ro + tot_rd}</td>"
            f"<td>{tot_std}</td>"
            f"<td>{tot_sts}</td>"
            f"<td>{tot_pp}</td>"
            f"<td>{tot_pr}</td>"
            f"<td>{tot_eff}</td>"
            "<td>—</td>"
            "</tr>"
        )
    else:
        total_row_html = (
            '<tr class="total-row">'
            '<td class="player-name">Totale</td>'
            f'<td class="pts-val">{tot_pun}</td>'
            f"<td>{tot_min}</td>"
            "<td></td>"
            f"<td>{tot_fc}</td>"
            f"<td>{tot_2r}</td>"
            f"<td>{tot_3r}</td>"
            f"<td>{tot_tlr}</td>"
            f"<td>{tot_tlt}</td>"
            f'<td class="pct-val">{_fmt_pct(tot_tlr, tot_tlt)}</td>'
            "</tr>"
        )

    body_content = "".join(rows_html) + total_row_html if rows_html else (
        f'<tr><td colspan="{"24" if full_stats else "10"}" style="padding:16px;color:#64748b;font-weight:700;">'
        "Nessun dato individuale inserito per questa squadra.</td></tr>"
    )

    box_html = (
        '<div class="lba-box-card">'
        '<div class="lba-team-banner">'
        f'<div class="lba-banner-left">{logo_tag}'
        f'<div><div class="lba-team-title">{team_name}</div>'
        f'<div class="lba-team-coach">Allenatore: {allenatore_txt}</div></div></div>'
        f'<span class="lba-tag-pill">{badge_txt}</span>'
        "</div>"
        '<div class="lba-table-wrap">'
        f'<table class="{table_cls}">'
        f"<thead>{header_html}</thead>"
        f"<tbody>{body_content}</tbody>"
        "</table>"
        "</div>"
        "</div>"
    )
    st.markdown(box_html, unsafe_allow_html=True)


def _select_starting_five(players: list[dict]) -> list[dict]:
    norm = _normalize_player_rows(players)
    if not norm:
        return []
    starters = [p for p in norm if p.get("SF")]
    if len(starters) >= 5:
        return starters[:5]
    chosen_names = {p["Giocatore"] for p in starters}
    remaining = sorted(
        [p for p in norm if p["Giocatore"] not in chosen_names],
        key=lambda x: (-_parse_minutes_to_int(x.get("MIN", "0")), -int(x.get("PUN", 0))),
    )
    return (starters + remaining)[:5]


def _jersey_card_html(player: dict, palette: dict[str, str], slot_idx: int = 0) -> str:
    raw_name = str(player.get("Giocatore", "")).strip()
    surname = _extract_surname(raw_name) or raw_name[:12]
    num_str = _normalize_jersey_str(player.get("NUM"), raw_name)
    if num_str == "":
        num_str = str(slot_idx + 1)

    fill_col = palette["primary"]
    trim_col = palette["secondary"]
    txt_col = palette["text"]
    if trim_col.lower() == fill_col.lower():
        trim_col = "#fbbf24" if fill_col.lower() != "#fbbf24" else "#0f172a"

    svg_jersey = (
        '<svg viewBox="0 0 64 68" width="44" height="46" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M18 4 L25 4 Q32 13 39 4 L46 4 L54 19 L49 23 L48 63 L16 63 L15 23 L10 19 Z" '
        f'fill="{fill_col}" stroke="{trim_col}" stroke-width="2.6" stroke-linejoin="round"/>'
        f'<path d="M25 4 Q32 13 39 4" fill="none" stroke="{trim_col}" stroke-width="2.4"/>'
        f'<rect x="17" y="57" width="30" height="3.2" fill="{trim_col}" opacity="0.9"/>'
        f'<text x="32" y="42" text-anchor="middle" fill="{txt_col}" '
        'font-family="system-ui, -apple-system, sans-serif" font-weight="900" font-size="18.5">'
        f'{num_str}</text>'
        '</svg>'
    )
    return (
        f'<div class="jersey-card" title="{raw_name} (#{num_str})">'
        f'<div class="jersey-svg-wrap">{svg_jersey}</div>'
        f'<div class="jersey-name">{surname}</div>'
        '</div>'
    )


def _render_roster_column_html(
    team_name: str,
    players: list[dict],
    starters: list[dict],
    logo_html_map: dict[str, str],
) -> str:
    norm = _normalize_player_rows(players)
    starter_names = {p["Giocatore"] for p in starters}
    bench = [p for p in norm if p["Giocatore"] not in starter_names]

    logo_src = logo_html_map.get(f"raw_src::{team_name}", "")
    logo_img = f'<img src="{logo_src}" alt="" />' if logo_src else "<span>🏀</span>"

    def _line(p: dict, is_starter: bool) -> str:
        raw_name = str(p.get("Giocatore", "")).strip()
        num_str = _normalize_jersey_str(p.get("NUM"), raw_name)
        num_lbl = f"#{num_str}" if num_str != "" else "•"
        cls = "roster-player-line starter" if is_starter else "roster-player-line"
        return (
            f'<div class="{cls}">'
            f'<span class="roster-num-pill">{num_lbl}</span>'
            f'<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{raw_name}</span>'
            '</div>'
        )

    starters_html = "".join(_line(p, True) for p in starters) if starters else (
        '<div style="color:#64748b;font-size:11.5px;font-weight:700;">Nessun titolare indicato</div>'
    )
    bench_html = "".join(_line(p, False) for p in bench) if bench else (
        '<div style="color:#64748b;font-size:11.5px;font-weight:700;">—</div>'
    )

    return (
        '<div class="roster-side-card">'
        f'<div class="roster-side-head">{logo_img}<span>{team_name}</span></div>'
        '<div class="roster-group-lbl">Quintetto Base</div>'
        f'{starters_html}'
        '<hr class="roster-divider" />'
        '<div class="roster-group-lbl" style="color:#94a3b8;">Panchina</div>'
        f'{bench_html}'
        '</div>'
    )


def render_starting_fives_court(
    home_team: str,
    away_team: str,
    home_players: list[dict],
    away_players: list[dict],
    logo_html_map: dict[str, str],
) -> None:
    st.markdown('<div class="md-sec-card">', unsafe_allow_html=True)
    st.markdown(
        '<div class="md-sec-title"><span>🏀 Formazioni e Quintetti Base</span>'
        '<span style="font-size:11px;color:#94a3b8;font-weight:700;">Colori sociali ufficiali</span></div>',
        unsafe_allow_html=True,
    )

    home_five = _select_starting_five(home_players)
    away_five = _select_starting_five(away_players)

    if not home_five and not away_five:
        st.info("Inserisci i giocatori nei tabellini per visualizzare le formazioni e i quintetti sul parquet.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    home_pal = _get_team_palette(home_team)
    away_pal = _get_team_palette(away_team)

    def _half_court_col(five: list[dict], pal: dict[str, str]) -> str:
        if not five:
            return (
                '<div class="half-court-col" style="justify-content:center;">'
                '<div style="background:rgba(15,23,42,0.85);padding:6px 10px;border-radius:8px;'
                'color:#94a3b8;font-size:11px;font-weight:700;">Quintetto N.D.</div></div>'
            )
        cards = [_jersey_card_html(p, pal, idx) for idx, p in enumerate(five)]
        top_c = "".join(cards[0:2])
        mid_c = cards[2] if len(cards) >= 3 else ""
        bot_c = "".join(cards[3:5]) if len(cards) >= 4 else ""
        return (
            '<div class="half-court-col">'
            f'<div class="half-row-top">{top_c}</div>'
            f'<div class="half-row-mid">{mid_c}</div>'
            f'<div class="half-row-bot">{bot_c}</div>'
            '</div>'
        )

    court_svg = (
        '<svg class="court-svg-bg" viewBox="0 0 840 450" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="6" y="6" width="828" height="438" rx="14" fill="none" stroke="rgba(255,255,255,0.28)" stroke-width="2.5"/>'
        '<line x1="420" y1="6" x2="420" y2="444" stroke="rgba(255,255,255,0.28)" stroke-width="2.5"/>'
        '<circle cx="420" cy="225" r="54" fill="none" stroke="rgba(255,255,255,0.28)" stroke-width="2.5"/>'
        '<circle cx="420" cy="225" r="5" fill="rgba(251,191,36,0.55)"/>'
        '<rect x="6" y="152" width="168" height="146" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.25)" stroke-width="2.2"/>'
        '<circle cx="174" cy="225" r="52" fill="none" stroke="rgba(255,255,255,0.24)" stroke-width="2.2"/>'
        '<path d="M 6 38 L 90 38 A 196 196 0 0 1 90 412 L 6 412" fill="none" stroke="rgba(255,255,255,0.25)" stroke-width="2.2"/>'
        '<circle cx="46" cy="225" r="10" fill="none" stroke="rgba(251,191,36,0.65)" stroke-width="2.2"/>'
        '<rect x="666" y="152" width="168" height="146" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.25)" stroke-width="2.2"/>'
        '<circle cx="666" cy="225" r="52" fill="none" stroke="rgba(255,255,255,0.24)" stroke-width="2.2"/>'
        '<path d="M 834 38 L 750 38 A 196 196 0 0 0 750 412 L 834 412" fill="none" stroke="rgba(255,255,255,0.25)" stroke-width="2.2"/>'
        '<circle cx="794" cy="225" r="10" fill="none" stroke="rgba(251,191,36,0.65)" stroke-width="2.2"/>'
        '</svg>'
    )

    home_roster_col = _render_roster_column_html(home_team, home_players, home_five, logo_html_map)
    away_roster_col = _render_roster_column_html(away_team, away_players, away_five, logo_html_map)

    html_court = (
        '<div class="formation-3col">'
        f'{home_roster_col}'
        '<div class="court-compact-wrap">'
        '<div class="court-stage">'
        f'{court_svg}'
        '<div class="court-players-layer">'
        f'{_half_court_col(home_five, home_pal)}'
        f'{_half_court_col(away_five, away_pal)}'
        '</div>'
        '</div>'
        '</div>'
        f'{away_roster_col}'
        '</div>'
    )
    st.markdown(html_court, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)


def render_team_recent_history_columns(
    home_team: str,
    away_team: str,
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
) -> None:
    st.markdown('<div class="md-sec-card">', unsafe_allow_html=True)
    st.markdown(
        '<div class="md-sec-title"><span>📊 Stato di Forma — Ultime Gare Giocate</span>'
        '<span style="font-size:11px;color:#94a3b8;font-weight:700;">Clicca su una gara per aprire il dettaglio</span></div>',
        unsafe_allow_html=True,
    )

    def _team_col_html(team_name: str) -> str:
        logo_src = logo_html_map.get(f"raw_src::{team_name}", "")
        logo_img = f'<img src="{logo_src}" alt="" />' if logo_src else "<span>🏀</span>"
        played = games_df[
            ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
            & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
        ].sort_values(by=["Giornata", "ID_Partita"], ascending=False)

        if played.empty:
            items_html = '<div style="color:#64748b;font-size:12px;font-weight:700;">Nessuna gara disputata finora.</div>'
        else:
            lines = []
            for g in played.head(5).itertuples(index=False):
                gid_enc = quote(str(g.ID_Partita), safe="")
                is_home = str(g.Casa) == team_name
                opp = str(g.Trasferta) if is_home else str(g.Casa)
                my_pts = int(g.Punti_Casa) if is_home else int(g.Punti_Trasferta)
                opp_pts = int(g.Punti_Trasferta) if is_home else int(g.Punti_Casa)
                won = my_pts > opp_pts
                badge = '<span class="hist-badge-w">VINTA</span>' if won else '<span class="hist-badge-l">PERSA</span>'
                where_tag = "CASA" if is_home else "TRASF"
                lines.append(
                    f'<a href="?match={gid_enc}" target="_self" style="text-decoration:none;color:inherit;">'
                    '<div class="hist-item">'
                    f'{badge}'
                    f'<div style="color:#e2e8f0;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">'
                    f'<span style="color:#94a3b8;font-size:10.5px;">G{int(g.Giornata)} ({where_tag})</span> • vs {opp}</div>'
                    f'<div class="hist-score">{my_pts} - {opp_pts}</div>'
                    '</div>'
                    '</a>'
                )
            items_html = "".join(lines)

        return (
            '<div class="hist-col">'
            f'<div class="hist-col-head">{logo_img}<span>{team_name}</span></div>'
            f'{items_html}'
            '</div>'
        )

    st.markdown(
        f'<div class="hist-grid">{_team_col_html(home_team)}{_team_col_html(away_team)}</div>',
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)


def render_match_detail_page(
    match_id: str,
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
) -> None:
    st.markdown(MATCH_DETAIL_CSS, unsafe_allow_html=True)
    rows = games_df[games_df["ID_Partita"] == match_id]
    if rows.empty:
        st.error("Partita non trovata.")
        if st.button("← Torna alla panoramica"):
            st.query_params.clear()
            st.rerun()
        return

    g = rows.iloc[0]
    girone = str(g["Girone"])
    giornata = int(g["Giornata"])
    data_str = str(g["Data"])
    home_team = str(g["Casa"])
    away_team = str(g["Trasferta"])
    p_home = int(g["Punti_Casa"])
    p_away = int(g["Punti_Trasferta"])
    stato = str(g["Stato"])
    is_played = stato.strip().lower() == "giocata"

    if st.button("← Torna a Classifica e Calendario", key="back_from_match"):
        st.query_params.clear()
        st.rerun()

    detail = _get_match_detail(match_id)
    qh = detail["quarters_home"]
    qa = detail["quarters_away"]
    ot_h = detail["ot_home"]
    ot_a = detail["ot_away"]

    home_logo = logo_html_map.get(
        f"hero::{home_team}",
        '<div class="md-logo-box"><span style="font-size:32px;">🏀</span></div>',
    )
    away_logo = logo_html_map.get(
        f"hero::{away_team}",
        '<div class="md-logo-box"><span style="font-size:32px;">🏀</span></div>',
    )

    score_disp = f"{p_home} - {p_away}" if is_played else "VS"
    status_disp = "FINALE" if is_played else "IN PROGRAMMA"
    home_enc = quote(home_team, safe="")
    away_enc = quote(away_team, safe="")

    h_pal = _get_team_palette(home_team)
    a_pal = _get_team_palette(away_team)
    hero_gradient = (
        f"background: linear-gradient(115deg, {_rgba(h_pal['rich_main'], 0.42)} 0%, "
        f"#0c1e38 48%, {_rgba(a_pal['rich_main'], 0.42)} 100%);"
    )

    hero_html = (
        f'<div class="md-hero" style="{hero_gradient}">'
        f'<div style="text-align:center;font-size:12px;font-weight:800;color:#fbbf24;margin-bottom:12px;text-transform:uppercase;letter-spacing:0.6px;">'
        f'{girone} • {giornata}ª Giornata</div>'
        '<div class="md-grid">'
        '<div class="md-team-block">'
        f'<a href="?team={home_enc}" target="_self" style="text-decoration:none;">{home_logo}</a>'
        f'<a class="team-link" href="?team={home_enc}" target="_self" style="display:block;max-width:100%;"><div class="md-team-name">{home_team}</div></a>'
        '</div>'
        '<div class="md-center">'
        f'<div class="md-date">{data_str}</div>'
        f'<div class="md-score">{score_disp}</div>'
        f'<div class="md-status">{status_disp}</div>'
        '</div>'
        '<div class="md-team-block">'
        f'<a href="?team={away_enc}" target="_self" style="text-decoration:none;">{away_logo}</a>'
        f'<a class="team-link" href="?team={away_enc}" target="_self" style="display:block;max-width:100%;"><div class="md-team-name">{away_team}</div></a>'
        '</div>'
        '</div>'
        '</div>'
    )
    st.markdown(hero_html, unsafe_allow_html=True)

    # 1) Parziali per quarto
    has_ot = (ot_h > 0 or ot_a > 0)
    ot_th = "<th>OT</th>" if has_ot else ""
    ot_td_h = f"<td>{ot_h}</td>" if has_ot else ""
    ot_td_a = f"<td>{ot_a}</td>" if has_ot else ""
    q_disp_h = [str(x) if is_played else "-" for x in qh]
    q_disp_a = [str(x) if is_played else "-" for x in qa]
    tot_disp_h = str(p_home) if is_played else "-"
    tot_disp_a = str(p_away) if is_played else "-"

    res_table_html = (
        '<div class="md-sec-card">'
        '<div class="md-sec-title"><span>Risultati per Quarto</span>'
        '<span style="font-size:11px;color:#94a3b8;font-weight:700;">Parziali ufficiali</span></div>'
        '<table class="md-res-table">'
        f'<thead><tr><th class="team-col">SQUADRA</th><th>1Q</th><th>2Q</th><th>3Q</th><th>4Q</th>{ot_th}<th>TOT</th></tr></thead>'
        '<tbody>'
        f'<tr><td class="team-col">{home_team}</td><td>{q_disp_h[0]}</td><td>{q_disp_h[1]}</td><td>{q_disp_h[2]}</td><td>{q_disp_h[3]}</td>{ot_td_h}<td class="tot-col">{tot_disp_h}</td></tr>'
        f'<tr><td class="team-col">{away_team}</td><td>{q_disp_a[0]}</td><td>{q_disp_a[1]}</td><td>{q_disp_a[2]}</td><td>{q_disp_a[3]}</td>{ot_td_a}<td class="tot-col">{tot_disp_a}</td></tr>'
        '</tbody></table></div>'
    )
    st.markdown(res_table_html, unsafe_allow_html=True)

    # 2) Tabellini Giocatori + Pulsante Inserisci / Modifica Tabellini
    has_full_cols = any(
        any(
            int(p.get(k, 0)) > 0
            for k in ("F_S", "2PT_T", "3PT_T", "RIM_O", "RIM_D", "ST_D", "ST_S", "PAL_P", "PAL_R", "EFF")
        )
        or int(p.get("PM", 0)) != 0
        for p in (detail["home_players"] + detail["away_players"])
    )

    head_col, edit_btn_col, view_col = st.columns([2.2, 1.3, 1.3])
    with head_col:
        st.markdown("### 📋 Tabellini Giocatori")
    with edit_btn_col:
        is_staff = bool(st.session_state.get("staff_authenticated", False))
        edit_panel_key = f"show_box_editor_{match_id}"
        if edit_panel_key not in st.session_state:
            st.session_state[edit_panel_key] = False
        btn_lbl = "🔒 Sblocca Modifica Tabellini" if not is_staff else (
            "✖ Chiudi Modifica Tabellini" if st.session_state[edit_panel_key] else "✏️ Inserisci / Modifica Tabellini"
        )
        if st.button(btn_lbl, key=f"toggle_edit_{match_id}", use_container_width=True):
            if not is_staff:
                st.session_state[f"show_unlock_{match_id}"] = True
            else:
                st.session_state[edit_panel_key] = not st.session_state[edit_panel_key]
                st.rerun()
    with view_col:
        view_mode = st.selectbox(
            "Vista tabellino",
            ["Auto (adatta ai dati)", "Statistiche complete", "Tabellino essenziale"],
            index=0,
            key=f"box_view_mode_{match_id}",
            label_visibility="collapsed",
        )

    sort_col1, sort_col2 = st.columns([2.4, 1.2])
    with sort_col1:
        sort_stat_choice = st.selectbox(
            "Ordina tabellino per",
            [
                "Ordine originale",
                "Numero maglia (NUM)",
                "Giocatore (A-Z)",
                "Punti (PUN)",
                "Minuti (MIN)",
                "Falli commessi (F_C)",
                "Falli subiti (F_S)",
                "Tiri da 2 segnati (2PT R)",
                "Tiri da 2 tentati (2PT T)",
                "Tiri da 2 % (2PT %)",
                "Tiri da 3 segnati (3PT R)",
                "Tiri da 3 tentati (3PT T)",
                "Tiri da 3 % (3PT %)",
                "Tiri liberi segnati (TL R)",
                "Tiri liberi tentati (TL T)",
                "Tiri liberi % (TL %)",
                "Rimbalzi offensivi (RIM O)",
                "Rimbalzi difensivi (RIM D)",
                "Rimbalzi totali (RIM TOT)",
                "Stoppate date (ST D)",
                "Stoppate subite (ST S)",
                "Palle perse (PAL P)",
                "Palle recuperate (PAL R)",
                "Efficienza (EFF)",
                "Plus/Minus (+/-)",
            ],
            index=0,
            key=f"box_sort_stat_{match_id}",
        )
    with sort_col2:
        sort_dir_choice = st.selectbox(
            "Direzione",
            ["Decrescente (dal più alto)", "Crescente (dal più basso)"],
            index=0,
            key=f"box_sort_dir_{match_id}",
        )
    sort_desc_flag = sort_dir_choice.startswith("Decrescente")

    if st.session_state.get(f"show_unlock_{match_id}", False) and not st.session_state.get("staff_authenticated", False):
        with st.container(border=True):
            st.markdown("#### 🔐 Accesso Area Staff per modificare i tabellini")
            pwd_in = st.text_input("Inserisci password Staff", type="password", key=f"pwd_inline_{match_id}")
            c_ok, c_canc = st.columns([1, 1])
            with c_ok:
                if st.button("Sblocca ora", key=f"btn_unlock_{match_id}", type="primary"):
                    if pwd_in == STAFF_PASSWORD:
                        st.session_state["staff_authenticated"] = True
                        st.session_state[f"show_unlock_{match_id}"] = False
                        st.session_state[f"show_box_editor_{match_id}"] = True
                        st.rerun()
                    else:
                        st.error("Password errata.")
            with c_canc:
                if st.button("Annulla", key=f"btn_cancel_unlock_{match_id}"):
                    st.session_state[f"show_unlock_{match_id}"] = False
                    st.rerun()

    if view_mode == "Statistiche complete":
        show_full = True
    elif view_mode == "Tabellino essenziale":
        show_full = False
    else:
        show_full = has_full_cols

    # Pannello rapido modifica tabellino direttamente sotto l'intestazione Tabellini
    if st.session_state.get("staff_authenticated", False) and st.session_state.get(f"show_box_editor_{match_id}", False):
        with st.container(border=True):
            st.markdown("#### ✏️ Editor Tabellino e Risultato Partita")
            st.caption("Usa i selettori rapidi per caricare i giocatori già presenti nel roster storico oppure aggiungi nuovi giocatori manualmente. I numeri 0 e 00 sono gestiti come distinti.")

            work_h_key = f"work_hp_{match_id}"
            work_a_key = f"work_ap_{match_id}"
            if work_h_key not in st.session_state:
                st.session_state[work_h_key] = _normalize_player_rows(detail["home_players"])
            if work_a_key not in st.session_state:
                st.session_state[work_a_key] = _normalize_player_rows(detail["away_players"])

            home_known = _get_team_known_roster(home_team, games_df)
            away_known = _get_team_known_roster(away_team, games_df)

            qr_col1, qr_col2 = st.columns(2)
            with qr_col1:
                st.markdown(f"**⚡ Inserimento rapido da Roster — {home_team}**")
                if home_known:
                    existing_h_names = {p["Giocatore"].strip().lower() for p in st.session_state[work_h_key]}
                    avail_h = [p for p in home_known if p["Giocatore"].strip().lower() not in existing_h_names]
                    opt_map_h = {
                        f"{_format_jersey_display(p['NUM'], '#—')} • {p['Giocatore']}": p
                        for p in avail_h
                    }
                    sel_h_labels = st.multiselect(
                        f"Seleziona giocatori già registrati ({home_team})",
                        options=list(opt_map_h.keys()),
                        key=f"ms_roster_h_{match_id}",
                        placeholder="Scegli uno o più giocatori dal roster...",
                    )
                    btn_h1, btn_h2 = st.columns(2)
                    with btn_h1:
                        if st.button("➕ Aggiungi selezionati", key=f"add_sel_h_{match_id}", use_container_width=True):
                            if sel_h_labels:
                                cur_list = list(st.session_state[work_h_key])
                                for lbl in sel_h_labels:
                                    item_p = opt_map_h[lbl]
                                    cur_list.append(_p_row(item_p["Giocatore"], numero=item_p["NUM"]))
                                st.session_state[work_h_key] = cur_list
                                st.session_state[f"ms_roster_h_{match_id}"] = []
                                st.rerun()
                    with btn_h2:
                        if st.button("📋 Carica tutto il roster", key=f"add_all_h_{match_id}", use_container_width=True):
                            if avail_h:
                                cur_list = list(st.session_state[work_h_key])
                                for item_p in avail_h:
                                    cur_list.append(_p_row(item_p["Giocatore"], numero=item_p["NUM"]))
                                st.session_state[work_h_key] = cur_list
                                st.rerun()
                else:
                    st.caption("Nessun giocatore storico trovato per questa squadra: inseriscili nella tabella qui sotto.")

            with qr_col2:
                st.markdown(f"**⚡ Inserimento rapido da Roster — {away_team}**")
                if away_known:
                    existing_a_names = {p["Giocatore"].strip().lower() for p in st.session_state[work_a_key]}
                    avail_a = [p for p in away_known if p["Giocatore"].strip().lower() not in existing_a_names]
                    opt_map_a = {
                        f"{_format_jersey_display(p['NUM'], '#—')} • {p['Giocatore']}": p
                        for p in avail_a
                    }
                    sel_a_labels = st.multiselect(
                        f"Seleziona giocatori già registrati ({away_team})",
                        options=list(opt_map_a.keys()),
                        key=f"ms_roster_a_{match_id}",
                        placeholder="Scegli uno o più giocatori dal roster...",
                    )
                    btn_a1, btn_a2 = st.columns(2)
                    with btn_a1:
                        if st.button("➕ Aggiungi selezionati", key=f"add_sel_a_{match_id}", use_container_width=True):
                            if sel_a_labels:
                                cur_list = list(st.session_state[work_a_key])
                                for lbl in sel_a_labels:
                                    item_p = opt_map_a[lbl]
                                    cur_list.append(_p_row(item_p["Giocatore"], numero=item_p["NUM"]))
                                st.session_state[work_a_key] = cur_list
                                st.session_state[f"ms_roster_a_{match_id}"] = []
                                st.rerun()
                    with btn_a2:
                        if st.button("📋 Carica tutto il roster", key=f"add_all_a_{match_id}", use_container_width=True):
                            if avail_a:
                                cur_list = list(st.session_state[work_a_key])
                                for item_p in avail_a:
                                    cur_list.append(_p_row(item_p["Giocatore"], numero=item_p["NUM"]))
                                st.session_state[work_a_key] = cur_list
                                st.rerun()
                else:
                    st.caption("Nessun giocatore storico trovato per questa squadra: inseriscili nella tabella qui sotto.")

            editor_full = st.checkbox(
                "Abilita modifica tutte le colonne avanzate (Rimbalzi, Stoppate, Palle, Falli subiti, EFF, +/-)",
                value=has_full_cols,
                key=f"ed_full_chk_{match_id}",
            )
            col_cfg = {
                "NUM": st.column_config.TextColumn(
                    "NUM",
                    width="small",
                    help="Numero maglia ('0', '00' o 1-99)",
                ),
                "Giocatore": st.column_config.TextColumn("Giocatore", width="medium"),
                "PUN": st.column_config.NumberColumn("PUN", min_value=0, max_value=150, step=1, width="small"),
                "MIN": st.column_config.TextColumn("MIN", width="small"),
                "SF": st.column_config.CheckboxColumn("SF", width="small"),
                "F_C": st.column_config.NumberColumn("F_C", min_value=0, max_value=5, step=1, width="small"),
                "F_S": st.column_config.NumberColumn("F_S", min_value=0, max_value=30, step=1, width="small"),
                "2PT_R": st.column_config.NumberColumn("2PT R", min_value=0, max_value=60, step=1, width="small"),
                "2PT_T": st.column_config.NumberColumn("2PT T", min_value=0, max_value=60, step=1, width="small"),
                "3PT_R": st.column_config.NumberColumn("3PT R", min_value=0, max_value=40, step=1, width="small"),
                "3PT_T": st.column_config.NumberColumn("3PT T", min_value=0, max_value=40, step=1, width="small"),
                "TL_R": st.column_config.NumberColumn("TL R", min_value=0, max_value=40, step=1, width="small"),
                "TL_T": st.column_config.NumberColumn("TL T", min_value=0, max_value=40, step=1, width="small"),
                "EFF": st.column_config.NumberColumn("EFF", min_value=-100, max_value=150, step=1, width="small"),
                "PM": st.column_config.NumberColumn("+/-", min_value=-100, max_value=100, step=1, width="small"),
            }

            with st.form(key=f"form_match_detail_{match_id}"):
                r1, r2, r3, r4 = st.columns([1.4, 1, 1, 1])
                with r1:
                    new_data = st.text_input("Data e Ora", value=data_str)
                with r2:
                    stato_opts = ["Da giocare", "Giocata"]
                    new_stato = st.selectbox("Stato", stato_opts, index=stato_opts.index(stato) if stato in stato_opts else 0)
                with r3:
                    new_ph = st.number_input(f"Finale {home_team}", min_value=0, max_value=250, value=p_home, step=1)
                with r4:
                    new_pa = st.number_input(f"Finale {away_team}", min_value=0, max_value=250, value=p_away, step=1)

                c1, c2 = st.columns(2)
                with c1:
                    new_coach_h = st.text_input(f"Allenatore {home_team}", value=detail["coach_home"])
                with c2:
                    new_coach_a = st.text_input(f"Allenatore {away_team}", value=detail["coach_away"])

                st.markdown("**Parziali per Quarto (Casa / Trasferta)**")
                q_cols = st.columns(5)
                new_qh = []
                new_qa = []
                for idx_q in range(4):
                    with q_cols[idx_q]:
                        new_qh.append(st.number_input(f"Q{idx_q+1} Casa", min_value=0, max_value=100, value=int(qh[idx_q]), step=1))
                        new_qa.append(st.number_input(f"Q{idx_q+1} Osp.", min_value=0, max_value=100, value=int(qa[idx_q]), step=1))
                with q_cols[4]:
                    new_ot_h = st.number_input("OT Casa", min_value=0, max_value=100, value=ot_h, step=1)
                    new_ot_a = st.number_input("OT Osp.", min_value=0, max_value=100, value=ot_a, step=1)

                st.markdown(f"**Tabellino {home_team}** (puoi anche aggiungere nuove righe manualmente in basso)")
                df_h_in = _players_to_editor_df(st.session_state[work_h_key], full_stats=editor_full)
                ed_h = st.data_editor(
                    df_h_in,
                    num_rows="dynamic",
                    use_container_width=True,
                    hide_index=True,
                    column_config=col_cfg,
                    key=f"ed_hp_{match_id}_{len(st.session_state[work_h_key])}",
                )

                st.markdown(f"**Tabellino {away_team}** (puoi anche aggiungere nuove righe manualmente in basso)")
                df_a_in = _players_to_editor_df(st.session_state[work_a_key], full_stats=editor_full)
                ed_a = st.data_editor(
                    df_a_in,
                    num_rows="dynamic",
                    use_container_width=True,
                    hide_index=True,
                    column_config=col_cfg,
                    key=f"ed_ap_{match_id}_{len(st.session_state[work_a_key])}",
                )

                submitted_det = st.form_submit_button("💾 Salva Tabellini e Risultato", type="primary")
                if submitted_det:
                    parsed_hp = _editor_df_to_players(ed_h, st.session_state[work_h_key])
                    parsed_ap = _editor_df_to_players(ed_a, st.session_state[work_a_key])

                    final_ph = int(new_ph)
                    final_pa = int(new_pa)
                    if sum(new_qh) + int(new_ot_h) > 0 and final_ph == 0:
                        final_ph = sum(new_qh) + int(new_ot_h)
                    if sum(new_qa) + int(new_ot_a) > 0 and final_pa == 0:
                        final_pa = sum(new_qa) + int(new_ot_a)
                    if parsed_hp and final_ph == 0:
                        final_ph = sum(int(x.get("PUN", 0)) for x in parsed_hp)
                    if parsed_ap and final_pa == 0:
                        final_pa = sum(int(x.get("PUN", 0)) for x in parsed_ap)

                    new_det_payload = {
                        "coach_home": str(new_coach_h).strip(),
                        "coach_away": str(new_coach_a).strip(),
                        "quarters_home": [int(x) for x in new_qh],
                        "quarters_away": [int(x) for x in new_qa],
                        "ot_home": int(new_ot_h),
                        "ot_away": int(new_ot_a),
                        "home_players": parsed_hp,
                        "away_players": parsed_ap,
                    }

                    ok_ov, msg_ov, updated_ov = save_game_override_persistent(
                        match_id,
                        {
                            "Data": str(new_data).strip(),
                            "Stato": str(new_stato),
                            "Punti_Casa": final_ph,
                            "Punti_Trasferta": final_pa,
                        },
                    )
                    st.session_state["game_overrides"] = updated_ov
                    ok_det, msg_det, updated_store = save_match_detail_persistent(match_id, new_det_payload)
                    st.session_state["match_details_store"] = updated_store
                    st.session_state[work_h_key] = parsed_hp
                    st.session_state[work_a_key] = parsed_ap

                    if ok_ov and ok_det:
                        st.success("Tabellini, parziali e risultato salvati permanentemente!")
                    else:
                        st.warning(f"{msg_ov} | {msg_det}")
                    st.rerun()

    render_lba_boxscore(
        home_team,
        detail["coach_home"],
        detail["home_players"],
        logo_html_map,
        full_stats=show_full,
        sort_stat=sort_stat_choice,
        sort_desc=sort_desc_flag,
    )
    render_lba_boxscore(
        away_team,
        detail["coach_away"],
        detail["away_players"],
        logo_html_map,
        full_stats=show_full,
        sort_stat=sort_stat_choice,
        sort_desc=sort_desc_flag,
    )

    # 3) Formazioni e Quintetti Base sul campo
    render_starting_fives_court(
        home_team=home_team,
        away_team=away_team,
        home_players=detail["home_players"],
        away_players=detail["away_players"],
        logo_html_map=logo_html_map,
    )

    # 4) Stato di forma / ultime partite
    render_team_recent_history_columns(
        home_team=home_team,
        away_team=away_team,
        games_df=games_df,
        logo_html_map=logo_html_map,
    )


def compute_team_player_season_stats(team_name: str, games_df: pd.DataFrame) -> list[dict]:
    """Aggrega tutte le statistiche stagionali dei giocatori (solo dati realmente inseribili e derivati)."""
    team_games = games_df[
        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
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
            key = raw_name.lower()
            is_dnp = "(n.e.)" in key
            sec = _parse_minutes_to_seconds(p.get("MIN", "0"))
            pts = int(p.get("PUN", 0))
            sf = bool(p.get("SF", False))
            fc = int(p.get("F_C", 0))
            r2 = int(p.get("2PT_R", 0))
            r3 = int(p.get("3PT_R", 0))
            tlr = int(p.get("TL_R", 0))
            tlt = int(p.get("TL_T", 0))
            played_this_game = (not is_dnp) and (
                sec > 0 or pts > 0 or sf or fc > 0 or r2 > 0 or r3 > 0 or tlt > 0
            )
            num_extracted = _normalize_jersey_str(p.get("NUM"), raw_name)

            if key not in agg:
                agg[key] = {
                    "Giocatore": raw_name,
                    "NUM": num_extracted,
                    "G": 0,
                    "SF": 0,
                    "SEC": 0,
                    "PUN": 0,
                    "F_C": 0,
                    "2PT_R": 0,
                    "3PT_R": 0,
                    "TL_R": 0,
                    "TL_T": 0,
                }
            else:
                if num_extracted != "":
                    agg[key]["NUM"] = num_extracted

            if played_this_game:
                agg[key]["G"] += 1
            if sf:
                agg[key]["SF"] += 1
            agg[key]["SEC"] += sec
            agg[key]["PUN"] += pts
            agg[key]["F_C"] += fc
            agg[key]["2PT_R"] += r2
            agg[key]["3PT_R"] += r3
            agg[key]["TL_R"] += tlr
            agg[key]["TL_T"] += tlt

    result: list[dict] = []
    for item in agg.values():
        gp = item["G"]
        tot_min_int = int(round(item["SEC"] / 60.0))
        mpg = round((item["SEC"] / 60.0) / gp, 1) if gp > 0 else 0.0
        ppg = round(item["PUN"] / gp, 1) if gp > 0 else 0.0
        fpg = round(item["F_C"] / gp, 1) if gp > 0 else 0.0
        tl_pct_num = round((item["TL_R"] / item["TL_T"]) * 100.0, 1) if item["TL_T"] > 0 else -1.0
        result.append(
            {
                **item,
                "MIN_TOT": tot_min_int,
                "MPG": mpg,
                "PPG": ppg,
                "FPG": fpg,
                "TL_PCT": _fmt_pct(item["TL_R"], item["TL_T"]),
                "TL_PCT_NUM": tl_pct_num,
            }
        )

    return sorted(
        result,
        key=lambda x: (-x["PUN"], -x["PPG"], _jersey_sort_key(x.get("NUM")), x["Giocatore"]),
    )


def compute_girone_scorers(girone: str, games_df: pd.DataFrame) -> list[dict]:
    """Calcola la classifica marcatori completa di un girone aggregando tutti i giocatori delle squadre del girone."""
    teams = [item["squadra"] for item in GIRONI_TEAMS.get(girone, [])]
    all_scorers: list[dict] = []
    for sq in teams:
        p_stats = compute_team_player_season_stats(sq, games_df)
        for p in p_stats:
            if p["G"] > 0 or p["PUN"] > 0:
                all_scorers.append({**p, "Squadra": sq, "Girone": girone})
    return sorted(
        all_scorers,
        key=lambda x: (-x["PUN"], -x["PPG"], -x["G"], x["Giocatore"].lower()),
    )


def render_girone_scorers_leaderboard(
    girone: str,
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
) -> None:
    st.markdown(STANDINGS_CSS, unsafe_allow_html=True)
    st.subheader(f"🏅 Classifica Marcatori — {girone}")
    st.caption("Clicca sul nome del giocatore per aprire la sua scheda stagionale oppure sulla squadra per aprire il roster.")

    scorers = compute_girone_scorers(girone, games_df)
    if not scorers:
        st.info(f"Nessun tabellino individuale ancora inserito per le partite del {girone}.")
        return

    teams_with_data = sorted({s["Squadra"] for s in scorers})
    f1, f2, f3 = st.columns([1.8, 1.5, 1.0])
    with f1:
        sort_choice = st.selectbox(
            "Ordina classifica marcatori per",
            [
                "Punti Totali (PUN)",
                "Media Punti (PPG)",
                "Tiri da 3 Segnati (3PT R)",
                "Tiri da 2 Segnati (2PT R)",
                "Tiri Liberi Segnati (TL R)",
                "Tiri Liberi % (TL %)",
                "Partite Giocate (G)",
                "Giocatore (A-Z)",
            ],
            index=0,
            key=f"scorers_sort_{girone}",
        )
    with f2:
        team_filter = st.selectbox(
            "Filtra per squadra",
            options=["Tutte le squadre"] + teams_with_data,
            index=0,
            key=f"scorers_team_filter_{girone}",
        )
    with f3:
        min_pts_filter = st.number_input(
            "Punti minimi",
            min_value=0,
            max_value=500,
            value=1,
            step=1,
            key=f"scorers_min_pts_{girone}",
        )

    filtered = [
        s for s in scorers
        if s["PUN"] >= int(min_pts_filter)
        and (team_filter == "Tutte le squadre" or s["Squadra"] == team_filter)
    ]

    if sort_choice == "Media Punti (PPG)":
        filtered = sorted(filtered, key=lambda x: (-x["PPG"], -x["PUN"], x["Giocatore"].lower()))
    elif sort_choice == "Tiri da 3 Segnati (3PT R)":
        filtered = sorted(filtered, key=lambda x: (-x["3PT_R"], -x["PUN"], x["Giocatore"].lower()))
    elif sort_choice == "Tiri da 2 Segnati (2PT R)":
        filtered = sorted(filtered, key=lambda x: (-x["2PT_R"], -x["PUN"], x["Giocatore"].lower()))
    elif sort_choice == "Tiri Liberi Segnati (TL R)":
        filtered = sorted(filtered, key=lambda x: (-x["TL_R"], -x["PUN"], x["Giocatore"].lower()))
    elif sort_choice == "Tiri Liberi % (TL %)":
        filtered = sorted(filtered, key=lambda x: (-x.get("TL_PCT_NUM", -1.0), -x["TL_R"], -x["PUN"]))
    elif sort_choice == "Partite Giocate (G)":
        filtered = sorted(filtered, key=lambda x: (-x["G"], -x["PUN"], x["Giocatore"].lower()))
    elif sort_choice == "Giocatore (A-Z)":
        filtered = sorted(filtered, key=lambda x: (x["Giocatore"].lower(), -x["PUN"]))

    if not filtered:
        st.warning("Nessun giocatore corrisponde ai filtri selezionati.")
        return

    top_scorer = filtered[0]
    best_avg = max(filtered, key=lambda x: (x["PPG"], x["PUN"]))
    best_3pt = max(filtered, key=lambda x: (x["3PT_R"], x["PUN"]))

    kpi_html = (
        '<div class="lvl-kpi-grid" style="grid-template-columns: repeat(3, minmax(0, 1fr));">'
        '<div class="lvl-kpi-card">'
        '<div class="lvl-kpi-lbl">👑 Capocannoniere</div>'
        f'<div class="lvl-kpi-val">{top_scorer["PUN"]} <span style="font-size:13px;color:#fbbf24;">PUN</span></div>'
        f'<div class="lvl-kpi-sub">{html_lib.escape(top_scorer["Giocatore"])} ({html_lib.escape(top_scorer["Squadra"])})</div>'
        '</div>'
        '<div class="lvl-kpi-card green">'
        '<div class="lvl-kpi-lbl">🔥 Miglior Media Punti</div>'
        f'<div class="lvl-kpi-val" style="color:#4ade80;">{best_avg["PPG"]:.1f} <span style="font-size:13px;">PPG</span></div>'
        f'<div class="lvl-kpi-sub">{html_lib.escape(best_avg["Giocatore"])} ({html_lib.escape(best_avg["Squadra"])})</div>'
        '</div>'
        '<div class="lvl-kpi-card blue">'
        '<div class="lvl-kpi-lbl">🎯 Leader Tiri da 3</div>'
        f'<div class="lvl-kpi-val" style="color:#38bdf8;">{best_3pt["3PT_R"]} <span style="font-size:13px;">3PT</span></div>'
        f'<div class="lvl-kpi-sub">{html_lib.escape(best_3pt["Giocatore"])} ({html_lib.escape(best_3pt["Squadra"])})</div>'
        '</div>'
        '</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

    html = [
        '<div class="board-box" style="overflow-x:auto;">',
        '<div class="scorers-head" style="min-width:920px;">'
        '<div>POS</div><div>LOGO</div><div class="left">GIOCATORE</div><div class="left">SQUADRA</div>'
        '<div>G</div><div>SF</div><div>2PT R</div><div>3PT R</div><div>TL R/T</div><div>TL %</div>'
        '<div>PPG</div><div>PUN</div>'
        '</div>',
    ]

    for idx, s in enumerate(filtered, start=1):
        row_cls = ""
        if idx == 1:
            row_cls = "top-1"
            pos_disp = "🥇 1"
        elif idx == 2:
            row_cls = "top-2"
            pos_disp = "🥈 2"
        elif idx == 3:
            row_cls = "top-3"
            pos_disp = "🥉 3"
        else:
            pos_disp = str(idx)

        sq = s["Squadra"]
        if sq.strip().upper() == HIGHLIGHT_TEAM.upper():
            row_cls = f"{row_cls} toritto-player".strip()

        sq_enc = quote(sq, safe="")
        pl_enc = quote(s["Giocatore"], safe="")
        logo_tag = logo_html_map.get(f"board::{sq}", '<div class="b-pos">🏀</div>')
        j_disp = _format_jersey_display(s.get("NUM"), empty_placeholder="")
        num_pill = f'<span class="sc-num-pill">{j_disp}</span>' if j_disp else ""
        safe_pl = html_lib.escape(s["Giocatore"])
        safe_sq = html_lib.escape(sq)
        tl_rt = f"{s['TL_R']}/{s['TL_T']}" if s["TL_T"] > 0 else "0/0"
        tl_pct_disp = f"{s['TL_PCT']}%" if s["TL_T"] > 0 else "—"

        html.append(
            f'<div class="scorer-row {row_cls}" style="min-width:920px;">'
            f'<div class="b-pos" style="font-size:14.5px;">{pos_disp}</div>'
            f'<div><a href="?team={sq_enc}" target="_self">{logo_tag}</a></div>'
            f'<div style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">'
            f'{num_pill}<a class="scorer-player-link" href="?team={sq_enc}&player={pl_enc}" target="_self">{safe_pl}</a>'
            f'</div>'
            f'<div style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">'
            f'<a class="scorer-team-link" href="?team={sq_enc}" target="_self">{safe_sq}</a>'
            f'</div>'
            f'<div class="b-val">{s["G"]}</div>'
            f'<div class="b-val">{s["SF"]}</div>'
            f'<div class="b-val">{s["2PT_R"]}</div>'
            f'<div class="b-val" style="color:#38bdf8;">{s["3PT_R"]}</div>'
            f'<div class="b-val">{tl_rt}</div>'
            f'<div class="b-val" style="color:#cbd5e1;">{tl_pct_disp}</div>'
            f'<div class="b-val" style="color:#4ade80;font-weight:900;">{s["PPG"]:.1f}</div>'
            f'<div class="b-pts">{s["PUN"]}</div>'
            f'</div>'
        )

    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def _sort_season_player_stats(stats_list: list[dict], sort_col: str, descending: bool = True) -> list[dict]:
    if not stats_list:
        return stats_list

    def _num_val(p: dict) -> float:
        j = _normalize_jersey_str(p.get("NUM"))
        if j == "":
            return -99.0 if descending else 999999.0
        if j == "0":
            return -0.5
        if j == "00":
            return 0.0
        try:
            return float(int(j))
        except ValueError:
            return -99.0 if descending else 999999.0

    key_map = {
        "Punti Totali (PUN)": lambda x: x["PUN"],
        "Media Punti (PPG)": lambda x: x["PPG"],
        "Numero Maglia (#)": _num_val,
        "Giocatore (A-Z)": lambda x: x["Giocatore"].lower(),
        "Partite Giocate (G)": lambda x: x["G"],
        "Partenze in Quintetto (SF)": lambda x: x["SF"],
        "Minuti Totali (MIN)": lambda x: x["MIN_TOT"],
        "Media Minuti (MPG)": lambda x: x["MPG"],
        "Tiri da 2 Segnati (2PT R)": lambda x: x["2PT_R"],
        "Tiri da 3 Segnati (3PT R)": lambda x: x["3PT_R"],
        "Tiri Liberi Segnati (TL R)": lambda x: x["TL_R"],
        "Tiri Liberi Tentati (TL T)": lambda x: x["TL_T"],
        "Tiri Liberi % (TL %)": lambda x: x.get("TL_PCT_NUM", -1.0),
        "Falli Commessi (FALLI)": lambda x: x["F_C"],
        "Media Falli (FPG)": lambda x: x["FPG"],
    }
    fn = key_map.get(sort_col)
    if fn is None:
        return stats_list
    return sorted(stats_list, key=fn, reverse=descending)


def _render_sortable_season_stats_table(
    team_name: str,
    player_stats: list[dict],
    key_prefix: str,
    title: str = "📊 Statistiche Giocatori (Clicca sul nome per aprire la scheda)",
    subtitle: str = "Stagione Regolare",
) -> None:
    if not player_stats:
        st.markdown(
            '<div class="tp-stats-card">'
            f'<div class="tp-stats-head"><span>{title}</span>'
            f'<span style="font-size:11px;color:#fbbf24;">{subtitle}</span></div>'
            '<div style="padding:18px;color:#475569;font-size:13px;font-weight:700;">'
            'Nessun tabellino individuale ancora inserito per questa squadra.</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    s_c1, s_c2 = st.columns([2.4, 1.2])
    with s_c1:
        sort_by = st.selectbox(
            f"Ordina statistiche giocatori ({team_name}) per",
            [
                "Punti Totali (PUN)",
                "Media Punti (PPG)",
                "Numero Maglia (#)",
                "Giocatore (A-Z)",
                "Partite Giocate (G)",
                "Partenze in Quintetto (SF)",
                "Minuti Totali (MIN)",
                "Media Minuti (MPG)",
                "Tiri da 2 Segnati (2PT R)",
                "Tiri da 3 Segnati (3PT R)",
                "Tiri Liberi Segnati (TL R)",
                "Tiri Liberi Tentati (TL T)",
                "Tiri Liberi % (TL %)",
                "Falli Commessi (FALLI)",
                "Media Falli (FPG)",
            ],
            index=0,
            key=f"{key_prefix}_sort_col",
        )
    with s_c2:
        sort_dir = st.selectbox(
            "Direzione",
            ["Decrescente (dal più alto)", "Crescente (dal più basso)"],
            index=0,
            key=f"{key_prefix}_sort_dir",
        )
    desc_flag = sort_dir.startswith("Decrescente")
    sorted_stats = _sort_season_player_stats(player_stats, sort_by, descending=desc_flag)

    team_enc = quote(team_name, safe="")
    rows_tr: list[str] = []
    for ps in sorted_stats:
        p_name = ps["Giocatore"]
        p_enc = quote(p_name, safe="")
        j_disp = _format_jersey_display(ps.get("NUM"), empty_placeholder="—")
        safe_p = html_lib.escape(p_name)
        p_link = f'<a class="tp-player-link" href="?team={team_enc}&player={p_enc}" target="_self">{safe_p}</a>'
        rows_tr.append(
            "<tr>"
            f'<td class="num-col">{j_disp}</td>'
            f'<td class="name-col">{p_link}</td>'
            f'<td>{ps["G"]}</td>'
            f'<td>{ps["SF"]}</td>'
            f'<td>{ps["MIN_TOT"]}</td>'
            f'<td>{ps["MPG"]:.1f}</td>'
            f'<td class="pts-col">{ps["PUN"]}</td>'
            f'<td class="pts-col">{ps["PPG"]:.1f}</td>'
            f'<td>{ps["2PT_R"]}</td>'
            f'<td>{ps["3PT_R"]}</td>'
            f'<td>{ps["TL_R"]}</td>'
            f'<td>{ps["TL_T"]}</td>'
            f'<td class="pts-col">{ps["TL_PCT"]}%</td>'
            f'<td>{ps["F_C"]}</td>'
            f'<td>{ps["FPG"]:.1f}</td>'
            "</tr>"
        )

    stats_table_html = (
        '<div class="tp-stats-card">'
        '<div class="tp-stats-head">'
        f'<span>{title}</span>'
        f'<span style="font-size:11px;color:#fbbf24;">{subtitle}</span>'
        '</div>'
        '<div class="tp-table-wrap">'
        '<table class="tp-stats-table">'
        '<thead><tr>'
        '<th>#</th>'
        '<th class="left-col">GIOCATORE</th>'
        '<th>G</th>'
        '<th>SF</th>'
        '<th>MIN</th>'
        '<th>MPG</th>'
        '<th class="hi-col">PUN</th>'
        '<th class="hi-col">PPG</th>'
        '<th>2PT R</th>'
        '<th>3PT R</th>'
        '<th>TL R</th>'
        '<th>TL T</th>'
        '<th class="hi-col">TL %</th>'
        '<th>FALLI</th>'
        '<th>FPG</th>'
        '</tr></thead>'
        f'<tbody>{"".join(rows_tr)}</tbody>'
        '</table>'
        '</div>'
        '</div>'
    )
    st.markdown(stats_table_html, unsafe_allow_html=True)


def compute_player_game_logs(team_name: str, player_name: str, games_df: pd.DataFrame) -> list[dict]:
    target_key = str(player_name or "").strip().lower()
    team_games = games_df[
        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
    ].sort_values(by=["Giornata", "ID_Partita"], ascending=False)

    logs: list[dict] = []
    for g in team_games.itertuples(index=False):
        gid = str(g.ID_Partita)
        is_home = str(g.Casa) == team_name
        det = _get_match_detail(gid)
        plist = det["home_players"] if is_home else det["away_players"]
        matched = next(
            (p for p in plist if str(p.get("Giocatore", "")).strip().lower() == target_key),
            None,
        )
        if matched is None:
            continue
        logs.append(
            {
                "ID_Partita": gid,
                "Girone": str(g.Girone),
                "Giornata": int(g.Giornata),
                "Data": str(g.Data),
                "Casa": str(g.Casa),
                "Trasferta": str(g.Trasferta),
                "Punti_Casa": int(g.Punti_Casa),
                "Punti_Trasferta": int(g.Punti_Trasferta),
                "is_home": is_home,
                "stats": matched,
            }
        )
    return logs


@st.dialog("Scheda Giocatore", width="large")
def show_player_profile_dialog(
    team_name: str,
    player_name: str,
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
) -> None:
    season_stats = compute_team_player_season_stats(team_name, games_df)
    target_key = str(player_name or "").strip().lower()
    p_season = next(
        (s for s in season_stats if s["Giocatore"].strip().lower() == target_key),
        None,
    )
    logs = compute_player_game_logs(team_name, player_name, games_df)

    logo_src = logo_html_map.get(f"raw_src::{team_name}", "")
    logo_img = f'<img src="{logo_src}" alt="" />' if logo_src else "<span>🏀</span>"
    num_tag = ""
    if p_season:
        j_disp = _format_jersey_display(p_season.get("NUM"), empty_placeholder="")
        if j_disp:
            num_tag = f'<span class="pm-jersey-tag">{j_disp}</span>'

    safe_player = html_lib.escape(player_name)
    safe_team = html_lib.escape(team_name)

    st.markdown(
        '<div class="pm-hero-card">'
        '<div>'
        f'<div class="pm-name-title">{num_tag}{safe_player}</div>'
        f'<div class="pm-team-sub">{logo_img}<span>{safe_team}</span></div>'
        '</div>'
        '<div style="text-align:right;font-size:11px;font-weight:800;color:#94a3b8;">'
        'STATISTICHE STAGIONALI</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    if p_season:
        gp = p_season["G"]
        sf = p_season["SF"]
        ppg = p_season["PPG"]
        mpg = p_season["MPG"]
        fpg = p_season["FPG"]
        tot_pun = p_season["PUN"]
        tot_min = p_season["MIN_TOT"]
        r2 = p_season["2PT_R"]
        r3 = p_season["3PT_R"]
        tlr, tlt, tlp = p_season["TL_R"], p_season["TL_T"], p_season["TL_PCT"]

        st.markdown(
            '<div class="pm-kpi-grid">'
            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Partite (G / SF)</div><div class="pm-kpi-val">{gp} <span style="font-size:13px;color:#94a3b8;">({sf} SF)</span></div></div>'
            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Punti / Gara</div><div class="pm-kpi-val gold">{ppg:.1f}</div></div>'
            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Minuti / Gara</div><div class="pm-kpi-val">{mpg:.1f}</div></div>'
            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Falli / Gara</div><div class="pm-kpi-val">{fpg:.1f}</div></div>'
            '</div>'
            '<div class="pm-extra-bar">'
            f'Totali Stagione: <strong style="color:#fbbf24;">{tot_pun} PUN</strong> • '
            f'<strong>{tot_min} MIN</strong> • '
            f'<strong>2PT R: {r2}</strong> • '
            f'<strong>3PT R: {r3}</strong> • '
            f'<strong>TL: {tlr}/{tlt} ({tlp}%)</strong> • '
            f'<strong>Falli: {p_season["F_C"]}</strong>'
            '</div>',
            unsafe_allow_html=True,
        )
    else:
        st.info("Statistiche aggregate non ancora disponibili per questo giocatore.")

    st.markdown('<div class="pm-hist-section-title">📅 Storico Partite Giocate</div>', unsafe_allow_html=True)
    if not logs:
        st.caption("Nessuna presenza registrata nei tabellini ufficiali finora.")
    else:
        cards_html: list[str] = []
        for lg in logs:
            gid_enc = quote(lg["ID_Partita"], safe="")
            tokens = lg["Data"].strip().split()
            date_str = tokens[1] if len(tokens) >= 3 else (tokens[0] if tokens else "")
            home_n = lg["Casa"]
            away_n = lg["Trasferta"]
            ph = lg["Punti_Casa"]
            pa = lg["Punti_Trasferta"]
            h_win = ph > pa
            a_win = pa > ph

            h_src = logo_html_map.get(f"raw_src::{home_n}", "")
            a_src = logo_html_map.get(f"raw_src::{away_n}", "")
            h_img = f'<img class="cal-side-logo" src="{h_src}" alt="" />' if h_src else "🏀"
            a_img = f'<img class="cal-side-logo" src="{a_src}" alt="" />' if a_src else "🏀"

            s = lg["stats"]
            p_pun = int(s.get("PUN", 0))
            p_min = str(s.get("MIN", "0") or "0")
            p_sf = " • Quintetto" if s.get("SF") else ""
            p_2r = int(s.get("2PT_R", 0))
            p_3r = int(s.get("3PT_R", 0))
            p_tlr = int(s.get("TL_R", 0))
            p_tlt = int(s.get("TL_T", 0))
            p_fc = int(s.get("F_C", 0))
            p_eff = int(s.get("EFF", 0))
            p_pm = int(s.get("PM", 0))

            chips = [
                f'<span class="pm-stat-chip pts">{p_pun} PUN</span>',
                f'<span class="pm-stat-chip">{p_min} MIN{p_sf}</span>',
                f'<span class="pm-stat-chip">2PT R: {p_2r}</span>',
                f'<span class="pm-stat-chip">3PT R: {p_3r}</span>',
            ]
            if p_tlt > 0:
                chips.append(f'<span class="pm-stat-chip">TL: {p_tlr}/{p_tlt}</span>')
            if p_fc > 0:
                chips.append(f'<span class="pm-stat-chip">Falli: {p_fc}</span>')
            if p_eff != 0:
                chips.append(f'<span class="pm-stat-chip">EFF: {p_eff}</span>')
            if p_pm != 0:
                chips.append(f'<span class="pm-stat-chip">+/-: {_format_plus_minus(p_pm)}</span>')

            cards_html.append(
                '<div class="pm-game-card">'
                f'<a class="cal-row-link" href="?match={gid_enc}" target="_self">'
                '<div class="pm-game-row">'
                '<div class="cal-round-col">'
                f'<div class="cal-round-num">{lg["Giornata"]}ª Giornata</div>'
                f'<div class="cal-round-date">{date_str}</div>'
                '</div>'
                '<div class="cal-side-home">'
                f'<span class="cal-side-name {"win" if h_win else ""}">{html_lib.escape(home_n)}</span>{h_img}'
                '</div>'
                '<div class="cal-score-box">'
                f'<div class="cal-score-line"><span class="{"cal-pts-win" if h_win else "cal-pts-lose"}">{ph}</span>'
                f'<span style="color:#64748b;margin:0 3px;">-</span>'
                f'<span class="{"cal-pts-win" if a_win else "cal-pts-lose"}">{pa}</span></div>'
                '<div class="cal-state-sub done">APRI GARA</div>'
                '</div>'
                '<div class="cal-side-away">'
                f'{a_img}<span class="cal-side-name {"win" if a_win else ""}">{html_lib.escape(away_n)}</span>'
                '</div>'
                '</div>'
                '</a>'
                f'<div class="pm-game-footer"><div class="pm-stat-pills">{"".join(chips)}</div></div>'
                '</div>'
            )
        st.markdown("".join(cards_html), unsafe_allow_html=True)

    if st.button("Chiudi scheda giocatore", key="close_player_modal", use_container_width=True):
        if "player" in st.query_params:
            del st.query_params["player"]
        st.rerun()


def render_team_detail_page(
    team_name: str,
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
    selected_player: str = "",
) -> None:
    st.markdown(MATCH_DETAIL_CSS, unsafe_allow_html=True)
    st.markdown(TEAM_PAGE_CSS, unsafe_allow_html=True)
    girone = _find_team_girone(team_name)
    if not girone:
        st.error("Squadra non trovata.")
        if st.button("← Torna alla panoramica"):
            st.query_params.clear()
            st.rerun()
        return

    if st.button("← Torna a Classifica e Calendario", key="back_from_team"):
        st.query_params.clear()
        st.rerun()

    board = compute_standings(girone, games_df)
    pos = next((idx for idx, r in enumerate(board, start=1) if r["squadra"] == team_name), "-")
    rec = next(
        (r for r in board if r["squadra"] == team_name),
        {"p": 0, "w": 0, "l": 0, "pf": 0, "ps": 0, "diff": 0, "pts": 0, "streak_events": []},
    )
    logo_tag = logo_html_map.get(
        f"hero::{team_name}",
        '<div class="md-logo-box"><span style="font-size:32px;">🏀</span></div>',
    )
    diff_str = f"+{rec['diff']}" if rec["diff"] > 0 else str(rec["diff"])
    streak_html = _render_streak_html(rec.get("streak_events", []))

    team_pal = _get_team_palette(team_name)
    team_hero_style = (
        f"background: linear-gradient(125deg, {_rgba(team_pal['rich_main'], 0.45)} 0%, "
        f"#0d2544 65%, {_rgba(team_pal['visible_accent'], 0.25)} 100%); "
        f"border-left: 5px solid {team_pal['visible_main']};"
    )
    colors_pill = (
        f'<span style="display:inline-flex;align-items:center;gap:6px;margin-top:6px;'
        f'background:rgba(15,23,42,0.75);border:1px solid rgba(255,255,255,0.2);'
        f'border-radius:999px;padding:3px 10px;font-size:11px;font-weight:800;color:#f8fafc;">'
        f'<span style="width:10px;height:10px;border-radius:50%;background:{team_pal["primary"]};border:1px solid #94a3b8;"></span>'
        f'<span style="width:10px;height:10px;border-radius:50%;background:{team_pal["secondary"]};border:1px solid #94a3b8;"></span>'
        f'Colori sociali: {team_pal["label"]}</span>'
    )

    hero_html = (
        f'<div class="team-hero" style="{team_hero_style}">'
        f'{logo_tag}'
        '<div>'
        f'<div class="team-hero-title">{team_name}</div>'
        f'<div class="team-hero-sub">{girone} • Posizione in classifica: {pos}° posto</div>'
        f'{colors_pill}'
        f'<div style="margin-top:8px;">{streak_html}</div>'
        '</div>'
        '</div>'
    )
    st.markdown(hero_html, unsafe_allow_html=True)

    kpi_html = (
        '<div class="kpi-grid">'
        f'<div class="kpi-card"><div class="kpi-label">Punti</div><div class="kpi-val">{rec["pts"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Giocate</div><div class="kpi-val">{rec["p"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Vinte</div><div class="kpi-val" style="color:#4ade80;">{rec["w"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Perse</div><div class="kpi-val" style="color:#f87171;">{rec["l"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">PF</div><div class="kpi-val">{rec["pf"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">PS</div><div class="kpi-val">{rec["ps"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Diff</div><div class="kpi-val">{diff_str}</div></div>'
        '</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

    # 1) Tabella Statistiche Giocatori con ordinamento interattivo
    player_stats = compute_team_player_season_stats(team_name, games_df)
    _render_sortable_season_stats_table(
        team_name=team_name,
        player_stats=player_stats,
        key_prefix=f"tp_{team_name}",
        title="📊 Statistiche Giocatori (Clicca sul nome per aprire la scheda)",
        subtitle="Stagione Regolare",
    )

    # 2) Calendario e Risultati della Squadra
    team_games = games_df[
        (games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name)
    ].sort_values(by=["Giornata", "ID_Partita"])

    st.subheader("Calendario e Risultati della Squadra")
    st.caption("Clicca su qualsiasi riga per aprire la pagina partita con tabellini e parziali.")
    st.markdown(CALENDAR_CSS, unsafe_allow_html=True)
    st.markdown(
        build_round_html(1, team_games, logo_html_map, is_ritorno=False, girone_label=girone),
        unsafe_allow_html=True,
    )

    if selected_player:
        show_player_profile_dialog(
            team_name=team_name,
            player_name=selected_player,
            games_df=games_df,
            logo_html_map=logo_html_map,
        )


def _compute_team_quarter_profile(team_name: str, games_df: pd.DataFrame) -> dict:
    played = games_df[
        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
    ]
    n_q = 0
    pf_q = [0, 0, 0, 0]
    ps_q = [0, 0, 0, 0]
    for g in played.itertuples(index=False):
        gid = str(g.ID_Partita)
        is_home = str(g.Casa) == team_name
        det = _get_match_detail(gid)
        qh = det["quarters_home"]
        qa = det["quarters_away"]
        if sum(qh) == 0 and sum(qa) == 0:
            continue
        n_q += 1
        my_q = qh if is_home else qa
        opp_q = qa if is_home else qh
        for i in range(4):
            pf_q[i] += int(my_q[i])
            ps_q[i] += int(opp_q[i])
    if n_q == 0:
        return {"games_with_q": 0, "pf_avg": [0.0] * 4, "ps_avg": [0.0] * 4, "diff_avg": [0.0] * 4}
    pf_avg = [round(pf_q[i] / n_q, 1) for i in range(4)]
    ps_avg = [round(ps_q[i] / n_q, 1) for i in range(4)]
    diff_avg = [round((pf_q[i] - ps_q[i]) / n_q, 1) for i in range(4)]
    return {"games_with_q": n_q, "pf_avg": pf_avg, "ps_avg": ps_avg, "diff_avg": diff_avg}


def _compute_team_lineup_insights(team_name: str, games_df: pd.DataFrame) -> dict:
    """Calcola quintetto base tipo (più partenze SF), quintetti effettivi più schierati e punti quintetto vs panchina."""
    played = games_df[
        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
    ].sort_values(by=["Giornata", "ID_Partita"])

    p_stats = compute_team_player_season_stats(team_name, games_df)
    top_starters = sorted(
        [p for p in p_stats if p["SF"] > 0 or p["G"] > 0],
        key=lambda x: (-x["SF"], -x["MPG"], -x["PPG"], _jersey_sort_key(x.get("NUM"))),
    )[:5]

    lineup_counter: dict[tuple[str, ...], dict] = {}
    starter_pts_list: list[int] = []
    bench_pts_list: list[int] = []
    games_with_box = 0

    for g in played.itertuples(index=False):
        gid = str(g.ID_Partita)
        is_home = str(g.Casa) == team_name
        det = _get_match_detail(gid)
        plist = det["home_players"] if is_home else det["away_players"]
        if not plist:
            continue
        games_with_box += 1
        starters_explicit = [p for p in plist if bool(p.get("SF"))]
        five = starters_explicit[:5] if len(starters_explicit) >= 5 else _select_starting_five(plist)
        five_names_set = {p["Giocatore"].strip().lower() for p in five}

        s_pts = sum(int(p.get("PUN", 0)) for p in plist if p["Giocatore"].strip().lower() in five_names_set)
        b_pts = sum(int(p.get("PUN", 0)) for p in plist if p["Giocatore"].strip().lower() not in five_names_set)
        starter_pts_list.append(s_pts)
        bench_pts_list.append(b_pts)

        if len(five) == 5:
            sorted_five = sorted(five, key=lambda x: (_jersey_sort_key(x.get("NUM")), x["Giocatore"]))
            labels = [
                f"{_format_jersey_display(p.get('NUM'), '#—')} {_extract_surname(p['Giocatore']) or p['Giocatore']}"
                for p in sorted_five
            ]
            key_t = tuple(labels)
            if key_t not in lineup_counter:
                lineup_counter[key_t] = {"players": labels, "count": 0, "starter_pts_sum": 0}
            lineup_counter[key_t]["count"] += 1
            lineup_counter[key_t]["starter_pts_sum"] += s_pts

    top_lineups = sorted(
        lineup_counter.values(),
        key=lambda x: (-x["count"], -x["starter_pts_sum"]),
    )
    avg_starter_pts = round(sum(starter_pts_list) / len(starter_pts_list), 1) if starter_pts_list else 0.0
    avg_bench_pts = round(sum(bench_pts_list) / len(bench_pts_list), 1) if bench_pts_list else 0.0
    tot_avg = avg_starter_pts + avg_bench_pts
    starter_share_pct = round((avg_starter_pts / tot_avg) * 100.0, 1) if tot_avg > 0 else 0.0

    return {
        "games_with_box": games_with_box,
        "typical_five": top_starters,
        "top_lineups": top_lineups,
        "avg_starter_pts": avg_starter_pts,
        "avg_bench_pts": avg_bench_pts,
        "starter_share_pct": starter_share_pct,
    }


def render_scouting_page(games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:
    st.markdown(STANDINGS_CSS, unsafe_allow_html=True)
    st.markdown(MATCH_DETAIL_CSS, unsafe_allow_html=True)
    st.markdown(TEAM_PAGE_CSS, unsafe_allow_html=True)
    st.subheader("🎯 Scouting & Matchup Pre-Gara — Focus AGS DIL. TORITTO")
    st.caption(
        "Analisi dettagliata per preparare la partita: confronto statistico, quintetto base tipo, "
        "quintetti più prolifici, andamento per quarto e tabellino completo dell'avversaria."
    )

    girone_a_teams = [t["squadra"] for t in GIRONI_TEAMS.get("Girone A", []) if t["squadra"] != HIGHLIGHT_TEAM]
    upcoming_toritto = games_df[
        ((games_df["Casa"] == HIGHLIGHT_TEAM) | (games_df["Trasferta"] == HIGHLIGHT_TEAM))
        & (games_df["Stato"].astype(str).str.strip().str.lower() != "giocata")
    ].sort_values(by=["Giornata", "ID_Partita"])

    default_opp = girone_a_teams[0]
    next_game_info = ""
    if not upcoming_toritto.empty:
        nxt = upcoming_toritto.iloc[0]
        default_opp = str(nxt["Trasferta"]) if str(nxt["Casa"]) == HIGHLIGHT_TEAM else str(nxt["Casa"])
        where_lbl = "in Casa" if str(nxt["Casa"]) == HIGHLIGHT_TEAM else "in Trasferta"
        next_game_info = f"Prossimo impegno ufficiale: Giornata {int(nxt['Giornata'])} ({nxt['Data']}) — {where_lbl}"

    all_other_teams: list[str] = []
    for g_name in ("Girone A", "Girone B", "Girone C"):
        for item in GIRONI_TEAMS.get(g_name, []):
            if item["squadra"] != HIGHLIGHT_TEAM:
                all_other_teams.append(item["squadra"])

    sel_col1, sel_col2 = st.columns([2.2, 1.8])
    with sel_col1:
        default_idx = all_other_teams.index(default_opp) if default_opp in all_other_teams else 0
        opp_team = st.selectbox(
            "Seleziona Squadra Avversaria da analizzare",
            options=all_other_teams,
            index=default_idx,
            key="scouting_opp_select",
        )
    with sel_col2:
        if next_game_info and opp_team == default_opp:
            st.info(f"📅 {next_game_info}")
        else:
            opp_g = _find_team_girone(opp_team) or ""
            st.info(f"🏀 Avversaria selezionata ({opp_g})")

    opp_girone = _find_team_girone(opp_team) or "Girone A"
    tor_board = compute_standings("Girone A", games_df)
    opp_board = compute_standings(opp_girone, games_df)
    tor_rec = next((r for r in tor_board if r["squadra"] == HIGHLIGHT_TEAM), None)
    opp_rec = next((r for r in opp_board if r["squadra"] == opp_team), None)
    tor_pos = next((i for i, r in enumerate(tor_board, 1) if r["squadra"] == HIGHLIGHT_TEAM), "-")
    opp_pos = next((i for i, r in enumerate(opp_board, 1) if r["squadra"] == opp_team), "-")

    # 1) Banner Head-to-Head (protetto contro overlap dei nomi lunghi)
    tor_logo = logo_html_map.get(f"hero::{HIGHLIGHT_TEAM}", '<div class="md-logo-box">🏀</div>')
    opp_logo = logo_html_map.get(f"hero::{opp_team}", '<div class="md-logo-box">🏀</div>')
    tor_pal = _get_team_palette(HIGHLIGHT_TEAM)
    opp_pal = _get_team_palette(opp_team)

    st.markdown(
        f'<div class="md-hero" style="background:linear-gradient(115deg, {_rgba(tor_pal["rich_main"], 0.45)} 0%, #0c1e38 50%, {_rgba(opp_pal["rich_main"], 0.45)} 100%);">'
        '<div style="text-align:center;font-size:11.5px;font-weight:900;color:#fbbf24;letter-spacing:0.8px;margin-bottom:12px;text-transform:uppercase;">'
        'SCHEDA DI CONFRONTO PRE-GARA</div>'
        '<div class="md-grid">'
        f'<div class="md-team-block">{tor_logo}<div class="md-team-name">{HIGHLIGHT_TEAM}</div>'
        f'<div style="font-size:12px;color:#93c5fd;font-weight:800;">{tor_pos}° Girone A • {tor_rec["pts"] if tor_rec else 0} PT</div></div>'
        '<div class="md-center"><div class="md-score" style="font-size:34px;color:#fbbf24;">VS</div>'
        '<div class="md-status">SCOUTING REPORT</div></div>'
        f'<div class="md-team-block">{opp_logo}<div class="md-team-name">{opp_team}</div>'
        f'<div style="font-size:12px;color:#93c5fd;font-weight:800;">{opp_pos}° {opp_girone} • {opp_rec["pts"] if opp_rec else 0} PT</div></div>'
        '</div></div>',
        unsafe_allow_html=True,
    )

    # 2) Metriche Comparative con card visive ad alto contrasto
    if tor_rec and opp_rec:
        pf_diff = tor_rec["pf_g"] - opp_rec["pf_g"]
        ps_diff = opp_rec["ps_g"] - tor_rec["ps_g"]
        tor_better_off = pf_diff > 0
        opp_better_off = pf_diff < 0
        tor_better_def = ps_diff > 0
        opp_better_def = ps_diff < 0

        comp_cards_html = (
            '<div class="sc-comp-grid">'
            '<div class="sc-comp-card">'
            '<div class="sc-comp-title">🔥 Attacco (Punti Fatti / Gara)</div>'
            '<div class="sc-duel-row">'
            f'<div class="sc-duel-side"><span class="sc-duel-tag">TORITTO</span><span class="sc-duel-num {"better" if tor_better_off else ""}">{tor_rec["pf_g"]:.1f}</span></div>'
            '<span class="sc-duel-vs">VS</span>'
            f'<div class="sc-duel-side right"><span class="sc-duel-tag">AVVERSARIA</span><span class="sc-duel-num {"better" if opp_better_off else ""}">{opp_rec["pf_g"]:.1f}</span></div>'
            '</div>'
            f'<div class="sc-duel-delta">Delta Toritto: <span style="color:{"#4ade80" if pf_diff >= 0 else "#f87171"};">{pf_diff:+.1f} PT/G</span></div>'
            '</div>'
            '<div class="sc-comp-card">'
            '<div class="sc-comp-title">🛡️ Difesa (Punti Subiti / Gara)</div>'
            '<div class="sc-duel-row">'
            f'<div class="sc-duel-side"><span class="sc-duel-tag">TORITTO</span><span class="sc-duel-num {"better" if tor_better_def else ""}">{tor_rec["ps_g"]:.1f}</span></div>'
            '<span class="sc-duel-vs">VS</span>'
            f'<div class="sc-duel-side right"><span class="sc-duel-tag">AVVERSARIA</span><span class="sc-duel-num {"better" if opp_better_def else ""}">{opp_rec["ps_g"]:.1f}</span></div>'
            '</div>'
            f'<div class="sc-duel-delta">Vantaggio Difesa Toritto: <span style="color:{"#4ade80" if ps_diff >= 0 else "#f87171"};">{ps_diff:+.1f} PT/G</span></div>'
            '</div>'
            '<div class="sc-comp-card">'
            '<div class="sc-comp-title">🏠 Rendimento Casa / Trasferta</div>'
            '<div class="sc-duel-row">'
            f'<div class="sc-duel-side"><span class="sc-duel-tag">TORITTO</span><span class="sc-duel-num" style="font-size:15.5px;">{tor_rec["home_w"]}-{tor_rec["home_l"]} C • {tor_rec["away_w"]}-{tor_rec["away_l"]} T</span></div>'
            '<span class="sc-duel-vs">VS</span>'
            f'<div class="sc-duel-side right"><span class="sc-duel-tag">AVVERSARIA</span><span class="sc-duel-num" style="font-size:15.5px;">{opp_rec["home_w"]}-{opp_rec["home_l"]} C • {opp_rec["away_w"]}-{opp_rec["away_l"]} T</span></div>'
            '</div>'
            f'<div class="sc-duel-delta">Record Totale: {tor_rec["w"]}V-{tor_rec["l"]}P vs {opp_rec["w"]}V-{opp_rec["l"]}P</div>'
            '</div>'
            '<div class="sc-comp-card">'
            '<div class="sc-comp-title">⚔️ Scontri vs ≥50% & Diff. Canestri</div>'
            '<div class="sc-duel-row">'
            f'<div class="sc-duel-side"><span class="sc-duel-tag">TORITTO</span><span class="sc-duel-num" style="font-size:16px;">{tor_rec["vs50_w"]}-{tor_rec["vs50_l"]}</span></div>'
            '<span class="sc-duel-vs">VS</span>'
            f'<div class="sc-duel-side right"><span class="sc-duel-tag">AVVERSARIA</span><span class="sc-duel-num" style="font-size:16px;">{opp_rec["vs50_w"]}-{opp_rec["vs50_l"]}</span></div>'
            '</div>'
            f'<div class="sc-duel-delta">Differenziale Canestri: <span style="color:#fbbf24;">{tor_rec["diff"]:+d}</span> vs <span style="color:#fbbf24;">{opp_rec["diff"]:+d}</span></div>'
            '</div>'
            '</div>'
        )
        st.markdown(comp_cards_html, unsafe_allow_html=True)

    # 3) Analisi Quintetti con grafica dedicata (barra produzione Quintetto vs Panchina + card titolari)
    st.markdown(f"### 🏀 Analisi Quintetti e Rotazioni — {opp_team} vs {HIGHLIGHT_TEAM}")
    opp_lineups = _compute_team_lineup_insights(opp_team, games_df)
    tor_lineups = _compute_team_lineup_insights(HIGHLIGHT_TEAM, games_df)

    q_col_opp, q_col_tor = st.columns(2)
    for col_box, label_t, l_data in [
        (q_col_opp, opp_team, opp_lineups),
        (q_col_tor, HIGHLIGHT_TEAM, tor_lineups),
    ]:
        with col_box:
            l_src = logo_html_map.get(f"raw_src::{label_t}", "")
            l_img = f'<img src="{l_src}" alt="" />' if l_src else "<span>🏀</span>"
            t_pal = _get_team_palette(label_t)
            head_style = f'style="border-bottom-color:{t_pal["visible_main"]};"'

            if l_data["games_with_box"] == 0:
                card_html = (
                    '<div class="sc-lineup-card">'
                    f'<div class="sc-lineup-head" {head_style}>{l_img}<div class="sc-lineup-team">{html_lib.escape(label_t)}</div></div>'
                    '<div class="sc-lineup-body"><div style="color:#94a3b8;font-size:12.5px;font-weight:700;">'
                    'Nessun tabellino disponibile per analizzare i quintetti.</div></div>'
                    '</div>'
                )
            else:
                s_pct = l_data["starter_share_pct"]
                b_pct = round(max(0.0, 100.0 - s_pct), 1)
                starters_rows_html = []
                for p in l_data["typical_five"]:
                    j_disp = _format_jersey_display(p.get("NUM"), "#—")
                    starters_rows_html.append(
                        '<div class="sc-starter-row">'
                        f'<span class="sc-st-num">{j_disp}</span>'
                        f'<span class="sc-st-name">{html_lib.escape(p["Giocatore"])}</span>'
                        f'<span class="sc-st-chip">{p["SF"]}/{p["G"]} SF</span>'
                        f'<span class="sc-st-chip">{p["MPG"]:.1f} MIN</span>'
                        f'<span class="sc-st-chip pts">{p["PPG"]:.1f} PPG</span>'
                        '</div>'
                    )

                best_lu_html = ""
                if l_data["top_lineups"]:
                    best_lu = l_data["top_lineups"][0]
                    avg_lu_pts = round(best_lu["starter_pts_sum"] / best_lu["count"], 1) if best_lu["count"] > 0 else 0.0
                    best_lu_html = (
                        '<div class="sc-best-lu-box">'
                        f'<div style="font-size:10.5px;font-weight:900;color:#fbbf24;text-transform:uppercase;margin-bottom:3px;">'
                        f'🔥 Quintetto Effettivo più schierato ({best_lu["count"]} gare • {avg_lu_pts:.1f} PT/G del quintetto)</div>'
                        f'<div style="font-weight:700;">{" • ".join(html_lib.escape(x) for x in best_lu["players"])}</div>'
                        '</div>'
                    )

                card_html = (
                    '<div class="sc-lineup-card">'
                    f'<div class="sc-lineup-head" {head_style}>{l_img}<div class="sc-lineup-team">{html_lib.escape(label_t)}</div></div>'
                    '<div class="sc-lineup-body">'
                    '<div class="sc-split-bar-wrap">'
                    '<div class="sc-split-labels">'
                    f'<span style="color:#fbbf24;">Quintetto: {l_data["avg_starter_pts"]:.1f} PT/G ({s_pct:.0f}%)</span>'
                    f'<span style="color:#38bdf8;">Panchina: {l_data["avg_bench_pts"]:.1f} PT/G ({b_pct:.0f}%)</span>'
                    '</div>'
                    '<div class="sc-split-track">'
                    f'<div class="sc-split-fill-s" style="width:{s_pct}%;"></div>'
                    f'<div class="sc-split-fill-b" style="width:{b_pct}%;"></div>'
                    '</div>'
                    '</div>'
                    '<div style="font-size:11px;font-weight:900;color:#93c5fd;text-transform:uppercase;letter-spacing:0.5px;">'
                    '🌟 Quintetto Base Tipo (più partenze in quintetto)</div>'
                    f'<div class="sc-starter-list">{"".join(starters_rows_html)}</div>'
                    f'{best_lu_html}'
                    '</div>'
                    '</div>'
                )
            st.markdown(card_html, unsafe_allow_html=True)

    # 4) Andamento per Quarto con 4 card grafiche affiancate (1Q, 2Q, 3Q, 4Q)
    st.markdown("### ⏱️ Analisi per Quarto (Punti Fatti, Subiti e Differenziale Medio)")
    tor_qp = _compute_team_quarter_profile(HIGHLIGHT_TEAM, games_df)
    opp_qp = _compute_team_quarter_profile(opp_team, games_df)

    if tor_qp["games_with_q"] == 0 and opp_qp["games_with_q"] == 0:
        st.info("Inserisci i parziali per quarto nei tabellini per attivare il confronto quarto per quarto.")
    else:
        def _q_badge(val: float, active: bool) -> str:
            if not active:
                return '<span class="q-pill-zero">—</span>'
            if val > 0:
                return f'<span class="q-pill-pos">{val:+.1f}</span>'
            if val < 0:
                return f'<span class="q-pill-neg">{val:+.1f}</span>'
            return '<span class="q-pill-zero">0.0</span>'

        q_cards = ['<div class="sc-q-grid">']
        for idx_q in range(4):
            tor_has = tor_qp["games_with_q"] > 0
            opp_has = opp_qp["games_with_q"] > 0
            tor_vals = f"{tor_qp['pf_avg'][idx_q]:.1f} / {tor_qp['ps_avg'][idx_q]:.1f}" if tor_has else "— / —"
            opp_vals = f"{opp_qp['pf_avg'][idx_q]:.1f} / {opp_qp['ps_avg'][idx_q]:.1f}" if opp_has else "— / —"
            q_cards.append(
                '<div class="sc-q-card">'
                f'<div class="sc-q-hdr">{idx_q + 1}° QUARTO (PF / PS)</div>'
                '<div class="sc-q-team-row">'
                '<div><div class="sc-q-tname" style="color:#93c5fd;">TORITTO</div>'
                f'<div class="sc-q-vals">{tor_vals}</div></div>'
                f'{_q_badge(tor_qp["diff_avg"][idx_q], tor_has)}'
                '</div>'
                '<div class="sc-q-team-row">'
                f'<div><div class="sc-q-tname">{html_lib.escape(opp_team)}</div>'
                f'<div class="sc-q-vals">{opp_vals}</div></div>'
                f'{_q_badge(opp_qp["diff_avg"][idx_q], opp_has)}'
                '</div>'
                '</div>'
            )
        q_cards.append("</div>")
        st.markdown("".join(q_cards), unsafe_allow_html=True)

    # 5) Giocatori Chiave dell'Avversaria & Tabellino Completo Ordinabile
    st.markdown(f"### ⭐ Giocatori Chiave & Statistiche Stagionali — {opp_team}")
    opp_pstats = compute_team_player_season_stats(opp_team, games_df)
    if not opp_pstats:
        st.warning(f"Nessun tabellino individuale registrato finora per {opp_team}.")
    else:
        top_scorers = sorted(opp_pstats, key=lambda x: (-x["PPG"], -x["PUN"]))[:3]
        k_cols = st.columns(len(top_scorers))
        for idx_s, sp in enumerate(top_scorers):
            with k_cols[idx_s]:
                j_disp = _format_jersey_display(sp.get("NUM"), empty_placeholder="")
                num_lbl = f"{j_disp} " if j_disp else ""
                st.markdown(
                    '<div class="kpi-card" style="text-align:left;border-left:4px solid #fbbf24;">'
                    f'<div class="kpi-label">TOP REALIZZATORE #{idx_s + 1}</div>'
                    f'<div style="font-size:15px;font-weight:900;color:#ffffff;margin-top:3px;">{num_lbl}{html_lib.escape(sp["Giocatore"])}</div>'
                    f'<div style="font-size:18px;font-weight:900;color:#fbbf24;margin-top:4px;">{sp["PPG"]:.1f} PPG <span style="font-size:11px;color:#94a3b8;">({sp["PUN"]} PT in {sp["G"]}G)</span></div>'
                    f'<div style="font-size:11px;color:#cbd5e1;margin-top:3px;">2PT R: {sp["2PT_R"]} • 3PT R: {sp["3PT_R"]} • TL: {sp["TL_R"]}/{sp["TL_T"]} ({sp["TL_PCT"]}%) • Falli: {sp["F_C"]}</div>'
                    '</div>',
                    unsafe_allow_html=True,
                )

        _render_sortable_season_stats_table(
            team_name=opp_team,
            player_stats=opp_pstats,
            key_prefix=f"scouting_{opp_team}",
            title=f"📋 Tabellino Completo Giocatori — {opp_team}",
            subtitle="Clicca su un giocatore per lo storico gare",
        )

    # 6) Precedenti Diretti & Ultime 5 Gare
    h2h_games = games_df[
        ((games_df["Casa"] == HIGHLIGHT_TEAM) & (games_df["Trasferta"] == opp_team))
        | ((games_df["Casa"] == opp_team) & (games_df["Trasferta"] == HIGHLIGHT_TEAM))
    ].sort_values(by=["Giornata", "ID_Partita"])
    if not h2h_games.empty:
        st.markdown("### 🆚 Precedenti Stagionali Diretti")
        st.markdown(CALENDAR_CSS, unsafe_allow_html=True)
        st.markdown(
            build_round_html(1, h2h_games, logo_html_map, is_ritorno=False, girone_label=opp_girone),
            unsafe_allow_html=True,
        )

    render_team_recent_history_columns(
        home_team=HIGHLIGHT_TEAM,
        away_team=opp_team,
        games_df=games_df,
        logo_html_map=logo_html_map,
    )


def render_calendar(girone: str, games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:
    st.markdown(CALENDAR_CSS, unsafe_allow_html=True)
    st.subheader(f"Calendario Completo — {girone}")

    g_df = games_df[games_df["Girone"] == girone].copy()
    teams_in_girone = sorted([item["squadra"] for item in GIRONI_TEAMS.get(girone, [])])
    all_rounds = sorted(g_df["Giornata"].unique().tolist())

    total_games_count = len(g_df)
    played_games_count = int((g_df["Stato"].astype(str).str.strip().str.lower() == "giocata").sum())
    todo_games_count = total_games_count - played_games_count

    st.markdown(
        '<div class="cal-filter-banner">'
        '<div>'
        '<div class="cal-filter-title">🔎 Ricerca e Filtri Partite</div>'
        '<div class="cal-filter-sub">Seleziona una o più giornate, filtra una squadra oppure clicca su una riga gara per aprire il tabellino.</div>'
        '</div>'
        '<div class="cal-filter-pills">'
        f'<div class="cal-pill">Gare totali: <span>{total_games_count}</span></div>'
        f'<div class="cal-pill">Concluse: <span>{played_games_count}</span></div>'
        f'<div class="cal-pill">Da giocare: <span>{todo_games_count}</span></div>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    f1, f2 = st.columns([1.3, 1.3])
    with f1:
        selected_rounds = st.multiselect(
            "Giornata",
            options=all_rounds,
            default=[],
            format_func=lambda r: (
                f"{r}ª Giornata (Andata)" if r <= 11 else f"{r}ª Giornata ({r - 11}ª Ritorno)"
            ),
            placeholder="Tutte le giornate (clicca per selezionare una o più)",
            key=f"cal_rounds_{girone}",
        )
    with f2:
        selected_teams = st.multiselect(
            "Squadra",
            options=teams_in_girone,
            default=[],
            placeholder="Tutte le squadre (clicca per selezionare una o più)",
            key=f"cal_teams_{girone}",
        )

    filtered = g_df.copy()
    if selected_rounds:
        filtered = filtered[filtered["Giornata"].isin(selected_rounds)]
    if selected_teams:
        filtered = filtered[
            filtered["Casa"].isin(selected_teams) | filtered["Trasferta"].isin(selected_teams)
        ]

    if selected_rounds or selected_teams:
        st.caption(f"Visualizzate **{len(filtered)}** partite corrispondenti ai filtri attivi.")

    rounds_to_show = sorted(selected_rounds) if selected_rounds else all_rounds
    andata_rounds = [r for r in rounds_to_show if r <= 11]
    ritorno_rounds = [r for r in rounds_to_show if r > 11]

    if not andata_rounds and not ritorno_rounds:
        st.info("Nessuna giornata selezionata.")
        return

    if andata_rounds:
        st.markdown('<div class="cal-phase-hdr">📅 GIRONE DI ANDATA (1ª – 11ª Giornata)</div>', unsafe_allow_html=True)
        for r_num in andata_rounds:
            r_games = filtered[filtered["Giornata"] == r_num].sort_values(by=["ID_Partita"])
            if selected_teams and r_games.empty:
                continue
            st.markdown(
                build_round_html(r_num, r_games, logo_html_map, is_ritorno=False, girone_label=girone),
                unsafe_allow_html=True,
            )

    if ritorno_rounds:
        st.markdown('<div class="cal-phase-hdr">🔄 GIRONE DI RITORNO (12ª – 22ª Giornata)</div>', unsafe_allow_html=True)
        for r_num in ritorno_rounds:
            r_games = filtered[filtered["Giornata"] == r_num].sort_values(by=["ID_Partita"])
            if selected_teams and r_games.empty:
                continue
            st.markdown(
                build_round_html(r_num, r_games, logo_html_map, is_ritorno=True, girone_label=girone),
                unsafe_allow_html=True,
            )


def render_staff_sidebar(games_df: pd.DataFrame) -> None:
    with st.sidebar:
        st.markdown("### 🔐 Area Staff")
        if "staff_authenticated" not in st.session_state:
            st.session_state["staff_authenticated"] = False

        if not st.session_state["staff_authenticated"]:
            pwd = st.text_input("Password Staff", type="password", key="staff_pwd_input")
            if st.button("Accedi", use_container_width=True):
                if pwd == STAFF_PASSWORD:
                    st.session_state["staff_authenticated"] = True
                    st.rerun()
                else:
                    st.error("Password non corretta.")
            return

        st.success("Accesso Staff attivo")
        if st.button("Esci da Area Staff", use_container_width=True):
            st.session_state["staff_authenticated"] = False
            st.rerun()

        cfg = _get_github_config()
        if cfg["token"]:
            st.caption(f"Persistenza GitHub attiva ({cfg['owner']}/{cfg['repo']} @ {cfg['branch']}).")
        else:
            st.warning("GITHUB_TOKEN non impostato nei Secrets: i salvataggi resteranno solo in sessione.")

        st.markdown("---")
        st.markdown("#### Aggiorna Risultato / Data")
        girone_edit = st.selectbox("Girone", ["Girone A", "Girone B", "Girone C"], key="edit_girone")
        g_sub = games_df[games_df["Girone"] == girone_edit].sort_values(by=["Giornata", "ID_Partita"])
        options = {
            f"G{int(r.Giornata):02d} • {r.Casa} vs {r.Trasferta} ({r.Stato})": str(r.ID_Partita)
            for r in g_sub.itertuples(index=False)
        }
        selected_label = st.selectbox("Partita", list(options.keys()), key="edit_match_select")
        selected_id = options[selected_label]
        row = g_sub[g_sub["ID_Partita"] == selected_id].iloc[0]

        with st.form("staff_edit_form"):
            new_date = st.text_input("Data e Ora", value=str(row["Data"]))
            stato_options = ["Da giocare", "Giocata"]
            current_stato = str(row["Stato"]) if str(row["Stato"]) in stato_options else "Da giocare"
            new_stato = st.selectbox("Stato", stato_options, index=stato_options.index(current_stato))
            c1, c2 = st.columns(2)
            with c1:
                new_p_casa = st.number_input("Punti Casa", min_value=0, max_value=250, value=int(row["Punti_Casa"]), step=1)
            with c2:
                new_p_trasf = st.number_input("Punti Trasferta", min_value=0, max_value=250, value=int(row["Punti_Trasferta"]), step=1)

            submitted = st.form_submit_button("Salva modifica", type="primary", use_container_width=True)
            if submitted:
                ok, msg, updated_overrides = save_game_override_persistent(
                    selected_id,
                    {
                        "Data": new_date.strip(),
                        "Stato": new_stato,
                        "Punti_Casa": int(new_p_casa),
                        "Punti_Trasferta": int(new_p_trasf),
                    },
                )
                st.session_state["game_overrides"] = updated_overrides
                if ok:
                    st.success(msg)
                else:
                    st.warning(msg)
                st.rerun()

        if st.button("Apri pagina partita selezionata", use_container_width=True):
            st.query_params.clear()
            st.query_params["match"] = selected_id
            st.rerun()


def main() -> None:
    st.markdown(GLOBAL_UI_CSS, unsafe_allow_html=True)

    if "standings_orders" not in st.session_state:
        st.session_state["standings_orders"] = load_standings_orders()

    if "match_details_store" not in st.session_state:
        st.session_state["match_details_store"] = load_match_details_store()

    games_df = load_full_games_df()
    logo_html_map = build_team_logo_html_map(GITHUB_RAW_BASE)

    render_staff_sidebar(games_df)

    st.markdown(
        f"""
        <div class="topbar-card">
            <div class="topbar-title">🏀 Campionati DR2 Puglia — Classifiche, Calendario e Statistiche</div>
            <div class="topbar-sub">{OUR_TEAM} • Stagione Regolare 2026/2027 • Gironi A, B e C</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    match_param = str(st.query_params.get("match", "") or "").strip()
    team_param = str(st.query_params.get("team", "") or "").strip()
    player_param = str(st.query_params.get("player", "") or "").strip()

    if match_param:
        render_match_detail_page(match_param, games_df, logo_html_map)
        return

    if team_param:
        render_team_detail_page(
            team_param,
            games_df,
            logo_html_map,
            selected_player=player_param,
        )
        return

    thirds_board = compute_thirds_standings(games_df)

    tab_a, tab_b, tab_c, tab_scout = st.tabs(
        ["🏆 Girone A", "🏆 Girone B", "🏆 Girone C", "🎯 Scouting Pre-Gara"]
    )
    for tab, girone_name in ((tab_a, "Girone A"), (tab_b, "Girone B"), (tab_c, "Girone C")):
        with tab:
            sub_standings, sub_scorers, sub_teams, sub_calendar = st.tabs(
                ["📊 Classifica", "🏅 Classifica Marcatori", "🛡️ Squadre", "📅 Calendario Completo"]
            )
            with sub_standings:
                rows = compute_standings(girone_name, games_df)
                render_standings(girone_name, rows, thirds_board, logo_html_map, games_df=games_df)
            with sub_scorers:
                render_girone_scorers_leaderboard(girone_name, games_df, logo_html_map)
            with sub_teams:
                render_teams_grid(girone_name, games_df, logo_html_map)
            with sub_calendar:
                render_calendar(girone_name, games_df, logo_html_map)

    with tab_scout:
        render_scouting_page(games_df, logo_html_map)


if __name__ == "__main__":
    main()



import base64
import html as html_lib
import json
import math
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

import pandas as pd
import streamlit as st

try:
    from streamlit_sortables import sort_items as _sort_items
except ImportError:
    _sort_items = None

st.set_page_config(
    page_title="DR2 Puglia — Classifiche e Calendario",
    page_icon="🏀",
    layout="wide",
)

# ==========================================
# CONFIGURAZIONE
# ==========================================

DATA_VERSION = "2026-12-03-v27-dr2-power-rating"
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
STANDINGS_ORDER_PATH = "ordine_classifiche.json"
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


def load_standings_orders() -> dict[str, list[str]]:
    """Carica gli ordinamenti manuali dei gironi da GitHub o dal file locale."""
    cfg = _get_github_config()
    if cfg["token"]:
        try:
            data, _ = _github_get_json_file(cfg, STANDINGS_ORDER_PATH)
            LOCAL_STANDINGS_ORDER_FILE.write_text(
                json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            return {
                str(k): [str(x) for x in v]
                for k, v in data.items() if isinstance(v, list)
            }
        except Exception:
            pass

    if LOCAL_STANDINGS_ORDER_FILE.is_file():
        try:
            data = json.loads(LOCAL_STANDINGS_ORDER_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {
                    str(k): [str(x) for x in v]
                    for k, v in data.items() if isinstance(v, list)
                }
        except Exception:
            pass
    return {}


def save_standings_orders(orders: dict[str, list[str]]) -> tuple[bool, str]:
    """Salva l'ordine manuale in locale e, se configurato, su GitHub."""
    clean = {
        str(k): [str(x) for x in v]
        for k, v in orders.items() if isinstance(v, list)
    }
    LOCAL_STANDINGS_ORDER_FILE.write_text(
        json.dumps(clean, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8"
    )
    cfg = _get_github_config()
    if not cfg["token"]:
        return False, "Ordine salvato solo in questa installazione: configura GITHUB_TOKEN per sincronizzarlo su GitHub."
    return _github_put_json_file(
        cfg, STANDINGS_ORDER_PATH, clean, "Aggiorna ordine manuale classifiche"
    )


def _apply_manual_standings_order(girone: str, rows: list[dict]) -> list[dict]:
    """Applica l'ordine manuale senza alterare statistiche o risultati."""
    orders = st.session_state.get("standings_orders")
    if not isinstance(orders, dict):
        orders = {}
    requested = orders.get(girone, [])
    if not requested:
        return rows
    by_team = {str(r["squadra"]): r for r in rows}
    ordered = [by_team[name] for name in requested if name in by_team]
    used = {str(r["squadra"]) for r in ordered}
    ordered.extend(r for r in rows if str(r["squadra"]) not in used)
    return ordered


def _render_standings_order_editor(girone: str, rows: list[dict]) -> None:
    """Pannello staff per riordinare la classifica con trascinamento."""
    with st.expander("🛠️ Modifica manualmente l'ordine della classifica", expanded=False):
        if not st.session_state.get("staff_authenticated", False):
            st.caption("Funzione riservata allo staff.")
            password = st.text_input(
                "Password staff", type="password", key=f"standings_order_password_{girone}"
            )
            if st.button("Sblocca riordino", key=f"unlock_standings_order_{girone}"):
                if password == STAFF_PASSWORD:
                    st.session_state["staff_authenticated"] = True
                    st.success("Modifica sbloccata.")
                    st.rerun()
                else:
                    st.error("Password non corretta.")
            return

        if _sort_items is None:
            st.error(
                "Per attivare il drag & drop installa la dipendenza: "
                "`pip install streamlit-sortables` (aggiungila anche a requirements.txt)."
            )
            return

        st.caption(
            "Trascina le squadre nella posizione desiderata. "
            "L'ordine manuale modifica solo il posizionamento, non i dati statistici."
        )
        current_names = [str(r["squadra"]) for r in rows]
        saved_orders = st.session_state.get("standings_orders", {})
        initial_names = saved_orders.get(girone) or current_names
        initial_names = [n for n in initial_names if n in current_names]
        initial_names += [n for n in current_names if n not in initial_names]

        edited_names = _sort_items(
            initial_names, direction="vertical", key=f"drag_standings_{girone}"
        )
        col_save, col_reset = st.columns(2)
        with col_save:
            if st.button("💾 Salva nuovo ordine", key=f"save_standings_order_{girone}", use_container_width=True):
                if isinstance(edited_names, list) and set(edited_names) == set(current_names):
                    orders = dict(st.session_state.get("standings_orders", {}))
                    orders[girone] = edited_names
                    st.session_state["standings_orders"] = orders
                    ok, message = save_standings_orders(orders)
                    if ok:
                        st.success(message)
                    else:
                        st.warning(message)
                    st.rerun()
                else:
                    st.error("Ordine non valido: tutte le squadre devono essere presenti una sola volta.")
        with col_reset:
            if st.button("↩️ Ripristina ordine automatico", key=f"reset_standings_order_{girone}", use_container_width=True):
                orders = dict(st.session_state.get("standings_orders", {}))
                orders.pop(girone, None)
                st.session_state["standings_orders"] = orders
                ok, message = save_standings_orders(orders)
                if ok:
                    st.success("Ordine automatico ripristinato.")
                else:
                    st.warning(message)
                st.rerun()



# ==========================================
# DR2 POWER RATING — ELO ADATTATO AL BASKET
# ==========================================

DR2_RATING_INITIAL = 1500.0
DR2_RATING_K = 24.0
DR2_HOME_ADVANTAGE = 50.0
DR2_RATING_SCALE = 400.0


def _dr2_expected_home(rating_home: float, rating_away: float) -> float:
    """Probabilità attesa di vittoria della squadra di casa."""
    exponent = (rating_home + DR2_HOME_ADVANTAGE - rating_away) / DR2_RATING_SCALE
    exponent = max(-8.0, min(8.0, exponent))
    return 1.0 / (1.0 + (10.0 ** (-exponent)))


def _dr2_margin_multiplier(points_home: int, points_away: int) -> float:
    """Correttivo contenuto per il margine: massimo +25%."""
    margin = abs(int(points_home) - int(points_away))
    return 1.0 + min(0.25, math.log1p(margin) / 20.0)


def dr2_rating_stars(rating: float) -> int:
    """Converte il Rating individuale in una scala da 1 a 5 stelle."""
    value = float(rating)
    if value < 1350:
        return 1
    if value < 1450:
        return 2
    if value < 1550:
        return 3
    if value < 1650:
        return 4
    return 5


def _dr2_stars_text(stars: int) -> str:
    return ("★" * max(0, min(5, int(stars)))) + ("☆" * (5 - max(0, min(5, int(stars)))))


def compute_dr2_power_ratings(games_df: pd.DataFrame) -> dict:
    """
    Ricalcola l'intero storico dai risultati correnti.
    Le partite della stessa giornata usano tutte i Rating a inizio giornata:
    l'ordine di inserimento dei risultati non influenza gli aggiornamenti.
    """
    teams_by_group = {
        group: [item["squadra"] for item in team_items]
        for group, team_items in GIRONI_TEAMS.items()
    }
    ratings = {
        team: DR2_RATING_INITIAL
        for team_list in teams_by_group.values()
        for team in team_list
    }
    history = {
        team: [{"giornata": 0, "rating": DR2_RATING_INITIAL}]
        for team in ratings
    }
    last_delta = {team: 0.0 for team in ratings}
    played_count = {team: 0 for team in ratings}

    if games_df is None or games_df.empty:
        return {
            "ratings": ratings, "history": history,
            "last_delta": last_delta, "played_count": played_count,
            "rounds_played": 0,
        }

    required = {"Girone", "Giornata", "Casa", "Trasferta", "Punti_Casa", "Punti_Trasferta", "Stato"}
    if not required.issubset(set(games_df.columns)):
        return {
            "ratings": ratings, "history": history,
            "last_delta": last_delta, "played_count": played_count,
            "rounds_played": 0,
        }

    played = games_df[
        games_df["Stato"].astype(str).str.strip().str.casefold().eq("giocata")
    ].copy()
    if played.empty:
        return {
            "ratings": ratings, "history": history,
            "last_delta": last_delta, "played_count": played_count,
            "rounds_played": 0,
        }

    played["_round"] = pd.to_numeric(played["Giornata"], errors="coerce")
    played["_home_score"] = pd.to_numeric(played["Punti_Casa"], errors="coerce")
    played["_away_score"] = pd.to_numeric(played["Punti_Trasferta"], errors="coerce")
    played = played.dropna(subset=["_round", "_home_score", "_away_score"])
    played = played[
        (played["_home_score"] >= 0)
        & (played["_away_score"] >= 0)
        & (played["_home_score"] != played["_away_score"])
    ]
    played = played.sort_values(
        by=["_round", "Girone", "Casa", "Trasferta"], kind="stable"
    )

    rounds = sorted(int(x) for x in played["_round"].unique())
    for round_no in rounds:
        round_games = played[played["_round"] == round_no]
        round_start_ratings = ratings.copy()
        round_deltas = {team: 0.0 for team in ratings}
        round_played = {team: 0 for team in ratings}

        for _, game in round_games.iterrows():
            group = str(game["Girone"])
            home = str(game["Casa"]).strip()
            away = str(game["Trasferta"]).strip()
            if home not in ratings or away not in ratings:
                continue
            if home not in teams_by_group.get(group, []) or away not in teams_by_group.get(group, []):
                continue

            score_home = int(game["_home_score"])
            score_away = int(game["_away_score"])
            expected_home = _dr2_expected_home(
                round_start_ratings[home], round_start_ratings[away]
            )
            actual_home = 1.0 if score_home > score_away else 0.0
            multiplier = _dr2_margin_multiplier(score_home, score_away)
            change = DR2_RATING_K * multiplier * (actual_home - expected_home)

            round_deltas[home] += change
            round_deltas[away] -= change
            round_played[home] += 1
            round_played[away] += 1

        for team, delta in round_deltas.items():
            if round_played[team]:
                ratings[team] = round_start_ratings[team] + delta
                last_delta[team] = delta
                played_count[team] += round_played[team]
                history[team].append({
                    "giornata": round_no,
                    "rating": round(ratings[team], 1),
                })

    return {
        "ratings": {team: round(value, 1) for team, value in ratings.items()},
        "history": history,
        "last_delta": {team: round(value, 1) for team, value in last_delta.items()},
        "played_count": played_count,
        "rounds_played": len(rounds),
    }


def _dr2_group_difficulty(rows: list[dict], rating_data: dict) -> dict:
    """
    Indice provvisorio di difficoltà competitiva interna.
    Non misura la qualità assoluta del girone: misura quanto è aperta
    la corsa alle posizioni alte sulla base dei Rating delle squadre attive.
    """
    ratings = rating_data.get("ratings", {})
    active = [r for r in rows if int(r.get("p", 0)) > 0]
    active.sort(
        key=lambda r: (
            -int(r.get("pts", 0)),
            -int(r.get("diff", 0)),
            -int(r.get("pf", 0)),
            str(r.get("squadra", "")),
        )
    )
    contenders = active[1:5]
    if len(contenders) < 2:
        return {"score": None, "stars": None, "label": "Dati ancora insufficienti"}

    contender_ratings = [
        float(ratings.get(r["squadra"], DR2_RATING_INITIAL))
        for r in contenders
    ]
    spread = max(contender_ratings) - min(contender_ratings)
    spread_score = max(0.0, 100.0 - min(250.0, spread) / 2.5)

    second_rating = float(ratings.get(active[1]["squadra"], DR2_RATING_INITIAL))
    fifth_rating = float(ratings.get(active[min(4, len(active) - 1)]["squadra"], DR2_RATING_INITIAL))
    gap_score = max(0.0, 100.0 - min(250.0, abs(second_rating - fifth_rating)) / 2.5)

    close_teams = sum(
        1 for r in active
        if abs(float(ratings.get(r["squadra"], DR2_RATING_INITIAL)) - second_rating) <= 100
    )
    density_score = min(100.0, close_teams / 4.0 * 100.0)

    score = round(0.45 * spread_score + 0.35 * gap_score + 0.20 * density_score)
    stars = max(1, min(5, int(math.ceil(score / 20.0))))
    return {
        "score": score,
        "stars": stars,
        "label": "Corsa playoff equilibrata" if score >= 60 else "Gerarchie relativamente definite",
        "active_teams": len(active),
    }


def _render_dr2_power_rating(girone: str, rows: list[dict], games_df: pd.DataFrame) -> None:
    """Mostra Rating, stelle, variazioni e andamento storico del girone."""
    rating_data = compute_dr2_power_ratings(games_df)
    ratings = rating_data["ratings"]
    deltas = rating_data["last_delta"]
    history = rating_data["history"]
    played_count = rating_data["played_count"]

    st.markdown("#### 🏀 DR2 Power Rating")
    st.caption(
        "Rating Elo adattato al basket • Base 1.500 • K=24 • Vantaggio casa=50 • "
        "aggiornamento simultaneo per giornata. Le stelle descrivono il Rating, non la posizione in classifica."
    )

    difficulty = _dr2_group_difficulty(rows, rating_data)
    col_strength, col_difficulty, col_rounds = st.columns(3)
    with col_strength:
        st.metric("Forza tecnica assoluta del girone", "N/D")
        st.caption("In attesa di partite intergirone: i gironi sono ancora statisticamente scollegati.")
    with col_difficulty:
        if difficulty["score"] is None:
            st.metric("Difficoltà competitiva", "N/D")
            st.caption(difficulty["label"])
        else:
            st.metric(
                "Difficoltà competitiva",
                f'{difficulty["score"]}/100',
                f'{_dr2_stars_text(difficulty["stars"])}',
            )
            st.caption(difficulty["label"] + " • indice provvisorio")
    with col_rounds:
        st.metric("Giornate con risultati", rating_data["rounds_played"])
        st.caption("Il Rating viene ricostruito dai tabellini salvati.")

    st.caption(
        "Indice difficoltà: 45% equilibrio dei Rating tra le squadre in zona playoff, "
        "35% distanza tra 2ª e 5ª in termini di Rating, 20% numero di squadre entro "
        "100 punti Rating dalla 2ª. Le stelle vanno da 1 (corsa meno equilibrata) a 5 "
        "(corsa molto equilibrata); il dato è provvisorio soprattutto nelle prime giornate."
    )
    st.info(
        "Con i soli incontri interni, ogni girone resta su una scala relativa autonoma: "
        "la media dei Rating rimane 1.500. Per questo non assegno ancora un punteggio "
        "di forza tecnica confrontabile tra Gironi A, B e C. I Rating delle squadre "
        "sono utili nel proprio girone, ma il confronto tra migliori terze è provvisorio "
        "finché non saranno disponibili incroci intergirone."
    )

    rating_rows = []
    # Ordine sportivo della tabella indipendente dal riordino manuale della classifica.
    ordered = sorted(
        rows,
        key=lambda r: (
            -int(r.get("pts", 0)),
            -int(r.get("diff", 0)),
            -int(r.get("pf", 0)),
            str(r.get("squadra", "")),
        ),
    )
    for position, row in enumerate(ordered, start=1):
        team = str(row["squadra"])
        value = float(ratings.get(team, DR2_RATING_INITIAL))
        delta = float(deltas.get(team, 0.0))
        rating_rows.append({
            "Pos.": position,
            "Squadra": team,
            "Rating": value,
            "Stelle": _dr2_stars_text(dr2_rating_stars(value)),
            "Δ ultima giornata": f"{delta:+.1f}" if played_count.get(team, 0) else "—",
            "Gare": int(played_count.get(team, 0)),
        })

    if rating_rows:
        st.dataframe(
            pd.DataFrame(rating_rows),
            hide_index=True,
            use_container_width=True,
            column_config={
                "Rating": st.column_config.NumberColumn(format="%.1f"),
            },
        )

    selected_team = st.selectbox(
        "Andamento Rating della squadra",
        [str(r["squadra"]) for r in ordered],
        key=f"dr2_rating_team_{girone}",
    )
    selected_history = history.get(selected_team, [])
    if len(selected_history) > 1:
        chart = pd.DataFrame(selected_history).rename(
            columns={"giornata": "Giornata", "rating": "Rating"}
        ).set_index("Giornata")
        st.line_chart(chart, use_container_width=True, height=220)
    else:
        st.caption("Lo storico apparirà dopo che la squadra avrà disputato almeno una partita valida.")

    st.caption(
        "Scala stelle squadre: <1.350 = ★ · 1.350–1.449 = ★★ · "
        "1.450–1.549 = ★★★ · 1.550–1.649 = ★★★★ · ≥1.650 = ★★★★★. "
        "La difficoltà competitiva è un indice interno provvisorio, non una previsione matematica della qualificazione."
    )


def compute_standings(girone: str, games_df: pd.DataFrame) -> list[dict]:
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

    return _apply_manual_standings_order(girone, ordered_rows)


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

        if games_df is not None:
            _render_dr2_power_rating(girone, rows, games_df)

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


def render_standings(
    girone: str,
    rows: list[dict],
    thirds_board: list[dict],
    logo_html_map: dict[str, str],
    games_df: pd.DataFrame | None = None,
) -> None:
    st.markdown(STANDINGS_CSS, unsafe_allow_html=True)
    playout_start = max(len(rows) - 3, 5)
    best_third = thirds_board[0] if thirds_board else None

    st.subheader(f"Classifica — {girone}")
    _render_standings_order_editor(girone, rows)
    st.caption("Clicca sul nome di una squadra per aprire la scheda squadra oppure passa sul quadratino W/L per i dettagli gara.")

    html = [
        '<div class="board-box" style="overflow-x:auto;">',
        '<div class="board-head" style="min-width:960px;">'
        '<div>POS</div><div>LOGO</div><div class="left">SQUADRA</div>'
        '<div>P</div><div>W</div><div>L</div>'
        '<div>PF/G</div><div>PS/G</div><div>CASA</div><div>TRASF</div><div>vs ≥50%</div>'
        '<div>DIFF</div><div>STREAK</div><div>PTS</div>'
        '</div>',
    ]

    for pos, r in enumerate(rows, start=1):
        row_cls = ""
        is_best_third = (
            pos == 3
            and best_third is not None
            and best_third["squadra"] == r["squadra"]
            and best_third["girone"] == girone
        )

        if pos == 1:
            html.append('<div class="zone-tag zone-promo">Promozione Diretta (1° Posto)</div>')
            row_cls = "row-promo"
        elif pos == 2 or is_best_third:
            label_po = "Play-off (Migliore Terza)" if is_best_third else "Play-off (2° Posto)"
            html.append(f'<div class="zone-tag zone-po">{label_po}</div>')
            row_cls = "row-po"
        elif pos == playout_start:
            html.append('<div class="zone-tag zone-pout">Play-out (Ultime 4)</div>')

        if pos >= playout_start:
            row_cls = "row-pout"

        if str(r["squadra"]).strip().upper() == HIGHLIGHT_TEAM.upper():
            row_cls = f"{row_cls} row-highlight-team".strip()

        diff_val = r["diff"]
        diff_str = f"+{diff_val}" if diff_val > 0 else str(diff_val)
        streak_html = _render_streak_html(r.get("streak_events", []))
        team_encoded = quote(str(r["squadra"]), safe="")
        logo_tag = logo_html_map.get(f"board::{r['squadra']}", '<div class="b-pos">🏀</div>')
        casa_rec = f"{r.get('home_w', 0)}-{r.get('home_l', 0)}"
        trasf_rec = f"{r.get('away_w', 0)}-{r.get('away_l', 0)}"
        vs50_rec = f"{r.get('vs50_w', 0)}-{r.get('vs50_l', 0)}"

        html.append(
            f'<div class="board-row {row_cls}" style="min-width:960px;">'
            f'<div class="b-pos">{pos}</div>'
            f'<div><a href="?team={team_encoded}" target="_self">{logo_tag}</a></div>'
            f'<div><a class="team-link" href="?team={team_encoded}" target="_self">{r["squadra"]}</a></div>'
            f'<div class="b-val">{r["p"]}</div>'
            f'<div class="b-val">{r["w"]}</div>'
            f'<div class="b-val">{r["l"]}</div>'
            f'<div class="b-val" style="color:#4ade80;">{r.get("pf_g", 0.0):.1f}</div>'
            f'<div class="b-val" style="color:#fca5a5;">{r.get("ps_g", 0.0):.1f}</div>'
            f'<div class="b-val">{casa_rec}</div>'
            f'<div class="b-val">{trasf_rec}</div>'
            f'<div class="b-val" style="color:#93c5fd;">{vs50_rec}</div>'
            f'<div class="b-val">{diff_str}</div>'
            f'<div style="text-align:center;">{streak_html}</div>'
            f'<div class="b-pts">{r["pts"]}</div>'
            f'</div>'
        )

    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)

    _render_league_level_panel(girone, rows, logo_html_map, games_df=games_df)

    if thirds_board:
        st.subheader("Mini-Classifica Terze Classificate (Migliore Terza ai Play-off)")
        st.caption(
            "* Rating indicativo: i gironi non sono ancora collegati da partite intergirone, "
            "quindi i valori non costituiscono ancora un confronto assoluto affidabile. "
            "La qualificazione ufficiale continua a seguire i criteri della classifica."
        )
        third_rating_map = (
            compute_dr2_power_ratings(games_df)["ratings"] if games_df is not None else {}
        )
        t_html = [
            '<div class="board-box">',
            '<div class="board-head board-head-thirds">'
            '<div>#</div><div>LOGO</div><div class="left">TERZA CLASSIFICATA</div>'
            '<div>P</div><div>W</div><div>L</div><div>DIFF</div><div>RATING*</div><div>STREAK</div><div>PTS</div>'
            '</div>',
        ]
        for idx, t in enumerate(thirds_board, start=1):
            qual = idx == 1
            r_cls = "row-qual" if qual else "row-out"
            badge = '<span class="badge-ok">PLAY-OFF</span>' if qual else '<span class="badge-no">FUORI</span>'
            diff_val = t["diff"]
            diff_str = f"+{diff_val}" if diff_val > 0 else str(diff_val)
            streak_html = _render_streak_html(t.get("streak_events", []))
            team_encoded = quote(str(t["squadra"]), safe="")
            logo_tag = logo_html_map.get(f"board::{t['squadra']}", '<div class="b-pos">🏀</div>')

            t_html.append(
                f'<div class="board-row board-row-thirds {r_cls}">'
                f'<div class="b-pos">{idx}</div>'
                f'<div><a href="?team={team_encoded}" target="_self">{logo_tag}</a></div>'
                f'<div>'
                f'<a class="team-link" href="?team={team_encoded}" target="_self">{t["squadra"]}</a>'
                f'<div class="b-sub">{t["girone"]}{badge}</div>'
                f'</div>'
                f'<div class="b-val">{t["p"]}</div>'
                f'<div class="b-val">{t["w"]}</div>'
                f'<div class="b-val">{t["l"]}</div>'
                f'<div class="b-val">{diff_str}</div>'
                f'<div class="b-val">{third_rating_map.get(t["squadra"], DR2_RATING_INITIAL):.1f}</div>'
                f'<div style="text-align:center;">{streak_html}</div>'
                f'<div class="b-pts">{t["pts"]}</div>'
                '</div>'
            )
        t_html.append("</div>")
        st.markdown("".join(t_html), unsafe_allow_html=True)


def render_teams_grid(girone: str, games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:
    st.markdown(TEAMS_GRID_CSS, unsafe_allow_html=True)
    st.subheader(f"Squadre — {girone}")
    st.caption("Clicca su uno dei riquadri squadra per aprire la scheda completa con statistiche, calendario e tabellini.")

    board = compute_standings(girone, games_df)
    pos_map = {r["squadra"]: idx for idx, r in enumerate(board, start=1)}
    stats_map = {r["squadra"]: r for r in board}
    teams_list = sorted(GIRONI_TEAMS.get(girone, []), key=lambda x: x["squadra"])

    row_slices = [
        ("teams-row-4", teams_list[0:4]),
        ("teams-row-4", teams_list[4:8]),
        ("teams-row-3", teams_list[8:11]),
    ]

    for row_cls, chunk in row_slices:
        if not chunk:
            continue
        cards_html = [f'<div class="{row_cls}">']
        for item in chunk:
            sq = item["squadra"]
            sq_enc = quote(sq, safe="")
            st_row = stats_map.get(sq, {"pts": 0, "p": 0, "w": 0, "l": 0, "diff": 0, "streak_events": []})
            pos_val = pos_map.get(sq, "-")
            pts_val = int(st_row.get("pts", 0))
            p_val = int(st_row.get("p", 0))
            w_val = int(st_row.get("w", 0))
            l_val = int(st_row.get("l", 0))
            diff_val = int(st_row.get("diff", 0))
            if diff_val > 0:
                diff_html = f'<span class="ts-diff-pos">+{diff_val}</span>'
            elif diff_val < 0:
                diff_html = f'<span class="ts-diff-neg">{diff_val}</span>'
            else:
                diff_html = '<span class="ts-diff-zero">0</span>'

            logo_src = logo_html_map.get(f"raw_src::{sq}", "")
            watermark_html = f'<img class="ts-watermark" src="{logo_src}" alt="" />' if logo_src else ""
            logo_inner = (
                f'<img src="{logo_src}" alt="{sq}" loading="lazy" />'
                if logo_src
                else '<span style="font-size:48px;">🏀</span>'
            )

            events = st_row.get("streak_events", [])[-5:]
            if events:
                pills = "".join(
                    f'<span class="{"ts-mini-w" if e["res"] == "W" else "ts-mini-l"}">{e["res"]}</span>'
                    for e in events
                )
            else:
                pills = '<span class="ts-mini-none">Nessuna gara giocata</span>'

            sq_pal = _get_team_palette(sq)
            sq_card_style = (
                f'style="background:radial-gradient(circle at 50% 34%, {_rgba(sq_pal["rich_main"], 0.38)} 0%, rgba(13, 29, 52, 0.96) 58%, #091323 100%);'
                f'border-color:{_rgba(sq_pal["visible_main"], 0.45)};"'
            )

            cards_html.append(
                f'<a class="team-tile-link" href="?team={sq_enc}" target="_self">'
                f'<div class="team-square-card" {sq_card_style}>'
                f'{watermark_html}'
                f'<div class="ts-top-row">'
                f'<span class="ts-pos-pill">#{pos_val} CLASSIFICA</span>'
                f'<span class="ts-pts-pill">{pts_val} PT</span>'
                f'</div>'
                f'<div class="ts-logo-stage">'
                f'<div class="ts-logo-box">{logo_inner}</div>'
                f'</div>'
                f'<div class="ts-bottom-panel">'
                f'<div class="ts-metrics-row">'
                f'<span>{p_val}G • <span class="ts-rec-w">{w_val}V</span> - <span class="ts-rec-l">{l_val}P</span></span>'
                f'<span>DIFF {diff_html}</span>'
                f'</div>'
                f'<div class="ts-streak-pills">{pills}</div>'
                f'</div>'
                f'</div>'
                f'<div class="ts-caption-below">{sq}</div>'
                f'</a>'
            )
        cards_html.append("</div>")
        st.markdown("".join(cards_html), unsafe_allow_html=True)


def build_round_html(
    round_num: int,
    round_games: pd.DataFrame,
    logo_html_map: dict[str, str],
    is_ritorno: bool = False,
    girone_label: str = "DR2 Puglia",
) -> str:
    display_num = round_num - 11 if is_ritorno and round_num > 11 else round_num
    phase_label = "RITORNO" if is_ritorno else "ANDATA"

    parts = [
        '<div class="cal-board">',
        '<div class="cal-board-head">'
        '<div class="c-left">GIORNATA</div>'
        '<div class="c-right">SQUADRA DI CASA</div>'
        '<div class="c-center">RISULTATO</div>'
        '<div class="c-left">SQUADRA OSPITE</div>'
        "</div>",
    ]

    if round_games.empty:
        parts.append(
            '<div class="cal-row-card">'
            f'<div class="cal-round-col"><div class="cal-round-num">{display_num}ª Giornata • {phase_label}</div><div class="cal-round-date">—</div></div>'
            '<div class="cal-side-home"><span class="cal-side-name">Nessuna gara</span></div>'
            '<div class="cal-score-box"><div class="cal-score-line cal-pts-vs">-</div></div>'
            '<div class="cal-side-away"><span class="cal-side-name">corrispondente ai filtri</span></div>'
            "</div>"
        )
    else:
        for g in round_games.itertuples(index=False):
            gid_encoded = quote(str(g.ID_Partita), safe="")
            is_played = str(g.Stato).strip().lower() == "giocata"

            tokens = str(g.Data).strip().split()
            if len(tokens) >= 3:
                date_str, time_str = tokens[1], tokens[2]
            elif len(tokens) == 2:
                date_str, time_str = tokens[0], tokens[1]
            else:
                date_str, time_str = str(g.Data).strip(), ""

            home_name = str(g.Casa)
            away_name = str(g.Trasferta)
            home_pts = int(g.Punti_Casa)
            away_pts = int(g.Punti_Trasferta)

            h_logo_src = logo_html_map.get(f"raw_src::{home_name}", "")
            a_logo_src = logo_html_map.get(f"raw_src::{away_name}", "")
            h_logo = f'<img class="cal-side-logo" src="{h_logo_src}" alt="" loading="lazy" />' if h_logo_src else "🏀"
            a_logo = f'<img class="cal-side-logo" src="{a_logo_src}" alt="" loading="lazy" />' if a_logo_src else "🏀"

            if is_played:
                h_win = home_pts > away_pts
                a_win = away_pts > home_pts
                h_cls = "cal-pts-win" if h_win else "cal-pts-lose"
                a_cls = "cal-pts-win" if a_win else "cal-pts-lose"
                score_html = (
                    f'<div class="cal-score-line">'
                    f'<span class="{h_cls}">{home_pts}</span>'
                    f'<span style="color:#64748b;margin:0 3px;">-</span>'
                    f'<span class="{a_cls}">{away_pts}</span>'
                    f"</div>"
                    f'<div class="cal-state-sub done">CONCLUSA</div>'
                )
            else:
                h_win = False
                a_win = False
                sub_txt = time_str if time_str else "DA GIOCARE"
                score_html = (
                    '<div class="cal-score-line cal-pts-vs">VS</div>'
                    f'<div class="cal-state-sub todo">{sub_txt}</div>'
                )

            parts.append(
                f'<a class="cal-row-link" href="?match={gid_encoded}" target="_self">'
                '<div class="cal-row-card">'
                '<div class="cal-round-col">'
                f'<div class="cal-round-league">{girone_label}</div>'
                f'<div class="cal-round-num">{display_num}ª Giornata • {phase_label}</div>'
                f'<div class="cal-round-date">{date_str}</div>'
                "</div>"
                '<div class="cal-side-home">'
                f'<span class="cal-side-name {"win" if h_win else ""}">{home_name}</span>'
                f"{h_logo}"
                "</div>"
                f'<div class="cal-score-box">{score_html}</div>'
                '<div class="cal-side-away">'
                f"{a_logo}"
                f'<span class="cal-side-name {"win" if a_win else ""}">{away_name}</span>'
                "</div>"
                "</div>"
                "</a>"
            )

    parts.append("</div>")
    return "".join(parts)


def _fmt_pct(made: int, att: int) -> str:
    if att <= 0:
        return "0"
    val = (made / att) * 100.0
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.1f}"


def _parse_minutes_to_int(min_str: str) -> int:
    s = str(min_str or "").strip()
    if not s or s == "-":
        return 0
    if ":" in s:
        try:
            m_part, s_part = s.split(":", 1)
            return int(float(m_part)) + (1 if int(float(s_part)) >= 30 else 0)
        except Exception:
            return 0
    try:
        return int(float(s))
    except Exception:
        return 0


def _parse_minutes_to_seconds(min_str: str) -> int:
    s = str(min_str or "").strip()
    if not s or s in ("-", "0"):
        return 0
    if ":" in s:
        try:
            m_part, s_part = s.split(":", 1)
            return int(float(m_part)) * 60 + int(float(s_part))
        except Exception:
            return 0
    try:
        return int(float(s)) * 60
    except Exception:
        return 0


def _extract_surname(full_name: str) -> str:
    cleaned = re.sub(r"\s*\(N\.E\.\)\s*$", "", str(full_name or ""), flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"^\s*#?(00|\d{1,2})\s*[-–.]?\s*", "", cleaned).strip()
    if not cleaned:
        return ""
    parts = cleaned.split()
    if len(parts) == 1:
        return parts[0]
    if len(parts[-1]) <= 2 and len(parts[0]) > 2:
        return parts[0]
    return parts[-1]


def _normalize_player_rows(rows: list | None) -> list[dict]:
    if not isinstance(rows, list):
        return []
    out: list[dict] = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        name = str(item.get("Giocatore", "")).strip()
        if not name:
            continue

        pts_val = item.get("PUN", item.get("PTS", 0))
        t2_r_val = item.get("2PT_R", item.get("2PT", 0))
        t2_t_val = item.get("2PT_T", max(int(pd.to_numeric(t2_r_val, errors="coerce") or 0), 0))
        t3_r_val = item.get("3PT_R", item.get("3PT", 0))
        t3_t_val = item.get("3PT_T", max(int(pd.to_numeric(t3_r_val, errors="coerce") or 0), 0))
        tl_r_val = item.get("TL_R", 0)
        tl_sbag_val = item.get("TL_SBAG", 0)
        tl_t_val = item.get(
            "TL_T",
            int(pd.to_numeric(tl_r_val, errors="coerce") or 0) + int(pd.to_numeric(tl_sbag_val, errors="coerce") or 0),
        )
        fc_val = item.get("F_C", item.get("FALLI", 0))
        sf_val = item.get("SF", item.get("QUINTETTO", False))
        num_val = _extract_jersey_number(name, item.get("NUM", None))

        eff_raw = item.get("EFF", item.get("VAL", 0))
        pm_raw = item.get("PM", item.get("OER", 0))

        out.append(
            {
                "Giocatore": name,
                "NUM": num_val,
                "PUN": int(pd.to_numeric(pts_val, errors="coerce") or 0),
                "MIN": str(item.get("MIN", "0") or "0").strip(),
                "SF": bool(sf_val),
                "F_C": int(pd.to_numeric(fc_val, errors="coerce") or 0),
                "F_S": int(pd.to_numeric(item.get("F_S", 0), errors="coerce") or 0),
                "2PT_R": int(pd.to_numeric(t2_r_val, errors="coerce") or 0),
                "2PT_T": int(pd.to_numeric(t2_t_val, errors="coerce") or 0),
                "SC": int(pd.to_numeric(item.get("SC", 0), errors="coerce") or 0),
                "3PT_R": int(pd.to_numeric(t3_r_val, errors="coerce") or 0),
                "3PT_T": int(pd.to_numeric(t3_t_val, errors="coerce") or 0),
                "TL_R": int(pd.to_numeric(tl_r_val, errors="coerce") or 0),
                "TL_T": int(pd.to_numeric(tl_t_val, errors="coerce") or 0),
                "RIM_O": int(pd.to_numeric(item.get("RIM_O", 0), errors="coerce") or 0),
                "RIM_D": int(pd.to_numeric(item.get("RIM_D", 0), errors="coerce") or 0),
                "ST_D": int(pd.to_numeric(item.get("ST_D", 0), errors="coerce") or 0),
                "ST_S": int(pd.to_numeric(item.get("ST_S", 0), errors="coerce") or 0),
                "PAL_P": int(pd.to_numeric(item.get("PAL_P", 0), errors="coerce") or 0),
                "PAL_R": int(pd.to_numeric(item.get("PAL_R", 0), errors="coerce") or 0),
                "ASS": int(pd.to_numeric(item.get("ASS", 0), errors="coerce") or 0),
                "EFF": int(pd.to_numeric(eff_raw, errors="coerce") or 0),
                "PM": int(round(float(pd.to_numeric(pm_raw, errors="coerce") or 0))),
            }
        )
    return out


def _get_match_detail(match_id: str) -> dict:
    store = st.session_state.setdefault("match_details_store", {})
    raw = store.get(match_id)
    if isinstance(raw, dict):
        qh = list(raw.get("quarters_home", [0, 0, 0, 0]))[:4]
        qa = list(raw.get("quarters_away", [0, 0, 0, 0]))[:4]
        while len(qh) < 4:
            qh.append(0)
        while len(qa) < 4:
            qa.append(0)
        return {
            "coach_home": str(raw.get("coach_home", "") or ""),
            "coach_away": str(raw.get("coach_away", "") or ""),
            "quarters_home": [int(x) for x in qh],
            "quarters_away": [int(x) for x in qa],
            "ot_home": int(raw.get("ot_home", 0) or 0),
            "ot_away": int(raw.get("ot_away", 0) or 0),
            "home_players": _normalize_player_rows(raw.get("home_players")),
            "away_players": _normalize_player_rows(raw.get("away_players")),
            "notes": str(raw.get("notes", "") or ""),
        }
    return {
        "coach_home": "",
        "coach_away": "",
        "quarters_home": [0, 0, 0, 0],
        "quarters_away": [0, 0, 0, 0],
        "ot_home": 0,
        "ot_away": 0,
        "home_players": [],
        "away_players": [],
        "notes": "",
    }


def _get_team_known_roster(team_name: str, games_df: pd.DataFrame) -> list[dict]:
    """Ricava l'elenco unico dei giocatori già inseriti nei tabellini della squadra (preservando '0' e '00')."""
    roster_map: dict[str, dict] = {}
    team_games = games_df[
        (games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name)
    ].sort_values(by=["Giornata", "ID_Partita"])
    for g in team_games.itertuples(index=False):
        gid = str(g.ID_Partita)
        det = _get_match_detail(gid)
        plist = det["home_players"] if str(g.Casa) == team_name else det["away_players"]
        for p in plist:
            pname = str(p.get("Giocatore", "")).strip()
            if not pname:
                continue
            key = pname.lower()
            j_num = _normalize_jersey_str(p.get("NUM"), pname)
            if key not in roster_map:
                roster_map[key] = {"Giocatore": pname, "NUM": j_num}
            else:
                roster_map[key]["Giocatore"] = pname
                if j_num != "":
                    roster_map[key]["NUM"] = j_num

    return sorted(
        roster_map.values(),
        key=lambda x: (_jersey_sort_key(x.get("NUM")), str(x.get("Giocatore", "")).lower()),
    )


def _players_to_editor_df(player_list: list[dict], full_stats: bool = True, min_rows: int = 8) -> pd.DataFrame:
    rows = _normalize_player_rows(player_list)
    while len(rows) < min_rows:
        rows.append(_p_row(""))
    df = pd.DataFrame(rows)
    df["NUM"] = df["NUM"].apply(lambda x: _normalize_jersey_str(x))
    if full_stats:
        front_cols = ["NUM", "Giocatore"]
        rest_cols = [c for c in df.columns if c not in front_cols and c not in ("SC", "ASS")]
        return df[front_cols + rest_cols]
    compact_cols = ["NUM", "Giocatore", "PUN", "MIN", "SF", "F_C", "2PT_R", "3PT_R", "TL_R", "TL_T"]
    return df[compact_cols]


def _editor_df_to_players(df: pd.DataFrame, existing_players: list[dict] | None = None) -> list[dict]:
    if df is None or df.empty:
        return []
    existing_by_name = {
        str(p.get("Giocatore", "")).strip().lower(): p
        for p in _normalize_player_rows(existing_players)
    }
    out: list[dict] = []
    for row_dict in df.to_dict(orient="records"):
        name = str(row_dict.get("Giocatore", "") or "").strip()
        if not name:
            continue
        prev = existing_by_name.get(name.lower(), {})

        def _val(col: str, default=0):
            if col in row_dict and row_dict[col] is not None and not (isinstance(row_dict[col], float) and pd.isna(row_dict[col])):
                return row_dict[col]
            return prev.get(col, default)

        r2_val = int(pd.to_numeric(_val("2PT_R", 0), errors="coerce") or 0)
        t2_val = int(pd.to_numeric(_val("2PT_T", r2_val), errors="coerce") or 0)
        if t2_val < r2_val:
            t2_val = r2_val

        r3_val = int(pd.to_numeric(_val("3PT_R", 0), errors="coerce") or 0)
        t3_val = int(pd.to_numeric(_val("3PT_T", r3_val), errors="coerce") or 0)
        if t3_val < r3_val:
            t3_val = r3_val

        tl_r_val = int(pd.to_numeric(_val("TL_R", 0), errors="coerce") or 0)
        tl_t_val = int(pd.to_numeric(_val("TL_T", tl_r_val), errors="coerce") or 0)
        if tl_t_val < tl_r_val:
            tl_t_val = tl_r_val

        raw_num = row_dict.get("NUM", None)
        norm_num = _normalize_jersey_str(raw_num, name)
        if norm_num == "" and prev.get("NUM") is not None:
            norm_num = _normalize_jersey_str(prev.get("NUM"), name)

        sf_raw = _val("SF", False)
        sf_bool = False if (sf_raw is None or (isinstance(sf_raw, float) and pd.isna(sf_raw))) else bool(sf_raw)

        out.append(
            _p_row(
                giocatore=name,
                numero=norm_num,
                pts=int(pd.to_numeric(_val("PUN", 0), errors="coerce") or 0),
                minuti=str(_val("MIN", "0") or "0").strip(),
                sf=sf_bool,
                falli_c=int(pd.to_numeric(_val("F_C", 0), errors="coerce") or 0),
                falli_s=int(pd.to_numeric(_val("F_S", 0), errors="coerce") or 0),
                t2_r=r2_val,
                t2_t=t2_val,
                sc=int(pd.to_numeric(_val("SC", 0), errors="coerce") or 0),
                t3_r=r3_val,
                t3_t=t3_val,
                tl_r=tl_r_val,
                tl_t=tl_t_val,
                rim_o=int(pd.to_numeric(_val("RIM_O", 0), errors="coerce") or 0),
                rim_d=int(pd.to_numeric(_val("RIM_D", 0), errors="coerce") or 0),
                st_d=int(pd.to_numeric(_val("ST_D", 0), errors="coerce") or 0),
                st_s=int(pd.to_numeric(_val("ST_S", 0), errors="coerce") or 0),
                pal_p=int(pd.to_numeric(_val("PAL_P", 0), errors="coerce") or 0),
                pal_r=int(pd.to_numeric(_val("PAL_R", 0), errors="coerce") or 0),
                ass=int(pd.to_numeric(_val("ASS", 0), errors="coerce") or 0),
                eff=int(pd.to_numeric(_val("EFF", 0), errors="coerce") or 0),
                plus_minus=int(round(float(pd.to_numeric(_val("PM", 0), errors="coerce") or 0))),
            )
        )
    return out


def _sort_boxscore_players(players: list[dict], sort_stat: str = "Ordine originale", descending: bool = True) -> list[dict]:
    if not players or sort_stat == "Ordine originale":
        return players

    def _num_sort_val(p: dict) -> float:
        j = _normalize_jersey_str(p.get("NUM"))
        if j == "":
            return -99.0 if descending else 999999.0
        if j == "0":
            return -0.5
        if j == "00":
            return 0.0
        try:
            return float(int(j))
        except ValueError:
            return -99.0 if descending else 999999.0

    def _pct_val(made: int, att: int) -> float:
        return (made / att * 100.0) if att > 0 else -1.0

    key_map = {
        "Numero maglia (NUM)": _num_sort_val,
        "Giocatore (A-Z)": lambda p: str(p.get("Giocatore", "")).lower(),
        "Punti (PUN)": lambda p: int(p.get("PUN", 0)),
        "Minuti (MIN)": lambda p: _parse_minutes_to_int(str(p.get("MIN", "0"))),
        "Falli commessi (F_C)": lambda p: int(p.get("F_C", 0)),
        "Falli subiti (F_S)": lambda p: int(p.get("F_S", 0)),
        "Tiri da 2 segnati (2PT R)": lambda p: int(p.get("2PT_R", 0)),
        "Tiri da 2 tentati (2PT T)": lambda p: int(p.get("2PT_T", 0)),
        "Tiri da 2 % (2PT %)": lambda p: _pct_val(int(p.get("2PT_R", 0)), int(p.get("2PT_T", 0))),
        "Tiri da 3 segnati (3PT R)": lambda p: int(p.get("3PT_R", 0)),
        "Tiri da 3 tentati (3PT T)": lambda p: int(p.get("3PT_T", 0)),
        "Tiri da 3 % (3PT %)": lambda p: _pct_val(int(p.get("3PT_R", 0)), int(p.get("3PT_T", 0))),
        "Tiri liberi segnati (TL R)": lambda p: int(p.get("TL_R", 0)),
        "Tiri liberi tentati (TL T)": lambda p: int(p.get("TL_T", 0)),
        "Tiri liberi % (TL %)": lambda p: _pct_val(int(p.get("TL_R", 0)), int(p.get("TL_T", 0))),
        "Rimbalzi offensivi (RIM O)": lambda p: int(p.get("RIM_O", 0)),
        "Rimbalzi difensivi (RIM D)": lambda p: int(p.get("RIM_D", 0)),
        "Rimbalzi totali (RIM TOT)": lambda p: int(p.get("RIM_O", 0)) + int(p.get("RIM_D", 0)),
        "Stoppate date (ST D)": lambda p: int(p.get("ST_D", 0)),
        "Stoppate subite (ST S)": lambda p: int(p.get("ST_S", 0)),
        "Palle perse (PAL P)": lambda p: int(p.get("PAL_P", 0)),
        "Palle recuperate (PAL R)": lambda p: int(p.get("PAL_R", 0)),
        "Efficienza (EFF)": lambda p: int(p.get("EFF", 0)),
        "Plus/Minus (+/-)": lambda p: int(p.get("PM", 0)),
    }

    key_fn = key_map.get(sort_stat)
    if key_fn is None:
        return players
    return sorted(players, key=key_fn, reverse=descending)


def render_lba_boxscore(
    team_name: str,
    coach_name: str,
    players: list[dict],
    logo_html_map: dict[str, str],
    full_stats: bool = True,
    sort_stat: str = "Ordine originale",
    sort_desc: bool = True,
) -> None:
    norm_players = _sort_boxscore_players(_normalize_player_rows(players), sort_stat=sort_stat, descending=sort_desc)
    logo_tag = logo_html_map.get(
        f"lba::{team_name}",
        '<div class="lba-team-logo" style="display:flex;align-items:center;justify-content:center;font-size:22px;">🏀</div>',
    )
    allenatore_txt = coach_name.strip() if coach_name.strip() else "—"
    badge_txt = "STATISTICHE DETTAGLIATE" if full_stats else "TABELLINO ESSENZIALE"
    table_cls = "lba-box full-stats" if full_stats else "lba-box compact-stats"

    if full_stats:
        header_html = (
            "<tr>"
            '<th class="grp-empty" colspan="4"></th>'
            '<th class="grp-hdr" colspan="2">FALLI</th>'
            '<th class="grp-hdr" colspan="3">TIRI DA 2</th>'
            '<th class="grp-hdr" colspan="3">TIRI DA 3</th>'
            '<th class="grp-hdr" colspan="3">TIRI LIBERI</th>'
            '<th class="grp-hdr" colspan="3">RIMBALZI</th>'
            '<th class="grp-hdr" colspan="2">STOPPATE</th>'
            '<th class="grp-hdr" colspan="2">PALLE</th>'
            '<th class="grp-hdr" colspan="2">INDICI</th>'
            "</tr>"
            "<tr>"
            '<th class="sub-hdr left-col">GIOCATORE</th>'
            '<th class="sub-hdr pts-col">PUN</th>'
            '<th class="sub-hdr">MIN</th>'
            '<th class="sub-hdr">SF</th>'
            '<th class="sub-hdr">C</th>'
            '<th class="sub-hdr">S</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">T</th>'
            '<th class="sub-hdr pts-col">%</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">T</th>'
            '<th class="sub-hdr pts-col">%</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">T</th>'
            '<th class="sub-hdr pts-col">%</th>'
            '<th class="sub-hdr">O</th>'
            '<th class="sub-hdr">D</th>'
            '<th class="sub-hdr">T</th>'
            '<th class="sub-hdr">D</th>'
            '<th class="sub-hdr">S</th>'
            '<th class="sub-hdr">P</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">EFF</th>'
            '<th class="sub-hdr">+/-</th>'
            "</tr>"
        )
    else:
        header_html = (
            "<tr>"
            '<th class="grp-empty" colspan="4"></th>'
            '<th class="grp-hdr" colspan="1">FALLI</th>'
            '<th class="grp-hdr" colspan="1">TIRI DA 2</th>'
            '<th class="grp-hdr" colspan="1">TIRI DA 3</th>'
            '<th class="grp-hdr" colspan="3">TIRI LIBERI</th>'
            "</tr>"
            "<tr>"
            '<th class="sub-hdr left-col">GIOCATORE</th>'
            '<th class="sub-hdr pts-col">PUN</th>'
            '<th class="sub-hdr">MIN</th>'
            '<th class="sub-hdr">SF</th>'
            '<th class="sub-hdr">C</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">R</th>'
            '<th class="sub-hdr">T</th>'
            '<th class="sub-hdr pts-col">%</th>'
            "</tr>"
        )

    rows_html: list[str] = []
    tot_pun = tot_min = tot_fc = tot_fs = 0
    tot_2r = tot_2t = tot_3r = tot_3t = tot_tlr = tot_tlt = 0
    tot_ro = tot_rd = tot_std = tot_sts = tot_pp = tot_pr = tot_eff = 0

    for p in norm_players:
        pun = p["PUN"]
        min_s = p["MIN"] if p["MIN"] else "0"
        sf_mark = "✓" if p["SF"] else ""
        fc, fs = p["F_C"], p["F_S"]
        r2, t2 = p["2PT_R"], p["2PT_T"]
        r3, t3 = p["3PT_R"], p["3PT_T"]
        tlr, tlt = p["TL_R"], p["TL_T"]
        ro, rd = p["RIM_O"], p["RIM_D"]
        rt = ro + rd
        std, sts = p["ST_D"], p["ST_S"]
        pp, pr = p["PAL_P"], p["PAL_R"]
        eff_v = p["EFF"]
        pm_v = p["PM"]
        pm_str = _format_plus_minus(pm_v)
        pm_cls = "pm-pos" if pm_v > 0 else ("pm-neg" if pm_v < 0 else "")

        tot_pun += pun
        tot_min += _parse_minutes_to_int(min_s)
        tot_fc += fc
        tot_fs += fs
        tot_2r += r2
        tot_2t += t2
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
        tot_eff += eff_v

        j_disp = _format_jersey_display(p.get("NUM"), empty_placeholder="")
        num_badge = f'<span class="num-badge">{j_disp}</span>' if j_disp else ""
        safe_name = html_lib.escape(p["Giocatore"])
        player_url = f"?team={quote(str(team_name), safe='')}&player={quote(str(p['Giocatore']), safe='')}"
        player_cell = (
            f'<td class="player-name">{num_badge}'
            f'<a class="tp-player-link" href="{player_url}" target="_self">{safe_name}</a></td>'
        )

        if full_stats:
            rows_html.append(
                "<tr>"
                f"{player_cell}"
                f'<td class="pts-val">{pun}</td>'
                f"<td>{min_s}</td>"
                f'<td class="sf-check">{sf_mark}</td>'
                f"<td>{fc}</td>"
                f"<td>{fs}</td>"
                f"<td>{r2}</td>"
                f"<td>{t2}</td>"
                f'<td class="pct-val">{_fmt_pct(r2, t2)}</td>'
                f"<td>{r3}</td>"
                f"<td>{t3}</td>"
                f'<td class="pct-val">{_fmt_pct(r3, t3)}</td>'
                f"<td>{tlr}</td>"
                f"<td>{tlt}</td>"
                f'<td class="pct-val">{_fmt_pct(tlr, tlt)}</td>'
                f"<td>{ro}</td>"
                f"<td>{rd}</td>"
                f"<td>{rt}</td>"
                f"<td>{std}</td>"
                f"<td>{sts}</td>"
                f"<td>{pp}</td>"
                f"<td>{pr}</td>"
                f"<td>{eff_v}</td>"
                f'<td class="{pm_cls}">{pm_str}</td>'
                "</tr>"
            )
        else:
            rows_html.append(
                "<tr>"
                f"{player_cell}"
                f'<td class="pts-val">{pun}</td>'
                f"<td>{min_s}</td>"
                f'<td class="sf-check">{sf_mark}</td>'
                f"<td>{fc}</td>"
                f"<td>{r2}</td>"
                f"<td>{r3}</td>"
                f"<td>{tlr}</td>"
                f"<td>{tlt}</td>"
                f'<td class="pct-val">{_fmt_pct(tlr, tlt)}</td>'
                "</tr>"
            )

    if full_stats:
        total_row_html = (
            '<tr class="total-row">'
            '<td class="player-name">Totale</td>'
            f'<td class="pts-val">{tot_pun}</td>'
            f"<td>{tot_min}</td>"
            "<td></td>"
            f"<td>{tot_fc}</td>"
            f"<td>{tot_fs}</td>"
            f"<td>{tot_2r}</td>"
            f"<td>{tot_2t}</td>"
            f'<td class="pct-val">{_fmt_pct(tot_2r, tot_2t)}</td>'
            f"<td>{tot_3r}</td>"
            f"<td>{tot_3t}</td>"
            f'<td class="pct-val">{_fmt_pct(tot_3r, tot_3t)}</td>'
            f"<td>{tot_tlr}</td>"
            f"<td>{tot_tlt}</td>"
            f'<td class="pct-val">{_fmt_pct(tot_tlr, tot_tlt)}</td>'
            f"<td>{tot_ro}</td>"
            f"<td>{tot_rd}</td>"
            f"<td>{tot_ro + tot_rd}</td>"
            f"<td>{tot_std}</td>"
            f"<td>{tot_sts}</td>"
            f"<td>{tot_pp}</td>"
            f"<td>{tot_pr}</td>"
            f"<td>{tot_eff}</td>"
            "<td>—</td>"
            "</tr>"
        )
    else:
        total_row_html = (
            '<tr class="total-row">'
            '<td class="player-name">Totale</td>'
            f'<td class="pts-val">{tot_pun}</td>'
            f"<td>{tot_min}</td>"
            "<td></td>"
            f"<td>{tot_fc}</td>"
            f"<td>{tot_2r}</td>"
            f"<td>{tot_3r}</td>"
            f"<td>{tot_tlr}</td>"
            f"<td>{tot_tlt}</td>"
            f'<td class="pct-val">{_fmt_pct(tot_tlr, tot_tlt)}</td>'
            "</tr>"
        )

    body_content = "".join(rows_html) + total_row_html if rows_html else (
        f'<tr><td colspan="{"24" if full_stats else "10"}" style="padding:16px;color:#64748b;font-weight:700;">'
        "Nessun dato individuale inserito per questa squadra.</td></tr>"
    )

    box_html = (
        '<div class="lba-box-card">'
        '<div class="lba-team-banner">'
        f'<div class="lba-banner-left">{logo_tag}'
        f'<div><div class="lba-team-title">{team_name}</div>'
        f'<div class="lba-team-coach">Allenatore: {allenatore_txt}</div></div></div>'
        f'<span class="lba-tag-pill">{badge_txt}</span>'
        "</div>"
        '<div class="lba-table-wrap">'
        f'<table class="{table_cls}">'
        f"<thead>{header_html}</thead>"
        f"<tbody>{body_content}</tbody>"
        "</table>"
        "</div>"
        "</div>"
    )
    st.markdown(box_html, unsafe_allow_html=True)


def _select_starting_five(players: list[dict]) -> list[dict]:
    norm = _normalize_player_rows(players)
    if not norm:
        return []
    starters = [p for p in norm if p.get("SF")]
    if len(starters) >= 5:
        return starters[:5]
    chosen_names = {p["Giocatore"] for p in starters}
    remaining = sorted(
        [p for p in norm if p["Giocatore"] not in chosen_names],
        key=lambda x: (-_parse_minutes_to_int(x.get("MIN", "0")), -int(x.get("PUN", 0))),
    )
    return (starters + remaining)[:5]


def _jersey_card_html(player: dict, palette: dict[str, str], slot_idx: int = 0) -> str:
    raw_name = str(player.get("Giocatore", "")).strip()
    surname = _extract_surname(raw_name) or raw_name[:12]
    num_str = _normalize_jersey_str(player.get("NUM"), raw_name)
    if num_str == "":
        num_str = str(slot_idx + 1)

    fill_col = palette["primary"]
    trim_col = palette["secondary"]
    txt_col = palette["text"]
    if trim_col.lower() == fill_col.lower():
        trim_col = "#fbbf24" if fill_col.lower() != "#fbbf24" else "#0f172a"

    svg_jersey = (
        '<svg viewBox="0 0 64 68" width="44" height="46" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M18 4 L25 4 Q32 13 39 4 L46 4 L54 19 L49 23 L48 63 L16 63 L15 23 L10 19 Z" '
        f'fill="{fill_col}" stroke="{trim_col}" stroke-width="2.6" stroke-linejoin="round"/>'
        f'<path d="M25 4 Q32 13 39 4" fill="none" stroke="{trim_col}" stroke-width="2.4"/>'
        f'<rect x="17" y="57" width="30" height="3.2" fill="{trim_col}" opacity="0.9"/>'
        f'<text x="32" y="42" text-anchor="middle" fill="{txt_col}" '
        'font-family="system-ui, -apple-system, sans-serif" font-weight="900" font-size="18.5">'
        f'{num_str}</text>'
        '</svg>'
    )
    return (
        f'<div class="jersey-card" title="{raw_name} (#{num_str})">'
        f'<div class="jersey-svg-wrap">{svg_jersey}</div>'
        f'<div class="jersey-name">{surname}</div>'
        '</div>'
    )


def _render_roster_column_html(
    team_name: str,
    players: list[dict],
    starters: list[dict],
    logo_html_map: dict[str, str],
) -> str:
    norm = _normalize_player_rows(players)
    starter_names = {p["Giocatore"] for p in starters}
    bench = [p for p in norm if p["Giocatore"] not in starter_names]

    logo_src = logo_html_map.get(f"raw_src::{team_name}", "")
    logo_img = f'<img src="{logo_src}" alt="" />' if logo_src else "<span>🏀</span>"

    def _line(p: dict, is_starter: bool) -> str:
        raw_name = str(p.get("Giocatore", "")).strip()
        num_str = _normalize_jersey_str(p.get("NUM"), raw_name)
        num_lbl = f"#{num_str}" if num_str != "" else "•"
        cls = "roster-player-line starter" if is_starter else "roster-player-line"
        return (
            f'<div class="{cls}">'
            f'<span class="roster-num-pill">{num_lbl}</span>'
            f'<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{raw_name}</span>'
            '</div>'
        )

    starters_html = "".join(_line(p, True) for p in starters) if starters else (
        '<div style="color:#64748b;font-size:11.5px;font-weight:700;">Nessun titolare indicato</div>'
    )
    bench_html = "".join(_line(p, False) for p in bench) if bench else (
        '<div style="color:#64748b;font-size:11.5px;font-weight:700;">—</div>'
    )

    return (
        '<div class="roster-side-card">'
        f'<div class="roster-side-head">{logo_img}<span>{team_name}</span></div>'
        '<div class="roster-group-lbl">Quintetto Base</div>'
        f'{starters_html}'
        '<hr class="roster-divider" />'
        '<div class="roster-group-lbl" style="color:#94a3b8;">Panchina</div>'
        f'{bench_html}'
        '</div>'
    )


def render_starting_fives_court(
    home_team: str,
    away_team: str,
    home_players: list[dict],
    away_players: list[dict],
    logo_html_map: dict[str, str],
) -> None:
    st.markdown('<div class="md-sec-card">', unsafe_allow_html=True)
    st.markdown(
        '<div class="md-sec-title"><span>🏀 Formazioni e Quintetti Base</span>'
        '<span style="font-size:11px;color:#94a3b8;font-weight:700;">Colori sociali ufficiali</span></div>',
        unsafe_allow_html=True,
    )

    home_five = _select_starting_five(home_players)
    away_five = _select_starting_five(away_players)

    if not home_five and not away_five:
        st.info("Inserisci i giocatori nei tabellini per visualizzare le formazioni e i quintetti sul parquet.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    home_pal = _get_team_palette(home_team)
    away_pal = _get_team_palette(away_team)

    def _half_court_col(five: list[dict], pal: dict[str, str]) -> str:
        if not five:
            return (
                '<div class="half-court-col" style="justify-content:center;">'
                '<div style="background:rgba(15,23,42,0.85);padding:6px 10px;border-radius:8px;'
                'color:#94a3b8;font-size:11px;font-weight:700;">Quintetto N.D.</div></div>'
            )
        cards = [_jersey_card_html(p, pal, idx) for idx, p in enumerate(five)]
        top_c = "".join(cards[0:2])
        mid_c = cards[2] if len(cards) >= 3 else ""
        bot_c = "".join(cards[3:5]) if len(cards) >= 4 else ""
        return (
            '<div class="half-court-col">'
            f'<div class="half-row-top">{top_c}</div>'
            f'<div class="half-row-mid">{mid_c}</div>'
            f'<div class="half-row-bot">{bot_c}</div>'
            '</div>'
        )

    court_svg = (
        '<svg class="court-svg-bg" viewBox="0 0 840 450" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="6" y="6" width="828" height="438" rx="14" fill="none" stroke="rgba(255,255,255,0.28)" stroke-width="2.5"/>'
        '<line x1="420" y1="6" x2="420" y2="444" stroke="rgba(255,255,255,0.28)" stroke-width="2.5"/>'
        '<circle cx="420" cy="225" r="54" fill="none" stroke="rgba(255,255,255,0.28)" stroke-width="2.5"/>'
        '<circle cx="420" cy="225" r="5" fill="rgba(251,191,36,0.55)"/>'
        '<rect x="6" y="152" width="168" height="146" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.25)" stroke-width="2.2"/>'
        '<circle cx="174" cy="225" r="52" fill="none" stroke="rgba(255,255,255,0.24)" stroke-width="2.2"/>'
        '<path d="M 6 38 L 90 38 A 196 196 0 0 1 90 412 L 6 412" fill="none" stroke="rgba(255,255,255,0.25)" stroke-width="2.2"/>'
        '<circle cx="46" cy="225" r="10" fill="none" stroke="rgba(251,191,36,0.65)" stroke-width="2.2"/>'
        '<rect x="666" y="152" width="168" height="146" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.25)" stroke-width="2.2"/>'
        '<circle cx="666" cy="225" r="52" fill="none" stroke="rgba(255,255,255,0.24)" stroke-width="2.2"/>'
        '<path d="M 834 38 L 750 38 A 196 196 0 0 0 750 412 L 834 412" fill="none" stroke="rgba(255,255,255,0.25)" stroke-width="2.2"/>'
        '<circle cx="794" cy="225" r="10" fill="none" stroke="rgba(251,191,36,0.65)" stroke-width="2.2"/>'
        '</svg>'
    )

    home_roster_col = _render_roster_column_html(home_team, home_players, home_five, logo_html_map)
    away_roster_col = _render_roster_column_html(away_team, away_players, away_five, logo_html_map)

    html_court = (
        '<div class="formation-3col">'
        f'{home_roster_col}'
        '<div class="court-compact-wrap">'
        '<div class="court-stage">'
        f'{court_svg}'
        '<div class="court-players-layer">'
        f'{_half_court_col(home_five, home_pal)}'
        f'{_half_court_col(away_five, away_pal)}'
        '</div>'
        '</div>'
        '</div>'
        f'{away_roster_col}'
        '</div>'
    )
    st.markdown(html_court, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)


def render_team_recent_history_columns(
    home_team: str,
    away_team: str,
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
) -> None:
    st.markdown('<div class="md-sec-card">', unsafe_allow_html=True)
    st.markdown(
        '<div class="md-sec-title"><span>📊 Stato di Forma — Ultime Gare Giocate</span>'
        '<span style="font-size:11px;color:#94a3b8;font-weight:700;">Clicca su una gara per aprire il dettaglio</span></div>',
        unsafe_allow_html=True,
    )

    def _team_col_html(team_name: str) -> str:
        logo_src = logo_html_map.get(f"raw_src::{team_name}", "")
        logo_img = f'<img src="{logo_src}" alt="" />' if logo_src else "<span>🏀</span>"
        played = games_df[
            ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
            & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
        ].sort_values(by=["Giornata", "ID_Partita"], ascending=False)

        if played.empty:
            items_html = '<div style="color:#64748b;font-size:12px;font-weight:700;">Nessuna gara disputata finora.</div>'
        else:
            lines = []
            for g in played.head(5).itertuples(index=False):
                gid_enc = quote(str(g.ID_Partita), safe="")
                is_home = str(g.Casa) == team_name
                opp = str(g.Trasferta) if is_home else str(g.Casa)
                my_pts = int(g.Punti_Casa) if is_home else int(g.Punti_Trasferta)
                opp_pts = int(g.Punti_Trasferta) if is_home else int(g.Punti_Casa)
                won = my_pts > opp_pts
                badge = '<span class="hist-badge-w">VINTA</span>' if won else '<span class="hist-badge-l">PERSA</span>'
                where_tag = "CASA" if is_home else "TRASF"
                lines.append(
                    f'<a href="?match={gid_enc}" target="_self" style="text-decoration:none;color:inherit;">'
                    '<div class="hist-item">'
                    f'{badge}'
                    f'<div style="color:#e2e8f0;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">'
                    f'<span style="color:#94a3b8;font-size:10.5px;">G{int(g.Giornata)} ({where_tag})</span> • vs {opp}</div>'
                    f'<div class="hist-score">{my_pts} - {opp_pts}</div>'
                    '</div>'
                    '</a>'
                )
            items_html = "".join(lines)

        return (
            '<div class="hist-col">'
            f'<div class="hist-col-head">{logo_img}<span>{team_name}</span></div>'
            f'{items_html}'
            '</div>'
        )

    st.markdown(
        f'<div class="hist-grid">{_team_col_html(home_team)}{_team_col_html(away_team)}</div>',
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)


def render_match_detail_page(
    match_id: str,
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
) -> None:
    st.markdown(MATCH_DETAIL_CSS, unsafe_allow_html=True)
    rows = games_df[games_df["ID_Partita"] == match_id]
    if rows.empty:
        st.error("Partita non trovata.")
        if st.button("← Torna alla panoramica"):
            st.query_params.clear()
            st.rerun()
        return

    g = rows.iloc[0]
    girone = str(g["Girone"])
    giornata = int(g["Giornata"])
    data_str = str(g["Data"])
    home_team = str(g["Casa"])
    away_team = str(g["Trasferta"])
    p_home = int(g["Punti_Casa"])
    p_away = int(g["Punti_Trasferta"])
    stato = str(g["Stato"])
    is_played = stato.strip().lower() == "giocata"

    if st.button("← Torna a Classifica e Calendario", key="back_from_match"):
        st.query_params.clear()
        st.rerun()

    detail = _get_match_detail(match_id)
    qh = detail["quarters_home"]
    qa = detail["quarters_away"]
    ot_h = detail["ot_home"]
    ot_a = detail["ot_away"]

    home_logo = logo_html_map.get(
        f"hero::{home_team}",
        '<div class="md-logo-box"><span style="font-size:32px;">🏀</span></div>',
    )
    away_logo = logo_html_map.get(
        f"hero::{away_team}",
        '<div class="md-logo-box"><span style="font-size:32px;">🏀</span></div>',
    )

    score_disp = f"{p_home} - {p_away}" if is_played else "VS"
    status_disp = "FINALE" if is_played else "IN PROGRAMMA"
    home_enc = quote(home_team, safe="")
    away_enc = quote(away_team, safe="")

    h_pal = _get_team_palette(home_team)
    a_pal = _get_team_palette(away_team)
    hero_gradient = (
        f"background: linear-gradient(115deg, {_rgba(h_pal['rich_main'], 0.42)} 0%, "
        f"#0c1e38 48%, {_rgba(a_pal['rich_main'], 0.42)} 100%);"
    )

    hero_html = (
        f'<div class="md-hero" style="{hero_gradient}">'
        f'<div style="text-align:center;font-size:12px;font-weight:800;color:#fbbf24;margin-bottom:12px;text-transform:uppercase;letter-spacing:0.6px;">'
        f'{girone} • {giornata}ª Giornata</div>'
        '<div class="md-grid">'
        '<div class="md-team-block">'
        f'<a href="?team={home_enc}" target="_self" style="text-decoration:none;">{home_logo}</a>'
        f'<a class="team-link" href="?team={home_enc}" target="_self" style="display:block;max-width:100%;"><div class="md-team-name">{home_team}</div></a>'
        '</div>'
        '<div class="md-center">'
        f'<div class="md-date">{data_str}</div>'
        f'<div class="md-score">{score_disp}</div>'
        f'<div class="md-status">{status_disp}</div>'
        '</div>'
        '<div class="md-team-block">'
        f'<a href="?team={away_enc}" target="_self" style="text-decoration:none;">{away_logo}</a>'
        f'<a class="team-link" href="?team={away_enc}" target="_self" style="display:block;max-width:100%;"><div class="md-team-name">{away_team}</div></a>'
        '</div>'
        '</div>'
        '</div>'
    )
    st.markdown(hero_html, unsafe_allow_html=True)

    # 1) Parziali per quarto
    has_ot = (ot_h > 0 or ot_a > 0)
    ot_th = "<th>OT</th>" if has_ot else ""
    ot_td_h = f"<td>{ot_h}</td>" if has_ot else ""
    ot_td_a = f"<td>{ot_a}</td>" if has_ot else ""
    q_disp_h = [str(x) if is_played else "-" for x in qh]
    q_disp_a = [str(x) if is_played else "-" for x in qa]
    tot_disp_h = str(p_home) if is_played else "-"
    tot_disp_a = str(p_away) if is_played else "-"

    res_table_html = (
        '<div class="md-sec-card">'
        '<div class="md-sec-title"><span>Risultati per Quarto</span>'
        '<span style="font-size:11px;color:#94a3b8;font-weight:700;">Parziali ufficiali</span></div>'
        '<table class="md-res-table">'
        f'<thead><tr><th class="team-col">SQUADRA</th><th>1Q</th><th>2Q</th><th>3Q</th><th>4Q</th>{ot_th}<th>TOT</th></tr></thead>'
        '<tbody>'
        f'<tr><td class="team-col">{home_team}</td><td>{q_disp_h[0]}</td><td>{q_disp_h[1]}</td><td>{q_disp_h[2]}</td><td>{q_disp_h[3]}</td>{ot_td_h}<td class="tot-col">{tot_disp_h}</td></tr>'
        f'<tr><td class="team-col">{away_team}</td><td>{q_disp_a[0]}</td><td>{q_disp_a[1]}</td><td>{q_disp_a[2]}</td><td>{q_disp_a[3]}</td>{ot_td_a}<td class="tot-col">{tot_disp_a}</td></tr>'
        '</tbody></table></div>'
    )
    st.markdown(res_table_html, unsafe_allow_html=True)

    # 2) Tabellini Giocatori + Pulsante Inserisci / Modifica Tabellini
    has_full_cols = any(
        any(
            int(p.get(k, 0)) > 0
            for k in ("F_S", "2PT_T", "3PT_T", "RIM_O", "RIM_D", "ST_D", "ST_S", "PAL_P", "PAL_R", "EFF")
        )
        or int(p.get("PM", 0)) != 0
        for p in (detail["home_players"] + detail["away_players"])
    )

    head_col, edit_btn_col, view_col = st.columns([2.2, 1.3, 1.3])
    with head_col:
        st.markdown("### 📋 Tabellini Giocatori")
    with edit_btn_col:
        is_staff = bool(st.session_state.get("staff_authenticated", False))
        edit_panel_key = f"show_box_editor_{match_id}"
        if edit_panel_key not in st.session_state:
            st.session_state[edit_panel_key] = False
        btn_lbl = "🔒 Sblocca Modifica Tabellini" if not is_staff else (
            "✖ Chiudi Modifica Tabellini" if st.session_state[edit_panel_key] else "✏️ Inserisci / Modifica Tabellini"
        )
        if st.button(btn_lbl, key=f"toggle_edit_{match_id}", use_container_width=True):
            if not is_staff:
                st.session_state[f"show_unlock_{match_id}"] = True
            else:
                st.session_state[edit_panel_key] = not st.session_state[edit_panel_key]
                st.rerun()
    with view_col:
        view_mode = st.selectbox(
            "Vista tabellino",
            ["Auto (adatta ai dati)", "Statistiche complete", "Tabellino essenziale"],
            index=0,
            key=f"box_view_mode_{match_id}",
            label_visibility="collapsed",
        )

    sort_col1, sort_col2 = st.columns([2.4, 1.2])
    with sort_col1:
        sort_stat_choice = st.selectbox(
            "Ordina tabellino per",
            [
                "Ordine originale",
                "Numero maglia (NUM)",
                "Giocatore (A-Z)",
                "Punti (PUN)",
                "Minuti (MIN)",
                "Falli commessi (F_C)",
                "Falli subiti (F_S)",
                "Tiri da 2 segnati (2PT R)",
                "Tiri da 2 tentati (2PT T)",
                "Tiri da 2 % (2PT %)",
                "Tiri da 3 segnati (3PT R)",
                "Tiri da 3 tentati (3PT T)",
                "Tiri da 3 % (3PT %)",
                "Tiri liberi segnati (TL R)",
                "Tiri liberi tentati (TL T)",
                "Tiri liberi % (TL %)",
                "Rimbalzi offensivi (RIM O)",
                "Rimbalzi difensivi (RIM D)",
                "Rimbalzi totali (RIM TOT)",
                "Stoppate date (ST D)",
                "Stoppate subite (ST S)",
                "Palle perse (PAL P)",
                "Palle recuperate (PAL R)",
                "Efficienza (EFF)",
                "Plus/Minus (+/-)",
            ],
            index=0,
            key=f"box_sort_stat_{match_id}",
        )
    with sort_col2:
        sort_dir_choice = st.selectbox(
            "Direzione",
            ["Decrescente (dal più alto)", "Crescente (dal più basso)"],
            index=0,
            key=f"box_sort_dir_{match_id}",
        )
    sort_desc_flag = sort_dir_choice.startswith("Decrescente")

    if st.session_state.get(f"show_unlock_{match_id}", False) and not st.session_state.get("staff_authenticated", False):
        with st.container(border=True):
            st.markdown("#### 🔐 Accesso Area Staff per modificare i tabellini")
            pwd_in = st.text_input("Inserisci password Staff", type="password", key=f"pwd_inline_{match_id}")
            c_ok, c_canc = st.columns([1, 1])
            with c_ok:
                if st.button("Sblocca ora", key=f"btn_unlock_{match_id}", type="primary"):
                    if pwd_in == STAFF_PASSWORD:
                        st.session_state["staff_authenticated"] = True
                        st.session_state[f"show_unlock_{match_id}"] = False
                        st.session_state[f"show_box_editor_{match_id}"] = True
                        st.rerun()
                    else:
                        st.error("Password errata.")
            with c_canc:
                if st.button("Annulla", key=f"btn_cancel_unlock_{match_id}"):
                    st.session_state[f"show_unlock_{match_id}"] = False
                    st.rerun()

    if view_mode == "Statistiche complete":
        show_full = True
    elif view_mode == "Tabellino essenziale":
        show_full = False
    else:
        show_full = has_full_cols

    # Pannello rapido modifica tabellino direttamente sotto l'intestazione Tabellini
    if st.session_state.get("staff_authenticated", False) and st.session_state.get(f"show_box_editor_{match_id}", False):
        with st.container(border=True):
            st.markdown("#### ✏️ Editor Tabellino e Risultato Partita")
            st.caption("Usa i selettori rapidi per caricare i giocatori già presenti nel roster storico oppure aggiungi nuovi giocatori manualmente. I numeri 0 e 00 sono gestiti come distinti.")

            work_h_key = f"work_hp_{match_id}"
            work_a_key = f"work_ap_{match_id}"
            if work_h_key not in st.session_state:
                st.session_state[work_h_key] = _normalize_player_rows(detail["home_players"])
            if work_a_key not in st.session_state:
                st.session_state[work_a_key] = _normalize_player_rows(detail["away_players"])

            home_known = _get_team_known_roster(home_team, games_df)
            away_known = _get_team_known_roster(away_team, games_df)

            qr_col1, qr_col2 = st.columns(2)
            with qr_col1:
                st.markdown(f"**⚡ Inserimento rapido da Roster — {home_team}**")
                if home_known:
                    existing_h_names = {p["Giocatore"].strip().lower() for p in st.session_state[work_h_key]}
                    avail_h = [p for p in home_known if p["Giocatore"].strip().lower() not in existing_h_names]
                    opt_map_h = {
                        f"{_format_jersey_display(p['NUM'], '#—')} • {p['Giocatore']}": p
                        for p in avail_h
                    }
                    sel_h_labels = st.multiselect(
                        f"Seleziona giocatori già registrati ({home_team})",
                        options=list(opt_map_h.keys()),
                        key=f"ms_roster_h_{match_id}",
                        placeholder="Scegli uno o più giocatori dal roster...",
                    )
                    btn_h1, btn_h2 = st.columns(2)
                    with btn_h1:
                        if st.button("➕ Aggiungi selezionati", key=f"add_sel_h_{match_id}", use_container_width=True):
                            if sel_h_labels:
                                cur_list = list(st.session_state[work_h_key])
                                for lbl in sel_h_labels:
                                    item_p = opt_map_h[lbl]
                                    cur_list.append(_p_row(item_p["Giocatore"], numero=item_p["NUM"]))
                                st.session_state[work_h_key] = cur_list
                                st.session_state[f"ms_roster_h_{match_id}"] = []
                                st.rerun()
                    with btn_h2:
                        if st.button("📋 Carica tutto il roster", key=f"add_all_h_{match_id}", use_container_width=True):
                            if avail_h:
                                cur_list = list(st.session_state[work_h_key])
                                for item_p in avail_h:
                                    cur_list.append(_p_row(item_p["Giocatore"], numero=item_p["NUM"]))
                                st.session_state[work_h_key] = cur_list
                                st.rerun()
                else:
                    st.caption("Nessun giocatore storico trovato per questa squadra: inseriscili nella tabella qui sotto.")

            with qr_col2:
                st.markdown(f"**⚡ Inserimento rapido da Roster — {away_team}**")
                if away_known:
                    existing_a_names = {p["Giocatore"].strip().lower() for p in st.session_state[work_a_key]}
                    avail_a = [p for p in away_known if p["Giocatore"].strip().lower() not in existing_a_names]
                    opt_map_a = {
                        f"{_format_jersey_display(p['NUM'], '#—')} • {p['Giocatore']}": p
                        for p in avail_a
                    }
                    sel_a_labels = st.multiselect(
                        f"Seleziona giocatori già registrati ({away_team})",
                        options=list(opt_map_a.keys()),
                        key=f"ms_roster_a_{match_id}",
                        placeholder="Scegli uno o più giocatori dal roster...",
                    )
                    btn_a1, btn_a2 = st.columns(2)
                    with btn_a1:
                        if st.button("➕ Aggiungi selezionati", key=f"add_sel_a_{match_id}", use_container_width=True):
                            if sel_a_labels:
                                cur_list = list(st.session_state[work_a_key])
                                for lbl in sel_a_labels:
                                    item_p = opt_map_a[lbl]
                                    cur_list.append(_p_row(item_p["Giocatore"], numero=item_p["NUM"]))
                                st.session_state[work_a_key] = cur_list
                                st.session_state[f"ms_roster_a_{match_id}"] = []
                                st.rerun()
                    with btn_a2:
                        if st.button("📋 Carica tutto il roster", key=f"add_all_a_{match_id}", use_container_width=True):
                            if avail_a:
                                cur_list = list(st.session_state[work_a_key])
                                for item_p in avail_a:
                                    cur_list.append(_p_row(item_p["Giocatore"], numero=item_p["NUM"]))
                                st.session_state[work_a_key] = cur_list
                                st.rerun()
                else:
                    st.caption("Nessun giocatore storico trovato per questa squadra: inseriscili nella tabella qui sotto.")

            editor_full = st.checkbox(
                "Abilita modifica tutte le colonne avanzate (Rimbalzi, Stoppate, Palle, Falli subiti, EFF, +/-)",
                value=has_full_cols,
                key=f"ed_full_chk_{match_id}",
            )
            col_cfg = {
                "NUM": st.column_config.TextColumn(
                    "NUM",
                    width="small",
                    help="Numero maglia ('0', '00' o 1-99)",
                ),
                "Giocatore": st.column_config.TextColumn("Giocatore", width="medium"),
                "PUN": st.column_config.NumberColumn("PUN", min_value=0, max_value=150, step=1, width="small"),
                "MIN": st.column_config.TextColumn("MIN", width="small"),
                "SF": st.column_config.CheckboxColumn("SF", width="small"),
                "F_C": st.column_config.NumberColumn("F_C", min_value=0, max_value=5, step=1, width="small"),
                "F_S": st.column_config.NumberColumn("F_S", min_value=0, max_value=30, step=1, width="small"),
                "2PT_R": st.column_config.NumberColumn("2PT R", min_value=0, max_value=60, step=1, width="small"),
                "2PT_T": st.column_config.NumberColumn("2PT T", min_value=0, max_value=60, step=1, width="small"),
                "3PT_R": st.column_config.NumberColumn("3PT R", min_value=0, max_value=40, step=1, width="small"),
                "3PT_T": st.column_config.NumberColumn("3PT T", min_value=0, max_value=40, step=1, width="small"),
                "TL_R": st.column_config.NumberColumn("TL R", min_value=0, max_value=40, step=1, width="small"),
                "TL_T": st.column_config.NumberColumn("TL T", min_value=0, max_value=40, step=1, width="small"),
                "EFF": st.column_config.NumberColumn("EFF", min_value=-100, max_value=150, step=1, width="small"),
                "PM": st.column_config.NumberColumn("+/-", min_value=-100, max_value=100, step=1, width="small"),
            }

            with st.form(key=f"form_match_detail_{match_id}"):
                r1, r2, r3, r4 = st.columns([1.4, 1, 1, 1])
                with r1:
                    new_data = st.text_input("Data e Ora", value=data_str)
                with r2:
                    stato_opts = ["Da giocare", "Giocata"]
                    new_stato = st.selectbox("Stato", stato_opts, index=stato_opts.index(stato) if stato in stato_opts else 0)
                with r3:
                    new_ph = st.number_input(f"Finale {home_team}", min_value=0, max_value=250, value=p_home, step=1)
                with r4:
                    new_pa = st.number_input(f"Finale {away_team}", min_value=0, max_value=250, value=p_away, step=1)

                c1, c2 = st.columns(2)
                with c1:
                    new_coach_h = st.text_input(f"Allenatore {home_team}", value=detail["coach_home"])
                with c2:
                    new_coach_a = st.text_input(f"Allenatore {away_team}", value=detail["coach_away"])

                st.markdown("**Parziali per Quarto (Casa / Trasferta)**")
                q_cols = st.columns(5)
                new_qh = []
                new_qa = []
                for idx_q in range(4):
                    with q_cols[idx_q]:
                        new_qh.append(st.number_input(f"Q{idx_q+1} Casa", min_value=0, max_value=100, value=int(qh[idx_q]), step=1))
                        new_qa.append(st.number_input(f"Q{idx_q+1} Osp.", min_value=0, max_value=100, value=int(qa[idx_q]), step=1))
                with q_cols[4]:
                    new_ot_h = st.number_input("OT Casa", min_value=0, max_value=100, value=ot_h, step=1)
                    new_ot_a = st.number_input("OT Osp.", min_value=0, max_value=100, value=ot_a, step=1)

                st.markdown(f"**Tabellino {home_team}** (puoi anche aggiungere nuove righe manualmente in basso)")
                df_h_in = _players_to_editor_df(st.session_state[work_h_key], full_stats=editor_full)
                ed_h = st.data_editor(
                    df_h_in,
                    num_rows="dynamic",
                    use_container_width=True,
                    hide_index=True,
                    column_config=col_cfg,
                    key=f"ed_hp_{match_id}_{len(st.session_state[work_h_key])}",
                )

                st.markdown(f"**Tabellino {away_team}** (puoi anche aggiungere nuove righe manualmente in basso)")
                df_a_in = _players_to_editor_df(st.session_state[work_a_key], full_stats=editor_full)
                ed_a = st.data_editor(
                    df_a_in,
                    num_rows="dynamic",
                    use_container_width=True,
                    hide_index=True,
                    column_config=col_cfg,
                    key=f"ed_ap_{match_id}_{len(st.session_state[work_a_key])}",
                )

                submitted_det = st.form_submit_button("💾 Salva Tabellini e Risultato", type="primary")
                if submitted_det:
                    parsed_hp = _editor_df_to_players(ed_h, st.session_state[work_h_key])
                    parsed_ap = _editor_df_to_players(ed_a, st.session_state[work_a_key])

                    final_ph = int(new_ph)
                    final_pa = int(new_pa)
                    if sum(new_qh) + int(new_ot_h) > 0 and final_ph == 0:
                        final_ph = sum(new_qh) + int(new_ot_h)
                    if sum(new_qa) + int(new_ot_a) > 0 and final_pa == 0:
                        final_pa = sum(new_qa) + int(new_ot_a)
                    if parsed_hp and final_ph == 0:
                        final_ph = sum(int(x.get("PUN", 0)) for x in parsed_hp)
                    if parsed_ap and final_pa == 0:
                        final_pa = sum(int(x.get("PUN", 0)) for x in parsed_ap)

                    new_det_payload = {
                        "coach_home": str(new_coach_h).strip(),
                        "coach_away": str(new_coach_a).strip(),
                        "quarters_home": [int(x) for x in new_qh],
                        "quarters_away": [int(x) for x in new_qa],
                        "ot_home": int(new_ot_h),
                        "ot_away": int(new_ot_a),
                        "home_players": parsed_hp,
                        "away_players": parsed_ap,
                    }

                    ok_ov, msg_ov, updated_ov = save_game_override_persistent(
                        match_id,
                        {
                            "Data": str(new_data).strip(),
                            "Stato": str(new_stato),
                            "Punti_Casa": final_ph,
                            "Punti_Trasferta": final_pa,
                        },
                    )
                    st.session_state["game_overrides"] = updated_ov
                    ok_det, msg_det, updated_store = save_match_detail_persistent(match_id, new_det_payload)
                    st.session_state["match_details_store"] = updated_store
                    st.session_state[work_h_key] = parsed_hp
                    st.session_state[work_a_key] = parsed_ap

                    if ok_ov and ok_det:
                        st.success("Tabellini, parziali e risultato salvati permanentemente!")
                    else:
                        st.warning(f"{msg_ov} | {msg_det}")
                    st.rerun()

    render_lba_boxscore(
        home_team,
        detail["coach_home"],
        detail["home_players"],
        logo_html_map,
        full_stats=show_full,
        sort_stat=sort_stat_choice,
        sort_desc=sort_desc_flag,
    )
    render_lba_boxscore(
        away_team,
        detail["coach_away"],
        detail["away_players"],
        logo_html_map,
        full_stats=show_full,
        sort_stat=sort_stat_choice,
        sort_desc=sort_desc_flag,
    )

    # 3) Formazioni e Quintetti Base sul campo
    render_starting_fives_court(
        home_team=home_team,
        away_team=away_team,
        home_players=detail["home_players"],
        away_players=detail["away_players"],
        logo_html_map=logo_html_map,
    )

    # 4) Stato di forma / ultime partite
    render_team_recent_history_columns(
        home_team=home_team,
        away_team=away_team,
        games_df=games_df,
        logo_html_map=logo_html_map,
    )


def compute_team_player_season_stats(team_name: str, games_df: pd.DataFrame) -> list[dict]:
    """Aggrega tutte le statistiche stagionali dei giocatori (solo dati realmente inseribili e derivati)."""
    team_games = games_df[
        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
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
            key = raw_name.lower()
            is_dnp = "(n.e.)" in key
            sec = _parse_minutes_to_seconds(p.get("MIN", "0"))
            pts = int(p.get("PUN", 0))
            sf = bool(p.get("SF", False))
            fc = int(p.get("F_C", 0))
            r2 = int(p.get("2PT_R", 0))
            r3 = int(p.get("3PT_R", 0))
            tlr = int(p.get("TL_R", 0))
            tlt = int(p.get("TL_T", 0))
            played_this_game = (not is_dnp) and (
                sec > 0 or pts > 0 or sf or fc > 0 or r2 > 0 or r3 > 0 or tlt > 0
            )
            num_extracted = _normalize_jersey_str(p.get("NUM"), raw_name)

            if key not in agg:
                agg[key] = {
                    "Giocatore": raw_name,
                    "NUM": num_extracted,
                    "G": 0,
                    "SF": 0,
                    "SEC": 0,
                    "PUN": 0,
                    "F_C": 0,
                    "2PT_R": 0,
                    "3PT_R": 0,
                    "TL_R": 0,
                    "TL_T": 0,
                }
            else:
                if num_extracted != "":
                    agg[key]["NUM"] = num_extracted

            if played_this_game:
                agg[key]["G"] += 1
            if sf:
                agg[key]["SF"] += 1
            agg[key]["SEC"] += sec
            agg[key]["PUN"] += pts
            agg[key]["F_C"] += fc
            agg[key]["2PT_R"] += r2
            agg[key]["3PT_R"] += r3
            agg[key]["TL_R"] += tlr
            agg[key]["TL_T"] += tlt

    result: list[dict] = []
    for item in agg.values():
        gp = item["G"]
        tot_min_int = int(round(item["SEC"] / 60.0))
        mpg = round((item["SEC"] / 60.0) / gp, 1) if gp > 0 else 0.0
        ppg = round(item["PUN"] / gp, 1) if gp > 0 else 0.0
        fpg = round(item["F_C"] / gp, 1) if gp > 0 else 0.0
        tl_pct_num = round((item["TL_R"] / item["TL_T"]) * 100.0, 1) if item["TL_T"] > 0 else -1.0
        result.append(
            {
                **item,
                "MIN_TOT": tot_min_int,
                "MPG": mpg,
                "PPG": ppg,
                "FPG": fpg,
                "TL_PCT": _fmt_pct(item["TL_R"], item["TL_T"]),
                "TL_PCT_NUM": tl_pct_num,
            }
        )

    return sorted(
        result,
        key=lambda x: (-x["PUN"], -x["PPG"], _jersey_sort_key(x.get("NUM")), x["Giocatore"]),
    )


def compute_girone_scorers(girone: str, games_df: pd.DataFrame) -> list[dict]:
    """Calcola la classifica marcatori completa di un girone aggregando tutti i giocatori delle squadre del girone."""
    teams = [item["squadra"] for item in GIRONI_TEAMS.get(girone, [])]
    all_scorers: list[dict] = []
    for sq in teams:
        p_stats = compute_team_player_season_stats(sq, games_df)
        for p in p_stats:
            if p["G"] > 0 or p["PUN"] > 0:
                all_scorers.append({**p, "Squadra": sq, "Girone": girone})
    return sorted(
        all_scorers,
        key=lambda x: (-x["PUN"], -x["PPG"], -x["G"], x["Giocatore"].lower()),
    )


def render_girone_scorers_leaderboard(
    girone: str,
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
) -> None:
    st.markdown(STANDINGS_CSS, unsafe_allow_html=True)
    st.subheader(f"🏅 Classifica Marcatori — {girone}")
    st.caption("Clicca sul nome del giocatore per aprire la sua scheda stagionale oppure sulla squadra per aprire il roster.")

    scorers = compute_girone_scorers(girone, games_df)
    if not scorers:
        st.info(f"Nessun tabellino individuale ancora inserito per le partite del {girone}.")
        return

    teams_with_data = sorted({s["Squadra"] for s in scorers})
    f1, f2, f3 = st.columns([1.8, 1.5, 1.0])
    with f1:
        sort_choice = st.selectbox(
            "Ordina classifica marcatori per",
            [
                "Punti Totali (PUN)",
                "Media Punti (PPG)",
                "Tiri da 3 Segnati (3PT R)",
                "Tiri da 2 Segnati (2PT R)",
                "Tiri Liberi Segnati (TL R)",
                "Tiri Liberi % (TL %)",
                "Partite Giocate (G)",
                "Giocatore (A-Z)",
            ],
            index=0,
            key=f"scorers_sort_{girone}",
        )
    with f2:
        team_filter = st.selectbox(
            "Filtra per squadra",
            options=["Tutte le squadre"] + teams_with_data,
            index=0,
            key=f"scorers_team_filter_{girone}",
        )
    with f3:
        min_pts_filter = st.number_input(
            "Punti minimi",
            min_value=0,
            max_value=500,
            value=1,
            step=1,
            key=f"scorers_min_pts_{girone}",
        )

    filtered = [
        s for s in scorers
        if s["PUN"] >= int(min_pts_filter)
        and (team_filter == "Tutte le squadre" or s["Squadra"] == team_filter)
    ]

    if sort_choice == "Media Punti (PPG)":
        filtered = sorted(filtered, key=lambda x: (-x["PPG"], -x["PUN"], x["Giocatore"].lower()))
    elif sort_choice == "Tiri da 3 Segnati (3PT R)":
        filtered = sorted(filtered, key=lambda x: (-x["3PT_R"], -x["PUN"], x["Giocatore"].lower()))
    elif sort_choice == "Tiri da 2 Segnati (2PT R)":
        filtered = sorted(filtered, key=lambda x: (-x["2PT_R"], -x["PUN"], x["Giocatore"].lower()))
    elif sort_choice == "Tiri Liberi Segnati (TL R)":
        filtered = sorted(filtered, key=lambda x: (-x["TL_R"], -x["PUN"], x["Giocatore"].lower()))
    elif sort_choice == "Tiri Liberi % (TL %)":
        filtered = sorted(filtered, key=lambda x: (-x.get("TL_PCT_NUM", -1.0), -x["TL_R"], -x["PUN"]))
    elif sort_choice == "Partite Giocate (G)":
        filtered = sorted(filtered, key=lambda x: (-x["G"], -x["PUN"], x["Giocatore"].lower()))
    elif sort_choice == "Giocatore (A-Z)":
        filtered = sorted(filtered, key=lambda x: (x["Giocatore"].lower(), -x["PUN"]))

    if not filtered:
        st.warning("Nessun giocatore corrisponde ai filtri selezionati.")
        return

    top_scorer = filtered[0]
    best_avg = max(filtered, key=lambda x: (x["PPG"], x["PUN"]))
    best_3pt = max(filtered, key=lambda x: (x["3PT_R"], x["PUN"]))

    kpi_html = (
        '<div class="lvl-kpi-grid" style="grid-template-columns: repeat(3, minmax(0, 1fr));">'
        '<div class="lvl-kpi-card">'
        '<div class="lvl-kpi-lbl">👑 Capocannoniere</div>'
        f'<div class="lvl-kpi-val">{top_scorer["PUN"]} <span style="font-size:13px;color:#fbbf24;">PUN</span></div>'
        f'<div class="lvl-kpi-sub">{html_lib.escape(top_scorer["Giocatore"])} ({html_lib.escape(top_scorer["Squadra"])})</div>'
        '</div>'
        '<div class="lvl-kpi-card green">'
        '<div class="lvl-kpi-lbl">🔥 Miglior Media Punti</div>'
        f'<div class="lvl-kpi-val" style="color:#4ade80;">{best_avg["PPG"]:.1f} <span style="font-size:13px;">PPG</span></div>'
        f'<div class="lvl-kpi-sub">{html_lib.escape(best_avg["Giocatore"])} ({html_lib.escape(best_avg["Squadra"])})</div>'
        '</div>'
        '<div class="lvl-kpi-card blue">'
        '<div class="lvl-kpi-lbl">🎯 Leader Tiri da 3</div>'
        f'<div class="lvl-kpi-val" style="color:#38bdf8;">{best_3pt["3PT_R"]} <span style="font-size:13px;">3PT</span></div>'
        f'<div class="lvl-kpi-sub">{html_lib.escape(best_3pt["Giocatore"])} ({html_lib.escape(best_3pt["Squadra"])})</div>'
        '</div>'
        '</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

    html = [
        '<div class="board-box" style="overflow-x:auto;">',
        '<div class="scorers-head" style="min-width:920px;">'
        '<div>POS</div><div>LOGO</div><div class="left">GIOCATORE</div><div class="left">SQUADRA</div>'
        '<div>G</div><div>SF</div><div>2PT R</div><div>3PT R</div><div>TL R/T</div><div>TL %</div>'
        '<div>PPG</div><div>PUN</div>'
        '</div>',
    ]

    for idx, s in enumerate(filtered, start=1):
        row_cls = ""
        if idx == 1:
            row_cls = "top-1"
            pos_disp = "🥇 1"
        elif idx == 2:
            row_cls = "top-2"
            pos_disp = "🥈 2"
        elif idx == 3:
            row_cls = "top-3"
            pos_disp = "🥉 3"
        else:
            pos_disp = str(idx)

        sq = s["Squadra"]
        if sq.strip().upper() == HIGHLIGHT_TEAM.upper():
            row_cls = f"{row_cls} toritto-player".strip()

        sq_enc = quote(sq, safe="")
        pl_enc = quote(s["Giocatore"], safe="")
        logo_tag = logo_html_map.get(f"board::{sq}", '<div class="b-pos">🏀</div>')
        j_disp = _format_jersey_display(s.get("NUM"), empty_placeholder="")
        num_pill = f'<span class="sc-num-pill">{j_disp}</span>' if j_disp else ""
        safe_pl = html_lib.escape(s["Giocatore"])
        safe_sq = html_lib.escape(sq)
        tl_rt = f"{s['TL_R']}/{s['TL_T']}" if s["TL_T"] > 0 else "0/0"
        tl_pct_disp = f"{s['TL_PCT']}%" if s["TL_T"] > 0 else "—"

        html.append(
            f'<div class="scorer-row {row_cls}" style="min-width:920px;">'
            f'<div class="b-pos" style="font-size:14.5px;">{pos_disp}</div>'
            f'<div><a href="?team={sq_enc}" target="_self">{logo_tag}</a></div>'
            f'<div style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">'
            f'{num_pill}<a class="scorer-player-link" href="?team={sq_enc}&player={pl_enc}" target="_self">{safe_pl}</a>'
            f'</div>'
            f'<div style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">'
            f'<a class="scorer-team-link" href="?team={sq_enc}" target="_self">{safe_sq}</a>'
            f'</div>'
            f'<div class="b-val">{s["G"]}</div>'
            f'<div class="b-val">{s["SF"]}</div>'
            f'<div class="b-val">{s["2PT_R"]}</div>'
            f'<div class="b-val" style="color:#38bdf8;">{s["3PT_R"]}</div>'
            f'<div class="b-val">{tl_rt}</div>'
            f'<div class="b-val" style="color:#cbd5e1;">{tl_pct_disp}</div>'
            f'<div class="b-val" style="color:#4ade80;font-weight:900;">{s["PPG"]:.1f}</div>'
            f'<div class="b-pts">{s["PUN"]}</div>'
            f'</div>'
        )

    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def _sort_season_player_stats(stats_list: list[dict], sort_col: str, descending: bool = True) -> list[dict]:
    if not stats_list:
        return stats_list

    def _num_val(p: dict) -> float:
        j = _normalize_jersey_str(p.get("NUM"))
        if j == "":
            return -99.0 if descending else 999999.0
        if j == "0":
            return -0.5
        if j == "00":
            return 0.0
        try:
            return float(int(j))
        except ValueError:
            return -99.0 if descending else 999999.0

    key_map = {
        "Punti Totali (PUN)": lambda x: x["PUN"],
        "Media Punti (PPG)": lambda x: x["PPG"],
        "Numero Maglia (#)": _num_val,
        "Giocatore (A-Z)": lambda x: x["Giocatore"].lower(),
        "Partite Giocate (G)": lambda x: x["G"],
        "Partenze in Quintetto (SF)": lambda x: x["SF"],
        "Minuti Totali (MIN)": lambda x: x["MIN_TOT"],
        "Media Minuti (MPG)": lambda x: x["MPG"],
        "Tiri da 2 Segnati (2PT R)": lambda x: x["2PT_R"],
        "Tiri da 3 Segnati (3PT R)": lambda x: x["3PT_R"],
        "Tiri Liberi Segnati (TL R)": lambda x: x["TL_R"],
        "Tiri Liberi Tentati (TL T)": lambda x: x["TL_T"],
        "Tiri Liberi % (TL %)": lambda x: x.get("TL_PCT_NUM", -1.0),
        "Falli Commessi (FALLI)": lambda x: x["F_C"],
        "Media Falli (FPG)": lambda x: x["FPG"],
    }
    fn = key_map.get(sort_col)
    if fn is None:
        return stats_list
    return sorted(stats_list, key=fn, reverse=descending)


def _render_sortable_season_stats_table(
    team_name: str,
    player_stats: list[dict],
    key_prefix: str,
    title: str = "📊 Statistiche Giocatori (Clicca sul nome per aprire la scheda)",
    subtitle: str = "Stagione Regolare",
) -> None:
    if not player_stats:
        st.markdown(
            '<div class="tp-stats-card">'
            f'<div class="tp-stats-head"><span>{title}</span>'
            f'<span style="font-size:11px;color:#fbbf24;">{subtitle}</span></div>'
            '<div style="padding:18px;color:#475569;font-size:13px;font-weight:700;">'
            'Nessun tabellino individuale ancora inserito per questa squadra.</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    s_c1, s_c2 = st.columns([2.4, 1.2])
    with s_c1:
        sort_by = st.selectbox(
            f"Ordina statistiche giocatori ({team_name}) per",
            [
                "Punti Totali (PUN)",
                "Media Punti (PPG)",
                "Numero Maglia (#)",
                "Giocatore (A-Z)",
                "Partite Giocate (G)",
                "Partenze in Quintetto (SF)",
                "Minuti Totali (MIN)",
                "Media Minuti (MPG)",
                "Tiri da 2 Segnati (2PT R)",
                "Tiri da 3 Segnati (3PT R)",
                "Tiri Liberi Segnati (TL R)",
                "Tiri Liberi Tentati (TL T)",
                "Tiri Liberi % (TL %)",
                "Falli Commessi (FALLI)",
                "Media Falli (FPG)",
            ],
            index=0,
            key=f"{key_prefix}_sort_col",
        )
    with s_c2:
        sort_dir = st.selectbox(
            "Direzione",
            ["Decrescente (dal più alto)", "Crescente (dal più basso)"],
            index=0,
            key=f"{key_prefix}_sort_dir",
        )
    desc_flag = sort_dir.startswith("Decrescente")
    sorted_stats = _sort_season_player_stats(player_stats, sort_by, descending=desc_flag)

    team_enc = quote(team_name, safe="")
    rows_tr: list[str] = []
    for ps in sorted_stats:
        p_name = ps["Giocatore"]
        p_enc = quote(p_name, safe="")
        j_disp = _format_jersey_display(ps.get("NUM"), empty_placeholder="—")
        safe_p = html_lib.escape(p_name)
        p_link = f'<a class="tp-player-link" href="?team={team_enc}&player={p_enc}" target="_self">{safe_p}</a>'
        rows_tr.append(
            "<tr>"
            f'<td class="num-col">{j_disp}</td>'
            f'<td class="name-col">{p_link}</td>'
            f'<td>{ps["G"]}</td>'
            f'<td>{ps["SF"]}</td>'
            f'<td>{ps["MIN_TOT"]}</td>'
            f'<td>{ps["MPG"]:.1f}</td>'
            f'<td class="pts-col">{ps["PUN"]}</td>'
            f'<td class="pts-col">{ps["PPG"]:.1f}</td>'
            f'<td>{ps["2PT_R"]}</td>'
            f'<td>{ps["3PT_R"]}</td>'
            f'<td>{ps["TL_R"]}</td>'
            f'<td>{ps["TL_T"]}</td>'
            f'<td class="pts-col">{ps["TL_PCT"]}%</td>'
            f'<td>{ps["F_C"]}</td>'
            f'<td>{ps["FPG"]:.1f}</td>'
            "</tr>"
        )

    stats_table_html = (
        '<div class="tp-stats-card">'
        '<div class="tp-stats-head">'
        f'<span>{title}</span>'
        f'<span style="font-size:11px;color:#fbbf24;">{subtitle}</span>'
        '</div>'
        '<div class="tp-table-wrap">'
        '<table class="tp-stats-table">'
        '<thead><tr>'
        '<th>#</th>'
        '<th class="left-col">GIOCATORE</th>'
        '<th>G</th>'
        '<th>SF</th>'
        '<th>MIN</th>'
        '<th>MPG</th>'
        '<th class="hi-col">PUN</th>'
        '<th class="hi-col">PPG</th>'
        '<th>2PT R</th>'
        '<th>3PT R</th>'
        '<th>TL R</th>'
        '<th>TL T</th>'
        '<th class="hi-col">TL %</th>'
        '<th>FALLI</th>'
        '<th>FPG</th>'
        '</tr></thead>'
        f'<tbody>{"".join(rows_tr)}</tbody>'
        '</table>'
        '</div>'
        '</div>'
    )
    st.markdown(stats_table_html, unsafe_allow_html=True)


def compute_player_game_logs(team_name: str, player_name: str, games_df: pd.DataFrame) -> list[dict]:
    target_key = str(player_name or "").strip().lower()
    team_games = games_df[
        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
    ].sort_values(by=["Giornata", "ID_Partita"], ascending=False)

    logs: list[dict] = []
    for g in team_games.itertuples(index=False):
        gid = str(g.ID_Partita)
        is_home = str(g.Casa) == team_name
        det = _get_match_detail(gid)
        plist = det["home_players"] if is_home else det["away_players"]
        matched = next(
            (p for p in plist if str(p.get("Giocatore", "")).strip().lower() == target_key),
            None,
        )
        if matched is None:
            continue
        logs.append(
            {
                "ID_Partita": gid,
                "Girone": str(g.Girone),
                "Giornata": int(g.Giornata),
                "Data": str(g.Data),
                "Casa": str(g.Casa),
                "Trasferta": str(g.Trasferta),
                "Punti_Casa": int(g.Punti_Casa),
                "Punti_Trasferta": int(g.Punti_Trasferta),
                "is_home": is_home,
                "stats": matched,
            }
        )
    return logs


@st.dialog("Scheda Giocatore", width="large")
def show_player_profile_dialog(
    team_name: str,
    player_name: str,
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
) -> None:
    season_stats = compute_team_player_season_stats(team_name, games_df)
    target_key = str(player_name or "").strip().lower()
    p_season = next(
        (s for s in season_stats if s["Giocatore"].strip().lower() == target_key),
        None,
    )
    logs = compute_player_game_logs(team_name, player_name, games_df)

    logo_src = logo_html_map.get(f"raw_src::{team_name}", "")
    logo_img = f'<img src="{logo_src}" alt="" />' if logo_src else "<span>🏀</span>"
    num_tag = ""
    if p_season:
        j_disp = _format_jersey_display(p_season.get("NUM"), empty_placeholder="")
        if j_disp:
            num_tag = f'<span class="pm-jersey-tag">{j_disp}</span>'

    safe_player = html_lib.escape(player_name)
    safe_team = html_lib.escape(team_name)

    st.markdown(
        '<div class="pm-hero-card">'
        '<div>'
        f'<div class="pm-name-title">{num_tag}{safe_player}</div>'
        f'<div class="pm-team-sub">{logo_img}<span>{safe_team}</span></div>'
        '</div>'
        '<div style="text-align:right;font-size:11px;font-weight:800;color:#94a3b8;">'
        'STATISTICHE STAGIONALI</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    if p_season:
        gp = p_season["G"]
        sf = p_season["SF"]
        ppg = p_season["PPG"]
        mpg = p_season["MPG"]
        fpg = p_season["FPG"]
        tot_pun = p_season["PUN"]
        tot_min = p_season["MIN_TOT"]
        r2 = p_season["2PT_R"]
        r3 = p_season["3PT_R"]
        tlr, tlt, tlp = p_season["TL_R"], p_season["TL_T"], p_season["TL_PCT"]

        st.markdown(
            '<div class="pm-kpi-grid">'
            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Partite (G / SF)</div><div class="pm-kpi-val">{gp} <span style="font-size:13px;color:#94a3b8;">({sf} SF)</span></div></div>'
            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Punti / Gara</div><div class="pm-kpi-val gold">{ppg:.1f}</div></div>'
            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Minuti / Gara</div><div class="pm-kpi-val">{mpg:.1f}</div></div>'
            f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Falli / Gara</div><div class="pm-kpi-val">{fpg:.1f}</div></div>'
            '</div>'
            '<div class="pm-extra-bar">'
            f'Totali Stagione: <strong style="color:#fbbf24;">{tot_pun} PUN</strong> • '
            f'<strong>{tot_min} MIN</strong> • '
            f'<strong>2PT R: {r2}</strong> • '
            f'<strong>3PT R: {r3}</strong> • '
            f'<strong>TL: {tlr}/{tlt} ({tlp}%)</strong> • '
            f'<strong>Falli: {p_season["F_C"]}</strong>'
            '</div>',
            unsafe_allow_html=True,
        )
    else:
        st.info("Statistiche aggregate non ancora disponibili per questo giocatore.")

    st.markdown('<div class="pm-hist-section-title">📅 Storico Partite Giocate</div>', unsafe_allow_html=True)
    if not logs:
        st.caption("Nessuna presenza registrata nei tabellini ufficiali finora.")
    else:
        cards_html: list[str] = []
        for lg in logs:
            gid_enc = quote(lg["ID_Partita"], safe="")
            tokens = lg["Data"].strip().split()
            date_str = tokens[1] if len(tokens) >= 3 else (tokens[0] if tokens else "")
            home_n = lg["Casa"]
            away_n = lg["Trasferta"]
            ph = lg["Punti_Casa"]
            pa = lg["Punti_Trasferta"]
            h_win = ph > pa
            a_win = pa > ph

            h_src = logo_html_map.get(f"raw_src::{home_n}", "")
            a_src = logo_html_map.get(f"raw_src::{away_n}", "")
            h_img = f'<img class="cal-side-logo" src="{h_src}" alt="" />' if h_src else "🏀"
            a_img = f'<img class="cal-side-logo" src="{a_src}" alt="" />' if a_src else "🏀"

            s = lg["stats"]
            p_pun = int(s.get("PUN", 0))
            p_min = str(s.get("MIN", "0") or "0")
            p_sf = " • Quintetto" if s.get("SF") else ""
            p_2r = int(s.get("2PT_R", 0))
            p_3r = int(s.get("3PT_R", 0))
            p_tlr = int(s.get("TL_R", 0))
            p_tlt = int(s.get("TL_T", 0))
            p_fc = int(s.get("F_C", 0))
            p_eff = int(s.get("EFF", 0))
            p_pm = int(s.get("PM", 0))

            chips = [
                f'<span class="pm-stat-chip pts">{p_pun} PUN</span>',
                f'<span class="pm-stat-chip">{p_min} MIN{p_sf}</span>',
                f'<span class="pm-stat-chip">2PT R: {p_2r}</span>',
                f'<span class="pm-stat-chip">3PT R: {p_3r}</span>',
            ]
            if p_tlt > 0:
                chips.append(f'<span class="pm-stat-chip">TL: {p_tlr}/{p_tlt}</span>')
            if p_fc > 0:
                chips.append(f'<span class="pm-stat-chip">Falli: {p_fc}</span>')
            if p_eff != 0:
                chips.append(f'<span class="pm-stat-chip">EFF: {p_eff}</span>')
            if p_pm != 0:
                chips.append(f'<span class="pm-stat-chip">+/-: {_format_plus_minus(p_pm)}</span>')

            cards_html.append(
                '<div class="pm-game-card">'
                f'<a class="cal-row-link" href="?match={gid_enc}" target="_self">'
                '<div class="pm-game-row">'
                '<div class="cal-round-col">'
                f'<div class="cal-round-num">{lg["Giornata"]}ª Giornata</div>'
                f'<div class="cal-round-date">{date_str}</div>'
                '</div>'
                '<div class="cal-side-home">'
                f'<span class="cal-side-name {"win" if h_win else ""}">{html_lib.escape(home_n)}</span>{h_img}'
                '</div>'
                '<div class="cal-score-box">'
                f'<div class="cal-score-line"><span class="{"cal-pts-win" if h_win else "cal-pts-lose"}">{ph}</span>'
                f'<span style="color:#64748b;margin:0 3px;">-</span>'
                f'<span class="{"cal-pts-win" if a_win else "cal-pts-lose"}">{pa}</span></div>'
                '<div class="cal-state-sub done">APRI GARA</div>'
                '</div>'
                '<div class="cal-side-away">'
                f'{a_img}<span class="cal-side-name {"win" if a_win else ""}">{html_lib.escape(away_n)}</span>'
                '</div>'
                '</div>'
                '</a>'
                f'<div class="pm-game-footer"><div class="pm-stat-pills">{"".join(chips)}</div></div>'
                '</div>'
            )
        st.markdown("".join(cards_html), unsafe_allow_html=True)

    if st.button("Chiudi scheda giocatore", key="close_player_modal", use_container_width=True):
        if "player" in st.query_params:
            del st.query_params["player"]
        st.rerun()


def render_team_detail_page(
    team_name: str,
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
    selected_player: str = "",
) -> None:
    st.markdown(MATCH_DETAIL_CSS, unsafe_allow_html=True)
    st.markdown(TEAM_PAGE_CSS, unsafe_allow_html=True)
    girone = _find_team_girone(team_name)
    if not girone:
        st.error("Squadra non trovata.")
        if st.button("← Torna alla panoramica"):
            st.query_params.clear()
            st.rerun()
        return

    if st.button("← Torna a Classifica e Calendario", key="back_from_team"):
        st.query_params.clear()
        st.rerun()

    board = compute_standings(girone, games_df)
    pos = next((idx for idx, r in enumerate(board, start=1) if r["squadra"] == team_name), "-")
    rec = next(
        (r for r in board if r["squadra"] == team_name),
        {"p": 0, "w": 0, "l": 0, "pf": 0, "ps": 0, "diff": 0, "pts": 0, "streak_events": []},
    )
    logo_tag = logo_html_map.get(
        f"hero::{team_name}",
        '<div class="md-logo-box"><span style="font-size:32px;">🏀</span></div>',
    )
    diff_str = f"+{rec['diff']}" if rec["diff"] > 0 else str(rec["diff"])
    streak_html = _render_streak_html(rec.get("streak_events", []))

    team_pal = _get_team_palette(team_name)
    team_hero_style = (
        f"background: linear-gradient(125deg, {_rgba(team_pal['rich_main'], 0.45)} 0%, "
        f"#0d2544 65%, {_rgba(team_pal['visible_accent'], 0.25)} 100%); "
        f"border-left: 5px solid {team_pal['visible_main']};"
    )
    colors_pill = (
        f'<span style="display:inline-flex;align-items:center;gap:6px;margin-top:6px;'
        f'background:rgba(15,23,42,0.75);border:1px solid rgba(255,255,255,0.2);'
        f'border-radius:999px;padding:3px 10px;font-size:11px;font-weight:800;color:#f8fafc;">'
        f'<span style="width:10px;height:10px;border-radius:50%;background:{team_pal["primary"]};border:1px solid #94a3b8;"></span>'
        f'<span style="width:10px;height:10px;border-radius:50%;background:{team_pal["secondary"]};border:1px solid #94a3b8;"></span>'
        f'Colori sociali: {team_pal["label"]}</span>'
    )

    hero_html = (
        f'<div class="team-hero" style="{team_hero_style}">'
        f'{logo_tag}'
        '<div>'
        f'<div class="team-hero-title">{team_name}</div>'
        f'<div class="team-hero-sub">{girone} • Posizione in classifica: {pos}° posto</div>'
        f'{colors_pill}'
        f'<div style="margin-top:8px;">{streak_html}</div>'
        '</div>'
        '</div>'
    )
    st.markdown(hero_html, unsafe_allow_html=True)

    kpi_html = (
        '<div class="kpi-grid">'
        f'<div class="kpi-card"><div class="kpi-label">Punti</div><div class="kpi-val">{rec["pts"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Giocate</div><div class="kpi-val">{rec["p"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Vinte</div><div class="kpi-val" style="color:#4ade80;">{rec["w"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Perse</div><div class="kpi-val" style="color:#f87171;">{rec["l"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">PF</div><div class="kpi-val">{rec["pf"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">PS</div><div class="kpi-val">{rec["ps"]}</div></div>'
        f'<div class="kpi-card"><div class="kpi-label">Diff</div><div class="kpi-val">{diff_str}</div></div>'
        '</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

    # 1) Tabella Statistiche Giocatori con ordinamento interattivo
    player_stats = compute_team_player_season_stats(team_name, games_df)
    _render_sortable_season_stats_table(
        team_name=team_name,
        player_stats=player_stats,
        key_prefix=f"tp_{team_name}",
        title="📊 Statistiche Giocatori (Clicca sul nome per aprire la scheda)",
        subtitle="Stagione Regolare",
    )

    # 2) Calendario e Risultati della Squadra
    team_games = games_df[
        (games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name)
    ].sort_values(by=["Giornata", "ID_Partita"])

    st.subheader("Calendario e Risultati della Squadra")
    st.caption("Clicca su qualsiasi riga per aprire la pagina partita con tabellini e parziali.")
    st.markdown(CALENDAR_CSS, unsafe_allow_html=True)
    st.markdown(
        build_round_html(1, team_games, logo_html_map, is_ritorno=False, girone_label=girone),
        unsafe_allow_html=True,
    )

    if selected_player:
        show_player_profile_dialog(
            team_name=team_name,
            player_name=selected_player,
            games_df=games_df,
            logo_html_map=logo_html_map,
        )


def _compute_team_quarter_profile(team_name: str, games_df: pd.DataFrame) -> dict:
    played = games_df[
        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
    ]
    n_q = 0
    pf_q = [0, 0, 0, 0]
    ps_q = [0, 0, 0, 0]
    for g in played.itertuples(index=False):
        gid = str(g.ID_Partita)
        is_home = str(g.Casa) == team_name
        det = _get_match_detail(gid)
        qh = det["quarters_home"]
        qa = det["quarters_away"]
        if sum(qh) == 0 and sum(qa) == 0:
            continue
        n_q += 1
        my_q = qh if is_home else qa
        opp_q = qa if is_home else qh
        for i in range(4):
            pf_q[i] += int(my_q[i])
            ps_q[i] += int(opp_q[i])
    if n_q == 0:
        return {"games_with_q": 0, "pf_avg": [0.0] * 4, "ps_avg": [0.0] * 4, "diff_avg": [0.0] * 4}
    pf_avg = [round(pf_q[i] / n_q, 1) for i in range(4)]
    ps_avg = [round(ps_q[i] / n_q, 1) for i in range(4)]
    diff_avg = [round((pf_q[i] - ps_q[i]) / n_q, 1) for i in range(4)]
    return {"games_with_q": n_q, "pf_avg": pf_avg, "ps_avg": ps_avg, "diff_avg": diff_avg}


def _compute_team_lineup_insights(team_name: str, games_df: pd.DataFrame) -> dict:
    """Calcola quintetto base tipo (più partenze SF), quintetti effettivi più schierati e punti quintetto vs panchina."""
    played = games_df[
        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
    ].sort_values(by=["Giornata", "ID_Partita"])

    p_stats = compute_team_player_season_stats(team_name, games_df)
    top_starters = sorted(
        [p for p in p_stats if p["SF"] > 0 or p["G"] > 0],
        key=lambda x: (-x["SF"], -x["MPG"], -x["PPG"], _jersey_sort_key(x.get("NUM"))),
    )[:5]

    lineup_counter: dict[tuple[str, ...], dict] = {}
    starter_pts_list: list[int] = []
    bench_pts_list: list[int] = []
    games_with_box = 0

    for g in played.itertuples(index=False):
        gid = str(g.ID_Partita)
        is_home = str(g.Casa) == team_name
        det = _get_match_detail(gid)
        plist = det["home_players"] if is_home else det["away_players"]
        if not plist:
            continue
        games_with_box += 1
        starters_explicit = [p for p in plist if bool(p.get("SF"))]
        five = starters_explicit[:5] if len(starters_explicit) >= 5 else _select_starting_five(plist)
        five_names_set = {p["Giocatore"].strip().lower() for p in five}

        s_pts = sum(int(p.get("PUN", 0)) for p in plist if p["Giocatore"].strip().lower() in five_names_set)
        b_pts = sum(int(p.get("PUN", 0)) for p in plist if p["Giocatore"].strip().lower() not in five_names_set)
        starter_pts_list.append(s_pts)
        bench_pts_list.append(b_pts)

        if len(five) == 5:
            sorted_five = sorted(five, key=lambda x: (_jersey_sort_key(x.get("NUM")), x["Giocatore"]))
            labels = [
                f"{_format_jersey_display(p.get('NUM'), '#—')} {_extract_surname(p['Giocatore']) or p['Giocatore']}"
                for p in sorted_five
            ]
            key_t = tuple(labels)
            if key_t not in lineup_counter:
                lineup_counter[key_t] = {"players": labels, "count": 0, "starter_pts_sum": 0}
            lineup_counter[key_t]["count"] += 1
            lineup_counter[key_t]["starter_pts_sum"] += s_pts

    top_lineups = sorted(
        lineup_counter.values(),
        key=lambda x: (-x["count"], -x["starter_pts_sum"]),
    )
    avg_starter_pts = round(sum(starter_pts_list) / len(starter_pts_list), 1) if starter_pts_list else 0.0
    avg_bench_pts = round(sum(bench_pts_list) / len(bench_pts_list), 1) if bench_pts_list else 0.0
    tot_avg = avg_starter_pts + avg_bench_pts
    starter_share_pct = round((avg_starter_pts / tot_avg) * 100.0, 1) if tot_avg > 0 else 0.0

    return {
        "games_with_box": games_with_box,
        "typical_five": top_starters,
        "top_lineups": top_lineups,
        "avg_starter_pts": avg_starter_pts,
        "avg_bench_pts": avg_bench_pts,
        "starter_share_pct": starter_share_pct,
    }


def render_scouting_page(games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:
    st.markdown(STANDINGS_CSS, unsafe_allow_html=True)
    st.markdown(MATCH_DETAIL_CSS, unsafe_allow_html=True)
    st.markdown(TEAM_PAGE_CSS, unsafe_allow_html=True)
    st.subheader("🎯 Scouting & Matchup Pre-Gara — Focus AGS DIL. TORITTO")
    st.caption(
        "Analisi dettagliata per preparare la partita: confronto statistico, quintetto base tipo, "
        "quintetti più prolifici, andamento per quarto e tabellino completo dell'avversaria."
    )

    girone_a_teams = [t["squadra"] for t in GIRONI_TEAMS.get("Girone A", []) if t["squadra"] != HIGHLIGHT_TEAM]
    upcoming_toritto = games_df[
        ((games_df["Casa"] == HIGHLIGHT_TEAM) | (games_df["Trasferta"] == HIGHLIGHT_TEAM))
        & (games_df["Stato"].astype(str).str.strip().str.lower() != "giocata")
    ].sort_values(by=["Giornata", "ID_Partita"])

    default_opp = girone_a_teams[0]
    next_game_info = ""
    if not upcoming_toritto.empty:
        nxt = upcoming_toritto.iloc[0]
        default_opp = str(nxt["Trasferta"]) if str(nxt["Casa"]) == HIGHLIGHT_TEAM else str(nxt["Casa"])
        where_lbl = "in Casa" if str(nxt["Casa"]) == HIGHLIGHT_TEAM else "in Trasferta"
        next_game_info = f"Prossimo impegno ufficiale: Giornata {int(nxt['Giornata'])} ({nxt['Data']}) — {where_lbl}"

    all_other_teams: list[str] = []
    for g_name in ("Girone A", "Girone B", "Girone C"):
        for item in GIRONI_TEAMS.get(g_name, []):
            if item["squadra"] != HIGHLIGHT_TEAM:
                all_other_teams.append(item["squadra"])

    sel_col1, sel_col2 = st.columns([2.2, 1.8])
    with sel_col1:
        default_idx = all_other_teams.index(default_opp) if default_opp in all_other_teams else 0
        opp_team = st.selectbox(
            "Seleziona Squadra Avversaria da analizzare",
            options=all_other_teams,
            index=default_idx,
            key="scouting_opp_select",
        )
    with sel_col2:
        if next_game_info and opp_team == default_opp:
            st.info(f"📅 {next_game_info}")
        else:
            opp_g = _find_team_girone(opp_team) or ""
            st.info(f"🏀 Avversaria selezionata ({opp_g})")

    opp_girone = _find_team_girone(opp_team) or "Girone A"
    tor_board = compute_standings("Girone A", games_df)
    opp_board = compute_standings(opp_girone, games_df)
    tor_rec = next((r for r in tor_board if r["squadra"] == HIGHLIGHT_TEAM), None)
    opp_rec = next((r for r in opp_board if r["squadra"] == opp_team), None)
    tor_pos = next((i for i, r in enumerate(tor_board, 1) if r["squadra"] == HIGHLIGHT_TEAM), "-")
    opp_pos = next((i for i, r in enumerate(opp_board, 1) if r["squadra"] == opp_team), "-")

    # 1) Banner Head-to-Head (protetto contro overlap dei nomi lunghi)
    tor_logo = logo_html_map.get(f"hero::{HIGHLIGHT_TEAM}", '<div class="md-logo-box">🏀</div>')
    opp_logo = logo_html_map.get(f"hero::{opp_team}", '<div class="md-logo-box">🏀</div>')
    tor_pal = _get_team_palette(HIGHLIGHT_TEAM)
    opp_pal = _get_team_palette(opp_team)

    st.markdown(
        f'<div class="md-hero" style="background:linear-gradient(115deg, {_rgba(tor_pal["rich_main"], 0.45)} 0%, #0c1e38 50%, {_rgba(opp_pal["rich_main"], 0.45)} 100%);">'
        '<div style="text-align:center;font-size:11.5px;font-weight:900;color:#fbbf24;letter-spacing:0.8px;margin-bottom:12px;text-transform:uppercase;">'
        'SCHEDA DI CONFRONTO PRE-GARA</div>'
        '<div class="md-grid">'
        f'<div class="md-team-block">{tor_logo}<div class="md-team-name">{HIGHLIGHT_TEAM}</div>'
        f'<div style="font-size:12px;color:#93c5fd;font-weight:800;">{tor_pos}° Girone A • {tor_rec["pts"] if tor_rec else 0} PT</div></div>'
        '<div class="md-center"><div class="md-score" style="font-size:34px;color:#fbbf24;">VS</div>'
        '<div class="md-status">SCOUTING REPORT</div></div>'
        f'<div class="md-team-block">{opp_logo}<div class="md-team-name">{opp_team}</div>'
        f'<div style="font-size:12px;color:#93c5fd;font-weight:800;">{opp_pos}° {opp_girone} • {opp_rec["pts"] if opp_rec else 0} PT</div></div>'
        '</div></div>',
        unsafe_allow_html=True,
    )

    # 2) Metriche Comparative con card visive ad alto contrasto
    if tor_rec and opp_rec:
        pf_diff = tor_rec["pf_g"] - opp_rec["pf_g"]
        ps_diff = opp_rec["ps_g"] - tor_rec["ps_g"]
        tor_better_off = pf_diff > 0
        opp_better_off = pf_diff < 0
        tor_better_def = ps_diff > 0
        opp_better_def = ps_diff < 0

        comp_cards_html = (
            '<div class="sc-comp-grid">'
            '<div class="sc-comp-card">'
            '<div class="sc-comp-title">🔥 Attacco (Punti Fatti / Gara)</div>'
            '<div class="sc-duel-row">'
            f'<div class="sc-duel-side"><span class="sc-duel-tag">TORITTO</span><span class="sc-duel-num {"better" if tor_better_off else ""}">{tor_rec["pf_g"]:.1f}</span></div>'
            '<span class="sc-duel-vs">VS</span>'
            f'<div class="sc-duel-side right"><span class="sc-duel-tag">AVVERSARIA</span><span class="sc-duel-num {"better" if opp_better_off else ""}">{opp_rec["pf_g"]:.1f}</span></div>'
            '</div>'
            f'<div class="sc-duel-delta">Delta Toritto: <span style="color:{"#4ade80" if pf_diff >= 0 else "#f87171"};">{pf_diff:+.1f} PT/G</span></div>'
            '</div>'
            '<div class="sc-comp-card">'
            '<div class="sc-comp-title">🛡️ Difesa (Punti Subiti / Gara)</div>'
            '<div class="sc-duel-row">'
            f'<div class="sc-duel-side"><span class="sc-duel-tag">TORITTO</span><span class="sc-duel-num {"better" if tor_better_def else ""}">{tor_rec["ps_g"]:.1f}</span></div>'
            '<span class="sc-duel-vs">VS</span>'
            f'<div class="sc-duel-side right"><span class="sc-duel-tag">AVVERSARIA</span><span class="sc-duel-num {"better" if opp_better_def else ""}">{opp_rec["ps_g"]:.1f}</span></div>'
            '</div>'
            f'<div class="sc-duel-delta">Vantaggio Difesa Toritto: <span style="color:{"#4ade80" if ps_diff >= 0 else "#f87171"};">{ps_diff:+.1f} PT/G</span></div>'
            '</div>'
            '<div class="sc-comp-card">'
            '<div class="sc-comp-title">🏠 Rendimento Casa / Trasferta</div>'
            '<div class="sc-duel-row">'
            f'<div class="sc-duel-side"><span class="sc-duel-tag">TORITTO</span><span class="sc-duel-num" style="font-size:15.5px;">{tor_rec["home_w"]}-{tor_rec["home_l"]} C • {tor_rec["away_w"]}-{tor_rec["away_l"]} T</span></div>'
            '<span class="sc-duel-vs">VS</span>'
            f'<div class="sc-duel-side right"><span class="sc-duel-tag">AVVERSARIA</span><span class="sc-duel-num" style="font-size:15.5px;">{opp_rec["home_w"]}-{opp_rec["home_l"]} C • {opp_rec["away_w"]}-{opp_rec["away_l"]} T</span></div>'
            '</div>'
            f'<div class="sc-duel-delta">Record Totale: {tor_rec["w"]}V-{tor_rec["l"]}P vs {opp_rec["w"]}V-{opp_rec["l"]}P</div>'
            '</div>'
            '<div class="sc-comp-card">'
            '<div class="sc-comp-title">⚔️ Scontri vs ≥50% & Diff. Canestri</div>'
            '<div class="sc-duel-row">'
            f'<div class="sc-duel-side"><span class="sc-duel-tag">TORITTO</span><span class="sc-duel-num" style="font-size:16px;">{tor_rec["vs50_w"]}-{tor_rec["vs50_l"]}</span></div>'
            '<span class="sc-duel-vs">VS</span>'
            f'<div class="sc-duel-side right"><span class="sc-duel-tag">AVVERSARIA</span><span class="sc-duel-num" style="font-size:16px;">{opp_rec["vs50_w"]}-{opp_rec["vs50_l"]}</span></div>'
            '</div>'
            f'<div class="sc-duel-delta">Differenziale Canestri: <span style="color:#fbbf24;">{tor_rec["diff"]:+d}</span> vs <span style="color:#fbbf24;">{opp_rec["diff"]:+d}</span></div>'
            '</div>'
            '</div>'
        )
        st.markdown(comp_cards_html, unsafe_allow_html=True)

    # 3) Analisi Quintetti con grafica dedicata (barra produzione Quintetto vs Panchina + card titolari)
    st.markdown(f"### 🏀 Analisi Quintetti e Rotazioni — {opp_team} vs {HIGHLIGHT_TEAM}")
    opp_lineups = _compute_team_lineup_insights(opp_team, games_df)
    tor_lineups = _compute_team_lineup_insights(HIGHLIGHT_TEAM, games_df)

    q_col_opp, q_col_tor = st.columns(2)
    for col_box, label_t, l_data in [
        (q_col_opp, opp_team, opp_lineups),
        (q_col_tor, HIGHLIGHT_TEAM, tor_lineups),
    ]:
        with col_box:
            l_src = logo_html_map.get(f"raw_src::{label_t}", "")
            l_img = f'<img src="{l_src}" alt="" />' if l_src else "<span>🏀</span>"
            t_pal = _get_team_palette(label_t)
            head_style = f'style="border-bottom-color:{t_pal["visible_main"]};"'

            if l_data["games_with_box"] == 0:
                card_html = (
                    '<div class="sc-lineup-card">'
                    f'<div class="sc-lineup-head" {head_style}>{l_img}<div class="sc-lineup-team">{html_lib.escape(label_t)}</div></div>'
                    '<div class="sc-lineup-body"><div style="color:#94a3b8;font-size:12.5px;font-weight:700;">'
                    'Nessun tabellino disponibile per analizzare i quintetti.</div></div>'
                    '</div>'
                )
            else:
                s_pct = l_data["starter_share_pct"]
                b_pct = round(max(0.0, 100.0 - s_pct), 1)
                starters_rows_html = []
                for p in l_data["typical_five"]:
                    j_disp = _format_jersey_display(p.get("NUM"), "#—")
                    starters_rows_html.append(
                        '<div class="sc-starter-row">'
                        f'<span class="sc-st-num">{j_disp}</span>'
                        f'<span class="sc-st-name">{html_lib.escape(p["Giocatore"])}</span>'
                        f'<span class="sc-st-chip">{p["SF"]}/{p["G"]} SF</span>'
                        f'<span class="sc-st-chip">{p["MPG"]:.1f} MIN</span>'
                        f'<span class="sc-st-chip pts">{p["PPG"]:.1f} PPG</span>'
                        '</div>'
                    )

                best_lu_html = ""
                if l_data["top_lineups"]:
                    best_lu = l_data["top_lineups"][0]
                    avg_lu_pts = round(best_lu["starter_pts_sum"] / best_lu["count"], 1) if best_lu["count"] > 0 else 0.0
                    best_lu_html = (
                        '<div class="sc-best-lu-box">'
                        f'<div style="font-size:10.5px;font-weight:900;color:#fbbf24;text-transform:uppercase;margin-bottom:3px;">'
                        f'🔥 Quintetto Effettivo più schierato ({best_lu["count"]} gare • {avg_lu_pts:.1f} PT/G del quintetto)</div>'
                        f'<div style="font-weight:700;">{" • ".join(html_lib.escape(x) for x in best_lu["players"])}</div>'
                        '</div>'
                    )

                card_html = (
                    '<div class="sc-lineup-card">'
                    f'<div class="sc-lineup-head" {head_style}>{l_img}<div class="sc-lineup-team">{html_lib.escape(label_t)}</div></div>'
                    '<div class="sc-lineup-body">'
                    '<div class="sc-split-bar-wrap">'
                    '<div class="sc-split-labels">'
                    f'<span style="color:#fbbf24;">Quintetto: {l_data["avg_starter_pts"]:.1f} PT/G ({s_pct:.0f}%)</span>'
                    f'<span style="color:#38bdf8;">Panchina: {l_data["avg_bench_pts"]:.1f} PT/G ({b_pct:.0f}%)</span>'
                    '</div>'
                    '<div class="sc-split-track">'
                    f'<div class="sc-split-fill-s" style="width:{s_pct}%;"></div>'
                    f'<div class="sc-split-fill-b" style="width:{b_pct}%;"></div>'
                    '</div>'
                    '</div>'
                    '<div style="font-size:11px;font-weight:900;color:#93c5fd;text-transform:uppercase;letter-spacing:0.5px;">'
                    '🌟 Quintetto Base Tipo (più partenze in quintetto)</div>'
                    f'<div class="sc-starter-list">{"".join(starters_rows_html)}</div>'
                    f'{best_lu_html}'
                    '</div>'
                    '</div>'
                )
            st.markdown(card_html, unsafe_allow_html=True)

    # 4) Andamento per Quarto con 4 card grafiche affiancate (1Q, 2Q, 3Q, 4Q)
    st.markdown("### ⏱️ Analisi per Quarto (Punti Fatti, Subiti e Differenziale Medio)")
    tor_qp = _compute_team_quarter_profile(HIGHLIGHT_TEAM, games_df)
    opp_qp = _compute_team_quarter_profile(opp_team, games_df)

    if tor_qp["games_with_q"] == 0 and opp_qp["games_with_q"] == 0:
        st.info("Inserisci i parziali per quarto nei tabellini per attivare il confronto quarto per quarto.")
    else:
        def _q_badge(val: float, active: bool) -> str:
            if not active:
                return '<span class="q-pill-zero">—</span>'
            if val > 0:
                return f'<span class="q-pill-pos">{val:+.1f}</span>'
            if val < 0:
                return f'<span class="q-pill-neg">{val:+.1f}</span>'
            return '<span class="q-pill-zero">0.0</span>'

        q_cards = ['<div class="sc-q-grid">']
        for idx_q in range(4):
            tor_has = tor_qp["games_with_q"] > 0
            opp_has = opp_qp["games_with_q"] > 0
            tor_vals = f"{tor_qp['pf_avg'][idx_q]:.1f} / {tor_qp['ps_avg'][idx_q]:.1f}" if tor_has else "— / —"
            opp_vals = f"{opp_qp['pf_avg'][idx_q]:.1f} / {opp_qp['ps_avg'][idx_q]:.1f}" if opp_has else "— / —"
            q_cards.append(
                '<div class="sc-q-card">'
                f'<div class="sc-q-hdr">{idx_q + 1}° QUARTO (PF / PS)</div>'
                '<div class="sc-q-team-row">'
                '<div><div class="sc-q-tname" style="color:#93c5fd;">TORITTO</div>'
                f'<div class="sc-q-vals">{tor_vals}</div></div>'
                f'{_q_badge(tor_qp["diff_avg"][idx_q], tor_has)}'
                '</div>'
                '<div class="sc-q-team-row">'
                f'<div><div class="sc-q-tname">{html_lib.escape(opp_team)}</div>'
                f'<div class="sc-q-vals">{opp_vals}</div></div>'
                f'{_q_badge(opp_qp["diff_avg"][idx_q], opp_has)}'
                '</div>'
                '</div>'
            )
        q_cards.append("</div>")
        st.markdown("".join(q_cards), unsafe_allow_html=True)

    # 5) Giocatori Chiave dell'Avversaria & Tabellino Completo Ordinabile
    st.markdown(f"### ⭐ Giocatori Chiave & Statistiche Stagionali — {opp_team}")
    opp_pstats = compute_team_player_season_stats(opp_team, games_df)
    if not opp_pstats:
        st.warning(f"Nessun tabellino individuale registrato finora per {opp_team}.")
    else:
        top_scorers = sorted(opp_pstats, key=lambda x: (-x["PPG"], -x["PUN"]))[:3]
        k_cols = st.columns(len(top_scorers))
        for idx_s, sp in enumerate(top_scorers):
            with k_cols[idx_s]:
                j_disp = _format_jersey_display(sp.get("NUM"), empty_placeholder="")
                num_lbl = f"{j_disp} " if j_disp else ""
                st.markdown(
                    '<div class="kpi-card" style="text-align:left;border-left:4px solid #fbbf24;">'
                    f'<div class="kpi-label">TOP REALIZZATORE #{idx_s + 1}</div>'
                    f'<div style="font-size:15px;font-weight:900;color:#ffffff;margin-top:3px;">{num_lbl}{html_lib.escape(sp["Giocatore"])}</div>'
                    f'<div style="font-size:18px;font-weight:900;color:#fbbf24;margin-top:4px;">{sp["PPG"]:.1f} PPG <span style="font-size:11px;color:#94a3b8;">({sp["PUN"]} PT in {sp["G"]}G)</span></div>'
                    f'<div style="font-size:11px;color:#cbd5e1;margin-top:3px;">2PT R: {sp["2PT_R"]} • 3PT R: {sp["3PT_R"]} • TL: {sp["TL_R"]}/{sp["TL_T"]} ({sp["TL_PCT"]}%) • Falli: {sp["F_C"]}</div>'
                    '</div>',
                    unsafe_allow_html=True,
                )

        _render_sortable_season_stats_table(
            team_name=opp_team,
            player_stats=opp_pstats,
            key_prefix=f"scouting_{opp_team}",
            title=f"📋 Tabellino Completo Giocatori — {opp_team}",
            subtitle="Clicca su un giocatore per lo storico gare",
        )

    # 6) Precedenti Diretti & Ultime 5 Gare
    h2h_games = games_df[
        ((games_df["Casa"] == HIGHLIGHT_TEAM) & (games_df["Trasferta"] == opp_team))
        | ((games_df["Casa"] == opp_team) & (games_df["Trasferta"] == HIGHLIGHT_TEAM))
    ].sort_values(by=["Giornata", "ID_Partita"])
    if not h2h_games.empty:
        st.markdown("### 🆚 Precedenti Stagionali Diretti")
        st.markdown(CALENDAR_CSS, unsafe_allow_html=True)
        st.markdown(
            build_round_html(1, h2h_games, logo_html_map, is_ritorno=False, girone_label=opp_girone),
            unsafe_allow_html=True,
        )

    render_team_recent_history_columns(
        home_team=HIGHLIGHT_TEAM,
        away_team=opp_team,
        games_df=games_df,
        logo_html_map=logo_html_map,
    )


def render_calendar(girone: str, games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:
    st.markdown(CALENDAR_CSS, unsafe_allow_html=True)
    st.subheader(f"Calendario Completo — {girone}")

    g_df = games_df[games_df["Girone"] == girone].copy()
    teams_in_girone = sorted([item["squadra"] for item in GIRONI_TEAMS.get(girone, [])])
    all_rounds = sorted(g_df["Giornata"].unique().tolist())

    total_games_count = len(g_df)
    played_games_count = int((g_df["Stato"].astype(str).str.strip().str.lower() == "giocata").sum())
    todo_games_count = total_games_count - played_games_count

    st.markdown(
        '<div class="cal-filter-banner">'
        '<div>'
        '<div class="cal-filter-title">🔎 Ricerca e Filtri Partite</div>'
        '<div class="cal-filter-sub">Seleziona una o più giornate, filtra una squadra oppure clicca su una riga gara per aprire il tabellino.</div>'
        '</div>'
        '<div class="cal-filter-pills">'
        f'<div class="cal-pill">Gare totali: <span>{total_games_count}</span></div>'
        f'<div class="cal-pill">Concluse: <span>{played_games_count}</span></div>'
        f'<div class="cal-pill">Da giocare: <span>{todo_games_count}</span></div>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    f1, f2 = st.columns([1.3, 1.3])
    with f1:
        selected_rounds = st.multiselect(
            "Giornata",
            options=all_rounds,
            default=[],
            format_func=lambda r: (
                f"{r}ª Giornata (Andata)" if r <= 11 else f"{r}ª Giornata ({r - 11}ª Ritorno)"
            ),
            placeholder="Tutte le giornate (clicca per selezionare una o più)",
            key=f"cal_rounds_{girone}",
        )
    with f2:
        selected_teams = st.multiselect(
            "Squadra",
            options=teams_in_girone,
            default=[],
            placeholder="Tutte le squadre (clicca per selezionare una o più)",
            key=f"cal_teams_{girone}",
        )

    filtered = g_df.copy()
    if selected_rounds:
        filtered = filtered[filtered["Giornata"].isin(selected_rounds)]
    if selected_teams:
        filtered = filtered[
            filtered["Casa"].isin(selected_teams) | filtered["Trasferta"].isin(selected_teams)
        ]

    if selected_rounds or selected_teams:
        st.caption(f"Visualizzate **{len(filtered)}** partite corrispondenti ai filtri attivi.")

    rounds_to_show = sorted(selected_rounds) if selected_rounds else all_rounds
    andata_rounds = [r for r in rounds_to_show if r <= 11]
    ritorno_rounds = [r for r in rounds_to_show if r > 11]

    if not andata_rounds and not ritorno_rounds:
        st.info("Nessuna giornata selezionata.")
        return

    if andata_rounds:
        st.markdown('<div class="cal-phase-hdr">📅 GIRONE DI ANDATA (1ª – 11ª Giornata)</div>', unsafe_allow_html=True)
        for r_num in andata_rounds:
            r_games = filtered[filtered["Giornata"] == r_num].sort_values(by=["ID_Partita"])
            if selected_teams and r_games.empty:
                continue
            st.markdown(
                build_round_html(r_num, r_games, logo_html_map, is_ritorno=False, girone_label=girone),
                unsafe_allow_html=True,
            )

    if ritorno_rounds:
        st.markdown('<div class="cal-phase-hdr">🔄 GIRONE DI RITORNO (12ª – 22ª Giornata)</div>', unsafe_allow_html=True)
        for r_num in ritorno_rounds:
            r_games = filtered[filtered["Giornata"] == r_num].sort_values(by=["ID_Partita"])
            if selected_teams and r_games.empty:
                continue
            st.markdown(
                build_round_html(r_num, r_games, logo_html_map, is_ritorno=True, girone_label=girone),
                unsafe_allow_html=True,
            )


def render_staff_sidebar(games_df: pd.DataFrame) -> None:
    with st.sidebar:
        st.markdown("### 🔐 Area Staff")
        if "staff_authenticated" not in st.session_state:
            st.session_state["staff_authenticated"] = False

        if not st.session_state["staff_authenticated"]:
            pwd = st.text_input("Password Staff", type="password", key="staff_pwd_input")
            if st.button("Accedi", use_container_width=True):
                if pwd == STAFF_PASSWORD:
                    st.session_state["staff_authenticated"] = True
                    st.rerun()
                else:
                    st.error("Password non corretta.")
            return

        st.success("Accesso Staff attivo")
        if st.button("Esci da Area Staff", use_container_width=True):
            st.session_state["staff_authenticated"] = False
            st.rerun()

        cfg = _get_github_config()
        if cfg["token"]:
            st.caption(f"Persistenza GitHub attiva ({cfg['owner']}/{cfg['repo']} @ {cfg['branch']}).")
        else:
            st.warning("GITHUB_TOKEN non impostato nei Secrets: i salvataggi resteranno solo in sessione.")

        st.markdown("---")
        st.markdown("#### Aggiorna Risultato / Data")
        girone_edit = st.selectbox("Girone", ["Girone A", "Girone B", "Girone C"], key="edit_girone")
        g_sub = games_df[games_df["Girone"] == girone_edit].sort_values(by=["Giornata", "ID_Partita"])
        options = {
            f"G{int(r.Giornata):02d} • {r.Casa} vs {r.Trasferta} ({r.Stato})": str(r.ID_Partita)
            for r in g_sub.itertuples(index=False)
        }
        selected_label = st.selectbox("Partita", list(options.keys()), key="edit_match_select")
        selected_id = options[selected_label]
        row = g_sub[g_sub["ID_Partita"] == selected_id].iloc[0]

        with st.form("staff_edit_form"):
            new_date = st.text_input("Data e Ora", value=str(row["Data"]))
            stato_options = ["Da giocare", "Giocata"]
            current_stato = str(row["Stato"]) if str(row["Stato"]) in stato_options else "Da giocare"
            new_stato = st.selectbox("Stato", stato_options, index=stato_options.index(current_stato))
            c1, c2 = st.columns(2)
            with c1:
                new_p_casa = st.number_input("Punti Casa", min_value=0, max_value=250, value=int(row["Punti_Casa"]), step=1)
            with c2:
                new_p_trasf = st.number_input("Punti Trasferta", min_value=0, max_value=250, value=int(row["Punti_Trasferta"]), step=1)

            submitted = st.form_submit_button("Salva modifica", type="primary", use_container_width=True)
            if submitted:
                ok, msg, updated_overrides = save_game_override_persistent(
                    selected_id,
                    {
                        "Data": new_date.strip(),
                        "Stato": new_stato,
                        "Punti_Casa": int(new_p_casa),
                        "Punti_Trasferta": int(new_p_trasf),
                    },
                )
                st.session_state["game_overrides"] = updated_overrides
                if ok:
                    st.success(msg)
                else:
                    st.warning(msg)
                st.rerun()

        if st.button("Apri pagina partita selezionata", use_container_width=True):
            st.query_params.clear()
            st.query_params["match"] = selected_id
            st.rerun()


def main() -> None:
    st.markdown(GLOBAL_UI_CSS, unsafe_allow_html=True)

    if "standings_orders" not in st.session_state:
        st.session_state["standings_orders"] = load_standings_orders()

    if "match_details_store" not in st.session_state:
        st.session_state["match_details_store"] = load_match_details_store()

    games_df = load_full_games_df()
    logo_html_map = build_team_logo_html_map(GITHUB_RAW_BASE)

    render_staff_sidebar(games_df)

    st.markdown(
        f"""
        <div class="topbar-card">
            <div class="topbar-title">🏀 Campionati DR2 Puglia — Classifiche, Calendario e Statistiche</div>
            <div class="topbar-sub">{OUR_TEAM} • Stagione Regolare 2026/2027 • Gironi A, B e C</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    match_param = str(st.query_params.get("match", "") or "").strip()
    team_param = str(st.query_params.get("team", "") or "").strip()
    player_param = str(st.query_params.get("player", "") or "").strip()

    if match_param:
        render_match_detail_page(match_param, games_df, logo_html_map)
        return

    if team_param:
        render_team_detail_page(
            team_param,
            games_df,
            logo_html_map,
            selected_player=player_param,
        )
        return

    thirds_board = compute_thirds_standings(games_df)

    tab_a, tab_b, tab_c, tab_scout = st.tabs(
        ["🏆 Girone A", "🏆 Girone B", "🏆 Girone C", "🎯 Scouting Pre-Gara"]
    )
    for tab, girone_name in ((tab_a, "Girone A"), (tab_b, "Girone B"), (tab_c, "Girone C")):
        with tab:
            sub_standings, sub_scorers, sub_teams, sub_calendar = st.tabs(
                ["📊 Classifica", "🏅 Classifica Marcatori", "🛡️ Squadre", "📅 Calendario Completo"]
            )
            with sub_standings:
                rows = compute_standings(girone_name, games_df)
                render_standings(girone_name, rows, thirds_board, logo_html_map, games_df=games_df)
            with sub_scorers:
                render_girone_scorers_leaderboard(girone_name, games_df, logo_html_map)
            with sub_teams:
                render_teams_grid(girone_name, games_df, logo_html_map)
            with sub_calendar:
                render_calendar(girone_name, games_df, logo_html_map)

    with tab_scout:
        render_scouting_page(games_df, logo_html_map)


if __name__ == "__main__":
    main()

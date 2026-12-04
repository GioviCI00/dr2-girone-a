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

import altair as alt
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

DATA_VERSION = "2026-12-04-v28-dr2-power-rating-fix"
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
        json.dumps(clean, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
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


def _render_dr2_power_rating(
    girone: str,
    rows: list[dict],
    rating_data: dict,
    logo_html_map: dict[str, str],
) -> None:
    """Sezione visiva del Rating individuale delle squadre e dell'indice competitivo del girone."""
    ratings = rating_data.get("ratings", {})
    last_delta = rating_data.get("last_delta", {})
    history = rating_data.get("history", {})
    rounds_played = int(rating_data.get("rounds_played", 0))

    st.markdown("### 📊 DR2 Power Rating")
    st.caption(
        "Valutazione matematica dinamica delle prestazioni nel proprio girone "
        "(base iniziale 1500, aggiornamento automatico a ogni risultato inserito)."
    )

    with st.expander("ℹ️ Come funziona il DR2 Power Rating"):
        st.markdown(
            "- **Rating individuale (base 1500):** misura la forza stimata di ciascuna squadra "
            "all'interno del proprio girone.\n"
            "- **Aggiornamento automatico:** battere un avversario con Rating più alto (soprattutto in trasferta) "
            "fa guadagnare più punti rispetto a una vittoria contro una squadra più in basso; "
            "una sconfitta contro un avversario più debole comporta un calo maggiore.\n"
            "- **Correttivo sul margine:** lo scarto finale incide in modo contenuto (al massimo +25%), "
            "evitando che una singola vittoria molto larga distorca la valutazione.\n"
            "- **Confronto tra gironi:** nella classifica delle migliori terze il Rating viene mostrato "
            "come indicatore di contesto, senza modificare i punti ufficiali."
        )

    difficulty = _dr2_group_difficulty(rows, rating_data)
    if rounds_played < 3 or difficulty.get("score") is None:
        st.info(
            "Indice di difficoltà competitiva del girone: **Dati ancora insufficienti** "
            "(disponibile dopo almeno 3 giornate complete)."
        )
    else:
        st.markdown(
            f'<div class="lvl-kpi-grid" style="grid-template-columns: repeat(2, minmax(0, 1fr));">'
            f'<div class="lvl-kpi-card">'
            f'<div class="lvl-kpi-lbl">Difficoltà competitiva {girone} (provvisoria)</div>'
            f'<div class="lvl-kpi-val">{_dr2_stars_text(difficulty["stars"])} ({difficulty["score"]}/100)</div>'
            f'<div class="lvl-kpi-sub">{difficulty["label"]} • basato sulle squadre attive nel girone</div>'
            f'</div>'
            f'<div class="lvl-kpi-card green">'
            f'<div class="lvl-kpi-lbl">Stato aggiornamento</div>'
            f'<div class="lvl-kpi-val">{rounds_played} giornate elaborate</div>'
            f'<div class="lvl-kpi-sub">Ricalcolo istantaneo su tutti i risultati</div>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # Costruzione Tabella HTML coordinata al tema scuro del sito
    table_rows_html = []
    for r in rows:
        team = str(r["squadra"])
        val = float(ratings.get(team, DR2_RATING_INITIAL))
        delta = float(last_delta.get(team, 0.0))
        stars = dr2_rating_stars(val)
        src = logo_html_map.get(f"raw_src::{team}", "")
        logo_tag = f'<img src="{src}" alt="" />' if src else "<span>🏀</span>"
        hi_cls = "pr-highlight" if team == HIGHLIGHT_TEAM else ""

        if delta > 0.05:
            delta_html = f'<span class="pr-delta-pos">+{delta:.1f}</span>'
        elif delta < -0.05:
            delta_html = f'<span class="pr-delta-neg">{delta:.1f}</span>'
        else:
            delta_html = '<span class="pr-delta-zero">0.0</span>'

        table_rows_html.append(
            f'<tr class="{hi_cls}">'
            f'<td><b>{int(r["pos"])}</b></td>'
            f'<td class="pr-team">{logo_tag}<span>{html_lib.escape(team)}</span></td>'
            f'<td><span class="pr-val-badge">{val:.1f}</span></td>'
            f'<td><span class="pr-stars">{_dr2_stars_text(stars)}</span></td>'
            f'<td>{delta_html}</td>'
            f'<td>{int(r["pts"])}</td>'
            f'</tr>'
        )

    pr_table_html = (
        '<div class="pr-table-wrap">'
        '<table class="pr-table">'
        '<thead><tr>'
        '<th style="width:52px;">Pos</th>'
        '<th class="left">Squadra</th>'
        '<th style="width:115px;">Rating</th>'
        '<th style="width:130px;">Livello</th>'
        '<th style="width:125px;">Variazione</th>'
        '<th style="width:85px;">Punti</th>'
        '</tr></thead>'
        f'<tbody>{"".join(table_rows_html)}</tbody>'
        '</table>'
        '</div>'
    )
    st.markdown(pr_table_html, unsafe_allow_html=True)

    # Grafico Altair con asse Y dinamico (zoomato sulle variazioni reali, mai piatto)
    team_names = [str(r["squadra"]) for r in rows]
    default_teams = [HIGHLIGHT_TEAM] if HIGHLIGHT_TEAM in team_names else team_names[:3]
    selected_teams = st.multiselect(
        "Andamento Rating per giornata",
        options=team_names,
        default=default_teams,
        key=f"dr2_rating_chart_{girone}",
    )
    if selected_teams:
        chart_records = []
        for team in selected_teams:
            for pt in history.get(team, []):
                chart_records.append(
                    {
                        "Giornata": int(pt["giornata"]),
                        "Squadra": team,
                        "Rating": float(pt["rating"]),
                    }
                )
        if chart_records:
            chart_df = pd.DataFrame(chart_records)
            min_r = float(chart_df["Rating"].min())
            max_r = float(chart_df["Rating"].max())
            span = max_r - min_r
            pad = max(8.0, round(span * 0.22, 1))
            y_min = math.floor(min_r - pad)
            y_max = math.ceil(max_r + pad)
            if y_max - y_min < 20:
                mid = (y_max + y_min) / 2.0
                y_min = math.floor(mid - 10)
                y_max = math.ceil(mid + 10)

            base = alt.Chart(chart_df).encode(
                x=alt.X(
                    "Giornata:Q",
                    axis=alt.Axis(
                        tickMinStep=1,
                        format="d",
                        title="Giornata",
                        labelColor="#cbd5e1",
                        titleColor="#fbbf24",
                        gridColor="rgba(148,163,184,0.12)",
                    ),
                ),
                y=alt.Y(
                    "Rating:Q",
                    scale=alt.Scale(domain=[y_min, y_max], zero=False),
                    axis=alt.Axis(
                        title="DR2 Power Rating",
                        labelColor="#cbd5e1",
                        titleColor="#fbbf24",
                        gridColor="rgba(148,163,184,0.16)",
                    ),
                ),
                color=alt.Color(
                    "Squadra:N",
                    legend=alt.Legend(
                        orient="bottom",
                        columns=2,
                        labelColor="#f1f5f9",
                        titleColor="#fbbf24",
                        labelLimit=240,
                    ),
                ),
                tooltip=[
                    alt.Tooltip("Squadra:N", title="Squadra"),
                    alt.Tooltip("Giornata:Q", title="Giornata", format="d"),
                    alt.Tooltip("Rating:Q", title="Rating", format=".1f"),
                ],
            )

            line_layer = base.mark_line(strokeWidth=3)
            point_layer = base.mark_point(size=75, filled=True)
            baseline_rule = (
                alt.Chart(pd.DataFrame({"y": [DR2_RATING_INITIAL]}))
                .mark_rule(strokeDash=[5, 5], color="rgba(251,191,36,0.45)")
                .encode(y="y:Q")
            )

            final_chart = (
                (baseline_rule + line_layer + point_layer)
                .properties(height=330, background="#0b1627")
                .configure_view(stroke="rgba(148,163,184,0.22)")
            )
            st.altair_chart(final_chart, use_container_width=True)


def compute_girone_standings(girone: str, games_df: pd.DataFrame) -> list[dict]:
    teams = [t["squadra"] for t in GIRONI_TEAMS.get(girone, [])]
    stats = {
        sq: {
            "squadra": sq,
            "pts": 0,
            "p": 0,
            "w": 0,
            "l": 0,
            "pf": 0,
            "ps": 0,
            "home_w": 0,
            "home_l": 0,
            "away_w": 0,
            "away_l": 0,
            "events": [],
        }
        for sq in teams
    }

    played_df = games_df[
        (games_df["Girone"] == girone)
        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
    ].sort_values(by=["Giornata", "ID_Partita"])

    played_list = list(played_df.itertuples(index=False))

    for g in played_list:
        home = str(g.Casa)
        away = str(g.Trasferta)
        p_home = int(g.Punti_Casa)
        p_away = int(g.Punti_Trasferta)
        gid = str(g.ID_Partita)
        tip_data = _format_tooltip_data(g)

        if home in stats:
            stats[home]["p"] += 1
            stats[home]["pf"] += p_home
            stats[home]["ps"] += p_away
            if p_home > p_away:
                stats[home]["w"] += 1
                stats[home]["pts"] += 2
                stats[home]["home_w"] += 1
                stats[home]["events"].append(
                    {"res": "W", "game_id": gid, "tooltip_data": tip_data}
                )
            else:
                stats[home]["l"] += 1
                stats[home]["home_l"] += 1
                stats[home]["events"].append(
                    {"res": "L", "game_id": gid, "tooltip_data": tip_data}
                )

        if away in stats:
            stats[away]["p"] += 1
            stats[away]["pf"] += p_away
            stats[away]["ps"] += p_home
            if p_away > p_home:
                stats[away]["w"] += 1
                stats[away]["pts"] += 2
                stats[away]["away_w"] += 1
                stats[away]["events"].append(
                    {"res": "W", "game_id": gid, "tooltip_data": tip_data}
                )
            else:
                stats[away]["l"] += 1
                stats[away]["away_l"] += 1
                stats[away]["events"].append(
                    {"res": "L", "game_id": gid, "tooltip_data": tip_data}
                )

    rows = []
    for sq, d in stats.items():
        d["diff"] = d["pf"] - d["ps"]
        d["pct_w"] = round((d["w"] / d["p"]) * 100.0, 1) if d["p"] > 0 else 0.0
        rows.append(d)

    # 1) Ordina prima per Punti decrescenti
    rows.sort(key=lambda r: (-r["pts"], -r["diff"], r["squadra"]))

    # 2) In caso di parità punti, applica classifica avulsa (scontri diretti) e poi differenza canestri
    final_rows: list[dict] = []
    i = 0
    while i < len(rows):
        j = i + 1
        while j < len(rows) and rows[j]["pts"] == rows[i]["pts"]:
            j += 1
        tied_bucket = rows[i:j]
        final_rows.extend(_rank_tied_group(tied_bucket, played_list))
        i = j

    final_rows = _apply_manual_standings_order(girone, final_rows)

    for idx, r in enumerate(final_rows, start=1):
        r["pos"] = idx
    return final_rows


def _render_girone_board(
    girone: str,
    rows: list[dict],
    logo_html_map: dict[str, str],
    rating_data: dict | None = None,
) -> None:
    st.markdown(f"### 🏆 Classifica {girone}")
    rating_map = (rating_data or {}).get("ratings", {})
    delta_map = (rating_data or {}).get("last_delta", {})

    header_html = (
        '<div class="board-head">'
        '<div>#</div>'
        '<div>LOGO</div>'
        '<div class="left">SQUADRA</div>'
        '<div>P</div>'
        '<div>W</div>'
        '<div>L</div>'
        '<div>PF</div>'
        '<div>PS</div>'
        '<div>DIFF</div>'
        '<div>CASA</div>'
        '<div>TRASF</div>'
        '<div>%W</div>'
        '<div>STREAK</div>'
        '<div>PTS</div>'
        '</div>'
    )

    body_parts = ['<div class="board-box" style="overflow-x:auto;">', '<div style="min-width:980px;">', header_html]

    for r in rows:
        pos = r["pos"]
        if pos == 1:
            body_parts.append('<div class="zone-tag zone-promo">1° &bull; Promozione diretta DR1</div>')
            row_cls = "row-promo"
        elif pos == 2:
            body_parts.append('<div class="zone-tag zone-po">2° - 5° &bull; Playoff Promozione (3° migliore tra i 3 gironi)</div>')
            row_cls = "row-po"
        elif 3 <= pos <= 5:
            row_cls = "row-po"
        else:
            if pos == 6:
                body_parts.append('<div class="zone-tag zone-pout">6° - 11° &bull; Playout Salvezza</div>')
            row_cls = "row-pout"

        squadra = r["squadra"]
        if squadra == HIGHLIGHT_TEAM:
            row_cls = f"{row_cls} row-highlight-team"

        team_href = f"?team={quote(squadra, safe='')}"
        logo_cell = logo_html_map.get(f"board::{squadra}", '<div class="b-pos">🏀</div>')
        diff_str = f"+{r['diff']}" if r["diff"] > 0 else str(r["diff"])
        casa_str = f"{r['home_w']}-{r['home_l']}"
        trasf_str = f"{r['away_w']}-{r['away_l']}"
        pct_str = f"{r['pct_w']:.0f}%"
        streak_html = _render_streak_html(r["events"], max_items=5)
        r_val = float(rating_map.get(squadra, DR2_RATING_INITIAL))
        r_delta = float(delta_map.get(squadra, 0.0))
        r_stars = _dr2_stars_text(dr2_rating_stars(r_val))
        delta_txt = f"+{r_delta:.1f}" if r_delta > 0 else f"{r_delta:.1f}"

        body_parts.append(
            f'<div class="board-row {row_cls}">'
            f'<div class="b-pos">{pos}</div>'
            f'<div>{logo_cell}</div>'
            f'<div>'
            f'<a class="team-link" href="{team_href}" target="_self">{squadra}</a>'
            f'<div class="b-sub">Rating: {r_val:.1f} ({delta_txt}) • {r_stars}</div>'
            f'</div>'
            f'<div class="b-val">{r["p"]}</div>'
            f'<div class="b-val">{r["w"]}</div>'
            f'<div class="b-val">{r["l"]}</div>'
            f'<div class="b-val">{r["pf"]}</div>'
            f'<div class="b-val">{r["ps"]}</div>'
            f'<div class="b-val">{diff_str}</div>'
            f'<div class="b-val">{casa_str}</div>'
            f'<div class="b-val">{trasf_str}</div>'
            f'<div class="b-val">{pct_str}</div>'
            f'<div style="display:flex;justify-content:center;">{streak_html}</div>'
            f'<div class="b-pts">{r["pts"]}</div>'
            f'</div>'
        )

    body_parts.append("</div></div>")
    st.markdown("".join(body_parts), unsafe_allow_html=True)

    _render_standings_order_editor(girone, rows)
    if rating_data is not None:
        _render_dr2_power_rating(girone, rows, rating_data, logo_html_map)


def _render_best_thirds_board(
    all_standings: dict[str, list[dict]],
    logo_html_map: dict[str, str],
    rating_data: dict | None = None,
) -> None:
    st.markdown("### 🥉 Classifica Migliori Terze (Gironi A • B • C)")
    st.caption(
        "Le prime 2 di ogni girone + le 2 migliori terze classificate (8 squadre totali) accedono ai Playoff Promozione. "
        "I punti ufficiali e i criteri di spareggio determinano la classifica; il Rating* mostra l'andamento relativo nel proprio girone."
    )
    rating_map = (rating_data or {}).get("ratings", {})

    thirds = []
    for g_name in ("Girone A", "Girone B", "Girone C"):
        g_rows = all_standings.get(g_name, [])
        if len(g_rows) >= 3:
            item = dict(g_rows[2])
            item["girone"] = g_name
            thirds.append(item)

    thirds.sort(key=lambda r: (-r["pts"], -r["diff"], -r["pf"], r["squadra"]))

    header_html = (
        '<div class="board-head board-head-thirds">'
        '<div>#</div>'
        '<div>LOGO</div>'
        '<div class="left">TERZA CLASSIFICATA</div>'
        '<div>P</div>'
        '<div>W</div>'
        '<div>L</div>'
        '<div>DIFF</div>'
        '<div>RATING*</div>'
        '<div>STREAK</div>'
        '<div>PTS</div>'
        '</div>'
    )

    body_parts = ['<div class="board-box" style="overflow-x:auto;">', '<div style="min-width:780px;">', header_html]
    for idx, t in enumerate(thirds, start=1):
        qualifies = idx <= 2
        row_cls = "row-qual" if qualifies else "row-out"
        if t["squadra"] == HIGHLIGHT_TEAM:
            row_cls = f"{row_cls} row-highlight-team"
        badge = '<span class="badge-ok">QUALIFICATA PLAYOFF</span>' if qualifies else '<span class="badge-no">PLAYOUT</span>'
        squadra = t["squadra"]
        team_href = f"?team={quote(squadra, safe='')}"
        logo_cell = logo_html_map.get(f"board::{squadra}", '<div class="b-pos">🏀</div>')
        diff_str = f"+{t['diff']}" if t["diff"] > 0 else str(t["diff"])
        r_val = float(rating_map.get(squadra, DR2_RATING_INITIAL))
        streak_html = _render_streak_html(t["events"], max_items=5)

        body_parts.append(
            f'<div class="board-row board-row-thirds {row_cls}">'
            f'<div class="b-pos">{idx}°</div>'
            f'<div>{logo_cell}</div>'
            f'<div>'
            f'<a class="team-link" href="{team_href}" target="_self">{squadra}</a> {badge}'
            f'<div class="b-sub">3ª {t["girone"]} &bull; PF {t["pf"]} / PS {t["ps"]}</div>'
            f'</div>'
            f'<div class="b-val">{t["p"]}</div>'
            f'<div class="b-val">{t["w"]}</div>'
            f'<div class="b-val">{t["l"]}</div>'
            f'<div class="b-val">{diff_str}</div>'
            f'<div class="b-val">{r_val:.1f}</div>'
            f'<div style="display:flex;justify-content:center;">{streak_html}</div>'
            f'<div class="b-pts">{t["pts"]}</div>'
            f'</div>'
        )
    body_parts.append("</div></div>")
    st.markdown("".join(body_parts), unsafe_allow_html=True)


def _render_group_level_and_quarters(
    girone: str,
    rows: list[dict],
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
) -> None:
    """Sezione analitica in fondo alle classifiche: livello del girone e differenziale per quarto."""
    st.markdown("---")
    st.markdown(f"### 📊 Livello Competitivo {girone} & Differenziale Punti per Quarto")
    st.caption(
        "Indicatori calcolati sui risultati ufficiali e sui parziali quarto per quarto inseriti nei tabellini."
    )

    played_g = games_df[
        (games_df["Girone"] == girone)
        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
    ]
    total_games_g = len(played_g)

    if total_games_g == 0:
        st.info("Nessuna partita giocata ancora registrata in questo girone.")
        return

    margins = [abs(int(g.Punti_Casa) - int(g.Punti_Trasferta)) for g in played_g.itertuples(index=False)]
    totals = [int(g.Punti_Casa) + int(g.Punti_Trasferta) for g in played_g.itertuples(index=False)]
    avg_margin = sum(margins) / total_games_g
    close_games = sum(1 for m in margins if m <= 8)
    close_pct = (close_games / total_games_g) * 100.0
    avg_game_pts = sum(totals) / total_games_g

    best_off = max(rows, key=lambda r: (r["pf"] / r["p"]) if r["p"] > 0 else 0)
    best_def = min(rows, key=lambda r: (r["ps"] / r["p"]) if r["p"] > 0 else 9999)
    best_off_avg = best_off["pf"] / max(1, best_off["p"])
    best_def_avg = best_def["ps"] / max(1, best_def["p"])

    kpi_html = (
        f'<div class="lvl-kpi-grid">'
        f'<div class="lvl-kpi-card">'
        f'<div class="lvl-kpi-lbl">Equilibrio Girone</div>'
        f'<div class="lvl-kpi-val">{close_pct:.0f}% gare punto-a-punto</div>'
        f'<div class="lvl-kpi-sub">{close_games}/{total_games_g} gare con scarto ≤ 8 pt (media {avg_margin:.1f} pt)</div>'
        f'</div>'
        f'<div class="lvl-kpi-card blue">'
        f'<div class="lvl-kpi-lbl">Ritmo Offensivo Girone</div>'
        f'<div class="lvl-kpi-val">{avg_game_pts:.1f} pt / gara</div>'
        f'<div class="lvl-kpi-sub">Media complessiva punti segnati a partita</div>'
        f'</div>'
        f'<div class="lvl-kpi-card green">'
        f'<div class="lvl-kpi-lbl">Miglior Attacco</div>'
        f'<div class="lvl-kpi-val">{best_off_avg:.1f} pt/gara</div>'
        f'<div class="lvl-kpi-sub">{html_lib.escape(best_off["squadra"])}</div>'
        f'</div>'
        f'<div class="lvl-kpi-card purple">'
        f'<div class="lvl-kpi-lbl">Miglior Difesa</div>'
        f'<div class="lvl-kpi-val">{best_def_avg:.1f} pt/gara</div>'
        f'<div class="lvl-kpi-sub">{html_lib.escape(best_def["squadra"])}</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

    q_stats = _compute_quarter_differentials_by_team(girone, games_df)

    def _q_pill(val: float, has_data: bool) -> str:
        if not has_data:
            return '<span class="q-pill-zero">—</span>'
        if val > 0:
            return f'<span class="q-pill-pos">+{val:.1f}</span>'
        if val < 0:
            return f'<span class="q-pill-neg">{val:.1f}</span>'
        return '<span class="q-pill-zero">0.0</span>'

    table_rows = []
    for r in rows:
        sq = r["squadra"]
        qd = q_stats.get(sq, {"games_with_q": 0, "q_diff_avg": [0.0, 0.0, 0.0, 0.0]})
        has_q = qd["games_with_q"] > 0
        avgs = qd["q_diff_avg"]
        src = logo_html_map.get(f"raw_src::{sq}", "")
        logo_tag = f'<img src="{src}" alt="" />' if src else "<span>🏀</span>"

        if has_q:
            best_idx = max(range(4), key=lambda idx: avgs[idx])
            worst_idx = min(range(4), key=lambda idx: avgs[idx])
            best_lbl = f"Q{best_idx + 1} ({avgs[best_idx]:+.1f})"
            worst_lbl = f"Q{worst_idx + 1} ({avgs[worst_idx]:+.1f})"
        else:
            best_lbl = "—"
            worst_lbl = "—"

        table_rows.append(
            f'<tr>'
            f'<td class="team-cell">{logo_tag}<span>{html_lib.escape(sq)}</span></td>'
            f'<td>{qd["games_with_q"]}</td>'
            f'<td>{_q_pill(avgs[0], has_q)}</td>'
            f'<td>{_q_pill(avgs[1], has_q)}</td>'
            f'<td>{_q_pill(avgs[2], has_q)}</td>'
            f'<td>{_q_pill(avgs[3], has_q)}</td>'
            f'<td style="color:#4ade80;font-weight:900;">{best_lbl}</td>'
            f'<td style="color:#f87171;font-weight:900;">{worst_lbl}</td>'
            f'</tr>'
        )

    q_html = (
        f'<div class="lvl-section-box" style="overflow-x:auto;">'
        f'<div class="lvl-sec-hdr">'
        f'<span class="lvl-sec-title">⏱️ Differenziale Punti Medio per Quarto (1° • 2° • 3° • 4° Quarto)</span>'
        f'<span class="lvl-sec-hint">Media scarto punti (fatti − subiti) nei singoli quarti delle gare con parziali registrati</span>'
        f'</div>'
        f'<table class="q-diff-table">'
        f'<thead><tr>'
        f'<th class="left">Squadra</th>'
        f'<th>Gare Q</th>'
        f'<th>1° Quarto</th>'
        f'<th>2° Quarto</th>'
        f'<th>3° Quarto</th>'
        f'<th>4° Quarto</th>'
        f'<th>Quarto Migliore</th>'
        f'<th>Quarto Critico</th>'
        f'</tr></thead>'
        f'<tbody>{"".join(table_rows)}</tbody>'
        f'</table>'
        f'</div>'
    )
    st.markdown(q_html, unsafe_allow_html=True)


# ==========================================
# DETTAGLIO PARTITA & PAGINA SQUADRA
# ==========================================


def _render_jersey_svg(primary: str, secondary: str, number: str) -> str:
    """Canotta basket SVG con colori sociali e numero al centro."""
    num_txt = html_lib.escape(str(number or "").strip())
    font_sz = "14" if len(num_txt) <= 2 else "12"
    return (
        f'<svg viewBox="0 0 64 68" width="44" height="46" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M18 6 L24 6 Q32 16 40 6 L46 6 L55 20 L50 24 L47 21 L47 60 Q47 63 44 63 '
        f'L20 63 Q17 63 17 60 L17 21 L14 24 L9 20 Z" '
        f'fill="{primary}" stroke="{secondary}" stroke-width="3.2" stroke-linejoin="round"/>'
        f'<path d="M24 6 Q32 16 40 6" fill="none" stroke="{secondary}" stroke-width="2.6"/>'
        f'<line x1="17" y1="56" x2="47" y2="56" stroke="{secondary}" stroke-width="2.4"/>'
        f'<text x="32" y="42" text-anchor="middle" fill="{secondary}" '
        f'font-family="Arial, sans-serif" font-weight="900" font-size="{font_sz}">{num_txt}</text>'
        f'</svg>'
    )


def _render_court_svg() -> str:
    """Campo da basket orizzontale SVG."""
    return (
        '<svg class="court-svg-bg" viewBox="0 0 560 300" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="6" y="6" width="548" height="288" rx="10" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2.5"/>'
        '<line x1="280" y1="6" x2="280" y2="294" stroke="rgba(255,255,255,0.45)" stroke-width="2.5"/>'
        '<circle cx="280" cy="150" r="36" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2.5"/>'
        '<circle cx="280" cy="150" r="4" fill="rgba(251,191,36,0.75)"/>'
        '<rect x="6" y="96" width="96" height="108" fill="rgba(255,255,255,0.05)" stroke="rgba(255,255,255,0.45)" stroke-width="2"/>'
        '<circle cx="102" cy="150" r="32" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2"/>'
        '<path d="M 6 32 L 54 32 A 128 128 0 0 1 54 268 L 6 268" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2.2"/>'
        '<circle cx="26" cy="150" r="6" fill="none" stroke="#fbbf24" stroke-width="2.2"/>'
        '<line x1="18" y1="138" x2="18" y2="162" stroke="#ffffff" stroke-width="2.5"/>'
        '<rect x="458" y="96" width="96" height="108" fill="rgba(255,255,255,0.05)" stroke="rgba(255,255,255,0.45)" stroke-width="2"/>'
        '<circle cx="458" cy="150" r="32" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2"/>'
        '<path d="M 554 32 L 506 32 A 128 128 0 0 0 506 268 L 554 268" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2.2"/>'
        '<circle cx="534" cy="150" r="6" fill="none" stroke="#fbbf24" stroke-width="2.2"/>'
        '<line x1="542" y1="138" x2="542" y2="162" stroke="#ffffff" stroke-width="2.5"/>'
        '</svg>'
    )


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
        "home_players": list(raw.get("home_players", [])),
        "away_players": list(raw.get("away_players", [])),
    }


def _pct_str(made: int, att: int) -> str:
    if att <= 0:
        return "0%"
    return f"{round((made / att) * 100)}%"


def _has_extended_stats(players: list[dict]) -> bool:
    for p in players:
        if any(
            int(p.get(k, 0)) != 0
            for k in ("2PT_T", "3PT_T", "TL_T", "RIM_O", "RIM_D", "ASS", "F_C", "EFF", "PM")
        ) or str(p.get("MIN", "0")) not in ("0", "", "00:00"):
            return True
    return False


def _render_lba_boxscore_html(
    team_name: str,
    coach_name: str,
    players: list[dict],
    logo_html_map: dict[str, str],
) -> str:
    logo_tag = logo_html_map.get(
        f"lba::{team_name}",
        '<div class="lba-team-logo" style="display:flex;align-items:center;justify-content:center;font-size:22px;">🏀</div>',
    )
    coach_line = (
        f'<div class="lba-team-coach">Coach: {html_lib.escape(coach_name)}</div>'
        if coach_name.strip()
        else '<div class="lba-team-coach">Tabellino Ufficiale</div>'
    )

    if not players:
        return (
            f'<div class="lba-box-card">'
            f'<div class="lba-team-banner">'
            f'<div class="lba-banner-left">{logo_tag}<div><div class="lba-team-title">{html_lib.escape(team_name)}</div>{coach_line}</div></div>'
            f'<span class="lba-tag-pill">Tabellino</span>'
            f'</div>'
            f'<div style="padding:18px;color:#475569;font-size:13px;font-weight:700;">'
            f'Nessun giocatore inserito nel tabellino di questa squadra.'
            f'</div></div>'
        )

    tot_pts = sum(int(p.get("PUN", 0)) for p in players)
    tot_fc = sum(int(p.get("F_C", 0)) for p in players)
    tot_fs = sum(int(p.get("F_S", 0)) for p in players)
    tot_2r = sum(int(p.get("2PT_R", 0)) for p in players)
    tot_2t = sum(int(p.get("2PT_T", 0)) for p in players)
    tot_sc = sum(int(p.get("SC", 0)) for p in players)
    tot_3r = sum(int(p.get("3PT_R", 0)) for p in players)
    tot_3t = sum(int(p.get("3PT_T", 0)) for p in players)
    tot_tlr = sum(int(p.get("TL_R", 0)) for p in players)
    tot_tlt = sum(int(p.get("TL_T", 0)) for p in players)
    tot_ro = sum(int(p.get("RIM_O", 0)) for p in players)
    tot_rd = sum(int(p.get("RIM_D", 0)) for p in players)
    tot_std = sum(int(p.get("ST_D", 0)) for p in players)
    tot_sts = sum(int(p.get("ST_S", 0)) for p in players)
    tot_pp = sum(int(p.get("PAL_P", 0)) for p in players)
    tot_pr = sum(int(p.get("PAL_R", 0)) for p in players)
    tot_ass = sum(int(p.get("ASS", 0)) for p in players)
    tot_eff = sum(int(p.get("EFF", 0)) for p in players)

    full_mode = _has_extended_stats(players)

    if not full_mode:
        rows_html = []
        for p in players:
            name = html_lib.escape(str(p.get("Giocatore", "")))
            raw_num = _extract_jersey_number(str(p.get("Giocatore", "")), p.get("NUM"))
            num_badge = f'<span class="num-badge">{_format_jersey_display(raw_num)}</span>' if raw_num != "" else ""
            pts = int(p.get("PUN", 0))
            t2r = int(p.get("2PT_R", 0))
            t3r = int(p.get("3PT_R", 0))
            tlr = int(p.get("TL_R", 0))
            fc = int(p.get("F_C", 0))
            rows_html.append(
                f'<tr>'
                f'<td class="player-name">{num_badge}{name}</td>'
                f'<td class="pts-val">{pts}</td>'
                f'<td>{t2r if t2r > 0 else "—"}</td>'
                f'<td>{t3r if t3r > 0 else "—"}</td>'
                f'<td>{tlr if tlr > 0 else "—"}</td>'
                f'<td>{fc if fc > 0 else "—"}</td>'
                f'</tr>'
            )

        return (
            f'<div class="lba-box-card">'
            f'<div class="lba-team-banner">'
            f'<div class="lba-banner-left">{logo_tag}<div><div class="lba-team-title">{html_lib.escape(team_name)}</div>{coach_line}</div></div>'
            f'<span class="lba-tag-pill">Tabellino Punti</span>'
            f'</div>'
            f'<div class="lba-table-wrap">'
            f'<table class="lba-box compact-stats">'
            f'<thead>'
            f'<tr>'
            f'<th class="sub-hdr left-col">GIOCATORE</th>'
            f'<th class="sub-hdr pts-col">PUN</th>'
            f'<th class="sub-hdr">2PT R</th>'
            f'<th class="sub-hdr">3PT R</th>'
            f'<th class="sub-hdr">TL R</th>'
            f'<th class="sub-hdr">FALLI</th>'
            f'</tr>'
            f'</thead>'
            f'<tbody>'
            f'{"".join(rows_html)}'
            f'<tr class="total-row">'
            f'<td class="player-name">TOTALE SQUADRA</td>'
            f'<td class="pts-val">{tot_pts}</td>'
            f'<td>{tot_2r if tot_2r > 0 else "—"}</td>'
            f'<td>{tot_3r if tot_3r > 0 else "—"}</td>'
            f'<td>{tot_tlr if tot_tlr > 0 else "—"}</td>'
            f'<td>{tot_fc if tot_fc > 0 else "—"}</td>'
            f'</tr>'
            f'</tbody></table></div></div>'
        )

    rows_html = []
    for p in players:
        name = html_lib.escape(str(p.get("Giocatore", "")))
        raw_num = _extract_jersey_number(str(p.get("Giocatore", "")), p.get("NUM"))
        num_badge = f'<span class="num-badge">{_format_jersey_display(raw_num)}</span>' if raw_num != "" else ""
        pts = int(p.get("PUN", 0))
        mins = html_lib.escape(str(p.get("MIN", "0")))
        sf = "✓" if p.get("SF") else ""
        fc = int(p.get("F_C", 0))
        fs = int(p.get("F_S", 0))
        t2r, t2t, sc = int(p.get("2PT_R", 0)), int(p.get("2PT_T", 0)), int(p.get("SC", 0))
        t3r, t3t = int(p.get("3PT_R", 0)), int(p.get("3PT_T", 0))
        tlr, tlt = int(p.get("TL_R", 0)), int(p.get("TL_T", 0))
        ro, rd = int(p.get("RIM_O", 0)), int(p.get("RIM_D", 0))
        std, sts = int(p.get("ST_D", 0)), int(p.get("ST_S", 0))
        pp, pr = int(p.get("PAL_P", 0)), int(p.get("PAL_R", 0))
        ass = int(p.get("ASS", 0))
        eff = int(p.get("EFF", 0))
        pm = int(p.get("PM", 0))
        pm_cls = "pm-pos" if pm > 0 else ("pm-neg" if pm < 0 else "")
        pm_txt = _format_plus_minus(pm)

        rows_html.append(
            f'<tr>'
            f'<td class="player-name">{num_badge}{name}</td>'
            f'<td class="pts-val">{pts}</td>'
            f'<td>{mins}</td>'
            f'<td class="sf-check">{sf}</td>'
            f'<td>{fc}</td><td>{fs}</td>'
            f'<td>{t2r}</td><td>{t2t}</td><td class="pct-val">{_pct_str(t2r, t2t)}</td><td>{sc}</td>'
            f'<td>{t3r}</td><td>{t3t}</td><td class="pct-val">{_pct_str(t3r, t3t)}</td>'
            f'<td>{tlr}</td><td>{tlt}</td><td class="pct-val">{_pct_str(tlr, tlt)}</td>'
            f'<td>{ro}</td><td>{rd}</td><td><b>{ro + rd}</b></td>'
            f'<td>{std}</td><td>{sts}</td>'
            f'<td>{pp}</td><td>{pr}</td>'
            f'<td>{ass}</td>'
            f'<td><b>{eff}</b></td>'
            f'<td class="{pm_cls}">{pm_txt}</td>'
            f'</tr>'
        )

    return (
        f'<div class="lba-box-card">'
        f'<div class="lba-team-banner">'
        f'<div class="lba-banner-left">{logo_tag}<div><div class="lba-team-title">{html_lib.escape(team_name)}</div>{coach_line}</div></div>'
        f'<span class="lba-tag-pill">Box Score Completo</span>'
        f'</div>'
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
        f'<th class="sub-hdr">O</th><th class="sub-hdr">D</th><th class="sub-hdr">T</th>'
        f'<th class="sub-hdr">D</th><th class="sub-hdr">S</th>'
        f'<th class="sub-hdr">P</th><th class="sub-hdr">R</th>'
        f'<th class="sub-hdr">ASS</th>'
        f'<th class="sub-hdr">EFF</th>'
        f'<th class="sub-hdr">+/-</th>'
        f'</tr>'
        f'</thead>'
        f'<tbody>'
        f'{"".join(rows_html)}'
        f'<tr class="total-row">'
        f'<td class="player-name">TOTALE</td>'
        f'<td class="pts-val">{tot_pts}</td>'
        f'<td>—</td><td>—</td>'
        f'<td>{tot_fc}</td><td>{tot_fs}</td>'
        f'<td>{tot_2r}</td><td>{tot_2t}</td><td class="pct-val">{_pct_str(tot_2r, tot_2t)}</td><td>{tot_sc}</td>'
        f'<td>{tot_3r}</td><td>{tot_3t}</td><td class="pct-val">{_pct_str(tot_3r, tot_3t)}</td>'
        f'<td>{tot_tlr}</td><td>{tot_tlt}</td><td class="pct-val">{_pct_str(tot_tlr, tot_tlt)}</td>'
        f'<td>{tot_ro}</td><td>{tot_rd}</td><td>{tot_ro + tot_rd}</td>'
        f'<td>{tot_std}</td><td>{tot_sts}</td>'
        f'<td>{tot_pp}</td><td>{tot_pr}</td>'
        f'<td>{tot_ass}</td>'
        f'<td>{tot_eff}</td>'
        f'<td>—</td>'
        f'</tr>'
        f'</tbody></table></div></div>'
    )


def _render_formation_block(
    home_team: str,
    away_team: str,
    home_players: list[dict],
    away_players: list[dict],
    logo_html_map: dict[str, str],
) -> str:
    """Campo compatto con quintetti titolari + panchine laterali."""
    home_pal = _get_team_palette(home_team)
    away_pal = _get_team_palette(away_team)

    def _split_roster(players: list[dict]) -> tuple[list[dict], list[dict]]:
        starters = [p for p in players if p.get("SF")]
        bench = [p for p in players if not p.get("SF")]
        if not starters and players:
            starters = players[:5]
            bench = players[5:]
        return starters[:5], bench

    h_starters, h_bench = _split_roster(home_players)
    a_starters, a_bench = _split_roster(away_players)

    def _side_roster_html(team_name: str, starters: list[dict], bench: list[dict], palette: dict[str, str]) -> str:
        src = logo_html_map.get(f"raw_src::{team_name}", "")
        logo_img = f'<img src="{src}" alt="{team_name}" />' if src else "<span>🏀</span>"

        st_lines = []
        for idx, p in enumerate(starters, start=1):
            num = _extract_jersey_number(str(p.get("Giocatore", "")), p.get("NUM")) or str(idx)
            nm = html_lib.escape(str(p.get("Giocatore", "")))
            st_lines.append(
                f'<div class="roster-player-line starter" style="border-left-color:{palette["visible_main"]};">'
                f'<span class="roster-num-pill">#{num}</span>'
                f'<span>{nm}</span>'
                f'</div>'
            )
        if not st_lines:
            st_lines.append('<div style="color:#94a3b8;font-size:11.5px;">Quintetto non inserito</div>')

        bn_lines = []
        for idx, p in enumerate(bench, start=len(starters) + 1):
            num = _extract_jersey_number(str(p.get("Giocatore", "")), p.get("NUM")) or str(idx)
            nm = html_lib.escape(str(p.get("Giocatore", "")))
            bn_lines.append(
                f'<div class="roster-player-line">'
                f'<span class="roster-num-pill">#{num}</span>'
                f'<span>{nm}</span>'
                f'</div>'
            )

        bench_block = ""
        if bn_lines:
            bench_block = (
                '<hr class="roster-divider" />'
                '<div class="roster-group-lbl" style="color:#93c5fd;">Panchina</div>'
                + "".join(bn_lines)
            )

        return (
            f'<div class="roster-side-card" style="border-top: 3px solid {palette["visible_main"]};">'
            f'<div class="roster-side-head">{logo_img}<span>{html_lib.escape(team_name)}</span></div>'
            f'<div class="roster-group-lbl">Quintetto Titolare</div>'
            f'{"".join(st_lines)}'
            f'{bench_block}'
            f'</div>'
        )

    def _half_court(starters: list[dict], primary: str, secondary: str) -> str:
        if not starters:
            return '<div style="display:flex;align-items:center;justify-content:center;color:#94a3b8;font-size:11.5px;font-weight:700;">Quintetto non inserito</div>'

        def _card(idx: int, p: dict) -> str:
            raw_num = _extract_jersey_number(str(p.get("Giocatore", "")), p.get("NUM"))
            num = raw_num if raw_num != "" else str(idx)
            short_nm = html_lib.escape(str(p.get("Giocatore", "")).split()[0])
            svg = _render_jersey_svg(primary, secondary, num)
            return f'<div class="jersey-card"><div class="jersey-svg-wrap">{svg}</div><div class="jersey-name">{short_nm}</div></div>'

        cards = [_card(i + 1, p) for i, p in enumerate(starters)]
        top = "".join(cards[:2])
        mid = cards[2] if len(cards) >= 3 else ""
        bot = "".join(cards[3:5])
        return (
            f'<div class="half-court-col">'
            f'<div class="half-row-top">{top}</div>'
            f'<div class="half-row-mid">{mid}</div>'
            f'<div class="half-row-bot">{bot}</div>'
            f'</div>'
        )

    left_card = _side_roster_html(home_team, h_starters, h_bench, home_pal)
    right_card = _side_roster_html(away_team, a_starters, a_bench, away_pal)
    home_half = _half_court(h_starters, home_pal["primary"], home_pal["secondary"])
    away_half = _half_court(a_starters, away_pal["primary"], away_pal["secondary"])

    return (
        f'<div class="formation-3col">'
        f'{left_card}'
        f'<div class="court-compact-wrap">'
        f'<div class="court-stage">'
        f'{_render_court_svg()}'
        f'<div class="court-players-layer">{home_half}{away_half}</div>'
        f'</div>'
        f'</div>'
        f'{right_card}'
        f'</div>'
    )


def _render_game_history_block(
    home_team: str,
    away_team: str,
    games_df: pd.DataFrame,
    logo_html_map: dict[str, str],
) -> str:
    """Storico stagionale fianco a fianco delle due squadre."""

    def _team_col(team_name: str) -> str:
        t_games = games_df[
            ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
            & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
        ].sort_values(by=["Giornata", "ID_Partita"], ascending=[False, False])

        src = logo_html_map.get(f"raw_src::{team_name}", "")
        logo_img = f'<img src="{src}" alt="{team_name}" />' if src else "<span>🏀</span>"

        if t_games.empty:
            items_html = '<div style="color:#94a3b8;font-size:12px;">Nessuna gara giocata finora.</div>'
        else:
            items = []
            for g in t_games.itertuples(index=False):
                is_home = g.Casa == team_name
                opp = g.Trasferta if is_home else g.Casa
                my_pts = int(g.Punti_Casa if is_home else g.Punti_Trasferta)
                opp_pts = int(g.Punti_Trasferta if is_home else g.Punti_Casa)
                won = my_pts > opp_pts
                badge = '<span class="hist-badge-w">VINTA</span>' if won else '<span class="hist-badge-l">PERSA</span>'
                where = "Casa" if is_home else "Trasf."
                gid = quote(str(g.ID_Partita), safe="")
                items.append(
                    f'<a href="?match={gid}" target="_self" style="text-decoration:none;color:inherit;">'
                    f'<div class="hist-item">'
                    f'{badge}'
                    f'<div><div style="font-weight:800;color:#f8fafc;">{html_lib.escape(opp)}</div>'
                    f'<div style="font-size:10.5px;color:#94a3b8;">G{int(g.Giornata)} &bull; {where}</div></div>'
                    f'<div class="hist-score">{my_pts} - {opp_pts}</div>'
                    f'</div></a>'
                )
            items_html = "".join(items)

        return (
            f'<div class="hist-col">'
            f'<div class="hist-col-head">{logo_img}<span>{html_lib.escape(team_name)}</span></div>'
            f'{items_html}'
            f'</div>'
        )

    return f'<div class="hist-grid">{_team_col(home_team)}{_team_col(away_team)}</div>'


def _players_list_to_df(players: list[dict]) -> pd.DataFrame:
    cols = [
        "Giocatore", "NUM", "PUN", "MIN", "SF", "F_C", "F_S",
        "2PT_R", "2PT_T", "SC", "3PT_R", "3PT_T", "TL_R", "TL_T",
        "RIM_O", "RIM_D", "ST_D", "ST_S", "PAL_P", "PAL_R", "ASS", "EFF", "PM",
    ]
    if not players:
        return pd.DataFrame(
            [{
                "Giocatore": "Giocatore 1", "NUM": "", "PUN": 0, "MIN": "0", "SF": False,
                "F_C": 0, "F_S": 0, "2PT_R": 0, "2PT_T": 0, "SC": 0,
                "3PT_R": 0, "3PT_T": 0, "TL_R": 0, "TL_T": 0,
                "RIM_O": 0, "RIM_D": 0, "ST_D": 0, "ST_S": 0,
                "PAL_P": 0, "PAL_R": 0, "ASS": 0, "EFF": 0, "PM": 0,
            }]
        )
    df = pd.DataFrame(players)
    for c in cols:
        if c not in df.columns:
            df[c] = "" if c == "NUM" else (False if c == "SF" else ("0" if c in ("Giocatore", "MIN") else 0))
    df["NUM"] = [
        _extract_jersey_number(str(g), n)
        for g, n in zip(df["Giocatore"].tolist(), df["NUM"].tolist())
    ]
    return df[cols]


def _df_to_players_list(df: pd.DataFrame) -> list[dict]:
    out = []
    for row in df.to_dict(orient="records"):
        name = str(row.get("Giocatore", "")).strip()
        if not name:
            continue
        out.append(
            _p_row(
                giocatore=name,
                numero=row.get("NUM"),
                pts=int(pd.to_numeric(row.get("PUN", 0), errors="coerce") or 0),
                minuti=str(row.get("MIN", "0") or "0"),
                sf=bool(row.get("SF", False)),
                falli_c=int(pd.to_numeric(row.get("F_C", 0), errors="coerce") or 0),
                falli_s=int(pd.to_numeric(row.get("F_S", 0), errors="coerce") or 0),
                t2_r=int(pd.to_numeric(row.get("2PT_R", 0), errors="coerce") or 0),
                t2_t=int(pd.to_numeric(row.get("2PT_T", 0), errors="coerce") or 0),
                sc=int(pd.to_numeric(row.get("SC", 0), errors="coerce") or 0),
                t3_r=int(pd.to_numeric(row.get("3PT_R", 0), errors="coerce") or 0),
                t3_t=int(pd.to_numeric(row.get("3PT_T", 0), errors="coerce") or 0),
                tl_r=int(pd.to_numeric(row.get("TL_R", 0), errors="coerce") or 0),
                tl_t=int(pd.to_numeric(row.get("TL_T", 0), errors="coerce") or 0),
                rim_o=int(pd.to_numeric(row.get("RIM_O", 0), errors="coerce") or 0),
                rim_d=int(pd.to_numeric(row.get("RIM_D", 0), errors="coerce") or 0),
                st_d=int(pd.to_numeric(row.get("ST_D", 0), errors="coerce") or 0),
                st_s=int(pd.to_numeric(row.get("ST_S", 0), errors="coerce") or 0),
                pal_p=int(pd.to_numeric(row.get("PAL_P", 0), errors="coerce") or 0),
                pal_r=int(pd.to_numeric(row.get("PAL_R", 0), errors="coerce") or 0),
                ass=int(pd.to_numeric(row.get("ASS", 0), errors="coerce") or 0),
                eff=int(pd.to_numeric(row.get("EFF", 0), errors="coerce") or 0),
                plus_minus=int(pd.to_numeric(row.get("PM", 0), errors="coerce") or 0),
            )
        )
    return out


def _render_match_detail_page(match_id: str, games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> bool:
    subset = games_df[games_df["ID_Partita"] == match_id]
    if subset.empty:
        return False

    st.markdown(MATCH_DETAIL_CSS, unsafe_allow_html=True)
    row = subset.iloc[0]
    stato = str(row["Stato"]).strip()
    is_played = stato.lower() == "giocata"
    detail = _get_match_detail(match_id)

    if st.button("← Torna alle Classifiche e Calendario", key="btn_back_match"):
        st.query_params.clear()
        st.rerun()

    home_logo = logo_html_map.get(f"hero::{row['Casa']}", '<div class="md-logo-box"><span style="font-size:32px;">🏀</span></div>')
    away_logo = logo_html_map.get(f"hero::{row['Trasferta']}", '<div class="md-logo-box"><span style="font-size:32px;">🏀</span></div>')
    score_str = f"{int(row['Punti_Casa'])} - {int(row['Punti_Trasferta'])}" if is_played else "VS"
    status_lbl = "FINALE" if is_played else "IN PROGRAMMA"

    hero_html = (
        f'<div class="md-hero">'
        f'<div class="md-grid">'
        f'<div class="md-team-block">{home_logo}<div class="md-team-name">{row["Casa"]}</div></div>'
        f'<div class="md-center">'
        f'<div class="md-date">{row["Girone"]} &bull; {int(row["Giornata"])}ª Giornata &bull; {row["Data"]}</div>'
        f'<div class="md-score">{score_str}</div>'
        f'<div class="md-status">{status_lbl}</div>'
        f'</div>'
        f'<div class="md-team-block">{away_logo}<div class="md-team-name">{row["Trasferta"]}</div></div>'
        f'</div></div>'
    )
    st.markdown(hero_html, unsafe_allow_html=True)

    # 1. TABELLONE RISULTATO & PARZIALI PER QUARTO
    qh = detail["quarters_home"]
    qa = detail["quarters_away"]
    ot_h = int(detail["ot_home"])
    ot_a = int(detail["ot_away"])
    has_ot = (ot_h > 0) or (ot_a > 0)
    tot_h = int(row["Punti_Casa"]) if is_played else sum(qh) + ot_h
    tot_a = int(row["Punti_Trasferta"]) if is_played else sum(qa) + ot_a

    def _q_cell(v: int) -> str:
        return str(v) if (v > 0 or is_played) else "—"

    ot_th = "<th>OT</th>" if has_ot else ""
    ot_td_h = f"<td>{ot_h}</td>" if has_ot else ""
    ot_td_a = f"<td>{ot_a}</td>" if has_ot else ""

    res_html = (
        f'<div class="md-sec-card">'
        f'<div class="md-sec-title"><span>RISULTATO</span><span style="color:#94a3b8;font-size:11px;">Parziali per quarto</span></div>'
        f'<table class="md-res-table">'
        f'<thead><tr><th class="team-col">Squadra</th><th>1° Q</th><th>2° Q</th><th>3° Q</th><th>4° Q</th>{ot_th}<th>TOT</th></tr></thead>'
        f'<tbody>'
        f'<tr><td class="team-col">{html_lib.escape(str(row["Casa"]))}</td><td>{_q_cell(qh[0])}</td><td>{_q_cell(qh[1])}</td><td>{_q_cell(qh[2])}</td><td>{_q_cell(qh[3])}</td>{ot_td_h}<td class="tot-col">{tot_h if is_played else "—"}</td></tr>'
        f'<tr><td class="team-col">{html_lib.escape(str(row["Trasferta"]))}</td><td>{_q_cell(qa[0])}</td><td>{_q_cell(qa[1])}</td><td>{_q_cell(qa[2])}</td><td>{_q_cell(qa[3])}</td>{ot_td_a}<td class="tot-col">{tot_a if is_played else "—"}</td></tr>'
        f'</tbody></table></div>'
    )
    st.markdown(res_html, unsafe_allow_html=True)

    # 2. SEZIONE TABELLINI / FORMAZIONE / STORICO PARTITE
    tab_box, tab_form, tab_hist = st.tabs(["📊 TABELLINI", "🏀 FORMAZIONE", "📅 STORICO PARTITE"])

    with tab_box:
        home_box_html = _render_lba_boxscore_html(
            str(row["Casa"]),
            detail["coach_home"],
            detail["home_players"],
            logo_html_map,
        )
        away_box_html = _render_lba_boxscore_html(
            str(row["Trasferta"]),
            detail["coach_away"],
            detail["away_players"],
            logo_html_map,
        )
        st.markdown(home_box_html, unsafe_allow_html=True)
        st.markdown(away_box_html, unsafe_allow_html=True)

    with tab_form:
        form_html = _render_formation_block(
            str(row["Casa"]),
            str(row["Trasferta"]),
            detail["home_players"],
            detail["away_players"],
            logo_html_map,
        )
        st.markdown(form_html, unsafe_allow_html=True)

    with tab_hist:
        hist_html = _render_game_history_block(
            str(row["Casa"]),
            str(row["Trasferta"]),
            games_df,
            logo_html_map,
        )
        st.markdown(hist_html, unsafe_allow_html=True)

    # 3. AREA STAFF PROTETTA DA PASSWORD PER PARZIALI E TABELLINI COMPLETI
    with st.expander("🔒 Area Staff — Modifica Risultato, Parziali e Tabellini Giocatori", expanded=False):
        if not st.session_state.get("staff_authenticated", False):
            pwd_in = st.text_input("Password Staff", type="password", key=f"pwd_match_{match_id}")
            if st.button("Sblocca Area Staff", key=f"unlock_{match_id}"):
                if pwd_in == STAFF_PASSWORD:
                    st.session_state["staff_authenticated"] = True
                    st.rerun()
                else:
                    st.error("Password errata.")
        else:
            st.success("Modalità Staff attiva: ogni salvataggio aggiorna in modo permanente GitHub e il sito.")
            c_top1, c_top2, c_top3, c_top4 = st.columns([2, 1.3, 1, 1])
            with c_top1:
                new_data = st.text_input("Data e Ora", value=str(row["Data"]), key=f"dt_{match_id}")
            with c_top2:
                new_stato = st.selectbox(
                    "Stato",
                    ["Da giocare", "Giocata"],
                    index=1 if is_played else 0,
                    key=f"st_{match_id}",
                )
            with c_top3:
                new_pc = st.number_input(
                    f"Totale {row['Casa']}",
                    min_value=0,
                    max_value=250,
                    value=int(row["Punti_Casa"]),
                    key=f"pc_{match_id}",
                )
            with c_top4:
                new_pt = st.number_input(
                    f"Totale {row['Trasferta']}",
                    min_value=0,
                    max_value=250,
                    value=int(row["Punti_Trasferta"]),
                    key=f"pt_{match_id}",
                )

            st.markdown("##### Parziali per Quarto & Allenatori")
            cq1, cq2, cq3, cq4, cq5, cq6 = st.columns([1.8, 1, 1, 1, 1, 1])
            with cq1:
                coach_h = st.text_input(f"Coach {row['Casa']}", value=detail["coach_home"], key=f"ch_{match_id}")
            with cq2:
                qh1 = st.number_input("1°Q Casa", min_value=0, max_value=99, value=int(qh[0]), key=f"qh1_{match_id}")
            with cq3:
                qh2 = st.number_input("2°Q Casa", min_value=0, max_value=99, value=int(qh[1]), key=f"qh2_{match_id}")
            with cq4:
                qh3 = st.number_input("3°Q Casa", min_value=0, max_value=99, value=int(qh[2]), key=f"qh3_{match_id}")
            with cq5:
                qh4 = st.number_input("4°Q Casa", min_value=0, max_value=99, value=int(qh[3]), key=f"qh4_{match_id}")
            with cq6:
                ot_h_in = st.number_input("OT Casa", min_value=0, max_value=99, value=ot_h, key=f"oth_{match_id}")

            ca1, ca2, ca3, ca4, ca5, ca6 = st.columns([1.8, 1, 1, 1, 1, 1])
            with ca1:
                coach_a = st.text_input(f"Coach {row['Trasferta']}", value=detail["coach_away"], key=f"ca_{match_id}")
            with ca2:
                qa1 = st.number_input("1°Q Trasf", min_value=0, max_value=99, value=int(qa[0]), key=f"qa1_{match_id}")
            with ca3:
                qa2 = st.number_input("2°Q Trasf", min_value=0, max_value=99, value=int(qa[1]), key=f"qa2_{match_id}")
            with ca4:
                qa3 = st.number_input("3°Q Trasf", min_value=0, max_value=99, value=int(qa[2]), key=f"qa3_{match_id}")
            with ca5:
                qa4 = st.number_input("4°Q Trasf", min_value=0, max_value=99, value=int(qa[3]), key=f"qa4_{match_id}")
            with ca6:
                ot_a_in = st.number_input("OT Trasf", min_value=0, max_value=99, value=ot_a, key=f"ota_{match_id}")

            col_cfg = {
                "Giocatore": st.column_config.TextColumn("Giocatore", width="medium"),
                "NUM": st.column_config.TextColumn("NUM", width="small", help="Numero di maglia (00, 0 - 99; lascia vuoto se non noto)"),
                "PUN": st.column_config.NumberColumn("PUN", min_value=0, max_value=120, step=1),
                "MIN": st.column_config.TextColumn("MIN", width="small"),
                "SF": st.column_config.CheckboxColumn("SF (Quintetto)"),
                "F_C": st.column_config.NumberColumn("F.Com", min_value=0, max_value=5, step=1),
                "F_S": st.column_config.NumberColumn("F.Sub", min_value=0, max_value=20, step=1),
                "2PT_R": st.column_config.NumberColumn("2PT R", min_value=0, max_value=50, step=1),
                "2PT_T": st.column_config.NumberColumn("2PT T", min_value=0, max_value=50, step=1),
                "SC": st.column_config.NumberColumn("SC", min_value=0, max_value=20, step=1),
                "3PT_R": st.column_config.NumberColumn("3PT R", min_value=0, max_value=30, step=1),
                "3PT_T": st.column_config.NumberColumn("3PT T", min_value=0, max_value=30, step=1),
                "TL_R": st.column_config.NumberColumn("TL R", min_value=0, max_value=40, step=1),
                "TL_T": st.column_config.NumberColumn("TL T", min_value=0, max_value=40, step=1),
                "RIM_O": st.column_config.NumberColumn("Rim O", min_value=0, max_value=30, step=1),
                "RIM_D": st.column_config.NumberColumn("Rim D", min_value=0, max_value=30, step=1),
                "ST_D": st.column_config.NumberColumn("St D", min_value=0, max_value=15, step=1),
                "ST_S": st.column_config.NumberColumn("St S", min_value=0, max_value=15, step=1),
                "PAL_P": st.column_config.NumberColumn("Pal P", min_value=0, max_value=25, step=1),
                "PAL_R": st.column_config.NumberColumn("Pal R", min_value=0, max_value=25, step=1),
                "ASS": st.column_config.NumberColumn("ASS", min_value=0, max_value=30, step=1),
                "EFF": st.column_config.NumberColumn("EFF", min_value=-50, max_value=100, step=1),
                "PM": st.column_config.NumberColumn("+/-", min_value=-80, max_value=80, step=1),
            }

            st.markdown(f"##### Tabellino Giocatori — {row['Casa']}")
            edited_home_df = st.data_editor(
                _players_list_to_df(detail["home_players"]),
                column_config=col_cfg,
                num_rows="dynamic",
                use_container_width=True,
                key=f"ed_home_{match_id}",
            )

            st.markdown(f"##### Tabellino Giocatori — {row['Trasferta']}")
            edited_away_df = st.data_editor(
                _players_list_to_df(detail["away_players"]),
                column_config=col_cfg,
                num_rows="dynamic",
                use_container_width=True,
                key=f"ed_away_{match_id}",
            )

            if st.button("💾 Salva Risultato, Parziali e Tabellini su GitHub", type="primary", key=f"save_all_{match_id}"):
                home_list = _df_to_players_list(edited_home_df)
                away_list = _df_to_players_list(edited_away_df)

                final_pc = int(new_pc)
                final_pt = int(new_pt)
                if final_pc == 0 and sum(p["PUN"] for p in home_list) > 0:
                    final_pc = sum(p["PUN"] for p in home_list)
                if final_pt == 0 and sum(p["PUN"] for p in away_list) > 0:
                    final_pt = sum(p["PUN"] for p in away_list)

                ok1, msg1, new_ov = save_game_override_persistent(
                    match_id,
                    {
                        "Data": new_data.strip(),
                        "Stato": new_stato,
                        "Punti_Casa": final_pc,
                        "Punti_Trasferta": final_pt,
                    },
                )
                detail_payload = {
                    "coach_home": coach_h.strip(),
                    "coach_away": coach_a.strip(),
                    "quarters_home": [int(qh1), int(qh2), int(qh3), int(qh4)],
                    "quarters_away": [int(qa1), int(qa2), int(qa3), int(qa4)],
                    "ot_home": int(ot_h_in),
                    "ot_away": int(ot_a_in),
                    "home_players": home_list,
                    "away_players": away_list,
                }
                ok2, msg2, new_store = save_match_detail_persistent(match_id, detail_payload)
                st.session_state["game_overrides"] = new_ov
                st.session_state["match_details_store"] = new_store
                if ok1 and ok2:
                    st.success("Risultato, parziali e tabellini salvati su GitHub!")
                else:
                    st.warning(f"{msg1} | {msg2}")
                st.rerun()

    return True


def _normalize_player_name_key(raw_name: str) -> str:
    clean = re.sub(r"\s*\(n\.?\s*e\.?\)\s*$", "", str(raw_name or "").strip(), flags=re.IGNORECASE)
    clean = re.sub(r"^\s*#?(00|\d{1,2})\b\s*", "", clean)
    return re.sub(r"\s+", " ", clean).strip().lower()


def _parse_minutes_to_seconds(min_val: object) -> int:
    s = str(min_val or "").strip()
    if not s or s in ("0", "00:00", "—", "-"):
        return 0
    if ":" in s:
        parts = s.split(":")
        try:
            return int(parts[0]) * 60 + int(parts[1])
        except Exception:
            return 0
    try:
        return int(round(float(s.replace(",", ".")) * 60))
    except Exception:
        return 0


def _format_seconds_to_mmss(total_sec: int) -> str:
    if total_sec <= 0:
        return "0:00"
    mins = total_sec // 60
    secs = total_sec % 60
    return f"{mins}:{secs:02d}"


def _build_team_players_season_stats(team_name: str, games_df: pd.DataFrame) -> list[dict]:
    """Aggrega presenze, punti, medie e tiri di ogni giocatore dai tabellini delle gare giocate."""
    team_games = games_df[
        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
    ].sort_values(by=["Giornata", "ID_Partita"])

    agg: dict[str, dict] = {}
    for g in team_games.itertuples(index=False):
        gid = str(g.ID_Partita)
        is_home = str(g.Casa) == team_name
        opp = str(g.Trasferta if is_home else g.Casa)
        my_pts = int(g.Punti_Casa if is_home else g.Punti_Trasferta)
        opp_pts = int(g.Punti_Trasferta if is_home else g.Punti_Casa)
        detail = _get_match_detail(gid)
        players_list = detail["home_players"] if is_home else detail["away_players"]

        for p in players_list:
            raw_name = str(p.get("Giocatore", "")).strip()
            if not raw_name:
                continue
            key = _normalize_player_name_key(raw_name)
            if not key:
                continue

            display_clean = re.sub(r"\s*\(n\.?\s*e\.?\)\s*$", "", raw_name, flags=re.IGNORECASE).strip()
            display_clean = re.sub(r"^\s*#?(00|\d{1,2})\b\s*", "", display_clean).strip() or raw_name
            jersey = _extract_jersey_number(raw_name, p.get("NUM"))
            is_ne = bool(re.search(r"\(n\.?\s*e\.?\)", raw_name, flags=re.IGNORECASE))

            if key not in agg:
                agg[key] = {
                    "key": key,
                    "name": display_clean,
                    "num": jersey,
                    "gp": 0,
                    "starts": 0,
                    "pts": 0,
                    "high": 0,
                    "sec": 0,
                    "t2_r": 0,
                    "t2_t": 0,
                    "t3_r": 0,
                    "t3_t": 0,
                    "tl_r": 0,
                    "tl_t": 0,
                    "rim_o": 0,
                    "rim_d": 0,
                    "ass": 0,
                    "f_c": 0,
                    "f_s": 0,
                    "pal_p": 0,
                    "pal_r": 0,
                    "eff": 0,
                    "pm": 0,
                    "games": [],
                }

            rec = agg[key]
            if not rec["num"] and jersey:
                rec["num"] = jersey

            pts = int(p.get("PUN", 0))
            min_str = str(p.get("MIN", "0")).strip()
            sec = _parse_minutes_to_seconds(min_str)
            sf = bool(p.get("SF", False))
            t2r, t2t = int(p.get("2PT_R", 0)), int(p.get("2PT_T", 0))
            t3r, t3t = int(p.get("3PT_R", 0)), int(p.get("3PT_T", 0))
            tlr, tlt = int(p.get("TL_R", 0)), int(p.get("TL_T", 0))
            ro, rd = int(p.get("RIM_O", 0)), int(p.get("RIM_D", 0))
            ass = int(p.get("ASS", 0))
            fc, fs = int(p.get("F_C", 0)), int(p.get("F_S", 0))
            pp, pr = int(p.get("PAL_P", 0)), int(p.get("PAL_R", 0))
            eff = int(p.get("EFF", 0))
            pm = int(p.get("PM", 0))

            played_this = (not is_ne) and (
                pts > 0 or sec > 0 or sf or t2r > 0 or t3r > 0 or tlr > 0 or fc > 0 or ro > 0 or rd > 0 or ass > 0
            )
            if played_this:
                rec["gp"] += 1
            if sf:
                rec["starts"] += 1
            rec["pts"] += pts
            if pts > rec["high"]:
                rec["high"] = pts
            rec["sec"] += sec
            rec["t2_r"] += t2r
            rec["t2_t"] += t2t
            rec["t3_r"] += t3r
            rec["t3_t"] += t3t
            rec["tl_r"] += tlr
            rec["tl_t"] += tlt
            rec["rim_o"] += ro
            rec["rim_d"] += rd
            rec["ass"] += ass
            rec["f_c"] += fc
            rec["f_s"] += fs
            rec["pal_p"] += pp
            rec["pal_r"] += pr
            rec["eff"] += eff
            rec["pm"] += pm

            rec["games"].append(
                {
                    "game_id": gid,
                    "giornata": int(g.Giornata),
                    "data": str(g.Data),
                    "casa": str(g.Casa),
                    "trasferta": str(g.Trasferta),
                    "punti_casa": int(g.Punti_Casa),
                    "punti_trasferta": int(g.Punti_Trasferta),
                    "opponent": opp,
                    "is_home": is_home,
                    "won": my_pts > opp_pts,
                    "pts": pts,
                    "min": min_str if min_str not in ("0", "") else "—",
                    "sf": sf,
                    "ne": is_ne,
                    "t2_r": t2r,
                    "t2_t": t2t,
                    "t3_r": t3r,
                    "t3_t": t3t,
                    "tl_r": tlr,
                    "tl_t": tlt,
                    "rim": ro + rd,
                    "ass": ass,
                    "f_c": fc,
                    "eff": eff,
                    "pm": pm,
                }
            )

    rows = list(agg.values())
    rows.sort(key=lambda r: (-r["pts"], _jersey_sort_key(r["num"]), r["name"]))
    return rows


@st.dialog("Scheda Giocatore — Statistiche Stagionali", width="large")
def _show_player_detail_modal(
    player_rec: dict,
    team_name: str,
    girone: str,
    logo_html_map: dict[str, str],
) -> None:
    st.markdown(TEAM_PAGE_CSS, unsafe_allow_html=True)
    src = logo_html_map.get(f"raw_src::{team_name}", "")
    logo_img = f'<img src="{src}" alt="" />' if src else "<span>🏀</span>"
    j_num = _format_jersey_display(player_rec.get("num"), "")
    num_span = f'<span class="pm-jersey-tag">{j_num}</span>' if j_num else ""

    gp = int(player_rec["gp"])
    pts = int(player_rec["pts"])
    ppg = (pts / gp) if gp > 0 else 0.0
    high = int(player_rec["high"])
    avg_sec = int(round(player_rec["sec"] / gp)) if gp > 0 else 0
    mpg_str = _format_seconds_to_mmss(avg_sec) if player_rec["sec"] > 0 else "—"

    st.markdown(
        f'<div class="pm-hero-card">'
        f'<div>'
        f'<div class="pm-name-title">{num_span}{html_lib.escape(player_rec["name"])}</div>'
        f'<div class="pm-team-sub">{logo_img}<span>{html_lib.escape(team_name)} &bull; {html_lib.escape(girone)}</span></div>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<div class="pm-kpi-grid">'
        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Presenze (5 Iniz.)</div><div class="pm-kpi-val">{gp} <span style="font-size:13px;color:#93c5fd;">({player_rec["starts"]})</span></div></div>'
        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Punti Totali</div><div class="pm-kpi-val gold">{pts}</div></div>'
        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Media Punti (PPG)</div><div class="pm-kpi-val">{ppg:.1f}</div></div>'
        f'<div class="pm-kpi-box"><div class="pm-kpi-lbl">Season High / Min</div><div class="pm-kpi-val">{high} <span style="font-size:13px;color:#94a3b8;">/ {mpg_str}</span></div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    extra_parts = [f"2PT: {player_rec['t2_r']}/{player_rec['t2_t']}"]
    extra_parts.append(f"3PT: {player_rec['t3_r']}/{player_rec['t3_t']}")
    extra_parts.append(f"TL: {player_rec['tl_r']}/{player_rec['tl_t']}")
    tot_rim = int(player_rec["rim_o"]) + int(player_rec["rim_d"])
    if tot_rim > 0:
        extra_parts.append(f"Rimbalzi: {tot_rim} ({player_rec['rim_o']} O / {player_rec['rim_d']} D)")
    if int(player_rec["ass"]) > 0:
        extra_parts.append(f"Assist: {player_rec['ass']}")
    extra_parts.append(f"Falli Commessi: {player_rec['f_c']}")
    if int(player_rec["eff"]) != 0:
        extra_parts.append(f"Valutazione Tot: {player_rec['eff']}")

    st.markdown(
        f'<div class="pm-extra-bar">{" &nbsp;&bull;&nbsp; ".join(extra_parts)}</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="pm-hist-section-title">📅 Storico Partite Giocate</div>', unsafe_allow_html=True)

    cards_html = []
    for gm in reversed(player_rec["games"]):
        home_src = logo_html_map.get(f"raw_src::{gm['casa']}", "")
        away_src = logo_html_map.get(f"raw_src::{gm['trasferta']}", "")
        home_img = f'<img class="cal-side-logo" src="{home_src}" alt="" />' if home_src else "🏀"
        away_img = f'<img class="cal-side-logo" src="{away_src}" alt="" />' if away_src else "🏀"

        pc, pt = int(gm["punti_casa"]), int(gm["punti_trasferta"])
        h_win = pc > pt
        a_win = pt > pc
        h_name_cls = "cal-side-name win" if h_win else "cal-side-name"
        a_name_cls = "cal-side-name win" if a_win else "cal-side-name"
        h_pts_cls = "cal-pts-win" if h_win else "cal-pts-lose"
        a_pts_cls = "cal-pts-win" if a_win else "cal-pts-lose"

        res_badge = (
            '<span style="color:#4ade80;font-weight:900;">VITTORIA</span>'
            if gm["won"]
            else '<span style="color:#f87171;font-weight:900;">SCONFITTA</span>'
        )
        chips = [f'<span class="pm-stat-chip pts">{gm["pts"]} PUNTI</span>']
        if gm["ne"]:
            chips.append('<span class="pm-stat-chip">N.E.</span>')
        else:
            if gm["min"] != "—":
                chips.append(f'<span class="pm-stat-chip">MIN {html_lib.escape(gm["min"])}</span>')
            if gm["sf"]:
                chips.append('<span class="pm-stat-chip">5 INIZ.</span>')
            if gm["t2_r"] > 0 or gm["t2_t"] > 0:
                chips.append(f'<span class="pm-stat-chip">2PT {gm["t2_r"]}/{gm["t2_t"]}</span>')
            if gm["t3_r"] > 0 or gm["t3_t"] > 0:
                chips.append(f'<span class="pm-stat-chip">3PT {gm["t3_r"]}/{gm["t3_t"]}</span>')
            if gm["tl_r"] > 0 or gm["tl_t"] > 0:
                chips.append(f'<span class="pm-stat-chip">TL {gm["tl_r"]}/{gm["tl_t"]}</span>')
            if gm["rim"] > 0:
                chips.append(f'<span class="pm-stat-chip">RIM {gm["rim"]}</span>')
            if gm["ass"] > 0:
                chips.append(f'<span class="pm-stat-chip">ASS {gm["ass"]}</span>')
            if gm["f_c"] > 0:
                chips.append(f'<span class="pm-stat-chip">FALLI {gm["f_c"]}</span>')

        gid_q = quote(str(gm["game_id"]), safe="")
        cards_html.append(
            f'<div class="pm-game-card">'
            f'<a class="cal-row-link" href="?match={gid_q}" target="_self">'
            f'<div class="pm-game-row">'
            f'<div class="cal-round-col">'
            f'<div class="cal-round-num">{gm["giornata"]}ª Giornata</div>'
            f'<div class="cal-round-date">{html_lib.escape(gm["data"])}</div>'
            f'</div>'
            f'<div class="cal-side-home"><span class="{h_name_cls}">{html_lib.escape(gm["casa"])}</span>{home_img}</div>'
            f'<div class="cal-score-box">'
            f'<div class="cal-score-line"><span class="{h_pts_cls}">{pc}</span> <span style="color:#64748b;">-</span> <span class="{a_pts_cls}">{pt}</span></div>'
            f'<div class="cal-state-sub">{res_badge}</div>'
            f'</div>'
            f'<div class="cal-side-away">{away_img}<span class="{a_name_cls}">{html_lib.escape(gm["trasferta"])}</span></div>'
            f'</div>'
            f'</a>'
            f'<div class="pm-game-footer">'
            f'<div class="pm-stat-pills">{"".join(chips)}</div>'
            f'<span style="color:#93c5fd;font-size:10.5px;font-weight:800;">Clicca sulla gara per il tabellino &rarr;</span>'
            f'</div>'
            f'</div>'
        )

    st.markdown("".join(cards_html), unsafe_allow_html=True)


def _render_team_detail_page(team_name: str, games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> bool:
    girone = _find_team_girone(team_name)
    if not girone:
        return False

    st.markdown(TEAM_PAGE_CSS, unsafe_allow_html=True)

    if st.button("← Torna alle Squadre / Classifiche", key="btn_back_team"):
        st.query_params.clear()
        st.rerun()

    standings = compute_girone_standings(girone, games_df)
    team_stat = next((r for r in standings if r["squadra"] == team_name), None)
    logo_hero = logo_html_map.get(f"hero::{team_name}", '<div class="md-logo-box"><span style="font-size:32px;">🏀</span></div>')

    pos_lbl = f"{team_stat['pos']}° posto" if team_stat else "—"
    pts_lbl = f"{team_stat['pts']} pt" if team_stat else "0 pt"

    st.markdown(
        f'<div class="team-hero">{logo_hero}'
        f'<div><div class="team-hero-title">{team_name}</div>'
        f'<div class="team-hero-sub">{girone} &bull; {pos_lbl} ({pts_lbl})</div></div></div>',
        unsafe_allow_html=True,
    )

    if team_stat:
        diff_s = f"+{team_stat['diff']}" if team_stat["diff"] > 0 else str(team_stat["diff"])
        st.markdown(
            f'<div class="kpi-grid">'
            f'<div class="kpi-card"><div class="kpi-label">Giocate</div><div class="kpi-val">{team_stat["p"]}</div></div>'
            f'<div class="kpi-card"><div class="kpi-label">Vinte / Perse</div><div class="kpi-val">{team_stat["w"]} - {team_stat["l"]}</div></div>'
            f'<div class="kpi-card"><div class="kpi-label">Punti Fatti</div><div class="kpi-val">{team_stat["pf"]}</div></div>'
            f'<div class="kpi-card"><div class="kpi-label">Punti Subiti</div><div class="kpi-val">{team_stat["ps"]}</div></div>'
            f'<div class="kpi-card"><div class="kpi-label">Differenza</div><div class="kpi-val">{diff_s}</div></div>'
            f'<div class="kpi-card"><div class="kpi-label">% Vittorie</div><div class="kpi-val">{team_stat["pct_w"]:.0f}%</div></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # 1. TABELLA STATISTICHE GIOCATORI DELLA SQUADRA (CON CLICK SU GIOCATORE)
    st.markdown("### 🏀 Roster & Statistiche Giocatori")
    st.caption("Clicca sul nome di un giocatore per aprire la scheda dettagliata con tutte le partite giocate.")
    players_season = _build_team_players_season_stats(team_name, games_df)

    if not players_season:
        st.info("Nessun tabellino individuale disponibile per questa squadra al momento.")
    else:
        t_rows_html = []
        team_q = quote(team_name, safe="")
        for p in players_season:
            gp = int(p["gp"])
            pts = int(p["pts"])
            ppg = f"{(pts / gp):.1f}" if gp > 0 else "0.0"
            num_txt = _format_jersey_display(p.get("num"))
            p_key_q = quote(p["key"], safe="")
            player_href = f"?team={team_q}&player={p_key_q}"

            t2_str = f"{p['t2_r']}/{p['t2_t']}" if (p["t2_r"] > 0 or p["t2_t"] > 0) else "—"
            t3_str = f"{p['t3_r']}/{p['t3_t']}" if (p["t3_r"] > 0 or p["t3_t"] > 0) else "—"
            tl_str = f"{p['tl_r']}/{p['tl_t']}" if (p["tl_r"] > 0 or p["tl_t"] > 0) else "—"
            tot_rim = int(p["rim_o"]) + int(p["rim_d"])

            t_rows_html.append(
                f'<tr>'
                f'<td class="num-col">{num_txt}</td>'
                f'<td class="name-col"><a class="tp-player-link" href="{player_href}" target="_self">{html_lib.escape(p["name"])}</a></td>'
                f'<td>{gp}</td>'
                f'<td>{p["starts"]}</td>'
                f'<td class="pts-col">{pts}</td>'
                f'<td class="pts-col">{ppg}</td>'
                f'<td>{p["high"]}</td>'
                f'<td>{t2_str}</td>'
                f'<td>{t3_str}</td>'
                f'<td>{tl_str}</td>'
                f'<td>{tot_rim if tot_rim > 0 else "—"}</td>'
                f'<td>{p["ass"] if p["ass"] > 0 else "—"}</td>'
                f'<td>{p["f_c"] if p["f_c"] > 0 else "—"}</td>'
                f'</tr>'
            )

        roster_table_html = (
            f'<div class="tp-stats-card">'
            f'<div class="tp-stats-head"><span>STATISTICHE INDIVIDUALI STAGIONALI</span><span>{len(players_season)} ATLETI</span></div>'
            f'<div class="tp-table-wrap">'
            f'<table class="tp-stats-table">'
            f'<thead><tr>'
            f'<th>NUM</th>'
            f'<th class="left-col">GIOCATORE</th>'
            f'<th>PG</th>'
            f'<th>5 INIZ</th>'
            f'<th class="hi-col">PTS</th>'
            f'<th class="hi-col">PPG</th>'
            f'<th>HIGH</th>'
            f'<th>2PT</th>'
            f'<th>3PT</th>'
            f'<th>TL</th>'
            f'<th>RIM</th>'
            f'<th>ASS</th>'
            f'<th>FALLI</th>'
            f'</tr></thead>'
            f'<tbody>{"".join(t_rows_html)}</tbody>'
            f'</table></div></div>'
        )
        st.markdown(roster_table_html, unsafe_allow_html=True)

        selected_player_key = str(st.query_params.get("player", "")).strip()
        if selected_player_key:
            matched_player = next((x for x in players_season if x["key"] == selected_player_key), None)
            if matched_player is not None:
                _show_player_detail_modal(matched_player, team_name, girone, logo_html_map)

    # 2. CALENDARIO E RISULTATI DELLA SQUADRA
    st.markdown("### 📅 Calendario e Risultati della Squadra")
    team_games = games_df[
        (games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name)
    ].sort_values(by=["Giornata", "ID_Partita"])

    _render_calendar_cards(team_games, logo_html_map)
    return True


def _render_calendar_cards(df_subset: pd.DataFrame, logo_html_map: dict[str, str]) -> None:
    if df_subset.empty:
        st.info("Nessuna partita trovata con i filtri selezionati.")
        return

    grouped = list(df_subset.groupby("Giornata", sort=True))
    for idx_g, (giornata, g_df) in enumerate(grouped):
        g_int = int(giornata)
        if idx_g == 0:
            phase = "GIRONE DI ANDATA" if g_int <= 11 else "GIRONE DI RITORNO"
            st.markdown(f'<div class="cal-phase-hdr">🏀 REGULAR SEASON &bull; {phase}</div>', unsafe_allow_html=True)
        elif g_int == 12:
            st.markdown('<div class="cal-phase-hdr">🔄 REGULAR SEASON &bull; GIRONE DI RITORNO</div>', unsafe_allow_html=True)

        board_parts = [
            '<div class="cal-board">',
            '<div class="cal-board-head">',
            '<div class="c-left">CAMPIONATO / DATA</div>',
            '<div class="c-right">SQUADRA CASA</div>',
            '<div class="c-center">RISULTATO</div>',
            '<div class="c-left">SQUADRA TRASFERTA</div>',
            '</div>',
        ]

        for row in g_df.itertuples(index=False):
            stato = str(row.Stato).strip()
            is_played = stato.lower() == "giocata"
            pc = int(row.Punti_Casa)
            pt = int(row.Punti_Trasferta)

            home_win = is_played and (pc > pt)
            away_win = is_played and (pt > pc)

            home_name_cls = "cal-side-name win" if home_win else "cal-side-name"
            away_name_cls = "cal-side-name win" if away_win else "cal-side-name"

            home_src = logo_html_map.get(f"raw_src::{row.Casa}", "")
            away_src = logo_html_map.get(f"raw_src::{row.Trasferta}", "")
            home_logo_tag = f'<img class="cal-side-logo" src="{home_src}" alt="" loading="lazy" />' if home_src else "🏀"
            away_logo_tag = f'<img class="cal-side-logo" src="{away_src}" alt="" loading="lazy" />' if away_src else "🏀"

            if is_played:
                h_pts_cls = "cal-pts-win" if home_win else "cal-pts-lose"
                a_pts_cls = "cal-pts-win" if away_win else "cal-pts-lose"
                score_html = f'<span class="{h_pts_cls}">{pc}</span> <span style="color:#64748b;">-</span> <span class="{a_pts_cls}">{pt}</span>'
                sub_html = '<div class="cal-state-sub done">FINALE</div>'
            else:
                score_html = '<span class="cal-pts-vs">VS</span>'
                sub_html = '<div class="cal-state-sub todo">DA GIOCARE</div>'

            gid = quote(str(row.ID_Partita), safe="")
            board_parts.append(
                f'<a class="cal-row-link" href="?match={gid}" target="_self">'
                f'<div class="cal-row-card">'
                f'<div class="cal-round-col">'
                f'<div class="cal-round-league">DR2 Puglia &bull; {row.Girone}</div>'
                f'<div class="cal-round-num">{int(row.Giornata)}ª Giornata</div>'
                f'<div class="cal-round-date">{row.Data}</div>'
                f'</div>'
                f'<div class="cal-side-home">'
                f'<span class="{home_name_cls}">{row.Casa}</span>'
                f'{home_logo_tag}'
                f'</div>'
                f'<div class="cal-score-box">'
                f'<div class="cal-score-line">{score_html}</div>'
                f'{sub_html}'
                f'</div>'
                f'<div class="cal-side-away">'
                f'{away_logo_tag}'
                f'<span class="{away_name_cls}">{row.Trasferta}</span>'
                f'</div>'
                f'</div>'
                f'</a>'
            )

        board_parts.append("</div>")
        st.markdown("".join(board_parts), unsafe_allow_html=True)


def _render_teams_showcase(
    all_standings: dict[str, list[dict]],
    logo_html_map: dict[str, str],
) -> None:
    """Sezione Squadre: Griglia 4 - 4 - 3 con riquadri quadrati ed emblema grande."""
    st.markdown(TEAMS_GRID_CSS, unsafe_allow_html=True)
    st.markdown("### 🏀 Tutte le Squadre DR2 Puglia")
    st.caption(
        "Seleziona un girone e clicca su una squadra per consultare posizione in classifica, "
        "rendimento e calendario completo."
    )

    tab_a, tab_b, tab_c = st.tabs(["🔵 Girone A (11)", "🟢 Girone B (11)", "🟡 Girone C (11)"])

    for tab_obj, g_name in ((tab_a, "Girone A"), (tab_b, "Girone B"), (tab_c, "Girone C")):
        with tab_obj:
            g_rows = all_standings.get(g_name, [])
            if not g_rows:
                st.info("Nessuna squadra disponibile.")
                continue

            row_splits = [g_rows[0:4], g_rows[4:8], g_rows[8:11]]
            grid_classes = ["teams-row-4", "teams-row-4", "teams-row-3"]

            html_blocks = []
            for chunk, grid_cls in zip(row_splits, grid_classes):
                if not chunk:
                    continue
                cards_html = []
                for item in chunk:
                    squadra = item["squadra"]
                    team_href = f"?team={quote(squadra, safe='')}"
                    src = logo_html_map.get(f"raw_src::{squadra}", "")
                    watermark_tag = f'<img class="ts-watermark" src="{src}" alt="" loading="lazy" />' if src else ""
                    logo_img = f'<img src="{src}" alt="{squadra}" loading="lazy" />' if src else '<span style="font-size:44px;">🏀</span>'

                    diff_val = item["diff"]
                    if diff_val > 0:
                        diff_str = f"+{diff_val}"
                        diff_cls = "ts-diff-pos"
                    elif diff_val < 0:
                        diff_str = str(diff_val)
                        diff_cls = "ts-diff-neg"
                    else:
                        diff_str = "0"
                        diff_cls = "ts-diff-zero"

                    recent_ev = item["events"][-5:]
                    if recent_ev:
                        pills = "".join(
                            f'<span class="{"ts-mini-w" if e["res"] == "W" else "ts-mini-l"}">{e["res"]}</span>'
                            for e in recent_ev
                        )
                    else:
                        pills = '<span class="ts-mini-none">Nessuna gara</span>'

                    cards_html.append(
                        f'<a class="team-tile-link" href="{team_href}" target="_self">'
                        f'<div class="team-square-card">'
                        f'{watermark_tag}'
                        f'<div class="ts-top-row">'
                        f'<span class="ts-pos-pill">{item["pos"]}°</span>'
                        f'<span class="ts-pts-pill">{item["pts"]} PT</span>'
                        f'</div>'
                        f'<div class="ts-logo-stage"><div class="ts-logo-box">{logo_img}</div></div>'
                        f'<div class="ts-bottom-panel">'
                        f'<div class="ts-metrics-row">'
                        f'<span><span class="ts-rec-w">{item["w"]}V</span> - <span class="ts-rec-l">{item["l"]}P</span></span>'
                        f'<span class="{diff_cls}">Diff {diff_str}</span>'
                        f'</div>'
                        f'<div class="ts-streak-pills">{pills}</div>'
                        f'</div>'
                        f'</div>'
                        f'<div class="ts-caption-below">{html_lib.escape(squadra)}</div>'
                        f'</a>'
                    )

                html_blocks.append(f'<div class="{grid_cls}">{"".join(cards_html)}</div>')

            st.markdown("".join(html_blocks), unsafe_allow_html=True)


# ==========================================
# CLASSIFICA MARCATORI CAMPIONATO
# ==========================================


def _build_league_scorers_list(games_df: pd.DataFrame, girone_filter: str = "Tutti") -> list[dict]:
    """Aggrega i punti e le statistiche di tutti i giocatori da tutti i tabellini caricati."""
    played_df = games_df[
        games_df["Stato"].astype(str).str.strip().str.lower() == "giocata"
    ].sort_values(by=["Giornata", "ID_Partita"])

    if girone_filter in ("Girone A", "Girone B", "Girone C"):
        played_df = played_df[played_df["Girone"] == girone_filter]

    agg: dict[tuple[str, str], dict] = {}
    for g in played_df.itertuples(index=False):
        gid = str(g.ID_Partita)
        gir = str(g.Girone)
        detail = _get_match_detail(gid)

        for side_team, players_list in (
            (str(g.Casa), detail["home_players"]),
            (str(g.Trasferta), detail["away_players"]),
        ):
            for p in players_list:
                raw_name = str(p.get("Giocatore", "")).strip()
                if not raw_name:
                    continue
                p_key = _normalize_player_name_key(raw_name)
                if not p_key:
                    continue

                is_ne = bool(re.search(r"\(n\.?\s*e\.?\)", raw_name, flags=re.IGNORECASE))
                display_clean = re.sub(r"\s*\(n\.?\s*e\.?\)\s*$", "", raw_name, flags=re.IGNORECASE).strip()
                display_clean = re.sub(r"^\s*#?(00|\d{1,2})\b\s*", "", display_clean).strip() or raw_name
                jersey = _extract_jersey_number(raw_name, p.get("NUM"))

                pts = int(p.get("PUN", 0))
                sec = _parse_minutes_to_seconds(p.get("MIN", "0"))
                sf = bool(p.get("SF", False))
                t2r = int(p.get("2PT_R", 0))
                t3r = int(p.get("3PT_R", 0))
                tlr = int(p.get("TL_R", 0))
                fc = int(p.get("F_C", 0))
                ro, rd = int(p.get("RIM_O", 0)), int(p.get("RIM_D", 0))
                ass = int(p.get("ASS", 0))

                played_this = (not is_ne) and (
                    pts > 0 or sec > 0 or sf or t2r > 0 or t3r > 0 or tlr > 0 or fc > 0 or ro > 0 or rd > 0 or ass > 0
                )

                comp_key = (side_team, p_key)
                if comp_key not in agg:
                    agg[comp_key] = {
                        "key": p_key,
                        "name": display_clean,
                        "team": side_team,
                        "girone": gir,
                        "num": jersey,
                        "gp": 0,
                        "pts": 0,
                        "high": 0,
                        "t2_r": 0,
                        "t3_r": 0,
                        "tl_r": 0,
                    }

                rec = agg[comp_key]
                if not rec["num"] and jersey:
                    rec["num"] = jersey
                if played_this:
                    rec["gp"] += 1
                rec["pts"] += pts
                if pts > rec["high"]:
                    rec["high"] = pts
                rec["t2_r"] += t2r
                rec["t3_r"] += t3r
                rec["tl_r"] += tlr

    rows = [r for r in agg.values() if r["pts"] > 0 or r["gp"] > 0]
    for r in rows:
        r["ppg"] = round(r["pts"] / r["gp"], 1) if r["gp"] > 0 else 0.0

    rows.sort(
        key=lambda r: (
            -r["pts"],
            -r["ppg"],
            -r["high"],
            _jersey_sort_key(r["num"]),
            r["name"],
        )
    )
    for idx, r in enumerate(rows, start=1):
        r["pos"] = idx
    return rows


def _render_scorers_leaderboard(games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:
    st.markdown("### 🏀 Classifica Marcatori — Serie DR2 Puglia")
    st.caption(
        "Classifica aggiornata automaticamente in base a tutti i tabellini ufficiali inseriti. "
        "Clicca su un giocatore per aprire la sua scheda individuale o sulla squadra per il roster completo."
    )

    c_f1, c_f2, c_f3 = st.columns([1.4, 1.8, 1.4])
    with c_f1:
        girone_sel = st.selectbox(
            "Filtra per Girone",
            ["Tutti i Gironi", "Girone A", "Girone B", "Girone C"],
            index=0,
            key="scorers_girone_filter",
        )
    gir_arg = "Tutti" if girone_sel == "Tutti i Gironi" else girone_sel
    all_scorers = _build_league_scorers_list(games_df, girone_filter=gir_arg)

    teams_in_list = sorted({r["team"] for r in all_scorers})
    with c_f2:
        team_sel = st.selectbox(
            "Filtra per Squadra",
            ["Tutte le Squadre"] + teams_in_list,
            index=0,
            key="scorers_team_filter",
        )
    with c_f3:
        sort_mode = st.selectbox(
            "Ordina per",
            ["Punti Totali (PTS)", "Media Punti (PPG)", "Massimo in una gara (HIGH)"],
            index=0,
            key="scorers_sort_mode",
        )

    filtered = list(all_scorers)
    if team_sel != "Tutte le Squadre":
        filtered = [r for r in filtered if r["team"] == team_sel]

    if sort_mode == "Media Punti (PPG)":
        filtered.sort(key=lambda r: (-r["ppg"], -r["pts"], -r["high"], r["name"]))
    elif sort_mode == "Massimo in una gara (HIGH)":
        filtered.sort(key=lambda r: (-r["high"], -r["pts"], -r["ppg"], r["name"]))

    if not filtered:
        st.info("Nessun marcatore trovato con i filtri selezionati o nessun tabellino ancora inserito.")
        return

    top1 = filtered[0]
    best_ppg = max(filtered, key=lambda r: (r["ppg"], r["pts"]))
    best_high = max(filtered, key=lambda r: (r["high"], r["pts"]))

    kpi_html = (
        f'<div class="lvl-kpi-grid" style="grid-template-columns: repeat(3, minmax(0, 1fr));">'
        f'<div class="lvl-kpi-card">'
        f'<div class="lvl-kpi-lbl">Capocannoniere (PTS)</div>'
        f'<div class="lvl-kpi-val">{top1["pts"]} pt • {html_lib.escape(top1["name"])}</div>'
        f'<div class="lvl-kpi-sub">{html_lib.escape(top1["team"])} ({top1["girone"]})</div>'
        f'</div>'
        f'<div class="lvl-kpi-card green">'
        f'<div class="lvl-kpi-lbl">Miglior Media Punti (PPG)</div>'
        f'<div class="lvl-kpi-val">{best_ppg["ppg"]:.1f} pt/gara • {html_lib.escape(best_ppg["name"])}</div>'
        f'<div class="lvl-kpi-sub">{html_lib.escape(best_ppg["team"])} ({best_ppg["gp"]} gare)</div>'
        f'</div>'
        f'<div class="lvl-kpi-card blue">'
        f'<div class="lvl-kpi-lbl">Record Punti Singola Gara</div>'
        f'<div class="lvl-kpi-val">{best_high["high"]} pt • {html_lib.escape(best_high["name"])}</div>'
        f'<div class="lvl-kpi-sub">{html_lib.escape(best_high["team"])}</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

    header_html = (
        '<div class="scorers-head">'
        '<div>#</div>'
        '<div>LOGO</div>'
        '<div class="left">GIOCATORE</div>'
        '<div class="left">SQUADRA</div>'
        '<div>GIR</div>'
        '<div>PG</div>'
        '<div>2PT R</div>'
        '<div>3PT R</div>'
        '<div>TL R</div>'
        '<div>HIGH</div>'
        '<div>PPG</div>'
        '<div>PTS</div>'
        '</div>'
    )

    body_parts = ['<div class="board-box" style="overflow-x:auto;">', '<div style="min-width:960px;">', header_html]

    for idx, r in enumerate(filtered, start=1):
        rank_cls = ""
        if idx == 1:
            rank_cls = "top-1"
        elif idx == 2:
            rank_cls = "top-2"
        elif idx == 3:
            rank_cls = "top-3"

        if r["team"] == HIGHLIGHT_TEAM:
            rank_cls = f"{rank_cls} toritto-player".strip()

        team_q = quote(r["team"], safe="")
        player_q = quote(r["key"], safe="")
        player_href = f"?team={team_q}&player={player_q}"
        team_href = f"?team={team_q}"
        logo_cell = logo_html_map.get(f"board::{r['team']}", '<div class="b-pos">🏀</div>')
        j_disp = _format_jersey_display(r.get("num"), "")
        num_pill = f'<span class="sc-num-pill">{j_disp}</span>' if j_disp else ""
        gir_short = r["girone"].replace("Girone ", "")

        body_parts.append(
            f'<div class="scorer-row {rank_cls}">'
            f'<div class="b-pos">{idx}</div>'
            f'<div>{logo_cell}</div>'
            f'<div>{num_pill}<a class="scorer-player-link" href="{player_href}" target="_self">{html_lib.escape(r["name"])}</a></div>'
            f'<div><a class="scorer-team-link" href="{team_href}" target="_self">{html_lib.escape(r["team"])}</a></div>'
            f'<div class="b-val">{gir_short}</div>'
            f'<div class="b-val">{r["gp"]}</div>'
            f'<div class="b-val">{r["t2_r"] if r["t2_r"] > 0 else "—"}</div>'
            f'<div class="b-val">{r["t3_r"] if r["t3_r"] > 0 else "—"}</div>'
            f'<div class="b-val">{r["tl_r"] if r["tl_r"] > 0 else "—"}</div>'
            f'<div class="b-val">{r["high"]}</div>'
            f'<div class="b-val" style="color:#93c5fd;font-weight:900;">{r["ppg"]:.1f}</div>'
            f'<div class="b-pts">{r["pts"]}</div>'
            f'</div>'
        )

    body_parts.append("</div></div>")
    st.markdown("".join(body_parts), unsafe_allow_html=True)


# ==========================================
# SCOUTING SQUADRE & SCONTRI DIRETTI
# ==========================================


def _compute_team_scouting_profile(team_name: str, games_df: pd.DataFrame) -> dict:
    """Calcola metriche avanzate di scouting per una squadra (quarti, quintetto/panchina, migliori quintetti)."""
    team_games = games_df[
        ((games_df["Casa"] == team_name) | (games_df["Trasferta"] == team_name))
        & (games_df["Stato"].astype(str).str.strip().str.lower() == "giocata")
    ].sort_values(by=["Giornata", "ID_Partita"])

    gp = len(team_games)
    pf_tot = 0
    ps_tot = 0
    wins = 0
    losses = 0
    q_pf = [0, 0, 0, 0]
    q_ps = [0, 0, 0, 0]
    q_games = 0

    starter_pts = 0
    bench_pts = 0
    games_with_box = 0
    lineup_counts: dict[tuple[str, ...], dict] = {}
    player_starts: dict[str, dict] = {}

    for g in team_games.itertuples(index=False):
        gid = str(g.ID_Partita)
        is_home = str(g.Casa) == team_name
        my_pts = int(g.Punti_Casa if is_home else g.Punti_Trasferta)
        opp_pts = int(g.Punti_Trasferta if is_home else g.Punti_Casa)
        pf_tot += my_pts
        ps_tot += opp_pts
        if my_pts > opp_pts:
            wins += 1
        else:
            losses += 1

        det = _get_match_detail(gid)
        qh = det.get("quarters_home", [0, 0, 0, 0])
        qa = det.get("quarters_away", [0, 0, 0, 0])
        if sum(qh) > 0 or sum(qa) > 0:
            q_games += 1
            for i in range(4):
                q_pf[i] += int(qh[i] if is_home else qa[i])
                q_ps[i] += int(qa[i] if is_home else qh[i])

        players = det.get("home_players", []) if is_home else det.get("away_players", [])
        if players:
            games_with_box += 1
            starters_this = []
            for p in players:
                nm = str(p.get("Giocatore", "")).strip()
                if not nm:
                    continue
                pts = int(p.get("PUN", 0))
                sf = bool(p.get("SF", False))
                if sf:
                    starter_pts += pts
                    clean_nm = re.sub(r"\s*\(n\.?\s*e\.?\)\s*$", "", nm, flags=re.IGNORECASE).strip()
                    clean_nm = re.sub(r"^\s*#?(00|\d{1,2})\b\s*", "", clean_nm).strip() or nm
                    starters_this.append(clean_nm)
                    num = _extract_jersey_number(nm, p.get("NUM"))
                    if clean_nm not in player_starts:
                        player_starts[clean_nm] = {"name": clean_nm, "num": num, "starts": 0, "pts": 0}
                    if not player_starts[clean_nm]["num"] and num:
                        player_starts[clean_nm]["num"] = num
                    player_starts[clean_nm]["starts"] += 1
                    player_starts[clean_nm]["pts"] += pts
                else:
                    bench_pts += pts

            if len(starters_this) >= 3:
                lu_key = tuple(sorted(starters_this[:5]))
                if lu_key not in lineup_counts:
                    lineup_counts[lu_key] = {"players": list(starters_this[:5]), "count": 0, "wins": 0, "diff": 0}
                lineup_counts[lu_key]["count"] += 1
                if my_pts > opp_pts:
                    lineup_counts[lu_key]["wins"] += 1
                lineup_counts[lu_key]["diff"] += (my_pts - opp_pts)

    top_starters = sorted(
        player_starts.values(),
        key=lambda x: (-x["starts"], -x["pts"], _jersey_sort_key(x["num"]), x["name"]),
    )[:5]

    best_lineup = None
    if lineup_counts:
        best_lineup = max(
            lineup_counts.values(),
            key=lambda x: (x["count"], x["wins"], x["diff"]),
        )

    return {
        "team": team_name,
        "gp": gp,
        "wins": wins,
        "losses": losses,
        "pf_avg": round(pf_tot / gp, 1) if gp > 0 else 0.0,
        "ps_avg": round(ps_tot / gp, 1) if gp > 0 else 0.0,
        "diff_avg": round((pf_tot - ps_tot) / gp, 1) if gp > 0 else 0.0,
        "q_games": q_games,
        "q_pf_avg": [round(q_pf[i] / q_games, 1) if q_games > 0 else 0.0 for i in range(4)],
        "q_ps_avg": [round(q_ps[i] / q_games, 1) if q_games > 0 else 0.0 for i in range(4)],
        "q_diff_avg": [round((q_pf[i] - q_ps[i]) / q_games, 1) if q_games > 0 else 0.0 for i in range(4)],
        "games_with_box": games_with_box,
        "starter_pts": starter_pts,
        "bench_pts": bench_pts,
        "top_starters": top_starters,
        "best_lineup": best_lineup,
    }


def _render_scouting_page(games_df: pd.DataFrame, logo_html_map: dict[str, str]) -> None:
    st.markdown("### 🔎 Scouting Squadre & Confronto Diretto")
    st.caption(
        "Analisi comparativa tra due squadre della DR2 Puglia: rendimenti offensivi e difensivi, "
        "produzione dei quintetti titolari vs panchina, andamento nei singoli quarti e precedenti diretti."
    )

    all_teams = [t["squadra"] for g_items in GIRONI_TEAMS.values() for t in g_items]
    default_a = HIGHLIGHT_TEAM if HIGHLIGHT_TEAM in all_teams else all_teams[0]
    default_b = "GINNASTICA ANGIULLI BARI" if "GINNASTICA ANGIULLI BARI" in all_teams else all_teams[1]

    c_s1, c_s2 = st.columns(2)
    with c_s1:
        team_a = st.selectbox(
            "Squadra A (Riferimento)",
            all_teams,
            index=all_teams.index(default_a),
            key="scouting_team_a",
        )
    with c_s2:
        team_b = st.selectbox(
            "Squadra B (Avversaria)",
            all_teams,
            index=all_teams.index(default_b),
            key="scouting_team_b",
        )

    prof_a = _compute_team_scouting_profile(team_a, games_df)
    prof_b = _compute_team_scouting_profile(team_b, games_df)

    # 1. SCHEDE CONFRONTO KPI TESTA A TESTA
    def _duel_card(title: str, val_a: float, val_b: float, suffix: str = "", lower_is_better: bool = False) -> str:
        if lower_is_better:
            a_better = val_a < val_b and (val_a > 0 or val_b > 0)
            b_better = val_b < val_a and (val_a > 0 or val_b > 0)
        else:
            a_better = val_a > val_b
            b_better = val_b > val_a

        cls_a = "sc-duel-num better" if a_better else "sc-duel-num"
        cls_b = "sc-duel-num better" if b_better else "sc-duel-num"
        diff = val_a - val_b
        diff_txt = f"Scarto A vs B: {diff:+.1f}{suffix}" if abs(diff) >= 0.05 else "Equilibrio perfetto (0.0)"

        return (
            f'<div class="sc-comp-card">'
            f'<div class="sc-comp-title">{title}</div>'
            f'<div class="sc-duel-row">'
            f'<div class="sc-duel-side"><span class="sc-duel-tag">Squadra A</span><span class="{cls_a}">{val_a:.1f}{suffix}</span></div>'
            f'<span class="sc-duel-vs">VS</span>'
            f'<div class="sc-duel-side right"><span class="sc-duel-tag">Squadra B</span><span class="{cls_b}">{val_b:.1f}{suffix}</span></div>'
            f'</div>'
            f'<div class="sc-duel-delta">{diff_txt}</div>'
            f'</div>'
        )

    pct_w_a = (prof_a["wins"] / prof_a["gp"] * 100.0) if prof_a["gp"] > 0 else 0.0
    pct_w_b = (prof_b["wins"] / prof_b["gp"] * 100.0) if prof_b["gp"] > 0 else 0.0

    duels_html = (
        '<div class="sc-comp-grid">'
        + _duel_card("Punti Segnati / Gara", prof_a["pf_avg"], prof_b["pf_avg"], " pt", lower_is_better=False)
        + _duel_card("Punti Subiti / Gara", prof_a["ps_avg"], prof_b["ps_avg"], " pt", lower_is_better=True)
        + _duel_card("Differenziale Medio", prof_a["diff_avg"], prof_b["diff_avg"], " pt", lower_is_better=False)
        + _duel_card("Percentuale Vittorie", pct_w_a, pct_w_b, "%", lower_is_better=False)
        + "</div>"
    )
    st.markdown(duels_html, unsafe_allow_html=True)

    # 2. PRODUZIONE QUINTETTO TITOLARE VS PANCHINA & QUINTETTO TIPO
    st.markdown("#### 🏀 Quintetti Titolari vs Panchina & Rotazioni")
    col_l1, col_l2 = st.columns(2)

    def _render_lineup_panel(prof: dict) -> str:
        t_name = prof["team"]
        src = logo_html_map.get(f"raw_src::{t_name}", "")
        logo_img = f'<img src="{src}" alt="" />' if src else "<span>🏀</span>"

        tot_box_pts = prof["starter_pts"] + prof["bench_pts"]
        if tot_box_pts > 0:
            s_pct = round((prof["starter_pts"] / tot_box_pts) * 100)
            b_pct = 100 - s_pct
            s_ppg = prof["starter_pts"] / max(1, prof["games_with_box"])
            b_ppg = prof["bench_pts"] / max(1, prof["games_with_box"])
            split_html = (
                f'<div class="sc-split-bar-wrap">'
                f'<div class="sc-split-labels">'
                f'<span style="color:#fbbf24;">Quintetto: {s_pct}% ({s_ppg:.1f} pt/gara)</span>'
                f'<span style="color:#38bdf8;">Panchina: {b_pct}% ({b_ppg:.1f} pt/gara)</span>'
                f'</div>'
                f'<div class="sc-split-track">'
                f'<div class="sc-split-fill-s" style="width:{s_pct}%;"></div>'
                f'<div class="sc-split-fill-b" style="width:{b_pct}%;"></div>'
                f'</div>'
                f'</div>'
            )
        else:
            split_html = '<div style="font-size:11.5px;color:#94a3b8;margin-bottom:10px;">Dati quintetto/panchina non ancora presenti nei tabellini.</div>'

        if prof["top_starters"]:
            st_items = []
            for st_p in prof["top_starters"]:
                num_s = _format_jersey_display(st_p.get("num"))
                ppg_st = st_p["pts"] / max(1, st_p["starts"])
                st_items.append(
                    f'<div class="sc-starter-row">'
                    f'<span class="sc-st-num">{num_s}</span>'
                    f'<span class="sc-st-name">{html_lib.escape(st_p["name"])}</span>'
                    f'<span class="sc-st-chip">{st_p["starts"]}x 5 Iniz.</span>'
                    f'<span class="sc-st-chip pts">{st_p["pts"]} pt</span>'
                    f'<span class="sc-st-chip">{ppg_st:.1f} avg</span>'
                    f'</div>'
                )
            starters_html = f'<div style="font-size:10.5px;font-weight:800;color:#94a3b8;text-transform:uppercase;">Giocatori più schierati in quintetto</div><div class="sc-starter-list">{"".join(st_items)}</div>'
        else:
            starters_html = '<div style="font-size:11.5px;color:#94a3b8;">Nessun quintetto iniziale registrato.</div>'

        best_lu = prof.get("best_lineup")
        if best_lu:
            lu_names = " • ".join(html_lib.escape(x) for x in best_lu["players"])
            lu_diff = best_lu["diff"]
            best_lu_html = (
                f'<div class="sc-best-lu-box">'
                f'<div style="font-weight:900;color:#fbbf24;font-size:10.5px;text-transform:uppercase;margin-bottom:3px;">'
                f'⭐ Quintetto Iniziale Più Utilizzato ({best_lu["count"]} gare • {best_lu["wins"]}V • diff {lu_diff:+d})'
                f'</div>'
                f'<div style="font-weight:700;line-height:1.35;">{lu_names}</div>'
                f'</div>'
            )
        else:
            best_lu_html = ""

        return (
            f'<div class="sc-lineup-card">'
            f'<div class="sc-lineup-head">{logo_img}<span class="sc-lineup-team">{html_lib.escape(t_name)}</span></div>'
            f'<div class="sc-lineup-body">{split_html}{starters_html}{best_lu_html}</div>'
            f'</div>'
        )

    with col_l1:
        st.markdown(_render_lineup_panel(prof_a), unsafe_allow_html=True)
    with col_l2:
        st.markdown(_render_lineup_panel(prof_b), unsafe_allow_html=True)

    # 3. CONFRONTO QUARTO PER QUARTO
    st.markdown("#### ⏱️ Rendimento Medio nei Singoli Quarti")
    q_cards = []
    for q_idx in range(4):
        da = prof_a["q_diff_avg"][q_idx]
        db = prof_b["q_diff_avg"][q_idx]
        pfa, psa = prof_a["q_pf_avg"][q_idx], prof_a["q_ps_avg"][q_idx]
        pfb, psb = prof_b["q_pf_avg"][q_idx], prof_b["q_ps_avg"][q_idx]

        pill_a = f'<span class="q-pill-pos">+{da:.1f}</span>' if da > 0 else (f'<span class="q-pill-neg">{da:.1f}</span>' if da < 0 else '<span class="q-pill-zero">0.0</span>')
        pill_b = f'<span class="q-pill-pos">+{db:.1f}</span>' if db > 0 else (f'<span class="q-pill-neg">{db:.1f}</span>' if db < 0 else '<span class="q-pill-zero">0.0</span>')

        q_cards.append(
            f'<div class="sc-q-card">'
            f'<div class="sc-q-hdr">{q_idx + 1}° Quarto</div>'
            f'<div class="sc-q-team-row">'
            f'<div><div class="sc-q-tname">{html_lib.escape(team_a)}</div><div class="sc-q-vals">{pfa:.1f} fatti / {psa:.1f} sub</div></div>'
            f'{pill_a if prof_a["q_games"] > 0 else "<span class=\'q-pill-zero\'>—</span>"}'
            f'</div>'
            f'<div class="sc-q-team-row">'
            f'<div><div class="sc-q-tname">{html_lib.escape(team_b)}</div><div class="sc-q-vals">{pfb:.1f} fatti / {psb:.1f} sub</div></div>'
            f'{pill_b if prof_b["q_games"] > 0 else "<span class=\'q-pill-zero\'>—</span>"}'
            f'</div>'
            f'</div>'
        )

    st.markdown(f'<div class="sc-q-grid">{"".join(q_cards)}</div>', unsafe_allow_html=True)

    # 4. SCONTRI DIRETTI STAGIONALI TRA SQUADRA A E SQUADRA B
    st.markdown("#### ⚔️ Precedenti e Gare in Calendario tra le due Squadre")
    h2h_df = games_df[
        ((games_df["Casa"] == team_a) & (games_df["Trasferta"] == team_b))
        | ((games_df["Casa"] == team_b) & (games_df["Trasferta"] == team_a))
    ].sort_values(by=["Giornata", "ID_Partita"])

    if h2h_df.empty:
        st.info("Le due squadre appartengono a gironi diversi: nessuno scontro diretto in Regular Season.")
    else:
        _render_calendar_cards(h2h_df, logo_html_map)


# ==========================================
# APPLICAZIONE PRINCIPALE
# ==========================================


def main() -> None:
    st.markdown(GLOBAL_UI_CSS, unsafe_allow_html=True)
    st.markdown(STANDINGS_CSS, unsafe_allow_html=True)
    st.markdown(CALENDAR_CSS, unsafe_allow_html=True)

    if "match_details_store" not in st.session_state:
        st.session_state["match_details_store"] = load_match_details_store()
    if "standings_orders" not in st.session_state:
        st.session_state["standings_orders"] = load_standings_orders()

    games_df = load_full_games_df()
    logo_html_map = build_team_logo_html_map(GITHUB_RAW_BASE)

    # Navigazione tramite URL query params (?match=... o ?team=...)
    selected_match = str(st.query_params.get("match", "")).strip()
    if selected_match:
        if _render_match_detail_page(selected_match, games_df, logo_html_map):
            return
        st.query_params.clear()

    selected_team = str(st.query_params.get("team", "")).strip()
    if selected_team:
        if _render_team_detail_page(selected_team, games_df, logo_html_map):
            return
        st.query_params.clear()

    # Header principale
    st.markdown(
        '<div class="topbar-card">'
        '<div class="topbar-title">🏀 SERIE DR2 PUGLIA — CLASSIFICHE, CALENDARIO E TABELLINI</div>'
        '<div class="topbar-sub">Gironi A • B • C &bull; Clicca su qualsiasi partita o squadra per aprire tabellini, parziali e statistiche</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    all_standings = {
        g_name: compute_girone_standings(g_name, games_df)
        for g_name in ("Girone A", "Girone B", "Girone C")
    }
    rating_data = compute_dr2_power_ratings(games_df)

    # Sidebar di navigazione
    with st.sidebar:
        st.markdown("## 🏀 Menu DR2 Puglia")
        page_choice = st.radio(
            "Sezione",
            [
                "🏆 Classifiche & Migliori Terze",
                "📅 Calendario & Risultati",
                "🏀 Squadre",
                "🔥 Classifica Marcatori",
                "🔎 Scouting & Confronto",
            ],
            index=0,
            key="main_nav_radio",
        )
        st.markdown("---")
        played_tot = int((games_df["Stato"].astype(str).str.strip().str.lower() == "giocata").sum())
        st.caption(f"Gare giocate registrate: **{played_tot} / {len(games_df)}**")

    if page_choice == "🏆 Classifiche & Migliori Terze":
        t_a, t_b, t_c, t_3 = st.tabs([
            "🔵 Girone A",
            "🟢 Girone B",
            "🟡 Girone C",
            "🥉 Migliori Terze",
        ])
        with t_a:
            _render_girone_board("Girone A", all_standings["Girone A"], logo_html_map, rating_data)
            _render_group_level_and_quarters("Girone A", all_standings["Girone A"], games_df, logo_html_map)
        with t_b:
            _render_girone_board("Girone B", all_standings["Girone B"], logo_html_map, rating_data)
            _render_group_level_and_quarters("Girone B", all_standings["Girone B"], games_df, logo_html_map)
        with t_c:
            _render_girone_board("Girone C", all_standings["Girone C"], logo_html_map, rating_data)
            _render_group_level_and_quarters("Girone C", all_standings["Girone C"], games_df, logo_html_map)
        with t_3:
            _render_best_thirds_board(all_standings, logo_html_map, rating_data)

    elif page_choice == "📅 Calendario & Risultati":
        st.markdown("### 📅 Calendario Completo & Risultati")
        st.markdown(
            '<div class="cal-filter-banner">'
            '<div>'
            '<div class="cal-filter-title">Filtri Rapidi Calendario</div>'
            '<div class="cal-filter-sub">Filtra per girone, giornata, stato o squadra. Clicca su una partita per aprire il tabellino.</div>'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )

        cf1, cf2, cf3, cf4 = st.columns([1.1, 1.1, 1.1, 1.7])
        with cf1:
            sel_gironi = st.multiselect(
                "Girone",
                ["Girone A", "Girone B", "Girone C"],
                default=["Girone A"],
                key="cal_filter_girone",
            )
        with cf2:
            avail_rounds = sorted(games_df["Giornata"].unique().tolist())
            sel_rounds = st.multiselect(
                "Giornata",
                avail_rounds,
                default=[],
                placeholder="Tutte le giornate",
                key="cal_filter_round",
            )
        with cf3:
            sel_status = st.multiselect(
                "Stato",
                ["Giocata", "Da giocare"],
                default=[],
                placeholder="Tutti gli stati",
                key="cal_filter_status",
            )
        with cf4:
            if sel_gironi:
                avail_teams = sorted(
                    t["squadra"]
                    for g in sel_gironi
                    for t in GIRONI_TEAMS.get(g, [])
                )
            else:
                avail_teams = sorted(
                    t["squadra"]
                    for g_items in GIRONI_TEAMS.values()
                    for t in g_items
                )
            sel_teams = st.multiselect(
                "Squadra",
                avail_teams,
                default=[],
                placeholder="Tutte le squadre",
                key="cal_filter_team",
            )

        filtered_df = games_df.copy()
        if sel_gironi:
            filtered_df = filtered_df[filtered_df["Girone"].isin(sel_gironi)]
        if sel_rounds:
            filtered_df = filtered_df[filtered_df["Giornata"].isin(sel_rounds)]
        if sel_status:
            filtered_df = filtered_df[filtered_df["Stato"].isin(sel_status)]
        if sel_teams:
            filtered_df = filtered_df[
                filtered_df["Casa"].isin(sel_teams) | filtered_df["Trasferta"].isin(sel_teams)
            ]

        _render_calendar_cards(filtered_df, logo_html_map)

    elif page_choice == "🏀 Squadre":
        _render_teams_showcase(all_standings, logo_html_map)

    elif page_choice == "🔥 Classifica Marcatori":
        _render_scorers_leaderboard(games_df, logo_html_map)

    elif page_choice == "🔎 Scouting & Confronto":
        _render_scouting_page(games_df, logo_html_map)


if __name__ == "__main__":
    main()

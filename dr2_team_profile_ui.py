"""DR2 Puglia · Team Profiles 2.1 (v33): presentazione, non calcoli.

Riceve statistiche gia' calcolate da app.py, senza modificare Elo, ranking,
regolamenti o dati salvati. Compatibile con gli screenshot e PDF importati.
"""

from __future__ import annotations

import html
import math

import pandas as pd
import streamlit as st


STYLE = """
<style>
.ap33-header{border:1px solid #2a4262;border-radius:20px;padding:22px 24px;margin:24px 0 16px;
 background:radial-gradient(ellipse at 92% -45%,rgba(56,189,248,.19),transparent 58%),linear-gradient(115deg,#10233b,#0c1729);color:#eaf3ff}
.ap33-kicker{font-size:10px;font-weight:850;letter-spacing:1.75px;color:#7dd3fc;text-transform:uppercase}
.ap33-title{font-size:clamp(23px,3vw,31px);font-weight:900;letter-spacing:-.7px;margin:6px 0 4px;color:#f8fafc}
.ap33-description{font-size:12px;color:#aabed6;line-height:1.65}
.ap33-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-bottom:18px}
.ap33-kpi{padding:16px;background:linear-gradient(150deg,#182c46,#101c30);border:1px solid #2b4563;border-radius:15px;min-width:0}
.ap33-kpi-label{font-size:10px;letter-spacing:.8px;font-weight:800;text-transform:uppercase;color:#b1c6dc}
.ap33-kpi-number{margin:5px 0 2px;color:#fff;font-size:clamp(20px,2.4vw,27px);line-height:1.18;font-weight:900;overflow-wrap:anywhere}
.ap33-kpi-note{font-size:10px;color:#91aac4}
.ap33-tab-intro{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin:10px 0 14px}
.ap33-tab-eyebrow{font-size:10px;font-weight:900;letter-spacing:1.2px;text-transform:uppercase;color:#66bfea}
.ap33-tab-title{font-size:19px;font-weight:900;color:#eaf2ff;margin-top:3px}
.ap33-tab-desc{font-size:12px;color:#a5bad1;margin-top:4px;line-height:1.6}
.ap33-badge{color:#8ac8f3;font-size:10px;font-weight:850;border:1px solid #315779;background:#122e49;padding:7px 10px;border-radius:20px;white-space:nowrap}
.ap33-mini-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:9px;margin:13px 0 16px}
.ap33-mini{background:#13263e;border:1px solid #294360;border-radius:12px;padding:12px 14px;min-width:0}
.ap33-mini-label{color:#9cb7d3;font-size:10px;font-weight:750;text-transform:uppercase;letter-spacing:.55px}
.ap33-mini-value{color:#fff;font-size:21px;font-weight:900;margin-top:3px;line-height:1.22}
.ap33-mini-hint{color:#8da5bf;font-size:10px;margin-top:1px}
.ap33-venue-card{border:1px solid #2b4969;background:linear-gradient(140deg,#172e4b,#0d1d32);border-radius:16px;padding:18px 19px;margin:6px 0 14px;min-height:235px}
.ap33-venue-title{font-weight:900;font-size:12px;letter-spacing:1.2px;color:#b9daf7}
.ap33-venue-record{font-size:30px;font-weight:900;color:#fff;margin-top:8px;line-height:1.2}
.ap33-venue-record small{font-size:11px;font-weight:750;color:#9eb8d4}
.ap33-venue-meta{color:#a7c0db;font-size:11px;margin:7px 0 11px}
.ap33-progress{height:7px;border-radius:10px;background:#233b56;overflow:hidden;margin:6px 0 13px}
.ap33-progress-fill{height:100%;border-radius:10px;background:var(--ap-accent,#38bdf8)}
.ap33-venue-stats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;border-top:1px solid #304762;padding-top:12px}
.ap33-venue-stat strong{font-size:18px;font-weight:900;color:#fff;display:block}
.ap33-venue-stat span{font-size:10px;color:#a5bad1}
.ap33-compare-row{background:#102239;border:1px solid #283f5b;border-radius:13px;margin:8px 0;padding:13px 15px}
.ap33-compare-label{color:#c7d9ee;text-align:center;text-transform:uppercase;letter-spacing:.65px;font-weight:800;font-size:10px;margin-bottom:9px}
.ap33-compare-values{display:flex;justify-content:space-between;align-items:center;color:#fff;font-weight:900;font-size:16px;margin-bottom:9px;gap:15px}
.ap33-bars{display:grid;grid-template-columns:1fr 1fr;gap:7px;align-items:center}
.ap33-bar-track{height:9px;border-radius:8px;background:#253a53;overflow:hidden;position:relative}
.ap33-bar-track:first-child .ap33-bar-fill{margin-left:auto}
.ap33-bar-fill{height:100%;background:var(--ap-accent,#38bdf8);border-radius:8px;min-width:0}
.ap33-footnote{font-size:11px;color:#91aac6;line-height:1.65;margin:10px 0}
.ap33-h2h{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:10px;border:1px solid #2b4564;background:linear-gradient(130deg,#142c48,#0a1729);border-radius:15px;padding:15px;margin-top:12px;color:#e2edfa}
.ap33-h2h-team{font-size:12px;line-height:1.5;overflow-wrap:anywhere;font-weight:850}
.ap33-h2h-score{font-size:24px;font-weight:950;color:#fff;white-space:nowrap}
.ap33-h2h-meta{font-size:10px;color:#a4bed8}
.ap33-vs{font-size:13px;color:#79cfff;font-weight:950;letter-spacing:2px;text-align:center}
.ap33-empty{padding:18px;color:#a9bfd5;background:#13253e;border:1px dashed #355374;border-radius:12px}
@media (max-width:680px){
 .ap33-header{padding:17px 15px;border-radius:15px}
 .ap33-kpis,.ap33-mini-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
 .ap33-kpi,.ap33-mini{padding:11px}
 .ap33-venue-card{padding:15px;min-height:0}
 .ap33-tab-intro{display:block}
 .ap33-badge{display:inline-block;margin-top:9px}
 .ap33-h2h{padding:11px;gap:6px}
 .ap33-h2h-team{font-size:11px}
 .ap33-h2h-score{font-size:20px}
}
</style>
"""


def _fmt(value: float | int | None, decimals: int = 1, plus: bool = False) -> str:
    if value is None:
        return "—"
    try:
        number = float(value)
        if not math.isfinite(number):
            return "—"
    except (ValueError, TypeError):
        return "—"
    return f"{number:+.{decimals}f}" if plus else f"{number:.{decimals}f}"


def _palette_color(palette: dict) -> str:
    color = str(palette.get("visible_main") or palette.get("rich_main") or "#38bdf8")
    return color if color.startswith("#") and len(color) in (4, 7) else "#38bdf8"


def _heading(title: str, description: str, kicker: str, pill: str = "") -> None:
    st.markdown(
        '<div class="ap33-tab-intro"><div>'
        f'<div class="ap33-tab-eyebrow">{html.escape(kicker)}</div>'
        f'<div class="ap33-tab-title">{html.escape(title)}</div>'
        f'<div class="ap33-tab-desc">{html.escape(description)}</div></div>'
        + (f'<span class="ap33-badge">{html.escape(pill)}</span>' if pill else "")
        + '</div>', unsafe_allow_html=True,
    )


def _mini(label: str, value: str, note: str = "") -> str:
    return (
        '<div class="ap33-mini">'
        f'<div class="ap33-mini-label">{html.escape(label)}</div>'
        f'<div class="ap33-mini-value">{html.escape(str(value))}</div>'
        f'<div class="ap33-mini-hint">{html.escape(note)}</div></div>'
    )


def _duel(label: str, a: float | None, b: float | None, left_color: str, right_color: str,
          unit: str = "", decimals: int = 1) -> None:
    if a is None or b is None:
        return
    va, vb = float(a), float(b)
    width = max(abs(va), abs(vb), 1.0)
    left_w, right_w = 100 * max(0, va) / width, 100 * max(0, vb) / width
    ltxt = _fmt(va, decimals) + unit
    rtxt = _fmt(vb, decimals) + unit
    st.markdown(
        '<div class="ap33-compare-row">'
        f'<div class="ap33-compare-label">{html.escape(label)}</div>'
        f'<div class="ap33-compare-values"><span>{html.escape(ltxt)}</span>'
        f'<span>{html.escape(rtxt)}</span></div>'
        '<div class="ap33-bars">'
        f'<div class="ap33-bar-track"><div class="ap33-bar-fill" style="width:{left_w:.1f}%;background:{left_color}"></div></div>'
        f'<div class="ap33-bar-track"><div class="ap33-bar-fill" style="width:{right_w:.1f}%;background:{right_color}"></div></div>'
        '</div></div>', unsafe_allow_html=True,
    )


def _venue_card(title: str, values: dict, accent: str) -> None:
    count = int(values.get("games") or 0)
    pct = values.get("win_pct")
    record = (f'{int(values.get("wins") or 0)} V <small>·</small> {int(values.get("losses") or 0)} S'
              if count else '—')
    percent_text = _fmt(pct, 1) + "%" if count else "Nessuna gara"
    progress = min(100.0, max(0.0, float(pct or 0)))
    st.markdown(
        f'<div class="ap33-venue-card" style="border-top:3px solid {accent};--ap-accent:{accent}">'
        f'<div class="ap33-venue-title">{html.escape(title.upper())}</div>'
        f'<div class="ap33-venue-record">{record}</div>'
        f'<div class="ap33-venue-meta">{count} gare · {percent_text} vittorie</div>'
        f'<div class="ap33-progress"><div class="ap33-progress-fill" style="width:{progress:.1f}%"></div></div>'
        '<div class="ap33-venue-stats">'
        f'<div class="ap33-venue-stat"><strong>{_fmt(values.get("pf_g"))}</strong><span>Segnati / gara</span></div>'
        f'<div class="ap33-venue-stat"><strong>{_fmt(values.get("ps_g"))}</strong><span>Subiti / gara</span></div>'
        f'<div class="ap33-venue-stat"><strong>{_fmt(values.get("margin_g"), plus=True)}</strong><span>Scarto medio</span></div>'
        f'<div class="ap33-venue-stat"><strong>{percent_text}</strong><span>Vittorie</span></div>'
        '</div></div>', unsafe_allow_html=True,
    )


def _trend(team: str, girone: str, history: list[dict], color: str, team_count: int) -> None:
    _heading("Andamento stagionale", "Come cambia la posizione nel corso delle giornate.",
             "01 / Trend", "CLASSIFICA STORICA")
    if not history:
        st.info("L'andamento sarà disponibile dopo la prima giornata disputata nel girone.")
        return
    df = pd.DataFrame(history)
    start, last = history[0], history[-1]
    best = min(int(p["Posizione"]) for p in history)
    worst = max(int(p["Posizione"]) for p in history)
    movement = int(start["Posizione"]) - int(last["Posizione"])
    st.markdown(
        '<div class="ap33-mini-grid">'
        + _mini("Posizione attuale", f'#{int(last["Posizione"])}', f'Giornata {int(last["Giornata"])}')
        + _mini("Migliore posizione", f"#{best}", "Durante la stagione")
        + _mini("Peggiore posizione", f"#{worst}", "Durante la stagione")
        + _mini("Variazione", f"{movement:+d} pos.", "Rispetto alla prima rilevazione")
        + '</div>', unsafe_allow_html=True,
    )
    mode = st.radio("Visualizza il grafico per", ("Posizione", "Punti", "Vittorie"),
                    horizontal=True, key=f'ap33_trend_mode_{girone}_{team}')
    values = [float(p[mode]) for p in history]
    if mode == "Posizione":
        low = max(0.7, min(values) - 0.6)
        high = min(float(team_count) + 0.4, max(values) + 0.6)
        if high - low < 1:
            high = low + 1
        y_scale = {"domain": [high, low], "zero": False}
        area = []
        color_key = "#70c8ff"
    else:
        minimum = min(0, min(values))
        maximum = max(values) + max(1.0, (max(values) - minimum) * 0.15)
        y_scale = {"domain": [minimum, maximum], "zero": True}
        area = [{"mark": {"type": "area", "opacity": 0.13, "color": color}}]
        color_key = color
    spec = {
        "height": 295,
        "layer": area + [
            {"mark": {"type": "line", "color": color_key, "strokeWidth": 3.2,
                      "interpolate": "linear"}},
            {"mark": {"type": "point", "filled": True, "size": 85, "color": color_key,
                      "stroke": "#132039", "strokeWidth": 1.5}},
        ],
        "encoding": {
            "x": {"field": "Giornata", "type": "quantitative",
                  "axis": {"title": "Giornata", "tickMinStep": 1,
                           "labelColor": "#b0c5d9", "titleColor": "#b0c5d9"}},
            "y": {"field": mode, "type": "quantitative", "scale": y_scale,
                  "axis": {"title": mode + (" (1° in alto)" if mode == "Posizione" else ""),
                           "tickMinStep": 1 if mode in ("Posizione", "Vittorie") else 2,
                           "labelColor": "#b0c5d9", "titleColor": "#b0c5d9",
                           "gridColor": "#2d425b", "gridDash": [3, 5]}},
            "tooltip": [
                {"field": "Giornata", "title": "Giornata", "type": "quantitative"},
                {"field": "Posizione", "title": "Posizione", "type": "quantitative"},
                {"field": "Punti", "title": "Punti", "type": "quantitative"},
                {"field": "Vittorie", "title": "Vittorie", "type": "quantitative"},
                {"field": "Sconfitte", "title": "Sconfitte", "type": "quantitative"},
            ],
        },
        "config": {"view": {"stroke": None}},
    }
    st.vega_lite_chart(df, spec, use_container_width=True)
    st.markdown(
        '<div class="ap33-footnote">La posizione storica viene ricostruita dai risultati registrati '
        'giornata per giornata; non applica retroattivamente gli ordinamenti manuali o eventuali '
        'rettifiche federali passate.</div>', unsafe_allow_html=True,
    )
    with st.expander("Visualizza i dati giornata per giornata"):
        st.dataframe(df.rename(columns={"Giocate": "Gare della squadra"}),
                     hide_index=True, use_container_width=True)


def _venues(home: dict, away: dict, accent: str) -> None:
    _heading("Casa contro trasferta", "Quanto cambia il rendimento in base al campo?",
             "02 / Split", "HOME / AWAY")
    left, right = st.columns(2, gap="medium")
    with left:
        _venue_card("In casa", home, accent)
    with right:
        _venue_card("In trasferta", away, "#e9b96a")
    if not int(home.get("games") or 0) or not int(away.get("games") or 0):
        st.info("Il confronto grafico sarà completo dopo almeno una gara in casa e una in trasferta.")
    else:
        _heading("Rendimento a confronto", "Le barre rappresentano i valori medi nelle due situazioni.",
                 "Indicatori comparati")
        _duel("Percentuale vittorie", home["win_pct"], away["win_pct"], accent, "#e9b96a", "%")
        _duel("Punti segnati a partita", home["pf_g"], away["pf_g"], accent, "#e9b96a")
        _duel("Punti subiti a partita (meno è meglio)", home["ps_g"], away["ps_g"], accent, "#e9b96a")
    st.markdown('<div class="ap33-footnote">Le medie sono calcolate dai risultati finali, '
                'anche quando il tabellino individuale è incompleto.</div>', unsafe_allow_html=True)


def _team_summary(name: str, record: dict, rating: float, color: str, logo_getter) -> None:
    image = logo_getter(name)
    with st.container(border=True):
        img_col, text_col = st.columns([1, 3], vertical_alignment="center")
        with img_col:
            if image:
                st.image(image[0] if isinstance(image, tuple) else image, width=74)
            else:
                st.markdown("🏀")
        with text_col:
            st.markdown(f'<div style="font-size:13px;font-weight:850;color:{color}">'
                        + html.escape(name) + '</div>', unsafe_allow_html=True)
            st.caption(f'{int(record.get("w", 0))} V · {int(record.get("l", 0))} S')
        st.markdown(
            f'<div style="font-size:13px;color:#b7c8db;">'
            f'<b style="color:#fff">{int(record.get("pts", 0))}</b> punti in classifica '
            f'· Elo <b style="color:#fff">{rating:.1f}</b></div>', unsafe_allow_html=True,
        )


def _head_to_head(team: str, other: str, played: pd.DataFrame) -> None:
    matches = played[
        ((played["Casa"] == team) & (played["Trasferta"] == other))
        | ((played["Casa"] == other) & (played["Trasferta"] == team))
    ].sort_values(by=["Giornata"])
    st.markdown("#### Precedenti stagionali")
    if matches.empty:
        st.caption("Nessuno scontro diretto disputato nella stagione.")
        return
    for game in matches.itertuples(index=False):
        st.markdown(
            '<div class="ap33-h2h">'
            f'<div><div class="ap33-h2h-team">{html.escape(str(game.Casa))}</div>'
            '<div class="ap33-h2h-meta">CASA</div></div>'
            f'<div><div class="ap33-h2h-score">{int(game.Punti_Casa)}–{int(game.Punti_Trasferta)}</div>'
            f'<div class="ap33-vs">G{int(game.Giornata)}</div></div>'
            f'<div style="text-align:right"><div class="ap33-h2h-team">{html.escape(str(game.Trasferta))}</div>'
            '<div class="ap33-h2h-meta">OSPITE</div></div></div>',
            unsafe_allow_html=True,
        )


def _compare(team: str, girone: str, board: list[dict], ratings: dict,
             played: pd.DataFrame, palette_getter, logo_getter,
             rating_initial: float) -> None:
    _heading("Sfida statistica", "Due squadre dello stesso girone, indicatore per indicatore.",
             "03 / Matchup", "HEAD TO HEAD")
    others = [r["squadra"] for r in board if r["squadra"] != team]
    if not others:
        st.info("Nessuna squadra avversaria disponibile.")
        return
    opponent = st.selectbox("Seleziona l'avversaria", options=others,
                            key=f'ap33_vs_{girone}_{team}')
    table = {r["squadra"]: r for r in board}
    a, b = table.get(team, {}), table.get(opponent, {})
    col_a = _palette_color(palette_getter(team))
    col_b = _palette_color(palette_getter(opponent))
    lcol, midcol, rcol = st.columns([4, 1, 4], gap="small", vertical_alignment="center")
    with lcol:
        _team_summary(team, a, float(ratings.get(team, rating_initial)), col_a, logo_getter)
    with midcol:
        st.markdown('<div class="ap33-vs" style="font-size:20px">VS</div>', unsafe_allow_html=True)
    with rcol:
        _team_summary(opponent, b, float(ratings.get(opponent, rating_initial)), col_b, logo_getter)
    st.markdown("#### Indicatori a confronto")
    played_a = int(a.get("p", 0))
    played_b = int(b.get("p", 0))
    _duel("Power Rating Elo", ratings.get(team, rating_initial),
          ratings.get(opponent, rating_initial), col_a, col_b, decimals=0)
    _duel("Punti in classifica", a.get("pts", 0), b.get("pts", 0), col_a, col_b, decimals=0)
    if played_a and played_b:
        _duel("Vittorie (%)", 100 * a.get("w", 0) / played_a,
              100 * b.get("w", 0) / played_b, col_a, col_b, "%")
        _duel("Media punti segnati", a.get("pf_g", 0), b.get("pf_g", 0), col_a, col_b)
        _duel("Media punti subiti (meno è meglio)", a.get("ps_g", 0),
              b.get("ps_g", 0), col_a, col_b)
    else:
        st.caption("Le medie e le percentuali richiedono almeno una partita disputata da entrambe le squadre.")
    _head_to_head(team, opponent, played)
    st.caption("Il Rating Elo è relativo al girone: questo confronto non garantisce l'esito di una partita.")


def render_team_analytics(team: str, girone: str, board: list[dict], ratings: dict,
                          history: list[dict], home: dict, away: dict,
                          played: pd.DataFrame, palette_getter, logo_getter,
                          rating_initial: float) -> None:
    """Display-only: keep all numerical calculations in the original app.py."""
    st.markdown(STYLE, unsafe_allow_html=True)
    record = next((r for r in board if r["squadra"] == team), {})
    games = int(record.get("p", 0))
    rating = float(ratings.get(team, rating_initial))
    accent = _palette_color(palette_getter(team))
    recent = record.get("streak_events", [])[-5:]
    chips = " ".join("V" if event.get("res") == "W" else "S" for event in recent) if recent else "—"
    st.markdown(
        f'<div class="ap33-header" style="border-left:4px solid {accent}">'
        '<div class="ap33-kicker">DR2 Analytics / Team Performance Lab</div>'
        '<div class="ap33-title">Numeri, forma e confronti</div>'
        '<div class="ap33-description">Trend di classifica, rendimento per campo e matchup '
        'con le squadre del girone: una lettura immediata della stagione.</div></div>',
        unsafe_allow_html=True,
    )
    kpis = [
        ("Attacco / gara", _fmt(record.get("pf_g")) if games else "—", "Punti segnati"),
        ("Difesa / gara", _fmt(record.get("ps_g")) if games else "—", "Punti concessi"),
        ("Power Rating", _fmt(rating), "Elo nel girone"),
        ("Ultime cinque", chips, "V = vinta · S = persa"),
    ]
    st.markdown(
        '<div class="ap33-kpis">' + ''.join(
            '<div class="ap33-kpi">'
            f'<div class="ap33-kpi-label">{html.escape(label)}</div>'
            f'<div class="ap33-kpi-number" style="font-size:{18 if label == "Ultime cinque" else 26}px">{html.escape(value)}</div>'
            f'<div class="ap33-kpi-note">{html.escape(note)}</div></div>'
            for label, value, note in kpis
        ) + '</div>', unsafe_allow_html=True,
    )
    progress, venue, versus = st.tabs(
        ["📈 Trend classifica", "🏠 Casa / Trasferta", "⚔️ Confronto squadre"]
    )
    with progress:
        _trend(team, girone, history, accent, len(board))
    with venue:
        _venues(home, away, accent)
    with versus:
        _compare(team, girone, board, ratings, played,
                 palette_getter, logo_getter, rating_initial)

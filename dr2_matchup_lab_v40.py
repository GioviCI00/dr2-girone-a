"""DR2 Puglia v40 — Matchup Lab.

Confronti esclusivamente intra-girone e calcoli in sola lettura.
Le percentuali derivano dal modello Elo corrente (non calibrato): non sono quote.
"""
from __future__ import annotations

import html
import math
from typing import Any

import pandas as pd
import streamlit as st

HOME_ADVANTAGE_ELO = 50.0
ELO_SCALE = 400.0

STYLE = """
<style>
.ml40-hero{background:radial-gradient(circle at 50% -50%,rgba(56,189,248,.17),transparent 65%),linear-gradient(125deg,#142c48,#0a192d);
    border:1px solid #335575;border-radius:20px;padding:22px;margin:12px 0 17px;color:#eff8ff}
.ml40-kicker{font-size:10px;font-weight:900;color:#89d4ff;text-transform:uppercase;letter-spacing:1.3px}
.ml40-heading{font-size:clamp(23px,3vw,32px);font-weight:950;margin:5px 0 7px}
.ml40-note{font-size:12px;color:#b1c9df;line-height:1.65}
.ml40-vs{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:12px;
    background:#0b1c31;border:1px solid #2e4a68;border-radius:17px;padding:17px;margin:13px 0}
.ml40-name{font-weight:900;font-size:clamp(15px,2vw,20px);color:#fff;overflow-wrap:anywhere;line-height:1.2}
.ml40-sub{font-size:11px;color:#a8c3d9;margin-top:8px}
.ml40-center{font-weight:950;font-size:25px;color:#f5c46a;text-align:center}
.ml40-teamright{text-align:right}
.ml40-prob{display:flex;height:21px;border-radius:100px;overflow:hidden;border:1px solid #365170;background:#233951;margin:13px 0}
.ml40-home{background:linear-gradient(90deg,#2177d4,#4bb6f6)}
.ml40-away{background:linear-gradient(90deg,#f3ae5a,#c77b36)}
.ml40-odds{display:flex;justify-content:space-between;font-size:clamp(19px,2.4vw,27px);font-weight:950;color:#eff8ff}
.ml40-card{background:#10243a;border:1px solid #2b4662;border-radius:13px;padding:12px 15px;margin-bottom:8px}
.ml40-label{font-size:11px;color:#aac6dc;font-weight:800;letter-spacing:.3px}
.ml40-row{display:flex;justify-content:space-between;align-items:center;gap:14px;margin-top:5px}
.ml40-val{font-size:19px;color:#fff;font-weight:950}
.ml40-tag{font-size:11px;color:#94b1c9}
.ml40-form{font-size:15px;letter-spacing:4px;font-weight:900;margin:6px 0}
@media(max-width:640px){
.ml40-hero{padding:16px}.ml40-vs{padding:12px;gap:7px}.ml40-center{font-size:18px}
.ml40-name{font-size:14px}.ml40-val{font-size:16px}
}
</style>
"""


def expected_home_win(rating_home: Any, rating_away: Any) -> float:
    """Stessa formula usata dal rating v39/v40: +50 Elo casa, scala 400."""
    try:
        h = float(rating_home)
        a = float(rating_away)
        if not (math.isfinite(h) and math.isfinite(a)):
            raise ValueError("Invalid Elo")
    except (ValueError, TypeError):
        h = a = 1500.0
    exponent = max(-8.0, min(8.0, (h + HOME_ADVANTAGE_ELO - a) / ELO_SCALE))
    return 1.0 / (1.0 + 10.0 ** (-exponent))


def _played(games_df: pd.DataFrame, group: str) -> pd.DataFrame:
    rows = games_df.loc[
        (games_df["Girone"].astype(str) == group)
        & games_df["Stato"].astype(str).str.strip().str.casefold().eq("giocata")
    ].copy()
    if rows.empty:
        return rows
    rows["Punti_Casa"] = pd.to_numeric(rows["Punti_Casa"], errors="coerce")
    rows["Punti_Trasferta"] = pd.to_numeric(rows["Punti_Trasferta"], errors="coerce")
    rows = rows.dropna(subset=["Punti_Casa", "Punti_Trasferta"])
    rows = rows.loc[rows["Punti_Casa"] != rows["Punti_Trasferta"]]
    return rows.sort_values(["Giornata", "ID_Partita"])


def upcoming(games_df: pd.DataFrame, group: str) -> pd.DataFrame:
    """Fixtures non ancora giocate, inclusi anticipi/posticipi."""
    rows = games_df.loc[
        (games_df["Girone"].astype(str) == group)
        & ~games_df["Stato"].astype(str).str.strip().str.casefold().eq("giocata")
    ].copy()
    return rows.sort_values(["Giornata", "ID_Partita"])


def recent_form(played: pd.DataFrame, team: str, limit: int = 5) -> list[dict]:
    selected = played.loc[(played["Casa"] == team) | (played["Trasferta"] == team)]
    events = []
    for _, g in selected.tail(limit).iterrows():
        at_home = str(g["Casa"]) == team
        scored = int(g["Punti_Casa"] if at_home else g["Punti_Trasferta"])
        conceded = int(g["Punti_Trasferta"] if at_home else g["Punti_Casa"])
        events.append({
            "result": "V" if scored > conceded else "S",
            "pf": scored, "ps": conceded,
            "opponent": str(g["Trasferta"] if at_home else g["Casa"]),
            "id": str(g["ID_Partita"]),
            "home": at_home,
        })
    return events


def previous_meetings(played: pd.DataFrame, home: str, away: str) -> list[dict]:
    selected = played.loc[
        ((played["Casa"] == home) & (played["Trasferta"] == away))
        | ((played["Casa"] == away) & (played["Trasferta"] == home))
    ]
    return [{
        "id": str(g["ID_Partita"]),
        "round": int(g["Giornata"]),
        "date": str(g["Data"]),
        "home": str(g["Casa"]), "away": str(g["Trasferta"]),
        "score": f'{int(g["Punti_Casa"])}–{int(g["Punti_Trasferta"])}',
        "winner": str(g["Casa"] if g["Punti_Casa"] > g["Punti_Trasferta"] else g["Trasferta"]),
    } for _, g in selected.iterrows()]


def _num(value: Any, decimals: int = 1, plus: bool = False) -> str:
    try:
        value = float(value)
        if not math.isfinite(value):
            return "—"
    except (ValueError, TypeError):
        return "—"
    return f"{value:+.{decimals}f}" if plus else f"{value:.{decimals}f}"


def _safe(txt: Any) -> str:
    return html.escape(str(txt), quote=True)


def _badge(name: str, rec: dict, rating: float, left: bool) -> str:
    side = "" if left else " ml40-teamright"
    place = f'#{rec["Posizione"]} · ' if rec else ""
    played = f'{rec["V"]}V–{rec["S"]}S in {rec["G"]} gare' if rec else "Nessuna gara"
    return (
        f'<div class="{side.strip()}"><div class="ml40-name">{_safe(name)}</div>'
        f'<div class="ml40-sub">{_safe(place + played)} · Elo {_num(rating)}</div></div>'
    )


def _duel(label: str, left: str, right: str, note: str = "") -> None:
    st.markdown(
        f'<div class="ml40-card"><div class="ml40-label">{_safe(label)}</div>'
        f'<div class="ml40-row"><span class="ml40-val">{_safe(left)}</span>'
        f'<span class="ml40-tag">{_safe(note)}</span>'
        f'<span class="ml40-val">{_safe(right)}</span></div></div>',
        unsafe_allow_html=True,
    )


def _form_html(events: list[dict]) -> str:
    if not events:
        return "—"
    return " ".join(
        f'<span style="color:{"#65e0a1" if g["result"]=="V" else "#ff9ba7"}">'
        f'{g["result"]}</span>' for g in events
    )


def _go_team(team: str, key: str) -> None:
    if st.button("Apri scheda squadra", key=key, use_container_width=True):
        st.query_params.clear()
        st.query_params["team"] = team
        st.rerun()


def _go_match(mid: str, key: str) -> None:
    if st.button("Apri pagina partita", key=key, use_container_width=True):
        st.query_params.clear()
        st.query_params["match"] = mid
        st.rerun()


def render_matchup_lab(
    games_df: pd.DataFrame,
    boards: dict[str, list[dict]],
    rating_data: dict,
    scope: str,
    logo_getter=None,
) -> None:
    """Confronto visuale universale per una gara in calendario o una coppia scelta."""
    st.markdown(STYLE, unsafe_allow_html=True)
    st.markdown(
        '<div class="ml40-hero"><div class="ml40-kicker">Stats Center · Power Intelligence</div>'
        '<div class="ml40-heading">⚔️ Matchup Lab</div>'
        '<div class="ml40-note">Analisi testa a testa per le squadre dello stesso girone: '
        'Rating Elo, forma recente, rendimento offensivo e difensivo, scontri diretti '
        'e probabilità indicative.</div></div>',
        unsafe_allow_html=True,
    )
    groups = sorted(boards) if scope == "Tutti i gironi" else [scope]
    if not groups:
        st.info("Nessun girone disponibile.")
        return
    group = st.selectbox("Girone del confronto", groups, key="ml40_group")
    board = boards.get(group, [])
    teams = [r["squadra"] for r in board]
    if len(teams) < 2:
        st.info("Servono almeno due squadre per un confronto.")
        return

    fixtures = upcoming(games_df, group)
    modes = ["Dal calendario", "Confronto libero"] if not fixtures.empty else ["Confronto libero"]
    mode = st.radio("Tipo di confronto", modes, horizontal=True, key="ml40_mode")

    fixture_id = None
    fixture_note = "Simulazione personalizzata · squadre dello stesso girone"
    if mode == "Dal calendario":
        entries = list(fixtures.itertuples(index=False))
        labels = [
            f"G{int(g.Giornata):02d} · {g.Casa} vs {g.Trasferta} · {g.Data}"
            for g in entries
        ]
        selected_idx = st.selectbox(
            "Seleziona un incontro da disputare",
            range(len(entries)), format_func=lambda i: labels[i], key="ml40_fixture",
        )
        match = entries[selected_idx]
        home, away = str(match.Casa), str(match.Trasferta)
        fixture_id = str(match.ID_Partita)
        fixture_note = f"Giornata {int(match.Giornata)} · {match.Data} · Da giocare"
    else:
        a, b = st.columns(2, gap="small")
        with a:
            home = st.selectbox("Squadra di casa", teams, key="ml40_home")
        with b:
            away = st.selectbox(
                "Squadra in trasferta",
                [team for team in teams if team != home],
                key="ml40_away",
            )

    if home == away or home not in teams or away not in teams:
        st.warning("Seleziona due squadre differenti dello stesso girone.")
        return
    by_name = {r["squadra"]: {**r, "Posizione": pos} for pos, r in enumerate(board, 1)}
    ratings = rating_data.get("ratings", {})
    rating_home, rating_away = float(ratings.get(home, 1500.0)), float(ratings.get(away, 1500.0))
    prob_home = expected_home_win(rating_home, rating_away)
    prob_away = 1.0 - prob_home

    st.caption(f"{group} · {fixture_note}")
    st.markdown(
        '<div class="ml40-vs">'
        + _badge(home, by_name.get(home, {}), rating_home, True)
        + '<div class="ml40-center">VS</div>'
        + _badge(away, by_name.get(away, {}), rating_away, False)
        + '</div>', unsafe_allow_html=True,
    )
    if logo_getter:
        left, middle, right = st.columns([1, 2, 1], vertical_alignment="center")
        with left:
            src = logo_getter(home)
            if src:
                st.image(src[0] if isinstance(src, tuple) else src, width=65)
        with right:
            src = logo_getter(away)
            if src:
                st.image(src[0] if isinstance(src, tuple) else src, width=65)

    st.markdown("#### Probabilità teorica Elo")
    st.markdown(
        f'<div class="ml40-odds"><span>{prob_home:.1%}</span>'
        f'<span>{prob_away:.1%}</span></div>'
        f'<div class="ml40-prob"><span class="ml40-home" style="width:{prob_home*100:.3f}%"></span>'
        f'<span class="ml40-away" style="width:{prob_away*100:.3f}%"></span></div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Stima teorica basata sul Rating Elo attuale: bonus casa +50 punti e scala 400. "
        "Non è una probabilità calibrata su dati storici, né un pronostico certo. "
        "Il confronto non modifica risultati, classifica o Power Rating."
    )

    home_row = by_name.get(home, {})
    away_row = by_name.get(away, {})
    played = _played(games_df, group)
    form_home, form_away = recent_form(played, home), recent_form(played, away)
    meetings = previous_meetings(played, home, away)
    win_ratio = lambda row: (100.0 * row["w"] / row["p"]) if row.get("p") else None

    st.markdown("#### Confronto statistico")
    _duel("Rating Elo", _num(rating_home), _num(rating_away), "Power Rating")
    _duel("Vittorie / gare", f'{home_row.get("w",0)} / {home_row.get("p",0)}',
          f'{away_row.get("w",0)} / {away_row.get("p",0)}', "Stagione")
    _duel("Percentuale vittorie", _num(win_ratio(home_row))+"%" if home_row.get("p") else "—",
          _num(win_ratio(away_row))+"%" if away_row.get("p") else "—")
    _duel("Attacco · punti a partita", _num(home_row.get("pf_g")) if home_row.get("p") else "—",
          _num(away_row.get("pf_g")) if away_row.get("p") else "—")
    _duel("Difesa · punti concessi a partita", _num(home_row.get("ps_g")) if home_row.get("p") else "—",
          _num(away_row.get("ps_g")) if away_row.get("p") else "—", "Meno è meglio")
    _duel("Differenziale medio", _num(home_row.get("diff",0)/home_row["p"],plus=True)
          if home_row.get("p") else "—",
          _num(away_row.get("diff",0)/away_row["p"],plus=True)
          if away_row.get("p") else "—", "Punti / gara")
    _duel("Record in casa / trasferta",
          f'{home_row.get("home_w",0)}V–{home_row.get("home_l",0)}S',
          f'{away_row.get("away_w",0)}V–{away_row.get("away_l",0)}S',
          "Casa prima · trasferta seconda")

    c1, c2 = st.columns(2, gap="small")
    with c1:
        st.markdown(f"**Ultime {len(form_home)} · {_safe(home)}**")
        st.markdown(
            f'<div class="ml40-card"><div class="ml40-form">{_form_html(form_home)}</div>'
            '<div class="ml40-tag">Dal meno recente al più recente</div></div>',
            unsafe_allow_html=True,
        )
        _go_team(home, "ml40_team_home")
    with c2:
        st.markdown(f"**Ultime {len(form_away)} · {_safe(away)}**")
        st.markdown(
            f'<div class="ml40-card"><div class="ml40-form">{_form_html(form_away)}</div>'
            '<div class="ml40-tag">Dal meno recente al più recente</div></div>',
            unsafe_allow_html=True,
        )
        _go_team(away, "ml40_team_away")

    st.markdown("#### Scontri diretti registrati")
    if not meetings:
        st.info("Nessuno scontro diretto concluso disponibile nella stagione.")
    else:
        wins_home = sum(m["winner"] == home for m in meetings)
        st.caption(
            f"{len(meetings)} gare · {home}: {wins_home} vittorie · "
            f"{away}: {len(meetings)-wins_home} vittorie"
        )
        for i, m in enumerate(reversed(meetings)):
            with st.container(border=True):
                x, y = st.columns([4, 1.2], vertical_alignment="center")
                with x:
                    st.markdown(
                        f'**G{m["round"]:02d} · {_safe(m["home"])} {m["score"]} '
                        f'{_safe(m["away"])}**'
                    )
                    st.caption(m["date"])
                with y:
                    _go_match(m["id"], f"ml40_h2h_{i}")
    if fixture_id:
        _go_match(fixture_id, "ml40_upcoming_page")

    st.caption(
        "Confronti ammessi soltanto all'interno dello stesso girone. "
        "I dati mancanti vengono mostrati come «—»; i dati delle partite restano invariati."
    )


def test_matchup_lab() -> bool:
    data = pd.DataFrame([
        {"Girone":"Girone A","Giornata":1,"ID_Partita":"1","Casa":"A",
         "Trasferta":"B","Stato":"Giocata","Punti_Casa":70,"Punti_Trasferta":60,"Data":"01/11"},
        {"Girone":"Girone A","Giornata":2,"ID_Partita":"2","Casa":"B",
         "Trasferta":"A","Stato":"Giocata","Punti_Casa":80,"Punti_Trasferta":50,"Data":"08/11"},
        {"Girone":"Girone A","Giornata":3,"ID_Partita":"3","Casa":"A",
         "Trasferta":"C","Stato":"Da giocare","Punti_Casa":0,"Punti_Trasferta":0,"Data":"15/11"},
        {"Girone":"Girone B","Giornata":1,"ID_Partita":"4","Casa":"X",
         "Trasferta":"Y","Stato":"Giocata","Punti_Casa":99,"Punti_Trasferta":80,"Data":"01/11"},
    ])
    games = _played(data, "Girone A")
    assert len(games) == 2
    assert len(upcoming(data, "Girone A")) == 1
    assert len(previous_meetings(games, "A", "B")) == 2
    assert [g["result"] for g in recent_form(games, "A")] == ["V", "S"]
    assert abs(expected_home_win(1500, 1500) - 0.571463) < 0.00001
    assert expected_home_win(1600, 1500) > expected_home_win(1500, 1500)
    assert abs(expected_home_win(1500, 1600) + expected_home_win(1600, 1500) - 1) > 0.001
    return True


if __name__ == "__main__":
    assert test_matchup_lab()
    print("Matchup Lab v40: test logica OK")

"""DR2 Puglia v41 — Power Forecast, previsione probabilistica della regular season.

Simulazioni Monte Carlo in sola lettura, con rating Elo congelato al momento
della simulazione. La qualifica segue la formula CU 95 2026/27:
prime -> DR1 diretta, seconde + migliore terza -> playoff, 8e-11e -> playout.

I punteggi FUTURI sono sintetici e utilizzati *solo* per sciogliere parità
simulative. Non costituiscono previsioni di risultato né vengono salvati.
Il criterio della parità interna riproduce quello corrente del sito:
punti degli scontri diretti -> differenza canestri generale -> nome.
"""
from __future__ import annotations

import hashlib
import html
import math
import random
from collections import defaultdict
from typing import Any

import pandas as pd
import streamlit as st

from dr2_postseason_core import GROUPS
from dr2_matchup_lab_v40 import expected_home_win

SCENARIOS = {
    "Elo standard": (1.0, "Le probabilità Elo hanno lo stesso peso del Matchup Lab."),
    "Più equilibrio": (0.65, "Riduce le differenze di forza: più risultati a sorpresa."),
    "Favoriti più forti": (1.4, "Amplifica le differenze di forza: meno risultati a sorpresa."),
}

CSS = """
<style>
.pf41-hero{background:radial-gradient(circle at 90% 0%,rgba(38,189,248,.18),transparent 50%),
    linear-gradient(120deg,#132e4c,#0c192b);border:1px solid #335575;
    border-radius:20px;padding:24px;margin:12px 0 17px;color:#eff8ff}
.pf41-kicker{font-size:10px;font-weight:900;letter-spacing:1.55px;color:#78d5ff;text-transform:uppercase}
.pf41-title{font-size:clamp(23px,3vw,34px);font-weight:950;margin:5px 0 6px}
.pf41-sub{font-size:12px;color:#aac7df;line-height:1.65}
.pf41-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:12px 0 19px}
.pf41-card{background:linear-gradient(140deg,#172e4a,#0d1d32);border:1px solid #304b68;
    border-radius:14px;padding:16px}
.pf41-label{font-size:10px;text-transform:uppercase;letter-spacing:.8px;font-weight:900;color:#9ac8e9}
.pf41-num{font-size:clamp(23px,3vw,32px);font-weight:950;color:#fff;margin:3px 0}
.pf41-note{font-size:10px;color:#aac1d5}
.pf41-focus{background:#10263e;border:1px solid #31516b;border-radius:16px;padding:18px;margin:12px 0}
.pf41-focus-name{font-size:19px;color:#f8fbff;font-weight:900;overflow-wrap:anywhere}
.pf41-focus-desc{font-size:11px;color:#a7c3d9;margin-top:3px}
@media(max-width:680px){.pf41-hero{padding:16px}.pf41-grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
.pf41-card{padding:10px}.pf41-label{font-size:9px}.pf41-num{font-size:21px}}
</style>
"""


def _played(row: dict) -> bool:
    return str(row.get("Stato", "")).strip().casefold() == "giocata"


def _int(value: Any, default: int = 0) -> int:
    try:
        v = float(value)
        return int(v) if math.isfinite(v) else default
    except (ValueError, TypeError):
        return default


def _safe(value: Any) -> str:
    return html.escape(str(value), quote=True)


def scenario_probability(home_rating: float, away_rating: float, strength: float) -> float:
    """Rescale the log odds around 0.5; default exactly matches Matchup Lab."""
    p = max(1e-8, min(1.0 - 1e-8, expected_home_win(home_rating, away_rating)))
    odds = math.log(p / (1.0 - p)) * float(strength)
    return 1.0 / (1.0 + math.exp(-max(-20, min(20, odds))))


def _build_inputs(games_df: pd.DataFrame, boards: dict, ratings: dict) -> dict:
    """Compact snapshot from original real schedule and official site standings."""
    if set(GROUPS) - set(boards):
        raise ValueError("Non sono disponibili tutti i tre gironi.")
    rows = games_df.to_dict(orient="records")
    result: dict[str, dict] = {}
    seen_ids: set[str] = set()
    for group in GROUPS:
        board = boards[group]
        if len(board) != 11 or len({str(t["squadra"]) for t in board}) != 11:
            raise ValueError(f"{group}: occorrono 11 squadre distinte.")
        teams = {str(r["squadra"]): {
            "pts": _int(r.get("pts")), "pf": _int(r.get("pf")),
            "ps": _int(r.get("ps")), "w": _int(r.get("w")), "p": _int(r.get("p")),
            "rating": float(ratings.get(r["squadra"], 1500)),
            "pos": rank,
        } for rank, r in enumerate(board, 1)}
        finished, pending, calendar_counts = [], [], defaultdict(int)
        for row in rows:
            if str(row.get("Girone", "")) != group:
                continue
            mid = str(row.get("ID_Partita", ""))
            home, away = str(row.get("Casa", "")), str(row.get("Trasferta", ""))
            if not mid or mid in seen_ids:
                raise ValueError(f"ID partita mancante o duplicato: {mid}")
            seen_ids.add(mid)
            if home not in teams or away not in teams or home == away:
                raise ValueError(f"{group}: incontro con squadra sconosciuta: {home} - {away}")
            calendar_counts[home] += 1
            calendar_counts[away] += 1
            if _played(row):
                hs = _int(row.get("Punti_Casa"), -1)
                aw = _int(row.get("Punti_Trasferta"), -1)
                if hs < 0 or aw < 0 or hs == aw:
                    raise ValueError(f"Partita conclusa con punteggio non valido: {mid}")
                finished.append((home, away, hs, aw))
            else:
                pending.append((home, away, mid))
        avg = (
            sum(t["pf"] for t in teams.values())
            / max(1, sum(t["p"] for t in teams.values()))
        )
        result[group] = {
            "teams": teams,
            "finished": finished,
            "pending": pending,
            "calendar_counts": dict(calendar_counts),
            "baseline": max(50.0, min(100.0, avg if sum(t["p"] for t in teams.values()) else 68.0)),
        }
    return result


def _sample_score(rng: random.Random, average: float, home_wins: bool) -> tuple[int, int]:
    """Synthetic scores solely for estimated tiebreakers; never displayed as predicted."""
    center = max(48, min(104, round(rng.gauss(average, 8.0))))
    margin = max(1, min(32, round(abs(rng.gauss(9.0, 6.0)))))
    winner = max(41, min(130, center + round(margin / 2)))
    loser = max(35, winner - margin)
    return (winner, loser) if home_wins else (loser, winner)


def _rank_group(state: dict[str, dict], games: list[tuple]) -> list[str]:
    """Match the site's standings tiebreak: H2H points among tied, then total diff."""
    points_groups = defaultdict(list)
    for name, row in state.items():
        points_groups[row["pts"]].append(name)
    ordered: list[str] = []
    for points in sorted(points_groups, reverse=True):
        tied = points_groups[points]
        if len(tied) == 1:
            ordered.extend(tied)
            continue
        tied_set = set(tied)
        h2h_points = {name: 0 for name in tied}
        for h, a, hs, aw in games:
            if h in tied_set and a in tied_set:
                h2h_points[h if hs > aw else a] += 2
        ordered.extend(sorted(tied, key=lambda n: (
            -h2h_points[n],
            -(state[n]["pf"] - state[n]["ps"]),
            n,
        )))
    return ordered


def _forecast_once(inputs: dict, strength: float, rng: random.Random) -> dict:
    by_group = {}
    for group in GROUPS:
        snapshot = inputs[group]
        state = {name: {
            "pts": t["pts"], "pf": t["pf"], "ps": t["ps"],
            "w": t["w"], "p": t["p"],
        } for name, t in snapshot["teams"].items()}
        all_games = list(snapshot["finished"])
        for home, away, _ in snapshot["pending"]:
            h, a = snapshot["teams"][home], snapshot["teams"][away]
            chance = scenario_probability(h["rating"], a["rating"], strength)
            home_wins = rng.random() < chance
            hs, aw = _sample_score(rng, snapshot["baseline"], home_wins)
            all_games.append((home, away, hs, aw))
            state[home]["pf"] += hs
            state[home]["ps"] += aw
            state[away]["pf"] += aw
            state[away]["ps"] += hs
            state[home]["p"] += 1
            state[away]["p"] += 1
            winner = home if home_wins else away
            state[winner]["pts"] += 2
            state[winner]["w"] += 1
        by_group[group] = {
            "order": _rank_group(state, all_games),
            "state": state,
        }
    return by_group


def simulate_forecast(
    games_df: pd.DataFrame,
    boards: dict[str, list[dict]],
    ratings: dict[str, float],
    trials: int = 500,
    scenario: str = "Elo standard",
    seed: int = 202641,
) -> dict:
    """Pure Monte Carlo calculation with reproducible RNG and no data mutation."""
    if scenario not in SCENARIOS:
        raise ValueError("Scenario non riconosciuto.")
    trials = int(trials)
    if not (1 <= trials <= 5000):
        raise ValueError("Numero simulazioni fuori intervallo.")
    inputs = _build_inputs(games_df, boards, ratings)
    rng = random.Random(seed)
    strength = SCENARIOS[scenario][0]
    counters = {
        group: {
            name: {
                "direct": 0.0, "playoff": 0.0, "best_third": 0.0,
                "playout": 0.0, "sum_rank": 0.0, "sum_pts": 0.0,
                "rank_bins": [0] * 11,
            } for name in inputs[group]["teams"]
        } for group in GROUPS
    }
    for _ in range(trials):
        scenario_result = _forecast_once(inputs, strength, rng)
        thirds = []
        for group in GROUPS:
            result = scenario_result[group]
            rank = result["order"]
            for pos, name in enumerate(rank, 1):
                row = counters[group][name]
                row["rank_bins"][pos - 1] += 1
                row["sum_rank"] += pos
                row["sum_pts"] += result["state"][name]["pts"]
                if pos == 1:
                    row["direct"] += 1
                if pos == 2:
                    row["playoff"] += 1
                if pos >= 8:
                    row["playout"] += 1
            third = rank[2]
            third_stats = result["state"][third]
            thirds.append((group, third, (
                third_stats["pts"],
                third_stats["pf"] - third_stats["ps"],
                third_stats["pf"],
            )))
        # Cross-group best-third: points -> differential -> PF. Perfect ties
        # are not broken alphabetically; allocate fractional chance (FIP draw).
        winning_key = max(item[2] for item in thirds)
        tied = [(g, t) for g, t, key in thirds if key == winning_key]
        share = 1.0 / len(tied)
        for group, name in tied:
            counters[group][name]["playoff"] += share
            counters[group][name]["best_third"] += share

    output = {"groups": {}, "trials": trials, "scenario": scenario}
    for group in GROUPS:
        snapshot = inputs[group]
        result = []
        for name, original in snapshot["teams"].items():
            r = counters[group][name]
            direct = 100.0 * r["direct"] / trials
            playoff = 100.0 * r["playoff"] / trials
            playout = 100.0 * r["playout"] / trials
            result.append({
                "squadra": name,
                "girone": group,
                "pos_att": original["pos"],
                "pts_att": original["pts"],
                "elo": original["rating"],
                "pos_media": r["sum_rank"] / trials,
                "pts_medi": r["sum_pts"] / trials,
                "direct": direct,
                "playoff": playoff,
                "best_third": 100.0 * r["best_third"] / trials,
                "playout": playout,
                "other": max(0.0, 100.0 - direct - playoff - playout),
                "ranks": [100.0 * c / trials for c in r["rank_bins"]],
            })
        result.sort(key=lambda t: t["pos_att"])
        incomplete = sorted(
            name for name in snapshot["teams"]
            if snapshot["calendar_counts"].get(name, 0) != 20
        )
        output["groups"][group] = {
            "rows": result,
            "pending": len(snapshot["pending"]),
            "played": len(snapshot["finished"]),
            "incomplete": incomplete,
        }
    output["games_left"] = sum(output["groups"][g]["pending"] for g in GROUPS)
    return output


def _signature(games_df, boards, ratings, trials, scenario) -> str:
    relevant = ["ID_Partita", "Girone", "Casa", "Trasferta", "Stato",
                "Punti_Casa", "Punti_Trasferta", "Giornata"]
    games = tuple(
        tuple(str(v) for v in x)
        for x in games_df[relevant].itertuples(index=False, name=None)
    )
    standings = tuple(
        (g, tuple((str(r["squadra"]), int(r.get("pts", 0)),
                   int(r.get("pf", 0)), int(r.get("ps", 0)),
                   int(r.get("w", 0)), int(r.get("p", 0))) for r in boards[g]))
        for g in GROUPS
    )
    rating = tuple(sorted((str(k), round(float(v), 4)) for k, v in ratings.items()))
    return hashlib.sha256(
        repr((games, standings, rating, trials, scenario)).encode("utf-8")
    ).hexdigest()


def _kpis(count: int, n: int, completed: int) -> None:
    data = (
        ("Gare ancora da giocare", str(count), "Nei tre gironi"),
        ("Stagioni simulate", f"{n:,}".replace(",", "."), "Calcolo Monte Carlo"),
        ("Risultati acquisiti", str(completed), "Non vengono alterati"),
    )
    st.markdown(
        '<div class="pf41-grid">' + "".join(
            f'<div class="pf41-card"><div class="pf41-label">{_safe(label)}</div>'
            f'<div class="pf41-num">{_safe(value)}</div>'
            f'<div class="pf41-note">{_safe(note)}</div></div>'
            for label, value, note in data
        ) + '</div>', unsafe_allow_html=True,
    )


def _group_table(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame([{
        "Pos. attuale": r["pos_att"],
        "Squadra": r["squadra"],
        "Elo": round(r["elo"], 1),
        "Pts attuali": r["pts_att"],
        "Pos. finale media": round(r["pos_media"], 1),
        "Pts finali medi": round(r["pts_medi"], 1),
        "DR1 diretta": round(r["direct"], 1),
        "Playoff": round(r["playoff"], 1),
        "Playout": round(r["playout"], 1),
    } for r in rows])


def _chart(rows: list[dict]) -> None:
    categories = (
        ("direct", "DR1 diretta"),
        ("playoff", "Playoff"),
        ("other", "Altre posizioni"),
        ("playout", "Playout"),
    )
    data = pd.DataFrame([
        {"Squadra": r["squadra"], "Categoria": label, "Probabilità": r[key], "Ordine": i}
        for i, r in enumerate(rows)
        for key, label in categories
    ])
    st.vega_lite_chart(data, {
        "height": max(380, 38 * len(rows)),
        "mark": {"type": "bar", "cornerRadiusEnd": 2},
        "encoding": {
            "y": {"field": "Squadra", "type": "nominal",
                  "sort": [r["squadra"] for r in rows],
                  "axis": {"title": None, "labelLimit": 180, "labelColor": "#c7daed"}},
            "x": {"field": "Probabilità", "type": "quantitative", "stack": "zero",
                  "scale": {"domain": [0, 100]},
                  "axis": {"title": "Probabilità stimata (%)", "labelColor": "#b3cde3"}},
            "color": {"field": "Categoria", "type": "nominal",
                      "scale": {"domain": [x[1] for x in categories],
                                "range": ["#56bd94", "#62a8ef", "#8796a8", "#e4a66e"]},
                      "legend": {"orient": "bottom", "labelColor": "#bed4e8"}},
            "tooltip": [{"field": "Squadra"}, {"field": "Categoria"},
                        {"field": "Probabilità", "format": ".1f"}],
            "order": {"field": "Ordine", "type": "quantitative"},
        },
        "config": {"view": {"stroke": None}},
    }, use_container_width=True)


def _focus_team(r: dict) -> None:
    st.markdown(
        '<div class="pf41-focus">'
        f'<div class="pf41-focus-name">{_safe(r["squadra"])}</div>'
        f'<div class="pf41-focus-desc">Posizione attuale #{r["pos_att"]} · '
        f'Elo {r["elo"]:.1f} · {r["pts_att"]} punti reali</div></div>',
        unsafe_allow_html=True,
    )
    a, b, c, d = st.columns(4)
    a.metric("DR1 diretta", f'{r["direct"]:.1f}%')
    b.metric("Accesso playoff", f'{r["playoff"]:.1f}%')
    c.metric("Zona playout", f'{r["playout"]:.1f}%')
    d.metric("Posizione media", f'{r["pos_media"]:.1f}°')
    st.caption(
        "Il valore «Accesso playoff» include sia il secondo posto nel proprio "
        "girone sia l'eventuale accesso come migliore terza."
    )
    st.markdown("**Distribuzione delle posizioni finali**")
    df = pd.DataFrame([
        {"Posizione": str(i), "Probabilità": prob}
        for i, prob in enumerate(r["ranks"], 1)
    ])
    st.vega_lite_chart(df, {
        "height": 205,
        "mark": {"type": "bar", "cornerRadiusTopLeft": 4,
                 "cornerRadiusTopRight": 4, "color": "#69afe9"},
        "encoding": {
            "x": {"field": "Posizione", "type": "ordinal",
                  "sort": [str(i) for i in range(1, 12)],
                  "axis": {"title": "Posizione finale"}},
            "y": {"field": "Probabilità", "type": "quantitative",
                  "axis": {"title": "Probabilità (%)"}},
            "tooltip": [{"field": "Posizione"},
                        {"field": "Probabilità", "format": ".1f"}],
        },
        "config": {"view": {"stroke": None}},
    }, use_container_width=True)
    if st.button("Visualizza scheda squadra", key="pf41_open_team"):
        st.query_params.clear()
        st.query_params["team"] = r["squadra"]
        st.rerun()


def render_power_forecast(games_df: pd.DataFrame, boards: dict, rating_data: dict) -> None:
    """Mounted under Post-season, after Playoff and Playout Lab."""
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="pf41-hero"><div class="pf41-kicker">Post-season · Elo intelligence</div>'
        '<div class="pf41-title">🔮 Power Forecast</div>'
        '<div class="pf41-sub">Simula la regular season migliaia di volte usando '
        'il calendario reale e il Rating Elo attuale. Stima le probabilità di '
        'promozione diretta, accesso ai playoff e zona playout senza salvare '
        'alcun risultato ipotetico.</div></div>', unsafe_allow_html=True,
    )
    st.caption(
        "**Formula 2026/27:** 1ª classificata di ogni girone promossa direttamente; "
        "3 seconde e migliore terza ai playoff; squadre dall'8ª all'11ª ai playout. "
        "La simulazione si ferma alla fine della stagione regolare: "
        "non predice i risultati delle serie di playoff o dei playout."
    )
    a, b = st.columns([1.2, 1], gap="medium")
    with a:
        mode = st.selectbox("Scenario probabilistico", list(SCENARIOS),
                            index=0, key="pf41_mode")
    with b:
        n = st.select_slider("Numero di stagioni simulate",
                             options=[250, 500, 1000, 2000], value=500,
                             key="pf41_trials")
    st.caption(SCENARIOS[mode][1])
    ratings = rating_data.get("ratings", {})
    from dr2_decision_lab_v51 import render_fixture_forecasts
    render_fixture_forecasts(games_df, ratings, SCENARIOS[mode][0])
    try:
        sig = _signature(games_df, boards, ratings, n, mode)
    except (KeyError, ValueError, TypeError) as exc:
        st.error(f"Impossibile preparare i dati Power Forecast: {exc}")
        return
    if st.button("▶️ Calcola Power Forecast", key="pf41_run",
                 type="primary", use_container_width=True):
        try:
            with st.spinner("Calcolo degli scenari possibili…"):
                report = simulate_forecast(games_df, boards, ratings, n, mode)
            st.session_state["pf41_report"] = report
            st.session_state["pf41_signature"] = sig
        except (ValueError, KeyError) as exc:
            st.session_state.pop("pf41_report", None)
            st.session_state.pop("pf41_signature", None)
            st.error(f"Previsione non disponibile: {exc}")
            return

    if st.session_state.get("pf41_signature") != sig:
        st.info(
            "Premi **Calcola Power Forecast** per ottenere la proiezione. "
            "Quando cambiano i risultati o le impostazioni, viene richiesta una nuova simulazione."
        )
        return
    result = st.session_state["pf41_report"]
    n_played = sum(result["groups"][g]["played"] for g in GROUPS)
    _kpis(result["games_left"], result["trials"], n_played)
    if result["games_left"] == 0:
        st.info(
            "Non risultano partite da disputare nei tre gironi: la proiezione "
            "coincide con la classifica acquisita, salvo possibili rettifiche."
        )
    for g in GROUPS:
        missing = result["groups"][g]["incomplete"]
        if missing:
            st.warning(
                f"{g}: {len(missing)} squadre non hanno 20 incontri nel calendario "
                "caricato. Le percentuali si riferiscono soltanto alle partite presenti "
                "e possono essere incomplete."
            )
    group = st.selectbox("Visualizza le previsioni del girone",
                         list(GROUPS), key="pf41_group")
    data = result["groups"][group]
    rows = data["rows"]
    st.markdown(f"### {group} · distribuzione degli scenari")
    st.caption(
        f'{data["played"]} gare concluse · {data["pending"]} gare ancora da giocare. '
        "Ogni barra mostra la ripartizione delle possibilità di fine stagione."
    )
    _chart(rows)
    st.markdown("#### Tabella completa delle probabilità")
    st.dataframe(
        _group_table(rows), hide_index=True, use_container_width=True,
        column_config={
            "DR1 diretta": st.column_config.ProgressColumn(
                "DR1 diretta (%)", min_value=0, max_value=100, format="%.1f%%"),
            "Playoff": st.column_config.ProgressColumn(
                "Playoff (%)", min_value=0, max_value=100, format="%.1f%%"),
            "Playout": st.column_config.ProgressColumn(
                "Playout (%)", min_value=0, max_value=100, format="%.1f%%"),
        },
    )
    choice = st.selectbox("Approfondisci una squadra",
                          [r["squadra"] for r in rows], key="pf41_team")
    selected = next(r for r in rows if r["squadra"] == choice)
    _focus_team(selected)
    regional = pd.concat(
        [_group_table(result["groups"][g]["rows"]).assign(Girone=g)
         for g in GROUPS], ignore_index=True
    )
    st.download_button(
        "Scarica previsione completa (CSV)",
        data=regional.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        file_name="DR2_Puglia_Power_Forecast_v41.csv",
        mime="text/csv", use_container_width=True, key="pf41_download",
    )
    st.caption(
        "**Metodo:** il Rating Elo è quello attuale (invariato durante la "
        "simulazione), con bonus casa di +50 Elo come nel Matchup Lab. "
        "Ogni incontro non disputato viene estratto in base alla probabilità "
        "teorica Elo. Per le parità sono generati punteggi sintetici, "
        "usati esclusivamente per determinare l'ordine: scontri diretti, "
        "differenza canestri e criteri intergirone (punti, differenza, punti fatti). "
        "In caso di perfetta parità fra migliori terze, la quota viene "
        "suddivisa, non assegnata arbitrariamente. Le percentuali sono "
        "stime del modello, non certezze o classifiche ufficiali. "
        "Modifiche ai dati e alle decisioni federali possono alterarle."
    )


def test_power_forecast() -> bool:
    """Deterministic regression: exact qualification slot counts, no mutations."""
    groups = {}
    matches = []
    for gi, group in enumerate(GROUPS):
        groups[group] = [{
            "squadra": f"T{gi}_{i}", "p": 0, "w": 0, "l": 0,
            "pts": 0, "pf": 0, "ps": 0, "diff": 0,
        } for i in range(11)]
        for idx in range(5):
            matches.append({
                "ID_Partita": f"{gi}_{idx}", "Girone": group,
                "Casa": f"T{gi}_{2*idx}", "Trasferta": f"T{gi}_{2*idx+1}",
                "Punti_Casa": 0, "Punti_Trasferta": 0,
                "Stato": "Da giocare", "Giornata": 1, "Data": "10/11/2026",
            })
    df = pd.DataFrame(matches)
    original = df.copy(deep=True)
    ratings = {t["squadra"]: 1500 for group in groups.values() for t in group}
    assert abs(scenario_probability(1500, 1500, 1) -
               expected_home_win(1500, 1500)) < 1e-12
    a = simulate_forecast(df, groups, ratings, trials=60, seed=13)
    b = simulate_forecast(df, groups, ratings, trials=60, seed=13)
    assert a == b
    assert df.equals(original)
    assert a["games_left"] == 15
    all_rows = [r for g in GROUPS for r in a["groups"][g]["rows"]]
    close = lambda val, target: abs(val - target) < 1e-7
    assert close(sum(r["direct"] for r in all_rows), 300.0)
    assert close(sum(r["playoff"] for r in all_rows), 400.0)
    assert close(sum(r["best_third"] for r in all_rows), 100.0)
    assert close(sum(r["playout"] for r in all_rows), 1200.0)
    for r in all_rows:
        assert close(sum(r["ranks"]), 100.0)
        assert close(r["direct"]+r["playoff"]+r["playout"]+r["other"], 100.0)
        assert 1.0 <= r["pos_media"] <= 11.0
    # Tests on H2H ordering: one point tie but direct result decides.
    state = {"A": {"pts": 2, "pf": 70, "ps": 80},
             "B": {"pts": 2, "pf": 60, "ps": 50}}
    assert _rank_group(state, [("A", "B", 70, 60)])[0] == "A"
    # If played games exhaust schedule, ranking should no longer vary.
    fixture = df.copy(deep=True)
    fixture["Stato"] = "Giocata"
    fixture["Punti_Casa"] = 70
    fixture["Punti_Trasferta"] = 60
    final_groups = {}
    for g in GROUPS:
        final_groups[g] = []
        for row in groups[g]:
            rec = dict(row)
            name = rec["squadra"]
            wins = sum(r["Casa"] == name for _, r in fixture.iterrows())
            losses = sum(r["Trasferta"] == name for _, r in fixture.iterrows())
            rec.update(p=wins+losses, w=wins, l=losses,
                       pts=2*wins, pf=70*wins+60*losses,
                       ps=60*wins+70*losses, diff=10*(wins-losses))
            final_groups[g].append(rec)
    no_pending = simulate_forecast(fixture, final_groups, ratings, trials=10)
    assert no_pending["games_left"] == 0
    assert all(
        sum(p > 0 for p in r["ranks"]) == 1
        for g in GROUPS for r in no_pending["groups"][g]["rows"]
    )
    return True


if __name__ == "__main__":
    assert test_power_forecast()
    print("Power Forecast v41: tests OK")

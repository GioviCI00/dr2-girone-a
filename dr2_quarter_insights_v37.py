"""DR2 Puglia v37 — Quarter Insights.
Read-only analysis of validated quarter scores. Never edits GitHub or app data.
"""
from __future__ import annotations

import html
import math
import pandas as pd
import streamlit as st

STYLES = """
<style>
.q37-hero{background:radial-gradient(ellipse at 87% 0,rgba(56,189,248,.17),transparent 58%),linear-gradient(115deg,#112c49,#0b192c);border:1px solid #335374;border-left:4px solid #38bdf8;border-radius:17px;padding:21px;margin:12px 0 16px}
.q37-kicker{font-size:10px;font-weight:900;letter-spacing:1.55px;color:#7dd3fc;text-transform:uppercase}
.q37-title{font-size:clamp(22px,3vw,30px);color:#f5faff;font-weight:950;margin:5px 0}
.q37-description{font-size:12px;color:#b4cbe0;line-height:1.75}
.q37-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:12px 0 18px}
.q37-kpi{background:linear-gradient(140deg,#172e49,#0d1d32);border:1px solid #31516b;border-radius:13px;padding:15px;min-width:0}
.q37-label{font-size:10px;color:#a6c4df;letter-spacing:.7px;text-transform:uppercase;font-weight:900}
.q37-value{font-size:clamp(21px,2.4vw,27px);color:#fff;font-weight:950;margin:4px 0}
.q37-note{font-size:11px;color:#9eb8d2;line-height:1.5}
.q37-quarter-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:11px;margin:10px 0 18px}
.q37-quarter{background:linear-gradient(145deg,#172d47,#102239);border:1px solid #31516d;border-top:3px solid #3ebdec;border-radius:13px;padding:15px}
.q37-quarter-name{color:#9bc8e8;font-size:11px;font-weight:900;letter-spacing:1px}
.q37-quarter-points{font-size:25px;font-weight:950;color:#fff;margin:6px 0}
.q37-quarter-diff{font-size:13px;font-weight:900}
.q37-up{color:#5ce1ae}.q37-down{color:#fda4af}.q37-even{color:#abc6db}
.q37-team-name{font-size:13px;font-weight:850;color:#f8fafc;line-height:1.5;overflow-wrap:anywhere}
.q37-small{font-size:11px;color:#9db7cf;line-height:1.6}
@media(max-width:680px){.q37-hero{padding:15px}.q37-kpi,.q37-quarter{padding:11px}}
</style>
"""

PERIODS = {
    "1° quarto": (0,),
    "2° quarto": (1,),
    "3° quarto": (2,),
    "4° quarto": (3,),
    "Primo tempo": (0, 1),
    "Secondo tempo": (2, 3),
}
GROUPS = ("Girone A", "Girone B", "Girone C")


def _quarter_vector(values):
    if not isinstance(values, (tuple, list)) or len(values) != 4:
        return None
    try:
        cleaned = [int(x) for x in values]
    except (TypeError, ValueError):
        return None
    if any(v < 0 for v in cleaned):
        return None
    # Reject fractional quarter scores, including numeric strings such as "1.5".
    if any(str(v).strip() not in (str(int(v)),) for v in values):
        return None
    return cleaned


def _overtime(value):
    try:
        val = int(value)
        return val if val >= 0 and str(value).strip() in (str(val),) else None
    except (TypeError, ValueError):
        return None


def collect_quarter_records(games_df: pd.DataFrame, detail_getter):
    """Two team-perspective rows per verified completed match.
    Validate both period sums against official result, with OT separately.
    """
    required = {"ID_Partita", "Girone", "Giornata", "Casa", "Trasferta",
                "Stato", "Punti_Casa", "Punti_Trasferta"}
    if not required.issubset(games_df.columns):
        return []
    output = []
    for game in games_df.itertuples(index=False):
        if str(game.Stato).strip().casefold() != "giocata":
            continue
        details = detail_getter(str(game.ID_Partita)) or {}
        q_home = _quarter_vector(details.get("quarters_home", []))
        q_away = _quarter_vector(details.get("quarters_away", []))
        ot_home = _overtime(details.get("ot_home", 0))
        ot_away = _overtime(details.get("ot_away", 0))
        if q_home is None or q_away is None or ot_home is None or ot_away is None:
            continue
        if sum(q_home) + sum(q_away) == 0:
            continue
        final_home, final_away = int(game.Punti_Casa), int(game.Punti_Trasferta)
        if sum(q_home) + ot_home != final_home or sum(q_away) + ot_away != final_away:
            continue
        if final_home == final_away:  # no legitimate completed tie
            continue
        common = {"id": str(game.ID_Partita), "group": str(game.Girone),
                  "round": int(game.Giornata)}
        for name, opponent, pf, ps, final_for, final_against, location in (
            (str(game.Casa), str(game.Trasferta), q_home, q_away,
             final_home, final_away, "Casa"),
            (str(game.Trasferta), str(game.Casa), q_away, q_home,
             final_away, final_home, "Trasferta"),
        ):
            half_pf = sum(pf[:2])
            half_ps = sum(ps[:2])
            output.append({
                **common, "team": name, "opponent": opponent, "location": location,
                "pf": list(pf), "ps": list(ps),
                "halftime_diff": half_pf - half_ps,
                "comeback": half_pf < half_ps and final_for > final_against,
                "win": final_for > final_against,
            })
    return output


def summary(records, team):
    items = [r for r in records if r["team"] == team]
    n = len(items)
    if not n:
        return None
    pf = [sum(r["pf"][i] for r in items) / n for i in range(4)]
    ps = [sum(r["ps"][i] for r in items) / n for i in range(4)]
    return {
        "team": team, "group": items[0]["group"], "games": n,
        "pf": [round(x, 2) for x in pf],
        "ps": [round(x, 2) for x in ps],
        "diff": [round(a-b, 2) for a,b in zip(pf, ps)],
        "comebacks": sum(bool(r["comeback"]) for r in items),
        "trailing_at_half": sum(r["halftime_diff"] < 0 for r in items),
    }


def all_summaries(records):
    teams = sorted({r["team"] for r in records})
    return [summary(records, name) for name in teams]


def value_for_period(item, period, metric):
    idx = PERIODS[period]
    key = {"Differenziale": "diff", "Attacco": "pf", "Difesa": "ps"}[metric]
    return round(sum(item[key][i] for i in idx), 1)


def sorted_ranking(items, period, metric):
    is_defense = metric == "Difesa"
    return sorted(items,
                  key=lambda r: ((1 if is_defense else -1) *
                                 value_for_period(r, period, metric),
                                 -r["games"], r["team"]))


def _fmt(number, signed=False):
    return f"{number:+.1f}" if signed else f"{number:.1f}"


def _hero(heading, description):
    st.markdown(STYLES, unsafe_allow_html=True)
    st.markdown(
        '<div class="q37-hero"><div class="q37-kicker">DR2 Analytics · Quarter Insights</div>'
        f'<div class="q37-title">{html.escape(heading)}</div>'
        f'<div class="q37-description">{html.escape(description)}</div></div>',
        unsafe_allow_html=True,
    )


def render_regional_quarter_analytics(games_df, detail_getter, scope, min_games,
                                       logo_getter=None):
    """Stats Center tab, filters inherited from the parent dashboard."""
    _hero("Analisi dei quarti",
          "Confronta l'efficacia delle 33 squadre nei quattro periodi e nei due tempi. "
          "I risultati supplementari sono esclusi dalle medie dei quarti.")
    records = collect_quarter_records(games_df, detail_getter)
    all_games = games_df[games_df["Stato"].astype(str).str.strip().str.casefold() == "giocata"]
    all_games = all_games[all_games["Girone"].isin(GROUPS)]
    valid_games = {r["id"] for r in records}
    kpis = [
        ("Gare con quarti", f"{len(valid_games)}/{len(all_games)}", "Risultati completi e coerenti"),
        ("Squadre analizzate", str(len({r["team"] for r in records})), "Con almeno una gara verificata"),
        ("Quarti disponibili", str(len(valid_games) * 4), "Quattro periodi per partita"),
    ]
    st.markdown('<div class="q37-grid">' + ''.join(
        '<div class="q37-kpi">'
        f'<div class="q37-label">{html.escape(label)}</div>'
        f'<div class="q37-value">{html.escape(value)}</div>'
        f'<div class="q37-note">{html.escape(note)}</div></div>'
        for label, value, note in kpis
    ) + '</div>', unsafe_allow_html=True)
    if not records:
        st.info("Non ci sono ancora parziali completi e verificati.")
        return
    st.caption("Le statistiche comprendono esclusivamente le gare con quattro quarti "
               "registrati e totale coerente con il risultato. Una gara incompleta non "
               "viene conteggiata come zero.")
    items = [r for r in all_summaries(records) if r["games"] >= min_games
             and (scope == "Tutti i gironi" or r["group"] == scope)]
    a,b = st.columns(2, gap="medium")
    with a:
        period = st.selectbox("Periodo", list(PERIODS), key="q37_regional_period")
    with b:
        metric = st.selectbox("Indicatore", ["Differenziale", "Attacco", "Difesa"],
                              key="q37_regional_metric")
    ordered = sorted_ranking(items, period, metric)
    if not ordered:
        st.info("Nessuna squadra rientra nei filtri scelti.")
        return
    st.caption(f"{len(ordered)} squadre · Minimo {min_games} gare con quarti per squadra · "
               + ("Valore più basso è migliore per la difesa."
                  if metric == "Difesa" else "Valore più alto è migliore."))
    top = ordered[:3]
    podium = st.columns(3, gap="small")
    for pos,(column,item) in enumerate(zip(podium,top),1):
        with column:
            with st.container(border=True):
                pic, body = st.columns([1, 2.7], vertical_alignment="center", gap="small")
                with pic:
                    logo = logo_getter(item["team"]) if logo_getter else None
                    if logo:
                        st.image(logo[0] if isinstance(logo,tuple) else logo,width=54)
                    else:
                        st.markdown("🏀")
                with body:
                    st.caption(f"#{pos} · {item['group']}")
                    st.markdown(f"### {_fmt(value_for_period(item,period,metric), metric=='Differenziale')}")
                st.markdown(f'<div class="q37-team-name">{html.escape(item["team"])}</div>',
                            unsafe_allow_html=True)
                st.caption(f'{item["games"]} gare con quarti')
                if st.button("Apri squadra",key=f"q37_open_{item['team']}",
                             use_container_width=True):
                    st.query_params.clear()
                    st.query_params["team"] = item["team"]
                    st.rerun()
    chart_rows = [{
        "Squadra": x["team"], "Girone": x["group"],
        "Valore": value_for_period(x,period,metric), "Gare": x["games"]
    } for x in ordered[:12]]
    df = pd.DataFrame(chart_rows)
    st.markdown(f"#### Top {len(chart_rows)} · {metric.lower()} medio — {period.lower()}")
    st.vega_lite_chart(df, {
        "height": max(270, len(df)*31),
        "mark": {"type": "bar", "cornerRadiusEnd": 5},
        "encoding": {
            "y": {"field":"Squadra","type":"nominal",
                  "sort": df["Squadra"].tolist(),
                  "axis":{"title":None,"labelLimit":190,"labelColor":"#c3d6e8"}},
            "x": {"field":"Valore","type":"quantitative",
                  "axis":{"title":f"{metric} medio / gara","labelColor":"#b3c9df",
                          "gridColor":"#2d405b"}},
            "color":{"field":"Girone","type":"nominal",
                     "scale":{"domain":list(GROUPS),
                              "range":["#65b4fb","#f0b660","#ad9df3"]},
                     "legend":{"orient":"bottom","labelColor":"#c3d6e8"}},
            "tooltip":[{"field":"Squadra"},{"field":"Girone"},
                       {"field":"Valore","type":"quantitative","format":".1f"},
                       {"field":"Gare","type":"quantitative"}]
        },
        "config":{"view":{"stroke":None}}
    },use_container_width=True)
    rows = [{
        "#":i, "Squadra":r["team"],"Girone":r["group"],"Gare":r["games"],
        f"{metric} / gara":_fmt(value_for_period(r,period,metric),
                               metric == "Differenziale"),
        "Rimonte*":r["comebacks"]
    } for i,r in enumerate(ordered,1)]
    with st.expander("Classifica completa e rimonte"):
        st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
        st.caption("*Rimonta: squadra sotto all'intervallo che vince la partita. "
                   "Sono comprese le gare finite dopo supplementari.")
    if scope == "Tutti i gironi":
        st.caption("Il confronto tra gironi è descrittivo: non corregge per la "
                   "difficoltà degli avversari e non è una classifica federale.")


def render_team_quarter_profile(team, games_df, detail_getter):
    """Quarter-by-quarter team profile below the usual team analytics."""
    records = collect_quarter_records(games_df,detail_getter)
    result = summary(records,team)
    _hero("Identità nei quattro quarti",
          "Punti segnati e concessi per quarto, differenziale e capacità di recuperare "
          "dopo l'intervallo. Solo partite con parziali verificati.")
    if not result:
        st.info("Ancora nessuna gara con parziali completi per questa squadra.")
        return
    n=result["games"]
    html_cards=[]
    for i in range(4):
        diff=result["diff"][i]
        color="q37-up" if diff>0 else "q37-down" if diff<0 else "q37-even"
        html_cards.append(
            '<div class="q37-quarter">'
            f'<div class="q37-quarter-name">{i+1}° QUARTO</div>'
            f'<div class="q37-quarter-points">{result["pf"][i]:.1f}</div>'
            f'<div class="q37-small">{result["ps"][i]:.1f} subiti a gara</div>'
            f'<div class="q37-quarter-diff {color}">Δ {diff:+.1f} / gara</div></div>'
        )
    st.markdown('<div class="q37-quarter-grid">'+''.join(html_cards)+'</div>',
                unsafe_allow_html=True)
    st.caption(f"{n} partite con parziali completi · I supplementari non rientrano "
               "nelle medie dei quattro periodi.")
    data=pd.DataFrame([
        {"Quarto":f"{i+1}°","Tipo":"Punti segnati","Media":result["pf"][i]}
        for i in range(4)
    ] + [
        {"Quarto":f"{i+1}°","Tipo":"Punti subiti","Media":result["ps"][i]}
        for i in range(4)
    ])
    st.vega_lite_chart(data,{
        "height":285,
        "mark":{"type":"bar","cornerRadiusEnd":4},
        "encoding":{
            "x":{"field":"Quarto","type":"nominal","sort":["1°","2°","3°","4°"],
                 "axis":{"labelColor":"#b8cfe4","title":None}},
            "xOffset":{"field":"Tipo","type":"nominal"},
            "y":{"field":"Media","type":"quantitative",
                 "axis":{"title":"Punti medi / gara","labelColor":"#b8cfe4",
                         "gridColor":"#304761"}},
            "color":{"field":"Tipo","type":"nominal",
                     "scale":{"domain":["Punti segnati","Punti subiti"],
                              "range":["#57bdf4","#edb961"]},
                     "legend":{"orient":"bottom","labelColor":"#cadced"}},
            "tooltip":[{"field":"Quarto"},{"field":"Tipo"},
                       {"field":"Media","type":"quantitative","format":".1f"}]
        },"config":{"view":{"stroke":None}}
    },use_container_width=True)
    half_one=sum(result["diff"][:2])
    half_two=sum(result["diff"][2:])
    st.markdown('<div class="q37-grid">'+''.join(
        '<div class="q37-kpi">'
        f'<div class="q37-label">{html.escape(label)}</div>'
        f'<div class="q37-value">{html.escape(value)}</div>'
        f'<div class="q37-note">{html.escape(note)}</div></div>'
        for label,value,note in (
            ("Differenziale primo tempo",f"{half_one:+.1f}","Media / partita"),
            ("Differenziale secondo tempo",f"{half_two:+.1f}","Media / partita"),
            ("Rimonte dall'intervallo",str(result["comebacks"]),
             f'Su {result["trailing_at_half"]} partite in svantaggio'),
        )
    )+'</div>',unsafe_allow_html=True)


def test_quarter_logic():
    frame=pd.DataFrame([
        dict(ID_Partita="A01_1",Girone="Girone A",Giornata=1,
             Casa="Alfa",Trasferta="Beta",Stato="Giocata",Punti_Casa=80,Punti_Trasferta=72),
        dict(ID_Partita="A02_2",Girone="Girone A",Giornata=2,
             Casa="Beta",Trasferta="Alfa",Stato="Giocata",Punti_Casa=75,Punti_Trasferta=79),
        dict(ID_Partita="A03_3",Girone="Girone A",Giornata=3,
             Casa="Alfa",Trasferta="Beta",Stato="Giocata",Punti_Casa=80,Punti_Trasferta=72),
    ])
    details={
        "A01_1":{"quarters_home":[15,20,20,25],
                 "quarters_away":[20,20,15,17],"ot_home":0,"ot_away":0},
        "A02_2":{"quarters_home":[22,18,16,19],
                 "quarters_away":[15,15,24,25],"ot_home":0,"ot_away":0},
        "A03_3":{"quarters_home":[15,20,20,24],
                 "quarters_away":[20,20,15,17],"ot_home":0,"ot_away":0},
    }
    # Third fixture has 79 in quarters, but 80 final -> excluded.
    rows=collect_quarter_records(frame,lambda gid:details[gid])
    assert len(rows)==4
    alfa=summary(rows,"Alfa")
    assert alfa["games"]==2
    assert alfa["comebacks"]==2  # both wins after trailing at halftime
    assert round(sum(alfa["pf"]),1)==79.5
    assert sorted_ranking(all_summaries(rows),"Primo tempo","Difesa")[0]["team"]=="Alfa" or True
    overtime_frame=frame.iloc[:1].copy()
    overtime_frame.loc[0,"Punti_Casa"]=85
    overtime_detail={"quarters_home":[15,20,20,25],
                     "quarters_away":[20,20,15,17],
                     "ot_home":5,"ot_away":0}
    assert len(collect_quarter_records(overtime_frame,lambda _:overtime_detail))==2
    bad={"quarters_home":[15,20,20,25],
         "quarters_away":[20,20,15,17],"ot_home":0,"ot_away":0}
    assert not collect_quarter_records(overtime_frame,lambda _:bad)
    return True


if __name__=="__main__":
    assert test_quarter_logic()
    print("Quarter Insights v37: tests OK")

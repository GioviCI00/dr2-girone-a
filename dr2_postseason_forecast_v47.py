"""DR2 Puglia v47 — End-to-end post-season Monte Carlo model.

Simulates remaining regular-season fixtures, three direct promotions,
a four-team best-of-three playoff bracket (one further promotion), and
three 4-team home/away playout pools (three relegations).
Reuses the existing v41 regular-season Elo simulation and v36 FIP slots.

IMPORTANT: Cross-group second seeds, playoff home-court format and playout
tiebreaks are simulation assumptions wherever the source bulletin is silent.
No result, player or qualification is persisted to GitHub.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import groupby
import hashlib
import html
import random

import pandas as pd
import streamlit as st

from dr2_postseason_core import GROUPS,PLAYOUT_SLOTS,playout_rounds,playout_standings
from dr2_power_forecast_v41 import (
    SCENARIOS,_build_inputs,_forecast_once,_sample_score,_signature,
    scenario_probability,
)

CSS = """
<style>
.pf47-hero{margin:12px 0 16px;padding:24px;
background:radial-gradient(circle at 90% 0%,rgba(234,189,62,.19),transparent 48%),
linear-gradient(120deg,#132b49,#0a1a2e);border:1px solid #335677;
border-radius:20px;color:#eff8ff}
.pf47-kicker{color:#f5cf77;font-size:10px;font-weight:900;
letter-spacing:1.55px;text-transform:uppercase}
.pf47-title{font-size:clamp(23px,3vw,34px);font-weight:950;margin:5px 0}
.pf47-desc{color:#abc8dc;font-size:12px;line-height:1.65}
.pf47-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:12px 0}
.pf47-card{background:#10263e;border:1px solid #304f69;border-radius:13px;
padding:14px;color:#f5faff}
.pf47-val{font-size:clamp(22px,2.4vw,31px);font-weight:900}
.pf47-lbl{font-size:10px;color:#a6c8dc}
@media(max-width:720px){.pf47-hero{padding:15px}.pf47-kpis{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}.pf47-card{padding:10px}}
</style>
"""


def _tie_key(row):
    return (
        int(row.get("pts",0)),
        int(row.get("diff",0)),
        int(row.get("pf",0)),
    )


def _rank_rows(group_result,group):
    rows=[]
    for name in group_result["order"]:
        data=group_result["state"][name]
        rows.append({
            "squadra":name,"girone":group,"pts":data["pts"],
            "pf":data["pf"],"ps":data["ps"],
            "diff":data["pf"]-data["ps"],
        })
    return rows


def _seed_seconds(rows,rng):
    # All ties are shuffled, never silently awarded alphabetically.
    ordered=[]
    for key,group in groupby(sorted(rows,key=_tie_key,reverse=True),key=_tie_key):
        batch=list(group)
        rng.shuffle(batch)
        ordered.extend(batch)
    return ordered


def _series(high,low,ratings,strength,rng):
    """Illustrative 1-2-1 home pattern, best of 3, higher seed G1/G3."""
    wins={high:0,low:0}
    for home,away in ((high,low),(low,high),(high,low)):
        p=scenario_probability(
            float(ratings.get(home,1500)),
            float(ratings.get(away,1500)),
            strength,
        )
        winner=home if rng.random()<p else away
        wins[winner]+=1
        if wins[winner]==2:
            return winner
    raise AssertionError("Best-of-3 failed to find a series winner")


def _sample_playout_pool(names,ratings,strength,rng):
    scores={}
    for games in playout_rounds(names):
        for home,away in games:
            p=scenario_probability(
                float(ratings.get(home,1500)),
                float(ratings.get(away,1500)),
                strength,
            )
            h,a=_sample_score(rng,70.0,rng.random()<p)
            scores[(home,away)]=(h,a)
    ranking=playout_standings(names,scores)
    return ranking[-1]["squadra"]


def _playoff_once(boards,ratings,strength,rng):
    """Exactly 3 direct + 1 playoff promoted; 3 down from 3 playout pools."""
    direct={boards[g][0]["squadra"] for g in GROUPS}
    seconds=_seed_seconds([boards[g][1] for g in GROUPS],rng)
    thirds=[boards[g][2] for g in GROUPS]
    best_key=max(_tie_key(x) for x in thirds)
    eligible=[r for r in thirds if _tie_key(r)==best_key]
    best_third=rng.choice(eligible)
    seeded=[r["squadra"] for r in seconds]+[best_third["squadra"]]
    semifinal_winners=[
        _series(seeded[0],seeded[3],ratings,strength,rng),
        _series(seeded[1],seeded[2],ratings,strength,rng),
    ]
    finalists=sorted(semifinal_winners,key=seeded.index)
    playoff_winner=_series(finalists[0],finalists[1],ratings,strength,rng)
    down=set()
    for slots in PLAYOUT_SLOTS:
        names=[boards[g][position-1]["squadra"] for g,position in slots]
        relegated=_sample_playout_pool(names,ratings,strength,rng)
        down.add(relegated)
    if len(direct)!=3 or len(down)!=3 or playoff_winner in direct:
        raise AssertionError("Post-season model slot conflict")
    return direct,playoff_winner,down


def simulate_postseason(games_df,boards,ratings,trials=250,
                        scenario="Elo standard",seed=202647):
    """Pure and reproducible probabilities for promotion and relegation."""
    n=int(trials)
    if n<1 or n>2000:
        raise ValueError("Il numero di simulazioni deve essere tra 1 e 2000.")
    if scenario not in SCENARIOS:
        raise ValueError("Scenario Elo non riconosciuto.")
    inputs=_build_inputs(games_df,boards,ratings)
    rng=random.Random(seed)
    strength=SCENARIOS[scenario][0]
    counters={
        name:{"direct":0,"playoff_promotion":0,"playout":0,"relegated":0,
              "finalist":0,"second":0}
        for g in GROUPS for name in inputs[g]["teams"]
    }
    for _ in range(n):
        forecast=_forecast_once(inputs,strength,rng)
        final_groups={g:_rank_rows(forecast[g],g) for g in GROUPS}
        for g in GROUPS:
            ranks=final_groups[g]
            for i,row in enumerate(ranks):
                if i==1:
                    counters[row["squadra"]]["direct"]+=1
                elif i==2:
                    counters[row["squadra"]]["second"]+=1
                elif i>=7:
                    # FIP playout positions 8 to 11: zero-based ranks 7..10.
                    if i>=7:
                        counters[row["squadra"]]["playout"]+=1
        direct,winner,relegated=_playoff_once(final_groups,ratings,strength,rng)
        if len(direct)!=3:
            raise AssertionError("Three direct promotion slots required")
        counters[winner]["playoff_promotion"]+=1
        for name in relegated:
            counters[name]["relegated"]+=1
    output=[]
    for g in GROUPS:
        for i,current in enumerate(boards[g],1):
            name=str(current["squadra"])
            item=counters[name]
            output.append({
                "Girone":g,"Squadra":name,"Posizione attuale":i,
                "DR1 diretta (%)":round(100*item["direct"]/n,1),
                "DR1 via playoff (%)":round(100*item["playoff_promotion"]/n,1),
                "DR1 totale (%)":round(100*(item["direct"]+item["playoff_promotion"])/n,1),
                "Playout (%)":round(100*item["playout"]/n,1),
                "DR3 retrocessione (%)":round(100*item["relegated"]/n,1),
                "Elo":round(float(ratings.get(name,1500)),1),
            })
    missing={
        g:sorted(t for t,count in inputs[g]["calendar_counts"].items() if count!=20)
        for g in GROUPS
    }
    return {
        "rows":output,"trials":n,"scenario":scenario,
        "promotions_direct":sum(x["direct"] for x in counters.values())/n,
        "promotions_playoff":sum(x["playoff_promotion"] for x in counters.values())/n,
        "relegations":sum(x["relegated"] for x in counters.values())/n,
        "missing_calendar":missing,
        "pending":sum(len(inputs[g]["pending"]) for g in GROUPS),
    }


def render_postseason_forecast(games_df,boards,rating_data):
    st.markdown(CSS,unsafe_allow_html=True)
    st.markdown(
        '<div class="pf47-hero"><div class="pf47-kicker">Post-season · v47</div>'
        '<div class="pf47-title">🎯 Post-season Forecast 2.0</div>'
        '<div class="pf47-desc">Proiezione della regular season, delle serie '
        'playoff e dei tre gironi playout. Elo congelato, Monte Carlo riproducibile, '
        'nessuna modifica ai dati reali.</div></div>',
        unsafe_allow_html=True
    )
    st.info("Simulazione statistica, non classifica ufficiale. "
            "Il criterio per ordinare le seconde, il fattore campo nelle "
            "serie playoff e gli spareggi nei playout sono ipotesi di modello "
            "dove la formula FIP non specifica tutti i dettagli.")
    a,b=st.columns(2)
    with a:
        mode=st.selectbox("Ipotesi Elo",list(SCENARIOS),
                          key="pf47_mode")
    with b:
        n=st.select_slider("Numero di stagioni simulate",
                           options=[100,250,500,1000],value=250,key="pf47_n")
    st.caption(SCENARIOS[mode][1])
    ratings=rating_data.get("ratings",{})
    signature=_signature(games_df,boards,ratings,n,mode)
    if st.button("▶️ Simula regular season + playoff + playout",
                 key="pf47_run",type="primary",width="stretch"):
        try:
            with st.spinner("Simulazione dei campionati e delle serie..."):
                report=simulate_postseason(games_df,boards,ratings,n,mode)
            st.session_state["pf47_report"]=report
            st.session_state["pf47_sig"]=signature
        except (ValueError,TypeError,KeyError) as exc:
            st.session_state.pop("pf47_report",None)
            st.error(f"Simulazione non disponibile: {exc}")
            return
    if st.session_state.get("pf47_sig")!=signature:
        st.info("Premi il pulsante per calcolare il Post-season Forecast 2.0. "
                "La previsione sarà ricalcolata se cambiano risultati o impostazioni.")
        return
    report=st.session_state["pf47_report"]
    st.markdown(
        '<div class="pf47-kpis">'+''.join(
            '<div class="pf47-card">'
            f'<div class="pf47-lbl">{html.escape(label)}</div>'
            f'<div class="pf47-val">{html.escape(str(value))}</div></div>'
            for label,value in (
                ("Simulazioni",report["trials"]),
                ("Promozioni dirette/trial",f'{report["promotions_direct"]:.0f}'),
                ("Promozione playoff/trial",f'{report["promotions_playoff"]:.0f}'),
                ("Retrocessioni/trial",f'{report["relegations"]:.0f}'),
            )
        )+'</div>',unsafe_allow_html=True
    )
    if any(report["missing_calendar"].values()):
        with st.expander("⚠️ Calendari con incontri mancanti",expanded=True):
            for g,missing in report["missing_calendar"].items():
                if missing:
                    st.warning(f"{g}: {len(missing)} squadre con un calendario diverso da 20 partite. "
                               "Il modello è valido soltanto per le gare presenti nel database.")
    selection=st.selectbox("Girone",list(GROUPS),key="pf47_group")
    data=pd.DataFrame([x for x in report["rows"] if x["Girone"]==selection])
    st.markdown(f"#### Probabilità — {selection}")
    st.dataframe(data,hide_index=True,width="stretch",
                 column_config={
                     col:st.column_config.ProgressColumn(
                         col,min_value=0,max_value=100,format="%.1f%%")
                     for col in (
                         "DR1 diretta (%)","DR1 via playoff (%)","DR1 totale (%)",
                         "Playout (%)","DR3 retrocessione (%)"
                     )
                 })
    names=[x["Squadra"] for x in report["rows"] if x["Girone"]==selection]
    chosen=st.selectbox("Approfondisci squadra",names,key="pf47_team")
    row=next(x for x in report["rows"] if x["Squadra"]==chosen)
    a,b,c=st.columns(3)
    a.metric("Probabilità DR1",f'{row["DR1 totale (%)"]:.1f}%')
    b.metric("Probabilità playout",f'{row["Playout (%)"]:.1f}%')
    c.metric("Probabilità DR3",f'{row["DR3 retrocessione (%)"]:.1f}%')
    chart=pd.DataFrame([
        {"Esito":"DR1 diretta","Probabilità":row["DR1 diretta (%)"]},
        {"Esito":"DR1 dai playoff","Probabilità":row["DR1 via playoff (%)"]},
        {"Esito":"Playout","Probabilità":row["Playout (%)"]},
        {"Esito":"Retrocessione DR3","Probabilità":row["DR3 retrocessione (%)"]},
    ])
    st.bar_chart(chart,x="Esito",y="Probabilità",horizontal=True,
                 height=220)
    all_data=pd.DataFrame(report["rows"])
    st.download_button("⬇️ Scarica probabilità dei 33 club (CSV)",
                       all_data.to_csv(index=False,sep=";",decimal=",").encode("utf-8-sig"),
                       file_name="DR2_Postseason_Forecast_v47.csv",
                       mime="text/csv",key="pf47_download")
    with st.expander("ℹ️ Metodologia e limiti del modello"):
        st.markdown(
            "Ogni scenario simula gli incontri non ancora giocati con Elo attuale "
            "e vantaggio di casa, genera punteggi **sintetici soltanto per eventuali "
            "parità di classifica**, ordina i gironi, assegna tre promozioni dirette "
            "e simula una promozione dopo semifinali e finale al meglio delle 3 gare. "
            "Nei playout usa tre gironi di quattro squadre, calendario andata/ritorno "
            "teorico e considera retrocessa l'ultima di ciascuno.\n\n"
            "Ipotesi esplicite: ordinamento delle seconde tra gironi per punti, "
            "differenza e PF (in caso di parità completa sorteggio simulato); "
            "gara 1/3 a casa della migliore testa di serie; eventuali "
            "parità playout risolte dal modello per differenza canestri e PF. "
            "Questi criteri **non sostituiscono le decisioni della FIP**. "
            "I conteggi di promozioni e retrocessioni per prova sono sempre 4 e 3."
        )


def test_postseason_forecast():
    groups={}
    matches=[]
    ratings={}
    for gix,g in enumerate(GROUPS):
        groups[g]=[]
        for j in range(11):
            name=f"T{gix}_{j}"
            groups[g].append({
                "squadra":name,"pts":2*(10-j),
                "pf":800-j*7,"ps":680+j*5,"p":10,"w":10-j,
                "diff":120-j*12,
            })
            ratings[name]=1500+12*(10-j)
        for j in range(5):
            matches.append({
                "ID_Partita":f"{gix}_{j}",
                "Girone":g,"Giornata":1,"Stato":"Da giocare",
                "Casa":f"T{gix}_{j}","Trasferta":f"T{gix}_{j+5}",
                "Punti_Casa":0,"Punti_Trasferta":0,
            })
    df=pd.DataFrame(matches)
    original=df.copy(deep=True)
    result=simulate_postseason(df,groups,ratings,trials=8,seed=777)
    assert result["promotions_direct"]==3
    assert result["promotions_playoff"]==1
    assert result["relegations"]==3
    assert len(result["rows"])==33
    assert sum(r["DR1 totale (%)"] for r in result["rows"])==400.0
    assert sum(r["DR3 retrocessione (%)"] for r in result["rows"])==300.0
    assert original.equals(df)
    repeated=simulate_postseason(df,groups,ratings,trials=8,seed=777)
    assert result["rows"]==repeated["rows"]
    return True


if __name__=="__main__":
    assert test_postseason_forecast()
    print("Post-season Forecast v47: OK")

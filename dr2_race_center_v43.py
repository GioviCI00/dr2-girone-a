"""DR2 Puglia v43 — Race Center, strictly conservative mathematical bounds.

No database writes. The real standings function resolves current and hypothetical
tie-breaks; mathematical certificates only use *strict* point inequalities so
no H2H/difference-of-baskets ambiguity is presented as certainty.
"""
from __future__ import annotations

import hashlib
import html
import math
import pandas as pd
import streamlit as st
from dr2_matchup_lab_v40 import expected_home_win

CSS = """
<style>
.rc43-hero{padding:21px;border:1px solid #335c77;border-radius:20px;
  background:radial-gradient(circle at 88% 4%,rgba(228,186,66,.21),transparent 48%),
  linear-gradient(120deg,#132e4a,#0d1d32);color:#eaf4fd;margin:11px 0 15px}
.rc43-kicker{font-size:10px;font-weight:800;letter-spacing:1.6px;color:#edc96d}
.rc43-title{font-size:clamp(23px,3vw,34px);font-weight:900;margin:4px 0}
.rc43-note{color:#abc8e0;font-size:12px;line-height:1.6}
.rc43-metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:12px 0}
.rc43-stat{border:1px solid #294c69;background:#10273f;border-radius:14px;padding:13px;color:#f1f8ff}
.rc43-val{font-size:clamp(19px,2.4vw,27px);font-weight:900}
.rc43-lbl{font-size:11px;color:#9ebbd2}
@media(max-width:720px){.rc43-hero{padding:15px}.rc43-metrics{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}.rc43-stat{padding:10px}}
</style>
"""


def _played(row):
    return str(row.get("Stato","")).strip().casefold()=="giocata"


def bounds(board, games_df, group):
    """Compute conservative first/top-two positions using point ranges only."""
    subset=games_df[games_df["Girone"]==group]
    remaining={str(row["squadra"]):0 for row in board}
    for game in subset.to_dict("records"):
        if not _played(game):
            for name in (str(game["Casa"]),str(game["Trasferta"])):
                if name in remaining:
                    remaining[name]+=1
    intervals={
        str(row["squadra"]): {
            "current":int(row.get("pts",0)),
            "remaining":remaining[str(row["squadra"])],
            "max":int(row.get("pts",0))+2*remaining[str(row["squadra"])],
        }
        for row in board
    }
    for team,x in intervals.items():
        others=[v for n,v in intervals.items() if n!=team]
        can_first=not any(o["current"]>x["max"] for o in others)
        clinched_first=all(x["current"]>o["max"] for o in others)
        # strict > to avoid the unknown tie-break and remaining H2H.
        clinched_top_two=sum(1 for o in others if o["max"]>=x["current"])<=1
        # Cannot reach top 2 if at least TWO teams already have more points
        # than this team's maximum, regardless of remaining outcomes.
        top_two_possible=sum(1 for o in others if o["current"]>x["max"])<=1
        x.update({
            "first_possible":can_first,
            "first_clinched":clinched_first,
            "top2_clinched":clinched_top_two,
            "top2_possible":top_two_possible,
        })
    return intervals


def race_targets(board, intervals, name):
    """Descriptive target based on present leader score, never a clinch rule."""
    x=intervals[name]
    top=int(board[0]["pts"])
    needed=max(0,(top-x["current"])//2+1)
    return {
        "wins_to_overtake_current_leader":needed,
        "max_possible_points":x["max"],
        "can_overtake_current_leader":needed<=x["remaining"],
    }


def _preview(games_df,group,selection,home_win,compute_standings):
    """One hypothetical 1-point final used for position-change only."""
    rows=games_df.copy(deep=True)
    mask=rows["ID_Partita"].astype(str)==str(selection["ID_Partita"])
    if mask.sum()!=1:
        raise ValueError("ID partita duplicato o mancante")
    if _played(rows.loc[mask].iloc[0].to_dict()):
        raise ValueError("La gara selezionata è già conclusa")
    rows.loc[mask,"Stato"]="Giocata"
    rows.loc[mask,"Punti_Casa"]=71 if home_win else 70
    rows.loc[mask,"Punti_Trasferta"]=70 if home_win else 71
    return compute_standings(group,rows)


def render_race_center(games_df,compute_standings,rating_data):
    st.markdown(CSS,unsafe_allow_html=True)
    st.markdown(
        '<div class="rc43-hero"><div class="rc43-kicker">DR2 Puglia · v43</div>'
        '<div class="rc43-title">🏁 Race Center</div><div class="rc43-note">'
        'Corsa al primo posto e ai playoff: vincoli matematici conservativi, '
        'calendario residuo e impatto del prossimo incontro. '
        'Gli scenari non modificano i dati reali.</div></div>',
        unsafe_allow_html=True
    )
    a,b=st.columns([1,2],gap="medium")
    with a:
        group=st.selectbox("Girone da analizzare",
                           ["Girone A","Girone B","Girone C"],key="rc43_group")
    board=compute_standings(group,games_df)
    names=[str(r["squadra"]) for r in board]
    with b:
        index=names.index("AGS DIL. TORITTO") if "AGS DIL. TORITTO" in names else 0
        selected=st.selectbox("Squadra",names,index=index,key="rc43_team")
    points=bounds(board,games_df,group)
    x=points[selected]
    pos=names.index(selected)+1
    target=race_targets(board,points,selected)
    st.markdown(
        '<div class="rc43-metrics">'
        + "".join(
            '<div class="rc43-stat">'
            f'<div class="rc43-lbl">{html.escape(label)}</div>'
            f'<div class="rc43-val">{html.escape(str(value))}</div></div>'
            for label,value in (
                ("Posizione attuale",f"#{pos}"),
                ("Punti attuali",x["current"]),
                ("Gare rimanenti",x["remaining"]),
                ("Punti massimi",x["max"]),
            )
        )+'</div>',unsafe_allow_html=True
    )
    if x["first_clinched"]:
        st.success("Primo posto matematicamente acquisito (anche senza ricorrere ai criteri di parità).")
    elif not x["first_possible"]:
        st.warning("Primo posto matematicamente irraggiungibile: almeno un'altra squadra ha già più punti del tuo massimo teorico.")
    else:
        st.info("La corsa al primo posto è ancora matematicamente aperta, ma dipende anche dai risultati delle altre squadre.")
    if x["top2_clinched"]:
        st.success("Piazzamento nelle prime due matematicamente garantito.")
    elif not x["top2_possible"]:
        st.warning("Prime due matematicamente irraggiungibili.")
    else:
        st.caption("Le prime due posizioni non sono ancora matematicamente definite. "
                   "L'eventuale accesso come migliore terza dipende anche dagli altri gironi.")
    if not x["first_clinched"]:
        need=target["wins_to_overtake_current_leader"]
        st.caption(
            f"Per superare i {board[0]['pts']} punti ATTUALI della capolista servirebbero "
            f"{need} vittorie aggiuntive, a parità di altri risultati. "
            "Non è una garanzia di promozione diretta."
        )
    st.markdown("#### Classifica della corsa")
    summary=[]
    for i,r in enumerate(board,1):
        stat=points[r["squadra"]]
        summary.append({
            "#":i,"Squadra":r["squadra"],"Punti":stat["current"],
            "Gare residue":stat["remaining"],"Massimo":stat["max"],
            "1º matematico":"Sì" if stat["first_clinched"] else "No",
            "1º ancora possibile":"Sì" if stat["first_possible"] else "No",
        })
    st.dataframe(pd.DataFrame(summary),hide_index=True,width="stretch")
    st.markdown("#### Calendario rimanente")
    pending=games_df[
        (games_df["Girone"]==group)
        & games_df["Stato"].astype(str).str.strip().str.casefold().ne("giocata")
        & ((games_df["Casa"]==selected)|(games_df["Trasferta"]==selected))
    ].sort_values(["Giornata","ID_Partita"])
    ratings=rating_data.get("ratings",{})
    rows=[]
    for game in pending.to_dict("records"):
        home=str(game["Casa"])
        away=str(game["Trasferta"])
        opponent=away if home==selected else home
        home_rating=float(ratings.get(home,1500))
        away_rating=float(ratings.get(away,1500))
        chance=float(expected_home_win(home_rating,away_rating))
        chance=chance if home==selected else 1-chance
        rows.append({
            "Giornata":int(game["Giornata"]),
            "Avversaria":opponent,
            "Campo":"Casa" if home==selected else "Trasferta",
            "Rating avversaria":round(float(ratings.get(opponent,1500)),1),
            "Elo vittoria (%)":round(chance*100,1),
            "Partita":str(game["ID_Partita"]),
        })
    if rows:
        st.dataframe(pd.DataFrame(rows),hide_index=True,width="stretch")
        st.caption(
            "Le probabilità partita sono indicative: utilizzano i rating Elo "
            "attuali, non gli Elo precedenti alla gara."
        )
    else:
        st.info("Non risultano altre partite in programma nel calendario acquisito.")
    st.markdown("#### Scenario rapido: una partita")
    future=games_df[
        (games_df["Girone"]==group)
        & games_df["Stato"].astype(str).str.strip().str.casefold().ne("giocata")
    ].sort_values(["Giornata","ID_Partita"])
    if future.empty:
        st.caption("Il calendario acquisito non contiene altre partite da simulare.")
        return
    options={
        f"G{int(g.Giornata):02d} · {g.Casa} vs {g.Trasferta}":str(g.ID_Partita)
        for g in future.itertuples(index=False)
    }
    fixture_label=st.selectbox("Quale gara vuoi simulare?",list(options),key="rc43_whatif")
    g=future.loc[future["ID_Partita"]==options[fixture_label]].iloc[0]
    winner=st.radio("Vincente simulata",[str(g["Casa"]),str(g["Trasferta"])],
                    horizontal=True,key="rc43_winner")
    if st.button("▶️ Simula effetto sulla classifica",key="rc43_run"):
        projected=_preview(games_df,group,g,winner==str(g["Casa"]),compute_standings)
        original_rank={r["squadra"]:i for i,r in enumerate(board,1)}
        report=[{
            "Squadra":r["squadra"],"Posizione prima":original_rank[r["squadra"]],
            "Posizione simulata":i,
            "Variazione":original_rank[r["squadra"]]-i,
            "Punti simulati":r["pts"],
        } for i,r in enumerate(projected,1)]
        st.session_state["rc43_preview"]=(group,options[fixture_label],winner,report)
    cached=st.session_state.get("rc43_preview")
    if cached and tuple(cached[:3])==(group,options[fixture_label],winner):
        st.dataframe(pd.DataFrame(cached[3]),hide_index=True,width="stretch")
        st.caption("Risultato sintetico 71–70: serve a simulare la sola vittoria. "
                   "Scontri diretti e differenza canestri possono cambiare con il punteggio reale.")


def test_race_center():
    board=[
        {"squadra":"A","pts":18},
        {"squadra":"B","pts":12},
        {"squadra":"C","pts":4},
    ]
    df=pd.DataFrame([
        {"Girone":"Girone A","Casa":"B","Trasferta":"C","Stato":"Da giocare","ID_Partita":"1"},
    ])
    result=bounds(board,df,"Girone A")
    assert result["A"]["first_clinched"]
    assert result["B"]["top2_clinched"]
    assert not result["C"]["first_possible"]
    assert result["C"]["remaining"]==1 and result["C"]["max"]==6
    assert target_is_clean(board,result)
    return True


def target_is_clean(board,result):
    return race_targets(board,result,"B")["wins_to_overtake_current_leader"]==4


if __name__=="__main__":
    assert test_race_center()
    print("Race Center v43 test OK")

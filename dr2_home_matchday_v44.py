"""DR2 Puglia v44 — Home Dashboard and Matchday Hub.

Read-only views built from existing calendar, final scores, standings,
quarter details (when valid) and Elo. No third-party data or manual inputs.
"""
from __future__ import annotations

import html
from urllib.parse import quote

import pandas as pd
import streamlit as st

CSS = """
<style>
.h44-hero{margin:8px 0 16px;padding:24px;border:1px solid #335c83;border-radius:20px;
background:radial-gradient(circle at 93% 5%,rgba(234,189,62,.20),transparent 40%),linear-gradient(130deg,#142e50,#0a1a2c);color:#eaf5ff}
.h44-kicker{color:#eabf54;text-transform:uppercase;letter-spacing:1.5px;font-weight:900;font-size:10px}
.h44-title{font-size:clamp(24px,3vw,34px);font-weight:950;margin:4px 0 6px}
.h44-sub{color:#b0cae0;font-size:12px;line-height:1.6}
.h44-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:12px 0 19px}
.h44-kpi{background:#122c48;border:1px solid #2d506d;border-radius:14px;padding:14px;color:#f8fbff}
.h44-value{font-size:clamp(24px,2.7vw,32px);font-weight:950}
.h44-label{font-size:11px;color:#a6c5dc}
.h44-game{background:#101f33;border:1px solid #29415e;padding:13px;border-radius:12px;margin:8px 0;color:#dcecff}
.h44-game a{color:#e8f4ff;text-decoration:none}
.h44-tag{font-size:10px;letter-spacing:.6px;text-transform:uppercase;color:#b1cef0}
.h44-score{font-size:20px;font-weight:900;color:#f7c96a;margin:5px 0}
.h44-score a{color:#f7c96a}
@media(max-width:720px){.h44-hero{padding:16px}.h44-kpis{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}.h44-kpi{padding:10px}}
</style>
"""


def _played(row):
    return str(row.get("Stato","")).strip().casefold()=="giocata"


def _go_link(mid):
    return "?match="+quote(str(mid),safe="")


def overview(games_df, standings):
    """Pure summary using actual recorded results, never inferred 'live' data."""
    records=games_df.to_dict("records")
    played=[g for g in records if _played(g)]
    pending=[g for g in records if not _played(g)]
    max_round=max((int(g["Giornata"]) for g in played),default=None)
    recent=[g for g in played if int(g["Giornata"])==max_round] if max_round else []
    # Recent played round may be partially complete; don't assert it is finished.
    recent=sorted(recent,key=lambda g:(str(g["Girone"]),str(g["ID_Partita"])))
    next_round=min((int(g["Giornata"]) for g in pending),default=None)
    upcoming=[g for g in pending if int(g["Giornata"])==next_round] if next_round else []
    leaders={
        group: board[0] if board else {}
        for group,board in standings.items()
    }
    return {
        "games":len(records),"played":len(played),"pending":len(pending),
        "round_last":max_round,"recent":recent,
        "round_next":next_round,"upcoming":upcoming,
        "leaders":leaders,
    }


def _game_cards(games, max_cards=8):
    if not games:
        st.info("Nessuna partita disponibile per questo filtro.")
        return
    for g in games[:max_cards]:
        mid=str(g["ID_Partita"])
        played=_played(g)
        tag=f'{html.escape(str(g["Girone"]))} · G{int(g["Giornata"]):02d}'
        home=html.escape(str(g["Casa"]))
        away=html.escape(str(g["Trasferta"]))
        if played:
            score=f'{int(g["Punti_Casa"])} — {int(g["Punti_Trasferta"])}'
        else:
            score="Da giocare"
        st.markdown(
            '<div class="h44-game">'
            f'<div class="h44-tag">{tag}</div>'
            f'<div style="font-size:13px;font-weight:700"><a href="{_go_link(mid)}" target="_self">{home} · {away}</a></div>'
            f'<div class="h44-score"><a href="{_go_link(mid)}" target="_self">{html.escape(score)}</a></div>'
            f'<div class="h44-tag">{html.escape(str(g["Data"]))} · Apri Match Center</div></div>',
            unsafe_allow_html=True
        )
    if len(games)>max_cards:
        st.caption(f"Mostrate {max_cards} partite su {len(games)}. "
                   "Apri Matchday Hub per la giornata completa.")


def render_home_dashboard(games_df,compute_standings,rating_data=None):
    st.markdown(CSS,unsafe_allow_html=True)
    st.markdown(
        '<div class="h44-hero"><div class="h44-kicker">DR2 Puglia · v44</div>'
        '<div class="h44-title">🏠 Il campionato, in un colpo d’occhio</div>'
        '<div class="h44-sub">Risultati, prossime sfide, capoliste e segnali della stagione. '
        'Tutto dai dati realmente registrati nei tre gironi.</div></div>',
        unsafe_allow_html=True
    )
    groups=("Girone A","Girone B","Girone C")
    boards={g:compute_standings(g,games_df) for g in groups}
    info=overview(games_df,boards)
    st.markdown(
        '<div class="h44-kpis">'+''.join(
            '<div class="h44-kpi">'
            f'<div class="h44-label">{html.escape(label)}</div>'
            f'<div class="h44-value">{html.escape(str(value))}</div></div>'
            for label,value in (
                ("Squadre",sum(len(rows) for rows in boards.values())),
                ("Partite giocate",info["played"]),
                ("Partite rimanenti",info["pending"]),
                ("Gironi",3),
            )
        )+'</div>',unsafe_allow_html=True
    )
    st.markdown("#### 🏆 Capoliste attuali")
    columns=st.columns(3)
    for col,group in zip(columns,groups):
        with col:
            top=info["leaders"][group]
            with st.container(border=True):
                st.caption(group)
                st.markdown(f'**{str(top.get("squadra","—"))}**')
                st.metric("Punti",int(top.get("pts",0)),
                          help="Classifica attuale: non è una previsione.")
                if top.get("squadra"):
                    st.markdown(
                        '<a href="?team='+quote(str(top["squadra"]),safe="")+
                        '" target="_self" style="color:#76cfff;font-size:12px;">'
                        '🏀 Apri scheda squadra</a>',
                        unsafe_allow_html=True,
                    )
    last=info["round_last"]
    nxt=info["round_next"]
    left,right=st.columns(2,gap="large")
    with left:
        st.markdown(f"#### 🏀 Ultimi risultati registrati"+(
            f" · G{last:02d}" if last is not None else ""))
        if last is not None:
            st.caption("Partite disponibili dell'ultima giornata con risultati, "
                       "anche se il turno non è ancora completo.")
        _game_cards(info["recent"],6)
    with right:
        st.markdown(f"#### 📅 Prossime gare da disputare"+(
            f" · G{nxt:02d}" if nxt is not None else ""))
        _game_cards(info["upcoming"],6)
    st.caption("Gli incontri non sono aggiornati in tempo reale: "
               "il sito riflette esclusivamente i risultati già acquisiti.")


def matchday_stats(games_df,group,day,ratings):
    subset=games_df[
        (games_df["Giornata"]==day)
        & ((games_df["Girone"]==group) if group!="Tutti" else True)
    ].sort_values(["Girone","ID_Partita"])
    played=[r for r in subset.to_dict("records") if _played(r)]
    if not played:
        return subset,[],None
    widest=max(played,key=lambda r:abs(int(r["Punti_Casa"])-int(r["Punti_Trasferta"])))
    margins=[abs(int(x["Punti_Casa"])-int(x["Punti_Trasferta"])) for x in played]
    return subset,played,{"wide":widest,"avg_margin":sum(margins)/len(margins)}


def render_matchday_hub(games_df,compute_standings,rating_data,details=None,scorers=None):
    st.markdown(CSS,unsafe_allow_html=True)
    st.markdown(
        '<div class="h44-hero"><div class="h44-kicker">DR2 Puglia · v44</div>'
        '<div class="h44-title">📅 Matchday Hub</div>'
        '<div class="h44-sub">Tutti gli incontri della giornata, distacchi, '
        'risultati e confronti Elo. Nessun aggiornamento dal vivo non verificato.'
        '</div></div>',unsafe_allow_html=True
    )
    a,b=st.columns(2)
    with a:
        group=st.selectbox("Girone",["Tutti","Girone A","Girone B","Girone C"],
                           key="h44_group")
    with b:
        days=sorted(int(g) for g in games_df["Giornata"].dropna().unique())
        completed=games_df[games_df["Stato"].astype(str).str.strip().str.casefold()=="giocata"]
        guess=max((int(d) for d in completed["Giornata"]),default=days[0])
        day=st.selectbox("Giornata",days,index=days.index(guess) if guess in days else 0,
                         key="h44_day")
    games,played,stats=matchday_stats(games_df,group,day,rating_data.get("ratings",{}))
    k1,k2,k3=st.columns(3)
    k1.metric("Partite in programma",len(games))
    k2.metric("Risultati acquisiti",len(played))
    k3.metric("Scarto medio",f'{stats["avg_margin"]:.1f}' if stats else "—")
    if stats:
        wide=stats["wide"]
        with st.container(border=True):
            st.markdown("**Partita con il margine più ampio della selezione**")
            st.markdown(f'{wide["Casa"]} {int(wide["Punti_Casa"])}–'
                        f'{int(wide["Punti_Trasferta"])} {wide["Trasferta"]}')
            st.caption("È una statistica descrittiva, non un giudizio sul livello tecnico.")
    from dr2_decision_lab_v51 import render_matchday_analysis
    render_matchday_analysis(played, details or {}, scorers or {}, rating_data.get("history",{}))
    for g,scope in (
        [("Girone A","Girone A"),("Girone B","Girone B"),("Girone C","Girone C")]
        if group=="Tutti" else [(group,group)]
    ):
        games_g=[x for x in games.to_dict("records") if x["Girone"]==g]
        if not games_g:
            continue
        st.markdown(f"#### {scope}")
        for game in games_g:
            home,away=str(game["Casa"]),str(game["Trasferta"])
            hr=float(rating_data.get("ratings",{}).get(home,1500))
            ar=float(rating_data.get("ratings",{}).get(away,1500))
            from dr2_matchup_lab_v40 import expected_home_win
            chance=expected_home_win(hr,ar)
            st.caption(f"{home} · Elo teorico casa {chance*100:.0f}% "
                       f"con rating attuale, non prematch")
            _game_cards([game],1)
    st.caption("Le probabilità Elo sono stime indicative sulla base del rating attuale, "
               "non fotografie del rating precedente alla partita.")


def test_home_matchday():
    data=pd.DataFrame([
        {"ID_Partita":"1","Girone":"Girone A","Giornata":1,"Stato":"Giocata",
         "Casa":"A","Trasferta":"B","Punti_Casa":65,"Punti_Trasferta":55,"Data":"01/01"},
        {"ID_Partita":"2","Girone":"Girone A","Giornata":2,"Stato":"Da giocare",
         "Casa":"B","Trasferta":"A","Punti_Casa":0,"Punti_Trasferta":0,"Data":"03/01"},
    ])
    info=overview(data,{"Girone A":[{"squadra":"A","pts":2}]})
    assert info["played"]==1 and info["pending"]==1
    assert info["round_last"]==1 and info["round_next"]==2
    games,finished,summary=matchday_stats(data,"Girone A",1,{})
    assert len(games)==1 and len(finished)==1
    assert summary["avg_margin"]==10
    return True


if __name__=="__main__":
    assert test_home_matchday()
    print("Home & Matchday v44 OK")

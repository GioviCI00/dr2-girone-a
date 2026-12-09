"""DR2 Puglia v39 — Record & Milestones, stagione 2026/27.

Read-only, automatically recalculated after every recorded game.
Match records use finished-game final scores. Quarter / halftime records
require valid period sums. Player records use only available boxscore entries.
The separate scopes are labelled explicitly: season-to-date, NOT all-time.
"""
from __future__ import annotations

import html
from collections import defaultdict
from typing import Any

import pandas as pd
import streamlit as st

from dr2_match_center_v38 import analyze_periods

CSS = """
<style>
.rm39-hero{background:radial-gradient(ellipse at 92% -12%,rgba(246,192,87,.16),transparent 55%),
 linear-gradient(118deg,#142c46,#0b182c);border:1px solid #3c5269;
 border-left:4px solid #f1c15e;border-radius:18px;padding:23px;margin:12px 0 17px}
.rm39-kicker{font-size:10px;font-weight:900;letter-spacing:1.55px;color:#facc64;text-transform:uppercase}
.rm39-title{font-size:clamp(23px,3vw,32px);font-weight:950;color:#eff8ff;margin:6px 0}
.rm39-sub{font-size:12px;color:#b1c9df;line-height:1.7}
.rm39-overview{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:13px 0 19px}
.rm39-kpi{padding:15px;background:linear-gradient(145deg,#172e4a,#0f2036);border:1px solid #31516b;border-radius:13px}
.rm39-label{font-size:10px;color:#a8c4de;font-weight:900;letter-spacing:.7px;text-transform:uppercase}
.rm39-val{font-size:clamp(20px,2.4vw,27px);font-weight:950;color:#fff;margin:6px 0 2px;overflow-wrap:anywhere}
.rm39-note{font-size:10px;color:#9eb8d3;line-height:1.5}
.rm39-record{background:linear-gradient(145deg,#172e4a,#0e2137);border:1px solid #315270;border-top:3px solid #efc06e;border-radius:14px;padding:14px;min-height:145px}
.rm39-overline{font-size:10px;letter-spacing:.95px;font-weight:950;color:#fcd485;text-transform:uppercase}
.rm39-record-val{font-size:clamp(23px,3vw,33px);font-weight:950;color:#fff;margin:7px 0}
.rm39-record-name{font-size:12px;font-weight:850;color:#ecf6ff;overflow-wrap:anywhere;line-height:1.5}
.rm39-record-info{font-size:10px;color:#a4bed7;line-height:1.5;margin:6px 0}
.rm39-section{margin:17px 0 10px;padding:10px 0;border-bottom:1px solid #304a63}
.rm39-section h4{font-size:18px;font-weight:900;color:#f3f8ff;margin:0 0 5px}
.rm39-section p{color:#aac4dd;font-size:11px;line-height:1.5;margin:0}
.rm39-place{font-size:20px;font-weight:950;color:#facc64}
.rm39-metric{font-size:19px;font-weight:950;color:#ecf7ff}
.rm39-muted{font-size:11px;color:#a6bfd8;line-height:1.5}
@media(max-width:700px){.rm39-hero{padding:16px}.rm39-overview{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}.rm39-kpi{padding:11px}}
</style>
"""


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _nonneg_int(value: Any) -> int | None:
    try:
        n=int(value)
        if n<0 or (isinstance(value,float) and not value.is_integer()):
            return None
        return n
    except (ValueError,TypeError,OverflowError):
        return None


def collect_games(games_df:pd.DataFrame)->list[dict]:
    """Validated completed games. No invented outcomes for postponed games."""
    required={"ID_Partita","Girone","Giornata","Data","Casa","Trasferta",
              "Punti_Casa","Punti_Trasferta","Stato"}
    if not required.issubset(games_df.columns):
        return []
    output=[]
    for row in games_df.itertuples(index=False):
        if str(row.Stato).strip().casefold()!="giocata":
            continue
        ph=_nonneg_int(row.Punti_Casa); pa=_nonneg_int(row.Punti_Trasferta)
        if ph is None or pa is None or ph==pa:
            continue
        output.append({
            "id":str(row.ID_Partita),"group":str(row.Girone),
            "round":int(row.Giornata),"date":str(row.Data),
            "home":str(row.Casa),"away":str(row.Trasferta),
            "hs":ph,"as":pa,"winner":str(row.Casa) if ph>pa else str(row.Trasferta),
            "loser":str(row.Trasferta) if ph>pa else str(row.Casa),
            "margin":abs(ph-pa),"total":ph+pa,
            "score":f"{ph}–{pa}",
        })
    output.sort(key=lambda g:(g["group"],g["round"],g["id"]))
    return output


def analyze_details(games:list[dict],detail_getter):
    """Results with quarters, historic halftime comebacks, and player performances.

    Some player lists are missing, reduced, or incomplete. We report only
    explicitly recorded players and never infer their stats from final scores.
    """
    quarter_records=[]
    comebacks=[]
    performances=[]
    validated_quarter_ids=set()
    with_player_ids=set()
    fully_reconciled_player_ids=set()
    for g in games:
        detail=detail_getter(g["id"]) or {}
        if not isinstance(detail,dict):
            continue
        quarter=analyze_periods(True,g["hs"],g["as"],detail)
        if quarter["available"]:
            validated_quarter_ids.add(g["id"])
            first=quarter["halftime"]
            for side,score,opponent,name,op,winning in (
                ("Casa",first[0],first[1],g["home"],g["away"],g["winner"]==g["home"]),
                ("Trasferta",first[1],first[0],g["away"],g["home"],g["winner"]==g["away"])
            ):
                if winning and score<opponent:
                    margin=opponent-score
                    comebacks.append({
                        **g,"team":name,"opponent":op,"deficit":margin,
                        "final_win_margin":g["margin"],"swing":margin+g["margin"],
                        "halftime":f"{first[0]}–{first[1]}"
                    })
            for i in range(4):
                hp=quarter["home"][i];ap=quarter["away"][i]
                for team,against,pf,ps in (
                    (g["home"],g["away"],hp,ap),
                    (g["away"],g["home"],ap,hp)
                ):
                    quarter_records.append({
                        **g, "team":team,"opponent":against,"period":i+1,
                        "pf":pf,"ps":ps,"diff":pf-ps,
                    })
        side_stats=[]
        for side,team,expected,raw in (
            ("Casa",g["home"],g["hs"],detail.get("home_players",[])),
            ("Trasferta",g["away"],g["as"],detail.get("away_players",[]))
        ):
            if not isinstance(raw,list):
                continue
            players=[]
            for p in raw:
                if not isinstance(p,dict):continue
                name=str(p.get("Giocatore","") or "").strip()
                pts=_nonneg_int(p.get("PUN"))
                if not name or pts is None:continue
                num=p.get("NUM")
                jersey=str(num).strip() if num is not None else ""
                players.append((name,pts,jersey))
            if not players:
                continue
            with_player_ids.add(g["id"])
            combined=sum(x[1] for x in players)
            # Ignore a side with an impossible player sum rather than rank bad data.
            if combined>expected:
                continue
            side_stats.append(combined==expected)
            for name,pts,jersey in players:
                performances.append({
                    **g,"team":team,"opponent":g["away"] if side=="Casa" else g["home"],
                    "player":name,"number":jersey,"points":pts,
                    "reconciled":combined==expected,
                    "team_points_registered":combined,
                    "team_points_expected":expected,
                })
        if len(side_stats)==2 and all(side_stats):
            fully_reconciled_player_ids.add(g["id"])
    return {
        "quarters":quarter_records,
        "comebacks":comebacks,
        "players":performances,
        "valid_quarter_games":validated_quarter_ids,
        "games_with_players":with_player_ids,
        "games_reconciled_players":fully_reconciled_player_ids,
    }


def team_win_streaks(games:list[dict])->list[dict]:
    """Longest and current win runs per club in its completed-game chronology."""
    by_team=defaultdict(list)
    for g in games:
        by_team[g["home"]].append(g)
        by_team[g["away"]].append(g)
    rows=[]
    for team,matches in by_team.items():
        matches.sort(key=lambda g:(g["round"],g["id"]))
        current=0;best=0;best_end=None
        for g in matches:
            if g["winner"]==team:
                current+=1
                if current>best:
                    best=current
                    best_end=g["id"]
            else:
                current=0
        rows.append({
            "team":team,"group":matches[0]["group"],"games":len(matches),
            "max_wins":best,"current_wins":current,"record_game_id":best_end,
        })
    return sorted(rows,key=lambda x:(-x["max_wins"],-x["current_wins"],
                                      -x["games"],x["team"]))


def _metric_card(label:str, value:str, note:str):
    return ('<div class="rm39-kpi">'
            f'<div class="rm39-label">{_esc(label)}</div>'
            f'<div class="rm39-val">{_esc(value)}</div>'
            f'<div class="rm39-note">{_esc(note)}</div></div>')


def _hero(played:int, quarter_count:int, player_count:int):
    st.markdown(CSS,unsafe_allow_html=True)
    st.markdown(
        '<div class="rm39-hero"><div class="rm39-kicker">Stats Center · Season Leaders</div>'
        '<div class="rm39-title">Record & Milestones</div>'
        '<div class="rm39-sub">I primati della stagione 2026/27: migliori prestazioni '
        'offensive, scarti, rimonte e marcatori. Le classifiche si aggiornano '
        'automaticamente con le gare registrate.</div></div>',
        unsafe_allow_html=True
    )
    items=[
        ("Gare concluse",str(played),"Nel filtro selezionato"),
        ("Parziali verificati",str(quarter_count),"Gare utilizzabili per rimonte e quarti"),
        ("Tabellini presenti",str(player_count),"Gare con almeno un giocatore registrato"),
        ("Aggiornamento","Automatico","Dai dati già caricati nel sito")
    ]
    st.markdown('<div class="rm39-overview">'+''.join(_metric_card(*x) for x in items)
                +'</div>',unsafe_allow_html=True)


def _logo(name,logo_getter):
    pic=logo_getter(name) if logo_getter else None
    if pic:
        st.image(pic[0] if isinstance(pic,tuple) else pic,width=52)
    else:
        st.markdown("🏀")


def _match_button(mid:str,where:str):
    if mid and st.button("Apri partita",key=f"rm39_{where}_{mid}",use_container_width=True):
        st.query_params.clear()
        st.query_params["match"]=mid
        st.rerun()


def _section(title:str, note:str):
    st.markdown('<div class="rm39-section"><h4>'+_esc(title)+'</h4><p>'+
                _esc(note)+'</p></div>',unsafe_allow_html=True)


def _featured_card(label,value,team,match,extra):
    return ('<div class="rm39-record">'
            '<div class="rm39-overline">'+_esc(label)+'</div>'
            '<div class="rm39-record-val">'+_esc(value)+'</div>'
            '<div class="rm39-record-name">'+_esc(team)+'</div>'
            '<div class="rm39-record-info">'+_esc(match)+'</div>'
            '<div class="rm39-record-info">'+_esc(extra)+'</div></div>')


def _podium(records,title,value_getter,name_getter,extra_getter,logo_getter,tag):
    """Show at most three records with matching match links, no fabricated awards."""
    _section(title,"Graduatoria basata sulle gare disponibili.")
    if not records:
        st.info("Non ci sono ancora dati sufficienti per questa graduatoria.")
        return
    cols=st.columns(min(3,len(records)),gap="small")
    for pos,(col,record) in enumerate(zip(cols,records[:3]),1):
        with col:
            with st.container(border=True):
                left,right=st.columns([1,3],gap="small",vertical_alignment="center")
                with left:_logo(record.get("team") or record.get("winner") or record.get("home"),logo_getter)
                with right:
                    st.caption(f"#{pos} · {record.get('group','')}")
                    st.markdown(f'<div class="rm39-metric">{_esc(value_getter(record))}</div>',
                                unsafe_allow_html=True)
                st.markdown(f'<div class="rm39-record-name">{_esc(name_getter(record))}</div>',
                            unsafe_allow_html=True)
                st.caption(extra_getter(record))
                _match_button(record.get("id",""),f"{tag}_{pos}")


def _ranking_table(records,make_row,label="Tutte le posizioni",limit=15):
    with st.expander(label):
        st.dataframe(pd.DataFrame([make_row(i,record) for i,record
                                   in enumerate(records[:limit],1)]),
                     hide_index=True,use_container_width=True)
        if len(records)>limit:
            st.caption(f"Prime {limit} posizioni su {len(records)} registrate.")


def _display_match(g):
    return f'{g["home"]} {g["hs"]}–{g["as"]} {g["away"]}'


def _games_tab(games,logo_getter,team_filter):
    if not games:
        st.info("Non risultano partite concluse nel filtro.")
        return
    scoring=[]
    for g in games:
        for team,points in ((g["home"],g["hs"]),(g["away"],g["as"])):
            if team_filter and team!=team_filter:continue
            scoring.append({**g,"team":team,"points":points})
    scoring.sort(key=lambda r:(-r["points"],r["round"],r["team"]))
    biggest=sorted((g for g in games if not team_filter or g["winner"]==team_filter),
                   key=lambda r:(-r["margin"],r["round"],r["id"]))
    high_total=sorted(games,key=lambda r:(-r["total"],r["round"],r["id"]))
    close=sorted(games,key=lambda r:(r["margin"],r["round"],r["id"]))
    featured=[
        ("Miglior attacco in una gara",
         str(scoring[0]["points"]) if scoring else "—",
         scoring[0]["team"] if scoring else "—",
         _display_match(scoring[0]) if scoring else "—",
         f'Giornata {scoring[0]["round"]}' if scoring else "",scoring[0]["id"] if scoring else ""),
        ("Vittoria con maggiore scarto",
         f'+{biggest[0]["margin"]}' if biggest else "—",
         biggest[0]["winner"] if biggest else "—",
         _display_match(biggest[0]) if biggest else "—",
         f'Giornata {biggest[0]["round"]}' if biggest else "",biggest[0]["id"] if biggest else ""),
        ("Partita con più punti",
         str(high_total[0]["total"]), "Totale delle due squadre",
         _display_match(high_total[0]),f'Giornata {high_total[0]["round"]}',high_total[0]["id"]),
        ("Partita più equilibrata",
         str(close[0]["margin"])+" pt", "Scarto finale",
         _display_match(close[0]),f'Giornata {close[0]["round"]}',close[0]["id"]),
    ]
    _section("Primati delle partite",
             "I valori si riferiscono soltanto alle gare concluse della stagione corrente.")
    grid=st.columns(2,gap="medium")
    for i,entry in enumerate(featured):
        with grid[i%2]:
            with st.container(border=True):
                st.markdown(_featured_card(*entry[:5]),unsafe_allow_html=True)
                _match_button(entry[5],f"featured_{i}")
    _podium(scoring,"Maggiori punti segnati da una squadra",
            lambda x:f'{x["points"]} pt',lambda x:x["team"],
            lambda x:_display_match(x),logo_getter,"score")
    _ranking_table(scoring,lambda i,r:{"#":i,"Squadra":r["team"],
                   "Punti":r["points"],"Avversaria":r["away"] if r["home"]==r["team"] else r["home"],
                   "Girone":r["group"],"G":r["round"],"Partita":_display_match(r)},
                   "Top 15 prestazioni offensive")
    _podium(biggest,"Vittorie con il maggiore scarto",
            lambda x:f'+{x["margin"]}',lambda x:x["winner"],
            lambda x:_display_match(x),logo_getter,"margin")
    _ranking_table(biggest,lambda i,r:{"#":i,"Squadra vincente":r["winner"],
                   "Scarto":r["margin"],"Girone":r["group"],
                   "Partita":_display_match(r)},"Top 15 scarti")
    st.caption(f"Gare oltre quota 100 punti (una squadra): "
               f"{sum(g['hs']>=100 or g['as']>=100 for g in games)} · "
               f"Vittorie con almeno 20 punti di scarto: "
               f"{sum(g['margin']>=20 for g in games)} · "
               f"Partite con scarto massimo di 3 punti: "
               f"{sum(g['margin']<=3 for g in games)}.")


def _runs_tab(games,analysis,logo_getter,team_filter):
    _section("Rimonte dall'intervallo",
             "La squadra vincente era in svantaggio dopo il secondo quarto. "
             "Escluse le partite prive di parziali verificati.")
    comebacks=sorted(analysis["comebacks"],
                     key=lambda r:(-r["deficit"],-r["swing"],r["id"]))
    if team_filter:
        comebacks=[x for x in comebacks if x["team"]==team_filter]
    _podium(comebacks,"Le rimonte più ampie",
            lambda x:f'{x["deficit"]} pt',lambda x:x["team"],
            lambda x:f'Intervallo {x["halftime"]} · Finale {_display_match(x)}',
            logo_getter,"comeback")
    _ranking_table(comebacks,lambda i,r:{"#":i,"Squadra":r["team"],
                    "Svantaggio all'intervallo":r["deficit"],
                    "Scarto finale":f'+{r["final_win_margin"]}',
                    "Girone":r["group"],"Partita":_display_match(r)},
                   "Tutte le rimonte",limit=50)
    _section("Serie di vittorie",
             "Calcolate sull'ordine delle partite giocate per giornata, senza "
             "includere incontri futuri o rimandati.")
    streaks=team_win_streaks(games)
    if team_filter:
        streaks=[x for x in streaks if x["team"]==team_filter]
    if streaks:
        cols=st.columns(min(3,len(streaks)),gap="small")
        for place,(col,row) in enumerate(zip(cols,streaks[:3]),1):
            with col:
                with st.container(border=True):
                    pic,info=st.columns([1,3],vertical_alignment="center",gap="small")
                    with pic:_logo(row["team"],logo_getter)
                    with info:
                        st.caption(f"#{place} · {row['group']}")
                        st.markdown(f'<div class="rm39-metric">{row["max_wins"]} vittorie</div>',
                                    unsafe_allow_html=True)
                    st.markdown(f'**{row["team"]}**')
                    st.caption(f'Serie attuale: {row["current_wins"]} · {row["games"]} gare')
                    _match_button(row["record_game_id"],f"streak_{place}")
        _ranking_table(streaks,lambda i,r:{"#":i,"Squadra":r["team"],
                     "Girone":r["group"],"Vittorie consecutive massime":r["max_wins"],
                     "Serie di vittorie attuale":r["current_wins"],"Gare":r["games"]},
                     "Graduatoria delle serie",limit=33)
    else:
        st.info("Nessuna serie disponibile.")
    st.caption(f"Rimonte verificate nel filtro: {len(comebacks)} · "
               f"Partite con parziali completi: {len(analysis['valid_quarter_games'])}.")


def _player_tab(games,analysis,logo_getter,team_filter):
    _section("Migliori prestazioni individuali",
             "Solo i punti effettivamente registrati nei tabellini del sito. "
             "Nessuna statistica individuale viene dedotta dai risultati delle squadre.")
    performances=sorted(
        (r for r in analysis["players"] if not team_filter or r["team"]==team_filter),
        key=lambda r:(-r["points"],r["id"],r["player"].casefold())
    )
    if not performances:
        st.info("Non sono ancora presenti prestazioni individuali nel filtro selezionato.")
        return
    _podium(performances,"Top prestazioni per punti in una partita",
            lambda x:f'{x["points"]} pt',lambda x:x["player"],
            lambda x:f'{x["team"]} · G{x["round"]} · {_display_match(x)}',
            logo_getter,"player")
    _ranking_table(performances,lambda i,r:{"#":i,"Giocatore":r["player"],
                   "N.":r["number"],"Squadra":r["team"],"Punti":r["points"],
                   "Giornata":r["round"],"Girone":r["group"],
                   "Tabellino":"Completo" if r["reconciled"] else "Parziale"},
                   "Top 30 marcatori per singola gara",limit=30)
    incomplete=sum(not r["reconciled"] for r in performances)
    if incomplete:
        st.caption(f"{incomplete} prestazioni provengono da tabellini la cui somma "
                   "individuale non raggiunge il punteggio finale della squadra. "
                   "Sono mostrate come registrate, non come tabellini completi.")
    st.caption(f"Gare con almeno un elenco di giocatori: "
               f"{len(analysis['games_with_players'])}/{len(games)}. "
               f"Gare con entrambi i tabellini riconciliati: "
               f"{len(analysis['games_reconciled_players'])}. "
               "Le graduatorie non rappresentano record assoluti se mancano tabellini.")


def _quarters_tab(analysis,logo_getter,team_filter):
    qrecords=[x for x in analysis["quarters"] if not team_filter or x["team"]==team_filter]
    _section("Primati dei singoli quarti",
             "I punteggi dei supplementari non rientrano nei primati dei quattro periodi.")
    if not qrecords:
        st.info("Nessun parziale verificato disponibile nel filtro.")
        return
    sorted_points=sorted(qrecords,key=lambda r:(-r["pf"],r["period"],r["id"],r["team"]))
    sorted_margin=sorted((r for r in qrecords if r["diff"]>0),
                         key=lambda r:(-r["diff"],-r["pf"],r["id"],r["team"]))
    _podium(sorted_points,"Più punti segnati in un quarto",
            lambda x:f'{x["pf"]} pt',lambda x:x["team"],
            lambda x:f'{x["period"]}°Q · {_display_match(x)}',
            logo_getter,"quarter_pts")
    _ranking_table(sorted_points,lambda i,r:{"#":i,"Squadra":r["team"],
                   "Quarto":f'{r["period"]}°',"Punti":r["pf"],
                   "Punti avversari":r["ps"],"Girone":r["group"],
                   "Partita":_display_match(r)},"Top 15 attacchi in un quarto")
    _podium(sorted_margin,"Maggior differenziale in un quarto",
            lambda x:f'+{x["diff"]}',lambda x:x["team"],
            lambda x:f'{x["period"]}°Q · {_display_match(x)}',
            logo_getter,"quarter_margin")
    _ranking_table(sorted_margin,lambda i,r:{"#":i,"Squadra":r["team"],
                   "Quarto":f'{r["period"]}°',"Differenziale":r["diff"],
                   "Punti fatti":r["pf"],"Punti subiti":r["ps"],
                   "Partita":_display_match(r)},"Top 15 differenziali di quarto")
    st.caption(f"Quarti inclusi nel filtro: {len(qrecords)} prospettive squadra · "
               "risultati verificati sulla somma di periodi e supplementari.")


def render_records_milestones(games_df,detail_getter,scope,logo_getter=None):
    """Entry point from Stats Center. Scope inherits its girone filter."""
    all_games=collect_games(games_df)
    scope_games=[g for g in all_games if scope=="Tutti i gironi" or g["group"]==scope]
    teams=sorted({x for g in scope_games for x in (g["home"],g["away"])})
    team_options=["Tutte le squadre"]+teams
    selected=st.selectbox("Filtra record per squadra",team_options,key=f"rm39_team_{scope}")
    team_filter=None if selected=="Tutte le squadre" else selected
    games=[g for g in scope_games if not team_filter or
           team_filter in (g["home"],g["away"])]
    analysis=analyze_details(games,detail_getter)
    _hero(len(games),len(analysis["valid_quarter_games"]),len(analysis["games_with_players"]))
    if not games:
        st.info("Nessuna partita conclusa nel filtro selezionato.")
        return
    st.caption(
        "Primati **stagionali e provvisori**, non record storici. "
        "Il filtro «Minimo gare per squadra» dello Stats Center non si applica "
        "ai record di singola gara. Le gare prive di tabellino possono comunque "
        "essere incluse nei primati di squadra."
    )
    a,b,c,d=st.tabs(["🏆 Primati di partita","🔄 Rimonte e serie",
                     "🏀 Prestazioni individuali","⏱️ Record di quarto"])
    with a:_games_tab(games,logo_getter,team_filter)
    with b:_runs_tab(games,analysis,logo_getter,team_filter)
    with c:_player_tab(games,analysis,logo_getter,team_filter)
    with d:_quarters_tab(analysis,logo_getter,team_filter)


def test_records():
    df=pd.DataFrame([
        {"ID_Partita":"A01_1","Girone":"Girone A","Giornata":1,"Data":"G1",
         "Casa":"A","Trasferta":"B","Punti_Casa":80,"Punti_Trasferta":72,"Stato":"Giocata"},
        {"ID_Partita":"A02_2","Girone":"Girone A","Giornata":2,"Data":"G2",
         "Casa":"C","Trasferta":"A","Punti_Casa":71,"Punti_Trasferta":83,"Stato":"Giocata"},
        {"ID_Partita":"A03_3","Girone":"Girone A","Giornata":3,"Data":"G3",
         "Casa":"B","Trasferta":"A","Punti_Casa":76,"Punti_Trasferta":74,"Stato":"Giocata"},
        {"ID_Partita":"A04_4","Girone":"Girone A","Giornata":4,"Data":"G4",
         "Casa":"A","Trasferta":"C","Punti_Casa":0,"Punti_Trasferta":0,"Stato":"Da giocare"},
    ])
    games=collect_games(df)
    assert len(games)==3
    assert [g["winner"] for g in games]==["A","A","B"]
    assert team_win_streaks(games)[0]["max_wins"]==2
    assert next(r for r in team_win_streaks(games) if r["team"]=="A")["current_wins"]==0
    detail={
        "A01_1":{"quarters_home":[15,20,20,25],
                 "quarters_away":[20,20,15,17],
                 "ot_home":0,"ot_away":0,
                 "home_players":[{"Giocatore":"Top","NUM":"00","PUN":30},
                                 {"Giocatore":"Other","NUM":"0","PUN":50}],
                 "away_players":[]},
        "A02_2":{"quarters_home":[18,18,16,19],
                 "quarters_away":[15,15,24,29],
                 "ot_home":0,"ot_away":0,"home_players":[],"away_players":[]},
        "A03_3":{"quarters_home":[20,20,18,18],
                 "quarters_away":[15,20,20,19],
                 "ot_home":0,"ot_away":0,"home_players":[],"away_players":[]},
    }
    data=analyze_details(games,lambda gid:detail.get(gid,{}))
    assert len(data["valid_quarter_games"])==3
    assert len(data["quarters"])==24
    assert len(data["comebacks"])==2 # A wins both games after halftime deficit.
    assert data["comebacks"][0]["team"]=="A"
    assert len(data["players"])==2
    assert all(r["reconciled"] for r in data["players"])
    assert sorted(data["players"],key=lambda x:-x["points"])[0]["points"]==50
    assert len(data["games_reconciled_players"])==0 # only A's side recorded
    # Incomplete / inconsistent quarters must not generate comeback records.
    corrupt={**detail["A01_1"],"quarters_home":[15,20,20,24]}
    broken=analyze_details(games[:1],lambda _:corrupt)
    assert len(broken["valid_quarter_games"])==0
    return True


if __name__=="__main__":
    assert test_records()
    print("Record & Milestones v39: unit tests OK")

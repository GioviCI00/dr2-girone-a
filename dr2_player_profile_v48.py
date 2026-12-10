"""DR2 Puglia v48 — Player Profile 2.0.

One dedicated public player page, four tabs (Overview, Trend, Game Log,
Comparison), with complete (Toritto), basic (other A), and points-only (B/C)
data tiers. Reads existing JSON; never writes/overrides match data.

Most important honesty rule: an omitted data item is not zero. In B/C a
published points row does not establish a player's complete attendance record,
so PPG/minutes/games played are not inferred.
"""
from __future__ import annotations

import html
import json
import math
import statistics
import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote, urlparse

import pandas as pd
import streamlit as st

TORITTO = "AGS DIL. TORITTO"
LEVELS = {
    "full": "Full Stats",
    "basic": "Basic Stats",
    "points": "Scoring Only",
}

CSS = """
<style>
.pp48-hero{background:radial-gradient(circle at 90% 5%,rgba(234,189,62,.20),transparent 46%),
 linear-gradient(115deg,#112c4b,#0d1d32);border:1px solid #335875;
 border-radius:22px;padding:24px;color:#f5faff;margin:6px 0 16px}
.pp48-row{display:flex;align-items:center;gap:19px;flex-wrap:wrap}
.pp48-portrait{width:112px;height:128px;border-radius:16px;flex-shrink:0;
 background:linear-gradient(155deg,#244769,#0d1e34);display:flex;align-items:center;
 justify-content:center;overflow:hidden;border:1px solid #446381}
.pp48-portrait img{width:100%;height:100%;object-fit:cover}
.pp48-portrait span{font-size:52px;color:#eac052}
.pp48-name{font-size:clamp(23px,3vw,37px);font-weight:950;line-height:1.13;
 margin:4px 0;overflow-wrap:anywhere;letter-spacing:-.7px}
.pp48-kicker{font-size:10px;font-weight:900;letter-spacing:1.6px;color:#efc66c;
 text-transform:uppercase}
.pp48-meta{font-size:12px;color:#b5cce0;display:flex;align-items:center;gap:8px;
 flex-wrap:wrap;margin-top:8px}
.pp48-num{display:inline-block;background:rgba(234,189,62,.15);border:1px solid #a68a45;
 border-radius:10px;padding:5px 9px;color:#ffe7a4;font-weight:900;font-size:12px}
.pp48-teamlogo{width:27px;height:27px;object-fit:contain;vertical-align:middle}
.pp48-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:12px 0}
.pp48-stat{background:#112941;border:1px solid #304f68;padding:14px;border-radius:14px;min-width:0}
.pp48-stat-label{color:#a7c7da;font-size:10px;font-weight:800;text-transform:uppercase;letter-spacing:.5px}
.pp48-stat-value{font-size:clamp(22px,2.4vw,31px);color:#fff;font-weight:950}
.pp48-panel{padding:16px;border:1px solid #2b5069;border-radius:15px;
 background:linear-gradient(135deg,#10283e,#0b1c2f);color:#eaf5ff;margin:8px 0}
.pp48-insight-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:12px 0}
.pp48-insight{padding:14px;border-radius:12px;background:#102840;border:1px solid #304f68;color:#eaf4fd}
.pp48-insight-title{font-size:12px;color:#adcee6;font-weight:850;margin-bottom:5px}
.pp48-insight-value{font-size:21px;font-weight:900;color:#f4d186}
.pp48-insight-note{font-size:11px;color:#aac0d7;margin-top:5px;line-height:1.5}
.pp48-note{color:#abc8dc;font-size:12px;line-height:1.6}
.pp48-link{color:#83d7ff !important;text-decoration:underline}
div[data-baseweb="tab-list"]{overflow-x:auto !important;flex-wrap:nowrap !important;
 scrollbar-width:thin;-webkit-overflow-scrolling:touch}
div[data-baseweb="tab-list"] button{min-width:max-content;white-space:nowrap;flex-shrink:0}
@media(max-width:720px){
 .pp48-hero{padding:14px}.pp48-row{gap:12px}
 .pp48-portrait{height:94px;width:78px;border-radius:11px}.pp48-portrait span{font-size:35px}
 .pp48-stats{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
 .pp48-stat{padding:11px}.pp48-insight-grid{grid-template-columns:1fr}
}
</style>
"""


def norm(value):
    return " ".join(
        unicodedata.normalize("NFKC", str(value or "")).casefold().split()
    )


def _played(row):
    return str(row.get("Stato", "")).strip().casefold()=="giocata"


def _minutes(value):
    """Return minutes as float, only if a real non-empty duration was supplied."""
    if value is None or str(value).strip()=="":
        return None
    s=str(value).strip()
    try:
        if ":" in s:
            a,b=s.split(":",1)
            mm,ss=int(a),int(b)
            if mm<0 or ss<0 or ss>=60:
                return None
            return mm+ss/60
        n=float(s.replace(",","."))
        return n if 0<=n<=100 and math.isfinite(n) else None
    except (ValueError,TypeError):
        return None


def _positive_int(value):
    try:
        n=int(value)
        return n if 0<=n<=250 else None
    except (TypeError,ValueError,OverflowError):
        return None


def _photo_source(photos, team, player):
    """Only explicit HTTPS images or data from a trusted same-repository map."""
    val=photos.get(f"{team}|{player}", "")
    if not isinstance(val,str):
        return ""
    parsed=urlparse(val)
    if parsed.scheme=="https" and parsed.netloc and not any(
        c in val for c in ('"',"<",">","\n","\r")
    ):
        return val
    return ""


def get_optional_photos():
    path=Path("foto_giocatori.json")
    if not path.is_file():
        return {}
    try:
        raw=json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw,dict) else {}
    except (OSError,ValueError):
        return {}


def collect_catalog(games_df, match_details, scorers):
    """A: use technical boxscore rows. B/C: only *verified* separate scorer lists.

    Do not merge technical B/C rows with independent points-only rows.
    Games with stale/inconsistent B/C scorer sums are omitted from this view.
    """
    catalog={}
    team_coverage=defaultdict(set)
    for game in games_df.to_dict("records"):
        if not _played(game):
            continue
        mid=str(game["ID_Partita"])
        group=str(game["Girone"])
        home=str(game["Casa"])
        away=str(game["Trasferta"])
        for side,team,opp,team_pts,opp_pts in (
            ("home",home,away,game["Punti_Casa"],game["Punti_Trasferta"]),
            ("away",away,home,game["Punti_Trasferta"],game["Punti_Casa"]),
        ):
            points=_positive_int(team_pts)
            other=_positive_int(opp_pts)
            if points is None or other is None or points==other:
                continue
            if group=="Girone A":
                raw=match_details.get(mid,{})
                roster=raw.get("home_players" if side=="home" else "away_players",[]) if isinstance(raw,dict) else []
                level="full" if team==TORITTO else "basic"
            elif group in ("Girone B","Girone C"):
                source=scorers.get(mid,{})
                roster=source.get(side,[]) if isinstance(source,dict) else []
                level="points"
                # Every B/C side must be a complete and valid *team* scorers list.
                try:
                    valid=(len(roster)>0 and sum(int(p["PUN"]) for p in roster)==points)
                except (TypeError,ValueError,KeyError):
                    valid=False
                if not valid:
                    continue
            else:
                continue
            if not isinstance(roster,list) or not roster:
                continue
            team_coverage[(group,team)].add(mid)
            seen_this_side=set()
            for item in roster:
                if not isinstance(item,dict):
                    continue
                player=str(item.get("Giocatore","") or "").strip()
                if not player or "(n.e.)" in norm(player):
                    continue
                name_key=norm(player)
                if name_key in seen_this_side:
                    continue  # never double count a duplicate entry
                score=_positive_int(item.get("PUN"))
                if score is None:
                    continue
                if level!="points":
                    duration=_minutes(item.get("MIN"))
                    evidence=(
                        score>0 or bool(item.get("SF"))
                        or (duration is not None and duration>0)
                        or any(_positive_int(item.get(k)) not in (None,0)
                               for k in ("F_C","2PT_R","3PT_R","TL_R","TL_T"))
                    )
                    if not evidence:
                        # An unnamed/DNP-like zero line does not establish
                        # a real appearance, even if the row is not marked N.E.
                        continue
                seen_this_side.add(name_key)
                key=(team,name_key)
                entry=catalog.setdefault(key,{
                    "player":player,"team":team,"group":group,
                    "level":level,"jersey":None,"games":[],
                })
                jersey="" if item.get("NUM") is None else str(item.get("NUM")).strip()
                if jersey and jersey.casefold()!="none":
                    entry["jersey"]=jersey
                # A row's tech completeness must not be inferred from default zeros.
                # Toritto is the only club for which advanced stats are collected.
                verified_full=(
                    level=="full" and
                    item.get("IMPORT_LEVEL")!="reduced"
                )
                rec={
                    "id":mid,"round":int(game["Giornata"]),
                    "date":str(game.get("Data","")),
                    "home":home,"away":away,"opponent":opp,"venue":"Casa" if side=="home" else "Trasferta",
                    "team_score":points,"opp_score":other,"result":"V" if points>other else "S",
                    "pts":score,"tier":level,
                    "minutes":_minutes(item.get("MIN")) if level!="points" else None,
                    "starting":item.get("SF") if level!="points" else None,
                    "fouls":_positive_int(item.get("F_C")) if level!="points" and "F_C" in item else None,
                    "r2":_positive_int(item.get("2PT_R")) if level!="points" and "2PT_R" in item else None,
                    "r3":_positive_int(item.get("3PT_R")) if level!="points" and "3PT_R" in item else None,
                    "tlr":_positive_int(item.get("TL_R")) if level!="points" and "TL_R" in item else None,
                    "tlt":_positive_int(item.get("TL_T")) if level!="points" and "TL_T" in item else None,
                    "pm":int(item.get("PM",0)) if level!="points" and "PM" in item else None,
                    "r2t":_positive_int(item.get("2PT_T")) if verified_full and "2PT_T" in item else None,
                    "r3t":_positive_int(item.get("3PT_T")) if verified_full and "3PT_T" in item else None,
                    "reb":(
                        int(item.get("RIM_O",0))+int(item.get("RIM_D",0))
                        if verified_full and "RIM_O" in item and "RIM_D" in item else None
                    ),
                    "ass":_positive_int(item.get("ASS")) if verified_full and "ASS" in item else None,
                    "eff":item.get("EFF",item.get("VAL")) if verified_full else None,
                }
                entry["games"].append(rec)
    for info in catalog.values():
        info["games"].sort(key=lambda g:(g["round"],g["id"]))
        info["covered_team_games"]=len(team_coverage[(info["group"],info["team"])])
        info["total_team_games"]=int(len(games_df[
            games_df["Stato"].astype(str).str.strip().str.casefold().eq("giocata") &
            ((games_df["Casa"]==info["team"])|(games_df["Trasferta"]==info["team"]))
        ]))
    return catalog


def summary(info):
    logs=info["games"]
    nums=[int(x["pts"]) for x in logs]
    total=sum(nums)
    count=len(logs)
    result={
        "points":total,"rows":count,
        "max":max(nums,default=None),
        "avg":(total/count if count else None) if info["level"]!="points" else None,
        "recent_avg":(sum(nums[-5:])/len(nums[-5:]) if nums else None),
        "recent_sample":min(5,count),
        "share":(
            100*total/sum(g["team_score"] for g in logs)
            if logs and sum(g["team_score"] for g in logs) else None
        ),
        "stddev":statistics.pstdev(nums) if count>=2 else None,
        "minutes_avg":None,"fouls_avg":None,"tl_pct":None,
        "r2":None,"r3":None,"tlr":None,"composition":None,
        "r2_pct":None,"r3_pct":None,
        "reb_avg":None,"ass_avg":None,"eff_avg":None,
    }
    if info["level"]=="points":
        return result
    known=[g["minutes"] for g in logs if g["minutes"] is not None]
    result["minutes_avg"]=sum(known)/len(known) if known else None
    fl=[g["fouls"] for g in logs if g["fouls"] is not None]
    result["fouls_avg"]=sum(fl)/len(fl) if fl else None
    attempted=[g for g in logs if g["tlr"] is not None and g["tlt"] is not None]
    tr=sum(g["tlr"] for g in attempted)
    tt=sum(g["tlt"] for g in attempted)
    if tt>0 and all(g["tlr"]<=g["tlt"] for g in attempted):
        result["tl_pct"]=100*tr/tt
    if info["level"]=="full":
        for shot,att,out_key in (
            ("r2","r2t","r2_pct"),("r3","r3t","r3_pct")
        ):
            valid=[g for g in logs if g[shot] is not None and g[att] is not None]
            attempts=sum(g[att] for g in valid)
            makes=sum(g[shot] for g in valid)
            if (len(valid)==len(logs) and attempts>0
                    and all(g[shot]<=g[att] for g in valid)):
                result[out_key]=100*makes/attempts
        for key,out_key in (
            ("reb","reb_avg"),("ass","ass_avg"),("eff","eff_avg")
        ):
            values=[]
            for g in logs:
                try:
                    value=float(g[key])
                    if math.isfinite(value):
                        values.append(value)
                except (TypeError,ValueError):
                    pass
            if values:
                result[out_key]=sum(values)/len(values)
    if logs and all(
        g["r2"] is not None and g["r3"] is not None and g["tlr"] is not None
        for g in logs
    ):
        r2=sum(g["r2"] for g in logs)
        r3=sum(g["r3"] for g in logs)
        tlr=sum(g["tlr"] for g in logs)
        result["r2"],result["r3"],result["tlr"]=r2,r3,tlr
        if 2*r2+3*r3+tlr==total:
            result["composition"]={
                "Da 2":2*r2,"Da 3":3*r3,"Liberi":tlr
            }
    return result


def compare_metrics(one,two):
    """Shared, actually available data; no fabricated B/C PPG comparison."""
    a,b=summary(one),summary(two)
    return {
        "one":a,"two":b,
        "shared_minutes":one["level"]!="points" and two["level"]!="points"
                          and a["minutes_avg"] is not None and b["minutes_avg"] is not None,
        "shared_ppg":one["level"]!="points" and two["level"]!="points"
                          and a["avg"] is not None and b["avg"] is not None,
        "both_full":one["level"]=="full" and two["level"]=="full",
    }


def _fmt(value,suffix="",digits=1):
    if value is None:
        return "—"
    if isinstance(value,(int,float)) and math.isfinite(float(value)):
        return f"{value:.{digits}f}{suffix}"
    return "—"


def _stat_tiles(items):
    return (
        '<div class="pp48-stats">'+''.join(
            '<div class="pp48-stat">'
            f'<div class="pp48-stat-label">{html.escape(label)}</div>'
            f'<div class="pp48-stat-value">{html.escape(str(value))}</div></div>'
            for label,value in items
        )+'</div>'
    )


def _insight(label,value,explanation):
    return (
        '<div class="pp48-insight">'
        f'<div class="pp48-insight-title">{html.escape(label)}</div>'
        f'<div class="pp48-insight-value">{html.escape(str(value))}</div>'
        f'<div class="pp48-insight-note">{html.escape(explanation)}</div></div>'
    )


def _trend_chart(logs,col,baseline=None):
    rows=[]
    for i,g in enumerate(logs,1):
        value=g.get(col)
        if value is None:
            continue
        rows.append({
            "Giornata":int(g["round"]),
            "Sequenza":i,
            "Valore":float(value),
            "Avversaria":g["opponent"],
            "Gara":f'{g["team_score"]}-{g["opp_score"]}',
            "Campo":g["venue"],
            "ID":g["id"],
        })
    if not rows:
        st.info("Nessuna registrazione attendibile disponibile per questo grafico.")
        return
    frame=pd.DataFrame(rows)
    spec={
        "height":280,
        "layer":[{
            "mark":{
                "type":"line","strokeWidth":3,"color":"#55b6ef",
                "point":{"filled":True,"fill":"#f2c466","size":70}
            },
            "encoding":{
                "x":{"field":"Sequenza","type":"quantitative",
                     "axis":{"title":"Partite con tabellino", "tickMinStep":1}},
                "y":{"field":"Valore","type":"quantitative",
                     "scale":{"zero":False},"axis":{"title":col}},
                "tooltip":[
                    {"field":"Giornata"},
                    {"field":"Avversaria"},{"field":"Campo"},
                    {"field":"Valore","format":".1f"},{"field":"Gara"},
                ],
            }
        }],
        "config":{"view":{"stroke":None}}
    }
    if baseline is not None:
        spec["layer"].append({
            "mark":{"type":"rule","strokeDash":[5,5],
                    "color":"#f2c466","strokeWidth":1.5},
            "encoding":{"y":{"datum":float(baseline)}}
        })
    st.vega_lite_chart(frame,spec,width="stretch")


def _overview(info,s):
    entries=[
        ("Punti censiti",s["points"]),
        ("Partite con voce",s["rows"]),
        ("Miglior gara",s["max"] if s["max"] is not None else "—"),
        ("Punti/gara censita",_fmt(s["avg"]) if info["level"]!="points" else "N/D"),
    ]
    st.markdown(_stat_tiles(entries),unsafe_allow_html=True)
    st.caption(
        f'Copertura squadra: {info["covered_team_games"]}/{info["total_team_games"]} '
        "partite concluse con un tabellino di squadra disponibile. "
        "Le presenze reali non possono essere ricostruite dalle partite prive di dati."
    )
    if info["level"]=="points":
        st.info(
            "Scoring Only: i punti possono essere presenti soltanto per alcuni "
            "giocatori o gare. Non sono disponibili minuti, presenze complete "
            "né media punti stagionale ufficiale."
        )
    else:
        m=s["minutes_avg"]
        f=s["fouls_avg"]
        a,b,c=st.columns(3)
        a.metric("Minuti / voce",_fmt(m))
        b.metric("Falli / voce",_fmt(f))
        c.metric("Tiri liberi",_fmt(s["tl_pct"],"%"))
        st.caption("Le medie sono calcolate sulle righe realmente censite. "
                   "I tentativi da 2 e da 3 degli avversari di Toritto "
                   "non sono disponibili e non vengono stimati.")
        if s["composition"] is not None:
            st.markdown("#### Da dove arrivano i punti")
            data=pd.DataFrame([
                {"Tipo":k,"Punti":v} for k,v in s["composition"].items()
            ])
            st.bar_chart(data,x="Tipo",y="Punti",horizontal=True,height=160)
        else:
            st.caption(
                "Grafico sulla distribuzione dei punti non mostrato: "
                "somma 2PT/3PT/TL assente o non coerente con i punti registrati."
            )
    st.markdown("### 🔥 Player Insights")
    recent=s["recent_avg"]
    season=(s["points"]/s["rows"]) if s["rows"] else None
    delta=recent-season if recent is not None and season is not None else None
    last=info["games"][-5:]
    high=max(info["games"],key=lambda x:x["pts"],default=None)
    consistency=_fmt(s["stddev"]) if s["stddev"] is not None else "—"
    cards=[
        _insight("🔥 Ultime cinque voci",_fmt(recent),
                 f'Media su {s["recent_sample"]} tabellini con il giocatore, '
                 "non necessariamente su cinque presenze consecutive."),
        _insight("📈 Scostamento recente",
                 f'{delta:+.1f}' if delta is not None else "—",
                 "Variazione rispetto alla media delle sole gare censite; "
                 "non è un confronto con partite prive di tabellino."),
        _insight("🎯 Variabilità",consistency,
                 "Deviazione standard dei punti nelle gare disponibili; "
                 "serve un campione di almeno due partite."),
        _insight("🏅 Season High",
                 f'{high["pts"]} PUN' if high else "—",
                 (f'Giornata {high["round"]} contro {high["opponent"]}'
                  if high else "Nessuna gara censita.")),
        _insight("📊 Quota punti squadra",_fmt(s["share"],"%"),
                 "Punti del giocatore / punti della squadra SOLO "
                 "nelle partite in cui il giocatore è riportato."),
    ]
    st.markdown('<div class="pp48-insight-grid">'+''.join(cards)+'</div>',
                unsafe_allow_html=True)
    if info["level"]=="full":
        st.markdown("#### Statistiche avanzate Toritto")
        c1,c2,c3=st.columns(3)
        c1.metric("Rimbalzi / voce",_fmt(s["reb_avg"]))
        c2.metric("Assist / voce",_fmt(s["ass_avg"]))
        c3.metric("Valutazione / voce",_fmt(s["eff_avg"]))
        st.markdown("#### Precisione al tiro")
        x,y,z=st.columns(3)
        x.metric("Tiri da 2",_fmt(s["r2_pct"],"%"))
        y.metric("Tiri da 3",_fmt(s["r3_pct"],"%"))
        z.metric("Tiri liberi",_fmt(s["tl_pct"],"%"))
        st.caption(
            "Percentuali calcolate soltanto dove sono presenti i tentativi "
            "verificati. Le celle non disponibili restano vuote (—)."
        )


def _trend(info,s):
    st.markdown("### 📈 Andamento stagionale")
    cols={"Punti":"pts"}
    if info["level"]!="points":
        cols.update({
            "Minuti":"minutes","Tiri da 3 segnati":"r3",
            "Tiri da 2 segnati":"r2","Tiri liberi realizzati":"tlr",
            "Falli commessi":"fouls","Plus/Minus":"pm",
        })
    if info["level"]=="full":
        cols.update({"Rimbalzi":"reb","Assist":"ass","Valutazione":"eff"})
    choice=st.selectbox("Statistica da visualizzare",list(cols),key="pp48_trend_stat")
    key=cols[choice]
    values=[g[key] for g in info["games"] if g.get(key) is not None]
    baseline=sum(values)/len(values) if values else None
    _trend_chart(info["games"],key,baseline)
    st.caption(
        "Asse orizzontale: sequenza delle partite con dati, non calendario continuo. "
        "La linea tratteggiata rappresenta la media delle sole registrazioni disponibili."
    )
    if info["level"]=="points":
        st.caption("Per B/C non vengono attribuiti zero punti nelle partite "
                   "senza voce del giocatore.")


def _game_log(info):
    st.markdown("### 📅 Storico delle prestazioni")
    a,b=st.columns(2)
    with a:
        venue=st.selectbox("Campo",["Tutti","Casa","Trasferta"],key="pp48_venue")
    with b:
        opponents=sorted(set(g["opponent"] for g in info["games"]))
        opp=st.selectbox("Avversaria",["Tutte"]+opponents,key="pp48_opponent")
    rows=[
        g for g in info["games"]
        if (venue=="Tutti" or g["venue"]==venue)
        and (opp=="Tutte" or g["opponent"]==opp)
    ]
    if not rows:
        st.info("Nessuna prestazione corrisponde ai filtri.")
        return
    descending=st.toggle("Gare più recenti prima",value=True,key="pp48_desc")
    rows=sorted(rows,key=lambda g:(g["round"],g["id"]),reverse=descending)
    frame=[]
    for g in rows:
        record={
            "Giornata":g["round"],"Data":g["date"],
            "Avversaria":g["opponent"],"Campo":g["venue"],
            "Esito":g["result"],"Risultato":f'{g["team_score"]}-{g["opp_score"]}',
            "Punti":g["pts"],
        }
        if info["level"]!="points":
            record.update({
                "MIN":_fmt(g["minutes"]) if g["minutes"] is not None else "—",
                "Q5": "Sì" if g["starting"] else ("No" if g["starting"] is False else "—"),
                "2PT segnati":g["r2"] if g["r2"] is not None else "—",
                "3PT segnati":g["r3"] if g["r3"] is not None else "—",
                "TL R/T": (
                    f'{g["tlr"]}/{g["tlt"]}'
                    if g["tlr"] is not None and g["tlt"] is not None else "—"
                ),
                "Falli":g["fouls"] if g["fouls"] is not None else "—",
                "+/-":g["pm"] if g["pm"] is not None else "—",
            })
        if info["level"]=="full":
            record.update({
                "2PT tentati":g["r2t"] if g["r2t"] is not None else "—",
                "3PT tentati":g["r3t"] if g["r3t"] is not None else "—",
                "Rimbalzi":g["reb"] if g["reb"] is not None else "—",
                "Assist":g["ass"] if g["ass"] is not None else "—",
                "Valutazione":g["eff"] if g["eff"] is not None else "—",
            })
        frame.append(record)
    st.dataframe(pd.DataFrame(frame),hide_index=True,width="stretch")
    st.caption(f"{len(rows)} tabellini filtrati. I valori assenti non sono zeri.")
    choices={
        f'G{g["round"]:02d} · {g["opponent"]} · {g["pts"]} PUN':g["id"]
        for g in rows
    }
    selected=st.selectbox("Apri partita nel Match Center",list(choices),
                          key="pp48_game")
    if st.button("🏀 Apri Match Center",key="pp48_open_match"):
        st.query_params.clear()
        st.query_params["match"]=choices[selected]
        st.rerun()


def _comparison(info,catalog):
    st.markdown("### ⚔️ Player Comparison")
    selection={
        f'{row["player"]} · {row["team"]} ({row["group"][-1]})':key
        for key,row in sorted(
            catalog.items(),key=lambda p:(p[1]["group"],p[1]["team"],p[1]["player"])
        )
        if row is not info
    }
    if not selection:
        st.info("Servono almeno due giocatori con dati disponibili.")
        return
    choice=st.selectbox("Confronta con",list(selection),key="pp48_compare")
    contender=catalog[selection[choice]]
    metrics=compare_metrics(info,contender)
    first,second=metrics["one"],metrics["two"]
    display=[
        ("Punti disponibili",first["points"],second["points"]),
        ("Gare con voce",first["rows"],second["rows"]),
        ("Miglior partita",first["max"],second["max"]),
        ("Quota punti squadra",_fmt(first["share"],"%"),_fmt(second["share"],"%")),
    ]
    if metrics["shared_ppg"]:
        display.append(("Media per voce censita",_fmt(first["avg"]),_fmt(second["avg"])))
    if metrics["shared_minutes"]:
        display.append(("Minuti per voce",_fmt(first["minutes_avg"]),_fmt(second["minutes_avg"])))
    if info["level"]!="points" and contender["level"]!="points":
        for name,key in (
            ("Tiri da 2 realizzati","r2"),
            ("Tiri da 3 realizzati","r3"),
            ("Tiri liberi (%)","tl_pct"),
        ):
            if first[key] is not None and second[key] is not None:
                display.append((name,_fmt(first[key]),_fmt(second[key])))
    if metrics["both_full"]:
        for name,key in (
            ("Tiri da 2 (%)","r2_pct"),
            ("Tiri da 3 (%)","r3_pct"),
            ("Rimbalzi / voce","reb_avg"),
            ("Assist / voce","ass_avg"),
            ("Valutazione / voce","eff_avg"),
        ):
            if first[key] is not None and second[key] is not None:
                display.append((name,_fmt(first[key]),_fmt(second[key])))
    st.dataframe(pd.DataFrame([
        {"Statistica":x,info["player"]:a,contender["player"]:b}
        for x,a,b in display
    ]),hide_index=True,width="stretch")
    st.caption(
        "Confronto fra i dati effettivamente raccolti: stagioni con coperture "
        "diverse NON consentono una graduatoria definitiva. "
        "Le medie PPG non sono presentate per giocatori B/C."
    )
    chart=[]
    for player in (info,contender):
        for g in player["games"]:
            chart.append({
                "Giornata":g["round"],"Punti":g["pts"],
                "Giocatore":player["player"]+" · "+player["team"],
                "Partita":g["id"],
            })
    if chart:
        df=pd.DataFrame(chart)
        st.vega_lite_chart(df,{
            "height":260,
            "mark":{"type":"line","point":True,"strokeWidth":2.5},
            "encoding":{
                "x":{"field":"Giornata","type":"quantitative",
                     "axis":{"title":"Giornata campionato","tickMinStep":1}},
                "y":{"field":"Punti","type":"quantitative",
                     "axis":{"title":"Punti registrati"}},
                "color":{"field":"Giocatore","type":"nominal",
                         "legend":{"orient":"bottom"}},
                "tooltip":[{"field":"Giocatore"},{"field":"Giornata"},
                           {"field":"Punti"},{"field":"Partita"}],
            },
            "config":{"view":{"stroke":None}},
        },width="stretch")
        st.caption("I segmenti uniscono solo giornate con punti registrati: "
                   "non implicano presenze o punteggi nelle giornate mancanti.")


def render_profile(team,player,games_df,details,scorers,logo_map):
    """Standalone player page, accessible from legacy ?team=...&player=... links."""
    st.markdown(CSS,unsafe_allow_html=True)
    if st.button("← Torna alla squadra",key="pp48_back_team"):
        st.query_params.clear()
        st.query_params["team"]=team
        st.rerun()
    catalog=collect_catalog(games_df,details,scorers)
    key=(team,norm(player))
    info=catalog.get(key)
    if not info:
        st.warning(
            "Non risultano tabellini individuali verificati per questo "
            "giocatore e questa squadra. Non viene creato un profilo con zeri fittizi."
        )
        st.caption("Verifica che il nominativo coincida con quello del tabellino "
                   "e che i dati della partita siano disponibili.")
        return
    s=summary(info)
    photo=_photo_source(get_optional_photos(),team,info["player"])
    face=(f'<img src="{html.escape(photo,quote=True)}" alt="Foto di {html.escape(info["player"],quote=True)}"/>'
          if photo else '<span aria-label="Foto non disponibile">👤</span>')
    logo=logo_map.get(f"raw_src::{team}","")
    logotag=(f'<img class="pp48-teamlogo" src="{html.escape(logo,quote=True)}" alt=""/>'
             if logo else "🏀")
    number=info.get("jersey")
    jersey=(f'<span class="pp48-num">#{html.escape(str(number))}</span>'
            if number is not None else "")
    st.markdown(
        '<div class="pp48-hero"><div class="pp48-row">'
        f'<div class="pp48-portrait">{face}</div>'
        '<div style="flex:1;min-width:150px">'
        f'<div class="pp48-kicker">Player Profile 2.0 · {html.escape(info["group"])}</div>'
        f'<div class="pp48-name">{html.escape(info["player"])}</div>'
        f'<div class="pp48-meta">{jersey}{logotag}'
        f'<span>{html.escape(team)}</span><span>• {LEVELS[info["level"]]}</span></div>'
        '<div class="pp48-meta">Stagione regolare 2026/27 · Dati realmente registrati</div>'
        '</div></div></div>',unsafe_allow_html=True,
    )
    st.caption(
        "Collegamento diretto alla scheda: "
        f"?team={quote(team,safe='')}&player={quote(info['player'],safe='')}"
    )
    overview_tab,trend_tab,log_tab,compare_tab=st.tabs([
        "📊 Overview","📈 Andamento","📅 Game Log","⚔️ Confronto"
    ])
    with overview_tab:
        _overview(info,s)
    with trend_tab:
        _trend(info,s)
    with log_tab:
        _game_log(info)
    with compare_tab:
        _comparison(info,catalog)


def test_player_profile():
    games=pd.DataFrame([
        {"ID_Partita":"A01_01","Girone":"Girone A","Giornata":1,
         "Stato":"Giocata","Casa":TORITTO,"Trasferta":"OTHER",
         "Punti_Casa":82,"Punti_Trasferta":65,"Data":"01/11/2026"},
        {"ID_Partita":"A02_02","Girone":"Girone A","Giornata":2,
         "Stato":"Giocata","Casa":"OTHER","Trasferta":TORITTO,
         "Punti_Casa":55,"Punti_Trasferta":75,"Data":"08/11/2026"},
        {"ID_Partita":"B01_03","Girone":"Girone B","Giornata":1,
         "Stato":"Giocata","Casa":"CLUB B","Trasferta":"CLUB C",
         "Punti_Casa":64,"Punti_Trasferta":70,"Data":"01/11/2026"},
    ])
    d={
        "A01_01":{
            "home_players":[{
                "Giocatore":"Mario Rossi","NUM":"0","PUN":22,"MIN":"25:30",
                "SF":True,"F_C":2,"2PT_R":5,"3PT_R":3,"TL_R":3,"TL_T":5,
                "RIM_O":2,"RIM_D":5,"ASS":4,"2PT_T":9,"3PT_T":7,"PM":5,
            }],
            "away_players":[{
                "Giocatore":"Luca Verdi","PUN":11,"MIN":"20:00",
                "2PT_R":3,"3PT_R":1,"TL_R":2,"TL_T":3,
                "2PT_T":3,"3PT_T":1,
            }],
        },
        "A02_02":{"home_players":[],"away_players":[{
            "Giocatore":"Mario Rossi","NUM":"0","PUN":11,"MIN":"15:00",
            "2PT_R":3,"3PT_R":1,"TL_R":2,"TL_T":4,"RIM_O":1,"RIM_D":2,
            "ASS":1,"2PT_T":5,"3PT_T":4,
        }]},
    }
    bc={"B01_03":{"home":[{"Giocatore":"Andrea Neri","PUN":30},
                          {"Giocatore":"Simone Belli","PUN":34}],
                    "away":[{"Giocatore":"Roberto Blu","PUN":70}]}}
    before=json.dumps((d,bc),sort_keys=True)
    catalog=collect_catalog(games,d,bc)
    assert len(catalog)==5
    toritto=catalog[(TORITTO,norm("Mario Rossi"))]
    basic=catalog[("OTHER",norm("Luca Verdi"))]
    only=catalog[("CLUB B",norm("Andrea Neri"))]
    assert toritto["jersey"]=="0"
    assert toritto["level"]=="full" and basic["level"]=="basic"
    assert only["level"]=="points"
    ts=summary(toritto)
    assert ts["points"]==33 and ts["rows"]==2
    assert round(ts["avg"],1)==16.5
    assert round(ts["minutes_avg"],2)==20.25
    assert summary(only)["avg"] is None
    assert summary(only)["minutes_avg"] is None
    assert not compare_metrics(toritto,only)["shared_ppg"]
    assert compare_metrics(toritto,basic)["shared_ppg"]
    assert summary(toritto)["composition"]=={
        "Da 2":16,"Da 3":12,"Liberi":5,
    }
    # Corrupted game scorer sums must not reach public profile.
    invalid={"B01_03":{"home":[{"Giocatore":"Andrea Neri","PUN":63}]}}
    assert ("CLUB B",norm("Andrea Neri")) not in collect_catalog(games,d,invalid)
    assert json.dumps((d,bc),sort_keys=True)==before
    assert _minutes("13:59") is not None and _minutes("13:99") is None
    return True


if __name__=="__main__":
    assert test_player_profile()
    print("Player Profile 2.0 v48: tests OK")

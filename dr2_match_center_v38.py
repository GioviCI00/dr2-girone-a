"""DR2 Puglia v38 — Match Center 2.0.

Read-only game analysis built solely from existing completed-game quarter scores,
final scores and recorded player boxscores. Does not mutate Streamlit state or
GitHub JSON files.

IMPORTANT: progress is cumulative ONLY at the end of each period; these data
are not live, minute-by-minute play-by-play.
"""
from __future__ import annotations

import html
import re
from typing import Any
import pandas as pd
import streamlit as st

STYLES = """
<style>
.mc38-intro{
 background:radial-gradient(ellipse at 91% -8%,rgba(70,174,255,.17),transparent 56%),
 linear-gradient(117deg,#102843,#0c172a);
 border:1px solid #34516e;border-radius:17px;padding:21px 23px;margin:17px 0 15px;
}
.mc38-kicker{color:#7ed4ff;letter-spacing:1.55px;font-weight:900;font-size:10px;text-transform:uppercase}
.mc38-title{color:#f5faff;font-size:clamp(23px,3vw,30px);font-weight:950;margin:5px 0}
.mc38-description{color:#abc6df;font-size:12px;line-height:1.7}
.mc38-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:10px 0 17px}
.mc38-kpi{background:linear-gradient(145deg,#172e4a,#102239);border:1px solid #31516b;border-radius:13px;padding:15px;min-width:0}
.mc38-label{font-size:10px;letter-spacing:.65px;color:#a8c7e0;font-weight:850;text-transform:uppercase}
.mc38-value{font-size:clamp(18px,2.4vw,27px);font-weight:950;color:#fff;margin:6px 0;overflow-wrap:anywhere}
.mc38-note{font-size:10px;color:#9eb9d1;line-height:1.6}
.mc38-section{margin:14px 0 12px;border-bottom:1px solid #304963;padding:7px 0 13px}
.mc38-title-sm{font-size:19px;color:#f5faff;font-weight:900}
.mc38-muted{font-size:11px;color:#a8c0d7;line-height:1.6}
.mc38-score-duel{display:grid;grid-template-columns:minmax(0,1fr) 68px minmax(0,1fr);align-items:center;
gap:12px;background:#10233b;border:1px solid #304d6a;border-radius:14px;padding:15px;margin:10px 0}
.mc38-team{font-size:12px;color:#eaf6ff;font-weight:850;line-height:1.5;overflow-wrap:anywhere}
.mc38-total{font-size:clamp(22px,3vw,32px);font-weight:950;color:#fff;margin:7px 0 3px}
.mc38-verse{font-size:14px;font-weight:950;color:#7dc9f7;text-align:center}
.mc38-period-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:11px 0}
.mc38-period{background:linear-gradient(155deg,#172f4a,#0d2138);border-top:3px solid var(--period-accent,#65bcff);
border-left:1px solid #31506a;border-right:1px solid #31506a;border-bottom:1px solid #31506a;
border-radius:12px;padding:14px}
.mc38-period-name{color:#a5c9e6;font-size:10px;font-weight:900;letter-spacing:1px;text-transform:uppercase}
.mc38-period-score{font-size:24px;color:#fff;font-weight:950;margin:7px 0}
.mc38-period-note{font-size:11px;color:#adc3d9}
.mc38-players{background:linear-gradient(140deg,#142c47,#0e2035);
border:1px solid #31506d;border-radius:13px;padding:16px;margin:10px 0}
.mc38-players-head{font-size:13px;font-weight:900;color:#f1f8ff;margin:3px 0 9px;overflow-wrap:anywhere}
.mc38-player-row{display:flex;align-items:center;justify-content:space-between;gap:12px;
border-top:1px solid #35516b;padding:10px 0}
.mc38-player-name{font-size:12px;font-weight:800;color:#edf6ff;overflow-wrap:anywhere}
.mc38-player-meta{font-size:10px;color:#9fbad3;margin-top:3px}
.mc38-player-points{font-size:20px;color:#fff;font-weight:950;white-space:nowrap}
.mc38-legend{font-size:11px;line-height:1.6;color:#9fbad3;margin:10px 0 15px}
@media(max-width:720px){
.mc38-intro{padding:15px}
.mc38-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.mc38-kpi{padding:11px}
.mc38-score-duel{grid-template-columns:minmax(0,1fr) 38px minmax(0,1fr);padding:10px;gap:7px}
.mc38-total{font-size:22px}
.mc38-period{padding:11px}
.mc38-players{padding:12px}
}
</style>
"""


def _safe(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _points(value: Any) -> int | None:
    try:
        n = int(value)
        if n < 0:
            return None
        if isinstance(value, float) and not value.is_integer():
            return None
        if str(value).strip().endswith(".5"):
            return None
        return n
    except (TypeError, ValueError, OverflowError):
        return None


def _vector(value: Any) -> list[int] | None:
    if not isinstance(value, (tuple, list)) or len(value) != 4:
        return None
    numbers = [_points(v) for v in value]
    if any(n is None for n in numbers):
        return None
    return numbers


def _hex(value: Any, fallback="#57b9fb") -> str:
    text = str(value or "")
    return text if re.fullmatch(r"#[a-fA-F0-9]{6}",text) else fallback


def analyze_periods(is_played: bool, final_home: int, final_away: int, detail: dict) -> dict:
    """Return a strictly validated end-of-quarter progress timeline.
    The graph never estimates scoring within a quarter.
    """
    if not is_played:
        return {"available":False,"reason":"La gara non è ancora disputata."}
    home = _vector(detail.get("quarters_home", []))
    away = _vector(detail.get("quarters_away", []))
    ot_h = _points(detail.get("ot_home", 0))
    ot_a = _points(detail.get("ot_away", 0))
    if home is None or away is None or ot_h is None or ot_a is None:
        return {"available":False,"reason":"Parziali mancanti o non validi."}
    if not any(home) and not any(away):
        return {"available":False,"reason":"I quattro quarti non sono ancora stati inseriti."}
    if final_home != sum(home) + ot_h or final_away != sum(away) + ot_a:
        return {"available":False,
                "reason":"Parziali non coerenti con il risultato finale: grafico disattivato per evitare dati errati."}
    labels=["Inizio","1°Q","2°Q","3°Q","4°Q"]
    home_values=[0]
    away_values=[0]
    for i in range(4):
        home_values.append(home_values[-1]+home[i])
        away_values.append(away_values[-1]+away[i])
    period_home=list(home)
    period_away=list(away)
    if ot_h or ot_a:
        labels.append("OT")
        home_values.append(home_values[-1]+ot_h)
        away_values.append(away_values[-1]+ot_a)
        period_home.append(ot_h)
        period_away.append(ot_a)
    deltas=[h-a for h,a in zip(home_values,away_values)]
    halftime_home=home[0]+home[1]
    halftime_away=away[0]+away[1]
    second_home=home[2]+home[3]
    second_away=away[2]+away[3]
    best_q=max(range(4),key=lambda i:abs(home[i]-away[i]))
    return {
        "available":True,
        "labels":labels,"home":home,"away":away,
        "period_home":period_home,"period_away":period_away,
        "cumulative_home":home_values,"cumulative_away":away_values,
        "deltas":deltas,
        "halftime":(halftime_home,halftime_away),
        "second_half":(second_home,second_away),
        "ot":(ot_h,ot_a),
        "decisive_quarter":best_q+1,
        "decisive_margin":abs(home[best_q]-away[best_q]),
        "lead_at_half":"Casa" if halftime_home>halftime_away else
                       "Ospite" if halftime_home<halftime_away else "Parità",
        "comeback_from_halftime":(
            (halftime_home<halftime_away and final_home>final_away) or
            (halftime_away<halftime_home and final_away>final_home)
        ),
    }


def player_leaders(detail: dict, side: str, final_score: int) -> dict:
    """Top scorers only from the actual recorded player rows.
    Missing/partial individual boxscores must not be interpreted as a team-wide zero.
    """
    rows = detail.get("home_players" if side=="Casa" else "away_players",[])
    if not isinstance(rows,list):
        rows=[]
    items=[]
    for player in rows:
        if not isinstance(player,dict):
            continue
        name=str(player.get("Giocatore","") or "").strip()
        if not name:
            continue
        score=_points(player.get("PUN",None))
        if score is None:
            continue
        raw_num = player.get("NUM", "")
        jersey = str(raw_num).strip() if raw_num is not None else ""
        items.append({"name":name,"num":jersey,"pts":score,
                      "min":str(player.get("MIN","") or "").strip()})
    items.sort(key=lambda p:(-p["pts"],p["name"].casefold()))
    total=sum(p["pts"] for p in items)
    return {
        "players":items, "total":total,"count":len(items),
        "complete":len(items)>0 and total==final_score,
        "with_boxscore":len(items)>0,
    }


def _heading(headline: str, note: str):
    st.markdown(
        '<div class="mc38-section">'
        f'<div class="mc38-title-sm">{_safe(headline)}</div>'
        f'<div class="mc38-muted">{_safe(note)}</div></div>',
        unsafe_allow_html=True,
    )


def _score_label(score_pair: tuple[int,int]) -> str:
    return f"{score_pair[0]}–{score_pair[1]}"


def _team_logo(team: str, logo_getter):
    picture = logo_getter(team) if logo_getter else None
    if picture:
        st.image(picture[0] if isinstance(picture,tuple) else picture,width=62)
    else:
        st.markdown("🏀")


def _render_progress(analysis: dict, home_team: str, away_team: str,
                     color_home: str, color_away: str):
    _heading("Evoluzione del punteggio",
             "Punti cumulati alla fine di ogni quarto, non andamento minuto per minuto.")
    labels=analysis["labels"]
    data=pd.DataFrame(
        [{"Periodo":name,"Ordine":i,"Squadra":team,"Punti":values[i]}
         for team,values in ((home_team,analysis["cumulative_home"]),
                             (away_team,analysis["cumulative_away"]))
         for i,name in enumerate(labels)]
    )
    top=max(analysis["cumulative_home"][-1],analysis["cumulative_away"][-1])
    st.vega_lite_chart(data,{
        "height":330,
        "mark":{"type":"line","strokeWidth":3,
                "point":{"filled":True,"size":90}},
        "encoding":{
            "x":{"field":"Periodo","type":"ordinal","sort":labels,
                 "axis":{"title":None,"labelColor":"#b9d1e4","labelAngle":0}},
            "y":{"field":"Punti","type":"quantitative",
                 "scale":{"domain":[0,max(10,top+7)],"zero":True},
                 "axis":{"title":"Punti cumulati","labelColor":"#b9d1e4",
                         "titleColor":"#b9d1e4","gridColor":"#2a4662"}},
            "color":{"field":"Squadra","type":"nominal",
                     "scale":{"domain":[home_team,away_team],
                              "range":[color_home,color_away]},
                     "legend":{"orient":"bottom","labelColor":"#e0e9f4"}},
            "tooltip":[{"field":"Periodo"},{"field":"Squadra"},
                       {"field":"Punti","type":"quantitative"}]
        },
        "config":{"view":{"stroke":None}}
    },use_container_width=True)
    st.markdown(
        '<div class="mc38-legend">Le linee collegano esclusivamente i punteggi '
        'registrati al termine dei periodi. Non indicano gli eventi o '
        'i cambi di vantaggio verificatisi all’interno di ciascun quarto.</div>',
        unsafe_allow_html=True,
    )
    _heading("Il peso di ogni quarto",
             "Differenza punti nel singolo periodo, dal punto di vista della squadra di casa.")
    period_names=labels[1:]
    diff_rows=[
        {"Periodo":period_names[i],
         "Differenziale":analysis["period_home"][i]-analysis["period_away"][i],
         "Casa":analysis["period_home"][i],
         "Trasferta":analysis["period_away"][i],
         "Vantaggio":home_team if analysis["period_home"][i]>analysis["period_away"][i]
                     else away_team if analysis["period_home"][i]<analysis["period_away"][i]
                     else "Parità"}
        for i in range(len(period_names))
    ]
    diff_df=pd.DataFrame(diff_rows)
    st.vega_lite_chart(diff_df,{
        "height":245,
        "mark":{"type":"bar","cornerRadiusEnd":4},
        "encoding":{
            "x":{"field":"Periodo","type":"ordinal","sort":period_names,
                 "axis":{"title":None,"labelColor":"#bdcfe2","labelAngle":0}},
            "y":{"field":"Differenziale","type":"quantitative",
                 "axis":{"title":"Casa − Trasferta",
                         "labelColor":"#bdcfe2","gridColor":"#2b4561"}},
            "color":{"condition":{"test":"datum.Differenziale >= 0",
                                  "value":color_home},
                     "value":color_away},
            "tooltip":[{"field":"Periodo"},{"field":"Casa","type":"quantitative"},
                       {"field":"Trasferta","type":"quantitative"},
                       {"field":"Differenziale","type":"quantitative","format":"+d"}]
        },
        "config":{"view":{"stroke":None}}
    },use_container_width=True)


def _render_compare(analysis: dict, home_team: str, away_team: str,
                    color_home: str, color_away: str, logo_getter):
    _heading("Confronto per periodo",
             "Punteggio per quarto e per tempo. I supplementari, se presenti, sono separati.")
    left,right=st.columns(2,gap="medium")
    with left:
        with st.container(border=True):
            _team_logo(home_team,logo_getter)
            st.markdown(f'<div class="mc38-team">{_safe(home_team)}</div>',
                        unsafe_allow_html=True)
            st.caption("Casa")
    with right:
        with st.container(border=True):
            _team_logo(away_team,logo_getter)
            st.markdown(f'<div class="mc38-team">{_safe(away_team)}</div>',
                        unsafe_allow_html=True)
            st.caption("Trasferta")
    first=analysis["halftime"]
    second=analysis["second_half"]
    period_card=[]
    for label, h, a, idx in [
        ("1° TEMPO", first[0],first[1],0),
        ("2° TEMPO", second[0],second[1],1),
        ("DOPO 4 QUARTI", sum(analysis["home"]),sum(analysis["away"]),2)
    ]:
        diff=h-a
        period_card.append(
            f'<div class="mc38-period" style="--period-accent:{color_home if diff>=0 else color_away}">'
            f'<div class="mc38-period-name">{_safe(label)}</div>'
            f'<div class="mc38-period-score">{h}–{a}</div>'
            f'<div class="mc38-period-note">Δ casa {diff:+d}</div></div>')
    if any(analysis["ot"]):
        h,a=analysis["ot"]
        period_card.append(
            '<div class="mc38-period" style="--period-accent:#f5c46b">'
            '<div class="mc38-period-name">SUPPLEMENTARI</div>'
            f'<div class="mc38-period-score">{h}–{a}</div>'
            '<div class="mc38-period-note">Totale OT registrati</div></div>')
    st.markdown('<div class="mc38-period-cards">'+''.join(period_card)+'</div>',
                unsafe_allow_html=True)
    rows=[]
    for i in range(len(analysis["period_home"])):
        period="OT" if i>=4 else f"{i+1}°Q"
        rows += [
            {"Periodo":period,"Squadra":home_team,"Punti":analysis["period_home"][i]},
            {"Periodo":period,"Squadra":away_team,"Punti":analysis["period_away"][i]},
        ]
    df=pd.DataFrame(rows)
    st.vega_lite_chart(df,{
        "height":300,
        "mark":{"type":"bar","cornerRadiusEnd":4},
        "encoding":{
            "x":{"field":"Periodo","type":"ordinal",
                 "sort":["1°Q","2°Q","3°Q","4°Q","OT"],
                 "axis":{"title":None,"labelColor":"#b7d0e5","labelAngle":0}},
            "xOffset":{"field":"Squadra","type":"nominal"},
            "y":{"field":"Punti","type":"quantitative",
                 "axis":{"title":"Punti nel periodo",
                         "labelColor":"#b7d0e5","gridColor":"#2a4560"}},
            "color":{"field":"Squadra","type":"nominal",
                     "scale":{"domain":[home_team,away_team],
                              "range":[color_home,color_away]},
                     "legend":{"orient":"bottom","labelColor":"#d3e2f0"}},
            "tooltip":[{"field":"Periodo"},{"field":"Squadra"},
                       {"field":"Punti","type":"quantitative"}]
        },
        "config":{"view":{"stroke":None}}
    },use_container_width=True)
    if analysis["comeback_from_halftime"]:
        st.info("Rimonta completata: la squadra vincente era in svantaggio all'intervallo.")
    elif analysis["lead_at_half"]=="Parità":
        st.caption("Le squadre erano in parità all'intervallo.")


def _leader_panel(team: str, result: dict, final_points: int, color: str):
    rows=result["players"][:5]
    with st.container(border=True):
        st.markdown(
            '<div class="mc38-team" style="border-left:4px solid '
            +color+';padding-left:11px;">'+_safe(team)+'</div>',
            unsafe_allow_html=True,
        )
        st.caption(f'{result["count"]} giocatori con punti registrati')
        if not rows:
            st.info("Tabellino individuale non ancora disponibile per questa squadra.")
            return
        for i,p in enumerate(rows,1):
            jersey=("#"+p["num"]) if p["num"] else "—"
            st.markdown(
                '<div class="mc38-player-row"><div>'
                f'<div class="mc38-player-name">{i}. {_safe(p["name"])}</div>'
                f'<div class="mc38-player-meta">{_safe(jersey)}'
                +(' · '+_safe(p["min"])+' min' if p["min"] not in ("","0","0:00") else "")
                +'</div></div>'
                f'<div class="mc38-player-points">{p["pts"]} <span style="font-size:10px;color:#a9c5df">PT</span></div>'
                '</div>',unsafe_allow_html=True
            )
        if result["complete"]:
            st.caption(f'{result["total"]}/{final_points} punti riportati nel tabellino.')
        else:
            st.warning(
                f"Tabellino parziale o non riconciliato: {result['total']} punti "
                f"registrati contro {final_points} nel risultato finale. "
                "La graduatoria riguarda soltanto i giocatori presenti."
            )


def _render_players(detail: dict, home_team: str, away_team: str,
                    final_home: int, final_away: int,
                    color_home: str, color_away: str):
    _heading("Protagonisti del match",
             "Migliori marcatori tra gli atleti effettivamente registrati nei tabellini.")
    h=player_leaders(detail,"Casa",final_home)
    a=player_leaders(detail,"Trasferta",final_away)
    if not h["with_boxscore"] and not a["with_boxscore"]:
        st.info("I parziali e il risultato sono disponibili, ma i tabellini individuali "
                "non sono ancora stati inseriti per questa gara.")
        return
    l,r=st.columns(2,gap="medium")
    with l:
        _leader_panel(home_team,h,final_home,color_home)
    with r:
        _leader_panel(away_team,a,final_away,color_away)
    st.caption(
        "I punteggi dei giocatori provengono dai tabellini presenti nel sito. "
        "Non sono ricostruiti a partire dal risultato della squadra."
    )


def render_match_center(match_id: str, game, detail: dict,
                        palette_getter=None, logo_getter=None):
    """Call from the existing match detail page (immediately after its quarter table)."""
    st.markdown(STYLES, unsafe_allow_html=True)
    name_home=str(game["Casa"])
    name_away=str(game["Trasferta"])
    final_home=int(game["Punti_Casa"])
    final_away=int(game["Punti_Trasferta"])
    played=str(game["Stato"]).strip().casefold()=="giocata"
    color_home=_hex((palette_getter(name_home) or {}).get("visible_main")
                    if palette_getter else None, "#65bdff")
    color_away=_hex((palette_getter(name_away) or {}).get("visible_main")
                    if palette_getter else None, "#efb85c")
    if color_home.lower()==color_away.lower():
        color_away="#f0bd61"
    st.markdown(
        '<div class="mc38-intro">'
        '<div class="mc38-kicker">DR2 Analytics · Match Center 2.0</div>'
        '<div class="mc38-title">Dentro la partita</div>'
        '<div class="mc38-description">Andamento del punteggio, bilancio dei periodi '
        'e migliori marcatori. Le analisi utilizzano soltanto i dati già registrati.</div>'
        '</div>',unsafe_allow_html=True
    )
    analysis=analyze_periods(played,final_home,final_away,detail)
    if not played:
        st.info("Gara in programma. La nuova analisi diventerà disponibile dopo "
                "la registrazione del risultato e dei parziali.")
        return
    if not analysis["available"]:
        st.warning(analysis["reason"])
    else:
        first=analysis["halftime"]
        second=analysis["second_half"]
        half_lead = (
            "Casa" if first[0]>first[1] else
            "Trasferta" if first[0]<first[1] else "Parità"
        )
        winner = "Casa" if final_home>final_away else "Trasferta"
        biggest=analysis["decisive_quarter"]
        largest=analysis["decisive_margin"]
        metrics=[
            ("Intervallo",_score_label(first),"Punteggio dopo 2 quarti"),
            ("Secondo tempo",_score_label(second),"Punti nei quarti 3 e 4"),
            ("Quarto più sbilanciato",
             f"{biggest}°Q · {largest:+d}" if largest else "Nessuno",
             "Massimo scarto in un singolo quarto"),
            ("Vantaggio all'intervallo",half_lead,
             f"Vincitrice finale: {winner.lower()}"),
        ]
        st.markdown(
            '<div class="mc38-grid">'+''.join(
                '<div class="mc38-kpi">'
                f'<div class="mc38-label">{_safe(label)}</div>'
                f'<div class="mc38-value">{_safe(value)}</div>'
                f'<div class="mc38-note">{_safe(note)}</div></div>'
                for label,value,note in metrics
            )+'</div>',unsafe_allow_html=True,
        )
    t_progress,t_compare,t_players=st.tabs(
        ["📈 Andamento","⚔️ Confronto per quarto","🏀 Protagonisti"]
    )
    with t_progress:
        if analysis["available"]:
            _render_progress(analysis,name_home,name_away,color_home,color_away)
        else:
            st.caption("La curva cumulativa sarà disponibile quando i parziali "
                       "saranno completi e coerenti con il risultato.")
    with t_compare:
        if analysis["available"]:
            _render_compare(analysis,name_home,name_away,
                            color_home,color_away,logo_getter)
        else:
            st.caption("Il confronto per periodo richiede quattro quarti verificati.")
    with t_players:
        _render_players(detail,name_home,name_away,
                        final_home,final_away,color_home,color_away)


def test_match_center_logic():
    detail={
        "quarters_home":[15,20,20,25],
        "quarters_away":[20,20,15,17],
        "ot_home":0,"ot_away":0,
        "home_players":[
            {"Giocatore":"Alfa","NUM":"0","PUN":30},
            {"Giocatore":"Beta","NUM":"00","PUN":50}
        ],
        "away_players":[
            {"Giocatore":"Gamma","NUM":"5","PUN":20}
        ]
    }
    computed=analyze_periods(True,80,72,detail)
    assert computed["available"]
    assert computed["labels"]==["Inizio","1°Q","2°Q","3°Q","4°Q"]
    assert computed["halftime"]==(35,40)
    assert computed["second_half"]==(45,32)
    assert computed["comeback_from_halftime"] is True
    assert computed["cumulative_home"][-1]==80
    assert computed["cumulative_away"][-1]==72
    assert player_leaders(detail,"Casa",80)["complete"] is True
    assert player_leaders(detail,"Casa",80)["players"][0]["num"]=="00"
    assert player_leaders(detail,"Casa",80)["players"][1]["num"]=="0"
    detail_with_int_0 = {**detail, "home_players":[{"Giocatore":"Zero","NUM":0,"PUN":80}]}
    assert player_leaders(detail_with_int_0,"Casa",80)["players"][0]["num"]=="0"
    assert player_leaders(detail,"Trasferta",72)["complete"] is False
    assert analyze_periods(False,0,0,detail)["available"] is False
    assert analyze_periods(True,81,72,detail)["available"] is False
    ot={**detail,"ot_home":5,"ot_away":3}
    overtime=analyze_periods(True,85,75,ot)
    assert overtime["available"]
    assert overtime["labels"][-1]=="OT"
    assert overtime["cumulative_home"][-1]==85
    assert overtime["cumulative_away"][-1]==75
    assert analyze_periods(True,85,76,ot)["available"] is False
    return True


if __name__=="__main__":
    assert test_match_center_logic()
    print("Match Center v38: unit tests OK")

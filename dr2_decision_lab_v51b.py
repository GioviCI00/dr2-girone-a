"""v51: shared read-only decision tools. No writes or external data requests."""
from __future__ import annotations

from datetime import datetime
import html
import math
import re
from urllib.parse import quote

import pandas as pd
import streamlit as st


def calendar_date(value):
    """Date of the fixture, independent of nominal round; unknown remains None."""
    raw=str(value or "")
    found=re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}))?",raw)
    if not found:
        return None
    d,m,y,h,mi=found.groups()
    try:
        return datetime(int(y),int(m),int(d),int(h or 0),int(mi or 0))
    except ValueError:
        return None


def calendar_key(row):
    return (calendar_date(row.get("Data")) or datetime.max, int(row.get("Giornata",0)),str(row.get("ID_Partita","")))


def pending_games(games_df,team=None):
    rows=[r for r in games_df.to_dict("records")
          if str(r.get("Stato","")).strip().casefold()!="giocata"
          and (team is None or team in (r["Casa"],r["Trasferta"]))]
    return sorted(rows,key=calendar_key)


RECENT_FORM_CSS = """
<style>
.sc51-form{--sc51-border:#36506e;margin:12px 0 16px;color:#e8f0fc;
  font-size:13px;font-variant-numeric:tabular-nums;overflow-x:auto}
.sc51-form-head,.sc51-form-row{display:grid;grid-template-columns:
  minmax(100px,.95fr) minmax(160px,2fr) minmax(86px,.8fr) minmax(92px,.9fr) 64px 76px;
  gap:10px;align-items:center;padding:11px 14px;min-width:650px}
.sc51-form-head{color:#fbbf24;font-size:10px;text-transform:uppercase;
  font-weight:800;letter-spacing:.55px;border-bottom:1px solid #37516b;
  text-align:center;margin-bottom:8px}
.sc51-form-head>div:nth-child(-n+2){text-align:left}
.sc51-form-row{background:linear-gradient(110deg,#142c48,#0e2037);
  border:1px solid var(--sc51-border);border-radius:11px;margin:6px 0;
  box-shadow:0 3px 8px #030b1740;text-align:center;transition:border-color .15s,background .15s;
  box-sizing:border-box}
.sc51-form-row.sc51-w{border-left:4px solid #4ade80}
.sc51-form-row.sc51-l{border-left:4px solid #fb7185}
.sc51-form-row:hover,.sc51-form-row:focus-within{border-color:#7abffa;background:#193451}
.sc51-date,.sc51-rival{text-align:left;min-width:0}
.sc51-rnd{display:block;color:#fbbf24;font-weight:900;font-size:11px;letter-spacing:.4px}
.sc51-date-line{font-size:11px;color:#c3d5eb;line-height:1.35;overflow-wrap:anywhere}
.sc51-rival{display:flex;align-items:center;gap:8px;font-size:13px;line-height:1.35;
  font-weight:800;overflow-wrap:anywhere}
.sc51-rival-logo{display:flex;flex:0 0 34px;align-items:center;justify-content:center;
  width:34px;height:34px;border-radius:7px;background:#243b58;overflow:hidden}
.sc51-rival-logo img{display:block;width:30px!important;height:30px!important;object-fit:contain}
.sc51-venue{color:#c3d5eb;font-size:11px;font-weight:700}
.sc51-score{font-size:20px;line-height:1;font-weight:900;text-decoration:none!important;
  color:#fff!important;white-space:nowrap;letter-spacing:-.3px}
.sc51-score:hover,.sc51-score:focus-visible{color:#fbbf24!important;text-decoration:underline!important}
.sc51-badge{display:inline-flex;align-items:center;justify-content:center;min-width:34px;
  font-size:12px;font-weight:900;padding:4px 8px;border-radius:999px;border:1px solid}
.sc51-badge.win{color:#b4f8d0;background:#0d4935;border-color:#22865f}
.sc51-badge.loss{color:#ffd2da;background:#542536;border-color:#ad4b66}
.sc51-diff{font-size:15px;font-weight:900}
.sc51-diff.positive{color:#9df4b8}.sc51-diff.negative{color:#ffb0bd}
.sc51-form-caption{font-size:10px;color:#adc4df;margin:7px 4px;line-height:1.4}
@media(max-width:850px){
  .sc51-form-head{display:none}
  .sc51-form-row{grid-template-columns:minmax(0,1.1fr) minmax(0,1.4fr) minmax(0,.8fr);
    gap:9px 6px;padding:12px 10px;text-align:left;min-width:0}
  .sc51-date{grid-column:1/2;grid-row:1}
  .sc51-rival{grid-column:2/4;grid-row:1}
  .sc51-venue{grid-column:1/2;grid-row:2}
  .sc51-form-row>div:nth-child(4){grid-column:2/3;grid-row:2}
  .sc51-score{font-size:19px}
  .sc51-result{grid-column:3/4;grid-row:2;justify-self:end}
  .sc51-diff{grid-column:3/4;grid-row:3;justify-self:end;font-size:12px}
  .sc51-diff:before{content:"Diff. ";color:#adc4df;font-weight:600}
  .sc51-rival-logo{flex:0 0 30px;width:30px;height:30px}
}
</style>
"""


def scouting_recent_table(records, logo_map=None):
    """Render the already selected chronological results without changing values."""
    logos=logo_map or {}
    head=("Giornata / Data","Avversaria","Campo","Risultato","Esito","Diff.")
    rows=[]
    for r in records:
        rival=str(r["opponent"])
        logo=logos.get(f"board::{rival}","🏀")
        mid=quote(str(r["mid"]),safe="")
        win=bool(r["win"])
        outcome="V" if win else "S"
        label="Vittoria" if win else "Sconfitta"
        side="Casa" if r["home"] else "Trasferta"
        margin=int(r["margin"])
        rows.append(
            f'<div role="row" class="sc51-form-row {"sc51-w" if win else "sc51-l"}">'
            f'<div role="cell" class="sc51-date"><span class="sc51-rnd">G{int(r["round"]):02d}</span>'
            f'<span class="sc51-date-line">{html.escape(str(r.get("date","") or "N/D"))}</span></div>'
            f'<div role="cell" class="sc51-rival"><span class="sc51-rival-logo" aria-hidden="true">{logo}</span>'
            f'<span>{html.escape(rival)}</span></div>'
            f'<div role="cell" class="sc51-venue">{side}</div>'
            f'<div role="cell"><a class="sc51-score" href="?match={mid}" target="_self" '
            f'aria-label="Apri gara: {int(r["scored"])} a {int(r["conceded"])}">'
            f'{int(r["scored"])}<span style="color:#a7bfd9;padding:0 3px">–</span>{int(r["conceded"])}</a></div>'
            f'<div role="cell" class="sc51-result"><span class="sc51-badge {"win" if win else "loss"}" '
            f'aria-label="{label}" title="{label}">{outcome}</span></div>'
            f'<div role="cell" class="sc51-diff {"positive" if margin>0 else "negative"}">{margin:+d}</div>'
            '</div>'
        )
    header=''.join(f'<div role="columnheader">{h}</div>' for h in head)
    return (
        RECENT_FORM_CSS
        + '<div class="sc51-form" role="table" aria-label="Ultime cinque gare dell’avversaria">'
        + f'<div role="row" class="sc51-form-head">{header}</div>'
        + "".join(rows)
        + '<div class="sc51-form-caption">Risultati dalla prospettiva della squadra analizzata: punti fatti – punti subiti. Clicca sul punteggio per aprire il referto.</div>'
        + '</div>'
    )


def render_scouting_form(report):
    opp=report["opp"]
    last=opp["records"][-5:][::-1]
    st.markdown("#### 📋 Ultime cinque gare dell’avversaria")
    if not last:
        st.info("Nessuna gara conclusa disponibile.")
        return
    a,b,c=st.columns(3)
    a.metric("Vittorie",f'{sum(x["win"] for x in last)}/{len(last)}')
    b.metric("Attacco",f'{sum(x["scored"] for x in last)/len(last):.1f}')
    c.metric("Difesa",f'{sum(x["conceded"] for x in last)/len(last):.1f}')
    st.markdown(scouting_recent_table(last, st.session_state.get("sc51_recent_logo_map", {})),
                unsafe_allow_html=True)
    st.caption("Ordine cronologico delle date registrate; se mancano date nel campione si usa l’ordine della giornata. Nessun dato tattico dedotto dai punteggi.")
    if opp["q_sample"]:
        q=opp["q_diff"]
        best=max(range(4),key=lambda i:q[i])
        worst=min(range(4),key=lambda i:q[i])
        st.markdown("**Punti di attenzione osservati nei quarti**")
        st.markdown(f"Quarto con miglior differenziale: Q{best+1} ({q[best]:+.1f}). "
                    f"Quarto con peggior differenziale: Q{worst+1} ({q[worst]:+.1f}). "
                    f"Campione: {opp['q_sample']}/{opp['n']} gare.")
    else:
        st.caption("Forza/debolezza per quarto: N/D (parziali non sufficienti).")


# Metric denominator counts only recorded values; points-only is never interpreted
# as true appearances or points per appearance.
METRICS={
    "Punti censiti":("pts","sum",None),
    "Media punti per presenza rilevata":("pts","mean",{"basic","full"}),
    "Minuti medi":("minutes","mean",{"basic","full"}),
    "Falli commessi medi":("fouls","mean",{"basic","full"}),
    "Tiri da 2 realizzati":("r2","sum",{"basic","full"}),
    "Tiri da 3 realizzati":("r3","sum",{"basic","full"}),
    "Tiri liberi realizzati":("tlr","sum",{"basic","full"}),
    "Plus/minus medio":("pm","mean",{"basic","full"}),
    "Rimbalzi medi":("reb","mean",{"full"}),
    "Assist medi":("ass","mean",{"full"}),
    "Efficienza media":("eff","mean",{"full"}),
}


def metric_value(info,metric):
    field,kind,levels=METRICS[metric]
    if levels is not None and info["level"] not in levels:
        return None,0
    values=[]
    for rec in info["games"]:
        item=rec.get(field)
        try:
            if item is not None and math.isfinite(float(item)):
                values.append(float(item))
        except (TypeError,ValueError):
            pass
    if not values:
        return None,0
    return (sum(values) if kind=="sum" else sum(values)/len(values)),len(values)


def player_ranking(catalog,group,metric,minimum=1):
    rows=[]
    for info in catalog.values():
        if group!="Tutti" and info["group"]!=group:
            continue
        val,n=metric_value(info,metric)
        if val is None or n<minimum:
            continue
        rows.append({"Giocatore":info["player"],"Squadra":info["team"],"Girone":info["group"],
                     "Valore":round(val,2),"Voci valide":n,"Tabellini squadra":info["covered_team_games"],
                     "Gare squadra":info["total_team_games"],"Livello":info["level"]})
    return sorted(rows,key=lambda x:(-x["Valore"],-x["Voci valide"],x["Giocatore"].casefold()))


def render_player_lab(games_df,details,scorers):
    from dr2_player_profile_v48 import collect_catalog
    st.subheader("🧪 Player Lab")
    st.caption("Confronta giocatori e statistiche realmente censite. Per B/C disponibili solo punti; N/D significa non disponibile.")
    catalog=collect_catalog(games_df,details,scorers)
    if not catalog:
        st.info("Nessun giocatore censito.")
        return
    ranking,comparison=st.tabs(["🏆 Classifiche statistiche","📈 Confronto e andamento"])
    with ranking:
        a,b,c=st.columns([1,2,1])
        group=a.selectbox("Girone",["Tutti","Girone A","Girone B","Girone C"],key="pl51_group")
        metric=b.selectbox("Statistica",list(METRICS),key="pl51_metric")
        minimum=c.number_input("Minimo voci valide",min_value=1,max_value=30,value=1,key="pl51_min")
        rows=player_ranking(catalog,group,metric,int(minimum))
        st.caption(f"{len(rows)} giocatori con dati utilizzabili. Voci valide e tabellini squadra mostrano il campione; una voce non è necessariamente una presenza ufficiale.")
        if rows:
            board=pd.DataFrame(rows)
            board.insert(0,"Pos.",range(1,len(board)+1))
            st.dataframe(board,hide_index=True,use_container_width=True)
        else:
            st.info("N/D: nessun dato sufficiente per questa statistica/filtro.")
    with comparison:
        keys=sorted(catalog,key=lambda k:(catalog[k]["player"].casefold(),catalog[k]["team"]))
        left,right=st.columns(2)
        label=lambda k:f'{catalog[k]["player"]} · {catalog[k]["team"]}'
        one=left.selectbox("Primo giocatore",keys,format_func=label,key="pl51_one")
        two=right.selectbox("Secondo giocatore",keys,index=min(1,len(keys)-1),format_func=label,key="pl51_two")
        p1,p2=catalog[one],catalog[two]
        def display(val,n):
            return "N/D" if val is None else f"{val:.1f} (n={n})"
        st.dataframe(pd.DataFrame([
            {"Statistica":title,"Giocatore 1":display(*metric_value(p1,title)),
             "Giocatore 2":display(*metric_value(p2,title))}
            for title in METRICS]),hide_index=True,use_container_width=True)
        for i,p in enumerate((p1,p2),1):
            st.caption(f'Giocatore {i}: {p["player"]} · copertura squadra {p["covered_team_games"]}/{p["total_team_games"]} · {len(p["games"])} voci individuali.')
            st.markdown(f'[Apri scheda giocatore {i}](?team={quote(p["team"],safe="")}&player={quote(p["player"],safe="")})')
        metric=st.selectbox("Andamento statistica",list(METRICS),key="pl51_trend")
        field,_,levels=METRICS[metric]
        plot=[]
        for i,p in enumerate((p1,p2),1):
            if levels is not None and p["level"] not in levels:
                continue
            # Actual observed fixtures only; gaps are not replaced with zeros.
            for rec in sorted(p["games"],key=lambda r:(calendar_date(r.get("date")) or datetime.max,r["round"],r["id"])):
                v=rec.get(field)
                try:
                    if v is not None and math.isfinite(float(v)):
                        plot.append({"Giocatore":f'{i} · {p["player"]}',"Giornata":rec["round"],"Valore":float(v),"Data":rec.get("date","")})
                except (TypeError,ValueError):
                    pass
        if plot:
            st.vega_lite_chart(pd.DataFrame(plot),{
                "mark":{"type":"point","filled":True,"size":70},
                "encoding":{"x":{"field":"Giornata","type":"ordinal","sort":"ascending"},
                            "y":{"field":"Valore","type":"quantitative"},
                            "color":{"field":"Giocatore","type":"nominal"},
                            "tooltip":[{"field":"Giocatore"},{"field":"Giornata"},{"field":"Data"},{"field":"Valore"}]}},
                use_container_width=True)
            st.caption("Ogni punto è una rilevazione di gara, non una media stagionale; giornate senza dati non sono zero.")
        else:
            st.info("Andamento N/D per i giocatori selezionati.")


def matchday_analysis(played,details,scorers,history):
    from dr2_match_center_v38 import analyze_periods,player_leaders
    from dr2_matchup_lab_v40 import expected_home_win
    leaders,quarters,surprises=[],[],[]
    verified_sides=0
    for g in played:
        mid=str(g["ID_Partita"])
        raw=details.get(mid,{})
        hp,ap=int(g["Punti_Casa"]),int(g["Punti_Trasferta"])
        if hp==ap or min(hp,ap)<0:
            continue
        for side,team,score in (("home",g["Casa"],hp),("away",g["Trasferta"],ap)):
            if g["Girone"] in ("Girone B","Girone C"):
                roster=scorers.get(mid,{}).get(side,[])
                normalized={"home_players":roster}
                data=player_leaders(normalized,"Casa",score)
            else:
                data=player_leaders(raw,"Casa" if side=="home" else "Ospite",score)
            if data["complete"]:
                verified_sides+=1
                for p in data["players"]:
                    leaders.append({"Giocatore":p["name"],"Squadra":team,"Punti":p["pts"],"Gara":mid})
        q=analyze_periods(True,hp,ap,raw)
        if q["available"]:
            quarters.append({"Gara":mid,"Casa":g["Casa"],"Ospite":g["Trasferta"],
                             **{f"Q{i+1}":f'{q["home"][i]}-{q["away"][i]}' for i in range(4)},
                             "Quarto max scarto":q["decisive_quarter"],"Scarto quarto":q["decisive_margin"],
                             "Rimonta dal riposo":"Sì" if q["comeback_from_halftime"] else "No"})
        def before(team):
            candidates=[x for x in history.get(team,[]) if int(x["giornata"])<int(g["Giornata"])]
            return float(max(candidates,key=lambda x:x["giornata"])["rating"]) if candidates else None
        hr,ar=before(g["Casa"]),before(g["Trasferta"])
        if hr is not None and ar is not None:
            prob=expected_home_win(hr,ar)
            winner=g["Casa"] if hp>ap else g["Trasferta"]
            p=prob if hp>ap else 1-prob
            if p<.5:
                surprises.append({"Vincente":winner,"Gara":mid,"Prob. Elo pre-turno (%)":round(100*p,1)})
    return {"leaders":sorted(leaders,key=lambda p:-p["Punti"]),
            "quarters":quarters,"surprises":sorted(surprises,key=lambda p:p["Prob. Elo pre-turno (%)"]),
            "verified_sides":verified_sides}


def render_matchday_analysis(played,details,scorers,history):
    result=matchday_analysis(played,details,scorers,history)
    st.markdown("### 🔍 Analisi della giornata")
    a,b,c=st.columns(3)
    a.metric("Tabellini punti verificati",f'{result["verified_sides"]}/{2*len(played)}')
    b.metric("Gare con quarti coerenti",f'{len(result["quarters"])}/{len(played)}')
    c.metric("Sorprese Elo",len(result["surprises"]))
    st.markdown("#### ⭐ Migliori prestazioni realizzative")
    if result["leaders"]:
        st.dataframe(pd.DataFrame(result["leaders"][:10]),hide_index=True,use_container_width=True)
    else:
        st.caption("N/D: tabellini individuali verificati assenti.")
    st.markdown("#### ⚡ Risultati a sorpresa")
    if result["surprises"]:
        st.dataframe(pd.DataFrame(result["surprises"]),hide_index=True,use_container_width=True)
    else:
        st.caption("Nessuna sorpresa rilevata con Elo disponibile.")
    st.caption("Sorpresa = vincente con probabilità inferiore al 50% secondo Elo ricostruito all'inizio della giornata nominale (non una previsione storica pubblicata; recuperi possono alterare l'ordine reale).")
    st.markdown("#### ⏱️ Andamento dei quarti")
    if result["quarters"]:
        st.dataframe(pd.DataFrame(result["quarters"]),hide_index=True,use_container_width=True)
        mids=[q["Gara"] for q in result["quarters"]]
        mid=st.selectbox("Approfondisci il punteggio cumulato",mids,key="md51_quarter_game")
        from dr2_match_center_v38 import analyze_periods
        g=next(x for x in played if str(x["ID_Partita"])==mid)
        q=analyze_periods(True,int(g["Punti_Casa"]),int(g["Punti_Trasferta"]),details[mid])
        chart=pd.DataFrame({g["Casa"]:q["cumulative_home"],g["Trasferta"]:q["cumulative_away"]},
                           index=pd.Index(range(len(q["labels"])),name="Periodo"))
        st.line_chart(chart,use_container_width=True)
        st.caption("0 = inizio, 1–4 = quarti, 5 = totale supplementari (se presenti). Punti cumulati ai soli fine-periodo.")
    else:
        st.caption("N/D: nessun parziale coerente con il finale.")


def forecast_fixtures(games_df,ratings,strength,group="Tutti"):
    from dr2_power_forecast_v41 import scenario_probability
    rows=[]
    for g in pending_games(games_df):
        if group!="Tutti" and g["Girone"]!=group:
            continue
        h,a=g["Casa"],g["Trasferta"]
        p=scenario_probability(ratings[h],ratings[a],strength) if h in ratings and a in ratings else None
        rows.append({"Gara":str(g["ID_Partita"]),"Girone":g["Girone"],"G":g["Giornata"],"Data":g.get("Data",""),
                     "Casa":h,"Ospite":a,"Vittoria casa (%)":round(100*p,1) if p is not None else None,
                     "Vittoria ospite (%)":round(100*(1-p),1) if p is not None else None})
    return rows


def render_fixture_forecasts(games_df,ratings,strength):
    st.markdown("#### 🔮 Pronostici delle prossime gare")
    group=st.selectbox("Girone pronostici",["Tutti","Girone A","Girone B","Girone C"],key="pf51_fixture_group")
    rows=forecast_fixtures(games_df,ratings,strength,group)
    if not rows:
        st.info("Nessuna gara da disputare nel filtro.")
        return
    st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
    st.caption("Stime Elo con vantaggio campo e scenario selezionato, rating congelati al momento del calcolo. Non includono infortuni, roster futuri o informazioni non registrate; N/D se rating assente. Le probabilità non sono certezze.")


def render_scouting_dossier(games_df, opponent, details):
    # The existing v49 report is intentionally unchanged so hot reload can
    # safely retain it. Reorder its observed rows independently for v51.
    from dr2_scouting_intelligence_v49 import team_profile
    profile=team_profile(games_df,opponent,details)
    lookup={str(g["ID_Partita"]):g for g in games_df.to_dict("records")}
    rows=[{**r,"date":str(lookup.get(r["mid"],{}).get("Data",""))}
          for r in profile["records"]]
    if rows and all(calendar_date(r["date"]) for r in rows):
        rows.sort(key=lambda r:(calendar_date(r["date"]),r["mid"]))
    else:
        rows.sort(key=lambda r:(r["round"],r["mid"]))
    render_scouting_form({"opp":{**profile,"records":rows}})


def render_matchday_selection(games_df,details,scorers,rating_data):
    # Use selection already rendered by the stable three-argument Matchday Hub.
    from dr2_home_matchday_v44 import matchday_stats
    group=st.session_state.get("h44_group","Tutti")
    day=st.session_state.get("h44_day")
    if day is None:
        return
    _,played,_=matchday_stats(games_df,group,day,rating_data.get("ratings",{}))
    render_matchday_analysis(played,details,scorers,rating_data.get("history",{}))


def render_current_fixture_forecasts(games_df,ratings):
    from dr2_power_forecast_v41 import SCENARIOS
    mode=st.session_state.get("pf41_mode","Elo standard")
    render_fixture_forecasts(games_df,ratings,SCENARIOS.get(mode,SCENARIOS["Elo standard"])[0])

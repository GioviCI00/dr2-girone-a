"""DR2 Puglia v34: dashboard statistiche regionali, sola lettura."""
from __future__ import annotations
import html
import math
import pandas as pd
import streamlit as st

CSS = """
<style>
.d34-hero{background:radial-gradient(ellipse at 92% -10%,rgba(56,189,248,.2),transparent 55%),linear-gradient(120deg,#102843,#0c1729);border:1px solid #335170;border-radius:20px;padding:24px;margin:12px 0 18px;color:#eff8ff}
.d34-kicker{font-size:10px;font-weight:900;letter-spacing:1.55px;color:#7dd3fc;text-transform:uppercase}
.d34-title{font-size:clamp(23px,3vw,34px);font-weight:950;margin:5px 0}
.d34-sub{font-size:12px;color:#aac0d7;line-height:1.75}
.d34-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-bottom:19px}
.d34-stat{background:linear-gradient(140deg,#172e4a,#0d1d32);border:1px solid #304b68;border-radius:13px;padding:16px}
.d34-lab{font-size:10px;letter-spacing:.7px;font-weight:850;color:#a8c4de;text-transform:uppercase}
.d34-value{font-size:clamp(21px,2.4vw,30px);color:#fff;font-weight:950;margin:5px 0}
.d34-note{font-size:10px;color:#8dabc5}
.d34-section{padding:10px 0 14px;border-bottom:1px solid #29415e;margin-bottom:16px}
.d34-heading{font-size:22px;font-weight:900;color:#edf6ff;margin:3px 0 4px}
.d34-muted{font-size:12px;color:#a2bad2}
.d34-place{font-size:10px;color:#91cffe;letter-spacing:1.2px;font-weight:900}
.d34-team{font-size:12px;color:#f0f7ff;font-weight:850;line-height:1.4;min-height:34px;overflow-wrap:anywhere}
.d34-score{font-size:clamp(23px,2.8vw,33px);font-weight:950;color:#fff}
@media(max-width:680px){.d34-hero{padding:16px}.d34-kpis{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}.d34-stat{padding:12px}.d34-team{font-size:10px}}
</style>
"""

METRICS = {
    "Attacco": ("PF/G", "Migliori attacchi", "Punti segnati a partita", "Più alto è meglio"),
    "Difesa": ("PS/G", "Migliori difese", "Punti subiti a partita", "Più basso è meglio"),
    "Differenziale": ("Diff/G", "Migliori differenziali", "Scarto medio a partita", "Più alto è meglio"),
    "Forma recente": ("Forma", "Squadre più in forma", "Vittorie nelle ultime cinque gare", "Contano le gare disponibili"),
}

def fmt(value, signed=False):
    if value is None:
        return "—"
    try:
        x = float(value)
        if not math.isfinite(x):
            return "—"
    except (ValueError, TypeError):
        return "—"
    return f"{x:+.1f}" if signed else f"{x:.1f}"

def cards(boards, ratings):
    result = []
    for group, board in boards.items():
        for rank, record in enumerate(board, 1):
            n = int(record.get("p", 0) or 0)
            recent = list(record.get("streak_events") or [])[-5:]
            points_for = int(record.get("pf", 0) or 0)
            points_against = int(record.get("ps", 0) or 0)
            name = record["squadra"]
            result.append({
                "Squadra": name, "Girone": group, "Posizione": rank, "G": n,
                "V": int(record.get("w", 0) or 0),
                "S": int(record.get("l", 0) or 0),
                "PF/G": round(points_for/n, 1) if n else None,
                "PS/G": round(points_against/n, 1) if n else None,
                "Diff/G": round((points_for-points_against)/n, 1) if n else None,
                "Forma": sum(x.get("res")=="W" for x in recent),
                "Gare forma": len(recent),
                "Elo": round(float(ratings.get(name, 1500)), 1),
                "Pts": int(record.get("pts", 0) or 0),
                "Diff": int(record.get("diff", 0) or 0),
                "PF": points_for, "PS": points_against,
            })
    return result

def ordered(rows, metric):
    key = METRICS[metric][0]
    if metric=="Difesa":
        return sorted(rows, key=lambda x:(x[key],-x["G"],x["Squadra"]))
    if metric=="Forma recente":
        return sorted(rows,key=lambda x:(-x[key],-x["Gare forma"],-x["G"],x["Squadra"]))
    return sorted(rows,key=lambda x:(-x[key],-x["G"],x["Squadra"]))

def logo(name, logo_getter):
    picture = logo_getter(name)
    if picture:
        st.image(picture[0] if isinstance(picture,tuple) else picture,width=56)
    else:
        st.markdown("🏀")

def podium(rows, metric, logo_getter):
    cols = st.columns(3,gap="small")
    key = METRICS[metric][0]
    for i, row in enumerate(rows[:3]):
        with cols[i]:
            with st.container(border=True):
                pic, info = st.columns([1, 2.4],gap="small",vertical_alignment="center")
                with pic: logo(row["Squadra"], logo_getter)
                with info:
                    st.markdown(f'<div class="d34-place">#{i+1} · {html.escape(row["Girone"])}</div>'
                                f'<div class="d34-score">{html.escape(str(row[key]) if metric=="Forma recente" else fmt(row[key],signed=metric=="Differenziale"))}</div>',
                                unsafe_allow_html=True)
                st.markdown(f'<div class="d34-team">{html.escape(row["Squadra"])}</div>'
                            f'<div class="d34-note">{row["G"]} gare · {html.escape(METRICS[metric][2])}</div>',
                            unsafe_allow_html=True)
                if st.button("Apri scheda",key=f"d34_podium_{metric}_{row['Squadra']}",use_container_width=True):
                    st.query_params.clear()
                    st.query_params["team"]=row["Squadra"]
                    st.rerun()

def ranking(rows, metric, logo_getter):
    key, heading, axis, note = METRICS[metric]
    st.markdown(f'<div class="d34-section"><div class="d34-kicker">Leaderboard · 2026/27</div>'
                f'<div class="d34-heading">{html.escape(heading)}</div>'
                f'<div class="d34-muted">{html.escape(axis)} · {html.escape(note)} · {len(rows)} squadre nel filtro</div></div>',
                unsafe_allow_html=True)
    if not rows:
        st.info("Nessuna squadra con gare sufficienti per il filtro.")
        return
    podium(rows,metric,logo_getter)
    top = rows[:10]
    df = pd.DataFrame([{"Squadra":r["Squadra"],"Girone":r["Girone"],"Valore":r[key],
                        "Gare":r["G"]} for r in top])
    st.markdown("#### Top 10")
    st.vega_lite_chart(df,{
        "height":max(270,38*len(df)),
        "mark":{"type":"bar","cornerRadiusEnd":4},
        "encoding":{
            "y":{"field":"Squadra","type":"nominal","sort":df["Squadra"].tolist(),
                 "axis":{"title":None,"labelColor":"#c4d6e8","labelLimit":180}},
            "x":{"field":"Valore","type":"quantitative",
                 "axis":{"title":axis,"labelColor":"#a8c3d9","gridColor":"#29415b"}},
            "color":{"field":"Girone","type":"nominal","scale":{"domain":["Girone A","Girone B","Girone C"],
                "range":["#60a5fa","#eab66b","#b4a1f3"]},
                "legend":{"orient":"bottom","labelColor":"#d3e2f1"}},
            "tooltip":[{"field":"Squadra"},{"field":"Girone"},
                       {"field":"Valore","type":"quantitative","format":".1f"},
                       {"field":"Gare","type":"quantitative"}]},
        "config":{"view":{"stroke":None}}
    },use_container_width=True)
    with st.expander("Classifica completa"):
        frame = pd.DataFrame([{"#":i,"Squadra":r["Squadra"],"Girone":r["Girone"],
                              "Gare":r["G"], axis:r[key],"V/S":f'{r["V"]}/{r["S"]}',
                              **({"Gare forma":r["Gare forma"]} if metric=="Forma recente" else {})}
                              for i,r in enumerate(rows,1)])
        st.dataframe(frame,hide_index=True,use_container_width=True)
    choice = st.selectbox("Apri un profilo",options=[r["Squadra"] for r in rows],key=f"d34_nav_{metric}")
    if st.button("Visualizza la squadra",key=f"d34_open_{metric}"):
        st.query_params.clear()
        st.query_params["team"] = choice
        st.rerun()

def elo_tab(rows, rating_data, scope, logo_getter, all_rows, logo_map):
    """Power Ranking visuale nello Stats Center, senza confrontare gironi diversi."""
    st.markdown(
        '<div class="d34-section"><div class="d34-kicker">Elo Analytics · per girone</div>'
        '<div class="d34-heading">🏆 Power Ranking</div>'
        '<div class="d34-muted">Podio e variazioni Elo, con possibilità di confrontare le curve storiche. '
        'Il Rating è relativo al singolo girone.</div></div>', unsafe_allow_html=True)
    groups=["Girone A","Girone B","Girone C"] if scope=="Tutti i gironi" else [scope]
    group=st.selectbox("Seleziona girone per il Rating",groups,key=f"d35_elo_group_{scope}")
    source_group=[r for r in rows if r["Girone"]==group]
    if not source_group:
        st.caption("Il filtro gare esclude questo girone. Per la graduatoria Power Ranking "
                   "sono comunque disponibili tutte le 11 squadre.")
    filtered=sorted(source_group or [r for r in all_rows if r["Girone"]==group],
                    key=lambda r:(-r["Elo"],-r["G"],r["Squadra"]))
    delta=rating_data.get("last_delta",{})
    played=rating_data.get("played_count",{})
    history=rating_data.get("history",{})
    podium_cols=st.columns(3,gap="small")
    for pos,r in enumerate(filtered[:3],1):
        with podium_cols[pos-1]:
            with st.container(border=True):
                st.caption(f"#{pos} · {group}")
                image_col,info_col=st.columns([1,2.4],vertical_alignment="center",gap="small")
                with image_col:
                    logo(r["Squadra"],logo_getter)
                with info_col:
                    st.markdown(
                        f'<div class="d34-score">{r["Elo"]:.1f}</div>',
                        unsafe_allow_html=True)
                    dr=delta.get(r["Squadra"],0)
                    color="#60e6ad" if dr>0 else "#fda4af" if dr<0 else "#b8cbdc"
                    st.markdown(
                        f'<div style="font-size:13px;font-weight:900;color:{color}">'
                        f'{fmt(dr,signed=True) if r["G"] else "—"}</div>',
                        unsafe_allow_html=True)
                st.markdown(f'<div class="d34-team">{html.escape(r["Squadra"])}</div>',
                            unsafe_allow_html=True)
                st.caption(f'{r["G"]} gare · variazione ultima giornata')
                if st.button("Apri squadra",key=f"d35_rank_open_{group}_{r['Squadra']}",
                             use_container_width=True):
                    st.query_params.clear()
                    st.query_params["team"]=r["Squadra"]
                    st.rerun()
    st.markdown("#### Classifica completa")
    from dr2_power_tables_v36 import render_power_table
    # Tutte le 33 squadre, anche se il filtro delle altre graduatorie
    # (numero minimo di gare) esclude qualche società.
    all_boards = {
        g: [dict(
            squadra=r["Squadra"], girone=g,
            p=r["G"], w=r["V"], l=r["S"],
            pts=r["Pts"], diff=r["Diff"], pf=r["PF"], ps=r["PS"],
        ) for r in all_rows if r["Girone"]==g]
        for g in ("Girone A","Girone B","Girone C")
    }
    render_power_table(
        all_boards, rating_data, logo_map or {}, group,
        key_prefix="pr36_stats_center", show_all_option=True,
    )
    selection=st.multiselect("Confronta l'evoluzione di massimo tre squadre",
                             [r["Squadra"] for r in filtered],
                             default=[filtered[0]["Squadra"]],
                             max_selections=3,key=f"d35_compare_{group}")
    chart_data=[
        {"Squadra":name,"Giornata":int(h["giornata"]),"Rating":float(h["rating"])}
        for name in selection for h in history.get(name,[])
    ]
    if chart_data:
        chart=pd.DataFrame(chart_data)
        low=float(chart["Rating"].min())
        high=float(chart["Rating"].max())
        pad=max(4.0,(high-low)*.20)
        st.vega_lite_chart(chart,{
            "height":295,"mark":{"type":"line","strokeWidth":3,
                                 "point":{"filled":True,"size":70}},
            "encoding":{
                "x":{"field":"Giornata","type":"quantitative",
                     "axis":{"title":"Giornata","tickMinStep":1,"labelColor":"#b3cde3"}},
                "y":{"field":"Rating","type":"quantitative",
                     "scale":{"domain":[math.floor(low-pad),math.ceil(high+pad)],"zero":False},
                     "axis":{"title":"Rating Elo","labelColor":"#b3cde3","gridColor":"#2d4763"}},
                "color":{"field":"Squadra","type":"nominal",
                         "legend":{"orient":"bottom","labelColor":"#c4d9eb"}},
                "tooltip":[{"field":"Squadra"},{"field":"Giornata","type":"quantitative"},
                           {"field":"Rating","type":"quantitative","format":".1f"}]
            },"config":{"view":{"stroke":None}}
        },use_container_width=True)
    st.caption("I grafici usano una scala verticale adattiva; il Rating Elo non determina "
               "direttamente le posizioni in classifica o la qualificazione ai playoff.")

def render_regional_dashboard(games_df, boards, rating_data, logo_getter, logo_map=None, quarter_detail_getter=None):
    """Statistical dashboard; no mutation and no new persistent data."""
    st.markdown(CSS,unsafe_allow_html=True)
    all_rows=cards(boards,rating_data.get("ratings",{}))
    played=games_df[games_df["Stato"].astype(str).str.strip().str.casefold()=="giocata"]
    n=len(played)
    home=pd.to_numeric(played["Punti_Casa"],errors="coerce").fillna(0)
    away=pd.to_numeric(played["Punti_Trasferta"],errors="coerce").fillna(0)
    st.markdown('<div class="d34-hero"><div class="d34-kicker">Divisione Regionale 2 · Stagione 2026/27</div>'
                '<div class="d34-title">DR2 Stats Center</div>'
                '<div class="d34-sub">Migliori attacchi, difese, differenziali, forma e Power Rating.'
                ' Risultati aggiornati dai tre gironi pugliesi.</div></div>',unsafe_allow_html=True)
    stat_data=[("Squadre",str(len(all_rows)),"Gironi A, B, C"),
               ("Gare concluse",str(n),f"Su {len(games_df)} programmate"),
               ("Punti / squadra",fmt((home.sum()+away.sum())/(2*n) if n else None),"Media per gara"),
               ("Vittorie in casa",fmt((home>away).sum()*100/n if n else None)
                        +("%" if n else ""),"Su tutte le gare")]
    st.markdown('<div class="d34-kpis">'+''.join(
        f'<div class="d34-stat"><div class="d34-lab">{html.escape(k)}</div>'
        f'<div class="d34-value">{html.escape(v)}</div><div class="d34-note">{html.escape(note)}</div></div>'
        for k,v,note in stat_data)+'</div>',unsafe_allow_html=True)
    a,b=st.columns([1.5,1])
    with a: scope=st.selectbox("Seleziona girone",["Tutti i gironi","Girone A","Girone B","Girone C"],key="d34_scope")
    with b: minimum=st.selectbox("Minimo gare per squadra",[1,3,5,8],key="d34_min")
    included=[r for r in all_rows if r["G"]>=minimum
              and (scope=="Tutti i gironi" or r["Girone"]==scope)]
    st.caption(f"{len(included)} squadre nel filtro · Le medie regionali sono descrittive: "
               "il livello degli avversari differisce tra gironi.")
    t1,t2,t3,t4,t5,t6,t7,t8=st.tabs(["🎯 Attacco","🛡️ Difesa","📊 Differenziale","🔥 Forma recente","⭐ Power Rating","⏱️ Analisi quarti","🏅 Record & Milestones","⚔️ Matchup Lab"])
    with t1: ranking(ordered(included,"Attacco"),"Attacco",logo_getter)
    with t2: ranking(ordered(included,"Difesa"),"Difesa",logo_getter)
    with t3: ranking(ordered(included,"Differenziale"),"Differenziale",logo_getter)
    with t4:
        ranking(ordered(included,"Forma recente"),"Forma recente",logo_getter)
        st.caption("La forma conta le vittorie nelle ultime cinque gare disponibili, "
                   "che possono essere meno di cinque.")
    with t5: elo_tab(included,rating_data,scope,logo_getter,all_rows,logo_map)
    with t6:
        if quarter_detail_getter is None:
            st.info("Analisi quarti non disponibile: mancano i dettagli delle partite.")
        else:
            from dr2_quarter_insights_v37 import render_regional_quarter_analytics
            render_regional_quarter_analytics(
                games_df, quarter_detail_getter, scope, minimum, logo_getter
            )
    with t7:
        if quarter_detail_getter is None:
            st.info("Record & Milestones richiede i dettagli delle partite.")
        else:
            from dr2_records_milestones_v39 import render_records_milestones
            render_records_milestones(games_df, quarter_detail_getter, scope, logo_getter)
    with t8:
        from dr2_matchup_lab_v40 import render_matchup_lab
        render_matchup_lab(games_df, boards, rating_data, scope, logo_getter)

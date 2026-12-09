"""DR2 Puglia v33: visual layer for Team Profiles, using v32's computed data."""
from __future__ import annotations

import html
import math
import pandas as pd
import streamlit as st

CSS = """
<style>
.v33-head{background:radial-gradient(ellipse at 90% 0,rgba(56,189,248,.18),transparent 52%),linear-gradient(115deg,#112744,#0a172a);border:1px solid #2e4969;border-left:4px solid var(--club,#38bdf8);border-radius:18px;padding:22px;margin:21px 0 17px;color:#eef6ff}
.v33-overline{font-size:10px;font-weight:900;letter-spacing:1.55px;color:#7dd3fc;text-transform:uppercase}
.v33-title{color:#f8fafc;font-size:clamp(23px,3vw,30px);font-weight:950;letter-spacing:-.7px;margin:5px 0}
.v33-sub{color:#adbed4;font-size:12px;line-height:1.65}
.v33-kpi-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-bottom:17px}
.v33-kpi{padding:14px 13px;border:1px solid #314763;border-radius:13px;background:linear-gradient(145deg,#172e49,#102138);min-width:0}
.v33-lbl{font-size:10px;letter-spacing:.7px;font-weight:850;text-transform:uppercase;color:#b1c8df}
.v33-val{font-size:clamp(20px,2.4vw,27px);font-weight:950;color:#fff;line-height:1.25;margin:5px 0;overflow-wrap:anywhere}
.v33-note{font-size:10px;color:#8da9c6}
.v33-section{border-bottom:1px solid #2b4460;padding:7px 0 13px;margin:8px 0 13px}
.v33-h{font-size:19px;color:#eaf4ff;font-weight:900;margin:4px 0}
.v33-chip{font-size:10px;text-transform:uppercase;letter-spacing:1px;color:#65c7fa;font-weight:900}
.v33-metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:9px;margin:13px 0 14px}
.v33-metric{padding:11px 13px;background:#132a45;border:1px solid #2c4563;border-radius:12px;min-width:0}
.v33-metric strong{display:block;color:#fff;font-size:21px;margin:3px 0;font-weight:950}
.v33-metric span{font-size:10px;color:#aabed5}
.v33-venue{background:linear-gradient(135deg,#18334f,#0e1e33);border:1px solid #31516c;border-top:3px solid var(--accent,#38bdf8);border-radius:15px;padding:16px;margin:5px 0 10px}
.v33-record{font-size:29px;font-weight:950;color:#fff;margin:6px 0}
.v33-bar{height:8px;border-radius:8px;overflow:hidden;background:#29445f;margin:10px 0 13px}
.v33-fill{height:100%;border-radius:8px;background:var(--accent,#38bdf8)}
.v33-venue-stats{display:grid;grid-template-columns:1fr 1fr;gap:12px;border-top:1px solid #35516c;padding-top:12px}
.v33-venue-stats strong{display:block;color:#fff;font-size:18px}
.v33-venue-stats span{color:#a5bdd6;font-size:10px}
.v33-duel{background:#12263e;border:1px solid #2c4560;border-radius:12px;padding:12px 14px;margin:8px 0}
.v33-duel-name{text-align:center;color:#c7d9ec;font-size:10px;letter-spacing:.7px;text-transform:uppercase;font-weight:900}
.v33-duel-values{display:flex;justify-content:space-between;font-size:16px;font-weight:950;color:#fff;margin:8px 0}
.v33-duel-bars{display:grid;grid-template-columns:1fr 1fr;gap:7px}
.v33-bar-track{height:9px;background:#253d58;border-radius:10px;overflow:hidden}
.v33-bar-track:first-child .v33-bar-fill{margin-left:auto}
.v33-bar-fill{height:100%;border-radius:10px}
.v33-h2h{display:flex;align-items:center;justify-content:space-between;gap:9px;background:#12263e;border:1px solid #2c4560;border-radius:12px;padding:14px;margin:8px 0}
.v33-h2h-name{font-size:12px;color:#d5e5f7;font-weight:800;overflow-wrap:anywhere}
.v33-h2h-score{font-size:22px;color:#fff;font-weight:950;white-space:nowrap}
.v33-muted{font-size:11px;color:#95aec7;line-height:1.6}
@media(max-width:680px){
.v33-head{padding:16px}
.v33-kpi-grid,.v33-metrics{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
.v33-kpi,.v33-metric{padding:10px}
.v33-venue{padding:13px}
.v33-h2h-name{font-size:10px}
.v33-h2h-score{font-size:18px}
}
</style>
"""

def _fmt(number, digits=1):
    if number is None:
        return "—"
    try:
        x = float(number)
        return f"{x:.{digits}f}" if math.isfinite(x) else "—"
    except (ValueError, TypeError):
        return "—"

def _color(palette):
    value = str(palette.get("visible_main") or "#38bdf8")
    return value if value.startswith("#") and len(value) in (4, 7) else "#38bdf8"

def _metric(label, value, note=""):
    return ('<div class="v33-metric"><div class="v33-lbl">'+html.escape(label)+'</div>'
            '<strong>'+html.escape(str(value))+'</strong>'
            '<span>'+html.escape(note)+'</span></div>')

def _duel(label, left, right, c1, c2, units="", digits=1):
    if left is None or right is None:
        return
    a, b = float(left), float(right)
    maximum = max(abs(a), abs(b), 1.0)
    wa = 100.0 * max(0, a) / maximum
    wb = 100.0 * max(0, b) / maximum
    st.markdown(
        '<div class="v33-duel"><div class="v33-duel-name">'+html.escape(label)+'</div>'
        '<div class="v33-duel-values"><span>'+_fmt(a,digits)+units+'</span><span>'+_fmt(b,digits)+units+'</span></div>'
        '<div class="v33-duel-bars">'
        f'<div class="v33-bar-track"><div class="v33-bar-fill" style="background:{c1};width:{wa:.1f}%"></div></div>'
        f'<div class="v33-bar-track"><div class="v33-bar-fill" style="background:{c2};width:{wb:.1f}%"></div></div>'
        '</div></div>', unsafe_allow_html=True)

def _venue_card(title, item, accent):
    games = int(item.get("games",0) or 0)
    pct = item.get("win_pct")
    wins, losses = int(item.get("wins",0)), int(item.get("losses",0))
    record = f"{wins} V · {losses} S" if games else "—"
    ratio = max(0,min(100,float(pct or 0)))
    st.markdown(
        f'<div class="v33-venue" style="--accent:{accent}">'
        '<div class="v33-lbl">'+html.escape(title)+'</div>'
        f'<div class="v33-record">{record}</div>'
        '<div class="v33-muted">'+str(games)+' gare · '+(_fmt(pct)+'% vittorie' if games else 'Nessuna gara disputata')+'</div>'
        f'<div class="v33-bar"><div class="v33-fill" style="width:{ratio:.1f}%"></div></div>'
        '<div class="v33-venue-stats">'
        '<div><strong>'+_fmt(item.get("pf_g"))+'</strong><span>Segnati / gara</span></div>'
        '<div><strong>'+_fmt(item.get("ps_g"))+'</strong><span>Subiti / gara</span></div>'
        '<div><strong>'+_fmt(item.get("margin_g"))+'</strong><span>Scarto medio</span></div>'
        '<div><strong>'+(_fmt(pct)+'%' if games else '—')+'</strong><span>Vittorie</span></div>'
        '</div></div>', unsafe_allow_html=True)

def _team_card(name, record, rating, color, logo_getter):
    logo = logo_getter(name)
    with st.container(border=True):
        image_col, text_col = st.columns([1, 3], vertical_alignment="center")
        with image_col:
            if logo:
                st.image(logo[0] if isinstance(logo, tuple) else logo, width=76)
            else:
                st.markdown("🏀")
        with text_col:
            st.markdown(f'<div style="font-size:13px;font-weight:850;color:{color}">'
                        +html.escape(name)+'</div>',unsafe_allow_html=True)
            st.caption(f'{int(record.get("w",0))} V · {int(record.get("l",0))} S')
        st.markdown(
            '<div style="font-size:12px;color:#aec4d9;">'
            f'<b style="color:#fff">{int(record.get("pts",0))}</b> punti · '
            f'Elo <b style="color:#fff">{rating:.1f}</b></div>', unsafe_allow_html=True)

def render_team_analytics(team, girone, board, ratings, history, home, away,
                          played, palette_getter, logo_getter, rating_initial):
    """Only the visual presentation changes; app.py remains the data authority."""
    st.markdown(CSS, unsafe_allow_html=True)
    records = {r["squadra"]:r for r in board}
    row = records.get(team,{})
    games = int(row.get("p",0))
    accent = _color(palette_getter(team))
    recent = row.get("streak_events",[])[-5:]
    form = " ".join("V" if e.get("res")=="W" else "S" for e in recent) if recent else "—"
    rating = float(ratings.get(team,rating_initial))
    st.markdown(
        f'<div class="v33-head" style="--club:{accent}">'
        '<div class="v33-overline">DR2 Analytics · Performance Lab</div>'
        '<div class="v33-title">Centro analisi della squadra</div>'
        '<div class="v33-sub">Andamento stagionale, rendimento per campo e confronto diretto.'
        ' Un unico punto di lettura per tutti i dati del girone.</div></div>',unsafe_allow_html=True)
    st.markdown(
        '<div class="v33-kpi-grid">'
        +''.join(
            '<div class="v33-kpi"><div class="v33-lbl">'+html.escape(k)+'</div>'
            '<div class="v33-val">'+html.escape(str(v))+'</div>'
            '<div class="v33-note">'+html.escape(note)+'</div></div>'
            for k,v,note in (
                ("Attacco / gara", _fmt(row.get("pf_g")) if games else "—","Punti segnati"),
                ("Difesa / gara",_fmt(row.get("ps_g")) if games else "—","Punti subiti"),
                ("Power Rating",_fmt(rating),"Elo nel girone"),
                ("Ultime 5",form,"V = vittoria, S = sconfitta")
            )
        )+'</div>',unsafe_allow_html=True)
    trend_tab, venue_tab, compare_tab = st.tabs(
        ["📈 Andamento in classifica","🏠 Casa / Trasferta","⚔️ Confronto tra squadre"])
    with trend_tab:
        st.markdown('<div class="v33-section"><div class="v33-chip">01 / Trend stagionale</div>'
                    '<div class="v33-h">Andamento in classifica</div>'
                    '<div class="v33-muted">La posizione è ricostruita al termine di ogni giornata registrata.</div></div>',
                    unsafe_allow_html=True)
        if not history:
            st.info("L'andamento sarà disponibile dopo la prima giornata disputata.")
        else:
            df = pd.DataFrame(history)
            first,last=history[0],history[-1]
            positions=[int(h["Posizione"]) for h in history]
            diff=int(first["Posizione"])-int(last["Posizione"])
            st.markdown('<div class="v33-metrics">'
                        +_metric("Posizione attuale",f'#{last["Posizione"]}',f'Giornata {last["Giornata"]}')
                        +_metric("Migliore posizione",f'#{min(positions)}',"Picco stagionale")
                        +_metric("Peggiore posizione",f'#{max(positions)}',"Picco negativo")
                        +_metric("Variazione",f'{diff:+d}',"Dalla prima rilevazione")
                        +'</div>',unsafe_allow_html=True)
            view=st.radio("Visualizza",["Posizione","Punti","Vittorie"],horizontal=True,
                          key=f'v33_trend_{girone}_{team}')
            values=[float(h[view]) for h in history]
            if view=="Posizione":
                low=max(0.6,min(values)-0.6)
                high=min(len(board)+0.4,max(values)+0.6)
                if high-low<1: high=low+1
                scale={"domain":[high,low],"zero":False}
                area=[]
            else:
                scale={"domain":[0,max(values)+max(1,(max(values)-min(values))*.15)],"zero":True}
                area=[{"mark":{"type":"area","color":accent,"opacity":0.12}}]
            spec={
                "height":300,
                "layer":area+[{"mark":{"type":"line","strokeWidth":3,"color":accent}},
                              {"mark":{"type":"point","filled":True,"size":80,"color":accent}}],
                "encoding":{
                    "x":{"field":"Giornata","type":"quantitative",
                         "axis":{"title":"Giornata","tickMinStep":1,"labelColor":"#aec3d9","titleColor":"#aec3d9"}},
                    "y":{"field":view,"type":"quantitative","scale":scale,
                         "axis":{"title":view+(" · 1° in alto" if view=="Posizione" else ""),
                                 "tickMinStep":1 if view!="Punti" else 2,"labelColor":"#aec3d9",
                                 "titleColor":"#aec3d9","gridColor":"#30445b","gridDash":[3,5]}},
                    "tooltip":[{"field":k,"type":"quantitative","title":k}
                               for k in ("Giornata","Posizione","Punti","Vittorie","Sconfitte")]
                },
                "config":{"view":{"stroke":None}}
            }
            st.vega_lite_chart(df,spec,use_container_width=True)
            st.caption("Le posizioni storiche non applicano riordini manuali successivi né rettifiche federali passate.")
            with st.expander("Dati giornata per giornata"):
                st.dataframe(df.rename(columns={"Giocate":"Gare della squadra"}),
                             hide_index=True,use_container_width=True)
    with venue_tab:
        st.markdown('<div class="v33-section"><div class="v33-chip">02 / Home vs Away</div>'
                    '<div class="v33-h">Casa e trasferta</div>'
                    '<div class="v33-muted">Bilanci, medie e percentuale vittorie in un solo sguardo.</div></div>',
                    unsafe_allow_html=True)
        a,b=st.columns(2,gap="medium")
        with a: _venue_card("IN CASA",home,accent)
        with b: _venue_card("IN TRASFERTA",away,"#eab66b")
        if int(home.get("games",0)) and int(away.get("games",0)):
            st.markdown("#### Indicatori comparati")
            _duel("Percentuale vittorie",home.get("win_pct"),away.get("win_pct"),accent,"#eab66b","%")
            _duel("Media punti segnati",home.get("pf_g"),away.get("pf_g"),accent,"#eab66b")
            _duel("Media punti subiti · meno è meglio",home.get("ps_g"),away.get("ps_g"),accent,"#eab66b")
        else:
            st.info("Il confronto sarà disponibile dopo una gara in casa e una in trasferta.")
        st.caption("Medie derivate dai risultati finali, indipendentemente dai tabellini individuali.")
    with compare_tab:
        st.markdown('<div class="v33-section"><div class="v33-chip">03 / Team Matchup</div>'
                    '<div class="v33-h">Confronto tra squadre</div>'
                    '<div class="v33-muted">Dati affiancati e precedenti stagionali.</div></div>',
                    unsafe_allow_html=True)
        opponents=[r["squadra"] for r in board if r["squadra"]!=team]
        if not opponents:
            st.info("Nessuna avversaria disponibile.")
        else:
            opponent=st.selectbox("Seleziona avversaria",opponents,key=f'v33_vs_{girone}_{team}')
            other=records[opponent]
            color_b=_color(palette_getter(opponent))
            left,mid,right=st.columns([4,1,4],gap="small",vertical_alignment="center")
            with left:_team_card(team,row,rating,accent,logo_getter)
            with mid:st.markdown('<div style="text-align:center;color:#7dd3fc;font-weight:950">VS</div>',
                                 unsafe_allow_html=True)
            with right:_team_card(opponent,other,float(ratings.get(opponent,rating_initial)),
                                  color_b,logo_getter)
            st.markdown("#### Numeri a confronto")
            _duel("Power Rating Elo",rating,ratings.get(opponent,rating_initial),accent,color_b,digits=0)
            _duel("Punti in classifica",row.get("pts",0),other.get("pts",0),accent,color_b,digits=0)
            if int(row.get("p",0)) and int(other.get("p",0)):
                _duel("Vittorie (%)",100*row.get("w",0)/row["p"],
                      100*other.get("w",0)/other["p"],accent,color_b,"%")
                _duel("Punti segnati a partita",row.get("pf_g",0),other.get("pf_g",0),accent,color_b)
                _duel("Punti subiti a partita · meno è meglio",
                      row.get("ps_g",0),other.get("ps_g",0),accent,color_b)
            else:
                st.caption("Le medie diventano disponibili quando entrambe le squadre hanno disputato partite.")
            st.markdown("#### Scontri diretti")
            h2h=played[((played["Casa"]==team)&(played["Trasferta"]==opponent))|
                       ((played["Casa"]==opponent)&(played["Trasferta"]==team))]
            if h2h.empty:
                st.caption("Nessuno scontro diretto disputato nella stagione.")
            else:
                for g in h2h.sort_values("Giornata").itertuples(index=False):
                    st.markdown('<div class="v33-h2h">'
                                '<div class="v33-h2h-name">'+html.escape(str(g.Casa))+'</div>'
                                f'<div><div class="v33-h2h-score">{int(g.Punti_Casa)}–{int(g.Punti_Trasferta)}</div>'
                                f'<div class="v33-muted" style="text-align:center">G{int(g.Giornata)}</div></div>'
                                '<div class="v33-h2h-name" style="text-align:right">'
                                +html.escape(str(g.Trasferta))+'</div></div>',
                                unsafe_allow_html=True)
            st.caption("Il Rating è relativo al girone e non rappresenta una previsione certa.")

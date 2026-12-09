"""DR2 Puglia v35: simulatore scenari playoff, senza salvataggi su GitHub."""
from __future__ import annotations

import html
import pandas as pd
import streamlit as st

CSS = """
<style>
.s35-hero{background:radial-gradient(ellipse at 85% 0,rgba(251,191,36,.17),transparent 55%),linear-gradient(120deg,#102943,#0b172a);border:1px solid #385674;border-radius:20px;padding:24px;margin:12px 0 16px}
.s35-eyebrow{font-size:10px;font-weight:900;color:#facc67;text-transform:uppercase;letter-spacing:1.55px}
.s35-title{color:#fff;font-size:clamp(23px,3vw,32px);font-weight:950;margin:5px 0}
.s35-desc{font-size:12px;color:#b1c8df;line-height:1.65}
.s35-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:14px 0}
.s35-card{background:linear-gradient(140deg,#172e4b,#0d1d32);border:1px solid #30506e;border-radius:14px;padding:15px}
.s35-label{font-size:10px;font-weight:900;color:#96d8ff;letter-spacing:.7px;text-transform:uppercase}
.s35-team{font-size:13px;font-weight:850;color:#fff;overflow-wrap:anywhere;margin:8px 0}
.s35-points{font-size:25px;font-weight:950;color:#fff}
.s35-caption{font-size:11px;color:#a8bed6;line-height:1.6}
@media(max-width:680px){.s35-hero{padding:16px}.s35-grid{grid-template-columns:1fr;gap:7px}.s35-card{padding:12px}}
</style>
"""

def _qualification(boards, thirds):
    """FIP Puglia 26/27: winners directly to DR1, seconds + best third to playoff."""
    direct, playoff = set(), set()
    for group, rows in boards.items():
        if rows and any(int(x.get("p",0)) > 0 for x in rows):
            direct.add(str(rows[0]["squadra"]))
            if len(rows) > 1:
                playoff.add(str(rows[1]["squadra"]))
    ready = all(rows and any(int(x.get("p",0))>0 for x in rows) for rows in boards.values())
    third = str(thirds[0]["squadra"]) if ready and thirds else None
    if third:
        playoff.add(third)
    return direct, playoff, third

def _standings_table(group, old, updated, direct, playoff):
    old_ranks={str(r["squadra"]):i for i,r in enumerate(old,1)}
    records=[]
    for i,r in enumerate(updated,1):
        name=str(r["squadra"])
        previous=old_ranks.get(name,i)
        records.append({
            "Pos.":i, "Squadra":name, "Δ pos.":f"{previous-i:+d}" if i!=previous else "—",
            "G":int(r.get("p",0)), "V":int(r.get("w",0)), "S":int(r.get("l",0)),
            "Pts":int(r.get("pts",0)), "Diff.":int(r.get("diff",0)),
            "Situazione*":"DR1 diretta" if name in direct else ("Playoff" if name in playoff else ""),
        })
    st.subheader(group)
    st.dataframe(pd.DataFrame(records),hide_index=True,use_container_width=True)

def render_playoff_simulator(games_df:pd.DataFrame,compute_standings,
                             compute_thirds_standings,groups:list[str],bracket_renderer=None):
    """Hypothetical scores are stored only in st.session_state and a DataFrame copy."""
    st.markdown(CSS,unsafe_allow_html=True)
    st.markdown(
        '<div class="s35-hero"><div class="s35-eyebrow">DR2 Puglia / What-if Lab</div>'
        '<div class="s35-title">Simulatore playoff 2026/27</div>'
        '<div class="s35-desc">Inserisci risultati ipotetici e osserva cosa cambierebbe '
        'nella corsa alla promozione diretta e ai playoff. I dati reali restano invariati.</div></div>',
        unsafe_allow_html=True)
    st.info("**Formula FIP 2026/27:** 1ª di ogni girone promossa direttamente. "
            "Playoff tra 3 seconde e migliore 3ª; playout in tre nuovi gironi "
            "con le squadre dall'8ª all'11ª posizione. Tutti gli accoppiamenti "
            "restano provvisori finché la stagione regolare non termina.")
    pending=games_df[~games_df["Stato"].astype(str).str.strip().str.casefold().eq("giocata")]
    pending=pending[pending["Girone"].isin(groups)].sort_values(["Giornata","Girone","ID_Partita"])
    fixtures={str(r.ID_Partita):r for r in pending.itertuples(index=False)}
    scope=st.selectbox("Seleziona un girone per le gare",["Tutti i gironi"]+groups,
                       key="s35_scope")
    choices=[i for i,r in fixtures.items() if scope=="Tutti i gironi" or str(r.Girone)==scope]
    def label(match_id):
        r=fixtures[match_id]
        return f'{r.Girone} · G{int(r.Giornata):02d} · {r.Casa} vs {r.Trasferta}'
    picked=st.multiselect("Scegli fino a 6 gare da simulare",choices,format_func=label,
                          max_selections=6,key=f"s35_matches_{scope}")
    if picked:
        with st.form("s35_whatif_form"):
            draft={}
            old=st.session_state.get("s35_whatif",{})
            for match_id in picked:
                game=fixtures[match_id]
                st.markdown(f"**{html.escape(str(game.Casa))} – {html.escape(str(game.Trasferta))}**"
                            f" · giornata {int(game.Giornata)}")
                ca,cb=st.columns(2)
                with ca:
                    a=st.number_input("Punti casa",min_value=0,max_value=250,
                                      value=int(old.get(match_id,{}).get("Punti_Casa",0)),
                                      key=f"s35_score_h_{match_id}")
                with cb:
                    b=st.number_input("Punti ospite",min_value=0,max_value=250,
                                      value=int(old.get(match_id,{}).get("Punti_Trasferta",0)),
                                      key=f"s35_score_a_{match_id}")
                draft[match_id]={"Punti_Casa":int(a),"Punti_Trasferta":int(b)}
            if st.form_submit_button("Calcola scenario",type="primary",use_container_width=True):
                if any(min(scores.values())==0 or scores["Punti_Casa"]==scores["Punti_Trasferta"]
                       for scores in draft.values()):
                    st.error("Inserisci punteggi positivi e diversi: nel basket non sono previsti pareggi.")
                else:
                    st.session_state["s35_whatif"]=draft
                    st.success("Scenario applicato, senza modificare i risultati reali.")
    if st.button("↩️ Cancella lo scenario",key="s35_reset"):
        st.session_state.pop("s35_whatif",None)
        st.rerun()
    # Discard stale scenario items if the user has selected new games.
    active={gid:v for gid,v in st.session_state.get("s35_whatif",{}).items()
            if gid in fixtures and gid in picked}
    scenario=games_df.copy(deep=True)
    for match_id,scores in active.items():
        mask=scenario["ID_Partita"].astype(str).eq(match_id)
        scenario.loc[mask,"Stato"]="Giocata"
        scenario.loc[mask,"Punti_Casa"]=int(scores["Punti_Casa"])
        scenario.loc[mask,"Punti_Trasferta"]=int(scores["Punti_Trasferta"])
    baseline={g:compute_standings(g,games_df) for g in groups}
    projected={g:compute_standings(g,scenario) for g in groups}
    thirds=compute_thirds_standings(scenario)
    direct,playoff,third=_qualification(projected,thirds)
    st.markdown(f"### Panoramica dello scenario · {len(active)} gare ipotetiche")

    # Il tabellone reale e la formula FIP sono gestiti dal modulo v36.
    # Le selezioni what-if non modificano mai i risultati persistiti.
    if bracket_renderer is not None:
        bracket_renderer(projected)
    blocks=[]
    for g,ranked in projected.items():
        top=ranked[0] if ranked else {}
        blocks.append(
            '<div class="s35-card"><div class="s35-label">'+html.escape(g)+'</div>'
            '<div class="s35-team">'+html.escape(str(top.get("squadra","—")))+'</div>'
            f'<div class="s35-points">{int(top.get("pts",0))}</div>'
            '<div class="s35-caption">Punti della capolista nello scenario · zona promozione diretta</div></div>')
    st.markdown('<div class="s35-grid">'+''.join(blocks)+'</div>',unsafe_allow_html=True)
    if third:
        st.success(f"Migliore terza in zona playoff: **{third}**")
    else:
        st.caption("La migliore terza sarà indicata dopo che tutti i gironi avranno risultati disponibili.")
    for g in groups:
        _standings_table(g,baseline[g],projected[g],direct,playoff)
    st.subheader("Mini-classifica delle terze")
    if thirds:
        st.dataframe(pd.DataFrame([
            {"#":i,"Squadra":r["squadra"],"Girone":r["girone"],
             "Punti":r["pts"],"Differenziale":r["diff"],
             "Accesso playoff*":"●" if third==r["squadra"] else ""}
            for i,r in enumerate(thirds,1)]),hide_index=True,use_container_width=True)
    st.caption("*Schema di qualificazione della DR2 Puglia 2026/27: prima di ogni girone "
               "direttamente in DR1; tre seconde e migliore terza ai playoff. "
               "L'applicazione usa le classifiche e i criteri di parità disponibili nel sito. "
               "Eventuali rettifiche federali e partite mancanti possono cambiare la situazione. "
               "Questa è soltanto una simulazione: non salva risultati e non certifica qualificazioni.")

"""DR2 Puglia v36 - visualizzazione tabellone playoff e gironi playout.
Uses C.U. 95 02/11/2026; no database mutations.
"""
from __future__ import annotations

import html
import streamlit as st
import pandas as pd
from dr2_postseason_core import (project, playout_rounds,
                                playout_standings, SEMI_DATES, FINAL_DATES,
                                PLAYOUT_SUGGESTED_DATES)

CSS = """
<style>
.post36-title{font-size:clamp(23px,3vw,31px);font-weight:950;color:#eff8ff;margin:3px 0}
.post36-kicker{font-size:10px;font-weight:900;letter-spacing:1.55px;color:#7dd3fc;text-transform:uppercase}
.post36-intro{background:radial-gradient(ellipse at 92% 10%,rgba(56,189,248,.17),transparent 58%),linear-gradient(115deg,#112a45,#0b172b);border:1px solid #33516f;border-radius:17px;padding:20px;margin:17px 0 15px}
.post36-text{font-size:12px;line-height:1.65;color:#abc6dd}
.post36-label{font-size:11px;letter-spacing:1px;color:#facc64;font-weight:900;text-transform:uppercase}
.post36-fixture{background:linear-gradient(155deg,#172e4b,#0d1d32);border:1px solid #304d6d;border-radius:13px;padding:15px;margin-bottom:12px}
.post36-matchup{font-size:13px;color:#fff;font-weight:850;margin:10px 0 4px;line-height:1.5;overflow-wrap:anywhere}
.post36-hint{font-size:11px;color:#a8bed6;line-height:1.5}
.post36-pill{display:inline-block;background:#223c57;border:1px solid #365a78;border-radius:16px;padding:5px 10px;color:#d7e8f7;font-size:10px;font-weight:850;margin:3px}
.post36-champion{padding:12px 16px;border:1px solid #facc64;border-radius:12px;background:#302d22;color:#fde68a;font-weight:900}
.post36-group-title{font-size:18px;font-weight:900;color:#f8fafc;margin:12px 0 2px}
.post36-fixtures{background:#10233b;border:1px solid #304761;border-radius:13px;padding:14px;margin:10px 0}
.post36-flag{font-size:11px;color:#b1c8df}
@media(max-width:680px){.post36-intro{padding:14px}.post36-fixture{padding:12px}}
</style>
"""

def _name(row):
    return str(row.get("squadra","—"))

def _safe(value):
    return html.escape(str(value))

def _header(kicker, title, caption):
    st.markdown('<div class="post36-intro">'
                f'<div class="post36-kicker">{_safe(kicker)}</div>'
                f'<div class="post36-title">{_safe(title)}</div>'
                f'<div class="post36-text">{_safe(caption)}</div></div>',
                unsafe_allow_html=True)

def _team_card(row, logo_getter=None, hint=""):
    name=_name(row)
    with st.container(border=True):
        if logo_getter:
            pic,text=st.columns([1,4],vertical_alignment="center",gap="small")
            with pic:
                result=logo_getter(name)
                if result:
                    st.image(result[0] if isinstance(result,tuple) else result,width=48)
                else:
                    st.markdown("🏀")
            with text:
                st.markdown(f"**{name}**")
                st.caption(f'{int(row.get("pts",0))} punti · Diff {int(row.get("diff",0)):+d}')
        else:
            st.markdown(f"**{name}**")
            st.caption(f'{int(row.get("pts",0))} punti · Diff {int(row.get("diff",0)):+d}')
        if hint:
            st.caption(hint)

def render_playoff_bracket(boards, logo_getter=None):
    """Refreshes from latest league boards or v35 what-if boards."""
    st.markdown(CSS,unsafe_allow_html=True)
    data=project(boards)
    _header("CU FIP 95 · Seconda fase", "Tabellone playoff 2027",
            "3 seconde più la migliore terza. Semifinali e finale al meglio delle 3 gare.")
    st.markdown("#### Promozioni dirette in DR1")
    cols=st.columns(3,gap="small")
    for col,group,row in zip(cols,boards,data["direct"]):
        with col:
            _team_card(row,logo_getter,hint=f"Capolista · {group} · situazione attuale")
    if data["third_draw"]:
        st.warning("Parità tra migliori terze su punti, differenza canestri e punti segnati: "
                   "il comunicato prevede il **sorteggio**. L'abbinamento indicato è provvisorio.")
    if data["second_draw"]:
        st.warning("Due o più seconde hanno identici punti, differenziale e punti segnati. "
                   "Il comunicato non specifica come ordinare le seconde dei diversi gironi: "
                   "teste di serie e abbinamenti sono da confermare dalla FIP.")
    st.caption("Le seconde sono ordinate qui in via indicativa per punti, differenziale e punti segnati. "
               "Il C.U. 95 definisce gli accoppiamenti, ma non esplicita il criterio comparativo tra le seconde.")
    st.markdown("#### Semifinali · 2, 9 e 16 maggio 2027")
    left,right=st.columns(2,gap="medium")
    winners=[]
    for col,i,semi in ((left,1,data["semis"][0]),(right,2,data["semis"][1])):
        with col:
            with st.container(border=True):
                st.markdown(f'<div class="post36-label">Semifinale {i} · Best of 3</div>',
                            unsafe_allow_html=True)
                _team_card(semi["home"],logo_getter,semi["seed_1"])
                st.markdown('<div class="post36-label" style="text-align:center">VS</div>',
                            unsafe_allow_html=True)
                _team_card(semi["away"],logo_getter,semi["seed_2"])
                st.caption("Date previste: "+", ".join(SEMI_DATES))
                winner=st.selectbox("Vincente simulata",["Da definire",_name(semi["home"]),
                    _name(semi["away"])],key=f'post36_semi_{i}_{_name(semi["home"])}_{_name(semi["away"])}')
                winners.append(winner)
    st.markdown("#### Finale · 23, 30 maggio e 6 giugno 2027")
    with st.container(border=True):
        st.markdown('<div class="post36-label">Finale · Best of 3 · 4ª promozione</div>',
                    unsafe_allow_html=True)
        a,b=winners
        st.markdown(f'<div class="post36-matchup">{_safe(a)} &nbsp; VS &nbsp; {_safe(b)}</div>',
                    unsafe_allow_html=True)
        st.caption("Date previste: "+", ".join(FINAL_DATES))
        if a!="Da definire" and b!="Da definire":
            champion=st.selectbox("Vincente simulata della finale",
                                  ["Da definire",a,b],key=f"post36_champion_{a}_{b}")
            if champion!="Da definire":
                st.markdown(
                    '<div class="post36-champion">🏆 '
                    +_safe(champion)+' · 4ª promozione simulata in DR1</div>',
                    unsafe_allow_html=True)
        else:
            st.info("Seleziona le due vincenti delle semifinali per completare il tabellone.")
    st.markdown("#### Confronto delle terze")
    thirds=[{"#":i,"Girone":row.get("girone",""),"Squadra":_name(row),
             "Punti":row.get("pts",0),"Diff.":row.get("diff",0),"PF":row.get("pf",0)}
             for i,row in enumerate(data["thirds"],1)]
    st.dataframe(pd.DataFrame(thirds),hide_index=True,use_container_width=True)
    st.caption("Il tabellone si aggiorna automaticamente quando cambiano i risultati della "
               "stagione regolare. Le vincenti selezionate sono simulazioni locali, non risultati ufficiali.")
    return data

def render_playout_lab(boards, logo_getter=None):
    st.markdown(CSS,unsafe_allow_html=True)
    data=project(boards)
    _header("CU FIP 95 · Terza fase", "Playout Lab 2027",
            "Tre gironi da quattro squadre: 8ª, 9ª, 10ª e 11ª delle classifiche "
            "si incrociano secondo la formula FIP. Andata e ritorno dal 2 maggio al 6 giugno.")
    st.caption("Ogni variazione dei risultati della stagione regolare aggiorna automaticamente "
               "la composizione dei tre gironi. Il comunicato non pubblica qui gli accoppiamenti "
               "giornata per giornata: quelli mostrati di seguito sono esempi matematicamente validi.")
    a,b,c=st.tabs(["🏀 Playout 1","🏀 Playout 2","🏀 Playout 3"])
    for idx,(tab,pool) in enumerate(zip((a,b,c),data["playout"]),1):
        with tab:
            st.markdown(f'<div class="post36-group-title">{_safe(pool["name"])}</div>',
                        unsafe_allow_html=True)
            st.caption("Composizione ufficiale da C.U. 95: "+", ".join(
                f"{pos}{group[-1]}" for group,pos in pool["slots"]))
            names=[_name(t) for t in pool["teams"]]
            cards=st.columns(2,gap="small")
            for j,row in enumerate(pool["teams"]):
                with cards[j%2]:
                    _team_card(row,logo_getter,hint=f'{pool["slots"][j][1]}ª · {pool["slots"][j][0]}')
            st.markdown("#### Classifica playout simulata")
            fixtures=playout_rounds(names)
            scores={}
            previous=st.session_state.setdefault("post36_playout_results",{})
            with st.expander("Simula i risultati delle 6 giornate",expanded=False):
                with st.form(f"post36_form_pool_{idx}"):
                    staged={}
                    for r_num,round_games in enumerate(fixtures,1):
                        st.markdown(f"**Giornata simulata {r_num}**")
                        for k,(home,away) in enumerate(round_games,1):
                            key=f"{idx}|{r_num}|{home}|{away}"
                            st.caption(f"{home} – {away}")
                            x,y=st.columns(2)
                            old=previous.get(key,{})
                            with x:
                                hs=st.number_input("Punti casa",0,250,
                                    value=int(old.get("hs",0)),
                                    key=f"post36_h_{key}")
                            with y:
                                aw=st.number_input("Punti ospite",0,250,
                                    value=int(old.get("aw",0)),
                                    key=f"post36_a_{key}")
                            staged[key]=(home,away,int(hs),int(aw))
                    if st.form_submit_button("Calcola classifica playout",type="primary",
                                              use_container_width=True):
                        bad=[entry for entry in staged.values() if
                             (entry[2] or entry[3]) and (entry[2]<=0 or entry[3]<=0 or entry[2]==entry[3])]
                        if bad:
                            st.error("Completa entrambe le marcature, positive e diverse, per ogni gara simulata.")
                        else:
                            # overwrite only this pool; other pools' scenarios remain
                            previous={k:v for k,v in previous.items() if not k.startswith(f"{idx}|")}
                            previous.update({k:{"hs":q[2],"aw":q[3]} for k,q in staged.items()
                                             if q[2]>0 and q[3]>0})
                            st.session_state["post36_playout_results"]=previous
                            st.success("Classifica simulata aggiornata in questa sessione.")
            for r_num,round_games in enumerate(fixtures,1):
                for home,away in round_games:
                    key=f"{idx}|{r_num}|{home}|{away}"
                    value=st.session_state.get("post36_playout_results",{}).get(key)
                    if value and value.get("hs",0)>0 and value.get("aw",0)>0 and value["hs"]!=value["aw"]:
                        scores[(home,away)]=(int(value["hs"]),int(value["aw"]))
            rank=playout_standings(names,scores)
            completed=sum(r["g"] for r in rank)//2
            table=[]
            for n,row in enumerate(rank,1):
                label=("Zona DR3 (provvisoria)" if n==4 and completed>0 else "—")
                table.append({"#":n,"Squadra":row["squadra"],"G":row["g"],"V":row["w"],
                              "S":row["l"],"PF":row["pf"],"PS":row["ps"],
                              "Diff.":row["diff"],"Pts":row["pts"],"Zona":label})
            st.dataframe(pd.DataFrame(table),hide_index=True,use_container_width=True)
            st.caption(f"{completed}/12 gare ipotetiche inserite · ultima classificata "
                       "a fine playout retrocessa in DR3 (non ancora determinabile).")
            if st.button("Cancella scenari del girone",key=f"post36_clear_{idx}"):
                st.session_state["post36_playout_results"]={
                    k:v for k,v in st.session_state.get("post36_playout_results",{}).items()
                    if not k.startswith(f"{idx}|")}
                st.rerun()
    st.caption("Avvertenza: il C.U. 95 non definisce nelle pagine fornite criteri di "
               "parità dei nuovi gironi né il calendario puntuale. In caso di parità "
               "la tabella usa provvisoriamente differenza canestri e punti fatti, "
               "che non vanno considerati criteri FIP accertati. "
               "Le simulazioni restano nella sessione e non modificano i JSON.")

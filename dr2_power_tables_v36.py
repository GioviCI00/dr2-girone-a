"""DR2 Puglia v36 - Power Ranking tables in the design language of Classifica."""
from __future__ import annotations
import html
from urllib.parse import quote
import streamlit as st

CSS = """
<style>
.pr36-wrap{overflow-x:auto;border:1px solid rgba(148,163,184,.23);border-radius:16px;
  background:linear-gradient(180deg,#0b192c,#0f2440);padding:11px 12px;
  box-shadow:0 8px 22px rgba(0,0,0,.24);margin:13px 0}
.pr36-head,.pr36-row{display:grid;grid-template-columns:37px 43px minmax(210px,1.8fr) 65px 43px 43px 43px 55px 85px 95px 80px;
  gap:8px;align-items:center;text-align:center;min-width:925px}
.pr36-head{padding:9px 10px 12px;border-bottom:1px solid rgba(255,255,255,.13);
  color:#fbbf24;font-size:10px;font-weight:900;letter-spacing:.5px}
.pr36-row{padding:9px 10px;margin:6px 0;color:#e8f2ff;border-radius:10px;
  border:1px solid rgba(255,255,255,.1);background:rgba(15,28,48,.9);font-size:12px;
  transition:border-color .15s,background .15s}
.pr36-row:hover{background:#1b3555;border-color:#567999}
.pr36-toritto{border-left:4px solid #eabd3e;background:linear-gradient(90deg,rgba(0,51,160,.28),#11253e)}
.pr36-position{font-size:18px;font-weight:950;color:#facc64}
.pr36-logo{display:block;width:37px;height:37px;background:#fff;border-radius:9px;object-fit:contain;padding:2px;margin:auto}
.pr36-name{text-align:left;font-size:12px;font-weight:850;line-height:1.35}
.pr36-name a{color:#f8fafc!important;text-decoration:none!important}
.pr36-name a:hover{color:#facc64!important}
.pr36-small{display:block;font-size:10px;color:#99b2ce;font-weight:600;margin-top:3px}
.pr36-rating{display:inline-block;padding:6px 9px;border-radius:9px;background:#1a3b60;color:#a8e1ff;font-size:14px;font-weight:950;border:1px solid #39678a}
.pr36-stars{color:#facc64;font-size:13px;letter-spacing:1px}
.pr36-up{color:#65dfb0;font-weight:900}.pr36-down{color:#fca5a5;font-weight:900}
.pr36-static{color:#96aac2;font-weight:900}
.pr36-heading{font-size:20px;font-weight:950;color:#f8fafc;margin:12px 0 4px}
.pr36-foot{font-size:11px;color:#a7bfd6;line-height:1.6;margin:6px 0 14px}
@media(max-width:750px){
.pr36-wrap{padding:8px}
.pr36-head,.pr36-row{min-width:850px;grid-template-columns:34px 40px minmax(170px,1.7fr) 60px 40px 40px 40px 50px 80px 85px 72px}
}
</style>
"""
def _stars(rating):
    return sum((rating>=threshold) for threshold in (1350,1450,1550,1650))+1

def _name(row):
    return str(row.get("squadra",row.get("Squadra","")))

def _group(row):
    return str(row.get("girone",row.get("Girone","")))

def _i(v):
    try:return int(v)
    except (ValueError,TypeError):return 0

def _rating_rows(boards,rating_data,mode):
    ratings=rating_data.get("ratings",{})
    out=[]
    for group,rows in boards.items():
        for position,raw in enumerate(rows,1):
            team=_name(raw)
            out.append({
                "squadra":team,"girone":group,"pos":position,
                "p":_i(raw.get("p",raw.get("G",0))),
                "w":_i(raw.get("w",raw.get("V",0))),
                "l":_i(raw.get("l",raw.get("S",0))),
                "pts":_i(raw.get("pts",raw.get("Pts",0))),
                "diff":_i(raw.get("diff",raw.get("Diff",0))),
                "pf":_i(raw.get("pf",raw.get("PF",0))),
                "rating":float(ratings.get(team,1500)),
            })
    if mode=="Rating Elo":
        return sorted(out,key=lambda r:(-r["rating"],-r["p"],r["squadra"]))
    return sorted(out,key=lambda r:(-r["pts"],-r["diff"],-r["pf"],r["squadra"]))

def render_power_table(boards, rating_data, logo_map, base_group,
                       key_prefix="power_v36", show_all_option=True):
    """Same board style as standings; default Elo sort. Can show all 33."""
    st.markdown(CSS,unsafe_allow_html=True)
    visible_groups=list(boards)
    chosen=base_group if base_group in visible_groups else visible_groups[0]
    x,y=st.columns([1.3,1])
    with x:
        scope=st.radio("Ambito",["Singolo girone","Tutte le 33 squadre"] if show_all_option
                       else ["Singolo girone"],horizontal=True,key=f"{key_prefix}_scope")
    with y:
        ordering=st.selectbox("Ordina per",["Rating Elo","Classifica sportiva"],
                              key=f"{key_prefix}_order")
    group=chosen
    if scope=="Singolo girone" and show_all_option and len(visible_groups)>1:
        group=st.selectbox("Seleziona girone",visible_groups,
                           index=visible_groups.index(chosen),key=f"{key_prefix}_group")
    view={g:rows for g,rows in boards.items() if scope=="Tutte le 33 squadre" or g==group}
    rows=_rating_rows(view,rating_data,ordering)
    search=st.text_input("Cerca squadra",placeholder="Nome o girone…",key=f"{key_prefix}_filter")
    if search.strip():
        q=search.casefold().strip()
        rows=[r for r in rows if q in r["squadra"].casefold() or q in r["girone"].casefold()]
    if scope=="Tutte le 33 squadre":
        st.warning("**Confronto intergirone puramente descrittivo.** Senza incroci tra gironi, "
                   "gli Elo a base 1.500 non misurano la forza tecnica assoluta delle 33 squadre. "
                   "Non è una classifica federale né determina le qualificazioni.")
    else:
        st.caption("Le posizioni sportivo-federali (indicatore «POS CL») non coincidono con l'ordine Elo.")
    if not rows:
        st.info("Nessuna squadra nel filtro.")
        return []
    last=rating_data.get("last_delta",{})
    played=rating_data.get("played_count",{})
    out=['<div class="pr36-wrap"><div class="pr36-head">'
         '<div>#</div><div>LOGO</div><div style="text-align:left">SQUADRA</div>'
         '<div>POS CL</div><div>G</div><div>V</div><div>S</div>'
         '<div>PTS</div><div>ELO</div><div>STELLE</div><div>Δ ELO</div></div>']
    for rank,row in enumerate(rows,1):
        team=row["squadra"]
        enc=html.escape(team)
        image_url=logo_map.get(f"raw_src::{team}","")
        logo=(f'<img class="pr36-logo" alt="" loading="lazy" src="{html.escape(str(image_url),quote=True)}"/>'
              if image_url else '<span>🏀</span>')
        rating=row["rating"]
        n=_i(played.get(team,0))
        delta=float(last.get(team,0))
        delta_class="pr36-up" if delta>0 else "pr36-down" if delta<0 else "pr36-static"
        delta_text=f"{delta:+.1f}" if n else "—"
        stars=_stars(rating)
        c=' pr36-toritto' if "TORITTO" in team.upper() else ''
        out.append(
            f'<div class="pr36-row{c}"><div class="pr36-position">{rank:02d}</div>'
            f'<div>{logo}</div>'
            f'<div class="pr36-name"><a target="_self" href="?team={quote(team,safe="")}">{enc}</a>'
            f'<span class="pr36-small">{html.escape(row["girone"])}</span></div>'
            f'<div>{row["pos"]}°</div><div>{row["p"]}</div><div>{row["w"]}</div>'
            f'<div>{row["l"]}</div><div class="pr36-position">{row["pts"]}</div>'
            f'<div><span class="pr36-rating">{rating:.1f}</span></div>'
            f'<div class="pr36-stars">{"★"*stars}{"☆"*(5-stars)}</div>'
            f'<div class="{delta_class}">{delta_text}</div></div>'
        )
    out.append('</div>')
    st.markdown("".join(out),unsafe_allow_html=True)
    st.markdown('<div class="pr36-foot">«#» indica la posizione della graduatoria visualizzata, '
                '«POS CL» la posizione nella classifica ufficiale del singolo girone '
                '(comprendente eventuali riordini manuali). Le stelle dipendono da soglie Elo '
                'fisse; Δ è la variazione dell’ultima giornata valida.</div>',
                unsafe_allow_html=True)
    return rows

def test_table():
    boards={"Girone A":[{"squadra":"A","p":2,"w":2,"pts":4},
                       {"squadra":"B","p":2,"w":0,"pts":0}],
            "Girone B":[{"squadra":"C","p":2,"w":1,"pts":2}]}
    result=_rating_rows(boards,{"ratings":{"A":1501,"B":1499,"C":1550}},"Rating Elo")
    assert [r["squadra"] for r in result]==["C","A","B"]
    assert _stars(1499)==3
    return True
if __name__=="__main__":
    assert test_table()

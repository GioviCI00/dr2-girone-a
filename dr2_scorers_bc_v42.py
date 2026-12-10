"""DR2 Puglia v42: scorers-only B/C, independently stored from box scores.

Only scored points are known. Missing players, minutes, attempts, rebounds
and appearances remain unknown. User-provided PDFs/images/text/CSV only;
no unauthorized harvesting from external sport websites.
"""
from __future__ import annotations

import csv
import html as html_lib
from urllib.parse import quote
import hashlib
import io
import re
import unicodedata
from collections import defaultdict

import pandas as pd
import streamlit as st

SCORER_PATH = "marcatori_bc.json"
GROUPS = ("Girone B", "Girone C")
COLUMNS = ["ID_Partita", "Lato", "Giocatore", "PUN", "Fonte"]


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "").upper())
    return " ".join(re.findall(r"[A-Z0-9]+", "".join(c for c in s if not unicodedata.combining(c))))


def fixtures(df):
    return {str(g["ID_Partita"]):g for g in df.to_dict("records") if g["Girone"] in GROUPS}


def side_for(value, game):
    name = norm(value)
    home, away = norm(game["Casa"]), norm(game["Trasferta"])
    if name in ("CASA", "HOME", "C", "H") or name == home:
        return "home"
    if name in ("OSPITE", "OSPITI", "TRASFERTA", "AWAY", "A", "T") or name == away:
        return "away"
    if len(name) >= 8 and name in home and name not in away:
        return "home"
    if len(name) >= 8 and name in away and name not in home:
        return "away"
    return None


def parse_csv(blob, df, source="CSV"):
    decoded = blob.decode("utf-8-sig")
    reader = csv.DictReader(
        io.StringIO(decoded),
        delimiter=";" if decoded.splitlines()[0].count(";") >= 2 else ",",
    )
    if not {"ID_Partita","Squadra","Giocatore","PUN"}.issubset(reader.fieldnames or []):
        raise ValueError("CSV: servono ID_Partita;Squadra;Giocatore;PUN.")
    games = fixtures(df)
    rows, errors = [], []
    for line, rec in enumerate(reader, 2):
        mid = str(rec.get("ID_Partita","") or "").strip()
        match = games.get(mid)
        if not match:
            errors.append(f"{source}, riga {line}: ID {mid} non valido per B/C.")
            continue
        side = side_for(rec.get("Squadra"), match)
        if not side:
            errors.append(f"{source}, riga {line}: squadra non riconosciuta per {mid}.")
            continue
        rows.append({"ID_Partita":mid,"Lato":side,
                     "Giocatore":str(rec.get("Giocatore","") or "").strip(),
                     "PUN":rec.get("PUN",""),"Fonte":source})
    return rows,errors


_PLAYER = re.compile(
    r"^\s*(?:\#?[0-9]{1,2}\s+)?([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'.\- ]{2,55}?)"
    r"\s*(?:\s+|[:\-]\s*|\(\s*)([0-9]{1,3})\s*\)?\s*$"
)


def _unique_match_id(filename, text, games):
    """Match an exact fixture ID, or uniquely recognize both club names."""
    ids = re.findall(r"\b[BC][0-9]{2}_[0-9]{4}\b",filename+"\n"+text,re.I)
    ids = sorted({m.upper() for m in ids if m.upper() in games})
    if len(ids) == 1:
        return ids[0]
    if ids:
        return None
    try:
        from dr2_results_import_v411 import ALIASES
    except ImportError:
        ALIASES = {}
    content = norm(filename+"\n"+text)
    possible = []
    for mid, game in games.items():
        def found(club):
            variants = [club]+list(ALIASES.get(club,[]))
            return any(
                len(norm(name)) >= 8 and
                len(norm(name).split()) >= 2 and
                re.search(r"(?<![A-Z0-9])"+re.escape(norm(name))+r"(?![A-Z0-9])",content)
                for name in variants
            )
        if found(game["Casa"]) and found(game["Trasferta"]):
            possible.append(mid)
    return possible[0] if len(possible)==1 else None


def parse_report(text, df, filename="testo"):
    """Read player lines in distinct CASA / OSPITE sections. No silent guesses."""
    games = fixtures(df)
    mid = _unique_match_id(filename,text,games)
    if mid is None:
        return [], [f"{filename}: impossibile abbinare la gara. Inserisci l'ID "
                    "partita nel nome del file o nel testo."]
    game = games[mid]
    side, rows = None, []
    for source_line in text.splitlines():
        content = source_line.strip()
        if not content:
            continue
        prefix = re.match(r"^(CASA|OSPITE|OSPITI|TRASFERTA)\s*:\s*(.*)$", content,re.I)
        if prefix:
            side=side_for(prefix.group(1),game)
            content=prefix.group(2).strip()
        elif content.endswith(":"):
            declared=side_for(content[:-1],game)
            if declared:
                side=declared
                continue
        elif side_for(content,game):
            side=side_for(content,game)
            continue
        if not side:
            continue
        for atom in re.split(r"\s*[,;]\s*",content):
            match=_PLAYER.fullmatch(atom)
            if not match:
                continue
            name=" ".join(match.group(1).split())
            if norm(name) in ("CASA","OSPITE","FINALE") or len(norm(name))<4:
                continue
            rows.append({"ID_Partita":mid,"Lato":side,
                         "Giocatore":name,"PUN":int(match.group(2)),
                         "Fonte":filename})
    return rows,([] if rows else [f"{filename}: nessun giocatore individuato."])


def extract_file(upload):
    data = upload.getvalue()
    if len(data)>12_000_000:
        raise ValueError("Dimensione massima 12 MB.")
    ext=upload.name.rsplit(".",1)[-1].lower()
    if ext=="csv":
        return "csv",data
    if ext=="txt":
        return "text",data.decode("utf-8-sig")
    if ext=="pdf":
        import fitz
        doc=fitz.open(stream=data,filetype="pdf")
        if len(doc)>12:
            raise ValueError("Il PDF può avere massimo 12 pagine.")
        raw="\n".join(page.get_text("text") for page in doc)
        if raw.strip():
            return "text",raw
        import pytesseract
        from PIL import Image
        parts=[]
        for page in doc:
            pix=page.get_pixmap(matrix=fitz.Matrix(1.7,1.7),alpha=False)
            im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
            parts.append(pytesseract.image_to_string(im,config="--psm 6"))
        return "text","\n".join(parts)
    if ext in ("jpg","jpeg","png","webp"):
        from PIL import Image,ImageOps
        import pytesseract
        im=ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
        if im.width*im.height>22_000_000:
            raise ValueError("Immagine oltre 22 megapixel.")
        return "text",pytesseract.image_to_string(im,config="--psm 6")
    raise ValueError("Formato non supportato.")


def _score(value):
    try:
        if pd.isna(value) or str(value).strip()=="":
            return None
        n=float(value)
        return int(n) if 0<=n<=150 and n==int(n) else None
    except (ValueError,TypeError):
        return None


def validate(rows, games_df, store, replace=False):
    """Only save complete team-point sums; enforce completed fixture and uniqueness."""
    lookup=fixtures(games_df)
    grouped=defaultdict(list)
    problems,unchanged=[],[]
    for idx, row in enumerate(rows,1):
        mid=str(row.get("ID_Partita","") or "").strip()
        match=lookup.get(mid)
        if match is None:
            problems.append(f"Riga {idx}: partita non valida nei gironi B/C.")
            continue
        if str(match["Stato"]).strip().casefold()!="giocata":
            problems.append(f"{mid}: risultato finale non ancora registrato.")
            continue
        side=str(row.get("Lato","") or "").lower()
        name=str(row.get("Giocatore","") or "").strip()
        points=_score(row.get("PUN"))
        if side not in ("home","away") or len(norm(name))<4 or points is None:
            problems.append(f"{mid}, riga {idx}: lato, nome o punti non valido.")
            continue
        grouped[(mid,side)].append((name,points,str(row.get("Fonte","") or "")))
    accepted={}
    for (mid,side),players in grouped.items():
        match=lookup[mid]
        names=[norm(p[0]) for p in players]
        if len(names)!=len(set(names)):
            problems.append(f"{mid} {side}: nominativi duplicati.")
            continue
        expected=int(match["Punti_Casa" if side=="home" else "Punti_Trasferta"])
        actual=sum(p for _,p,_ in players)
        if actual!=expected:
            problems.append(f"{mid} {side}: somma giocatori {actual} diversa dal finale {expected}.")
            continue
        cleaned=sorted(({"Giocatore":name,"PUN":pts} for name,pts,_ in players),
                       key=lambda p:norm(p["Giocatore"]))
        previous=store.get(mid,{}).get(side,[])
        if previous==cleaned:
            unchanged.append((mid,side))
            continue
        if previous and not replace:
            problems.append(f"{mid} {side}: dati già presenti diversi; autorizza la sostituzione.")
            continue
        accepted[(mid,side)]={
            "players":cleaned,
            "source":", ".join(sorted(set(x[2] for x in players if x[2])))[:240],
        }
    return accepted,problems,unchanged


def aggregate(store,games_df,girone=None,team=None):
    """Never infer appearances or zero-point outings from incomplete scorer lists."""
    lookup=fixtures(games_df)
    data,covered={},set()
    for mid,record in store.items():
        match=lookup.get(mid)
        if not match or str(match["Stato"]).casefold()!="giocata":
            continue
        if girone and match["Girone"]!=girone:
            continue
        for side in ("home","away"):
            club=match["Casa" if side=="home" else "Trasferta"]
            if team and club!=team:
                continue
            players=record.get(side,[])
            expected=int(match["Punti_Casa" if side=="home" else "Punti_Trasferta"])
            if not players or sum(int(p["PUN"]) for p in players)!=expected:
                continue
            covered.add((mid,side))
            for p in players:
                key=(club,norm(p["Giocatore"]))
                row=data.setdefault(key,{
                    "Squadra":club,"Giocatore":p["Giocatore"],
                    "Punti":0,"Gare censite":0,"Gare con punti":0,
                })
                row["Punti"]+=int(p["PUN"])
                row["Gare censite"]+=1
                if int(p["PUN"])>0:
                    row["Gare con punti"]+=1
    return sorted(data.values(),key=lambda r:(-r["Punti"],r["Giocatore"])),covered


def _render_scorers_linked(rows, season=False):
    """Names link to the public Player Profile 2.0 page.

    Do not represent a scored-game listing as official appearances.
    """
    header=(
        "<th>Squadra</th><th>Giocatore</th><th>Punti censiti</th>"
        + ("<th>Gare con voce</th>" if season else "")
    )
    items=[]
    for row in rows:
        club=str(row.get("Squadra",""))
        person=str(row.get("Giocatore",""))
        href="?team="+quote(club,safe="")+"&player="+quote(person,safe="")
        pts=int(row.get("Punti",0))
        seen=int(row.get("Gare censite",0))
        items.append(
            "<tr>"
            f'<td>{html_lib.escape(club)}</td>'
            f'<td><a href="{html_lib.escape(href,quote=True)}" target="_self" '
            'style="color:#76d6ff;font-weight:800;text-decoration:underline">'
            f'{html_lib.escape(person)}</a></td>'
            f'<td style="font-weight:900;color:#facc75">{pts}</td>'
            +(f"<td>{seen}</td>" if season else "")
            +"</tr>"
        )
    st.markdown(
        '<div style="overflow-x:auto;border:1px solid #335170;'
        'border-radius:13px;background:#102338">'
        '<table style="width:100%;border-collapse:collapse;font-size:13px;'
        'color:#eaf5ff;text-align:left">'
        '<thead><tr style="color:#c3d6e8;background:#183754">'
        +header+'</tr></thead><tbody>'
        + "".join(
            row.replace("<tr>",'<tr style="border-top:1px solid #29425c">')
            .replace("<td>",'<td style="padding:10px 12px">')
            for row in items
        )+'</tbody></table></div>',
        unsafe_allow_html=True,
    )


def render_match_points(match,store):
    mid=str(match["ID_Partita"])
    record=store.get(mid,{})
    details=[]
    for side in ("home","away"):
        players=record.get(side,[])
        expected=int(match["Punti_Casa" if side=="home" else "Punti_Trasferta"])
        if not players or sum(int(p["PUN"]) for p in players)!=expected:
            continue
        club=match["Casa" if side=="home" else "Trasferta"]
        details.extend({"Squadra":club,"Giocatore":p["Giocatore"],"Punti":p["PUN"]}
                       for p in sorted(players,key=lambda p:-int(p["PUN"])))
    if not details:
        return False
    st.markdown("### 🏀 Marcatori — Solo punti")
    st.caption("I dati non disponibili (minuti, tiri, rimbalzi, assist, falli) non equivalgono a zero. "
               "Non è garantita la presenza dei giocatori con zero punti.")
    _render_scorers_linked(details)
    return True


def render_scoring_board(girone, games_df, store, team=None):
    rows,covered=aggregate(store,games_df,girone,team)
    if team:
        st.subheader("🏀 Marcatori registrati · Solo punti")
        played=games_df[(games_df["Stato"].astype(str).str.casefold()=="giocata")
                        & ((games_df["Casa"]==team) | (games_df["Trasferta"]==team))]
        coverage=sum(1 for mid,side in covered if
                     any(str(g.ID_Partita)==mid for g in played.itertuples(index=False)))
        st.caption(f"Copertura: {coverage}/{len(played)} tabellini squadra; presenze e media per partita non disponibili.")
    else:
        st.subheader(f"🏅 Classifica marcatori — {girone}")
        total=2*len(games_df[
            (games_df["Girone"]==girone)
            & games_df["Stato"].astype(str).str.casefold().eq("giocata")
        ])
        st.caption(f"Copertura: {len(covered)}/{total} tabellini squadra. "
                   "Graduatoria parziale dei soli punti realmente registrati.")
    if not rows:
        st.info("Nessun marcatore B/C ancora importato e verificato.")
        return
    if not team:
        selected=st.selectbox("Filtra squadra",["Tutte"]+sorted({r["Squadra"] for r in rows}),
                               key=f"sc42_filter_{girone}")
        if selected!="Tutte":
            rows=[r for r in rows if r["Squadra"]==selected]
    _render_scorers_linked(rows, season=True)


def render_import(games_df,load_store,save_rows):
    st.markdown("## 🏀 Import Marcatori B/C — Solo punti")
    st.caption("Carica referti, testi, screenshot o CSV; il riconoscimento crea una bozza "
               "e non modifica mai le statistiche dettagliate del Girone A. "
               "Non viene eseguito alcuno scraping di siti esterni.")
    group=st.selectbox("Girone",list(GROUPS),key="sc42_girone")
    complete=games_df[(games_df["Girone"]==group)
                      &games_df["Stato"].astype(str).str.casefold().eq("giocata")]
    options=["Tutte"]+sorted(int(i) for i in complete["Giornata"].unique())
    round_sel=st.selectbox("Giornata",options,key="sc42_round")
    if round_sel!="Tutte":
        complete=complete[complete["Giornata"]==round_sel]
    st.metric("Partite concluse nel filtro",len(complete))
    st.caption("CSV: ID_Partita;Squadra;Giocatore;PUN. Nei referti testuali "
               "indica l'ID gara e due sezioni CASA: e OSPITE:, "
               "seguite da righe come Rossi Mario 18.")
    files=st.file_uploader("Referti/CSV (selezione multipla)",
                           type=["csv","txt","pdf","png","jpg","jpeg","webp"],
                           accept_multiple_files=True,key="sc42_files")
    raw=st.text_area("Oppure incolla il testo di un referto",
                     placeholder="B05_1234\nCASA:\nRossi Mario 18\nOSPITE:\nVerdi Paolo 24",
                     key="sc42_raw",height=120)
    signature=hashlib.sha256(repr((
        group,round_sel,raw,
        [(f.name,hashlib.sha256(f.getvalue()).hexdigest()) for f in (files or [])]
    )).encode("utf-8")).hexdigest()
    if st.session_state.get("sc42_sig")!=signature:
        st.session_state["sc42_sig"]=signature
        st.session_state.pop("sc42_draft",None)
        st.session_state.pop("sc42_errors",None)
        st.session_state["sc42_rev"]=st.session_state.get("sc42_rev",0)+1
    if st.button("🔍 Estrai marcatori",key="sc42_extract",
                 disabled=not (files or raw.strip())):
        combined,errors=[],[]
        for f in files or []:
            try:
                kind,content=extract_file(f)
                found,issues=(
                    parse_csv(content,games_df,f.name) if kind=="csv"
                    else parse_report(content,games_df,f.name)
                )
                combined.extend(found)
                errors.extend(issues)
            except Exception as exc:
                errors.append(f"{f.name}: {exc}")
        if raw.strip():
            found,issues=parse_report(raw,games_df,"Testo incollato")
            combined.extend(found)
            errors.extend(issues)
        allowed=set(str(x) for x in complete["ID_Partita"])
        st.session_state["sc42_draft"]=[r for r in combined if r["ID_Partita"] in allowed]
        st.session_state["sc42_errors"]=errors
        st.session_state["sc42_rev"]+=1
    for err in st.session_state.get("sc42_errors",[]):
        st.warning(err)
    draft=st.session_state.get("sc42_draft")
    if draft is None:
        st.info("Carica i documenti e premi Estrai marcatori.")
        return
    if not draft:
        st.warning("Nessun marcatore riconosciuto. Non verranno salvati valori stimati.")
        return
    st.markdown("### Anteprima verificabile")
    edited=st.data_editor(pd.DataFrame(draft,columns=COLUMNS),
                          key=f'sc42_editor_{st.session_state["sc42_rev"]}',
                          num_rows="dynamic",hide_index=True,width="stretch",
                          column_config={
                              "ID_Partita": st.column_config.SelectboxColumn(
                                  "Gara",options=[str(x) for x in complete["ID_Partita"]]),
                              "Lato": st.column_config.SelectboxColumn(
                                  "Lato",options=["home","away"]),
                              "PUN": st.column_config.NumberColumn(
                                  "Punti",min_value=0,max_value=150,step=1),
                          })
    replace=st.checkbox("Autorizzo la sostituzione dei marcatori già registrati",
                        key="sc42_replace")
    accepted,errors,unchanged=validate(edited.to_dict("records"),games_df,load_store(),replace)
    st.markdown(f"**{len(accepted)} tabellini squadra pronti · "
                f"{len(unchanged)} già corretti · {len(errors)} anomalie**")
    for err in errors:
        st.error(err)
    if accepted:
        st.dataframe(pd.DataFrame([{
            "Partita":k[0],"Lato":k[1],"Giocatori":len(v["players"]),
            "Somma punti":sum(p["PUN"] for p in v["players"]),
            "Fonte":v["source"],
        } for k,v in accepted.items()]),hide_index=True,width="stretch")
    confirmed=st.checkbox("Confermo i punti e i nomi verificati",
                          key="sc42_confirm")
    if st.button("💾 Salva i marcatori",key="sc42_save",type="primary",
                 disabled=not confirmed or bool(errors) or not accepted):
        ok,msg=save_rows(edited.to_dict("records"),replace)
        if ok:
            st.success(msg)
            st.session_state.pop("sc42_draft",None)
        else:
            st.error(msg)


def test_scoring_only():
    games=pd.DataFrame([{
        "ID_Partita":"B05_2222","Girone":"Girone B","Giornata":5,
        "Casa":"ASD BASKET FASANO","Trasferta":"ASD MURGIA BASKET SANTERAMO",
        "Punti_Casa":60,"Punti_Trasferta":65,"Stato":"Giocata",
    }])
    payload=("ID_Partita;Squadra;Giocatore;PUN\n"
             "B05_2222;Casa;Rossi Mario;31\n"
             "B05_2222;Casa;Bianchi Luca;29\n"
             "B05_2222;Ospite;Verdi Paolo;65\n").encode()
    records,errors=parse_csv(payload,games)
    assert len(records)==3 and not errors
    valid,issues,_=validate(records,games,{})
    assert len(valid)==2 and not issues
    bad=[dict(x) for x in records]
    bad[0]["PUN"]=32
    valid2,issues,_=validate(bad,games,{})
    assert len(valid2)==1 and any("somma" in x for x in issues)
    text=("B05_2222\nCASA:\nRossi Mario 31\nBianchi Luca (29)\n"
          "OSPITE:\nVerdi Paolo: 65\n")
    result,errors=parse_report(text,games,"B05_2222.txt")
    assert len(result)==3 and not errors,(result,errors)
    by_names=(
        "ASD BASKET FASANO - ASD MURGIA BASKET SANTERAMO\n"
        "CASA:\nRossi Mario 31\nBianchi Luca 29\n"
        "OSPITE:\nVerdi Paolo 65\n"
    )
    without_id,issues=parse_report(by_names,games,"referto.txt")
    assert len(without_id)==3 and not issues,(without_id,issues)
    table={"B05_2222":{"home":valid[("B05_2222","home")]["players"],
                       "away":valid[("B05_2222","away")]["players"]}}
    score,covered=aggregate(table,games,"Girone B")
    assert len(score)==3 and len(covered)==2
    assert all("PPG" not in p and "MIN" not in p for p in score)
    assert validate(records,games,table)[0]=={}
    return True


if __name__=="__main__":
    assert test_scoring_only()
    print("B/C points-only v42: tests OK")

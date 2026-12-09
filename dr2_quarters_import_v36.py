"""Importazione controllata parziali da foglio CSV.
Le API SofaScore per la stagione 107071 possono rispondere 403 challenge.
Nessun dato viene inventato, nessun parziale esistente viene sovrascritto.
"""
from __future__ import annotations
from io import BytesIO
import pandas as pd
import streamlit as st

INPUT_COLS=[f"P{q}_{side}" for q in range(1,5) for side in ("Casa","Ospite")]
OT_COLS=["OT_Casa","OT_Ospite"]
ALL_COLS=INPUT_COLS+OT_COLS
BASE_COLS=["ID_Partita","Girone","Giornata","Casa","Ospite","Finale_Casa","Finale_Ospite"]

def _present(detail):
    h=detail.get("quarters_home",[0,0,0,0])
    a=detail.get("quarters_away",[0,0,0,0])
    try:
        return bool(sum(int(v) for v in h)+sum(int(v) for v in a))
    except (ValueError,TypeError):
        return False

def missing_games(games_df, detail_getter):
    played=games_df[(games_df["Girone"].isin(["Girone B","Girone C"]))
                  & games_df["Stato"].astype(str).str.strip().str.casefold().eq("giocata")]
    rows=[]
    for g in played.itertuples(index=False):
        if _present(detail_getter(str(g.ID_Partita))):
            continue
        row=dict(zip(BASE_COLS,[str(g.ID_Partita),str(g.Girone),int(g.Giornata),
                                str(g.Casa),str(g.Trasferta),int(g.Punti_Casa),
                                int(g.Punti_Trasferta)]))
        row.update({name:"" for name in ALL_COLS})
        rows.append(row)
    return pd.DataFrame(rows,columns=BASE_COLS+ALL_COLS)

def _parse_int(value):
    if pd.isna(value) or str(value).strip()=="":
        return None
    try:
        a=float(str(value).replace(",","."))
        if a<0 or int(a)!=a:
            return None
        return int(a)
    except (TypeError,ValueError):
        return None

def validate(data,live_games_df,detail_getter):
    """Match by fixture ID AND both official teams AND existing final score.
    No guesses for other groups, played states, or incomplete quarter totals.
    """
    required=set(BASE_COLS+INPUT_COLS)
    if not required.issubset(data.columns):
        return {},["Colonne mancanti: "+", ".join(sorted(required-set(data.columns)))]
    eligible=missing_games(live_games_df,detail_getter)
    mapping={str(r.ID_Partita):r for r in eligible.itertuples(index=False)}
    accepted,errors={},[]
    seen=set()
    for n,row in enumerate(data.to_dict("records"),2):
        gid=str(row.get("ID_Partita","")).strip()
        if not gid:continue
        if gid in seen:
            errors.append(f"Riga {n} ({gid}): ID ripetuto");continue
        seen.add(gid)
        official=mapping.get(gid)
        if official is None:
            errors.append(f"Riga {n} ({gid}): non è una gara B/C giocata con parziali mancanti")
            continue
        if any(str(row.get(k,"")).strip()!=str(getattr(official,k)) for k in ("Casa","Ospite","Girone")):
            errors.append(f"Riga {n} ({gid}): squadre o girone non corrispondenti");continue
        if any(_parse_int(row.get(k))!=int(getattr(official,k)) for k in ("Finale_Casa","Finale_Ospite")):
            errors.append(f"Riga {n} ({gid}): risultato diverso da quello già registrato");continue
        values=[_parse_int(row.get(k)) for k in INPUT_COLS]
        if all(v is None for v in values):continue  # CSV template not filled
        if any(v is None for v in values):
            errors.append(f"Riga {n} ({gid}): parziali incompleti o non interi");continue
        ots=[_parse_int(row.get(k)) for k in OT_COLS]
        ots=[0 if x is None else x for x in ots]
        ph=sum(values[0::2])+ots[0]
        pa=sum(values[1::2])+ots[1]
        if ph!=int(official.Finale_Casa) or pa!=int(official.Finale_Ospite):
            errors.append(f"Riga {n} ({gid}): somma quarti+supplementari {ph}-{pa} "
                          f"diversa dal risultato finale {official.Finale_Casa}-{official.Finale_Ospite}")
            continue
        accepted[gid]={
            "quarters_home":values[0::2],"quarters_away":values[1::2],
            "ot_home":ots[0],"ot_away":ots[1],
        }
    return accepted,errors

def render_quarter_import(games_df,detail_getter,save_many):
    st.title("📋 Importazione parziali Gironi B e C")
    st.caption("Importazione CSV con confronto sul risultato già registrato. "
               "Non modifica i giocatori, gli allenatori e i parziali già presenti.")
    st.warning("Sofascore non permette al momento la lettura automatica dei quarti da qui "
               "(HTTP 403). Compila il modello con i dati che hai inserito su Sofascore, "
               "quindi ricaricalo per una verifica di massa.")
    template=missing_games(games_df,detail_getter)
    st.metric("Partite B/C giocate prive di parziali",len(template))
    if template.empty:
        st.success("Tutte le gare B/C registrate come giocate hanno i parziali.")
        return
    st.dataframe(template[BASE_COLS],hide_index=True,use_container_width=True)
    st.download_button("⬇️ Scarica CSV delle gare mancanti",
                       data=("\ufeff"+template.to_csv(index=False,sep=";")).encode("utf-8-sig"),
                       file_name="DR2_BC_parziali_mancanti.csv",mime="text/csv")
    upload=st.file_uploader("Carica CSV compilato",type=["csv"],key="q36_file")
    if upload is None:
        return
    try:
        frame=pd.read_csv(BytesIO(upload.getvalue()),sep=";",dtype=str,keep_default_na=False,
                          encoding="utf-8-sig")
    except Exception as exc:
        st.error(f"Il CSV non può essere letto: {exc}")
        return
    accepted,errors=validate(frame,games_df,detail_getter)
    st.markdown(f"**{len(accepted)} partite pronte per l'inserimento · {len(errors)} segnalazioni**")
    if errors:
        with st.expander("Righe da correggere",expanded=True):
            for err in errors:st.error(err)
    if accepted:
        preview=pd.DataFrame([
            {"ID":mid,"Quarti casa":data["quarters_home"],
             "Quarti ospite":data["quarters_away"],
             "OT":f'{data["ot_home"]}-{data["ot_away"]}'}
            for mid,data in accepted.items()])
        st.dataframe(preview,hide_index=True,use_container_width=True)
        st.info("L'operazione salva in GitHub **solo i parziali verificati** e preserva "
                "ogni altra statistica delle partite.")
        if st.button("💾 Salva tutti i parziali verificati",type="primary",
                     use_container_width=True,key="q36_save"):
            good,msg=save_many(accepted)
            if good:st.success(msg)
            else:st.error(msg)

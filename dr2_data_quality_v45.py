"""DR2 Puglia v45 — Data Quality Center and restore-from-history controls.

Staff-only UI. Backups download without secrets. GitHub history is read only
until a user explicitly previews and confirms a single-file historical restore.
Other documents remain untouched. Existing 'default' fixture details are kept
separate from repository overrides.
"""
from __future__ import annotations

import base64
import hashlib
import html
import io
import json
import re
import zipfile
from collections import Counter
from datetime import datetime,timezone
from urllib.parse import quote
from urllib.request import Request,urlopen

import pandas as pd
import streamlit as st

FILES = (
    "modifiche_partita.json",
    "dettagli_partite.json",
    "ordine_classifiche.json",
    "marcatori_bc.json",
)

CSS = """
<style>
.dq45-hero{margin:12px 0 16px;padding:24px;
background:linear-gradient(120deg,#112e43,#0c192c);
border:1px solid #335c75;border-radius:20px;color:#eaf8ff}
.dq45-title{font-size:clamp(23px,3vw,34px);font-weight:900;margin:4px 0}
.dq45-sub{font-size:12px;color:#b1ccdf;line-height:1.55}
@media(max-width:720px){.dq45-hero{padding:14px}}
</style>
"""


def scan(games_df, details, scorers):
    """Pure check: source data is not mutated. Missing optional stats ≠ error."""
    alerts=[]
    def add(sev,category,mid,msg):
        alerts.append({
            "Severità":sev,"Categoria":category,"ID partita":str(mid),
            "Dettaglio":msg,
        })
    rows=games_df.to_dict("records")
    ids=[str(g.get("ID_Partita","")) for g in rows]
    valid=set(ids)
    duplicates=[mid for mid,n in Counter(ids).items() if n>1]
    for mid in duplicates:
        add("Errore","Calendario",mid,"ID partita duplicato nel calendario.")
    for g in rows:
        mid=str(g["ID_Partita"])
        played=str(g.get("Stato","")).strip().casefold()=="giocata"
        try:
            home=int(g.get("Punti_Casa",0))
            away=int(g.get("Punti_Trasferta",0))
        except (ValueError,TypeError):
            add("Errore","Risultato",mid,"Punti non numerici.")
            continue
        if played and (home<=0 or away<=0 or home==away or home>250 or away>250):
            add("Errore","Risultato",mid,f"Risultato concluso non plausibile: {home}-{away}.")
        if not played and (home>0 or away>0):
            add("Avviso","Stato",mid,"Punteggi presenti ma incontro non marcato come giocato.")
        if not played:
            continue
        detail=details.get(mid,{})
        qhome=detail.get("quarters_home",[]) if isinstance(detail,dict) else []
        qaway=detail.get("quarters_away",[]) if isinstance(detail,dict) else []
        if not isinstance(qhome,list) or not isinstance(qaway,list):
            add("Errore","Parziali",mid,"Elenco quarti non valido.")
            continue
        try:
            vals_h=[int(v) for v in qhome]
            vals_a=[int(v) for v in qaway]
            oh=int(detail.get("ot_home",0) or 0)
            oa=int(detail.get("ot_away",0) or 0)
        except (ValueError,TypeError):
            add("Errore","Parziali",mid,"Valore di un quarto non numerico.")
            continue
        if not any(vals_h+vals_a+[oh,oa]):
            add("Avviso","Parziali",mid,"Quarti non ancora registrati.")
        elif len(vals_h)!=4 or len(vals_a)!=4 or sum(vals_h)+oh!=home or sum(vals_a)+oa!=away:
            add("Errore","Parziali",mid,
                f"Somme quarti {sum(vals_h)+oh}-{sum(vals_a)+oa} ≠ finale {home}-{away}.")
        for side,expected in (("home",home),("away",away)):
            scoring=scorers.get(mid,{})
            roster=scoring.get(side,[]) if isinstance(scoring,dict) else []
            if not roster:
                continue
            try:
                points=sum(int(p["PUN"]) for p in roster)
            except (TypeError,ValueError,KeyError):
                add("Errore","Marcatori B/C",mid,f"Dati giocatori {side} non leggibili.")
                continue
            if points!=expected:
                add("Errore","Marcatori B/C",mid,
                    f"Totale registrato {side}: {points} punti contro {expected} ufficiali.")
    for mid in details:
        if mid not in valid:
            add("Avviso","Dati orfani",mid,"Dettagli non associati a una gara del calendario.")
    for mid in scorers:
        if mid not in valid:
            add("Avviso","Dati orfani",mid,"Marcatori non associati a una gara del calendario.")
    order={"Errore":0,"Avviso":1,"Info":2}
    return sorted(alerts,key=lambda x:(order[x["Severità"]],x["Categoria"],x["ID partita"]))


def _build_backup(data, repository_name):
    payload={
        "format":"DR2-Puglia-backup-v1",
        "created_utc":datetime.now(timezone.utc).isoformat(),
        "repository":repository_name,
        "files":list(FILES),
    }
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json",json.dumps(payload,ensure_ascii=False,indent=2))
        for filename in FILES:
            z.writestr(filename,json.dumps(data.get(filename,{}) or {},
                                         ensure_ascii=False,indent=2))
    return out.getvalue()


def _get_api(cfg,url):
    headers={
        "Authorization":f'Bearer {cfg["token"]}',
        "Accept":"application/vnd.github+json",
        "X-GitHub-Api-Version":"2022-11-28",
        "User-Agent":"dr2-puglia-quality-center",
    }
    with urlopen(Request(url,headers=headers),timeout=12) as result:
        return json.loads(result.read().decode("utf-8"))


def _file_url(cfg,path):
    if path not in FILES:
        raise ValueError("File non autorizzato per il ripristino.")
    return (
        "https://api.github.com/repos/"
        + quote(cfg["owner"],safe="")+"/"+quote(cfg["repo"],safe="")
        + "/contents/"+quote(path,safe="/")
    )


def recent_commits(cfg,path,limit=12):
    if not cfg.get("token"):
        return []
    if path not in FILES:
        raise ValueError("File non autorizzato.")
    url=(
        "https://api.github.com/repos/"
        +quote(cfg["owner"],safe="")+"/"+quote(cfg["repo"],safe="")
        +"/commits?path="+quote(path,safe="")
        +"&sha="+quote(cfg["branch"],safe="")+"&per_page="+str(min(limit,25))
    )
    data=_get_api(cfg,url)
    return [{
        "sha":x["sha"],
        "message":x["commit"]["message"].splitlines()[0][:130],
        "date":x["commit"]["committer"]["date"],
    } for x in data if x.get("sha")]


def historical_file(cfg,path,sha):
    """Return exact GitHub contents at a commit, and reject non-JSON objects."""
    if path not in FILES or not re.fullmatch(r"[a-fA-F0-9]{40}",sha):
        raise ValueError("Percorso o commit non valido.")
    meta=_get_api(cfg,_file_url(cfg,path)+"?ref="+quote(sha,safe=""))
    decoded=base64.b64decode(meta["content"])
    data=json.loads(decoded.decode("utf-8"))
    if not isinstance(data,dict):
        raise ValueError("Il file storico non contiene un oggetto JSON.")
    return data


def diff_counts(current, historical):
    a,b=set(current),set(historical)
    return {
        "Nuove chiavi dopo il ripristino":len(b-a),
        "Chiavi che verrebbero eliminate":len(a-b),
        "Chiavi con valori diversi":sum(current[key]!=historical[key] for key in a&b),
    }


def render_quality(games_df,details,scorers,cfg,read_json,write_json,on_restored,restore_secret=''):
    """Caller must enforce staff authentication. No auto-write anywhere."""
    st.markdown(CSS,unsafe_allow_html=True)
    st.markdown(
        '<div class="dq45-hero"><div style="font-size:10px;color:#eccd74;font-weight:900;">'
        'STAFF · DR2 PUGLIA · v45</div>'
        '<div class="dq45-title">🛡️ Data Quality Center</div>'
        '<div class="dq45-sub">Controllo integrità, esportazione backup e cronologia '
        'GitHub per ripristinare un singolo archivio in sicurezza.</div></div>',
        unsafe_allow_html=True
    )
    issues=scan(games_df,details,scorers)
    errors=sum(x["Severità"]=="Errore" for x in issues)
    warnings=len(issues)-errors
    a,b,c=st.columns(3)
    a.metric("Errori",errors)
    b.metric("Avvisi",warnings)
    c.metric("Partite controllate",len(games_df))
    if issues:
        st.dataframe(pd.DataFrame(issues),hide_index=True,width="stretch")
        st.download_button(
            "📄 Esporta report anomalie CSV",
            data=pd.DataFrame(issues).to_csv(index=False,sep=";").encode("utf-8-sig"),
            file_name="DR2_DataQuality_report.csv",
            mime="text/csv",key="dq45_export_csv"
        )
    else:
        st.success("Nessuna anomalia rilevata nei controlli implementati.")
    st.caption(
        "L'assenza dei quarti è un avviso, non un risultato inventato. "
        "Il controllo non garantisce la correttezza dei dati alla fonte."
    )
    st.divider()
    st.markdown("### 💾 Backup degli archivi")
    snapshots={}
    origins={}
    if not cfg.get("token"):
        st.warning("GitHub non collegato: il backup completo non può essere "
                   "creato da archivi che non sono stati riletti dal repository.")
    else:
        for path in FILES:
            try:
                data,_=read_json(cfg,path)
                if not isinstance(data,dict):
                    raise ValueError("Archivio non leggibile")
                snapshots[path]=data
                origins[path]="GitHub"
            except Exception as exc:
                origins[path]=f"NON DISPONIBILE: {exc}"
    if len(snapshots)==len(FILES):
        archive=_build_backup(snapshots,f'{cfg["owner"]}/{cfg["repo"]}')
        st.download_button(
            "⬇️ Scarica backup completo ZIP",
            data=archive,file_name="DR2_Puglia_archivi_backup.zip",
            mime="application/zip",key="dq45_backup",
        )
        st.caption("ZIP con i quattro JSON correnti e un manifest; non contiene token.")
    else:
        st.warning("Backup completo non disponibile: alcuni archivi GitHub non sono leggibili. "
                   "Non verrà esportata una copia parziale presentata come completa.")
        with st.expander("Dettagli disponibilità archivi"):
            for name,status in origins.items():
                st.caption(f"{name}: {status}")
    st.divider()
    st.markdown("### 🕒 Cronologia e ripristino sicuro")
    st.caption(
        "Ripristina soltanto UN JSON alla volta, prelevando una versione storica "
        "di GitHub. Gli altri archivi non vengono toccati. "
        "Scarica prima un backup corrente se disponibile."
    )
    if not cfg.get("token"):
        st.warning("Per leggere cronologia e ripristinare servono i GitHub Secrets del sito.")
        return
    selected=st.selectbox("Archivio da analizzare",FILES,key="dq45_path")
    if st.button("🔍 Carica cronologia modifiche",key="dq45_history"):
        try:
            history=recent_commits(cfg,selected)
            st.session_state["dq45_history_data"]=(selected,history)
        except Exception as exc:
            st.error(f"Impossibile leggere la cronologia: {exc}")
    stored=st.session_state.get("dq45_history_data")
    if not stored or stored[0]!=selected or not stored[1]:
        st.info("Seleziona un archivio e carica la sua cronologia.")
        return
    options={
        f'{x["date"][:10]} · {x["sha"][:10]} · {x["message"]}':x["sha"]
        for x in stored[1]
    }
    choice=st.selectbox("Versione GitHub",list(options),key="dq45_commit")
    sha=options[choice]
    if st.button("👁️ Confronta con versione attuale",key="dq45_preview"):
        try:
            history_data=historical_file(cfg,selected,sha)
            current,_=read_json(cfg,selected)
            present_sha=hashlib.sha256(
                json.dumps(current,sort_keys=True,ensure_ascii=False).encode()
            ).hexdigest()
            st.session_state["dq45_restore_preview"]={
                "path":selected,"sha":sha,"data":history_data,
                "current_checksum":present_sha,"counts":diff_counts(current,history_data),
            }
        except Exception as exc:
            st.error(f"Confronto non riuscito: {exc}")
    preview=st.session_state.get("dq45_restore_preview")
    if not preview or preview["path"]!=selected or preview["sha"]!=sha:
        return
    st.dataframe(pd.DataFrame([preview["counts"]]),hide_index=True,width="stretch")
    if not any(preview["counts"].values()):
        st.info("Questa versione è già uguale ai dati attuali.")
        return
    if not restore_secret:
        st.warning(
            "Ripristino disabilitato finché non viene configurato "
            "DR2_RESTORE_KEY nei Secrets del sito. "
            "Cronologia, confronto e backup restano disponibili."
        )
        return
    verify_secret=st.text_input(
        "Chiave supplementare per ripristino (DR2_RESTORE_KEY)",
        type="password",key="dq45_restore_key"
    )
    keyword=st.text_input(
        "Per autorizzare il ripristino, digita RIPRISTINA",
        placeholder="RIPRISTINA",key="dq45_phrase"
    )
    accept=st.checkbox(
        "Ho letto il confronto e ho scaricato un backup se disponibile. "
        "Accetto di sostituire solo l'archivio selezionato.",
        key="dq45_ack"
    )
    if st.button("↩️ Ripristina questa versione",type="primary",
                 key="dq45_restore",disabled=not (
                     keyword=="RIPRISTINA" and accept and
                     bool(verify_secret) and verify_secret==restore_secret
                 )):
        try:
            latest,_=read_json(cfg,selected)
            checksum=hashlib.sha256(
                json.dumps(latest,sort_keys=True,ensure_ascii=False).encode()
            ).hexdigest()
            if checksum!=preview["current_checksum"]:
                st.error("L'archivio è cambiato dopo l'anteprima. "
                         "Ricarica il confronto prima di ripristinare.")
                return
            ok,message=write_json(
                cfg,selected,preview["data"],
                f"Ripristino controllato Data Quality: {selected} @ {sha[:12]}"
            )
            if ok:
                on_restored(selected)
                st.session_state.pop("dq45_restore_preview",None)
                st.session_state.pop("dq45_history_data",None)
                st.success(f"Archivio ripristinato: {selected}")
                st.rerun()
            else:
                st.error(message)
        except Exception as exc:
            st.error(f"Ripristino annullato: {exc}")


def test_data_quality():
    games=pd.DataFrame([
        {"ID_Partita":"1","Stato":"Giocata","Casa":"A","Trasferta":"B",
         "Punti_Casa":80,"Punti_Trasferta":70},
        {"ID_Partita":"2","Stato":"Da giocare","Casa":"A","Trasferta":"C",
         "Punti_Casa":0,"Punti_Trasferta":0},
    ])
    det={"1":{"quarters_home":[20,20,20,20],
              "quarters_away":[20,20,15,15],"ot_home":0,"ot_away":0}}
    assert not scan(games,det,{})
    bad={"1":{"quarters_home":[20,20,20,19],
              "quarters_away":[20,20,15,15]}}
    assert any(p["Categoria"]=="Parziali" for p in scan(games,bad,{}))
    missing=scan(games,{},{"1":{"home":[{"Giocatore":"X","PUN":30}]}})
    assert any(p["Categoria"]=="Marcatori B/C" for p in missing)
    assert any(p["Categoria"]=="Parziali" for p in missing)
    blob=_build_backup({p:{} for p in FILES},"sample/repo")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        assert set(z.namelist())==set(FILES)|{"manifest.json"}
    assert diff_counts({"a":1},{"a":2,"b":3})=={
        "Nuove chiavi dopo il ripristino":1,
        "Chiavi che verrebbero eliminate":0,
        "Chiavi con valori diversi":1,
    }
    return True


if __name__=="__main__":
    assert test_data_quality()
    print("Data Quality Center v45 test OK")

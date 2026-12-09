"""DR2 Puglia — Import Data screenshot: risultati e parziali Sofascore (v41.1).

OCR Tesseract LOCALE. Crea solo bozze da verificare: NON accede a Sofascore,
non salva automaticamente, non tocca i tabellini individuali.
"""
from __future__ import annotations

from difflib import SequenceMatcher
from io import BytesIO
from statistics import median
import hashlib
import html
import re
import unicodedata

import pandas as pd
import streamlit as st

PERIODS = [f"Q{q}_{side}" for q in range(1, 5) for side in ("C", "T")]
SCORES = ["Punti_Casa", "Punti_Trasferta"]
EXTRA = ["OT_C", "OT_T"]
COLS = ["Importa", "ID_Partita", *SCORES, *PERIODS, *EXTRA, "Fonte", "Nota"]
GENERIC = {"ASD", "POL", "DIL", "SSD", "ARL", "BASKET", "PALLACANESTRO",
           "ASSOCIAZIONE", "SPORTIVA", "SPORT", "CLUB", "SRL", "SCUOLA"}

# Nomi abbreviati abituali: mai usare soltanto "BRINDISI" o "CORATO"
# quando nel girone sono presenti più squadre con la stessa città.
ALIASES = {
    "ASD MAGIC BARI": ["MAGIC BARI"],
    "ASD POL. BASKET BITRITTO": ["BASKET BITRITTO", "BITRITTO"],
    "ASD VI.G.OR BASKET SAN SEVERO": ["VIGOR SAN SEVERO", "VI G OR SAN SEVERO"],
    "ASD VIRTUS FOGGIA": ["VIRTUS FOGGIA"],
    "ECOFAN CERIGNOLA MEDITERRANEA 92": ["MEDITERRANEA CERIGNOLA", "MEDITERRANEA 92", "ECOFAN CERIGNOLA"],
    "FORTITUDO BASKET APRICENA": ["FORTITUDO APRICENA"],
    "GINNASTICA ANGIULLI BARI": ["ANGIULLI BARI"],
    "PALLACANESTRO OLIMPIA CORATO": ["OLIMPIA CORATO"],
    "POL. DIL. NUOVA MATTEOTTI CORATO": ["NUOVA MATTEOTTI CORATO"],
    "POLISPORTIVA ORSA CAPURSO SSD ARL": ["ORSA CAPURSO"],
    "AGS DIL. TORITTO": ["AGSD TORITTO", "AGS TORITTO", "TORITTO"],
    "ASD ATLETICA BASKET PUTIGNANO": ["ATLETICA PUTIGNANO"],
    "ASD BASKET FASANO": ["BASKET FASANO", "FASANO"],
    "ASD CLUB GIGANTI CISTERNINO": ["GIGANTI CISTERNINO"],
    "ASD DREAM BASKET ALTAMURA": ["DREAM BASKET ALTAMURA"],
    "ASD MESSAPICA BASKET CEGLIE": ["MESSAPICA CEGLIE"],
    "ASD MURGIA BASKET SANTERAMO": ["MURGIA SANTERAMO"],
    "ASD SCUOLA BASKET MARTINESE": ["SCUOLA BASKET MARTINESE", "MARTINESE", "SBM MARTINA"],
    "DOMITI LA PINTA BASKET PULSANO": ["DOMITI LA PINTA PULSANO", "LA PINTA PULSANO"],
    "MASSERIA SEMERARO NEW SPORTING MOTTOLA": ["NEW SPORTING MOTTOLA", "SPORTING MOTTOLA"],
    "POL. OLYMPIA CLUB RUTIGLIANO": ["OLYMPIA RUTIGLIANO"],
    "SUPPORT_O TARANTO": ["SUPPORT O TARANTO", "SUPPORTO TARANTO"],
    "A.POL.DIL.AURORA BRINDISI": ["AURORA BRINDISI"],
    "ALL STAR BASKET FRANCAVILLA": ["ALL STAR FRANCAVILLA"],
    "ASD ASSI BASKET BRINDISI": ["ASSI BRINDISI"],
    "ASD BASKET TRICASE": ["BASKET TRICASE", "TRICASE"],
    "ASD BELLFIKA MESAGNE": ["BELLFIKA MESAGNE"],
    "ASD MAGIC GALATINA": ["MAGIC GALATINA"],
    "ASD NEW BASKET CARMIANO": ["NEW BASKET CARMIANO"],
    "ASD POLISPORTIVA MANDURIA": ["BASKET MANDURIA", "MANDURIA"],
    "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI": ["VIRTUS BRINDISI"],
    "DIERRE ARREDAMENTI CALIMERA BASKET": ["CALIMERA BASKET", "CALIMERA ZERO21"],
    "SENSI PALLACANESTRO LUPA LECCE": ["LUPA LECCE"],
}


def norm(value):
    ascii_value = unicodedata.normalize("NFKD", str(value))
    ascii_value = "".join(c for c in ascii_value if not unicodedata.combining(c))
    return " ".join(re.findall(r"[A-Z]+", ascii_value.upper()))


def aliases(team):
    options = [team] + ALIASES.get(team, [])
    clean = [norm(x) for x in options]
    short = " ".join(x for x in norm(team).split() if x not in GENERIC)
    if len(short.split()) >= 2:
        clean.append(short)
    return list(dict.fromkeys(x for x in clean if x))


def similarity(line, alias):
    words = norm(line).split()
    target = alias.split()
    if not target:
        return 0.0
    if " ".join(target) in " ".join(words):
        return 1.0
    if len(target) == 1:  # no fuzzy one-word guesses
        return 0.0
    best = 0.0
    for size in (len(target)-1, len(target), len(target)+1):
        if size < 1:
            continue
        for start in range(max(0, len(words)-size+1)):
            block = " ".join(words[start:start+size])
            best = max(best, SequenceMatcher(None, alias, block).ratio())
    return best


def identify_team(text, teams):
    values = sorted(((max(similarity(text, alias) for alias in aliases(t)), t)
                     for t in teams), reverse=True)
    if not values:
        return None, 0.0
    best, team = values[0]
    second = values[1][0] if len(values) > 1 else 0.0
    # never silently match a team when the OCR could indicate another club
    if best >= .85 and best - second >= .09:
        return team, best
    return None, best


def lines_from_tokens(tokens):
    """Merge Tesseract words by their Y coordinate (PSM 11 may split blocks)."""
    if not tokens:
        return []
    height = median(max(1, float(t.get("height", 18))) for t in tokens)
    tolerance = max(5.0, min(18.0, height * .44))
    result = []
    for t in sorted(tokens, key=lambda x: (x["y"], x["x"])):
        if result and abs(result[-1]["y"] - t["y"]) <= tolerance:
            line = result[-1]
            line["words"].append(t)
            count = len(line["words"])
            line["y"] = (line["y"]*(count-1)+t["y"])/count
        else:
            result.append({"y": float(t["y"]), "words": [t]})
    for line in result:
        line["words"].sort(key=lambda t: t["x"])
        line["text"] = " ".join(str(t["text"]) for t in line["words"])
    return result


def line_scores(line, width):
    """Extract numbers in the score area, never convert ambiguous text to 0."""
    out = []
    for t in line["words"]:
        raw = str(t["text"]).strip().strip(".,;:|")
        if t["x"] <= width * .46 or not re.fullmatch(r"\d{1,3}", raw):
            continue
        value = int(raw)
        if value <= 250:
            out.append((float(t["x"]), value))
    values = [number for _, number in sorted(out)]
    # For five values: four periods + final; for six: five periods + final.
    # Require exact sum; otherwise do not invent the period breakdown.
    for count in (6, 5):
        if len(values) < count:
            continue
        for start in range(len(values)-count, -1, -1):
            segment = values[start:start+count]
            if sum(segment[:-1]) == segment[-1]:
                return {"final": segment[-1], "quarters": segment[:4],
                        "ot": segment[4] if count == 6 else 0}
            if segment[0] == sum(segment[1:]):
                return {"final": segment[0], "quarters": segment[1:5],
                        "ot": segment[5] if count == 6 else 0}
    if len(values) == 1:
        return {"final": values[0], "quarters": None, "ot": None}
    # If columns are present but totals cannot be checked, do not guess.
    return {"final": None, "quarters": None, "ot": None}


def match_tokens(tokens, width, height, fixtures, source):
    """Spatial OCR v41.2: handles vertical score rows and horizontal detail layout."""
    from dr2_results_ocr_v412 import match_tokens_v412
    return match_tokens_v412(
        tokens, width, height, fixtures, source, ALIASES, GENERIC
    )


def _is_int(v):
    if v is None or pd.isna(v) or str(v).strip() == "":
        return None
    try:
        n = float(v)
        if not n.is_integer() or n < 0 or n > 250:
            return None
        return int(n)
    except (ValueError, TypeError):
        return None


def _existing_quarters(detail):
    qh = detail.get("quarters_home", [0]*4)
    qa = detail.get("quarters_away", [0]*4)
    try:
        home, away = [int(x) for x in qh], [int(x) for x in qa]
        if len(home) == len(away) == 4 and sum(home)+sum(away) > 0:
            return (home, away, int(detail.get("ot_home", 0)),
                    int(detail.get("ot_away", 0)))
    except (TypeError, ValueError):
        pass
    return None


def verify_rows(frame, games_df, detail_getter, allow_changes=False):
    """Strict validation BEFORE the user may request a persistent write."""
    fixtures = {str(g.ID_Partita): g for g in games_df.itertuples(index=False)}
    accepted, problems, unchanged = [], [], []
    seen, duplicated = set(), set()
    for idx, row in enumerate(frame.to_dict("records"), 1):
        if not bool(row.get("Importa", False)):
            continue
        mid = str(row.get("ID_Partita", "") or "").strip()
        if not mid or mid not in fixtures:
            problems.append(f"Riga {idx}: scegli una partita valida.")
            continue
        if mid in seen:
            duplicated.add(mid)
            problems.append(f"{mid}: duplicato nel caricamento, correggi le righe.")
            continue
        seen.add(mid)
        game = fixtures[mid]
        home, away = (_is_int(row.get(k)) for k in SCORES)
        if home is None or away is None or home == away or home > 250 or away > 250:
            problems.append(f"{mid}: risultato assente/non valido o pareggio.")
            continue
        values = [_is_int(row.get(k)) for k in PERIODS]
        present = [v is not None for v in values]
        if any(present) and not all(present):
            problems.append(f"{mid}: quarti incompleti; correggi tutti e otto i valori.")
            continue
        ot = [_is_int(row.get(k)) for k in EXTRA]
        if any(v is not None and v != 0 for v in ot) and not all(present):
            problems.append(f"{mid}: supplementari senza quattro quarti completi.")
            continue
        quarters = None
        if all(present):
            if any(v is None for v in ot):
                ot = [0 if v is None else v for v in ot]
            qh, qa = values[0::2], values[1::2]
            if sum(qh)+ot[0] != home or sum(qa)+ot[1] != away:
                problems.append(
                    f"{mid}: somma quarti+OT {sum(qh)+ot[0]}-{sum(qa)+ot[1]} "
                    f"diversa dal finale {home}-{away}.")
                continue
            quarters = {"quarters_home": qh, "quarters_away": qa,
                        "ot_home": ot[0], "ot_away": ot[1]}
        old_result = (str(game.Stato).strip().lower() == "giocata"
                      and (int(game.Punti_Casa), int(game.Punti_Trasferta)) != (home, away))
        old_quarters = _existing_quarters(detail_getter(mid))
        if old_quarters and not quarters:
            if (sum(old_quarters[0])+old_quarters[2] != home
                    or sum(old_quarters[1])+old_quarters[3] != away):
                problems.append(
                    f"{mid}: il nuovo finale contraddice i quarti già registrati; "
                    "carica anche i nuovi parziali.")
                continue
        qconflict = bool(quarters and old_quarters and old_quarters != (
            quarters["quarters_home"], quarters["quarters_away"],
            quarters["ot_home"], quarters["ot_away"]))
        if (old_result or qconflict) and not allow_changes:
            reasons = []
            if old_result:
                reasons.append("risultato già registrato diverso")
            if qconflict:
                reasons.append("parziali già registrati diversi")
            problems.append(f"{mid}: {', '.join(reasons)}; serve autorizzazione esplicita.")
            continue
        same_result = (str(game.Stato).strip().lower() == "giocata"
                       and (int(game.Punti_Casa), int(game.Punti_Trasferta)) == (home, away))
        same_quarters = (not quarters or (
            old_quarters == (quarters["quarters_home"], quarters["quarters_away"],
                             quarters["ot_home"], quarters["ot_away"])))
        if same_result and same_quarters:
            unchanged.append(mid)
            continue
        accepted.append({"id": mid, "home": home, "away": away,
                         "quarters": quarters, "replace_allowed": allow_changes})
    # Never commit the first row if the same match also appears later.
    accepted = [a for a in accepted if a["id"] not in duplicated]
    unchanged = [mid for mid in unchanged if mid not in duplicated]
    return accepted, problems, unchanged


def _ocr_image(blob, enhanced=False):
    """Two distinct OCR views: normal sparse text; enhanced single block fallback."""
    from dr2_import_center import _image, _ocr
    from PIL import ImageEnhance, ImageOps, ImageFilter
    image = _image(blob)
    w, h = image.size
    if w*h > 22000000:
        raise ValueError("Immagine troppo grande (massimo 22 megapixel).")
    # Upscale small phone screenshots to read small quarter digits.
    if w < 1100:
        scale = min(2.5, 1450 / max(w, 1))
        image = image.resize((round(w*scale), round(h*scale)))
    if enhanced:
        image = ImageOps.autocontrast(ImageOps.grayscale(image)).convert("RGB")
        image = ImageEnhance.Contrast(image).enhance(1.5)
        image = image.filter(ImageFilter.UnsharpMask(radius=1, percent=120))
    tokens = _ocr(image, psm=6 if enhanced else 11)
    return tokens, image.width, image.height


def _merge_proposals(proposals):
    """Repeated screenshot crops are merged; contradictory OCR remains blocked."""
    by_id, warnings = {}, []
    for row in proposals:
        mid = row["ID_Partita"]
        if mid not in by_id:
            by_id[mid] = row
            continue
        previous = by_id[mid]
        contradiction = any(
            previous.get(k) is not None and row.get(k) is not None
            and previous[k] != row[k] for k in SCORES+PERIODS+EXTRA
        )
        if contradiction:
            previous["Importa"] = False
            previous["Nota"] = "OCR discordante fra screenshot: correggi manualmente"
            warnings.append(f"{mid}: letture diverse fra immagini; nessun valore sovrascritto.")
        else:
            for k in SCORES+PERIODS+EXTRA:
                if previous.get(k) is None:
                    previous[k] = row.get(k)
            previous["Fonte"] = f'{previous["Fonte"]}, {row["Fonte"]}'
            if "discordante" not in previous["Nota"]:
                previous["Importa"] = (previous["Punti_Casa"] is not None
                                       and previous["Punti_Trasferta"] is not None)
    return list(by_id.values()), warnings


def render_results_screenshot_import(games_df, detail_getter, save_many):
    """Area Staff: upload -> OCR -> edit -> validation -> explicit save."""
    st.markdown("## 📸 Import Data — Risultati e parziali")
    st.caption(
        "Carica gli screenshot delle partite su Sofascore. L'OCR viene eseguito "
        "localmente: non è necessaria alcuna API Sofascore. Le letture sono "
        "sempre bozze da verificare prima della pubblicazione su GitHub."
    )
    left, right = st.columns(2)
    with left:
        group = st.selectbox("Girone", ["Tutti i gironi", "Girone A",
                                        "Girone B", "Girone C"], key="ri411_group")
    with right:
        all_days = sorted(int(x) for x in games_df["Giornata"].dropna().unique())
        day = st.selectbox("Giornata", ["Tutte le giornate"] + all_days,
                           key="ri411_day")
    candidates = games_df
    if group != "Tutti i gironi":
        candidates = candidates[candidates["Girone"] == group]
    if day != "Tutte le giornate":
        candidates = candidates[candidates["Giornata"] == day]
    candidates = candidates.sort_values(["Girone", "Giornata", "ID_Partita"])
    fixtures = candidates.to_dict("records")
    lookups = {str(f["ID_Partita"]): f for f in fixtures}
    st.caption(
        f"{len(fixtures)} incontri disponibili per l'abbinamento automatico. "
        "Selezionare girone e giornata aumenta la precisione."
    )
    uploaded = st.file_uploader(
        "Carica gli screenshot della giornata (PNG, JPG, WEBP)",
        type=["png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True, key="ri411_upload",
    )
    if uploaded and len(uploaded) > 18:
        st.error("Massimo 18 screenshot per importazione.")
        return
    signature = hashlib.sha256(
        repr((group, day, [
            (f.name, hashlib.sha256(f.getvalue()).hexdigest())
            for f in (uploaded or [])
        ])).encode("utf-8")
    ).hexdigest()
    if st.session_state.get("ri411_signature") != signature:
        st.session_state.pop("ri411_draft", None)
        st.session_state.pop("ri411_logs", None)
        st.session_state.pop("ri411_warnings", None)
        st.session_state["ri411_signature"] = signature
        st.session_state["ri411_revision"] = st.session_state.get("ri411_revision", 0)+1

    if st.button("🔎 Analizza screenshot", type="primary",
                 disabled=not uploaded or not fixtures, key="ri411_analyze"):
        drafts, logs = [], []
        for f in uploaded:
            if len(f.getvalue()) > 12*1024*1024:
                logs.append((f.name, "File oltre 12 MB.", []))
                continue
            try:
                tokens, width, height = _ocr_image(f.getvalue())
                proposals, lines = match_tokens(tokens, width, height, fixtures, f.name)
                attempts = [("OCR principale", proposals, lines)]
                # Retry preprocessed image only when the primary OCR did not
                # recover a usable score, keeping the safe cross-pass merge.
                if not proposals or not any(p.get("Importa") for p in proposals):
                    more_tokens, mw, mh = _ocr_image(f.getvalue(), enhanced=True)
                    retry, retry_lines = match_tokens(
                        more_tokens, mw, mh, fixtures, f.name
                    )
                    attempts.append(("OCR migliorato", retry, retry_lines))
                per_image, contradictions = _merge_proposals(
                    [p for _,rows,_ in attempts for p in rows]
                )
                drafts.extend(per_image)
                for warning in contradictions:
                    logs.append((f.name, warning, []))
                all_text = [
                    f"--- {label} ---\\n" + "\\n".join(l["text"] for l in ls)
                    for label, _, ls in attempts
                ]
                logs.append((
                    f.name, f"{len(per_image)} partite associate",
                    all_text
                ))
            except Exception as exc:
                logs.append((f.name, f"OCR non riuscito: {exc}", []))
        combined, warnings = _merge_proposals(drafts)
        # When a specific round is selected, include unrecognized fixtures
        # as unchecked editable rows; the user needn't add each game manually.
        if day != "Tutte le giornate" and len(fixtures) <= 24:
            present = {row["ID_Partita"] for row in combined}
            for fixture in fixtures:
                mid = str(fixture["ID_Partita"])
                if mid not in present:
                    blank = {k: None for k in SCORES+PERIODS+EXTRA}
                    blank.update({
                        "Importa": False, "ID_Partita": mid,
                        "Fonte": "Non riconosciuta",
                        "Nota": "OCR non ha associato questa partita: verificare",
                    })
                    combined.append(blank)
        st.session_state["ri411_draft"] = combined
        st.session_state["ri411_logs"] = logs
        st.session_state["ri411_warnings"] = warnings
        st.session_state["ri411_revision"] += 1
        recognized = [row for row in combined if row["Fonte"] != "Non riconosciuta"]
        readable = [row for row in recognized if row.get("Importa")]
        if not recognized:
            st.warning(
                "L'OCR non ha riconosciuto automaticamente nessuna partita. "
                "Consulta i dettagli OCR sotto ciascuna immagine; le righe "
                "eventualmente create per la giornata sono da compilare, "
                "non rappresentano letture riuscite."
            )
        elif not readable:
            st.warning(
                f"{len(recognized)} partite abbinate ai nomi, ma nessun "
                "risultato finale letto con sufficiente certezza. "
                "Correggi i valori prima di selezionare «Importa»."
            )
        else:
            st.success(
                f"{len(readable)} risultati letti dall'OCR, "
                f"{len(recognized)} abbinamenti di partita. "
                "Verifica comunque tutti i valori prima del salvataggio."
            )

    for warning in st.session_state.get("ri411_warnings", []):
        st.warning(warning)
    with st.expander("🖼️ Screenshot e testo OCR (per controllo)", expanded=False):
        for f in uploaded or []:
            st.markdown(f"**{html.escape(f.name)}**")
            st.image(f.getvalue(), width="stretch")
            log = next((x for x in st.session_state.get("ri411_logs", [])
                        if x[0] == f.name), None)
            if log:
                st.caption(log[1])
                with st.expander("Testo OCR individuato", expanded=False):
                    st.code("\n".join(log[2]) or "(nessun testo riconosciuto)")

    if "ri411_draft" not in st.session_state:
        st.info("Seleziona la giornata, carica gli screenshot e premi Analizza.")
        return

    draft = st.session_state["ri411_draft"]
    if not draft:
        st.warning("Nessuna partita riconosciuta automaticamente. "
                   "Puoi aggiungere la partita manualmente e compilare i valori leggendo lo screenshot.")
    with st.expander("➕ Aggiungi una partita non riconosciuta", expanded=not draft):
        options = [mid for mid in lookups]
        if options:
            selected = st.selectbox(
                "Partita da aggiungere", options, key="ri411_add_match",
                format_func=lambda mid: (
                    f'{lookups[mid]["Girone"]} · G{int(lookups[mid]["Giornata"]):02d} · '
                    f'{lookups[mid]["Casa"]} vs {lookups[mid]["Trasferta"]}'
                ),
            )
            if st.button("Aggiungi riga per la correzione", key="ri411_add"):
                if any(row["ID_Partita"] == selected for row in draft):
                    st.warning("Questa partita è già presente nella tabella.")
                else:
                    new = {k: None for k in SCORES+PERIODS+EXTRA}
                    new.update({"Importa": False, "ID_Partita": selected,
                                "Fonte": "Inserimento assistito", "Nota": "Compila e verifica"})
                    draft.append(new)
                    st.session_state["ri411_revision"] += 1
                    st.rerun()

    if not draft:
        return
    st.markdown("### 1. Controlla e correggi i dati")
    st.caption(
        "La colonna ID identifica la partita ufficiale del calendario: i nomi casa/trasferta "
        "e l'ordine dei quarti vengono determinati da quell'ID. "
        "Spunta «Importa» per ogni riga verificata. "
        "Lascia vuoti tutti i quarti se nello screenshot compare solo il risultato finale."
    )
    frame = pd.DataFrame(draft, columns=COLS)
    for k in SCORES+PERIODS+EXTRA:
        frame[k] = pd.to_numeric(frame[k], errors="coerce")
    frame["Importa"] = frame["Importa"].fillna(False).astype(bool)
    edited = st.data_editor(
        frame, hide_index=True, use_container_width=True, num_rows="fixed",
        key=f'ri411_editor_{st.session_state["ri411_revision"]}',
        column_config={
            "Importa": st.column_config.CheckboxColumn("Importa"),
            "ID_Partita": st.column_config.SelectboxColumn(
                "ID partita", options=list(lookups), required=True),
            **{k: st.column_config.NumberColumn(k, min_value=0,
                                                max_value=250, step=1,
                                                format="%d") for k in SCORES+PERIODS+EXTRA},
            "Fonte": st.column_config.TextColumn("Screenshot", disabled=True),
            "Nota": st.column_config.TextColumn("Verifica OCR", disabled=True),
        },
        disabled=["Fonte", "Nota"],
    )
    preview = []
    for row in edited.to_dict("records"):
        f = lookups.get(str(row["ID_Partita"]))
        preview.append({
            "Importa": bool(row.get("Importa")),
            "ID": row.get("ID_Partita"),
            "Girone": f["Girone"] if f else "—",
            "Giornata": int(f["Giornata"]) if f else "—",
            "Casa (ufficiale)": f["Casa"] if f else "—",
            "Trasferta (ufficiale)": f["Trasferta"] if f else "—",
            "Finale OCR": f'{_is_int(row["Punti_Casa"])} - {_is_int(row["Punti_Trasferta"])}',
        })
    st.dataframe(pd.DataFrame(preview), hide_index=True, use_container_width=True)
    allow_changes = st.checkbox(
        "Autorizzo espressamente la correzione di risultati o parziali già presenti "
        "se differiscono dagli screenshot che ho verificato.",
        key="ri411_allow_replace",
    )
    accepted, errors, unchanged = verify_rows(
        edited, games_df, detail_getter, allow_changes,
    )
    st.markdown(f"**{len(accepted)} da salvare · {len(unchanged)} già corretti "
                f"· {len(errors)} da correggere**")
    if errors:
        with st.expander("Anomalie che bloccano le singole righe", expanded=True):
            for error in errors:
                st.error(error)
    if unchanged:
        st.caption("Invariati: " + ", ".join(unchanged))
    if not accepted:
        st.info("Nessuna nuova partita pronta da importare.")
        return
    with st.expander("Anteprima delle modifiche pronte", expanded=True):
        st.dataframe(pd.DataFrame([{
            "ID": a["id"], "Risultato casa": a["home"],
            "Risultato ospite": a["away"],
            "Parziali": "Sì, completi" if a["quarters"] else "No, mantiene i precedenti",
        } for a in accepted]), hide_index=True, use_container_width=True)

    confirmed = st.checkbox(
        "Ho verificato screenshot, abbinamenti casa/trasferta, punteggi e parziali. "
        "Confermo la pubblicazione delle sole righe valide.",
        key="ri411_confirm",
    )
    if st.button("💾 Salva risultati e parziali verificati",
                 type="primary", key="ri411_save", disabled=not confirmed):
        ok, message = save_many(accepted)
        if ok:
            st.success(message)
            st.session_state.pop("ri411_draft", None)
            st.session_state.pop("ri411_logs", None)
            st.rerun()
        else:
            st.error(message)


def test_results_import():
    """Deterministic OCR-layout and validation tests (no OCR executable needed)."""
    fixtures = [{
        "ID_Partita": "C03_2230", "Girone": "Girone C", "Giornata": 3,
        "Casa": "ASD ASSI BASKET BRINDISI",
        "Trasferta": "A.POL.DIL.AURORA BRINDISI",
        "Stato": "Da giocare", "Punti_Casa": 0, "Punti_Trasferta": 0,
    }]
    tokens = []
    for y, items in (
        (100, [("ASSI", 70), ("Brindisi", 145), ("13", 590), ("31", 680),
               ("22", 770), ("29", 860), ("95", 950)]),
        (145, [("Aurora", 70), ("Brindisi", 150), ("24", 590), ("13", 680),
               ("14", 770), ("13", 860), ("64", 950)]),
    ):
        for value, x in items:
            tokens.append({"text": value, "x": x, "y": y, "height": 20})
    recognized, lines = match_tokens(tokens, 1000, 1000, fixtures, "test.png")
    assert len(recognized) == 1 and len(lines) == 2
    r = recognized[0]
    assert r["ID_Partita"] == "C03_2230" and r["Importa"]
    assert (r["Punti_Casa"], r["Punti_Trasferta"]) == (95, 64)
    assert [r[f"Q{q}_C"] for q in range(1, 5)] == [13, 31, 22, 29]
    assert [r[f"Q{q}_T"] for q in range(1, 5)] == [24, 13, 14, 13]
    accepted, errors, skipped = verify_rows(
        pd.DataFrame(recognized), pd.DataFrame(fixtures), lambda _: {}
    )
    assert len(accepted) == 1 and not errors and not skipped
    assert accepted[0]["quarters"]["ot_home"] == 0
    assert accepted[0]["quarters"]["ot_away"] == 0
    dupes, errs, _ = verify_rows(
        pd.DataFrame([recognized[0], recognized[0]]),
        pd.DataFrame(fixtures), lambda _: {}
    )
    assert not dupes and any("duplicato" in x for x in errs)
    bad = recognized[0].copy()
    bad["Q1_C"] = 14
    valid, errors, _ = verify_rows(
        pd.DataFrame([bad]), pd.DataFrame(fixtures), lambda _: {}
    )
    assert not valid and any("somma quarti" in e for e in errors)
    # Regression: home/away never inferred from alphabetical naming.
    inverted = [dict(t, y=245-t["y"]) for t in tokens]
    swapped, _ = match_tokens(inverted, 1000, 1000, fixtures, "inverse.png")
    assert len(swapped) == 1
    assert swapped[0]["Punti_Casa"] == 95 and swapped[0]["Punti_Trasferta"] == 64
    return True


if __name__ == "__main__":
    assert test_results_import()
    print("Screenshot Import Data v41.1: tests OK")

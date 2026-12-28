"""Importazione strutturata di boxscore: nessun OCR e nessuna inferenza di dati.

Il formato esatto CSV di Basketball Stats Assistant non è assunto: l'utente
seleziona il blocco tabellare e conferma la corrispondenza delle intestazioni.
Funzioni pure di parsing e convalida utilizzabili indipendentemente da Streamlit.
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
import unicodedata

FIELDS = ["NUM", "Giocatore", "SF", "MIN", "PUN", "TL_R", "TL_T",
          "2PT_R", "3PT_R", "F_C", "PM", "2PT_T", "3PT_T", "F_S",
          "RIM_O", "RIM_D", "ST_D", "ST_S", "PAL_P", "PAL_R", "ASS", "EFF"]
ALIASES = {
    "NUM": ("numero", "n°", "n", "#", "jersey", "jersey number", "number", "no", "shirt number"),
    "Giocatore": ("nome", "player", "player name", "name", "nome giocatore", "athlete"),
    "SF": ("quintetto", "starter", "starting five", "starting", "titolare"),
    "MIN": ("minutes", "minuti", "time", "minutes played", "mp"),
    "PUN": ("pts", "points", "punti", "pt"),
    "TL_R": ("ftm", "free throws made", "tl realizzati"),
    "TL_T": ("fta", "free throws attempted", "tl tentati"),
    "2PT_R": ("2pm", "2ptm", "2p made", "2pt made", "2pt realizzati"),
    "2PT_T": ("2pa", "2pta", "2p attempted", "2pt attempted", "2pt tentati"),
    "3PT_R": ("3pm", "3ptm", "3p made", "3pt made", "3pt realizzati"),
    "3PT_T": ("3pa", "3pta", "3p attempted", "3pt attempted", "3pt tentati"),
    "F_C": ("pf", "ff", "personal fouls", "fouls committed", "falli commessi", "falli fatti"),
    "F_S": ("pfd", "fouls drawn", "fouls received", "falli subiti"),
    "RIM_O": ("oreb", "orb", "offensive rebounds", "rimbalzi offensivi"),
    "RIM_D": ("dreb", "drb", "defensive rebounds", "rimbalzi difensivi"),
    "ST_D": ("blk", "blocks", "blocked shots", "stoppate date"),
    "ST_S": ("blocks received", "blocks against", "shots blocked", "stoppate subite"),
    "PAL_P": ("tov", "to", "turnovers", "palle perse"),
    "PAL_R": ("stl", "steals", "palle recuperate"),
    "ASS": ("ast", "assists", "assist"),
    "EFF": ("efficiency", "efficienza"),
    "PM": ("+/-", "plus/minus", "plus minus", "plusminus"),
}
SIGN_FIELDS = {"PM", "EFF"}
DELIMITERS = {"Automatico": None, "Punto e virgola (;)": ";", "Virgola (,)": ",", "Tabulazione": "\t"}


def _key(value):
    # Preserve punctuation in short labels such as "#", "+/-" and "N°".
    s = unicodedata.normalize("NFKC", str(value)).strip().casefold()
    return re.sub(r"\s+", " ", s)


def read_records(blob: bytes, delimiter: str | None = None):
    if not blob or len(blob) > 1024 * 1024:
        raise ValueError("File vuoto o maggiore di 1 MB: esporta solo il boxscore.")
    try:
        value = blob.decode("utf-8-sig")
        encoding = "UTF-8"
    except UnicodeDecodeError:
        value = blob.decode("cp1252")
        encoding = "Windows-1252"
    if delimiter is None:
        try:
            delimiter = csv.Sniffer().sniff(value[:8192], delimiters=",;\t").delimiter
        except csv.Error as exc:
            raise ValueError("Separatore non riconosciuto: selezionalo manualmente.") from exc
    rows = [[cell.strip() for cell in rec]
            for rec in csv.reader(io.StringIO(value, newline=""), delimiter=delimiter, strict=True)]
    if not 2 <= len(rows) <= 500 or max(map(len, rows), default=0) > 150:
        raise ValueError("Dimensione non adatta a una tabella boxscore (2–500 righe, max 150 colonne).")
    return rows, encoding, delimiter


def read_block(records, header_row, last_row, excluded=()):
    """Indici visualizzati (1-based), inclusivi. Nessuna riga irregolare scartata."""
    if not 1 <= header_row < last_row <= len(records):
        raise ValueError("Scegli una riga di intestazione e un intervallo valido.")
    columns = records[header_row - 1]
    if not columns or any(not h for h in columns) or len({_key(h) for h in columns}) != len(columns):
        raise ValueError("Intestazioni vuote o duplicate: scegli il blocco corretto.")
    out = []
    for n in range(header_row + 1, last_row + 1):
        values = records[n - 1]
        if n in excluded or not any(values):
            continue
        if len(values) != len(columns):
            raise ValueError(f"Riga {n}: {len(values)} celle, previste {len(columns)}. Se non è un giocatore, escludila.")
        out.append(dict(zip(columns, values)))
    if not out:
        raise ValueError("Nessuna riga da importare.")
    return columns, out


def suggest_mapping(columns):
    normalized = {_key(c): c for c in columns}
    mapping = {}
    for field in FIELDS:
        candidates = [normalized[k] for k in dict.fromkeys(_key(v) for v in (field,) + ALIASES.get(field, ())) if k in normalized]
        mapping[field] = candidates[0] if len(candidates) == 1 else None
    return mapping


def map_rows(records, mapping):
    chosen = [x for x in mapping.values() if x is not None]
    if len(chosen) != len(set(chosen)):
        raise ValueError("Una colonna sorgente non può rappresentare due statistiche.")
    return [{field: r.get(mapping.get(field), "") if mapping.get(field) is not None else ""
             for field in FIELDS} for r in records]


def _cell(value):
    if value is None:
        return ""
    return str(value).strip().replace("−", "-")


def _starter(value):
    raw = _key(_cell(value))
    if raw in {"1", "true", "yes", "si", "sì", "vero", "starter", "titolare", "x", "*"}:
        return True
    if raw in {"0", "false", "no", "falso", "bench", "riserva"}:
        return False
    return None


def _integer(value, signed=False):
    raw = _cell(value)
    if not re.fullmatch(r"[+-]?\d+" if signed else r"\d+", raw):
        return None
    # Limit values to protect the importer from malformed spreadsheets.
    if len(raw) > 5:
        return None
    return int(raw)


def validate_team(rows, expected_points):
    """Output completo o errori bloccanti. Non arrotonda e non trasforma vuoti in 0."""
    errors, clean, jerseys, names = [], [], set(), set()
    if not 5 <= len(rows) <= 12:
        errors.append("Il boxscore deve contenere da 5 a 12 giocatori (escludi la riga dei totali).")
    for n, source in enumerate(rows, 1):
        name = _cell(source.get("Giocatore"))
        label = f"Riga {n}" + (f" ({name})" if name else "")
        result = {"Giocatore": name, "IMPORT_LEVEL": "full"}
        if not name or not any(c.isalpha() for c in name):
            errors.append(f"{label}: nome mancante/non valido.")
        elif _key(name) in names:
            errors.append(f"{label}: giocatore duplicato.")
        names.add(_key(name))
        num = _cell(source.get("NUM"))
        if not re.fullmatch(r"(?:00|[0-9]|[1-9][0-9])", num):
            errors.append(f"{label}: numero di maglia non valido (0 e 00 sono distinti).")
        elif num in jerseys:
            errors.append(f"{label}: numero di maglia duplicato.")
        jerseys.add(num)
        result["NUM"] = num
        sf = _starter(source.get("SF"))
        if sf is None:
            errors.append(f"{label}: SF deve essere sì/no o 1/0.")
        result["SF"] = sf
        minutes = _cell(source.get("MIN"))
        match = re.fullmatch(r"(\d{1,2}):([0-5]\d)", minutes)
        if not match:
            errors.append(f"{label}: MIN deve essere mm:ss.")
        result["MIN"] = f"{int(match.group(1)):02d}:{match.group(2)}" if match else minutes
        for field in FIELDS:
            if field in {"Giocatore", "NUM", "SF", "MIN"}:
                continue
            value = _integer(source.get(field), field in SIGN_FIELDS)
            if value is None:
                errors.append(f"{label}: {field} mancante o non intero.")
            result[field] = value
        for made, attempted in (("2PT_R", "2PT_T"), ("3PT_R", "3PT_T"), ("TL_R", "TL_T")):
            m, a = result[made], result[attempted]
            if m is not None and a is not None and m > a:
                errors.append(f"{label}: {made} maggiore di {attempted}.")
        p, two, three, ft = (result[k] for k in ("PUN", "2PT_R", "3PT_R", "TL_R"))
        if None not in (p, two, three, ft) and p != 2 * two + 3 * three + ft:
            errors.append(f"{label}: punti incompatibili con i canestri e i liberi realizzati.")
        if sf is True and result["MIN"] == "00:00":
            errors.append(f"{label}: titolare con zero minuti.")
        clean.append(result)
    if all(r["SF"] is not None for r in clean) and sum(r["SF"] for r in clean) != 5:
        errors.append("Devono risultare esattamente cinque giocatori nel quintetto iniziale.")
    if clean and all(r["PUN"] is not None for r in clean):
        total = sum(r["PUN"] for r in clean)
        if total != expected_points:
            errors.append(f"Somma punti giocatori {total}, attesi {expected_points} dal risultato finale.")
    return clean, errors


def validate_final(home, away, quarters_home=None, quarters_away=None, ot_home=0, ot_away=0):
    errors = []
    if not all(type(v) is int and 0 <= v <= 250 for v in (home, away)) or home == away:
        errors.append("Inserisci un risultato finale valido e non in parità.")
    if quarters_home is None and quarters_away is None:
        if ot_home or ot_away:
            errors.append("I supplementari richiedono anche i quattro parziali.")
        return errors
    if (quarters_home is None or quarters_away is None or
            len(quarters_home) != 4 or len(quarters_away) != 4):
        return errors + ["Inserisci tutti e quattro i parziali per entrambe le squadre."]
    values = list(quarters_home) + list(quarters_away) + [ot_home, ot_away]
    if not all(type(v) is int and 0 <= v <= 250 for v in values):
        return errors + ["Parziali/supplementari non validi."]
    if sum(quarters_home) + ot_home != home or sum(quarters_away) + ot_away != away:
        errors.append("La somma dei quattro quarti e degli eventuali supplementari deve coincidere con il finale.")
    if (ot_home or ot_away) and sum(quarters_home) != sum(quarters_away):
        errors.append("Un supplementare è possibile soltanto dopo un risultato in parità nei quattro quarti.")
    return errors


def existing_quarters(detail):
    qh = detail.get("quarters_home", [0] * 4)
    qa = detail.get("quarters_away", [0] * 4)
    try:
        return (list(qh), list(qa), int(detail.get("ot_home") or 0), int(detail.get("ot_away") or 0)) if len(qh) == len(qa) == 4 and any(qh + qa) else None
    except (TypeError, ValueError):
        return None


def make_payload(old, home_rows, away_rows, qh=None, qa=None, oh=0, oa=0):
    """Il chiamante deve avere superato tutti i controlli."""
    payload = {**old, "home_players": home_rows, "away_players": away_rows, "import_source": "BSA CSV (mapping verificato)"}
    if qh is None and qa is None:
        for field in ("quarters_home", "quarters_away", "ot_home", "ot_away"):
            payload.pop(field, None)
    if qh is not None and qa is not None:
        payload.update(quarters_home=list(qh), quarters_away=list(qa), ot_home=oh, ot_away=oa)
    return payload


def _team_input(st, pd, team, key):
    st.markdown(f"**{team}**")
    st.caption("Carica la tabella giocatori di questa squadra. Per un file con entrambe le squadre, caricalo qui e nell'altra scheda, scegliendo i due blocchi distinti.")
    uploaded = st.file_uploader("CSV / TSV boxscore", type=["csv", "tsv", "txt"], key=key)
    if uploaded is None:
        return None
    blob = uploaded.getvalue()
    fingerprint = hashlib.sha256(blob).hexdigest()[:16]
    base = key + "_" + fingerprint
    delimiter = st.selectbox("Separatore", list(DELIMITERS), key=base + "_delimiter")
    try:
        records, encoding, used = read_records(blob, DELIMITERS[delimiter])
    except (ValueError, UnicodeError, csv.Error) as exc:
        st.error(str(exc))
        return None
    with st.expander("Anteprima file originale"):
        st.caption(f"{len(records)} righe · {encoding} · separatore {used!r}. Le righe di riepilogo non sono giocatori.")
        preview = pd.DataFrame([{"Riga": i, "Contenuto": " | ".join(row)} for i, row in enumerate(records, 1)])
        st.dataframe(preview, hide_index=True, use_container_width=True)
    typed = base + "_" + delimiter
    h = st.number_input("Riga delle intestazioni", min_value=1, max_value=len(records)-1, value=1, key=typed + "_h")
    end = st.number_input("Ultima riga del blocco", min_value=int(h)+1, max_value=len(records), value=len(records), key=typed + f"_end{h}")
    candidates = [i for i in range(int(h)+1, int(end)+1) if any(records[i-1])]
    block_key = typed + f"_{h}_{end}"
    excluded = st.multiselect("Escludi righe non giocatore (totali, etichette…)", candidates,
                              format_func=lambda i: f"{i}: {' | '.join(records[i-1])[:100]}",
                              key=block_key + "_excluded")
    try:
        columns, raw = read_block(records, int(h), int(end), excluded)
    except ValueError as exc:
        st.error(str(exc))
        return None
    st.dataframe(pd.DataFrame(raw), hide_index=True, use_container_width=True)
    defaults = suggest_mapping(columns)
    mapping = {}
    with st.expander("Associa le colonne CSV alle statistiche DR2", expanded=any(v is None for v in defaults.values())):
        st.caption("Le associazioni automatiche sono soltanto proposte. Non usare totali o percentuali come realizzazioni/tentativi. I campi senza colonna restano vuoti e vanno compilati dalla fonte originale.")
        col_widgets = st.columns(2)
        options = [None] + columns
        for i, field in enumerate(FIELDS):
            with col_widgets[i % 2]:
                mapping[field] = st.selectbox(field, options, index=options.index(defaults[field]),
                                              format_func=lambda x: "(compila manualmente)" if x is None else x,
                                              key=block_key + "_map_" + field)
    try:
        mapped = map_rows(raw, mapping)
    except ValueError as exc:
        st.error(str(exc))
        return None
    # If no dedicated starting-five column exists, allow a manual choice of the
    # five starters rather than guessing from row order.
    starters = []
    if mapping["SF"] is None:
        starters = st.multiselect("Seleziona i cinque titolari (se noti)", list(range(len(mapped))),
                                   format_func=lambda i: f"{i+1}: {mapped[i]['NUM']} {mapped[i]['Giocatore']}",
                                   max_selections=5, key=block_key + "_starters")
        if len(starters) == 5:
            for i, item in enumerate(mapped):
                item["SF"] = "1" if i in starters else "0"
    editor_identity = hashlib.sha256(repr((mapping, excluded, starters)).encode()).hexdigest()[:16]
    st.caption("Controlla l'anteprima e compila le celle mancanti. SF = 1/0; MIN = mm:ss; 0 solo quando verificato nella fonte.")
    editor = st.data_editor(pd.DataFrame(mapped, columns=FIELDS).astype(str), hide_index=True, num_rows="fixed",
                            use_container_width=True, key=block_key + "_edit_" + editor_identity)
    return editor.to_dict("records")


def render_structured_import(row, get_detail, save_structured):
    """Flusso riservato allo Staff, richiamato dall'Import Center esistente."""
    import pandas as pd
    import streamlit as st
    mid = str(row["ID_Partita"])
    key = "dr2_csv_boxscore_" + mid
    old = get_detail(mid)
    st.markdown("#### Boxscore strutturato, senza OCR")
    st.info("Esporta un CSV/Boxscore da Basketball Stats Assistant. Il formato non è vincolato a un'intestazione specifica: associa e verifica le colonne. Un export CSV reale sarà utile per collaudare la corrispondenza esatta.")
    home_tab, away_tab, score_tab = st.tabs(["🏠 Casa", "✈️ Ospite", "📋 Risultato"])
    with home_tab:
        home_raw = _team_input(st, pd, str(row["Casa"]), key + "_home")
    with away_tab:
        away_raw = _team_input(st, pd, str(row["Trasferta"]), key + "_away")
    with score_tab:
        st.caption("Inserisci/controlla un risultato indipendente: il sistema lo confronta con la somma dei punti giocatori.")
        hc, ac = st.columns(2)
        hp = int(hc.number_input("Punti casa verificati", min_value=0, max_value=250, value=int(row["Punti_Casa"]), key=key+"_hp"))
        ap = int(ac.number_input("Punti ospite verificati", min_value=0, max_value=250, value=int(row["Punti_Trasferta"]), key=key+"_ap"))
        prior = existing_quarters(old)
        known = st.checkbox("Dispongo dei quattro parziali (inclusi eventuali supplementari)", value=bool(prior), key=key+"_quarters")
        qh = qa = None
        oh = oa = 0
        if known:
            before_h, before_a, before_oh, before_oa = prior or ([0]*4, [0]*4, 0, 0)
            qh, qa = [], []
            for i, col in enumerate(st.columns(4)):
                qh.append(int(col.number_input(f"Q{i+1} casa", min_value=0, max_value=250, value=int(before_h[i]), key=key+f"_qh{i}")))
                qa.append(int(col.number_input(f"Q{i+1} ospite", min_value=0, max_value=250, value=int(before_a[i]), key=key+f"_qa{i}")))
            oh = int(hc.number_input("OT casa (totale)", min_value=0, max_value=250, value=before_oh, key=key+"_oh"))
            oa = int(ac.number_input("OT ospite (totale)", min_value=0, max_value=250, value=before_oa, key=key+"_oa"))
        elif prior:
            st.info("I parziali già presenti saranno conservati e confrontati con il nuovo finale.")
            qh, qa, oh, oa = prior
        else:
            st.warning("Parziali non disponibili: non saranno ricostruiti dal totale.")
        final_errors = validate_final(hp, ap, qh, qa, oh, oa)
        changed = str(row["Stato"]).strip().casefold() == "giocata" and (hp, ap) != (int(row["Punti_Casa"]), int(row["Punti_Trasferta"]))
        score_ack = not changed
        if changed:
            st.warning(f"Il risultato attuale è {row['Punti_Casa']}-{row['Punti_Trasferta']}. Stai proponendo una correzione.")
            score_ack = st.checkbox("Confermo di correggere il risultato ufficiale", key=key+"_score_ack")
    if home_raw is None or away_raw is None:
        st.info("Carica i due boxscore per continuare.")
        return
    home, home_errors = validate_team(home_raw, hp)
    away, away_errors = validate_team(away_raw, ap)
    errors = ["Casa: " + e for e in home_errors] + ["Ospite: " + e for e in away_errors] + final_errors
    if errors:
        st.error(f"{len(errors)} controlli non superati. Nessun dato verrà salvato.")
        with st.expander("Controlli da correggere", expanded=True):
            for error in errors:
                st.write("• " + error)
        return
    st.success(f"Boxscore coerenti nei dati obbligatori: {len(home)} giocatori casa, {len(away)} ospite, {hp}-{ap}.")
    if old.get("home_players") or old.get("away_players"):
        st.warning("Questa partita ha già tabellini: saranno sostituiti solo quelli della gara selezionata.")
    # Tie the approval to the verified payload; modifying a value resets it.
    signature = hashlib.sha256(repr((home, away, hp, ap, qh, qa, oh, oa)).encode()).hexdigest()[:16]
    confirmed = st.checkbox("Ho confrontato i giocatori, le squadre, il risultato e i dati con il boxscore originale e autorizzo il salvataggio.", key=key+"_confirm_"+signature)
    if st.button("💾 Salva boxscore CSV verificato", type="primary", key=key+"_save", disabled=not confirmed or not score_ack):
        payload = make_payload(get_detail(mid), home, away, qh, qa, oh, oa)
        ok, message, details, overrides = save_structured(row, payload, hp, ap)
        if ok:
            st.session_state["match_details_store"] = details
            st.session_state["game_overrides"] = overrides
            st.success("Boxscore CSV e risultato registrati su GitHub in un unico aggiornamento. Aggiorna la pagina per ricalcolare i dati.")
        else:
            st.error("Nessuna conferma di pubblicazione: " + message)


def github_api_json(cfg, method, path, body=None):
    """Client per i soli endpoint GitHub necessari all'aggiornamento atomico."""
    import json
    from urllib.request import Request, urlopen
    from urllib.parse import quote

    base = f"https://api.github.com/repos/{quote(cfg['owner'], safe='')}/{quote(cfg['repo'], safe='')}"
    req = Request(base + path, method=method,
                  data=json.dumps(body).encode("utf-8") if body is not None else None,
                  headers={"Authorization": "Bearer " + cfg["token"],
                           "Accept": "application/vnd.github+json",
                           "X-GitHub-Api-Version": "2022-11-28",
                           "User-Agent": "dr2-puglia-app",
                           "Content-Type": "application/json"})
    with urlopen(req, timeout=20) as response:
        return json.load(response)


def atomic_boxscore_commit(cfg, row, payload, hp, ap, details_snapshot, base_game,
                           details_path, overrides_path, request=None):
    """Commit unico di dettagli e risultato sulla medesima versione Git.
    
    Rilettura al SHA della branch, verifica che la gara non sia cambiata dalla
    visualizzazione e PATCH del riferimento senza force. Un altro commit
    concorrente causa un conflitto Git, non una sovrascrittura.
    """
    import base64
    import json
    import binascii
    from urllib.parse import quote
    from urllib.error import HTTPError

    if not cfg.get("token"):
        return False, "GITHUB_TOKEN non configurato.", {}, {}
    _, home_errors = validate_team(payload.get("home_players", []), hp)
    _, away_errors = validate_team(payload.get("away_players", []), ap)
    general_errors = validate_final(hp, ap, payload.get("quarters_home"), payload.get("quarters_away"),
                                    payload.get("ot_home", 0), payload.get("ot_away", 0))
    if home_errors or away_errors or general_errors:
        return False, "Validazione del boxscore fallita.", {}, {}
    request = request or (lambda method, path, body=None: github_api_json(cfg, method, path, body))
    mid = str(row["ID_Partita"])
    ref_path = "/heads/" + quote(cfg["branch"], safe="/")
    try:
        head = request("GET", "/git/ref" + ref_path)["object"]["sha"]
        tree = request("GET", "/git/commits/" + head)["tree"]["sha"]

        def read_file(path):
            result = request("GET", "/contents/" + quote(path, safe="/") + "?ref=" + head)
            if result.get("encoding") != "base64" and result.get("sha"):
                # Contents API omette il contenuto per archivi oltre 1 MB.
                result = request("GET", "/git/blobs/" + result["sha"])
            if result.get("encoding") != "base64":
                raise ValueError(f"{path}: codifica GitHub inattesa.")
            parsed = json.loads(base64.b64decode(result["content"]).decode("utf-8"))
            if not isinstance(parsed, dict):
                raise ValueError(f"{path}: archivio JSON inatteso.")
            return parsed

        details = read_file(details_path)
        overrides = read_file(overrides_path)
        fixture = {**base_game, **overrides.get(mid, {})}
        for field in ("Data", "Stato", "Punti_Casa", "Punti_Trasferta", "Casa", "Trasferta"):
            if str(fixture.get(field)) != str(row.get(field)):
                return False, "Risultato, data o squadre cambiati: ricarica la pagina.", {}, {}
        # The snapshot is the raw session archive including any default match
        # details. A missing remote entry may only match a local default entry.
        if mid in details and details[mid] != details_snapshot.get(mid):
            return False, "Tabellini modificati nel frattempo: ricarica la pagina.", {}, {}
        if mid not in details and details_snapshot.get(mid) and not base_game.get("_detail_is_default"):
            return False, "Tabellino non più presente su GitHub: ricarica la pagina.", {}, {}

        updated = dict(details.get(mid, details_snapshot.get(mid, {})))
        for field in ("home_players", "away_players", "import_source", "quarters_home",
                      "quarters_away", "ot_home", "ot_away"):
            if field in payload:
                updated[field] = payload[field]
        new_details = {**details, mid: updated}
        new_overrides = dict(overrides)
        if str(row["Stato"]).strip().casefold() != "giocata" or (hp, ap) != (int(row["Punti_Casa"]), int(row["Punti_Trasferta"])):
            new_overrides[mid] = {**overrides.get(mid, {}), "Stato": "Giocata", "Punti_Casa": hp, "Punti_Trasferta": ap}

        files = []
        for path, before, after in ((details_path, details, new_details), (overrides_path, overrides, new_overrides)):
            if before != after:
                files.append({"path": path, "mode": "100644", "type": "blob",
                              "content": json.dumps(after, indent=2, ensure_ascii=False) + "\n"})
        if not files:
            return True, "Nessuna modifica necessaria.", {**details_snapshot, **details}, overrides
        fresh_tree = request("POST", "/git/trees", {"base_tree": tree, "tree": files})["sha"]
        commit = request("POST", "/git/commits", {"message": f"Import boxscore CSV verificato {mid}",
                                                 "tree": fresh_tree, "parents": [head]})["sha"]
        result = request("PATCH", "/git/refs" + ref_path, {"sha": commit, "force": False})
        if result.get("object", {}).get("sha") != commit:
            return False, "GitHub non ha confermato il commit: ricarica e verifica lo stato.", {}, {}
        return True, "Commit confermato.", {**details_snapshot, **new_details}, new_overrides
    except HTTPError as exc:
        # Non includere contenuti, credenziali o diagnosi HTTP grezze nella UI.
        return False, f"GitHub HTTP {exc.code}: verifica il repository e ricarica la pagina prima di riprovare.", {}, {}
    except (OSError, ValueError, KeyError, TypeError, binascii.Error):
        return False, "GitHub: risposta non verificabile oppure conflitto. Ricarica la pagina prima di riprovare.", {}, {}

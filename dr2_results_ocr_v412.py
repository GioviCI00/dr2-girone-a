"""DR2 Puglia v41.2 — Parsing spaziale screenshot Sofascore.

Motore di interpretazione OCR indipendente da Streamlit e dal motore Tesseract.
Lettura di: elenco incontri a due righe, intestazione orizzontale,
tabella dei quarti separata, risultati con solo finale.
Non inventa quarti o risultati quando la prova visiva è incompleta.
"""
from __future__ import annotations

from collections import defaultdict
from difflib import SequenceMatcher
from statistics import median
import re
import unicodedata


def norm(text):
    text = unicodedata.normalize("NFKD", str(text or "").upper())
    return " ".join(re.findall(r"[A-Z0-9]+", "".join(
        c for c in text if not unicodedata.combining(c))))


def get_lines(tokens):
    if not tokens:
        return []
    tokens = [t for t in tokens if str(t.get("text", "")).strip()]
    if not tokens:
        return []
    font = median(max(8, float(t.get("height", 18))) for t in tokens)
    tolerance = max(8, min(23, font * .72))
    lines = []
    for token in sorted(tokens, key=lambda x: (float(x["y"]), float(x["x"]))):
        y = float(token["y"])
        dest = min(
            (line for line in lines if abs(line["y"] - y) <= tolerance),
            key=lambda l: abs(l["y"] - y), default=None
        )
        if dest is None:
            dest = {"y": y, "words": []}
            lines.append(dest)
        dest["words"].append(token)
        dest["y"] = sum(float(w["y"]) for w in dest["words"]) / len(dest["words"])
    for line in lines:
        line["words"] = sorted(line["words"], key=lambda w: float(w["x"]))
        line["text"] = " ".join(str(w["text"]) for w in line["words"])
        line["x"] = min(float(w["x"]) for w in line["words"])
    return sorted(lines, key=lambda l: l["y"])


def _team_aliases(team, aliases, generic):
    known = [str(team)] + list(aliases.get(team, []))
    # Sofascore often removes the legal association prefix but retains
    # "Basket" in the displayed name (e.g. ASSI Basket Brindisi).
    words = norm(team).split()
    strip_prefix = {"ASD", "A", "POL", "DIL", "SSD", "ARL"}
    while words and words[0] in strip_prefix:
        words = words[1:]
    if len(words) >= 2:
        known.append(" ".join(words))
    short = " ".join(w for w in norm(team).split() if w not in generic)
    if len(short.split()) >= 2:
        known.append(short)
    return list(dict.fromkeys(x for x in (norm(t) for t in known) if x))


def _detect_mentions(line, teams, aliases, generic):
    """Match distinct team name spans, including two names on ONE line."""
    words = []
    centers = []
    for t in line["words"]:
        pieces = norm(t["text"]).split()
        for word in pieces:
            words.append(word)
            centers.append(float(t["x"]))
    if not words:
        return []
    candidates = []
    for team in teams:
        for option in _team_aliases(team, aliases, generic):
            target = option.split()
            if len(target) == 1 and len(target[0]) < 6:
                continue
            sizes = {len(target), len(target)-1, len(target)+1}
            for size in sizes:
                if size <= 0 or size > len(words):
                    continue
                for start in range(len(words)-size+1):
                    sample = words[start:start+size]
                    value = " ".join(sample)
                    if len(target) == 1:
                        score = 1.0 if sample == target else 0
                    elif sample == target:
                        score = 1.0
                    else:
                        score = SequenceMatcher(None, value, option).ratio()
                    if score < .89:
                        continue
                    # Prefer distinctive multiword names over near matches.
                    coverage = min(1.0, size/max(1, len(target)))
                    weight = score + .012*min(size, 6) + .008*coverage
                    candidates.append({
                        "team": team, "start": start, "stop": start+size,
                        "score": score, "weight": weight,
                        "x": sum(centers[start:start+size])/size,
                        "y": line["y"], "line": line,
                    })
    candidates.sort(key=lambda c:(-c["weight"],-(c["stop"]-c["start"])))
    # If two distinct team names overlap substantially, avoid choosing one
    # until its score/coverage clearly dominates. Prevent generic city matches.
    selected = []
    for c in candidates:
        overlap = [prev for prev in selected if
                   min(prev["stop"], c["stop"]) > max(prev["start"], c["start"])]
        if overlap:
            continue
        if any(c["team"] == prev["team"] for prev in selected):
            continue
        selected.append(c)
    return selected


def _nums(line, start=None, end=None):
    numbers = []
    for word in line["words"]:
        x = float(word["x"])
        if start is not None and x < start:
            continue
        if end is not None and x >= end:
            continue
        raw = str(word["text"]).strip().strip(".,;:|")
        if not re.fullmatch(r"[0-9]{1,3}", raw):
            continue
        value = int(raw)
        if value <= 250:
            numbers.append((x, value))
    return sorted(numbers)


def _score_from_line(line, anchor, same_line_other=None):
    """Recognize 4 quarters plus total, or one final score."""
    xmin = float(anchor["x"])
    xmax = (float(same_line_other["x"]) + xmin)/2 if same_line_other else None
    if xmax is not None and xmax < xmin:
        xmin, xmax = xmax, xmin
    nums = _nums(line, start=xmin-38 if not same_line_other else None, end=xmax)
    values = [v for _, v in nums]
    # Some layouts place final before quarter columns; try both orders.
    for count in (6, 5):
        for start in range(len(values)-count+1):
            segment = values[start:start+count]
            if sum(segment[:-1]) == segment[-1] and segment[-1] >= 30:
                return {"final": segment[-1], "quarters": segment[:4],
                        "ot": segment[4] if count==6 else 0}
            if segment[0] == sum(segment[1:]) and segment[0] >= 30:
                return {"final": segment[0], "quarters": segment[1:5],
                        "ot": segment[5] if count==6 else 0}
    # If there is exactly one plausible final at the far right, accept it.
    if len(values) == 1 and values[0] >= 30:
        return {"final": values[0], "quarters": None, "ot": None}
    # A two-column score (e.g. 95 64) is not a per-team score.
    return {"final": None, "quarters": None, "ot": None}


def _header_final(lines, home, away, height):
    center = (float(home["y"])+float(away["y"]))/2
    radius = max(85, min(height*.10, 210))
    choices = []
    for line in lines:
        if abs(line["y"]-center) > radius:
            continue
        match = re.search(r"(?<!\d)(\d{2,3})\s*[-–—:]\s*(\d{2,3})(?!\d)", line["text"])
        if match:
            a, b = int(match.group(1)), int(match.group(2))
            if 30 <= a <= 250 and 30 <= b <= 250 and a != b:
                choices.append((abs(line["y"]-center), a, b))
        else:
            # Tesseract sometimes drops the dash between scores.
            ns = _nums(line)
            if len(ns) == 2 and 30 <= ns[0][1] <= 250 and 30 <= ns[1][1] <= 250:
                # Treat as header only if two team anchors share same line
                if abs(home["y"]-away["y"]) < 24:
                    choices.append((abs(line["y"]-center)+5, ns[0][1], ns[1][1]))
    if not choices:
        return None
    _, left, right = min(choices)
    # When names lie on same horizontal line, first score is for left team.
    # Otherwise, use first-seen visual order but require review.
    if abs(home["y"]-away["y"]) < 24:
        return (left, right) if home["x"] < away["x"] else (right, left)
    return (left, right) if home["y"] < away["y"] else (right, left)


def _quarters_table(lines, home, away, h_final, a_final, height):
    """Read Q1/Q2/Q3/Q4 row table, never assume periods from incomplete values."""
    top = min(float(home["y"]), float(away["y"]))
    bottom = max(float(home["y"]), float(away["y"]))
    # Quarter table usually appears below game heading.
    search = [l for l in lines if top-55 <= l["y"] <= bottom + max(220, height*.22)]
    quarters = {}
    for line in search:
        text = norm(line["text"])
        hit = re.search(r"\b(?:Q([1-4])|([1-4])Q|QUARTO\s+([1-4]))\b", text)
        if not hit:
            continue
        q = int(next(x for x in hit.groups() if x))
        numbers = [v for _,v in _nums(line)]
        # Exclude quarter label (1..4) if Tesseract separated 'Q' and number.
        if len(numbers) >= 3 and numbers[0] == q:
            numbers = numbers[1:]
        if len(numbers) < 2:
            continue
        # The table is read from left to right, according to team layout.
        h, a = (numbers[-2], numbers[-1])
        if abs(home["y"]-away["y"]) < 24 and home["x"] > away["x"]:
            h, a = a, h
        quarters[q] = (h,a)
    if len(quarters) < 4:
        return None
    hq = [quarters[i][0] for i in range(1,5)]
    aq = [quarters[i][1] for i in range(1,5)]
    if h_final is None or a_final is None:
        return None  # do not invent final if not OCR-verified
    if sum(hq) == h_final and sum(aq) == a_final:
        return hq, aq, 0, 0
    return None


def match_tokens_v412(tokens, width, height, fixtures, source, aliases, generic):
    """Return original UI row schema plus OCR reading lines."""
    lines = get_lines(tokens)
    teams = {str(f["Casa"]) for f in fixtures} | {str(f["Trasferta"]) for f in fixtures}
    mentions = []
    for line in lines:
        mentions.extend(_detect_mentions(line, teams, aliases, generic))
    # If a name wraps onto two lines, combine only adjacent lines
    # that appear to share a text column.
    for i, current in enumerate(lines[:-1]):
        nxt = lines[i+1]
        if (nxt["y"]-current["y"] > 65 or abs(current["x"]-nxt["x"]) > 75):
            continue
        combo = {"words": sorted(current["words"]+nxt["words"],
                                 key=lambda w: (w["y"],w["x"])),
                 "y": (current["y"]+nxt["y"])/2,
                 "text": current["text"]+" "+nxt["text"]}
        # Only recover a genuinely missing wrapped name. Without this guard,
        # two legitimate adjacent team rows may be mistaken for SAME-LINE
        # labels, causing the period/score columns to be discarded.
        existing = {
            m["team"]
            for original in (current, nxt)
            for m in _detect_mentions(original, teams, aliases, generic)
        }
        for m in _detect_mentions(combo, teams, aliases, generic):
            if m["score"] >= .95 and m["team"] not in existing:
                mentions.append(m)

    proposals = []
    for fixture in fixtures:
        home_name, away_name = str(fixture["Casa"]), str(fixture["Trasferta"])
        home_mentions = [x for x in mentions if x["team"] == home_name]
        away_mentions = [x for x in mentions if x["team"] == away_name]
        pairs = []
        for h in home_mentions:
            for a in away_mentions:
                if h is a:
                    continue
                dist = abs(float(h["y"])-float(a["y"]))
                if dist > max(130, min(height*.22, 400)):
                    continue
                pairs.append((dist-20*(h["score"]+a["score"]), h, a))
        if not pairs:
            continue
        _, h, a = min(pairs, key=lambda x: x[0])
        same_line = abs(h["y"]-a["y"]) < 24
        hp = _score_from_line(h["line"], h, a if same_line else None)
        ap = _score_from_line(a["line"], a, h if same_line else None)
        if same_line:
            hp = {"final": None, "quarters": None, "ot": None}
            ap = {"final": None, "quarters": None, "ot": None}
        # In a scoreboard row with no quarters, final may be shown in
        # a separate column or adjacent line. A header can supply both.
        header = _header_final(lines, h, a, height)
        if header is not None and (hp["final"] is None or ap["final"] is None):
            hp["final"], ap["final"] = header
        row = {k: None for k in (
            "Punti_Casa", "Punti_Trasferta",
            *[f"Q{q}_{side}" for q in range(1,5) for side in ("C","T")],
            "OT_C", "OT_T"
        )}
        row.update({
            "Importa": False, "ID_Partita": str(fixture["ID_Partita"]),
            "Fonte": source,
        })
        row["Punti_Casa"], row["Punti_Trasferta"] = hp["final"], ap["final"]
        quarter_data = None
        if hp["quarters"] is not None and ap["quarters"] is not None:
            if (sum(hp["quarters"])+hp["ot"] == hp["final"]
                    and sum(ap["quarters"])+ap["ot"] == ap["final"]):
                quarter_data = (hp["quarters"], ap["quarters"], hp["ot"], ap["ot"])
        elif row["Punti_Casa"] is not None and row["Punti_Trasferta"] is not None:
            quarter_data = _quarters_table(
                lines,h,a,row["Punti_Casa"],row["Punti_Trasferta"],height
            )
        if quarter_data is not None:
            hs, aws, oh, oa = quarter_data
            for q in range(1,5):
                row[f"Q{q}_C"] = hs[q-1]
                row[f"Q{q}_T"] = aws[q-1]
            row["OT_C"], row["OT_T"] = oh, oa
        found = row["Punti_Casa"] is not None and row["Punti_Trasferta"] is not None
        row["Importa"] = bool(found and row["Punti_Casa"] != row["Punti_Trasferta"])
        issues = []
        if not found:
            issues.append("Punteggio da correggere: OCR non completo")
        if quarter_data is None:
            issues.append("Parziali non letti o non coerenti")
        if not same_line and h["y"] > a["y"]:
            issues.append("Squadra casa appare sotto l'ospite: verifica")
        row["Nota"] = "; ".join(issues) or "Punteggio e parziali coerenti: verifica"
        proposals.append(row)
    return proposals, lines


def test_v412():
    aliases = {
        "ASD ASSI BASKET BRINDISI":["ASSI BRINDISI"],
        "A.POL.DIL.AURORA BRINDISI":["AURORA BRINDISI"],
        "AGS DIL. TORITTO":["TORITTO"],
        "ASD MAGIC BARI":["MAGIC BARI"],
    }
    names = {
        "ID_Partita":"C03_2230",
        "Casa":"ASD ASSI BASKET BRINDISI",
        "Trasferta":"A.POL.DIL.AURORA BRINDISI",
    }
    def tokens(rows):
        out = []
        for y, items in rows:
            for x, word in items:
                out.append({"text":str(word), "x":x, "y":y, "height":20})
        return out
    # Two lines, four quarters and final at far right.
    classic = tokens([
        (100, [(60,"Assi"),(125,"Brindisi"),(580,13),(670,31),(760,22),(850,29),(950,95)]),
        (145, [(60,"Aurora"),(125,"Brindisi"),(580,24),(670,13),(760,14),(850,13),(950,64)]),
    ])
    p, _ = match_tokens_v412(classic, 1080, 1600, [names],"a.png",aliases,set())
    assert len(p)==1, p
    assert (p[0]["Punti_Casa"],p[0]["Punti_Trasferta"])==(95,64),p
    assert [p[0][f"Q{i}_C"] for i in range(1,5)] == [13,31,22,29],p
    with_basket = tokens([
        (100, [(60,"Assi"),(125,"Basket"),(225,"Brindisi"),
               (580,13),(670,31),(760,22),(850,29),(950,95)]),
        (145, [(60,"Aurora"),(125,"Brindisi"),
               (580,24),(670,13),(760,14),(850,13),(950,64)]),
    ])
    bs, _ = match_tokens_v412(with_basket,1080,1600,[names],"basket.png",aliases,set())
    assert len(bs)==1 and bs[0]["Punti_Casa"]==95,bs
    # Reversed vertical name order must preserve official home/away.
    flipped = [{**t,"y":245-t["y"]} for t in classic]
    p,_=match_tokens_v412(flipped,1080,1600,[names],"reversed.png",aliases,set())
    assert len(p)==1 and (p[0]["Punti_Casa"],p[0]["Punti_Trasferta"])==(95,64),p
    # Horizontal team labels with centered final and quarter table underneath.
    header = tokens([
        (100, [(80,"ASSI"),(140,"BRINDISI"),(445,95),(502,"-"),(553,64),
               (730,"AURORA"),(820,"BRINDISI")]),
        (205, [(120,"Q1"),(445,13),(640,24)]),
        (238, [(120,"Q2"),(445,31),(640,13)]),
        (271, [(120,"Q3"),(445,22),(640,14)]),
        (304, [(120,"Q4"),(445,29),(640,13)]),
    ])
    p,_=match_tokens_v412(header,1080,1600,[names],"details.png",aliases,set())
    assert len(p)==1 and (p[0]["Punti_Casa"],p[0]["Punti_Trasferta"])==(95,64),p
    assert p[0]["Q1_C"]==13 and p[0]["Q4_T"]==13,p
    # No quarter data: final-only is okay; never invent quarters.
    finals = tokens([
        (95, [(50,"ASSI"),(120,"BRINDISI"),(900,95)]),
        (135,[(50,"AURORA"),(120,"BRINDISI"),(900,64)]),
    ])
    p,_=match_tokens_v412(finals,1080,1600,[names],"final.png",aliases,set())
    assert len(p)==1 and p[0]["Punti_Casa"]==95,p
    assert p[0]["Q1_C"] is None,p
    # Unreadable second team does not silently match.
    missing = tokens([(95,[(50,"ASSI"),(120,"BRINDISI"),(900,95)]),
                      (135,[(50,"UNKOWN"),(900,64)])])
    p,_=match_tokens_v412(missing,1080,1600,[names],"missing.png",aliases,set())
    assert not p,p
    return True


if __name__=="__main__":
    assert test_v412()
    print("Sofascore OCR spatial parser v41.2: tests OK")

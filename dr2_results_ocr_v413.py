"""Import Data v41.3: recognition calibrated on two user-provided Sofascore layouts.

The screenshots are NEVER stored by this module. Tesseract OCR runs locally.
A match is proposed only when both team names identify a unique calendar fixture.
Period values must add up to the exact final score before being considered read.
"""
from __future__ import annotations

from difflib import SequenceMatcher
from io import BytesIO
from functools import lru_cache
import re
import unicodedata

import pytesseract
from PIL import Image, ImageOps

SCORE_COLS = ("Punti_Casa", "Punti_Trasferta")
Q_COLS = tuple(f"Q{q}_{s}" for q in range(1, 5) for s in ("C", "T"))


def _norm(value):
    s = unicodedata.normalize("NFKD", str(value or "").upper())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"\bA\W?S\W?S\W?[1IL]\b", "ASSI", s)
    return " ".join(re.findall(r"[A-Z0-9]+", s))


def _similarity(text, team, alias_map):
    words = _norm(text)
    if not words:
        return 0.0
    values = []
    for option in (str(team), *alias_map.get(team, [])):
        target = _norm(option)
        if not target:
            continue
        if target in words:
            return 1.0
        target_words = target.split()
        observed_words = words.split()
        if len(target_words) >= 2:
            prefix = " ".join(target_words[:2])
            if len(prefix) > 8 and prefix in words:
                values.append(0.90)
        obs, req = set(observed_words), set(target_words)
        overlap = len(obs & req)
        values.append(
            0.6 * overlap / max(1, len(req))
            + 0.4 * overlap / max(1, len(obs))
        )
        for n in range(
            max(1, len(target_words)-2),
            min(len(target_words)+2, len(observed_words))+1,
        ):
            for start in range(len(observed_words)-n+1):
                values.append(SequenceMatcher(
                    None, target, " ".join(observed_words[start:start+n])
                ).ratio())
    return max(values, default=0.0)


def _find_fixture(home_label, away_label, fixtures, aliases):
    matches = []
    for f in fixtures:
        home, away = str(f["Casa"]), str(f["Trasferta"])
        a = _similarity(home_label, home, aliases)
        b = _similarity(away_label, away, aliases)
        if a >= .48 and b >= .48:
            matches.append((a+b, min(a,b), f, False))
        # The official schedule, not the OCR visual order, decides home/away.
        reversed_a = _similarity(home_label, away, aliases)
        reversed_b = _similarity(away_label, home, aliases)
        if reversed_a >= .48 and reversed_b >= .48:
            matches.append((
                reversed_a+reversed_b, min(reversed_a,reversed_b), f, True,
            ))
    matches.sort(key=lambda t: (t[0],t[1]), reverse=True)
    if not matches:
        return None, False
    if len(matches) > 1 and matches[0][0]-matches[1][0] < .16:
        return None, False
    return matches[0][2], matches[0][3]


def _ocr_tokens(image, psm):
    # Perform two whole-image OCR passes, then targeted crops only for unclear cells.
    scale = 2 if image.width < 1000 else 1
    resized = image.resize((image.width*scale, image.height*scale))
    result = pytesseract.image_to_data(
        resized, config=f"--psm {psm}",
        output_type=pytesseract.Output.DICT,
    )
    tokens = []
    for i, word in enumerate(result["text"]):
        if not str(word).strip():
            continue
        try:
            confidence = float(result["conf"][i])
        except (ValueError,TypeError):
            continue
        if confidence < 12:
            continue
        tokens.append({
            "text": str(word),
            "x": (result["left"][i]+result["width"][i]/2)/scale,
            "y": (result["top"][i]+result["height"][i]/2)/scale,
            "conf": confidence,
        })
    return tokens


def _number(text):
    raw = str(text).strip().strip(".,;|:")
    if re.fullmatch(r"\d{1,3}", raw):
        return int(raw)
    # OCR confuses lowercase 'i' and 'l' with '1' in dark screenshots.
    converted = raw.translate(str.maketrans({
        "i": "1", "I": "1", "l": "1", "O": "0", "o": "0",
    }))
    if re.fullmatch(r"\d{1,2}", converted):
        return int(converted)
    return None


def _crop_number(image, x, y, half_width, half_height):
    box = (
        max(0, int(x-half_width)), max(0,int(y-half_height)),
        min(image.width,int(x+half_width)), min(image.height,int(y+half_height)),
    )
    crop = image.crop(box)
    if not crop.width or not crop.height:
        return None
    crop = crop.resize((crop.width*5, crop.height*5))
    for mode in (6,13):
        word = pytesseract.image_to_string(
            crop, config=f"--psm {mode} -c tessedit_char_whitelist=0123456789"
        ).strip()
        if re.fullmatch(r"\d{1,3}", word) and int(word)<=250:
            return int(word)
    return None


def _cell(tokens, image, x, y, dx, dy):
    possibles = []
    for token in tokens:
        if abs(token["x"]-x) > dx or abs(token["y"]-y) > dy:
            continue
        n = _number(token["text"])
        if n is not None and 0 <= n <= 250:
            distance = abs(token["x"]-x) + .8*abs(token["y"]-y)
            possibles.append((distance, -token["conf"], n))
    if possibles:
        return min(possibles)[2]
    return _crop_number(image, x, y, max(10,dx*1.1), max(10,dy*1.6))


def _empty_row(fixture, source):
    row = {k: None for k in (*SCORE_COLS,*Q_COLS,"OT_C","OT_T")}
    row.update({
        "ID_Partita": str(fixture["ID_Partita"]),
        "Fonte": source,
        "Importa": False,
    })
    return row


def _build_row(fixture, source, home_data, away_data, reversed_visual=False):
    """Do not publish inconsistent quarters; all fields remain editable."""
    row = _empty_row(fixture, source)
    if reversed_visual:
        home_data, away_data = away_data, home_data
    hq, hp = home_data
    aq, ap = away_data
    row["Punti_Casa"] = hp
    row["Punti_Trasferta"] = ap
    complete = (
        hq is not None and aq is not None
        and len(hq)==4 and len(aq)==4
        and all(isinstance(v,int) for v in hq+aq)
        and isinstance(hp,int) and isinstance(ap,int)
        and sum(hq)==hp and sum(aq)==ap
    )
    if complete:
        for i in range(4):
            row[f"Q{i+1}_C"] = hq[i]
            row[f"Q{i+1}_T"] = aq[i]
        row["OT_C"], row["OT_T"] = 0, 0
    final_ok = (
        isinstance(hp,int) and isinstance(ap,int)
        and 0 <= hp <=250 and 0 <= ap <=250 and hp != ap
    )
    # Missing quarters are explicitly marked for the user to review;
    # import of score alone is still possible after checking 'Importa'.
    row["Importa"] = final_ok and complete
    notes = []
    if not final_ok:
        notes.append("Finale OCR non verificato")
    if not complete:
        notes.append("Quarti assenti o somma incoerente: controlla")
    if reversed_visual:
        notes.append("Ordine dei nomi invertito rispetto a casa/ospite")
    row["Nota"] = "; ".join(notes) or "Quarti e finale verificati matematicamente"
    return row


def _compact_name_rows(tokens, width):
    """Dark SofaScore table: each team occupies one horizontal text row."""
    lines = {}
    for token in tokens:
        if not (.097*width <= token["x"] <= .67*width):
            continue
        if token["y"]<28 or not re.search("[a-zA-Z]",token["text"]):
            continue
        y = round(token["y"]/3)*3
        nearest = min(lines, key=lambda a:abs(a-y), default=None)
        if nearest is not None and abs(nearest-y)<=8:
            lines[nearest].append(token)
        else:
            lines[y] = [token]
    out = []
    for words in lines.values():
        words.sort(key=lambda t:t["x"])
        label = " ".join(t["text"] for t in words)
        if len(_norm(label)) < 5:
            continue
        y = sum(t["y"] for t in words)/len(words)
        out.append((y,label))
    return sorted(out)


def _compact(image, main, alternate, fixtures, source, aliases):
    width, _ = image.size
    names = _compact_name_rows(main,width)
    tokens = main + alternate
    proposals = []
    pair_gap_min, pair_gap_max = 13*width/887, 27*width/887
    for (hy,home_name),(ay,away_name) in zip(names,names[1:]):
        if not pair_gap_min <= ay-hy <= pair_gap_max:
            continue
        fixture, reverse = _find_fixture(home_name,away_name,fixtures,aliases)
        if fixture is None:
            continue
        def read_row(y):
            qs = [
                _cell(tokens,image,width*frac,y,9*width/887,7*width/887)
                for frac in (.814,.841,.868,.895)
            ]
            score = _cell(tokens,image,.972*width,y,13*width/887,9*width/887)
            return qs,score
        proposals.append(_build_row(
            fixture,source,read_row(hy),read_row(ay),reverse
        ))
    return proposals


def _mobile_score_positions(main, alternate, width, height):
    scores = {}
    for token in main+alternate:
        if token["x"] < .835*width or token["y"] < .22*height:
            continue
        value = _number(token["text"])
        if value is None or value <30 or value >190:
            continue
        y = token["y"]
        closest = min(scores,key=lambda a:abs(a-y),default=None)
        if closest is not None and abs(closest-y)<14:
            if token["conf"]>scores[closest][1]:
                scores[closest] = (value,token["conf"])
        else:
            scores[y] = (value,token["conf"])
    return sorted((y, item[0]) for y,item in scores.items())


def _mobile_name(main,alternate,width,y,fixtures,aliases):
    options = []
    for tokens in (main,alternate):
        words = [
            t for t in tokens
            if (.16*width <= t["x"] <= .552*width
                and abs(t["y"]-y)<=40 and re.search("[a-zA-Z]",t["text"]))
        ]
        words.sort(key=lambda t:(t["y"],t["x"]))
        label = " ".join(t["text"] for t in words)
        candidate_teams = {
            str(f["Casa"]) for f in fixtures
        } | {
            str(f["Trasferta"]) for f in fixtures
        }
        fit = max((_similarity(label,t,aliases) for t in candidate_teams),
                  default=0.0)
        options.append((fit,len(label),label))
    return max(options)[2]


def _mobile(image,main,alternate,fixtures,source,aliases):
    width,height = image.size
    scores = _mobile_score_positions(main,alternate,width,height)
    tokens = main + alternate
    proposals = []
    for (hy,hp),(ay,ap) in zip(scores,scores[1:]):
        if not 75*width/726 < ay-hy < 160*width/726:
            continue
        hn = _mobile_name(main,alternate,width,hy,fixtures,aliases)
        an = _mobile_name(main,alternate,width,ay,fixtures,aliases)
        fixture, reverse = _find_fixture(hn,an,fixtures,aliases)
        if fixture is None:
            continue
        def read_row(y,final):
            # In Torneo mobile the four quarters are below the score
            # baseline, at 58.1%, 63.6%, 69.2% and 74.8% of image width.
            qy = y+17*width/726
            qs = [
                _cell(tokens,image,width*frac,qy,13*width/726,11*width/726)
                for frac in (.581,.636,.692,.748)
            ]
            return qs,final
        proposals.append(_build_row(
            fixture,source,read_row(hy,hp),read_row(ay,ap),reverse
        ))
    return proposals


def analyze_sofascore_image(blob,fixtures,aliases,source):
    """Return canonical draft rows and diagnostic OCR lines. Never save anything."""
    if len(blob)>12*1024*1024:
        raise ValueError("File troppo grande (massimo 12 MB).")
    image = ImageOps.exif_transpose(Image.open(BytesIO(blob))).convert("RGB")
    if image.width*image.height>22_000_000:
        raise ValueError("Immagine troppo grande (massimo 22 megapixel).")
    main = _ocr_tokens(image,6)
    alternate = _ocr_tokens(image,11)
    if image.width > image.height*1.3:
        rows = _compact(image,main,alternate,fixtures,source,aliases)
        layout = "Tabella compatta Sofascore"
    else:
        rows = _mobile(image,main,alternate,fixtures,source,aliases)
        layout = "Schede verticali Torneo"
    diagnostic = {
        "layout":layout,
        "tokens":len(main)+len(alternate),
        "lines": [
            f"{t['y']:.0f}px | {t['text']}" for t in main[:250]
        ],
    }
    return rows,diagnostic


def test_v413():
    """Deterministic tests for score+quarters integrity and fixture direction."""
    fixtures=[{
        "ID_Partita":"C03_2230",
        "Casa":"ASD ASSI BASKET BRINDISI",
        "Trasferta":"A.POL.DIL.AURORA BRINDISI",
    }]
    aliases={
        "ASD ASSI BASKET BRINDISI":["ASSI BRINDISI"],
        "A.POL.DIL.AURORA BRINDISI":["AURORA BRINDISI"],
    }
    match, rev = _find_fixture(
        "IO BIMBO ASSI BASKET BRINDISI",
        "A.POL.DILAURORA BRINDISI",fixtures,aliases
    )
    assert match["ID_Partita"]=="C03_2230" and not rev
    match,rev=_find_fixture(
        "Aurora Brindisi", "ASSI Brindisi",fixtures,aliases
    )
    assert match["ID_Partita"]=="C03_2230" and rev
    clean=_build_row(
        fixtures[0],"synthetic.png",
        ([13,31,22,29],95),([24,13,14,13],64)
    )
    assert clean["Importa"]
    assert clean["Q4_C"]==29 and clean["Q1_T"]==24
    bad=_build_row(
        fixtures[0],"synthetic.png",
        ([13,31,22,28],95),([24,13,14,13],64)
    )
    assert not bad["Importa"]
    assert bad["Q1_C"] is None
    partial=_build_row(
        fixtures[0],"synthetic.png",
        ([13,31,22,29],95),([24,13,14,13],None)
    )
    assert not partial["Importa"]

    # Real-layout geometry regression: two-row dark score table.
    # These are token coordinates (not copies of the user's images).
    from PIL import Image
    dark = Image.new("RGB",(887,293),"black")
    games=[
        {"ID_Partita":"C05_2243",
         "Casa":"ALL STAR BASKET FRANCAVILLA",
         "Trasferta":"AZ DISINFESTAZIONI SRL VIRTUS BRINDISI"},
        {"ID_Partita":"C05_2241",
         "Casa":"A.POL.DIL.AURORA BRINDISI",
         "Trasferta":"ASD BELLFIKA MESAGNE"},
    ]
    al={
        **aliases,
        "ALL STAR BASKET FRANCAVILLA":["ALL STAR FRANCAVILLA"],
        "AZ DISINFESTAZIONI SRL VIRTUS BRINDISI":["VIRTUS BRINDISI"],
        "ASD BELLFIKA MESAGNE":["BELLFIKA MESAGNE"],
    }
    words=[]
    def token(x,y,txt):
        words.append({"x":float(x),"y":float(y),"text":str(txt),"conf":92.0})
    for y,name,nums in [
        (52,"All Star Francavilla",[12,16,17,38,83]),
        (72,"Virtus Brindisi",[18,35,13,28,94]),
        (104,"Aurora Brindisi",[13,15,15,15,58]),
        (124,"Bellfika Mesagne",[21,19,17,12,69]),
    ]:
        for i,word in enumerate(name.split()):
            token(105+i*68,y,word)
        for x,value in zip((722,746,770,794,862),nums):
            token(x,y,value)
    rows=_compact(dark,words,words,games,"dark.webp",al)
    assert len(rows)==2,rows
    assert {r["ID_Partita"] for r in rows}=={"C05_2243","C05_2241"}
    assert all(r["Importa"] for r in rows)
    # Tall mobile cards: quarter row is below the final score row.
    mobile=Image.new("RGB",(726,1600),"white")
    g2=[
        fixtures[0],
        {"ID_Partita":"C03_2232",
         "Casa":"ASD POLISPORTIVA MANDURIA",
         "Trasferta":"SENSI PALLACANESTRO LUPA LECCE"},
    ]
    a2={
        **aliases,
        "ASD POLISPORTIVA MANDURIA":["BASKET MANDURIA"],
        "SENSI PALLACANESTRO LUPA LECCE":["LUPA LECCE"],
    }
    words=[]
    for y,name,nums,final in [
        (562,"IO BIMBO ASSI BASKET BRINDISI",[13,31,22,29],95),
        (671,"A.POL.DILAURORA BRINDISI",[24,13,14,13],64),
        (1041,"ASD POLISPORTIVA MANDURIA",[12,12,17,12],53),
        (1151,"SENSI PALLACANESTRO L.",[14,11,17,17],59),
    ]:
        for i,word in enumerate(name.split()):
            token(143+i*57,y-18,word)
        for x,value in zip((422,462,503,543),nums):
            token(x,y+17,value)
        token(642,y,final)
    results=_mobile(mobile,words,words,g2,"mobile.webp",a2)
    assert len(results)==2,results
    assert all(r["Importa"] for r in results),results
    assert results[1]["Q2_T"]==11,results
    return True


if __name__=="__main__":
    assert test_v413()
    print("Sofascore OCR v41.3: checks OK")

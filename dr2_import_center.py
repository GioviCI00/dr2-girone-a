"""Import Center per DR2 Puglia.

FIP Stats: lettura locale di screenshot, set statistico ridotto.
Basketball Stats Assistant: lettura locale di PDF raster, set completo.
L'OCR produce una PROPOSTA DA VERIFICARE, non dati certificati.
Questo modulo non scrive sui file JSON e non comunica con servizi OCR esterni.
"""
from __future__ import annotations

from io import BytesIO
import hashlib
import math
import re
import unicodedata
from typing import Any

import pandas as pd
import streamlit as st

# Dipendenze opzionali: se non installate, l'app originale deve rimanere utilizzabile.
try:
    import cv2
    import numpy as np
    from PIL import Image, ImageOps, ImageEnhance
    import pytesseract
    from pytesseract import Output
    import fitz
    IMPORT_READY = True
    IMPORT_ERROR = ""
except ImportError as exc:
    IMPORT_READY = False
    IMPORT_ERROR = str(exc)

COMMON_FIELDS = ["NUM", "Giocatore", "SF", "MIN", "PUN", "TL_R", "TL_T", "2PT_R", "3PT_R", "F_C", "PM"]
FULL_FIELDS = ["2PT_T", "3PT_T", "F_S", "RIM_O", "RIM_D", "ST_D", "ST_S", "PAL_P", "PAL_R", "ASS", "EFF"]
ALL_FIELDS = COMMON_FIELDS + FULL_FIELDS
STAT_FIELD_MAP = {
    "PTS": "PUN", "MIN": "MIN", "3PM": "3PT_R", "3PA": "3PT_T",
    "2PM": "2PT_R", "2PA": "2PT_T", "FTM": "TL_R", "FTA": "TL_T",
    "OREB": "RIM_O", "DREB": "RIM_D", "AST": "ASS", "TOV": "PAL_P",
    "STL": "PAL_R", "BLK": "ST_D", "SR": "ST_S", "PF": "F_C",
    "PFD": "F_S", "EFF": "EFF", "+/-": "PM",
}


def _image(blob: bytes) -> "Image.Image":
    im = Image.open(BytesIO(blob))
    return ImageOps.exif_transpose(im).convert("RGB")


def _ocr(im: "Image.Image", psm: int = 11) -> list[dict]:
    """Una singola lettura OCR per immagine; risultati con coordinate e confidenza."""
    data = pytesseract.image_to_data(im, lang="eng", config=f"--psm {psm}", output_type=Output.DICT)
    results = []
    for i, word in enumerate(data["text"]):
        word = str(word).strip()
        if not word:
            continue
        try:
            conf = float(data["conf"][i])
        except (ValueError, TypeError):
            conf = -1
        if conf < 12:
            continue
        x = int(data["left"][i]); y = int(data["top"][i])
        w = int(data["width"][i]); h = int(data["height"][i])
        results.append({"text": word, "x": x + w / 2, "y": y + h / 2,
                        "left": x, "top": y, "width": w, "height": h, "conf": conf})
    return results


def _number(text: Any, allow_negative: bool = False) -> int | None:
    """Non sostituire arbitrariamente celle illeggibili con zero."""
    raw = str(text or "").strip().replace("−", "-").replace("–", "-")
    raw = raw.replace("O", "0").replace("o", "0").replace("I", "1").replace("l", "1")
    if raw in ("i)", "1)", "()", "oO", "O)", "i+)", "0)", "1}", "i}", "1°)"):
        return 0
    raw = raw.rstrip(".,;:|")
    if not re.fullmatch(r"-?\d{1,3}", raw):
        return None
    try:
        value = int(raw)
        return value if (allow_negative or value >= 0) else None
    except ValueError:
        return None


def _minutes(text: Any) -> str:
    raw = str(text or "").strip().replace(".", ":")
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", raw)
    if not match or int(match.group(2)) >= 60:
        return ""
    return f"{int(match.group(1)):02d}:{match.group(2)}"


def _ratio(text: str) -> tuple[int | None, int | None]:
    raw = str(text or "").strip().replace("|", "/")
    match = re.search(r"(\d{1,2})\s*/\s*(\d{1,2})", raw)
    if match:
        return int(match.group(1)), int(match.group(2))
    return None, None


def _words_for_cell(tokens: list[dict], y: float, left: float, right: float, tolerance: float) -> str:
    matched = [t for t in tokens if left <= t["x"] < right and abs(t["y"] - y) < tolerance]
    return " ".join(t["text"] for t in sorted(matched, key=lambda a: (a["top"], a["x"]))).strip()


def _screenshot_badges(im: "Image.Image") -> list[tuple[int, float]]:
    img = np.asarray(im)
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    blue = cv2.inRange(hsv, (99, 80, 80), (137, 255, 255))
    orange = cv2.inRange(hsv, (4, 90, 90), (33, 255, 255))
    mask = blue | orange
    n, labels, stats, centers = cv2.connectedComponentsWithStats(mask)
    out = []
    for i in range(1, n):
        x, y, w, h, area = (int(v) for v in stats[i])
        if (x < im.width * 0.18 and y > im.height * 0.28
                and 0.027 * im.width < w < 0.11 * im.width
                and 0.020 * im.height < h < 0.08 * im.height and area > 240):
            out.append((y, float(centers[i][1])))
    return sorted(out, key=lambda a: a[1])


def _badge_numbers(im: "Image.Image", badges: list[tuple[int,float]]) -> list[int | None]:
    """Legge tutte le maglie in un solo passaggio OCR su un collage di caratteri."""
    if not badges:
        return []
    a=np.asarray(im)
    step=94
    montage=Image.new('RGB',(140,len(badges)*step),'white')
    for i,(_,center_y) in enumerate(badges):
        y=max(0,int(center_y-23)); x=int(im.width*44/726)
        crop=a[y:min(im.height,y+46),x:min(im.width,x+46)]
        if crop.size==0:continue
        bright=(np.min(crop,axis=2)>168) & ((np.max(crop,axis=2)-np.min(crop,axis=2))<75)
        glyph=np.full(crop.shape[:2],255,dtype=np.uint8)
        glyph[bright]=0
        tile=Image.fromarray(glyph).resize((92,92))
        montage.paste(tile,(16,i*step))
    raw = pytesseract.image_to_data(montage,lang='eng',
        config='--psm 6 -c tessedit_char_whitelist=0123456789',output_type=Output.DICT)
    tokens=[]
    for i,word in enumerate(raw['text']):
        txt=str(word).strip()
        if txt and re.fullmatch(r'\d{1,2}',txt):
            tokens.append({'text':txt,'y':int(raw['top'][i])+int(raw['height'][i])/2,
                           'conf':float(raw['conf'][i])})
    nums=[]
    for i in range(len(badges)):
        vals=[t for t in tokens if abs(t['y']-(i*step+46))<40]
        vals=sorted(vals,key=lambda t:t['conf'],reverse=True)
        num=None
        for tok in vals:
            if re.fullmatch(r'\d{1,2}',tok['text']):
                num=int(tok['text']);break
        nums.append(num)
    return nums


def _screenshot_green(im: "Image.Image", y: float) -> bool:
    a = np.asarray(im)
    h, w = a.shape[:2]
    y0, y1 = max(0, int(y)-13), min(h, int(y)+13)
    x0, x1 = int(w*.009), int(w*.053)
    patch = a[y0:y1, x0:x1].astype(int)
    if patch.size == 0:
        return False
    green = (patch[:,:,1] >= 100) & (patch[:,:,1] > patch[:,:,0]*1.45) & (patch[:,:,1] > patch[:,:,2]*1.08)
    return int(green.sum()) >= 12


def _pm_sign_from_pixels(im: "Image.Image", y: float) -> bool:
    """Minus standalone: l'OCR spesso legge 7 al posto di -7."""
    arr=np.asarray(im.convert('L'))
    h,w=arr.shape
    scale=w/726.0
    x0=int(659*scale); x1=int(674*scale)
    y0=max(0,int(y-13*scale));y1=min(h,int(y+13*scale))
    if y0>=y1 or x0>=x1:return False
    mask=(arr[y0:y1,x0:x1]<115).astype('uint8')
    n,_,boxes,_=cv2.connectedComponentsWithStats(mask)
    for i in range(1,n):
        x,yy,ww,hh,area=boxes[i]
        if 5*scale<=ww<=11*scale and 1<=hh<=4*scale and area>=4:
            return True
    return False


def parse_fip_screenshot(blob: bytes, kind: str) -> dict:
    """kind = 'base' (MIN/PT/TL) oppure 'extra' (2PT/3PT/FF/+/-)."""
    im = _image(blob)
    badges = _screenshot_badges(im)
    tokens = _ocr(im, 11)  # OCR nomi/etichette
    # OCR separato della sola tabella numerica: i numeri isolati non sono
    # segmentati correttamente dalla modalità testo libero.
    cutoff_y = int(im.height * 590 / 1600)
    cutoff_x = int(im.width * 370 / 726)
    numeric_tokens = _ocr(im.crop((cutoff_x,cutoff_y,im.width,im.height)), 6)
    for t in numeric_tokens:
        t['x'] += cutoff_x; t['y'] += cutoff_y
    warnings = []
    jersey_numbers = _badge_numbers(im,badges)
    if not badges:
        return {"rows": [], "warnings": ["Nessun numero di maglia individuato: controlla lo screenshot FIP Stats."]}
    width = im.width
    result = []
    for i, (_, y) in enumerate(badges):
        scale = width / 726.0
        # Nome spezzato su due righe: la stessa finestra comprende entrambe.
        name_t = [t for t in tokens if 104*scale < t["x"] < 354*scale and abs(t["y"] - y) < 34*scale]
        name = " ".join(t["text"] for t in sorted(name_t, key=lambda t: (t["top"] // max(1,int(15*scale)), t["x"])))
        name = re.sub(r"\s+", " ", name).strip(" |,.-")
        if not name or not any(c.isalpha() for c in name):
            name = ""
            warnings.append(f"Riga {i+1}: nome non riconosciuto.")
        # Il numero della maglia a volte non è letto dall'OCR su sfondo colorato;
        # in quel caso rimane vuoto (verrà richiesto all'utente).
        badge_tokens = [t for t in tokens if 50*scale <= t["x"] <= 82*scale and abs(t["y"]-y) < 14*scale and t["conf"] >= 65]
        badge_num = jersey_numbers[i] if i < len(jersey_numbers) else None
        for tok in badge_tokens:
            v = _number(tok["text"])
            if badge_num is None and v is not None and v <= 99:
                badge_num = v; break
        row: dict[str, Any] = {"_riga": i, "NUM": badge_num, "Giocatore": name,
                               "SF": _screenshot_green(im, y)}
        if kind == "base":
            bounds = [368, 467, 553, 655, 726]
            fields = ["MIN", "PUN", "TL", "%TL"]
        else:
            bounds = [368, 445, 539, 628, 726]
            fields = ["2PT_R", "3PT_R", "F_C", "PM"]
        for col_idx, fld in enumerate(fields):
            content = _words_for_cell(numeric_tokens, y, bounds[col_idx]*scale,
                                      bounds[col_idx+1]*scale, 22*scale)
            if fld == "MIN":
                row[fld] = _minutes(content)
            elif fld == "TL":
                a,b = _ratio(content); row["TL_R"] = a; row["TL_T"] = b
            elif fld == "%TL":
                continue  # Derivabile dai TL, mai usarla per riempire numeri mancanti.
            else:
                value=_number(content, allow_negative=(fld=="PM"))
                if fld=='PM' and value is not None and value>0 and _pm_sign_from_pixels(im,y):
                    value=-value
                row[fld] = value
        warnings.extend(_complete_scoring(row))
        result.append(row)
    return {"rows": result, "warnings": warnings}


def _norm_name(name: Any) -> str:
    value = unicodedata.normalize("NFKD", str(name or ""))
    return re.sub(r"[^a-z0-9]", "", value.encode("ascii", errors="ignore").decode().lower())


def merge_screenshot_rows(base_parts: list[dict], extra_parts: list[dict]) -> list[dict]:
    """Unisce dati di schermate orizzontali conservando i campi ignoti come null."""
    merged: list[dict] = []
    for parsed in base_parts + extra_parts:
        for row in parsed.get("rows", []):
            num = row.get("NUM"); name = _norm_name(row.get("Giocatore"))
            found = None
            for dest in merged:
                if name and _norm_name(dest.get("Giocatore")) == name:
                    found = dest; break
            if found is None and (not name or any(not _norm_name(d.get('Giocatore')) for d in merged)):
                # In caso di OCR dei nomi mancanti, le due viste usano
                # lo stesso ordinamento: solo fallback per la coppia di screenshot.
                ordinal = row.get("_riga", -1)
                if (num is None or not name) and 0 <= ordinal < len(merged):
                    if merged[ordinal].get("_riga") == ordinal:
                        found = merged[ordinal]
            if found is None:
                found = {"_riga": row.get("_riga", len(merged)), "IMPORT_LEVEL": "reduced"}
                merged.append(found)
            for k,v in row.items():
                if k in ("_riga",):
                    continue
                if k == "Giocatore":
                    if len(str(v or "")) > len(str(found.get(k) or "")):
                        found[k] = v
                elif k == "SF":
                    found[k] = bool(found.get(k,False) or v)
                elif v is not None and v != "":
                    if k!='NUM' or found.get('NUM') is None:
                        found[k] = v
    for row in merged:
        _complete_scoring(row)
    return sorted(merged, key=lambda r: int(r.get("_riga",0)))


def _complete_scoring(row: dict) -> list[str]:
    """Ricostruisce solo singoli valori deducibili ESATTAMENTE dall'identità punti."""
    keys=['PUN','2PT_R','3PT_R','TL_R']
    values=[row.get(x) for x in keys]
    missing=[i for i,v in enumerate(values) if v is None]
    if len(missing)!=1:
        return []
    idx=missing[0]
    pts,two,three,ft=values
    inferred=None
    if idx==0: inferred=two*2+three*3+ft
    elif idx==1 and (pts-3*three-ft)%2==0: inferred=(pts-3*three-ft)//2
    elif idx==2 and (pts-2*two-ft)%3==0: inferred=(pts-2*two-ft)//3
    elif idx==3: inferred=pts-2*two-3*three
    if inferred is not None and 0<=inferred<=150:
        row[keys[idx]]=inferred
        return [f"{row.get('Giocatore','?')}: {keys[idx]}={inferred} ricavato dall'identità dei punti (verificare)."]
    return []


def _pdf_page_image(doc: Any, page_idx: int) -> "Image.Image":
    pg = doc.load_page(page_idx)
    pix = pg.get_pixmap(matrix=fitz.Matrix(2.4,2.4), colorspace=fitz.csRGB, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

# Posizioni dei campi nel PDF Basketball Stats Assistant 842x595, come renderizzato a 2.4x.
# Nel caso di cambio layout i campi illeggibili vengono lasciati vuoti e segnalati.
_PDF_COLUMNS = {
    "NUM": 105, "MIN":375, "PUN":439, "FGM":494, "FGA":551,
    "FG%":621, "3PT_R":692, "3PT_T":747, "3P%":813,
    "2PT_R":883, "2PT_T":941, "2P%":1009,
    "TL_R":1081, "TL_T":1136, "FT%":1206,
    "RIM_O":1277, "RIM_D":1342, "REB":1401,
    "ASS":1454, "PAL_P":1508, "PAL_R":1561,
    "ST_D":1612, "ST_S":1668, "F_C":1707, "F_S":1762,
    "PIR":1811, "EFF":1864, "PM":1917
}
_PDF_ORDER = list(_PDF_COLUMNS.keys())


def parse_pdf_table(img: "Image.Image", tokens: list[dict], fallback: list[dict] | None = None) -> dict:
    sx = img.width / 2021.0; sy = img.height / 1428.0
    fallback = fallback or []
    all_tokens = tokens + fallback
    # La tabella ha una colonna MIN a x=375, una riga di intestazione e uno spazio fisso.
    candidates = sorted({round(t["y"] / sy) for t in all_tokens
                         if 347*sx <= t["x"] <= 408*sx and 197*sy <= t["y"] <= 840*sy
                         and _minutes(t["text"])})
    if len(candidates)<5:
        return {"rows": [], "warnings": ["Formato tabella PDF non riconosciuto: controlla il documento."]}
    first = candidates[0]
    last_names = [round(t['y']/sy) for t in all_tokens if 140*sx <= t['x'] <= 334*sx
                  and first <= t['y']/sy < 848]
    last_badges = [round(t['y']/sy) for t in all_tokens if 90*sx<=t['x']<=127*sx
                   and first<=t['y']/sy<847 and _number(t['text']) is not None]
    last = max(max(candidates),max(last_names) if last_names else 0,max(last_badges) if last_badges else 0)
    rows_y = [first + round(55.35*k) for k in range(min(20,1+round((last-first)/55.35)))]
    warnings = []
    if len(rows_y) != len(candidates):
        warnings.append(f"MIN rilevato per {len(candidates)} di {len(rows_y)} righe: controlla i minuti.")
    rows = []
    for idx, yy in enumerate(rows_y):
        y = yy * sy
        name_tokens = [t for t in tokens if 142*sx < t["x"] < 336*sx and abs(t["y"]-y)<17*sy]
        name = " ".join(t["text"] for t in sorted(name_tokens,key=lambda z:z["x"]))
        name = re.sub(r"^[*\s]+", "", name).strip()
        alternative_name_tokens = [t for t in fallback if 142*sx < t["x"] < 336*sx and abs(t["y"]-y)<17*sy]
        alternative_name = " ".join(t["text"] for t in sorted(alternative_name_tokens,key=lambda z:z["x"]))
        alternative_name = re.sub(r"^[*\s]+", "", alternative_name).strip()
        if len(alternative_name)>len(name) and len(alternative_name)<65:
            name=alternative_name
        sf = any("*" in t["text"] for t in name_tokens)
        if not name:
            warnings.append(f"Giocatore PDF riga {idx+1}: nome non riconosciuto.")
        record = {"Giocatore":name, "SF":sf, "IMPORT_LEVEL":"full"}
        for col, cx in _PDF_COLUMNS.items():
            if col in ("FG%","3P%","2P%","FT%","FGM","FGA","REB","PIR"):
                continue  # Campi ridondanti o non rappresentati nel database attuale.
            centers = sorted(_PDF_COLUMNS.values())
            j = centers.index(cx)
            before = (centers[j-1]+cx)/2 if j else cx-25
            after = (centers[j+1]+cx)/2 if j+1<len(centers) else cx+26
            if col=='NUM':before,after=80,133
            if col=='MIN':before,after=339,415
            txt = _words_for_cell(tokens,y,before*sx,after*sx,18*sy)
            alt_txt = _words_for_cell(fallback,y,before*sx,after*sx,18*sy)
            if col=="MIN":
                record[col] = _minutes(txt) or _minutes(alt_txt)
            else:
                value=_number(txt, allow_negative=(col=="PM"))
                if value is None:
                    value=_number(alt_txt, allow_negative=(col=="PM"))
                record[col] = value
        warnings.extend(_complete_scoring(record))
        rows.append(record)
    return {"rows":rows,"warnings":warnings}


def parse_pdf_general(tokens: list[dict], im: "Image.Image") -> dict:
    sx=im.width/2021; sy=im.height/1428
    # Righe punti, non la successiva tabella dei possessi.
    ys=[235*sy,314*sy]; xcs=[978,1094,1210,1331,1474]
    parsed=[]
    for y in ys:
        vals=[]
        for x in xcs:
            text = _words_for_cell(tokens,y,(x-45)*sx,(x+45)*sx,28*sy)
            vals.append(_number(text))
        parsed.append(vals)
    return {"quarters_home":parsed[0][:4], "quarters_away":parsed[1][:4],
            "Punti_Casa":parsed[0][4], "Punti_Trasferta":parsed[1][4]}


def parse_pdf_report(blob: bytes) -> dict:
    """Esamina esclusivamente p. 4-6 del report Basketball Stats Assistant."""
    doc = fitz.open(stream=blob,filetype="pdf")
    if len(doc)<6:
        raise ValueError("Report troppo corto: previsto PDF Basketball Stats Assistant di almeno 6 pagine.")
    images = [_pdf_page_image(doc,i) for i in (3,4,5)]
    tokens = [_ocr(images[0],6)]
    fallback = [None]
    for im in images[1:]:
        tokens.append(_ocr(im,6))
        # Seconda lettura di backup SOLO della tabella, per recuperare nomi e
        # celle isolate persi dalla segmentazione dell'intera pagina.
        x0,y0=round(im.width*80/2021),round(im.height*175/1428)
        x1,y1=round(im.width*1950/2021),round(im.height*850/1428)
        items=_ocr(im.crop((x0,y0,x1,y1)),6)
        for item in items:
            item['x']+=x0;item['y']+=y0
        fallback.append(items)
    general=parse_pdf_general(tokens[0],images[0])
    home=parse_pdf_table(images[1],tokens[1],fallback[1]);away=parse_pdf_table(images[2],tokens[2],fallback[2])
    return {"general":general,"home":home,"away":away,
            "warnings": ["I PDF di questo formato sono raster: verificare ogni colonna OCR prima di salvare."]}


def parse_fip_recap(blob: bytes) -> dict:
    im=_image(blob); tokens=_ocr(im,11); sx=im.width/726; sy=im.height/1600
    # Ancore visive della schermata RECAP FIP Stats 726x1600.
    scores=[]
    for x in [303,423]:
        word=_words_for_cell(tokens,405*sy,(x-52)*sx,(x+52)*sx,45*sy)
        scores.append(_number(word))
    qh=[]; qa=[]
    for x in [236,321,405,490]:
        qh.append(_number(_words_for_cell(tokens,592*sy,(x-27)*sx,(x+27)*sx,13*sy)))
        qa.append(_number(_words_for_cell(tokens,622*sy,(x-27)*sx,(x+27)*sx,13*sy)))
    return {"Punti_Casa":scores[0], "Punti_Trasferta":scores[1], "quarters_home":qh, "quarters_away":qa}


def _validations(rows: list[dict], level: str, expected_pts: int | None) -> list[str]:
    problems=[]; used=set()
    for i,r in enumerate(rows):
        name=str(r.get("Giocatore") or "").strip()
        if not name: problems.append(f"Riga {i+1}: giocatore senza nome.")
        k=_norm_name(name)
        if k and k in used: problems.append(f"Giocatore duplicato: {name}.")
        used.add(k)
        fields=["PUN","TL_R","TL_T","2PT_R","3PT_R","F_C","PM"]
        if level=="full": fields += FULL_FIELDS
        for col in fields:
            if pd.isna(r.get(col)) or r.get(col) in (None,""):
                problems.append(f"{name or 'Riga '+str(i+1)}: {col} non letto.")
        if r.get('NUM') is None or pd.isna(r.get('NUM')):
            problems.append(f"{name or 'Riga '+str(i+1)}: numero maglia da verificare.")
        if not _minutes(r.get('MIN')):
            problems.append(f"{name or 'Riga '+str(i+1)}: minuti da verificare.")
        def iv(k):
            try:return int(float(r[k]))
            except (ValueError,TypeError,KeyError):return None
        p, two, three, fr, ft=map(iv,["PUN","2PT_R","3PT_R","TL_R","TL_T"])
        if None not in (p,two,three,fr):
            if p != 2*two + 3*three + fr:
                problems.append(f"{name}: {p} punti, ma {two}x2 + {three}x3 + {fr} TL = {2*two+3*three+fr}.")
        if fr is not None and ft is not None and fr>ft:
            problems.append(f"{name}: TL segnati maggiori dei tentati.")
        if level=="full":
            for m,t in (("2PT_R","2PT_T"),("3PT_R","3PT_T")):
                a,b=iv(m),iv(t)
                if a is not None and b is not None and a>b:
                    problems.append(f"{name}: {m} maggiore dei tentativi {t}.")
            for fld,limit in (("PAL_R",10),("RIM_O",20),("ASS",18),("ST_D",10),("ST_S",10),("F_C",6),("F_S",12)):
                val=iv(fld)
                if val is not None and val>limit:
                    problems.append(f"{name}: {fld}={val} valore anomalo, verificare con il PDF.")
    if expected_pts is not None and rows:
        vals=pd.to_numeric(pd.Series([r.get("PUN") for r in rows]),errors="coerce")
        if vals.notna().all() and int(vals.sum())!=int(expected_pts):
            problems.append(f"Somma punti giocatori {int(vals.sum())} diversa dal risultato {expected_pts}.")
    return problems


def _editor_data(rows: list[dict], level: str) -> pd.DataFrame:
    cols=COMMON_FIELDS + (FULL_FIELDS if level=="full" else [])
    return pd.DataFrame([{k:r.get(k) for k in cols} for r in rows],columns=cols)


def _clean_rows(df: pd.DataFrame, level: str) -> list[dict]:
    rows=[]
    for rec in df.to_dict('records'):
        raw_name=rec.get('Giocatore')
        if pd.isna(raw_name):raw_name=''
        if not str(raw_name or '').strip() and pd.isna(rec.get('NUM')):
            continue
        r={}
        for field in (COMMON_FIELDS+(FULL_FIELDS if level=='full' else [])):
            v=rec.get(field)
            if isinstance(v,float) and math.isnan(v): v=None
            if field == 'Giocatore': r[field]=str(v or '').strip()
            elif field=='MIN': r[field]=_minutes(v) or str(v or '').strip()
            elif field=='SF': r[field]=bool(v) if v is not None else False
            elif field=='NUM':
                try:r[field]=int(float(v)) if v not in (None,'') else None
                except (ValueError,TypeError):r[field]=None
            else:
                try:r[field]=int(float(v)) if v not in (None,'') else None
                except (ValueError,TypeError):r[field]=None
        r['IMPORT_LEVEL']=level
        rows.append(r)
    return rows


def _for_store(rows: list[dict],level:str)->list[dict]:
    result=[]
    for x in rows:
        row={k:x.get(k,0) for k in COMMON_FIELDS+FULL_FIELDS}
        row['NUM']=x.get('NUM')
        row['Giocatore']=x['Giocatore']
        row['MIN']=x.get('MIN') or '00:00'
        row['SF']=bool(x.get('SF'))
        for f in COMMON_FIELDS+FULL_FIELDS:
            if f not in ('Giocatore','NUM','SF','MIN'):
                row[f]=int(row.get(f) or 0)
        row['IMPORT_LEVEL']=level
        result.append(row)
    return result


def render_import_center(games_df:pd.DataFrame, get_detail, save_detail, save_override, save_structured=None)->None:
    """Da chiamare SOLO dopo l'autenticazione staff; non esegue salvataggi da solo."""
    st.markdown('### 📥 DR2 Import Center')
    st.caption('CSV strutturato o OCR locale • importazione solo dopo controllo')
    csv_mode = 'CSV / Boxscore Basketball Stats Assistant (completo)'
    modes = ['Screenshot FIP Stats (ridotto)', 'PDF Basketball Stats Assistant (completo)']
    if save_structured is not None:
        modes.append(csv_mode)
    mode=st.radio('Origine dei dati', modes,horizontal=True,key='dr2_ic_mode')
    if mode != csv_mode:
        if not IMPORT_READY:
            st.error("Import Center: installa le dipendenze OCR/PDF. Dettaglio: " + IMPORT_ERROR)
            return
        try:
            pytesseract.get_tesseract_version()
        except Exception as exc:
            st.error(f"Motore Tesseract non disponibile sul server: {exc}. Installa packages.txt.")
            return
    gr=st.selectbox('Girone', ['Girone A','Girone B','Girone C'],key='dr2_ic_girone')
    filtered=games_df[games_df['Girone']==gr].sort_values(by=['Giornata','ID_Partita'])
    if mode == csv_mode:
        # Le statistiche complete sono disponibili soltanto per le gare Toritto.
        filtered=filtered[filtered['Casa'].astype(str).str.contains('TORITTO',case=False,regex=False)
                          | filtered['Trasferta'].astype(str).str.contains('TORITTO',case=False,regex=False)]
        st.caption('Modalità completa: partite dell’A.G.S.D. Toritto.')
    opts={f"G{int(r.Giornata):02d} • {r.Casa} vs {r.Trasferta}":str(r.ID_Partita) for r in filtered.itertuples(index=False)}
    if not opts:
        st.info('Nessuna partita disponibile.'); return
    label=st.selectbox('Seleziona partita',list(opts),key='dr2_ic_match')
    mid=opts[label]; row=filtered[filtered['ID_Partita'].astype(str)==mid].iloc[0]
    st.caption(f"**Casa:** {row['Casa']}  |  **Ospite:** {row['Trasferta']}")
    if mode == csv_mode:
        from dr2_structured_import import render_structured_import
        render_structured_import(row, get_detail, save_structured)
        return
    level='full' if mode.startswith('PDF') else 'reduced'
    skey='dr2_import_state_'+mid+'_'+level
    state=st.session_state.setdefault(skey,{'home':None,'away':None,'general':None,'confirmed':{},'warnings':[]})
    existing=get_detail(mid)
    if state['general'] is None:
        state['general']={'Punti_Casa': int(row['Punti_Casa']), 'Punti_Trasferta':int(row['Punti_Trasferta']),
            'quarters_home':list(existing.get('quarters_home',[0]*4)), 'quarters_away':list(existing.get('quarters_away',[0]*4))}
    if level=='full':
        pdf_file=st.file_uploader('Referto PDF completo (17 pagine o analogo)',type=['pdf'],key='dr2_ic_pdf_'+mid)
        if st.button('🔎 Analizza PDF locale',key='dr2_ic_pdf_run_'+mid,disabled=pdf_file is None):
            try:
                data=parse_pdf_report(pdf_file.getvalue())
                state['home']=data['home']['rows'];state['away']=data['away']['rows'];state['general']=data['general']
                state['warnings']=data['warnings']+data['home']['warnings']+data['away']['warnings']
                state['confirmed']={}
                for side in ('home','away'):
                    st.session_state.pop('dr2_ic_editor_'+side+'_'+mid+'_'+level,None)
                st.success('PDF analizzato. Controlla e conferma ogni sezione prima di salvare.')
            except Exception as e:
                st.error(f"Impossibile elaborare il PDF: {e}")
    t1,t2,t3=st.tabs(['🏠 Squadra casa', '✈️ Squadra ospite', '📋 Generale'])
    for side,tab,team in [('home',t1,str(row['Casa'])),('away',t2,str(row['Trasferta']))]:
        with tab:
            st.markdown(f'**{team}**')
            if level=='reduced':
                st.caption('FIP Stats riporta 2PT e 3PT solo realizzati: i tentativi e le percentuali non saranno inventati. Verifica gli eventuali valori derivati dal punteggio.')
                fbase=st.file_uploader('Schermate MIN · PT · TL (anche più schermate verticali)',type=['png','jpg','jpeg','webp'],accept_multiple_files=True,key='dr2_ic_'+side+'_base_'+mid)
                fextra=st.file_uploader('Schermate 2PT · 3PT · FF · +/-',type=['png','jpg','jpeg','webp'],accept_multiple_files=True,key='dr2_ic_'+side+'_extra_'+mid)
                if st.button('🔎 Riconosci statistiche',key='dr2_ic_extract_'+side+'_'+mid,disabled=not (fbase or fextra)):
                    try:
                        parts1=[parse_fip_screenshot(f.getvalue(),'base') for f in (fbase or [])]
                        parts2=[parse_fip_screenshot(f.getvalue(),'extra') for f in (fextra or [])]
                        state[side]=merge_screenshot_rows(parts1,parts2)
                        state['confirmed'].pop(side,None)
                        st.session_state.pop('dr2_ic_editor_'+side+'_'+mid+'_'+level,None)
                        state['warnings'] += [w for p in (parts1+parts2) for w in p.get('warnings',[])]
                        st.success(f"Proposta creata per {len(state[side])} giocatori. Verifica prima di confermare.")
                    except Exception as e:
                        st.error(f"OCR screenshot non riuscito: {e}")
            if state[side] is None:
                st.info('Carica e analizza le immagini, oppure il PDF completo.'); continue
            df=_editor_data(state[side],level)
            editor=st.data_editor(df,num_rows='dynamic',hide_index=True,use_container_width=True,
                key='dr2_ic_editor_'+side+'_'+mid+'_'+level,
                column_config={'SF':st.column_config.CheckboxColumn('SF'), 'Giocatore':st.column_config.TextColumn('Giocatore',required=True)})
            checked=_clean_rows(editor,level)
            if state['confirmed'].get(side) and checked != state[side]:
                state['confirmed'].pop(side,None)
                st.info('Hai modificato la tabella: conferma nuovamente questa sezione.')
            expected=state['general'].get('Punti_Casa' if side=='home' else 'Punti_Trasferta')
            issues=_validations(checked,level,expected)
            if issues:
                st.warning(f"{len(issues)} anomalie/letture da controllare.")
                with st.expander('Mostra anomalie'):
                    for issue in issues[:70]: st.write('• '+issue)
            allow=st.checkbox('Ho ricontrollato le anomalie e accetto i dati così come sono',key='dr2_ic_ack_'+side+'_'+mid+'_'+level) if issues else True
            if st.button('✅ Conferma '+('casa' if side=='home' else 'ospite'),key='dr2_ic_confirm_'+side+'_'+mid,disabled=not allow or not checked):
                state[side]=checked
                state['confirmed'][side]=True
                st.success(f"Sezione confermata: {len(checked)} giocatori. Non ancora salvata su GitHub.")
            if state['confirmed'].get(side):st.caption('✅ Sezione confermata (in memoria, non pubblicata)')
    with t3:
        if level=='reduced':
            recap=st.file_uploader('Screenshot RECAP (opzionale: puoi inserire manualmente risultato e parziali)',type=['png','jpg','jpeg','webp'],key='dr2_ic_recap_'+mid)
            if st.button('🔎 Leggi RECAP',disabled=recap is None,key='dr2_ic_recap_run_'+mid):
                try:
                    proposal=parse_fip_recap(recap.getvalue())
                    for key,v in proposal.items():
                        if v is not None:
                            if isinstance(v,list):
                                state['general'][key]=[a if a is not None else b for a,b in zip(v,state['general'].get(key,[0]*4))]
                            else:state['general'][key]=v
                    state['confirmed'].pop('general',None)
                    st.success('RECAP letto. Verifica risultato e parziali.')
                except Exception as e:st.error(f"OCR recap non riuscito: {e}")
        g=state['general'];
        with st.form('dr2_ic_general_form_'+mid+'_'+level):
            c1,c2=st.columns(2)
            with c1:
                home_pts=st.number_input('Punti casa',min_value=0,max_value=250,value=int(g.get('Punti_Casa') or 0),key='dr2_ic_hp_'+mid+'_'+level)
            with c2:
                away_pts=st.number_input('Punti ospite',min_value=0,max_value=250,value=int(g.get('Punti_Trasferta') or 0),key='dr2_ic_ap_'+mid+'_'+level)
            st.caption('Parziali (lascia 0 solo quando il dato è realmente zero o non disponibile).')
            qhs=[];qas=[]
            cols=st.columns(4)
            for i,c in enumerate(cols):
                with c:
                    qhs.append(st.number_input(f'Q{i+1} casa',min_value=0,max_value=80,value=int((g.get('quarters_home') or [0]*4)[i] or 0),key=f'dr2_ic_qh{i}_{mid}_{level}'))
                    qas.append(st.number_input(f'Q{i+1} ospite',min_value=0,max_value=80,value=int((g.get('quarters_away') or [0]*4)[i] or 0),key=f'dr2_ic_qa{i}_{mid}_{level}'))
            confirmed_general=st.form_submit_button('✅ Conferma generale')
        if confirmed_general:
            state['general']={'Punti_Casa':int(home_pts),'Punti_Trasferta':int(away_pts),
                              'quarters_home':list(qhs),'quarters_away':list(qas)}
            state['confirmed']['general']=True
            st.success('Dati generali confermati in memoria.')
        if state['confirmed'].get('general'):st.caption('✅ Sezione generale confermata')
    for w in state.get('warnings',[]):
        if w: st.caption('⚠️ '+str(w))
    st.divider()
    confirmed=state['confirmed']
    st.markdown('**Stato conferme:** '+ ' · '.join(f"{lab}: {'✅' if confirmed.get(k) else '⏳'}" for k,lab in [('home','Casa'),('away','Ospite'),('general','Generale')]))
    all_ready=all(confirmed.get(k) for k in ('home','away','general'))
    if not all_ready:
        st.info('Conferma le tre sezioni prima di applicare i dati alla partita.');return
    g=state['general']; qh=g['quarters_home']; qa=g['quarters_away']
    errors=[]
    if any(v<0 for v in qh+qa):errors.append('Parziali negativi.')
    if sum(qh)>g['Punti_Casa'] or sum(qa)>g['Punti_Trasferta']:
        errors.append('La somma dei parziali supera il punteggio finale.')
    for side in ('home','away'):
        errors.extend(_validations(state[side],level,g['Punti_Casa' if side=='home' else 'Punti_Trasferta']))
    if errors:
        with st.expander(f'⚠️ {len(errors)} controlli ancora da verificare'):
            for item in errors[:80]:st.write('• '+item)
    manual_ok=st.checkbox('Ho verificato i valori e autorizzo la sovrascrittura dei tabellini della partita selezionata.',key='dr2_ic_publish_ack_'+mid+'_'+level)
    blocking = [e for e in errors if (' non letto.' in e or 'senza nome' in e or 'duplicato' in e or 'maggiore' in e or 'punti, ma' in e or 'Somma punti' in e)]
    # Maglie e minuti incerti richiedono revisione esplicita, ma non impediscono di
    # salvare un tabellino corretto nei punti dopo conferma consapevole.
    if blocking:
        st.error(f'{len(blocking)} problemi bloccanti: correggi i valori mancanti o incoerenti prima del salvataggio.')
    if st.button('💾 Salva nel database DR2 Puglia',type='primary',disabled=not manual_ok or bool(blocking),key='dr2_ic_save_'+mid+'_'+level):
        # Nessuna modifica ad altre partite, ordini manuali o rating. Manteniamo il resto dei dettagli.
        old=get_detail(mid)
        payload={**old,'home_players':_for_store(state['home'],level),
                 'away_players':_for_store(state['away'],level),
                 'quarters_home':list(qh),'quarters_away':list(qa),
                 'import_source': 'BSA PDF' if level=='full' else 'FIP Stats screenshot'}
        ok_detail,msg_detail,store=save_detail(mid,payload)
        st.session_state['match_details_store']=store
        # Se il salvataggio dei dettagli non va a buon fine, non aggiorniamo separatamente il risultato.
        if ok_detail:
            ok_score,msg_score,ov=save_override(mid,{'Data':str(row['Data']), 'Stato':'Giocata',
                'Punti_Casa':int(g['Punti_Casa']),'Punti_Trasferta':int(g['Punti_Trasferta'])})
            st.session_state['game_overrides']=ov
            if ok_score:
                st.success('Tabellini e risultato pubblicati su GitHub. Aggiorna la pagina per vedere classifiche e Rating.')
            else:
                st.error('Tabellini pubblicati, ma risultato NON aggiornato: '+msg_score)
        else:
            st.error('Salvataggio permanente non riuscito; nessun risultato aggiornato: '+msg_detail)

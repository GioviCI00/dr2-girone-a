"""DR2 Puglia v49 — Scouting Intelligence / Lettura della partita.

Transparent, deterministic match reading from the site's own results, verified
quarters and existing player box scores. Tactical directions are *questions to
check on video / court*, NOT observed tactics. No fabricated player strengths.
Toritto Full Stats; other group A Basic; groups B/C verified points only.
No writes, no external scraping, no external AI/API calls.
"""
from __future__ import annotations

import html
import math
import statistics
from urllib.parse import quote

import pandas as pd
import streamlit as st
from dr2_player_profile_v48 import collect_catalog, norm

CSS = """
<style>
.si49-hero{margin:16px 0 15px;padding:21px;border-radius:20px;
border:1px solid #335c75;color:#edf7ff;
background:radial-gradient(circle at 90% 5%,rgba(237,195,77,.18),transparent 46%),
linear-gradient(118deg,#142d4a,#0b1c2f)}
.si49-kicker{color:#f7ce73;text-transform:uppercase;font-size:10px;
font-weight:900;letter-spacing:1.55px}
.si49-title{font-size:clamp(23px,3vw,31px);font-weight:950;margin:4px 0}
.si49-sub{font-size:12px;color:#b1cde0;line-height:1.55}
.si49-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:12px 0}
.si49-fact{border:1px solid #2e506c;background:#10273e;border-radius:15px;
padding:14px;color:#eff8ff;min-width:0}
.si49-label{font-size:11px;color:#f0c77b;font-weight:900;letter-spacing:.3px}
.si49-reading{font-size:13px;font-weight:700;line-height:1.6;margin:6px 0;
overflow-wrap:anywhere}
.si49-evidence{color:#a7c8e0;font-size:11px;line-height:1.55}
.si49-player{border:1px solid #34516a;background:linear-gradient(135deg,#102a42,#0e2035);
border-radius:15px;padding:15px;margin-bottom:10px;color:#edf6ff}
.si49-player-title{font-size:16px;font-weight:900;color:#fafcff}
.si49-badge{display:inline-block;font-size:10px;color:#f5db9a;
border:1px solid #856d3b;border-radius:20px;padding:4px 8px;white-space:nowrap}
.si49-plan{padding:13px 15px;margin:9px 0;border:1px solid #38516a;
border-left:3px solid #eabd3e;background:#112940;color:#e9f4fd;border-radius:11px}
.si49-plan-title{font-weight:900;font-size:13px}
.si49-plan-why{font-size:11px;color:#aec9dd;margin-top:5px;line-height:1.5}
@media(max-width:720px){.si49-hero{padding:14px}.si49-grid{grid-template-columns:1fr}}
</style>
"""


def _played(row):
    return str(row.get("Stato","")).strip().casefold()=="giocata"


def _int(value):
    try:
        n=int(value)
        return n if 0<=n<=300 else None
    except (ValueError,TypeError,OverflowError):
        return None


def _team_results(games_df, team):
    played=games_df[
        (games_df["Stato"].astype(str).str.strip().str.casefold()=="giocata")
        & ((games_df["Casa"]==team) | (games_df["Trasferta"]==team))
    ]
    from dr2_decision_lab_v51 import calendar_date
    result=[]
    rows=played.to_dict("records")
    # Prefer actual dates, or nominal round consistently if dates are incomplete.
    if rows and all(calendar_date(g.get("Data")) is not None for g in rows):
        rows.sort(key=lambda g:(calendar_date(g.get("Data")),str(g["ID_Partita"])))
    else:
        rows.sort(key=lambda g:(int(g["Giornata"]),str(g["ID_Partita"])))
    for g in rows:
        home=str(g["Casa"])==team
        scored=_int(g["Punti_Casa"] if home else g["Punti_Trasferta"])
        conceded=_int(g["Punti_Trasferta"] if home else g["Punti_Casa"])
        if scored is None or conceded is None or scored==conceded:
            continue
        result.append({
            "mid":str(g["ID_Partita"]),"round":int(g["Giornata"]),"date":str(g.get("Data","")),
            "scored":scored,"conceded":conceded,"margin":scored-conceded,
            "win":scored>conceded,"home":home,
            "opponent":str(g["Trasferta"] if home else g["Casa"]),
        })
    return result


def _valid_quarters(raw, game, team):
    """Only consistent 4-quarter sides plus independently saved OT totals."""
    if not isinstance(raw,dict):
        return None
    if str(game.get("Stato","")).strip().casefold()!="giocata":
        return None
    qh=raw.get("quarters_home",[])
    qa=raw.get("quarters_away",[])
    if not isinstance(qh,list) or not isinstance(qa,list) or len(qh)!=4 or len(qa)!=4:
        return None
    home=[_int(x) for x in qh]
    away=[_int(x) for x in qa]
    if any(v is None for v in home+away):
        return None
    ot_h=_int(raw.get("ot_home",0) or 0)
    ot_a=_int(raw.get("ot_away",0) or 0)
    score_h=_int(game.get("Punti_Casa"))
    score_a=_int(game.get("Punti_Trasferta"))
    if None in (ot_h,ot_a,score_h,score_a):
        return None
    if sum(home)+ot_h!=score_h or sum(away)+ot_a!=score_a:
        return None
    if not any(home+away):
        return None
    is_home=str(game["Casa"])==team
    return (home,away) if is_home else (away,home)


def team_profile(games_df, team, details):
    """Independent sample/coverage accounting. Never rely on missing = zero."""
    records=_team_results(games_df,team)
    if not records:
        return {
            "team":team,"n":0,"pf":None,"pa":None,"margin":None,
            "last5":None,"last5_n":0,"win_rate":None,"home":[],
            "away":[],"records":[],"q_sample":0,"q_pf":None,"q_pa":None,
            "q_diff":None,
        }
    n=len(records)
    quarters=[]
    games={
        str(g["ID_Partita"]):g for g in games_df.to_dict("records")
    }
    for result in records:
        game=games[result["mid"]]
        parsed=_valid_quarters(details.get(result["mid"],{}),game,team)
        if parsed is not None:
            quarters.append(parsed)
    def average(values):
        return sum(values)/len(values) if values else None
    scored=[r["scored"] for r in records]
    conceded=[r["conceded"] for r in records]
    last=records[-5:]
    q_pf=[average([one[i] for one,two in quarters]) for i in range(4)] if quarters else None
    q_pa=[average([two[i] for one,two in quarters]) for i in range(4)] if quarters else None
    return {
        "team":team,"n":n,"pf":average(scored),"pa":average(conceded),
        "margin":average([r["margin"] for r in records]),
        "last5":average([r["margin"] for r in last]),"last5_n":len(last),
        "win_rate":sum(int(r["win"]) for r in records)/n,
        "home":[r for r in records if r["home"]],
        "away":[r for r in records if not r["home"]],
        "records":records,"q_sample":len(quarters),
        "q_pf":q_pf,"q_pa":q_pa,
        "q_diff":[q_pf[i]-q_pa[i] for i in range(4)] if quarters else None,
    }


def _label_n(n):
    return f"{n} gara" if n==1 else f"{n} gare"


def _fact(label,reading,evidence):
    return {"label":label,"reading":reading,"evidence":evidence}


def _plan(title,why):
    return {"title":title,"why":why}


def _pre_match(games_df,toritto,opponent):
    subset=games_df[
        games_df["Stato"].astype(str).str.strip().str.casefold().ne("giocata")
        & (
            ((games_df["Casa"]==toritto) & (games_df["Trasferta"]==opponent))
            | ((games_df["Casa"]==opponent) & (games_df["Trasferta"]==toritto))
        )
    ]
    from dr2_decision_lab_v51 import pending_games
    rows=pending_games(subset)
    return rows[0] if rows else None


def _supplement_points_from_existing_bc_reports(
    games_df, opponent, details, scorers, catalog
):
    """Use ONLY verified point totals from historical B/C boxscores already stored.

    A legacy raw B/C roster is an alternate POINTS source, not a basis for
    inferring technical statistics. It is ignored if the scorer-only archive
    already has that team side. Match scores must be finalized and exact.
    """
    for game in games_df.to_dict("records"):
        if (not _played(game) or
                str(game.get("Girone","")) not in ("Girone B","Girone C")):
            continue
        mid=str(game["ID_Partita"])
        home=str(game["Casa"])==opponent
        away=str(game["Trasferta"])==opponent
        if not (home or away):
            continue
        side="home" if home else "away"
        from_scoring=scorers.get(mid,{})
        if isinstance(from_scoring,dict) and from_scoring.get(side):
            # This side is governed by the verified primary points archive.
            continue
        raw=details.get(mid,{})
        roster=(raw.get("home_players" if home else "away_players",[])
                if isinstance(raw,dict) else [])
        if not isinstance(roster,list) or not roster:
            continue
        expected=_int(game["Punti_Casa"] if home else game["Punti_Trasferta"])
        if expected is None:
            continue
        normalized=[]
        seen=set()
        for p in roster:
            if not isinstance(p,dict):
                normalized=[]
                break
            name=str(p.get("Giocatore","") or "").strip()
            n=norm(name)
            points=_int(p.get("PUN"))
            if not name or not n or n in seen or points is None:
                normalized=[]
                break
            seen.add(n)
            normalized.append((name,n,points))
        if not normalized or sum(p for _,_,p in normalized)!=expected:
            continue
        for name,n,points in normalized:
            # Positive point production is an objective signal; zero-point
            # old rosters do NOT certify an appearance.
            if points==0 or "(n.e.)" in n:
                continue
            key=(opponent,n)
            entry=catalog.setdefault(key,{
                "player":name,"team":opponent,"group":str(game["Girone"]),
                "level":"points","jersey":None,"games":[],
            })
            if any(g["id"]==mid for g in entry["games"]):
                continue
            entry["games"].append({
                "id":mid,"round":int(game["Giornata"]),
                "pts":points,"team_score":expected,
            })
    for (team,_),entry in catalog.items():
        if team==opponent:
            entry["games"].sort(key=lambda g:(g["round"],g["id"]))


def player_watchlist(games_df, opponent, details, scorers, minimum=1):
    """Player strengths are only scoring/production profiles, never tactical skills."""
    catalog=collect_catalog(games_df,details,scorers)
    _supplement_points_from_existing_bc_reports(
        games_df,opponent,details,scorers,catalog
    )
    players=[v for (team,_),v in catalog.items()
             if team==opponent and len(v["games"])>=minimum]
    watched=[]
    for info in players:
        logs=info["games"]
        n=len(logs)
        total=sum(int(g["pts"]) for g in logs)
        scored_average=total/n
        share=100*total/sum(g["team_score"] for g in logs) if logs else 0
        points=[int(g["pts"]) for g in logs]
        full=info["level"]!="points"
        evidence=[]
        evidence.append(
            f"{scored_average:.1f} punti per tabellino in {n} gare censite "
            f"({total} punti totali registrati)"
        )
        if share>=23 and n>=2:
            evidence.append(
                f"Incide per {share:.0f}% dei punti della squadra "
                "nelle gare in cui compare"
            )
        if full:
            made3=[g["r3"] for g in logs if g["r3"] is not None]
            made2=[g["r2"] for g in logs if g["r2"] is not None]
            fta=[g["tlt"] for g in logs if g["tlt"] is not None]
            if len(made3)>=2 and sum(made3)/len(made3)>=1.5:
                evidence.append(
                    f"Da tre: {sum(made3)/len(made3):.1f} canestri realizzati "
                    f"per gara censita ({len(made3)} gare); "
                    "percentuale da tre non calcolabile per l'avversaria"
                )
            if len(made2)>=2 and sum(made2)/len(made2)>=3:
                evidence.append(
                    f"Da due: {sum(made2)/len(made2):.1f} canestri realizzati "
                    f"per gara censita ({len(made2)} gare)"
                )
            if len(fta)>=2 and sum(fta)/len(fta)>=4:
                evidence.append(
                    f"Lunetta: {sum(fta)/len(fta):.1f} liberi tentati "
                    f"per gara censita ({len(fta)} gare)"
                )
            sf=[bool(g["starting"]) for g in logs if g["starting"] is not None]
            if len(sf)>=3 and sum(sf)/len(sf)>=.7:
                evidence.append(
                    f"Presente nel quintetto iniziale in {sum(sf)}/{len(sf)} "
                    "partite censite"
                )
            minutes=[g["minutes"] for g in logs if g["minutes"] is not None]
            if len(minutes)>=2 and sum(minutes)/len(minutes)>=25:
                evidence.append(
                    f"Impiego medio {sum(minutes)/len(minutes):.1f} minuti "
                    f"in {len(minutes)} tabellini con minutaggio"
                )
        if n>=3 and max(points)>=20:
            evidence.append(
                f"Picco realizzativo registrato: {max(points)} punti"
            )
        if n>=4 and scored_average>0:
            cv=statistics.pstdev(points)/scored_average
            if cv<=.35:
                evidence.append(
                    f"Produzione relativamente stabile nel campione "
                    f"({n} gare; scarto tipo {statistics.pstdev(points):.1f} punti)"
                )
        if len(evidence)==1 and n==1:
            evidence.append(
                "Una sola gara disponibile: indicazione preliminare, "
                "non una caratteristica individuale confermata"
            )
        watched.append({
            "player":info["player"],"team":opponent,"jersey":info.get("jersey"),
            "n":n,"total":total,"avg":scored_average,"share":share,
            "evidence":evidence,"level":info["level"],
            "one_game":n==1,
        })
    # The strongest cumulative data evidence, plus a small sample tie-break.
    watched.sort(key=lambda r:(-r["total"],-r["n"],-r["avg"],norm(r["player"])))
    return watched[:5]


def build_report(games_df,toritto,opponent,details,scorers):
    """Return display-ready, fact-based scouting with evidence and action hypotheses."""
    tor=team_profile(games_df,toritto,details)
    opp=team_profile(games_df,opponent,details)
    meeting=_pre_match(games_df,toritto,opponent)
    watch=player_watchlist(games_df,opponent,details,scorers)
    facts=[]
    plan=[]
    if opp["n"]>=2 and tor["n"]>=2:
        delta_attack=opp["pf"]-tor["pa"]
        facts.append(_fact(
            "Produzione offensiva dell'avversaria",
            f"{opp['pf']:.1f} punti fatti/gara; il Toritto ne subisce "
            f"{tor['pa']:.1f}/gara (differenza {delta_attack:+.1f}).",
            f"Dati di {_label_n(opp['n'])} dell'avversaria e {_label_n(tor['n'])} del Toritto; "
            "il confronto non equivale a una previsione di punteggio."
        ))
        if delta_attack>=6:
            plan.append(_plan(
                "Verificare subito il contenimento dei principali realizzatori",
                "La produzione offensiva media avversaria supera i punti "
                "mediamente concessi dal Toritto. Identificare in video e "
                "nei primi possessi la provenienza dei canestri, non presumerla."
            ))
        else:
            plan.append(_plan(
                "Controllare il ritmo del punteggio nei primi due quarti",
                "Confrontare il rendimento in campo con le due medie stagionali; "
                "i dati non descrivono il numero di possessi né la velocità di gioco."
            ))
        delta_def=opp["pa"]-tor["pf"]
        facts.append(_fact(
            "Tenuta difensiva: confronto di medie",
            f"L'avversaria concede {opp['pa']:.1f} punti/gara; "
            f"il Toritto ne segna {tor['pf']:.1f}/gara "
            f"(scarto {delta_def:+.1f} rispetto all'attacco Toritto).",
            "Medie sui risultati delle partite concluse, senza correzione "
            "per forza degli avversari o numero di possessi."
        ))
        if delta_def<=-6:
            plan.append(_plan(
                "Preparare alternative offensive da testare",
                "La media punti concessi dall'avversaria è inferiore alla "
                "media punti realizzati dal Toritto. Valutare in campo "
                "spaziature e soluzioni contro la difesa realmente adottata."
            ))
    elif opp["n"]>=1:
        facts.append(_fact(
            "Profilo offensivo preliminare",
            f"L'avversaria registra {opp['pf']:.1f} punti fatti e "
            f"{opp['pa']:.1f} subiti a partita.",
            f"Solo {_label_n(opp['n'])} registrate; confronto con Toritto "
            "insufficiente per una lettura a due squadre."
        ))
    else:
        facts.append(_fact(
            "Dati della squadra ancora insufficienti",
            "Non risultano risultati conclusi affidabili per questa avversaria.",
            "La lettura prepartita non assegna caratteristiche tecniche non osservate."
        ))
    if opp["n"]>=3:
        if opp["last5_n"]>=3:
            variance=opp["last5"]-opp["margin"]
            label="Forma recente (differenziale)"
            facts.append(_fact(
                label,
                f"Margine medio ultime {opp['last5_n']} gare "
                f"{opp['last5']:+.1f}, contro {opp['margin']:+.1f} "
                f"stagionale (variazione {variance:+.1f}).",
                "Ultime gare registrate in ordine di data (o giornata se le date sono incomplete), non andamento "
                "possesso per possesso."
            ))
        if meeting is not None:
            opp_home=str(meeting["Casa"])==opponent
            venue="in casa" if opp_home else "in trasferta"
            venue_games=opp["home"] if opp_home else opp["away"]
            if len(venue_games)>=2:
                wins=sum(int(g["win"]) for g in venue_games)
                facts.append(_fact(
                    "Rendimento nel campo previsto",
                    f"L'avversaria giocherà {venue}: "
                    f"{wins} vittorie su {len(venue_games)} "
                    "partite concluse in questa condizione.",
                    "È il rendimento osservato, non una previsione "
                    "dell'esito del prossimo incontro."
                ))
    if opp["q_sample"]>=3 and opp["q_diff"] is not None:
        periods=opp["q_diff"]
        peak=max(range(4),key=lambda j:periods[j])
        trough=min(range(4),key=lambda j:periods[j])
        facts.append(_fact(
            "Andamento per periodo",
            f"Quarto con differenziale medio migliore: {peak+1}° "
            f"({periods[peak]:+.1f}). Peggiore: "
            f"{trough+1}° ({periods[trough]:+.1f}).",
            f"{_label_n(opp['q_sample'])} con quattro quarti "
            "coerenti con i risultati; esclude gare con dati parziali/incoerenti."
        ))
        if periods[peak]>=3:
            plan.append(_plan(
                f"Prestare attenzione al {peak+1}° periodo",
                f"Il differenziale osservato nel {peak+1}° quarto "
                f"è {periods[peak]:+.1f} punti/gara su "
                f"{opp['q_sample']} partite. Verificare chi è in campo "
                "e come cambiano i canestri, senza inferire schemi dai parziali."
            ))
        if periods[trough]<=-3 and trough!=peak:
            plan.append(_plan(
                f"Verificare opportunità nel {trough+1}° periodo",
                f"Il differenziale osservato nel {trough+1}° quarto è "
                f"{periods[trough]:+.1f}. Può essere un'ipotesi da testare, "
                "non la prova di un calo atletico o tattico."
            ))
    if watch:
        lead=watch[0]
        facts.append(_fact(
            "Riferimento realizzativo registrato",
            f"{lead['player']}: {lead['total']} punti in "
            f"{lead['n']} gare con tabellino "
            f"({lead['avg']:.1f} per gara censita).",
            "Il dato descrive soltanto i tabellini importati; "
            "può non rappresentare tutte le presenze stagionali."
        ))
        plan.insert(0,_plan(
            "Studiare le conclusioni dei realizzatori più produttivi",
            f"Primo nome da verificare: {lead['player']}. "
            "Il box score quantifica i punti e, se presente, "
            "la composizione dei canestri, ma non rivela automaticamente "
            "posizioni, schemi, mano dominante o difesa da applicare."
        ))
        if any("Da tre:" in item for p in watch[:3] for item in p["evidence"]):
            plan.append(_plan(
                "Verificare sul video le conclusioni da tre",
                "Almeno un realizzatore principale registra numerosi canestri "
                "da tre. Valutare volume, tipo di tiro e creazione, "
                "che non sono determinabili dalle sole realizzazioni."
            ))
    if not plan:
        plan.append(_plan(
            "Completare l'osservazione tecnica prima della gara",
            "I risultati e i punti disponibili non bastano a definire "
            "un piano difensivo specifico. Priorità alla visione delle partite "
            "e alle informazioni effettivamente osservate."
        ))
    notes=[
        "Questi punti descrivono risultati e dati individuali registrati, non una lettura video.",
        "I canestri da tre realizzati non danno la percentuale senza i tentativi.",
        "I parziali non dimostrano schemi, ritmo, zona, pressing o cause del calo.",
        "B/C: se sono presenti soltanto i punti, nessuna conclusione su tiri o minuti.",
        "I referti storici B/C già salvati sono usati solo per i punti "
        "quando la somma dei giocatori coincide con il risultato finale.",
    ]
    n_player=len(watch)
    if opp["n"]<3:
        confidence="Limitata"
        why=f"Solo {_label_n(opp['n'])} concluse, insufficienti per tendenze stabili."
    elif opp["n"]<5 or opp["q_sample"]<2 or not watch:
        confidence="Parziale"
        why=f"{_label_n(opp['n'])} concluse, {opp['q_sample']} con quarti verificati; "+(
            "nessun marcatore individuale disponibile." if not watch
            else "marcatori disponibili con copertura da verificare.")
    else:
        confidence="Discreta (descrittiva)"
        why=(f"{_label_n(opp['n'])} concluse, "
             f"{opp['q_sample']} con quarti verificati e "
             f"{n_player} giocatori identificati.")
    return {
        "opponent":opponent,"toritto":toritto,"tor":tor,"opp":opp,
        "meeting":meeting,"facts":facts,"plan":plan,"players":watch,
        "limitations":notes,"confidence":confidence,"quality_note":why,
    }


def _match_link(team,person):
    return "?team="+quote(team,safe="")+"&player="+quote(person,safe="")


def _render_fact(item):
    return (
        '<div class="si49-fact">'
        f'<div class="si49-label">{html.escape(item["label"])}</div>'
        f'<div class="si49-reading">{html.escape(item["reading"])}</div>'
        f'<div class="si49-evidence">{html.escape(item["evidence"])}</div>'
        '</div>'
    )


def _render_watch(item,i):
    number=item.get("jersey")
    label=(f"#{html.escape(str(number))} · " if number is not None else "")
    sample=f'{item["n"]} tabellini · {item["total"]} PT · {item["avg"]:.1f} per gara censita'
    link=html.escape(_match_link(item["team"],item["player"]),quote=True)
    quality=(
        '<span class="si49-badge">1 gara — cautela</span>'
        if item["one_game"] else
        '<span class="si49-badge">Campione limitato</span>'
        if item["n"]<3 else ""
    )
    listed="".join(
        f'<li style="margin:5px 0">{html.escape(line)}</li>'
        for line in item["evidence"]
    )
    return (
        '<div class="si49-player">'
        f'<div class="si49-kicker">DA TENERE D’OCCHIO · {i}</div>'
        f'<div class="si49-player-title">{label}'
        f'<a href="{link}" target="_self" style="color:#f7faff;text-decoration:underline">'
        f'{html.escape(item["player"])}</a></div>'
        f'<div style="font-size:11px;color:#aed0e5;margin-top:4px">'
        f'{html.escape(sample)} {quality}</div>'
        f'<ul style="padding-left:17px;font-size:12px;line-height:1.55;margin-bottom:0">'
        f'{listed}</ul></div>'
    )


def _txt_report(report):
    sections=[
        "DR2 PUGLIA · SCOUTING INTELLIGENCE · REPORT PRE-GARA",
        f"Toritto vs {report['opponent']}",
        f"Affidabilità descrittiva: {report['confidence']}",
        report["quality_note"],
        "\nLETTURA DELLA PARTITA",
    ]
    for f in report["facts"]:
        sections.extend([f"- {f['label']}: {f['reading']}",f"  Fonte: {f['evidence']}"])
    sections.append("\nGIOCATORI DA TENERE D'OCCHIO")
    if not report["players"]:
        sections.append("Marcatori individuali non disponibili.")
    for p in report["players"]:
        sections.append(
            f"- {p['player']} | {p['total']} punti / {p['n']} tabellini"
        )
        sections.extend("  * "+line for line in p["evidence"])
    sections.append("\nIPOTESI DI PIANO GARA DA VERIFICARE")
    for p in report["plan"]:
        sections.extend([f"- {p['title']}",f"  {p['why']}"])
    sections.append("\nLIMITI DEI DATI")
    sections.extend("- "+line for line in report["limitations"])
    sections.append("\nGenerato dai dati correnti del sito; nessun risultato modificato.")
    return "\n".join(sections)+"\n"


def render_tactical_report(games_df,toritto,opponent,details,scorers):
    """Mount within existing Scouting Pre-Gara after team selection."""
    st.markdown(CSS,unsafe_allow_html=True)
    report=build_report(games_df,toritto,opponent,details,scorers)
    st.markdown(
        '<div class="si49-hero">'
        '<div class="si49-kicker">Scouting Intelligence · Lettura basata sui dati</div>'
        '<div class="si49-title">📖 Come leggere questa partita</div>'
        '<div class="si49-sub">Punti di attenzione e osservazioni verificabili '
        'per preparare la sfida. Le raccomandazioni sono ipotesi da verificare '
        'con video e allenatore, non caratteristiche tattiche inventate.</div>'
        '</div>',unsafe_allow_html=True,
    )
    top1,top2,top3=st.columns(3)
    top1.metric("Gare avversaria",report["opp"]["n"])
    top2.metric("Parziali verificati",report["opp"]["q_sample"])
    top3.metric("Giocatori censiti",len(report["players"]))
    st.caption(
        f'**Affidabilità descrittiva: {report["confidence"]}.** '
        + report["quality_note"]
    )
    meeting=report["meeting"]
    if meeting:
        venue=("Casa Toritto" if str(meeting["Casa"])==toritto
               else "Trasferta Toritto")
        st.info(
            f"Prossima sfida registrata: G{int(meeting['Giornata'])} "
            f"({meeting.get('Data','')}) · {venue}. "
            "Questo report usa solo risultati già disputati."
        )
    else:
        st.caption(
            "Nessuna gara futura Toritto–avversaria presente nel calendario: "
            "lettura prospettica utile anche per eventuali incroci post-season."
        )
    reading,players,actions,limits=st.tabs([
        "📖 Lettura della sfida","⭐ Sorvegliati speciali",
        "🎯 Ipotesi di piano gara","ℹ️ Fonti e limiti"
    ])
    with reading:
        from dr2_decision_lab_v51 import render_scouting_form
        render_scouting_form(report)
        st.markdown("#### Indicatori realmente osservati")
        st.markdown(
            '<div class="si49-grid">'
            + "".join(_render_fact(f) for f in report["facts"])
            + "</div>",unsafe_allow_html=True
        )
        if report["opp"]["n"] and report["tor"]["n"]:
            st.caption(
                "Per confrontare medie tra gironi diversi considera che "
                "il livello delle avversarie e il calendario non sono identici."
            )
    with players:
        st.markdown(f'#### Giocatori da tenere d’occhio — {opponent}')
        if not report["players"]:
            st.warning(
                "Non sono disponibili punti individuali affidabili per "
                "questa squadra. Non possiamo identificare i giocatori "
                "più pericolosi dai soli risultati di squadra."
            )
        else:
            st.caption(
                "Ordinamento in base ai punti TOTALI nei tabellini presenti, "
                "non una classifica di valore tecnico. Una gara mancante "
                "non equivale a zero e non è una presenza certificata."
            )
            for i,watch in enumerate(report["players"],1):
                st.markdown(_render_watch(watch,i),unsafe_allow_html=True)
            st.caption(
                "I 'punti di forza' sono indicatori di produzione realizzativa, "
                "non valutazioni di palleggio, letture difensive o posizione."
            )
    with actions:
        st.markdown("#### Piano partita — ipotesi verificabili")
        for i,item in enumerate(report["plan"],1):
            st.markdown(
                '<div class="si49-plan">'
                f'<div class="si49-plan-title">{i}. '
                f'{html.escape(item["title"])}</div>'
                f'<div class="si49-plan-why">{html.escape(item["why"])}</div>'
                '</div>',unsafe_allow_html=True
            )
        st.info(
            "Prima della partita: confrontare queste priorità con la visione "
            "dell'avversaria e lo staff tecnico. Durante la gara: controllare "
            "se gli indicatori si confermano."
        )
    with limits:
        st.markdown("#### Interpretazione dei dati")
        for line in report["limitations"]:
            st.markdown("- "+line)
        st.caption(
            f'Statistiche di squadra: {_label_n(report["opp"]["n"])}; '
            f'quarti validati: {report["opp"]["q_sample"]}; '
            f'giocatori presenti nel report: {len(report["players"])}. '
            "Le altre sezioni dello scouting originale restano disponibili."
        )
    safe_name="".join(c if c.isalnum() or c in "_-" else "_" for c in opponent)[:65]
    st.download_button(
        "⬇️ Scarica briefing prepartita (.txt)",
        data=_txt_report(report).encode("utf-8-sig"),
        file_name=f"DR2_Scouting_{safe_name}.txt",
        mime="text/plain",key="si49_download",
    )


def test_tactical_scouting():
    tor="AGS DIL. TORITTO"
    opp="ALTRO CLUB A"
    other="BASKET B"
    rows=[]
    for i,(home,away,hs,aw) in enumerate((
        (tor,opp,75,63),
        (opp,tor,68,71),
        (opp,"OPP TEAM",82,70),
        ("OPP TEAM",opp,66,74),
        (other,"BASKET C",70,60),
    ),1):
        group="Girone B" if home==other else "Girone A"
        rows.append({
            "ID_Partita":f'{group[7]}{i:02d}_9999',"Giornata":i,
            "Girone":group,"Stato":"Giocata","Casa":home,
            "Trasferta":away,"Punti_Casa":hs,"Punti_Trasferta":aw,
            "Data":"10/11/2026",
        })
    rows.append({
        "ID_Partita":"A08_9999","Giornata":8,"Girone":"Girone A",
        "Stato":"Da giocare","Casa":tor,"Trasferta":opp,
        "Punti_Casa":0,"Punti_Trasferta":0,"Data":"13/12/2026",
    })
    df=pd.DataFrame(rows)
    details={}
    for g in df.to_dict("records"):
        if not _played(g) or g["Girone"]!="Girone A":
            continue
        pts=int(g["Punti_Casa"])
        other_pts=int(g["Punti_Trasferta"])
        mid=g["ID_Partita"]
        details[mid]={
            "quarters_home":[20,20,20,pts-60],
            "quarters_away":[15,15,15,other_pts-45],
            "ot_home":0,"ot_away":0,
            "home_players":[],
            "away_players":[],
        }
        if g["Casa"]==opp:
            details[mid]["home_players"]=[
                {"Giocatore":"Mario Neri","PUN":25,"3PT_R":3,"2PT_R":6,
                 "TL_R":4,"TL_T":5,"MIN":"27:00","SF":True},
                {"Giocatore":"Luca Blu","PUN":12,"3PT_R":0,"2PT_R":4,
                 "TL_R":4,"TL_T":6,"MIN":"18:00","SF":False},
            ]
        elif g["Trasferta"]==opp:
            details[mid]["away_players"]=[
                {"Giocatore":"Mario Neri","PUN":19,"3PT_R":2,"2PT_R":5,
                 "TL_R":3,"TL_T":4,"MIN":"28:00","SF":True},
            ]
    bc={
        "B05_9999":{
            "home":[{"Giocatore":"Paul Score","PUN":30},
                    {"Giocatore":"Leo Other","PUN":40}],
        },
    }
    report=build_report(df,tor,opp,details,bc)
    assert report["opp"]["n"]==4 and report["tor"]["n"]==2
    assert report["meeting"]["ID_Partita"]=="A08_9999"
    assert report["opp"]["q_sample"]==4
    assert report["players"] and report["players"][0]["player"]=="Mario Neri"
    assert any("Da tre:" in x for p in report["players"] for x in p["evidence"])
    assert "Mario Neri" in _txt_report(report)
    blank=build_report(df,tor,"BASKET C",details,bc)
    assert not blank["players"]
    points=build_report(df,tor,"BASKET B",details,bc)
    assert points["players"] and all(
        len(p["evidence"])<=2 for p in points["players"]
    )
    assert all("Da tre:" not in x for p in points["players"] for x in p["evidence"])
    # A legacy B boxscore may be used for POINTS ONLY when it reconciles
    # to the match final, even if the separate B/C scorer store is still empty.
    legacy={**details,
            "B05_9999":{"home_players":[
                {"Giocatore":"Paul Score","PUN":30,"3PT_R":8},
                {"Giocatore":"Leo Other","PUN":40,"3PT_R":5}
            ],"away_players":[]}}
    from_legacy=build_report(df,tor,"BASKET B",legacy,{})
    assert from_legacy["players"]
    assert all(
        "Da tre:" not in x
        for p in from_legacy["players"] for x in p["evidence"]
    ), "Legacy B/C only permits points, never imported shot breakdown."
    invalid_legacy={**legacy,"B05_9999":{"home_players":[
        {"Giocatore":"Paul Score","PUN":31}
    ]}}
    assert not build_report(df,tor,"BASKET B",invalid_legacy,{})["players"]
    broken={**details}
    match=next(g for g in df.to_dict("records") if g["Girone"]=="Girone A")
    corrupted={**broken[match["ID_Partita"]],"quarters_home":[0,0,0,0]}
    broken[match["ID_Partita"]]=corrupted
    assert team_profile(df,tor,broken)["q_sample"]<team_profile(df,tor,details)["q_sample"]
    assert build_report(df,tor,opp,details,bc)["facts"]==report["facts"]
    return True


if __name__=="__main__":
    assert test_tactical_scouting()
    print("v49 Scouting Intelligence tests OK")

"""Formula ufficiale DR2 Puglia 2026/27 - C.U. 95 del 02/11/2026.
Pure functions, no Streamlit / no repository writes.
Rankings between groups are provisional; cross-group tie of all three FIP
criteria requires a draw, never auto-award a berth.
"""
from __future__ import annotations
from datetime import date

GROUPS = ("Girone A","Girone B","Girone C")
SEMI_DATES = ("02/05/2027", "09/05/2027", "16/05/2027")
FINAL_DATES = ("23/05/2027", "30/05/2027", "06/06/2027")
# Official bulletin specifies 02 May - 06 June for playout, no individual round dates.
PLAYOUT_SUGGESTED_DATES = ("02/05/2027", "09/05/2027", "16/05/2027",
                           "23/05/2027", "30/05/2027", "06/06/2027")
PLAYOUT_SLOTS = (
    (("Girone A",8),("Girone B",9),("Girone C",10),("Girone A",11)),
    (("Girone B",8),("Girone C",9),("Girone A",10),("Girone B",11)),
    (("Girone C",8),("Girone A",9),("Girone B",10),("Girone C",11)),
)

def _season_key(team):
    """FIP cross-group best-third: points -> basket difference -> points for."""
    return (-int(team.get("pts",0)), -int(team.get("diff",0)), -int(team.get("pf",0)),
            str(team["squadra"]))

def _equal_primary(a,b):
    return all(int(a.get(k,0))==int(b.get(k,0)) for k in ("pts","diff","pf"))

def project(boards):
    """Latest current standings -> participants, semis and playout pools.
    Distinguishes mandatory FIP rules from assumptions on best-second ranking.
    """
    for g in GROUPS:
        if len(boards.get(g,[]))!=11:
            raise ValueError(f"{g}: servono 11 squadre per la formula ufficiale")
    first = [boards[g][0] for g in GROUPS]
    seconds=sorted([boards[g][1] for g in GROUPS],key=_season_key)
    thirds=sorted([boards[g][2] for g in GROUPS],key=_season_key)
    third_draw=len(thirds)>1 and _equal_primary(thirds[0],thirds[1])
    second_draw=any(_equal_primary(seconds[i],seconds[i+1]) for i in range(len(seconds)-1))
    semis=(
        {"label":"Semifinale 1","home":seconds[0],"away":thirds[0],
         "seed_1":"Migliore seconda*","seed_2":"Migliore terza","dates":SEMI_DATES},
        {"label":"Semifinale 2","home":seconds[1],"away":seconds[2],
         "seed_1":"Seconda migliore seconda*","seed_2":"Peggiore seconda*","dates":SEMI_DATES},
    )
    pools=[]
    for idx,slots in enumerate(PLAYOUT_SLOTS,1):
        teams=[boards[group][rank-1] for group,rank in slots]
        pools.append({"name":f"Playout {idx}", "slots":slots, "teams":teams})
    return {"direct":first,"seconds":seconds,"thirds":thirds,"semis":semis,
            "third_draw":third_draw,"second_draw":second_draw,
            "playout":pools,"official_dates":{"semi":SEMI_DATES,"final":FINAL_DATES}}

def playout_rounds(teams):
    """4-team round robin: 6 rounds, 2 games/round, each pair H/A exactly once.
    FIP fixes the 3 pools, but not the round-by-round fixtures in C.U. 95.
    All displayed pairings are explicitly illustrative.
    """
    if len(teams)!=4 or len({t for t in teams})!=4:
        raise ValueError("Un girone playout richiede quattro squadre differenti")
    a,b,c,d=teams
    first=[((a,d),(b,c)),((a,c),(d,b)),((a,b),(c,d))]
    rounds=first+[tuple((away,home) for home,away in round_pairs) for round_pairs in first]
    assert len(rounds)==6
    return rounds

def playout_standings(teams, scores):
    """2pts per win; tie ordering via diff, PF purely illustrative, not mandated
    by C.U. 95, which doesn't state tiebreakers for playout pool standings.
    """
    stats={team:{"squadra":team,"g":0,"w":0,"l":0,"pts":0,"pf":0,"ps":0,"diff":0}
           for team in teams}
    for (home,away), (hs,aw) in scores.items():
        if home not in stats or away not in stats or hs==aw:
            continue
        hs,aw=int(hs),int(aw)
        for team,for_,against in ((home,hs,aw),(away,aw,hs)):
            t=stats[team];t["g"]+=1;t["pf"]+=for_;t["ps"]+=against
            if for_>against:
                t["w"]+=1;t["pts"]+=2
            else:
                t["l"]+=1
    for v in stats.values():v["diff"]=v["pf"]-v["ps"]
    return sorted(stats.values(),key=lambda x:(-x["pts"],-x["diff"],-x["pf"],x["squadra"]))

def test_formula():
    """Self-contained deterministic regression tests across all 33 teams."""
    groups={}
    for gi,g in enumerate(GROUPS):
        groups[g]=[{"squadra":f"T{gi}_{i}","girone":g,"p":i,"pts":30-i-gi,
                    "diff":100-i-gi,"pf":750-i-gi} for i in range(1,12)]
    result=project(groups)
    assert len(result["direct"])==3
    assert len(result["seconds"])==3
    assert len(result["thirds"])==3
    assert result["semis"][0]["home"]==result["seconds"][0]
    assert result["semis"][0]["away"]==result["thirds"][0]
    assert result["semis"][1]["home"]==result["seconds"][1]
    assert result["semis"][1]["away"]==result["seconds"][2]
    all_pool_teams=[t["squadra"] for pool in result["playout"] for t in pool["teams"]]
    assert len(all_pool_teams)==12 and len(set(all_pool_teams))==12
    assert all(t["squadra"] in all_pool_teams for g in GROUPS for t in groups[g][7:11])
    assert [t["squadra"] for t in result["playout"][0]["teams"]]==[
        groups["Girone A"][7]["squadra"],groups["Girone B"][8]["squadra"],
        groups["Girone C"][9]["squadra"],groups["Girone A"][10]["squadra"]]
    for pool in result["playout"]:
        teams=[t["squadra"] for t in pool["teams"]]
        rounds=playout_rounds(teams)
        fixtures=[(h,a) for group in rounds for h,a in group]
        assert len(fixtures)==12 and len(set(fixtures))==12
        assert {(h,a) for h,a in fixtures}=={(h,a) for h in teams for a in teams if h!=a}
        ranking=playout_standings(teams,{fixtures[0]:(79,70)})
        assert ranking[0]["pts"]==2
        assert sum(x["g"] for x in ranking)==2
    # Draw criterion is explicit for best third.
    for group in GROUPS:
        r=groups[group][2];r.update(pts=20,diff=50,pf=600)
    assert project(groups)["third_draw"] is True
    assert len(FINAL_DATES)==3 and len(SEMI_DATES)==3
    return True

if __name__=="__main__":
    assert test_formula()
    print("OK: 33 squadre, 3 promozioni, tabellone playoff e 3 gironi playout")

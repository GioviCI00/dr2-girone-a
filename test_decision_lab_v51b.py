"""v51 read-only decision lab, mounted Streamlit entry point regression."""
import unittest
import pandas as pd
from streamlit.testing.v1 import AppTest
from dr2_decision_lab_v51b import (pending_games, player_ranking, matchday_analysis, forecast_fixtures)
from dr2_player_profile_v48 import collect_catalog
from dr2_scouting_intelligence_v49 import build_report


def fixture():
    games=pd.DataFrame([
        dict(ID_Partita="a1",Girone="Girone A",Giornata=4,Data="Dom 20/12/2026 18:00",Casa="AGS DIL. TORITTO",Trasferta="A",Stato="Giocata",Punti_Casa=60,Punti_Trasferta=50),
        dict(ID_Partita="a2",Girone="Girone A",Giornata=2,Data="Dom 27/12/2026 18:00",Casa="A",Trasferta="AGS DIL. TORITTO",Stato="Giocata",Punti_Casa=55,Punti_Trasferta=65),
        dict(ID_Partita="a3",Girone="Girone A",Giornata=7,Data="Dom 17/01/2027 18:00",Casa="AGS DIL. TORITTO",Trasferta="A",Stato="Da giocare",Punti_Casa=0,Punti_Trasferta=0),
        dict(ID_Partita="a4",Girone="Girone A",Giornata=8,Data="Dom 10/01/2027 18:00",Casa="AGS DIL. TORITTO",Trasferta="A",Stato="Da giocare",Punti_Casa=0,Punti_Trasferta=0),
        dict(ID_Partita="b1",Girone="Girone B",Giornata=4,Data="Dom 20/12/2026 18:00",Casa="B1",Trasferta="B2",Stato="Giocata",Punti_Casa=70,Punti_Trasferta=60),
    ])
    details={"a1":{"quarters_home":[15,15,15,15],"quarters_away":[15,10,15,10],
                  "home_players":[{"Giocatore":"Tor","PUN":60,"MIN":"30:00","ASS":3,"RIM_O":2,"RIM_D":3,"PM":5,"IMPORT_LEVEL":"full"}],
                  "away_players":[{"Giocatore":"Basic","PUN":50,"MIN":"25:00","PM":-3,"IMPORT_LEVEL":"reduced"}]},
             "b1":{"quarters_home":[1,1,1,1],"quarters_away":[1,1,1,1]}}
    scorers={"b1":{"home":[{"Giocatore":"Points","PUN":70}],"away":[{"Giocatore":"Other","PUN":60}]}}
    history={"AGS DIL. TORITTO":[{"giornata":0,"rating":1300},{"giornata":4,"rating":1800}],
             "A":[{"giornata":0,"rating":1600},{"giornata":4,"rating":1200}]}
    ratings={"AGS DIL. TORITTO":1800,"A":1200}
    return games,details,scorers,history,ratings


class LabTest(unittest.TestCase):
    def test_calendar_recovery_and_scouting(self):
        games,details,scorers,_,_=fixture()
        self.assertEqual(["a4","a3"],[g["ID_Partita"] for g in pending_games(games,"AGS DIL. TORITTO")])
        report=build_report(games,"AGS DIL. TORITTO","A",details,scorers)
        self.assertEqual(2,report["opp"]["n"])

    def test_coverage_player_and_matchday(self):
        games,details,scorers,history,_=fixture()
        catalog=collect_catalog(games,details,scorers)
        pts=player_ranking(catalog,"Tutti","Punti censiti")
        self.assertEqual("Points",pts[0]["Giocatore"])
        pm=player_ranking(catalog,"Girone B","Plus/minus medio")
        self.assertEqual([],pm)
        ass=player_ranking(catalog,"Tutti","Assist medi")
        self.assertEqual(["Tor"],[r["Giocatore"] for r in ass])
        result=matchday_analysis(games[games.Giornata==4].to_dict("records"),details,scorers,history)
        self.assertEqual(4,result["verified_sides"])
        self.assertEqual(1,len(result["quarters"]))
        self.assertEqual("Points",result["leaders"][0]["Giocatore"])
        self.assertEqual("AGS DIL. TORITTO",result["surprises"][0]["Vincente"])

    def test_forecast_probabilities(self):
        games,_,_,_,ratings=fixture()
        rows=forecast_fixtures(games,ratings,1.0)
        self.assertEqual(["a4","a3"],[x["Gara"] for x in rows])
        self.assertAlmostEqual(100,rows[0]["Vittoria casa (%)"]+rows[0]["Vittoria ospite (%)"])
        self.assertGreater(rows[0]["Vittoria casa (%)"],50)
        self.assertIsNone(forecast_fixtures(games,{},1)[0]["Vittoria casa (%)"])

    def test_recent_form_graphics(self):
        from dr2_decision_lab_v51b import scouting_recent_table
        records=[
            {"mid":"a/2","round":2,"date":"27/12/2026","opponent":"A & B","home":False,"win":True,"scored":65,"conceded":55,"margin":10},
            {"mid":"a1","round":4,"date":"20/12/2026","opponent":"C","home":True,"win":False,"scored":50,"conceded":60,"margin":-10},
        ]
        markup=scouting_recent_table(records,{"board::A & B":'<img src="logo.png" alt="Logo">'})
        self.assertIn('sc51-form-row sc51-w',markup)
        self.assertIn('sc51-form-row sc51-l',markup)
        self.assertIn('aria-label="Vittoria"',markup)
        self.assertIn('aria-label="Sconfitta"',markup)
        self.assertIn('>+10<',markup)
        self.assertIn('>-10<',markup)
        self.assertIn('Trasferta',markup)
        self.assertIn('Casa',markup)
        self.assertIn('A &amp; B',markup)
        self.assertIn('logo.png',markup)
        self.assertIn('href="?match=a%2F2"',markup)
        self.assertLess(markup.index("27/12/2026"),markup.index("20/12/2026"))
        self.assertIn("@media(max-width:850px)",markup)

    def test_full_real_repository_main(self):
        from pathlib import Path
        import hashlib
        paths=[Path(p) for p in ("modifiche_partita.json","dettagli_partite.json","marcatori_bc.json")]
        before={p:hashlib.sha256(p.read_bytes()).digest() for p in paths}
        at=AppTest.from_file("app.py",default_timeout=150).run()
        self.assertFalse(at.exception,str(at.exception))
        self.assertFalse(any("temporaneamente non disponibile" in w.value for w in at.warning))
        text="\n".join(x.value for x in at.markdown)
        for label in ["Ultime cinque gare","Analisi della giornata","Pronostici delle prossime gare"]:
            self.assertIn(label,text)
        self.assertTrue(any("Player Lab" in x.value for x in at.subheader))
        self.assertTrue(any(x.key=="sc51_next_dossier" for x in at.button))
        recent=[x.value for x in at.markdown if 'role="table" aria-label="Ultime cinque gare' in x.value]
        self.assertEqual(len(recent),1)
        self.assertIn('sc51-form-row',recent[0])
        self.assertIn('sc51-rival-logo',recent[0])
        self.assertIn('href="?match=',recent[0])
        self.assertRegex(recent[0],r'<img[^>]+src=')
        self.assertGreaterEqual(recent[0].count('role="row" class="sc51-form-row'),1)
        self.assertLessEqual(recent[0].count('role="row" class="sc51-form-row'),5)
        self.assertTrue(any(x.key=="pf41_run" for x in at.button))
        # Verify navigation filters rerun the full shared page without crashing.
        at.selectbox(key="pl51_group").set_value("Girone B").run()
        self.assertFalse(at.exception,str(at.exception))
        self.assertFalse(any("temporaneamente non disponibile" in w.value for w in at.warning))
        at.selectbox(key="h44_group").set_value("Girone A").run()
        self.assertFalse(at.exception,str(at.exception))
        self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).digest() for p in paths})

    def test_missing_optional_module_keeps_original_site(self):
        import builtins
        from unittest.mock import patch
        original=builtins.__import__
        def local_import(name,*args,**kwargs):
            if name=="dr2_decision_lab_v51b":
                raise ModuleNotFoundError(name)
            return original(name,*args,**kwargs)
        with patch("builtins.__import__",side_effect=local_import):
            at=AppTest.from_file("app.py",default_timeout=150).run()
        self.assertFalse(at.exception,str(at.exception))
        self.assertTrue(any("temporaneamente non disponibile" in w.value for w in at.warning))
        for label in ("🏠 Home","🏆 Girone A","🏆 Girone B","🏆 Girone C","🎯 Scouting Pre-Gara","📊 Stats Center","🏆 Post-season"):
            self.assertIn(label,[t.label for t in at.tabs])
        self.assertTrue(any(x.key=="pf41_run" for x in at.button))


if __name__=="__main__":
    unittest.main()

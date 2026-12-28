"""v51 read-only decision lab, mounted Streamlit entry point regression."""
import unittest
import pandas as pd
from streamlit.testing.v1 import AppTest
from dr2_decision_lab_v51 import (pending_games, player_ranking, matchday_analysis, forecast_fixtures)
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
        self.assertEqual("a4",report["meeting"]["ID_Partita"])
        self.assertEqual(["a1","a2"],[g["mid"] for g in report["opp"]["records"]])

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

    def test_real_streamlit_entry_points(self):
        script="""
from test_decision_lab_v51 import fixture
from dr2_decision_lab_v51 import render_player_lab
from dr2_scouting_intelligence_v49 import render_tactical_report
from dr2_home_matchday_v44 import render_matchday_hub
from dr2_power_forecast_v41 import render_power_forecast
games,details,scorers,history,ratings=fixture()
render_tactical_report(games,"AGS DIL. TORITTO","A",details,scorers)
render_player_lab(games,details,scorers)
render_matchday_hub(games,lambda *a:[],{"ratings":ratings,"history":history},details,scorers)
render_power_forecast(games,{"Girone A":[],"Girone B":[],"Girone C":[]},{"ratings":ratings})
"""
        at=AppTest.from_string(script).run(timeout=25)
        self.assertFalse(at.exception,str(at.exception))
        text="\n".join(x.value for x in at.markdown)
        for label in ["Ultime cinque gare","Analisi della giornata","Pronostici delle prossime gare"]:
            self.assertIn(label,text)
        self.assertTrue(any("Player Lab" in x.value for x in at.subheader))
        self.assertTrue(any("Power Forecast" in x.label for x in at.button))


if __name__=="__main__":
    unittest.main()

"""Regression test of the public scorers leaderboard with Streamlit."""
import unittest
from streamlit.testing.v1 import AppTest


def board(group, empty=False):
    script=f"""
import pandas as pd
import streamlit as st
import app
group={group!r}
games=pd.DataFrame([{{"ID_Partita":"1","Girone":group,"Stato":"Giocata","Casa":"Club Alpha","Trasferta":"Club Beta","Punti_Casa":20,"Punti_Trasferta":17}}])
st.session_state["scorers_bc_store"]={{}} if {empty!r} else {{"1":{{"home":[{{"Giocatore":"Zeno & Co","PUN":20}}],"away":[{{"Giocatore":"Ada Rossi","PUN":17}}]}}}}
app.compute_girone_scorers=lambda *args: [{{"Giocatore":"Zeno & Co","Squadra":"Club Alpha","PUN":20,"G":2,"SF":1,"2PT_R":4,"3PT_R":3,"TL_R":3,"TL_T":5,"TL_PCT":"60","TL_PCT_NUM":60.0,"PPG":10.0,"NUM":"0"}}]
app.render_girone_scorers_leaderboard(group,games,{{"board::Club Alpha":'<span class="test-logo">LOGO ALPHA</span>'}})
"""
    return AppTest.from_string(script).run()


def markup(at):
    if at.exception:
        raise AssertionError(str(at.exception))
    return "\n".join(m.value for m in at.markdown)


class ScorersParityTests(unittest.TestCase):
    def test_both_bc_share_cards_rows_logos_and_links(self):
        for group in ("Girone B","Girone C"):
            with self.subTest(group=group):
                at=board(group)
                html=markup(at)
                self.assertIn('scorer-row top-1',html)
                self.assertIn('scorer-row top-2',html)
                self.assertIn('scorers-head',html)
                self.assertIn('lvl-kpi-card green',html)
                self.assertIn('lvl-kpi-card blue',html)
                self.assertIn("LOGO ALPHA",html)
                self.assertIn("?team=Club%20Alpha&player=Zeno%20%26%20Co",html)
                self.assertIn("Zeno &amp; Co",html)
                self.assertIn("<div>VOCI</div>",html)
                self.assertIn('<div class="b-val">1</div>',html)
                self.assertIn('<div class="b-pts">20</div>',html)
                self.assertIn('<div class="b-pts">17</div>',html)
                self.assertGreaterEqual(html.count(">N/D<"),14)
                self.assertTrue(any("Copertura: 2/2" in c.value and "non presenze" in c.value for c in at.caption))
                self.assertEqual(["Punti Totali (PUN)","Giocatore (A-Z)"],at.selectbox(key=f"scorers_sort_{group}").options)
                at.selectbox(key=f"scorers_sort_{group}").set_value("Giocatore (A-Z)").run()
                html=markup(at)
                rows=html.split('<div class="board-box"')[1]
                self.assertLess(rows.index("Ada Rossi"),rows.index("Zeno &amp; Co"))
                self.assertIn('>20 <span',html.split('<div class="board-box"')[0])
                at.selectbox(key=f"scorers_team_filter_{group}").set_value("Club Beta").run()
                self.assertNotIn('scorer-player-link" href="?team=Club%20Alpha',markup(at))
                at.number_input(key=f"scorers_min_pts_{group}").set_value(18).run()
                self.assertTrue(any("Nessun giocatore" in w.value for w in at.warning))

    def test_a_real_stats_remain_visible(self):
        at=board("Girone A")
        html=markup(at)
        self.assertIn('<div>G</div>',html)
        self.assertNotIn('>N/D<',html)
        self.assertIn('>10.0<',html)
        self.assertIn('>3/5<',html)
        self.assertIn('>60%<',html)
        self.assertIn("Media Punti (PPG)",at.selectbox(key="scorers_sort_Girone A").options)
        self.assertEqual(8,len(at.selectbox(key="scorers_sort_Girone A").options))

    def test_no_data(self):
        at=board("Girone B",True)
        self.assertFalse(at.exception)
        self.assertTrue(any("Nessun tabellino" in i.value for i in at.info))
        self.assertNotIn("scorer-row top-1",markup(at))


if __name__=="__main__":
    unittest.main()

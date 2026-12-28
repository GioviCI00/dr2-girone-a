"""Fixture sintetiche: non rappresentano l'export BSA reale."""
import base64
import csv
import io
import json
import unittest
from urllib.error import HTTPError

import dr2_structured_import as mod


def sample_rows():
    result = []
    for i, jersey in enumerate(["0", "00", "2", "3", "4"]):
        row = dict.fromkeys(mod.FIELDS, "0")
        row.update(NUM=jersey, Giocatore=f"Giocatore {i+1}", SF="1", MIN="40:00",
                   PUN="12", TL_R="1", TL_T="2", EFF="-1", PM="-3")
        row["2PT_R"], row["2PT_T"], row["3PT_R"], row["3PT_T"] = "4", "5", "1", "3"
        result.append(row)
    return result


class StructuredImportTests(unittest.TestCase):
    def test_semicolon_mapping_and_excluding_footer(self):
        rows = sample_rows()
        aliases = {"Giocatore": "Player", "PUN": "PTS", "TL_R": "FTM", "TL_T": "FTA", "PM": "+/-"}
        headers = [aliases.get(k, k) for k in mod.FIELDS]
        out = io.StringIO()
        writer = csv.writer(out, delimiter=";")
        writer.writerow(headers)
        for row in rows:
            writer.writerow([row[k] for k in mod.FIELDS])
        writer.writerow(["Totals"])
        records, enc, delimiter = mod.read_records(out.getvalue().encode("utf-8-sig"), ";")
        with self.assertRaises(ValueError):
            mod.read_block(records, 1, len(records))
        columns, raw = mod.read_block(records, 1, len(records), excluded=[len(records)])
        self.assertEqual(headers, columns)
        mapped = mod.map_rows(raw, mod.suggest_mapping(columns))
        self.assertEqual(rows, mapped)
        clean, errors = mod.validate_team(mapped, 60)
        self.assertEqual([], errors)
        self.assertEqual(["0", "00"], [r["NUM"] for r in clean[:2]])
        self.assertEqual(-1, clean[0]["EFF"])
        self.assertEqual(-3, clean[0]["PM"])

    def test_reject_ambiguous_mappings_missing_and_nonintegral_values(self):
        self.assertRaises(ValueError, mod.map_rows, [{"a": "x"}], {"NUM": "a", "Giocatore": "a"})
        rows = sample_rows()
        rows[0]["ASS"], rows[0]["2PT_T"], rows[0]["SF"], rows[1]["NUM"] = "", "3", "?", "0"
        rows[2]["PUN"] = "12.5"
        _, errors = mod.validate_team(rows, 60)
        for phrase in ("ASS mancante", "maggiore", "SF deve", "maglia duplicato", "PUN mancante"):
            self.assertTrue(any(phrase in err for err in errors), errors)
        rows = sample_rows()
        rows[0]["PUN"] = "13"
        _, errors = mod.validate_team(rows, 60)
        self.assertTrue(any("punti incompatibili" in err for err in errors))
        self.assertTrue(any("Somma punti" in err for err in errors))

    def test_final_partial_overtime(self):
        self.assertEqual([], mod.validate_final(60, 55))
        self.assertEqual([], mod.validate_final(60, 55, [15]*4, [15, 15, 15, 10]))
        self.assertEqual([], mod.validate_final(63, 61, [15]*4, [15]*4, 3, 1))
        self.assertTrue(mod.validate_final(63, 61, [15]*4, [15]*4))
        self.assertTrue(mod.validate_final(63, 61, [15]*4, [14,15,15,15], 3, 2))
        self.assertTrue(mod.validate_final(60, 60))

    def test_payload_preserves_other_fields_and_unknown_quarters(self):
        payload = mod.make_payload({"coach_home": "Coach", "quarters_home": [0]*4}, [], [])
        self.assertEqual("Coach", payload["coach_home"])
        self.assertNotIn("quarters_home", payload)

    def test_atomic_save_and_conflicts(self):
        home, _ = mod.validate_team(sample_rows(), 60)
        away_rows = sample_rows()
        away_rows[0]["PUN"], away_rows[0]["TL_R"] = "11", "0"
        away, _ = mod.validate_team(away_rows, 59)
        row = {"ID_Partita": "X1", "Data": "Rinviata", "Stato": "Da giocare", "Punti_Casa": 0, "Punti_Trasferta": 0,
               "Casa": "AGS DIL. TORITTO", "Trasferta": "Avversaria"}
        details = {"X1": {"notes": "nota"}, "X2": {"keep": True}}
        overrides = {"X1": {"Data": "Rinviata", "extra": 7}, "X2": {"Punti_Casa": 90}}
        calls = []
        tree_files = {}
        cfg = {"token": "fake", "branch": "main"}

        def mock(method, path, body=None):
            calls.append((method, path, body))
            if path == "/git/ref/heads/main":
                return {"object": {"sha": "head"}}
            if path == "/git/commits/head":
                return {"tree": {"sha": "tree"}}
            if path.startswith("/contents/"):
                value = details if "details.json" in path else overrides
                return {"encoding": "base64", "content": base64.b64encode(json.dumps(value).encode()).decode()}
            if path == "/git/trees":
                self.assertEqual("tree", body["base_tree"])
                for entry in body["tree"]:
                    tree_files[entry["path"]] = json.loads(entry["content"])
                return {"sha": "new-tree"}
            if path == "/git/commits":
                self.assertEqual(["head"], body["parents"])
                return {"sha": "new-commit"}
            if path == "/git/refs/heads/main":
                self.assertEqual({"sha": "new-commit", "force": False}, body)
                return {"object": {"sha": "new-commit"}}
            raise AssertionError(path)

        payload = mod.make_payload(details["X1"], home, away)
        ok, _, d, o = mod.atomic_boxscore_commit(cfg, row, payload, 60, 59, details, row,
                                                "details.json", "overrides.json", request=mock)
        self.assertTrue(ok)
        self.assertEqual(details["X2"], tree_files["details.json"]["X2"])
        self.assertEqual("nota", d["X1"]["notes"])
        self.assertEqual(overrides["X2"], tree_files["overrides.json"]["X2"])
        self.assertEqual("Rinviata", o["X1"]["Data"])
        self.assertEqual(7, o["X1"]["extra"])
        self.assertEqual(60, o["X1"]["Punti_Casa"])
        self.assertEqual(1, sum(method == "PATCH" for method, *_ in calls))

        calls.clear()
        stale = {**details, "X1": {"notes": "obsolete"}}
        ok, _, _, _ = mod.atomic_boxscore_commit(cfg, row, payload, 60, 59, stale, row,
                                                 "details.json", "overrides.json", request=mock)
        self.assertFalse(ok)
        self.assertEqual(0, sum(method in ("POST", "PATCH") for method, *_ in calls))

        def conflict(method, path, body=None):
            if method == "PATCH":
                raise HTTPError(path, 422, "another commit", {}, None)
            return mock(method, path, body)

        ok, msg, _, _ = mod.atomic_boxscore_commit(cfg, row, payload, 60, 59, details, row,
                                                   "details.json", "overrides.json", request=conflict)
        self.assertFalse(ok)
        self.assertIn("HTTP 422", msg)

    def test_streamlit_entry_without_ocr(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:
            self.skipTest("Streamlit assente nell'ambiente locale")
        script = """
import pandas as pd
import dr2_import_center as imp
imp.IMPORT_READY = False
frame = pd.DataFrame([{"ID_Partita":"A01", "Girone":"Girone A", "Giornata":1,
    "Data":"Test","Casa":"AGS DIL. TORITTO","Trasferta":"Ospite","Punti_Casa":0,"Punti_Trasferta":0,
    "Stato":"Da giocare"}])
imp.render_import_center(frame, lambda _: {}, None, None, lambda *args: None)
"""
        app = AppTest.from_string(script).run()
        self.assertFalse(app.exception)
        app.radio(key="dr2_ic_mode").set_value("CSV / Boxscore Basketball Stats Assistant (completo)").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Boxscore strutturato" in m.value for m in app.markdown))
        self.assertTrue(any("Carica i due boxscore" in m.value for m in app.info))


if __name__ == "__main__":
    unittest.main()

"""Regression tests for the rendered Streamlit match boxscore."""
import re
import unittest
from streamlit.testing.v1 import AppTest


def rendered(rows, full):
    script = f"""
from app import render_lba_boxscore
render_lba_boxscore("Team A", "Coach", {rows!r}, {{}}, full_stats={full!r})
"""
    at = AppTest.from_string(script).run()
    if at.exception:
        raise AssertionError(str(at.exception))
    return next(m.value for m in at.markdown if "lba-box-card" in m.value)


def table_rows(html):
    return re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.DOTALL)


def cells(row, tag):
    return re.findall(rf"<{tag}(?:\s[^>]*)?>(.*?)</{tag}>", row)


def width(row):
    headers = re.findall(r"<th(?:\s[^>]*)?>", row)
    return sum(int(m.group(1)) if (m := re.search(r'colspan="(\d+)"', h)) else 1 for h in headers)


def player(pm, level="reduced"):
    return {"Giocatore": f"Test {pm}", "NUM": str(abs(pm)), "PUN": 5, "MIN": "12:30",
            "SF": True, "2PT_R": 1, "2PT_T": 4, "3PT_R": 0, "3PT_T": 3,
            "TL_R": 3, "TL_T": 6, "F_C": 1, "F_S": 4, "RIM_O": 2, "RIM_D": 3,
            "ST_D": 1, "ST_S": 1, "PAL_P": 2, "PAL_R": 1, "EFF": 9,
            "PM": pm, "IMPORT_LEVEL": level}


class BoxscoreTests(unittest.TestCase):
    def test_compact_signed_pm_and_alignment(self):
        rows = table_rows(rendered([player(7), player(-4), player(0)], False))
        self.assertEqual(11, width(rows[0]))
        self.assertEqual(11, len(cells(rows[1], "th")))
        self.assertEqual("+/-", cells(rows[1], "th")[-1])
        for row, expected in zip(rows[2:], ["+7", "-4", "0", "—"]):
            self.assertEqual(11, len(cells(row, "td")))
            self.assertEqual(expected, cells(row, "td")[-1])
        self.assertIn('class="pm-pos">+7', rows[2])
        self.assertIn('class="pm-neg">-4', rows[3])
        self.assertEqual("50", cells(rows[2], "td")[-2])

    def test_full_reduced_and_mixed_totals(self):
        rows = table_rows(rendered([player(7), player(-4, "full")], True))
        self.assertEqual(24, width(rows[0]))
        for row in rows[2:]:
            self.assertEqual(24, len(cells(row, "td")))
        unavailable = [5, 7, 8, 10, 11, 15, 16, 17, 18, 19, 20, 21, 22]
        for idx in unavailable:
            self.assertEqual("N/D", cells(rows[2], "td")[idx])
            self.assertEqual("N/D", cells(rows[-1], "td")[idx])
            self.assertNotEqual("N/D", cells(rows[3], "td")[idx])
        self.assertEqual("+7", cells(rows[2], "td")[-1])
        self.assertEqual("50", cells(rows[2], "td")[14])

    def test_full_keeps_verified_stats_and_empty_widths(self):
        rows = table_rows(rendered([player(7, "full")], True))
        self.assertEqual("25", cells(rows[2], "td")[8])
        self.assertEqual("5", cells(rows[2], "td")[17])
        self.assertEqual("9", cells(rows[2], "td")[22])
        self.assertNotIn("N/D", rows[-1])
        for full, expected in [(False,11), (True,24)]:
            empty = rendered([], full)
            self.assertIn(f'<td colspan="{expected}" style="padding:', empty)


if __name__ == "__main__":
    unittest.main()

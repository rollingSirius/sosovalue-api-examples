import unittest
from datetime import date

from backtest_data import DEMO, daily_rows


class DailyRowsTests(unittest.TestCase):
    def test_sorted_sessions_and_provisional_exclusion(self):
        rows = daily_rows(DEMO)
        self.assertEqual([row[0] for row in rows], [date(2025, 5, n) for n in range(5, 9)])
        self.assertEqual(rows[-1][1:], (104, 106, 102, 105, 980))

    def test_date_comes_from_session_and_zero_volume_survives(self):
        row = dict(DEMO["candles"][1], volume="0", bar_start_at="2025-05-08T00:00:00Z")
        values = daily_rows({"candles": [row]})[0]
        self.assertEqual((values[0], values[-1]), (date(2025, 5, 8), 0))

    def test_empty_or_pending_only(self):
        for bars in ([], DEMO["candles"][:1]):
            with self.assertRaisesRegex(ValueError, "No finalized"):
                daily_rows({"candles": bars})

    def test_fractional_adjusted_volume_is_not_rounded_to_a_share(self):
        bar = dict(DEMO["candles"][1], volume="1270.125")
        self.assertEqual(daily_rows({"candles": [bar]})[0][-1], 1270.125)

    def test_reject_duplicate_session(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            daily_rows({"candles": DEMO["candles"][1:2] * 2})

    def test_invalid_bar(self):
        for change in ({"high": "1"}, {"close": "nan"}, {"open": "inf"}, {"volume": "-1"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                daily_rows({"candles": [dict(DEMO["candles"][1], **change)]})


if __name__ == "__main__":
    unittest.main()

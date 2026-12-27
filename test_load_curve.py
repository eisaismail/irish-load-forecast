import unittest
from datetime import date, timedelta

from load_curve import evaluate, predict, profiles


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.target = date(2025, 11, 12)
        self.days = {self.target - timedelta(days=i): [5000 - i] * 96
                     for i in range(11)}

    def test_linear_drift(self):
        self.assertEqual(list(evaluate(self.days)), [
            (self.target, [(7, 7, 168), (0, 0, 0)])])

    def test_future_and_target_are_hidden(self):
        forecasts = predict(self.days, self.target)
        for i in range(2):
            self.days[self.target + timedelta(days=i)] = [1000] * 96
        self.assertEqual(forecasts, predict(self.days, self.target))

    def test_missing_lag_does_not_shift_dates(self):
        del self.days[self.target - timedelta(days=9)]
        self.assertEqual(list(evaluate(self.days)), [])

    def test_bad_days(self):
        rows = [{"REGION": "All Island", "ACTUAL DEMAND(MW)": "4100",
                 "DATE & TIME": f"1 November 2025 {i // 4:02}:{15 * (i % 4):02}"}
                for i in range(96)]
        self.assertEqual(len(profiles(rows)), 1)
        self.assertFalse(profiles(rows[:-1]))
        with self.assertRaises(ValueError):
            profiles(rows + rows[:1])
        rows[0]["ACTUAL DEMAND(MW)"] = "-"
        self.assertFalse(profiles(rows))
        rows[0]["ACTUAL DEMAND(MW)"] = "nan"
        with self.assertRaises(ValueError):
            profiles(rows)

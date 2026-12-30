import unittest
from datetime import date

from skill_usage import aggregate


class Usage(unittest.TestCase):
    def setUp(self):
        self.row = dict(id="a", date="2026-01-03", skills=["x", "y"], kind="work",
                        accepted=True, usd_micros=100)

    def report(self, *rows):
        return aggregate(rows, {"x", "y"}, date(2026, 1, 1), date(2026, 1, 3))

    def test_shared_cost_and_failed_work(self):
        r = self.report(self.row, dict(self.row, id="b", accepted=False),
                        dict(self.row, id="c", kind="experiment"),
                        dict(self.row, id="d", date="2026-01-04"))
        self.assertEqual(r["experiment"]["x"]["observed"], 1)
        self.assertEqual(r["work"]["_all"]["total_usd_micros"], 200)
        self.assertEqual(r["work"]["y"]["usd_micros_per_acceptance"], 200)

    def test_unknown_is_not_free(self):
        for key in ("usd_micros", "accepted"):
            r = self.report(self.row, dict(self.row, id="b", **{key: None}))
            self.assertIsNone(r["work"]["x"]["usd_micros_per_acceptance"])
        self.assertIsNone(self.report()["work"]["x"]["total_usd_micros"])

    def test_bad_data(self):
        self.assertRaises(ValueError, self.report, self.row, self.row)
        for change in [dict(skills=["z"]), dict(skills=["x", "x"]),
                       dict(usd_micros=-1), dict(accepted="yes")]:
            self.assertRaises(ValueError, self.report, dict(self.row, **change))

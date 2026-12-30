import unittest

from compare_skill_trials import summarize


class Comparison(unittest.TestCase):
    def setUp(self):
        self.study = dict(model="fixed", revision="r1", arms=["base", "skill"],
                          cases=["a", "b"], trials=[])
        self.rows = self.study["trials"]
        for case in self.study["cases"]:
            for arm in self.study["arms"]:
                for run in [2, 1]:
                    self.rows.append(dict(id=f"{case}-{arm}-{run}", case=case,
                                          arm=arm, run=run, scores=[run-1]*5))

    def test_pairs(self):
        self.assertEqual(summarize(self.study)["skill"],
                         dict(cases={"a": [0, 5], "b": [0, 5]}, total=10, mean=2.5))

    def test_missing(self):
        self.rows.pop()
        self.assertRaises(ValueError, summarize, self.study)

    def test_duplicate_and_invalid(self):
        for patch in [dict(run=1), dict(id=self.rows[1]["id"]), dict(scores=[0]*4),
                      dict(scores=[True]*5), dict(scores=[2]*5), dict(arm="unknown")]:
            with self.subTest(patch=patch):
                first = self.rows[0]
                self.rows[0] = dict(first, **patch)
                self.assertRaises(ValueError, summarize, self.study)
                self.rows[0] = first

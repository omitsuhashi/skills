import tempfile
import unittest
from pathlib import Path

from check import check
from setup import DEST, START, install


class Harness(unittest.TestCase):
    def setUp(self):
        self.repo = "org/repo"
        issue = {"number": 8, "state": "OPEN", "repository": {"nameWithOwner": self.repo}}
        pr = {**issue, "number": 9}
        self.forward = {"totalCount": 1, "nodes": [issue]}
        self.reverse = {"totalCount": 1, "nodes": [pr]}
        self.pr = {**pr, "baseRefName": "main", "body": "Closes #8\n\nEvidence",
                   "closingIssuesReferences": self.forward}
        self.issue = {**issue, "closedByPullRequestsReferences": self.reverse}

    def fetch(self, repo, kind, number):
        return {"nameWithOwner": repo, "defaultBranchRef": {"name": "main"},
                "pullRequest": self.pr, "issue": self.issue}

    def verify(self, expected=8):
        return check(self.repo, "pr", 9, expected, self.fetch)

    def test_both_directions(self):
        self.assertEqual(self.verify(), 8)
        self.assertEqual(self.verify(None), 8)
        with self.assertRaises(ValueError):
            self.verify(10)
        with self.assertRaises(ValueError):
            check(self.repo, "issue", 8, fetch=self.fetch)
        self.reverse.update(totalCount=0, nodes=[])
        self.assertEqual(check(self.repo, "issue", 8, fetch=self.fetch), 8)

    def test_body(self):
        for body in ("", "Refs #8", "Closes #8\n関連 #9", "Closes #8, #9",
                     "Closes #8\nFixes #8", "`Closes #8`", "Closes org/repo#8"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.pr["body"] = body
                self.verify()

    def test_mismatch(self):
        for obj, key, bad in [
            (self.pr, "baseRefName", "branch"), (self.pr, "state", "CLOSED"),
            (self.issue, "state", "CLOSED"), (self.forward, "totalCount", 0),
            (self.forward, "totalCount", 2), (self.reverse, "totalCount", 2),
            (self.forward["nodes"][0], "repository", {"nameWithOwner": "other/repo"}),
            (self.forward["nodes"][0], "number", 10),
            (self.reverse["nodes"][0], "number", 11),
        ]:
            original = obj[key]
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                obj[key] = bad
                self.verify()
            obj[key] = original

    def test_missing_data(self):
        with self.assertRaises(KeyError):
            check(self.repo, "pr", 9, fetch=lambda *_: {})

    def test_setup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            doc = root / "AGENTS.md"
            doc.write_bytes(b"existing\r\n")
            preview = install(root)
            self.assertFalse((root / DEST).exists())
            self.assertEqual(preview, install(root, True))
            self.assertEqual(install(root, True), [])
            self.assertTrue(doc.read_bytes().startswith(b"existing\r\n"))
            self.assertEqual(doc.read_text().count(START), 1)
            (root / DEST / "SKILL.md").write_text("local")
            with self.assertRaises(ValueError):
                install(root, True)

    def test_no_partial_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            doc = root / "AGENTS.md"
            doc.write_text(START)
            with self.assertRaises(ValueError):
                install(root, True)
            self.assertFalse((root / DEST).exists())
            doc.unlink()
            doc.symlink_to(root / "elsewhere")
            with self.assertRaises(ValueError):
                install(root, True)
            self.assertFalse((root / "elsewhere").exists())


if __name__ == "__main__":
    unittest.main()

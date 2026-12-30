"""Summarize one matched, blind-scored skill experiment (JSON)."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean


def summarize(study):
    cases = study["cases"]
    arms = study["arms"]
    if not (study["model"] and study["revision"] and cases and
            len(arms) >= 2 and len(set(arms)) == len(arms)):
        raise ValueError("Specify model, revision, cases and distinct arms")
    groups = defaultdict(dict)
    ids = set()
    for row in study["trials"]:
        case, arm, run = row["case"], row["arm"], row["run"]
        if case not in cases or arm not in arms or type(run) is not int or run < 1:
            raise ValueError("Unknown case, arm or invalid run")
        group = groups[case, arm]
        if not row["id"] or row["id"] in ids or run in group:
            raise ValueError("Duplicate or missing trial ID or repeated run")
        ids.add(row["id"])
        scores = row["scores"]
        if not isinstance(scores, list) or len(scores) != 5 or any(
                type(v) is not int or v not in (0, 1) for v in scores):
            raise ValueError("Expected five binary scores")
        group[run] = sum(scores)
    runs = set(groups[cases[0], arms[0]])
    if len(runs) < 2 or len(cases) != len(set(cases)) or any(
            set(groups[c, a]) != runs for c in cases for a in arms):
        raise ValueError("Need matching repetitions (at least two) in every cell")
    result = {}
    for arm in arms:
        cells = {c: [groups[c, arm][i] for i in sorted(runs)] for c in cases}
        points = [v for vs in cells.values() for v in vs]
        result[arm] = dict(cases=cells, total=sum(points), mean=mean(points))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(summarize(json.loads(args.study.read_text(encoding="utf-8"))),
                         ensure_ascii=False, indent=2))
    except (ValueError, TypeError, KeyError, OSError, IndexError) as exc:
        parser.error(str(exc))

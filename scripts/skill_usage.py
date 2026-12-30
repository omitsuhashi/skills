"""Aggregate an opt-in JSONL task log without reading prompts or credentials."""
import argparse
from datetime import date
import json
from pathlib import Path


def aggregate(events, skills, start, end):
    """One record per task or experimental conversation, including retries."""
    if end < start:
        raise ValueError("Invalid time window")
    seen = set()
    result = {}
    for kind in ("work", "experiment"):
        result[kind] = {name: [] for name in [*sorted(skills), "_all"]}
    for row in events:
        ident = row["id"]
        if not isinstance(ident, str) or not ident.strip() or ident in seen:
            raise ValueError("Missing or duplicate task ID")
        seen.add(ident)
        day = date.fromisoformat(row["date"])
        names = row["skills"]
        if (not isinstance(names, list) or not set(names) <= skills
                or len(set(names)) != len(names)):
            raise ValueError("Unknown or repeated skill")
        cost = row.get("usd_micros")
        if cost is not None and (type(cost) is not int or cost < 0):
            raise ValueError("Use nonnegative integer micro-USD or null")
        ok = row.get("accepted")
        if ok is not None and type(ok) is not bool:
            raise ValueError("Use true/false or null for accepted")
        group = result[row["kind"]]
        if start <= day <= end:
            for name in [*names, "_all"]:
                group[name].append((cost, ok))
    for group in result.values():
        for name, records in group.items():
            complete = bool(records) and all(c is not None for c, _ in records)
            total = sum(c for c, _ in records) if complete else None
            passed = sum(ok is True for _, ok in records)
            known = sum(ok is not None for _, ok in records)
            group[name] = dict(
                observed=len(records), outcomes_known=known, accepted=passed,
                costs_known=sum(c is not None for c, _ in records),
                total_usd_micros=total,
                usd_micros_per_acceptance=(
                    total / passed if complete and passed and known == len(records) else None
                ),
            )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("start", type=date.fromisoformat)
    parser.add_argument("end", type=date.fromisoformat)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    names = {p.parent.name for p in root.glob("skills/*/SKILL.md")}
    try:
        with args.log.open(encoding="utf-8") as file:
            rows = (json.loads(line) for line in file if line.strip())
            print(json.dumps(aggregate(rows, names, args.start, args.end), indent=2))
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))

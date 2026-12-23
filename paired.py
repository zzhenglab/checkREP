"""Recompute the paired article counts in Figure 1 from the individual assessments."""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
ARMS = ("si", "release")
DIMENSIONS = ("procedure", "numerical", "inference")
CRITERIA = {"P": (0,), "N": (1,), "I": (2,), "P+N": (0, 1), "P+N+I": (0, 1, 2)}


def rows(name, folder=DATA):
    with (folder / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def questions(folder=DATA):
    data = rows("questions", folder)
    lookup = {row["case"]: row for row in data}
    if len(lookup) != len(data) or any(not row["question"].strip() for row in data):
        raise ValueError("Missing or duplicate question")
    return lookup


def summarize(folder=DATA):
    selected = rows("selected", folder)
    eligible = {r["doi"] for r in selected if r["paired"] == "1"}
    assigned = rows("assessments", folder)
    groups, ids = {}, {}
    missing = 0
    for row in assigned:
        case, doi, arm = (row[k] for k in ("case", "doi", "arm"))
        arms = groups.setdefault(doi, {})
        if ids.setdefault(case, doi) != doi or arm not in ARMS or arm in arms:
            raise ValueError(f"Inconsistent assignment for {case}")
        values = tuple(row[k] for k in DIMENSIONS)
        if row["status"] == "technical" and not any(values):
            arms[arm] = None
            missing += 1
        elif row["status"] == "assessed" and set(values) <= {"supported", "contradicted", "indeterminate"}:
            arms[arm] = tuple(v == "supported" for v in values)
        else:
            raise ValueError(f"Invalid assessment for {case} {arm}")
    if (len(ids) != len(groups) or len(groups) != len(selected)
            or set(groups) != {r["doi"] for r in selected}
            or any(set(v) != set(ARMS) for v in groups.values())):
        raise ValueError("Assignment register does not match selected papers")
    complete = {doi for doi, arms in groups.items() if None not in arms.values()}
    if not complete or complete != eligible:
        raise ValueError("Complete pairs disagree with the selection register")
    if {k: v["doi"] for k, v in questions(folder).items()} != {k: v for k, v in ids.items() if v in complete}:
        raise ValueError("Question set does not match the complete pairs")
    result = {}
    for label, indices in CRITERIA.items():
        pairs = [tuple(all(groups[d][a][j] for j in indices) for a in ARMS) for d in complete]
        result[label] = (sum(x for x, y in pairs), sum(y for x, y in pairs),
                         pairs.count((False, True)), pairs.count((True, False)))
    return len(assigned), missing, len(complete), result


def main():
    n, missing, count, result = summarize()
    print(f"{n} assignments | {n - missing} assessed | {missing} technical losses | {count} complete papers")
    print("P = procedure, N = numerical result, I = inference")
    print("Endpoint       Paper + SI    Expanded     Gained   Lost")
    for label, (base, expanded, gains, losses) in result.items():
        print(f"{label:<15}{base:3} ({base/count:5.1%})  {expanded:3} ({expanded/count:5.1%})  {gains:5} {losses:6}")
    print(f"Numerical support without procedural support, expanded: {result['N'][1] - result['P+N'][1]}")


if __name__ == "__main__":
    main()

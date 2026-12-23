"""Score held-out calculations from record-level inputs and changed-input probes."""
import argparse
import csv
import json
import math
from pathlib import Path

INPUT = Path(__file__).resolve().parents[1] / 'data' / 'holdout_inputs.jsonl'
ARMS = dict(A='intact', B='damaged', C='agent_auto', R='rules_auto',
            D='agent_request', S='rules_request')


def close(value, target):
    return (type(value) in (int, float) and math.isfinite(value)
            and math.isclose(value, target, rel_tol=1e-8, abs_tol=1e-12))


def alignment(submission, table, expected):
    if not submission or submission.get('table') != table:
        return None
    pairs = submission.get('pairs')
    if not isinstance(pairs, list) or len(pairs) != len(expected):
        return None
    matched = {}

    def place(i, seen):
        row = pairs[i]
        if not isinstance(row, list) or len(row) != 6 or any(type(v) != int for v in row[:4]):
            return False
        for j, target in enumerate(expected):
            if j in seen or row[:4] != target[:4] or not all(close(row[k], target[k]) for k in (4, 5)):
                continue
            seen.add(j)
            if j not in matched or place(matched[j], seen):
                matched[j] = i
                return True
        return False

    if all(place(i, set()) for i in range(len(pairs))):
        return [matched[j] for j in range(len(expected))]
    return None


def supported(reference, attempt):
    result = attempt['original']
    order = alignment(result, reference['table'], reference['pairs'])
    if order is None or alignment(attempt['probe'], reference['table'], reference['probe']) is None:
        return False
    values = result.get('z')
    if not isinstance(values, list) or len(values) != len(order):
        return False
    if not all(close(values[i], reference['scores'][j]) for j, i in enumerate(order)):
        return False
    best, same = result.get('best'), result.get('same')
    if type(best) != int or not 1 <= best <= len(order):
        return False
    row = result['pairs'][best - 1]
    options = [j for j, v in enumerate(reference['pairs']) if row[:4] == v[:4]]
    if len(options) > 1:
        options = [j for j in options if all(close(row[k], reference['pairs'][j][k]) for k in (4, 5))]
    return (len(options) == 1 and options[0] in reference['optimal']
            and type(same) == int and same == reference['retained']
            and close(result.get('mean'), reference['mean']))


def calculate(path=INPUT):
    results = []
    seen = set()
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            item = json.loads(line)
            row = dict(study=item['study'], group=item['group'])
            if item['doi'] in seen:
                raise ValueError('Duplicate article')
            seen.add(item['doi'])
            for attempt in item['reads']:
                score = int(supported(item['reference'], attempt))
                for arm in attempt['arms']:
                    if ARMS[arm] in row:
                        raise ValueError('Duplicate assignment')
                    row[ARMS[arm]] = score
            if not set(ARMS.values()) <= row.keys():
                raise ValueError('Missing assignment')
            for method in ('agent', 'rules'):
                cells = row[method + '_cells'] = item[method + '_cells']
                row[method + '_single'] = row[method + ('_request' if cells <= 1 else '_auto')]
            results.append(row)
    if not results or len(results) != len({r['study'] for r in results}):
        raise ValueError('Empty input or duplicate study ID')
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=INPUT)
    parser.add_argument('--out', type=Path, help='Optional new CSV with one row per study')
    args = parser.parse_args()
    rows = calculate(args.input)
    if args.input.resolve() == INPUT.resolve():
        with INPUT.with_name('holdout_rerun.csv').open(encoding='utf-8') as stream:
            summary, = csv.DictReader(stream)
        print(f"Reported rerun (aggregate only): {summary['arm']} "
              f"{summary['joint_support']}/{summary['studies']}")
        print("Recalculated from archived article records:")
    for name in (*ARMS.values(), 'agent_single', 'rules_single'):
        print(f"{name:16} {sum(r[name] for r in rows)}/{len(rows)}")
    if args.out:
        with args.out.open('x', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

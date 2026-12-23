"""Independent numerical calculations for two questions in the paired study."""
import csv
import math
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / "demo" / "paired"
REFERENCE = {"M10087": (0.58, 0.005, "log P units"), "R30075": (0.6, 0.05, "kcal/mol")}


def calculate(case, path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if case == "M10087":
        ids = {f"SM{i}" for i in range(25, 47)}
        if len(rows) != len(ids) or {r["compound"] for r in rows} != ids:
            raise ValueError("Expected one record per compound from SM25 through SM46")
        errors = [float(r["TFE_MLR_log_PN"]) - float(r["experimental_log_PN"]) for r in rows]
        result = math.sqrt(math.fsum(v*v for v in errors) / len(errors))
    elif case == "R30075":
        ids = {f"{hand}-TS{n}{'I' * spin}": str(spin)
               for hand in "SR" for n in (1, 2, 3) for spin in (1, 3)}
        if len(rows) != len(ids) or {r["transition_state"]: r["multiplicity"] for r in rows} != ids:
            raise ValueError("Check all twelve configurations and multiplicities")
        barriers = {r["transition_state"]: float(r["barrier_kcal_per_mol"]) for r in rows}
        if not all(math.isfinite(v) for v in barriers.values()):
            raise ValueError("Invalid barrier")
        s, r = (min(v for k, v in barriers.items() if k.startswith(hand)) for hand in "SR")
        result = s - r
    else:
        raise ValueError("No local reference calculation for this case")
    if not math.isfinite(result):
        raise ValueError("Non-finite result")
    return result


if __name__ == "__main__":
    for case, (printed, tol, unit) in REFERENCE.items():
        value = calculate(case, FOLDER / (case + ".csv"))
        print(f"{case}: {value:.6f} {unit} (reported {printed}, tolerance {tol})")
        if not math.isclose(value, printed, abs_tol=tol, rel_tol=0):
            raise SystemExit("Outside tolerance")

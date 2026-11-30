"""TIPPI acceptance on a single rolling window of pseudo-iterations.

Only those two scientific checks control acceptance. Missing/nonfinite data
cannot be evaluated. Restarts retain history up to the resumed checkpoint.
Historical exporters keep their filenames; this does not introduce pilots.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics

WALLS = ("Wall_1_1", "Wall_1_2", "Wall_2_1", "Wall_2_2", "Room_ceiling", "Room_Floor")
VERSION = "campaign_rolling200_20k_20261005"


def read_rows(path):
    if not path.is_file():
        return []
    with path.open() as stream:
        # A monitor can read concurrently with the writer: ignore an unfinished
        # last line, and reevaluate it on the next polling pass.
        lines = stream.readlines()
    if lines and not lines[-1].endswith("\n"):
        lines.pop()
    result = []
    for row in csv.DictReader(lines):
        if None in row or any(v is None for v in row.values()):
            raise ValueError(f"Invalid CSV structure in {path}")
        values = {k.strip(): float(v) for k, v in row.items()}
        if not all(math.isfinite(v) for v in values.values()):
            raise ValueError(f"Nonfinite data in {path}")
        result.append(values)
    return result


def slope(rows, key):
    x = [r["time_step"] for r in rows]
    y = [r[key] for r in rows]
    xm, ym = statistics.mean(x), statistics.mean(y)
    return sum((a-xm)*(b-ym) for a, b in zip(x, y)) / sum((a-xm)**2 for a in x)


def history_segments(run):
    """Return the actual restart chain, excluding discarded checkpoint tails."""
    segments, seen, ceiling = [], set(), math.inf
    while True:
        if run.name in seen:
            raise ValueError("Cyclic restart history")
        seen.add(run.name)
        segments.append((run, ceiling))
        metadata = run / "execution.json"
        state = json.loads(metadata.read_text()) if metadata.exists() else {}
        source = state.get("restart_from_run")
        if not source:
            break
        if Path(source).name != source or source in (".", ".."):
            raise ValueError("Invalid restart source run")
        ceiling = min(ceiling, int(state["restart_iteration"]))
        run = run.parent / source
        if not (run / "execution.json").is_file():
            raise ValueError("Missing restart history metadata")
    return list(reversed(segments))


def merged_rows(segments, relative, key):
    rows = {}
    for folder, ceiling in segments:
        for row in read_rows(folder / relative):
            iteration = int(row[key])
            if iteration <= ceiling:
                rows[iteration] = row
    return [rows[i] for i in sorted(rows)]


def evaluate(run, power, window=200, period=10):
    if not (math.isfinite(power) and power > 0 and window >= 4 * period and period > 0):
        raise ValueError("Positive power and at least four profile samples per window required")
    run = Path(run)
    result = {"criteria_version": VERSION, "accepted": False, "status": "waiting_for_outputs",
              "window_iterations": window, "consecutive_windows": 1,
              "thresholds": {"energy_fraction": .01, "profile_drift_K_per_window": .3,
                             "profile_block_change_K": .3},
              "averaging_basis": "pseudo_iterations_not_physical_time",
              "power_W": power}
    segments = history_segments(run)
    history = merged_rows(segments, "pilot_history.csv", "iteration")
    walls = merged_rows(segments, "monitoring/walls_balances.csv", "time_step")
    profiles = {p.parent.name: merged_rows(segments, p.relative_to(run), "time_step")
                for p in (run / "profiles").glob("*/results_profile.csv")
                if p.parent.name == "Profile_moyen" or p.parent.name.startswith("Wall_")}
    if not history or not walls or len(profiles) != 15 or not all(profiles.values()):
        return result
    end = int(min(history[-1]["iteration"], walls[-1]["time_step"],
                  *(rows[-1]["time_step"] for rows in profiles.values())))
    start = end - window
    result.update(first_iteration=int(history[0]["iteration"]), last_iteration=end)
    if history[0]["iteration"] > start + 1:
        return dict(result, status="insufficient_iteration_history")
    wall_by_iter = {int(r["time_step"]): r for r in walls}
    balances = []
    for row in history:
        i = int(row["iteration"])
        if not start < i <= end or i not in wall_by_iter:
            continue
        external = sum(wall_by_iter[i][name + "_ext_cv"] for name in WALLS)
        defect = power - row["Qvent_upwind_estimate_W"] - external - row["Qrad_openings_W"] - row["Qdiff_openings_W"]
        balances.append({"iteration": i, "defect_W": defect, "Qext_W": external})
    if len(balances) < window // 2 - 1:
        return dict(result, status="incomplete_balance_window")
    maximum_drift, maximum_change, means, spans = 0., 0., {}, {}
    for name, series in profiles.items():
        whole = [r for r in series if start < r['time_step'] <= end]
        if len(whole) < window // period - 1:
            return dict(result, status="incomplete_profile_window")
        if name == "Profile_moyen" and any(whole[-1][f"l_{i}_weigth"] <= 0 for i in range(30)):
            raise ValueError("Empty air profile layer")
        # Two half-window averages estimate drift using only these 200 steps;
        # this requires no earlier window or consecutive acceptance checks.
        middle = start + window / 2
        chunks = [[r for r in whole if r['time_step'] <= middle],
                  [r for r in whole if r['time_step'] > middle]]
        if any(len(rows) < window // (2 * period) - 1 for rows in chunks):
            return dict(result, status="incomplete_profile_window")
        block_means = [[statistics.mean(r[f"l_{i}_mean"] for r in rows)
                        for i in range(30)] for rows in chunks]
        for i in range(30):
            # Raw least-squares slope remains a diagnostic for oscillations.
            maximum_drift = max(maximum_drift, abs(slope(whole, f"l_{i}_mean")) * window)
            maximum_change = max(maximum_change,
                                 abs(block_means[1][i]-block_means[0][i]))
        means[name] = [statistics.mean(r[f"l_{i}_mean"] for r in whole) for i in range(30)]
        spans[name] = [max(r[f"l_{i}_mean"] for r in whole)-min(r[f"l_{i}_mean"] for r in whole)
                       for i in range(30)]
    energy_means = [statistics.mean(r["defect_W"] for r in balances)]
    maximum_energy = abs(energy_means[0]) / power
    checks = {"global_energy_without_storage": maximum_energy < .01,
              "profile_drift": maximum_change < .3}
    accepted = all(checks.values())
    result.update(accepted=accepted, status="accepted" if accepted else "continue_with_restart",
                  checks=checks, max_global_defect_fraction=maximum_energy,
                  max_instantaneous_global_defect_fraction=max(abs(r["defect_W"]) / power for r in balances),
                  max_profile_drift_K_per_window=maximum_change,
                  diagnostic_raw_slope_K_per_window=maximum_drift,
                  max_profile_block_change_K=maximum_change,
                  Smax_K=max(means["Profile_moyen"]) - min(means["Profile_moyen"]),
                  profiles_mean=means, profiles_last_block=means, profiles_peak_to_peak_K=spans,
                  averaging_start_exclusive=start, averaging_end_inclusive=end,
                  energy_block_mean_W=energy_means)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("power_W", type=float)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.run, args.power_W), indent=2))

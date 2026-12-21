"""Recalculate the statistics in NFP-簡報.html from the two local CSVs."""

import csv
from argparse import ArgumentParser
from collections import defaultdict
from datetime import date
from pathlib import Path
from pprint import pprint
from random import Random
from statistics import correlation, mean, median, quantiles


DATA = Path(__file__).resolve().parent
MIN_TRAIN = 36
MIN_INTERVAL_ERRORS = 12
PAYROLL_NEAR_K = 30
YIELD_MOVE_BP = 5
PHASES = ("pre_zero", "zero", "hikes", "after_cut")
FORECAST_FIELDS = ("payroll_forecast", "unemployment_forecast", "wage_forecast")
# The December 2025 report followed the September reference month with no October U-3.
MISSING_PREVIOUS_MONTH = date(2025, 12, 16)


def observations(filename):
    with (DATA / filename).open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            day = date.fromisoformat(row.pop("date"))
            values = {
                key: float(value) if value.strip() else None
                for key, value in row.items()
                if not key.endswith("_url")
            }
            yield day, values


def signed(value, tolerance=0):
    if value < -tolerance:
        return -1
    return int(value > tolerance)


def percentile_band(errors):
    cutoffs = quantiles(errors, n=10, method="inclusive")
    return cutoffs[0], cutoffs[-1]


def linear_prediction(history, x, w):
    """OLS with intercept and two inputs fitted to past payroll surprises."""
    xs, ws, ys = zip(*history)
    x_mean, w_mean, y_mean = map(mean, (xs, ws, ys))
    xx = ww = xw = xy = wy = 0.0
    for hx, hw, hy in history:
        dx, dw, dy = hx - x_mean, hw - w_mean, hy - y_mean
        xx += dx * dx
        ww += dw * dw
        xw += dx * dw
        xy += dx * dy
        wy += dw * dy
    determinant = xx * ww - xw * xw
    return y_mean + ((ww * xy - xw * wy) * (x - x_mean)
                   + (xx * wy - xw * xy) * (w - w_mean)) / determinant


def backtest(rows, exclude_2020=False):
    history, errors, predictions = [], [], {}
    for day, inputs, surprise in rows:
        if exclude_2020 and day.year == 2020:
            continue
        if len(history) >= MIN_TRAIN:
            forecast = linear_prediction(history, *inputs)
            error = surprise - forecast
            covered = None
            if len(errors) >= MIN_INTERVAL_ERRORS:
                lower, upper = percentile_band(errors)
                covered = lower <= error <= upper
            predictions[day] = (surprise, forecast, error, covered)
            errors.append(error)
        history.append((*inputs, surprise))
    return predictions


def score(predictions):
    surplus, adjustments, errors, intervals = zip(*predictions)
    directions = [
        signed(actual) == signed(predicted)
        for actual, predicted in zip(surplus, adjustments)
        if actual != 0
    ]
    interval_trials = [covered for covered in intervals if covered is not None]
    return {
        "n": len(errors),
        "market_mae": mean(map(abs, surplus)),
        "model_mae": mean(map(abs, errors)),
        "median_abs_error": median(map(abs, errors)),
        "direction": (sum(directions), len(directions)),
        "always_above": (sum(actual > 0 for actual in surplus), len(directions)),
        "interval": (sum(interval_trials), len(interval_trials)),
        "error_p10_p90": percentile_band(errors),
    }


def paired_mae_interval(predictions):
    """Circular six-event block bootstrap of model MAE minus consensus MAE."""
    differences = [abs(error) - abs(actual) for actual, _, error, _ in predictions]
    n = len(differences)
    rng = Random(20261202)
    draws = []
    for _ in range(5000):
        starts = [rng.randrange(n) for _ in range(0, n, 6)]
        draw = [differences[(start + offset) % n] for start in starts for offset in range(6)]
        draws.append(mean(draw[:n]))
    limits = quantiles(draws, n=40, method="inclusive")
    return limits[0], limits[-1]


def event_phase(day):
    if day < date(2020, 3, 15):
        return "pre_zero"
    if day < date(2022, 3, 16):
        return "zero"
    if day < date(2024, 9, 18):
        return "hikes"
    return "after_cut"


def event_links(events):
    pairs = (
        ("surprise", "yield_bp"),
        ("yield_bp", "ndx"),
        ("surprise", "ndx"),
        ("revision", "yield_bp"),
        ("revision", "ndx"),
    )
    results = {}
    for x, y in pairs:
        matched = [(row[x], row[y]) for row in events if None not in (row[x], row[y])]
        xs, ys = zip(*matched)
        results[f"{x} / {y}"] = (len(xs), correlation(xs, ys))
    return results


def write_records(output, filename, columns, rows):
    output.mkdir(parents=True, exist_ok=True)
    with (output / filename).open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        writer.writerows(rows)


def export_inputs(releases, model_rows, full, without_2020, events):
    output = DATA / "analysis"
    inputs = {day: predictors for day, predictors, _ in model_rows}
    write_records(output, "payroll-backtest.csv", (
        "release_date", "training_sample", "actual_k", "consensus_k",
        "expected_unemployment_change_pp", "wage_consensus_pct",
        "model_forecast_k", "market_error_k", "model_error_k", "interval_hit",
    ), (
        (day, sample_name, releases[day]["payroll_actual"], releases[day]["payroll_forecast"],
         round(inputs[day][0], 6), inputs[day][1],
         round(releases[day]["payroll_forecast"] + adjustment, 6), surprise, round(error, 6),
         "" if covered is None else int(covered))
        for sample_name, sample in (("all", full), ("exclude_2020", without_2020))
        for day, (surprise, adjustment, error, covered) in sample.items()
    ))
    write_records(output, "release-events.csv", (
        "release_date", "policy_phase", "payroll_surprise_k", "two_month_net_revision_k",
        "unemployment_surprise_pp", "wage_surprise_pp", "ndx_close_return_pct", "yield_change_bp",
    ), (
        (row["date"], event_phase(row["date"]), row["surprise"], row["revision"],
         row["u_gap"], row["w_gap"], round(row["ndx"], 8), row["yield_bp"])
        for row in events
    ))


def main(export=False):
    releases = dict(sorted(observations("employment-releases.csv")))
    market = sorted(observations("market-daily.csv"))
    trading = [(day, row) for day, row in market if row["ndx_close"] is not None]
    daily = {}
    for (_, previous), (day, today) in zip(trading, trading[1:]):
        ndx = (today["ndx_close"] / previous["ndx_close"] - 1) * 100
        yields = (today["yield_daily"], previous["yield_daily"])
        daily[day] = (ndx, round((yields[0] - yields[1]) * 100, 6) if None not in yields else None)

    model_rows, common_2022, events, unemployment = [], [], [], []
    previous = None
    for day, row in releases.items():
        actual, u, w = (row[k] for k in ("payroll_actual", "unemployment_actual", "wage_actual"))
        prior_u = None
        if previous is not None and 20 <= (day - previous[0]).days <= 45 and day != MISSING_PREVIOUS_MONTH:
            prior_u = previous[1]
            unemployment.append((day, actual, u, u - prior_u, w))
        previous = (day, u)

        if any(row[key] is None for key in FORECAST_FIELDS):
            continue
        surprise = actual - row["payroll_forecast"]
        if day.year >= 2022:
            common_2022.append(surprise)
        if prior_u is not None:
            expected_change = row["unemployment_forecast"] - prior_u
            model_rows.append((day, (expected_change, row["wage_forecast"]), surprise))
        if day in daily:
            ndx, yield_bp = daily[day]
            revisions = (row["revision_1"], row["revision_2"])
            events.append({
                "date": day,
                "u_gap": round(u - row["unemployment_forecast"], 6),
                "w_gap": round(w - row["wage_forecast"], 6),
                "surprise": surprise,
                "revision": sum(revisions) if None not in revisions else None,
                "ndx": ndx,
                "yield_bp": yield_bp,
            })

    full = backtest(model_rows)
    without_2020 = backtest(model_rows, exclude_2020=True)
    if export:
        export_inputs(releases, model_rows, full, without_2020, events)
    shared = sorted(full.keys() & without_2020.keys())
    absolute_errors = list(map(abs, common_2022))
    print("2022 onward market n, MAE, median:", len(absolute_errors), mean(absolute_errors), median(absolute_errors))
    coverage = []
    for index in range(MIN_INTERVAL_ERRORS, len(common_2022)):
        lower, upper = percentile_band(common_2022[:index])
        coverage.append(lower <= common_2022[index] <= upper)
    print("Market consensus error P10/P90, rolling coverage:",
          percentile_band(common_2022), (sum(coverage), len(coverage)))
    print("Training pool:", len(model_rows), model_rows[0][0], model_rows[-1][0])
    print("Full backtest:", min(full), max(full))
    pprint(score(full.values()))
    print("Paired 95% MAE-difference interval:", paired_mae_interval(full.values()))
    print("Exclude 2020 from training, compare on common dates:", shared[0], shared[-1])
    pprint({"includes_2020": score([full[day] for day in shared]),
            "excludes_2020": score([without_2020[day] for day in shared])})
    print("Paired 95% MAE-difference interval, excludes 2020:", paired_mae_interval([without_2020[day] for day in shared]))
    for year in (2016, 2022):
        sample = [row[1:] for row in unemployment if row[0].year >= year]
        payroll, u, u_change, w = zip(*sample)
        print("Release-date start year, matched n, r(payroll,U), r(payroll,dU), r(U,W):",
              year, len(sample), correlation(payroll, u), correlation(payroll, u_change), correlation(u, w))

    print("Events:", len(events), events[0]["date"], events[-1]["date"])
    for tolerance in (0, 0.1):
        groups = defaultdict(list)
        for row in events:
            groups[signed(row["u_gap"], tolerance), signed(row["w_gap"], tolerance)].append(row["ndx"])
        print("Unemployment / wage tolerance:", tolerance)
        for u in (-1, 0, 1):
            for w in (-1, 0, 1):
                returns = groups[u, w]
                print(u, w, len(returns), mean(returns) if returns else None, median(returns) if returns else None)
    print("Event correlations (pairwise n, Pearson r):")
    pprint(event_links(events))
    print("Event correlations without 2020:")
    pprint(event_links([row for row in events if row["date"].year != 2020]))
    joint = defaultdict(list)
    for row in events:
        if row["revision"] is not None:
            joint[signed(row["surprise"]), signed(row["revision"])].append(row)
    print("Surprise / revision signs, n, mean yield bp, mean NDX return:")
    for (surprise, revision), sample in sorted(joint.items()):
        yields = [row["yield_bp"] for row in sample if row["yield_bp"] is not None]
        print(surprise, revision, len(sample), mean(yields) if yields else None,
              mean(row["ndx"] for row in sample))
    by_yield = defaultdict(list)
    for row in events:
        move = row["yield_bp"]
        if move is None:
            continue
        yield_group = 0 if abs(move) < YIELD_MOVE_BP else signed(move)
        by_yield[signed(row["surprise"], PAYROLL_NEAR_K), yield_group].append(row["ndx"])
    print("Payroll surprise / 2Y move, n, mean return, median return, positive days:")
    for (surprise, move), returns in sorted(by_yield.items()):
        print(surprise, move, len(returns), mean(returns), median(returns),
              sum(value > 0 for value in returns))
    for phase in PHASES:
        sample = [row for row in events if event_phase(row["date"]) == phase]
        print("Policy phase:", phase, "n=", len(sample))
        pprint(event_links(sample))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true", help="save backtest and event rows as local CSVs")
    main(export=parser.parse_args().export)

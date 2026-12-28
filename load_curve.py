"""Replay tomorrow's load curve from completed local calendar days."""
import csv
import random
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from math import isfinite
from statistics import mean, median


def profiles(records):
    days = defaultdict(dict)
    for row in records:
        if row["REGION"].strip() != "All Island":
            raise ValueError("Expected All Island data")
        t = datetime.strptime(row["DATE & TIME"].strip(), "%d %B %Y %H:%M")
        slot = 4 * t.hour + t.minute // 15
        day = days[t.date()]
        if t.minute % 15 or slot in day:
            raise ValueError(f"Invalid or duplicate quarter-hour at {t}")
        raw = row["ACTUAL DEMAND(MW)"].strip()
        value = None if raw in ("", "-") else float(raw)
        if value is not None and (not isfinite(value) or value <= 0):
            raise ValueError(f"Invalid demand at {t}")
        day[slot] = value
    return {d: [points[i] for i in range(96)] for d, points in days.items()
            if len(points) == 96 and None not in points.values()}


def predict(days, date):
    # Compare each recent day with the same weekday a week earlier.
    prior = lambda lag: days[date - timedelta(days=lag)]
    weekly = prior(7)
    drift = median(mean(prior(i)) - mean(prior(i + 7)) for i in (1, 2, 3))
    return weekly, [mw + drift for mw in weekly]


def evaluate(days):
    for date in sorted(days):
        try:
            curves = predict(days, date)
        except KeyError:
            continue
        actual = days[date]
        scores = []
        for curve in curves:
            mae = mean(abs(a - f) for a, f in zip(actual, curve, strict=True))
            peak = abs(max(actual) - max(curve))
            shortfall = sum(max(a - f, 0) for a, f in zip(actual, curve, strict=True)) / 4
            scores.append((mae, peak, shortfall))
        yield date, scores


def interval(deltas, width=3):
    """Paired circular block bootstrap over consecutive test days."""
    rng = random.Random(42)
    n = len(deltas)
    draws = []
    for _ in range(5000):
        sample = []
        while len(sample) < n:
            start = rng.randrange(n)
            sample.extend(deltas[(start + i) % n] for i in range(width))
        draws.append(mean(sample[:n]))
    draws.sort()
    return draws[125], draws[4874]


def report(days):
    runs = list(evaluate(days))
    if len(runs) < 7:
        raise ValueError("Need at least seven scored days")
    first, last = runs[0][0], runs[-1][0]
    print(f"{first} to {last}, {len(runs)} scored days, {len(days)} complete profiles")
    for idx, name in enumerate(("weekly", "drift")):
        metrics = zip(*(scores[idx] for _, scores in runs), strict=True)
        print(name, *(f"{mean(column):.2f}" for column in metrics))
    deltas = [adjusted[0] - weekly[0] for _, (weekly, adjusted) in runs]
    print("Days improved:", sum(x < 0 for x in deltas))
    if (last - first).days + 1 == len(runs):
        print("MAE change, MW (95% interval):", *(f"{v:.2f}" for v in
                                                (mean(deltas), *interval(deltas))))


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as source:
        report(profiles(csv.DictReader(source, skipinitialspace=True)))

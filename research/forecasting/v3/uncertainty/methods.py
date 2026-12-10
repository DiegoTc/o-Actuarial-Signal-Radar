"""Interval candidates over observable, ordered residuals. No point model fitting."""
import hashlib
import json
import math
from pathlib import Path
from statistics import median

import numpy as np

PROTOCOL_PATH = Path(__file__).with_name("protocol.json")
P = json.loads(PROTOCOL_PATH.read_bytes())
LEVELS = (80, 95)
METHODS = ("empirical", "conformal", "block_bootstrap", "adaptive")


def month_index(day):
    return int(day[:4]) * 12 + int(day[5:7])


def eligible(pool, decision, strict):
    return sorted((r for r in pool if r["actual"] is not None and r["origin"] < decision["origin"]
                   and r["target"] <= decision["origin"]
                   and (not strict or r["target_simulated_availability"] <= decision["origin"])),
                  key=lambda r: r["target"])


def residual(row):
    return row["actual"] - row["point"]


def equal_tailed(values, level):
    alpha = (100 - level) / 200
    return tuple(float(x) for x in np.quantile(values, [alpha, 1 - alpha], method="linear"))


def conformal(values, level):
    rank = ((len(values) + 1) * level + 99) // 100
    if rank > len(values):
        return None
    radius = sorted(map(abs, values))[rank - 1]
    return -radius, radius


def contiguous_blocks(dates, length):
    months = list(map(month_index, dates))
    return [list(range(i, i + length)) for i in range(len(months) - length + 1)
            if months[i + length - 1] - months[i] == length - 1]


def rng_for(seed, key):
    salt = int.from_bytes(hashlib.sha256(repr(key).encode()).digest()[:8], "big")
    return np.random.default_rng(seed ^ salt)


def bootstrap(values, dates, level, length):
    cfg = P["bootstrap"]
    blocks = contiguous_blocks(dates, length)
    if len(blocks) < cfg["min_blocks"]:
        return None
    rng = rng_for(cfg["seed"], (dates, length))
    # Moving non-circular blocks preserve order locally and never span missing months.
    picks = rng.integers(len(blocks), size=(cfg["replicates"], math.ceil(len(values) / length)))
    sample = np.asarray(values)[np.asarray(blocks)[picks].reshape(cfg["replicates"], -1)[:, :len(values)]]
    a = (100 - level) / 200
    low, high = np.quantile(sample, [a, 1 - a], axis=1, method="linear")
    return float(np.median(low)), float(np.median(high))


def historical_scale(pool, row, window):
    cfg = P["adaptive"]
    errors = [abs(residual(r)) for r in eligible(pool, row, strict=True)][-window:]
    return max(median(errors), cfg["min_scale"]) if len(errors) >= cfg["min_scale_history"] else None


def choose_settings(development):
    cfg = P["bootstrap"]
    dev = sorted(development, key=lambda r: r["target"])
    adjacent = [(residual(a), residual(b)) for a, b in zip(dev, dev[1:])
                if month_index(b["target"]) - month_index(a["target"]) == 1]
    corr = None
    if len(adjacent) >= cfg["min_development_adjacent_pairs"]:
        x, y = np.asarray(adjacent).T
        if x.std() and y.std():
            corr = float(np.corrcoef(x, y)[0, 1])
    block = cfg["candidate_blocks"][1] if corr is not None and corr >= cfg["development_lag1_threshold"] else cfg["candidate_blocks"][0]

    adaptive = P["adaptive"]
    windows = adaptive["candidate_windows"]
    paired = []
    for row in dev:
        scales = [historical_scale(dev, row, window) for window in windows]
        if all(x is not None for x in scales):
            target = abs(residual(row))
            paired.append([abs(x - target) for x in scales])
    window = adaptive["default_window"]
    if len(paired) >= adaptive["min_development_test_cases"]:
        losses = np.mean(paired, axis=0)
        window = min(zip(losses, windows))[1]
    return dict(block=block, development_lag1=corr, development_adjacent_n=len(adjacent),
                adaptive_window=window, development_scale_n=len(paired))


def calibrated(method, level, row, pool, development, choice):
    errors = [residual(r) for r in pool]
    if method == "empirical":
        return (equal_tailed(errors, level) if len(errors) >= P["baseline_min_n"] else None, pool)
    minimum = P["alternative_min_n_80"] if level == 80 else (
        19 if method == "conformal" else P["empirical_alternatives_min_n_95"])
    used = pool
    offsets = None
    if method == "adaptive":
        window = choice["adaptive_window"]
        history = [*development, *pool]
        scaled = [(r, historical_scale(history, r, window)) for r in pool]
        used = [r for r, scale in scaled if scale is not None]
        current = historical_scale(history, row, window)
        if len(used) >= minimum and current is not None:
            offsets = tuple(q * current for q in equal_tailed([residual(r) / s for r, s in scaled if s is not None], level))
    elif len(errors) >= minimum:
        offsets = conformal(errors, level) if method == "conformal" else bootstrap(
            errors, [r["target"] for r in pool], level, choice["block"])
    return offsets, used


def winkler(actual, lo, hi, level):
    if lo > hi or not all(math.isfinite(v) for v in (actual, lo, hi)):
        raise ValueError("Invalid interval")
    alpha = (100 - level) / 100
    return hi - lo + (2 / alpha) * max(lo - actual, actual - hi, 0.)

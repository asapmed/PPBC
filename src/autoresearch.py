"""Sensitivity and endpoint Pareto analysis for the Food-101 seminar table."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path


def resources(row):
    return tuple(Fraction(row[k]) for k in ("uplink_tb", "downlink_tb", "client_memory_gb"))


def objectives(row):
    up, down, memory = resources(row)
    return -Fraction(row["accuracy_pct"]), up + down, memory


def dominates(a, b):
    return all(x <= y for x, y in zip(a, b)) and a != b


def save(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def analyze(data, output):
    with data.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    output.mkdir(parents=True, exist_ok=True)
    costs, endpoints = [], []
    for split in dict.fromkeys(r["split"] for r in rows):
        group = [r for r in rows if r["split"] == split]
        base = next(r for r in group if r["method"] == "FedAvg")
        u0, d0, _ = resources(base)
        for row in group:
            name = row["method"]
            up, down, _ = resources(row)
            dominators = [r["method"] for r in group if dominates(objectives(r), objectives(row))]
            endpoints.append((split, name, row["accuracy_pct"], float(up + down),
                              row["client_memory_gb"], int(not dominators), "|".join(dominators)))
            if name in ("PPBC", "PPBC+"):
                cap = Fraction(3, 2)
                assert down > cap * d0 and up < cap * u0
                threshold = (cap * u0 - up) / (down - cap * d0)
                ratios = [(up + w * down) / (u0 + w * d0) for w in (0, Fraction(1, 4), 1)]
                costs.append((split, name, str(threshold), f"{float(threshold):.6f}",
                              *(f"{float(r):.6f}" for r in ratios)))
    save(output / "cost_sensitivity.csv",
         ("split", "method", "lambda_max_exact", "lambda_max", "ratio_0", "ratio_0.25", "ratio_1"), costs)
    save(output / "pareto_endpoints.csv",
         ("split", "method", "accuracy_pct", "total_tb", "client_memory_gb", "nondominated", "dominators"), endpoints)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data/food101.csv"))
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    analyze(args.data, args.output)

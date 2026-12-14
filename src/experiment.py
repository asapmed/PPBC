"""Reanalyze the reported Food-101 endpoints. Uses the Python standard library."""
import csv
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPLITS = ["homogeneous", "dir_0.5", "dir_0.1"]
METHODS = ["FedAvg", "FedProx", "PPBC", "PPBC+"]


def main():
    with (ROOT / "data/food101.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    data = {(row["method"], row["split"]): row for row in rows}
    expected = {(method, split) for method in METHODS for split in SPLITS}
    if set(data) != expected or len(data) != len(rows):
        raise ValueError("Each method and split must occur exactly once.")

    lines = [
        "Source: Food-101, FasterViT, 200 clients; 12 reported method/split endpoints.",
        "Partitions: homogeneous, Dirichlet alpha=0.5, Dirichlet alpha=0.1.",
        "Accuracy resolution: 0.1 percentage points. Nearest-rounding assumption:",
        "absolute error up to 0.05 points per endpoint, up to 0.10 per difference.",
        "Run-level variance and confidence intervals: unavailable in source table.",
        "",
        "split | FedAvg % | FedProx % | PPBC % | PPBC+ % | best baseline | PPBC gap (pp) | PPBC+ gap (pp)",
    ]
    for split in SPLITS:
        accuracy = {m: Decimal(data[m, split]["accuracy_pct"]) for m in METHODS}
        best = max(METHODS[:2], key=accuracy.get)
        gaps = [accuracy[m] - accuracy[best] for m in METHODS[2:]]
        lines.append(" | ".join(map(str, [split, *accuracy.values(), best, *gaps])))

    lines += ["", "method | rounds (aggregations or epochs) | up TB | down TB | peak GB/client | total TB | down / FedAvg | total / FedAvg | memory / FedAvg"]
    for method in METHODS:
        resources = {tuple(data[method, s][k] for k in ("rounds", "uplink_tb", "downlink_tb", "client_memory_gb")) for s in SPLITS}
        if len(resources) != 1:
            raise ValueError(f"Resource totals differ by split for {method}.")
        rounds, up, down, memory = map(Decimal, resources.pop())
        ref = data["FedAvg", SPLITS[0]]
        total = up + down
        ratios = (down / Decimal(ref["downlink_tb"]), total / (Decimal(ref["uplink_tb"]) + Decimal(ref["downlink_tb"])), memory / Decimal(ref["client_memory_gb"]))
        lines.append(" | ".join(map(str, [method, rounds, up, down, memory, total, *(f"{r:.2f}" for r in ratios)])))
    report = "\n".join(lines) + "\n"
    (ROOT / "results/results.txt").write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()

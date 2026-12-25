"""Summarize measured timings from two EXPLAIN JSON files (synthetic or actual data)."""
import argparse
import json
from pathlib import Path
from statistics import median


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    before = json.loads(args.before.read_text())
    after = json.loads(args.after.read_text())
    if before["feature_count"] != after["feature_count"]:
        raise ValueError("Dataset counts differ")
    print(f"Dataset rows: {before['feature_count']}")
    print("| Query | Before median ms | After median ms | Change |")
    print("|---|---:|---:|---:|")
    for name in before["queries"]:
        first = median(x["Execution Time"] for x in before["queries"][name])
        second = median(x["Execution Time"] for x in after["queries"][name])
        change = f"{(second - first)/first*100:+.1f}%" if first else "n/a"
        print(f"| {name} | {first:.3f} | {second:.3f} | {change} |")


if __name__ == "__main__":
    main()

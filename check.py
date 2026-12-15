"""Quick check: run all tests and compare the published numbers with the saved results. About 1 minute.

Run: python check.py      (needs Python 3 with numpy and pandas, and Node.js)
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
        return handle.read()


def table_rows(text):
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in text.splitlines() if line.startswith("|")]


def percent(value):
    return f"{100 * value:.0f}%"


def check_documents():
    """The tables in README.md and docs/PROOF.md must show the numbers of proof/backtest.json."""
    cases = json.loads(read("proof/backtest.json"))["cases"]
    short = {"Liwa (Mezaira'a)": "Liwa"}
    readme = {row[0]: row for row in table_rows(read("README.md"))}
    proof = [row for row in table_rows(read("docs/PROOF.md")) if len(row) == 4]
    by_tank = {(case["name"], case["tank_days"]): case for case in cases}
    for case in cases:
        name = short.get(case["name"], case["name"])
        machines, later, fresh = case["machines"], case["later"], case["fresh"]
        if case["tank_days"] == 7:
            row = readme[name]
            low = case["if_machine_works_in_dry_air"]["machines"]["tawi"]
            numbers = [int(x) for x in re.findall(r"\d+", row[4])]
            assert row[1] == percent(case["mean_yield_design"]), row
            assert row[2] == str(machines["brochure"]) and numbers == sorted({low, machines["tawi"]}), row
            assert row[3].startswith(percent(fresh["brochure"]["dry"])), row
            assert row[3].endswith(f"day {fresh['brochure']['median_dry_day']}"), row
            assert row[5] == percent(fresh["tawi"]["dry"]) == percent(case["if_machine_works_in_dry_air"]["fresh"]["tawi"]["dry"]), row
        if case["tank_days"] == 7:  # the table of very dry air
            small = by_tank[case["name"], 3]
            cells = [name]
            for one in (case, small):
                pair = (one["machines"]["tawi"], one["if_machine_works_in_dry_air"]["machines"]["tawi"])
                cells.append(" / ".join("none" if count is None else str(count) for count in pair))
            fails = (small["later"], small["if_machine_works_in_dry_air"]["later"])
            cells.append(" / ".join(percent(period["monthly"]["dry"]) for period in fails))
            assert cells in proof, cells
        plans = ["brochure", "monthly", "tawi"]
        expected = [name, " / ".join("none" if machines[p] is None else str(machines[p]) for p in plans)]
        expected += [" / ".join(percent(period[p]["dry"]) if p in period else "-" for p in plans) for period in (later, fresh)]
        assert expected in proof, expected
    print("pass: the result tables in README.md and docs/PROOF.md agree with proof/backtest.json")


def main():
    for name in ("test_planner.py", "test_parity.py", "test_site_answers.py"):
        run = subprocess.run([sys.executable, os.path.join(ROOT, "tests", name)], capture_output=True, text=True)
        if run.returncode:
            sys.exit(run.stdout + run.stderr)
        print(run.stdout.strip().splitlines()[-1])
    check_documents()


if __name__ == "__main__":
    main()

"""The website data and the website code must give the same answers as the Python pipeline.

Run: python tests/test_site_answers.py   (Node.js is necessary)
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pipeline"))
import backtest  # noqa: E402
import config    # noqa: E402
import planner   # noqa: E402

TANKS = [3, 5, 7, 10, 14, 30]


def test_answers():
    run = subprocess.run(["node", os.path.join(HERE, "test_site_answers.mjs")], capture_output=True, text=True, check=True)
    site = json.loads(run.stdout)
    print("Machines for 50 people and for 1,000 people, 2010-2025. Tank days:", TANKS, "for a machine that stops, and one that works, in very dry air")
    for pid, name, *_rest in config.PLACES:
        years = (config.DESIGN_YEARS[0], config.TEST_YEARS[1])
        shares = [backtest.daily_share(pid, years, dry_air=case).to_numpy() for case in config.DRY_AIR]
        for people in (50, 1000):
            demand = people * config.LITRES_PER_PERSON_DAY
            most = config.MAX_MACHINES * planner.brochure_machines(demand, config.RATED_LITRES_DAY)
            python = [[planner.machines_needed(share * config.RATED_LITRES_DAY, demand, d * demand, config.OUTAGE_DAYS,
                                               config.SAFETY_MARGIN, most) for d in TANKS] for share in shares]
            print(f"  {name:18s} {people:5d} {python}")
            assert site[str(people)][pid] == python, (pid, people, site[str(people)][pid], python)


if __name__ == "__main__":
    test_answers()
    print("pass: the website gives the same answers as Python for all towns and tanks")

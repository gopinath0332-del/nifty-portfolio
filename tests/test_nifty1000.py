"""Stock lists and download pacing of the Nifty 1000 backtest."""

import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from scripts import fetch_nifty1000 as fetch
from scripts import test_dated_lists as dated
from scripts import test_nifty1000 as n1000


def test_threads_share_one_request_rate():
    class Kite:
        calls = []

        def historical_data(self, *a, **k):
            self.calls.append(time.monotonic())

    paced = fetch.Paced(Kite())
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(paced.historical_data, range(4)))
    gaps = [b - a for a, b in zip(Kite.calls, Kite.calls[1:])]
    assert min(gaps) > 0.3


def test_part_of_the_list_on_the_day_of_purchase(monkeypatch):
    spells = lambda *rows: pd.DataFrame(rows, columns=["current_symbol", "start", "end"])
    monkeypatch.setitem(dated.SPELLS, "650", spells(("MID", "2015-01-01", "9999"), ("GREW", "2015-01-01", "2024-01-01")))
    monkeypatch.setitem(dated.SPELLS, "Nifty 500", spells(("MID", "2015-01-01", "9999"), ("GREW", "2015-01-01", "9999")))
    day = pd.Timestamp("2024-06-21")
    assert [n1000.group(s, day) for s in ("MID", "GREW", "TINY")] == ["Live 650", "100 largest", "250 smaller"]
    assert n1000.group("GREW", pd.Timestamp("2023-06-21")) == "Live 650"


def test_both_lists_run_the_same_jobs():
    jobs = [j for j in n1000.jobs() if j[2] in (n1000.LIVE, n1000.WIDE)]
    per_list = [{(k, d, slip, dp, draw) for k, d, n, slip, dp, draw in jobs if n == name} for name in (n1000.LIVE, n1000.WIDE)]
    assert per_list[0] == per_list[1] and len(jobs) == 2 * len(per_list[0])

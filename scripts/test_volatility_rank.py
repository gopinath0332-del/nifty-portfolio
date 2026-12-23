"""
scripts/test_volatility_rank.py
===============================
Research benchmark: the live monthly momentum rule (version L) with stocks ranked by return per unit of volatility.

  venv/bin/python scripts/test_volatility_rank.py    # writes reports/volatility_rank.csv

Same rules, costs, kinds of run and five checks as scripts/test_ema_exit.py, with L as the only comparison.
  L              average percentile of the 1, 3, 6 and 12-month returns, the live ranking
  R              (3-month + 6-month + 9-month return) / 3-month volatility, the user's formula. Volatility is the standard
                 deviation of daily returns; making it yearly would multiply every score by the same number
  returns only   the same sum without the division, to show which half of the formula matters. Information only
  X              (3-month + 6-month + 9-month + 12-month return) / 4-month volatility, the user's second formula. Added after
                 seeing R's result, with the same checks
  X returns only   X without the division. Information only
All keep 20 stocks, sell below rank 100 and need 12 months of prices, so they choose from the same stocks. The settings and
checks were fixed before running. Random portfolios: scripts/test_monthly_momentum.py --version R and --version X.
"""

from __future__ import annotations

import sys
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm


def init() -> None:
    mm.init()
    ex.RULES = {name: (mm.SELL_BELOW["L"], None) for name in ("L", "R", "returns only", "X", "X returns only")}
    for version, plain in (("R", "returns only"), ("X", "X returns only")):
        rank = partial(mm.rank_per_volatility, months=mm.LOOKBACKS[version], volatility_months=mm.PER_VOLATILITY[version])
        ex.RANK.update({version: rank, plain: partial(rank, divide=False)})


if __name__ == "__main__":
    ex.report(init, Path("reports/volatility_rank.csv"), ("R", "X"), ("L",))

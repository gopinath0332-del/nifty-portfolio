"""
scripts/build_microcap_lists.py
===============================
Members of the Nifty Microcap 250 on every day since June 2021, rebuilt from NSE's own notices.

  venv/bin/python scripts/build_microcap_lists.py NOTICES_FOLDER    # needs pdftotext; downloads about 860 notices once (2 minutes)

Starts from the official list saved by the Internet Archive on 2021-06-12 and applies every notice up to 2026-12-24. It stops if a
removed company was not a member, an added one already was, a member was also in the Nifty 500 on a change date, or the last list is
not NSE's own list of 2026-12-24 (data/niftymicrocap250.csv). Writes ../backtest-data/index-members-nse/NIFTYMICROCAP250.csv.
"""

from __future__ import annotations

import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd

MEMBERS = Path("../backtest-data/index-members-nse")
SITE = "https://www.niftyindices.com"
FIRST, FIRST_DAY, LAST_DAY = "ind_niftymicrocap250_list_2021-06-12.csv", "2021-06-12", "2026-12-24"
ARCHIVE = "https://web.archive.org/web/20210612080840id_/https://archives.nseindia.com/content/indices/ind_niftymicrocap250_list.csv"
RENAMES = "https://raw.githubusercontent.com/marketcalls/india-index-pit-universe/10bd1e25f93327b8b2d5f199ffcdc23bfe4c9b97/symbol_renames.csv"
DATE = r"((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}),?\s+(\d{4})"
HEADING = re.compile(r"(?im)^\s*\(?[a-z0-9]{1,3}\s*[).]+\s*nifty\s*[^\n]*$")
# Later corrections that NSE printed in another layout: notice corrected -> (no longer removed, no longer added, also removed, also added)
CORRECTIONS = {
    "ind_prs28022024": ((), ("VGUARD",), (), ("JYOTICNC",)),  # notice of 2024-03-19
    "ind_prs23082024": ((), ("EXICOM", "JNKINDIA"), (), ("DCMSHRIRAM", "LAXMIMACH")),  # 2024-09-23
    "ind_prs21022025": (("TIRUMALCHM",), ("RAYMONDLSL",), (), ()),  # 2025-03-17
}


def get(url: str) -> bytes:
    return subprocess.run(["curl", "-sfL", "--retry", "3", "-m", "60", "--compressed", "-A", "Mozilla/5.0", url], capture_output=True, check=True).stdout


def notices(folder: Path) -> List[Tuple[str, str, str]]:
    """(day, file name, text) of every notice since April 2021, oldest first."""
    page = get(f"{SITE}/press-release").decode("utf8", "ignore")
    rows = [(datetime.strptime(m[1].strip(), "%b %d, %Y").strftime("%Y-%m-%d"), m[2].split("/")[-1])
            for m in re.finditer(r"data-date=\"([^\"]+)\".*?href='([^']+)'", page, re.S)]

    def text(row: Tuple[str, str]) -> str:
        pdf = folder / row[1]
        if not pdf.exists():
            try:
                pdf.write_bytes(get(f"{SITE}/Press_Release/{row[1]}"))
            except subprocess.CalledProcessError:
                print("not found:", *row)
                return ""
        return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True).stdout.decode("utf8", "ignore")

    rows = sorted({r for r in rows if "2021-04-01" <= r[0] <= LAST_DAY})
    with ThreadPoolExecutor(5) as pool:
        return [(*r, t) for r, t in zip(rows, pool.map(text, rows))]


def changes(text: str) -> Tuple[List[str], List[str], str] | None:
    """Removed and added symbols in the Microcap 250 part of one notice, and the day they take effect."""
    heads = list(HEADING.finditer(text))
    for h, after in zip(heads, [*(x.start() for x in heads[1:]), len(text)]):
        if re.search(r"(?i)micro\s*cap\s*250\s*$", h[0]):
            break
    else:
        return None
    removed, added, now = [], [], None
    for line in text[h.end():after].splitlines():
        if re.match(r"(?i)\s*the following compan.*exclu", line):
            now = removed
        elif re.match(r"(?i)\s*the following compan.*inclu", line):
            now = added
        m = re.match(r"\s*\d+\s.*?\s([A-Z0-9&-]{2,})\s*[*#^]*\s*$", line)
        if m and now is not None:
            now.append(m[1])
    days = re.findall(r"(?is)effective\s+(?:from\s+)?" + DATE, text[:h.start()])
    return removed, added, datetime.strptime(" ".join(" ".join(days[-1]).split()), "%B %d %Y").strftime("%Y-%m-%d")


def latest_name(symbol: str, day: str, renames: Dict[str, List[Tuple[str, str]]]) -> str:
    while later := [r for r in renames.get(symbol, []) if r[0] >= day and r[1] != symbol]:
        day, symbol = min(later)
    return symbol


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    if not (MEMBERS / FIRST).exists():
        (MEMBERS / FIRST).write_bytes(get(ARCHIVE))
    (folder / "renames.csv").write_bytes(get(RENAMES))
    renames: Dict[str, List[Tuple[str, str]]] = {}
    for old, new, day in pd.read_csv(folder / "renames.csv")[["old_symbol", "new_symbol", "effective_date"]].itertuples(index=False):
        renames.setdefault(old, []).append((day, new))
    big = pd.read_csv(MEMBERS / "NIFTY500.csv").fillna({"end": "9999"})
    since = {latest_name(s, FIRST_DAY, renames): (s, FIRST_DAY) for s in pd.read_csv(MEMBERS / FIRST)["Symbol"].str.strip()}
    spells, steps, problems = [], {}, []
    for day, name, text in notices(folder):
        c = changes(text)
        if c and c[2] <= LAST_DAY:
            keep, drop, more_out, more_in = CORRECTIONS.get(Path(name).stem, ((),) * 4)
            out, into = steps.setdefault(c[2], ({}, {}))  # all notices for one day count together
            out.update({latest_name(s, day, renames): s for s in [*c[0], *more_out] if s not in keep})
            into.update({latest_name(s, day, renames): s for s in [*c[1], *more_in] if s not in drop})
    for day, (out, into) in sorted(steps.items()):
        both = set(out) & set(into)  # added by one notice and withdrawn by a later one for the same day
        problems += [f"{day} {s} removed but not a member" for s in set(out) - set(since) - both]
        problems += [f"{day} {s} added but already a member" for s in set(into) & set(since) - set(out)]
        spells += [(s, *since.pop(s), day) for s in out if s in since]
        since.update({s: (old, day) for s, old in into.items() if s not in both})
        large = set(big.loc[(big["start"] <= day) & (day < big["end"]), "current_symbol"])
        problems += [f"{day} {s} is also in the Nifty 500" for s in set(since) & large]
        if len(since) != 250:
            problems.append(f"{day} {len(since)} members")
    official = {s for s in pd.read_csv("data/niftymicrocap250.csv")["Symbol"].str.strip() if not s.startswith("DUMMY")}
    problems += [f"last list differs from NSE's: {s}" for s in official ^ set(since)]
    print(f"{len(steps)} change dates, {len(spells)} removals, {len(since)} members at the end")
    if problems:
        sys.exit("\n".join(problems))
    spells += [(s, *v, "") for s, v in since.items()]
    pd.DataFrame(sorted(spells, key=lambda x: (x[2], x[0])), columns=["current_symbol", "symbol_at_entry", "start", "end"]).to_csv(
        MEMBERS / "NIFTYMICROCAP250.csv", index=False)


if __name__ == "__main__":
    main()

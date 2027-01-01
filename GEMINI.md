# GEMINI.md

All project instructions live in [AGENTS.md](AGENTS.md) (shared by every coding agent). Read it first.

Cardinal rules (summary — AGENTS.md is authoritative):
- **Never run `git commit`** (or push). The user commits manually.
- **Never enable `LIVE_ORDER_PLACEMENT`, read `.env`, or hand-edit `data/portfolio_state.json`.**
- **Run `venv/bin/python -m pytest`** before finishing; it must be 100% green.
- **Update AGENTS.md / doc/MONTHLY_MOMENTUM_RULES.md / doc/research/RESEARCH_LOG.md** in the same turn as any strategy, config or workflow change.

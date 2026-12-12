# CLAUDE.md

All project instructions live in AGENTS.md (shared by every coding agent). Read it first.

@AGENTS.md

## Claude Code specifics

- `.claude/settings.json` enforces the cardinal rules: `git commit`/`push`/`reset --hard`/`rebase` and reading `.env` are denied. Don't try to work around a denial; tell the user.
- Use `venv/bin/python` for every Python command.
- The test suite is fast and offline — run `venv/bin/python -m pytest` after any code change.

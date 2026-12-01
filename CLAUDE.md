# Claude Code project instructions

Read and follow [AGENTS.md](AGENTS.md) in full before making changes or running a job. Treat it as the canonical safety and execution policy for this repository.

- For configuration schema and world/pixel coordinate conversions, read [docs/CONFIGURATION.md](docs/CONFIGURATION.md).
- For a command-line example, see [README.md](README.md).
- Do not import into UEFN, alter private source PNGs, or claim unmeasured orientation verification.
- Verify applicable offline output with the supported CLI commands, including both `generate` and `validate` for heightmap jobs, and summarize `report.json` results. Label work as `implemented`, `verified offline`, `CI verified`, or `not verified` according to [docs/stage-labels.md](docs/stage-labels.md); do not claim UEFN editor or runtime verification.
- Use Python 3.11.x (reference: 3.11.8) and verify `python --version` before running the CLI; this tool operates outside the UEFN editor.
- Claude orchestrates; Codex is the implementation agent. Codex may make low-risk in-scope decisions autonomously without per-phase approval waits. Do not commit or push automatically; follow only an explicitly approved commit or push workflow.

## Continuing long-running work

For a new session, read `ROADMAP.md`, `PROGRESS.md`, and `docs/INDEX.md`; check open pull requests with `gh pr list`; check `git status` and the current branch; pick the next task listed under **Next task** in `PROGRESS.md`; and run `python -m pytest -p no:cacheprovider` before and after any change. Keep the repository rules: no push or merge without the approved workflow, never modify source PNGs or private configs, and use Codex as the implementation agent. Claude orchestrates; do not add per-phase approval waits for routine low-risk work, and do not commit or push without an explicitly approved workflow.

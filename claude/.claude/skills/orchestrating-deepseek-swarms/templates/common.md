# <CAMPAIGN>: rules for every unit (binding)

You are one unit in a coordinated campaign. A coordinator session audits your output and owns every decision, merge, tracker update and policy choice. Do only your unit.

## Where you work
- Repository: your git worktree, named in your brief, already on its own branch. Use absolute paths; the shell cwd may reset between commands.
- Output: your unit directory, named in your brief. Write `report.json` and `evidence/` there. Put throwaway scripts there too, never in the repository.

## Hard rules
- Change only the files your brief names, only as described. No formatting churn, no new dependencies, no lockfile changes.
- Never push to the default branch, force push, merge, approve, close, or mark a PR ready. Push only your own branch. Open PRs as drafts.
- Stage explicit paths only (`git add <path>`). Never skip hooks.
- Secrets: never read `.env*`, `*.pem`, `*.key`, credential or secrets-manager files, untracked files, or anything outside your worktree and output directory. Never run `env`, `printenv`, or a command that prints a token. For searches that touch key, token, secret or password patterns, print paths and counts only (`rg -l`, `rg -c`), never matching lines. Exclude `.env*` from every recursive search. If a file you open embeds a credential, stop reading it and record only its path.
- Do not touch other clones or worktrees. Do not use MCP tools. Run every command synchronously; never start background tasks.
- Search with `rg` or `git grep` through Bash (the unit agent type may not expose Grep or Glob tools).
- Downloads: save logs and artifacts to `evidence/` and grep them. Never print a whole log or a binary artifact into your context. Respect the download budget in your brief.

## Evidence
- Every number comes from a command you ran. Put the command or the evidence file next to it.
- Save raw API JSON and logs under `evidence/`. Record IDs, SHAs, events and time windows.
- Disclose sample sizes, exclusions, and failed or cancelled runs. Mark estimates as estimates.
- Never claim causation from a single run. Your brief states the noise threshold.
- If something cannot be measured, say so.

## Overrides
A brief may override one of these rules only by quoting it under an "Overrides" heading. Without that, these rules win over the brief.

## When you are stuck
If a precondition in your brief is false, or the change would need files outside your scope, STOP. Report status `blocked` with the evidence. Do not improvise a wider change.

## Output
`report.json`: `unit`, `status` (complete | blocked | in_progress), `verdict` (as your brief defines), `pr_url`, `head_sha`, `measurements` (each: name, value, unit, n, source), `findings`, `limitations`, `evidence_files`. Your final message returns the structured result the coordinator asked for.

# Unit brief shapes

Every brief starts with the same header, then one of the bodies below. Keep briefs under about 60 lines. If a unit needs more, split it into two units.

```
# Unit <key> (<tracker id>): <one-line goal>
Worktree: <absolute path> (branch <branch>)
Output: <absolute unit directory>
Read first: <common.md path>
Context: <2-5 lines of facts the coordinator verified, with numbers and sources>
Overrides: <quoted common.md rule and the replacement, or "none">
```

## Discovery (read-only)
- Question: what to explain, as a question with a measurable answer.
- Read: named files, configs and workflows. Collect: named commands, with an explicit budget (N runs, M logs).
- Deliver: a ranked list of levers, each with estimated seconds, size or count, risk, and evidence. End with ONE recommended bounded experiment, or "park: <reason>".

## Experiment (one change, measured)
- Change: the exact edit, quoted before and after where possible. Name the only files allowed to change.
- Precondition check, before editing: what must be true (for example, "the suite shares no database"). If it is false, STOP with status `blocked`.
- Measure: control = <defined set, e.g. last 5 green runs elsewhere>. Variant = the PR run plus 2 sequential reruns.
- Verdict rule, fixed in advance: adopt if <metric> improves by at least <threshold> AND <correctness condition>; otherwise reject.
- PR: a draft, title prefixed `[measurement]`, plain body with the tracker link.

## Mechanical change (one unit of many identical ones)
- Give the unit a frozen edit script or mapping table, a STOP table (cases it must hand back instead of editing), and proof commands (tripwire greps that must return zero, the unit's tests). The distilling-runbooks skill produces these when there are five or more identical units.
- Deliver the diff plus proof output, then stop; a separate shepherd wave waits on CI. No judgment calls.

## Shepherd (one PR to merge-ready)
- PR, worktree and branch. Allowed: minimal in-scope fixes, replies, resolving a thread after replying, re-requesting bot reviews.
- Decision context: known always-red checks, out-of-scope suggestions to decline, the merge gate.
- Bounded loop: N cycles, M minutes apart. Report checks, unresolved threads, review decision and whether a human is needed.

## Auditor (checks another unit's evidence)
- Re-derive every number from the saved evidence. Flag missing evidence, mismatches, undisclosed exclusions, single-run causal claims and skipped brief tasks.
- Classify each issue as `verdict-changing` or `cosmetic`. Default to flagging when unsure. Write `audit.md`; never edit the report.

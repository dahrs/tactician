# Architecture decision records

One short file per decision that took real investigation: a tool chosen, an approach rejected, a rule
value set from play-testing. Name it `NNNN-short-title.md` with the next number, and never renumber or
delete one. When a decision changes, write a new ADR marked "supersedes NNNN", and mark the old one
"superseded by NNNN".

Template:

```markdown
# NNNN Title

- Status: proposed | accepted | superseded by NNNN
- Date: YYYY-MM-DD

## Context
What problem, what constraints (the Pi, phone performance, disk space).

## Options
Each option considered, with measured numbers where there are any.

## Decision
What was chosen, and the deciding reason.

## Consequences
What this commits us to; what would make us revisit it.
```

## Index

- [0001 Command delay and tutorial values](0001-command-delay-values.md): proposed.

Planned: `0002-renderer.md` (Phase 3) and `0003-app-packaging.md` (Phase 5).

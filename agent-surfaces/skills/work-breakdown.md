---
op: work-breakdown
targets:
  claude: claude/skills/work-breakdown/SKILL.md
  codex: .agents/skills/work-breakdown/SKILL.md
frontmatter:
  claude:
    name: "work-breakdown"
    description: "Turn an approved OpenSpec change or design document into a Beads work plan with a measurable business outcome, walking-skeleton tasks, handoff-sized tasks with outcome-based acceptance criteria, and spec traceability via --spec-id. Use after discovery approves the design, before or after the walking skeleton runs."
  codex:
    name: "work-breakdown"
    description: "Turn an approved OpenSpec change or design document into a Beads work plan with a measurable business outcome, walking-skeleton tasks, handoff-sized tasks with outcome-based acceptance criteria, and spec traceability via --spec-id. Use after discovery approves the design, before or after the walking skeleton runs."
---

# Work Breakdown

Start with the business or user result the design commits to. Carry it through
to the epic, the delivery tasks, and the decision about whether the work
succeeded. This skill does not do design work: when the design is incomplete,
route back to discovery.

## Resolve the design

Use the design the user identifies, including approved material already in
context. Resolve every path, including `--spec-id` values, relative to
`git rev-parse --show-toplevel`; in a worktree that is the worktree root, not the
main checkout.

- **OpenSpec change (`openspec/changes/{name}/`).** Read `proposal.md` (problem,
  non-goals, capabilities), `design.md` (riskiest assumption, walking skeleton,
  proof of delivery, success criteria, anti-metrics, decisions, increments),
  `specs/*.md` (requirements become `--spec-id` targets; scenario THEN clauses
  become acceptance), and `tasks.md` (the seed for the breakdown).
- **Design document (`docs/plans/YYYY-MM-DD-{topic}-design.md`).** For work that
  predates OpenSpec. Use its approved decisions, skeleton results, and proof of
  delivery. Trace work to section headings; there are no `--spec-id` targets.
- **No design identified.** Run `openspec list --json` and use the only active
  change, or the most recently modified one if several exist. Otherwise use the
  newest `docs/plans/*-design.md`. State which target you selected. If OpenSpec
  is not installed or nothing exists, route to discovery.

## Check readiness

Stop and route to discovery or the design owner when any check fails. Name the
missing artifact, decision, or evidence, and who can resolve it if known.

- **Artifacts complete.** In OpenSpec mode, `openspec status --change {name} --json`
  reports every artifact done, and no spec section still carries a placeholder or
  deferred tag.
- **Success is defined.** The design names the affected population or workflow,
  the observable success criterion, and the evidence that will establish it. A
  claimed improvement also needs a baseline or comparison method; use the agreed
  measurement window and guardrails where they affect the decision. For internal
  engineering work (a refactor, tooling, a gate), the population can be the
  developers or systems that consume the change and the evidence can be the
  repository check that proves it. Say so in the epic rather than routing back.
- **Walking skeleton is defined.** The design names one to three concrete tasks
  that exercise the riskiest assumption.

The skeleton's state sets what you plan:

- **Defined, not yet run.** This is the normal case: in the `mol-feature`
  molecule, the work-breakdown step runs before `execute-skeleton`, and that step
  finds its work with `bd list --parent <root> --label skeleton`. Plan the full
  graph with the skeleton tasks as the first deliverable. Everything else waits
  on the skeleton through a dependency or the molecule's skeleton gate. Label
  work the skeleton could invalidate as an assumption.
- **Already run.** Use its results. If they contradict the design, route back to
  discovery instead of planning around them.
- **Design document with no tested skeleton.** Offer skeleton-only planning:
  "The walking skeleton hasn't been tested yet. I can plan only the skeleton tasks
  now and the full graph after they pass." When the user accepts, plan only the
  skeleton tasks and end the plan there.

## Build the work plan

1. **Define epic completion.** State the observable result, the population or
   workflow it applies to, the evidence, and the decision criterion, as "Done
   when {the epic's whole stated scope is delivered and its own evidence passes},
   **not when** all child tasks are closed." Child closure is an intermediate
   artifact, never the epic's outcome. Add applicable guardrails. Where the
   outcome is mechanically checkable, put the check in a fenced ` ```verify `
   block in the epic's acceptance criteria; the harness derives the epic's
   contract from that block, so completion is run rather than asserted. See
   [`outcome-ownership.md`](../../rules/outcome-ownership.md) § "Child-Closure Is
   Not Parent-Completion".
2. **Plan how to measure it.** If the agreed measure needs new instrumentation,
   baseline data, or access, add that work early enough to preserve the
   comparison. If coverage or comparability is uncertain, schedule a check while
   recovery is still possible and escalate unusable evidence to the design owner.
   If success can only be judged after launch, record in the epic the evidence
   source, baseline, observation window, decision criterion, and outcome owner.
   - Inside the `mol-feature` molecule, its `outcome-check` step creates the
     deferred post-launch follow-up from the design's success criteria. Do not
     create a second verification task.
   - Outside a molecule, add a verification task with that owner and a decision
     date or a deadline relative to rollout. Its completion records the measured
     result against the criterion and guardrails, including a miss; a miss or
     inconclusive result goes to the outcome owner for a follow-up decision.
3. **Build verifiable tasks.** Start from the design's seed tasks and increments.
   Identify the components and what passes across their interfaces, then group
   work around observable changes. Then map:
   - every spec requirement to a covering task;
   - every seam or scope item named in the design **and in the epic's own
     description** to at least one task;
   - every non-goal to at least one task's scope boundary.

   Add a dependency only when one task needs a specific output, decision, or
   measurement from another. If a critical requirement or seam is unresolved,
   name the gap and return it to the design owner.
4. **Review the graph.** Merge redundant or overlapping tasks, cut scope that has
   crept into the skeleton, and tighten unclear checks. For more than seven tasks,
   state the count and propose phases, each with its own verifiable outcome. If a
   grouping changes scope and is contested, surface that decision at review.

> **Motivating failure (2026-05-29):** epic `cake-ta5.1` extracted seams from a
> large module. Its ~50 children covered one handler each, but its own
> description named `create_parser` (≈1,867 LOC) as a seam and no child covered
> it. Every child closed, the epic looked done, and only a human caught the gap.
> The epic done-bar and the seam mapping above exist to catch that.

### Walking skeleton tasks

- One to three tasks of 30 to 60 minutes that exercise the riskiest assumption.
  Each states what evidence would support or invalidate it. Cut a bigger skeleton
  until it fits.
- Label `skeleton`, priority P1, and in OpenSpec mode give each a `--spec-id` for
  the requirement it tests. Remaining tasks are P2 or P3.

### Size tasks for handoff

Each task gives one agent ownership of one verifiable result, from execution
through its acceptance check. A fresh agent should be able to start from the task
and its linked artifacts alone.

- **Split at a usable output.** Split a task when each piece produces something
  another agent can verify and use. Keep coupled work together when the parts must
  change together to prove one behavior.
- **Sequence real dependencies.** The producer's verified output is the
  consumer's prerequisite. Work that can proceed against an agreed contract runs
  in parallel. Where pieces converge, one owner verifies the integrated behavior.
- **Record the handoff on the task.** During execution, link the actual commit,
  PR, or artifact and record the check performed, its result, and open blockers.
  The same record lets a fresh agent resume an in-progress task.

### Per-task fields

- **Done when {observable behavior and how to verify it}, not when {false
  proxy}.** The "not when" clause is mandatory and names the specific trap this
  task's implementer will fall into, never a generic "not when tests pass". In
  OpenSpec mode derive "done when" from the scenario's THEN clause. Example:
  "Done when the weekly report Slack message contains real completion rates from
  the database, not when the query returns results to stdout."
- **Fails if:** the specific failure mode the evidence must catch, for example
  "fails if dismissed follow-ups count as completed, inflating the rate."
- **Not in scope:** the work this task does not own, citing the non-goal it
  enforces. If the non-goal is "not a notification system", every messaging task
  says "Not in scope: push notifications, urgency signals, real-time alerts."

## Present the plan

Present a human-readable plan for review. Keep raw `bd create` commands out of
it. Label inferred implementation details as assumptions and trace agreed
success criteria to their source.

```markdown
## Beads Work Plan: {target}
Source: {design artifacts and sections}

### Epic: {name}
- **Done when:** {whole stated scope delivered, population, success criterion}, **not when** all child tasks are closed.
- **Evidence:** {measure, source, baseline or comparison, observation window, outcome owner}
- **Verify:** {fenced verify command, when mechanically checkable}
- **Integrated check:** {end-to-end verification and its owner, where tasks converge}
- **Guardrails:** {design constraints that can invalidate success, if applicable}

### Coverage
| Requirement, seam, or non-goal | Components and interface | Covering tasks |
| --- | --- | --- |
| {source reference} | {pieces and what passes between them} | {task numbers} |

### Task {n}: {title} [skeleton]
- **Traces to:** {spec-id or design section, and its contribution to the epic outcome}
- **Inputs:** {design section, starting revision or artifact, required upstream outputs}
- **Fits via:** {component, contract, or dependency}
- **Done when:** {observable behavior and how to verify it}, **not when** {task-specific false proxy}.
- **Fails if:** {specific failure mode}
- **Not in scope:** {boundary and the non-goal it enforces}
- **Handoff:** {expected deliverable; link, check result, and blockers recorded during execution}

### Dependencies
- {upstream task} → {downstream task} because {required output or evidence}
```

## Checks before finalizing

Do not finalize the plan while any check fails.

1. **Task fields.** Every task has traces-to, done-when with its not-when,
   fails-if, and not-in-scope.
2. **Fresh-agent ambiguity.** Re-read each task with no context from this
   conversation and name the first thing a fresh agent would get wrong. Revise
   until you cannot name one; if revision cannot resolve it, surface it:
   "Task '{title}' has an unresolvable ambiguity: {description}. Split it or add
   context."
3. **Non-goal coverage.** Every non-goal appears in at least one task's
   not-in-scope.
4. **Spec traceability (OpenSpec mode).** Every task has a `--spec-id`, and every
   spec requirement has a covering task. Flag both kinds of gap: "Task '{title}'
   doesn't trace to any spec requirement. Add a requirement or explain why it's
   needed."
5. **Epic done-bar.** The epic has its own acceptance criterion whose not-when is
   "all child tasks are closed" or stronger: "Epic '{name}' has no acceptance
   criterion independent of its children."
6. **Epic scope coverage.** Every seam named in the design or the epic's
   description maps to a task: "Epic '{name}' names seam '{seam}' but no task
   covers it. Add the task or remove it from the epic's scope."
7. **Skeleton marking.** Every skeleton task carries the `skeleton` label and P1.

## Create Beads work

Interactive runs present the plan and wait for approval before creating anything;
inside a molecule, follow its step's approval instruction. Autonomous runs may
create the work once explicitly authorized to create it and once the plan passes
the checks above.

### Spec-ID convention

```
openspec/changes/{change-name}/specs/{capability-name}/spec.md#{requirement-name}
```

`{capability-name}` is the kebab-case spec directory and `{requirement-name}` is
the `### Requirement:` heading, kebab-cased. A task that satisfies several
requirements uses the primary one and lists the rest in its description. Rapid
changes have no `specs/` directory and use `openspec/changes/{change-name}/design.md`
with no anchor, because an anchor must name a `### Requirement:` heading.
`--spec-id` is always this path, never a bead ID; link a spec issue with
`--deps related:{spec-issue-id}`. In a `mol-feature` molecule a hook denies any
child `bd create` whose `--spec-id` is missing or does not resolve.

```bash
bd create "{task title}" \
  --description="{inputs, fits via, fails if, not in scope, handoff}" \
  --acceptance="Done when {…}, not when {…}." \
  --spec-id="openspec/changes/{name}/specs/{capability}/spec.md#{requirement}" \
  --labels skeleton \
  --parent {epic} -p P1 --json
```

Drop `--labels skeleton` and use P2 or P3 for non-skeleton tasks; drop
`--spec-id` for design-document input. Wire dependencies with `bd dep` in the
project's direction convention.

### Molecule context

Inside `mol-feature`, find the root epic with `bd mol show {molecule-id}` and
create every task as its child. Do not create the molecule or manage its gates.
Where the molecule step gives more specific instructions, such as spec issues,
scope ceilings, or testing review, follow the step.

### Finish

After a partial failure, list what already exists under the epic and reconcile
task IDs and dependency links before resuming; never create duplicates. Report
the created IDs and any task or link still missing. In a molecule, add: "Tasks
created under molecule {name}. Skeleton tasks are ready for the next step."

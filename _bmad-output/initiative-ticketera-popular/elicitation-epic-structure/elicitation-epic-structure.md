# Advanced elicitation: epic structure

## Round 1

Target: `_bmad-output/planning-artifacts/epics.md`, FR Coverage Map and Epic List. The five-epic structure and FR1–FR19 scope were already approved for story planning.

### Proposed revision

1. **Epic 1 implementation notes.** Replace “Establish the greenfield application foundation and server-side venue, event, and performance scope. Django Admin supports platform operations; Next.js provides a role-scoped workspace. This epic delivers usable assignment and sign-in flows without depending on later business features.” with “Establish only the application foundation needed for real assignment and sign-in flows. A minimal role-scoped workspace shows each user their assigned venue, event, or performance, and lets an administrator verify assignments before later business features exist. Enforce scope in Django services from the start.” Sources: constraint injection, pre-mortem.
2. **Epic 3 goal and implementation notes.** Replace the goal with “Authorized venue administrators prepare coupons and invitations and verify the venue payment destination; buyers then review availability and complete price, pay into that account or redeem an invitation, and receive uniquely identified tickets and confirmation.” Add to implementation notes: “Include venue payment destination setup or verification before live checkout.” Sources: constraint injection, pre-mortem.
3. **Epic 5 goal and implementation notes.** Replace the goal with “Assigned door staff select and use a performance's paper or digital admission mode, validate tickets through connected mobile or web tools when in digital mode, record pending-buyer decisions, and enter cash sales and paper attendance, including later backfill.” Add to implementation notes: “Mode selection and locking are explicit per performance; paper and digital marking are never simultaneous.” Sources: constraint injection, pre-mortem.

### Set aside

- No structural change or FR reassignment: the consistency check found no conflict, and the five epics still cover FR1–FR19 exactly once.
- A single globally chosen paper or digital mode was not adopted: the PRD specifies selection per performance.

### Push files

- `round-1-push-1-consistency-check.md`
- `round-1-push-2-constraint-injection.md`
- `round-1-push-3-pre-mortem-analysis.md`

### Change status

1. Applied to `_bmad-output/planning-artifacts/epics.md`.
2. Applied to `_bmad-output/planning-artifacts/epics.md`.
3. Applied to `_bmad-output/planning-artifacts/epics.md`.

# Project build workflow

Implement one cohesive user goal from the user's request. Keep existing user work
intact, including untracked planning files. Do not create sprint artifacts.

1. Resolve a named story from `_bmad-output/planning-artifacts/epics.md`, or use
   the user's other explicit source. Read its acceptance criteria in full. Read
   relevant PRD, UX, and architecture sections. Inspect repository instructions,
   current code, and Git status. If there are unrelated changes, preserve them.
2. Write a short implementation plan in
   `_bmad-output/initiative-ticketera-popular/plan-<story>-<slug>.md`. State the
   goal, Given/When/Then acceptance criteria, affected files, design decisions,
   verification commands, and any material open questions. Resolve routine
   implementation choices from the sources and repository before asking.
3. Implement the complete story. Domain services own authoritative reads and
   writes. Keep presentation adapters thin. Add meaningful verification for the
   authorization boundary and user flow. Record deviations in the plan.
4. Review the change against the acceptance criteria and repository rules. Fix
   defects found. Run the relevant checks, record results and limitations in the
   plan, and report the outcome to the user.

For this story, the source document takes precedence over a missing ticket-tree
script. The installed generic BMad renderer is not part of this workflow.

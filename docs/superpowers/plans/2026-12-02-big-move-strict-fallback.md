# Big-move strict fallback implementation plan

**Goal:** Implement the approved [strict fallback](../specs/2026-12-02-big-move-strict-fallback-design.md) on the current local branch.

**Architecture:** Determine whether the scalar blend has a contributing source, then change only the policy decision and its explanation. Keep risk and the broker boundary untouched.

**Tech stack:** Python, pytest, existing decision diagnostics.

- [x] Reproduce the zero-weight failure in the policy tests, and cover strict EV, hard blocks, and an unavailable source.
- [x] Implement the fallback in `ctb/policy.py`, using the actual contributors to the probability blend.
- [x] Run targeted and full offline suites (652 passed). The read-only replay of 463 recorded decisions under the current settings retained all 463 flat outcomes, including the 439 that used the fallback.

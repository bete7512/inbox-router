---
paths:
  - "tests/**"
  - "evals/**"
---
# Tests and evals

- Unit tests use `FakeModel` and a fixed `now`. No network.
- Invent your own examples. Never copy a holdout case into a unit test.
- Never weaken or delete a failing test to get a pass. Say what failed.
- Eval output names the failing case and field, but never prints the expected value.

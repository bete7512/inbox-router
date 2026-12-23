---
name: check
description: Verify a change in this repo before calling it finished. Use after editing code, rules, config or migrations, or when asked whether the work is ready to commit.
---
# Check a change

1. Run `git status --short --untracked-files=all` and `git diff HEAD -- . ':(exclude)holdout'`. The diff leaves out untracked files, so read those too, except anything under `holdout/`, which you may only list by name. Confirm the change has one purpose, and point out anything unrelated.
2. Run `.venv/bin/pytest -q`. If the environment does not exist yet, say so.
3. Look through the diff for broken project rules:
   - `datetime.now()` in logic
   - a price, threshold or secret in code
   - a risky action that does not go through the gate in `actions.py`
   - item text placed outside the `<item_text>` block
   - any change under `holdout/`
4. Report what passed, what failed (with the output), and what you could not check.

Do not call a real model and do not commit.

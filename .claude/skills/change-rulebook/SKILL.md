---
name: change-rulebook
description: Safely change inbox-router's behaviour rules. Use when adding, removing or tuning a rule, threshold or time window in rules/*.yaml.
---
# Change the rulebook

The order matters: the expected answers must exist before the new behaviour runs.

1. Describe the change in one sentence and list the rule IDs it affects.
2. If the current version has already been used in an eval, create the next version file. Do not edit the old one.
3. **Stop.** Ask the user to update the expected answers in `holdout/`, refresh the checksums and commit. You cannot read or edit that folder.
4. After the user confirms, edit the YAML. Keep existing rule IDs stable.
5. Change `rules_engine.py` only if the rule needs new logic. A parameter change should need no code.
6. Add unit tests at the boundary: just below, exactly at, and just above.
7. Diff the two versions and confirm only the intended lines changed. Then run `/check`.

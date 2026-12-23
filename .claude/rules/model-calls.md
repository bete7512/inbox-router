---
paths:
  - "inbox_router_gate/llm.py"
  - "inbox_router_gate/classifier.py"
  - "inbox_router_gate/router.py"
  - "inbox_router_gate/ledger.py"
---
# Model calls

- Prompt order: system, rulebook text, then the item. Nothing that changes per call may come before the item, or the prompt cache breaks.
- Item text goes inside the `<item_text>` block only.
- Take token counts from the provider's response. Never estimate them.
- Validate model output against the schema. Invalid output escalates; it is never repaired by guessing.
- The model proposes. Code rules win any disagreement.

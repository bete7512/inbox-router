---
paths:
  - "migrations/**"
  - "inbox_router_gate/worker.py"
  - "inbox_router_gate/actions.py"
  - "inbox_router_gate/db.py"
---
# Database

- Unique constraints provide idempotency. Use `ON CONFLICT DO NOTHING`, not "check, then insert".
- Never edit a migration that has been committed. Add a new numbered file.
- Always pass values as query parameters. Never build SQL from item text.
- An item keeps the rulebook version it was claimed with.

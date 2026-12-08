# Django Learning Notes

## Environment
- Python 3.14.4 (WSL2), `uv` available, Docker Desktop available.
- Project venv: `.venv` (`uv venv`, `uv pip install --python .venv/bin/python ...`). Run tests with `.venv/bin/python -m pytest`.

## Learner profile (assessed 2026-12-06)
- Goal: Django backend job, **1 month**. Focus: Django + testing; Postgres + Docker are OK to use.
- Strong: Laravel (so teach by mapping concepts), SQL (GROUP BY/HAVING correct), git, HTTP verbs/status codes, *args/**kwargs.
- Gaps: mutable default args, comprehension filters, @property, @classmethod, context manager protocol, functools.wraps / decorator factories.
- Misconceptions fixed: Django "view" = Laravel controller (MTV); `makemigrations` generates and `migrate` applies; DNS (not the registrar) resolves domains; `pip uninstall` (not `remove`).
- Wants a **gotchas** section in every exercise set.

## Progress
- [x] 01 Python gaps + gotchas (`exercises/01_python_gaps`) — passed 2026-12-08

## Mistakes to avoid
### Learner
- Mutable default args (`def f(x=[])`) are shared across calls. Use `None` plus `if x is None`. (repeated in 01: kept `tags=[]` and patched it with `if tags == []`)
- List comprehension filters need a trailing `if`: `[n*n for n in nums if n % 2 == 0]`.
- Catching `Exception` and special-casing the errors that should get through → catch only the exception you expect (`except ValueError`). (01 G7)
- A message-less `raise TypeError` (re-raised in `except`, or as a guard before a call that already raises it) throws away Python's message → let the original error propagate, or use a bare `raise`. (01 G7, repeated in the 01 retry as `if raw is None: raise TypeError`)
- `__exit__` returning `True` means "swallow the exception" → return `False`/`None` on every path. (01 A5)

### Exercise authoring (caught by the examinee)
- Every gotcha needs a README hint naming the concept (01: G2 late binding had none). Never rely on knowledge the learner hasn't shown.
- Say explicitly when a requirement isn't checked by tests (e.g. "why" comments).
- Money examples: use integer cents / `divmod` / `Decimal`, not floats.
- Every new set needs `exercises/NN_*/.test_checksums` (`sha256sum test_*.py > .test_checksums`) and an examiner rubric at `.claude/skills/examiner/rubrics/NN.md`. The learner grades with `/examiner NN`.
- Tests must cover the edge case the wrong fix breaks. 01 G1 never passes an *empty* list, so `if tags == []: tags = []` passes while dropping the caller's list. Add `e = []; assert add_tag("a", e) is e`.
- Add every new abbreviation or label a set uses to `docs/glossary.md`. The learner asked for this: F401, A1 and G1 confused them.

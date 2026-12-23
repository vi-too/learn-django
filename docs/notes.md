# Django Learning Notes

## Environment
- Python 3.14.4 (WSL2), `uv` available, Docker Desktop available.
- Project venv: `.venv` (`uv venv`, `uv pip install --python .venv/bin/python ...`). Run tests with `.venv/bin/python -m pytest`.
- Docker Desktop's WSL integration was **off** on 2026-12-08 (`docker` not found in WSL). Set 02 needs it; its README explains how to turn it on.

## Learner profile (assessed 2026-12-06)
- Goal: Django backend job, **1 month**. Focus: Django + testing; Postgres + Docker are OK to use.
- Strong: Laravel (so teach by mapping concepts), SQL (GROUP BY/HAVING correct), git, HTTP verbs/status codes, *args/**kwargs.
- Gaps: mutable default args, comprehension filters, @property, @classmethod, context manager protocol, functools.wraps / decorator factories.
- Misconceptions fixed: Django "view" = Laravel controller (MTV); `makemigrations` generates and `migrate` applies; DNS (not the registrar) resolves domains; `pip uninstall` (not `remove`).
- Wants a **gotchas** section in every exercise set.

## Progress
- [x] 01 Python gaps + gotchas (`exercises/01_python_gaps`) — passed 2026-12-08
- [x] 02 Project setup (`exercises/02_project_setup`, builds `tracker/`) — passed 2026-12-12
- [x] 03 Models & ORM (`exercises/03_models_orm`, adds `issues` models, queries, admin, pages) — passed 2026-12-18
- [x] 04 ORM in depth (`exercises/04_orm_depth`, adds `votes`, `with_related()`, reports, project page, transactions) — passed 2026-12-23
- [ ] 05 Forms & auth (`exercises/05_forms_auth`, adds login/logout/signup, `IssueForm`, create/edit pages, `editable_by`)

## Mistakes to avoid
### Learner
- Mutable default args (`def f(x=[])`) are shared across calls. Use `None` plus `if x is None`. (repeated in 01: kept `tags=[]` and patched it with `if tags == []`)
- List comprehension filters need a trailing `if`: `[n*n for n in nums if n % 2 == 0]`.
- Catching `Exception` and special-casing the errors that should get through → catch only the exception you expect (`except ValueError`). (01 G7)
- A message-less `raise TypeError` (re-raised in `except`, or as a guard before a call that already raises it) throws away Python's message → let the original error propagate, or use a bare `raise`. (01 G7, repeated in the 01 retry as `if raw is None: raise TypeError`)
- `__exit__` returning `True` means "swallow the exception" → return `False`/`None` on every path. (01 A5)
- A `<slug:...>` path converter 404s on valid usernames with `.`, `@`, `+` → use `str` (the README said to match every username Django accepts). (02 A5)
- `try/except AttributeError` around helper logic to paper over bad input, plus an unreachable branch → validate explicitly, no blanket except. (02 A3 env_list)
- `requirements.txt` as a raw `pip freeze` also holds dev-tool transitive deps (pluggy, iniconfig, pygments, packaging from pytest) → list direct runtime deps only. (02 A1)
- APPEND_SLASH only redirects in production for any method; the POST body is lost after the redirect, and the RuntimeError is DEBUG-only. Don't claim "404 in production". (02 G5 answer) (repeated in 02: "consistent across request methods")
- Local `.env` still holding the `.env.example` placeholders for `SECRET_KEY` and the DB password → generate your own; the example file is committed, so its values are public. (02 A2)
- A "how you'd notice it" half that restates the bug ("`updated_at` stays unchanged"), or that describes the fix's side effect instead of the bug's (G8: slow workers instead of two agents on one ticket) → name a symptom a person sees: a page, a report, an alert, a complaint. (04 G3, G8)
- "Why a lock needs a transaction" answered with "Django raises `TransactionManagementError`" → say the reason: in autocommit the `SELECT ... FOR UPDATE` is its own transaction, so the lock ends before the save runs. (04 G8)

### Writing habits
- The fix sits between "what goes wrong" and "how you'd notice it" → write both halves first and put the fix last ([Paragraphs](https://developers.google.com/tech-writing/one/paragraphs)). (04 G5, G7, G8)

### Exercise authoring (caught by the examinee)
- Every gotcha needs a README hint naming the concept (01: G2 late binding had none). Never rely on knowledge the learner hasn't shown.
- Say explicitly when a requirement isn't checked by tests (e.g. "why" comments).
- Money examples: use integer cents / `divmod` / `Decimal`, not floats.
- Every new set needs `exercises/NN_*/.test_checksums` (`sha256sum test_*.py > .test_checksums`) and an examiner rubric at `.claude/skills/examiner/rubrics/NN.md`. The learner grades with `/examiner NN`.
- Tests must cover the edge case the wrong fix breaks. 01 G1 never passed an *empty* list, so `if tags == []: tags = []` passed (fixed 2026-12-08: test now passes `[]`, checksums regenerated).
- Before shipping a set, break the solution the way each README anti-pattern says and confirm a test fails. 02 G2 first passed with a `SECRET_KEY` fallback because Django itself rejects `""`; the test now also tries `"   "`.
- Tests that run management commands touching the DB (`makemigrations --check`) need `@pytest.mark.django_db`.
- Test file basenames must be unique across sets (`test_02_project.py`), because pytest imports them as top-level modules: two `test_gotchas.py` files break `pytest exercises`.
- Add every new abbreviation or label a set uses to `docs/glossary.md`. The learner asked for this: F401, A1 and G1 confused them.
- Earlier sets' tests must keep passing as `tracker/` grows: never assert a placeholder value. 02 asserted `context["issues"] == []`, which a set 03 QuerySet fails; loosened to `list(...) == []` (2026-12-12, checksums regenerated).
- A gotcha test must fail before the feature exists too: 04 G4 ("unknown slug → 404") passed with no project page at all, so it now asserts the real slug returns 200 first.
- Tests about transactions (all-or-nothing writes, `select_for_update`) need `@pytest.mark.django_db(transaction=True)`: inside the test transaction, the naive version fails with a confusing `TransactionManagementError` instead of the intended message, and a missing `atomic()` goes unnoticed.
- Django 6.x on Postgres reads `F()`-assigned fields back after `save()` (`UPDATE ... RETURNING`): don't claim the attribute stays an `F()` object, and don't build a test on it.
- `make_user` with a password costs about 0.3 s per user (hashing). Sets that never log in create users without one (04 went from 32 s to 1 s).
- Page query-count tests (04 G1) assume an anonymous client and a `base.html` that doesn't touch `user`. When a later set adds login or `{{ user }}` to the layout, re-check those budgets. (Re-checked in 05: `user` and `messages` in `base.html` cost an anonymous visitor no query.)
- Examinee sandboxes get their own database (`POSTGRES_DB=tracker_examinee` in the copied `.env`): an examinee `migrate` on the learner's dev DB would clash with the learner's own migrations. `git init` the copy with the repo's `.gitignore` (set 02's `.env` test runs `git check-ignore`). Drop the database afterwards.
- From set 05 on, `base.html` has a logout form: a test helper that posts "the first POST form" on a page posts the logout. Set 05's `submit` picks the form by its action.
- With `Client(enforce_csrf_checks=True)`, a PUT gets 403 from the CSRF check before the view can answer 405: test methods with the plain `client`.
- A 403 test for permissions must send a valid CSRF token, or the 403 comes from the CSRF check and proves nothing (05 G7 reads the `csrftoken` cookie). Break the view to confirm the test fails.

# Exercise 04: The ORM in depth (about 1 day)

Set 03 gave the tracker its data. This set makes the queries fast, correct when two requests
run at the same time, and able to answer questions about many rows at once: loading
relations up front, `F()` and bulk updates, `annotate()` and `aggregate()`, transactions and
row locks. These are the things a Django interview asks about after "what's a QuerySet?".

Items are labelled **A1–A5** (Part A, build it) and **G1–G8** (Part B gotchas). Unfamiliar
terms are in [`docs/glossary.md`](../../docs/glossary.md).

## Run

```bash
cd ~/playground/python/learn-django
docker compose -f tracker/compose.yaml up -d db
.venv/bin/python -m pytest exercises/04_orm_depth -q          # this set
.venv/bin/python -m pytest exercises/04_orm_depth -q -k g6    # one item
.venv/bin/python -m pytest exercises -q                       # all sets: 02 and 03 must stay green
```

You're done when every test is green, sets 02 and 03 still pass, **and** `answers.md` has a
short answer for each gotcha. No test reads `answers.md`. Don't edit the test files or
`conftest.py`. The factories are the same as in set 03, plus `set_updated_at` and
`sql_spy` (which records which transaction each query ran in).

All your code goes in the `issues` app, as before, plus one line in `config/urls.py`. Keep
using what you built in set 03 (`open()`, `overdue()`, `queries.py`). Many tests count SQL
queries with `CaptureQueriesContext`: when one fails, the message says how many ran.

Two tests (A5 `create_issue` and G8) run **without** the usual test transaction, so their data
is really committed, as in production. They take a few seconds longer.

## Part A: build it

### A1. Model changes

- Add `votes` to `Issue`: a whole number that can't be negative, default `0`. Make a **new**
  migration with `makemigrations issues`. Never edit `0001_initial.py`, because databases that
  already applied it would never see the change. Read `sqlmigrate issues 0002`: how does
  Django fill the column for the rows that already exist? (Worth knowing for interviews; no
  need to write it down.)
- Add `with_related()` to your `IssueQuerySet`. It loads each issue's `project`, `reporter`,
  `assignee` and `labels` up front: **one** query for the issues with their project and
  users, and **one** for all their labels, however many issues there are. It chains like
  `open()`: `Issue.objects.open().with_related()`. See G1.
- `project.get_absolute_url()` returns `/projects/<slug>/`, from the URL named
  `projects:detail` (A4).

### A2. Issue pages without N+1

- `/issues/` gets two new columns: the **assignee's username** (or "Unassigned") and the
  issue's **label names**. The project name becomes a link to the project's page.
- For an anonymous visitor, both `/issues/` and `/issues/<pk>/` run at most **2 queries**,
  whatever the number of issues, labels or users. Use `with_related()`. See G1. (A logged-in
  visitor costs a session and a user query more; that's set 05.)

Everything else about the two pages stays as in set 03.

### A3. Writes that the database does for you

Both functions go in `issues/queries.py`.

| Function | Does |
|---|---|
| `upvote(issue)` | Adds 1 to the issue's `votes` and returns the new count as an `int`. Afterwards `issue.votes` holds the new count too. Correct even when two requests vote at the same moment: see G2. A vote isn't an edit, so `updated_at` doesn't change. At most 2 queries |
| `close_stale_issues(project, *, days)` | Closes this project's **open** issues whose `updated_at` is more than `days` days ago. Returns how many it closed (`int`). **One** `UPDATE` query, not a loop. Closing is an edit, so the closed issues' `updated_at` becomes now: see G3 |

### A4. Reports

The query functions go in `issues/queries.py`. Each one runs **one** query. "Open" means
the same as your `open()` from set 03, and "overdue" the same as `overdue()`. Inside
`Count(filter=...)` you can't call `open()`, so define the open statuses **once** (a constant
on `Issue`, for example) and use it both in `open()` and in your `Q` objects. Then the
meaning of "open" still lives in one place.

| Function | Returns |
|---|---|
| `project_summaries()` | A **QuerySet** of **every** project, each with two extra attributes: `open_count` and `overdue_count`. Ordered by most open issues first, then by name. See G5 |
| `user_workload()` | A **QuerySet** of every user, ordered by username, each with `reported_count` (issues they reported, any status) and `open_assigned_count` (open issues assigned to them). See G6 |
| `issue_stats(project)` | A `dict` with exactly these keys: `{"total": ..., "open": ..., "overdue": ..., "votes": ...}`, all `int`. `total` counts the project's issues in any status, and `votes` adds up the votes of all of them. A project with no issues gives zeros: see G7 |

Then add the project page:

| URL | Name | View does | Template | Context |
|---|---|---|---|---|
| `/projects/<slug>/` | `projects:detail` | GET only. Shows the project's name, description, its `issue_stats` numbers, and its **open** issues, each title linking to its detail page. Unknown slug → 404 (G4). At most 4 queries, whatever the number of issues | `issues/project_detail.html` | `project`, `stats` (the `issue_stats` dict), `issues` (a QuerySet) |

The view lives in `issues/views.py`. For the URL, make an `issues/project_urls.py` with
`app_name = "projects"` and include it at `projects/` in `config/urls.py`. One app can have
more than one URLconf.

### A5. Transactions

| Function | Does |
|---|---|
| `create_issue(...)` (from set 03) | Same arguments and result as before, but **all or nothing**: if linking the labels fails, the issue isn't saved either, and the error still reaches the caller. The test passes a `Label` that was never saved, which can't be linked. Django's message for that is confusing: `Cannot add "<Label: never saved>": instance is on database "default", value is on database "None"`. It means "this label has no row in any database yet" |
| `take_next_issue(user, project)` | The "Take next issue" button for support staff. From this project's **open** (as in `open()`) **and unassigned** issues, picks the highest priority, then the oldest `created_at`. Assigns it to `user`, sets its status to *in progress*, saves it and returns it. Returns `None` when there's nothing left. Two agents clicking at the same moment must get **different** issues, and neither may wait for the other: see G8 |

## Hints for the new topics

Each example shows the *shape* of a feature, not the answer. They use the library app from
set 03 (authors, books, genres) plus a `Loan` model, on purpose.

**Loading relations up front** (Laravel's `with()`):
```python
Book.objects.select_related("author", "editor")   # FK / one-to-one: a JOIN, same query
Book.objects.prefetch_related("genres")           # M2M / reverse FK: 1 extra query for all rows
author.books.all()                                # uses the prefetch, no query...
author.books.filter(rating=2)                     # ...but filter() is a NEW query, per row
```
- `select_related` works only for relations that give **one** object (forward FK,
  one-to-one). For many-valued ones it raises `FieldError` and tells you the valid names.
- Prefetches combine with everything else: `Book.objects.filter(...).select_related(...)
  .prefetch_related(...)`. A QuerySet method can return `self.select_related(...)`.
- `get_object_or_404()` also accepts a QuerySet instead of a model:
  `get_object_or_404(Book.objects.select_related("author"), pk=pk)`.

**`F()`: let the database do it**:
```python
from django.db.models import F

Book.objects.filter(pk=pk).update(loans=F("loans") + 1)   # UPDATE ... SET loans = loans + 1
book.refresh_from_db(fields=["loans"])                    # re-read one column
Book.objects.filter(stock__lt=F("reserved"))              # compare two columns
```
- `qs.update(field=value, ...)` runs **one** `UPDATE ... WHERE` for every row in the
  QuerySet and returns how many rows changed (Laravel: `Book::where(...)->update([...])`).
- If you assign an `F()` to an instance's field and call `save()`, Django 6.1 on Postgres reads
  the new value back for you (`UPDATE ... RETURNING`). Older Django left the `F()` object in
  the attribute until `refresh_from_db()`, so you'll still see that call in most codebases.
- `save(update_fields=["loans"])` writes only the columns you name.

**Annotate and aggregate** (Laravel's `withCount()` and `sum()`):
```python
from django.db.models import Count, Q, Sum, Max

Author.objects.annotate(book_count=Count("books"))           # an extra attribute on each row
Author.objects.annotate(
    good=Count("books", filter=Q(books__rating=2)),          # COUNT(...) FILTER (WHERE ...)
)
Author.objects.annotate(n=Count("books", distinct=True))     # COUNT(DISTINCT ...)
Book.objects.aggregate(total=Count("pk"), newest=Max("published_on"))
# -> {"total": 42, "newest": date(...)}: ONE dict for the whole QuerySet
Book.objects.aggregate(pages=Sum("pages", default=0))
```
- `annotate()` adds a value **per row** (GROUP BY). `aggregate()` reduces the whole QuerySet
  to **one** dict and runs right away (it doesn't return a QuerySet).
- `Q` objects combine with `&` (and), `|` (or) and `~` (not), and you can keep one in a
  variable: `is_good = Q(rating=2)`, then `filter(is_good)` or `Count(..., filter=...)`. Inside
  `Count("books", filter=...)`, the lookups start from the model you annotate, so they begin
  with the relation name: `Q(books__rating=2)`.
- Order by an annotation like any field: `.order_by("-book_count", "name")`.
- The user model: `from django.contrib.auth import get_user_model`, then
  `get_user_model().objects...`.

**`get()` and its exceptions**:
```python
Book.objects.get(isbn=isbn)        # exactly one row, or it RAISES:
#   Book.DoesNotExist (no row)   Book.MultipleObjectsReturned (more than one)
Book.objects.filter(isbn=isbn).first()   # a row or None, never raises
get_object_or_404(Book, isbn=isbn)       # Http404 if missing: in views
```

**Transactions** (Laravel's `DB::transaction()`):
```python
from django.db import transaction

@transaction.atomic                 # the whole function is one transaction...
def lend(book, member):
    ...

with transaction.atomic():          # ...or only this block
    loan = Loan.objects.create(...)
    book.save()
# An exception leaving the block rolls back everything inside it, then keeps propagating.
```
- Outside `atomic()`, Django is in **autocommit**: every query is its own transaction and is
  saved the moment it runs.
- `atomic()` blocks can nest. The inner block becomes a *savepoint*: a partial rollback point.

**Row locks**:
```python
with transaction.atomic():
    loan = (Loan.objects.filter(returned=False).order_by("due")
            .select_for_update(skip_locked=True).first())   # SELECT ... FOR UPDATE SKIP LOCKED
    ...                                                      # lock held until the block ends
```
- `select_for_update()` locks the rows it reads. Another transaction that tries to lock or
  update the same rows **waits** until the first one commits or rolls back.
- `skip_locked=True` skips rows someone else has locked, instead of waiting for them.
  `nowait=True` raises an error instead of waiting.
- Django refuses `select_for_update()` outside a transaction
  (`TransactionManagementError`): in autocommit, the lock would be released as soon as it was
  taken.

**Seeing the SQL**: `print(qs.query)`, `qs.explain()`, or (with `DEBUG = True`)
`from django.db import connection; connection.queries` in `manage.py shell`. In a test,
`CaptureQueriesContext`, as the tests do.

## Part B: gotchas

Each of these is the "obvious" first attempt, and each has a test that fails for it. In
`answers.md`, write one or two sentences per gotcha: **what goes wrong** with the obvious
version, and **how you would notice it** in production. G6 and G8 ask for one more point
each; their headings in `answers.md` say which.

- **G1: N+1 queries.** Set 03's list page shows `issue.project.name`. Each project is loaded
  on first access, so 50 issues cost 1 query for the list plus 50 more for their projects. The
  new assignee and labels columns add two more queries per row. Every page looks fine in
  development with 3 issues. Count the queries for 1 issue and for 6, as the test does. Which
  relations need a JOIN, and which need a second query? Laravel: lazy loading versus `with()`.
- **G2: `issue.votes += 1; issue.save()`.** Python reads the count, adds 1, and writes the
  result back. Two requests that read `votes = 4` at the same moment both write `5`, so one vote
  is lost: a *race condition* (the result depends on timing). Laravel's `$issue->increment()`
  doesn't have this problem. Why not? What SQL does it run?
- **G3: `.update()` skips `save()`.** A bulk `.update()` is one SQL statement. It never calls
  your model's `save()`, so `auto_now` never runs. Neither do any custom `save()` logic or the
  `pre_save`/`post_save` signals (set 08). Laravel developers expect `updated_at` to change,
  because Eloquent's `where(...)->update()` sets it for you. Django's doesn't.
- **G4: `Project.objects.get(slug=slug)` in a view.** `get()` never returns `None`: when no row
  matches, it raises `Project.DoesNotExist`. Laravel turns `firstOrFail()`'s exception into
  a 404 for you. Django turns an unhandled `DoesNotExist` into a **500**. A mistyped or old
  URL then looks like a crash, both to the visitor and in your error tracker.
- **G5: `filter()` before `annotate()`.** `Project.objects.filter(issues__status="open")
  .annotate(n=Count("issues"))` counts only open issues, but it also **drops every project
  with no open issue**, because the `WHERE` removes those rows before `GROUP BY` sees them. The
  report must list every project. Where does the condition belong instead?
- **G6: two `Count`s multiply.** `annotate(a=Count("reported_issues"),
  b=Count("assigned_issues"))` joins the users table to the issues table twice. A user with 3
  reported and 2 assigned issues gets 3 × 2 = 6 joined rows, so both counts come out wrong.
  Write the SQL for one user to see it. The fix is one argument, but it costs the database
  extra work. Say what it costs in your answer.
- **G7: `Sum` of no rows is `None`.** SQL's `SUM()` over zero rows is `NULL`, not `0`.
  `COUNT()` is `0`. Laravel's `->sum()` quietly returns `0`, but Django's `aggregate()` returns
  `None`, and `None + 1` raises a `TypeError` far away from the query.
- **G8: "check, then assign" without a lock.** Two agents click *Take next issue* at the
  same moment. Both requests read the same "next" issue before either saves, so both are
  assigned the same issue, and the last save wins. Plain `select_for_update()` fixes that, but
  makes the second agent **wait** for the first, and every waiting request holds a worker
  process. The test plays the other agent with a second thread that has already locked the
  top issue. Your function must hand out the next one at once. Two more traps: a lock needs a
  transaction, and a lock is held until that transaction ends.

## Laravel → Django for this set

| Laravel | Django |
|---|---|
| `Issue::with('project')` | `select_related("project")` (FK: a JOIN) |
| `Issue::with('labels')` | `prefetch_related("labels")` (M2M or reverse FK: a second query) |
| `Model::preventLazyLoading()` | no switch: count queries in tests (`CaptureQueriesContext`, `assertNumQueries` in set 06) |
| `$issue->increment('votes')` | `Issue.objects.filter(pk=...).update(votes=F("votes") + 1)` |
| `Issue::where(...)->update([...])` | `.update(...)`, but `updated_at` is **not** set for you (G3) |
| `withCount('issues')` | `annotate(issues_count=Count("issues"))` |
| `withCount(['issues as open_count' => fn ($q) => $q->where(...)])` | `annotate(open_count=Count("issues", filter=Q(issues__...)))` |
| `->sum('votes')` (returns 0 for no rows) | `aggregate(v=Sum("votes", default=0))["v"]` (G7) |
| `orWhere()` | `Q(...) \| Q(...)` |
| `firstOrFail()` (404 for you) | `get_object_or_404()`; a bare `get()` gives a 500 (G4) |
| `DB::transaction(fn () => ...)` | `with transaction.atomic():` or `@transaction.atomic` |
| `->lockForUpdate()` | `select_for_update()` (inside `atomic()`) |
| `->lock('for update skip locked')` | `select_for_update(skip_locked=True)` |
| `DB::enableQueryLog()` / `getQueryLog()` | `connection.queries` (with `DEBUG`) or `CaptureQueriesContext` |

## Optional stretch (not graded)

- `user_workload()` with `Subquery` and `OuterRef` instead of `distinct=True`. Compare the
  two with `qs.explain()`.
- Give `Issue` a `Meta.indexes` entry that helps `take_next_issue` find its row fast, and
  read the `CREATE INDEX` with `sqlmigrate`.
- Install `django-debug-toolbar` and watch `/issues/`'s query count before and after A2.

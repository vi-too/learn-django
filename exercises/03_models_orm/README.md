# Exercise 03: Models and the ORM (about 1 day)

The tracker gets its data. You write the `Project`, `Label` and `Issue` models, read the
migration Django generates from them, query them with the QuerySet API, manage them in the
admin, and turn set 02's placeholder issue list into real pages.

Items are labelled **A1–A5** (Part A, build it) and **G1–G8** (Part B gotchas). Unfamiliar
terms are in [`docs/glossary.md`](../../docs/glossary.md).

## Run

```bash
cd ~/playground/python/learn-django
docker compose -f tracker/compose.yaml up -d db
.venv/bin/python -m pytest exercises/03_models_orm -q          # this set
.venv/bin/python -m pytest exercises/03_models_orm -q -k g4    # one item
.venv/bin/python -m pytest exercises -q                        # all sets: 02 must stay green
```

You're done when every test is green, set 02's tests still pass, **and** `answers.md` has
a short answer for each gotcha. No test reads `answers.md`. Don't edit the test files or
`conftest.py`. `conftest.py` holds the factories the tests use (`make_issue`,
`make_project`...), so it's worth reading.

All your code goes in the `issues` app: `models.py`, `admin.py`, `views.py`, `urls.py`, a new
`queries.py`, and its templates. Run `manage.py` commands from inside `tracker/`, as in set 02.

## Part A: build it

### A1. Models

Three models in `issues/models.py`. Every field is required unless the table says
*optional*. An optional field must be accepted **empty** by forms and the admin (read G2
before you choose between `null` and `blank`).

**`Project`**

| Field | Type | Notes |
|---|---|---|
| `name` | text, max 100 | unique |
| `slug` | slug | unique (`web-app`: used in URLs from set 04 on) |
| `description` | long text | optional |
| `created_at` | date and time | set when the row is created (see G1) |

`str(project)` is its name. Projects are ordered by name.

**`Label`**: `name`, text, max 50, unique. `str(label)` is its name. Labels are ordered by
name.

**`Issue`**

| Field | Type | Notes |
|---|---|---|
| `project` | FK → `Project` | deleting a project deletes its issues. Reverse name: `project.issues` |
| `title` | text, max 200 | |
| `description` | long text | optional |
| `status` | text, choices `Issue.Status` | default *open*. Pick a `max_length` that fits the longest stored value |
| `priority` | integer, choices `Issue.Priority` | default *medium* |
| `reporter` | FK → the user model | deleting a user who reported issues must **fail**. Reverse name: `user.reported_issues` |
| `assignee` | FK → the user model | optional. Deleting the user unassigns the issue. Reverse name: `user.assigned_issues` |
| `labels` | M2M → `Label` | optional. Reverse name: `label.issues` |
| `due_date` | date (no time) | optional |
| `created_at` | date and time | set when the row is created (see G1) |
| `updated_at` | date and time | updated on every save |

- Choices are classes **nested inside `Issue`**:
  - `Issue.Status`: `OPEN = "open"`, `IN_PROGRESS = "in_progress"`, `CLOSED = "closed"`, with
    the labels *Open*, *In progress*, *Closed*.
  - `Issue.Priority`: `LOW = 1`, `MEDIUM = 2`, `HIGH = 3`, labelled *Low*, *Medium*, *High*.
- `str(issue)` is `"#<pk> <title>"`, e.g. `#3 Login button broken`.
- Issues are ordered **newest first**, by `created_at`.
- `issue.get_absolute_url()` returns the issue's detail URL (`/issues/3/`, see A5). Build it
  with `reverse()`, not an f-string.
- `issue.is_overdue` is a **property** (set 01 A3): `True` when the issue has a due date, the
  date is before today, and the issue isn't closed.

Then, from `tracker/`: `python manage.py makemigrations issues` and **read** the file it
writes. Run `python manage.py sqlmigrate issues 0001` to see the SQL (you'll need it for G3),
then `migrate`. Create an admin user with `python manage.py createsuperuser` so you can add
data once A4 is done.

### A2. Custom QuerySet (Laravel's query scopes)

Give `Issue.objects` two methods that chain like `filter()` in any order and from any
starting point: `Issue.objects.filter(...).open()`, `Issue.objects.open().overdue()`, and
`project.issues.open()` too.

| Method | Returns |
|---|---|
| `open()` | issues that aren't closed (*open* and *in progress*) |
| `overdue()` | open issues whose due date is before today |

Use these two in A3 and A5 instead of repeating their filters.

### A3. Queries

`issues/queries.py`, one function per row. Each function builds its result with the ORM. No
looping over rows in Python and no raw SQL.

| Function | Returns |
|---|---|
| `create_issue(project, reporter, title, *, labels=(), **fields)` | a new, saved `Issue`. `labels` is any iterable of `Label`s (a list, a QuerySet...). `fields` passes on any other model fields (`priority=`, `assignee=`, `description=`...). See G7 |
| `search_issues(*, project=None, status=None, assignee=None, text=None)` | a **QuerySet** of issues. Each argument that isn't `None` narrows the result; `text` matches the title, ignoring case. No arguments means all issues. See G4 |
| `open_issue_count(project)` | an `int`: how many open issues the project has. See G5 |
| `has_overdue_issues(project)` | a `bool`: does the project have any overdue issue? See G5 |
| `latest_issue(project)` | the project's newest issue by `created_at` (any status), or `None` if it has none |
| `assigned_titles(user)` | a **`list`** of the titles of the user's open assigned issues: highest priority first, then **oldest** `created_at` first within a priority. One query that fetches only the titles |
| `projects_using_label(name)` | a **QuerySet** of the projects that have at least one issue with the label called `name`. See G6 |

### A4. Admin

Register all three models in `issues/admin.py`:
- `Issue`: the change list shows `title`, `project`, `status`, `priority` and `assignee`. You
  can filter it by `status`, `priority` and `project`, and search by `title`.
- `Project`: the admin fills in `slug` from `name` as you type.
- `Label`: the defaults are fine.

Then open `/admin/` in `runserver`, create a project, a few labels and issues, and check that
every page works.

### A5. Issue pages

| URL | Name | View does | Template | Context |
|---|---|---|---|---|
| `/issues/` | `issues:list` | GET only. The **open** issues, newest first. Each row shows the title as a link to its detail page, the project name and the status label (*In progress*, not `in_progress`). With no open issues, it says "No issues yet" | `issues/issue_list.html` | `issues`: a QuerySet |
| `/issues/<pk>/` | `issues:detail` | GET only. Shows the title, project name, status label, priority label, reporter's username, assignee's username (or "Unassigned") and every label's name. Unknown pk → 404 | `issues/issue_detail.html` | `issue` |

Both templates extend `base.html`, and links still use `{% url %}` (or
`{{ issue.get_absolute_url }}`). Set 02's `/issues/` test must stay green.

You'll measure what the project name costs on the list page in set 04.

## Hints for the new topics

Each example below shows the *shape* of a feature, not the answer. They use a library
app (authors, books, genres) on purpose.

**Fields**:
```python
from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

class Book(models.Model):
    class Format(models.TextChoices):         # stored value, human label
        PAPER = "paper", "Paperback"
        EBOOK = "ebook", "E-book"

    class Rating(models.IntegerChoices):
        BAD = 1, "Bad"
        GOOD = 2, "Good"

    author = models.ForeignKey("Author", on_delete=models.CASCADE, related_name="books")
    editor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                               null=True, blank=True, related_name="edited_books")
    genres = models.ManyToManyField("Genre", blank=True, related_name="books")
    title = models.CharField(max_length=200)
    isbn = models.SlugField(unique=True)
    format = models.CharField(max_length=10, choices=Format, default=Format.PAPER)
    rating = models.PositiveSmallIntegerField(choices=Rating, default=Rating.GOOD)
    published_on = models.DateField()
    added_at = models.DateTimeField(auto_now_add=True)    # set on INSERT only
    edited_at = models.DateTimeField(auto_now=True)       # set on every save()

    class Meta:
        ordering = ["title"]                  # "-title" for descending

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("books:detail", kwargs={"pk": self.pk})
```
- Point user FKs at `settings.AUTH_USER_MODEL` (a string), not at `get_user_model()`: models
  load before the user model can be looked up.
- `book.get_format_display()` returns the label (*Paperback*). Templates call it without
  brackets: `{{ book.get_format_display }}`.
- `on_delete` options: `CASCADE` (delete these rows too), `PROTECT` (refuse with
  `ProtectedError`), `SET_NULL` (needs `null=True`), `RESTRICT`, `SET_DEFAULT`, `DO_NOTHING`.
- `null` is about the **database** column (may it hold NULL?). `blank` is about
  **validation** (may forms and the admin leave it empty?). They are independent (G2).
- Today's date in the project's time zone: `timezone.localdate()`. The current moment:
  `timezone.now()`.

**Custom QuerySet**:
```python
class BookQuerySet(models.QuerySet):
    def published(self):
        return self.filter(published_on__lte=timezone.localdate())

class Book(models.Model):
    ...
    objects = BookQuerySet.as_manager()

Book.objects.published()                  # also author.books.published()
```

**QuerySet API**:
```python
Book.objects.filter(title__icontains="django", rating__gte=2)   # WHERE ... AND ...
Book.objects.exclude(format="ebook")                             # WHERE NOT ...
Book.objects.filter(author__name="Ana")        # follow an FK: one JOIN
Author.objects.filter(books__genres__name="SF")  # follow reverse/M2M names: JOINs
Book.objects.filter(published_on__lt=some_date, editor__isnull=True, pk__in=[1, 2])
Book.objects.order_by("-rating", "title")      # overrides Meta.ordering
Book.objects.first()                           # an object or None (Laravel's first())
Book.objects.values_list("title", flat=True)   # Laravel's pluck("title")
Book.objects.count(), Book.objects.filter(...).exists()
Author.objects.filter(...).distinct()          # SELECT DISTINCT
Book.objects.all()[:5]                         # LIMIT 5 (negative indexes aren't supported)
```
- **A QuerySet is a query, not a list.** Building and chaining runs no SQL. The query runs when
  you use the rows: `for`, `list()`, `len()`, `bool()` / `if qs:`, or printing it.
- **Every method returns a new QuerySet** and leaves the old one unchanged (G4).
- See the SQL: `print(qs.query)`. In a test, `CaptureQueriesContext` records every query
  (look at how the tests use it).

**Many-to-many**: `book.genres.add(g1, g2)`, `.remove(g1)`, `.set([g1, g2])` (Laravel's
`attach`, `detach`, `sync`), `.clear()`. The links live in a separate join table (Laravel's
pivot table), whose rows hold the ids of both sides (G7).

**Admin**:
```python
from django.contrib import admin

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ["title", "author", "format"]
    list_filter = ["format"]
    search_fields = ["title"]
    prepopulated_fields = {"isbn": ["title"]}

admin.site.register(Genre)                   # default options
```

**Templates**: `{% for book in books %}...{% empty %}Nothing here{% endfor %}`.
`{{ book.editor.username|default:"Nobody" }}` shows a fallback when the value is empty or
`None`.

**Trying things out**: `python manage.py shell` is `php artisan tinker`, with your models
already imported.

## Part B: gotchas

Each of these is the "obvious" first attempt, and each has a test that fails for it. In
`answers.md`, write one or two sentences per gotcha: **what goes wrong** with the obvious
version, and **how you would notice it** in production.

- **G1: `created_at = models.DateTimeField(default=timezone.now())`.** Note the brackets. When
  does `timezone.now()` run: on every insert, or once? Compare with set 01 G1 (mutable
  default arguments): it's the same mistake. Also, `datetime.now()` gives a *naive* datetime
  (no time zone), and with `USE_TZ = True` Django warns about every one it saves. Pick between
  `auto_now_add=True` and a correct `default`, and say in your answer how they differ.
- **G2: `description = models.TextField(null=True)`.** It's Laravel's `->nullable()`, but in
  Django a text column with `null=True` has **two** empty values, `NULL` and `""`, so
  `filter(description="")` misses some rows. Django's convention: text fields use
  `blank=True` and store `""`. The opposite mistake: an optional field without `blank=True`
  passes `save()` but fails validation (`full_clean()`), so the admin refuses to save an issue
  with no assignee.
- **G3: `on_delete=models.CASCADE` everywhere.** Tutorials use it on every FK. On `reporter`,
  deleting a user would silently delete every issue they ever reported, along with the
  history. Choose each FK's `on_delete` from the A1 notes. Then look at your `sqlmigrate`
  output: does the FK constraint say `ON DELETE CASCADE`? So who does the deleting? Your answer
  should say. (Django 6.1 also has database-level options such as `models.DB_CASCADE`. You
  don't need them here.)
- **G4: `qs.filter(status=status)` on its own line.** A Laravel query builder changes in
  place (`$query->where(...)`). A Django QuerySet doesn't: `filter()` returns a **new**
  QuerySet, and a result nobody assigns is thrown away. `search_issues` adds a filter per
  argument, which is exactly where this bites.
- **G5: `len(qs)` and `if qs:`.** Both load **every row** into Python objects, just to count
  them or to see whether there is one. With 50,000 issues that's slow and uses a lot of
  memory. Ask the database the smaller question.
- **G6: duplicate rows from a join.** `Project.objects.filter(issues__labels__name="bug")`
  joins projects to issues to labels, and returns a project once **per matching issue**. A
  project with three bugs shows up three times. SQL would give you the same rows. The result
  must still be a QuerySet of `Project`s, so think `SELECT DISTINCT`, not `GROUP BY`.
- **G7: `Issue.objects.create(..., labels=labels)`.** It raises `TypeError`. Building it
  with `issue = Issue(...)` (not saved yet), then calling `issue.labels.add(...)` before
  `issue.save()` raises `ValueError`. A many-to-many
  link is a row in the join table that holds the **issue's id**. When does the issue get one?
- **G8: two FKs to the same model without `related_name`.** Both `reporter` and `assignee`
  would give users a reverse accessor called `issue_set`. Django refuses to start and names
  the clash (a *system check* error, `fields.E304`). Try it once to see the message, then use
  the A1 names: `user.issue_set` wouldn't tell a reader which relation it means anyway.

## Laravel → Django for this set

| Laravel | Django |
|---|---|
| Eloquent model + hand-written migration | a model class; `makemigrations` writes the migration from it |
| `php artisan migrate --pretend` | `python manage.py sqlmigrate issues 0001` |
| `$table->foreignId('project_id')->constrained()->cascadeOnDelete()` | `ForeignKey(Project, on_delete=models.CASCADE)` |
| `->nullOnDelete()` / `->restrictOnDelete()` | `on_delete=models.SET_NULL` / `models.PROTECT` |
| `->nullable()` | `null=True` (and usually `blank=True`; see G2 for text) |
| `belongsTo` / `hasMany` | `ForeignKey` / the reverse name (`project.issues`) |
| `belongsToMany` + pivot table | `ManyToManyField` (Django creates the join table) |
| `attach` / `detach` / `sync` | `.add()` / `.remove()` / `.set()` |
| Backed enum + `$casts` | `TextChoices` / `IntegerChoices` |
| `$timestamps` (`created_at`, `updated_at`) | `auto_now_add=True` / `auto_now=True` |
| Local scope `scopeOpen($query)` | a `QuerySet` method + `as_manager()` |
| `where()` / `whereNot()` | `filter()` / `exclude()` |
| `pluck('title')` | `values_list("title", flat=True)` |
| `->count()` / `->exists()` | `.count()` / `.exists()` |
| `orderByDesc('created_at')` / `->latest()` | `order_by("-created_at")` (Django's `.latest("created_at")` is different: it returns one row and raises `DoesNotExist` when there is none, like `->latest()->firstOrFail()`) |
| `$query->toSql()` | `print(qs.query)` |
| `php artisan tinker` | `python manage.py shell` |
| Nova / Filament | the admin (built in) |
| Route model binding | `get_object_or_404(Issue, pk=pk)` |

## Optional stretch (not graded)

- Add `constraints = [models.CheckConstraint(...)]` to `Issue.Meta` so the database itself
  rejects a `priority` outside 1–3, and see the `ALTER TABLE` it generates.
- Write a data migration (`makemigrations issues --empty`, then `RunPython`) that creates the
  labels `bug`, `feature` and `docs`.

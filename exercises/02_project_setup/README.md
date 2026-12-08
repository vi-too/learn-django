# Exercise 02: Project setup (about 1 day)

From this set on you build one portfolio project: **`tracker`**, a small issue-tracker
that becomes a REST API by set 07. Today you lay the foundation that every Django job
expects you to get right on day one: Postgres in Docker, settings from environment
variables, a custom User model, URLs, views and templates.

Items are labelled **A1–A5** (Part A, build it) and **G1–G8** (Part B gotchas). Unfamiliar
terms are in [`docs/glossary.md`](../../docs/glossary.md).

## Before you start: Docker in WSL

`docker` must work inside your WSL terminal. If `docker version` says *"could not be found in
this WSL 2 distro"*, open Docker Desktop → **Settings → Resources → WSL integration**, turn on
your distro, click *Apply & restart*, then open a new terminal.

## Run

```bash
cd ~/playground/python/learn-django
docker compose -f tracker/compose.yaml up -d db          # start Postgres (after A2)
.venv/bin/python -m pytest exercises/02_project_setup -q   # everything
.venv/bin/python -m pytest exercises/02_project_setup -q -k g5
```

Tests import your project from `tracker/`, so the names below (folders, URL names, template
names, context variables) are part of the spec. Until `tracker/manage.py` exists, most tests
are skipped or fail at import, which is expected.

You're done when every test is green **and** `answers.md` has a short answer for each gotcha.
No test reads `answers.md`, so it's up to you. Don't edit the test files or `conftest.py`.

## Target layout

```
tracker/
├── manage.py
├── compose.yaml
├── .env.example          # committed: every variable, no real secrets
├── .env                  # NOT committed: your real values
├── requirements.txt
├── requirements-dev.txt
├── config/               # the "project" package: settings.py, urls.py, env.py, views.py
├── accounts/             # app: the custom User model
├── issues/               # app: issue pages (models arrive in set 03)
└── templates/            # project-wide templates: base.html, home.html, 404.html
```

## Part A: build it

**Running `manage.py`:** app commands (`startapp`, `makemigrations`, `migrate`, `runserver`)
run from inside `tracker/`, because `startapp` creates the app folder in the current
directory. The venv lives one level up, so either `source ../.venv/bin/activate` once per
terminal (then plain `python manage.py ...`), or write `../.venv/bin/python manage.py ...`.

### A1. Project and dependencies

1. `mkdir tracker && .venv/bin/django-admin startproject config tracker` (install Django
   first). The second argument puts `manage.py` in `tracker/` and the settings package in
   `tracker/config/`.
2. Split your dependencies, the way Composer splits `require` and `require-dev`:
   - `requirements.txt` (what production needs): `Django`, `psycopg[binary]`, `python-dotenv`.
   - `requirements-dev.txt` starts with the line `-r requirements.txt`, then adds `pytest`,
     `pytest-django` and `pyyaml` (the tests use it to read your compose file).
   - Pin every package with `==` (see the hint below). Then install:
     `uv pip install --python .venv/bin/python -r tracker/requirements-dev.txt`.

### A2. Postgres with Docker Compose

`tracker/compose.yaml` with one service named **`db`**:
- Postgres image with a **pinned major version** (see G4).
- Reads `POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD` from `.env` (`env_file:`), so
  the password never appears in the compose file.
- Publishes port `5432`, so Django running on your machine can connect to `localhost:5432`.
- A **named volume** mounted at the data directory, so `docker compose down` doesn't delete
  your data.
- A `healthcheck` that runs `pg_isready`.

Also create `tracker/.env.example` listing every variable settings.py reads (`SECRET_KEY`,
`DEBUG`, `ALLOWED_HOSTS`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`,
`POSTGRES_PORT`) with harmless example values. Copy it to `tracker/.env` and fill in real
values. `.env` is already git-ignored, and a test checks that it stays that way.

### A3. Settings from environment variables

Write `tracker/config/env.py` with three helpers, then use them in `settings.py`:

| Helper | Returns | Raises `ImproperlyConfigured` (with the variable's name in the message) when |
|---|---|---|
| `env_bool(name, default=False)` | `True` for `1/true/yes/on`, `False` for `0/false/no/off/""` (any case, surrounding spaces ignored); `default` if unset | the value is anything else, e.g. `"maybe"` |
| `env_list(name, default=None)` | comma-separated values, stripped, empties dropped (`"a, b ,"` → `["a", "b"]`); a **new** empty list if unset and no default | never |
| `env_required(name)` | the value | it's unset, empty, or only spaces |

In `settings.py`:
- Load `BASE_DIR / ".env"` with python-dotenv **before** reading anything. Real environment
  variables must win over `.env` (python-dotenv's default, so don't pass `override=True`).
  Servers set real environment variables, and your `.env` must never override them.
- `SECRET_KEY` is required. `DEBUG` is a bool (default `False`). `ALLOWED_HOSTS` is a list.
- `DATABASES["default"]` uses `django.db.backends.postgresql`, and its `NAME`, `USER`,
  `PASSWORD`, `HOST`, `PORT` come from the `POSTGRES_*` variables. `POSTGRES_HOST` and
  `POSTGRES_PORT` may default to `localhost` and `5432`. The other three are required.

### A4. Custom User model (before your first `migrate`!)

- `python manage.py startapp accounts` and `python manage.py startapp issues` (from inside
  `tracker/`). Add **both** to `INSTALLED_APPS`: an app that isn't listed is invisible to
  Django, including its `templates/` folder.
- `accounts.models.User` subclasses `AbstractUser`. It needs no extra fields yet.
- `AUTH_USER_MODEL = "accounts.User"` in settings.
- Register it in the admin with Django's `UserAdmin`, so the admin's password and permission
  screens keep working.
- Only now: `makemigrations`, then `migrate`. Read G3 before you run either one.

### A5. URLs, views and templates

| URL | Name | View does | Template | Context |
|---|---|---|---|---|
| `/` | `home` | renders a welcome page | `home.html` | none |
| `/health/` | `health` | GET only. Runs `SELECT 1`. `200 {"status": "ok", "database": "ok"}`; if the database raises a `DatabaseError`: `503 {"status": "error", "database": "error"}` | none (JSON) | none |
| `/issues/` | `issues:list` | placeholder until set 03: shows "No issues yet" | `issues/issue_list.html` | `issues` = `[]` |
| `/users/<username>/` | `accounts:profile` | shows the username and full name; unknown user → 404 | `accounts/profile.html` | `profile_user` |

- `home` and `health` can live in `config/views.py`. The other two belong to their apps,
  each with its own `urls.py` and `app_name`, included from `config/urls.py`.
- `templates/base.html` holds the page skeleton, with `{% block title %}` and
  `{% block content %}`, and a nav that links to the home page and the issue list. Every
  page extends it, including `404.html`.
- Links use `{% url %}`. A test fails on any `href="/...`.
- Why `profile_user` and not `user`? Django's auth context processor already puts the
  **logged-in** user in every template as `user`. If you reuse the name, you shadow it.

## Hints for the new topics

Each example below shows the *shape* of a feature, not the answer.

**Pinning**: `pip freeze` / `uv pip freeze` prints exact installed versions (`Django==6.1.4`).
Pinned versions make "works on my machine" also work in CI and production, the same reason you
commit `composer.lock`.

**Compose shape** (a different service, on purpose):
```yaml
services:
  cache:
    image: redis:8.2            # pinned
    env_file: .env
    ports: ["6379:6379"]
    volumes: ["cache_data:/data"]
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
volumes:
  cache_data:
```
For Postgres, the data directory is `/var/lib/postgresql/data` up to version 17, and
`/var/lib/postgresql` from 18 on. `pg_isready` takes `-U <user> -d <db>`. To use a `.env`
value inside compose.yaml, write `$${POSTGRES_USER}` (the double `$` hands it to the shell in
the container) or `${POSTGRES_USER}` (compose substitutes it when it reads the file).

**Reading the environment**: `os.environ.get("NAME")` returns a **string** or `None`, never a
bool or a list. `from django.core.exceptions import ImproperlyConfigured` is Django's error for
bad configuration.

**python-dotenv**:
```python
from dotenv import load_dotenv
load_dotenv(some_path)      # sets os.environ entries that aren't already set
```

**Function views**:
```python
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

@require_GET                          # anything but GET/HEAD → 405
def detail(request, slug):            # <slug> from the URL arrives as an argument
    thing = get_object_or_404(Thing, slug=slug)   # raises Http404 if missing
    return render(request, "things/detail.html", {"thing": thing})
```
**Path converters** decide what a URL segment may contain: `str` (anything except `/`), `int`,
`slug` (letters, digits, `-`, `_`), `uuid`, `path` (anything, including `/`). Pick one that
matches every username Django accepts. Django usernames may contain `@ . + - _`.

`JsonResponse(data, status=503)` returns JSON. `from django.db import connection` gives you
the default database, and `with connection.cursor() as cursor: cursor.execute("SELECT 1")`
runs raw SQL.

**App URLconf + namespace**:
```python
# things/urls.py
app_name = "things"
urlpatterns = [path("<slug:slug>/", views.detail, name="detail")]
# config/urls.py
urlpatterns = [path("things/", include("things.urls"))]
# template: {% url "things:detail" slug=thing.slug %}   Python: reverse("things:detail", ...)
```

**Templates**: add `BASE_DIR / "templates"` to `TEMPLATES[0]["DIRS"]` for project-wide
templates. App templates go in `<app>/templates/<app>/...` (see G6).
```django
{% extends "base.html" %}
{% block content %}<h1>{{ thing.name }}</h1>{% endblock %}
```

**Testing the 404 page by hand**: Django only uses your `404.html` when `DEBUG` is `False`,
and with `DEBUG=False` it refuses any `Host` header that isn't in `ALLOWED_HOSTS`. Try
`DEBUG=0 ALLOWED_HOSTS=localhost python manage.py runserver`.

## Part B: gotchas

Each of these is the "obvious" first attempt, and each has a test that fails for it. In
`answers.md`, write one or two sentences per gotcha: **what goes wrong** with the obvious
version, and **how you would notice it** in production.

- **G1: `DEBUG = os.environ.get("DEBUG", False)`.** Every environment variable is a string.
  What is `bool("False")`? A production server with `DEBUG=False` in its environment would
  show full tracebacks, settings and SQL to every visitor.
- **G2: the `SECRET_KEY` that `startproject` wrote.** It starts with `django-insecure-` and is
  now in your git history. `os.environ.get("SECRET_KEY", "django-insecure-...")` is no better:
  forget the variable on the server and production silently runs with a key everyone can read.
  The key signs sessions and password-reset links. A missing key should stop the app from
  starting.
- **G3: swapping the User model after the first `migrate`.** Django's own `admin` and `auth`
  migrations point at whichever User model existed when they first ran. Switch later and
  `migrate` fails with `InconsistentMigrationHistory`. Fixing it on a live database is a
  painful manual job. The Django docs say: always start a project with a custom User, even
  an empty one. (Laravel ships a `User` model in your app, so you never hit this there.)
- **G4: `image: postgres` (or `postgres:latest`).** It works today. Months later a teammate
  pulls, gets the next major version, and Postgres refuses to start because the on-disk data
  format changed. Pin the major version you develop and deploy on.
- **G5: `path("health", ...)` without a trailing slash.** Laravel routes have no trailing
  slash, Django's convention has one. With `APPEND_SLASH` (on by default), a GET to `/health`
  is redirected to `/health/`. A POST to a URL without a slash can't be redirected without
  losing its body, so Django raises an error in `DEBUG` mode. Try it with `curl -X POST`.
- **G6: `accounts/templates/profile.html`.** Django searches every app's `templates/` folder
  as one big folder, and the first match wins. Two apps with a `detail.html` means one app
  silently renders the other's page. That's why the path repeats the app name.
- **G7: "my `404.html` doesn't show up".** With `DEBUG=True` Django shows its yellow debug
  page instead. Your custom page only appears when `DEBUG=False`. The test switches it off for
  you.
- **G8: `{{ value|safe }}`.** Django escapes `{{ }}` output by default, the same as Blade's
  `{{ }}`. `|safe` (or `mark_safe`) is Blade's `{!! !!}`. Use it on user input and a
  first name like `<script>…</script>` runs in every visitor's browser (XSS, cross-site
  scripting). The test signs up a user with that first name.

## Laravel → Django for this set

| Laravel | Django |
|---|---|
| `.env` + `env('X', default)` | `.env` + python-dotenv + your `env.py` helpers |
| `config/app.php` | `config/settings.py` (one module, uppercase names) |
| `APP_KEY` | `SECRET_KEY` |
| `APP_DEBUG` | `DEBUG` |
| (trusted hosts middleware) | `ALLOWED_HOSTS` |
| Sail / `docker-compose.yml` | `compose.yaml` (here only Postgres; Django runs in your venv) |
| `php artisan serve` | `python manage.py runserver` |
| `composer.json` / `require-dev` | `requirements.txt` / `requirements-dev.txt` |
| `Route::get('/x', ...)->name('x')` | `path("x/", view, name="x")` |
| `route('posts.show', $post)` | `{% url "posts:show" pk=post.pk %}` / `reverse(...)` |
| Route groups with a name prefix | `include()` + `app_name` |
| `@extends` / `@section` / `@yield` | `{% extends %}` / `{% block %}` |
| `abort(404)` / `findOrFail` | `raise Http404` / `get_object_or_404` |
| `resources/views/errors/404.blade.php` | `templates/404.html` |

## Optional stretch (not graded)

Add a `web` service to `compose.yaml` that builds a `Dockerfile` and runs `runserver` against
the `db` service. Inside the compose network the database's hostname is `db`, not
`localhost`. That's why `POSTGRES_HOST` is a variable.

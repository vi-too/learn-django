# Glossary

Abbreviations and labels used in this repo. New sets add their terms here, so check this
file when something is unclear. Grouped by topic, alphabetical within each group.

## Exercise labels and grading

| Term | Meaning |
|---|---|
| **A1, A2, …** | Item numbers in **Part A** of a set (new skills you implement). In set 01: A1 comprehensions, A2 decorators, A3 classes, A4 `save()`/`super()`, A5 context managers. In set 02: A1 dependencies, A2 Docker Compose, A3 settings from env vars, A4 custom User, A5 URLs/views/templates. In set 03: A1 models, A2 custom QuerySet, A3 queries, A4 admin, A5 issue pages. In set 04: A1 model changes, A2 issue pages without N+1, A3 writes, A4 reports, A5 transactions. In set 05: A1 log in/out, A2 sign up, A3 `IssueForm`, A4 create page, A5 edit page and who may edit. |
| **G1, G2, …** | Item numbers for the **G**otchas in **Part B** (buggy code for you to fix). |
| **NN** | A placeholder for a set number: `exercises/NN_*` means `exercises/01_python_gaps`, `exercises/02_...` and so on. |
| **Set** | One exercise folder (`exercises/01_python_gaps`). There are 10 in `docs/roadmap.md`. |
| **Stub** | A function with no real body yet (`raise NotImplementedError`) that you fill in. |
| **Examinee** | A subagent that solves each new set before you get it, to prove the set is solvable and bug-free. |
| **Examiner** | The `/examiner NN` command that grades *your* solution. |
| **Rubric** | The grader's notes on what a good answer looks like. Reading it spoils the set. |
| **✅ / ⚠️ / ❌** | Examiner results: correct / passes the tests but has a problem / fails or has a bug. |
| **PASS / NOT YET** | The examiner's verdict on the whole set. |
| **Checksum** (`.test_checksums`) | A fingerprint of each test file (made with SHA-256, a hashing algorithm) that shows whether it was edited. |

## Code comments and markers

| Term | Meaning |
|---|---|
| **`# noqa`** | "No quality assurance": tells a linter (a code-style checker such as flake8 or ruff) to skip warnings on this line. |
| **F401** | The linter rule code for "imported but unused". `# noqa: F401` silences only that rule, so set 01 can import `copy` and `functools` before you use them. Laravel equivalent: a PHPStan ignore comment. |
| **TODO** | A spot you still need to write. |
| **DO NOT EDIT** | Code the tests depend on. Changing it counts as tampering. |
| **`__name__`, `__init__` etc.** | "Dunder" (**d**ouble **under**score) names: special attributes and methods Python calls for you. |

## Python

| Term | Meaning |
|---|---|
| **PEP 8** | The official Python style guide (PEP = Python Enhancement Proposal). |
| **venv / `.venv`** | Virtual environment: a per-project folder of installed packages (like `vendor/` in Laravel). |
| **uv** | A fast tool that creates venvs and installs packages (replaces `pip` + `venv`). |
| **pip** | Python's package installer (Composer equivalent). |
| **MRO** | Method Resolution Order: the order Python searches parent classes when you call a method or `super()`. Matters with mixins (set 08). |
| **`*args, **kwargs`** | Collect any extra positional / keyword arguments. |
| **Pinning** (`Django==6.1.4`) | Fixing a dependency to one exact version, so every machine installs the same thing. Like committing `composer.lock`. |
| **`requirements.txt` / `requirements-dev.txt`** | Lists of packages to install. The dev file starts with `-r requirements.txt` ("include that file") and adds test tools: Composer's `require` vs `require-dev`. |
| **Environment variable (env var)** | A named string the operating system passes to a program (`DEBUG=1`). Always a string. |
| **`.env` / python-dotenv** | A file of `NAME=value` lines; the python-dotenv package loads it into the environment, like Laravel's `.env`. Never committed. |

## Django and its ecosystem

| Term | Meaning |
|---|---|
| **MTV** | Model–Template–View, Django's version of MVC. Django **View** = Laravel **Controller**. |
| **ORM** | Object-Relational Mapper: Django's version of Eloquent. |
| **URLconf** | A `urls.py` file that maps URLs to views (Laravel's `routes/web.php`). |
| **QuerySet** | A lazy database query (like an Eloquent query builder). It doesn't run until you use the results. |
| **FK** | Foreign Key: a `ForeignKey` field, like Eloquent's `belongsTo`. |
| **M2M** | Many-to-Many: a `ManyToManyField`, like `belongsToMany`. |
| **N+1** | A performance bug: 1 query for a list, plus 1 more query per row. Fixed with `select_related`/`prefetch_related` (Laravel: `with()`). |
| **F / Q objects** | `F("field")` refers to a column value inside a query. `Q(...)` builds OR/AND/NOT conditions. |
| **CBV / FBV** | Class-Based View / Function-Based View. |
| **DRF** | Django REST Framework: the standard library for building APIs. |
| **CSRF** | Cross-Site Request Forgery: another website makes a logged-in user's browser send a request to your site (the browser adds the user's cookies). Forms block it with a hidden token (`{% csrf_token %}`, Laravel's `@csrf`). |
| **`@csrf_exempt`** | A decorator that turns the CSRF check off for one view. Almost never the right fix for a 403. |
| **`DEBUG`, `ALLOWED_HOSTS`, `APPEND_SLASH`, `INSTALLED_APPS`** | Django settings. Uppercase names in `settings.py` are configuration constants. |
| **`ImproperlyConfigured`** | Django's exception for bad or missing settings. |
| **`AUTH_USER_MODEL` / `AbstractUser`** | The setting that names your User model (`"accounts.User"`), and the base class that gives it Django's standard user fields. |
| **`get_user_model()`** | Returns the active User model. Use it instead of importing `django.contrib.auth.models.User`. |
| **`include()` / `app_name`** | Plug an app's `urls.py` into the project's URLs / give its URL names a prefix (`issues:list`), like a Laravel route group with a name prefix. |
| **Context / context processor** | The dict of variables a template sees / a function that adds variables to *every* template (e.g. the logged-in `user`). |
| **Autoescape** | Django replaces `<` with `&lt;` etc. in `{{ }}` output, so user input can't inject HTML. `\|safe` turns it off. |
| **WSGI / ASGI** | The interfaces between a Python web app and the server (synchronous / async). Gunicorn is a WSGI server, playing PHP-FPM's role. |
| **Migration** | A Python file in `<app>/migrations/` describing a database change. `makemigrations` writes it from your models, `migrate` applies it, `sqlmigrate app 0001` prints its SQL, `showmigrations` lists what's applied. |
| **`null` / `blank`** | `null=True`: the database column may hold NULL. `blank=True`: forms and the admin may leave the field empty. Independent of each other. |
| **`on_delete`** | What happens to rows pointing at a deleted row: `CASCADE` (delete them too), `PROTECT` (refuse, `ProtectedError`), `SET_NULL` (empty the FK). |
| **`related_name` / reverse accessor** | The name for following an FK backwards: `related_name="issues"` gives `project.issues`. Without it Django uses `issue_set`. |
| **Choices (`TextChoices` / `IntegerChoices`)** | Django's enums for a field's allowed values: each member has a stored value (`"open"`) and a label (*Open*). Like a PHP backed enum. |
| **Lookup (`__icontains`, `__lt`, `__in`, `__isnull`)** | The suffix after `__` in `filter()` that picks the comparison: `title__icontains="x"` is `ILIKE '%x%'`. `project__slug` (a field name before `__`) follows a relation instead. |
| **Manager / custom QuerySet** | `Model.objects` is the manager, the starting point for queries. A `QuerySet` subclass with your own methods, attached with `as_manager()`, is Django's version of Eloquent query scopes. |
| **`values_list(..., flat=True)`** | Fetch only some columns as plain values instead of model objects: Laravel's `pluck()`. |
| **`full_clean()`** | Runs a model's validation (required fields, `max_length`, choices...). `save()` doesn't call it; forms and the admin do. |
| **`ValidationError` / `ProtectedError`** | Raised for invalid data / when `on_delete=PROTECT` blocks a delete. |
| **System check (`fields.E304`, `fields.W161`)** | Django's startup checks of your models and settings. `E` codes are errors (Django won't run), `W` codes are warnings. Run them with `python manage.py check`. |
| **`auto_now_add` / `auto_now`** | A date/time field set automatically on INSERT only / on every `save()`. Laravel's `created_at` / `updated_at` timestamps. |
| **Aware / naive datetime** | A datetime with / without a time zone. With `USE_TZ = True`, use `timezone.now()` (aware), not `datetime.now()` (naive). |
| **`get_absolute_url()`** | A model method returning the object's own URL. The admin's "View on site" button and templates use it. |
| **Slug / `SlugField`** | A URL-friendly name (`web-app`): letters, digits, `-` and `_`. |
| **`manage.py shell`** | An interactive Python prompt with Django loaded: `php artisan tinker`. |
| **Join table** | The extra table behind a many-to-many field, one row per link (Laravel's pivot table). |
| **`select_related` / `prefetch_related`** | Load relations up front, Laravel's `with()`. `select_related` JOINs single-valued relations (FK, one-to-one) into the same query; `prefetch_related` runs one extra query for many-valued ones (M2M, reverse FK). |
| **`annotate()` / `aggregate()`** | `annotate()` adds a computed value to **each** row (`Count`, `Sum`... with `GROUP BY`), like `withCount()`. `aggregate()` reduces the whole QuerySet to **one** dict. |
| **`Count(..., filter=Q(...))` / `distinct=True`** | Count only matching rows (SQL `COUNT(...) FILTER (WHERE ...)`) / count each row once (`COUNT(DISTINCT ...)`). |
| **`.update()` (bulk update)** | One SQL `UPDATE` for every row in a QuerySet. Returns the number of rows changed. Doesn't call `save()`, so `auto_now` and signals don't run. |
| **`DoesNotExist` / `MultipleObjectsReturned`** | The exceptions `get()` raises when no row / more than one row matches. Each model has its own: `Project.DoesNotExist`. |
| **Transaction / `transaction.atomic()`** | A group of queries that is saved all together or not at all (commit / rollback). `atomic()` is Laravel's `DB::transaction()`. |
| **Autocommit** | Django's default outside `atomic()`: every query is its own transaction, saved as soon as it runs. |
| **Savepoint** | A rollback point inside a transaction. A nested `atomic()` block creates one. |
| **`TransactionManagementError`** | Raised when transactions are used wrongly, e.g. `select_for_update()` outside `atomic()`. |
| **Row lock / `select_for_update()`** | `SELECT ... FOR UPDATE`: locks the rows it reads until the transaction ends, so other transactions that lock or update them wait. `skip_locked=True` skips locked rows; `nowait=True` raises instead of waiting. |
| **Race condition / lost update** | A bug whose result depends on timing. A lost update: two requests read the same value, both change it in Python, and the second write erases the first. |
| **`GROUP BY`** | SQL that folds rows with the same value into one row, so `COUNT`/`SUM` work per group. `annotate()` writes it for you. |
| **`COALESCE`** | SQL "the first value that isn't NULL": `COALESCE(SUM(votes), 0)`. Django: `Coalesce(...)` or the `default=` argument of `Sum`. |
| **`Subquery` / `OuterRef`** | A query nested inside another; `OuterRef("pk")` refers to the outer row. An alternative to joins when they would multiply rows. |
| **`lock_timeout`** | A Postgres setting: how long a statement may wait for a lock before it fails. Set 04's G8 test uses it so a waiting solution fails in 2 s instead of hanging. |
| **Signals (`pre_save` / `post_save`)** | Functions Django calls around `save()` and `delete()`, like Eloquent model events. Bulk `.update()` doesn't send them. Set 08. |
| **Worker process** | One of the server processes (e.g. gunicorn workers) that handle requests, one at a time each. A request stuck waiting for a lock blocks its worker. |
| **`RETURNING`** | Postgres SQL that sends back column values from an `INSERT`/`UPDATE`, so no extra `SELECT` is needed. |
| **Form / ModelForm** | A class that turns what a browser sent into checked Python values, and lists the errors. A `ModelForm` builds its fields from a model and can `save()` it. Laravel's `FormRequest`. |
| **Bound / unbound form** | A form given data (`IssueForm(request.POST)`) / an empty one for a GET (`IssueForm()`). |
| **`is_valid()` / `errors`** | Runs all of a form's validation and returns `True`/`False` / the error messages per field after that. |
| **`cleaned_data` / `data`** | The validated values as Python objects (`int`, `date`, a `Project`), only after `is_valid()` / exactly what the browser sent: strings, unchecked. |
| **`clean_<field>()` / `clean()`** | Your own check for one field (it must return the value) / for several fields together, after every field's own checks. |
| **`ValidationError` (forms) / `add_error()`** | Raise it in a `clean` method to reject a value / attach an error to a specific field from `clean()`. |
| **Non-field error** | A form error not attached to any field (`add_error(None, ...)`), shown at the top of the form. |
| **`save(commit=False)` / `save_m2m()`** | Build the object without saving it / save its many-to-many links afterwards, once the object has an id. |
| **`instance` / `changed_data`** | The object a ModelForm edits (`IssueForm(..., instance=issue)`) / the names of the fields whose posted value differs from what the form started with. |
| **Mass assignment** | Saving every field a request sends, including ones the page never offered (`votes=1000`). Laravel's `$fillable` / `$guarded` exist for the same reason. |
| **Post/Redirect/Get (PRG)** | Answer a successful POST with a redirect, so the browser's last request is a GET and a refresh doesn't submit the form twice. |
| **Messages framework** | `messages.success(request, "...")` stores a one-time message that the next page shows: Laravel's flash `->with('status', ...)`. |
| **Authentication / authorization** | *Who are you?* (logging in) / *may you do this?* (permissions). Sometimes written AuthN / AuthZ. |
| **Session** | Data the server keeps per visitor, found again through a cookie. `login()` stores the user's id there. |
| **`login()` / `request.user` / `AnonymousUser`** | Log a user in for this session / the logged-in user / the stand-in object for "nobody is logged in" (`is_authenticated` is `False`). |
| **`LoginView` / `LogoutView` / `django.contrib.auth.urls`** | Django's built-in login and logout views / the URLconf that routes them (plus password change and reset). `LogoutView` accepts POST only. |
| **`LOGIN_URL` / `LOGIN_REDIRECT_URL` / `LOGOUT_REDIRECT_URL`** | Settings: where `@login_required` sends anonymous visitors / where you land after logging in / after logging out. |
| **`next` / open redirect** | The `?next=/page/` parameter that says where to go after logging in / the bug of following a `next` that points to another site, which lets phishing links look like yours. |
| **`@login_required`** | A view decorator that sends anonymous visitors to `LOGIN_URL`. Laravel's `auth` middleware. |
| **`UserCreationForm`** | Django's sign-up form: two password fields, password validators, and it stores a hash. Its `Meta.model` is `auth.User`. |
| **Swapped model** | A built-in model replaced through a setting, like `auth.User` replaced by `accounts.User` via `AUTH_USER_MODEL`. Its manager (`.objects`) stops working. |
| **Password hashing / `set_password()`** | Storing a one-way scrambled form of a password, never the password itself / the method that does it. Laravel's `Hash::make()`. |
| **Permission (`issues.change_issue`)** | A named right, `<app_label>.<action>_<model>`. Django creates add/change/delete/view for every model on `migrate`. Grant it to users or groups. |
| **`has_perm()`** | `user.has_perm("issues.change_issue")`: does this user have that permission? Always `True` for an active superuser. |
| **`is_staff` / `is_superuser`** | May log in to the admin site / has every permission. |
| **`PermissionDenied`** | The exception that makes Django answer 403. Laravel's `abort(403)`. |
| **IDOR** | Insecure Direct Object Reference: a page that checks you're logged in but not that the object is yours, so changing the id in the URL shows or edits someone else's. |

## Testing

| Term | Meaning |
|---|---|
| **pytest** | The test runner used here (PHPUnit equivalent). |
| **`-q`** | Quiet output. |
| **`-k NAME`** | Run only tests whose name contains NAME. |
| **`-x`** | Stop at the first failure. |
| **`-s`** | Show `print()` output. |
| **`-vv`** | Very verbose: full diffs when a test fails. |
| **`-rA`** | Print a summary line for every test. |
| **`--tb=short`** | Shorter tracebacks (error stack traces). |
| **Fixture** | Reusable test setup that pytest injects by parameter name. |
| **Factory** | A fixture that returns a function for making test rows (`make_issue(title="x")`), like a Laravel model factory. Set 03's `conftest.py` defines them. |
| **`force_login(user)`** | Logs a test client in without a password. Laravel's `actingAs($user)`. |
| **`enforce_csrf_checks` / `browser`** | Django's test client skips CSRF checks unless you build it with `Client(enforce_csrf_checks=True)`. Set 05's `browser` fixture is that client. |
| **`settings` fixture** | A pytest-django fixture that changes a setting for one test, then puts it back. Set 05 uses it to switch to a fast password hasher. |
| **`CaptureQueriesContext`** | Records every SQL query run inside a `with` block, so a test can count them or read their SQL. |

## Web, networking and tools

| Term | Meaning |
|---|---|
| **API** | Application Programming Interface. Here it usually means a JSON-over-HTTP backend. |
| **REST** | A style of API built from resources (`/issues/1`) and HTTP verbs (GET, POST, PUT, PATCH, DELETE). |
| **HTTP / HTTPS** | The web's request/response protocol. HTTPS is HTTP encrypted with TLS. |
| **TLS** | Transport Layer Security: the encryption behind HTTPS. |
| **TCP** | The connection protocol that HTTP runs over. |
| **XSS** | Cross-Site Scripting: an attacker's `<script>` ends up in your page and runs in other users' browsers. |
| **Status codes 301 / 302 / 400 / 403 / 404 / 405 / 503** | Moved permanently / found (a temporary redirect: after a POST or a login) / bad request (e.g. Host not in `ALLOWED_HOSTS`) / forbidden (you may not do this, or a CSRF failure) / not found / method not allowed / service unavailable. |
| **Dev tools / curl** | The browser's built-in developer tools (F12), which can edit a page's form before you submit it / a command-line program that sends any HTTP request you write. Either can send fields your page never showed. |
| **Health check** | A URL (`/health/`) that load balancers and monitors call to ask "is this app alive and can it reach its database?" |
| **DNS** | Domain Name System: turns `example.com` into an IP address. |
| **IP** | Internet Protocol address: a server's numeric address. |
| **SQL** | The database query language. |
| **DB** | Database. |
| **WSL2** | Windows Subsystem for Linux, the Linux you're running on Windows. |
| **PR** | Pull Request: a code change submitted for review. |
| **CI** | Continuous Integration: tests that run automatically on every push or PR. |
| **README** | The "read me first" file in each folder. |
| **YAML** | The indentation-based config format `compose.yaml` is written in. |

## Docker

| Term | Meaning |
|---|---|
| **Image / tag** | A packaged program (`postgres`) / its version label (`postgres:17`). `latest` is just the default tag, not a promise of anything. |
| **Container** | A running instance of an image. |
| **Docker Compose** (`compose.yaml`) | A file that describes the containers a project needs; `docker compose up -d` starts them in the background. Laravel Sail is built on it. |
| **Service** | One entry under `services:` in a compose file (here `db`). It's also the container's hostname on the compose network. |
| **Volume (named)** | Storage managed by Docker that survives `docker compose down`. `down -v` deletes it. |
| **Port publishing** (`"5432:5432"`) | `host:container`: makes the container's port reachable on your machine's `localhost`. |
| **Healthcheck / `pg_isready`** | A command Docker runs to see whether a container is ready / Postgres's "are you accepting connections?" tool. |
| **WSL integration** | The Docker Desktop setting that makes `docker` work inside a WSL distro. |

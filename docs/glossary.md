# Glossary

Abbreviations and labels used in this repo. New sets add their terms here, so check this
file when something is unclear. Grouped by topic, alphabetical within each group.

## Exercise labels and grading

| Term | Meaning |
|---|---|
| **A1, A2, …** | Item numbers in **Part A** of a set (new skills you implement). In set 01: A1 comprehensions, A2 decorators, A3 classes, A4 `save()`/`super()`, A5 context managers. |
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
| **CSRF** | Cross-Site Request Forgery: an attack that forms block with a hidden token (the same as Laravel's `@csrf`). |
| **`DEBUG`, `ALLOWED_HOSTS`, `APPEND_SLASH`, `INSTALLED_APPS`** | Django settings. Uppercase names in `settings.py` are configuration constants. |
| **WSGI / ASGI** | The interfaces between a Python web app and the server (synchronous / async). Gunicorn is a WSGI server, playing PHP-FPM's role. |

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

## Web, networking and tools

| Term | Meaning |
|---|---|
| **API** | Application Programming Interface. Here it usually means a JSON-over-HTTP backend. |
| **REST** | A style of API built from resources (`/issues/1`) and HTTP verbs (GET, POST, PUT, PATCH, DELETE). |
| **HTTP / HTTPS** | The web's request/response protocol. HTTPS is HTTP encrypted with TLS. |
| **TLS** | Transport Layer Security: the encryption behind HTTPS. |
| **TCP** | The connection protocol that HTTP runs over. |
| **DNS** | Domain Name System: turns `example.com` into an IP address. |
| **IP** | Internet Protocol address: a server's numeric address. |
| **SQL** | The database query language. |
| **DB** | Database. |
| **WSL2** | Windows Subsystem for Linux, the Linux you're running on Windows. |
| **PR** | Pull Request: a code change submitted for review. |
| **CI** | Continuous Integration: tests that run automatically on every push or PR. |
| **README** | The "read me first" file in each folder. |

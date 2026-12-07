# Exercise 01: Python gaps and gotchas (about 1 day)

Django code relies heavily on decorators, `@property`, `@classmethod`, `super().save()` and
context managers (`transaction.atomic`). Your assessment showed gaps in these areas, so this set
fixes them before we touch Django. Part B covers bugs that experienced developers know to look for.

Items are labelled **A1–A5** (Part A) and **G1–G8** (Part B gotchas). Unfamiliar abbreviations
are explained in [`docs/glossary.md`](../../docs/glossary.md).

## Run

```bash
cd ~/playground/python/learn-django
.venv/bin/python -m pytest exercises/01_python_gaps -q          # everything
.venv/bin/python -m pytest exercises/01_python_gaps -q -k g3    # one test by name
```

You're done when every test is green **and** each Part B fix has its one-line "why" comment.
No test checks the comments, so it's up to you. Don't edit the test files or `FakeModel`.

## Corrections from your assessment

| Q | Correction |
|---|---|
| 1 | Prints `[1]`, then `[1, 2]`. A default value is evaluated **once**, when the `def` runs, so the same list is reused on every call. (Part B, G1.) |
| 2 | Missing the filter: `[n * n for n in nums if n % 2 == 0]`. You also need the brackets. |
| 4 | `__init__` is the *initializer*. The object already exists when it runs (`__new__` creates it). |
| 5 | A `with` block guarantees the cleanup (`__exit__`) runs **even if an exception is raised**. That is about leaking resources like file handles and DB connections, not memory. (Separately: `try/finally` cleanup runs even if the `try` block hits a `return`.) |
| 7 | The browser asks **DNS** for the IP address (the registrar isn't involved at request time), opens a TCP connection plus a TLS handshake for HTTPS, sends the HTTP request, then reads the response. |
| 9 | The command is `pip uninstall`, not `pip remove`. |
| 11 | Django uses **MTV**: Model, Template, View. A Django *view* is what Laravel calls a **controller**, and the *template* is the presentation layer. A *URLconf* (`urls.py`) is Django's routes file. You run `makemigrations` to **generate** migration files from your models, then `migrate` to apply them. |

## Laravel → Django cheat sheet

| Laravel | Django |
|---|---|
| `routes/web.php` | `urls.py` (the URLconf) |
| Controller | View (a function or class) |
| Blade | Django Template Language |
| Eloquent model | Model (`models.Model`). The class maps to a table and each instance to a row. |
| Hand-written migrations | `makemigrations` generates migrations from model changes |
| `artisan` | `manage.py` |
| Middleware | Middleware (same idea) |
| FormRequest validation | Forms / ModelForms (DRF serializers for APIs) |
| Policies / Gates | Permissions, `@permission_required` |
| `DB::transaction()` | `transaction.atomic()` |
| Service providers / packages | "Apps" listed in `INSTALLED_APPS` |
| PHPUnit + `RefreshDatabase` | `TestCase` / pytest-django (each test runs in a rolled-back transaction) |

## Hints for the new topics

Each example below shows the *shape* of a feature, not the answer.

**`functools.wraps`**: without it, the wrapper replaces the original function's name and docstring.
```python
def log_calls(fn):
    @functools.wraps(fn)          # copies __name__, __doc__, ... from fn
    def wrapper(*args, **kwargs):
        print("calling", fn.__name__)
        return fn(*args, **kwargs)
    return wrapper
```

**A decorator that takes arguments** needs three levels of functions: `factory(arg)` returns a
decorator, the decorator takes `fn`, and it returns a wrapper.
```python
def repeat(times):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            return [fn(*args, **kwargs) for _ in range(times)]
        return wrapper
    return decorator

@repeat(3)          # same as: say = repeat(3)(say)
def say(): ...
```

**`@property` and a setter** make attribute access run your code.
```python
class Circle:
    def __init__(self, radius):
        self.radius = radius          # goes through the setter below

    @property
    def radius(self):
        return self._radius

    @radius.setter
    def radius(self, value):
        if value <= 0:
            raise ValueError("radius must be positive")
        self._radius = value

    @property
    def area(self):                   # no setter, so it's read-only
        return 3.14159 * self._radius ** 2
```

**`@classmethod`** receives the class as `cls` instead of an instance. Use it for alternative
constructors. Calling `cls(...)` instead of hard-coding the class name means subclasses get
instances of themselves.
```python
class Point:
    def __init__(self, x, y): ...
    @classmethod
    def origin(cls):
        return cls(0, 0)
```

**The context manager protocol**: `with X as v:` calls `X.__enter__()`, and its return value
becomes `v`. On exit, Python calls `X.__exit__(exc_type, exc_value, tb)`. All three are `None`
when no exception happened. If `__exit__` returns a truthy value, the exception is **swallowed**.
Return `False` (or `None`) to let it propagate.

**Money**: avoid floats for money (`0.1 + 0.2 != 0.3`). Work in integer cents. `divmod(1250, 100)`
returns `(12, 50)`, and `f"{5:02d}"` gives `"05"`. (Django uses `DecimalField` for money.)

**Copying**: `d.copy()` is *shallow*, so nested lists and dicts are still shared.
`copy.deepcopy(d)` copies everything. To replace the *contents* of a dict in place, use
`d.clear()` followed by `d.update(other)`. Writing `d = other` only rebinds your local name.

## Why Part B matters in Django

- **G1/G8**: `models.DateTimeField(default=timezone.now)` is correct. Writing `default=timezone.now()`
  is a classic bug: the time gets frozen when the module loads, the same way as in G8. The same
  rule explains why you write `JSONField(default=list)` and never `default=[]`.
- **G2**: a closure captures the *variable*, not its value at the moment the lambda was created.
  All three lambdas look up `i` when they're *called*, after the loop has finished, so `i == 2`.
  Freeze the current value, for example with a default argument (`lambda x, i=i: ...`) or a small
  factory function that takes `i` as a parameter. The same bug appears when you build callbacks or
  `Q` objects in a loop.
- **G4**: Django model fields *are* class attributes (`title = models.CharField(...)`). That works
  only because Django's metaclass turns them into per-instance values. A plain mutable class
  attribute on your own class is still shared by every instance.
- **G5**: `value or default` treats `0`, `""`, `[]` and `False` as missing. When you mean "not
  provided", check `is None`. You'll meet this with query params and nullable fields.
- **G6**: the same aliasing bug happens with `request.data`, cached dicts and settings.
- **G7**: catching `Exception` hides real bugs. Catch the exact exception you expect, such as
  `Model.DoesNotExist` or `ValueError`.

## Note about A4

In real Django models you **don't** override `__init__`. You override `save()` (or use
`clean()`), and you must pass `*args, **kwargs` through to `super().save()`. If you don't,
callers lose options like `update_fields`.

"""Exercise 01, Part A: Python features Django leans on.

Replace every `raise NotImplementedError` with your implementation.
Run:  .venv/bin/python -m pytest exercises/01_python_gaps/test_gaps.py -q
"""
import copy  # noqa: F401  (you will need this in A5)
import functools  # noqa: F401  (you will need this in A2)


# --- A1. Comprehensions ----------------------------------------------------

def even_squares(nums):
    """Return the squares of the even numbers in nums, in order.

    even_squares([1, 2, 3, 4]) -> [4, 16]
    Use a single list comprehension.
    """
    raise NotImplementedError


def index_by_id(records):
    """Turn a list of dicts into a dict keyed by each record's "id".

    index_by_id([{"id": 7, "name": "a"}]) -> {7: {"id": 7, "name": "a"}}
    Use a single dict comprehension.
    """
    raise NotImplementedError


# --- A2. Decorators --------------------------------------------------------

def shout(fn):
    """Decorator: upper-case the decorated function's return value.

    The wrapped function must keep its original __name__ and __doc__.
    """
    raise NotImplementedError


def require_role(role):
    """Decorator FACTORY (a decorator that takes an argument), like Django's
    @permission_required("blog.publish_post").

    The decorated function always receives `user` as its first positional
    argument. `user` is a dict with a "roles" key holding a set of strings.
    - If `role` is in user["roles"]: call the function with all of its
      arguments and return its result.
    - Otherwise: raise PermissionError (the function must NOT be called).
    Preserve __name__ and __doc__ here too.

        @require_role("editor")
        def publish(user, post_id, notify=False): ...
    """
    raise NotImplementedError


# --- A3. Classes: @property, @classmethod, __str__ -------------------------

class Product:
    """
    - __init__(self, name, price_cents): store both.
    - `price_cents` must never be negative: make it a @property with a
      setter that raises ValueError for negative values. The check must also
      run during __init__ (hint: assign through the property in __init__).
      The real value is stored in another attribute, e.g. self._price_cents.
    - `display_price`: read-only @property returning a string like "$12.50"
      (always 2 decimals, no thousands separator: 100000 -> "$1000.00").
      Assigning to it must fail (a property with no setter does this for you).
    - `from_dict(cls, data)`: @classmethod alternative constructor taking
      {"name": ..., "price_cents": ...}. Must return an instance of `cls`, so
      calling it on a subclass returns a subclass instance.
    - `__str__` returns the name (Django's admin shows this for each row).
    """

    def __init__(self, name, price_cents):
        raise NotImplementedError

    # TODO: price_cents property + setter

    # TODO: display_price property

    # TODO: from_dict classmethod

    def __str__(self):
        raise NotImplementedError


# --- A4. Overriding save() and calling super() -----------------------------

class FakeModel:
    """Stand-in for django.db.models.Model. DO NOT EDIT."""

    def save(self, *args, **kwargs):
        self.saved_with = kwargs
        self.save_count = getattr(self, "save_count", 0) + 1


class Article(FakeModel):
    """
    - __init__(self, title, slug=""): store both.
    - Override save(*args, **kwargs): if the slug is empty, build it from the
      title (lower-case, spaces -> "-"; "Hello Big World" -> "hello-big-world"),
      then call the parent's save(), passing ALL args/kwargs through.
      Never overwrite a slug that is already set.
    """

    def __init__(self, title, slug=""):
        raise NotImplementedError

    def save(self, *args, **kwargs):
        raise NotImplementedError


# --- A5. Context managers --------------------------------------------------

class Atomic:
    """A mini django.db.transaction.atomic for a dict "database".

        db = {"alice": {"balance": 100}}
        with Atomic(db):
            db["alice"]["balance"] -= 30
            raise RuntimeError("boom")
        # -> RuntimeError propagates AND db is back to {"alice": {"balance": 100}}

    - On enter: take a snapshot of the dict, nested values included.
    - On normal exit: keep the changes.
    - On exception: restore the snapshot INTO THE SAME dict object (other code
      holds references to it, so rebinding a variable is not enough), then let
      the exception propagate (do not swallow it).
    - `with Atomic(db) as d:` binds d to db itself.
    """

    def __init__(self, store):
        raise NotImplementedError

    def __enter__(self):
        raise NotImplementedError

    def __exit__(self, exc_type, exc_value, traceback):
        raise NotImplementedError

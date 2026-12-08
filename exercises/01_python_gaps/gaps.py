"""Exercise 01, Part A: Python features Django leans on.

Replace every `raise NotImplementedError` with your implementation.
Run:  .venv/bin/python -m pytest exercises/01_python_gaps/test_gaps.py -q
"""
import copy
import functools


# --- A1. Comprehensions ----------------------------------------------------

def even_squares(nums):
    """Return the squares of the even numbers in nums, in order.

    even_squares([1, 2, 3, 4]) -> [4, 16]
    Use a single list comprehension.
    """
    return [num * num for num in nums if num % 2 == 0]


def index_by_id(records):
    """Turn a list of dicts into a dict keyed by each record's "id".

    index_by_id([{"id": 7, "name": "a"}]) -> {7: {"id": 7, "name": "a"}}
    Use a single dict comprehension.
    """
    return {value['id']: value for value in records}


# --- A2. Decorators --------------------------------------------------------

def shout(fn):
    """Decorator: upper-case the decorated function's return value.

    The wrapped function must keep its original __name__ and __doc__.
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        return fn(*args, **kwargs).upper()

    return wrapper
        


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
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            user = args[0]
            if role not in user["roles"]:
                raise PermissionError()
            return fn(*args, **kwargs)
        return wrapper
    return decorator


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
        self.name = name
        self.price_cents = price_cents
    
    @property
    def price_cents(self):
        return self._price_cents
    
    @price_cents.setter
    def price_cents(self, value):
        if (value < 0):
            raise ValueError()
        
        self._price_cents = value
        
    @property
    def display_price(self):
        price_to_display = divmod(self.price_cents, 100)
        return f"${price_to_display[0]}.{price_to_display[1]:02d}"

    @classmethod
    def from_dict(cls, data):
        return cls(**data)

    def __str__(self):
        return self.name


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
        self.title = title
        self.slug = slug

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self.title.lower().replace(" ", "-")
        super().save(*args, **kwargs)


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
        self.store = store

    def __enter__(self):
        self._snap = copy.deepcopy(self.store)
        return self.store

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_value is not None:
            self.store.clear()
            self.store.update(self._snap)
            self._snap = None

            return False

        self._snap = None
        return False
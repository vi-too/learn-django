"""Exercise 01, Part B: gotchas.

Every function or class below has a bug that has bitten experienced Python
developers in production. Fix each one. Keep the function/class names and
parameter names. Above each fix, add a one-line comment explaining the cause.

Run:  .venv/bin/python -m pytest exercises/01_python_gaps/test_gotchas.py -q
"""
from datetime import datetime


# G1 ------------------------------------------------------------------------
def add_tag(tag, tags=[]):
    """Append `tag` to `tags` and return the list.

    If `tags` is passed in, append to that list (mutating it is fine) and
    return it. If not, start from a fresh empty list on every call.
    """
    tags.append(tag)
    return tags


# G2 ------------------------------------------------------------------------
def make_multipliers():
    """Return 3 functions; the i-th multiplies its argument by i (i = 0, 1, 2).

    Hint: see "G2" in the README.
    """
    return [lambda x: x * i for i in range(3)]


# G3 ------------------------------------------------------------------------
def remove_negatives(nums):
    """Return a NEW list without the negative numbers. Must not modify `nums`."""
    for n in nums:
        if n < 0:
            nums.remove(n)
    return nums


# G4 ------------------------------------------------------------------------
class Cart:
    """Each cart has its own list of items."""

    items = []

    def add(self, item):
        self.items.append(item)


# G5 ------------------------------------------------------------------------
def apply_discount(price, discount_pct=None):
    """Return the price after discount.

    If discount_pct is not given (None), use 10. A discount of 0 means no
    discount.
    """
    discount_pct = discount_pct or 10
    return price * (100 - discount_pct) / 100


# G6 ------------------------------------------------------------------------
def with_extra_tag(post, tag):
    """Return a NEW post dict with `tag` appended to its "tags" list.

    The original post, including its "tags" list, must be left unchanged.
    """
    new_post = post.copy()
    new_post["tags"].append(tag)
    return new_post


# G7 ------------------------------------------------------------------------
def parse_quantity(raw):
    """Convert user input to an int.

    Return None if `raw` is a string that isn't a valid integer (e.g. "abc").
    Passing None is a programming error: it must raise TypeError, not be
    hidden.
    """
    try:
        return int(raw)
    except Exception:
        return None


# G8 ------------------------------------------------------------------------
def make_log_entry(message, created_at=datetime.now()):
    """Return {"message": ..., "created_at": ...}.

    If created_at is not passed, it must be the time of THIS call.
    """
    return {"message": message, "created_at": created_at}

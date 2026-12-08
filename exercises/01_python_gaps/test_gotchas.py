import time
from datetime import datetime

import pytest

from gotchas import (
    Cart,
    add_tag,
    apply_discount,
    make_log_entry,
    make_multipliers,
    parse_quantity,
    remove_negatives,
    with_extra_tag,
)


def test_g1_add_tag_fresh_list_each_call():
    assert add_tag("a") == ["a"]
    assert add_tag("b") == ["b"]
    existing = ["x"]
    result = add_tag("y", existing)
    assert result is existing
    assert existing == ["x", "y"]
    empty = []
    assert add_tag("z", empty) is empty  # an empty list passed in is still "passed in"
    assert empty == ["z"]


def test_g2_multipliers():
    assert [f(10) for f in make_multipliers()] == [0, 10, 20]


def test_g3_remove_negatives():
    nums = [-1, -2, 3, -4, 5]
    result = remove_negatives(nums)
    assert result == [3, 5]
    assert nums == [-1, -2, 3, -4, 5]
    assert result is not nums


def test_g4_carts_do_not_share_items():
    c1 = Cart()
    c1.add("apple")
    c2 = Cart()
    assert c2.items == []
    c2.add("pear")
    assert c1.items == ["apple"]
    assert c2.items == ["pear"]


def test_g5_discount_zero_is_respected():
    assert apply_discount(200) == 180
    assert apply_discount(200, 0) == 200
    assert apply_discount(200, 50) == 100


def test_g6_with_extra_tag_leaves_original_alone():
    post = {"title": "Hi", "tags": ["django"]}
    new = with_extra_tag(post, "python")
    assert new == {"title": "Hi", "tags": ["django", "python"]}
    assert post == {"title": "Hi", "tags": ["django"]}


def test_g7_parse_quantity_only_hides_bad_strings():
    assert parse_quantity("42") == 42
    assert parse_quantity("abc") is None
    with pytest.raises(TypeError):
        parse_quantity(None)


def test_g8_log_entry_time_is_call_time():
    time.sleep(0.01)
    before = datetime.now()
    entry = make_log_entry("hello")
    after = datetime.now()
    assert entry["message"] == "hello"
    assert before <= entry["created_at"] <= after
    fixed = datetime(2020, 1, 1)
    assert make_log_entry("x", created_at=fixed)["created_at"] == fixed

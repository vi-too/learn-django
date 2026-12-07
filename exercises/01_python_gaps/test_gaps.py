import pytest

from gaps import Article, Atomic, Product, even_squares, index_by_id, require_role, shout


# A1 ------------------------------------------------------------------------

def test_even_squares():
    assert even_squares([1, 2, 3, 4, 5, 6]) == [4, 16, 36]
    assert even_squares([]) == []
    assert even_squares([1, 3]) == []
    assert even_squares([-2, 0]) == [4, 0]


def test_index_by_id():
    a, b = {"id": 1, "name": "a"}, {"id": 2, "name": "b"}
    assert index_by_id([a, b]) == {1: a, 2: b}
    assert index_by_id([]) == {}


# A2 ------------------------------------------------------------------------

def test_shout_uppercases_and_keeps_metadata():
    @shout
    def greet(name, punctuation="!"):
        """Say hello."""
        return f"hello {name}{punctuation}"

    assert greet("ann") == "HELLO ANN!"
    assert greet("bo", punctuation="?") == "HELLO BO?"
    assert greet.__name__ == "greet"
    assert greet.__doc__ == "Say hello."


def test_require_role_allows_and_passes_all_arguments():
    @require_role("editor")
    def publish(user, post_id, notify=False):
        """Publish a post."""
        return (post_id, notify)

    editor = {"roles": {"editor", "viewer"}}
    assert publish(editor, 5) == (5, False)
    assert publish(editor, 6, notify=True) == (6, True)
    assert publish.__name__ == "publish"
    assert publish.__doc__ == "Publish a post."


def test_require_role_blocks_without_calling():
    calls = []

    @require_role("admin")
    def delete(user):
        calls.append(user)

    with pytest.raises(PermissionError):
        delete({"roles": {"editor"}})
    assert calls == []


# A3 ------------------------------------------------------------------------

def test_product_basics():
    p = Product("Mug", 1250)
    assert p.name == "Mug"
    assert p.price_cents == 1250
    assert p.display_price == "$12.50"
    assert str(p) == "Mug"
    assert Product("Pin", 5).display_price == "$0.05"
    assert Product("TV", 100000).display_price == "$1000.00"
    assert Product("Free", 0).price_cents == 0


def test_product_rejects_negative_price():
    with pytest.raises(ValueError):
        Product("Bad", -1)
    p = Product("Mug", 1250)
    with pytest.raises(ValueError):
        p.price_cents = -5
    assert p.price_cents == 1250
    p.price_cents = 999
    assert p.display_price == "$9.99"


def test_display_price_is_read_only():
    p = Product("Mug", 1250)
    with pytest.raises(AttributeError):
        p.display_price = "$0.00"


def test_from_dict_respects_subclass():
    class SaleProduct(Product):
        pass

    p = Product.from_dict({"name": "Cap", "price_cents": 700})
    assert type(p) is Product and p.name == "Cap" and p.price_cents == 700
    s = SaleProduct.from_dict({"name": "Hat", "price_cents": 300})
    assert type(s) is SaleProduct


# A4 ------------------------------------------------------------------------

def test_article_save_builds_slug_and_calls_parent():
    a = Article("Hello Big World")
    a.save(update_fields=["slug"])
    assert a.slug == "hello-big-world"
    assert a.saved_with == {"update_fields": ["slug"]}
    assert a.save_count == 1


def test_article_save_keeps_existing_slug():
    a = Article("Hello", slug="custom")
    a.save()
    assert a.slug == "custom"
    assert a.save_count == 1


# A5 ------------------------------------------------------------------------

def test_atomic_commits_on_success():
    db = {"alice": {"balance": 100}}
    with Atomic(db) as d:
        assert d is db
        db["alice"]["balance"] -= 30
        db["bob"] = {"balance": 30}
    assert db == {"alice": {"balance": 70}, "bob": {"balance": 30}}


def test_atomic_rolls_back_nested_changes_in_place():
    db = {"alice": {"balance": 100, "tags": ["vip"]}}
    original = db
    with pytest.raises(RuntimeError, match="boom"):
        with Atomic(db):
            db["alice"]["balance"] -= 30
            db["alice"]["tags"].append("debtor")
            db["bob"] = {"balance": 30}
            raise RuntimeError("boom")
    assert db is original
    assert db == {"alice": {"balance": 100, "tags": ["vip"]}}

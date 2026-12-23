"""Test setup for set 05. DO NOT EDIT.

Points pytest-django at the `tracker/` project in the repo root (as in sets 02-04), adds the
same factories as set 04, and adds `browser` and `submit`, which post forms the way a real
browser does: with the page's CSRF token and hidden fields.
"""
import os
import sys
from html.parser import HTMLParser
from itertools import count
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
TRACKER = REPO_ROOT / "tracker"


def pytest_configure(config):
    if not (TRACKER / "manage.py").exists():
        return
    if str(TRACKER) not in sys.path:
        sys.path.insert(0, str(TRACKER))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    import django

    django.setup()


@pytest.fixture(autouse=True, scope="session")
def _block_database_by_default(django_db_blocker):
    # Same as set 02: block the database for tests without the django_db mark.
    if django_db_blocker is None:
        yield
        return
    with django_db_blocker.block():
        yield


@pytest.fixture(autouse=True)
def _fast_password_hashing(settings):
    # A real hasher takes about 0.3 s per password, on purpose (it slows down attackers).
    # Tests don't need that: MD5 is fast and still stores a hash, never the password.
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def make_user(django_user_model):
    """make_user("ana") -> a saved user named ana. Pass password="..." to be able to log in."""

    def make(username, **fields):
        return django_user_model.objects.create_user(username=username, **fields)

    return make


@pytest.fixture
def grant(django_user_model):
    """grant(user, "issues.change_issue") -> the same user, re-read, with that permission."""
    from django.contrib.auth.models import Permission

    def give(user, perm):
        app_label, codename = perm.split(".")
        user.user_permissions.add(
            Permission.objects.get(content_type__app_label=app_label, codename=codename)
        )
        # Re-read: a user object caches its permissions the first time you ask.
        return django_user_model.objects.get(pk=user.pk)

    return give


@pytest.fixture
def make_project():
    """make_project("Tracker") -> a saved Project with slug "tracker"."""
    from issues.models import Project

    def make(name, **fields):
        fields.setdefault("slug", name.lower().replace(" ", "-"))
        return Project.objects.create(name=name, **fields)

    return make


@pytest.fixture
def project(make_project):
    return make_project("Tracker")


@pytest.fixture
def make_label():
    from issues.models import Label

    def make(name):
        return Label.objects.create(name=name)

    return make


@pytest.fixture
def make_issue(project, make_user):
    """make_issue(title="...", **fields) -> a saved Issue.

    Defaults: the `project` fixture and a user named "reporter". Pass project=,
    reporter=, assignee=, status=, priority=, due_date= ... to override.
    """
    from issues.models import Issue

    numbers = count(1)
    default_reporter = []

    def make(title=None, **fields):
        if "reporter" not in fields:
            if not default_reporter:
                default_reporter.append(make_user("reporter"))
            fields["reporter"] = default_reporter[0]
        fields.setdefault("project", project)
        return Issue.objects.create(title=title or f"Issue {next(numbers)}", **fields)

    return make


@pytest.fixture
def browser():
    """A test client that checks CSRF tokens, as Django does for a real browser (see G6).

    The plain `client` fixture skips that check.
    """
    from django.test import Client

    return Client(enforce_csrf_checks=True)


class _Forms(HTMLParser):
    """Collects each <form method="post">: its action and its hidden inputs."""

    def __init__(self):
        super().__init__()
        self.forms, self._current = [], None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form" and (attrs.get("method") or "").lower() == "post":
            self._current = {"action": attrs.get("action") or "", "hidden": {}}
            self.forms.append(self._current)
        elif tag == "input" and self._current is not None:
            if (attrs.get("type") or "").lower() == "hidden" and attrs.get("name"):
                self._current["hidden"][attrs["name"]] = attrs.get("value") or ""

    def handle_endtag(self, tag):
        if tag == "form":
            self._current = None


@pytest.fixture
def submit():
    """submit(client, url, data, action=None) -> the response to posting a form on `url`.

    Like a browser: GETs `url`, finds the POST form that posts to `action` (by default, the
    form that posts back to `url` itself, not the logout form in the layout), and posts
    `data` plus the form's hidden inputs (the CSRF token, `next`) to the form's action. An
    empty or missing action means "post back to this same URL".
    """

    def post_form(client, url, data, action=None):
        page = client.get(url)
        assert page.status_code == 200, f"GET {url} gave {page.status_code}"
        parser = _Forms()
        parser.feed(page.content.decode())
        target = action or urlsplit(url).path
        forms = [f for f in parser.forms if urlsplit(urljoin(url, f["action"])).path == target]
        assert forms, f'{url} has no <form method="post"> that posts to {target}'
        form = forms[0]
        assert "csrfmiddlewaretoken" in form["hidden"], (
            f"the form on {url} has no {{% csrf_token %}}: a real browser would get a 403 (G6)"
        )
        return client.post(urljoin(url, form["action"]), {**form["hidden"], **data})

    return post_form

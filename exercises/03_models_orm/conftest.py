"""Test setup for set 03. DO NOT EDIT.

Points pytest-django at the `tracker/` project in the repo root (as in set 02) and adds
small factories, so each test reads as "make these rows, then check this".
"""
import os
import sys
from itertools import count
from pathlib import Path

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


@pytest.fixture
def make_user(django_user_model):
    """make_user("ana") -> a saved user named ana."""

    def make(username, **fields):
        return django_user_model.objects.create_user(username=username, password="pw", **fields)

    return make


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
    reporter=, assignee=, status=, priority=, due_date= ... to override. It never
    passes description, so the model's own default is used.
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
def set_created_at():
    """set_created_at(issue, datetime): backdate a row without calling save().

    .update() writes straight to the database, so it works with auto_now_add too.
    """
    from issues.models import Issue

    def set_it(issue, when):
        Issue.objects.filter(pk=issue.pk).update(created_at=when)
        issue.refresh_from_db()
        return issue

    return set_it

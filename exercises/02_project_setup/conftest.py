"""Test setup for set 02. DO NOT EDIT.

Points pytest-django at the `tracker/` project in the repo root. Django is only
set up when the tests in this folder run, so set 01 keeps working without it.
"""
import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
TRACKER = REPO_ROOT / "tracker"


def pytest_configure(config):
    if not (TRACKER / "manage.py").exists():
        # The tests will fail with a clear message instead (see test_a1_project_exists).
        return
    sys.path.insert(0, str(TRACKER))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    import django

    # Raises right here if settings.py is broken (e.g. SECRET_KEY missing from .env).
    django.setup()


@pytest.fixture(autouse=True, scope="session")
def _block_database_by_default(django_db_blocker):
    # When pytest starts from a parent folder, Django is set up after pytest-django
    # would normally block the database. Block it here so a test without the
    # django_db mark fails the same way in every kind of run.
    if django_db_blocker is None:
        yield
        return
    with django_db_blocker.block():
        yield

"""Set 02, Part B: gotchas. Each test fails for the "obvious" first attempt."""
import re
from pathlib import Path

import pytest

from test_02_project import TRACKER, load_compose, load_settings, template_names


# G1 ------------------------------------------------------------------------
def test_g1_debug_false_string_means_false():
    result = load_settings(DEBUG="False")
    assert result.returncode == 0, result.stderr
    assert '"DEBUG": false' in result.stdout


# G2 ------------------------------------------------------------------------
def test_g2_no_insecure_secret_key_fallback():
    source = (TRACKER / "config" / "settings.py").read_text()
    assert "django-insecure" not in source, "the startproject key must not ship"

    # Django itself rejects "" but not "   ", so only env_required catches the second one.
    for blank in ("", "   "):
        result = load_settings(SECRET_KEY=blank)
        assert result.returncode != 0, f"settings loaded with SECRET_KEY={blank!r}"
        assert "ImproperlyConfigured" in result.stderr and "SECRET_KEY" in result.stderr


# G3 ------------------------------------------------------------------------
def test_g3_custom_user_is_in_the_initial_migration():
    from django.conf import settings
    from django.db.migrations.loader import MigrationLoader
    from django.db.migrations.operations import CreateModel

    assert settings.AUTH_USER_MODEL == "accounts.User"
    initial = MigrationLoader(None, ignore_no_migrations=True).disk_migrations.get(
        ("accounts", "0001_initial")
    )
    assert initial is not None, "accounts/migrations/0001_initial.py is missing"
    created = [op.name for op in initial.operations if isinstance(op, CreateModel)]
    assert "User" in created


# G4 ------------------------------------------------------------------------
def test_g4_postgres_image_is_pinned():
    image = load_compose()["services"]["db"]["image"]
    assert re.match(r"^postgres:\d+", image), f"pin a major version, not {image!r}"


# G5 ------------------------------------------------------------------------
@pytest.mark.django_db
def test_g5_urls_end_with_a_slash(client):
    response = client.get("/health")
    assert response.status_code == 301
    assert response["Location"] == "/health/"
    assert client.get("/issues").status_code == 301


# G6 ------------------------------------------------------------------------
@pytest.mark.django_db
def test_g6_app_templates_are_namespaced(client, django_user_model):
    django_user_model.objects.create_user(username="ana", password="pw")
    assert "accounts/profile.html" in template_names(client.get("/users/ana/"))
    assert "issues/issue_list.html" in template_names(client.get("/issues/"))


# G7 ------------------------------------------------------------------------
@pytest.mark.django_db
def test_g7_custom_404_page(client, settings):
    settings.DEBUG = False
    response = client.get("/users/nobody/")
    assert response.status_code == 404
    assert "404.html" in template_names(response)
    assert "base.html" in template_names(response)


# G8 ------------------------------------------------------------------------
@pytest.mark.django_db
def test_g8_user_input_is_escaped(client, django_user_model):
    django_user_model.objects.create_user(
        username="mallory", password="pw", first_name="<script>alert(1)</script>",
    )
    body = client.get("/users/mallory/").content.decode()
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert "<script>alert(1)" not in body

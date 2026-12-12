"""Set 02, Part A: build the `tracker` project. See README.md for each item."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

TRACKER = Path(__file__).resolve().parents[2] / "tracker"

# Every variable settings.py reads. load_settings() sets all of them, so values
# from your .env file never leak into these tests.
SETTINGS_ENV = {
    "SECRET_KEY": "test-secret-key",
    "DEBUG": "0",
    "ALLOWED_HOSTS": "",
    "POSTGRES_DB": "tracker_db",
    "POSTGRES_USER": "tracker_user",
    "POSTGRES_PASSWORD": "tracker_pw",
    "POSTGRES_HOST": "db.internal",
    "POSTGRES_PORT": "6543",
}

_DUMP_SETTINGS = """
import json
from django.conf import settings as s
db = s.DATABASES["default"]
print(json.dumps({
    "DEBUG": s.DEBUG,
    "ALLOWED_HOSTS": list(s.ALLOWED_HOSTS),
    "SECRET_KEY": s.SECRET_KEY,
    "DB": {k: str(db.get(k)) for k in ("ENGINE", "NAME", "USER", "PASSWORD", "HOST", "PORT")},
}))
"""


def load_settings(**overrides):
    """Import config.settings in a fresh Python process with exactly these env vars."""
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "SYSTEMROOT", "LANG")}
    env.update(SETTINGS_ENV)
    env.update(overrides)
    env.update(PYTHONPATH=str(TRACKER), DJANGO_SETTINGS_MODULE="config.settings")
    return subprocess.run(
        [sys.executable, "-c", _DUMP_SETTINGS],
        env=env, cwd=TRACKER, capture_output=True, text=True, timeout=60,
    )


def read_requirements(name):
    """Return {normalized package name: version spec} from a requirements file."""
    found = {}
    for line in (TRACKER / name).read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+)(\[[^\]]*\])?\s*(.*)$", line)
        assert m, f"can't parse requirement line: {line!r}"
        found[m.group(1).lower().replace("_", "-")] = m.group(3)
    return found


def compose_file():
    for name in ("compose.yaml", "compose.yml", "docker-compose.yml", "docker-compose.yaml"):
        if (TRACKER / name).exists():
            return TRACKER / name
    pytest.fail("no compose.yaml in tracker/")


def load_compose():
    import yaml

    return yaml.safe_load(compose_file().read_text())


def template_names(response):
    return [t.name for t in response.templates]


# A1 ------------------------------------------------------------------------

def test_a1_project_exists():
    assert (TRACKER / "manage.py").exists(), "run django-admin startproject (see README A1)"
    assert (TRACKER / "config" / "settings.py").exists()


def test_a1_requirements_are_split_and_pinned():
    runtime = read_requirements("requirements.txt")
    for pkg in ("django", "psycopg", "python-dotenv"):
        assert pkg in runtime, f"{pkg} missing from requirements.txt"
    for pkg in ("pytest", "pytest-django"):
        assert pkg not in runtime, f"{pkg} is a dev tool: put it in requirements-dev.txt"

    dev_text = (TRACKER / "requirements-dev.txt").read_text()
    assert re.search(r"^-r\s+requirements\.txt\s*$", dev_text, re.M), \
        "requirements-dev.txt should include the runtime file with -r"
    dev = read_requirements("requirements-dev.txt")
    for pkg in ("pytest", "pytest-django", "pyyaml"):
        assert pkg in dev, f"{pkg} missing from requirements-dev.txt"

    for pkg, spec in {**runtime, **dev}.items():
        assert spec.startswith(("==", "~=")), f"{pkg} is not pinned (got {spec!r})"


# A2 ------------------------------------------------------------------------

def test_a2_compose_db_service():
    db = load_compose()["services"]["db"]
    assert db["image"].startswith("postgres:")

    ports = [str(p) for p in db.get("ports", [])]
    assert any(p.endswith(":5432") for p in ports), "publish 5432 so Django on your machine can connect"

    test = db.get("healthcheck", {}).get("test")
    assert test and "pg_isready" in " ".join(test if isinstance(test, list) else [test])

    env = db.get("environment", {})
    if isinstance(env, list):
        env = dict(item.split("=", 1) for item in env)
    password = env.get("POSTGRES_PASSWORD")
    assert password is None or "${" in str(password), "don't hard-code the password in compose"
    assert "env_file" in db or password is not None, "pass the POSTGRES_* variables from .env"


def test_a2_compose_data_survives_container_removal():
    compose = load_compose()
    named = set((compose.get("volumes") or {}).keys())
    mounts = [str(v) for v in compose["services"]["db"].get("volumes", [])]
    targets = {m.split(":")[1] for m in mounts if m.split(":")[0] in named}
    assert targets & {"/var/lib/postgresql/data", "/var/lib/postgresql"}, \
        "mount a named volume at Postgres's data directory"


def test_a2_env_example_documents_every_variable():
    text = (TRACKER / ".env.example").read_text()
    keys = {line.split("=", 1)[0].strip() for line in text.splitlines() if "=" in line and not line.startswith("#")}
    assert set(SETTINGS_ENV) <= keys, f"missing: {sorted(set(SETTINGS_ENV) - keys)}"


def test_a2_dotenv_is_not_committed():
    assert (TRACKER / ".env").exists(), "copy .env.example to .env and fill it in"
    result = subprocess.run(
        ["git", "check-ignore", "-q", str(TRACKER / ".env")], cwd=TRACKER.parent,
    )
    assert result.returncode == 0, "tracker/.env must be git-ignored"


# A3 ------------------------------------------------------------------------

def test_a3_env_bool(monkeypatch):
    from django.core.exceptions import ImproperlyConfigured

    from config.env import env_bool

    for raw in ("1", "true", "True", "YES", "on", " true "):
        monkeypatch.setenv("FLAG", raw)
        assert env_bool("FLAG") is True, raw
    for raw in ("0", "false", "False", "no", "off", ""):
        monkeypatch.setenv("FLAG", raw)
        assert env_bool("FLAG") is False, raw

    monkeypatch.delenv("FLAG")
    assert env_bool("FLAG") is False
    assert env_bool("FLAG", default=True) is True

    monkeypatch.setenv("FLAG", "maybe")
    with pytest.raises(ImproperlyConfigured, match="FLAG"):
        env_bool("FLAG")


def test_a3_env_list(monkeypatch):
    from config.env import env_list

    monkeypatch.setenv("HOSTS", "example.com, api.example.com ,")
    assert env_list("HOSTS") == ["example.com", "api.example.com"]
    monkeypatch.setenv("HOSTS", "")
    assert env_list("HOSTS") == []

    monkeypatch.delenv("HOSTS")
    first = env_list("HOSTS")
    assert first == []
    first.append("leak")
    assert env_list("HOSTS") == [], "set 01, G1"
    assert env_list("HOSTS", default=["localhost"]) == ["localhost"]


def test_a3_env_required(monkeypatch):
    from django.core.exceptions import ImproperlyConfigured

    from config.env import env_required

    monkeypatch.setenv("TOKEN", "abc")
    assert env_required("TOKEN") == "abc"
    for raw in ("", "   "):
        monkeypatch.setenv("TOKEN", raw)
        with pytest.raises(ImproperlyConfigured, match="TOKEN"):
            env_required("TOKEN")
    monkeypatch.delenv("TOKEN")
    with pytest.raises(ImproperlyConfigured, match="TOKEN"):
        env_required("TOKEN")


def test_a3_settings_read_from_environment():
    result = load_settings(DEBUG="1", ALLOWED_HOSTS="example.com, api.example.com")
    assert result.returncode == 0, result.stderr
    s = json.loads(result.stdout)
    assert s["SECRET_KEY"] == "test-secret-key"
    assert s["DEBUG"] is True
    assert s["ALLOWED_HOSTS"] == ["example.com", "api.example.com"]
    assert s["DB"] == {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "tracker_db",
        "USER": "tracker_user",
        "PASSWORD": "tracker_pw",
        "HOST": "db.internal",
        "PORT": "6543",
    }


@pytest.mark.django_db
def test_a3_tests_run_on_postgres():
    from django.db import connection

    assert connection.vendor == "postgresql", "is `docker compose up -d db` running?"


# A4 ------------------------------------------------------------------------

def test_a4_custom_user_model():
    from django.contrib.auth import get_user_model
    from django.contrib.auth.models import AbstractUser

    User = get_user_model()
    assert User._meta.label == "accounts.User"
    assert issubclass(User, AbstractUser)


def test_a4_user_registered_in_admin():
    from django.contrib import admin
    from django.contrib.auth import get_user_model
    from django.contrib.auth.admin import UserAdmin

    User = get_user_model()
    assert admin.site.is_registered(User)
    assert isinstance(admin.site._registry[User], UserAdmin)


@pytest.mark.django_db  # makemigrations checks the migration history in the database
def test_a4_no_missing_migrations():
    from django.core.management import call_command

    try:
        call_command("makemigrations", "--check", "--dry-run", verbosity=0)
    except SystemExit:
        pytest.fail("models changed without a migration: run makemigrations")


# A5 ------------------------------------------------------------------------

def test_a5_url_names():
    from django.urls import reverse

    assert reverse("home") == "/"
    assert reverse("health") == "/health/"
    assert reverse("issues:list") == "/issues/"
    assert reverse("accounts:profile", kwargs={"username": "ana"}) == "/users/ana/"


@pytest.mark.django_db
def test_a5_home_extends_base(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "home.html" in template_names(response)
    assert "base.html" in template_names(response)
    assert 'href="/issues/"' in response.content.decode(), "base.html should link to the issue list"


@pytest.mark.django_db
def test_a5_health_ok(client):
    response = client.get("/health/")
    assert response.status_code == 200
    assert response["Content-Type"] == "application/json"
    assert response.json() == {"status": "ok", "database": "ok"}


@pytest.mark.django_db
def test_a5_health_reports_database_down(client, monkeypatch):
    from django.db import OperationalError, connections

    def broken_cursor(*args, **kwargs):
        raise OperationalError("connection refused")

    monkeypatch.setattr(connections["default"], "cursor", broken_cursor)
    response = client.get("/health/")
    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "error"}


@pytest.mark.django_db
def test_a5_health_is_get_only(client):
    assert client.post("/health/").status_code == 405


@pytest.mark.django_db
def test_a5_issue_list_placeholder(client):
    response = client.get("/issues/")
    assert response.status_code == 200
    assert list(response.context["issues"]) == []
    assert "No issues yet" in response.content.decode()
    assert "base.html" in template_names(response)


@pytest.mark.django_db
def test_a5_profile(client, django_user_model):
    ana = django_user_model.objects.create_user(
        username="ana", password="pw", first_name="Ana", last_name="Lima",
    )
    response = client.get("/users/ana/")
    assert response.status_code == 200
    assert response.context["profile_user"] == ana
    body = response.content.decode()
    assert "ana" in body and "Ana Lima" in body
    assert "base.html" in template_names(response)


@pytest.mark.django_db
def test_a5_profile_unknown_user_is_404(client):
    assert client.get("/users/nobody/").status_code == 404


def test_a5_templates_link_with_url_tag():
    hard_coded, scanned = [], []
    for path in TRACKER.rglob("templates/**/*.html"):
        if "site-packages" in path.parts:
            continue
        scanned.append(path.name)
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if re.search(r'''(href|action)=["']/''', line):
                hard_coded.append(f"{path.relative_to(TRACKER)}:{n}")
    assert "base.html" in scanned, "no templates found under tracker/"
    assert not hard_coded, f"use {{% url %}} instead of hard-coded links: {hard_coded}"

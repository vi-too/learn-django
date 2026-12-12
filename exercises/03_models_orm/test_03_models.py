"""Set 03, Part A: models, QuerySets, admin and views. See README.md for each item."""
from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

pytestmark = pytest.mark.django_db


def template_names(response):
    return [t.name for t in response.templates]


def hours_ago(n):
    return timezone.now() - timedelta(hours=n)


# A1 ------------------------------------------------------------------------

def test_a1_project_model(make_project):
    from django.db import models

    from issues.models import Project

    name = Project._meta.get_field("name")
    assert isinstance(name, models.CharField) and name.max_length == 100 and name.unique
    slug = Project._meta.get_field("slug")
    assert isinstance(slug, models.SlugField) and slug.unique
    assert isinstance(Project._meta.get_field("description"), models.TextField)
    assert isinstance(Project._meta.get_field("created_at"), models.DateTimeField)

    make_project("Beta")
    alpha = make_project("Alpha")
    assert str(alpha) == "Alpha"
    assert [p.name for p in Project.objects.all()] == ["Alpha", "Beta"], "Meta.ordering by name"


def test_a1_label_model(make_label):
    from django.db import models

    from issues.models import Label

    name = Label._meta.get_field("name")
    assert isinstance(name, models.CharField) and name.max_length == 50 and name.unique

    make_label("ui")
    bug = make_label("bug")
    assert str(bug) == "bug"
    assert [label.name for label in Label.objects.all()] == ["bug", "ui"]


def test_a1_issue_choices():
    from issues.models import Issue

    assert Issue.Status.OPEN == "open"
    assert Issue.Status.IN_PROGRESS == "in_progress"
    assert Issue.Status.CLOSED == "closed"
    assert Issue.Status.IN_PROGRESS.label == "In progress"

    assert (Issue.Priority.LOW, Issue.Priority.MEDIUM, Issue.Priority.HIGH) == (1, 2, 3)
    assert Issue.Priority.HIGH.label == "High"

    assert Issue._meta.get_field("status").choices == Issue.Status.choices
    assert Issue._meta.get_field("priority").choices == Issue.Priority.choices


def test_a1_issue_fields_and_defaults(make_issue):
    from django.conf import settings
    from django.db import models

    from issues.models import Issue, Label, Project

    meta = Issue._meta
    assert isinstance(meta.get_field("title"), models.CharField)
    assert meta.get_field("title").max_length == 200
    assert isinstance(meta.get_field("description"), models.TextField)
    assert isinstance(meta.get_field("due_date"), models.DateField)
    assert not isinstance(meta.get_field("due_date"), models.DateTimeField)

    relations = {
        "project": (models.ForeignKey, Project),
        "reporter": (models.ForeignKey, settings.AUTH_USER_MODEL),
        "assignee": (models.ForeignKey, settings.AUTH_USER_MODEL),
        "labels": (models.ManyToManyField, Label),
    }
    for name, (kind, target) in relations.items():
        field = meta.get_field(name)
        assert isinstance(field, kind), f"{name} should be a {kind.__name__}"
        if isinstance(target, str):
            assert field.related_model._meta.label == target, name
        else:
            assert field.related_model is target, name

    issue = make_issue(title="Login button broken")
    issue.refresh_from_db()
    assert issue.status == Issue.Status.OPEN
    assert issue.priority == Issue.Priority.MEDIUM
    assert issue.assignee is None and issue.due_date is None
    assert str(issue) == f"#{issue.pk} Login button broken"


def test_a1_issues_newest_first(make_issue, set_created_at):
    from issues.models import Issue

    old = set_created_at(make_issue(), hours_ago(3))
    new = set_created_at(make_issue(), hours_ago(1))
    mid = set_created_at(make_issue(), hours_ago(2))
    assert list(Issue.objects.all()) == [new, mid, old]


def test_a1_updated_at_changes_on_every_save(make_issue):
    issue = make_issue()
    first = issue.updated_at
    assert first is not None
    issue.title = "Renamed"
    issue.save()
    issue.refresh_from_db()
    assert issue.updated_at > first


def test_a1_get_absolute_url(make_issue):
    issue = make_issue()
    assert issue.get_absolute_url() == f"/issues/{issue.pk}/"


def test_a1_is_overdue_property(make_issue):
    from issues.models import Issue

    today = timezone.localdate()
    cases = [
        (None, Issue.Status.OPEN, False),
        (today - timedelta(days=1), Issue.Status.OPEN, True),
        (today - timedelta(days=1), Issue.Status.IN_PROGRESS, True),
        (today - timedelta(days=1), Issue.Status.CLOSED, False),
        (today, Issue.Status.OPEN, False),
        (today + timedelta(days=1), Issue.Status.OPEN, False),
    ]
    for due, status, expected in cases:
        issue = make_issue(due_date=due, status=status)
        assert issue.is_overdue is expected, f"due={due}, status={status}"


def test_a1_initial_migration_creates_the_models():
    from django.db.migrations.loader import MigrationLoader
    from django.db.migrations.operations import CreateModel

    initial = MigrationLoader(None, ignore_no_migrations=True).disk_migrations.get(
        ("issues", "0001_initial")
    )
    assert initial is not None, "run makemigrations issues"
    created = {op.name for op in initial.operations if isinstance(op, CreateModel)}
    assert {"Project", "Label", "Issue"} <= created


def test_a1_no_missing_migrations():
    from django.core.management import call_command

    try:
        call_command("makemigrations", "--check", "--dry-run", verbosity=0)
    except SystemExit:
        pytest.fail("models changed without a migration: run makemigrations")


# A2 ------------------------------------------------------------------------

def test_a2_open_excludes_closed(make_issue):
    from django.db.models import QuerySet

    from issues.models import Issue

    a = make_issue(status=Issue.Status.OPEN)
    b = make_issue(status=Issue.Status.IN_PROGRESS)
    make_issue(status=Issue.Status.CLOSED)

    result = Issue.objects.open()
    assert isinstance(result, QuerySet)
    assert set(result) == {a, b}


def test_a2_overdue(make_issue):
    from issues.models import Issue

    yesterday = timezone.localdate() - timedelta(days=1)
    late = make_issue(due_date=yesterday)
    make_issue(due_date=yesterday, status=Issue.Status.CLOSED)
    make_issue(due_date=timezone.localdate())
    make_issue()  # no due date
    assert list(Issue.objects.overdue()) == [late]


def test_a2_scopes_chain_like_filter(make_issue, make_project):
    from issues.models import Issue

    other = make_project("Other")
    yesterday = timezone.localdate() - timedelta(days=1)
    mine = make_issue(due_date=yesterday)
    make_issue(due_date=yesterday, project=other)
    make_issue(due_date=yesterday, status=Issue.Status.CLOSED)

    assert list(Issue.objects.filter(project__slug="tracker").open().overdue()) == [mine]
    assert list(Issue.objects.overdue().filter(project=mine.project)) == [mine]
    assert list(mine.project.issues.open()) == [mine], "related managers get the scopes too"


# A3 ------------------------------------------------------------------------

def test_a3_create_issue(project, make_user):
    from issues.models import Issue
    from issues.queries import create_issue

    rita, andy = make_user("rita"), make_user("andy")
    issue = create_issue(project, rita, "Crash on save")
    assert isinstance(issue, Issue) and issue.pk is not None
    assert (issue.project, issue.reporter, issue.title) == (project, rita, "Crash on save")
    assert list(issue.labels.all()) == []

    issue = create_issue(
        project, rita, "Slow page", priority=Issue.Priority.HIGH, assignee=andy,
        description="Takes 5 s",
    )
    issue.refresh_from_db()
    assert (issue.priority, issue.assignee, issue.description) == (3, andy, "Takes 5 s")


def test_a3_search_issues_basics(make_issue):
    from django.db.models import QuerySet

    from issues.queries import search_issues

    login = make_issue(title="Login button broken")
    other = make_issue(title="Typo on home page")

    everything = search_issues()
    assert isinstance(everything, QuerySet), "return a QuerySet so callers can keep chaining"
    assert set(everything) == {login, other}
    assert list(search_issues(text="LOGIN")) == [login], "case-insensitive title search"


def test_a3_open_issue_count(make_issue, project, make_project):
    from issues.models import Issue
    from issues.queries import open_issue_count

    make_issue()
    make_issue(status=Issue.Status.IN_PROGRESS)
    make_issue(status=Issue.Status.CLOSED)
    make_issue(project=make_project("Other"))

    assert open_issue_count(project) == 2
    assert open_issue_count(make_project("Empty")) == 0


def test_a3_has_overdue_issues(make_issue, project, make_project):
    from issues.models import Issue
    from issues.queries import has_overdue_issues

    yesterday = timezone.localdate() - timedelta(days=1)
    make_issue(due_date=yesterday, status=Issue.Status.CLOSED)
    assert has_overdue_issues(project) is False
    make_issue(due_date=yesterday)
    assert has_overdue_issues(project) is True
    assert has_overdue_issues(make_project("Empty")) is False


def test_a3_latest_issue(make_issue, project, make_project, set_created_at):
    from issues.models import Issue
    from issues.queries import latest_issue

    assert latest_issue(project) is None
    set_created_at(make_issue(), hours_ago(3))
    newest = set_created_at(make_issue(status=Issue.Status.CLOSED), hours_ago(1))
    set_created_at(make_issue(), hours_ago(2))
    set_created_at(make_issue(project=make_project("Other")), hours_ago(0))
    assert latest_issue(project) == newest


def test_a3_assigned_titles(make_issue, make_user, set_created_at):
    from issues.models import Issue
    from issues.queries import assigned_titles

    ana, bob = make_user("ana"), make_user("bob")
    high, medium, low = Issue.Priority.HIGH, Issue.Priority.MEDIUM, Issue.Priority.LOW
    set_created_at(make_issue(title="Medium, newer", priority=medium, assignee=ana), hours_ago(1))
    set_created_at(make_issue(title="Medium, older", priority=medium, assignee=ana), hours_ago(5))
    set_created_at(make_issue(title="Low", priority=low, assignee=ana), hours_ago(9))
    set_created_at(make_issue(title="High", priority=high, assignee=ana), hours_ago(2))
    make_issue(title="Closed", priority=high, assignee=ana, status=Issue.Status.CLOSED)
    make_issue(title="Bob's", priority=high, assignee=bob)

    with CaptureQueriesContext(connection) as ctx:
        titles = assigned_titles(ana)
    assert type(titles) is list, "return a list, not a QuerySet"
    assert titles == ["High", "Medium, older", "Medium, newer", "Low"]
    assert len(ctx) == 1
    assert '"description"' not in ctx[0]["sql"], "fetch only the title column"
    assert assigned_titles(make_user("carol")) == []


def test_a3_projects_using_label(make_issue, make_project, make_label):
    from django.db.models import QuerySet

    from issues.queries import projects_using_label

    bug, ui = make_label("bug"), make_label("ui")
    web, api = make_project("Web"), make_project("API")
    make_issue(project=web).labels.add(bug)
    make_issue(project=api).labels.add(ui)
    make_project("Docs")

    result = projects_using_label("bug")
    assert isinstance(result, QuerySet)
    assert list(result) == [web]
    assert list(projects_using_label("nope")) == []


# A4 ------------------------------------------------------------------------

def test_a4_models_registered_in_admin():
    from django.contrib import admin

    from issues.models import Issue, Label, Project

    for model in (Project, Label, Issue):
        assert admin.site.is_registered(model), f"{model.__name__} is not in the admin"

    issue_admin = admin.site._registry[Issue]
    assert {"title", "project", "status", "priority", "assignee"} <= set(issue_admin.list_display)
    assert {"status", "priority", "project"} <= set(issue_admin.list_filter)
    assert "title" in issue_admin.search_fields
    prepopulated = admin.site._registry[Project].prepopulated_fields
    assert {k: tuple(v) for k, v in prepopulated.items()} == {"slug": ("name",)}


def test_a4_admin_pages_load(admin_client, make_issue):
    from django.urls import reverse

    issue = make_issue(title="Login button broken")
    changelist = reverse("admin:issues_issue_changelist")

    response = admin_client.get(changelist)
    assert response.status_code == 200
    assert "Login button broken" in response.content.decode()
    assert admin_client.get(changelist, {"q": "login"}).status_code == 200
    assert admin_client.get(changelist, {"status__exact": "open"}).status_code == 200
    assert admin_client.get(reverse("admin:issues_issue_change", args=[issue.pk])).status_code == 200
    assert admin_client.get(reverse("admin:issues_project_add")).status_code == 200
    assert admin_client.get(reverse("admin:issues_label_changelist")).status_code == 200


# A5 ------------------------------------------------------------------------

def test_a5_url_names():
    from django.urls import reverse

    assert reverse("issues:list") == "/issues/"
    assert reverse("issues:detail", kwargs={"pk": 7}) == "/issues/7/"


def test_a5_issue_list_shows_open_issues(client, make_issue, make_project, set_created_at):
    from django.db.models import QuerySet

    from issues.models import Issue

    website = make_project("Website Redesign")
    older = set_created_at(make_issue(title="Older bug", project=website), hours_ago(2))
    newer = set_created_at(
        make_issue(title="Newer bug", status=Issue.Status.IN_PROGRESS), hours_ago(1),
    )
    make_issue(title="Fixed bug", status=Issue.Status.CLOSED)

    response = client.get("/issues/")
    assert response.status_code == 200
    assert "issues/issue_list.html" in template_names(response)
    assert isinstance(response.context["issues"], QuerySet)
    assert list(response.context["issues"]) == [newer, older]

    body = response.content.decode()
    assert "Older bug" in body and "Newer bug" in body and "Fixed bug" not in body
    assert f'href="/issues/{older.pk}/"' in body, "link each issue to its detail page"
    assert "In progress" in body, "show the status label, not the stored value"
    assert "Website Redesign" in body, "show each issue's project name"
    assert "No issues yet" not in body


def test_a5_issue_detail(client, make_issue, make_project, make_user, make_label):
    from issues.models import Issue

    issue = make_issue(
        title="Login button broken", project=make_project("Website Redesign"),
        priority=Issue.Priority.HIGH,
        status=Issue.Status.IN_PROGRESS, reporter=make_user("rita"),
    )
    issue.labels.add(make_label("bug"), make_label("frontend"))

    response = client.get(f"/issues/{issue.pk}/")
    assert response.status_code == 200
    assert response.context["issue"] == issue
    assert "issues/issue_detail.html" in template_names(response)
    assert "base.html" in template_names(response)
    body = response.content.decode()
    for text in ("Login button broken", "Website Redesign", "In progress", "High", "rita",
                 "Unassigned", "bug", "frontend"):
        assert text in body, f"{text!r} missing from the detail page"

    issue.assignee = make_user("andy")
    issue.save()
    body = client.get(f"/issues/{issue.pk}/").content.decode()
    assert "andy" in body and "Unassigned" not in body


def test_a5_issue_detail_404_and_get_only(client, make_issue):
    assert client.get("/issues/999999/").status_code == 404
    issue = make_issue()
    assert client.post(f"/issues/{issue.pk}/").status_code == 405

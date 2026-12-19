"""Set 04, Part A: relations up front, F(), bulk updates, reports, transactions.

See README.md for each item.
"""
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


def days_ago(n):
    return timezone.now() - timedelta(days=n)


# A1 ------------------------------------------------------------------------

def test_a1_votes_field_in_a_new_migration():
    from django.db import models
    from django.db.migrations.loader import MigrationLoader
    from django.db.migrations.operations import AddField

    from issues.models import Issue

    votes = Issue._meta.get_field("votes")
    positive = (models.PositiveIntegerField, models.PositiveSmallIntegerField,
                models.PositiveBigIntegerField)
    assert isinstance(votes, positive), "a whole number that can't be negative"
    assert votes.default == 0 and not votes.null

    migrations = MigrationLoader(None, ignore_no_migrations=True).disk_migrations
    adds_votes = [
        name for (app, name), migration in migrations.items()
        if app == "issues" and any(
            isinstance(op, AddField) and op.model_name.lower() == "issue" and op.name == "votes"
            for op in migration.operations
        )
    ]
    assert adds_votes, "add votes with a new migration (makemigrations issues); don't edit 0001"
    assert "0001_initial" not in adds_votes


def test_a1_with_related_loads_relations_up_front(make_issue, make_user, make_label):
    from django.db.models import QuerySet

    from issues.models import Issue

    issue = make_issue(assignee=make_user("andy"))
    issue.labels.add(make_label("bug"), make_label("ui"))
    make_issue()  # unassigned, no labels

    qs = Issue.objects.open().with_related()
    assert isinstance(qs, QuerySet)
    with CaptureQueriesContext(connection) as ctx:
        for row in qs:
            _ = (row.project.name, row.reporter.username)
            _ = row.assignee.username if row.assignee else None
            _ = [label.name for label in row.labels.all()]
    assert len(ctx) == 2, (
        f"{len(ctx)} queries: expected one for the issues with their project and users, "
        "and one for all their labels"
    )
    assert list(Issue.objects.with_related().filter(pk=issue.pk)) == [issue], \
        "with_related() should chain like filter()"


def test_a1_project_urls(make_project):
    from django.urls import reverse

    assert reverse("projects:detail", kwargs={"slug": "web-app"}) == "/projects/web-app/"
    assert make_project("Web App").get_absolute_url() == "/projects/web-app/"


# A2 ------------------------------------------------------------------------

def test_a2_issue_list_shows_assignee_and_labels(client, make_issue, make_user, make_label,
                                                  make_project):
    from django.db.models import QuerySet

    issue = make_issue(title="Login broken", project=make_project("Website Redesign"),
                       assignee=make_user("andy"))
    issue.labels.add(make_label("bug"), make_label("frontend"))
    make_issue(title="Typo on home page")

    response = client.get("/issues/")
    assert response.status_code == 200
    assert "issues/issue_list.html" in template_names(response)
    assert isinstance(response.context["issues"], QuerySet)
    body = response.content.decode()
    for text in ("Login broken", "Typo on home page", "andy", "Unassigned", "bug", "frontend"):
        assert text in body, f"{text!r} missing from /issues/"
    assert 'href="/projects/website-redesign/"' in body, "link each project name to its page"


# A3 ------------------------------------------------------------------------

def test_a3_upvote(make_issue):
    from issues.queries import upvote

    issue = make_issue()
    edited_at = issue.updated_at

    with CaptureQueriesContext(connection) as ctx:
        total = upvote(issue)
    assert total == 1 and type(total) is int, "return the new vote count"
    assert type(issue.votes) is int and issue.votes == 1, \
        "after upvote(issue), issue.votes should hold the new count"
    assert len(ctx) <= 2, "one UPDATE, then read the new count back"

    assert upvote(issue) == 2
    issue.refresh_from_db()
    assert issue.votes == 2
    assert issue.updated_at == edited_at, "a vote isn't an edit: leave updated_at alone"


def test_a3_close_stale_issues(make_issue, project, make_project, set_updated_at):
    from issues.models import Issue
    from issues.queries import close_stale_issues

    stale = set_updated_at(make_issue(title="Stale"), days_ago(10))
    stale_wip = set_updated_at(make_issue(status=Issue.Status.IN_PROGRESS), days_ago(8))
    fresh = set_updated_at(make_issue(title="Fresh"), days_ago(2))
    old_closed = set_updated_at(make_issue(status=Issue.Status.CLOSED), days_ago(30))
    elsewhere = set_updated_at(make_issue(project=make_project("Other")), days_ago(30))

    with CaptureQueriesContext(connection) as ctx:
        closed = close_stale_issues(project, days=7)
    assert closed == 2 and type(closed) is int, "return how many issues were closed"
    assert len(ctx) == 1, f"{len(ctx)} queries: use one UPDATE, not a save() per issue"
    assert ctx[0]["sql"].lstrip().upper().startswith("UPDATE")

    status = dict(Issue.objects.values_list("pk", "status"))
    assert status[stale.pk] == status[stale_wip.pk] == Issue.Status.CLOSED
    assert status[fresh.pk] == Issue.Status.OPEN, "updated 2 days ago: not stale"
    assert status[elsewhere.pk] == Issue.Status.OPEN, "only this project's issues"
    untouched = old_closed.updated_at
    old_closed.refresh_from_db()
    assert old_closed.updated_at == untouched, "already-closed issues aren't edited again"


# A4 ------------------------------------------------------------------------

def test_a4_project_summaries(make_issue, project, make_project):
    from django.db.models import QuerySet

    from issues.models import Issue
    from issues.queries import project_summaries

    yesterday = timezone.localdate() - timedelta(days=1)
    web = make_project("Web")
    make_project("Empty")
    done = make_project("Done")
    make_issue(project=web)
    make_issue(project=web, due_date=yesterday, status=Issue.Status.IN_PROGRESS)
    make_issue(project=web, due_date=yesterday, status=Issue.Status.CLOSED)
    make_issue(project=project)
    make_issue(project=done, status=Issue.Status.CLOSED)

    result = project_summaries()
    assert isinstance(result, QuerySet)
    with CaptureQueriesContext(connection) as ctx:
        rows = [(p.name, p.open_count, p.overdue_count) for p in result]
    assert len(ctx) == 1, "one query with the counts in it, not a query per project"
    assert rows == [("Web", 2, 1), ("Tracker", 1, 0), ("Done", 0, 0), ("Empty", 0, 0)], \
        "most open issues first, then by name"


def test_a4_user_workload(make_issue, make_user):
    from django.db.models import QuerySet

    from issues.models import Issue
    from issues.queries import user_workload

    ana, bob = make_user("ana"), make_user("bob")
    make_user("carol")
    for _ in range(3):
        make_issue(reporter=ana)
    make_issue(reporter=bob, assignee=ana)
    make_issue(reporter=bob, assignee=ana, status=Issue.Status.IN_PROGRESS)
    make_issue(reporter=bob, assignee=ana, status=Issue.Status.CLOSED)

    result = user_workload()
    assert isinstance(result, QuerySet)
    with CaptureQueriesContext(connection) as ctx:
        rows = [(u.username, u.reported_count, u.open_assigned_count) for u in result]
    assert len(ctx) == 1
    assert rows == [("ana", 3, 2), ("bob", 3, 0), ("carol", 0, 0)]


def test_a4_issue_stats(make_issue, project, make_project):
    from issues.models import Issue
    from issues.queries import issue_stats

    yesterday = timezone.localdate() - timedelta(days=1)
    make_issue(votes=3)
    make_issue(votes=2, due_date=yesterday, status=Issue.Status.IN_PROGRESS)
    make_issue(votes=5, due_date=yesterday, status=Issue.Status.CLOSED)
    make_issue(votes=100, project=make_project("Other"))

    with CaptureQueriesContext(connection) as ctx:
        stats = issue_stats(project)
    assert len(ctx) == 1, "one aggregate() query for all four numbers"
    assert stats == {"total": 3, "open": 2, "overdue": 1, "votes": 10}


def test_a4_project_page(client, make_issue, make_project):
    from django.db.models import QuerySet

    from issues.models import Issue

    web = make_project("Web App", description="The public website")
    login = make_issue(title="Login broken", project=web, votes=4)
    make_issue(title="Old bug", project=web, status=Issue.Status.CLOSED)
    make_issue(title="Somebody else's bug")

    response = client.get("/projects/web-app/")
    assert response.status_code == 200
    assert "issues/project_detail.html" in template_names(response)
    assert "base.html" in template_names(response)
    assert response.context["project"] == web
    assert response.context["stats"] == {"total": 2, "open": 1, "overdue": 0, "votes": 4}
    assert isinstance(response.context["issues"], QuerySet)
    assert list(response.context["issues"]) == [login], "the project's open issues"

    body = response.content.decode()
    for text in ("Web App", "The public website", "Login broken"):
        assert text in body, f"{text!r} missing from the project page"
    assert "Old bug" not in body and "Somebody else" not in body
    assert f'href="/issues/{login.pk}/"' in body
    assert client.post("/projects/web-app/").status_code == 405


# A5 ------------------------------------------------------------------------

@pytest.mark.django_db(transaction=True)  # autocommit, as in production: no test transaction
def test_a5_create_issue_is_all_or_nothing(project, make_user, make_label, sql_spy):
    from issues.models import Issue, Label
    from issues.queries import create_issue

    bug = make_label("bug")
    never_saved = Label(name="never saved")  # no id, so it can't be linked
    with pytest.raises(ValueError):
        create_issue(project, make_user("rita"), "Half done", labels=[bug, never_saved])
    assert not Issue.objects.filter(title="Half done").exists(), \
        "the labels failed, so the issue must not be saved either"

    andy = make_user("andy")
    with sql_spy() as calls:
        issue = create_issue(project, andy, "Whole", labels=[bug])
    assert list(issue.labels.all()) == [bug], "the normal case still works"
    inserts = [txn for sql, txn in calls if sql.startswith('INSERT INTO "issues_issue"')]
    assert inserts and all(txn is not None for txn in inserts), \
        "the issue's INSERT ran in autocommit: make the whole function one transaction"


def test_a5_take_next_issue(make_issue, make_user, project, make_project, set_created_at):
    from issues.models import Issue
    from issues.queries import take_next_issue

    high, medium = Issue.Priority.HIGH, Issue.Priority.MEDIUM
    ana = make_user("ana")
    set_created_at(make_issue(title="Medium, old", priority=medium), hours_ago(9))
    set_created_at(make_issue(title="High, new", priority=high), hours_ago(1))
    set_created_at(make_issue(title="High, old", priority=high), hours_ago(5))
    make_issue(title="High, assigned", priority=high, assignee=make_user("bob"))
    make_issue(title="High, closed", priority=high, status=Issue.Status.CLOSED)
    make_issue(title="High, other project", priority=high, project=make_project("Other"))

    taken = [take_next_issue(ana, project) for _ in range(4)]
    assert [i.title if i else None for i in taken] == \
        ["High, old", "High, new", "Medium, old", None], \
        "highest priority first, then oldest; None when nothing is left"

    first = Issue.objects.get(title="High, old")
    assert first.assignee == ana and first.status == Issue.Status.IN_PROGRESS
    assert taken[0].assignee == ana and taken[0].status == Issue.Status.IN_PROGRESS

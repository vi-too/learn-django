"""Set 03, Part B: gotchas. Each test fails for the "obvious" first attempt."""
from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

pytestmark = pytest.mark.django_db


# G1 ------------------------------------------------------------------------
def test_g1_created_at_is_the_time_of_each_insert(make_issue, make_project):
    before = timezone.now()
    # A default computed once at import time is older than `before`.
    # A naive datetime (no timezone) can't even be compared with `before`.
    for row in (make_issue(), make_project("Fresh")):
        name = type(row).__name__
        assert row.created_at >= before, f"{name}.created_at"
        row.refresh_from_db()
        assert row.created_at >= before, f"{name}.created_at"


# G2 ------------------------------------------------------------------------
def test_g2_one_empty_value_and_optional_fields_validate(make_issue, project, make_user):
    from django.core.exceptions import ValidationError

    from issues.models import Issue, Project

    issue = make_issue()  # no description, assignee, due date or labels
    issue.refresh_from_db()
    assert issue.description == "", "an empty text field should store '', not NULL"
    assert Issue.objects.filter(description="").count() == 1

    # full_clean() is what forms and the admin run: optional fields must pass empty.
    issue.full_clean()
    assert Issue._meta.get_field("labels").blank, "the admin would require a label"
    Project(name="Docs", slug="docs").full_clean()  # no description
    assert Project.objects.create(name="Docs", slug="docs").description == ""

    with pytest.raises(ValidationError) as excinfo:
        Issue(project=project, reporter=make_user("rita"), title="").full_clean()
    assert "title" in excinfo.value.error_dict, "the title is required"


# G3 ------------------------------------------------------------------------
def test_g3_on_delete_matches_what_each_relation_means(make_issue, make_user, make_label):
    from django.db.models import ProtectedError, RestrictedError

    from issues.models import Issue

    rita, andy = make_user("rita"), make_user("andy")
    issue = make_issue(reporter=rita, assignee=andy)
    bug = make_label("bug")
    issue.labels.add(bug)

    andy.delete()
    assert Issue.objects.filter(pk=issue.pk, assignee=None).exists(), \
        "deleting the assignee should unassign the issue, not delete it"

    bug.delete()
    assert Issue.objects.filter(pk=issue.pk).exists(), "deleting a label keeps the issue"

    with pytest.raises((ProtectedError, RestrictedError)):
        rita.delete()
    assert Issue.objects.filter(pk=issue.pk).exists()

    issue.project.delete()
    assert not Issue.objects.filter(pk=issue.pk).exists(), "a project's issues go with it"


# G4 ------------------------------------------------------------------------
def test_g4_every_filter_narrows_the_result(make_issue, make_project, make_user):
    from issues.models import Issue
    from issues.queries import search_issues

    ana = make_user("ana")
    other = make_project("Other")
    login = make_issue(title="Login broken", assignee=ana)
    logout = make_issue(title="Logout broken", status=Issue.Status.CLOSED)
    signup = make_issue(title="Signup slow", project=other)

    assert set(search_issues(status=Issue.Status.CLOSED)) == {logout}
    assert set(search_issues(project=other)) == {signup}
    assert set(search_issues(assignee=ana)) == {login}
    assert set(search_issues(text="broken", status=Issue.Status.OPEN)) == {login}
    assert set(search_issues(text="broken", project=other)) == set()
    assert set(search_issues(status=None, project=None)) == {login, logout, signup}


# G5 ------------------------------------------------------------------------
def test_g5_count_and_exists_ask_a_small_question(make_issue, project):
    from issues.queries import has_overdue_issues, open_issue_count

    for _ in range(3):
        make_issue(due_date=timezone.localdate() - timedelta(days=1))

    with CaptureQueriesContext(connection) as ctx:
        n = open_issue_count(project)
    assert n == 3 and type(n) is int
    assert len(ctx) == 1
    assert "COUNT(" in ctx[0]["sql"].upper(), "let the database count the rows"

    with CaptureQueriesContext(connection) as ctx:
        result = has_overdue_issues(project)
    assert result is True
    assert len(ctx) == 1
    sql = ctx[0]["sql"]
    assert "COUNT(" not in sql.upper(), "counting every match is more work than needed"
    assert "LIMIT 1" in sql.upper() and '"title"' not in sql, \
        "ask only whether a row exists: don't fetch rows"


# G6 ------------------------------------------------------------------------
def test_g6_no_duplicate_rows_from_joins(make_issue, project, make_label):
    from issues.queries import projects_using_label

    bug = make_label("bug")
    for _ in range(3):
        make_issue().labels.add(bug)

    result = projects_using_label("bug")
    assert list(result) == [project]
    assert result.count() == 1


# G7 ------------------------------------------------------------------------
def test_g7_labels_are_set_after_the_issue_exists(project, make_user, make_label):
    from issues.models import Issue, Label
    from issues.queries import create_issue

    bug, ui = make_label("bug"), make_label("ui")
    make_label("docs")

    issue = create_issue(project, make_user("rita"), "Crash", labels=[bug, ui])
    assert set(issue.labels.all()) == {bug, ui}

    issue = create_issue(
        project, make_user("andy"), "Typo", labels=Label.objects.filter(name="docs"),
        priority=Issue.Priority.LOW,
    )
    issue.refresh_from_db()
    assert [label.name for label in issue.labels.all()] == ["docs"]
    assert issue.priority == Issue.Priority.LOW


# G8 ------------------------------------------------------------------------
def test_g8_reverse_relations_have_clear_names(make_issue, make_user, make_label, project):
    ana = make_user("ana")
    reported = make_issue(reporter=ana)
    assigned = make_issue(assignee=ana)
    bug = make_label("bug")
    assigned.labels.add(bug)

    assert list(ana.reported_issues.all()) == [reported]
    assert list(ana.assigned_issues.all()) == [assigned]
    assert set(project.issues.all()) == {reported, assigned}
    assert list(bug.issues.all()) == [assigned]

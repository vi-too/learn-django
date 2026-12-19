"""Set 04, Part B: gotchas. Each test fails for the "obvious" first attempt."""
import threading
from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

pytestmark = pytest.mark.django_db


def queries_for(client, url):
    with CaptureQueriesContext(connection) as ctx:
        response = client.get(url)
    assert response.status_code == 200, url
    return len(ctx)


@pytest.fixture
def add_issues(make_issue, make_user, make_label, make_project):
    """add_issues(n, project=None): n open issues, each with its own users and a label."""
    numbers = iter(range(1, 1000))

    def add(n, project=None):
        for _ in range(n):
            i = next(numbers)
            issue = make_issue(
                project=project or make_project(f"Project {i}"),
                reporter=make_user(f"reporter{i}"), assignee=make_user(f"assignee{i}"),
            )
            issue.labels.add(make_label(f"label{i}"))

    return add


# G1 ------------------------------------------------------------------------
def test_g1_issue_list_runs_the_same_queries_for_any_number_of_rows(client, add_issues):
    add_issues(1)
    one = queries_for(client, "/issues/")
    add_issues(5)
    six = queries_for(client, "/issues/")
    assert six == one, f"/issues/ ran {one} queries for 1 issue and {six} for 6: an N+1"
    assert six <= 2, f"{six} queries: one for issues + project + users, one for labels"


def test_g1_detail_and_project_pages_have_a_fixed_query_budget(client, add_issues, make_project):
    from issues.models import Issue

    add_issues(1)
    issue = Issue.objects.get()
    detail = queries_for(client, issue.get_absolute_url())
    assert detail <= 2, f"the detail page ran {detail} queries; 2 is enough"

    web = make_project("Web")
    add_issues(1, project=web)
    one = queries_for(client, web.get_absolute_url())
    add_issues(5, project=web)
    six = queries_for(client, web.get_absolute_url())
    assert six == one, f"the project page ran {one} queries for 1 issue and {six} for 6"
    assert six <= 4, f"{six} queries: project, stats, issues (+ labels if you show them)"


# G2 ------------------------------------------------------------------------
def test_g2_two_requests_voting_at_once_both_count(make_issue):
    from issues.models import Issue
    from issues.queries import upvote

    issue = make_issue()
    # Two requests load the same issue (votes = 0), then each one adds a vote.
    first_request = Issue.objects.get(pk=issue.pk)
    second_request = Issue.objects.get(pk=issue.pk)
    assert upvote(first_request) == 1
    assert upvote(second_request) == 2, \
        "the second vote overwrote the first: let the database add 1"
    issue.refresh_from_db()
    assert issue.votes == 2


# G3 ------------------------------------------------------------------------
def test_g3_bulk_close_still_records_the_edit(make_issue, project, set_updated_at):
    from issues.models import Issue
    from issues.queries import close_stale_issues

    stale = set_updated_at(make_issue(), timezone.now() - timedelta(days=10))
    before = timezone.now()
    assert close_stale_issues(project, days=7) == 1
    stale.refresh_from_db()
    assert stale.status == Issue.Status.CLOSED
    assert stale.updated_at >= before, \
        "closing is an edit, but updated_at didn't change: does .update() call save()?"


# G4 ------------------------------------------------------------------------
def test_g4_unknown_slug_is_a_404_not_a_500(make_project):
    from django.test import Client

    make_project("Web App")
    client = Client(raise_request_exception=False)  # see what a visitor would get
    assert client.get("/projects/web-app/").status_code == 200, "build the project page (A4)"
    response = client.get("/projects/no-such-project/")
    assert response.status_code == 404, \
        f"got {response.status_code}: an exception from get() reached the visitor"


# G5 ------------------------------------------------------------------------
def test_g5_projects_without_open_issues_still_appear(make_issue, make_project):
    from issues.models import Issue
    from issues.queries import project_summaries

    done, busy = make_project("Done"), make_project("Busy")
    make_project("Empty")
    make_issue(project=done, status=Issue.Status.CLOSED)
    make_issue(project=busy)
    make_issue(project=busy, status=Issue.Status.CLOSED)

    counts = {p.name: p.open_count for p in project_summaries()}
    assert counts == {"Busy": 1, "Done": 0, "Empty": 0, "Tracker": 0}, \
        "every project appears, with 0 when it has no open issues"


# G6 ------------------------------------------------------------------------
def test_g6_two_counts_dont_multiply(make_issue, make_user):
    from issues.queries import user_workload

    ana, bob = make_user("ana"), make_user("bob")
    for _ in range(3):
        make_issue(reporter=ana)
    for _ in range(2):
        make_issue(reporter=bob, assignee=ana)

    ana_row = user_workload().get(username="ana")
    assert (ana_row.reported_count, ana_row.open_assigned_count) == (3, 2), \
        "3 reported and 2 assigned: did the two joins multiply each other's rows?"


# G7 ------------------------------------------------------------------------
def test_g7_stats_for_a_project_with_no_issues(make_project):
    from issues.queries import issue_stats

    stats = issue_stats(make_project("Empty"))
    assert stats == {"total": 0, "open": 0, "overdue": 0, "votes": 0}
    assert all(type(value) is int for value in stats.values()), \
        "every number is an int, never None"


# G8 ------------------------------------------------------------------------
@pytest.mark.django_db(transaction=True)  # no test transaction: your code needs its own
def test_g8_take_next_issue_skips_an_issue_another_request_is_taking(
    make_issue, make_user, project, set_created_at, sql_spy,
):
    from django.db import DatabaseError, transaction
    from django.db.transaction import TransactionManagementError

    from issues.models import Issue
    from issues.queries import take_next_issue

    first = set_created_at(make_issue(title="First"), timezone.now() - timedelta(hours=2))
    second = set_created_at(make_issue(title="Second"), timezone.now() - timedelta(hours=1))
    bob = make_user("bob")

    # Another request (a second thread, with its own connection) is in the middle of
    # taking "First": it holds the row lock until its transaction ends.
    locked, release = threading.Event(), threading.Event()
    errors = []

    def other_request():
        try:
            with transaction.atomic():
                Issue.objects.select_for_update().get(pk=first.pk)
                locked.set()
                release.wait(timeout=10)
        except Exception as exc:  # hand it to the test thread
            errors.append(exc)
        finally:
            locked.set()
            connection.close()

    thread = threading.Thread(target=other_request)
    thread.start()
    try:
        assert locked.wait(timeout=10) and not errors, errors
        with connection.cursor() as cursor:
            cursor.execute("SET lock_timeout = '2s'")  # waiting longer than this fails
        try:
            with sql_spy() as calls:
                taken = take_next_issue(bob, project)
        except TransactionManagementError as exc:
            pytest.fail(f"{exc}: wrap the read-and-assign in transaction.atomic()")
        except DatabaseError as exc:
            pytest.fail(
                "take_next_issue waited for the row the other request has locked "
                f"({type(exc).__name__}: {exc}). Skip locked rows instead of waiting."
            )
    finally:
        release.set()
        thread.join(timeout=10)
        with connection.cursor() as cursor:
            cursor.execute("RESET lock_timeout")

    assert taken == second, "the other request is taking First, so Bob gets Second"
    locks = [txn for sql, txn in calls if "FOR UPDATE" in sql]
    updates = [txn for sql, txn in calls if sql.lstrip().upper().startswith("UPDATE")]
    assert locks and updates, "lock the row with select_for_update(), then save the issue"
    assert all(txn is locks[0] for txn in updates), \
        "the save ran after the lock's transaction had ended: by then the lock is gone"
    second.refresh_from_db()
    first.refresh_from_db()
    assert second.assignee == bob
    assert first.assignee is None

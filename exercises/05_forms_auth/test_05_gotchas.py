"""Set 05, Part B: gotchas. Each test fails for the "obvious" first attempt."""
from datetime import timedelta

import pytest
from django.utils import timezone

pytestmark = pytest.mark.django_db

PASSWORD = "plum-orbit-42-lantern"


def issue_data(project, **overrides):
    data = {"title": "Login broken", "description": "", "project": str(project.pk),
            "priority": "2", "due_date": ""}
    data.update(overrides)
    return data


# G1 ------------------------------------------------------------------------
def test_g1_a_post_cant_set_fields_the_form_doesnt_offer(browser, submit, make_user, project):
    from issues.models import Issue

    ana, bob = make_user("ana"), make_user("bob")
    browser.force_login(ana)
    # Ana adds fields to the request by hand (browser dev tools, or curl).
    response = submit(browser, "/issues/new/", issue_data(
        project, title="Sneaky", reporter=str(bob.pk), assignee=str(bob.pk),
        status="closed", votes="1000"))
    assert response.status_code == 302, f"got {response.status_code}: the issue wasn't saved"
    issue = Issue.objects.get(title="Sneaky")
    assert issue.reporter == ana, "the reporter is whoever is logged in, never the POST"
    assert (issue.votes, issue.status, issue.assignee) == (0, Issue.Status.OPEN, None), \
        "votes, status and assignee came from the POST: list the form's fields explicitly"


# G2 ------------------------------------------------------------------------
def test_g2_labels_are_saved_with_the_issue(browser, submit, make_user, project, make_label):
    from issues.models import Issue

    bug, ui = make_label("bug"), make_label("ui")
    browser.force_login(make_user("ana"))
    submit(browser, "/issues/new/", issue_data(project, labels=[str(bug.pk), str(ui.pk)]))
    issue = Issue.objects.get(title="Login broken")
    assert set(issue.labels.all()) == {bug, ui}, \
        "the issue was saved without its labels: what did save(commit=False) leave undone?"


# G3 ------------------------------------------------------------------------
def test_g3_a_valid_due_date_is_kept(browser, submit, make_user, project):
    from issues.forms import IssueForm
    from issues.models import Issue

    next_week = timezone.localdate() + timedelta(days=7)
    form = IssueForm(data=issue_data(project, due_date=next_week.isoformat()))
    assert form.is_valid(), form.errors
    assert form.cleaned_data["due_date"] == next_week, (
        f"cleaned_data['due_date'] is {form.cleaned_data['due_date']!r}: "
        "what does clean_due_date() return?"
    )

    browser.force_login(make_user("ana"))
    submit(browser, "/issues/new/", issue_data(project, due_date=next_week.isoformat()))
    assert Issue.objects.get().due_date == next_week


# G4 ------------------------------------------------------------------------
@pytest.mark.parametrize("change, field", [
    ({"project": "999999"}, "project"),   # no such project
    ({"project": ""}, "project"),         # nothing chosen
    ({"title": ""}, "title"),             # no title
])
def test_g4_clean_survives_fields_that_failed(project, make_issue, change, field):
    from issues.forms import IssueForm

    make_issue(title="Login broken")
    data = issue_data(project)
    data.update(change)
    form = IssueForm(data=data)
    try:
        valid = form.is_valid()
    except KeyError as exc:
        pytest.fail(f"clean() raised KeyError({exc}) when {field} was invalid: "
                    "is that field still in cleaned_data?")
    assert not valid
    assert list(form.errors) == [field], form.errors


# G5 ------------------------------------------------------------------------
def test_g5_a_successful_post_redirects(browser, submit, make_user, make_issue, project):
    from issues.models import Issue

    ana = make_user("ana")
    browser.force_login(ana)
    response = submit(browser, "/issues/new/", issue_data(project))
    assert response.status_code == 302, (
        f"got {response.status_code} after saving: refreshing that page would post the "
        "form again and create a second issue"
    )
    issue = Issue.objects.get()
    assert response["Location"] == issue.get_absolute_url()

    url = f"/issues/{issue.pk}/edit/"
    response = submit(browser, url, issue_data(project, title="Renamed"))
    assert response.status_code == 302 and response["Location"] == issue.get_absolute_url()


# G6 ------------------------------------------------------------------------
def test_g6_every_form_has_a_token_and_the_check_stays_on(browser, submit, make_user,
                                                          make_issue, project):
    from issues.models import Issue

    for url in ("/accounts/login/", "/accounts/signup/"):
        response = browser.post(url, {"username": "x", "password": "y",
                                      "password1": "y", "password2": "y"})
        assert response.status_code == 403, f"{url} accepted a POST without a CSRF token"

    ana = make_user("ana")
    issue = make_issue(reporter=ana)
    browser.force_login(ana)
    for url in ("/issues/new/", f"/issues/{issue.pk}/edit/"):
        assert browser.get(url).status_code == 200
        response = browser.post(url, issue_data(project, title="Forged"))
        assert response.status_code == 403, \
            f"{url} accepted a POST without a CSRF token: is the view csrf_exempt?"
    assert not Issue.objects.filter(title="Forged").exists()

    # The same forms, posted the way a browser does, with the token from the page.
    response = submit(browser, "/issues/new/", issue_data(project, title="Real"))
    assert response.status_code == 302


# G7 ------------------------------------------------------------------------
def test_g7_editable_by(make_user, make_issue, grant):
    from django.contrib.auth.models import AnonymousUser

    ana = make_user("ana")
    issue = make_issue(reporter=ana)
    support = grant(make_user("support"), "issues.change_issue")

    assert issue.editable_by(ana) is True, "the reporter"
    assert issue.editable_by(support) is True, (
        "a user with the issues.change_issue permission: what does "
        "has_perm('issues.change_issue', issue) return with Django's own backend?"
    )
    assert issue.editable_by(make_user("root", is_superuser=True)) is True
    assert issue.editable_by(make_user("bob")) is False, "logged in isn't enough"
    assert issue.editable_by(make_user("staff", is_staff=True)) is False, \
        "is_staff only lets a user into the admin site; it isn't a permission"
    assert issue.editable_by(AnonymousUser()) is False


def test_g7_logged_in_is_not_the_same_as_allowed(browser, submit, make_user, make_issue,
                                                 project, grant):
    ana = make_user("ana")
    issue = make_issue(title="Login broken", reporter=ana)
    url = f"/issues/{issue.pk}/edit/"

    browser.force_login(make_user("bob"))
    assert browser.get(url).status_code == 403, "Bob is logged in, but it isn't his issue"
    browser.get("/issues/new/")  # any page with a form, for a CSRF token
    token = browser.cookies["csrftoken"].value
    response = browser.post(url, {**issue_data(project, title="Bob was here"),
                                  "csrfmiddlewaretoken": token})
    assert response.status_code == 403
    issue.refresh_from_db()
    assert issue.title == "Login broken"

    browser.force_login(grant(make_user("support"), "issues.change_issue"))
    response = submit(browser, url, issue_data(project, title="Login broken (triaged)"))
    assert response.status_code == 302, "support staff with the permission may edit"
    issue.refresh_from_db()
    assert issue.title == "Login broken (triaged)"
    assert issue.reporter == ana


# G8 ------------------------------------------------------------------------
def test_g8_signup_form_builds_your_user_model():
    from django.contrib.auth import get_user_model

    from accounts.forms import SignupForm

    assert SignupForm._meta.model is get_user_model(), (
        f"SignupForm builds {SignupForm._meta.model.__module__}."
        f"{SignupForm._meta.model.__name__}: which model does its Meta name?"
    )
    form = SignupForm(data={"username": "ana", "email": "ana@example.com",
                            "password1": PASSWORD, "password2": PASSWORD})
    assert form.is_valid(), form.errors
    user = form.save()
    assert isinstance(user, get_user_model())
    assert user.password != PASSWORD and user.check_password(PASSWORD), \
        "store a hash of the password, never the password itself"

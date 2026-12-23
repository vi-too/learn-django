"""Set 05, Part A: log in and out, sign up, IssueForm, create and edit pages.

See README.md for each item.
"""
from datetime import timedelta

import pytest
from django.utils import timezone

pytestmark = pytest.mark.django_db

PASSWORD = "plum-orbit-42-lantern"


def template_names(response):
    return [t.name for t in response.templates]


def days_from_today(n):
    return timezone.localdate() + timedelta(days=n)


def logged_in_user_id(client):
    from django.contrib.auth import SESSION_KEY

    value = client.session.get(SESSION_KEY)
    return int(value) if value is not None else None


def issue_data(project, **overrides):
    """What a browser posts for a filled-in issue form: every value is a string."""
    data = {"title": "Login broken", "description": "", "project": str(project.pk),
            "priority": "2", "due_date": ""}
    data.update(overrides)
    return data


# A1 ------------------------------------------------------------------------

def test_a1_auth_urls_and_settings():
    from django.conf import settings
    from django.shortcuts import resolve_url
    from django.urls import reverse

    assert reverse("login") == "/accounts/login/"
    assert reverse("logout") == "/accounts/logout/"
    assert resolve_url(settings.LOGIN_URL) == "/accounts/login/"
    assert resolve_url(settings.LOGIN_REDIRECT_URL) == "/issues/", "after logging in"
    assert resolve_url(settings.LOGOUT_REDIRECT_URL) == "/", "after logging out"


def test_a1_log_in(browser, submit, make_user):
    ana = make_user("ana", password=PASSWORD)

    page = browser.get("/accounts/login/")
    assert page.status_code == 200
    assert "registration/login.html" in template_names(page)
    assert "base.html" in template_names(page)

    wrong = submit(browser, "/accounts/login/", {"username": "ana", "password": "nope"})
    assert wrong.status_code == 200, "a wrong password shows the form again"
    assert wrong.context["form"].errors
    assert logged_in_user_id(browser) is None

    response = submit(browser, "/accounts/login/", {"username": "ana", "password": PASSWORD})
    assert response.status_code == 302
    assert response["Location"] == "/issues/"
    assert logged_in_user_id(browser) == ana.pk


def test_a1_log_in_keeps_next_but_never_leaves_the_site(browser, submit, make_user, project):
    make_user("ana", password=PASSWORD)
    credentials = {"username": "ana", "password": PASSWORD}

    response = submit(browser, "/accounts/login/?next=/projects/tracker/", credentials)
    assert response["Location"] == "/projects/tracker/", (
        "the ?next= was lost: post the form back to the same URL, or keep next in a "
        "hidden input"
    )

    browser.logout()
    response = submit(browser, "/accounts/login/?next=https://evil.example/", credentials)
    assert response["Location"] == "/issues/", "never redirect to another site after login"


def test_a1_layout_shows_who_is_logged_in(browser, submit, make_user):
    ana = make_user("ana")

    body = browser.get("/issues/").content.decode()
    assert 'href="/accounts/login/"' in body, "link to the login page when logged out"
    assert 'href="/accounts/signup/"' in body, "link to the signup page when logged out"

    browser.force_login(ana)
    body = browser.get("/issues/").content.decode()
    assert "ana" in body, "show the logged-in username"
    assert 'href="/accounts/login/"' not in body
    assert browser.get("/accounts/logout/").status_code == 405, "LogoutView refuses GET"

    response = submit(browser, "/issues/", {}, action="/accounts/logout/")
    assert response.status_code == 302 and response["Location"] == "/"
    assert logged_in_user_id(browser) is None


# A2 ------------------------------------------------------------------------

def test_a2_sign_up(browser, submit, client):
    from django.contrib.auth import get_user_model
    from django.urls import reverse

    assert reverse("signup") == "/accounts/signup/"
    page = browser.get("/accounts/signup/")
    assert page.status_code == 200
    assert "registration/signup.html" in template_names(page)
    assert "base.html" in template_names(page)

    response = submit(browser, "/accounts/signup/", {
        "username": "ana", "email": "ana@example.com",
        "password1": PASSWORD, "password2": PASSWORD,
    })
    assert response.status_code == 302 and response["Location"] == "/issues/"
    ana = get_user_model().objects.get(username="ana")
    assert ana.email == "ana@example.com"
    assert ana.check_password(PASSWORD)
    assert logged_in_user_id(browser) == ana.pk, "log the new user in"
    assert client.put("/accounts/signup/").status_code == 405, "GET and POST only"


@pytest.mark.parametrize("change, field", [
    ({"email": ""}, "email"),
    ({"email": "not-an-email"}, "email"),
    ({"username": "ANA"}, "username"),
    ({"password2": "something-else-9"}, "password2"),
    ({"password1": "123", "password2": "123"}, "password2"),
])
def test_a2_sign_up_rejects_bad_input(browser, submit, make_user, change, field):
    from django.contrib.auth import get_user_model

    make_user("ana")
    data = {"username": "bob", "email": "bob@example.com",
            "password1": PASSWORD, "password2": PASSWORD}
    data.update(change)
    response = submit(browser, "/accounts/signup/", data)
    assert response.status_code == 200, f"{change}: show the form again with errors"
    assert field in response.context["form"].errors, f"{change}: expected an error on {field}"
    assert get_user_model().objects.count() == 1, "no user is created"
    assert logged_in_user_id(browser) is None


# A3 ------------------------------------------------------------------------

def test_a3_issue_form_fields():
    from django import forms

    from issues.forms import IssueForm

    assert issubclass(IssueForm, forms.ModelForm)
    assert set(IssueForm().fields) == {
        "title", "description", "project", "priority", "labels", "due_date",
    }


def test_a3_issue_form_cleans_strings_into_python_values(project, make_label):
    from issues.forms import IssueForm

    bug = make_label("bug")
    data = issue_data(project, priority="3", labels=[str(bug.pk)],
                      due_date=days_from_today(7).isoformat())
    form = IssueForm(data=data)
    assert form.is_valid(), form.errors
    assert form.data["priority"] == "3", "form.data holds what the browser sent: strings"
    cleaned = form.cleaned_data
    assert cleaned["project"] == project
    assert cleaned["priority"] == 3
    assert list(cleaned["labels"]) == [bug]
    assert cleaned["due_date"] == days_from_today(7)


def test_a3_due_date_cant_be_in_the_past(project, make_issue):
    from issues.forms import IssueForm

    form = IssueForm(data=issue_data(project, due_date=days_from_today(-1).isoformat()))
    assert not form.is_valid()
    assert list(form.errors) == ["due_date"], form.errors

    form = IssueForm(data=issue_data(project, due_date=days_from_today(0).isoformat()))
    assert form.is_valid(), f"today is fine: {form.errors}"

    # Editing an issue whose due date has already passed: leaving the date alone is fine...
    late = make_issue(title="Late", due_date=days_from_today(-3))
    data = issue_data(project, title="Late, renamed", due_date=late.due_date.isoformat())
    form = IssueForm(data=data, instance=late)
    assert form.is_valid(), f"the due date didn't change: {form.errors}"
    # ...but moving it to another day in the past isn't.
    data["due_date"] = days_from_today(-2).isoformat()
    assert not IssueForm(data=data, instance=late).is_valid()


def test_a3_no_two_open_issues_with_the_same_title_in_a_project(project, make_issue,
                                                                make_project):
    from issues.forms import IssueForm
    from issues.models import Issue

    existing = make_issue(title="Login broken")
    make_issue(title="Old bug", status=Issue.Status.CLOSED)
    other = make_project("Other")

    form = IssueForm(data=issue_data(project, title="LOGIN broken"))
    assert not form.is_valid()
    assert list(form.errors) == ["title"], f"put the error on the title field: {form.errors}"

    assert IssueForm(data=issue_data(other, title="Login broken")).is_valid(), \
        "another project may use the same title"
    assert IssueForm(data=issue_data(project, title="Old bug")).is_valid(), \
        "a closed issue doesn't block the title"
    form = IssueForm(data=issue_data(project, title="Login broken", priority="3"),
                     instance=existing)
    assert form.is_valid(), f"editing an issue isn't a duplicate of itself: {form.errors}"


# A4 ------------------------------------------------------------------------

def test_a4_create_issue_page(browser, submit, client, make_user, project, make_label):
    from django.urls import reverse

    from issues.forms import IssueForm
    from issues.models import Issue

    assert reverse("issues:create") == "/issues/new/"
    response = browser.get("/issues/new/")
    assert response.status_code == 302
    assert response["Location"] == "/accounts/login/?next=/issues/new/", "log in first"

    ana = make_user("ana")
    browser.force_login(ana)
    page = browser.get("/issues/new/")
    assert page.status_code == 200
    assert "issues/issue_form.html" in template_names(page)
    assert "base.html" in template_names(page)
    assert isinstance(page.context["form"], IssueForm)
    assert not page.context["form"].is_bound, "GET shows an empty form"

    bug = make_label("bug")
    response = submit(browser, "/issues/new/", issue_data(
        project, title="Typo on home page", priority="1", labels=[str(bug.pk)],
        due_date=days_from_today(3).isoformat()))
    issue = Issue.objects.get(title="Typo on home page")
    assert response.status_code == 302 and response["Location"] == issue.get_absolute_url()
    assert issue.reporter == ana
    assert (issue.project, issue.priority, issue.due_date) == (project, 1, days_from_today(3))
    assert list(issue.labels.all()) == [bug]
    assert "Issue created." in browser.get(response["Location"]).content.decode(), \
        "show a success message on the next page"

    response = submit(browser, "/issues/new/", issue_data(project, title=""))
    assert response.status_code == 200, "show the form again, with its errors"
    assert "issues/issue_form.html" in template_names(response)
    assert "title" in response.context["form"].errors
    assert Issue.objects.count() == 1
    client.force_login(ana)
    assert client.put("/issues/new/").status_code == 405, "GET and POST only"


# A5 ------------------------------------------------------------------------

def test_a5_edit_issue_page(browser, submit, client, make_user, make_issue, project):
    from django.urls import reverse

    from issues.models import Issue

    ana = make_user("ana")
    issue = make_issue(title="Login broken", reporter=ana, priority=Issue.Priority.LOW)
    url = f"/issues/{issue.pk}/edit/"
    assert reverse("issues:edit", kwargs={"pk": issue.pk}) == url

    response = browser.get(url)
    assert response.status_code == 302 and response["Location"] == f"/accounts/login/?next={url}"

    browser.force_login(ana)
    assert browser.get(f"/issues/{issue.pk + 1000}/edit/").status_code == 404
    page = browser.get(url)
    assert page.status_code == 200
    assert "issues/issue_form.html" in template_names(page)
    assert page.context["form"].instance == issue
    assert page.context["issue"] == issue
    assert 'value="Login broken"' in page.content.decode(), "the form starts with the current values"

    response = submit(browser, url, issue_data(project, title="Login broken on Safari",
                                               priority="3"))
    assert response.status_code == 302 and response["Location"] == issue.get_absolute_url()
    issue.refresh_from_db()
    assert (issue.title, issue.priority, issue.reporter) == ("Login broken on Safari", 3, ana)
    assert "Issue updated." in browser.get(response["Location"]).content.decode()

    response = submit(browser, url, issue_data(project, title=""))
    assert response.status_code == 200 and "title" in response.context["form"].errors
    client.force_login(ana)
    assert client.put(url).status_code == 405, "GET and POST only"


def test_a5_detail_page_links_to_edit_only_for_those_who_may(client, make_user, make_issue):
    ana, bob = make_user("ana"), make_user("bob")
    issue = make_issue(reporter=ana)
    edit_link = f'href="/issues/{issue.pk}/edit/"'

    response = client.get(issue.get_absolute_url())
    assert response.context["can_edit"] is False
    assert edit_link not in response.content.decode()

    client.force_login(bob)
    response = client.get(issue.get_absolute_url())
    assert response.context["can_edit"] is False
    assert edit_link not in response.content.decode()

    client.force_login(ana)
    response = client.get(issue.get_absolute_url())
    assert response.context["can_edit"] is True
    assert edit_link in response.content.decode()

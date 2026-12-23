# Exercise 05: Forms and auth (about 1 day)

Until now the tracker only showed data. This set lets people in and lets them change things:
log in, log out and sign up, then create and edit issues through forms that validate what
the browser sends. Only the right people can make changes. Forms, validation, CSRF, and "who
may do this?" come up in every Django interview, because each one is a security bug when it's
done wrong.

Items are labelled **A1–A5** (Part A, build it) and **G1–G8** (Part B gotchas). Unfamiliar
terms are in [`docs/glossary.md`](../../docs/glossary.md).

## Run

```bash
cd ~/playground/python/learn-django
docker compose -f tracker/compose.yaml up -d db
.venv/bin/python -m pytest exercises/05_forms_auth -q          # this set
.venv/bin/python -m pytest exercises/05_forms_auth -q -k g7    # one item
.venv/bin/python -m pytest exercises -q                        # all sets: 02–04 must stay green
```

You're done when every test is green, sets 02–04 still pass, **and** `answers.md` has a
short answer for each gotcha. No test reads `answers.md`. Don't edit the test files or
`conftest.py`.

Your code goes in the `accounts` and `issues` apps, in `tracker/templates/`, and in
`config/settings.py` and `config/urls.py`. Two rules from earlier sets still hold: link with
`{% url %}`, never a hard-coded `href="/..."` or `action="/..."` (set 02), and an anonymous
visitor's issue pages stay within set 04's query budgets. Reading `user` and `messages` in
`base.html` costs an anonymous visitor no query, so they're fine.

**Test helpers** in `conftest.py`, on top of set 04's factories:

| Helper | Does |
|---|---|
| `make_user("ana", password="...")` | A user you can log in as. Without `password` the user can't log in, which most tests don't need |
| `client.force_login(user)` | Logs a test client in without a password: Laravel's `actingAs($user)` |
| `browser` | A test client that checks CSRF tokens the way Django checks a real browser's. The plain `client` skips that check: see G6 |
| `submit(client, url, data)` | Does what a browser does: opens `url`, finds the form that posts back to that URL, and posts `data` with the form's hidden fields (the CSRF token, `next`). `action=` picks another form, e.g. the logout form |
| `grant(user, "issues.change_issue")` | Gives the user a permission and returns them re-read |

Password hashing is switched to a fast hasher in these tests. A real hasher takes about
0.3 s per password, on purpose, to slow down attackers.

## Part A: build it

### A1. Log in and log out

- Django ships the views: `path("accounts/", include("django.contrib.auth.urls"))` in
  `config/urls.py` gives you `/accounts/login/` (URL name `login`) and `/accounts/logout/`
  (`logout`), plus password change and reset pages that you don't need yet.
- The login page's template is `registration/login.html`. Put it in `tracker/templates/`.
  It extends `base.html` and shows the `form` it receives.
- Settings, each given as a URL name: `LOGIN_URL` is the login page,
  `LOGIN_REDIRECT_URL` (where you land after logging in) is the issue list, and
  `LOGOUT_REDIRECT_URL` is the home page.
- **`?next=`**: when a page sends you to log in, the login URL carries `?next=/where/you/were/`,
  and you go back there after logging in. The built-in view handles this, as long as your
  form sends `next` back: either leave out `action` (then the form posts to the same URL,
  query string included), or add a hidden `next` input. The view refuses a `next` that
  points to another site.
- **The layout** (`base.html`): when logged out, show links to *Log in* and *Sign up*. When
  logged in, show the username and a *Log out* button. Django's logout view accepts **POST
  only** (a GET gets 405), so the button sits in a small form. `base.html` also shows the
  `messages` (A4).

### A2. Sign up

- `accounts/forms.py`: `SignupForm`, built on Django's `UserCreationForm` (see G8). Its
  fields are `username` and `email`, plus the two password fields that `UserCreationForm`
  adds. `email` is **required**. On the model it's optional.
- `UserCreationForm` already checks that the two passwords match, runs the password
  validators from `AUTH_PASSWORD_VALIDATORS`, rejects a username that differs from an
  existing one only in case, and stores a hash of the password, never the password itself.

| URL | Name | View does | Template | Context |
|---|---|---|---|---|
| `/accounts/signup/` | `signup` | GET and POST only. A valid POST saves the user, logs them in (`login(request, user)`) and redirects to the issue list. An invalid one shows the form again with its errors (status 200) | `registration/signup.html` | `form` |

The view is `signup` in `accounts/views.py`. Route it in `config/urls.py` with no namespace,
like `login`.

### A3. `IssueForm`

In a new `issues/forms.py`:

- `IssueForm`, a `ModelForm` for `Issue` with exactly these fields: `title`, `description`,
  `project`, `priority`, `labels`, `due_date`. Not `reporter`, `assignee`, `status` or
  `votes`: see G1.
- **The due date can't be in the past** (before `timezone.localdate()`). Check it only when
  the date is new or changed, so that someone can still edit an issue that is already
  overdue: `self.changed_data` lists the fields whose value differs from what the form
  started with. The error goes on the `due_date` field. See G3.
- **A project can't have two open issues with the same title**, ignoring case. Closed
  issues don't count ("open" as in your `open()`), and the issue being edited isn't a
  duplicate of itself (`self.instance` is that issue). The error goes on the `title`
  field. This rule needs two fields, so it can't live in a single field's check. See G4.

### A4. Create an issue

| URL | Name | View does | Template | Context |
|---|---|---|---|---|
| `/issues/new/` | `issues:create` | Logged-in users only: an anonymous visitor is sent to the login page with `?next=`. GET and POST only. GET shows an empty form. A valid POST saves the issue with the logged-in user as `reporter`, adds the message `Issue created.` and redirects to the issue's page (G5). An invalid POST shows the form again with its errors (200) | `issues/issue_form.html` | `form` |

### A5. Edit an issue, if you may

- `Issue.editable_by(user)` returns `True` for the issue's reporter and for anyone with the
  `issues.change_issue` permission (support staff; a superuser has every permission). It
  returns `False` for everyone else, including an anonymous visitor and a user who is only
  `is_staff`. This method is the **one** place the rule lives. The view and the detail page
  both ask it. See G7.

| URL | Name | View does | Template | Context |
|---|---|---|---|---|
| `/issues/<pk>/edit/` | `issues:edit` | Logged-in users only, as in A4. Unknown pk → 404. Not `editable_by` → 403. GET shows the form filled in with the issue. A valid POST saves it, adds `Issue updated.` and redirects to the issue's page. An invalid POST shows the form again (200) | `issues/issue_form.html` (the same one) | `form`, `issue` |

- The detail page (`/issues/<pk>/`) gets a `can_edit` context variable, and shows an *Edit*
  link only when it's `True`.

## Hints for the new topics

Each example shows the *shape* of a feature, not the answer. They use the library app from
sets 03 and 04 (books, authors, loans), on purpose.

**Forms and ModelForms** (Laravel's `FormRequest` and `$request->validate()`):
```python
from django import forms

class LoanForm(forms.ModelForm):
    class Meta:
        model = Loan
        fields = ["book", "due"]               # only these fields are read from the POST

    def clean_due(self):                       # one field, after its own checks passed
        due = self.cleaned_data["due"]
        if due.weekday() == 6:
            raise forms.ValidationError("The library is closed on Sundays.")
        return due

    def clean(self):                           # several fields, after every clean_<field>()
        cleaned = super().clean()
        ...
        self.add_error("due", "...")           # attach an error to one field
        return cleaned
```
- `LoanForm()` is an empty (*unbound*) form, and `LoanForm(request.POST)` is a *bound* one.
  `form.is_valid()` runs all the validation. Afterwards, `form.errors` holds the errors and
  `form.cleaned_data` the valid values as Python objects (a `Book`, an `int`, a `date`).
  `form.data` is what the browser sent: strings only, unchecked.
- The order: for each field in turn, its built-in checks (required, type, `max_length`,
  choices), then your `clean_<field>()`. Then `clean()` runs once, then the model's
  unique checks. A field that fails a check leaves `cleaned_data`.
- `form.save()` creates the object, or updates it when you passed `instance=loan`, and links
  its many-to-many fields. `form.save(commit=False)` returns the object **without** saving
  it. `form.instance` is the object the form is building or editing.
- `{{ form }}` in a template renders every field with its label and errors.

**The view** (Laravel's `store()` and `update()`):
```python
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

@login_required                               # ->middleware('auth')
@require_http_methods(["GET", "POST"])
def lend(request):
    if request.method == "POST":
        form = LoanForm(request.POST)
        if form.is_valid():
            loan = form.save()
            messages.success(request, "Loan saved.")   # ->with('status', ...)
            return redirect(loan)             # redirect() accepts a model: get_absolute_url()
    else:
        form = LoanForm()
    return render(request, "library/loan_form.html", {"form": form})
```
```html
<form method="post">                          {# no action: post back to this same URL #}
    {% csrf_token %}
    {{ form }}
    <button type="submit">Save</button>
</form>
{% for message in messages %}<p>{{ message }}</p>{% endfor %}   {# in base.html #}
```

**Who is this?** (authentication):
```python
from django.contrib.auth import login

login(request, user)            # Auth::login($user): stores the user's id in the session
request.user                    # Auth::user(); an AnonymousUser when nobody is logged in
request.user.is_authenticated   # auth()->check()
```
- In templates, `user` is the logged-in user (a context processor adds it to every page).
- `django.contrib.auth.forms` has ready-made forms. `UserCreationForm` is the sign-up form.

**May they do this?** (authorization):
- On `migrate`, Django creates four permissions per model, named
  `<app_label>.<action>_<model>`: `library.add_loan`, `library.change_loan`,
  `library.delete_loan`, `library.view_loan`. Grant them to a user or a group in the admin.
- `user.has_perm("library.change_loan")` returns a `bool`. It's always `True` for an active
  superuser, and `False` for an inactive user or an `AnonymousUser`.
- `is_staff` means "may log in to the admin site". It isn't a permission.
- `from django.core.exceptions import PermissionDenied`, then `raise PermissionDenied`
  gives a 403: Laravel's `abort(403)`.

## Part B: gotchas

Each of these is the "obvious" first attempt, and each has a test that fails for it. In
`answers.md`, write one or two sentences per gotcha: **what goes wrong** with the obvious
version, and **how you would notice it** in production. G6 and G7 ask for one more point
each; their headings in `answers.md` say which.

- **G1: `fields = "__all__"`.** A ModelForm reads every field in `fields` from the POST. The
  page shows only the inputs you rendered, but a POST can carry anything: anyone can add
  `votes=1000` or `status=closed` with the browser's dev tools or `curl`, and the form saves
  it. This bug has a name: *mass assignment*. `exclude = ["reporter"]` leaves the same hole
  for every other field. Laravel: `$fillable` versus `$guarded = []`. Which is safer: a list
  of what's allowed, or a list of what isn't?
- **G2: `save(commit=False)` loses the labels.** `issue = form.save(commit=False)`, then
  `issue.reporter = request.user` and `issue.save()`, saves the issue but not its labels.
  A label link needs the issue's id, and at `commit=False` time there isn't one yet (set 03
  G7). The form keeps the labels for later. What do you call to save them? Could you set the
  reporter without `commit=False` at all?
- **G3: `clean_due_date()` that doesn't return the date.** Whatever `clean_<field>()`
  returns **replaces** the field's value in `cleaned_data`. A check that only raises sets
  the due date to `None`: no error, and the date silently disappears. Also, `self.data` is
  not a shortcut: `self.data["due_date"]` is the string the browser sent (`"2026-12-31"`),
  and comparing it with a `date` raises `TypeError`.
- **G4: `self.cleaned_data["project"]` in `clean()`.** `clean()` runs even when some fields
  failed their own checks, and a field that failed isn't in `cleaned_data`. Post a project
  id that doesn't exist: instead of the form's "Select a valid choice" error, the visitor
  gets a 500 (`KeyError`). How do you read a dict key that may be missing?
- **G5: `render()` after a successful POST.** The page looks right, but the browser's last
  request is still the POST. When the user refreshes, the browser asks "Resubmit the form?",
  and a second, identical issue is created. Redirecting after a successful POST is called
  *Post/Redirect/Get*. Laravel nudges you there (`return redirect()->route(...)`); Django
  leaves it to you.
- **G6: a form without `{% csrf_token %}`.** Django's test client turns the CSRF check off,
  so every test with the plain `client` passes, and in production every POST gets a 403
  (Laravel's tests skip CSRF too). The tempting "fix" is `@csrf_exempt`, which removes the
  protection: then any other website can make a logged-in user's browser post to
  `/issues/new/`. The `browser` fixture checks tokens, like production.
- **G7: `@login_required` isn't permission.** "Logged in" answers *who are you?*
  (authentication). "Allowed" answers *may you do this?* (authorization). With only
  `@login_required` on the edit view, any user can edit any issue by changing the number in
  the URL. The second trap is `has_perm()`'s optional second argument. In `manage.py shell`,
  give a user `issues.change_issue`, then compare `user.has_perm("issues.change_issue")`
  with `user.has_perm("issues.change_issue", issue)`. Read the user from the database again
  after granting: a user object caches its permissions.
- **G8: `UserCreationForm` and your custom User.** `UserCreationForm` is a ModelForm whose
  `Meta` names `django.contrib.auth.models.User`, the model your project replaced with
  `accounts.User` in set 02. Used as it is, it fails with `AttributeError: Manager isn't
  available; 'auth.User' has been swapped for 'accounts.User'`. Where does a ModelForm learn
  its model, and how do you change one setting of the parent's `Meta` but keep the rest?

## Laravel → Django for this set

| Laravel | Django |
|---|---|
| `FormRequest` / `$request->validate([...])` | a `Form` or `ModelForm`, then `form.is_valid()` |
| `$request->validated()` | `form.cleaned_data` (Python values) |
| `$request->input('x')` | `request.POST["x"]` / `form.data` (raw strings, unchecked) |
| `$fillable` / `$guarded` | `Meta.fields` / `Meta.exclude` (G1) |
| a custom rule / an `after()` hook | `clean_<field>()` / `clean()` |
| `@error('title')`, `old('title')` | `{{ form.title.errors }}`; the bound form shows the posted values again |
| `@csrf` | `{% csrf_token %}` |
| `->middleware('auth')` | `@login_required` |
| `Auth::login($user)`, `Auth::user()`, `auth()->check()` | `login(request, user)`, `request.user`, `request.user.is_authenticated` |
| `Hash::make($password)` | `user.set_password(password)` (`UserCreationForm` calls it) |
| Gates and Policies, `$this->authorize('update', $issue)` | `user.has_perm(...)` plus your own per-object rule (`editable_by`) |
| `abort(403)` | `raise PermissionDenied` |
| `redirect()->route(...)->with('status', '...')` | `messages.success(request, "...")`, then `redirect(...)` |
| `actingAs($user)` in tests | `client.force_login(user)` |

## Optional stretch (not graded)

- Render the issue form field by field (`{{ form.title.label_tag }}`, `{{ form.title }}`,
  `{{ form.title.errors }}`) instead of `{{ form }}`.
- Password change and reset: the URLs already came with `django.contrib.auth.urls`. Add
  their templates (`registration/password_change_form.html`, ...). Reset emails go to the
  console.
- A *New issue* link on the project page that picks the project for you:
  `IssueForm(initial={"project": project})`.
- A `Support` group that holds `issues.change_issue`, created in a data migration.

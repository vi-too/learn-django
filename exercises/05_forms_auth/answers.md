# Set 05 gotchas: your answers

For each gotcha, write one or two sentences: **what goes wrong** with the obvious version, and
**how you would notice it** in production. Your own words; no test reads this file.

## G1 `fields = "__all__"`


## G2 `save(commit=False)` loses the labels


## G3 `clean_due_date()` that doesn't return the date


## G4 `self.cleaned_data["project"]` in `clean()`


## G5 `render()` after a successful POST


## G6 A form without `{% csrf_token %}` (include why Django's logout accepts only POST)


## G7 `@login_required` isn't permission (include what `has_perm(perm, issue)` returns, and why)


## G8 `UserCreationForm` and your custom User


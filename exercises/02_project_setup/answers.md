# Set 02 gotchas: your answers

For each gotcha, write one or two sentences: **what goes wrong** with the obvious version, and
**how you would notice it** in production. Your own words; no test reads this file.

## G1 `DEBUG` from the environment

Environment variables are strings, so `bool(os.environ["DEBUG"])` is `True` for any non-empty value, including `"False"` or `"0"`. You'd notice when a 404 or 500 page in production shows a full traceback and settings instead of the generic error page.

## G2 `SECRET_KEY` fallback

A hardcoded fallback key ends up in the repo, so anyone with the source can forge sessions and signed tokens. Worse, a missing env var fails silently and production runs on the public key; you'd only notice by auditing the source or settings. Fail loudly instead when the variable is unset.

## G3 Custom User after the first migrate

Switching `AUTH_USER_MODEL` after `migrate` has run leaves `admin` migrations applied against the old `auth.User`, so Django raises `InconsistentMigrationHistory`. In production, the same error appears on deploy's `migrate`, and fixing it means hand-editing migration history or recreating the database.

## G4 Unpinned Postgres image

`postgres:latest` can pull a new major version whose on-disk data format is incompatible, so the container refuses to start on the existing volume. In production, the database won't come up after a redeploy or pull and the app can't connect. Pin an explicit major version, e.g. `postgres:16`.

## G5 Trailing slashes and `APPEND_SLASH`

With `APPEND_SLASH`, a request to `/items` is redirected (301) to `/items/`. With `APPEND_SLASH=False`, a GET request to `/items` returns a 404 response. In production, a POST to `/items` is redirected (301) to `/items/` resulting in the body getting dropped. It is harder to detect this behavior in production since it does not return an error, unlike in the local environment with `DEBUG=True` which returns a 500 RuntimeError. Checking the logs for a redirect POST request is a way to detect this behavior.

## G6 Template namespacing

Django merges all apps' `templates/` dirs into one namespace, so `templates/index.html` in two apps collide and the first app in `INSTALLED_APPS` wins. You'd see one app rendering another app's page. Put templates under `app_name/templates/app_name/` and refer to `app_name/index.html`.

## G7 Custom 404 page

Custom `404.html` is only used when `DEBUG=False`; with `DEBUG=True` you get the technical 404 page, so it looks untested locally. Also, if the template needs context or extends a base that uses context processors, a broken 404 or 500 page can itself error. You'd notice by testing with `DEBUG=False` and seeing the default Django page, or a blank or broken error page.

## G8 `|safe` and autoescaping

`|safe` (or `mark_safe`) turns off autoescaping, so user-supplied text containing `<script>` is rendered as live HTML, which is an XSS hole. You'd notice injected markup or scripts executing on the page, or user content breaking the layout. Only mark content as safe if you generated or sanitized it yourself.

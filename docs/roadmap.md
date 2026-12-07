# 4-week Django roadmap (aimed at a junior/mid backend job)

Every set includes test-driven exercises and a **gotchas** part. Each set builds on the
previous one, and from set 02 onward the sets grow one portfolio project (a small "issue
tracker" API).

| Week | Set | Topics | Gotchas preview |
|---|---|---|---|
| 1 | 01 Python gaps | decorators, @property, @classmethod, super(), context managers | mutable defaults, late binding, shallow copy |
| 1 | 02 Project setup | Docker Compose + Postgres, settings via env vars, apps, URLconf, function views, templates | custom User model *before the first migrate*, `DEBUG`/`ALLOWED_HOSTS`, `APPEND_SLASH` |
| 1 | 03 Models & ORM | fields, FKs/M2M, migrations, QuerySet API, `__str__`, Meta, admin | QuerySets are lazy, `null=True` vs `blank=True`, `on_delete`, `default=timezone.now` |
| 2 | 04 ORM in depth | N+1 queries, `select_related`/`prefetch_related`, F/Q, annotate/aggregate, `transaction.atomic`, `select_for_update` | `.update()` skips `save()`/signals, race conditions, `get()` exceptions |
| 2 | 05 Forms & auth | Forms/ModelForms, validation, CSRF, login/logout, permissions | `cleaned_data` vs `data`, `commit=False`, mass assignment |
| 3 | 06 Testing | pytest-django, factory_boy, the test client, `assertNumQueries`, mocking, coverage | `TestCase` vs `TransactionTestCase`, `on_commit` in tests, time-dependent tests |
| 3 | 07 DRF | serializers, ViewSets, routers, authentication, pagination, filtering, throttling | nested writes, `read_only_fields`, N+1 problems in serializers |
| 4 | 08 Class-based views, signals, middleware | CBV method resolution order, mixins, signals (and when not to use them), custom middleware | signals firing in bulk operations, MRO surprises |
| 4 | 09 Production | caching, Celery basics, static/media files, gunicorn, logging, security settings | pickling model instances into tasks, timezone-aware datetimes |
| 4 | 10 Capstone + interview prep | finish and deploy the project, README, common interview questions | none |

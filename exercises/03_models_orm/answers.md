# Set 03 gotchas: your answers

For each gotcha, write one or two sentences: **what goes wrong** with the obvious version, and
**how you would notice it** in production. Your own words; no test reads this file.

## G1 `default=timezone.now()`

Calling `timezone.now()` captures the datetime when the module is imported, not when a new model is instantiated. You may notice that the `created_at` column in the `issues` table contains several identical values. `auto_now_add=True` sets the attribute value to the current timestamp on the first `save()`, ignoring any value you passed. `default` is only used when the attribute value is unset.

## G2 `null=True` vs `blank=True`

Using `description = models.TextField(null=True)` allows two representations for an empty value: `NULL` and `""`. Consequently, the `filter(description="")` query excludes records where description is NULL. You will see an error for the `description` field when you attempt to save the form on the admin screen because the field is required(`blank=True` is missing) even though you set `null=True` . Use `blank=True` to allow only representation for an empty value for a text field. For the `assignee` field, you must pair `blank=True` with `null=True` to avoid `IntegrityError` database error.


## G3 `on_delete` (include what `sqlmigrate` shows)

Applying `CASCADE` indiscriminately can silently delete all associated objects, which may not be the desired behavior for the reporter_id foreign key. The `ON DELETE CASCADE` constraint will not appear in the `sqlmigrate` output because the model uses `models.CASCADE`. This is because Django performs the deletion of related objects by itself. Deleting a user lists the assigned and reported issues by that user on the deletion confirmation list page. Deleting a user directly in the database is not permitted because the operation violates foreign key constraint of `assignee_id` on table `issues_issue`.

## G4 `filter()` returns a new QuerySet

The `filter()` method does not mutate the instance. Instead, it returns a new instance. Therefore, you must assign its result to retain the additional `WHERE` clause. Searching for issues returns all records, even when arguments are provided that should filter the result set.

## G5 `len(qs)` and `if qs:`

Fetching all the records to count them or check whether any records exist is inefficient because it consumes unnecessary memory. On a server with limited memory, the worker process crashes with an out-of-memory (OOM) error.

## G6 Duplicate rows from a join

When joining the many side of a relationship, the query can return duplicate rows from the main table. A project may appear more than once in a list page and the count will be greater than the number of distinct projects in the result set.

## G7 Many-to-many before the row exists

The `Issue.objects.create(..., labels=[...])` causes `TypeEror` because direct assignment to the forward side of a many-to-many set is prohibited. Calling `labels.add()` before `save()` throws `ValueError` because the operation requires the `pk` of both Issue and Label models. You would see it in the first test or request that creates an issue.

## G8 `related_name`

Having two or more foreign key attribute with the same related model will cause naming conflict. Django automatically creates a reverse accessor for each foreign key relationship(.e.g `issue_set`). Running `python manage.py check` will raise `django.core.management.base.SystemCheckError` during the system check stage and marks `fields.E304` for each offending attributes.

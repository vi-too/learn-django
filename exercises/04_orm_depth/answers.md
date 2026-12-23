# Set 04 gotchas: your answers

For each gotcha, write one or two sentences: **what goes wrong** with the obvious version, and
**how you would notice it** in production. Your own words; no test reads this file.

## G1 N+1 queries

Accessing a relation per row costs one extra query per row. For example, when loading 50 issues with their projects runs 51 queries: one for the list and one per project. Django loads a relation in one of two ways:
* JOIN (using `select_related`, included in the main query)
    * `ForeignKey`
    * `OneToOneField`
* A second query (using `prefetch_related`, executes another query)
    * `ManyToManyField`
    * Reverse Foreign Key
    * Generic Relations

In production the page time increases as the number of rows grows. You would also notice identical queries in the SQL panel of the debug toolbar.

## G2 `issue.votes += 1; issue.save()`

A vote is lost when two requests read the same vote count before save. For example, if two requests upvote the same issue with 2 votes simultaneously, both save 3, and the stored total is 3 instead of 4. Laravel's `$issue->increment()` does not have this problem because the expression (`UPDATE issues SET votes = votes + 1 WHERE id = …`) is executed on the database. In production, a popular issue may show fewer votes than the actual logged votes.

## G3 `.update()` skips `save()`

The `.update()` never calls `save()`. Consequently, `auto_now` never runs, which skips timestamp update. In production, the `updated_at` field remains unchanged after the `.update()` call.

## G4 `get()` in a view

The view returns a 500 response when an unhandled `Project.objects.get()` call throws `Project.DoesNotExist`. In production, this shows up as 500s in the error tracker or to the visitor for mistyped or old URLs.

## G5 `filter()` before `annotate()`

For example: `filter()` before `annotate()` removes every project with no open issues because `WHERE` runs before `GROUP BY`. To cleanly filter rows for aggregation, use the `FILTER` clause. In production projects with no open issues are excluded in the result set.

## G6 Two `Count`s multiply (include what the fix costs)

Both aggregates come out wrong because a user with 3 reported issues and 2 assigned issues gets 3 x 2 joined rows. The cost of passing `distinct=True` to `Count` is that the database must eliminate duplicate rows by pk from both table joins (6 rows in the example) before calculating the count. In production, you would see inflated aggregates for both reported and assigned issues.

## G7 `Sum` of no rows

The `Sum` aggregate function returns `None`  when no rows are available. Using this value in an arithmetic operation raises a `TypeError`. The defect can be fixed by passing `default=0` to `Sum`. In production, the visitor will see a None text for the `votes` field for a project that has no issues.

## G8 "Check, then assign" without a lock (include why the lock needs a transaction)

The last save wins when two agents read the same "issue" and both assign it. The database skips locked rows when passing `skip_locked=True` to `select_for_update`. Otherwise, the database waits and a worker process is held during this period. Wrapping `select_for_update` with transaction releases the lock at the end of the transaction; Django raises `django.db.transaction.TransactionManagementError` when calling `select_for_update` outside of a transaction. In production, you would notice the response times go up. Eventually, no workers can handle requests.

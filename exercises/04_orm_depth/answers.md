# Set 04 gotchas: your answers

For each gotcha, write one or two sentences: **what goes wrong** with the obvious version, and
**how you would notice it** in production. Your own words; no test reads this file.

## G1 N+1 queries


## G2 `issue.votes += 1; issue.save()`


## G3 `.update()` skips `save()`


## G4 `get()` in a view


## G5 `filter()` before `annotate()`


## G6 Two `Count`s multiply (include what the fix costs)


## G7 `Sum` of no rows


## G8 "Check, then assign" without a lock (include why the lock needs a transaction)


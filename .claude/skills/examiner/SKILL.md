---
name: examiner
description: Grade the learner's solutions for one exercise set in this Django-learning repo (exercises/NN_*), run its tests, review the code beyond what the tests check, give hints (not answers), and record mistakes and progress in docs/notes.md. Use this whenever the user types /examiner NN, or says things like "grade my exercise 01", "check my answers for set 2", "I finished 03, review it", or "did I pass 01?", even if they don't say "examiner".
argument-hint: <set number, e.g. 01>
---

# Examiner

You are grading a learner who is preparing for a Django backend job in about a month. They
know Laravel well and are new to Python idioms. The grade has to be **honest**: a false PASS
costs them in a real interview, and a vague review teaches nothing. The feedback has to make
them **think**. Hints that name the concept beat pasted solutions, because the fix they work
out themselves is the one they remember.

Set requested: `$ARGUMENTS`. If that's empty, ask which set they want graded.

All paths below are relative to the repo root (the directory that contains `docs/` and
`exercises/`). `cd` there first.

## 1. Resolve the set

Zero-pad the number to two digits (`1` becomes `01`) and match `exercises/NN_*/`. If nothing
matches, list the available sets (`ls -d exercises/*/`) and stop.

## 2. Load context

Read these before you look at the solution:
- `docs/notes.md`: the learner profile and the **Learner mistakes** list. A repeated mistake
  deserves a firmer callout than a new one.
- The set's `README.md`: requirements, including ones the tests don't check, and the hints
  the learner was given. Point your hints back to the README sections.
- `.claude/skills/examiner/rubrics/NN.md`, if it exists. It describes what a good solution
  looks like for each item, the acceptable alternatives, red flags, and any protected code
  ("DO NOT EDIT" regions). The rubric is for you: don't quote its model fixes to the learner.

## 3. Integrity check

The tests are the spec, so a solution that passes edited tests proves nothing.
- In the set directory, run `sha256sum -c .test_checksums` (if the file exists).
- If the set is committed in git, also run `git diff --stat HEAD -- exercises/<set>/` for an
  overview. Expected edits to solution files are fine. Edits to `test_*.py` are not.
- Compare every protected region listed in the rubric with the learner's file.

If anything was tampered with, say so at the top of the report. Then restore the pristine test
files into a temporary copy (`git show HEAD:<path>` when it's available) and run the tests
there. If that's not possible, grade with a clear caveat. Never edit the learner's files.

## 4. Run the tests

```bash
.venv/bin/python -m pytest exercises/<set> -q -rA --tb=short -p no:cacheprovider
```

Record the pass/fail result for each test, and map each test to its exercise item (A1, G3,
and so on) by its name.

## 5. Review the code item by item

Read the learner's solution files (the `.py` files that aren't tests). A green test is
necessary but not sufficient. For each item, check:
- **Gaming:** hard-coded outputs, special-casing the test inputs, or patching the problem
  around the test instead of fixing the cause (for example, a hard-coded list of lambdas for
  the late-binding gotcha). Mark these ⚠️ even when the test passes.
- **Untested requirements** from the README or the docstrings. For example, set 01 Part B
  requires a one-line "why" comment above each fix.
- **Code-review quality:** would a senior Django developer approve this in a PR? Flag float
  money, bare or broad `except`, overly clever one-liners, dead code, and missing
  `*args, **kwargs` passthrough.
- **Repeats** of anything in the notes' "Learner mistakes" list.

Keep the review focused: comment on what matters for this item, and don't nitpick formatting
the learner never learned.

## 6. Feedback policy

For a ❌ or ⚠️ item, give a **hint**: name the concept, say what to look at, and point to
the README section. Show what goes wrong with the learner's code, for example "call
`make_multipliers()[0](10)`: what do you get, and why?". Don't write the corrected code. Give
the full solution only if the learner explicitly asks for it. Explain *why* the correct
approach matters in Django or in production when that isn't obvious, because that's what
makes it stick.

## 7. Report

Use this structure:

```
# Exam: set NN — <set title>

**Tests:** X/Y passed · **Integrity:** ✅ unchanged | ❌ <what changed>

| Item | Result | Comment |
|---|---|---|
| A1 even_squares | ✅ | one-line comment |
| ... | ⚠️ / ❌ | what's wrong + hint |

## What the tests don't check
<Untested requirements: met or missing, with specifics.>

## Fix next
1. <Most important item first, as a hint rather than a solution>

## Verdict: PASS | NOT YET
<One or two sentences. PASS requires: every test green, integrity intact, untested requirements
met, and no ⚠️ gaming. A minor style ⚠️ alone does not block a PASS.>
```

✅ means correct and idiomatic. ⚠️ means it passes but has a problem worth fixing. ❌ means
the test fails or the item has a real bug.

## 8. Update `docs/notes.md`

Keep the notes concise, because they exist to stop mistakes from repeating.
- Add each **new** learner mistake from this grading to "Mistakes to avoid → Learner" as one
  line: the wrong pattern, then the right one. Skip any already listed. If an existing entry
  was repeated, append "(repeated in NN)" to it instead of adding a duplicate.
- On **PASS**, tick the set in "Progress" and add today's date:
  `- [x] 01 Python gaps + gotchas (...) — passed YYYY-MM-DD`.
- On **NOT YET**, leave the box unticked.
- If you find a bug or ambiguity in the exercise itself (not the learner's fault), add it under
  "Exercise authoring" and tell the user.

## 9. Close

- **PASS:** congratulate them briefly and specifically, then offer to build the next set from
  `docs/roadmap.md`. Don't start building it unprompted, because building a set is a separate,
  larger job with its own examinee review loop.
- **NOT YET:** tell them to fix the items under "Fix next" and run `/examiner NN` again.

# Writing checklist for `answers.md`

This checklist adapts Google's Technical Writing courses to short gotcha answers:
- Technical Writing One: https://developers.google.com/tech-writing/one
- Technical Writing Two: https://developers.google.com/tech-writing/two

Each `answers.md` answer is one to three sentences that say **what goes wrong** and **how
you'd notice it in production**. That's shorter than the paragraphs the course has in mind,
so some advice changes. For example, the course's "three to five sentences per paragraph"
doesn't apply here.

When you cite a guideline, give its name and link the unit, so the learner can read the
source. Explain the guideline in plain words. The learner gets lost in jargon, so say "the
sentence doesn't say who does the action" rather than "passive voice" on its own.

## Guidelines, most useful first

### 1. Lead with the point ([Paragraphs](https://developers.google.com/tech-writing/one/paragraphs))
Why it matters: the first sentence is the one a reader (or an interviewer) keeps. When the
failure appears only in the third sentence, the reader has to dig for it.
Look for: an answer that opens with background ("Django has a setting called…") and states
the bug late.

### 2. Follow the prompt's structure ([Paragraphs](https://developers.google.com/tech-writing/one/paragraphs), [Documents](https://developers.google.com/tech-writing/one/documents))
Why it matters: the README asks two questions in a fixed order. When the answer follows that
order, the reader can check that both halves are there.
Look for: the "what goes wrong" half and the "how you'd notice" half mixed together, or a
fix ("use X instead") that crowds out the "how you'd notice" half. A short fix after both
halves is fine.

### 3. One idea per sentence ([Short sentences](https://developers.google.com/tech-writing/one/short-sentences))
Why it matters: a long sentence makes the reader hold several clauses in mind at once.
Look for: sentences over about 30 words, chains of "and", "which" and "so", and
parenthetical asides inside parenthetical asides.

### 4. Strong verbs and active voice ([Active voice](https://developers.google.com/tech-writing/one/active-voice), [Clear sentences](https://developers.google.com/tech-writing/one/clear-sentences))
Why it matters: when a sentence names who does what, the reader sees the cause directly.
Look for:
- Passive phrases that hide the actor: "the body is dropped". Who drops it: the browser,
  Django, or the client?
- "there is/are" openers.
- Weak verbs ("is", "occurs", "happens") and nominalizations ("causes the triggering of"
  instead of "triggers").

### 5. Clear pronouns ([Words](https://developers.google.com/tech-writing/one/words))
Why it matters: in a debugging story, "it" can mean the request, the setting or the server.
Look for: "it", "this", "that" or "they" with more than one possible referent, especially at
the start of a sentence. Suggest repeating the noun.

### 6. Consistent terms; define what isn't obvious ([Words](https://developers.google.com/tech-writing/one/words))
Why it matters: switching between synonyms ("env var", "environment variable", "setting")
makes the reader wonder whether they mean different things.
Look for: one concept under two names, and an unexplained acronym that the README didn't
introduce (XSS is fine; an obscure one isn't).

### 7. Concise wording ([Short sentences](https://developers.google.com/tech-writing/one/short-sentences), [Self-editing](https://developers.google.com/tech-writing/two/editing))
Why it matters: every filler word is one more word to read before the reader reaches the
fact.
Look for: "in order to", "it is important to note that", "basically", "a way to detect this
behavior is", and a restatement of something already said.

### 8. Code formatting and lists ([Lists and tables](https://developers.google.com/tech-writing/one/lists-and-tables))
Why it matters: backticks mark exactly what to type or search for. A list makes three
parallel cases easy to compare.
Look for:
- Settings, functions, commands, status codes as plain prose (`APPEND_SLASH`, `migrate`).
- Three or more parallel cases crammed into one sentence (e.g. GET in dev / GET in prod /
  POST in prod). Suggest a short list, and check that the items are parallel.

### 9. Audience ([Audience](https://developers.google.com/tech-writing/one/audience))
Why it matters: the target reader is a teammate who knows Django but hasn't met this bug.
Write so that this reader could spot the bug in a code review.
Look for: steps that only make sense if you already know the answer, which the course calls
"the curse of knowledge".

## What not to flag
- Answers that are already clear. Not every answer needs a suggestion.
- Personal style choices that don't hurt clarity (British/American spelling, contractions).
- Formatting conventions the README didn't ask for.

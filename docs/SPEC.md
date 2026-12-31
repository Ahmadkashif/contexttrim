# contexttrim: spec

**User:** a developer whose app sends search results to an AI and who wants to send less.

**Core idea:** score every sentence for the question, keep the best ones that fit a set length, and show how often the needed ones survive.

## Criteria

1. `trim` never goes over the length asked for, headings included, and never changes wording or order.
2. It can keep a needed sentence that shares almost no words with the question.
3. It warns when nothing matches, when nothing fits, and when question words were lost.
4. `measure` shows survival at each length on the user's own questions, next to word search, and gives a safe length only when there are enough questions.
5. It is measured on real questions with marked sentences, against the strongest simple method found, on parts set aside and scored once.
6. One of the test sets is never used for fitting, and any set where it does not beat word search is named.
7. `demo` works offline and writes one self-contained page. No dataset text is in the repo.

## Out of scope

Calling an AI, rewriting or summing up text, searching for pages, counting tokens, and trimming tables or code.

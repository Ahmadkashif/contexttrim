# contexttrim

When an AI answers from pages that a search returned, most of the text it reads has nothing to do with the question, and you pay for all of it. contexttrim shortens the pages to a length you set and tries to keep every sentence the answer needs.

![The demo page](demo/screenshot.png)

## Quick start

```sh
uv run contexttrim demo                 # offline, writes demo/index.html
uv run contexttrim trim examples/pages.json -q "How long do I have to return the Fennel lamp, and who pays the postage?" --words 110
uv run contexttrim trim examples/pages.json -q "..." --keep 0.3 --why
uv run contexttrim measure examples/questions.jsonl
uv run pytest
```

From Python:

```python
from contexttrim import trim
short = trim("How long is the warranty?", [{"title": "Warranty", "sentences": ["...", "..."]}], max_words=300)
```

- `trim` takes a JSON list of pages with `title` and `text`. It never changes wording or order, and never goes over the length. `--why` shows every sentence, kept or cut, with its score.
- `measure` finds a safe length for **your** pages. Give it questions, pages and the quotes that must survive. It shows how often they do at each length, for contexttrim and for plain word search. **Do this before you rely on it**, for the reason given below.

## How it works

1. Pages are cut into sentences.
2. Each sentence gets 25 numbers: how many of the question's rarer words it holds, how well its page fits, whether its heading is named by a good sentence on another page, and so on. Rare means rare in the pages you gave, so there is no stored word list.
3. 100 small decision trees turn the numbers into a score. They are plain JSON, 45 KB.
4. The best sentences are taken until the length is full, then put back in their first order.

No language model is used. There are no dependencies, and nothing leaves your computer. It took about 6 ms for ten short pages and 30 ms for a research paper on the author's machine.

## Measured results

In three public datasets, people marked the sentences each answer needs. The table shows how often **all** of them survived when 30% of the words were kept. "Word search" is the strongest simple method we found: BM25 on the sentence and its heading, mixed with BM25 on the whole page.

| Questions | contexttrim | word search | first words |
|---|---|---|---|
| HotpotQA: several sentences needed, ten Wikipedia pages (1,304) | **91.7%** | 67.3% | 7.7% |
| Qasper: research papers (1,245 questions, 405 papers) | 72.9% | 71.0% | 26.0% |
| SQuAD: one sentence needed, 20 paragraphs (1,618) | 98.0% | 98.4% | 34.3% |

- **It helps when the answer is spread over several pages.** On HotpotQA it leads by 24.4 points (95% range 21.8 to 26.9). Word search needs about 70% of the words to do as well as contexttrim does with 30%.
- **On research papers the lead is small**, 1.9 points (0.2 to 3.9).
- **When one sentence is enough, use word search.** contexttrim was no better, and may be a little worse (-1.0 to +0.2 points). `--method search` gives you word search.
- **It learns habits from the data it was fitted on.** Fitted on HotpotQA alone it scored 92.5% there, but only 51.5% on research papers, far below word search. That is why it is fitted on both, and why you should run `measure` on your own pages.

| Share of words kept | 10% | 20% | 30% | 50% | 80% |
|---|---|---|---|---|---|
| HotpotQA, contexttrim | 55.4% | 84.8% | 91.7% | 97.9% | 99.9% |
| HotpotQA, word search | 24.9% | 54.4% | 67.3% | 83.6% | 93.9% |
| Qasper, contexttrim | 47.3% | 64.3% | 72.9% | 85.8% | 95.7% |
| Qasper, word search | 44.3% | 60.3% | 71.0% | 83.6% | 95.1% |

### How it was tested

- The trees were fitted on 5,000 HotpotQA questions and 1,915 Qasper questions. Choices were made on 1,500 and 817 others. The questions in the table were scored once, after everything was frozen. SQuAD was never used for fitting or choosing.
- Only HotpotQA's questions marked "hard" were used, from its training file. An earlier rough version was tried on HotpotQA's development file, which is not used here.
- Qasper is split by paper, as its authors did. HotpotQA is split by question, so one Wikipedia page can appear in both parts.
- If several people marked different sentences for a question, one full set must survive. Qasper questions that need a table or figure, or have no answer, are left out. So are 29 marked answers that could not be matched to the text.
- For SQuAD, 15% of the development questions were drawn at random, each with 20 neighbouring paragraphs.
- Ranges come from drawing whole papers, articles or questions again 1,000 times.

To repeat it, put the files listed in [DATA_LICENSES.md](DATA_LICENSES.md) in `data/`, then run `scripts/prepare.py`, `scripts/fit.py`, `scripts/fit.py --only hotpot` and `scripts/final.py final`.

## Limits

- It checks that the evidence survives. It does not test whether an AI then answers better.
- It has not been tested on a company's own help pages, on chat, on code or on tables. The demo's shop is made up.
- It matches words. A sentence that says the same thing in other words can be cut, and a page that shares many words with the question can push the right one out.
- The word stems, short forms and small-word list are English. Text with no spaces between words, such as Japanese, counts as very few words.
- Length is in words, not tokens.
- A cut can take away the sentence that says "it" is what. Read some results before you trust a length.

## Data

HotpotQA and SQuAD (CC BY-SA 4.0) and Qasper (CC BY 4.0). None of their text is in this repo, only fitted trees and scores. See [DATA_LICENSES.md](DATA_LICENSES.md). Code is MIT.

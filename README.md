# t12-mapper

A small sketch of one problem: operators send monthly financials in their own formats, and an asset manager needs them on one chart of accounts, with every number traceable to where it came from.

- **Inputs:** a GL export (CSV) and the text of a PDF owner report. Both are made up.
- **Mapping order:** the operator's own mapping, set once at onboarding as a config file (`operators/*.json`), then shared rules (`rules.json`), then a review queue. Lines it can't place are never guessed into the numbers.
- **Source on every number:** file and row, or page and line.
- **Tie-out:** the run fails unless the mapped NOI equals the NOI the operator reported. Mapping the $64,000 roof replacement as repairs makes it fail by exactly $64,000 (see the tests).

Where an LLM fits: suggesting a mapping for a line no rule knows. The suggestion would land in the review queue with its source, and the tie-out still has to pass, so a wrong suggestion can't change the numbers quietly. This sketch leaves that step out so the results are reproducible.

```
python3 t12map.py        # prints each mapped line with its source, and the NOI tie-out
python3 -m pytest -q
```

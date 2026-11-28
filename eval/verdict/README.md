# eval/verdict: human verdict labels

24 project ideas with student profiles (`ideas.json`, drafted by AI, with no expected verdicts) for tuning and
measuring the verdict engine. **Never used to train the scoring model.**

**The labels must come from the two members. No AI writes, suggests or checks a verdict.**

## For each member (about an hour)
1. Open only your own sheet: `sheets/Abdullah-SE-bit.csv` or `sheets/Demidoga.csv` (a spreadsheet program works).
2. Do not open the other sheet, and do not run these ideas through the system.
3. For every row, as that student would face it, type one value in `your_verdict`:
   `GO`, `PIVOT`, `NO-GO` or `INSUFFICIENT_EVIDENCE`, and today's date in `date`. `note` is optional.
4. Save as CSV and run `python eval/verdict/labelling.py check`.

## Together, after both sheets are full
1. `python eval/verdict/labelling.py resolve-sheet` creates `sheets/resolve.csv` showing both verdicts.
2. Discuss each row; fill `resolved_verdict` and `case_type` (`clear_go`, `clear_no_go`, `borderline`,
   `thin_evidence`).
3. `python eval/verdict/labelling.py build` writes `labels.jsonl` and says whether each case type has at least 6
   items. If one is short, add ideas and label them the same way.

Tests (local; CI does not run this directory): `python -m pytest eval/verdict -q`.

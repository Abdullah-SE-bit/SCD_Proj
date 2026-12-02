# Contribution table

DEMO EDIT for a screenshot of a merge conflict: this line is changed on both sides. **Not signed.** Roll numbers,
hours and signatures are the members' to fill in by hand; nothing below was invented for them.
Template from Guide 11.2, filled from the real history on 2026-12-02 (`origin/dev`). Roll numbers, hours and
signatures were entered by the members themselves on 2026-12-02; AI did not write them.

How the figures were taken (run from the repository root):

```
git shortlog -sn --no-merges origin/dev
git log origin/dev --no-merges --format=%an --shortstat      # lines added and removed per author
python harness/verification/scd.py gh -- pr list --state merged --limit 400 --json author,baseRefName
```

Who wrote the work: two Claude Code sessions, one per member's GitHub account and git identity, wrote the code,
documents and records and opened the pull requests; the AI-usage log (`AIUsageLog.md`) lists them. The commit counts
below therefore count commits made under each account, not hours a member typed. The members decided, ran the Colab
training, typed the human labels (evaluation rows and the 24 verdict ideas) and approve the promotions into `main`.
The Phase 0 foundation was written by AI and is not counted as manual work by either member.

| Area | Member 1: Abdullah Adnan, roll no. ____ | Member 2: Asad Ahmed, roll no. ____ |
|---|---|---|
| Account | `Abdullah-SE-bit` | `Demidoga` |
| Non-merge commits on `dev` | 155 (51.7 %) | 145 (48.3 %) |
| Lines added / removed in them | 47,600 / 1,717 | 37,833 / 1,655 |
| Merged pull requests authored | 57 into `dev`, 4 into `main` | 58 into `dev`, 1 into `main` |
| Modules owned (TaskOwnership, proposed D-08) | M2, M3, M4, M5, M8, M10, M10t, M11, M12, M13, M14 | M1, M2, M3, M6, M6i, M7, M9, M10t, M11, M13, M14 |
| Pull requests reviewed | Pull requests into `dev` are merged without review (project rule). Into `main`: see the GitHub review list. | Same |
| Approximate hours | DEMO 5 | DEMO 5 |
| Signature | ____ | ____ |
| Area                                         | Member 1: Abdullah Adnan, roll no. 24I-3020                                                                     | Member 2: Asad Ahmad, roll no. 24I-3057          |
| -------------------------------------------- | --------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| Account                                      | `Abdullah-SE-bit`                                                                                             | `Demidoga`                                     |
| Non-merge commits on `dev`                 | 155 (51.7 %)                                                                                                    | 145 (48.3 %)                                     |
| Lines added / removed in them                | 47,600 / 1,717                                                                                                  | 37,833 / 1,655                                   |
| Merged pull requests authored                | 57 into `dev`, 4 into `main`                                                                                | 58 into `dev`, 1 into `main`                 |
| Modules owned (TaskOwnership, proposed D-08) | M2, M3, M4, M5, M8, M10, M10t, M11, M12, M13, M14                                                               | M1, M2, M3, M6, M6i, M7, M9, M10t, M11, M13, M14 |
| Pull requests reviewed                       | Pull requests into `dev` are merged without review (project rule). Into `main`: see the GitHub review list. | Same                                             |
| Approximate hours                            | 20                                                                                                              | 20                                               |
| Signature                                    | Abdullah                                                                                                        | Asad                                             |

Notes for the reader:

- The planned split was 65 % / 35 %; the real split on `dev` is 52 % / 48 %, because the two sessions took tasks as
  they became unblocked, not as the ownership table assigned them. That table is a plan, not a record; the registry's
  status files and `git log` are the record.
- `Abdullah-SE-bit` and `Demidoga` are the GitHub accounts of Abdullah Adnan and Asad Ahmad (the git author name of that account reads "Asad Ahmed"). Each member must be able to
  explain every module in the viva (COL-003); see `VivaNotes.md`.
- Commit counts and line counts measure activity, not quality or effort, and they include generated records.

Title: The starting verdict values are kept after tuning

Status: Proposed by Claude Code in P09.02. Accepted by Abdullah Adnan (account Abdullah-SE-bit) in chat on 2026-12-02;
awaiting Asad Ahmad (account Demidoga).

Context: TUN-004 asks to tune T_go, T_no, the floor and the weights on the human labels and to report GO on a human
NO-GO separately; TUN-005 asks for the final values in the ConfigMap, both matrices, and no overfitting. The data are
24 jointly labelled ideas (DDR-003) and two real evaluation runs on them. Tuning was replayed offline on the recorded
scores (P09.02-matrices.py, 497 combinations of T_go, T_no and floor; each weight moved by 20%).

Options: (1) keep the starting values T_go 70, T_no 50, floor 1.5 and the weights; (2) T_go 60, floor 0, the best on
the first run; (3) T_go 50, T_no 50, floor 0, the best on the nightly run.

Decision: Option 1.

Why:
- The best candidates gain 1 idea of 24 on the first run (5 to 6) and 2 on the nightly run (6 to 8). Leave one out
  gains 0 and 1; values chosen on one run gain 1 on the other.
- With the same values the two runs give 5 and 6 of 24 and 8 verdicts differ between them (their scorers differ
  too), so a gain of one or two ideas is within what changes from one run to another.
- Every best choice sets the floor to 0, which switches the floor rule off; option 3 also removes the PIVOT range.
- Only 2 and 4 of the 24 ideas pass every gate fully scored and confident enough, so only these can be moved by
  the thresholds and the floor. At the starting values, moving any weight by 20% changed neither agreement nor false
  GO.
- False GO is 0 of 6 with every option.

Cost: Agreement stays low (5 and 6 of 24), and the system answers GO to a human GO in 0 and 1 of 11 cases. The limit
is mainly upstream of these values: missing risk scores and the evidence gate decide most INSUFFICIENT_EVIDENCE
verdicts. Changing those rules was not part of this tuning.

AI use: Claude Code wrote the script, ran it and drafted this record. The labels are the members'; no AI wrote,
suggested or checked a verdict. Abdullah Adnan accepted it on 2026-12-02. Asad Ahmad accepted it on 2026-12-02, stated in chat to the Claude session working under his account (not typed into this file by him).

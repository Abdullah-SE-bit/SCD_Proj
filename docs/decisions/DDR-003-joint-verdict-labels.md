Title: Verdict labels made together, recorded as joint labels

Status: Decided by the repository owner (Abdullah-SE-bit); awaiting review by the other member.

Context: P09.01 asks both members to label the verdict ideas independently and then resolve differences. The two filled
sheets turned out to be identical, notes included. Asked why, the owner said the two members labelled together.
TUN-001 asks to note who labelled what, "ideally independently then resolved".

Options: (1) record each verdict as one joint label under both names; (2) label a new set of ideas separately; (3) keep
the two sheets as two separate labels, which was rejected because it would report an independent agreement that did not
happen.

Decision: Option 1. `labelling.py joint-sheet` copies the verdicts into `sheets/joint.csv`, the members add the case
type, and `build` writes records marked `"labelling": "joint"` with one label from both annotators.

Why: It states what happened, TUN-001 allows it, and there is little time before the deadline.

Cost: No agreement figure between labellers. It is unknown whether either member alone would have given the same
verdicts. The labellers are also the system's developers. The report must say all of this.

AI use: Context, options and text drafted by Claude, which also wrote the joint mode of the tool. The owner chose the
option. No AI wrote, suggested or checked a verdict.

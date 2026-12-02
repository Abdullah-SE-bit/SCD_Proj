"""P10.01: summarise the kubectl top samples taken while the real evaluation and demonstrations ran.

usage: python docs/evidence/phase10/P10.01-usage.py   (from the repository root)
Input: P10.01-usage-samples.log, one line per container per sample: time pod container cpu memory (every 20 s).
"""

import collections
import pathlib
import statistics

rows = collections.defaultdict(lambda: ([], []))
stamps = set()
for line in pathlib.Path("docs/evidence/phase10/P10.01-usage-samples.log").read_text("utf-8").splitlines():
    parts = line.split()
    if len(parts) != 5 or not parts[3].endswith("m") or not parts[4].endswith("Mi"):
        continue
    stamps.add(parts[0])
    rows[parts[2]][0].append(int(parts[3][:-1]))
    rows[parts[2]][1].append(int(parts[4][:-2]))
print(f"{len(stamps)} sampling times from {min(stamps)} to {max(stamps)} (local time)")
print(f"{'container':14}{'samples':>8}{'cpu median':>12}{'cpu p95':>9}{'cpu max':>9}{'mem median':>12}{'mem max':>9}")
for name, (cpu, mem) in sorted(rows.items()):
    p95 = sorted(cpu)[int(0.95 * (len(cpu) - 1))]
    print(f"{name:14}{len(cpu):>8}{statistics.median(cpu):>11.0f}m{p95:>8}m{max(cpu):>8}m"
          f"{statistics.median(mem):>10.0f}Mi{max(mem):>7}Mi")

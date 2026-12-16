# The lever audit's `bed-early` and `mark-or`, made again on 0.9.0 (part 4, H82, H83)

Made by `trial/acceptance/levers_again.py` on build `0.9.0+840672b7094c0088` (15 December 2026):
the audit's `baseline`, `bed-early` and `mark-or` run sets (`findings/levers/runsets/`), five seeds
(11–15), 14 days warmed and 7 measured, headless, warm-ups kept; judged by the part-4 judge
(0.9.0). The bundles are under `working/part4-levers/` (not committed).

## `bed-early` (H82; the in-process half of H83's comparison)

The same run as the audit's: 3,867 Tasks over the five runs (3,355 rounds), and the same
differences (boarding +4,280 minutes, the urgent 90th centile to first seen +2,096 minutes). The
report now opens with **"The hospital did not do the same work"**:

| Throughput, a day | Difference | 95% interval |
|---|---|---|
| Emergency patients seen | −75.7 | −79.3 to −72.2 |
| Admissions to a ward | −8.89 | −11.3 to −6.49 |
| Patients leaving the hospital | −77.5 | −81.3 to −73.6 |
| Operations done | 0 | 0 to 0 |

The imaging turnaround's "improvement" (−40.8 minutes, shown) sits under that line, in the
outcomes, where it must be read against it.

## `mark-or` (H82)

40,300 `Location` writes. The report's first finding is that **operations done fell by 7.77 a
day**, which is every operation (the baseline does 272 a week); ward admissions fell by 2.37 a day.
The four theatre measures are named as **available on the baseline only** (first case on time,
the last room after 15:30, recovery time, recovery over three hours), where before they were
simply `unavailable`. The interruption guards are `inactive` (the configuration binds no response
that interrupts), where before they were zero.

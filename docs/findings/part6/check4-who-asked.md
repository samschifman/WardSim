# H99 check 4: can the log say who asked?

Read, not run, on 28 December 2026: the rule arm of WardLab's `watch-rule` trial, seed 1, and the
five bundles of its agents' trial. Script: `scripts/who_asked.py <bundle>`.

**Result: yes, for every request an attached system wrote, and for the work done to answer it. What
staff ask for next is the hospital's. The plan does not change.**

| | |
|---|---|
| Rule arm, seed 1: writes through the gateway | 32 |
| requests they made | 32, each carrying the write's `seq` as `cause` and the Task as `origin` |
| identity recovered by `cause` / by `origin` | 32 / 32, `watch-rule:caller` in each |
| the actor on the request's own entry | `world`: **not** the writer |
| with a finished step | 32 of 32; 66,360 s of the team's work |
| step entries that carry a `cause` | **0 of 160** |
| Agents' arm, seeds 1 to 5: requests with the writer recovered | 99, 128, 109, 96, 121: all of them; seven identities |

- **The plan's §2.5 is right about the request and wrong about what follows.** "Every entry it
  causes carries that write's `seq`" holds for the request. The steps, minutes or hours later, carry
  none: they are tied by step → case → request. The judge goes that way.
- A write need not make a request: seed 1 of the agents' arm wrote 101 and made 99.
- **Not recovered:** what staff ask for of their own accord after an agent's look. If a look finds a
  high score and the ward then calls the team, the call is the hospital's. The log holds the look's
  score, so the two can be put side by side; nothing says one led to the other.

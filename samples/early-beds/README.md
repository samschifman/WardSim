test instrument: harms on purpose.

# early-beds — WardSim's sample attached system

The lever audit's `bed-early` (`docs/history/reviews/LEVER_AUDIT.md`), rewritten as a separate
program and attached to runs by the trial runner. Every fifteen simulated minutes it asks a ward
bed for every emergency patient it has not yet asked for. The audit measured what that does over
five seeds: 3,867 tasks, every one with an effect; emergency boarding up by days, a share of
patients leaving unseen, the wards fuller, and imaging "better" because the emergency department
did less. It is there to show a trial that can tell a system made things worse, and to show every
part of the attachment contract. **It is not an agent and it does not help.**

What it uses, so that it exercises the whole contract:

- a staying `prepare` command, made fresh each run (`state: none, fresh: process`); in the short
  trial, carried state instead (`within-trial`: a count of runs seen, which changes nothing);
- its own key pair, made at `up`; the public half in `keys/jwks.json`, which the runner hands in;
- a **dispatcher** identity that follows the stream and sets a timer every fifteen minutes;
- a **case agent** per new patient, with an identity of its own minted mid-run: it starts work,
  writes one Task, finishes;
- every request names the run (`X-WardSim-Run`), carries a trace context, and every lease says
  which event it answers (`after`);
- a return card at `stop`, with its counts.

It imports nothing of WardSim's: the standard library, and PyJWT to sign its tokens.

```bash
uv run wardsim-trial run samples/early-beds/trial-short.yaml
```

The short trial (two seeds, two days) finishes in minutes; `trial.yaml` is the full one (five
seeds, a week). Both need a stack: the runner brings its own up under podman.

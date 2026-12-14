# WardSim — FHIR

**This document has moved into the guide.** Everything FHIR in WardSim is now implementation
guide source under [`docs/fhir-ig/`](./fhir-ig/README.md), so there is one place and not two.

| Looking for | Now at |
|---|---|
| The rule that no code is used until it has been verified, which code system to use for what, coding conventions, terminology servers | [`fhir-ig/input/pagecontent/terminology.md`](./fhir-ig/input/pagecontent/terminology.md) |
| WardSim's own extensions and code systems, with the reason for each | [`fhir-ig/input/pagecontent/variations.md`](./fhir-ig/input/pagecontent/variations.md); defined in [`fhir-ig/input/fsh/`](./fhir-ig/input/fsh/) |
| How the simulator maps its world onto FHIR resources | The profiles in [`fhir-ig/input/fsh/profiles.fsh`](./fhir-ig/input/fsh/profiles.fsh) |
| How an agent reads and writes the record | [`fhir-ig/input/pagecontent/agent-guide.md`](./fhir-ig/input/pagecontent/agent-guide.md) |
| Everything WardSim does that a standard FHIR server would not | [`fhir-ig/input/pagecontent/variations.md`](./fhir-ig/input/pagecontent/variations.md) |

## The rule, in one line

**Never write a clinical code from memory.** Look it up and verify it on a FHIR terminology
server before it goes into content:

```bash
uv run wardsim content verify-codes
```

## What was here before

The v0.5 version of this document also held the coding map for the knee-replacement scenario, the
conventions for seed bundles, and the operating-room extensions (room status, surgical phase,
shift type). Those went with the v0.5 engine in phase H22: the record is now written by the
engine from content templates, there are no seed bundles, and the extensions no longer exist. The
old document is in the git history and at the tag `v0.5.0`.

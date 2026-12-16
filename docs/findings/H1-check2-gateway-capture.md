# H1 check 2 — can a gateway in front of HAPI report what an agent's write changed?

Phase H1, check 2 of `DEVELOPMENT_PLAN_PART1.md`. Run 9 December 2026 against HAPI FHIR 7.4.0 (the
version in `deploy/compose`) on a throwaway Postgres. The code is
`findings/scripts/h1_check2_gateway_capture.py`; nothing in it is kept.

**The question.** The engine must be told, for every agent write, "this resource changed, from this
to that, by this caller" (`ARCHITECTURE.md` §10.1) — before the agent gets its answer. Can a Python
proxy establish that for every awkward FHIR write form? And, now that the awkward cases are known,
would a HAPI interceptor have been less work?

**The verdict.** **Yes: a proxy captures every write form that matters, with one form refused.**
Eighteen forms were pushed through. Seventeen are captured with the before state, the after state
and the caller. One — conditional delete — cannot be captured and is refused. Two need a rule to
tell "nothing changed" from "something changed". **The fallback was not needed: the gateway stays a
Python proxy**, as decided (`DECISIONS.md` §4).

---

## 1. How the proxy captures a change

Three rules, and they are the finding:

1. **Force `Prefer: return=representation` on every write.** HAPI's answer then carries the stored
   resource and its new version number. If the caller asked for `return=minimal`, the proxy strips
   the body again before answering, so the caller sees what it asked for.
2. **Read the before state from history, after the write.** The response says the resource is now
   at version *N*; the proxy reads version *N − 1* of the same resource. Because it is read by
   version, there is **no read-then-write race** with another caller, which a "read it first"
   design would have.
3. **For a transaction or batch bundle, do the same per entry.** Each entry of the response bundle
   carries a `location` of the form `Type/id/_history/N`.

The caller comes from the `Authorization` header and needs nothing clever.

Cost: one extra read per changed resource, a few milliseconds each on this setup.

## 2. Every write form, captured or refused

| # | Write form | HAPI's answer | After | Before | Verdict |
|---|---|---|---|---|---|
| 1 | Create (`POST Type`) | 201, version 1 | yes | none exists — correct | **Captured** |
| 2 | Create, caller sent `Prefer: return=minimal` | 201 | yes | none | **Captured**; body stripped from the caller's answer |
| 3 | Update by id (`PUT Type/id`) | 200, version N | yes | yes, version N − 1 | **Captured** |
| 4 | Create by `PUT` with a client-chosen id | 201, version 1 | yes | none | **Captured** |
| 5 | Update with identical content | 200, **version unchanged** | yes | — | **Captured as "no change"** — see §3 |
| 6 | Conditional create, nothing matches (`If-None-Exist`) | 201 | yes | none | **Captured** |
| 7 | Conditional create, already exists | 200, existing resource, version unchanged | yes | — | **Captured as "no change"** — see §3 |
| 8 | Conditional update, one match (`PUT Type?query`) | 200, version N | yes | yes | **Captured** |
| 9 | Conditional update, nothing matches | 201 | yes | none | **Captured** |
| 10 | `PATCH`, JSON Patch | 200, version N | yes | yes | **Captured** |
| 11 | `PATCH`, FHIRPath Patch | 200, version N | yes | yes | **Captured** |
| 12 | Conditional `PATCH`, one match | 200, version N | yes | yes | **Captured** |
| 13 | Delete by id | 200, an OperationOutcome | none — correct | yes, from history | **Captured** |
| 14 | **Conditional delete** (`DELETE Type?query`) | 200, "deleted 1 resource(s)", **no ids** | — | — | **Refused** — see §4 |
| 15 | Transaction: two creates, an update, a conditional create | 200, a location per entry | yes, all four | yes, where one existed | **Captured** |
| 16 | Transaction containing a delete | 200; the delete's entry carries `Type/id/_history/N` | none for the delete — correct | yes | **Captured** |
| 17 | Transaction containing a `PATCH` | 200 | yes | yes | **Captured** |
| 18 | Batch bundle: a create and an update | 200 | yes | yes | **Captured** |
| 19 | An invalid resource | 400 from HAPI | — | — | Nothing written; passed back to the caller unchanged |

An observation that is not a failure: a query string containing a raw `|` (as in
`identifier=system|value`) is rejected by HAPI's web server with a bare HTTP 400 before FHIR sees
it. It must be sent as `%7C`. The gateway forwards query strings exactly as it receives them and
does not repair them; the agent guide should say so.

## 3. Telling "nothing changed" from "something changed"

Forms 5 and 7 return success without writing anything, and the version number does not move. Seen
only from the response, form 5 on a resource at version 1 looks like a create (there is no
version 0), and on a resource at a higher version it would look like a repeat of the last real
change.

**The rule:** the engine's record view (`ARCHITECTURE.md` §9) already knows the current version of
every resource — it assigns the ids of its own and is told of every agent write. **If the version
HAPI reports equals the version the record view already holds, nothing changed**, and no change is
reported to the world. This needs no clock comparison and no extra read.

## 4. What the gateway refuses, and the wording

The gateway answers a refused write with HTTP 422 for an unsupported form, or 405 for an operation
that is never allowed, and an OperationOutcome whose issue has severity `error`, code
`not-supported`, and the diagnostics text below. Each is listed on the "variations from standard
FHIR" page (H25).

| Refused | Why | Diagnostics text |
|---|---|---|
| **Conditional delete** — `DELETE Type?query`, alone or as a bundle entry | HAPI does not say which resources it deleted, so the engine cannot be told what changed. This server also allows one conditional delete to remove several resources | "WardSim does not support conditional delete. Search for the resource, then delete it by id." |
| A delete with `_cascade` | The cascaded resources are not listed in the answer | "WardSim does not support cascading delete. Delete each resource by id." |
| Creating, updating or deleting a `Subscription` | HAPI would notify the subscriber itself, behind the simulated clock (`DECISIONS.md` §4) | "WardSim does not support FHIR Subscriptions. Changes are published on the WardSim event stream." |
| Server-wide and administrative operations — `$expunge`, `$reindex`, `$mark-all-resources-for-reindexing`, `$delete-expunge`, `$reconcile`, and any `$` operation invoked with `POST`, `PUT` or `DELETE` that is not on the gateway's allow-list | They change the record wholesale, or change it without a per-resource answer | "WardSim does not allow this operation." |
| A bundle posted to the base whose type is not `transaction` or `batch` | Not a write the gateway can interpret | "WardSim accepts only transaction and batch bundles at the server base." |
| `PATCH` with XML Patch | Not tested; JSON Patch and FHIRPath Patch cover the need | "WardSim supports JSON Patch and FHIRPath Patch only." |
| `Prefer: respond-async`, and method-override headers (`X-HTTP-Method-Override`) | The engine must react before the caller is answered; an override hides the real method from the gateway | "WardSim does not support asynchronous requests." / "WardSim does not support method override headers." |

Everything else that is valid FHIR is forwarded and stored, whether or not it matches a trigger
(decision 2). Version-aware updates (`If-Match`) pass straight through; a conflict comes back from
HAPI as 412 and is returned to the caller unchanged.

**Default for anything not listed in §2 or §4: refuse**, with "WardSim does not support this form
of write." A write form is supported only once it has a row in §2.

## 5. Would a HAPI interceptor have been less work?

This is Sam's open worry (`DECISIONS.md` §4), and the awkward cases are now known.

| | Python proxy (what was decided) | HAPI interceptor (Java) |
|---|---|---|
| Before and after state | From the response and one history read per changed resource | Handed over directly: HAPI's storage hooks pass the old and the new resource |
| Conditional delete | Cannot be captured; refused | Captured, one call per deleted resource |
| "Nothing changed" | Needs the version rule in §3 | The hook does not fire |
| Caller identity | From the request, directly | Available, through the request details |
| Telling the engine, and waiting for it to react | An ordinary request to the engine from the same service | A network call from inside HAPI's transaction, with HAPI's database transaction held open while the engine reacts |
| What has to be built and kept | About 150 lines of Python for capture, plus the refusal list | A Java module, a custom HAPI image built and versioned by this project, and its own test set-up |
| The FHIR server stays replaceable | Yes | No |
| One language | Yes | No |

**The answer: no, an interceptor would not have been less work.** The capture itself is smaller in
Java — the old and new resource are simply handed over — but everything around it is larger: a
second language, a custom image, and a call out to the engine from inside HAPI's write. The proxy's
whole cost over the interceptor is one history read per changed resource, the version rule, and
one refused write form that agents can do another way. The decision stands, and the internal
contract (`ARCHITECTURE.md` §10.1) keeps the interceptor possible later without touching the
engine.

## 6. What this changes downstream

- **H13** — the record view must hold each resource's current version, since the "nothing changed"
  rule depends on it.
- **H15** — the gateway is built on the three rules in §1, refuses what §4 lists with that wording,
  and its tests are the rows of §2. HAPI's history must stay enabled, which is its default.
- **H25** — §4 is the source for the "variations from standard FHIR" page, with the note about
  encoding `|` in query strings.

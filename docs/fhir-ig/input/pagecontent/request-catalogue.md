# Request catalogue

What simulated people understand. **It is generated from content**, never written by hand: the
purposes are a fixed list, and what each role in each unit can be asked under them, and in which
words, is in the hospital package's unit definitions.

Generate it for a hospital:

```bash
uv run wardsim content catalogue community-200
```

Each hospital package carries its generated page, and a test fails if it is out of date:

- [`content/hospitals/community-200/CATALOGUE.md`](../../../../content/hospitals/community-200/CATALOGUE.md)
- [`content/hospitals/community-200-fast-track/CATALOGUE.md`](../../../../content/hospitals/community-200-fast-track/CATALOGUE.md)

## The purposes

| Code | Ask | The reply's facts |
|---|---|---|
| `ask_availability` | Is this person free? Understood by anyone | `available`: `yes` or `no` |
| `ask_fact` | The state of something they can see first-hand. Name the thing in `about` and the fact in the `about-fact` extension | The fact, by name |
| `ask_check` | Go and look at something and say what you find | Every fact they can see about it |
| `ask_sign_off` | Sign for something. Name it in the `sign-off-for` extension | `signed`: `yes` or `no` |

## When they do not understand

The reply says so, sets `reply-understood` to false, and lists in `reply-can-answer` what that
person can be asked. Nothing is guessed: free text is compared with fixed phrasings after
lower-casing and trimming punctuation, and `{subject}` in a phrasing stands for one word — the
last part of a place's id, such as `treatment-bay-3`.

## What an answer is worth

A person answers from **what they know first-hand**: the truth of the things their own unit's
catalogue lets their role speak about. It is not read from the record, so it can differ from it,
and when it does the person is right. A person in another unit knows nothing first-hand about
yours.

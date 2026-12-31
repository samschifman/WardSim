# Scenario 4 on paper: results, who hears of them, and what waits (H131)

Written before any engine work and brought up to date with what was built (decisions 512 to 528), from H129's figures (`results-as-they-were.md`) and H130's
(`docs/research/findings/N/N4` to `N7`). Not clinically reviewed (decision 413). A figure marked
**Assumed** has no source.

## Which results, read from what

A result is a reading of the patient's hidden state at the moment the blood was taken: the patient's own
resting value, moved by a long-term condition, moved again by what is going wrong.

| Reading | Moved by | Flagged outside | Telephoned outside (Shah 2025) |
|---|---|---|---|
| Haemoglobin | slow bleeding | the laboratory's range | 6.0, 20.0 g/dL |
| White cells | infection (the temperature dimension) | range | 1.4, 50 |
| Potassium | kidney and electrolyte trouble; chronic kidney disease | range | 2.8, 6.0 mmol/L |
| Sodium | nothing here: a flag that asks for little | range | 120, 160 mmol/L |
| Creatinine | kidney trouble; circulation; chronic kidney disease | range | 7.5 mg/dL, on 12% of lists: here not telephoned |
| Lactate, only after a doctor's review | circulation | range | 4.0 mmol/L |

H129 found that the trouble a warning score misses is almost only the silent `sudden-collapse`, described
as "rhythm, a bleed". Two kinds are taken **out of that share, not added to it**: slow bleeding, and kidney and
electrolyte trouble (`p5_ward_event_kind_share_medical`), each moving its own reading a day or so before it moves a vital
sign (`p5_news_low_share_by_kind`: 0.68 and 0.76 of moves with a score under 5). The number who go to
intensive care if nobody acts is meant to stay where it was. They arise at 0.58% (bleeds, sourced) and 0.7% (kidneys, **Assumed**; three times that with chronic
kidney disease) of stays; from the first change to needing intensive care, medians of 12 and 24 hours (**Assumed**). The demonstration has twice as many of both (three times as many jammed intensive care: decision 529).

A trouble that settles by itself calls for nothing, and nor does one being treated already: a result that shows either is a flag like any other.

## Who hears, and how

1. **The laboratory telephones a critical value to the ward**: median 5 minutes (Q-Probes 2008).
2. **The patient's nurse pages the doctor responsible now**: median 10 minutes, **Assumed**; no study times it.
   The doctor answers in a median of 3 minutes (Wong 2017); about a quarter only acknowledge.
3. **Not acted on, the nurse tries again** after 30 minutes, then speaks to them directly.
4. **A flagged result nobody telephones waits** for the doctor to look: during the day, some hours after it is
   back; at night, until the morning. A look may miss it. The next morning's result then stands in its place.

The doctor's list puts urgent work first, then the oldest (**Assumed**: nobody has watched the order), results that are only flagged among the
rest. What is in hand is not dropped. Each thing a leaving doctor holds in mind is passed on 4 times in 5 (**Assumed**).

## What an unseen result delays, and when it stops mattering

Nothing changes in the patient until a doctor has seen the result, decided, and a nurse has given what was
ordered. The chance that treatment ends the trouble falls as the trouble runs on, by the rule the review
at a score of 5 already has. A result stops mattering when a later one of the same kind is back,
when the trouble was treated for another reason, or when the patient has left the ward.

## One night by hand (19:00 to 07:00)

| | Figure | From |
|---|---|---|
| Ward patients | about 130 | 172 ward beds at 0.753 |
| Drawn in a day | about 104 | 0.8 a patient-day (`p6d_ward_day_with_blood_test`) |
| Taken 04:30 to 06:30 | about 78 | 0.75 of the routine round, **Assumed** |
| Loading them | 78 x 3 min = 3.9 h | one scientist at night: most are back after 07:00 |
| Critical, in a day | about 6 | 0.05 a patient-day, **Assumed**, repeats counted |
| Critical, telephoned before 07:00 | about 2 to 3 | those loaded first, and the evening's |
| Critical *and* trouble under way | **about 0.1 to 0.2 a night** | about 1 slow bleed or kidney episode a week, and the few sepsis cases with a lactate taken |
| Doctor's work already there | 88% of the night (medicine) | H129 |
| Added: pages, looks | under 1 h | 3 criticals, each a page and a look of about 10 minutes |

**A night holds far fewer than one critical result that matters.** It is a week's worth, not a night's:
about one or two a week in the calibrated hospital, about twice that in the demonstration. The flagged,
untelephoned results of patients whose trouble is under way were put at five to ten a week. (Built and run, the calibrated week has one to eight results that show a trouble, half of
them critical: fewer than the paper said.) The
scenario is built all the same; a one-day run will show little, and the guide must say so. What a day does show is the
other half: most flags and most criticals ask for nothing, and telling a doctor of each costs the time in which an
urgent patient waits.

**What running it showed of this table**: critical results are about a ninth of what it says, two in three days (decision 527).

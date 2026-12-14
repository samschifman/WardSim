# Step 7: independent relevance check

Run 2026-12-07 by a separate agent that saw only each entry's definition, link, claimed value and population (input: independent_check_input.json; output: independent_check_results.json).

Verdicts on 49 new grade A/B entries: {'partly': 23, 'yes': 25, 'could not open': 1}. No entry failed (verdict 'no').

NHAMCS recomputation by the checker matched exactly: admitted 13.43%, admitted LOS median 356-357 min, LWBS 1.79%, 10:00-hour arrivals 6.74%. openFDA recall counts matched (mean 12.7/yr).

Actions taken:
- G2 branch 2 (NSQIP home discharge): page could not be opened by the checker -> downgraded to C.
- complacency_effect_size: 82% vs 82.3% noted; derived drop 36.5-36.8 points.
- workaround_rate: abstract 66% vs paper counts 63% noted; skip-scan derivation flagged as approximate.
- discharge_hour_distribution: median 15:00 attributed to the 2010-2018 study.
- 'Partly' verdicts that reflect population/definition differences were already reflected in fit grades (B, definition 'partly') and are listed in independent_check_results.json.

Quote checker (harness/verify.py functions, analysis/verify_pass2_quotes.py): could not run - all publisher hosts are outside the session allowlist (results in quotes.json).
## Quote check re-run (2026-12-07, after PMC/PubMed allowlisting)
Script: analysis/verify_pass2_quotes.py (strict, harness/verify.py functions) then analysis/recheck_quotes_loose.py (letters/digits only) and a manual fragment probe. Of 60 quoted entries:
- 13 on pmc.ncbi.nlm.nih.gov opened. Quote confirmed for 10: boarding_vs_occupancy, elective_emergency_mix (strict); no_show_rate, followup_within_7d, G2 step4, G3 step2 (loose: character-encoding differences only); G3 step3, G4 step2 (verbatim on re-fetch); nurse_time_by_task_category and message_response_time (verbatim text found in a direct probe of the page).
- 3 not confirmed because PMC returned a reCAPTCHA page on repeated requests: G9 step2 (ADA), alerts_per_clinician_day, workaround_rate. The independent agent had confirmed the last two by reading the same articles.
- 47 could not be checked: their hosts are still outside the allowlist (e.g. www.aafp.org, www.pubmed.gov, www.pubmed.ncbi.nlm.nih.gov, rcp.ac.uk, iro.uiowa.edu, phc4.org, sccm.org, wjes.biomedcentral.com and ~20 single-use hosts).
No quote was found to be wrong.

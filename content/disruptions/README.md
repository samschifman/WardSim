# Disruptions

A library of things that go wrong, each a script of timed changes laid over a run (H44). One file
per script, `<id>.yaml`; a run manifest names the ones it wants under `disruptions:`. Each script
and each event has a name and a description, which the viewer's timeline shows (H37). Times are
`T+<days>d<hours>h` from the start of the run; a script's `parameters` may be used in them.

| Script | What happens |
|---|---|
| `sick-call` | Two emergency nurses call in sick for the day shift |
| `surge` | Emergency arrivals at one and a half times their level for an afternoon and evening |
| `scanner-fault` | A CT scanner fails mid-morning and is out for eight hours |
| `planned-maintenance` | An X-ray machine taken out for four hours of planned maintenance |
| `staff-moved` | Two ward nurses moved from one medical ward to another for a shift |
| `ward-closed` | A medical ward closed to admissions for three days, as for an outbreak |

The changes a script may make are the engine's: `scale_source`, `set_state`, `staff_absent`,
`staff_return`, `move_staff`, `device_fault`, `device_maintenance`, `remove_equipment`,
`close_unit` and `open_unit`. None of these numbers is a register value: a disruption is a
scenario, chosen by whoever runs it.

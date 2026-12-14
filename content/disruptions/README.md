# Disruptions

A library of things that go wrong, each a script of timed changes laid over a run (H44). One file
per script, `<id>.yaml`; a run manifest names the ones it wants under `disruptions:`. Each script
and each event has a name and a description, which the viewer's timeline shows (H37). Times are
`T+<days>d<hours>h` from the start of the run; a script's `parameters` may be used in them.

| Script | What happens |
|---|---|
| `sick-call` | Two emergency nurses due on the day shift ring in sick before it: it starts two short |
| `sick-on-shift` | A ward nurse goes home sick halfway through the day shift |
| `surge` | Emergency arrivals at one and a half times their level for an afternoon and evening |
| `scanner-fault` | A CT scanner fails mid-morning and is out for eight hours |
| `planned-maintenance` | An X-ray machine taken out for four hours of planned maintenance |
| `staff-moved` | Two ward nurses rostered on one medical ward's day shift sent to work it on another |
| `ward-closed` | A medical ward closed to admissions for three days, as for an outbreak |

The changes a script may make are the engine's: `scale_source`, `set_state`, `staff_absent`,
`staff_return`, `move_staff`, `device_fault`, `device_maintenance`, `remove_equipment`,
`close_unit` and `open_unit`. An absence or a move takes people working now, or, with
`rostered_at: T+...`, those rostered on at that moment, however far ahead (R1): ringing in sick
before a shift is the second, going home sick the first. A run is refused before it is created if
a disruption it names asks what its hospital cannot do: a unit it lacks, a role nobody there
holds, an absence reason it does not list, or a move to where nobody may work (C2). None of these
numbers is a register value: a disruption is a scenario, chosen by whoever runs it.

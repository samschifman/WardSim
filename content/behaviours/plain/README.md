# Behaviour package: `plain`

Every staff-facing plug-in at its simplest (`docs/full-hospital/ARCHITECTURE.md` §8):

| Plug-in | What `plain` does |
|---|---|
| Staff rules | A free member of staff takes the first ready work in their role, in the order the unit names (sickest first, schedule order, first come) |
| Response | A reply after a drawn delay |
| Conversation | Deterministic answers to a few declared questions |
| Documentation | Everything is written down at once, and correctly: the record is always true |
| Charting | Every reading is recorded |
| Consequences | Operational only |

It sets no parameters and binds nothing: every plug-in is at its default.

**This is a hospital that is too good at noticing things.** Staff see work the moment it is ready
and the record never lags. The packages that make it realistic arrive later, as further behaviour
packages rather than as edits to this one: human limits (phase H23) and a record that lags
(phase H24). A run then chooses its behaviour by naming a package.

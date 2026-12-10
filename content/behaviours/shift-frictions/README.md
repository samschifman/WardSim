# shift-frictions

`human-limits`, and the ordinary frictions of a shift (phase H33):

- **A break**, in the middle of the shift, taken on 47% of shifts and lasting about twenty minutes
  when it is (`nurse_break_pattern`; the minutes are an assumption). While on a break a person keeps
  their patients but takes no new work. A break that falls due while they are busy is taken as soon
  as they are free.
- **A handover** at every change of shift: each person leaving who is free hands over to one
  arriving, of the same role and unit, for about two and a half minutes a patient for nurses and
  half a minute for physicians (`handover_duration`, `physician_handover_duration`). Neither takes
  new work until it ends; responsibility for patients passes at its end.

Every number traces to a register row; see `parameters.yaml`.

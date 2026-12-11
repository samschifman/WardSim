# A small run bundle with its view index

Six simulated hours at the test fixture hospital (invented names only), with `view/` built by
`wardsim_kernel.view.build(..., key_every_hours=2)` so it holds three keyframes. The Python
reference reducer and the viewer's TypeScript reducer (H48) are both tested against these files:
for every entry, the state each produces must be the same. `test_view_fixture.py` checks that the
committed `view/` is exactly what the builder makes from the committed log.

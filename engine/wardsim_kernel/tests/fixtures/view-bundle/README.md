# A small run bundle with its view index

Six simulated hours at the test fixture hospital (invented names only), with `view/` built by
`wardsim_kernel.view.build(..., key_every_hours=2)` so it holds three keyframes. The Python
reference reducer and the viewer's TypeScript reducer (H48) are both tested against these files:
for every entry, the state each produces must be the same. `test_view_fixture.py` checks that the
committed `view/` is exactly what the builder makes from the committed log.

`layout.json` is the fixture hospital's layout as the engine keeps it in a bundle; the builder
copies it to `view/layout.json`. `expected-states.json` holds the reference reducer's truth and
record at five entries, keyed by seq; the viewer's reducer must produce the same.

`strips.json` is each overview strip of the layout as the engine resolves it (H54): for a queue,
the (chain, step) pairs that wait for its place or role. The builder counts them into
`view/series.json`.

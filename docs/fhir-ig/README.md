# The WardSim FHIR implementation guide — source

Kept in the repository; not published. It is the documentation an agent builder works from.

| Where | What |
|---|---|
| `input/pagecontent/` | The pages: start at [`index.md`](input/pagecontent/index.md) |
| `input/fsh/` | Profiles, extensions and code systems as FHIR Shorthand |
| `reference/openapi.json` | The control and observer reference, generated from the service |
| `sushi-config.yaml` | The guide's configuration |

## Building

The Shorthand is compiled with [SUSHI](https://github.com/FHIR/sushi) (Apache-2.0):

```bash
make ig
```

That downloads SUSHI and the FHIR R4 core package, and writes FHIR JSON to `fsh-generated/`
(ignored by git). HAPI can load the resulting package from its configuration and validate
against it.

**As of phase H25 the Shorthand has not been compiled**: running SUSHI was not possible in the
session that wrote it. A test checks that the source is internally consistent and that it defines
every extension and code system the simulator can write, but only SUSHI proves it compiles. See
`docs/full-hospital/PROGRESS.md`, H25.

## Keeping it true

Tests fail if this guide drifts from the simulator:

- every request body in the agent guide is run against the simulator;
- every refusal of the gateway appears, word for word, on the variations page;
- every extension and code system the simulator writes is defined in the Shorthand and listed on
  the variations page;
- every resource written in a two-week run is well-formed FHIR R4 and uses only what is defined
  here;
- the OpenAPI reference equals what the service generates (`make openapi` to refresh).

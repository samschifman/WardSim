# H26 — the long-run soak

Four simulated weeks of the reference emergency department, from empty, with staff who have human
limits and a scripted client attached that woke every thirty simulated minutes, read the record,
asked a nurse whether they were free, and gave a waiting patient a free bay when the record
showed one.

```bash
uv run python scripts/soak.py
```

Run on 9 December 2026. One process, the record kept in memory. **Numbers only; nothing here
says whether they are good.**

| | |
|---|---|
| Run manifest | `ed-four-weeks-human-limits`, seed 7 |
| Machine | macOS, arm64, Python 3.12.13, one core in use |
| Simulated time | 28 days |
| Wall-clock time | 110.5 seconds (15 simulated days a minute) |
| Peak memory of the process | 1,801 MB |
| Run log entries | 489,063 |
| Entities in the truth store at the end | 76,492 |
| Resources in the record at the end | 9,307 |
| Run bundle on disk | 421 MB — `log.ndjson` 375 MB, `log.parquet` 46 MB |
| Client rounds | 1,343 |
| Client reads / questions / replies observed | 4,029 / 1,343 / 1,338 |
| Placements tried / made | 467 / 119 |
| Observable events the client saw | 37,091 |
| Client failures | 0 |

The first fourteen days of the same run took about 40 seconds and 930 MB.

## What the numbers show

- **Memory grows with the length of the run**, at about 65 MB a simulated day here. Nothing is
  ever removed from the truth store: a patient who left, and every step of their visit, stays.
  The run log's recent entries are also kept in memory.
- **The run slows as it goes**: the second fortnight took nearly twice the first.
- **The log is large as newline-delimited JSON** and an eighth of that as Parquet. Both are
  written.
- Of 467 placements the client tried, 119 took effect. The others were refused by the world:
  the record showed a free bay or a waiting patient that was no longer so by the time the write
  arrived, or staff had got there first.

## What was not measured

- **A FHIR server's database growth.** The soak keeps the record in memory. Against the stack,
  the 9,307 resources and their versions would be in HAPI's database; that needs the stack up,
  which this session did not do (development plan §0.45).
- Memory and time with the gateway, NATS and HAPI in the path.
- More than one seed.

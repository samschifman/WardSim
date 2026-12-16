# Security Policy

## Important disclaimer

WardSim is a **simulation tool for development and testing**. It generates
**synthetic patient data only** and must **never** be used with real patient
information. Do not deploy WardSim in a clinical or production healthcare
environment.

## Supported versions

WardSim is pre-1.0 and experimental. Security fixes are applied to the
`main` branch only.

| Version | Supported |
|---------|-----------|
| `main`  | Yes |
| < 1.0   | Best-effort |

## Reporting a vulnerability

If you discover a security vulnerability, please report it responsibly:

1. **Do not** open a public GitHub issue.
2. Use GitHub's
   [private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)
   and include:
   - A description of the vulnerability
   - Steps to reproduce
   - Any potential impact
3. You will receive an acknowledgement within 72 hours.
4. We will work with you to understand and address the issue before any
   public disclosure.

## Default credentials

The development Compose stack ships with default database credentials
(`admin`/`admin`). These are intended **only for local development**.
If you deploy WardSim on a shared or remote host, change the credentials
in your `.env` file. See `deploy/compose/.env.example`.

## Authentication

Every caller of the API presents a bearer token, and the API establishes who it is
(`services/api/wardsim_api/identity.py`; [`deploy/README.md`](deploy/README.md) lists the settings):

- `WARDSIM_IDENTITIES` — a JSON table of token → identity, each an `operator`, an `agent` or an
  `observer`. Only the operator may create, start, stop or reset a run or change its settings; the
  engine checks this again.
- `WARDSIM_API_TOKEN` — a single operator token, the older form.
- **Signed tokens per agent** (part 4): a JWT signed by the issuer an attached system declared is
  accepted as that system's agent, checked against the issuer's public keys
  ([`docs/guides/ATTACHING.md`](docs/guides/ATTACHING.md)).
- `WARDSIM_REQUIRE_IDENTITY=1` — an empty table refuses every caller instead of opening. The
  trial runner sets it on the stacks it brings up.

**With none of these set the API is open and every caller is the operator.** That is the
development default. Set identities for any non-local deployment.

The message broker (NATS) takes any connection: see `deploy/README.md`, "The broker has no
logins".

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
| `main`  | Yes       
| < 1.0   | Best-effort |

## Reporting a vulnerability

If you discover a security vulnerability, please report it responsibly:

1. **Do not** open a public GitHub issue.
2. Email **security@wardsim.dev** (or use GitHub's
   [private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability))
   with:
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

The API gateway supports optional bearer-token authentication via the
`WARDSIM_API_TOKEN` environment variable. This is **disabled by default**
for ease of local development. Enable it for any non-local deployment.

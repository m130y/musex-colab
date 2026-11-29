# Security Policy

## Reporting a vulnerability

If you find a security issue in this project — especially anything that
could expose credentials, tokens, or session access — please **do not**
open a public issue. Instead, report it privately via GitHub's
**Private vulnerability reporting** (Security tab → "Report a
vulnerability") on this repository. We aim to acknowledge reports within
a few days.

## The threat model of this setup (read this)

This project wires powerful credentials together. Understand what you hold:

| Secret | What it unlocks | Where it lives |
|---|---|---|
| Colab CLI OAuth refresh token | Acts as your Google account on Colab | Your OS keyring / local CLI config on the agent machine |
| vLLM API key | Full use of your served model endpoint while a session lives | A local key file (`chmod 600`), the server process args, your gateway's provider config |
| Tunnel URL | Reachability of the endpoint (the API key is the real gate) | Random per session; treat as semi-secret anyway |

Rules that follow from this:

- **Use a secondary Google account** for Colab experiments. Revoke the
  CLI's access from that account's security settings if a machine is
  lost or shared.
- **Never commit secrets.** This repo's `.gitignore` blocks common key
  files (`api-key.txt`, `token.json`, `*.key`, `.env`), but a blocklist
  is not a guarantee — review `git diff --cached` before every commit.
- **Rotate the API key per session** if you serve models regularly;
  a key that outlives its session is a key waiting to be forgotten.
- **Sessions are shared-nothing but not sandboxed from you:** code you
  `colab exec` runs as your Google account inside the runtime. Only run
  code you trust.
- Found a credential in this repo's history? Treat it as compromised:
  revoke/rotate first, then report.

## Supported versions

This is a documentation + small-scripts project; only the latest state
of the default branch is supported.

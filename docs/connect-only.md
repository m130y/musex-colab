# Connect-Only Runbook — Muse → Google Colab

**Scope:** ONLY the steps needed until Muse is successfully connected to Google Colab and the connection is proven (a session can be created, code runs, and the session stops cleanly).
Out of scope: serving models, tunnels, gateway registration — those come after the connection works.

**Proven on:** 30 Nov 2026 — `colab` v0.8.0, CPU & Tesla T4 sessions READY, PyTorch 2.14.1+cu130.

---

## 0. Prerequisites

- `uv` installed (`uv --version`)
- A Google account (free tier is enough)
- A terminal on the machine where Muse runs

## 1. Install the official Colab CLI

```bash
uv tool install --force --with keyrings.alt google-colab-cli
colab --version   # → 0.8.0
```

> `keyrings.alt` is **mandatory**: without it the login token is not stored persistently and every command asks you to log in again.

## 2. Apply the HTTP 411 patch (once, and after every reinstall/update)

`colab new` in v0.8.0 fails with `411 Length Required` (an empty-body POST is rejected by Google's server). The fix sets `data=b"{}"` in `colab_cli/client.py`, guarded by a wrapper that re-applies the patch on every call. From this repo's root:

```bash
bash fix/setup.sh
```

## 3. OAuth login (human in the loop, copy-paste)

```bash
colab sessions        # triggers the login flow when no auth is stored yet
```

1. The command prints an `accounts.google.com/o/oauth2/auth?...` URL — open that exact URL (it is unique per process; a URL from another process will not work).
2. Sign in with the Google account → approve access → copy the **authorization code**.
3. Paste the code into the terminal prompt.
4. If the first code is rejected, start over — in the proven install, the second code succeeded.

## 4. Verify the connection (evidence, not claims)

```bash
colab sessions < /dev/null   # runs WITHOUT a login prompt = auth stored, connection alive
colab usage                  # shows the compute-unit balance (proven free tier: 0.00 CU)
```

## 5. End-to-end session test (full connection proof)

```bash
colab new -s test --gpu T4                      # wait for READY (±30 s – ±2.5 min; do not re-run while allocating)
```

Create a file `test.py`:

```python
import torch
print(torch.cuda.is_available(), torch.cuda.get_device_name(0))
```

```bash
colab exec -s test -f test.py                   # → True Tesla T4
colab stop -s test                              # MANDATORY: stop after the test
colab sessions                                  # → empty
```

One-shot shortcut (create + execute + stop automatically):

```bash
colab run --gpu T4 test.py
```

## ✅ "Connected successfully" criteria

1. `colab --version` → 0.8.0
2. `colab sessions < /dev/null` runs **without** a login prompt
3. `colab new` reaches READY and `colab exec` runs code on the Colab runtime
4. `colab stop` is clean and `colab sessions` is empty again

## ⚠️ Rules after connecting

- **Always stop sessions** after use — an idle session silently burns GPU quota.
- The source of truth for live sessions is the assignment list, not the `colab usage` meter (the meter can lag).
- Files on the Colab runtime (`/content`) disappear when the session stops — download important results first (`colab download -s <name> <path>`).
- Do not promise large GPUs (A100/H100/L4) on a free account — the realistic one is T4.

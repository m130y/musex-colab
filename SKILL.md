---
name: colab-gpu-operator
version: 1.0.0
description: Operate Google Colab through Google's official google-colab-cli from an agent's Linux VM — create GPU (T4) / CPU sessions, run Python on the remote runtime, check compute-unit balance, and stop sessions reliably. Use whenever a task needs a real GPU (LLM inference, Whisper transcription, embeddings, image generation) and Colab is the available source. Verified live on CLI 0.8.0 (Tesla T4 + PyTorch 2.14.1, CUDA working).
allowed-tools: [Read, Write, Edit, Bash]
---

# Colab GPU Operator — Agent Skill

A field-tested operating layer on top of Google's official `google-colab-cli`.
The CLI also bundles Google's own skill (print it with `colab skill`); this
skill adds the failure modes and rules learned from real sessions.

## Installed state (verify, don't assume)

- Binary: `colab` from `google-colab-cli` (official Google tooling).
  On 0.8.0 it must be the **wrapper** installed by `fix/setup.sh`
  (the wrapper re-applies the 411 patch, then execs the real binary).
- Auth: OAuth 2.0. The refresh token persists **only if a keyring backend
  exists** — install the CLI with `--with keyrings.alt`. Without it, the
  token is not saved and *every* command asks for a fresh login.
- Before claiming any balance/quota number, run `colab usage` and report
  what it prints *at that moment* (rates are dynamic).

## The 411 patch (know this before touching the install)

On 0.8.0, `colab new` fails with `411 Length Required`: Google's frontend
rejects the CLI's empty-body POST to the assignment endpoint. The fix
(patch in `fix/patch_411.py`) gives body-less POSTs a minimal `b"{}"` body
with `Content-Length: 2`.

- The wrapper at `~/.local/bin/colab` runs the idempotent patcher on every
  invocation, then execs the real binary under the `uv` tools directory.
- After **any** `uv tool install` / upgrade of the CLI, run
  `bash fix/setup.sh` once (a reinstall replaces the wrapper with a plain
  symlink).
- If the patcher reports "pattern not found", upstream may have fixed the
  bug — test an unpatched `colab new` before forcing anything.

## Standard workflow

1. **Check first, never allocate blindly:**
   `colab sessions` (must run *without* a login prompt — a prompt means
   auth is broken; see Login below) and `colab usage`.
2. **Always create named sessions:** `colab new -s <name> --gpu T4`
   (available GPUs: T4, L4, G4, H100, A100 — on free tier, realistically
   T4; omit `--gpu` for CPU). Allocation can take 30 s – 2.5 min: use a
   generous timeout and **do not spam retries**.
3. **Execute from files:** `colab exec -s <name> -f script.py`
   (free-form code as an argument is not accepted; use `-f` or pipe via
   stdin). The kernel **persists between exec calls** in one session;
   the working directory is `/content`. One-shot shell:
   `colab ssh -s <name> -- <cmd>` or the IPython `!cmd` prefix via exec.
   Packages: `colab install -s <name> <pkg>`.
4. **Report measured numbers** from the runtime's own output
   (`nvidia-smi`, `torch.__version__`, …), never from marketing pages.
5. **ALWAYS stop:** `colab stop -s <name>`, then verify
   `colab sessions` is empty. An idle session silently burns quota —
   that is a failure, not a minor oversight.
   One-shot alternative: `colab run --gpu T4 script.py`
   (provision → run → teardown in one command).

## Login (only when auth breaks)

OAuth 2.0 copy-paste flow — needs a human:

1. Run `colab sessions` as a background process with stdin held open.
2. Take the `accounts.google.com/o/oauth2/auth?...` URL from its output
   and give it to the user verbatim (its `state` / `code_challenge` are
   unique to that process — a URL from another run will not work).
3. The user signs in, approves, and sends back the authorization code.
4. Write the code + newline to the process's stdin.
5. Verify: `colab sessions < /dev/null` runs **without** a prompt.

Authorization codes are single-use. Never store them.

## Hard rules & limits

- **Never run interactively from an agent:** `colab repl`, bare
  `colab ssh` (no command), `colab auth`, `colab drivemount` — they
  expect a TTY / a human and will hang.
- **Don't mount a primary Google Drive**, and prefer a **secondary
  Google account** for experiments: the CLI token acts as that account.
- **Free tier without a positive balance:** Google restricts
  remote-control / notebook-UI-bypass patterns on free runtimes. Keep
  sessions short and modest, always stop them, and never run web-UI
  tunnels or generation marathons. Prohibited on all tiers: mining,
  file/media hosting, proxies, torrenting.
- **Don't promise** A100/H100/L4 availability on a free account, and
  never invent a balance or a rate.
- Runtime files are **ephemeral** (`/content` dies with the session):
  `colab download -s <name> <path>` anything important **before** stopping.

## Orphaned sessions (learned the hard way)

`colab sessions` may show `[?] <endpoint>` — an assignment that is alive
on Google's side but has **no local record**. `colab stop -s <endpoint>`
fails ("not found") because stop only reads local state. An orphan keeps
burning the running rate, so kill it through the client API:

```bash
<uv-tools-python> - << 'PY'
from colab_cli.common import state
for a in state.client.list_assignments():
    state.client.unassign(a.endpoint)
print([a.endpoint for a in state.client.list_assignments()])  # must be []
PY
```

(`<uv-tools-python>` is the Python inside the CLI's `uv` tool
environment.) Afterwards verify `colab sessions` is empty. Note: the
`colab usage` meter can lag behind reality for a few minutes after a
stop — the **assignments list is the source of truth**, not the meter.

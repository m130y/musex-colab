# The 411 Fix — `google-colab-cli` 0.8.0

## Symptom

On `google-colab-cli` **0.8.0**, every session creation fails — CPU and GPU
alike:

```text
[colab] Creating session 'demo'...
ColabRequestError: Failed to issue request POST
https://colab.research.google.com/tun/m/assign?nbh=...&variant=GPU&accelerator=T4: Length Required
```

Discovered and proven live on 2026-11-30: with this bug, the CLI cannot
create *any* session, which makes the whole tool unusable.

## Root cause

The CLI's assignment request is a POST **without a body**
(`colab_cli/client.py`, `_issue_request` → `_post_assignment`). Debug logs
(`colab --logtostderr new ...`) show the prepared request even carries
`Content-Length: 0` — and Google's frontend now answers **HTTP 411**:

> `POST requests require a Content-length header.`

Two dead ends, both verified:

- Sending no `Content-Length` at all → 411.
- Sending `Content-Length: 0` explicitly → still 411.

The frontend wants a **non-empty** body.

## Fix

For POST requests that carry no `data`/`json`, send a minimal JSON body:

```python
if method.upper() == "POST" and "data" not in kwargs and "json" not in kwargs:
    kwargs["data"] = b"{}"
    request_headers["Content-Length"] = "2"
```

Proof it works (all after the patch, same account, same CLI):

- CPU session → `READY`
- Tesla T4 session → `READY`, `nvidia-smi` shows the T4 (15,360 MiB,
  driver 580.82, CUDA 13.0), PyTorch 2.14.1 CUDA matmul OK
- `colab stop` clean, zero active sessions afterwards

## What ships here

| File | Purpose |
|---|---|
| `patch_411.py` | Idempotent patcher. Safe to run repeatedly: exits quietly if already patched, if the install is missing, or if the code pattern is gone (likely fixed upstream — it only reports to stderr and changes nothing). |
| `setup.sh` | One-command install/repair: installs `uv` if needed, (re)installs the CLI **with `keyrings.alt`**, applies the patch, and installs the wrapper below. |

## Why a wrapper?

`~/.local/bin/colab` installed by `uv` is a symlink to the real binary.
`setup.sh` replaces it with a tiny bash wrapper that:

1. runs `patch_411.py` (silent, idempotent), then
2. `exec`s the real binary with all arguments.

So the patch re-applies itself on every invocation — e.g. if the tool
environment is rebuilt. **One caveat:** a fresh `uv tool install` /
upgrade replaces the wrapper with the plain symlink again, so re-run
`bash fix/setup.sh` once after any CLI reinstall or upgrade.

> Trivia from the field: the file the patch edits turned out to be
> hardlinked into `uv`'s cache, so the patch once survived a reinstall
> "by accident". Do not rely on that — the wrapper + `setup.sh` are the
> supported guarantee.

## Keyring note (the other silent trap)

Without a keyring backend, the CLI prints:

```text
Warning: Could not save the OAuth token to the OS keyring ...
You will be asked to sign in again on the next command.
```

…and indeed asks for a fresh OAuth login on **every** command. Installing
with `--with keyrings.alt` (as `setup.sh` does) fixes token persistence.
An authorization code consumed before this fix is single-use and cannot
be replayed — expect exactly one extra login after fixing the keyring.

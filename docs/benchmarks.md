# Benchmarks — Tesla T4 on Google Colab (free tier), driven by an AI agent

**Date:** 30 Nov 2026 · **Session type:** single free-tier Colab session via
`google-colab-cli` 0.8.0 · **Runtime:** Tesla T4 15,360 MiB, driver 580.82,
CUDA 13.0, PyTorch 2.14.1+cu130, 2 CPU cores, GPU at 59 °C at start.
Running rate while the session was alive: 1.24 compute units/hour;
account balance 0.00 CU (free tier).

All numbers below come from the runtime's own output during one session
(~13 minutes). Nothing here is a vendor claim.

## Results

| Test | Exact model | Method | Measured result |
|---|---|---|---|
| LLM 7B | `Qwen/Qwen2.5-7B-Instruct` | transformers, bitsandbytes 4-bit, 256 greedy tokens, 16-token warmup | **13.25 tok/s** (19.32 s), 5.49 GB VRAM, model load 223.9 s |
| LLM 3B | `Qwen/Qwen2.5-3B-Instruct` | transformers, fp16, 256 tokens | **21.43 tok/s** (11.94 s), 5.77 GB VRAM |
| Whisper | `openai/whisper-large-v3` | transformers pipeline, fp16 | 11 s JFK clip transcribed in **4.91 s** → **RTF 0.446** (2.2× real-time) |
| Image | `stabilityai/stable-diffusion-xl-base-1.0` | fp16, 1024×1024, 30 steps | **32.99 s per image**, model load 118.4 s |

The generated SDXL sample is in [`assets/sdxl-benchmark.png`](../assets/sdxl-benchmark.png).
The Whisper transcript was verbatim-correct on the test clip:
*"And so my fellow Americans, ask not what your country can do for you,
ask what you can do for your country."*

A separate serving test (vLLM, see
[poc-openai-gateway.md](poc-openai-gateway.md)) reached **≈16 tok/s
end-to-end** for a 7B AWQ model *including* public-tunnel latency —
vLLM is the right tool for interactive serving; raw transformers
generation (row 1) is the floor, not the ceiling.

## What failed, honestly

- **AWQ via transformers failed** — the `gptqmodel` package is not present
  in this Colab image. (vLLM serves AWQ fine via its Marlin kernel; see
  the PoC doc.)
- **bitsandbytes needed help** — it only became visible to the kernel
  after `colab install bitsandbytes` **plus a kernel restart**.
- **faster-whisper failed completely** (large-v3 and medium alike):
  `TypeError: open() got an unexpected keyword argument 'metadata_errors'`
  — a library incompatibility in the image, not a model problem. The
  transformers pipeline ran the same `whisper-large-v3` model without
  issues.

## Caveats

- **Whisper extrapolation:** "10 minutes of audio ≈ 268 s" is *arithmetic*
  from the 11-second clip's RTF (0.446 × 600 s), **not** a measurement.
  Short clips are dominated by fixed overhead; long audio usually does
  better per minute.
- **One session, one night.** Free-tier allocation, disk size, and even
  the hourly rate are dynamic on Colab. Re-run before quoting these
  numbers for a decision.
- Model **load times are real costs** on ephemeral sessions (223.9 s for
  the 7B weights, 118.4 s for SDXL). Budget them into any per-session
  workflow; download results before `colab stop` — `/content` is wiped.

## Session hygiene (verified at the end of the run)

`colab stop` → session list empty → server-side assignments list `[]` →
no orphaned sessions. (The `colab usage` meter lagged at the old rate
for a few minutes after the stop; the assignments list is the source of
truth.)

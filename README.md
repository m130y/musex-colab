<a id="readme-top"></a>

<div align="center">

# 🚀 Muse × Colab — An AI Agent with a GPU

**Give your AI agent a real GPU: operate Google Colab from an agent's shell with the official `google-colab-cli`, fix its session-killing `411` bug, benchmark a Tesla T4, and serve a local LLM as an OpenAI-compatible API.**

[![Colab CLI][badge-cli]][url-colab-cli]
[![GPU][badge-gpu]][url-colab]
[![PyTorch][badge-torch]][url-pytorch]
[![vLLM][badge-vllm]][url-vllm]
[![License][badge-license]][url-license]

[Quickstart](#-quickstart) · [Benchmarks](#-benchmarks-measured-not-marketing) · [The 411 Fix](#-the-411-bug--the-fix) · [OpenAI Gateway PoC](#-poc-serve-a-colab-llm-as-an-openai-api) · [Roadmap](#-roadmap)

</div>

---

<details>
<summary><strong>Table of Contents</strong></summary>
<ol>
  <li><a href="#-what-is-this">What is this?</a></li>
  <li><a href="#-architecture">Architecture</a></li>
  <li><a href="#-quickstart">Quickstart</a></li>
  <li><a href="#-benchmarks-measured-not-marketing">Benchmarks (measured, not marketing)</a></li>
  <li><a href="#-the-411-bug--the-fix">The 411 Bug &amp; The Fix</a></li>
  <li><a href="#-poc-serve-a-colab-llm-as-an-openai-api">PoC: Serve a Colab LLM as an OpenAI API</a></li>
  <li><a href="#-security--colab-tos">Security &amp; Colab ToS</a></li>
  <li><a href="#-repository-layout">Repository Layout</a></li>
  <li><a href="#-roadmap">Roadmap</a></li>
  <li><a href="#-contributing">Contributing</a></li>
  <li><a href="#-license">License</a></li>
</ol>
</details>

---

## 🤔 What is this?

Modern AI agents (here: **Muse**, Meta's personal AI agent) can run shell commands on their own Linux VM — but that VM has **no GPU**. Google Colab has GPUs, and since 2026 Google ships an **official CLI** for it: [`google-colab-cli`](https://github.com/googlecolab/google-colab-cli) (Apache-2.0, PyPI package `google-colab-cli`, binary `colab`).

This repository documents — with **measured numbers, not claims** — a complete, working setup built and verified live in one night (29–30 Nov 2026):

- ✅ An agent provisions and drives Colab **Tesla T4** sessions end-to-end (`new → exec → stop`)
- 🐛 A real bug in CLI **0.8.0** (`411 Length Required` on every `colab new`) — root-caused and fixed with a permanent, idempotent patch ([`fix/`](fix/))
- 📊 Honest T4 benchmarks: LLM, Whisper, and SDXL ([`docs/benchmarks.md`](docs/benchmarks.md))
- 🌐 A proof of concept: **vLLM + an API key + a public tunnel** turns the Colab session into an OpenAI-compatible endpoint you can register in your own LLM gateway ([`docs/poc-openai-gateway.md`](docs/poc-openai-gateway.md))
- 🧠 A reusable **agent skill** ([`SKILL.md`](SKILL.md)) that encodes the operating rules: always name sessions, always stop them, how to kill orphaned sessions, and how OAuth re-login works

> ⚠️ **Read the [Security & ToS](#-security--colab-tos) section before serving anything from a free runtime.** This is a per-session setup (max ~12 h), not a production hosting recipe.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🏗️ Architecture

```mermaid
flowchart LR
    U["👤 You<br/>(natural language)"] --> A["🤖 AI Agent<br/>(Linux VM, shell access)"]
    A -->|"colab new / exec / stop<br/>OAuth 2.0"| C["☁️ Google Colab<br/>Tesla T4 · Jupyter kernel"]
    C -->|"vLLM :8000<br/>--api-key"| T["🔀 HTTPS tunnel<br/>(public URL, per-session)"]
    T -->|"Bearer key"| G["🧭 Your OpenAI-compatible<br/>LLM gateway / apps"]
```

Key facts about the connection:

- **No browser automation, no cookie extraction.** Auth is official OAuth 2.0 (copy-paste code flow) or ADC via `gcloud`. The refresh token lives in your local keyring.
- The CLI talks to Google's official backends; a session is a live Jupyter kernel on a rented VM. Kernel state **persists between `colab exec` calls** in the same session; `/content` is the working directory and is **ephemeral** — download results before you stop.
- Google designed this for agents: the CLI even bundles its own agent skill (`colab skill`). [`SKILL.md`](SKILL.md) in this repo is a field-tested operator layer on top of it.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## ⚡ Quickstart

> **Prerequisites:** Linux or macOS (Windows → WSL2), Python 3.12+, a Google account. **Use a secondary Google account for experiments** — the CLI token acts as that account on Colab.

**1. Install the CLI (with the persistence fix for its keyring):**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh   # if uv is missing
uv tool install --with keyrings.alt google-colab-cli
colab version   # → 0.8.0
```

> `keyrings.alt` matters: without a keyring backend, the OAuth token is **not saved** and you will be asked to log in on *every* command.

**2. Apply the 411 fix** (required on 0.8.0 — see [below](#-the-411-bug--the-fix)):

```bash
bash fix/setup.sh   # installs the idempotent patch + a self-healing wrapper
```

**3. Log in once (human step):** run any command, open the Google authorization URL it prints, approve, and paste the authorization code back:

```bash
colab sessions   # prints the OAuth URL on first run; ends with your (empty) session list
colab usage      # check your compute-unit balance & current rate
```

**4. Rent a GPU, use it, release it:**

```bash
colab new -s demo --gpu T4
colab exec -s demo -f your_script.py     # runs on the T4; kernel state persists
colab status -s demo
colab stop -s demo                        # ALWAYS stop — idle sessions burn quota
colab sessions                            # verify: no active sessions
```

One-shot shortcut (provision → run → teardown in a single command):

```bash
colab run --gpu T4 your_script.py
```

**5. (Optional) Serve an LLM from the session** — follow [`docs/poc-openai-gateway.md`](docs/poc-openai-gateway.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🎬 Live Demo

![Terminal demo: colab run provisions a Tesla T4, runs a PyTorch script, and tears the session down](assets/demo.gif)

*One command — `colab run --gpu T4 demo_gpu.py` — provisions a free-tier Tesla T4, runs the script, and stops the session automatically. Real captured terminal output (1 Dec 2026), not a mockup.*

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 📊 Benchmarks (measured, not marketing)

Measured live on a **free-tier Tesla T4** (15,360 MiB, driver 580.82, CUDA 13.0, PyTorch 2.14.1+cu130, 2 CPU cores), 30 Nov 2026. Full methodology and caveats: [`docs/benchmarks.md`](docs/benchmarks.md).

| Test | Model (exact) | Method | Measured result |
|---|---|---|---|
| LLM 7B | `Qwen/Qwen2.5-7B-Instruct` | transformers, bitsandbytes 4-bit, 256 greedy tokens | **13.25 tok/s** · 5.49 GB VRAM |
| LLM 3B | `Qwen/Qwen2.5-3B-Instruct` | transformers, fp16, 256 tokens | **21.43 tok/s** · 5.77 GB VRAM |
| LLM serving | `Qwen/Qwen2.5-7B-Instruct-AWQ` | **vLLM 0.34.0** + public tunnel | **≈16 tok/s end-to-end** (incl. network) |
| Speech | `openai/whisper-large-v3` | transformers pipeline, fp16 | 11 s clip in **4.91 s** · **RTF 0.446** (2.2× real-time) |
| Image | `stabilityai/stable-diffusion-xl-base-1.0` | fp16, 1024×1024, 30 steps | **32.99 s / image** |

![Sample image generated during the SDXL benchmark](assets/sdxl-benchmark.png)

*The SDXL sample above was generated on the free T4 during the benchmark run (model load 118.4 s, generation 32.99 s).*

**Practical reading:** a free T4 is plenty for 7B-class inference, transcription, embeddings, and occasional image generation. It is **not** a production inference server — see the limits in the docs.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🐛 The 411 Bug & The Fix

On `google-colab-cli` **0.8.0**, *every* `colab new` (CPU and GPU alike) fails:

```text
ColabRequestError: Failed to issue request POST
https://colab.research.google.com/tun/m/assign?... : Length Required
```

**Root cause (verified from debug logs):** the CLI sends the assignment POST with an **empty body**. The prepared request even carries `Content-Length: 0` — and Google's frontend now rejects that with **HTTP 411** ("POST requests require a Content-length header"). Setting `Content-Length: 0` explicitly does **not** help; the body must be non-empty.

**Fix:** for POSTs without a body, send a minimal JSON body instead:

```python
kwargs["data"] = b"{}"
request_headers["Content-Length"] = "2"
```

This repo ships the fix as an **idempotent patch script + a self-healing wrapper** so it survives reinstalls: [`fix/`](fix/) — see [`fix/README.md`](fix/README.md) for the full story and the one-command recovery (`fix/setup.sh`).

> If a future CLI release fixes this upstream, the patch script detects that its pattern is gone, reports it, and changes nothing.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🌐 PoC: Serve a Colab LLM as an OpenAI API

Verified end-to-end (30 Nov 2026):

1. **vLLM 0.34.0** inside the T4 session serves `Qwen/Qwen2.5-7B-Instruct-AWQ` (5.29 GiB) on `:8000` with `--api-key <KEY>`.
2. A **Cloudflare quick tunnel** exposes it at a public `https://<random>.trycloudflare.com` URL.
3. From an external host: `GET /v1/models` + key → **200** · chat **without** key → **401** · chat with key → **200**, real answers, ≈16 tok/s end-to-end.
4. Register it in **your own OpenAI-compatible gateway** as a custom provider (name e.g. `poc-colab-t4`, base URL `<tunnel-url>/v1`, model, key).

Full recipe, pitfalls, and lessons (including: *verify your gateway's "trial" instance really uses an isolated database — ours didn't*): [`docs/poc-openai-gateway.md`](docs/poc-openai-gateway.md).

**Hard limits of this pattern:** quick-tunnel URLs are random and **change every session** (update the gateway's base URL each time) · free sessions cap at ~12 h and can be reclaimed · this is a proof of concept, not hosting.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🔐 Security & Colab ToS

- **Your OAuth token is powerful.** It acts as your Google account on Colab. It is stored in your OS keyring / local CLI config — protect the machine it lives on, use a **secondary Google account** for experiments, and revoke access if a machine is lost.
- **Never commit secrets.** API keys, OAuth tokens, and tunnel credentials do not belong in this (or any) repo — see [SECURITY.md](SECURITY.md) and the provided `.gitignore`.
- **Colab terms, honestly:** using Google's official CLI is the sanctioned path. But Colab's FAQ restricts using **free runtimes without a positive compute-unit balance** for remote-control / notebook-UI-bypass patterns, and runtimes can be terminated at any time. Prohibited on **all** tiers: crypto mining, file/media hosting, proxies, torrenting, password cracking, deepfakes, and multi-account quota abuse. Keep free-tier sessions **short, modest, and always stopped** — or hold a paid balance. This project is an experiment/PoC pattern, not a way to run a free production API.
- **Free-tier reality:** GPU allocation is dynamic and unpublished (no promised hours); a session maxes at ~12 h; idle sessions are reclaimed (community-observed ≈90 min); disk size varies by session pool.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🛡️ Session Guard (`colab_guard.py`)

Free sessions left running burn compute units silently. `colab_guard.py` lists your account's assignments — the source of truth, never the laggy CU meter — and flags any whose endpoint is **not tracked by a local `colab-cli` session** (orphan candidates). It is dry-run by default: nothing is terminated without `--kill-orphans`, each termination asks first (unless `--yes`), and the result is verified by re-listing afterwards.

```bash
PY=~/.local/share/uv/tools/google-colab-cli/bin/python
$PY colab_guard.py                    # list + flag orphans (terminates nothing)
$PY colab_guard.py --kill-orphans     # terminate orphans, confirming each
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 📂 Repository Layout

```text
.
├── README.md                  # you are here
├── SKILL.md                   # agent skill: Colab GPU operator rules
├── colab_guard.py             # list assignments, flag & terminate orphan sessions
├── fix/
│   ├── patch_411.py           # idempotent patch for the 411 bug
│   ├── setup.sh               # one-command install/repair (patch + wrapper)
│   └── README.md              # the 411 story, in detail
├── docs/
│   ├── benchmarks.md          # full benchmark methodology & results
│   └── poc-openai-gateway.md  # vLLM + API key + tunnel + gateway recipe
├── assets/
│   └── sdxl-benchmark.png     # SDXL sample generated on the free T4
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── CHANGELOG.md
└── LICENSE                    # MIT
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🗺️ Roadmap

- [x] Agent-driven Colab T4 sessions via the official CLI (verified live)
- [x] Permanent fix for the 411 bug on CLI 0.8.0
- [x] Measured benchmarks: LLM / Whisper / SDXL on a free T4
- [x] PoC: vLLM + API key + tunnel as an OpenAI-compatible endpoint
- [ ] Register the endpoint in a gateway **while the session is live** and verify a routed call end-to-end
- [ ] Swap the served model to an **uncensored** build: `huihui-ai/Qwen2.5-7B-Instruct-abliterated-v2` (same base model, refusal-abliterated; serve via vLLM `--quantization bitsandbytes`; GGUF via llama.cpp as fallback) — fallback model: `dphn/Dolphin3.0-Llama3.1-8B`
- [ ] One-command session launcher that also refreshes the gateway base URL for the new tunnel
- [ ] Re-check whether newer CLI releases fix the 411 bug upstream; retire the patch when they do

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🤝 Contributing

Issues and PRs are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). Found a security problem? Please follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

## 📄 License

Released under the [MIT License](LICENSE). This project is not affiliated with Google, Meta, or the Colab team; "Google Colab" and related names are trademarks of Google.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

---

<div align="center">

Maintained by **130y.tech**

</div>

<!-- Reference-style links -->
[badge-cli]: https://img.shields.io/badge/google--colab--cli-0.8.0-4285F4?style=for-the-badge&logo=googlecolab&logoColor=white
[badge-gpu]: https://img.shields.io/badge/GPU-Tesla%20T4%2015GB-76B900?style=for-the-badge&logo=nvidia&logoColor=white
[badge-torch]: https://img.shields.io/badge/PyTorch-2.14.1-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white
[badge-vllm]: https://img.shields.io/badge/vLLM-0.34.0-orange?style=for-the-badge
[badge-license]: https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge
[url-colab-cli]: https://github.com/googlecolab/google-colab-cli
[url-colab]: https://colab.research.google.com/
[url-pytorch]: https://pytorch.org/
[url-vllm]: https://github.com/vllm-project/vllm
[url-license]: LICENSE

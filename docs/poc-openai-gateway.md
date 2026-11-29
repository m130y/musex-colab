# PoC — Serve a Colab LLM as an OpenAI-Compatible API (with an API key)

**Status:** proven end-to-end on 30 Nov 2026, except the final gateway
registration, which was blocked by a *dashboard login gate* (not by any
technical layer) — see [Step 4](#step-4--register-in-your-gateway).

**Idea:** a Colab session is just a rented Linux VM with a GPU. Run an
OpenAI-compatible inference server inside it, protect it with an API key,
expose it through a public tunnel, and any OpenAI-compatible client —
including your own self-hosted LLM gateway/router — can use a free
Tesla T4 as if it were a cloud provider.

> ⚠️ This is a **proof of concept / per-session pattern** (free sessions
> cap at ~12 h, tunnel URLs change every session). Read the main
> README's *Security & Colab ToS* section before adopting it.

## Architecture

```text
Your LLM gateway ──HTTPS + Bearer KEY──▶ Public tunnel (per-session URL)
        (any OpenAI-                     │  https://<random>.trycloudflare.com
         compatible router)              ▼
                    Google Colab (free) · Tesla T4
                    vLLM 0.34.0 · Qwen2.5-7B-Instruct-AWQ · :8000 · --api-key
```

## Step 1 — Start a GPU session

```bash
colab new -s poc --gpu T4
colab exec -s poc -f check_gpu.py   # nvidia-smi: Tesla T4, 15,360 MiB, driver 580.82
```

## Step 2 — Serve the model with vLLM + an API key

Generate a strong random key and keep it in a **local file outside any
repo** (e.g. `~/colab-poc/api-key.txt`, `chmod 600`). Never print it in
logs or commit it.

```bash
colab install -s poc vllm
```

vLLM 0.34.0 installed cleanly next to Colab's bundled torch — no
downgrade needed. Start the server as a persistent background process
inside the runtime (separate from the Jupyter kernel), with the key
passed via an environment variable:

```bash
python -m vllm.entrypoints.openai.api_server \
  --model Qwen/Qwen2.5-7B-Instruct-AWQ \
  --port 8000 --host 0.0.0.0 \
  --api-key "$YOUR_KEY" \
  --gpu-memory-utilization 0.92 \
  --max-model-len 4096 \
  --enforce-eager
```

Field notes for the T4 (sm75):

- FlashAttention-2 is **not** supported on sm75 → vLLM automatically
  falls back to its Triton attention backend. That's expected, not an
  error.
- AWQ runs through the Marlin kernel; the 7B AWQ weights loaded in
  **5.29 GiB**.
- Health check from inside Colab: `GET /v1/models` with the Bearer key
  → **200**.

## Step 3 — Expose it through a tunnel

Download `cloudflared` inside the runtime and open a quick tunnel:

```bash
cloudflared tunnel --url http://localhost:8000
# → https://<random-words>.trycloudflare.com
```

Quick-tunnel URLs are random and **die with the session**. That is the
single most important operational fact of this whole pattern.

### Verify from an external host (verified results)

| Test | Result |
|---|---|
| `GET /v1/models` + Bearer key | **200** (0.34 s), correct model list |
| `POST /v1/chat/completions` **without** key | **401** `{"error":"Unauthorized"}` — the key gate works |
| `POST /v1/chat/completions` + key | **200** (4.50 s total), real, correct answer; usage 52 prompt + 73 completion tokens |

Rough throughput: 73 tokens / 4.50 s ≈ **16 tok/s end-to-end**,
*including* tunnel latency and prompt processing — pure generation is
faster.

> **Testing-location gotcha:** in our run, requests to the tunnel domain
> from one cloud VM were blocked at the CDN edge (403 "Your request was
> blocked" — that VM's egress IP range is bot-filtered), while the exact
> same requests from a regular server passed perfectly. If your tunnel
> tests fail from one machine, retest from another network before
> blaming the setup.

## Step 4 — Register in your gateway

Add a custom OpenAI-compatible provider to your gateway:

| Field | Value |
|---|---|
| Name | `poc-colab-t4` |
| Type | Custom / OpenAI-compatible |
| Base URL | `<your-tunnel-url>/v1` — **must be updated every new session** |
| API key | the key from your local key file |
| Model | `Qwen/Qwen2.5-7B-Instruct-AWQ` (or whatever you actually served) |

**Where our run stopped (honest status):** every technical layer above
was verified. The registration itself was blocked because the gateway's
management API requires a dashboard login (password-only, with a
lockout after failed attempts). We deliberately did **not** guess
credentials. Registration is a 2-minute manual step for the gateway's
owner *while a session is live* — which is also the only moment it
makes sense, since the base URL dies with the session.

### Two registration lessons (learned by verification, not by damage)

1. **A saved-looking form is not a saved connection.** After the owner
   registered the provider once, a read-only database check showed *no
   new connection row at all* — the submit had silently not persisted.
   Always verify afterwards: the connection must be **visible in the
   gateway's connection list** (and, if you can, in its storage) before
   you call it done.
2. **Verify your gateway's isolation claims.** In our setup, a gateway
   instance believed to be an isolated *trial* turned out to open the
   **same database file as the production router** (proven via
   `/proc/<pid>/fd`). Its dedicated trial database sat empty and unused.
   Adding a connection to the "trial" would have written into
   production data. Check where your gateway process actually points
   before trusting any "sandbox" instance.

## Step 5 — Shut down cleanly

```bash
colab stop -s poc
colab sessions   # must be empty; also confirm the assignments list is []
```

The gateway entry stays registered but goes offline — expected for a
per-session provider. The temporary key copy used for testing on the
gateway host should be deleted after the tests.

## Re-run recipe (≈10 minutes once weights are cached)

1. `colab new -s poc --gpu T4`
2. `colab install -s poc vllm`; start the vLLM server (key via env var)
3. Start the tunnel; note the new URL
4. From the gateway host: `curl -H "Authorization: Bearer $KEY" <url>/v1/models` → 200
5. **Update the provider's base URL in your gateway to `<url>/v1`** ← the step everyone forgets
6. Use it; `colab stop -s poc` when done

## Roadmap for this PoC

- Register + verify a routed gateway call end-to-end during a live session.
- Swap the served model to an **uncensored** build with the same base:
  `huihui-ai/Qwen2.5-7B-Instruct-abliterated-v2` (refusal-abliterated;
  near-identical benchmark scores to the original). It ships fp16
  weights only, so serve it in vLLM with `--quantization bitsandbytes`
  (≈5–6 GB VRAM on a T4); a GGUF build
  (`QuantFactory/Qwen2.5-7B-Instruct-abliterated-v2-GGUF`) enables a
  llama.cpp fallback. Fallback model overall:
  `dphn/Dolphin3.0-Llama3.1-8B`.
- Automate steps 1–5 into a single launcher command.

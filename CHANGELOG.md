# Changelog

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Changed

- Documentation is now English-only (the short Indonesian summary in the
  README was removed).
- Publisher branding set to **130y.tech** (README footer, LICENSE
  copyright).

## [0.1.0] — 2026-11-30

### Added

- Initial public package, distilled from a live, verified build
  (29–30 Nov 2026):
  - Agent-driven Google Colab sessions via the official
    `google-colab-cli` 0.8.0 (Tesla T4 verified end-to-end).
  - `fix/` — idempotent patch + self-healing wrapper for the CLI's
    `411 Length Required` bug, with the full root-cause write-up.
  - `docs/benchmarks.md` — measured T4 benchmarks (LLM 7B/3B, Whisper
    large-v3, SDXL) including honest failure notes.
  - `docs/poc-openai-gateway.md` — vLLM + API key + tunnel PoC serving a
    Colab LLM as an OpenAI-compatible endpoint, with gateway
    registration lessons.
  - `SKILL.md` — the Colab GPU operator skill for AI agents, including
    orphan-session cleanup.

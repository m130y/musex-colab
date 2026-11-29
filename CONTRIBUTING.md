# Contributing

Thanks for helping improve this project! Contributions of every size are
welcome — measured benchmarks, compatibility reports, documentation fixes,
and code.

## Ground rules

- Be kind and follow the [Code of Conduct](CODE_OF_CONDUCT.md).
- **Measured, not marketing.** Numbers in this repo come from real runs.
  If you contribute a benchmark, include: exact model id, method/flags,
  hardware (from `nvidia-smi`), versions, date, and what failed.
- **No secrets, ever.** Never commit API keys, OAuth tokens, tunnel
  credentials, or real per-session tunnel URLs. Use placeholders like
  `<your-tunnel-url>`. See [SECURITY.md](SECURITY.md).
- **Respect Colab's terms.** Contributions must not promote ToS abuse
  (mining, hosting, proxies, quota evasion, multi-account tricks).

## How to contribute

1. **Open an issue first** for anything bigger than a typo — use the
   templates in `.github/ISSUE_TEMPLATE/`.
2. Fork the repo and create a topic branch:
   `git checkout -b feat/short-description` (or `fix/…`, `docs/…`).
3. Make your change. Keep commits small and use
   [Conventional Commits](https://www.conventionalcommits.org/)
   (`feat:`, `fix:`, `docs:`, `chore:` …).
4. If you touch the shell/Python scripts, run a syntax check
   (`bash -n`, `python3 -m py_compile`) and keep the patch script
   **idempotent** — running it twice must be harmless.
5. Open a pull request and fill in the PR template. Explain *how you
   verified* the change (commands + observed output beat assertions).

## Reproducing the setup

Follow the README Quickstart. The two traps that bite everyone:

- CLI installed **without** `keyrings.alt` → login prompt on every command.
- CLI 0.8.0 **without** the 411 patch → `colab new` always fails.

`bash fix/setup.sh` handles both.

## Reporting bugs

Include: CLI version (`colab version`), OS, the exact command, the full
error (redact tokens/URLs with session-specific values), and the output of
`colab --logtostderr <command>` if relevant.

#!/bin/bash
# One-command install / repair for google-colab-cli + the 411 fix.
#
# What it does:
#   1. Installs uv if missing.
#   2. (Re)installs google-colab-cli WITH keyrings.alt — without a keyring
#      backend the OAuth token is never saved and every command re-prompts
#      for login.
#   3. Applies the idempotent 411 patch (see patch_411.py / README.md here).
#   4. Replaces ~/.local/bin/colab with a small wrapper that re-applies the
#      patch on every invocation before exec'ing the real binary — so the
#      fix survives normal use. NOTE: a `uv tool install` replaces the
#      wrapper with a plain symlink again, so re-run this script after any
#      CLI reinstall/upgrade.
#   5. Verifies with `colab version` and `colab sessions`.
#
# OAuth login itself stays a manual, human step (copy-paste code flow).
set -e
export PATH="$HOME/.local/bin:$PATH"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv tool install --force --with keyrings.alt google-colab-cli
mkdir -p ~/.local/share/colab-cli-fix
cp "$(dirname "$0")/patch_411.py" ~/.local/share/colab-cli-fix/patch_411.py
python3 ~/.local/share/colab-cli-fix/patch_411.py
REAL=$(readlink -f ~/.local/share/uv/tools/google-colab-cli/bin/colab)
rm -f ~/.local/bin/colab
printf '#!/bin/bash\npython3 "$HOME/.local/share/colab-cli-fix/patch_411.py" 2>/dev/null\nexec "%s" "$@"\n' "$REAL" > ~/.local/bin/colab
chmod +x ~/.local/bin/colab
colab version
timeout 30 colab sessions < /dev/null || true
echo "DONE: 411 patch active, wrapper installed."

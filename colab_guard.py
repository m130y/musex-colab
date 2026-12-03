#!/usr/bin/env python3
"""colab_guard.py — guard against orphaned Google Colab sessions.

An "orphan" here means: an assignment that exists on your Colab account
(according to the assignments list, which is the source of truth) but whose
endpoint is NOT tracked by any local colab-cli session. Orphans keep burning
compute units silently; this tool lists them and can terminate them.

Usage (run with the google-colab-cli tool environment's Python, e.g.
~/.local/share/uv/tools/google-colab-cli/bin/python colab_guard.py):

    python colab_guard.py                 # list assignments, mark orphans (dry-run)
    python colab_guard.py --list          # same, plain list only
    python colab_guard.py --kill-orphans  # terminate orphans, asks y/N per session
    python colab_guard.py --kill-orphans --yes   # terminate orphans without asking

Safety: without --kill-orphans nothing is ever terminated. The compute-unit
meter is never used for decisions (it can lag); only the assignments list is.
"""

import argparse
import sys

from colab_cli.common import State


def fmt(value) -> str:
    """Render enum-ish values readably."""
    return getattr(value, "value", str(value))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="List Colab assignments and optionally terminate orphans."
    )
    parser.add_argument(
        "--list", action="store_true", help="list assignments and exit (default view)"
    )
    parser.add_argument(
        "--kill-orphans",
        action="store_true",
        help="terminate assignments not tracked by any local session",
    )
    parser.add_argument(
        "--yes", action="store_true", help="do not ask for confirmation per session"
    )
    args = parser.parse_args()

    state = State()
    client = state.client

    # Source of truth #1: what the account actually has assigned.
    assignments = client.list_assignments()
    # Source of truth #2: what this machine's colab-cli tracks locally.
    known_endpoints = {s.endpoint for s in state.store.list().values()}

    if not assignments:
        print("No active assignments. Nothing is burning compute units.")
        return 0

    orphans = []
    print(f"{'ENDPOINT':<28} {'ACCEL':<8} {'VARIANT':<10} {'SHAPE':<10} STATUS")
    for a in assignments:
        tracked = a.endpoint in known_endpoints
        status = "tracked (local session)" if tracked else "ORPHAN CANDIDATE"
        if not tracked:
            orphans.append(a)
        print(
            f"{a.endpoint:<28} {fmt(a.accelerator):<8} {fmt(a.variant):<10} "
            f"{fmt(a.machine_shape):<10} {status}"
        )

    if not orphans:
        print("\nNo orphans: every assignment is tracked by a local session.")
        return 0

    print(f"\n{len(orphans)} orphan candidate(s) found.")
    if not args.kill_orphans:
        print(
            "Dry-run: nothing terminated. Re-run with --kill-orphans to terminate them."
        )
        return 0

    killed = 0
    for a in orphans:
        if not args.yes:
            answer = input(f"Terminate orphan {a.endpoint}? [y/N] ").strip().lower()
            if answer != "y":
                print(f"  skipped {a.endpoint}")
                continue
        client.unassign(a.endpoint)
        killed += 1
        print(f"  terminated {a.endpoint}")

    # Verify end state from the source of truth, not from our own actions.
    remaining = {x.endpoint for x in client.list_assignments()}
    still = [a.endpoint for a in orphans if a.endpoint in remaining]
    print(f"\nTerminated {killed}. Verification re-list: {len(remaining)} assignment(s) left.")
    if still:
        print(f"WARNING: still present after unassign: {', '.join(still)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

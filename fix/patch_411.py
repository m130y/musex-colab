#!/usr/bin/env python3
"""Idempotent patch for google-colab-cli 0.8.0 bug 411 Length Required.
Google's frontend rejects POST with empty body (Content-Length 0).
Fix: POST without body gets data=b"{}" + Content-Length: 2.
Safe to run repeatedly; exits 0 whether patched, already patched, or not found."""
import glob, pathlib, sys
paths = glob.glob(str(pathlib.Path.home() / ".local/share/uv/tools/google-colab-cli/lib/python*/site-packages/colab_cli/client.py"))
if not paths:
    sys.exit(0)
p = pathlib.Path(paths[0])
t = p.read_text()
if 'kwargs["data"] = b"{}"' in t:
    sys.exit(0)  # already patched
old = """        response = self.session.request(
            method, endpoint, headers=request_headers, params=params, **kwargs
        )"""
new = """        if method.upper() == "POST" and "data" not in kwargs and "json" not in kwargs:
            kwargs["data"] = b"{}"
            request_headers["Content-Length"] = "2"
        response = self.session.request(
            method, endpoint, headers=request_headers, params=params, **kwargs
        )"""
if old not in t:
    print("patch_411: pattern not found (newer CLI version may have fixed this upstream)", file=sys.stderr)
    sys.exit(0)
p.write_text(t.replace(old, new))
print("patch_411: applied", file=sys.stderr)

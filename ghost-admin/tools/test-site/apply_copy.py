#!/usr/bin/env python3
"""Load the approved website copy into the LOCAL test site, then read it back.
The copy is in approved-copy.json. Exits 1 if anything does not read back."""
import argparse
import copy_core as core
from api import Ghost

a = argparse.ArgumentParser(); a.add_argument("--port", default="2368"); a = a.parse_args()
g = Ghost(a.port); g.login()
copy, before = core.load(), core.read(g)
changes, skipped = core.plan(copy, before)
for c in changes:
    core.write(g, c)
wrong = core.verify(copy, before, core.read(g))
print(("FAIL  " if wrong else "PASS  ") + f"approved copy: {len(changes)} items loaded and read back {wrong or ''}")
if skipped:
    print(f"NOTE  {len(skipped)} copy items skipped: " + "; ".join(skipped))
raise SystemExit(bool(wrong))

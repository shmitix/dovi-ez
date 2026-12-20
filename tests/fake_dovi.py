#!/usr/bin/env python3
"""Faux dovi_convert pour les tests : même interface, pas de traitement vidéo."""
import os
import sys
from pathlib import Path

args = sys.argv[1:]
log = os.environ.get("FAKE_LOG")
if log:
    with open(log, "a", encoding="utf-8") as f:
        f.write(" ".join(args) + "\n")

cmd = args[0]
target = Path(args[1])

if cmd == "scan":
    mode = target.read_text(encoding="utf-8").strip() if target.exists() else ""
    print("---------------------------------------------------")
    print(f"File:   {target.name}")
    if mode == "p8":
        print("Status: DV Profile 8.1")
        print("Action: IGNORE")
    elif mode == "simple":
        print("Status: DV Profile 7 FEL (Simple)")
        print("Action: CONVERT*")
    else:
        print("Status: DV Profile 7 MEL (Safe)")
        print("Action: CONVERT")
    print("---------------------------------------------------")
elif cmd == "convert":
    rc = int(os.environ.get("FAKE_CONVERT_RC", "0"))
    if rc == 0:
        target.write_text("converted\n", encoding="utf-8")
        print(f"fake converting {target}")
    else:
        print(f"fake conversion failed for {target}")
    sys.exit(rc)

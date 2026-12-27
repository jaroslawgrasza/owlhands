"""Reguły gestów z patrzenie/gesty.swift na dłoniach narysowanych z liczb (gesty_reguly.swift). Kamery nie dotyka."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TU = Path(__file__).parent
with tempfile.TemporaryDirectory() as k:
    shutil.copy(TU / "gesty_reguly.swift", Path(k) / "main.swift")   # kod poza funkcjami wolno trzymać tylko w main.swift
    subprocess.run(["swiftc", str(TU.parent / "patrzenie/gesty.swift"), f"{k}/main.swift", "-o", f"{k}/reguly"], check=True)
    w = subprocess.run([f"{k}/reguly"], capture_output=True, text=True)
print(w.stdout.replace("ŹLE:", "FAIL"))
print("PASS reguły gestów" if w.returncode == 0 else "FAIL reguły gestów")
sys.exit(w.returncode)

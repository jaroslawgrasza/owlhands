"""Ten sam test po angielsku i po hiszpańsku: język wybiera się raz, przy wczytywaniu plików, więc każdy potrzebuje osobnego procesu.

    from w_jezyku import J      # pierwszy import w teście; dalej J to „en” albo „es”
"""
import os
import subprocess
import sys

J = os.environ.get("OWLHANDS_JEZYK")
if J is None:
    kody = []
    for j in ("en", "es"):
        print(f"---- {j}", flush=True)
        kody.append(subprocess.run([sys.executable, "-u", *sys.argv], env=os.environ | {"OWLHANDS_JEZYK": j}).returncode)
    sys.exit(max(map(abs, kody)))

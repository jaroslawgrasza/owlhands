"""Klucz do rozpoznawania mowy (Soniox): ten ze środowiska, np. z ~/.zshrc, a gdy go tam nie ma, ten z pęku kluczy Maca.

Do pęku wkłada go okienko Owlhands.app przy pierwszym starcie. Nie przechodzi więc przez plik, terminal ani agenta, który instalował program."""
import os
import subprocess

USLUGA = "owlhands-soniox"
BRAK = 78   # kod wyjścia (EX_CONFIG), po którym Owlhands.app pyta o klucz, zamiast zgłaszać awarię


def wczytaj():
    if os.environ.get("SONIOX_API_KEY") or os.environ.get("SONIOX_API_KEY_EU"):
        return
    try:
        p = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", USLUGA, "-w"], capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return
    if p.returncode == 0 and p.stdout.strip():
        os.environ["SONIOX_API_KEY"] = p.stdout.strip()

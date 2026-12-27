"""Odpowiedź w notchu: cała naraz, z tytułem tylko przy wyjaśnieniu, i czas, przez który Python uważa notch za zajęty."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from wyspa import PROGRAM, bez_znakow, czas_czytania, rozloz, sierotki, zbuduj  # noqa: E402

BLEDY = []
TWARDA = chr(160)
TEKSTY = [
    "Gotowe.",
    "Pociąg odjeżdża o **17:42**.",
    "Przekazałam agentowi, że chodzi o oficjalną aplikację. Sprawdza, czy jest na tym Macu, żebym mogła w niej pisać.",
    "Nie takie samo. Tamta ma pełną treść ok. 21 tys. aktów, więc w samych przepisach jest szersza, ale jej dokumentacja nie wspomina "
    "o projektach ustaw z rządu, Sejmu, Senatu i od Prezydenta, które my pokazujemy. Czy to wszystkie obowiązujące akty, tego nie wiem, sprawdzić?",
    "Dłużej: Czemu rata rośnie\\nBank dolicza **WIBOR**, a ten idzie w górę.\\n- W marcu było 5,8 procent.\\n- Teraz jest 6,1.",
]


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:500]}"))
    if not warunek:
        BLEDY.append(opis)


zbuduj()
tresci = [rozloz(t)["tekst"] for t in TEKSTY]
wynik = subprocess.run([str(PROGRAM), "--uklad"], input="\n".join(sierotki(t).replace("\n", "\\n") for t in tresci) + "\n", capture_output=True, text=True, check=True)
uklady = [json.loads(w) for w in wynik.stdout.splitlines()]
sprawdz(len(uklady) == len(TEKSTY), "każda odpowiedź ma swój układ", wynik.stdout)


def litery(t: str) -> str:
    return "".join(c for c in t if c.isalnum())


for tekst, u in zip(tresci, uklady):
    sprawdz(litery("".join(u["wiersze"])) == litery(tekst), f"nic nie ginie: {tekst[:30]}", u)
    sprawdz(u["wys"] < 420, f"mieści się naraz: {tekst[:30]}", u)
    zapas = czas_czytania(tekst) - u["trwa"]
    sprawdz(-0.05 <= zapas <= 2.5, f"Python czeka, aż da się ją przeczytać: {tekst[:30]}", zapas)

d = rozloz(TEKSTY[-1])
sprawdz(d == {"tekst": "Bank dolicza **WIBOR**, a ten idzie w górę.\n- W marcu było 5,8 procent.\n- Teraz jest 6,1.", "tytul": "Czemu rata rośnie", "dlugie": True}, "wyjaśnienie ma tytuł i czeka na zamknięcie", d)
sprawdz(rozloz("Dłużej: Gotowe.") == {"tekst": "Gotowe"}, "sam tytuł to zwykła odpowiedź", rozloz("Dłużej: Gotowe."))
sprawdz("dlugie" not in rozloz(TEKSTY[3]), "samo to, że jest dłuższa, nie robi z niej wyjaśnienia")
sprawdz(bez_znakow(TEKSTY[1]) == "Pociąg odjeżdża o 17:42.", "do dziennika i głosu idzie bez gwiazdek", bez_znakow(TEKSTY[1]))
sprawdz(bez_znakow(TEKSTY[-1]) == "Czemu rata rośnie. Bank dolicza WIBOR, a ten idzie w górę. W marcu było 5,8 procent. Teraz jest 6,1.", "a lista zamienia się w zdania", bez_znakow(TEKSTY[-1]))
sprawdz(sierotki("Idę z psem\ni kotem") == f"Idę z{TWARDA}psem\ni{TWARDA}kotem", "jednoliterowe słowa nie zostają na końcu wiersza", sierotki("Idę z psem\ni kotem"))

print("\nBŁĘDY:" if BLEDY else "\nWszystko przeszło.", *BLEDY)
sys.exit(bool(BLEDY))

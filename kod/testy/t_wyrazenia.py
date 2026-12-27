"""Żadne wyrażenie regularne nie może zamrozić Sowy na długim słowie bez spacji (adres, hash, ścieżka) ani na długim tekście z ekranu.
24.12.2026 szukanie końca pierwszego zdania zajmowało 0,5 s na każdym kawałku odpowiedzi, w której był adres na 800 znaków, a linia
z 60 kresek i słowem w odpowiedzi agenta zawieszała go na wiele minut. Sprawdza wyrażenia nazwane w modułach i te pisane w funkcjach."""
import ast
import os
import re
import signal
import sys
import time
import warnings
from pathlib import Path

import atrapa  # noqa: F401  (własna pamięć i nic na żywo)

KOD = Path(__file__).parent.parent
N = 1000   # dłuższe bywają tylko teksty z ekranu, a te przechodzą i trzy razy dłuższe
KAWALKI = ["https://a.b.pl/x.y?z=1.2&", "a", "a.", "AB", "12", "a_b-", "tak nie ma ", " ", "„a” ", "1, 2. 3:4 ", "((a)[b]", "?!", "a\n", "kliknij „Wyślij” i wpisz do, yyy, pola ", "a=b=", "/a/b",
           "-", ".", "|", ":", ",", "ab ", "a-", "1:", "a b,", "- ", '"', "\\", "(", "[", "<", "=", "_", "*", "#", "`", "\n"]
Z_EKRANU = ("nazwy", "drzewo", "tajemnice", "dostepnosc", "widok")
NAJDLUZEJ_S = 0.05


def za_dlugo(*_):
    raise TimeoutError


def najgorszy(jak, dlugosc, poczatki=("",)):
    """Najdłuższy czas i tekst, na którym wyszedł. Zapętlone wyrażenie przerywa budzik: samo skończyłoby za godzinę."""
    gorszy = (0.0, "")
    for k in KAWALKI:
        for p in poczatki:
            for n in (60, 400, dlugosc):   # od najkrótszego: przy wykładniczym już ten nie wróci
                t, start = p + (k * n)[:n] + "\x01", time.thread_time()   # czas samego wyrażenia: gdy obok idą inne testy, zegar liczyłby też czekanie na procesor
                signal.setitimer(signal.ITIMER_REAL, 0.6)
                try:
                    jak(t)
                    d = time.thread_time() - start
                except TimeoutError:
                    d = 9.0
                finally:
                    signal.setitimer(signal.ITIMER_REAL, 0)
                gorszy = max(gorszy, (d, f"{p}{k!r} na {n} znaków"))
                if d > NAJDLUZEJ_S:
                    return gorszy
    return gorszy


def w_funkcjach(plik):
    """Wywołania re.search(r"...", ...) i podobne. W wyrażeniach składanych z części zmienna część staje się zwykłym słowem."""
    for w in ast.walk(ast.parse(plik.read_text())):
        if not (isinstance(w, ast.Call) and isinstance(w.func, ast.Attribute) and isinstance(w.func.value, ast.Name) and w.func.value.id == "re" and w.args and w.func.attr != "compile"):
            continue
        a = w.args[0]
        if isinstance(a, ast.Constant) and isinstance(a.value, str):
            wzor = a.value
        elif isinstance(a, ast.JoinedStr):
            wzor = "".join(c.value if isinstance(c, ast.Constant) else "abc" for c in a.values)
        else:
            continue
        flagi = 0
        for x in ast.walk(ast.Module([ast.Expr(y) for y in [*w.args[1:], *(k.value for k in w.keywords)]], [])):
            if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and x.value.id == "re" and isinstance(getattr(re, x.attr, None), re.RegexFlag):
                flagi |= getattr(re, x.attr)
        try:
            r = re.compile(wzor, flagi)
        except re.error:
            continue
        yield f"wiersz {w.lineno}", {"fullmatch": r.fullmatch, "match": r.match}.get(w.func.attr, r.search), wzor


signal.signal(signal.SIGALRM, za_dlugo)
warnings.simplefilter("ignore")
BLEDY, nazwanych, pisanych = [], 0, 0
ZRODLA = "\n".join(p.read_text() for p in sorted(KOD.glob("*.py")))
for plik in sorted(KOD.glob("*.py")):
    nazwa, dlugosc = plik.stem, N * (3 if plik.stem in Z_EKRANU else 1)
    for gdzie, jak, wzor in w_funkcjach(plik):
        pisanych += 1
        d, t = najgorszy(jak, dlugosc, ("", *(x + " " for x in re.findall(r"[^\W\d_]{3,}", wzor)[:2])))
        if d > NAJDLUZEJ_S:
            BLEDY.append(f"{nazwa}, {gdzie}: {d * 1000:.0f} ms na {t}")
    try:
        modul = sys.modules.get(nazwa) or __import__(nazwa)
    except Exception as b:  # noqa: BLE001  (moduł, który sam jest programem)
        print(f"  (pomijam {nazwa}: {type(b).__name__})")
        continue
    wzory = {k: v for k, v in vars(modul).items() if isinstance(v, re.Pattern) and isinstance(v.pattern, str)}
    for k, v in list(vars(modul).items()):   # także te w słownikach i listach
        if isinstance(v, dict | list | tuple | set):
            for i, x in enumerate(v.values() if isinstance(v, dict) else v):
                for y in (x if isinstance(x, tuple | list) else (x,)):
                    if isinstance(y, re.Pattern) and isinstance(y.pattern, str):
                        wzory[f"{k}[{i}]"] = y
    for k, w in wzory.items():
        nazwanych += 1
        uzycia = set(re.findall(rf"\b{re.escape(k)}\.(\w+)\(", ZRODLA))   # tak, jak Sowa go naprawdę używa
        for jak in {{"fullmatch": w.fullmatch, "match": w.match}.get(u, w.search) for u in uzycia or ("search", "fullmatch")}:
            d, t = najgorszy(jak, dlugosc)
            if d > NAJDLUZEJ_S:
                BLEDY.append(f"{nazwa}.{k}: {d * 1000:.0f} ms na {t}")
                break
if nazwanych < 150 or pisanych < 80:
    BLEDY.append(f"za mało znalezionych wyrażeń: nazwanych {nazwanych}, w funkcjach {pisanych}")
print("PASS" if not BLEDY else "FAIL", f"żadne wyrażenie nie zawiesza Sowy: nazwanych {nazwanych}, w funkcjach {pisanych}")
for b in BLEDY:
    print("FAIL", b)
print("BŁĘDY:", BLEDY or "brak", flush=True)
os._exit(bool(BLEDY))

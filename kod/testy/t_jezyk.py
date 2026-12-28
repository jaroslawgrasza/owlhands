"""Wybór języka i słowniki: kto zostaje przy polskim, co dostaje nowa instalacja i czy każdy napis ma oba tłumaczenia."""
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

KOD = Path(__file__).parent.parent
sys.path.insert(0, str(KOD))
import jezyk  # noqa: E402

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:1500]}"))
    if not warunek:
        BLEDY.append(opis)


def start(program="sowa2.py", maca=("en-GB", "pl-PL"), pliki=(), **srodowisko):
    """(język, co zostało w pliku) po starcie programu o tej nazwie na Macu z tą listą języków."""
    with tempfile.TemporaryDirectory() as d:
        for nazwa, tresc in pliki:
            (Path(d) / nazwa).write_text(tresc)
        kod = f"import sys; sys.argv = [{program!r}]; sys.path.insert(0, {str(KOD)!r}); import jezyk; print(jezyk.J)"
        env = {k: v for k, v in os.environ.items() if k != "OWLHANDS_JEZYK"} | {"SOWA_PAMIEC_PLIK": f"{d}/pamiec.db", "OWLHANDS_JEZYKI_MACA": " ".join(maca)} | srodowisko
        w = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True, env=env)
        plik = Path(d) / "jezyk"
        return w.stdout.strip() or w.stderr[-400:], plik.read_text().strip() if plik.exists() else None


# ---- który język ----
sprawdz(start() == ("en", "en"), "nowa instalacja: pierwszy język Maca, zapisany na stałe", start())
sprawdz(start(maca=("es-MX", "en-US"))[0] == "es", "hiszpański z Meksyku to też hiszpański")
sprawdz(start(maca=("de-DE", "es-ES"))[0] == "es", "gdy pierwszego nie znamy, następny z listy")
sprawdz(start(maca=("de-DE", "fr-FR"))[0] == "en", "gdy nie znamy żadnego, angielski")
sprawdz(start(pliki=[("pamiec.db", "")]) == ("pl", "pl"), "kto już używa programu, zostaje przy polskim, choć Mac jest po angielsku", start(pliki=[("pamiec.db", "")]))
sprawdz(start(pliki=[("pamiec.db", ""), ("jezyk", "es\n")]) == ("es", "es"), "wybór z notcha jest ważniejszy niż wszystko")
sprawdz(start(pliki=[("jezyk", "klingoński")])[0] == "en", "zepsuty plik: jak nowa instalacja")
sprawdz(start(program="t_cos.py") == ("pl", None), "próby i narzędzia: po polsku, bez zapisywania", start(program="t_cos.py"))
sprawdz(start(program="t_cos.py", OWLHANDS_JEZYK="es")[0] == "es", "zmienna środowiska wybiera język próby")
sprawdz(os.environ.get("OWLHANDS_JEZYK") == jezyk.J, "procesy potomne (ucho, agenci, notch) dostają ten sam język")

# ---- t, wg, wszystkie ----
jezyk._SLOWNIK["Próba {co}."] = "Test {co}."
sprawdz(jezyk.t("Próba {co}.", co="{x}") == "Test {x}.", "pole wchodzi dosłownie, także z klamrami")
sprawdz(jezyk.t("Nie ma tego w słowniku {x}") == "Nie ma tego w słowniku {x}", "bez tłumaczenia zostaje polski, bez pól nic się nie podstawia")
del jezyk._SLOWNIK["Próba {co}."]
sprawdz(jezyk.wg(pl=1, en=2, es=3) == {"pl": 1, "en": 2, "es": 3}[jezyk.J], "wg oddaje to, co dla wybranego języka")
w = re.compile(rf"\b{jezyk.wszystkie('usuń|kasuj', 'delete', 'eliminar')}\b", re.I)
sprawdz(all(w.search(x) for x in ("Usuń", "delete it", "Eliminar cuenta")) and not w.search("kasujący"), "wszystkie: jeden wzór na trzy języki, w nawiasie")

# ---- słowniki ----
DLUGIE = re.compile("[\N{EN DASH}\N{EM DASH}]")
SLOWNIKI = {p.name: json.loads(p.read_text("utf-8")) for p in sorted((KOD / "jezyki").glob("*.json"))}
WSZYSTKIE = {}
for nazwa, d in SLOWNIKI.items():
    for pl, w in d.items():
        if pl in WSZYSTKIE and WSZYSTKIE[pl] != w:
            sprawdz(False, f"to samo zdanie ma dwa tłumaczenia: {pl}", (nazwa, w, WSZYSTKIE[pl]))
        WSZYSTKIE[pl] = w


def pola(tekst): return sorted(re.findall(r"\{(\w+)[^}]*\}", tekst))


braki = [pl for pl, w in WSZYSTKIE.items() if set(w) != {"en", "es"} or not all(isinstance(x, str) and x.strip() for x in w.values())]
sprawdz(not braki, "każdy napis ma angielski i hiszpański", braki)
zle = [(pl, w) for pl, w in WSZYSTKIE.items() if pl not in braki and any(pola(pl) != pola(x) for x in w.values())]
sprawdz(not zle, "te same pola w każdym języku", zle)
zle = [w for pl, w in WSZYSTKIE.items() for x in (pl, *w.values()) if DLUGIE.search(x)]
sprawdz(not zle, "bez długich myślników", zle)
zle = [w for pl, w in WSZYSTKIE.items() if re.search("[ąćęłńśźżĄĆĘŁŃŚŹŻ]", "".join(w.values()))]
sprawdz(not zle, "w tłumaczeniach nie zostały polskie litery", zle)
zle = [w["es"] for w in WSZYSTKIE.values() if "es" in w and (w["es"].count("?") != w["es"].count("¿") or w["es"].count("!") != w["es"].count("¡"))]
sprawdz(not zle, "hiszpańskie pytanie zaczyna się od ¿", zle)

# ---- czy kod używa tego, co jest w słownikach ----
UZYTE, NIESTALE = set(), []
for p in sorted(KOD.glob("*.py")):
    wiersze = p.read_text("utf-8").split("\n")
    for n in ast.walk(ast.parse("\n".join(wiersze))):
        if not isinstance(n, ast.Call) or not n.args or not (getattr(n.func, "id", None) == "t" or getattr(n.func, "attr", None) == "t" and getattr(n.func.value, "id", None) == "jezyk"):
            continue
        a = n.args[0]
        if isinstance(a, ast.Constant) and isinstance(a.value, str):
            UZYTE.add(a.value)
            if all(k.arg for k in n.keywords) and n.keywords and sorted(k.arg for k in n.keywords) != sorted(set(pola(a.value))):
                NIESTALE.append((p.name, n.lineno, "inne pola niż w napisie"))
        elif "# t: " not in wiersze[n.end_lineno - 1]:   # „# t: skąd”: napis z tabeli, której wpisy są w słowniku
            NIESTALE.append((p.name, n.lineno, ast.unparse(n)[:80]))
SWIFT = re.compile(r'\btr\("((?:[^"\\]|\\.)*)"')   # w Swifcie t to wszędzie czas, więc tłumaczenie nazywa się tr
for p in [KOD / "wyspa.swift", *sorted((KOD / "notch").glob("*.swift"))]:
    UZYTE |= {json.loads(f'"{m}"') for m in SWIFT.findall(p.read_text("utf-8"))}
sprawdz(not NIESTALE, "t() dostaje stały napis i dokładnie jego pola", NIESTALE)
brak = sorted(UZYTE - set(WSZYSTKIE))
sprawdz(not brak, "każdy napis z kodu jest w słowniku", brak)

print("\nBŁĘDY:", "; ".join(BLEDY) if BLEDY else "brak")
sys.exit(bool(BLEDY))

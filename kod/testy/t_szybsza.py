"""Błędy z dzienników do 27.12.2026 i zmiany dla szybkości. Sztuczny ekran i sztuczny model, nic nie dotyka Maca."""
import ast
import concurrent.futures
import contextlib
import ctypes
import io
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

TU = Path(__file__).resolve().parent
sys.path[:0] = [str(TU.parent), str(TU)]
import mozg  # noqa: E402

PRAWDZIWY = mozg.Mozg   # przebieg podmienia go na atrapę
from przebieg import BLEDY, s, sprawdz, sowa2, zadanie  # noqa: E402
from udawany_ekran import Ekran, el  # noqa: E402

import aplikacje as ap  # noqa: E402
import priorytet  # noqa: E402
import refleks_rece as rr  # noqa: E402

# ---- pole o nazwie metody ----
# 27.12.2026: „TypeError: 'tuple' object is not callable” przy każdym kliknięciu agenta w miejsce bez nazwy. __init__ zapisywał self._miejsce, a tak samo nazywała się metoda.
zderzenia = []
for plik in sorted(TU.parent.glob("*.py")):
    for klasa in [k for k in ast.walk(ast.parse(plik.read_text())) if isinstance(k, ast.ClassDef)]:
        metody = {f.name for f in klasa.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and not f.decorator_list}
        pola = {c.attr for w in ast.walk(klasa) if isinstance(w, (ast.Assign, ast.AnnAssign)) for cel in (w.targets if isinstance(w, ast.Assign) else [w.target])
                for c in (cel.elts if isinstance(cel, ast.Tuple) else [cel]) if isinstance(c, ast.Attribute) and isinstance(c.value, ast.Name) and c.value.id == "self"}
        zderzenia += [f"{plik.name}: {klasa.name}.{n}" for n in metody & pola]
sprawdz(zderzenia, [], "żadne pole nie zasłania metody o tej samej nazwie")
sprawdz(callable(getattr(ap.Warsztat, "_obraz_miejsca", None)), True, "obraz miejsca dla sędziego ma własną nazwę")

# ---- „= Już patrzę.” to nie wynik ----
# 27.12.2026, 22:41: „Już mierzę” i refleks z co: czekaj. Wynik pomiaru przepadł, a użytkownik zobaczył drugi raz „Już mierzę” i musiał zapytać „No i jak?”.
odp, _, ile = zadanie("ile mam wiadomości", Ekran(el("Poczta")), "= Już patrzę.\nzrzut\n", "Masz pięć wiadomości.")
sprawdz((odp[-1:], ile), (["Masz pięć wiadomości."], 2), "po zdaniu na początek i zrzucie obowiązuje to, co model napisał na końcu", odp)
odp, _, ile = zadanie("ile mam wiadomości", Ekran(el("Poczta")), "= Masz pięć wiadomości.\nzrzut\n", "OK")
sprawdz((odp, ile), (["Masz pięć wiadomości."], 2), "a samo OK dalej potwierdza to, co już widać, bez powtarzania", odp)

# ---- okno, które nie chce stanąć na ekranie Sowy ----
# 27.12.2026 o 22:34: trzy filmy w QuickTime po 8-11 s, a z dziennika nie dało się dojść, na co czekało
dawne = {n: getattr(ap.tlo, n) for n in ("postaw", "odkryj", "ramka_okna", "okno_ax")}
w = ap.Warsztat.__new__(ap.Warsztat)
w._miejsce = 100, 200, (800, 600)
ap.tlo.odkryj, ap.tlo.ramka_okna, ap.tlo.okno_ax = lambda *_: None, lambda wid: (5.0, 6.0, 700.0, 500.0), lambda *_: None
try:
    for staje, ma in ((True, ""), (False, "miało na 100,200, stoi (5, 6, 700, 500), program go nie zna")):
        ap.tlo.postaw = lambda *_: (staje or time.sleep(.05)) and staje
        slychac = io.StringIO()
        with contextlib.redirect_stderr(slychac):
            w._schowaj(1, 7)
        sprawdz(slychac.getvalue().partition(" s: ")[2].strip(), ma, "powolne stawianie okna zostawia ślad, zwykłe nie" if ma else "zwykłe okno staje bez słowa")
finally:
    for n, f in dawne.items():
        setattr(ap.tlo, n, f)

# ---- program refleksu zabity dwa razy ----
# refleks.log, 3 razy: „ValueError: seek of closed file” w sprzątaniu, więc następne procesy zostawały niezabite.
p = rr.Program.__new__(rr.Program)
p.proces = subprocess.Popen(["/bin/cat"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
(p.prosby, a), (b, p.odpowiedzi), p.bledy = os.pipe(), os.pipe(), tempfile.TemporaryFile()
p.bledy.write(b"ostatni krzyk\n")
sprawdz(p.zabij(), "ostatni krzyk", "zabity program mówi, czemu padł")
c, d = os.pipe()   # system daje numery, które przed chwilą się zwolniły
sprawdz(p.zabij(), "", "drugi raz nic nie robi")
sprawdz(os.write(d, b"x"), 1, "i nie zamyka cudzych plików o tych samych numerach")

# ---- wątki, na które ktoś czeka, mają pierwszeństwo przed resztą Maca ----
poziom = ctypes.CDLL(None).qos_class_self


def w_watku(co):
    wynik = []
    w = threading.Thread(target=lambda: wynik.append(co()))
    w.start()
    w.join(10)
    return wynik[0] if wynik else None


def zlap(co, *a):
    """Na jakim poziomie działa ta metoda, gdy sięga po pierwszą rzecz do zrobienia."""
    zlapane = []

    class Stop(BaseException):
        pass

    class Kolejka:
        def get(self, *_, **__):
            zlapane.append(poziom())
            raise Stop

    def cicho():
        try:
            co(Kolejka(), *a)
        except Stop:
            pass
    w_watku(cicho)
    return zlapane[:1]


def petla(k):
    dawne, s.teksty = s.teksty, k
    try:
        s.petla()
    finally:
        s.teksty = dawne


def praca(k):
    dawny, sowa2.Pulpit = sowa2.Pulpit, lambda *a, **kw: k.get()
    try:
        s.pracuj_abonament(None)
    finally:
        sowa2.Pulpit = dawny


sprawdz((w_watku(lambda: (priorytet.wazny(), poziom())), w_watku(poziom) < priorytet.WAZNY), ((True, priorytet.WAZNY), True), "pierwszeństwo dostaje tylko wątek, który o nie prosi")
m = PRAWDZIWY("m", "medium", "S", [], fabryka=lambda n: None)
w_petli = concurrent.futures.Future()
m.petla.call_soon_threadsafe(lambda: w_petli.set_result(poziom()))
sprawdz((m.watki.submit(poziom).result(5), w_petli.result(5)), (priorytet.WAZNY,) * 2, "mają je ręce i rozmowa z modelem")
sprawdz([zlap(s.sluchacz), zlap(petla), zlap(praca)], [[priorytet.WAZNY]] * 3, "słuchanie, kolejka poleceń i zadanie")

print("\nbłędy: " + (", ".join(BLEDY) or "brak"))
sys.exit(1 if BLEDY else 0)

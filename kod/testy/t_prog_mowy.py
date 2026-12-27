"""Kiedy ucho się budzi. Głośność zmierzona 23.12.2026 na mikrofonie MacBooka (same liczby, co 30 ms, bez dźwięku): głośniejszy
pokój, w którym Sowa gubiła zdania i ich początki, a na końcu zamknięta klapa, czyli zera. Bez mikrofonu i bez sieci."""
import json
import queue
import sys
import time
import types
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
import ucho  # noqa: E402

BLEDY = []
POZIOMY = json.loads((Path(__file__).parent / "poziomy_pokoj.json").read_text())
S = 1 / ucho.BLOK_S
# początek i koniec tego, co wtedy padło, w sekundach nagrania
MOWA = [(12.6, 13.5), (21.9, 23.1), (24.6, 25.8), (26.7, 27.9), (33.3, 34.5), (43.2, 58.2), (69.9, 71.7), (72.6, 75.6), (103.2, 105.0), (115.8, 117.3)]
KLAPA = 122.4


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:600]}"))
    if not warunek:
        BLEDY.append(opis)


def bieg(poziomy, mowa):
    """Prawdziwe ucho na podanych głośnościach. Udawany Soniox słyszy słowa tylko tam, gdzie padły.
    Zwraca (zdarzenia z czasem, [czas pierwszego wysłanego bloku], czas, od którego ucho śpi)."""
    ktory = [-1]
    strumienie = []

    def gada():
        return any(a * S <= ktory[0] <= (b + 0.3) * S for a, b in mowa)

    class Wypowiedz:
        otwarte, przerobione = True, 1e9   # sieć działa bez zarzutu

        def __init__(self, gwar=False):
            self.segmenty, self.surowe, self.slowa, self.bloki, self.start, self.koniec, self.mowca = queue.Queue(), [], False, 0, ktory[0], None, ""
            strumienie.append(self)

        @property
        def hipoteza(self): return "zrób coś" if self.slowa else ""

        def dodaj(self, b):
            self.bloki += 1
            if gada():
                self.slowa = True
            elif self.slowa:  # po zdaniu Soniox sam stawia <end>
                self.slowa = False
                self.segmenty.put(("<end>", "Zrób coś."))

        def dokoncz(self, wczesnie=False):
            self.segmenty.put(("<fin>", "Zrób coś." if self.slowa and not wczesnie else ""))
            if not wczesnie:
                self.slowa = False

        def porzuc(self): self.koniec = ktory[0]
        def blad(self): return None

    def nastepny():
        ktory[0] += 1
        return np.full(480, poziomy[ktory[0]], np.float32) if ktory[0] < len(poziomy) else None

    class Wyjscie(list):
        def put(self, z): self.append((round(ktory[0] / S, 2), z[0]))

    wyj, stary = Wyjscie(), ucho.zapisz_puste
    ucho.zapisz_puste = lambda *a: ""
    try:
        ucho.przetwarzaj(nastepny, wyj, types.SimpleNamespace(value=0.0), types.SimpleNamespace(zacznij=Wypowiedz))
    finally:
        ucho.zapisz_puste = stary
    return wyj, strumienie


pokoj = POZIOMY[:int(KLAPA * S)]
wyj, strumienie = bieg(pokoj, MOWA)
budzi = [t for t, r in wyj if r == "mowa"]
zgubione, urwane = [], []
for a, b in MOWA:
    czynne = [s for s in strumienie if s.start / S <= b and (s.koniec is None or s.koniec / S >= a)]
    if not czynne:
        zgubione.append((a, b))
    elif czynne[0].start / S > a:  # obudzone w trakcie: czy zapas sprzed obudzenia sięga początku zdania
        zapas = min(getattr(ucho, "PRZED_S", 0.3), czynne[0].start / S)
        if czynne[0].start / S - zapas > a + 0.1:
            urwane.append((a, round(czynne[0].start / S, 2)))
sprawdz(not zgubione, "głośniejszy pokój: żadne zdanie nie ginie", zgubione)
sprawdz(not urwane, "głośniejszy pokój: do Soniox idzie też początek zdania", urwane)
falszywe = [t for t in budzi if not any(a - 0.5 <= t <= b + 0.5 for a, b in MOWA)]
sprawdz(len(falszywe) <= 3, "samo tło prawie nie budzi ucha", falszywe)

# ---- cisza absolutna (zamknięta klapa, głuche słuchawki), potem zwykły pokój ----
tlo = POZIOMY[int(76.5 * S):int(101 * S)]
wyj, strumienie = bieg([0.0] * int(20 * S) + tlo * 2, [])
otwarte = [round(((s.koniec or 1e9) - s.start) / S, 1) for s in strumienie]
sprawdz(all(x < 12 for x in otwarte), "po otwarciu klapy ucho samo przyzwyczaja się do szumu, a nie nagrywa bez końca", otwarte)
ile = int(20 * S) + len(tlo)
wyj, strumienie = bieg([0.0] * int(20 * S) + tlo + [0.03] * 40 + tlo[:200], [(ile / S, ile / S + 1.2)])
sprawdz([r for _, r in wyj].count("tekst") == 1, "i dalej słyszy zdania", wyj[-10:])

# ---- stuknięcie kończy się szybko; o tym, że to nie słowo, decyduje Soniox ----
wyj, _ = bieg([0.002] * 60 + [0.1] * 3 + [0.002] * 60, [])
rodzaje = [r for _, r in wyj if r not in ("poziom", "gotowe")]
sprawdz(rodzaje == ["mowa", "cisza"], "stuknięcie to dalej cisza, a nie puste nagranie", rodzaje)

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
raise SystemExit(bool(BLEDY))

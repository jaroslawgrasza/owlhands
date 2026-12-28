"""Strojenie programów Refleksu (refleks_strojenie.py) na sztucznych grach: rozchwiany wynik, jedna albo kilka liczb, wznowienie."""
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import refleks_strojenie as rs  # noqa: E402

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


def graj(gra, liczby, ile, ziarno):
    """Średni prawdziwy wynik (bez szumu) wartości uznanych na końcu za najlepsze i wszystkich prób po kolei."""
    los, s = np.random.default_rng(ziarno), rs.Strojenie(ziarno=ziarno)
    po_kolei = []
    for _ in range(ile):
        w = {n: s.nastaw(n, *d) for n, d in liczby.items()}
        po_kolei.append(gra(**w))
        s.wynik(gra(**w) * los.lognormal(0, .35) + los.normal(0, .5))
    return gra(**s.najlepsze()), po_kolei, s


# im dalej od dobrego wyprzedzenia (0,21 s), tym szybciej kończy się gra; model podał 0,12
def skok(wyprzedzenie): return 3 + 60 / (1 + ((wyprzedzenie - .21) / .05) ** 2)


def trzy(wyprzedzenie, prog, przerwa):
    return 3 + 60 / (1 + ((wyprzedzenie - .21) / .06) ** 2 + (np.log(prog / 120) / .7) ** 2 + ((przerwa - .5) / .3) ** 2)


wyniki = [graj(skok, {"wyprzedzenie": (.12, .02, .4)}, 12, z) for z in range(40)]
naj = np.array([w[0] for w in wyniki])
sprawdz(np.median(naj) > 50 and (naj > 35).mean() >= .85, "jedna liczba, 12 rozchwianych prób: wynik z 17 na ponad 50", (round(skok(.12), 1), np.percentile(naj, [10, 50, 90]).round(1)))
wyniki = [graj(trzy, {"wyprzedzenie": (.12, .02, .4), "prog": (40, 5, 500), "przerwa": (.3, .05, 1.2)}, 45, z) for z in range(30)]
naj = np.array([w[0] for w in wyniki])
sprawdz(np.median(naj) > 2.5 * trzy(.12, 40, .3), "trzy liczby naraz, 45 prób: kilka razy lepiej niż na wartościach od modelu", (round(trzy(.12, 40, .3), 1), np.percentile(naj, [10, 50, 90]).round(1)))
iglica = [graj(lambda w: 3 + 60 * np.exp(-((w - .21) / .035) ** 2), {"w": (.12, .02, .4)}, 20, z)[0] for z in range(40)]
sprawdz(np.median(iglica) > 45, "nawet gdy poza wąskim zakresem gra kończy się zawsze tak samo szybko, zwykle go znajduje", np.percentile(iglica, [10, 50]).round(1))
dobre = [graj(skok, {"wyprzedzenie": (.205, .02, .4)}, 16, z) for z in range(30)]
sprawdz(np.median([w[0] for w in dobre]) > 55, "dobrych wartości nie psuje", np.percentile([w[0] for w in dobre], [10, 50]).round(1))
plasko = [graj(lambda a: 10.0, {"a": (5.0, 1.0, 20.0)}, 16, z)[2] for z in range(20)]
sprawdz(sum(s.utknelo() for s in plasko) >= 6, "gdy liczba nic nie zmienia, mówi o tym, zamiast stroić bez końca", sum(s.utknelo() for s in plasko))

s = rs.Strojenie()
sprawdz((s.nastaw("a", 5, 1, 9), s.nastaw("b", .5), s.nastaw("a", 5, 1, 9)) == (5, .5, 5), "pierwsza próba idzie na wartościach od modelu")
s.wynik(1)
w = [s.nastaw("a", 5, 1, 9), s.nastaw("b", .5)]
sprawdz(isinstance(w[0], int) and 1 <= w[0] <= 9 and .5 / 3 <= w[1] <= 1.5 and w != [5, .5], "druga próbuje czegoś innego, w granicach, a całkowita zostaje całkowita", w)
sprawdz([s.nastaw("a", 5, 1, 9), s.nastaw("b", .5)] == w, "w trakcie próby wartości się nie zmieniają")
s = rs.Strojenie()
sprawdz(s.wynik(5) == {} and not s.proby, "wynik bez nastaw niczego nie stroi")
s = rs.Strojenie()
s.nastaw("a", 1.0, 0, 2)
s.wynik(float("nan"))
sprawdz(not s.proby, "wynik, który nie jest liczbą, się nie liczy")
s = rs.Strojenie()
for i in range(6):
    s.nastaw("a", 1.0, 0, 2)
    if i > 2:
        s.nastaw("pozniej", 10, 1, 100)
    s.wynik(i)
sprawdz(set(s.najlepsze()) == {"a", "pozniej"}, "liczba, która pojawia się dopiero w dalszej części gry, też się stroi", s.najlepsze())

s = rs.Strojenie()
sprawdz(s.wynik(20) == {} and s.do_zapisu() == {} and not s.utknelo(), "wynik() bez nastaw() tylko liczy próby (do 28.12.2026 program od tego padał)")

koniec, _, s = graj(skok, {"wyprzedzenie": (.12, .02, .4)}, 20, 3)
z = s.do_zapisu()
d = rs.Strojenie(z)
sprawdz(d.nastaw("wyprzedzenie", .12, .02, .4) == z["wyprzedzenie"][0] != .12, "poprawiony program zaczyna od najlepszych znanych wartości", z)
sprawdz(rs.Strojenie(z).nastaw("wyprzedzenie", .3, .02, .4) == .3, "chyba że model podał teraz inną wartość: wtedy liczy się jego")
d = rs.Strojenie(z, [[n, p] for n, p in s.proby])
sprawdz(skok(d.nastaw("wyprzedzenie", .12, .02, .4)) > 25 and d.nr == 20, "ten sam program puszczony drugi raz stroi się dalej, a nie od zera", d.teraz)
t = time.perf_counter()
s = graj(trzy, {"wyprzedzenie": (.12, .02, .4), "prog": (40, 5, 500), "przerwa": (.3, .05, 1.2)}, 90, 1)[2]
sprawdz((time.perf_counter() - t) / 90 < .03 and len(s.proby) == rs.NAJWIECEJ, "jedno planowanie trwa kilka milisekund, a stare próby nie rosną bez końca", (time.perf_counter() - t) / 90)

print("WSZYSTKO OK" if not BLEDY else f"BŁĘDY: {BLEDY}")
sys.exit(bool(BLEDY))

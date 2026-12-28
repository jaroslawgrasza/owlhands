"""Kręcenie się w kółko: co jest powtórką, a co postępem, i co dzieje się potem."""
import time
from types import SimpleNamespace

import numpy as np

from przebieg import BLEDY, s, silnik, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el

import kolko
import narzedzia

K = kolko.Kolko
rng = np.random.default_rng(1)


def klatka(nr): return np.random.default_rng(nr).integers(0, 255, (104, 160)).astype(np.int16)
def klik(x, y=100): return [("left_click", {"x": x, "y": y})]


# ---- samo liczenie ----
k = K()
sprawdz([bool(k.zanotuj(klik(50), klatka(1))) for _ in range(4)], [False, False, False, True], "czwarty raz ten sam klik na tym samym ekranie każe zmienić sposób")
k = K()
sprawdz([bool(k.zanotuj(klik(50), klatka(i))) for i in range(12)], [False] * 12, "ten sam klik, po którym ekran za każdym razem wygląda inaczej, to postęp („Następna strona”)")
k = K()
sprawdz([bool(k.zanotuj(klik(50), klatka(1), napisy=i)) for i in range(12)], [False] * 12, "klikanie „+”: na małej klatce nic nie widać, ale program mówi, że liczba rośnie")
k = K()
sprawdz([bool(k.zanotuj(klik(50 + i), klatka(1))) for i in range(4)][-1], True, "klik dwa piksele dalej to nadal ten sam klik")
k = K()
wynik = [bool(k.zanotuj(klik(50 if i % 2 else 900), klatka(i % 2))) for i in range(8)]
sprawdz((wynik.index(True), sum(wynik)), (6, 1), "otwórz i zamknij na zmianę też jest kółkiem", wynik)
k = K()
sprawdz([bool(k.zanotuj([("wait", {"duration": 2})], klatka(1))) for _ in range(4)][-1], True, "czekanie na to samo cztery razy każe użyć „czekaj aż”")
k = K()
sprawdz([bool(k.zanotuj([], klatka(1))) for _ in range(12)], [False] * 12, "wiadomość bez akcji na ekranie nie jest powtórką")
migajacy = klatka(1).copy()
migajacy[50:53, 80:82] += 60
sprawdz((kolko.ta_sama(klatka(1), migajacy), kolko.ta_sama(klatka(1), None), kolko.ta_sama(None, None)), (True, False, False), "migający kursor to nie zmiana, a brak obrazu to nie dowód, że stoi")

k = K()
dopiski = [k.zanotuj(klik(100 * (i // 4)), klatka(1)) for i in range(12)]
sprawdz([i for i, d in enumerate(dopiski) if d], [3, 7, 11], "po zmianie sposobu liczy od nowa")
sprawdz((dopiski[11] == kolko.PYTAJ, k.stoi), (True, True), "trzecia zmiana bez skutku: ma powiedzieć, na czym stoi, i zapytać")
k.od_nowa()
sprawdz((k.stoi, k.zmian), (False, 0), "słowa użytkownika zaczynają od nowa")

k = K()
for i in range(8):
    k.zanotuj(klik(100 * (i // 4)), klatka(1))
for i in range(kolko.SPOKOJ):
    k.zanotuj(klik(50), klatka(100 + i))
for i in range(4):
    ost = k.zanotuj(klik(700), klatka(1))
sprawdz((ost.startswith("[Program: to już 4."), k.stoi), (True, False), "kłopoty sprzed dwudziestu udanych wiadomości się nie sumują")

k = K()
przeglady = [i for i in range(1, 160) if k.zanotuj(klik(50), klatka(i))]
sprawdz(przeglady, [50, 100, 150], "co pięćdziesiąt wiadomości pyta, czy coś przybyło, ale niczego nie przerywa")
sprawdz(k.stoi, False, "i po stu sześćdziesięciu dalej wolno pracować")


k, dopiski = K(), []
for eksport in range(3):
    for i in range(12):
        k.zanotuj(klik(50 + 20 * i), klatka(1000 * eksport + i))
    dopiski += [k.zanotuj([("wait", {"duration": 5})], klatka(7)) for _ in range(4)]
sprawdz(([d for d in dopiski if d], k.stoi), ([kolko.CZEKAJ.format(ile=4)] * 3, False), "trzy eksporty, na które trzeba poczekać, to zwykła praca", dopiski)
k = K()
for i in range(40):
    k.zanotuj([("screenshot", {})], klatka(7))
sprawdz(k.stoi, True, "ale czterdzieści spojrzeń z rzędu na to samo już nie")
k = K()
sprawdz([bool(k.zanotuj([], None)) for _ in range(50)][-1], True, "przegląd jest także wtedy, gdy nic nie działo się na ekranie")


def na_swoim(wyniki):
    w = SimpleNamespace(po_nazwie=None, kolko=K(), pulpit=None, z=SimpleNamespace(zapisz=lambda *a, **k: None))
    return [bool(narzedzia.Wykonawca._w_kolko(w)) for w.na_ekranie in ([("moj_ekran", {"co": "klik", "wynik": x})] for x in wyniki)]


sprawdz(na_swoim(["Nie ma takiego przycisku."] * 4), [False, False, False, True], "to samo na własnym ekranie Owlhands z tą samą odpowiedzią też jest kółkiem")
sprawdz(any(na_swoim([f"Strona {i}" for i in range(12)])), False, "a z inną nie")
niemy = "Aplikacja nie mówi, co jest w oknie, więc patrz na zrzut."


def odp_okna(obraz): return [{"type": "text", "text": niemy}, {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": obraz}}]
def z_okna(co, obrazy): return [narzedzia.poza_ekranem("moj_ekran", {"co": co, "okno": 7}, odp_okna(o)) for o in obrazy]


k = K()
sprawdz(any(k.zanotuj([a], kolko.NIGDZIE) for a in z_okna("zrob", map(str, range(12)))), False, "przewijanie w programie bez podpisów: tekst ten sam, ale obraz inny, więc to postęp")
k = K()
sprawdz(([bool(k.zanotuj([a], kolko.NIGDZIE)) for a in z_okna("zobacz", "r" * 12)].count(True), k.stoi), (3, False), "zaglądanie, czy render się skończył, to czekanie, a nie nieudane próby")
k = K()
[k.zanotuj([a], kolko.NIGDZIE) for a in z_okna("zrob", "r" * 12)]
sprawdz(k.stoi, True, "a ten sam krok dwanaście razy z tym samym obrazem to kółko")

# ---- w Owlhands ----
def martwy(): return Ekran(el("Zapisz"), el("Inny", x=400), el("Trzeci", x=600), el("Czwarty", x=800), el("Tekst", "AXStaticText", y=300))


ek = martwy()
odp, ruchy, ile = zadanie("zapisz to", ek, *["klik 140 115\n", "zrzut\n"] * 4, "= Przycisk nie działa. Co dalej?")
dostal = " ".join(tekst(i) for i in range(ile))
sprawdz("raz to samo na tak samo wyglądającym ekranie" in dostal, True, "model dowiaduje się, że kręci się w kółko", dostal[-900:])

ek = martwy()
kolo = [f"klik „{co}”\nzrzut\n" for co in ("Zapisz", "Trzeci", "Czwarty") for _ in range(4)]
odp, ruchy, ile = zadanie("zapisz to", ek, *kolo, "klik „Inny”\n", "= Zapis nie działa: próbowałam przycisku. Co mam zrobić?")
sprawdz(odp[-1:], ["Zapis nie działa: próbowałam przycisku. Co mam zrobić?"], "po trzech kółkach mówi, na czym stoi, i pyta", odp)
sprawdz(any("Inny" in str(r) for r in ruchy), False, "a program nie klika już nic więcej", ruchy)
sprawdz(kolko.STOISZ[:30] in tekst(ile - 1), True, "i mówi modelowi, czemu nie zrobił", tekst(ile - 1)[-500:])

# ---- długa praca, z której coś wynika ----
ek = Ekran(el("Dodaj"), el("0", "AXStaticText", y=300))
licznik = ek.elementy[1]
ek.skutki["Dodaj"] = lambda: setattr(licznik, "nazwa", str(int(licznik.nazwa) + 1))
silnik.rundy = []
for n in ("klik", "klawisze", "pisz", "wklej", "prosto"):
    setattr(__import__("rece"), n, getattr(ek, n))
s.drzewo, silnik.pytania = ek, []
silnik.rundy = ["klik „Dodaj”\n"] * 160 + ["= Dodałam sto sześćdziesiąt."]
s.dialog.clear()
z = s.wykonaj_zadanie("dodaj sto sześćdziesiąt razy", time.time(), pewne=True)
sprawdz(z.gotowe.wait(240), True, "zadanie na sto sześćdziesiąt wiadomości dochodzi do końca")
time.sleep(.1)
sprawdz((licznik.nazwa, [x[2] for x in s.dialog if x[1] == "sowa"][-1:]), ("160", ["Dodałam sto sześćdziesiąt."]), "i robi wszystko, bez pytania po drodze")
calosc = " ".join(tekst(i) for i in range(len(silnik.pytania)))
sprawdz(("raz to samo na tak samo" in calosc, calosc.count("wiadomość w tym zadaniu. Limitu nie ma")), (False, 3), "licznik, który rośnie, nie wygląda na kółko, a co pięćdziesiąt wiadomości jest przegląd")

print("BŁĘDY:", BLEDY or "brak")

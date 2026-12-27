"""Co Sowa robi, zanim zdanie się skończy, i co z rozmowy obok: upuszczony plik, „zamknij okno” do kogoś innego, przewijanie w połowie odpowiedzi, wieści po „stop” i słowa z urwanych zdań."""
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace as N

import atrapa
from atrapa import czekaj, sowa2, zbuduj

import skok
import udawany_ekran

BLEDY = []


def sprawdz(warunek, opis, co=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(co)[:600]}"))
    if not warunek:
        BLEDY.append(opis)


s = zbuduj()
m = s.mozg


def wszystko(): return [" ".join(b.get("text", "<obraz>") for b in w) for w in m.wyslane]
def wolna(): return czekaj(lambda: s.zadanie is None and s.proba is None and s.teksty.empty() and not m.zamek.locked(), 6)
def zdanie(t, dlugosc=1.2, po=0.3): s.ucho.put(("tekst", t, time.time() - po, po, dlugosc))


def nowy(*tury):
    wolna()
    m.scenariusz[:], m.wyslane[:] = [list(t) for t in tury], []
    s.dialog.clear()
    s.urwane = None
    s.zajete_do = s.spokoj_do = s.mowi_do = s.przywolana_do = 0.0


# ---- plik upuszczony na Sowę jedzie z tym zdaniem, o które chodzi, także gdy model rusza przed końcem mowy ----
plik = Path(tempfile.mkdtemp()) / "umowa.txt"
plik.write_text("Umowa najmu lokalu przy Długiej. Czynsz 2400 zł.", encoding="utf-8")
nowy([[("tekst", "Streszczenie.")]], [[("tekst", "Druga odpowiedź.")]])
s.widgety.upuszczono([plik])
s.ucho.put(("slychac", "Streść mi ten plik", True))
time.sleep(.3)
zdanie("Streść mi ten plik.")
czekaj(lambda: m.wyslane)
time.sleep(.3)
wolna()
sprawdz(any("Czynsz 2400" in w for w in wszystko()) and s.widgety.upuszczone is None, "plik dociera razem z „streść mi ten plik”", wszystko())
nowy([[("tekst", "…")]], [[("tekst", "Streszczenie.")]])
s.ucho.put(("slychac", "Streść mi", False))      # model już ruszył, a plik spadł dopiero teraz
czekaj(lambda: m.wyslane)
s.widgety.upuszczono([plik])
zdanie("Streść mi ten plik.")
czekaj(lambda: len(m.wyslane) > 1)
wolna()
sprawdz("Czynsz 2400" in wszystko()[-1], "także upuszczony w połowie zdania", wszystko())

# ---- „w środku rozmowy” znaczy: z Sową. Zdanie, które sama uznała za cudze, tej rozmowy nie zaczyna ----
t = time.time()
nowy()
s.dialog.extend([(t - 20, "pokoj", "No i ona wtedy mówi, że nie przyjdzie."), (t - 6, "pokoj", "Zimno tu trochę.")])
sprawdz(not s.mowi_do_mnie("Zamknij okno."), "po rozmowie dwojga ludzi „zamknij okno” rozstrzyga model")
s.dialog.append((t - 5, "sowa", "Gotowe."))
s.dialog.append((t - 3, "pokoj", "Zimno tu trochę."))
sprawdz(s.mowi_do_mnie("Zamknij okno."), "a tuż po odpowiedzi Sowy to dalej rozmowa z nią, choć ktoś coś wtrącił")
sprawdz(s.mowi_do_mnie("Sowa, zamknij okno."), "po imieniu zawsze")

# ---- Sowa czeka na odpowiedź: w połowie tej odpowiedzi nic się jeszcze nie dzieje ----
nowy()
s.dialog.append((time.time() - 11, "sowa", "Agent szuka dokumentów. Od Ciebie nadal potrzebuję potwierdzenia czterech oświadczeń: czy na pewno?"))


def podejscie(slyszane, zgadniete):
    z = sowa2.Zadanie(slyszane, time.time(), podejscie=skok.Podejscie(slyszane, False))
    z.podejscie.zgadl(zgadniete)
    return z


przewin = ("scroll", {"x": 640, "y": 500, "scroll_direction": "down", "scroll_amount": 10})
sprawdz(not s.moze_teraz(podejscie("Wszystkie te potwierdzam", "~ Wszystkie te potwierdzam, wyślij *"), *przewin), "w połowie odpowiedzi na pytanie Sowy nic się nie przewija")
s.dialog.clear()
s.dialog.append((time.time() - 11, "sowa", "Otworzyłam stronę."))
sprawdz(not s.moze_teraz(podejscie("Przewiń trochę", "~ Przewiń trochę niżej *"), *przewin), "ani w połowie innego zdania: z trzech takich przewinięć w dziennikach dwa były nieproszone")
sprawdz(s.moze_teraz(podejscie("Otwórz Safari i", "~ Otwórz Safari i wejdź na mapy *"), "otworz_aplikacje", {"nazwa": "Safari"}), "aplikacja dalej otwiera się w trakcie mówienia")

# ---- wieści ----
nowy()
swieza, stara = (0, (time.monotonic(), 0), None, {"t": "pyta"}), (0, (time.monotonic() - 31, 0), None, {"t": "wynik"})
sprawdz(s.moze_wyjsc(swieza), "gdy jest cicho, wieść wychodzi")
s.zadanie = z = sowa2.Zadanie("ułóż te puzzle", time.time())
s.przerwij(z, "„stop”")
s.zadanie, s.zajete_do = None, 0.0
sprawdz(not s.moze_wyjsc(swieza), "tuż po „stop” nic samo nie wyskakuje")
s.spokoj_do = 0.0
s.urwane = N(tekst="Napisz do Ani, że", kiedy=time.time())
sprawdz(not s.moze_wyjsc(stara), "ani na zdanie, które czeka na resztę, choćby wieść czekała długo")
s.urwane = None
sprawdz(s.moze_wyjsc(stara), "potem wychodzi")

# ---- urwane zdanie pamięta wszystko, co padło, i to, co już zrobione ----
oceniane = []
s.zgody.kaze_wyslac = lambda slowa: oceniane.append(slowa) or False
nowy([[("pauza", 0.6), ("narz", "scroll", {"x": 640, "y": 400, "scroll_direction": "down", "scroll_amount": 3})], [("tekst", "…")]], [[("tekst", "Napisałam.")]])
zdanie("Napisz do Ani, że się spóźnię.")
czekaj(lambda: m.wyslane)
time.sleep(.2)
zdanie("Ale jeszcze tego nie wysyłaj.")
czekaj(lambda: s.urwane, 5)
sprawdz(s.urwane is not None and "nie wysyłaj" in s.urwane.tekst, "zakaz dorzucony w trakcie nie ginie", s.urwane and s.urwane.tekst)
zdanie("I dopisz, że wezmę ciasto.")
czekaj(lambda: len(m.wyslane) > 1, 5)
wolna()
sprawdz("nie wysyłaj" in wszystko()[-1] and "nie wysyłaj" in (oceniane or [""])[-1], "i trafia do dokończonego polecenia oraz do oceny, czy wolno wysłać", (wszystko()[-1][-500:], oceniane))
sprawdz("Nic się nie wykonało" not in wszystko()[-1] and "przewi" in wszystko()[-1].lower(), "model wie, co zrobił przed urwaniem, więc nie powtarza tego drugi raz", wszystko()[-1][-900:])

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))

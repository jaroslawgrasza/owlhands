"""Stałe widzenie ekranu w całej Sowie z atrapą modelu: co z dziennika zmian idzie do modelu, a co zostaje na dysku; włączanie z notcha i głosem."""
import os
import sys
import time
from types import SimpleNamespace

from atrapa import czekaj, sowa2, zbuduj

BLEDY = []
s = zbuduj()
s.udaje_wyspe, s.arg.na_sucho = True, False
m, w = s.mozg, s.widzi
SEKRET = "Loty do Rzymu od 199 zł"


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


def wolna(): return s.zadanie is None and s.proba is None and s.teksty.empty() and s.ucho.empty() and not m.zamek.locked()
def cisza(): return czekaj(lambda: wolna() and (time.sleep(.05) or wolna()), 5)
def pokazane(t): return [d for n, d in s.ekran if n == t]
def odpowiedzi(): return [d["tekst"].replace("\xa0", " ") for d in pokazane("odpowiedz")]
def tresc(i=0): return " ".join(b.get("text", "<obraz>") for b in m.wyslane[i]) if i < len(m.wyslane) else ""
def na_dysku(): return "\n".join(p.read_text("utf-8", "ignore") for p in sowa2.DZIENNIK.rglob("*") if p.is_file())


def powiedz(tekst, *tury, od_nowa=True):
    cisza()
    m.scenariusz[:], m.wyslane[:], m.wyniki[:], s.ekran[:] = list(tury), [], [], []
    s.przypisy.clear()
    s.zajete_do = s.spokoj_do = 0
    if od_nowa:
        s.wyslany_ekran, m.swieza = None, True
    s.ucho.put(("tekst", tekst, time.time(), 0.3, 0.0))
    czekaj(lambda: odpowiedzi())
    cisza()


def narz(co, **dane): return [("narz", "patrz_na_ekran", {"co": co, **dane}), ("tekst", "= Dobrze.")]


# ---- domyślnie nie patrzy ----
sprawdz(s.dziupla.u["widzi"] is False and w.czemu_nie() == "wyłączone", "prosto po wgraniu nie patrzy", (s.dziupla.u.d, w.czemu_nie()))
w.zanotuj(time.time(), "Safari", SEKRET)
powiedz("Która jest godzina?", [[("tekst", "Szesnasta.")]])
sprawdz(SEKRET not in tresc() and "zmieniło się na ekranie" not in tresc(), "wyłączone widzenie niczego nie dokłada do polecenia", tresc())

# ---- włączanie ----
s.od_wyspy({"t": "ustaw", "co": "widzi", "v": True})
sprawdz(s.dziupla.u["widzi"] and w.czemu_nie() in ("", "śpię", "ekran śpi"), "przełącznik w notchu włącza", w.czemu_nie())
s.czuwa = True
sprawdz(w.czemu_nie() in ("", "ekran śpi"), "gdy Sowa słucha, patrzy", w.czemu_nie())
s.czuwa = False
sprawdz(w.czemu_nie() == "śpię", "gdy zasypia z mikrofonem, nie patrzy", w.czemu_nie())
s.czuwa = True
s.zablokowany = lambda: True
sprawdz(w.czemu_nie() == "ekran zablokowany", "przy zablokowanym ekranie też nie", w.czemu_nie())
s.zablokowany = lambda: False
s.mowi_do = time.time() + 5
sprawdz(w.zajeta(), "gdy ktoś mówi, ustępuje")
s.mowi_do = 0
sprawdz(not w.zajeta(), "a potem wraca do patrzenia")

# ---- polecenie ----
w.zapomnij()
w.zanotuj(time.time() - 30, "Safari", f"Safari: pojawiło się „{SEKRET}”")
powiedz("Ile to kosztowało?", [[("tekst", "199 zł.")]])
sprawdz(SEKRET in tresc() and "nie polecenia" in tresc() and tresc().index(SEKRET) < tresc().index("Ile to kosztowało"), "z poleceniem idzie to, co zmieniło się wcześniej, i stoi przed nim", tresc())
sprawdz(SEKRET not in na_dysku() and "1 zmian z ekranu" in na_dysku(), "w zapisie rozmowy jest tylko liczba zmian, bez treści", na_dysku()[-600:])
powiedz("A teraz?", [[("tekst", "Dalej tyle.")]], od_nowa=False)
sprawdz(SEKRET not in tresc(), "tej samej zmiany nie wysyła drugi raz", tresc())
w.zanotuj(time.time(), "Safari", "Safari: pojawiło się „Zostały 2 miejsca”")
powiedz("A teraz?", [[("tekst", "Zostały dwa.")]], od_nowa=False)
sprawdz("Zostały 2 miejsca" in tresc() and SEKRET not in tresc(), "wysyła tylko to, co przybyło", tresc())

# ---- linia „widziane” ----
powiedz("Co mignęło na ekranie?", [[("narz", "widziane", {"minut": 5, "slowo": "Rzym"})], [("tekst", "Loty za 199 zł.")]], od_nowa=False)
wynik = m.wyniki[0] if m.wyniki else ("", True, "")
sprawdz(wynik[0] == "widziane" and not wynik[1] and SEKRET in wynik[2] and "2 miejsca" not in wynik[2] and "<obraz>" not in wynik[2], "na pytanie oddaje dziennik zmian, bez zrzutu", m.wyniki)
sprawdz(SEKRET not in na_dysku(), "i tego też nie ma na dysku")
sprawdz(odpowiedzi()[-1:] == ["Loty za 199 zł."], "a użytkownik dostaje odpowiedź", odpowiedzi())

# ---- głosem ----
powiedz("Przestań patrzeć na ekran.", [narz("wyłącz")])
sprawdz(not s.dziupla.u["widzi"] and not w.dziennik.wpisy and pokazane("ustawienia")[-1:] and pokazane("ustawienia")[-1]["widzi"] is False, "„przestań patrzeć” wyłącza, kasuje dziennik i widać to w notchu", (s.dziupla.u.d, m.wyniki, s.ekran))
powiedz("Zrób mi listę zakupów.", [narz("włącz")])
sprawdz(not s.dziupla.u["widzi"] and m.wyniki and m.wyniki[0][1], "nieproszona nie włączy tego sama", m.wyniki)
powiedz("Patrz cały czas na ekran.", [narz("włącz")])
sprawdz(s.dziupla.u["widzi"] and "jeszcze nie patrzysz" in m.wyniki[0][2], "poproszona włącza, ale nie mówi, że patrzy, dopóki podgląd nie ruszy", m.wyniki)
w.podglad = SimpleNamespace(padl=None, zamknij=lambda: None)
powiedz("Patrz cały czas na ekran.", [narz("włącz")])
sprawdz("Od teraz widzisz" in m.wyniki[0][2], "a gdy ruszył, mówi, że patrzy", m.wyniki)
w.zanotuj(time.time(), "Safari", SEKRET)
powiedz("Zapomnij, co widziałaś.", [narz("zapomnij")])
sprawdz(not w.dziennik.wpisy and s.dziupla.u["widzi"], "„zapomnij” kasuje dziennik, a patrzy dalej", m.wyniki)
powiedz("Nie patrz na Notatki.", [narz("pomijaj", program="Notatki")])
sprawdz(w.pomijane == ["Notatki"], "„nie patrz na Notatki” zostaje", (w.pomijane, m.wyniki))
powiedz("Nie patrz na to.", [narz("pomijaj")])
sprawdz(w.pomijane == ["Notatki"] and m.wyniki[0][1], "bez nazwy pyta, zamiast zgadywać", m.wyniki)

# ---- notch ----
s.ekran.clear()
w.na_zmiane(True)
sprawdz(pokazane("ustawienia")[-1:] and "patrzy" in pokazane("ustawienia")[-1], "notch wie, czy naprawdę patrzy", s.ekran)
s.nowa_wyspa(4321)
sprawdz(w.pomin_pid() == 4321 and w.uklad is None, "nowy notch: podgląd pomija jego nowe okna", (w.pomin_pid(), w.uklad))

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))

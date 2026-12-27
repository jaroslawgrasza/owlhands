"""Nauka między sesjami: to, co Sowa zrobiła dziś, ma jej służyć po ponownym uruchomieniu.

Braki znalezione 23.12.2026 w prawdziwej pamięci: 343 polecenia, 23 drogi, z tego jedna sprawdzona i ani jednego odruchu.
"""
import json
import os
import sqlite3
import sys
import time

from przebieg import BLEDY, atrapa, s, silnik, sowa2, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el

import doswiadczenie  # noqa: E402
import pamiec  # noqa: E402
from slad import Slad  # noqa: E402

PLIK = s.dosw.baza.plik


def od_nowa():
    """Nowe uruchomienie: ten sam plik, a poza nim nic."""
    s.dosw.baza.zamknij()
    s.dosw = doswiadczenie.Doswiadczenie(s, pamiec.Baza(PLIK))
    s.dosw.system(), s.dosw.zacznij()
    return s.dosw, s.dosw.baza


def nauczyciel(*odp):
    kolejne = list(odp)
    s.dosw.raz = lambda *a: kolejne.pop(0) if kolejne else ""


def odtwarzacz():
    ek = Ekran(el("Następny"), el("Zapętl", x=300), el("Utwór pierwszy", "AXStaticText", y=300), aplikacja="Music")
    ek.skutki["Następny"] = lambda: (ek.usun("Utwór pierwszy", "Utwór drugi"), ek.dodaj(el("Utwór drugi", "AXStaticText", y=300)))
    return ek


def ucz(*propozycje):
    nauczyciel(json.dumps([{"zadanie": i, "droga": None, "jak_droga": None, "wartosci": [], "fakty": [], **p} for i, p in enumerate(propozycje, 1)]))
    return s.dosw.ucz_sie()


def powiedz(*slowa):
    return lambda z: [s.wykonaj_zadanie(x, time.time(), pewne=True) for x in slowa]


dosw, baza = s.dosw, s.dosw.baza
sprawdz("sowa-pamiec" in str(PLIK), True, f"testy pracują na własnym pliku: {PLIK}")

# ---- 1. droga przeszła, choć użytkownik coś dopowiedział ----
nr = baza.dodaj_droge("Następny utwór w Music", [], ["klik „Następny”", "sprawdź „Utwór drugi”"], "Gra następny.", "Music", "", None, True)
zadanie("puść następny", odtwarzacz(), f"umiem {nr}", f"umiem {nr}", "OK", "OK", w_trakcie=powiedz("tylko szybko"))
d = baza.droga(nr)
sprawdz((zadanie.z.dopowiedziane, d.stan, d.udane, d.pudla), (["tylko szybko"], "pewna", 1, 0), "dopowiedzenie w trakcie: droga, która przeszła, liczy się jako udana")
sprawdz(baza.zdania(), [], "ale samo pierwsze zdanie nie staje się jej hasłem")

nr2 = baza.dodaj_droge("Zapętlenie w Music", [], ["klik „Zapętl”", "klik „Nie ma takiego”"], "Zapętlone.", "Music", "", None, True)
zadanie("zapętl to", odtwarzacz(), f"umiem {nr2}", "= Nie wyszło.", w_trakcie=powiedz("proszę"))
sprawdz((zadanie.z.dopowiedziane, baza.droga(nr2).pudla), (["proszę"], 0), "a zatrzymana przy dopowiedzeniu nie jest winna")

ek = odtwarzacz()
zadanie("następny i zapętl", ek, f"umiem {nr}", f"umiem {nr2}", "= Nie wyszło.", w_trakcie=powiedz("dobrze"))
sprawdz((baza.droga(nr2).udane, baza.droga(nr2).stan), (0, "probna"), "druga droga w tym samym zadaniu nie dostaje sukcesu pierwszej")

# ---- 2. to samo zrobione ręcznie drugi raz: droga staje się sprawdzona, a trzeci raz robi się sama ----
baza.usun_droge(nr), baza.usun_droge(nr2)
baza.nauczone([n for n, _ in baza.kolejka_nauki(1000)])
RECZNIE = "klik „Następny”\n= Gra następny."
DROGA = {"nazwa": "Następny utwór w Music", "parametry": [], "kroki": ["klik „Następny”", "sprawdź „Utwór drugi”"], "odpowiedz": "Gra następny.", "wartosci": [], "lagodna": True}
zadanie("włącz następny utwór", odtwarzacz(), RECZNIE, "OK")
sprawdz([z.get("potwierdzone") for _, z in baza.kolejka_nauki()], [True], "zadanie czeka na naukę razem z tym, że wynik był sprawdzony")
dosw, baza = od_nowa()
sprawdz((ucz({"droga": DROGA}), baza.drogi()[0].stan), (1, "pewna"), "po ponownym uruchomieniu uczy się z poprzedniej sesji; zadanie, z którego powstała, było jej pierwszym przejściem")
nr = baza.drogi()[0].numer
zadanie("włącz następny utwór", odtwarzacz(), RECZNIE, "OK")
ucz({"jak_droga": nr})
sprawdz((baza.droga(nr).stan, baza.droga(nr).udane), ("pewna", 2), "te same kroki drugi raz, z potwierdzonym wynikiem: droga sprawdzona")
dosw, baza = od_nowa()
odp, ak, ile = zadanie("włącz następny utwór", odtwarzacz())
sprawdz((odp, ak, ile), (["Gra następny."], [("klik", "Następny")], 0), "po kolejnym uruchomieniu to samo zdanie to odruch, bez pytania modelu")


def reczne(kroki, potwierdzone=True):
    return {"polecenie": "dalej", "dopowiedziane": [], "kroki": [{"linia": x, "aplikacja": "Music", "strona": ""} for x in kroki], "nowe": [], "odpowiedz": "", "aplikacja": "Music", "strona": "",
            "kiedy": time.time(), "potwierdzone": potwierdzone}


for opis, z in (("wynik niesprawdzony", reczne(["klik „Następny”"], False)), ("po drodze było coś jeszcze", reczne(["klik „Zapętl”", "klik „Następny”"])),
                ("wpis sprzed tej zmiany", {k: v for k, v in reczne(["klik „Następny”"]).items() if k != "potwierdzone"})):
    ile = baza.droga(nr).udane
    baza.do_nauki(z)
    ucz({"jak_droga": nr})
    sprawdz(baza.droga(nr).udane, ile, f"nie liczy się jako sukces drogi: {opis}")
ile = baza.droga(nr).udane
baza.do_nauki(reczne(["klik „Następny”", "sprawdź „Utwór drugi”"]))
sprawdz((ucz({"droga": DROGA}), len(baza.drogi()), baza.droga(nr).udane), (1, 1, ile + 1), "ta sama droga zaproponowana drugi raz: nie dubel, tylko kolejny sukces")
baza.wynik_drogi(nr, False), baza.wynik_drogi(nr, False)
baza.do_nauki(reczne(["klik „Następny”"]))
ucz({"jak_droga": nr})
sprawdz(baza.droga(nr).stan, "odstawiona", "droga odstawiona po pudłach nie wraca tylnymi drzwiami")

# ---- 3. godzina pracy bez minuty ciszy ----
baza.nauczone([n for n, _ in baza.kolejka_nauki(1000)])
for i in range(200):
    baza.do_nauki(reczne([f"klik „Pozycja {i}”"]))
dosw, baza = od_nowa()
sprawdz(len(baza.kolejka_nauki(1000)), 200, "200 zadań bez przerwy: wszystkie czekają na naukę, także po ponownym uruchomieniu")
baza.nauczone([n for n, _ in baza.kolejka_nauki(1000)])

# ---- 4. fakty, które nie mieszczą się w instrukcji ----
baza.dodaj_fakt("Dentystka Kuby to Beata Lis, gabinet na Ochocie")
baza.dodaj_fakt("Kuba woli jasny motyw")
for i in range(doswiadczenie.FAKTOW + 40):
    baza.dodaj_fakt(f"Projekt numer {i} jest w aplikacji Claude")
dosw, baza = od_nowa()
sprawdz(("Beata Lis" in dosw.system(), doswiadczenie.FAKTOW >= 150), (False, True), "stary fakt wypadł z instrukcji, choć mieści się w niej co najmniej 150")
dosw.zacznij()
w = " ".join(dosw.do_wiadomosci("umów mnie do dentystki na piątek"))
sprawdz(("Beata Lis" in w, "jasny motyw" in w, "Projekt numer" in w), (True, False, False), "wraca, gdy o nim mowa, i tylko on")
sprawdz("Beata Lis" in " ".join(dosw.do_wiadomosci("a gdzie ta dentystka ma gabinet")), False, "w tej samej rozmowie drugi raz już nie")
dosw.system(), dosw.zacznij()
sprawdz(dosw.do_wiadomosci("otwórz w aplikacji Claude projekt"), [], "słowo z większości faktów niczego nie wskazuje")

# ---- 4a. fakty trwałe i chwilowe. Przez pierwsze 23 godziny przybyło ich 54, połowa o tym, która sesja nad czym pracuje: po trzech dniach wypchnęłyby z instrukcji to, kto jest kim ----
def fakty_od_nowa():
    baza._pytaj("delete from fakty")
    s.dosw.system(), s.dosw.zacznij()


fakty_od_nowa()
baza.do_nauki(reczne(["klik „Coś”"]))
ucz({"fakty": [{"tekst": "Ania to siostra Kuby", "trwaly": True}, {"tekst": "Mapę Zamościa robi sesja „Mapy gry”", "trwaly": False}, "Kuba woli jasny motyw", {"tekst": ""}, {"trwaly": True}, 7]})
sprawdz([(f.tekst, f.rodzaj) for f in baza.fakty()], [("Ania to siostra Kuby", pamiec.TRWALY), ("Mapę Zamościa robi sesja „Mapy gry”", pamiec.CHWILOWY), ("Kuba woli jasny motyw", pamiec.TRWALY)],
        "nauka mówi, co zostanie prawdą za rok, a co jest tylko na teraz")
for i in range(doswiadczenie.FAKTOW + 40):
    baza.dodaj_fakt(f"Projekt numer {i} robi sesja {i}", pamiec.CHWILOWY)
t = dosw.system()
sprawdz(("Ania to siostra" in t, "jasny motyw" in t, "numer 189 robi" in t, "numer 3 robi" in t, t.count("robi sesja")), (True, True, True, False, doswiadczenie.FAKTOW - 2), "trwałe mają pierwszeństwo, resztę miejsca dostają najnowsze")

fakty_od_nowa()
dawno = time.time() - (doswiadczenie.DNI_CHWILOWYCH + 1) * 86400
stary = baza.dodaj_fakt("Mapę Zamościa robi sesja „Mapy gry”", pamiec.CHWILOWY)
trwaly = baza.dodaj_fakt("Ania to siostra Kuby", pamiec.TRWALY)
baza._pytaj("update fakty set powstal = ?", dawno)
t = dosw.system()
dosw.zacznij()
sprawdz(("Zamościa" in t, "Ania to siostra" in t), (False, True), "chwilowy po dwóch tygodniach nie zajmuje już miejsca w instrukcji, trwały zostaje")
sprawdz("Mapy gry" in " ".join(dosw.do_wiadomosci("wejdź w sesję o mapie Zamościa")), True, "ale wraca, gdy o nim mowa")
baza.dodaj_fakt("mapę Zamościa robi sesja „Mapy gry”", pamiec.CHWILOWY)
sprawdz(("Zamościa" in dosw.system(), len(baza.fakty())), (True, 2), "powtórzony jest znowu świeży")
zadanie("zapamiętaj, że mapę Zamościa robi sesja Mapy gry", Ekran(), "zapamiętaj Mapę Zamościa robi sesja „Mapy gry”\n= Zapamiętałam.")
sprawdz([f.rodzaj for f in baza.fakty()], [pamiec.TRWALY, pamiec.TRWALY], "o co prosi sam użytkownik, zostaje na stałe")
baza.dodaj_fakt("Mapę Zamościa robi sesja „Mapy gry”", pamiec.CHWILOWY)
sprawdz([f.rodzaj for f in baza.fakty()], [pamiec.TRWALY, pamiec.TRWALY], "i nauka już tego nie osłabi")

fakty_od_nowa()
baza.dodaj_fakt("Mapę Zamościa robi sesja „Mapy gry”", pamiec.CHWILOWY), baza.dodaj_fakt("Ania to siostra Kuby", pamiec.TRWALY)
baza._pytaj("update fakty set powstal = ?", time.time() - (pamiec.DNI_DZIENNIKA + 1) * 86400)
baza.sprzataj()
sprawdz([f.tekst for f in baza.fakty()], ["Ania to siostra Kuby"], "chwilowy znika z pliku razem z dziennikiem z tego czasu, trwały nigdy")

# fakty zapisane przed tym podziałem: jedno pytanie w wolnej chwili
fakty_od_nowa()
nry = [baza.dodaj_fakt(x) for x in ("Ania to siostra Kuby", "Mapę Zamościa robi sesja „Mapy gry”", "Kuba woli jasny motyw")]
pytania = []
dosw.raz = lambda *a: (pytania.append(a[2]), f'{{"chwilowe": [{nry[1]}, 999, "x"]}}')[1]
baza.nauczone([n for n, _ in baza.kolejka_nauki(1000)])
dosw.kiedy["nauka"], dosw.cisza = 0, lambda: 1000
dosw.w_wolnej_chwili()
sprawdz(([f.rodzaj for f in baza.fakty()], len(pytania), "Mapę Zamościa" in pytania[0] if pytania else None), ([pamiec.TRWALY, pamiec.CHWILOWY, pamiec.TRWALY], 1, True), "stare fakty dostają podział jednym pytaniem")
dosw.kiedy["nauka"] = 0
dosw.w_wolnej_chwili()
sprawdz(len(pytania), 1, "i tylko raz")
fakty_od_nowa()
baza.dodaj_fakt("Ania to siostra Kuby")
dosw.raz = lambda *a: "nie wiem"
for _ in range(5):
    dosw.kiedy["nauka"] = 0
    dosw.w_wolnej_chwili()
sprawdz([f.rodzaj for f in baza.fakty()], [pamiec.TRWALY], "gdy nie da się tego ustalić, fakt zostaje na stałe")
fakty_od_nowa()

# ---- 5. zamknięcie w trakcie pracy ----
for i in range(45):
    baza.dopisz_dziennik(f"polecenie numer {i}", "Zrobione.", "udane", [], "", "")
obcy = sqlite3.connect(PLIK, isolation_level=None)
obcy.execute("begin immediate")
dosw._potem(lambda: baza.dodaj_fakt("Zapisane w ostatniej chwili"))
sprawdz(len(dosw.zalegle), 1, "plik zajęty: zapis czeka")
obcy.execute("commit"), obcy.close()
z = sowa2.Zadanie("wyślij raport do Ani", time.time())
z.slad = Slad(None)
s.zadanie = z
dosw.zamknij()
s.zadanie = None
dosw, baza = od_nowa()
sprawdz("Zapisane w ostatniej chwili" in [f.tekst for f in baza.fakty()], True, "przy zamykaniu nadrabia to, co czekało")
w = baza.dziennik(1)[0]
sprawdz((w.polecenie, w.stan, baza.kolejka_nauki()), ("wyślij raport do Ani", "przerwane (zamknięcie Owlhands)", []), "przerwane zamknięciem zostaje w dzienniku i niczego nie uczy")
p = sowa2.Pamiec()
dosw.przywroc(p)
b = " ".join(x["text"] for x in p.bloki())
sprawdz(("polecenie numer 1”" in b, "wyślij raport do Ani" in b, len(p.wpisy)), (True, True, min(sowa2.Pamiec.WSZYSTKIE, len(baza.dziennik(1000)))), "nowe uruchomienie zna cały przebieg, nie tylko 20 ostatnich")

sprawdz(set(atrapa.RUCHY) - {"open", "przesun"}, set(), "test niczego nie dotknął")
print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))

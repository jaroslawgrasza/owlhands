"""To, co się klika w notchu: suwaki, zgoda, cofanie, plan, agenci, iks. Cała Sowa z atrapą modelu, bez okien i bez dźwięku."""
import json
import sys
import threading
import time
from datetime import datetime
from types import SimpleNamespace

from atrapa import czekaj, sowa2, zbuduj
import dziupla
import nazwy
import okna
import ustawienia
import wysilek

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:700]}"))
    if not warunek:
        BLEDY.append(opis)


s = zbuduj()
s.udaje_wyspe = True
m, d = s.mozg, s.dziupla
s.arg.na_sucho = False
sowa2.CHWILA_S = 0.6


def pokazane(t): return [x for n, x in s.ekran if n == t]
def klik(**zd): s.od_wyspy(zd)
def mow(tekst): s.ucho.put(("tekst", tekst, time.time(), 0.3, 0.1))
def wolna(): return s.zadanie is None and not m.zamek.locked()


def zacznij(tury, polecenie="Kliknij to pierwsze."):
    czekaj(wolna)
    s.zajete_do = 0
    m.scenariusz[:] = tury
    s.ekran.clear()
    mow(polecenie)
    czekaj(lambda: s.zadanie is not None or pokazane("odpowiedz"))
    return s.zadanie


# ---- suwaki ----
u = d.u
sprawdz([round(x, 4) for x in d.strojenie] == [sowa2.ucho.PROG_MOWY, sowa2.ucho.NAD_SZUMEM, sowa2.ucho.CISZA_KONCA_S], "domyślne suwaki to dokładnie dzisiejsza Sowa", list(d.strojenie))
sprawdz((u.namysl, u.ostroznosc, u.glos) == ("medium", 0, 1.0), "także namysł, ostrożność i głos", (u.namysl, u.ostroznosc, u.glos))
klik(t="ustaw", co="sluch", v=1)
sprawdz([round(x, 4) for x in d.strojenie[:2]] == [0.0025, 1.6], "czulszy słuch od razu widać w uchu", list(d.strojenie))
klik(t="ustaw", co="cierpliwosc", v=1.0)
sprawdz(d.strojenie[2] == 3.0, "cierpliwość też", list(d.strojenie))
klik(t="ustaw", co="sluch", v="dużo"), klik(t="ustaw", co="nie ma", v=1), klik(t="ustaw", co="uczy", v=0.4)
sprawdz(u["sluch"] == 1.0 and u["uczy"] is True, "bzdura z notcha niczego nie zmienia", u.d)
sprawdz(json.loads((sowa2.DZIENNIK / "ustawienia.json").read_text())["cierpliwosc"] == 1.0, "ustawienia zostają na dysku")
sprawdz(ustawienia.Ustawienia(sowa2.DZIENNIK / "ustawienia.json").d == u.d, "i wracają po restarcie")
sprawdz([wysilek.ocen("Otwórz Safari", w) for w in ("low", "medium", "max")] == ["low", "medium", "max"] and
        [wysilek.ocen("Porównaj wszystkie ceny i policz, która jest najniższa", w) for w in ("low", "medium", "max")] == ["medium", "high", "max"], "namysł przesuwa proste i trudne razem")
klik(t="ustaw", co="sluch", v=0.66), klik(t="ustaw", co="cierpliwosc", v=0.28)
klik(t="ustaw", co="wiesci", v=False)
sprawdz(not s.sesje.wlaczone, "wieści z sesji mają jeden wyłącznik, ten sam co dotąd")
klik(t="ustaw", co="wiesci", v=True)
s.ekran.clear()
klik(t="panel")
sprawdz(pokazane("ustawienia") and pokazane("ustawienia")[0]["glos"] == 1.0 and pokazane("ustawienia")[0]["plany"] == [], "panel dostaje świeży stan", s.ekran)


# ---- ostrożność ----
def pyta(nazwa, dane=None, polecenie="Zamknij tę kartę.", widget="", **cechy):
    z = sowa2.Zadanie(polecenie, time.time())
    z.z_widgetu = widget
    w = threading.Thread(target=s.potwierdz, args=(z, None, SimpleNamespace(member=nazwa, input=SimpleNamespace(to_dict=lambda: dane or {}), **cechy)), daemon=True)
    s.ekran.clear()
    w.start()
    w.join(0.35)
    tak = w.is_alive()
    z.stop.set()
    if z.pytanie is not None:
        z.pytanie.put(("stop", False))
    w.join(3)
    return tak


W, KARTA = {"cel": "Nowy folder", "rola": "AXButton"}, {"text": "cmd+w"}
sprawdz(not pyta("left_click", **W) and not pyta("key", KARTA), "zwykle nie pyta o klik ani o to, co powiedziano wprost")
klik(t="ustaw", co="ostroznosc", v=0.5)
sprawdz(not pyta("left_click", **W) and pyta("key", KARTA) and pyta("left_click", cel="Zapisz", rola="AXButton") and pyta("left_click", cel="Wi-Fi", rola=next(iter(nazwy.PRZELACZNIKI))),
        "„pyta przy zmianach”: zamykanie, zapisywanie i przełączniki")
klik(t="ustaw", co="ostroznosc", v=1.0)
sprawdz(pyta("left_click", **W) and not pyta("screenshot"), "„pyta zawsze”: przed każdym klikiem, ale nie przed patrzeniem")
klik(t="ustaw", co="ostroznosc", v=0.0)
sprawdz(pyta("key", KARTA, widget="Porządki"), "polecenie z widgetu nie jest zgodą na zamykanie")

# ---- zgoda klikiem ----
PYTA = [[("narz", "key", {"text": "cmd+q"})], [("tekst", "Gotowe.")]]
z = zacznij([PYTA])
czekaj(lambda: pokazane("pyta"))
sprawdz(set(pokazane("pyta")[0]) <= {"tekst", "x", "punkt", "uwaga", "krotko", "dymek"}, "pytanie bez starego podpisu", pokazane("pyta"))
z.reka = True
klik(t="zgoda", tak=True)
sprawdz(z.pytanie is not None and z.pytanie.empty(), "gdy kursor niesie Sowa, „Tak” nie jest od użytkownika")
z.reka = False
klik(t="zgoda", tak=True)
sprawdz(czekaj(lambda: pokazane("odpowiedz")) and not pokazane("zgoda"), "„Tak” w notchu zatwierdza, a notch nie dostaje go z powrotem", s.ekran)
z = zacznij([PYTA])
czekaj(lambda: pokazane("pyta"))
klik(t="zgoda", tak=False)
sprawdz(czekaj(lambda: any(b and "[klik]" in t for _, b, t in m.wyniki[-1:])), "„Nie” odmawia, a model wie, że to klik", m.wyniki[-1:])
z = zacznij([PYTA])
czekaj(lambda: pokazane("pyta"))
time.sleep(0.2)
mow("Tak.")
sprawdz(czekaj(lambda: pokazane("zgoda") == [{"tak": True}]), "zgoda głosem gra w notchu ten sam ruch", s.ekran)
z = zacznij([[[("narz", "type", {"text": "Będę o 18."}), ("narz", "key", {"text": "Return"})], [("tekst", "Wysłane.")]]], "Odpisz Ani, że będę o 18, i zapytaj mnie, zanim wyślesz.")
sprawdz(czekaj(lambda: pokazane("pyta")) and pokazane("pyta")[0].get("dymek") == "Będę o 18." and pokazane("pyta")[0]["krotko"] == "Wysłać to?", "przed wysłaniem widać całą treść", s.ekran)
klik(t="stop")
sprawdz(czekaj(wolna) and pokazane("przerwane"), "iks przy pracy znaczy „stop”", s.ekran)


def pytanie_agenta(tresc):
    s.zajete_do = 0
    czekaj(lambda: s.wolna_wyspa())
    s.ekran.clear()
    a = s.agenci.zlec("raport", "Raport", "praca")
    s.agenci.zdarzenie(a, t="pyta", pid="1", tresc=tresc)
    czekaj(lambda: pokazane("pyta"))
    return a


a = pytanie_agenta("Pozwolić agentowi na polecenie: git push")
klik(t="zgoda", tak=True)
sprawdz(s.agenci.odpowiedzi[-1:] == [(a.numer, True)] and not pokazane("odpowiedz") and not pokazane("zgoda"), "klik zgadza się też na pytanie agenta, bez dodatkowego zdania", s.ekran)
s.agenci.zdarzenie(a, t="plan", etapy=["Zbieram", "Piszę"], numer=0)
czekaj(lambda: pokazane("agenci"))
opis = pokazane("agenci")[-1]["opisy"][0] if pokazane("agenci") else {}
sprawdz(opis.get("nazwa") == "Raport" and set(opis) == {"numer", "nazwa", "krok", "etapow", "etap"}, "pod skrzydłami widać, co robi agent", s.ekran)
klik(t="agent_pokaz", nr=a.numer)
sprawdz(a.numer in s.podglad, "klik w wiersz pokazuje jego pracę", s.podglad)
klik(t="agent_stop", nr=a.numer)
sprawdz(s.agenci.zatrzymane[-1:] == [a.numer], "a iks go zatrzymuje", s.agenci.zatrzymane)
klik(t="agent_stop", nr=99)
s.agenci.zdarzenie(a, t="wynik", tekst="Zebrałam wszystko. " * 14)
a.stan = "skończył"
s.podglad.clear()
s.zajete_do = 0
sprawdz(czekaj(lambda: pokazane("odpowiedz"), 6) and pokazane("odpowiedz")[-1].get("dlugie") and pokazane("odpowiedz")[-1]["tytul"] == "Raport", "długi wynik agenta ma tytuł i czeka", pokazane("odpowiedz"))
klik(t="schowaj", co="odpowiedz")
sprawdz(s.zajete_do == 0 and not s.widgety.dluga, "zamknięta odpowiedź zwalnia notch")

# ---- cofanie ----
s.ekran.clear()
s.dosw.wykonaj("zapamietaj", {"tekst": "Ania woli herbatę"})
c = pokazane("cofnij")
sprawdz(len(c) == 1 and c[0]["tekst"] == "Ania woli herbatę" and c[0]["pamiec"] is True, "zapis do pamięci widać", s.ekran)
s.dosw.wykonaj("zapamietaj", {"tekst": "Ania woli herbatę"})
sprawdz(len(pokazane("cofnij")) == 1, "to, co już wiedziała, nie świeci drugi raz", s.ekran)
klik(t="cofnij", nr=c[0]["nr"])
sprawdz(czekaj(lambda: not any(f.tekst == "Ania woli herbatę" for f in s.dosw.baza.fakty())) and czekaj(lambda: any("nie chciał" in p for p in s.przypisy)), "złapane światło: fakt znika, a model o tym wie", list(s.przypisy))
s.ekran.clear()
s.dosw.wykonaj("zapamietaj", {"tekst": "Kuba ma psa"})
klik(t="zapamietane", nr=pokazane("cofnij")[0]["nr"])
time.sleep(0.1)
klik(t="cofnij", nr=pokazane("cofnij")[0]["nr"])
time.sleep(0.1)
sprawdz(any(f.tekst == "Kuba ma psa" for f in s.dosw.baza.fakty()), "po czasie zostaje")
klik(t="ustaw", co="uczy", v=False)
sprawdz(not s.dosw.uczy(), "„Uczy się” da się zgasić")
klik(t="ustaw", co="uczy", v=True)

z = sowa2.Zadanie("Przypomnij mi jutro o telefonie do mamy", time.time())
s.pory.dodaj("w dni robocze 8:00", "Sprawdź kurs euro", True, "", "szukanie", "Kurs euro")
s.ekran.clear()
nr = s.na_pozniej(z, "przypomnij", {"kiedy": "jutro 9:05", "co": "Telefon do mamy."}).numer
c = pokazane("cofnij")
sprawdz(len(c) == 1 and c[0]["tekst"].replace("\xa0", " ") == "Telefon do mamy, jutro 9:05", "zapisane na później da się od razu cofnąć", s.ekran)
def na_liscie(): return [r.numer for r in s.pory.rzeczy]
s.ekran.clear()
klik(t="skrzydla")
plany = pokazane("ustawienia")[-1]["plany"]
sprawdz({p["kiedy"] for p in plany} == {"pn-pt 8:00", "jutro 9:05"} and all(0 <= p["blisko"] <= 1 for p in plany), "plany mówią krótko, kiedy", plany)
klik(t="plan_usun", nr=nr)
c = pokazane("cofnij")
sprawdz(nr not in na_liscie() and c, "klik usuwa z planu i od razu daje to cofnąć", s.ekran)
klik(t="cofnij", nr=c[-1]["nr"])
sprawdz(czekaj(lambda: nr in na_liscie()) and next(r for r in s.pory.rzeczy if r.numer == nr).co == "Telefon do mamy.", "cofnięte wraca pod tym samym numerem", s.pory.rzeczy)
s.ekran.clear()
s.na_pozniej(z, "odwolaj", {"numer": nr})
c = pokazane("cofnij")
sprawdz(nr not in na_liscie() and len(c) == 1, "odwołane słowem też da się cofnąć", s.ekran)
klik(t="cofnij", nr=c[-1]["nr"])
sprawdz(czekaj(lambda: nr in na_liscie()) and na_liscie() == sorted(na_liscie()), "i wraca na swoje miejsce", na_liscie())
s.ekran.clear()
nowa = s.na_pozniej(z, "przypomnij", {"kiedy": "za 2 h", "co": "Wyjmij pranie."}).numer
klik(t="cofnij", nr=pokazane("cofnij")[-1]["nr"])
sprawdz(czekaj(lambda: nowa not in na_liscie()), "rozmyślone przypomnienie znika z planu", na_liscie())
r = s.pory.dodaj("za 1 s", "Za chwilę.")
s.pory.odwolaj(r.numer)
time.sleep(1.1)
s.ekran.clear()
d.odwolane(r)
klik(t="cofnij", nr=pokazane("cofnij")[-1]["nr"])
sprawdz(czekaj(lambda: pokazane("odpowiedz")) and r.numer not in na_liscie(), "gdy jej pora już minęła, mówi, że cofnąć się nie da", s.ekran)
teraz = datetime(2026, 12, 25, 10, 0)
sprawdz([dziupla.kiedy_krotko(SimpleNamespace(pora=(p := dziupla.pory.rozbierz(k, teraz)), termin=p.pierwszy), teraz) for k in
         ("15:05", "pojutrze 9:05", "30.12 9:05", "codziennie 8:00", "co poniedziałek i środę 8:00", "w weekendy 8:00", "w dni robocze 8:00", "co 45 min", "co miesiąc 10. 9:00")] ==
        ["dziś 15:05", "pojutrze 9:05", "śr 30.12 9:05", "codziennie 8:00", "pn, śr 8:00", "sob, nd 8:00", "pn-pt 8:00", "co 45 min", "co miesiąc 9:00"], "każda pora po ludzku")

# ---- notch padł i wstał ----
s.udaje_wyspe = True
nr = s.widgety.pokaz("minutnik", tytul="Makaron", sekundy=100, gotowe="")
nr = pokazane("widget")[-1]["nr"]
def wznowione():
    s.ekran.clear()
    s.widgety.wznow()
    return [(x["tytul"], round(x["sekundy"], -1), x.get("schowana")) for x in pokazane("widget")]
sprawdz(wznowione() == [("Makaron", 100, True)], "minutnik odlicza dalej w nowym notchu", s.ekran)
klik(t="minutnik_zostalo", nr=nr, sekundy=158.4)
sprawdz(wznowione() == [("Makaron", 160, True)], "z dołożoną minutą", s.ekran)
klik(t="schowaj", co="minutnik", nr=nr)
sprawdz(wznowione() == [], "a zamknięty nie wraca", s.ekran)
klik(t="minutnik_zostalo", nr=nr, sekundy=60)
klik(t="minutnik", nr=nr, tytul="Makaron")
sprawdz(wznowione() == [], "skończony też nie", s.ekran)

# ---- okna ----
stan = {"w": (0, 0, 500, 400)}
prawdziwe = okna.zapamietaj, okna.uloz, okna.przywroc, sowa2.skroty.znajdz_aplikacje
okna.zapamietaj, okna.uloz, okna.przywroc = lambda plan: dict(stan), lambda plan: [stan.update(w="połowa") or True], lambda co: stan.update(co)
sowa2.skroty.znajdz_aplikacje = lambda n: (n, f"/Applications/{n}.app")
zacznij([[[("narz", "uloz_okna", {"aplikacja": "Safari", "uklad": "lewa_polowa"})], [("tekst", "Safari stoi po lewej.")]]], "Zrób miejsce obok przeglądarki.")
sprawdz(czekaj(lambda: pokazane("cofnij")), "ustawione okno da się odstawić", (s.ekran, m.wyniki[-2:]))
if pokazane("cofnij"):
    klik(t="cofnij", nr=pokazane("cofnij")[0]["nr"])
    sprawdz(czekaj(lambda: stan["w"] == (0, 0, 500, 400)), "i wraca tam, gdzie stało", stan)
okna.zapamietaj, okna.uloz, okna.przywroc, sowa2.skroty.znajdz_aplikacje = prawdziwe
s.ekran.clear()
klik(t="cofnij", nr=d.cofnij("Coś", lambda: 1 / 0))
sprawdz(czekaj(lambda: pokazane("odpowiedz") and "nie udało" in pokazane("odpowiedz")[0]["tekst"]), "gdy cofnąć się nie da, mówi o tym", s.ekran)

# ---- odpowiedzi ----
zacznij([[[("tekst", "Dłużej: Czemu rata rośnie\nBank dolicza **WIBOR**.\n- W marcu 5,8.")]]], "Wyjaśnij mi, czemu rata rośnie.")
czekaj(lambda: pokazane("odpowiedz"))
o = (pokazane("odpowiedz") or [{}])[0]
sprawdz(o.get("tytul") == "Czemu rata rośnie" and o.get("dlugie") and "**WIBOR**" in o["tekst"] and "\n- " in o["tekst"], "wyjaśnienie dociera całe, z zaznaczeniem i punktami", s.ekran)
sprawdz("**" not in s.dialog[-1][2] and "Dłużej" not in s.dialog[-1][2], "w dialogu są zwykłe zdania", s.dialog[-1])
czekaj(wolna)
s.zajete_do = 0
s.ekran.clear()
mow("Sowa, schowaj to.")
sprawdz(czekaj(lambda: pokazane("schowaj")) and len(m.wyslane) and not pokazane("slyszy"), "„schowaj” chowa ją bez pytania modelu", s.ekran)

print("\nBŁĘDY:" if BLEDY else "\nWszystko przeszło.", *BLEDY)
sys.stdout.flush()
import os  # noqa: E402
os._exit(bool(BLEDY))

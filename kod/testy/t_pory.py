"""Pory zapisane słowami, powtarzanie i to, co przepadło, gdy Mac spał. Czysta logika: zegar w teście stoi tam, gdzie go postawimy."""
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import pory  # noqa: E402

BLEDY = []
TERAZ = datetime(2026, 12, 24, 16, 40, 30)   # czwartek


def sprawdz(jest, ma, opis, szczegoly=""):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis + (f"\n     {szczegoly}" if jest != ma and szczegoly else ""))
    if jest != ma:
        BLEDY.append(opis)


def kiedy(tekst, teraz=TERAZ, ile=1):
    """Najbliższe terminy, zapisane krótko."""
    try:
        p = pory.rozbierz(tekst, teraz)
    except pory.ZlaPora:
        return "nie rozumiem"
    wynik, t = [], p.pierwszy
    while t is not None and len(wynik) < ile:
        wynik.append(t.strftime("%d.%m %H:%M") + (t.strftime(":%S") if t.second else ""))
        t = p.nastepny(t)
    return wynik[0] if ile == 1 else wynik


print("--- jeden raz")
for tekst, ma in (("za 10 min", "24.12 16:50:30"), ("za 45 s", "24.12 16:41:15"), ("za 1 godz 30 min", "24.12 18:10:30"), ("za godzinę", "24.12 17:40:30"),
                  ("za 2 godziny", "24.12 18:40:30"), ("za 3 dni 9:00", "27.12 09:00"), ("za tydzień 9:00", "31.12 09:00"), ("18:00", "24.12 18:00"), ("o 18:00", "24.12 18:00"),
                  ("8:00", "25.12 08:00"), ("dziś 17:00", "24.12 17:00"), ("jutro 8:00", "25.12 08:00"), ("jutro o 8", "25.12 08:00"), ("pojutrze 7:15", "26.12 07:15"),
                  ("piątek 17:30", "25.12 17:30"), ("w piątek o 17:30", "25.12 17:30"), ("czwartek 18:00", "24.12 18:00"), ("w czwartek 9:00", "31.12 09:00"), ("sobota 10:00", "26.12 10:00"),
                  ("3.01 9:00", "03.01 09:00"), ("3.01.2027 9:00", "03.01 09:00"), ("2027-01-03 9:00", "03.01 09:00"), ("2027-01-03T09:00", "03.01 09:00"),
                  ("24.12 9:00", "24.12 09:00"), ("25 grudnia 9:00", "25.12 09:00"), ("25 grudnia o 9:00", "25.12 09:00"), ("1 stycznia 2027 9:00", "01.01 09:00"), ("2026-12-25 08:00:00", "25.12 08:00")):
    sprawdz(kiedy(tekst), ma, tekst)
sprawdz(pory.rozbierz("24.12 9:00", TERAZ).pierwszy.year, 2027, "data bez roku, która już minęła, to następny rok")
for tekst in ("", "kiedyś", "dziś 9:00", "2026-12-24 9:00", "24.12.2026 9:00", "piątek", "jutro", "25:00", "31.02 9:00", "za 0 min", "co 0 min", "codziennie", "jak wrócę", "w weekend 10:00", "30 lutego 9:00"):
    sprawdz(kiedy(tekst), "nie rozumiem", f"„{tekst}”")

print("--- powtarzane")
for tekst, ma in (("codziennie 8:00", ["25.12 08:00", "26.12 08:00", "27.12 08:00"]), ("codziennie o 18:00", ["24.12 18:00", "25.12 18:00"]),
                  ("w dni robocze 8:00", ["25.12 08:00", "28.12 08:00", "29.12 08:00"]), ("dni robocze o 8", ["25.12 08:00", "28.12 08:00"]),
                  ("w weekendy 10:00", ["26.12 10:00", "27.12 10:00", "02.01 10:00"]),
                  ("co poniedziałek i środę 17:00", ["28.12 17:00", "30.12 17:00", "04.01 17:00"]), ("poniedziałek, środa, piątek 9:00", ["25.12 09:00", "28.12 09:00", "30.12 09:00"]),
                  ("w każdy piątek 12:00", ["25.12 12:00", "01.01 12:00"]), ("w piątki 12:00", ["25.12 12:00", "01.01 12:00"]),
                  ("co 45 min", ["24.12 17:25:30", "24.12 18:10:30"]), ("co godzinę", ["24.12 17:40:30", "24.12 18:40:30"]), ("co 2 godziny od 18:00", ["24.12 18:00", "24.12 20:00"]),
                  ("co 2 dni 9:00", ["25.12 09:00", "27.12 09:00"]), ("co tydzień piątek 9:00", ["25.12 09:00", "01.01 09:00"]), ("co 2 tygodnie w piątek 9:00", ["25.12 09:00", "08.01 09:00"]),
                  ("co miesiąc 31.12 9:00", ["31.12 09:00", "31.01 09:00", "28.02 09:00", "31.03 09:00"]), ("co miesiąc 10. 9:00", ["10.01 09:00", "10.02 09:00"]),
                  ("co miesiąc 31. 9:00", ["31.12 09:00", "31.01 09:00", "28.02 09:00", "31.03 09:00", "30.04 09:00"]),
                  ("co rok 12.03 9:00", ["12.03 09:00", "12.03 09:00"]), ("co drugi dzień 9:00", ["25.12 09:00", "27.12 09:00"]), ("co drugi poniedziałek 9:00", ["28.12 09:00", "11.01 09:00"]),
                  ("pon-pt 8:00", ["25.12 08:00", "28.12 08:00"]), ("codziennie 22:00 do 25 grudnia", ["24.12 22:00", "25.12 22:00"]),
                  ("codziennie 8:00 do 26.12", ["25.12 08:00", "26.12 08:00"]), ("codziennie od 26.12 8:00 do 27.12", ["26.12 08:00", "27.12 08:00"]), ("codziennie 8:00 od pojutrza do 27.12", ["26.12 08:00", "27.12 08:00"]),
                  ("w dni robocze od 28.12 9:00", ["28.12 09:00", "29.12 09:00"]), ("codziennie od 8:00", ["25.12 08:00", "26.12 08:00"]), ("od jutra codziennie 8:00 do 26.12", ["25.12 08:00", "26.12 08:00"]), ("codziennie 8:00 do soboty", ["25.12 08:00", "26.12 08:00"]), ("co 30 min do 18:00", ["24.12 17:10:30", "24.12 17:40:30"])):
    sprawdz(kiedy(tekst, ile=len(ma) + ("do" in tekst.split())), ma, tekst)
sprawdz(kiedy("w dni robocze 8:00", datetime(2026, 12, 25, 9)), "28.12 08:00", "w piątek po ósmej następny dzień roboczy to poniedziałek")
for zlecone, tekst, ma in ((datetime(2027, 1, 30, 10), "co miesiąc 30. 9:00", ["28.02 09:00", "30.03 09:00", "30.04 09:00"]), (datetime(2027, 1, 31, 10), "co miesiąc 31. 9:00", ["28.02 09:00", "31.03 09:00", "30.04 09:00"]),
                           (datetime(2027, 4, 2, 10), "co miesiąc 31. 9:00", ["30.04 09:00", "31.05 09:00", "30.06 09:00"]), (datetime(2028, 2, 1, 10), "co 2 miesiące 30. 9:00", ["29.02 09:00", "30.04 09:00", "30.06 09:00"])):
    sprawdz(kiedy(tekst, zlecone, ile=3), ma, f"„{tekst}” zlecone {zlecone:%d.%m}: krótszy miesiąc nie wypada, tylko kończy się wcześniej")

print("--- słowami dla użytkownika")
for tekst, ma in (("za 10 min", "dziś o 16:50"), ("jutro 8:00", "jutro o 8:00"), ("sobota 10:00", "w sobotę 26 grudnia o 10:00"), ("wtorek 10:00", "we wtorek 29 grudnia o 10:00"),
                  ("3.01.2028 9:00", "w poniedziałek 3 stycznia 2028 o 9:00"),
                  ("codziennie 8:00", "codziennie o 8:00, pierwszy raz jutro"), ("w dni robocze 8:00", "w dni robocze o 8:00, pierwszy raz jutro"),
                  ("co poniedziałek i środę 17:00", "w każdy poniedziałek i środę o 17:00, pierwszy raz w poniedziałek 28 grudnia"), ("co 45 min", "co 45 min, pierwszy raz dziś o 17:25"),
                  ("co godzinę do 18:50", "co godzinę, pierwszy raz dziś o 17:40, ostatni raz dziś o 18:40"),
                  ("co miesiąc 10. 9:00", "co miesiąc o 9:00, pierwszy raz w niedzielę 10 stycznia"), ("codziennie 8:00 do 31.12", "codziennie o 8:00, pierwszy raz jutro, ostatni raz w czwartek 31 grudnia")):
    sprawdz(pory.rozbierz(tekst, TERAZ).slowami(TERAZ), ma, tekst)


KAT0 = Path(tempfile.mkdtemp(prefix="sowa-pory-slowa-"))
l0 = pory.Lista(KAT0 / "o-porze.json", teraz=lambda: TERAZ)
pranie, bank = l0.dodaj("za 10 min", "Wyjmij pranie."), l0.dodaj("jutro 9:00", "Zadzwoń do banku.")
maile = l0.dodaj("codziennie 8:00", "Przejrzyj moje nowe maile z ostatniej doby i powiedz krótko, które są ważne: od kogo, o co chodzi. Niczego nie wysyłaj.", zrob=True)
pozniej = l0.dodaj("20:00", "wyjmij pranie", False)
sprawdz([r.krotko() for r in (pranie, maile)], ["Wyjmij pranie.", "Przejrzyj moje nowe maile z ostatniej doby i powiedz krótko…"], "polecenie zapisane dla modelu bywa na pół ekranu, więc w notchu jest jego początek")
sprawdz(pory.potwierdz([("przypomnienie", pranie), ("przypomnienie", bank)], TERAZ), "Przypomnę o 16:50. Przypomnę jutro o 9:00.", "dwie nowe")
sprawdz(pory.potwierdz([("odwolaj", bank), ("odwolaj", pranie)], TERAZ), "Odwołane: Zadzwoń do banku. Wyjmij pranie.", "dwie odwołane")
sprawdz(pory.potwierdz([("odwolaj", bank), ("odwolaj", pranie), ("odwolaj", maile)], TERAZ), "Odwołane: 3 rzeczy.", "więcej odwołanych: sama liczba, bo czytanie ich po kolei trwałoby dłużej niż praca")
sprawdz(pory.potwierdz([("odwolaj", pranie), ("przypomnienie", pozniej)], TERAZ), "Przypomnę o 20:00.", "przesunięte: ważna jest nowa pora")
sprawdz(pory.potwierdz([("odwolaj", pranie), ("przypomnienie", bank)], TERAZ), "Odwołane: Wyjmij pranie. Przypomnę jutro o 9:00.", "odwołane jedno, nowe drugie")

print("--- lista na dysku i zegar")
KAT = Path(tempfile.mkdtemp(prefix="sowa-pamiec-"))
zegar = [TERAZ]


def lista():
    return pory.Lista(KAT / "o-porze.json", teraz=lambda: zegar[0])


def minelo(l, *kiedy_):
    """Co zegar podał o tej porze: (numer, o ile za późno w minutach)."""
    zegar[0] = datetime(*kiedy_)
    return [(r.numer, round((zegar[0] - r.termin).total_seconds() / 60)) for r in l.nadeszly()]


l = lista()
pranie, poczta = l.dodaj("za 10 min", "Wyjmij pranie."), l.dodaj("w dni robocze 8:00", "Przejrzyj pocztę i powiedz, co ważne.", zrob=True)
sprawdz(((KAT / "o-porze.json").stat().st_mode & 0o777, [r.numer for r in lista().rzeczy]), (0o600, [1, 2]), "zapisane od razu i tylko dla właściciela; po restarcie Sowy dalej jest")
sprawdz(l.opis(), "1. dziś o 16:50, przypomnienie: Wyjmij pranie.\n2. w dni robocze o 8:00, najbliżej jutro, polecenie: Przejrzyj pocztę i powiedz, co ważne.", "co jest zaplanowane")
sprawdz(minelo(l, 2026, 12, 24, 16, 50, 0), [], "przed czasem cisza")
sprawdz(minelo(l, 2026, 12, 24, 16, 50, 31), [(1, 0)], "o czasie")
sprawdz(minelo(l, 2026, 12, 24, 16, 50, 40), [], "drugi raz tego samego nie podaje")
sprawdz([r.numer for r in lista().rzeczy], [1, 2], "dopóki nikt tego nie pokazał, zostaje na dysku: gdy Sowa padnie, po starcie wróci")
l.zrobione(pranie)
sprawdz([r.numer for r in lista().rzeczy], [2], "pokazane znika")
sprawdz(minelo(l, 2026, 12, 25, 8, 0, 1), [(2, 0)], "pierwszy dzień roboczy")
l.zrobione(poczta)
sprawdz((minelo(l, 2026, 12, 25, 8, 5), minelo(l, 2026, 12, 26, 8, 5)), ([], []), "powtarzane czeka na następny raz, a sobota to nie dzień roboczy")
sprawdz(minelo(l, 2026, 12, 30, 10, 30), [(2, 150)], "Mac spał od piątku do środy: nadrabia jeden raz, ten ostatni, a nie trzy")
l.zrobione(poczta)
sprawdz(minelo(l, 2026, 12, 30, 23, 0), [], "i nic więcej tego dnia")
sprawdz(minelo(l, 2026, 12, 31, 8, 0, 5), [(2, 0)], "następny o swojej porze")

nowa = lista()
sprawdz(minelo(nowa, 2026, 12, 31, 8, 20), [(2, 20)], "Sowa padła, zanim to zrobiła: po starcie jest dalej do zrobienia")
sprawdz((nowa.odwolaj(2).co[:18], nowa.odwolaj(2), lista().rzeczy), ("Przejrzyj pocztę i", None, []), "odwołane znika z dysku, a drugi raz nie ma czego odwołać")
sprawdz(nowa.jest(poczta), False, "i nie rusza, choć już czekało na wolny notch")

zegar[0] = datetime(2026, 12, 31, 9)
woda = nowa.dodaj("co 60 min do 13:30", "Napij się wody.")
sprawdz(woda.numer, 3, "numer odwołanej rzeczy nie wraca: „odwołaj 2” ma zawsze znaczyć to samo")
ile = []
for g in range(9, 16):
    for r in (nowa.nadeszly() if zegar.__setitem__(0, datetime(2026, 12, 31, g, 1)) is None else []):
        ile.append(g)
        nowa.zrobione(r)
sprawdz((ile, nowa.rzeczy), ([10, 11, 12, 13], []), "co godzinę do podanej pory, potem znika samo")

nowa.dodaj("1.01 9:00", "Zadzwoń do mamy.")
(KAT / "o-porze.json").write_text("{zepsute")
sprawdz(lista().rzeczy, [], "zepsuty plik nie zatrzymuje Sowy")
sprawdz([p.name.startswith("o-porze.json.uszkodzony") for p in KAT.iterdir() if "uszkodzony" in p.name], [True], "i nie ginie, tylko odchodzi na bok")

print("--- krótszy miesiąc po restarcie")
zegar[0] = datetime(2027, 1, 30, 10)
czynsz = lista().dodaj("co miesiąc 30. 9:00", "Zapłać czynsz.")
po = lista()
zegar[0] = datetime(2027, 2, 28, 9, 0, 1)
po.zrobione(po.nadeszly()[0])
sprawdz([r.termin.strftime("%d.%m %H:%M") for r in lista().rzeczy], ["30.03 09:00"], "po lutym wraca na trzydziestego, także wczytany z dysku")
lista().odwolaj(czynsz.numer)

print("--- dysk bez miejsca")
l, prawdziwy = lista(), os.replace


def pelny(*a, **k): raise OSError(28, "No space left on device")


os.replace = pelny
try:
    l.dodaj("za 1 min", "Wyślij Ani raport.", zrob=True)
    blad = ""
except OSError as b:
    blad = b.strerror
sprawdz((blad, [r.co for r in l.rzeczy]), ("No space left on device", []), "czego nie dało się zapisać, tego nie ma też w pamięci: użytkownik usłyszał, że nic z tego nie będzie")
os.replace = prawdziwy
leki = l.dodaj("za 1 min", "Weź leki.")
zegar[0] += timedelta(minutes=1, seconds=1)
l.nadeszly()
os.replace = pelny
l.zrobione(leki)
sprawdz(l.rzeczy, [], "a to, co już się stało, znika, choć zapis się nie udał")
os.replace = prawdziwy

print("--- zadania dla agentów w tle")
zegar[0] = datetime(2027, 3, 1, 7)   # poniedziałek
l = lista()
for r in list(l.rzeczy):
    l.odwolaj(r.numer)
maile = l.dodaj("codziennie 8:00", "Przejrzyj nowe maile.", zrob=True, prosba="codziennie rano przejrzyj mi pocztę", rodzaj="aplikacje", nazwa="Poranna poczta")
loty = l.dodaj("codziennie 8:00", "Sprawdź ceny lotów do Oslo.", zrob=True, rodzaj="szukanie", nazwa="Ceny lotów")
samo = l.dodaj("codziennie 8:00", "Otwórz kalendarz.", zrob=True)
l = lista()
sprawdz([(r.rodzaj, r.nazwa) for r in l.rzeczy], [("aplikacje", "Poranna poczta"), ("szukanie", "Ceny lotów"), ("", "")], "kto to zrobi, zostaje po restarcie")
zegar[0] = datetime(2027, 3, 1, 8, 0, 5)
sprawdz([r.numer for r in l.nadeszly(lambda r: r.rodzaj in pory.BEZ_EKRANU)], [loty.numer], "na zablokowanym ekranie rusza tylko to, co go nie potrzebuje")
l.zrobione(loty)
l.wynik(loty.numer, "Najtaniej 320 zł w piątek.", True)
sprawdz([r.numer for r in l.nadeszly()], [maile.numer, samo.numer], "a reszta po odblokowaniu")
zegar[0] = datetime(2027, 3, 2, 8, 0, 5)
l = lista()
nadeszly = {r.numer: r for r in l.nadeszly()}
t = nadeszly[loty.numer].dla_agenta(zegar[0])
sprawdz((t.startswith("Sprawdź ceny lotów do Oslo.\n"), "wtorek 02.03.2027, 08:00" in t, "wczoraj o 8:00" in t and "„Najtaniej 320 zł w piątek.”" in t, nadeszly[loty.numer].prywatne), (True, True, True, True),
        "agent dostaje zadanie, dzisiejszą datę i poprzedni wynik, także po restarcie", t)
sprawdz("codziennie rano przejrzyj mi pocztę" in (t := nadeszly[maile.numer].dla_agenta(zegar[0])) and "Poprzednim razem" not in t, True, "słowa użytkownika ma zawsze, a poprzedni wynik dopiero, gdy jakiś był", t)
l.odloz(nadeszly[loty.numer], 0.2)
sprawdz(l.nadeszly(), [], "dla agenta nie było miejsca: nie pyta w kółko")
time.sleep(0.25)
sprawdz([r.numer for r in l.nadeszly()], [loty.numer], "tylko próbuje za chwilę jeszcze raz")
for r in l.rzeczy:
    l.zrobione(r)
zegar[0] = datetime(2027, 3, 3, 15)
sprawdz([r.numer for r in l.nadeszly()], [samo.numer], "poranny przegląd siedem godzin później już nikomu nie służy, a polecenie dla samej Sowy oceni model")

print("--- plan z poprzedniej wersji")
STARY = Path(tempfile.mkdtemp(prefix="sowa-pory-"))
zegar[0] = datetime(2027, 3, 2, 10)
stary_plan = json.dumps({"numer": 5, "zadania": [
    {"numer": 2, "nazwa": "Poranna poczta", "zadanie": "Przejrzyj pocztę.", "rodzaj": "aplikacje", "godzina": "08:00", "dni": [0, 1, 2, 3, 4], "nastepne": datetime(2027, 3, 3, 8).timestamp(), "foldery": ["/Users/x/Faktury"],
     "ostatnio": datetime(2027, 3, 2, 8).timestamp(), "wynik": "Dwa ważne maile."},
    {"numer": 4, "nazwa": "Pranie", "zadanie": "Wyjmij pranie.", "rodzaj": "przypomnienie", "godzina": "15:30", "dni": [], "nastepne": datetime(2027, 3, 2, 15, 30).timestamp(), "foldery": [], "ostatnio": 0.0, "wynik": ""}]})
(STARY / "plan.json").write_text(stary_plan)
l = pory.Lista(STARY / "o-porze.json", teraz=lambda: zegar[0])
sprawdz([(r.numer, r.zrob, r.rodzaj, r.nazwa, r.co, r.termin, r.pora.dni, r.foldery, r.wynik) for r in l.rzeczy],
        [(2, True, "aplikacje", "Poranna poczta", "Przejrzyj pocztę.", datetime(2027, 3, 3, 8), (0, 1, 2, 3, 4), ["/Users/x/Faktury"], "Dwa ważne maile."),
         (4, False, "", "Pranie", "Wyjmij pranie.", datetime(2027, 3, 2, 15, 30), (), [], "")], "to, co użytkownik już zaplanował, przechodzi do nowej wersji")
sprawdz((l.dodaj("za 5 min", "Herbata.").numer, (STARY / "plan.json").read_text() == stary_plan), (6, True), "numery idą dalej, a stary plik zostaje, żeby dało się wrócić")
for r in list(l.rzeczy):
    l.odwolaj(r.numer)
l = pory.Lista(STARY / "o-porze.json", teraz=lambda: zegar[0])
sprawdz(l.rzeczy, [], "przenosi raz: odwołane nie wraca po restarcie")
l.dodaj("za 5 min", "Herbata.")
sprawdz(json.loads((STARY / "o-porze.json").read_text())["przejete"], [2, 4], "i pamięta, co przejęła: po powrocie do starej wersji wiadomo, czego już nie powtarzać")
(STARY / "o-porze.json").unlink()
(STARY / "plan.json").write_text("{zepsute")
sprawdz(pory.Lista(STARY / "o-porze.json", teraz=lambda: zegar[0]).rzeczy, [], "nieczytelny stary plan niczego nie zatrzymuje")

print("--- noc zmiany czasu")
os.environ["TZ"] = "Europe/Warsaw"
time.tzset()


def po_ilu_minutach(zlecone, tekst, ile=800):
    """Kiedy naprawdę przyszło, gdy zegar na Macu przestawił się w międzyczasie."""
    od, minelo_min = zlecone.timestamp(), [0]
    l = pory.Lista(Path(tempfile.mkdtemp(prefix="sowa-pory-")) / "o-porze.json", teraz=lambda: datetime.fromtimestamp(od + minelo_min[0] * 60))
    l.dodaj(tekst, "Wyjmij ciasto.")
    for minuta in range(ile):
        minelo_min[0] = minuta
        if l.nadeszly():
            return minuta


for zlecone, tekst, ma in ((datetime(2026, 10, 25, 2, 55), "za 10 min", 10), (datetime(2027, 3, 28, 1, 55), "za 10 min", 10), (datetime(2026, 10, 24, 22), "za 8 godzin", 480), (datetime(2027, 3, 27, 22), "za 8 godzin", 480),
                           (datetime(2026, 10, 24, 22), "8:00", 660), (datetime(2027, 3, 27, 22), "jutro 8:00", 540)):
    sprawdz(po_ilu_minutach(zlecone, tekst), ma, f"„{tekst}” zlecone {zlecone:%d.%m o %H:%M}")
sprawdz(pory.rozbierz("za 1 dzień", datetime(2027, 3, 27, 22)).pierwszy, datetime(2027, 3, 28, 22), "a „za 1 dzień” to jutro o tej samej godzinie")

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))

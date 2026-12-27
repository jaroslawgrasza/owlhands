"""Plik pamięci: drogi, zdania, fakty, dziennik, mapa aplikacji, zapominanie, plik zajęty i uszkodzony. Każdy test na własnym pliku w katalogu tymczasowym."""
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
KAT = Path(tempfile.mkdtemp(prefix="sowa-pamiec-"))
os.environ["SOWA_PAMIEC_PLIK"] = str(KAT / "domyslna.db")
import pamiec  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


def nowa(n="a.db"):
    return pamiec.Baza(KAT / n)


def bajty(n):
    """Wszystko, co leży na dysku pod tą nazwą, razem z dziennikiem zapisu."""
    return b"".join(p.read_bytes() for p in KAT.iterdir() if p.name.startswith(n)).decode("latin1")


def odlozone(n):
    return [p.name for p in KAT.iterdir() if p.name.startswith(f"{n}.uszkodzona")]


# ---- plik ----
b = nowa()
sprawdz(oct((KAT / "a.db").stat().st_mode & 0o777), "0o600", "plik czyta tylko właściciel")
sprawdz(pamiec.domyslny(), KAT / "domyslna.db", "miejsce pliku da się podmienić (testy nie ruszają prawdziwego)")


def otwiera(skrypt, przed="", **srodowisko):
    """Który plik otworzy program o tej nazwie, gdy sam niczego nie wskazał. Dom jest podstawiony, więc prawdziwej pamięci nie dotyka nawet zły wynik."""
    dom = Path(tempfile.mkdtemp(prefix="sowa-dom-"))
    (dom / skrypt).write_text(f"import os, sys\nsys.path.insert(0, {str(Path(pamiec.__file__).parent)!r})\nimport pamiec\n{przed}\nprint(pamiec.Baza().plik)\n")
    srodowisko = {k: v for k, v in os.environ.items() if k != "SOWA_PAMIEC_PLIK"} | {"HOME": str(dom)} | srodowisko
    wynik = Path(subprocess.run([sys.executable, dom / skrypt], env=srodowisko, capture_output=True, text=True, check=True).stdout.strip())
    return "prawdziwa" if dom / "Library/Application Support/Sowa/pamiec.db" == wynik else "wskazana" if wynik.name == "moja.db" else "pusta na boku"


sprawdz(otwiera("sowa2.py"), "prawdziwa", "sama Sowa otwiera prawdziwą pamięć")
sprawdz(otwiera("pomiar.py"), "pusta na boku", "pomiar, który tylko ładuje jej kod, dostaje pustą (24.12.2026 dopisał do prawdziwej 226 zdań)")
sprawdz(otwiera("pomiar.py", f"os.environ['SOWA_PAMIEC_PLIK'] = {str(KAT / 'moja.db')!r}"), "wskazana", "miejsce podane już po wczytaniu kodu też się liczy")

# ---- drogi ----
nr = b.dodaj_droge("Nowa notatka", ["treść notatki"], ["otwórz Notatki", "skrót cmd+n", "pisz {1}", "sprawdź „{1}”"], "Zapisałam notatkę: {1}.", "Notatki", "")
d = b.droga(nr)
sprawdz((d.nazwa, d.parametry, d.kroki[2], d.stan, d.udane, d.pudla), ("Nowa notatka", ["treść notatki"], "pisz {1}", "probna", 0, 0), "nowa droga jest próbna")
sprawdz(b.dodaj_droge("Notatka jeszcze raz", ["treść"], ["otwórz Notatki", "skrót cmd+n", "pisz {1}", "sprawdź „{1}”"], "Gotowe.", "Notatki", ""), nr, "te same kroki to ta sama droga, bez dubla")
b.wynik_drogi(nr, True)
sprawdz((b.droga(nr).stan, b.droga(nr).udane), ("pewna", 1), "po pierwszym udanym powtórzeniu pewna")
b.wynik_drogi(nr, False)
sprawdz((b.droga(nr).stan, b.droga(nr).pudla), ("pewna", 1), "jedno potknięcie jeszcze niczego nie przekreśla")
b.wynik_drogi(nr, True)
sprawdz(b.droga(nr).pudla, 0, "udany przebieg zeruje potknięcia")
b.wynik_drogi(nr, False)
b.wynik_drogi(nr, False)
sprawdz((b.droga(nr).stan, [x.numer for x in b.drogi()]), ("odstawiona", []), "dwa potknięcia z rzędu: droga odstawiona i nikt jej nie proponuje")
sprawdz(b.dodaj_droge("Notatka na nowo", ["treść"], ["otwórz Notatki", "klik „Nowa”", "pisz {1}", "sprawdź „{1}”"], "Gotowe.", "Notatki", "") != nr, True, "nowy sposób na to samo to nowa droga")
for i in range(200):
    n = b.dodaj_droge(f"Droga {i}", [], [f"klik „Przycisk {i}”"], "Gotowe.", "Program", "")
    if i % 2:
        b.wynik_drogi(n, True)
lista = b.drogi(ile=150)
sprawdz((len(lista), sum(x.stan == "pewna" for x in lista)), (150, 100), "lista ma granicę, a sprawdzone drogi mają pierwszeństwo")
b.usun_droge(lista[0].numer)
sprawdz(b.droga(lista[0].numer), None, "drogę da się skasować")

b = nowa("te_same.db")
w_notatkach = b.dodaj_droge("Nowa notatka", ["treść"], ["skrót cmd+n", "pisz {1}"], "Zapisałam.", "Notatki", "", lagodna=True)
w_przypomnieniach = b.dodaj_droge("Nowe przypomnienie", ["treść"], ["skrót cmd+n", "pisz {1}"], "Dodałam.", "Przypomnienia", "", miejsca=[["Przypomnienia", ""], ["Przypomnienia", ""]])
sprawdz((w_notatkach != w_przypomnieniach, b.droga(w_przypomnieniach).aplikacja, b.droga(w_przypomnieniach).miejsca[1]), (True, "Przypomnienia", ["Przypomnienia", ""]), "te same kroki w innej aplikacji to inna droga")
sprawdz((b.droga(w_notatkach).lagodna, b.droga(w_przypomnieniach).lagodna), (True, False), "droga jest łagodna tylko, gdy ktoś to wyraźnie powiedział")
b.dodaj_droge("Nowa notatka", ["treść"], ["skrót cmd+n", "pisz {1}"], "Zapisałam.", "Notatki", "", lagodna=False)
sprawdz(b.droga(w_notatkach).lagodna, False, "przy dwóch ocenach wygrywa ostrożniejsza")

# ---- zdania ----
b = nowa("z.db")
nr = b.dodaj_droge("Szukanie filmu", ["czego szukać"], ["skrót cmd+l", "pisz {1}"], "Szukam: {1}.", "Safari", "youtube.com")
sprawdz([b.zdanie(nr, t, w) for t, w in (("Wyszukaj koty na YouTube", ["koty"]), ("Znajdź mi tamten film o Ani", ["Anna Kowalska"]), ("tak, poproszę", []), ("no dawaj", []), ("koty", ["koty"]), ("wyszukaj na youtube hasło Kotek123", ["hasło Kotek123"]))],
        [True, False, False, False, False, False], "zostaje tylko zdanie, w którym wartość padła dosłownie, a poza nią są słowa, które o coś proszą")
sprawdz([(z.droga, z.wzor) for z in b.zdania()], [(nr, "wyszukaj {1} na youtube")], "zapisany jest wzór, a nie dane")
b.zdanie(nr, "Wyszukaj psy na YouTube", ["psy"])
sprawdz(len(b.zdania()), 1, "ten sam wzór się nie powtarza")
sprawdz([b.odcisk(t) in b.zdania()[0].odciski for t in ("wyszukaj KOTY na YouTube.", "wyszukaj psy na youtube", "wyszukaj konie na youtube")], [True, True, False], "ale wiadomo, które zdania już padły słowo w słowo")
sprawdz("koty" in bajty("z.db"), False, "i to bez zapisywania ich treści")

# ---- sekrety (więcej w t_tajemnice.py) ----
b = nowa("s.db")
sprawdz(b.dodaj_fakt("Hasło do wifi: Kotek123!"), None, "hasła nie zapamięta, nawet poproszona")
b.dopisz_dziennik("zaloguj mnie, kod 482913", "Zalogowałam.", "udane", ["wpisz „Kod” = 482913"], "Safari", "bank.pl")
sprawdz("482913" in bajty("s.db"), False, "kodu nie ma w pliku ani w dzienniku")
sprawdz(b.dziennik()[0].polecenie, "zaloguj mnie, kod [ukryte]", "w dzienniku zostaje zdanie bez kodu")

# ---- fakty ----
b = nowa("f.db")
f = b.dodaj_fakt("Ania to Anna Kowalska, siostra", "osoba")
sprawdz(b.dodaj_fakt("ania to Anna Kowalska, siostra."), f, "ten sam fakt nie zapisuje się drugi raz")
b.dodaj_fakt("Filmy ogląda na YouTube w Safari, na pełnym ekranie", "zwyczaj")
sprawdz([x.tekst for x in b.fakty()], ["Ania to Anna Kowalska, siostra", "Filmy ogląda na YouTube w Safari, na pełnym ekranie"], "fakty po kolei")
b.usun_fakt(f)
sprawdz([x.numer for x in b.fakty()], [f + 1], "fakt da się usunąć")

# ---- zapominanie ----
b = nowa("zap.db")
b.dopisz_dziennik("zapamiętaj, że mój szef to Zenon Sekretny", "Zapamiętałam.", "udane", ["zapamiętaj Szef to Zenon Sekretny"], "", "")
b.dopisz_dziennik("otwórz kalendarz", "Otworzyłam.", "udane", ["otwórz Kalendarz"], "", "")
f = b.dodaj_fakt("Szef to Zenon Sekretny")
sprawdz((b.usun_fakt(f), b.usun_fakt(f)), (True, False), "fakt da się zapomnieć raz")
sprawdz(([w.polecenie for w in b.dziennik()], b.szukaj("zenon"), "enon" in bajty("zap.db")), (["otwórz kalendarz"], [], False), "razem z wpisem, z którego się wziął, i bez śladu w pliku")

# ---- dziennik i szukanie ----
b = nowa("d.db")
dzis = time.time()
b.dopisz_dziennik("Napisz do Ani, że będę później", "Wysłałam.", "udane", ["klik „Anna Kowalska”", "wpisz „Wiadomość” = Będę później"], "Wiadomości", "", dzis - 86400 * 2)
b.dopisz_dziennik("Zmień rekord DNS dla przyklad.pl", "Zmieniłam rekord.", "udane", ["klik „Zapisz”"], "Safari", "domeny.pl", dzis - 86400)
b.dopisz_dziennik("Włącz muzykę", "", "przerwane (ruszyłeś myszą)", [], "Muzyka", "", dzis - 60)
sprawdz([w.polecenie for w in b.szukaj("rekordy dns")], ["Zmień rekord DNS dla przyklad.pl"], "szuka mimo odmiany słów")
sprawdz([w.polecenie for w in b.szukaj("anna")], ["Napisz do Ani, że będę później"], "szuka też w tym, co zrobiła")
sprawdz([w.polecenie for w in b.szukaj("wczoraj", dzis)], ["Zmień rekord DNS dla przyklad.pl"], "„wczoraj” to dzień, a nie słowo")
sprawdz([w.polecenie for w in b.szukaj("przedwczoraj ania", dzis)], ["Napisz do Ani, że będę później"], "dzień i słowo razem")
sprawdz(b.szukaj("hiszpania"), [], "czego nie było, tego nie znajduje")
SR = time.mktime((2026, 12, 24, 12, 0, 0, 0, 0, -1))   # czwartek
sprawdz([pamiec._kiedy(pamiec._slowa(x), SR) is not None for x in ("w środę", "w środy", "we wtorek", "z poniedziałku", "w piątek", "w czwartek", "w sobotę", "w niedzielę", "od soboty")], [True] * 9, "dni tygodnia mimo odmiany")
sprawdz([x for x in ("w środku okna", "na środek", "piąta wieczorem", "piąty wiersz", "czwarta karta", "co czwarty", "wtórny", "środowisko") if pamiec._kiedy(pamiec._slowa(x), SR)], [], "„środek”, „piąta” i „czwarta” to nie dni")
sprawdz([w.polecenie for w in b.dziennik(2)], ["Zmień rekord DNS dla przyklad.pl", "Włącz muzykę"], "ostatnie wpisy od najstarszego")
b.sprzataj(dni=1.5, teraz=dzis)
sprawdz(len(b.dziennik(10)), 2, "stare wpisy znikają")
sprawdz(b.szukaj("anna"), [], "także z wyszukiwania")

# ---- mapa aplikacji ----
b = nowa("m.db")
b.zapisz_menu("Notatki", [("Plik > Nowa notatka", "cmd+n"), ("Plik > Eksportuj jako PDF", "")])
b.zapisz_menu("Notatki", [("Plik > Nowa notatka", "cmd+n"), ("Plik > Eksportuj", "")])
sprawdz(b.menu("Notatki"), [("Plik > Nowa notatka", "cmd+n"), ("Plik > Eksportuj", "")], "menu to stan z ostatniego odczytu")
b.zapisz_nazwy("Notatki", ["Nowa notatka", "Anna Kowalska"], dzien="2026-12-20")
sprawdz(b.nazwy("Notatki"), [], "nazwa widziana jednego dnia to jeszcze nie stały przycisk")
b.zapisz_nazwy("Notatki", ["Nowa notatka", "Usuń"], dzien="2026-12-20")
sprawdz(b.nazwy("Notatki"), [], "drugi odczyt tego samego dnia się nie liczy")
b.zapisz_nazwy("Notatki", ["Nowa notatka"], dzien="2026-12-21")
sprawdz(b.nazwy("Notatki"), ["Nowa notatka"], "to, co było w dwa różne dni, zostaje na mapie")

b = nowa("m2.db")
for dzien in ("2026-12-20", "2026-12-20"):
    b.zapisz_nazwy("Safari | pacjent.gov.pl", ["Wyniki badań", "Kasia Nowak, rozmowa"], dzien, jawna=False)
sprawdz((b.mapy(), [x for x in ("Wyniki", "Kasia", "pacjent.gov") if x in bajty("m2.db")]), ([], []), "strona i napisy widziane jednego dnia: w pliku nie ma ani adresu, ani nazw")
b.zapisz_nazwy("Safari | pacjent.gov.pl", ["Wyniki badań", "Tomek"], "2026-12-21", jawna=False)
sprawdz((b.mapy(), b.nazwy("Safari | pacjent.gov.pl"), "Kasia" in bajty("m2.db")), (["Safari | pacjent.gov.pl"], ["Wyniki badań"], False), "drugiego dnia zostaje to, co się powtarza")
b.zapisz_menu("Safari", [("Plik > Nowe okno", "cmd+n")], "2026-12-21")
b.sprzataj(teraz=time.mktime((2027, 3, 1, 12, 0, 0, 0, 0, -1)))
sprawdz((b.mapy(), b._pytaj("select count(*) from mapa")[0][0]), ([], 0), "czego dawno nie było, to znika z mapy")
b.zapisz_menu("Safari", [("Plik > Nowe okno", "cmd+n")], "2026-12-21")
b.ustaw("menu Safari", "2026-12-21")
b.zapomnij_mape()
sprawdz((b.mapy(), b.stan("menu Safari")), ([], ""), "mapę da się zapomnieć w całości")

# ---- kolejka nauki ----
b.do_nauki({"polecenie": "włącz radio", "kroki": ["klik „Radio”"]})
b.do_nauki({"polecenie": "hasło: Kotek123!", "kroki": ["wpisz „Hasło” = Kotek123!"]})
k = b.kolejka_nauki()
sprawdz([x["polecenie"] for _, x in k], ["włącz radio"], "zadanie z hasłem w ogóle nie trafia do nauki")
b.nauczone([n for n, _ in k])
sprawdz(b.kolejka_nauki(), [], "po nauce kolejka jest pusta")
for i in range(pamiec.KOLEJKA + 20):
    b.do_nauki({"polecenie": f"polecenie {i}", "kroki": []})
k = [z["polecenie"] for _, z in b.kolejka_nauki(1000)]
sprawdz((len(k), k[-1]), (pamiec.KOLEJKA, f"polecenie {pamiec.KOLEJKA + 19}"), "kolejka nie rośnie bez końca: zostają najnowsze")

# ---- stan między uruchomieniami ----
nowa("m.db").ustaw("rozmowa", "zmieniamy DNS")
sprawdz((nowa("m.db").stan("rozmowa"), nowa("m.db").stan("czegoś takiego nie ma")), ("zmieniamy DNS", ""), "stan przeżywa ponowne uruchomienie")

# ---- wszystko albo nic ----
b = nowa("razem.db")
try:
    with b.razem():
        b.dodaj_fakt("pierwszy")
        with b.razem():
            b.dodaj_fakt("drugi")
        raise ValueError
except ValueError:
    pass
sprawdz(b.fakty(), [], "zapis przerwany w połowie nie zostawia połowy")

# ---- plik zajęty przez inny program ----
b = nowa("zajety.db")
b.dodaj_fakt("stary fakt")
inny = sqlite3.connect(KAT / "zajety.db", isolation_level=None)
inny.execute("begin immediate")
t = time.time()
try:
    b.dodaj_fakt("nowy fakt")
    wynik = "zapisany"
except sqlite3.OperationalError:
    wynik = "zajęty"
sprawdz((wynik, time.time() - t < .8, len(b.fakty())), ("zajęty", True, 1), f"zapis nie czeka długo ({time.time() - t:.2f} s), a czytać można dalej")
inny.execute("rollback")
b.dodaj_fakt("nowy fakt")
b.zamknij()
inny.execute("pragma locking_mode=exclusive")
inny.execute("begin exclusive")
inny.execute("insert into stan values('x', 'y')")
stare, pamiec.OTWIERANIE_S = pamiec.OTWIERANIE_S, .4
try:
    nowa("zajety.db")
    wynik = "otwarty"
except sqlite3.OperationalError:
    wynik = "zajęty"
sprawdz((wynik, odlozone("zajety.db")), ("zajęty", []), "zajęty przy starcie: nikt nie odkłada zdrowego pliku na bok")
inny.execute("commit")
inny.close()
sprawdz([f.tekst for f in nowa("zajety.db").fakty()], ["stary fakt", "nowy fakt"], "a gdy się zwolni, jest w nim wszystko")


class BezMiejsca(pamiec.Baza):
    def _otworz(self):
        b = sqlite3.OperationalError("database or disk is full")
        b.sqlite_errorcode = 13
        raise b


try:
    BezMiejsca(KAT / "zajety.db")
except sqlite3.OperationalError:
    pass
sprawdz((odlozone("zajety.db"), len(nowa("zajety.db").fakty())), ([], 2), "brak miejsca na dysku to nie uszkodzenie: plik zostaje")
pamiec.OTWIERANIE_S = stare


# ---- uszkodzony plik ----
def zapelniona(n):
    b = nowa(n)
    for i in range(300):
        b.dopisz_dziennik(f"polecenie numer {i}", "Zrobione.", "udane", [f"klik „Pozycja {i}”"] * 4, "Safari", "youtube.com")
    for i in range(40):
        b.dodaj_droge(f"Droga {i}", ["co"], [f"klik „Pozycja {i}”", "pisz {1}"], "Zrobione.", "Notatki", "")
        b.dodaj_fakt(f"Fakt numer {i}: osoba {i} to znajoma")
    b.zdanie(1, "wejdź w pozycję zero i wpisz mleko", ["mleko"])
    return b


def zepsuj(n, znacznik=b"", tabela=""):
    """Jedna strona pliku zamieniona w śmieci: ta z podanym tekstem albo główna strona tabeli."""
    b = pamiec.Baza(KAT / n)
    b._pytaj("pragma wal_checkpoint(truncate)")
    strona = b._pytaj("select rootpage from sqlite_schema where name = ?", tabela)[0][0] - 1 if tabela else (KAT / n).read_bytes().index(znacznik) // 4096
    b.zamknij()
    with open(KAT / n, "r+b") as f:
        f.seek(strona * 4096)
        f.write(b"\x55" * 4096)


for tabela in ("fakty", "drogi", "mapa"):
    n = f"zla_{tabela}.db"
    zapelniona(n).zamknij()
    zepsuj(n, tabela=tabela)
    b = nowa(n)
    sprawdz((len(b.dziennik(1000)), len(b.fakty()), len(b.drogi()), len(odlozone(n)) > 0, b.dodaj_fakt("działa dalej") is not None), (300, 0 if tabela == "fakty" else 40, 0 if tabela == "drogi" else 40, True, True),
            f"zła strona w tabeli {tabela}: reszta pamięci przeżywa")
zapelniona("zla_srodek.db").zamknij()
zepsuj("zla_srodek.db", "Pozycja 150".encode())   # tak zapisane tylko w dzienniku: w indeksie słów są małe litery
b = nowa("zla_srodek.db")
ile = len(b.dziennik(1000))
sprawdz((250 < ile < 300, len(b.szukaj("polecenie numer 299")) > 0, b.zdania()[0].odciski == {b.odcisk("wejdź w pozycję zero i wpisz mleko")}), (True, True, True), f"zła strona w środku dziennika: wpisy przed nią i za nią zostają ({ile} z 300)")
# ---- plik sprzed 24.12.2026: zdania nie miały klucza, po którym poznaje się to samo polecenie powiedziane inaczej ----
def bez_kluczy(n):
    b = zapelniona(n)
    b.dopisz_dziennik("Pokaż nową kartę", "Otworzyłam.", "udane", ["skrót cmd+t"], "Safari", "")
    b.zdanie(2, "Pokaż nową kartę", [])
    b._pytaj("alter table zdania drop column klucz")
    b.zamknij()


bez_kluczy("stary.db")
sprawdz([z.klucz for z in nowa("stary.db").zdania()], ["", pamiec.klucz("pokaż nową kartę")], "stary plik dostaje klucze, a pełne zdanie bierze z dziennika")
bez_kluczy("stary_zly.db")
zepsuj("stary_zly.db", tabela="fakty")
sprawdz(sorted(z.klucz for z in nowa("stary_zly.db").zdania()), ["", pamiec.klucz("pokaż nową kartę")], "także wtedy, gdy trzeba go ratować")
sprawdz([pamiec.klucz(a) == pamiec.klucz(b) for a, b in (("No, nowa karta", "Otwórz nową kartę!"), ("wróćmy na stronę główną", "Wróć na stronę główną"), ("pokaż zdjęcie", "pokaż zdjęcia"), ("wejdź w to", "wejdź w tamto"))],
        [True, True, False, False], "klucz pomija wypełniacze i końcówkę biernika, ale nie liczbę mnogą")
sprawdz([pamiec.klucz(t) for t in ("", "no dobra", "yyy")], ["", "", ""], "z samych wypełniaczy klucza nie ma")
(KAT / "zly.db").write_bytes(b"to nie jest baza" * 100)
zla = nowa("zly.db")
sprawdz((zla.dodaj_fakt("działa dalej") is not None, len(odlozone("zly.db"))), (True, 1), "plik, który nie jest bazą: odkłada go na bok i zaczyna nowy, zamiast się wywrócić")
for p in KAT.glob("zly.db.uszkodzona*"):
    os.utime(p, (time.time() - 40 * 86400,) * 2)
zla.sprzataj()
sprawdz(odlozone("zly.db"), [], "odłożony plik znika po miesiącu: pamięć ma być jednym plikiem")

print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))

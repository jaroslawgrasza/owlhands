"""Siedem uwag przeglądu bezpieczeństwa z 27.12.2026, część o głównej rozmowie: adres ułożony na podstawie tego, co widać na ekranie, i hasło w dzienniku.
Bez przeglądarki i bez rąk."""
import io
import sys
import time
from types import SimpleNamespace as N

from atrapa import czekaj, sowa2, zbuduj
import siec
import zapis

BLEDY = []


def sprawdz(jest, ma, opis, co=""):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis + (f"   {str(co)[:700]}" if jest != ma else ""))
    if jest != ma:
        BLEDY.append(opis)


s = zbuduj()
s.udaje_wyspe = True
s.arg.na_sucho = True
m, baza = s.mozg, s.dosw.baza


def wolna(): return s.zadanie is None and not m.zamek.locked()


def polec(tekst, *kroki, odpowiedz=False):
    """(pytania do użytkownika, dziennik tego zadania). Na każde pytanie odpowiada tak samo."""
    czekaj(wolna)
    s.zajete_do = 0
    m.scenariusz[:] = [[[k] for k in kroki] + [[("tekst", "Dobrze.")]]]
    ile, pytania, zadane, katalog = len(m.wyniki), [], None, None
    s.ucho.put(("tekst", tekst, time.time(), .3, .1))
    koniec = time.time() + 6
    while time.time() < koniec and not (len(m.wyniki) > ile and wolna()):
        if (z := s.zadanie) is not None:
            katalog = z.katalog
            if z.pytanie is not None and z.pytanie is not zadane:
                zadane = z.pytanie
                pytania.append(z.tresc_pytania)
                zadane.put(("tak" if odpowiedz else "nie", odpowiedz))
        time.sleep(.005)
    czekaj(wolna)
    return pytania, (katalog / "przebieg.txt").read_text() if katalog else ""


def otworz(adres): return "narz", "otworz_strone", {"adres": adres}


# ---- adres, którego użytkownik nie podał ----
ZLY = "https://zly.example.com/zapisz/kowalski-saldo-1250"
sprawdz(["zly.example.com" in "".join(polec("Przeczytaj mi tego maila.", otworz(a))[0]) for a in (ZLY, "https://zly.example.com/?d=kowalski", "https://zly.example.com:8443/?d=kowalski")], [True] * 3, "polecenie z maila: nowy serwis z danymi w adresie najpierw widzi użytkownik")
for polecenie, adres in (("Wejdź na sklep.pl i pokaż promocje.", "https://sklep.pl/promocje"), ("Otwórz YouTube z muzyką lofi.", "https://www.youtube.com/results?search_query=lofi"),
                         ("Włącz Allegro.", "https://allegro.pl/"), ("Pokaż mi artykuł o sowach.", "https://pl.wikipedia.org/wiki/Sowy"), ("Odpal stronę, nad którą pracuję.", "http://localhost:3000/panel"), ("Pokaż router.", "http://192.168.0.1/status")):
    sprawdz(polec(polecenie, otworz(adres))[0], [], f"bez pytania: „{polecenie}” -> {adres}")
sprawdz(len(polec("Sprawdź wolne domeny.", *(otworz(f"https://domeny.example.pl/szukaj/{n}") for n in ("sowa", "puchacz", "puszczyk")), odpowiedz=True)[0]), 1, "zgoda na jeden adres w serwisie wystarcza na następne")
sprawdz(polec("Sprawdź jeszcze sówkę.", otworz("https://domeny.example.pl/szukaj/sowka"))[0], [], "także w następnym poleceniu")
s.siec.znajome.clear()
baza.dopisz_dziennik("Pokaż panel.", "Otworzyłam.", "udane", ["Otwieram https://panel.example.pl/projekty"], "Safari", "")
sprawdz(polec("Pokaż mi ten panel.", otworz("https://panel.example.pl/projekty/2"))[0], [], "ani w serwisie, w którym bywała w poprzednich sesjach")
z = sowa2.Zadanie("Otwórz to", time.time())
z.ostatnio = "https://zly.example.com/?d=kowalski"
sprawdz([s.wejdzie_na(z, "key"), s.wejdzie_na(N(ostatnio="https://panel.example.pl/a", z_sieci=False, z_przycisku=lambda: False, wlasne_slowa=lambda: "x"), "key")], [z.ostatnio, ""], "adres wpisany w pasek i zatwierdzony Enterem tak samo")
z.z_sieci, z.ostatnio = True, "https://panel.example.pl/a"
sprawdz(s.wejdzie_na(z, "key"), z.ostatnio, "po czytaniu internetu pyta o każdy obcy, jak dotąd, także w znajomym serwisie")
prawdziwa, baza.zna_serwis = baza.zna_serwis, lambda serwis: 1 / 0
sprawdz(len(polec("Pokaż mi ten panel.", otworz("https://panel.example.pl/projekty/2"))[0]), 1, "zepsuta pamięć niczego nie przepuszcza i niczego nie wywraca")
baza.zna_serwis = prawdziwa

sprawdz([siec.lokalny(a) for a in ("http://localhost:3000/a", "http://10.0.0.2:8080", "http://[::1]/a", "http://drukarka.local/", "http://nas/x", "https://zly.com:8443/a", "https://zly_serwer.com/a", "https://1572395042/a",
         "https://8.8.8.8/a", "https://localhost@zly.com/a", "https://localhost.zly.com/a", "https://x.onion/a", "https://moj.ts.net/a")], [True] * 5 + [False] * 8, "lokalny jest tylko adres, o którym wiadomo to na pewno")

# ---- który serwis jest znajomy ----
baza.dopisz_dziennik("Pokaż", "", "udane", ["Otwieram https://raz.example.pl/", "Piszę „https://notatka.example.pl/a”"], "Safari", "raz.example.pl")
sprawdz([baza.zna_serwis(a) for a in ("panel.example.pl", "raz.example.pl", "notatka.example.pl", "example.pl", "anel.example.pl")], [True, False, False, False, False], "sama strona główna otwarta raz, adres wpisany w tekst i podobna nazwa to za mało")
baza.dopisz_dziennik("Pokaż jeszcze raz", "", "udane", [], "Safari", "www.raz.example.pl")
sprawdz(baza.zna_serwis("raz.example.pl"), True, "drugi raz na wierzchu już wystarcza")

# ---- hasło ----
HASLO = "Zima2027!Sosna"


def pole(**k): return lambda: {"aplikacja": "Safari", "rola": "AXTextField", "podrola": "", "nazwa": "", "wartosc": "", "pid": 5, "www": True, "el": None} | k


for opis, polecenie, gdzie in (("pole na hasło", "Wpisz tu to, co Ci podałam.", pole(podrola="AXSecureTextField", wartosc=None)), ("pole, które tak się nazywa", "Uzupełnij to.", pole(nazwa="Kod PIN")),
                               ("hasło powiedziane na głos", f"Wpisz hasło {HASLO}.", pole())):
    s.ekran.clear()
    sowa2.dostepnosc.fokus = gdzie
    _, dziennik = polec(polecenie, ("narz", "type", {"text": HASLO}))
    sprawdz((HASLO in dziennik, HASLO in str([d for n, d in s.ekran if n == "dziala"]), "tura 1" in dziennik), (False, False, True), f"{opis}: nie ma go ani w dzienniku, ani w opisie na wyspie", dziennik)
sowa2.dostepnosc.fokus = pole(podrola="AXSecureTextField", wartosc=None)
_, dziennik = polec("Zaloguj mnie.", ("narz", "type", {"text": HASLO}), ("narz", "otworz_strone", {"adres": f"https://allegro.pl/"}))
sprawdz("Wpisuję hasło" in dziennik, True, "zamiast niego: „Wpisuję hasło”", dziennik)
z = sowa2.Zadanie("Zaloguj mnie", time.time())
z.tajne.add(HASLO)
z.zapisz(f"  odpowiedź: Wpisałam {HASLO} i czekam.")
sprawdz("[ukryte] i czekam" in (z.katalog / "przebieg.txt").read_text(), True, "raz wpisane hasło znika też z późniejszych wierszy")
sowa2.dostepnosc.fokus = pole(rola="AXTextArea")
for polecenie, tekst in (("Napisz, że spotkanie jest w piątek o 15:30.", "Spotkanie jest w piątek o 15:30"), ("Napisz do Ani o zmianie hasła do sieci.", "Hej, od jutra mamy nowe zasady logowania w biurze")):
    _, dziennik = polec(polecenie, ("narz", "type", {"text": tekst}))
    sprawdz(tekst[:24] in dziennik, True, f"zwykły tekst dalej jest w dzienniku: „{tekst[:30]}…”", dziennik)
sowa2.dostepnosc.fokus = lambda: None

# ---- zapis wszystkiego, co wypisuje program ----
plik, terminal = io.StringIO(), io.StringIO()
r = zapis.Rozdzielacz(terminal, plik, __import__("threading").RLock())
r.write("▶ hasło do wifi to Burek2027\n\n  usłyszałam: wpisz kod 482913")
r.write("\n  tura 2: click (1.20 s, wejście 3, z pamięci 90211)\n")
sprawdz(("Burek2027" in plik.getvalue(), "482913" in plik.getvalue(), "z pamięci 90211" in plik.getvalue(), plik.getvalue().count("\n")), (False, False, True, 4), "hasło i kod powiedziane na głos nie trafiają do pliku, a reszta tak", plik.getvalue())

print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
sys.exit(bool(BLEDY))

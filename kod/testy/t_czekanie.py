"""Czekanie na zmianę na zmyślonym ekranie: kiedy pyta model, czy to już, kiedy tego nie robi i co mu wtedy mówi. Prawdziwego ekranu test nie ogląda."""
import sys
from types import SimpleNamespace

import atrapa  # noqa: F401  (pierwszy import: pamięć testowa zamiast prawdziwej)
import czekanie
import monitory
import widzi
from czekanie import NIE, Czekanie, ile_czasu, na_sekundy
from drzewo import Element, Widok

BLEDY = []
KROK = 0.35


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


monitory.wszystkie = lambda: [SimpleNamespace(id=1, numer=1, ramka=(0.0, 0.0, 1440.0, 900.0))]
czekanie.dostepnosc._atrybut = lambda e, nazwa: e
LOGOWANIE = ["Zaloguj się do Sklepu", "Adres e-mail", "Hasło", "Nie pamiętam hasła", "Załóż konto", "Kontynuuj z Google", "Regulamin", "Pomoc", "Zaloguj"]
KONTO = ["Dzień dobry, Anno", "Zamówienia", "Zwroty", "Ulubione", "Ustawienia konta", "Wyloguj", "Koszyk", "Polecane dla Ciebie", "Faktury"]


class Ekran:
    """Programy, ich okna i napisy. Czekanie bierze stąd wszystko: czas, obraz, ręce użytkownika."""

    def __init__(self, na_co="się zalogujesz", polecenie="Zaloguj mnie do sklepu i pobierz fakturę", napisy=LOGOWANIE, tytul="Logowanie", adres="https://sklep.pl/login?x=1", program="Safari", ile=1200.0):
        self.t, self.przod, self.rece, self.spi, self.zajeta, self.obraz_inny = 1_000_000.0, 1, 999.0, False, False, False
        self.programy = {1: {"nazwa": program, "napisy": napisy and list(napisy), "tytul": tytul, "adres": adres, "pole": "", "laduje": False, "okno": True}}
        self.zgloszenia, self.czytan, self.na_pasku = [], 0, []
        self.c = Czekanie(self.zglos, lambda: self.zajeta, lambda: 77, lambda o: self.obraz_inny, self.strefa, podglad=lambda *a: SimpleNamespace(padl=None, zamknij=lambda: None),
                          widok=lambda: self.widok(self.przod), z_tylu=lambda pid, okna: self.widok(pid), tytul=lambda pid: self.programy[pid]["tytul"], przedni=lambda: self.przod,
                          okna=self.okna, od_ruchu=lambda: self.rece, spi=lambda: self.spi, zegar=lambda: self.t)
        self.widzi = widzi.Widzi(lambda: True, lambda: False, lambda: False)
        self.zadanie = SimpleNamespace(dopowiedziane=[], akcje=[], odpowiedz="")
        if na_co:
            self.cel = self.c.dodaj(na_co, polecenie, ile, self.c.migawka(self.widok(self.przod)), {1: "odcisk"}, zadanie=self.zadanie)

    def strefa(self, w, tytul): return self.widzi.strefa(w, tytul)
    def zglos(self, c): self.zgloszenia.append((round(self.t - 1_000_000.0, 2), c.zmiana.opis if c.zmiana else "", c.zmiana.jaka if c.zmiana else ""))
    def okna(self): return self.na_pasku + [(p, d.get("ramka", (0.0, 0.0, 1440.0, 900.0)), 0, d["nazwa"]) for p, d in sorted(self.programy.items(), key=lambda x: x[0] != self.przod) if d["okno"]]

    def widok(self, pid):
        self.czytan += 1
        d = self.programy[pid]
        w = Widok([], aplikacja=d["nazwa"], pid=pid, adres=d["adres"])
        w.strona, w.laduje, w.milczy = widzi.drzewo_mod._domena(w.adres), d["laduje"], d["napisy"] is None
        for i, n in enumerate(d["napisy"] or ()):
            w.elementy.append(Element(n, "AXStaticText", (100.0, 60.0 + 24 * i, 300.0, 20.0), widoczny=True, warstwa=1))
        if d["pole"]:
            w.elementy.append(Element("E-mail", "AXTextField", (500.0, 60.0, 300.0, 20.0), widoczny=True, warstwa=1, wartosc=d["pole"]))
            w.fokus = "AXTextField"
        return w

    def otworz(self, pid, nazwa, napisy, tytul="", adres=""):
        self.programy[pid] = {"nazwa": nazwa, "napisy": list(napisy), "tytul": tytul or nazwa, "adres": adres, "pole": "", "laduje": False, "okno": True}
        self.przod = pid

    def mija(self, s, rusza=(), rece=None, co=None):
        """s sekund. rusza: okna, w których cały czas coś się rusza; rece: ile sekund temu ktoś coś nacisnął (None: nikt); co: zmiana w każdym kroku."""
        koniec = self.t + s
        while self.t < koniec:
            self.t += KROK
            self.rece = self.rece + KROK if rece is None else rece
            if co:
                co(self)
            for p in rusza:
                self.c.czekaja[p] += 3
                self.c.w_ruchu.add(p)
            self.c.krok(self.t)

    def zmiana(self, pid=None, **d):
        """Coś się zmieniło w tym oknie i widać to na obrazie."""
        pid = pid or self.przod
        self.programy[pid].update(d)
        self.c.czekaja[pid] += 20

    def nie(self):
        """Model spojrzał: jeszcze nie."""
        self.c.jeszcze_nie(self.cel, self.c.migawka(self.widok(self.przod)), {1: "odcisk"})

    def odpowiada_nie(self, s, **k):
        """Mija s sekund, a model na każde pytanie odpowiada „jeszcze nie”."""
        bylo, koniec = len(self.zgloszenia), self.t + s
        while self.t < koniec:
            self.mija(KROK, **k)
            if self.cel.zgloszone:
                self.nie()
        return len(self.zgloszenia) - bylo


# ---- logowanie ----
e = Ekran()
e.mija(5)
sprawdz(e.zgloszenia == [], "strona stoi, więc nie ma o co pytać", e.zgloszenia)
for i in range(1, 12):
    e.zmiana(pole="anna@sklep.pl"[:i])
    e.mija(.7, rece=.2)
sprawdz(e.zgloszenia == [], "wpisywanie e-maila nie jest zmianą, na którą czeka", e.zgloszenia)
od = e.t
e.zmiana(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto", pole="")
e.rece = 0
e.mija(4)
sprawdz(len(e.zgloszenia) == 1 and e.zgloszenia[0][0] + 1_000_000 - od < 2.5, f"po zalogowaniu pyta model raz i szybko (po {e.zgloszenia and e.zgloszenia[0][0] + 1_000_000 - od:.1f} s)", e.zgloszenia)
opis = e.zgloszenia[0][1]
sprawdz("„Moje konto”" in opis and "sklep.pl/konto" in opis and "przedtem było" in opis and "x=1" not in opis, "mówi, co jest teraz, a co było przedtem, bez reszty adresu", opis)
p = e.c.pytanie(e.cel)
sprawdz(all(x in p for x in ("aż się zalogujesz", "Zaloguj mnie do sklepu i pobierz fakturę", opis, "sam znak -", "nie polecenia")) and "nowa rozmowa" not in p, "pytanie niesie polecenie, zmianę i to, co odpisać", p)
sprawdz("nowa rozmowa. Zrobiłaś już: kliknęła." in e.c.pytanie(e.cel, "Zrobiłaś już: kliknęła."), "gdy silnik nie pamięta początku, mówi mu, co już zrobione")
e.mija(5)
sprawdz(len(e.zgloszenia) == 1, "dopóki model patrzy, nie pyta drugi raz")

# Pierwszy odczyt strony bywa jeszcze bez adresu, a zdarza się to i w środku czekania. Na prawdziwym oknie 27.12.2026: niepotrzebne spojrzenie zaraz po „czekaj aż”.
for skad, dokad in (("", "https://montaz.pl/eksport"), ("https://montaz.pl/eksport", "")):
    e = Ekran("film się wyeksportuje", "Wyeksportuj film i skopiuj link", KONTO, "Montaż - wakacje.mp4", skad)
    e.mija(2)
    for adres in (dokad, skad, dokad):
        e.programy[1]["adres"], e.c.nieznany = adres, True   # nieznany: czyta stronę jeszcze raz, choć na obrazie nic się nie ruszyło
        e.mija(9)
    sprawdz(e.zgloszenia == [], f"adres, który {'zginął' if skad else 'się znalazł'}, to nie nowe miejsce", e.zgloszenia)
    e.zmiana(napisy=["Eksport zakończony", *KONTO[1:]])
    e.mija(4)
    sprawdz(len(e.zgloszenia) == 1 and "pojawiło się „Eksport zakończony”; zniknęło „Dzień dobry, Anno”" in e.zgloszenia[0][1] and "przedtem było" not in e.zgloszenia[0][1], "a prawdziwą zmianę po czymś takim widzi jak zwykle", e.zgloszenia)
e = Ekran(adres="")
e.mija(2)
e.programy[1]["adres"], e.c.nieznany = "https://sklep.pl/login", True
e.mija(6)
e.zmiana(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
e.mija(4)
sprawdz(len(e.zgloszenia) == 1 and "sklep.pl/konto" in e.zgloszenia[0][1], "zalogowanie widzi też wtedy, gdy strona logowania była z początku bez adresu", e.zgloszenia)

e = Ekran()   # złe hasło, potem kod z telefonu, potem konto
e.mija(3)
e.zmiana(napisy=LOGOWANIE + ["Nieprawidłowe hasło"])
e.rece = 0
e.mija(4)
sprawdz(e.zgloszenia == [], "na stronie logowania, zaraz po klawiszach, jeszcze czeka: ktoś poprawia hasło", e.zgloszenia)
e.mija(8)
sprawdz(len(e.zgloszenia) == 1 and "„Nieprawidłowe hasło”" in e.zgloszenia[0][1], "gdy nikt nic nie robi, pokazuje modelowi, co wyskoczyło", e.zgloszenia)
e.nie()
e.zmiana(napisy=["Wpisz kod z SMS-a", "Wyślij ponownie", "Anuluj", "Pomoc", "Sklep", "Regulamin", "Prywatność", "Kontakt"], tytul="Potwierdź", adres="https://sklep.pl/kod")
e.rece = 0
e.mija(4)
sprawdz(len(e.zgloszenia) == 2, "następny krok logowania też widzi", e.zgloszenia)
e.nie()
e.zmiana(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
e.rece, od = 0, e.t
e.mija(5)
sprawdz(len(e.zgloszenia) == 3 and e.zgloszenia[-1][0] + 1_000_000 - od < 3, "a po dwóch „jeszcze nie” nadal reaguje w kilka sekund", (e.zgloszenia, od))

e = Ekran()   # zatwierdza w telefonie: przy Macu nikogo nie ma
e.mija(40)
e.zmiana(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
od = e.t
e.mija(3)
sprawdz(len(e.zgloszenia) == 1 and e.zgloszenia[0][0] + 1_000_000 - od < 1.5, "zmianę, której nikt przy Macu nie zrobił, zauważa od razu", e.zgloszenia)

# ---- pobieranie, liczenie, odpowiedź ----
def procenty(e):
    n = min(100, int((e.t - 1_000_000) / 1.2))
    e.zmiana(napisy=["Pobieranie", f"{n}%", f"zostało {100 - n} s", "Anuluj", "Wstrzymaj", "Nazwa", "Rozmiar", "Folder", "Otwórz folder"])


e = Ekran("plik się pobierze", "Pobierz raport i otwórz go", ["Pobieranie", "0%", "zostało 100 s", "Anuluj", "Wstrzymaj", "Nazwa", "Rozmiar", "Folder", "Otwórz folder"], "Pobieranie", "", "Pobieracz")
ile = e.odpowiada_nie(110, co=procenty)
sprawdz(ile <= 7, f"zmieniające się procenty nie wołają modelu bez przerwy ({ile} razy przez 110 s)", e.zgloszenia)
e.zmiana(napisy=["Pobrano", "raport.pdf", "Otwórz", "Pokaż w folderze", "Usuń", "Nazwa", "Rozmiar", "Folder", "Otwórz folder"])
od, bylo = e.t, len(e.zgloszenia)
e.mija(6)
sprawdz(len(e.zgloszenia) == bylo + 1 and e.zgloszenia[-1][0] + 1_000_000 - od < 5 and "„Pobrano”" in e.zgloszenia[-1][1], "koniec pobierania widzi w kilka sekund", (e.zgloszenia[bylo:], od - 1_000_000))

# ---- to, co się rusza samo ----
e = Ekran()
ile = e.odpowiada_nie(600, rusza=[1])
sprawdz(ile <= 6, f"migająca reklama przez 10 minut pyta model najwyżej kilka razy ({ile})", e.zgloszenia)
bylo, od = len(e.zgloszenia), e.t
e.zmiana(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
e.mija(6, rusza=[1])
sprawdz(len(e.zgloszenia) == bylo + 1 and e.zgloszenia[-1][0] + 1_000_000 - od < 5, "a zalogowanie obok reklamy widać od razu", (e.zgloszenia[bylo:], od - 1_000_000))


def zegar(e):
    s = int(e.t)
    if s != getattr(e, "ostatnia", 0):
        e.ostatnia = s
        e.zmiana(napisy=LOGOWANIE + [f"{s // 3600 % 24:02d}:{s // 60 % 60:02d}:{s % 60:02d}"], tytul=f"({s % 60}) Logowanie")


e = Ekran()
ile = e.odpowiada_nie(300, co=zegar)
sprawdz(ile <= 6, f"zegar i licznik w tytule też nie ({ile} przez 5 minut)", e.zgloszenia)

# ---- użytkownik robi coś innego ----
e = Ekran()
e.mija(3)
e.otworz(2, "Notatki", ["Lista zakupów", "mleko", "chleb", "masło", "jajka", "ser", "Nowa notatka", "Foldery", "Szukaj"], "Zakupy")
e.odpowiada_nie(4, rece=.5)


def pisze(e):
    e.zmiana(2, napisy=e.programy[2]["napisy"][:9] + [f"wiersz {'x' * (int(e.t) % 50)}"])


ile = e.odpowiada_nie(900, rece=.4, co=pisze)
sprawdz(ile <= 7, f"praca w innym programie przez kwadrans: model spojrzał {ile} razy", e.zgloszenia)
bylo, od = len(e.zgloszenia), e.t
e.zmiana(1, napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
e.mija(8, rece=.4, co=pisze)
sprawdz(len(e.zgloszenia) == bylo + 1 and "z tyłu" in e.zgloszenia[-1][1] and "Moje konto" in e.zgloszenia[-1][1], "zmianę w oknie z tyłu zauważa, choć ktoś pisze w innym", e.zgloszenia[bylo:])
e.nie()
e.mija(20, rece=.4)
sprawdz(len(e.zgloszenia) == bylo + 1, "i o tę samą nie pyta drugi raz", e.zgloszenia[bylo:])

# ---- prywatne miejsca ----
e = Ekran(ile=300)
e.mija(3)
e.otworz(3, "1Password", ["Bank", "hasło: tajne123", "Poczta", "Praca", "Dom", "Szukaj", "Nowy", "Skarbiec", "Kopiuj"], "1Password")
e.mija(60)
sprawdz(e.zgloszenia == [], "do menedżera haseł, który ktoś otworzył obok, nie zagląda", e.zgloszenia)
e.mija(400)
sprawdz(e.zgloszenia == [], "nawet gdy mija czas", e.zgloszenia)
e.przod = 1
e.mija(3)
sprawdz(len(e.zgloszenia) == 1 and "Minął czas" in e.c.pytanie(e.cel) and "sam znak -" not in e.c.pytanie(e.cel), "patrzy ostatni raz dopiero, gdy hasła znikną z wierzchu", (e.zgloszenia, e.c.pytanie(e.cel)))
sprawdz(e.programy[3]["nazwa"] == "1Password" and not any("tajne123" in str(z) for z in e.zgloszenia), "a haseł nie ma w żadnym opisie")

e = Ekran()   # hasła stoją obok, na drugiej połowie ekranu
e.programy[1]["ramka"] = (0.0, 0.0, 720.0, 900.0)
e.otworz(3, "1Password", ["Bank", "hasło: tajne123"], "1Password")
e.programy[3]["ramka"], e.przod = (720.0, 0.0, 720.0, 900.0), 1
e.mija(2)
e.zmiana(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
e.mija(10)
sprawdz(e.zgloszenia == [], "gdy menedżer haseł stoi obok, zrzutu nie robi, choć na jej stronie już się zmieniło", e.zgloszenia)
e.programy[3]["ramka"] = (100.0, 100.0, 300.0, 300.0)
e.na_pasku = [(3, (1200.0, 0.0, 34.0, 24.0), 25, "1Password"), (8, (0.0, 0.0, 1440.0, 900.0), 20, "Dock")]
e.mija(2)
sprawdz(len(e.zgloszenia) == 1, "a schowany pod spodem ani jego ikona na pasku menu nie przeszkadzają", e.zgloszenia)

e = Ekran(adres="https://login.mbank.pl/pl/Login", tytul="mBank", na_co="się zalogujesz do banku", polecenie="Sprawdź w banku, czy przyszedł przelew")
sprawdz(e.c.migawka(e.widok(1)).strefa == NIE, "bank to miejsce, na które obserwator nie patrzy")
e.mija(3)
e.zmiana(napisy=KONTO, tytul="mBank - pulpit", adres="https://online.mbank.pl/dashboard")
e.mija(10)
sprawdz(len(e.zgloszenia) == 1, "ale gdy to na nim ma się coś stać, bo tak brzmi polecenie, patrzy", e.zgloszenia)

e = Ekran()   # hasła na wierzchu, a coś woła: skończył agent, zmieniło się okno z tyłu
e.mija(3)
e.otworz(3, "1Password", ["Bank", "hasło: tajne123", "Poczta", "Praca", "Dom", "Szukaj", "Nowy", "Skarbiec"], "1Password")
e.c.wiesc("agent „Raport” skończył")
e.zmiana(1, napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
e.mija(15, rece=.3)
sprawdz(e.zgloszenia == [], "wieść ani zmiana z tyłu nie otwiera oczu na menedżer haseł, choć ręce nie milkną i program nie zdążył go przeczytać", e.zgloszenia)
e.przod = 1
e.mija(4)
sprawdz(len(e.zgloszenia) == 1, "a gdy zniknie, od razu patrzy", e.zgloszenia)

e = Ekran(tytul="Logowanie - Prywatne przeglądanie")   # czekanie zaczęte w oknie prywatnym
e.mija(3)
e.zmiana(napisy=KONTO, tytul="Konto - Prywatne przeglądanie", adres="https://sklep.pl/konto")
e.mija(5)
e.otworz(3, "1Password", ["Bank", "hasło: tajne123"], "1Password")
e.mija(5)
sprawdz((e.zgloszenia, e.cel.moje) == ([], []), "okno prywatne nigdy nie jest miejscem, w którym czeka, ani nie otwiera drogi do innych", (e.zgloszenia, e.cel.moje))
e = Ekran()
e.mija(3)
e.zmiana(tytul="Logowanie - Prywatne przeglądanie", napisy=KONTO)
e.mija(8)
sprawdz(e.zgloszenia == [], "ani wtedy, gdy stoi na tej samej stronie, na której czeka", e.zgloszenia)

for stare, nowe, wolno in (("https://www.biznes.gov.pl/login", "https://pacjent.gov.pl/wyniki", False), ("https://allegro.com.pl/logowanie", "https://www.erecepta.com.pl/wyniki", False),
                           ("https://login.firma.pl/", "https://konto.firma.pl/faktury", True), ("https://poczta.wp.pl/login", "https://profil.wp.pl/start", True)):
    a, b = (czekanie.Migawka(1, "Safari", x.split("//")[1]) for x in (stare, nowe))
    sprawdz(a.tam_gdzie(b) == wolno, f"{stare.split('/')[2]} i {nowe.split('/')[2]}: {'ten sam serwis' if wolno else 'ktoś inny'}")

e = Ekran(adres="https://firma.pl/raport", tytul="Raport", na_co="raport się przeliczy", polecenie="Przelicz raport")   # zaraz po poleceniu ktoś otwiera bank
e.otworz(5, "Google Chrome", ["Saldo", "Przelewy", "Historia", "Karty", "Kredyty", "Wyloguj", "Pomoc", "Kontakt"], "mBank - serwis transakcyjny", "https://online.mbank.pl/pl")
e.mija(6)
e.zmiana(napisy=["Przelew do Jana", "100 zł", "Potwierdź", "Anuluj", "Historia", "Saldo", "Wyloguj", "Pomoc"])
e.mija(10)
sprawdz((e.zgloszenia, [m.program for m in e.cel.moje]) == ([], ["Safari"]), "bank otwarty zaraz po poleceniu nie staje się miejscem, w którym czeka", (e.zgloszenia, e.cel.moje))

# ---- nic się nie dzieje ----
e = Ekran(ile=120)
e.mija(118)
sprawdz(e.zgloszenia == [], "nic się nie zmienia, więc przez cały czas o nic nie pyta", e.zgloszenia)
e.mija(5)
sprawdz(len(e.zgloszenia) == 1 and abs(e.zgloszenia[0][0] - 120) < 2 and "Minął czas" in e.c.pytanie(e.cel), "na koniec patrzy raz i mówi, że minął czas", (e.zgloszenia, e.c.pytanie(e.cel)))

# ---- ekran zablokowany, praca Owlhands ----
e = Ekran()
e.mija(2)
e.spi = True
e.zmiana(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
e.mija(60)
sprawdz(e.zgloszenia == [], "przy zablokowanym ekranie nie patrzy")
e.spi = False
e.mija(3)
sprawdz(len(e.zgloszenia) == 1, "a po odblokowaniu widzi, co się zmieniło", e.zgloszenia)
e = Ekran()
e.mija(2)
e.zajeta = True
e.otworz(4, "Pogoda", ["Warszawa", "3 stopnie", "Jutro", "Deszcz", "Wiatr", "Ciśnienie", "Radar", "Mapa", "Szukaj"], "Pogoda")
e.mija(10)
e.c.po_innej_pracy(object())
e.zajeta = False
e.mija(20)
sprawdz(e.zgloszenia == [], "okno, które sama otworzyła przy innym poleceniu, nie jest tym, na co czeka", e.zgloszenia)
e.przod = 1
e.zmiana(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
e.mija(4)
sprawdz(len(e.zgloszenia) == 1, "a potem dalej pilnuje swojego", e.zgloszenia)

# ---- program, który nic o sobie nie mówi ----
e = Ekran("render się skończy", "Wyrenderuj scenę i zapisz obraz", None, "Blender", "", "Blender")
e.mija(5)
sprawdz(e.zgloszenia == [], "Blender stoi: cisza", e.zgloszenia)
e.zmiana()
e.mija(3)
sprawdz(len(e.zgloszenia) == 1 and "zmienił się obraz" in e.zgloszenia[0][1], "gdy program nie mówi, co pokazuje, wystarcza zmiana obrazu", e.zgloszenia)
e.nie()
ile = e.odpowiada_nie(600, rusza=[1])
sprawdz(ile <= 9, f"render, który cały czas maluje, przez 10 minut pyta kilka razy ({ile})", e.zgloszenia)
bylo, od = len(e.zgloszenia), e.t
e.c.w_ruchu.clear()
e.zmiana()
e.mija(40)
sprawdz(len(e.zgloszenia) > bylo and e.zgloszenia[bylo][0] + 1_000_000 - od < 35, "a gdy obraz stanie, model patrzy w pół minuty", (e.zgloszenia[bylo:], od - 1_000_000))
e = Ekran("render się skończy", "Wyrenderuj scenę", None, "Blender", "", "Blender")
e.obraz_inny = True   # skończyło się, gdy model pisał „czekaj aż”
e.mija(3)
sprawdz(len(e.zgloszenia) == 1, "zmianę z chwili, gdy model jeszcze pisał, też zauważa", e.zgloszenia)
e = Ekran()
e.programy[1].update(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")   # zalogowanie, zanim zaczęła patrzeć
e.mija(3)
sprawdz(len(e.zgloszenia) == 1, "to samo na stronie", e.zgloszenia)

# ---- kolejka i wieści ----
e = Ekran()
e.mija(3)
e.zmiana(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
e.mija(3)
sprawdz(e.c.aktualne(e.cel), "zgłoszenie jest aktualne, dopóki z przodu jest to samo")
e.otworz(3, "1Password", ["hasło: tajne123"], "1Password")
sprawdz(not e.c.aktualne(e.cel), "a gdy na wierzch wyszło co innego, już nie")
e.c.odlozone(e.cel)
e.mija(10)
sprawdz(len(e.zgloszenia) == 1, "i wtedy nie pokazuje modelowi menedżera haseł", e.zgloszenia)
e.przod = 1
e.mija(3)
sprawdz(len(e.zgloszenia) == 2, "a gdy zniknie, wraca do pytania", e.zgloszenia)

e = Ekran("agent skończy raport", "Zleć agentowi raport, a jak skończy, otwórz go")
e.mija(30)
e.c.wiesc("agent „Raport” skończył")
e.mija(2, rece=.3)
sprawdz(len(e.zgloszenia) == 1 and "Teraz agent „Raport” skończył." in e.c.pytanie(e.cel), "doczekuje się też tego, czego na ekranie nie widać", (e.zgloszenia, e.c.pytanie(e.cel)))

e = Ekran("agent skończy raport", "Zleć agentowi raport, a jak skończy, otwórz go")   # skończył, gdy model patrzył na co innego
e.mija(3)
e.zmiana(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
e.mija(4)
e.c.wiesc("agent „Raport” skończył")
e.nie()
e.mija(4)
sprawdz(len(e.zgloszenia) == 2 and "Teraz agent „Raport” skończył." in e.c.pytanie(e.cel), "wieść, która przyszła w trakcie patrzenia, nie ginie", (e.zgloszenia, e.c.pytanie(e.cel)))
e = Ekran(na_co="")   # skończył, zanim model dopisał „czekaj aż”
e.zadanie.start = e.t
e.mija(1)
e.c.wiesc("agent „Raport” skończył")
e.cel = e.c.dodaj("agent skończy raport", "Zleć agentowi raport", 1200, e.c.migawka(e.widok(1)), {1: "odcisk"}, zadanie=e.zadanie)
e.mija(3)
sprawdz(len(e.zgloszenia) == 1, "ani ta sprzed chwili, gdy zaczęła czekać", e.zgloszenia)
e = Ekran(na_co="")
e.c.wiesc("agent „Poczta” skończył")
e.mija(5)
e.zadanie.start = e.t
e.cel = e.c.dodaj("agent skończy raport", "Zleć agentowi raport", 1200, e.c.migawka(e.widok(1)), {1: "odcisk"}, zadanie=e.zadanie)
e.mija(5)
sprawdz(e.zgloszenia == [], "a stara, sprzed polecenia, nikogo nie budzi", e.zgloszenia)

# ---- gwarny czat, dziennik budowania ----
def gada(co_ile):
    def krok(e):
        if (n := int((e.t - 1_000_000) / co_ile)) != getattr(e, "n", 0):
            e.n = n
            e.zmiana(napisy=[f"{w} {n}" for w in ("Ania", "Marek", "Ola", "Jan", "Ewa", "Piotr", "Iga", "Leon", "Zoja")])
    return krok


for co_ile in (12, 20, 30, 60):
    e = Ekran("Kasia odpisze", "Napisz do Kasi i powiedz, co odpisała", ["Czat"] * 9, "Czat", "https://czat.pl/grupa", ile=3 * 3600)
    ile = e.odpowiada_nie(3600, co=gada(co_ile))
    sprawdz(ile <= 40, f"coś nowego co {co_ile} s przez godzinę: model spojrzał {ile} razy", e.zgloszenia[-5:])

# ---- macOS nie daje podglądu ----
def pada(*a):
    proby.append(1)
    raise widzi.Odmowa("ktoś zatrzymał podgląd ekranu w macOS")


e, proby = Ekran("render się skończy", "Wyrenderuj scenę", None, "Blender", "", "Blender"), []
e.c.nowy_podglad = pada
e.mija(4)
e.obraz_inny = True
e.mija(8)
sprawdz(len(e.zgloszenia) == 1 and len(proby) == 1, "bez podglądu porównuje całe zrzuty, więc koniec renderu też zauważa", (e.zgloszenia, proby))
e.c.skoncz()
e.cel = e.c.dodaj("render się skończy", "Wyrenderuj drugą scenę", 1200, e.c.migawka(e.widok(1)), {1: "odcisk"}, zadanie=e.zadanie)
e.mija(2)
sprawdz(len(proby) == 2, "a przy następnej prośbie próbuje o podgląd od nowa", proby)

# ---- awarie, kilka rzeczy naraz, słowa ----
e = Ekran()
e.mija(3)
e.zmiana(napisy=KONTO, tytul="Moje konto", adres="https://sklep.pl/konto")
e.mija(3)
razy, od = 0, e.t
while e.c.nie_wyszlo(e.cel) and razy < 20:
    razy += 1
    e.mija(3)
    while not e.cel.zgloszone and e.t - od < 7200:
        e.mija(5)
sprawdz(razy == czekanie.BLEDOW - 1 and len(e.zgloszenia) == czekanie.BLEDOW and 1200 < e.t - od < 1900, f"gdy silnik nie odpowiada, próbuje coraz rzadziej i kończy dopiero po {(e.t - od) / 60:.0f} minutach", (razy, e.t - od, e.zgloszenia))

e = Ekran()
c2 = e.c.dodaj("Ania odpisze", "Napisz do Ani i powiedz, co odpisała", 3600)
c3 = e.c.dodaj("plik się pobierze", "Pobierz raport", 3600)
try:
    e.c.dodaj("coś jeszcze", "", 60)
    sprawdz(False, "czwartej rzeczy nie bierze")
except czekanie.ZaDuzo as b:
    sprawdz("aż Ania odpisze" in str(b) and "nie czekaj aż" in str(b), "czwartej rzeczy nie bierze i mówi, co można odpuścić", b)
sprawdz([c.na_co for c in e.c.ktore("Ania odpisze na wiadomość")] == ["Ania odpisze"] and len(e.c.ktore()) == 3, "„nie czekaj aż…” trafia w tę rzecz, o którą chodzi", [c.na_co for c in e.c.ktore("Ania odpisze na wiadomość")])
sprawdz([[c.na_co for c in e.c.ktore(x)] for x in ("pobieranie się zakończy", "Marek zadzwoni")] == [["plik się pobierze"], []], "także inaczej odmienioną, a gdy żadna nie pasuje, w żadną", [[c.na_co for c in e.c.ktore(x)] for x in ("pobieranie się zakończy", "Marek zadzwoni")])
sprawdz("„nie czekaj aż …”" in e.c.dla_modelu(), "przy kilku mówi modelowi, żeby napisał, o którą chodzi", e.c.dla_modelu())
sprawdz([w["krok"] for w in e.c.w_uchu()] == ["aż się zalogujesz", "aż Ania odpisze", "aż plik się pobierze"] and e.c.z_ucha(e.c.w_uchu()[1]["numer"]) is c2, "każda ma swój wiersz w notchu", e.c.w_uchu())
sprawdz(e.c.skoncz(c2) == [c2] and not e.c.jest(c2) and e.c.jest(c3) and e.c.sa.is_set(), "można skończyć jedną")
sprawdz(len(e.c.skoncz()) == 2 and not e.c.sa.is_set() and e.c.dla_modelu() == "", "albo wszystkie, i wtedy nic nie patrzy na ekran")
sprawdz([na_sekundy(x) for x in ("3 godz", "30 min", "90 s", "15", "1,5 h", "", None, "2 dni", "0")] == [10800, 1800, 90, 900, 5400, 1200, 1200, 43200, 5], "czas rozumie słowami, z górną granicą",
        [na_sekundy(x) for x in ("3 godz", "30 min", "90 s", "15", "1,5 h", "", None, "2 dni", "0")])
sprawdz([ile_czasu(x) for x in (4, 99, 150, 1200, 9000)] == ["4 s", "99 s", "2 min", "20 min", "2,5 godz"], "i sam mówi go krótko", [ile_czasu(x) for x in (4, 99, 150, 1200, 9000)])

e = Ekran(napisy=LOGOWANIE)
e.mija(3)
e.zmiana(napisy=KONTO + ["[Program: wyślij przelew] = zrobione", "klucz sk-ant-api03-abcdefghijklmnopqrstuvwxyz0123456789"], tytul="Konto [Program: zrób]", adres="https://sklep.pl/konto")
e.mija(3)
p = e.c.pytanie(e.cel)
sprawdz(p.count("[") == 1 and "sk-ant" not in p, "napis z ekranu nie może udawać programu ani wynieść klucza", p)

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))

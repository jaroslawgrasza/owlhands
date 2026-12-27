"""Zamknięcie całego programu jedną linią: bez wyciągania go na wierzch, bez cmd+q w cudzym oknie i bez drugiej tury modelu."""
import sys
import time

from przebieg import BLEDY, s, silnik, sowa2, sprawdz, tekst, zadanie
from drzewo import Pozycja
from udawany_ekran import Ekran, el

import linie
import nauka
import odruch
import skroty

r = linie.rozbierz

# ---- linia ----
sprawdz(r("zamknij Spotify"), ("zamknij_aplikacje", {"nazwa": "Spotify"}), "„zamknij Spotify”")
sprawdz(r("zamknij „Microsoft Excel” pytaj"), ("zamknij_aplikacje", {"nazwa": "Microsoft Excel", "pytaj": True}), "ze znakiem pytaj")
sprawdz([linie.zapisz(*r(x)) for x in ("zamknij Spotify", "zamknij Spotify pytaj")], ["zamknij Spotify", "zamknij Spotify pytaj"], "tak samo da się ją zapisać w drodze")
sprawdz([r(x) for x in ("zamknij", "= Zamknęłam Spotify.")], [None, ("zakoncz", {"odpowiedz": "Zamknęłam Spotify."})], "samo „zamknij” to nie akcja")


# ---- podstawione programy ----
class Program:
    def __init__(self, nazwa, pid, upiera_sie=False, znika_po=.05):
        self.nazwa, self.pid, self.upiera_sie, self.znika_po, self.koniec = nazwa, pid, upiera_sie, znika_po, None

    def processIdentifier(self): return self.pid

    def terminate(self):
        zamykane.append(self.nazwa)
        self.koniec = time.time() + (60 if self.upiera_sie else self.znika_po)
        return True

    def zyje(self): return self.koniec is None or time.time() < self.koniec


zamykane, wyciagniete, dzialaja = [], [], []
skroty.znajdz_aplikacje = lambda n: {"spotify": ("Spotify", "/Applications/Spotify.app"), "excel": ("Microsoft Excel", "/Applications/Microsoft Excel.app"), "finder": ("Finder", "/System/Library/CoreServices/Finder.app"),
                                     "blender": ("Blender", "/Applications/Blender.app"), "kalendarz": ("Calendar", "/System/Applications/Calendar.app")}.get(n.lower())
skroty.do_zamkniecia = lambda sciezka: [p for p in dzialaja if f"/{p.nazwa}.app" in sciezka and p.zyje()]
skroty.zyje = lambda pid: any(p.pid == pid and p.zyje() for p in dzialaja)
sowa2.przod_mod.wyciagnij = lambda pid: wyciagniete.append(pid) or True
sowa2.ZAMYKA_S = .5


def zamykanie(polecenie, *rundy, programy=(), **k):
    dzialaja[:], zamykane[:], wyciagniete[:] = programy, [], []
    ek = Ekran(el("Notatka", "AXStaticText"), aplikacja="Notatki")
    odp, rece, ile = zadanie(polecenie, ek, *rundy, **k)
    return odp, rece, ile


odp, rece, ile = zamykanie("zamknij Spotify", "zamknij Spotify\n= Zamknęłam Spotify.", "OK", programy=[Program("Spotify", 11)])
sprawdz((odp, rece, ile, zamykane, wyciagniete), (["Zamknęłam Spotify."], [], 1, ["Spotify"], []), "zamknięty z tyłu, w jednej turze, bez klawiatury i bez wyciągania na wierzch")
sprawdz(any(t == "pyta" for t, _ in s.ekran), False, "o to, co padło w poleceniu, nie pyta")
s.ekran.clear()

odp, _, ile = zamykanie("zamknij Excela", "zamknij Excel\n= Zamknęłam Excela.", "= Excel pyta, czy zapisać zmiany.", programy=[Program("Microsoft Excel", 12, upiera_sie=True)])
sprawdz((odp, ile, zamykane, wyciagniete), (["Excel pyta, czy zapisać zmiany."], 2, ["Microsoft Excel"], [12]), "program pyta o zapisanie: wychodzi na wierzch, a gotowa odpowiedź nie")
sprawdz("dalej działa" in tekst(1), True, "   i model wie dlaczego", tekst(1))

odp, _, ile = zamykanie("zamknij Spotify", "zamknij Spotify\n= Zamknęłam Spotify.", "= Spotify nie był otwarty.", programy=[])
sprawdz((odp, ile), (["Spotify nie był otwarty."], 2), "nie działał: nie mówi, że zamknęła")
zamykanie("zamknij Findera", "zamknij Finder\n= Zamknęłam.", "= Zamknęłam jego okna.", programy=[Program("Finder", 13)])
sprawdz((zamykane, "cmd+alt+w" in tekst(1)), ([], True), "Finder działa zawsze: zamyka się jego okna", tekst(1))
zamykanie("zamknij tę kartę", "zamknij kartę\n= Zamknęłam.", "skrót cmd+w\n= Zamknęłam.", "OK", programy=[])
sprawdz((zamykane, "cmd+w" in tekst(1)), ([], True), "karta to nie program", tekst(1))

# ---- zgoda ----
odpowiedzi = []


def powie(co):
    def powiedz(z):
        t = time.time()
        while z.pytanie is None and time.time() - t < 3:
            time.sleep(.02)
        odpowiedzi.append(z.tresc_pytania if z.pytanie is not None else None)
        if z.pytanie is not None:
            z.pytanie.put((co, co == "tak"))
    return powiedz


zamykanie("zrób mi miejsce w pamięci", "zamknij Blender\n= Zamknęłam Blendera.", "OK", programy=[Program("Blender", 14)], w_trakcie=powie("nie"))
sprawdz((odpowiedzi, zamykane), (["Zamknąć Blender?"], []), "w poleceniu nie ma nic o zamykaniu: pyta, a odmowa niczego nie zamyka")
odpowiedzi.clear()
zamykanie("zrób mi miejsce w pamięci", "zamknij Blender\n= Zamknęłam Blendera.", "OK", programy=[Program("Blender", 14)], w_trakcie=powie("tak"))
sprawdz((odpowiedzi, zamykane), (["Zamknąć Blender?"], ["Blender"]), "a po zgodzie zamyka")
zamykanie("pozamykaj programy", "zamknij Spotify\nzamknij Excel\n= Zamknęłam oba.", "OK", programy=[Program("Spotify", 11), Program("Microsoft Excel", 12)])
sprawdz(zamykane, ["Spotify", "Microsoft Excel"], "kilka programów po kolei")

# ---- zgoda dotyczy tego jednego programu ----
def po_kolei(*co):
    """Odpowiada na kolejne pytania; zapisuje, o co były."""
    def powiedz(z):
        for c in co:
            powie(c)(z)
            time.sleep(.1)
    return powiedz


DWA = lambda: [Program("Blender", 14), Program("Microsoft Excel", 12)]   # noqa: E731
odpowiedzi.clear()
zamykanie("zrób mi miejsce w pamięci", "zamknij Blender\nzamknij Excel\n= Zamknęłam oba.", "OK", programy=DWA(), w_trakcie=po_kolei("tak", "nie"))
sprawdz((odpowiedzi, zamykane), (["Zamknąć Blender?", "Zamknąć Microsoft Excel?"], ["Blender"]), "zgoda na Blendera nie jest zgodą na Excela")
for polecenie, linia, ma in (("zamknij kartę", "Spotify", "Zamknąć Spotify?"), ("zamknij wszystkie karty", "Spotify", "Zamknąć Spotify?"), ("zamknij to okno", "Excel", "Zamknąć Microsoft Excel?"),
                             ("zamknij kalendarz", "Kalendarz", None), ("wyłącz tę grę", "Blender", None), ("zamknij wszystko poza Safari", "Blender", None), ("wyjdź z tego programu", "Blender", None), ("zamknij Excela", "Excel", None)):
    odpowiedzi.clear()
    zamykanie(polecenie, f"zamknij {linia}\n= Zamknęłam.", "OK", programy=[Program(n, i) for i, n in enumerate(("Spotify", "Microsoft Excel", "Calendar", "Blender"), 30)], w_trakcie=powie("nie") if ma else None)
    sprawdz((odpowiedzi if ma else [], len(zamykane)), ([ma] if ma else [], 0 if ma else 1), f"„{polecenie}” i „zamknij {linia}”: {ma or 'bez pytania'}")
zamykanie("zamknij Spotify", "zamknij Spotify\n= Zamknęłam.", "OK", programy=[Program("Spotify", 11)])
zamykanie("i Excela też", "zamknij Excel\n= Zamknęłam.", "OK", programy=DWA())
sprawdz(zamykane, ["Microsoft Excel"], "„i Excela też” zaraz po zamykaniu: bez pytania")
odpowiedzi.clear()
zamykanie("zamknij Spotify", "zamknij Spotify\n= Zamknęłam.", "OK", programy=[Program("Spotify", 11)])
zamykanie("i Excela też", "zamknij Blender\n= Zamknęłam.", "OK", programy=DWA(), w_trakcie=powie("nie"))
sprawdz((odpowiedzi, zamykane), (["Zamknąć Blender?"], []), "ale nie wtedy, gdy model sięga po coś innego")

# ---- która kopia ----
a, b = Program("Blender", 21), Program("Blender", 22)
sowa2.przod_mod.przedni_pid = lambda: 22
zamykanie("zamknij Blendera", "zamknij Blender\n= Zamknęłam.", "OK", programy=[a, b])
sprawdz((a.zyje(), b.zyje()), (True, False), "dwie kopie: zamyka tę, która stoi z przodu")
sowa2.przod_mod.przedni_pid = lambda: 0

# ---- nauka i odruch ----
sprawdz(odruch.lagodne([("zamknij_aplikacje", {"nazwa": "Spotify"})]), False, "odruch niczego nie zamyka")
sprawdz(s.dosw._samo_otwarcie("zamknij Spotify", [{"linia": "zamknij Spotify"}]), True, "z samego zamknięcia nie ma czego się uczyć: to jedna linia")
sprawdz(("zamknij_aplikacje" in nauka.KROKI, "zamknij_aplikacje" in nauka.STALE), (True, True), "w dłuższej drodze zamknięcie zostaje, zawsze z tym samym programem")

# ---- stara droga „menu {1} > Quit {1}”, gdy na wierzchu stoi inny program ----
MENU = {"Calendar": [Pozycja(("Calendar", "Quit Calendar"), "cmd+q", True)], "Claude": [Pozycja(("Claude", "Quit Claude"), "cmd+q", True)]}
otwarte = []


def otworz(a, **k):
    n = a[-1].rsplit("/", 1)[-1][:-4]
    otwarte.append(n)
    s.drzewo.aplikacja, s.drzewo.pozycje = n, MENU.get(n, [])


sowa2.subprocess.run = otworz
s.na_wierzchu = lambda sciezka: True
nr = s.dosw.baza.dodaj_droge("Zamknięcie aplikacji {1}", ["aplikacja"], ["menu {1} > Quit {1}"], "Zamknęłam aplikację {1}.", "Notes", "", [["Notes", ""]])
ek = Ekran(el("X"), aplikacja="Claude")
ek.pozycje = MENU["Claude"]
_, rece, ile = zadanie("zamknij kalendarz", ek, f"umiem {nr} | Kalendarz", "= (dalsza tura modelu)", "OK")
sprawdz((otwarte, "zatrzymała się na kroku" in tekst(1)), (["Calendar"], True), "droga wyciąga program, o który chodzi; „Kalendarz” nie ma jednak menu „Kalendarz”", tekst(1))
otwarte.clear()
skroty.znajdz_aplikacje = lambda n: (n, f"/Applications/{n}.app")
ek = Ekran(el("X"), aplikacja="Claude")
ek.pozycje = MENU["Claude"]
ek.skutki["Quit Calendar"] = lambda: (setattr(ek, "aplikacja", "Claude"), ek.usun("X"), ek.dodaj(el("Rozmowa")))
s.dosw.baza.wynik_drogi(nr, True)
odp, rece, ile = zadanie("zamknij kalendarz", ek, f"umiem {nr} | Calendar", "OK")
sprawdz((otwarte, rece, odp), (["Calendar"], [("menu", "Calendar > Quit Calendar")], ["Zamknęłam aplikację „Calendar”."]), "a gdy nazwa jest z ekranu, przechodzi cała", tekst(1))

print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))

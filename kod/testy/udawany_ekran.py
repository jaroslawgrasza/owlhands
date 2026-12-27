"""Podstawiony program na ekranie: elementy i to, co robi kliknięcie w każdy z nich. Zastępuje drzewo i ręce, nic nie dotyka Maca."""
import time

from drzewo import POLA, Element, Pozycja, Widok


def el(nazwa, rola="AXButton", x=100, y=100, w=80, h=24, **k):
    return Element(nazwa, rola, (x, y, w, h), **k)


class Ekran:
    def __init__(self, *elementy, aplikacja="Próbna"):
        self.elementy, self.poza, self.obce, self.pozycje = list(elementy), [], [], []
        self.aplikacja, self.fokus_na, self.strona, self.adres = aplikacja, None, "", ""
        self.skutki = {}          # nazwa -> funkcja wykonywana po kliknięciu
        self.kolejka = []         # (kiedy, funkcja): zmiany, które przychodzą później
        self.dziennik = []        # co zrobiły ręce
        self.pokazuje = True      # czy strona umie przewinąć do elementu
        self.odczyty = 0
        self.limit_menu = None    # ile czasu dostało ostatnie czytanie zamkniętych menu
        self.na_stronie = False
        self.gluche = set()       # sposoby pisania, których to pole nie przyjmuje: „pisz”, „wklej”, „wprost”, „prosto”
        self.umie_zaznaczyc, self.fragment = True, None   # czy program pozwala zaznaczyć kawałek tekstu; który jest zaznaczony, w jednostkach UTF-16

    def za(self, sekund, zmiana):
        self.kolejka.append((time.time() + sekund, zmiana))

    def _czas(self):
        for k in [k for k in self.kolejka if k[0] <= time.time()]:
            self.kolejka.remove(k)
            k[1]()

    def dodaj(self, *elementy): self.elementy += elementy
    def usun(self, *nazwy): self.elementy = [e for e in self.elementy if e.nazwa not in nazwy]
    def jest(self, nazwa): return next(e for e in self.elementy + self.poza if e.nazwa == nazwa or nazwa in e.inne)

    # ---- drzewo ----
    def przod(self, *a, **k):
        self._czas()
        self.odczyty += 1
        return Widok(list(self.elementy), aplikacja=self.aplikacja, pid=1, fokus=self.fokus_na, strona=self.strona, **({"adres": self.adres} if self.adres else {}))

    def poza_widokiem(self, w, **k): return list(self.poza)
    def inne_programy(self, w, **k): return list(self.obce)
    def z_obrazu(self, w, nazwa): return []
    def ramka(self, e): return e.ramka
    def ten_sam(self, e): return e in self.elementy + self.poza + self.obce
    def wiersz(self, e): return [x for x in self.elementy + self.poza if e.w_wierszu and x.w_wierszu == e.w_wierszu]
    def wartosc(self, e): return e.wartosc
    def trafiony(self, e, x, y): return self._pod(x, y) in (e, e.rodzic) or getattr(self._pod(x, y), "rodzic", None) is e
    def ma_fokus(self, e): return None if self.fokus_na is None else self.fokus_na is e
    def z_kursorem(self): return self.fokus_na if self.fokus_na is not None and self.fokus_na.rola in POLA else None

    def w_stronie(self, e): return self.na_stronie

    def zaznacz(self, e, od, ile):
        self.fragment = (2 * od, 2 * (od + ile)) if self.umie_zaznaczyc else None
        return self.umie_zaznaczyc

    def zaznaczone(self, e):
        if getattr(self, "zaznaczone_wszystko", False):
            return e.wartosc
        return e.wartosc.encode("utf-16-le")[slice(*self.fragment)].decode("utf-16-le") if self.fragment else ""

    def program(self): return self.aplikacja
    def zaslania(self, e): return str(self._pod(*e.srodek) or "")
    def na_wierzch(self, e): self.dziennik.append(("na wierzch", str(e)))
    def menu(self, pid=0, tylko=None, limit_s=3.0):
        self._czas()
        self.limit_menu = limit_s
        return [p for p in self.pozycje if tylko is None or tylko(p.sciezka[0])]

    def pod(self, x, y): return self._pod(x, y)

    def ustaw_fokus(self, e):
        self.fokus_na = e
        return True

    def pokaz(self, e):
        if not self.pokazuje:
            return False
        self.dziennik.append(("przewinięte do", str(e)))
        if e in self.poza:
            self.poza.remove(e)
            self.elementy.append(e)
        e.ramka, e.widoczny = (700, 500, 80, 24), True
        return True

    def przewin(self, e): return False

    def nacisnij(self, e):
        if isinstance(e, Pozycja):
            self.dziennik.append(("menu", " > ".join(e.sciezka)))
            self._skutek(e.sciezka[-1])
            return e.aktywny
        self.dziennik.append(("naciśnięte", str(e)))
        self._skutek(e.nazwa)
        return True

    # ---- ręce ----
    def _pod(self, x, y):
        pod = [e for e in self.elementy if e.widoczny and e.ramka[0] <= x <= e.ramka[0] + e.ramka[2] and e.ramka[1] <= y <= e.ramka[1] + e.ramka[3]]
        return min(pod, key=lambda e: (-e.warstwa, e.ramka[2] * e.ramka[3]), default=None)

    def _skutek(self, nazwa):
        if nazwa in self.skutki:
            self.skutki[nazwa]()

    def klik(self, x, y, prawy=False, ile=1, flagi=0, **k):
        self._czas()
        e = self._pod(x, y)
        self.dziennik.append(("prawy" if prawy else {1: "klik", 2: "dwuklik", 3: "zaznacz"}[ile], str(e) if e else "nic"))
        if e is not None:
            if e.rola in ("AXTextField", "AXTextArea", "AXSearchField", "AXComboBox"):
                self.fokus_na = e
            self._skutek(e.nazwa or next(iter(e.inne), ""))

    def klawisze(self, nazwy):
        self._czas()
        self.dziennik.append(("skrót", "+".join(nazwy)))
        if nazwy == ["delete"] and self.fragment:
            self._w_miejsce("")
        self.zaznaczone_wszystko, self.fragment = [n.lower().replace("command", "cmd") for n in nazwy] == ["cmd+a"], None
        self._skutek("+".join(nazwy))

    def _w_miejsce(self, tekst):
        b, (od, do) = self.fokus_na.wartosc.encode("utf-16-le"), self.fragment
        self.fokus_na.wartosc = b[:od].decode("utf-16-le") + tekst + b[do:].decode("utf-16-le")

    def wklej(self, tekst, odczekaj_s=0.3, doszlo=None):
        self.odczekaj_s = odczekaj_s
        self.pisz(tekst, "wklej")

    def prosto(self, pid, tekst): self.pisz(tekst, "prosto")

    def wprost(self, tresc, pole):
        self.dziennik.append(("wprost", tresc))
        if "wprost" in self.gluche or self.fokus_na is None:
            return False
        self.fokus_na.wartosc, self.zaznaczone_wszystko = tresc, False
        return True

    def pisz(self, tekst, jak="pisz", po_znaku=False, **k):
        self._czas()
        self.po_znaku = po_znaku
        self.dziennik.append((jak, tekst))
        if jak in self.gluche:
            return
        if self.fokus_na is not None and self.fragment:
            self._w_miejsce(tekst)
        elif self.fokus_na is not None:
            self.fokus_na.wartosc = tekst if getattr(self, "zaznaczone_wszystko", False) else (self.fokus_na.wartosc or "") + tekst
        self.zaznaczone_wszystko, self.fragment = False, None

    def fokus(self):
        e = self.fokus_na
        if getattr(self, "zaznaczone_wszystko", False):
            kursor = (0, len(e.wartosc or "")) if e else None
        else:
            kursor = getattr(self, "kursor", None) or (e and isinstance(e.wartosc, str) and (len(e.wartosc.encode("utf-16-le")) // 2, 0)) or None
        return {"aplikacja": self.aplikacja, "pid": 1, "podrola": e.podrola if e else "", "ramka": e.ramka if e else None, "www": self.na_stronie, "rola": e.rola if e else "", "nazwa": str(e) if e else "", "wartosc": e.wartosc if e else None, "kursor": None if kursor == (None, None) else kursor}

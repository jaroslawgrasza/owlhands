"""Sowa bez ekranu, mikrofonu, rąk i modelu: do testów całego przebiegu. Nic nie dotyka Maca."""
import os
import queue
import sys
import tempfile
import threading
import time
import types
from argparse import Namespace
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
assert "pamiec" not in sys.modules, "atrapa musi być pierwszym importem: inaczej test pisze do prawdziwej pamięci użytkownika"   # 24.12.2026 tak trafiły do niej 52 zmyślone polecenia
os.environ["SOWA_PAMIEC_PLIK"] = str(Path(tempfile.mkdtemp(prefix="sowa-pamiec-")) / "pamiec.db")   # prawdziwej pamięci testy nie dotykają
import astra  # noqa: E402
import monitory  # noqa: E402
import mozg  # noqa: E402
import przod  # noqa: E402
import rece  # noqa: E402
import skroty  # noqa: E402
import sowa2  # noqa: E402
import uprawnienia  # noqa: E402
from udawany_ekran import Ekran  # noqa: E402

uprawnienia.dostepnosc = uprawnienia.ekran = lambda: True   # maszyna GitHuba nie ma tych zgód, a testy i tak niczego naprawdę nie klikają
uprawnienia.stan = lambda: uprawnienia.Stan(True, True)
astra.CODEX = [Path("/nie/ma/codex")]     # próby nie stawiają prawdziwej Astry

EKRANY = [(1, (0, 0, 1728, 1117))]                 # test może dołożyć drugi: atrapa.EKRANY.append((2, (1728, 0, 1920, 1080)))
Z_PRZODU = [1]                                     # na którym ekranie stoi okno z przodu
monitory.uklad = lambda: list(EKRANY)
monitory.nazwy = lambda ekrany: {2: "Telewizor"}
monitory.z_przodu = lambda: next((m for m in monitory.wszystkie() if m.id == Z_PRZODU[0]), monitory.wszystkie()[0])

przod.przedni_pid = lambda: 0   # testy nie pytają, co jest teraz na wierzchu prawdziwego Maca, i nikomu nie oddają klawiatury

RUCHY = []
for _n in ["klik", "przesun", "przeciagnij", "pisz", "klawisze", "przewin", "przewin_kierunek", "wcisnij_lewy", "wklej", "prosto"]:
    setattr(rece, _n, lambda *a, _n=_n, **k: RUCHY.append(_n))  # przy na_sucho nie powinno się tu nic pojawić
WYKONAJ = skroty.wykonaj
skroty.wykonaj = lambda plan: WYKONAJ(plan) if plan["akcja"] == "media" else RUCHY.append("skrót") or True   # dźwięk jest tu niemy (media.Niemy)
sowa2.subprocess = types.SimpleNamespace(run=lambda *a, **k: RUCHY.append("open"))
sowa2.DZIENNIK = Path(tempfile.mkdtemp(prefix="sowa-test-"))


class Oko:
    ekran_pt, rozmiar = (1728, 1117), (1463, 946)

    def __init__(self, *a, **k):
        self.jasnosc = self.jasnosc_drugiego = 0

    def odswiez(self):
        for m in (ekrany := monitory.wszystkie()):
            m.rozmiar, m.skala = self.rozmiar if m.numer == 1 else (1374, 773), 2.0
        return ekrany

    def klatka(self, ekran=None):
        jasnosc = self.jasnosc if ekran is None or ekran.numer == 1 else self.jasnosc_drugiego
        return Image.new("RGB", (320, 200), (jasnosc % 256,) * 3)

    def wycinek(self, x0, y0, x1, y1, najwiecej):
        """Biała strona z jednym czarnym „słowem” w punktach 300-400 na 500-512."""
        o = Image.new("RGB", (round(2 * (x1 - x0)), round(2 * (y1 - y0))), "white")
        o.paste((0, 0, 0), tuple(round(2 * v) for v in (300 - x0, 500 - y0, 400 - x0, 512 - y0)))
        return o


sowa2.oko_mod = types.SimpleNamespace(Oko=Oko, BrakObrazu=sowa2.oko_mod.BrakObrazu)


class Mozg:
    """Zamiast modelu: scenariusz to lista tur, tura to lista wiadomości, wiadomość to lista ("pauza"|"tekst"|"narz", ...)."""

    def __init__(self, *a, **k):
        self.tokeny, self.limit, self.bledy, self.swieza = 0, None, [], True
        self.podstawa, self.pamieta_s = 0, 300
        self.effort = self.wysilek = "medium"
        self.podniesiony = ""
        self.zamek, self.scenariusz, self.wyslane, self.wyniki, self.przerwan = threading.Lock(), [], [], [], 0
        self.numer_wiadomosci, self.dalej = 0, False

    def podnies(self, powod, do="high"): self.wysilek, self.podniesiony = do, powod
    def przygotuj(self): pass
    def nowa_rozmowa(self): self.swieza = True
    def zamknij(self): pass
    def przerwij(self): self.przerwan += 1
    def pisze(self): return 0.0      # jego wiadomości są całe od razu, więc nie ma czego urywać (t_wtracenie.py bierze prawdziwy mózg)
    def zostalo(self): return 0.0
    def wtrac(self): pass

    def tura(self, tresc, stop, wykonaj, na_wiadomosc=None, na_tekst=None, na_plan=None, na_poczatek=None, dopowiedziane=None, za_dluga=None):
        with self.zamek:
            w = mozg.Tura()
            if stop.is_set():
                w.przerwana = True
                return w
            if callable(tresc):
                tresc = tresc(self.swieza)
            self.swieza = False
            self.wyslane.append(tresc)
            for wiad in (self.scenariusz.pop(0) if self.scenariusz else [[("tekst", "koniec scenariusza")]]):
                b, narz = mozg.Wiadomosc(), [e for e in wiad if e[0] == "narz"]
                w.wiadomosci += 1
                self.numer_wiadomosci += 1
                b.narzedzia = [e[1] for e in narz]
                for e in wiad:
                    if e[0] == "pauza":
                        stop.wait(e[1])
                    elif e[0] == "blad":
                        w.blad = e[1]
                    elif e[0] == "poczatek":
                        na_poczatek(e[1])
                    elif e[0] in ("plan", "krok"):
                        na_plan(e[0], {"kroki": e[1]} if e[0] == "plan" else {"numer": e[1]})
                    elif e[0] == "tekst":
                        b.tekst += e[1]
                        if na_tekst:
                            na_tekst(b.tekst)
                    else:
                        i = narz.index(e)
                        try:
                            bloki, blad = wykonaj(e[1], e[2], types.SimpleNamespace(numer=i, ostatnie=lambda i=i: i == len(narz) - 1))
                        except mozg.Przerwano:
                            w.przerwana = True
                            return w
                        self.wyniki.append((e[1], blad, " ".join(x.get("text", "<obraz>") for x in bloki)))
                    if stop.is_set():
                        w.przerwana = True
                        return w
                if na_wiadomosc:
                    na_wiadomosc(b)
                if not narz:
                    w.tekst = b.tekst.strip()
            return w


sowa2.mozg_mod.Mozg = Mozg


class Bramka:
    odp, wyslac = {}, False

    def odpowiedz_na_pytanie(self, pytanie, polecenie, tekst): return self.odp.get(tekst, ("nic", ""))
    def kaze_wyslac(self, slowa): return self.wyslac
    def do_sowy(self, polecenie, slowa): return True
    def przygotuj(self): pass


PRAWDZIWI = sowa2.agenci_mod.Agenci


class Agenci:
    """Zamiast osobnego procesu: pamięta zlecenia i pozwala testowi odezwać się w imieniu agenta."""

    def __init__(self, na_zdarzenie, **k):
        self.na_zdarzenie, self.agenci, self.odpowiedzi, self.zatrzymane = na_zdarzenie, {}, [], []
        self.zamek, self.przerwani = threading.RLock(), []

    def pracujacy(self): return [a for a in self.agenci.values() if a.stan in sowa2.agenci_mod.PRACUJE]
    def opis(self): return "\n".join(a.opis() for a in self.agenci.values())
    def zatrzymaj(self, a): self.zatrzymane.append(a.numer)
    def dopisz(self, a, t, z_sieci=False): a.dopisane, a.z_sieci = t, a.z_sieci or z_sieci
    def zamknij(self): pass
    def widac(self, a): self.pokazane_pytania = getattr(self, "pokazane_pytania", 0) + 1

    def zlec(self, zadanie, nazwa, rodzaj, foldery=None, po=None, ciag_dalszy=None, z_sieci=False):
        a = self.agenci[len(self.agenci) + 1] = sowa2.agenci_mod.Agent(len(self.agenci) + 1, nazwa, zadanie, rodzaj)
        a.z_sieci = z_sieci or ciag_dalszy is not None
        return a

    def _rusz_czekajacych(self): return []
    def _zapisz(self): pass
    def sprawdz_czekajacych(self): pass
    def dla_modelu(self): return PRAWDZIWI.dla_modelu(self)

    def odpowiedz(self, a, zgoda, raz=False):
        a.pytanie, a.stan = None, "pracuje"
        self.odpowiedzi.append((a.numer, zgoda))

    def zdarzenie(self, a, **zd):
        PRAWDZIWI._przyjmij(self, a, zd)


sowa2.agenci_mod.Agenci = Agenci
sowa2.dostepnosc.nazwa_pod = lambda x, y: ""
sowa2.dostepnosc.fokus = lambda: None   # ani gdzie stoi kursor: na zablokowanym Macu było to pole hasła i próba wysłania kończyła się przed pytaniem o zgodę
sowa2.dostepnosc.wprost = lambda tresc, pole: RUCHY.append("wprost") or False   # ani nie wpisują niczego do prawdziwego pola
sowa2.obecnosc.od_ruchu = lambda: 0.2   # test bez prawdziwych zdarzeń klawiatury i myszy
rece.pozycja_myszy = lambda: (0, 0)


def zbuduj():
    s = sowa2.Sowa2(Namespace(model="claude-opus-5-6", effort="medium", szybko=False, na_sucho=True, tylko_slowo=False, bez_wyspy=True,
                              tekst=None, kroki=0, mozg="abonament", bez_skoku=False))
    s.zgody, s.ekran = Bramka(), []
    s.zablokowany = lambda: False   # testy chodzą także wtedy, gdy ekran Maca jest zablokowany
    s.aktualny_program = lambda: None   # ani wtedy, gdy na wierzchu stoi prawdziwe Safari: „nowa karta” byłaby skrótem, a nie znaną drogą
    s.wyspa = lambda t, **d: s.ekran.append((t, d))   # to, co naprawdę dochodzi na wyspę
    s.lista_ax, s.czytaj_ax = lambda: "Safari | przycisk „Nowa karta” -> 10,10", lambda *a, **k: None
    s.ax, s.ax_pid = (time.time() + 9999, []), None
    s.drzewo = Ekran()   # puste: testy nie czytają prawdziwego ekranu
    s.ucho = queue.Queue()
    threading.Thread(target=s.sluchacz, args=(s.ucho,), daemon=True).start()
    threading.Thread(target=s.petla, daemon=True).start()
    return s


def czekaj(warunek, ile=4.0):
    koniec = time.time() + ile
    while time.time() < koniec:
        if warunek():
            return True
        time.sleep(0.005)
    return False

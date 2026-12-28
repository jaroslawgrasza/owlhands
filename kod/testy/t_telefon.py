"""Sowa w telefonie: co do niego dochodzi, co z niego wraca, głos i pisanie. Gniazdo w katalogu tymczasowym, Soniox udawany, Maca nic nie dotyka."""
import base64
import json
import queue
import shutil
import signal
import socket
import sys
import tempfile
import time
from pathlib import Path

import atrapa  # pierwszy: prawdziwej pamięci test nie otwiera
import numpy as np

import sowa2
import telefon
import ucho

BLEDY = []
KAT = Path(tempfile.mkdtemp(prefix="tel-", dir="/tmp"))   # ścieżka gniazda ma w macOS limit 104 znaków


def sprawdz(jest, ma, opis):
    dobrze = jest == ma
    print(("PASS " if dobrze else "FAIL ") + opis + ("" if dobrze else f"   jest {str(jest)[:300]!r}, ma być {str(ma)[:300]!r}"), flush=True)
    if not dobrze:
        BLEDY.append(opis)


# ---------- kto może wejść ----------
a, b = socket.socketpair(socket.AF_UNIX)
sprawdz(telefon.z_lacznika(a), False, "obcy program (ten test) nie udaje łącznika")
sprawdz(telefon._podpisany(a.getsockopt(0, telefon.PEERTOKEN, 32), '!identifier "pl.sowa.lacznik"'), True, "sprawdzanie podpisu działa na uruchomionym programie")   # codesign +pid odmawiał każdemu
a.close(), b.close()


class Wypowiedz:
    """Soniox na niby: po każdych 10 blokach głosu słyszy następne słowo, a poproszony oddaje wszystko, co padło."""
    slowa: list = []

    def __init__(self):
        self.ile, self.oddane, self.segmenty, self.porzucona, self._blad = 0, 0, queue.Queue(), False, None

    @property
    def hipoteza(self): return " ".join(self.slowa[self.oddane:self.ile // 10])
    def dodaj(self, blok): self.ile += bool(np.abs(blok).max() > 0.01)
    def dokoncz(self, wczesnie=False):
        tekst, self.oddane = self.hipoteza, min(len(self.slowa), self.ile // 10)
        self.segmenty.put(("<fin>", tekst, 0, "1"))
    def porzuc(self): self.porzucona = True
    def blad(self): return self._blad


class Rozpoznawanie:
    def __init__(self): self.dane = []
    def zacznij(self, gwar=False):
        self.dane.append(Wypowiedz())
        return self.dane[-1]


class Lacznik:
    def __init__(self, gniazdo):
        self.s = socket.socket(socket.AF_UNIX)
        self.s.connect(str(gniazdo))
        self.reszta, self.bylo = b"", []

    def az(self, t, ile=3.0, **pola):
        """Czeka na wiadomość danego rodzaju; pozostałe zostają w bylo."""
        koniec = time.time() + ile
        while time.time() < koniec:
            while b"\n" in self.reszta:
                l, self.reszta = self.reszta.split(b"\n", 1)
                zd = json.loads(l)
                self.bylo.append(zd)
                if zd["t"] == t and all(zd.get(k) == v for k, v in pola.items()):
                    return zd
            self.s.settimeout(max(0.01, koniec - time.time()))
            try:
                k = self.s.recv(1 << 16)
            except TimeoutError:
                return None
            if not k:
                return None
            self.reszta += k
        return None

    def mow(self, **zd): self.s.sendall(json.dumps(zd).encode() + b"\n")

    def glos(self, sekundy, glosno=True):
        ile = round(sekundy / ucho.BLOK_S)
        for _ in range(ile):
            fala = (np.sin(np.arange(ucho.BLOK) * 0.2) * (9000 if glosno else 0)).astype("<i2").tobytes()
            self.mow(t="glos", b=base64.b64encode(fala).decode())
            time.sleep(0.003)


s = atrapa.zbuduj()
WYCISZONA = [False]
rozp = Rozpoznawanie()
tel = telefon.Telefon(s, lambda: WYCISZONA[0], gniazdo=KAT / "t.sock", wpusc=lambda _: True, ucho_telefonu=telefon.UchoTelefonu(s, lambda: WYCISZONA[0], lambda: rozp)).start()
s.telefon = tel
s.pokaz_stan_telefonowi()
atrapa.czekaj((KAT / "t.sock").exists)

# ---- co telefon wie od razu po połączeniu ----
s.dosw and s.dosw.baza.dopisz_dziennik("otwórz notatki", "Otwarte.", "ok", ["Otwieram Notatki"], "Notatki", "")
s.pokaz("slyszy", tekst="znajdź przepis")
s.pokaz("plan", kroki=["Szukam", "Czytam"], krok=0)
s.pokaz("dziala", tekst="Klikam „Szukaj”", punkt=[100, 200], x=0.1)
l = Lacznik(KAT / "t.sock")
sprawdz(l.az("widget_jest") is not None, True, "po połączeniu przychodzi komplet")
rodzaje = [zd["t"] for zd in l.bylo]
sprawdz(rodzaje[0], "witaj", "najpierw powitanie")
sprawdz({"mikrofon", "kamera", "rozmowa", "agenci", "ustawienia"} <= set(rodzaje), True, "stany trwałe są od razu")
sprawdz([t for t in rodzaje if t in ("slyszy", "plan", "dziala")], ["slyszy", "plan", "dziala"], "i to, co właśnie dzieje się na wyspie, po kolei")
if s.dosw:
    sprawdz([w["polecenie"] for w in next(zd for zd in l.bylo if zd["t"] == "dziennik")["wpisy"]][-1:], ["otwórz notatki"], "razem z ostatnimi poleceniami")

# ---- to samo co na wyspie ----
s.pokaz("odpowiedz", tekst="Mam trzy przepisy.")
sprawdz(l.az("odpowiedz")["tekst"], "Mam trzy przepisy.", "odpowiedź idzie do telefonu tak samo jak do notcha")
s.pokaz("rysuj", znaki=[])
s.pokaz("widget", nr=3, rodzaj="aplikacja", tytul="Gra", kod="x" * 9999)
w = l.az("widget")
sprawdz((w["tytul"], "kod" in w, any(zd["t"] == "rysuj" for zd in l.bylo)), ("Gra", False, False), "z widgetu idzie sam tytuł, bez kodu, a pióra telefon nie dostaje")

# ---- pisanie ----
s.mozg.scenariusz = [[[("tekst", "Zrobione z telefonu.")]]]
l.mow(t="polecenie", tekst="  posprzątaj pulpit ")
sprawdz(l.az("slyszy", tekst="posprzątaj pulpit") is not None, True, "napisane polecenie Sowa słyszy jak wypowiedziane")
sprawdz(" ".join(l.az("odpowiedz")["tekst"].split()), "Zrobione z telefonu.", "i na nie odpowiada")
if s.dosw:   # na sucho Sowa sama nic nie zapisuje
    s.dosw.baza.dopisz_dziennik("posprzątaj pulpit", "Zrobione z telefonu.", "udane", [], "Finder", "")
    sprawdz(l.az("dziennik_nowe", 4) is not None, True, "a nowy wpis sam dochodzi do telefonu")

# ---- stop z telefonu ----
s.mozg.scenariusz = [[[("pauza", 5), ("tekst", "za późno")]]]
l.mow(t="polecenie", tekst="zrób coś długiego")
atrapa.czekaj(lambda: s.zadanie is not None)
l.mow(t="polecenie", tekst="stop")
sprawdz(atrapa.czekaj(lambda: s.zadanie is None, 2), True, "napisane „stop” przerywa od razu")
s.mozg.scenariusz = [[[("pauza", 5), ("tekst", "za późno")]]]
l.mow(t="polecenie", tekst="zrób coś długiego jeszcze raz")
atrapa.czekaj(lambda: s.zadanie is not None)
l.mow(t="stop")
sprawdz(atrapa.czekaj(lambda: s.zadanie is None, 2), True, "przycisk stop też")

# ---- zgoda dotyczy tego pytania, które widać ----
klikniete, prawdziwy = [], s.zgoda_klikiem
s.zgoda_klikiem = klikniete.append
s.pokaz("pyta", tekst="Wysłać Ani: „Będę o osiemnastej”?", krotko="Wysłać to Ani?", dymek="Będę o osiemnastej")
pierwsze = l.az("pyta")["pyt"]
l.mow(t="zgoda", tak=True, pyt=pierwsze)
sprawdz(atrapa.czekaj(lambda: klikniete == [True], 1), True, "„tak” na pytanie, które właśnie stoi, dochodzi")
s.pokaz("pyta", tekst="Wysłać Ani: „Będę o osiemnastej”?", krotko="Wysłać to Ani?", dymek="Będę o osiemnastej")   # drugie takie samo pytanie to inna zgoda
drugie = l.az("pyta")["pyt"]
klikniete.clear(), l.bylo.clear()
l.mow(t="zgoda", tak=True, pyt=pierwsze)
sprawdz((l.az("pyta", 2) or {}).get("pyt"), drugie, "spóźnione „tak” na poprzednie pytanie przypomina telefonowi obecne")
sprawdz(klikniete, [], "i niczego nie zatwierdza")
l.mow(t="zgoda", tak=False)
sprawdz(atrapa.czekaj(lambda: klikniete == [False], 1), True, "starsza aplikacja, która nie podaje pytania, działa jak dotąd")
s.pokaz("spoczynek")
klikniete.clear()
l.mow(t="zgoda", tak=True, pyt=pierwsze)
l.mow(t="daj", co="plany"), l.az("plany")
sprawdz(klikniete, [], "gdy pytania już nie ma, „tak” nie znaczy nic")


def klik(tak):
    with s.zamek:   # jak prawdziwe: przyjęcie zgody też czeka na zamek
        klikniete.append((tak, s.telefon._pytanie()))


s.zgoda_klikiem = klik
with s.zamek:   # następne pytanie wchodzi dokładnie wtedy, gdy „tak” na poprzednie jest już w drodze
    s.pokaz("pyta", tekst="Usunąć stary folder?")
    stare = l.az("pyta")["pyt"]
    l.mow(t="zgoda", tak=True, pyt=stare)
    time.sleep(0.4)
    s.pokaz("pyta", tekst="Usunąć wszystko?")
time.sleep(0.4)
sprawdz(klikniete, [], "„tak” nie przeskakuje na pytanie, które pojawiło się w trakcie jego przyjmowania")
s.pokaz("spoczynek")
s.zgoda_klikiem = prawdziwy

# ---- głos: trzymasz, mówisz, puszczasz ----
Wypowiedz.slowa = ["otwórz", "kalendarz", "na", "jutro"]
s.mozg.scenariusz = [[[("tekst", "Otwarty.")]]] * 6
l.bylo.clear()
s.pokaz("spoczynek")
l.mow(t="mow", stan="start")
sprawdz(atrapa.czekaj(lambda: bool(s.wyciszona.value), 1), True, "gdy mówi telefon, mikrofon Maca milknie")
l.glos(0.7)
sprawdz(l.az("slychac") is not None, True, "słowa widać, zanim zdanie się skończy")
l.glos(0.8)
l.mow(t="mow", stan="koniec")
t0 = time.time()
zd = l.az("slyszy", 3)
sprawdz(zd and zd["tekst"].strip(".").lower(), "otwórz kalendarz na jutro", "po puszczeniu przycisku Sowa ma całe zdanie")
sprawdz(time.time() - t0 < 0.5, True, "i to od razu, bez czekania na ciszę")
sprawdz(atrapa.czekaj(lambda: not s.wyciszona.value, 1), True, "mikrofon Maca wraca")

# ---- rozmyślił się ----
s.mozg.scenariusz = []
l.bylo.clear()
l.mow(t="mow", stan="start")
l.glos(0.7)
l.mow(t="mow", stan="porzuc")
sprawdz((l.az("slyszy", 0.6), rozp.dane[-1].porzucona), (None, True), "porzucone zdanie nigdzie nie idzie")

# ---- śpiąca Sowa ----
WYCISZONA[0] = True
s.wyciszona.value = True
l.mow(t="mow", stan="start")
l.glos(0.5)
sprawdz(l.az("slychac", 2) is not None, True, "wyciszona na Macu Sowa i tak słyszy telefon")
l.mow(t="mow", stan="porzuc")
time.sleep(0.2)
sprawdz(bool(s.wyciszona.value), True, "a potem śpi dalej")
WYCISZONA[0] = False
s.wyciszona.value = False

# ---- połączenie z Soniox pada ----
l.bylo.clear()
Wypowiedz.slowa = ["zamknij", "okno"]
s.mozg.scenariusz = [[[("tekst", "Zamknięte.")]]] * 3
l.mow(t="mow", stan="start")
l.glos(0.4)
rozp.dane[-1]._blad = ConnectionError("zerwane")
l.glos(0.4)
l.mow(t="mow", stan="koniec")
zd = l.az("slyszy", 3)
sprawdz(zd and zd["tekst"].lower().strip("."), "zamknij okno", "po zerwanym połączeniu nagranie leci drugi raz i nic nie ginie")

# ---- dane ----
if s.dosw:
    nr = s.dosw.baza.dodaj_fakt("Lubię krótkie odpowiedzi")
    l.mow(t="daj", co="pamiec")
    p = l.az("pamiec")
    sprawdz(p["fakty"][-1]["tekst"], "Lubię krótkie odpowiedzi", "pamięć")
    l.mow(t="zapomnij", rodzaj="fakt", numer=nr)
    sprawdz(l.az("pamiec")["fakty"], [], "zapomniany fakt znika")
    l.mow(t="daj", co="szukaj", tekst="notatki")
    sprawdz(len(l.az("znalezione")["wpisy"]) >= 1, True, "szukanie w dzienniku")
s.pory.dodaj("jutro 9:00", "zadzwoń do Ani")
l.mow(t="daj", co="plany")
p = l.az("plany")
sprawdz([x["pelne"] for x in p["plany"]], ["zadzwoń do Ani"], "plany")
sprawdz(p["minutniki"], [], "bez minutników")
s.widgety.pokaz("minutnik", tytul="Makaron", sekundy=480, gotowe="")
nr = next(iter(s.widgety.pokazane))
l.bylo.clear()
l.mow(t="daj", co="plany")
m = l.az("plany")["minutniki"]
sprawdz([(x["nr"], x["tytul"], x["ile"], 470 < x["zostalo"] <= 480) for x in m], [(nr, "Makaron", 480, True)], "minutnik, który chodzi, z tym, ile mu zostało")
s.widgety.po_minutniku(nr)
l.mow(t="daj", co="plany")
sprawdz(l.az("plany")["minutniki"], [], "zatrzymany w notchu znika też z telefonu")
a = s.agenci.zlec("znajdź loty", "Loty", "research")
l.mow(t="daj", co="agenci")
sprawdz([a["nazwa"] for a in l.az("wszyscy_agenci")["agenci"]], ["Loty"], "agenci")
l.mow(t="ustaw", co="cierpliwosc", v=0.5)
sprawdz(atrapa.czekaj(lambda: s.dziupla.u["cierpliwosc"] == 0.5, 1), True, "suwak z telefonu")

# ---- czego telefon nie może ----
l.mow(t="aplikacja_blad", nr=1)
l.s.sendall(b"to nie json\n[1]\n")
l.mow(t="daj", co="plany")
sprawdz(l.az("plany") is not None, True, "śmieci nie zrywają połączenia")

# ---- telefon znika w pół zdania ----
l.mow(t="mow", stan="start")
atrapa.czekaj(lambda: bool(s.wyciszona.value), 1)
l.s.close()
sprawdz(atrapa.czekaj(lambda: not s.wyciszona.value, 2), True, "gdy telefon zniknie w pół zdania, mikrofon Maca wraca")
l2 = Lacznik(KAT / "t.sock")
sprawdz(l2.az("witaj") is not None, True, "i można się połączyć jeszcze raz")

# ---- obcy program ----
tel.wpusc = lambda _: False
obcy = Lacznik(KAT / "t.sock")
sprawdz(obcy.az("witaj", 1), None, "program bez podpisu łącznika nie dostaje niczego")

tel.zamknij()
shutil.rmtree(KAT, ignore_errors=True)
print(f"\n{len(BLEDY)} błędów" + "".join(f"\n  - {b}" for b in BLEDY))
sys.stdout.flush()
import os  # noqa: E402
os._exit(bool(BLEDY))

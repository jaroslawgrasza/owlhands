"""Rozmowa na głos: cała Sowa z podstawionym ekranem i serwerem, który mówi protokołem Omnio. Mikrofonu, głośnika i sieci test nie dotyka."""
import base64
import json
import os
import stat
import sys
import tempfile
import threading
import time
from pathlib import Path

from websockets.exceptions import ConnectionClosed
from websockets.sync.server import serve

from atrapa import czekaj, rece, sowa2, zbuduj
import dostepnosc
import rozmowa
import tajemnice
from udawany_ekran import Ekran, el

BLEDY = []
os.environ["SONIOX_API_KEY"] = "klucz-z-testu"


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


# ---------- program od dźwięku: ramki i sprzątanie ----------
katalog = Path(tempfile.mkdtemp(prefix="sowa-rozmowa-"))
PRAWDZIWY_GLOS = rozmowa.Glos
rozmowa.zbuduj = lambda: None


def program(tresc: str) -> Path:
    p = katalog / f"p{len(list(katalog.iterdir()))}"
    skrypt = p.with_suffix(".py")
    skrypt.write_text("import json, os, struct, sys, time\n"
                      "def m(r, t): sys.stdout.buffer.write(r + struct.pack('<I', len(t)) + t); sys.stdout.buffer.flush()\n"
                      "def j(**d): m(b'j', json.dumps(d).encode())\n"
                      "def ramka():\n    g = sys.stdin.buffer.read(5)\n    return (g[:1], sys.stdin.buffer.read(struct.unpack('<I', g[1:])[0])) if len(g) == 5 else None\n" + tresc)
    p.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{skrypt}" "$@"\n')
    p.chmod(p.stat().st_mode | stat.S_IXUSR)
    return p


dzwiek, zd = [], []
rozmowa.PROGRAM = program("""
j(t='gotowe', echo=True); m(b'm', bytes(range(256)) * 20)
while (r := ramka()):
    if r[0] == b'a': j(t='dostalem', nr=struct.unpack('<I', r[1][:4])[0], ile=len(r[1]) - 4)
    else: j(t='rozkaz', **{'co': json.loads(r[1])})
""")
g = PRAWDZIWY_GLOS(dzwiek.append, zd.append)
g.wlacz()
proces = g.proces
g.graj(4, bytes(140000))
g.cala(4)
g.cicho()
sprawdz(czekaj(lambda: len(zd) == 4) and zd[1:] == [{"t": "dostalem", "nr": 4, "ile": 140000}, {"t": "rozkaz", "co": {"t": "cala", "nr": 4}}, {"t": "rozkaz", "co": {"t": "cicho"}}],
        "dźwięk i rozkazy dochodzą do programu w całości", zd)
sprawdz(dzwiek == [bytes(range(256)) * 20], "mikrofon dochodzi do Sowy", len(dzwiek))
g.wylacz()
sprawdz(proces.poll() is not None and len(zd) == 4, "po wyłączeniu nie ma procesu ani żadnej wieści", zd)
g.wlacz()
sprawdz(g.proces is None, "wyłączony, zanim zdążył się włączyć, już się nie włącza")
rozmowa.PROGRAM = program("j(t='koniec', powod='nie mam zgody na mikrofon')")
zd.clear()
PRAWDZIWY_GLOS(dzwiek.append, zd.append).wlacz()
sprawdz(czekaj(lambda: zd) and zd == [{"t": "koniec", "powod": "nie mam zgody na mikrofon"}], "gdy mikrofon się nie włączy, jest powód", zd)
rozmowa.PROGRAM = program("os._exit(134)")
zd.clear()
PRAWDZIWY_GLOS(dzwiek.append, zd.append).wlacz()
sprawdz(czekaj(lambda: zd) and zd[0]["t"] == "koniec", "śmierć bez słowa też jest końcem", zd)
time.sleep(0.3)
sprawdz(len(zd) == 1, "i to jednym", zd)
rozmowa.PROGRAM = program("""
if '--bez-echa' not in sys.argv: os._exit(134)
j(t='gotowe', echo=False, czemu='')
while (r := ramka()): j(t='dostalem')
""")
zd.clear()
g = PRAWDZIWY_GLOS(dzwiek.append, zd.append)
g.wlacz()
czekaj(lambda: zd)
g.cala(1)
sprawdz(czekaj(lambda: len(zd) == 2) and [z["t"] for z in zd] == ["gotowe", "dostalem"], "gdy padnie przy włączaniu usuwania echa, rusza drugi raz bez niego", zd)
g.wylacz()
rozmowa.PROGRAM = program("j(t='gotowe', echo=True); time.sleep(.1); os._exit(134)")
zd.clear()
PRAWDZIWY_GLOS(dzwiek.append, zd.append).wlacz()
sprawdz(czekaj(lambda: len(zd) == 2) and [z["t"] for z in zd] == ["gotowe", "koniec"], "a gdy padnie w trakcie rozmowy, jest koniec", zd)
rozmowa.PROGRAM = program("""sys.stdout.buffer.write(b'j' + struct.pack('<I', 40) + b'{"t":"gra","nr":4'); sys.stdout.buffer.flush()""")
zd.clear()
PRAWDZIWY_GLOS(dzwiek.append, zd.append).wlacz()
sprawdz(czekaj(lambda: zd) and zd[0]["t"] == "koniec", "śmierć w pół meldunku też", zd)

# ---------- ekran w słowach ----------
e = Ekran(el("Ania", "AXStaticText", w_wierszu=7), el("Usuń", w_wierszu=7), el("Dostępny", "AXSwitch", wartosc=1), el("Szukaj", "AXTextField", wartosc="koty"),
          el("Hasło", "AXTextField", wartosc="tajne123"), el("PIN", "AXTextField", podrola="AXSecureTextField", wartosc="9911"), el("Kopiuj", "AXMenuItem", warstwa=3), aplikacja="Poczta")
e.poza = [el("Stopka", "AXLink")]
stan = rozmowa.ekran(e)
sprawdz(stan["front_app"] == "Poczta" and 'Ania | button "Usuń"' in stan["screen"], "wiersz listy jest jedną linią", stan)
sprawdz('switch "Dostępny" = on' in stan["screen"] and 'field "Szukaj" = "koty"' in stan["screen"] and '"Kopiuj" [open menu]' in stan["screen"], "widać stan przełącznika, treść pola i otwarte menu", stan)
sprawdz("tajne123" not in str(stan) and "9911" not in str(stan) and tajemnice.UKRYTE in stan["screen"], "haseł w nim nie ma", stan)
sprawdz(stan["screen"].endswith('-- below, not visible yet:\nlink "Stopka"'), "to, co poniżej, jest osobno", stan)
duzy = rozmowa.ekran(Ekran(*[el(f"Pozycja numer {i} z bardzo długiej listy żółtych łodzi") for i in range(900)]))
sprawdz(all(len(v.encode()) <= 4000 for v in duzy.values()) and len(duzy) == rozmowa.WPISOW + 2 and "cut" in duzy["screen_note"], "wielki ekran mieści się w limitach i mówi, że jest ucięty", {k: len(v) for k, v in duzy.items()})
sprawdz(rozmowa.bez_wskazowek("[warm] Dobrze, [laughs] już.") == "Dobrze, już.", "wskazówki dla głosu nie trafiają do notcha")


# ---------- Omnio i głos na niby ----------
class Omnio:
    """Serwer, który mówi protokołem Omnio, a co ma powiedzieć, wie test."""

    def __init__(self):
        self.przyszlo, self.audio, self.ws, self.odmowa, self.nr = [], 0, None, None, 0
        self.serwer = serve(self._gosc, "127.0.0.1", 0)
        rozmowa.URL = f"ws://127.0.0.1:{self.serwer.socket.getsockname()[1]}"
        threading.Thread(target=self.serwer.serve_forever, daemon=True).start()

    def _gosc(self, ws):
        self.przyszlo, self.audio, self.nr = [], 0, 0
        self.naglowek = ws.request.headers.get("Authorization")
        self.przyszlo.append(json.loads(ws.recv()))
        if self.odmowa:
            ws.send(json.dumps({"type": "error", **self.odmowa}))
            return
        self.ws = ws
        ws.send(json.dumps({"type": "interaction_ready", "interaction_id": "int-1"}))
        try:
            for w in ws:
                if isinstance(w, bytes):
                    self.audio += len(w)
                else:
                    self.przyszlo.append(json.loads(w))
        except ConnectionClosed:
            pass

    def daj(self, **d): self.ws.send(json.dumps(d, ensure_ascii=False))
    def slowa(self, tekst): self.daj(type="user_input", text=tekst)

    def mowi(self, tekst):
        self.nr += 1
        self.daj(type="agent_output_start", output_index=self.nr)
        self.daj(type="agent_output_audio", output_index=self.nr, audio=base64.b64encode(bytes(4800)).decode())
        self.daj(type="agent_output_text", output_index=self.nr, text=tekst)
        self.daj(type="agent_output_text_end", output_index=self.nr, text=tekst)
        self.daj(type="agent_output_end", output_index=self.nr)

    def rob(self, nazwa, **a):
        self.nr += 1
        self.daj(type="tool_call", call_id=f"c{self.nr}", name=nazwa, arguments=json.dumps(a, ensure_ascii=False))
        return f"c{self.nr}"

    def wynik(self, c, ile=4.0):
        czekaj(lambda: any(d.get("call_id") == c for d in self.przyszlo), ile)
        return next((d for d in self.przyszlo if d.get("call_id") == c), {})

    def typu(self, t): return [d for d in list(self.przyszlo) if d["type"] == t]
    def wiesci(self): return [d["content"] for d in self.typu("event")]


class Glos:
    ostatni = None

    def __init__(self, na_dzwiek, na_zdarzenie):
        self.na_dzwiek, self.na_zdarzenie, self.dziennik, self.dziala = na_dzwiek, na_zdarzenie, [], False
        Glos.ostatni = self

    def wlacz(self): self.dziala = True
    def wylacz(self): self.dziala = False
    def graj(self, nr, pcm): self.dziennik.append(("graj", nr, len(pcm)))
    def cala(self, nr): self.dziennik.append(("cala", nr))
    def cicho(self, nr=None): self.dziennik.append(("cicho", nr))


rozmowa.Glos = Glos
usuniete = []
rozmowa.usun_u_soniox = lambda numer: usuniete.append(numer) or True
omnio = Omnio()
s = zbuduj()
s.arg.na_sucho = False                       # ręce i tak są podstawione: klikają w udawany ekran
s.wyciszona = type("W", (), {"value": False})()


def nowy_ekran(*elementy, **k):
    s.drzewo = ek = Ekran(*elementy, **k)
    for n in ("klik", "klawisze", "pisz", "wklej"):
        setattr(rece, n, getattr(ek, n))
    dostepnosc.fokus = ek.fokus                # inaczej test czytałby, gdzie stoi kursor na prawdziwym Macu
    return ek


def zacznij():
    s.ekran.clear()
    b = s.rozmawiaj(True)
    b.gotowa.wait(5)
    return b


def skoncz():
    s.rozmawiaj(False)
    czekaj(lambda: not s.na_glos.trwa)


def pyta(): return czekaj(lambda: s.zadanie is not None and s.zadanie.pytanie is not None)
def wolna(): return czekaj(lambda: s.zadanie is None, 5)
def klikniete(nazwa): return ("klik", nazwa) in ek.dziennik


ek = nowy_ekran(el("Zapisz", y=100), el("Pusty", y=200), el("Usuń projekt", y=300), el("Temat", "AXTextField", y=400, wartosc=""), aplikacja="Notatki")
ek.skutki["Zapisz"] = lambda: ek.dodaj(el("Zapisano", "AXStaticText", y=500 + 30 * len(ek.elementy)))
ek.skutki["Usuń projekt"] = lambda: ek.dodaj(el("Usunięto", "AXStaticText", y=900))
b = zacznij()
sprawdz(b.wynik == "rozmawia" and s.na_glos.trwa and Glos.ostatni.dziala, "rozmowa się zaczyna", b.wynik)
sprawdz(s.wyciszona.value is True and ("mikrofon", {"wyciszony": False}) in s.ekran and ("rozmowa", {"trwa": True}) in s.ekran, "zwykłe ucho się zamyka, a Sowa wygląda na obudzoną", s.ekran)
pierwsza = omnio.przyszlo[0]
sprawdz(omnio.naglowek == "Bearer klucz-z-testu" and pierwsza["type"] == "create" and pierwsza["initial_state"]["front_app"] == "Notatki" and 'button "Zapisz"' in pierwsza["initial_state"]["screen"],
        "Omnio od razu wie, co jest na ekranie", pierwsza)
sprawdz(len(pierwsza["instructions"]) + len(json.dumps(pierwsza["tools"])) < 48000, "instrukcja mieści się w limicie")
sprawdz(s.rozmawiaj(True) is b, "drugie włączenie nie zaczyna drugiej rozmowy")

Glos.ostatni.na_dzwiek(bytes(1920))
sprawdz(czekaj(lambda: omnio.audio == 1920), "dźwięk z mikrofonu płynie do Omnio", omnio.audio)
omnio.mowi("[warm] Słucham.")
sprawdz(czekaj(lambda: ("cala", 1) in Glos.ostatni.dziennik) and Glos.ostatni.dziennik[0] == ("graj", 1, 4800), "jej głos idzie do głośnika", Glos.ostatni.dziennik)
sprawdz(czekaj(lambda: any(t == "odpowiedz" and d["tekst"] == "Słucham." for t, d in s.ekran)), "to samo widać w notchu, bez wskazówek dla głosu", s.ekran)
Glos.ostatni.na_zdarzenie({"t": "gra", "nr": 1, "s": 0.1, "koniec": True})
sprawdz(czekaj(lambda: omnio.typu("position")) and omnio.typu("position")[0] == {"type": "position", "output_index": 1, "played_s": 0.1, "done": True}, "Omnio wie, co było słychać", omnio.typu("position"))
Glos.ostatni.na_zdarzenie({"t": "glosnosc", "v": 0.4})
sprawdz(czekaj(lambda: ("dziob", {"v": 0.4}) in s.ekran), "dziób rusza się razem z głosem", s.ekran)

# ---- ręce ----
omnio.daj(type="user_hearing", final="Zapisz ", nonfinal="szkic")
sprawdz(czekaj(lambda: any(t == "slychac" and d["tekst"] == "Zapisz szkic" for t, d in s.ekran)), "słowa widać w trakcie mówienia", s.ekran)
omnio.slowa("Zapisz szkic.")
w = omnio.wynik(omnio.rob("click", name="Zapisz"))
sprawdz(klikniete("Zapisz") and "result" in w and "nothing" not in w["result"], "klika po nazwie", (ek.dziennik, w))
stany = [i for i, d in enumerate(omnio.przyszlo) if d["type"] == "state"]
sprawdz(stany and "Zapisano" in omnio.przyszlo[stany[-1]]["content"] and stany[-1] < omnio.przyszlo.index(w), "nowy ekran dochodzi przed wynikiem", omnio.przyszlo[1:])
w = omnio.wynik(omnio.rob("click", name="Pusty"))
sprawdz("nothing on the screen changed" in w.get("result", ""), "klik bez skutku nie udaje sukcesu", w)
w = omnio.wynik(omnio.rob("click", name="Nie Ma Tego"))
sprawdz("error" in w, "nieznana nazwa to błąd, a nie zgadywanie", w)
w = omnio.wynik(omnio.rob("fill_field", field="Temat", text="Żółta łódź"))
sprawdz(ek.jest("Temat").wartosc == "Żółta łódź" and "result" in w, "wpisuje do pola", (ek.dziennik, w))
w = omnio.wynik(omnio.rob("fill_field", field="Temat", text="Żółta" + chr(13) + " łódź" + chr(27) + " II"))
sprawdz(ek.jest("Temat").wartosc == "Żółta łódź II" and "result" in w, "a znaki ukryte, także Enter zapisany jako powrót karetki, nie idą na klawiaturę", (ek.jest("Temat").wartosc, w))
ek.dodaj(el("MX", "AXStaticText", x=100, y=700, w_wierszu=9), el("mail.przyklad.pl", "AXStaticText", x=300, y=700, w_wierszu=9), el("Zmień", x=600, y=700, w_wierszu=9),
         el("A", "AXStaticText", x=100, y=740, w_wierszu=10), el("przyklad.pl", "AXStaticText", x=300, y=740, w_wierszu=10), el("Zmień", x=600, y=740, w_wierszu=10))
trafione = []
klik = rece.klik
rece.klik = lambda x, y, *a, **k: (trafione.append(round(y)), klik(x, y, *a, **k))[1]
w = omnio.wynik(omnio.rob("click", name='button "Zmień"', near='A | przyklad.pl | button "Zmień"'))
sprawdz("result" in w and trafione == [752], "cały wiersz albo nazwa z rolą też wskazują właściwy przycisk", (w, trafione))
rece.klik = klik
# 23.12 o 23:28 Safari otworzyła się za pierwszym razem, a Omnio usłyszało „probably did not work”: otwierało ją drugi raz, a potem oddało to Opusowi.
w = omnio.wynik(omnio.rob("press_keys", keys="cmd+c"))
sprawdz("result" in w and "did not work" not in w["result"] and "do not repeat" in w["result"], "skrót, po którym nic się na ekranie nie zmienia, nie jest porażką", w)
znajdz, wierzch = sowa2.skroty.znajdz_aplikacje, s.na_wierzchu
sowa2.skroty.znajdz_aplikacje, s.na_wierzchu = lambda nazwa: (nazwa, f"/Applications/{nazwa}.app"), lambda sciezka: True
od = time.time()
w = omnio.wynik(omnio.rob("open_app", name="Notatki"))
sprawdz("already in front" in w.get("result", "") and time.time() - od < 0.9, "program, który już był z przodu, też nie, i nie każe czekać", (w, time.time() - od))
sowa2.skroty.znajdz_aplikacje, s.na_wierzchu = znajdz, wierzch


# muzyka przeszkadza w rozmowie, a 23.12 Omnio powiedziało „Zatrzymałam muzykę”, choć grała dalej
class Dzwiek(rozmowa.media.Niemy):
    def __init__(self): self.graja, self.g, self.wyslane = {7: "com.spotify.client"}, .5, []
    def gra(self): return dict(self.graja)
    def polecenie(self, co): self.wyslane.append(co), co == "pauza" and self.graja.clear()
    def przewin(self, sekunda): self.wyslane.append(sekunda)
    def glosnosc(self): return self.g
    def ustaw_glosnosc(self, x): self.g = x


niemy, rozmowa.media.system = rozmowa.media.system, Dzwiek()
rozmowa.media.UCICHNIE_S, b.opus = .2, True   # Opus w tym czasie klika: dźwięk mu w tym nie przeszkadza
od = time.time()
w = [omnio.wynik(omnio.rob("media", what=c, value=v)) for c, v in (("playback", "pause"), ("volume", "-20"), ("playback", "1:30"), ("playback", "pause"), ("playback", "louder"))]
sprawdz([x.get("result") for x in w[:3]] == ["Zatrzymane.", "Głośność 30%.", "Od 1:30."] and rozmowa.media.system.wyslane == ["pauza", 90, "pauza"] and time.time() - od < 1.5,
        "pauza i głośność od razu, bez czekania na zmianę ekranu", (w, rozmowa.media.system.wyslane, time.time() - od))
sprawdz("Żaden program" in w[3].get("error", "") and "error" in w[4], "gdy nic nie ucichło, dostaje błąd, więc nie powie, że zatrzymała", w)
rozmowa.media.system, b.opus = niemy, False
omnio.mowi("Zapisałam.")
sprawdz(wolna() and czekaj(lambda: b.z is None), "po odpowiedzi zadanie się zamyka i nie blokuje reszty Sowy", (b.z, s.zadanie))
sprawdz(any("Zapisz szkic." in p and "bez Ciebie" in p for p in s.przypisy), "Opus będzie wiedział, co się działo", s.przypisy)
if s.dosw:
    sprawdz(czekaj(lambda: any(w.polecenie.startswith("Zapisz szkic") for w in s.dosw.baza.dziennik(20))) and not s.dosw.baza.kolejka_nauki(5), "zostaje w dzienniku pamięci, ale niczego z tego nie uczy", s.dosw.baza.dziennik(5))
else:
    print("(bez pamięci dróg)")

# ---- zgoda ----
omnio.slowa("Posprzątaj te projekty.")
c = omnio.rob("click", name="Usuń projekt")
sprawdz(pyta() and not klikniete("Usuń projekt"), "przed usunięciem pyta", ek.dziennik)
sprawdz(czekaj(lambda: any("Usuń projekt" in x and "consent" in x for x in omnio.wiesci())), "pytanie zada na głos", omnio.wiesci())
omnio.mowi("Kliknąć „Usuń projekt”? Tak czy nie?")
czekaj(lambda: "tak czy" in b.niedawno[-1][1])
Glos.ostatni.na_zdarzenie({"t": "gra", "nr": 9, "s": 1.0, "koniec": True})
time.sleep(0.05)
omnio.slowa("Tak.")
time.sleep(0.4)
sprawdz(not klikniete("Usuń projekt") and s.zadanie.pytanie is not None, "jej własne „tak” z głośnika nie jest zgodą", ek.dziennik)
time.sleep(0.5)
omnio.slowa("Tak.")
w = omnio.wynik(c)
sprawdz(klikniete("Usuń projekt") and "result" in w, "„tak” użytkownika rusza akcję", (ek.dziennik, w))
omnio.mowi("Usunęłam.")
wolna()
ek.dziennik.clear()
omnio.slowa("Wyczyść resztę.")
c = omnio.rob("click", name="Usuń projekt")
pyta()
omnio.slowa("Nie.")
w = omnio.wynik(c)
sprawdz("error" in w and not ek.dziennik, "„nie” zatrzymuje akcję, a Omnio dostaje odmowę", (w, ek.dziennik))
omnio.mowi("Dobrze, zostawiam.")
wolna()
ek.dziennik.clear()
omnio.slowa("Wyczyść resztę.")
omnio.daj(type="user_hearing", final="Tak", nonfinal="")
czekaj(lambda: b.slowa_od)
c = omnio.rob("click", name="Usuń projekt")
pyta()
omnio.slowa("Tak.")
time.sleep(0.4)
sprawdz(not ek.dziennik and s.zadanie is not None and s.zadanie.pytanie is not None, "„tak” zaczęte, zanim padło pytanie, nie jest zgodą, a pytanie wisi dalej", ek.dziennik)
omnio.slowa("Nie.")
omnio.wynik(c)
omnio.mowi("Dobrze, zostawiam.")
wolna()

ek.dodaj(el("Do koszyka", y=850), el("Kup teraz", x=900, y=850))
ek.skutki["Do koszyka"] = lambda: ek.dodaj(el("W koszyku: 1", "AXStaticText", x=900, y=100))
omnio.slowa("I jeszcze drugie.")
w = omnio.wynik(omnio.rob("click", name="Do koszyka"), 1.5)
sprawdz("result" in w and klikniete("Do koszyka"), "dodanie do koszyka da się cofnąć, więc nie pyta", (w, ek.dziennik))
c = omnio.rob("click", name="Kup teraz")
sprawdz(pyta() and not klikniete("Kup teraz"), "kupienie pyta", ek.dziennik)
omnio.slowa("Nie.")
omnio.wynik(c)
omnio.mowi("Dobrze.")
wolna()
ek.dziennik.clear()

# ---- stop ----
omnio.slowa("Wyczyść resztę.")
c = omnio.rob("click", name="Usuń projekt")
pyta()
omnio.slowa("Stop!")
w = omnio.wynik(c)
sprawdz("stop" in w.get("error", "") and not ek.dziennik and s.zadanie is None, "„stop” przerywa od razu", (w, ek.dziennik))
sprawdz(omnio.typu("stop_agent_output") and ("cicho", None) in Glos.ostatni.dziennik, "i ucisza głos", Glos.ostatni.dziennik[-3:])
w = omnio.wynik(omnio.rob("click", name="Zapisz"))
sprawdz("error" in w and not ek.dziennik, "akcja, którą Omnio już wysłało, też nie rusza", (w, ek.dziennik))
omnio.slowa("Dobra, zapisz.")
w = omnio.wynik(omnio.rob("click", name="Zapisz"))
sprawdz("result" in w and klikniete("Zapisz"), "następne zdanie zdejmuje blokadę", (w, ek.dziennik))
omnio.mowi("Zapisałam.")
wolna()
omnio.slowa("Przerwij nagrywanie.")
time.sleep(0.1)
sprawdz(not b.stoi, "„przerwij nagrywanie” to polecenie, a nie stop")
sprawdz(s.gest("dlon", 0.5) in ("nic", "schowane", "za wcześnie") and not b.stoi, "dłoń, gdy nic się nie dzieje, niczego nie psuje")

# ---- Opus ----
omnio.mowi("Dobrze.")
czekaj(lambda: b.odpowiedziala)
s.mozg.wyslane.clear()
s.mozg.scenariusz = [[[("pauza", 0.6), ("tekst", "Najtańszy jest drugi, za 49 zł.")]]]
omnio.slowa("Która słuchawka jest najtańsza?")
w = omnio.wynik(omnio.rob("ask_opus", task="Znajdź najtańsze słuchawki na liście."))
sprawdz("result" in w and czekaj(lambda: s.mozg.wyslane), "trudniejsze idzie do Opusa, a Omnio nie czeka", w)
tresc = json.dumps(s.mozg.wyslane, ensure_ascii=False, default=str)
sprawdz("Która słuchawka jest najtańsza?" in tresc and "Znajdź najtańsze słuchawki" in tresc, "Opus dostaje słowa użytkownika i to, jak Omnio je rozumie", tresc)
w = omnio.wynik(omnio.rob("click", name="Zapisz"))
sprawdz("Opus is working" in w.get("error", ""), "w tym czasie Omnio nie rusza ekranu", w)
sprawdz(czekaj(lambda: any("49 zł" in x for x in omnio.wiesci())), "odpowiedź Opusa wraca do rozmowy", omnio.wiesci())
ile = len(s.ekran)
omnio.mowi("Drugie, za 49 złotych.")
czekaj(lambda: b.odpowiedziala)
sprawdz(not any(t == "odpowiedz" for t, d in s.ekran[ile:]), "w notchu zostaje pełna odpowiedź Opusa, a nie jej skrót", s.ekran[ile:])
s.mozg.wyslane.clear()
s.mozg.scenariusz = [[[("tekst", "Słuchawek jest sześć.")]]]
omnio.slowa("Zapisz to i policz słuchawki.")
omnio.wynik(omnio.rob("click", name="Zapisz"))
omnio.wynik(omnio.rob("ask_opus", task="Policz słuchawki."))
czekaj(lambda: s.mozg.wyslane)
tresc = " ".join(x.get("text", "") for w in s.mozg.wyslane for x in w if isinstance(x, dict))
sprawdz("zrobił już: Klikam „Zapisz”. Nie powtarzaj" in tresc, "Opus wie, co z tej prośby jest już zrobione", tresc)
sprawdz("49 złotych" not in tresc, "i nie dostaje odpowiedzi na poprzednią prośbę jako odpowiedzi na tę", tresc)
czekaj(lambda: not b.opus and s.zadanie is None)
# użytkownik dopowiada coś w tej samej chwili, w której Opus kończy: to już następne zadanie i na jego odpowiedź też trzeba poczekać
s.mozg.scenariusz = [[[("pauza", 0.4), ("tekst", "Pierwsza ma mikrofon.")]], [[("pauza", 0.3), ("tekst", "Druga nie ma mikrofonu.")]]]
prawdziwe_wykonaj, ile = s.wykonaj_zadanie, len(omnio.wiesci())


def dopiero_po_koncu(*a, **k):
    if a[0] == "A druga?":
        czekaj(lambda: s.zadanie is None, 3)
        time.sleep(0.3)
    return prawdziwe_wykonaj(*a, **k)


omnio.slowa("Czy pierwsza ma mikrofon?")
omnio.wynik(omnio.rob("ask_opus", task="Sprawdź mikrofon."))
czekaj(lambda: s.zadanie is not None)
s.wykonaj_zadanie = dopiero_po_koncu
omnio.slowa("A druga?")
pytanie = omnio.rob("ask_opus", task="Sprawdź drugą.")
start = time.time()
omnio.wynik(omnio.rob("media", what="nothing", value="1"))
sprawdz(time.time() - start < 0.25, "czekanie na zadanie nie zatrzymuje rozmowy", round(time.time() - start, 2))
omnio.wynik(pytanie)
sprawdz(czekaj(lambda: any("Druga nie ma" in x for x in omnio.wiesci()[ile:]), 4), "dopowiedzenie w chwili, gdy Opus kończy, też doczeka się odpowiedzi", omnio.wiesci()[ile:])
sprawdz(czekaj(lambda: not b.opus and s.zadanie is None), "a potem Omnio może znowu klikać")
s.wykonaj_zadanie = prawdziwe_wykonaj

s.mozg.scenariusz = [[[("pauza", 5), ("tekst", "Nieważne.")]]]
omnio.slowa("Policz je wszystkie.")
omnio.wynik(omnio.rob("ask_opus", task="Policz słuchawki."))
czekaj(lambda: s.zadanie is not None)
ile = len(omnio.wiesci())
omnio.slowa("Stop.")
sprawdz(czekaj(lambda: s.zadanie is None, 1) and czekaj(lambda: not b.opus, 1), "„stop” zatrzymuje też Opusa")
time.sleep(0.2)
sprawdz(len(omnio.wiesci()) == ile, "po „stop” nie ma odpowiedzi do przeczytania", omnio.wiesci()[ile:])

# ---- agenci, gesty ----
s.na_glos.wiadomosc("Kuba: znalazłem trzy hotele.")
sprawdz(czekaj(lambda: any("trzy hotele" in x for x in omnio.wiesci())), "wieść od agenta usłyszysz", omnio.wiesci())
sprawdz(s.gest("machniecie", 0.5) == "nic" and s.na_glos.trwa and s.wyciszona.value is True, "machnięcie w rozmowie nic nie robi")
Glos.ostatni.na_zdarzenie({"t": "gra", "nr": 9, "s": 1.0, "koniec": False})
time.sleep(0.1)
ile = len(omnio.typu("stop_agent_output"))
sprawdz(s.gest("dlon", 0.5) == "przerwane" and czekaj(lambda: len(omnio.typu("stop_agent_output")) > ile), "podniesiona dłoń ucisza ją w pół zdania")

time.sleep(0.6)
agent = s.agenci.zlec("wyślij plan", "Kuba", "aplikacje")
agent.stan, agent.pytanie = "czeka", (5, "Wysłać plan do Ani?")
s.zajete_do = s.mowi_do = 0
s.zanies(agent, {"t": "pyta", "pid": 5, "tresc": "Wysłać plan do Ani?"})
sprawdz(czekaj(lambda: any("Wysłać plan do Ani?" in x and "consent" in x for x in omnio.wiesci())), "pytanie agenta też zada na głos", omnio.wiesci()[-2:])
omnio.slowa("Tak.")
sprawdz(czekaj(lambda: s.agenci.odpowiedzi == [(agent.numer, True)]), "a odpowiedź trafia do agenta", s.agenci.odpowiedzi)
s.agenci.agenci.clear()

# ---- koniec ----
s.ekran.clear()
skoncz()
sprawdz(not s.na_glos.trwa and s.wyciszona.value is False and not Glos.ostatni.dziala and ("rozmowa", {"trwa": False}) in s.ekran, "po końcu słucha znowu zwykłe ucho", s.ekran)
sprawdz(czekaj(lambda: usuniete == ["int-1"]) and czekaj(lambda: not s.na_glos.slady.plik.exists()), "zapis rozmowy znika z serwerów Soniox", usuniete)
sprawdz(not any(t == "odpowiedz" for t, d in s.ekran), "koniec na życzenie nie potrzebuje komunikatu", s.ekran)

s.dialog.append((time.time(), "uzytkownik", "Znajdź przepis na sernik"))
s.dialog.append((time.time(), "pokoj", "co na obiad"))
b = zacznij()
start = omnio.przyszlo[0]["initial_state"]
sprawdz("Znajdź przepis na sernik" in start.get("recent_dialog", "") and "obiad" not in start["recent_dialog"], "Omnio wie, o czym była mowa przed rozmową, ale nie słyszy pokoju", start)
omnio.wynik(omnio.rob("end_conversation"))
sprawdz(czekaj(lambda: not s.na_glos.trwa) and s.wyciszona.value is False, "Omnio samo kończy, gdy użytkownik się żegna")

s.wycisz(True)
b = zacznij()
sprawdz(b.wynik == "rozmawia" and sowa2.czy_wyciszony(), "rozmowę można zacząć, gdy Sowa śpi")
skoncz()
sprawdz(s.wyciszona.value is True and s.ekran[-1] == ("mikrofon", {"wyciszony": True}), "po rozmowie śpi dalej", s.ekran[-2:])
s.wycisz(False)
b = zacznij()
s.wycisz(True)
sprawdz(czekaj(lambda: not s.na_glos.trwa) and s.wyciszona.value is True and not Glos.ostatni.dziala, "uśpienie w trakcie kończy rozmowę i mikrofon zostaje zamknięty")
s.wycisz(False)
sprawdz(s.wyciszona.value is False, "a obudzona słucha zwykłym uchem")

omnio.odmowa = {"error_code": 402, "error_message": "Balance exhausted"}
b = zacznij()
sprawdz(czekaj(lambda: any(t == "odpowiedz" and "Soniox" in d["tekst"] for t, d in s.ekran)) and not s.na_glos.trwa and "skończyły się środki" in b.wynik
        and s.wyciszona.value is False, "puste konto Soniox: mówi o tym i słucha zwykłym uchem", (b.wynik, s.ekran))
omnio.odmowa = None

b = zacznij()
Glos.ostatni.na_zdarzenie({"t": "koniec", "powod": "nie mam zgody na mikrofon"})
sprawdz(czekaj(lambda: not s.na_glos.trwa) and b.powod == "Nie mogę rozmawiać: nie mam zgody na mikrofon.", "bez mikrofonu mówi, czemu", b.powod)

rozmowa.CISZA_S = 0.5
b = zacznij()
sprawdz(czekaj(lambda: not s.na_glos.trwa, 3) and "cicho" in b.powod, "zapomniana rozmowa sama się kończy, bo kosztuje", b.powod)
rozmowa.CISZA_S = 120
b = zacznij()
omnio.ws.close()
sprawdz(czekaj(lambda: not s.na_glos.trwa) and "urwała" in b.powod and s.wyciszona.value is False, "zerwane połączenie: mówi o tym i słucha dalej", b.powod)
b = s.rozmawiaj(True)
s.rozmawiaj(False)
sprawdz(czekaj(lambda: not s.na_glos.trwa and not Glos.ostatni.dziala) and s.wyciszona.value is False, "wyłączona w trakcie łączenia nie zostawia otwartego mikrofonu")

time.sleep(0.3)
b = zacznij()
s.ekran.clear()
s.rozmawiaj(False, 7)
b2 = s.rozmawiaj(True, 8)
b2.gotowa.wait(5)
time.sleep(0.2)
sprawdz(b2 is not b and b2.wynik == "rozmawia" and s.na_glos.trwa and s.wyciszona.value is True and [d for t, d in s.ekran if t == "rozmowa"][-1] == {"trwa": True, "nr": 8},
        "wyłącz i zaraz włącz: trwa nowa rozmowa, a przycisk mówi prawdę", [x for x in s.ekran if x[0] == "rozmowa"])
skoncz()

# ---- prośba na głos ----
s.mozg.scenariusz = [[[("narz", "rozmawiaj_na_glos", {"wlacz": True})], [("tekst", "Rozmawiajmy.")]]]
s.mozg.wyniki.clear()
z = s.wykonaj_zadanie("Sowa, porozmawiajmy", time.time())
czekaj(z.gotowe.is_set, 6)
sprawdz(s.na_glos.trwa and s.mozg.wyniki and "Rozmowa trwa" in s.mozg.wyniki[0][2], "„porozmawiajmy” włącza rozmowę", s.mozg.wyniki)
skoncz()

# ---- sprzątanie po niedokończonych ----
time.sleep(0.8)
usuniete.clear()
nie_wyszlo = [1]
rozmowa.usun_u_soniox = lambda numer: not (nie_wyszlo and nie_wyszlo.pop()) and (usuniete.append(numer) or True)
sl = rozmowa.Slady(katalog / "do-usuniecia")
sl.dopisz("a")
sl.dopisz("b")
sl.usun((0, 0, 0))
sprawdz(sorted(usuniete) == ["a", "b"] and not sl.plik.exists(), "gdy usunięcie nie wyjdzie, próbuje jeszcze raz", usuniete)
usuniete.clear()
sl.dopisz("stara")
sl.dopisz("trwa")
sl.trwa = "trwa"
sl.usun((0, 0, 0))
sprawdz(usuniete == ["stara"] and sl.plik.read_text().split() == ["trwa"], "rozmowy, która właśnie trwa, nie próbuje usuwać", usuniete)
b = zacznij()
sprawdz(s.na_glos.slady.trwa == "int-1", "wiadomo, która trwa", s.na_glos.slady.trwa)
skoncz()
sprawdz(czekaj(lambda: s.na_glos.slady.trwa is None and not s.na_glos.slady.plik.exists()), "a po końcu znika i ona", s.na_glos.slady.trwa)

# ---- głośność z suwaka ----
probka = rozmowa.np.array([0, 1000, -32768, 32767], rozmowa.np.int16).tobytes()
sprawdz(rozmowa.glosniej(probka, 1.0) == probka and list(rozmowa.np.frombuffer(rozmowa.glosniej(probka, 0.5), rozmowa.np.int16)) == [0, 500, -16384, 16383] and not any(rozmowa.glosniej(probka, 0.0)),
        "suwak „Głos” ścisza ją, a na końcu skali nic nie zmienia")

print("\nBŁĘDY:" if BLEDY else "\nBŁĘDY: brak", *BLEDY)
sys.stdout.flush()
os._exit(bool(BLEDY))

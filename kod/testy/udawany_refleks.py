"""Stanowisko dla prób Refleksu: prawdziwy nadzorca i prawdziwa piaskownica, a zerka, ręce i okno na niby. Nic nie patrzy na ekran i nic nie dotyka Maca.
Używają go t_refleks.py i t_refleks_zywo.py. Uruchomiony sam jest jednym z dwóch procesów: udawanym okiem (--oko) albo nadzorcą (--nadzor)."""
import json
import os
import queue
import re
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace as N

TU = Path(__file__).resolve()
sys.path.insert(0, str(TU.parent.parent))
OKNO = [100, 100, 800, 600]
W, H = 400, 300


def udawane_oko(plik, tryb, wid, x, y, szer, wys, w, h, fps, sygnaly, *_):
    """Zamiast zerki: 60 klatek na sekundę. Lampka (20-60, 20-60) co 0,4 s zmienia się z czerwonej na zieloną, a biały klocek jedzie w lewo.
    Gdy test poda w stanie świata tlo, obraz stoi: cały w tej szarości, a nowa klatka jest dopiero po zmianie, tak jak w zerce."""
    import mmap
    import numpy as np
    w, h = int(w), int(h)
    krok = (w * h * 4 + 16383) & ~16383
    with open(plik, "w+b") as f:
        f.truncate(16384 + 6 * krok)
        m = mmap.mmap(f.fileno(), 0)
    struct.pack_into("IIII", m, 0, 0x314B525A, w, h, 6)
    potoki = [int(s) for s in sygnaly.split(",")]
    for p in potoki:
        os.set_blocking(p, False)
    zamek = threading.Lock()

    def powiedz(**d):
        with zamek:
            print(json.dumps(d), flush=True)

    def pytania():
        for l in sys.stdin:
            c = l.split()
            if c[0] == "czytaj":
                spozni = 1.3 if c[4] == "13" else 0.0       # wąski pasek: odpowiedź przychodzi po czasie
                try:
                    na_obrazie = json.loads(Path(os.environ["SWIAT"]).read_text()).get("na_obrazie")      # napisy narysowane w grze: [tekst, x0, y0, x1, y1] w pikselach klatki
                except ValueError:
                    na_obrazie = None
                if na_obrazie is not None:
                    x, y, s, w_ = map(int, c[2:6])
                    powiedz(t="napisy", nr=int(c[1]), napisy=[[*q, 1.0] for q in na_obrazie if q[1] < x + s and q[3] > x and q[2] < y + w_ and q[4] > y])
                    continue
                threading.Timer(spozni, lambda c=c: powiedz(t="napisy", nr=int(c[1]), napisy=[["Wynik 332" if c[4] != "13" else "spóźniony", int(c[2]), int(c[3]), int(c[2]) + 50, int(c[3]) + 10, 1.0]])).start()
        os._exit(0)
    threading.Thread(target=pytania, daemon=True).start()
    n, od, stoi = 0, time.perf_counter(), None

    def szare():
        try:
            return json.loads(Path(os.environ["SWIAT"]).read_text()).get("tlo")
        except ValueError:
            return stoi
    while True:
        t, tlo = time.perf_counter(), szare()
        if tlo is not None and tlo == stoi:
            time.sleep(1 / 60)
            continue
        n, stoi = n + 1, tlo
        o = np.full((h, w, 4), 60 if tlo is None else tlo, np.uint8)
        if tlo is None:
            o[20:60, 20:60, :3] = (60, 200, 60) if int((t - od) / 0.4) % 2 else (40, 40, 200)
            kx = w - 20 - int((t - od) * 300) % (w - 80)
            o[150:170, kx:kx + 20, :3] = 255
        i = n % 6
        struct.pack_into("Q", m, 64 + i * 64, 0)
        m[16384 + i * krok:16384 + i * krok + w * h * 4] = o.tobytes()
        struct.pack_into("dd", m, 64 + i * 64 + 8, t, time.perf_counter())
        struct.pack_into("Q", m, 64 + i * 64, n)
        struct.pack_into("Q", m, 16, n)
        for p in potoki:
            try:
                os.write(p, struct.pack("Q", n))
            except OSError:
                pass
        if n == 1:
            powiedz(t="patrzy")
        time.sleep(max(0, 1 / 60 - (time.perf_counter() - t)))


def zepsute_oko(*_):
    """Zerka, która zamiast obrazu daje coś, czego nikt nie rozumie."""
    print("to nie jest json", flush=True)
    time.sleep(5)


def udawany_nadzor(plik):
    """Prawdziwy nadzorca, w którym zdarzenia do okna są tylko wypisane, a stan okna podaje test w pliku."""
    import refleks_rece as rr
    tlo, rece = rr.tlo, rr.rece

    def swiat():
        try:
            return json.loads(Path(plik).read_text())
        except ValueError:
            return {}

    def ramka(wid):
        o = swiat().get("okno", OKNO)
        if o is None:
            raise tlo.BrakOkna("nie ma")
        return tuple(o)
    ruch = lambda **d: n.powiedz(t="ruch", kiedy=time.perf_counter(), **d)  # noqa: E731
    tab = []

    def klawisz(zr, pid, kod, dol, flagi=0, znaki=""):
        if kod == 48:
            tab.append(kod)
        ruch(co="klawisz", pid=pid, kod=kod, dol=dol, znaki=znaki)

    def odpowiada(co):
        """Zajęte okno: pytanie wisi, aż minie jego czas, a potem przychodzi pustka."""
        if swiat().get("cisza"):
            time.sleep(.4)
            return None
        return co()
    tlo._klawisz = klawisz
    tlo._mysz = lambda zr, pid, wid, typ, ekran, w_oknie, *r: ruch(co="mysz", typ=typ, wid=wid, gdzie=[round(v) for v in w_oknie])
    tlo._kolko = lambda zr, pid, wid, ekran, w_oknie, ile, w_pikselach: ruch(co="kółko", ile=ile)
    tlo.przygotuj = lambda pid, wid: ruch(co="przygotuj")
    tlo.przedni_pid, tlo.fokus = lambda: swiat().get("przod", 1), lambda pid: odpowiada(lambda: swiat().get("po_tab" if tab else "fokus", swiat().get("fokus")))
    tlo.domyslny_przycisk = lambda pid, wid: swiat().get("domyslny", "")
    tlo.nazwa_w_punkcie = lambda pid, wid, x, y: odpowiada(lambda: ("AXRow", "Kosz") if x >= swiat().get("kosz_od", 9999) else ("AXButton", swiat()["nazwa"]) if swiat().get("nazwa") else ("AXGroup", "")) or ("", "")
    tlo.ramka_okna, tlo.ustaw_kursor = ramka, lambda x, y: ruch(co="kursor", gdzie=[x, y])
    tlo._pod_punktem = lambda x, y: next(((wid, pid, 0, True) for wid, pid, x0, x1 in swiat().get("okna", [[7, 1, 0, 9999]]) if x0 <= x < x1), None)
    rr.Nadzor._serwer = staticmethod(lambda d: swiat().get("serwer", "gry.pl"))
    rr.Nadzor._adres = staticmethod(lambda d: swiat().get("adres", "https://gry.pl/ptak"))
    tlo.tytul_okna = lambda wid: swiat().get("tytul", "Ptak (12) - Safari")

    def przeczytaj(pid, wid, limit_s=1.5, najwiecej=6000, slad=None):
        ruch(co="czyta okno")
        s = swiat()
        if slad is not None:
            slad |= {"adresy": [s.get("adres", "https://gry.pl/ptak"), *s.get("ramki", [])]} | {k: True for k in ("uciete", "gluche") if s.get(k)}
        rzecz = {"el": None, "rola": "AXButton", "nazwa": "Zamknij", "podpowiedz": "", "podrola": "", "srodek": "", "ramka": (4, 4, 12, 12), "widac": True, "haslo": bool(s.get("jest_haslo")), "wartosc": None, "wlaczony": True, "fokus": False,
                 "wybrany": False, "www": False}
        return ([] if s.get("puste_okno") else [rzecz, *([rzecz | {"rola": "AXTextField", "nazwa": s["pole"]}] if s.get("pole") else [])]), []
    atrybut, okno_ax = tlo._atrybut, tlo.okno_ax
    tlo.przeczytaj, tlo.okno_ax = przeczytaj, lambda pid, wid: "okno" if swiat().get("ax_tytul") else okno_ax(pid, wid)
    tlo._atrybut = lambda el, co: swiat().get("ax_tytul") if el == "okno" else atrybut(el, co)
    tlo.adres_z_drzewa = lambda okno: swiat().get("drzewo", "")
    tlo.zrodlo_nowe, tlo.zrodlo_bez_blokady = lambda *a: None, lambda *a: None
    rece.pozycja_myszy, rece._przesun = lambda: tuple(swiat().get("strzalka", (900, 900))), lambda x, y: ruch(co="strzałka", gdzie=[x, y])
    rr.Quartz = N(kCGEventSourceStateHIDSystemState=1, kCGEventKeyDown=10, kCGEventLeftMouseDown=1,
                  CGEventSourceSecondsSinceLastEventType=lambda s, t: swiat().get("reka", 99) if t == 10 else 99)
    skrypt = Path(tempfile.mkdtemp(prefix="sowa-oko-")) / "oko.sh"
    skrypt.write_text(f'#!/bin/sh\nSWIAT="{plik}" exec "{sys.executable}" "{TU}" --oko "$@"\n')
    skrypt.chmod(0o755)
    rr.ZERKA, rr.NIE_POZNAL_S = skrypt, 0.6
    rr.sluchaj_sygnalow()
    n = rr.Nadzor()
    try:
        n.petla()
    finally:
        if not n.koniec:
            n._sprzatnij()


SWIAT = Path(tempfile.mkdtemp(prefix="sowa-swiat-")) / "swiat.json"
DANE = {"wid": 7, "pid": 1, "okno": OKNO, "z_przodu": True, "obszar": [50, 40, 50 + W, 40 + H], "W": W, "H": H, "rog": (-100, -100), "skala": 1.0, "szer": 1463, "wys": 946,
        "oko": ["okno", 7, -50, -60, W, H], "limit_s": 20, "slowa": "zagraj", "wolno": False}


def swiat(**d):
    nowy = SWIAT.with_suffix(".nowy")
    nowy.write_text(json.dumps(d))
    nowy.replace(SWIAT)


def podstaw(refleks):
    """Od teraz refleks stawia nadzorcę z tego pliku."""
    swiat()
    refleks.NADZORCA[:] = [sys.executable, "-u", str(TU), "--nadzor", str(SWIAT)]


class Zad:
    def __init__(self): self.stop, self.gotowe, self.dopiski, self.najpierw_slowa = threading.Event(), threading.Event(), [], False


if __name__ == "__main__":
    if sys.argv[1] == "--oko":
        (zepsute_oko if json.loads(Path(os.environ["SWIAT"]).read_text()).get("zepsute_oko") else udawane_oko)(*sys.argv[2:])
    else:
        udawany_nadzor(sys.argv[2])

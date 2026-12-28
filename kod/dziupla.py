"""To, co użytkownik klika w notchu, po stronie Pythona: suwaki, cofanie, plany i agenci pod skrzydłami. Jak to wygląda, wie notch/dziupla.swift.

Cofanie jest jedno dla wszystkiego: kto robi coś, co da się odwrócić, oddaje zdanie i funkcję, która to odwraca, a notch przez kilka sekund trzyma
przycisk. Najpierw się dzieje, potem można się rozmyślić, więc nic nie czeka na odpowiedź.
"""

import math
import multiprocessing as mp
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

import jezyk
import pory
import ustawienia as ustawienia_mod
from jezyk import DNI, t, wg
from wyspa import sierotki

COFKA_S = 5.0
CZEKA_S = 40.0      # notch pokazuje cofki po kolei i odsyła każdą; gdy milczy tak długo, już go nie ma


def kiedy_krotko(r: "pory.Rzecz", teraz: datetime) -> str:
    """„jutro 9:00”, „codziennie 8:00”, „pn-pt 8:00”, „co 45 min”: tyle mieści się w wierszu ustawień."""
    p, d, godzina = r.pora, r.termin, jezyk.godzina(r.termin)
    if not p.powtarzana:
        za = (d.date() - teraz.date()).days
        bliskie = wg(pl=("dziś", "jutro", "pojutrze"), en=("today", "tomorrow"), es=("hoy", "mañana", "pasado mañana"))
        return f"{bliskie[za] if 0 <= za < len(bliskie) else f'{DNI[d.weekday()]} {jezyk.data(d)}'} {godzina}"
    if not p.dni:
        return p.rytm() if p.jednostka == "min" else f"{p.rytm()} {godzina}"
    if len(p.dni) == 7:
        return f"{wg(pl='codziennie', en='every day', es='todos los días')} {godzina}"
    if len(p.dni) > 2 and p.dni == tuple(range(p.dni[0], p.dni[-1] + 1)):
        return f"{DNI[p.dni[0]]}-{DNI[p.dni[-1]]} {godzina}"
    return f"{', '.join(DNI[d] for d in p.dni)} {godzina}"


def nazwa_rzeczy(r: "pory.Rzecz") -> str:
    return r.nazwa or r.krotko().rstrip(".")


class Dziupla:
    def __init__(self, sowa, plik: Path | None = None):
        self.sowa = sowa
        self.u = ustawienia_mod.Ustawienia(plik)
        # próg, ile razy ponad szum, cierpliwość: ucho to osobny proces i czyta je na bieżąco, bez blokady
        self.strojenie = mp.Array("d", 3, lock=False)
        self.nastroj()
        self.zamek = threading.Lock()
        self.numer = 0
        self.cofki: dict[int, tuple[Callable, Callable | None, str]] = {}

    # ---- ustawienia ----
    def nastroj(self):
        self.strojenie[:] = [self.u.prog, self.u.nad_szumem, self.u.cierpliwosc]

    def ustaw(self, co: str, v):
        s = self.sowa
        if co == "wiesci" and isinstance(v, bool):   # ten wyłącznik miał już swój plik i swoje zdanie („nie mów mi o sesjach”)
            s.sesje.wlacz(v)
            return
        if co == "pytania":   # suwak „Ostrożność”: pierwsze położenie to tryb auto
            if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1:
                krok = round(v * 3)
                self.ustaw(*(("auto", True) if krok == 0 else ("ostroznosc", (krok - 1) / 2)))
            return
        if co == "jezyk":
            if v in jezyk.JEZYKI and v != (jezyk.zapisany() or jezyk.J):
                if jezyk.zapisz(v):
                    print(f"  (ustawienie: język = {v})")
                    s.zmien_jezyk(v)
                else:   # po wstaniu od nowa mówiłaby dalej po staremu
                    s.odpowiedz(t("Nie udało mi się zapisać języka, więc zostaje jak było."))
                self.pokaz_ustawienia()
            return
        if not self.u.ustaw(co, v):
            return
        if co in ("sluch", "cierpliwosc"):
            self.nastroj()
        if co == "widzi" and not v:
            s.widzi.zapomnij()   # podgląd zamknie się sam za pół sekundy, a notatki mają zniknąć od razu
        print(f"  (ustawienie: {co} = {v})")

    def pokaz_ustawienia(self):
        lista = self.sowa.pory
        teraz = lista.teraz()
        with lista.zamek:
            rzeczy = sorted(lista.rzeczy, key=lambda r: r.termin.timestamp())[:5]
            plany = [{"nr": r.numer, "kiedy": kiedy_krotko(r, teraz), "co": nazwa_rzeczy(r), "blisko": round(math.exp(-max(0.0, pory.ile_s(teraz, r.termin)) / 43200), 3)} for r in rzeczy]
        self.sowa.pokaz("ustawienia", **self.u.d | {"pytania": round(self.u.pytania, 3), "ostroznosc": self.u.ostroznosc / 2 if self.u["auto"] else self.u["ostroznosc"], "wiesci": self.sowa.sesje.wlaczone, "patrzy": self.sowa.widzi.patrzy, "plany": plany, "jezyk": jezyk.zapisany() or jezyk.J})

    # ---- cofanie ----
    def cofnij(self, tekst: str, funkcja: Callable, po: Callable | None = None, opis: str = "", **dane) -> int | None:
        """tekst mówi, co się stało, funkcja to odwraca, po domyka rzecz, gdy nikt się nie rozmyślił. opis: co cofnął, dla modelu."""
        if self.sowa.wyspa is None and not getattr(self.sowa, "udaje_wyspe", False):   # nie ma gdzie kliknąć
            if po:
                po()
            return None
        with self.zamek:
            self.numer += 1
            nr = self.numer
            self.cofki[nr] = (funkcja, po, opis)
        self.sowa.pokaz("cofnij", nr=nr, tekst=sierotki(tekst), ile=dane.pop("ile", COFKA_S), **dane)
        if po:
            threading.Timer(CZEKA_S, self.rozstrzygnij, args=(nr, False)).start()
        return nr

    def rozstrzygnij(self, nr: int, cofa: bool):
        with self.zamek:
            wpis = self.cofki.pop(nr, None)
        if wpis is None:
            return
        funkcja, po, opis = wpis
        try:
            if not cofa:
                if po:
                    po()
                return
            funkcja()
        except Exception as blad:  # noqa: BLE001  (użytkownik widział już „cofnięte”, więc musi się dowiedzieć, że to nieprawda)
            print(f"  (cofanie: {blad!r})")
            if cofa:
                self.sowa.odpowiedz(t("Tego nie udało mi się cofnąć."))
            return
        print(f"  (cofnięte: {opis})")
        if opis:
            with self.sowa.zamek:
                self.sowa.przypis(f"[Program: użytkownik {opis}.]")

    def zapamietane(self, numer: int, tekst: str):
        """Nowy fakt w pamięci: światło wpada Sowie w oko, a przez chwilę da się je jeszcze złapać."""
        self.cofnij(tekst, lambda: self.sowa.dosw.baza.usun_fakt(numer), pamiec=True, opis=f"nie chciał, żebyś zapamiętała „{tekst}”: już tego nie pamiętasz, nie zapisuj tego znowu")

    # ---- co kliknięto ----
    def zdarzenie(self, zd: dict):
        s, t, nr = self.sowa, zd.get("t"), zd.get("nr")
        nr = nr if isinstance(nr, int) else 0
        if t == "stop":
            self.stop()
        elif t == "schowaj" and zd.get("co") == "minutnik":   # iks w skrzydłach
            s.widgety.po_minutniku(nr)
        elif t == "schowaj":
            if zd.get("co") != "widget":
                s.widgety.dluga = False
            elif not s.widgety.zniknal(nr):
                return
            s.zajete_do = 0.0
        elif t == "zgoda":
            s.zgoda_klikiem(zd.get("tak") is True)
        elif t in ("cofnij", "zapamietane", "przepadlo"):
            threading.Thread(target=self.rozstrzygnij, args=(nr, t == "cofnij"), daemon=True).start()
        elif t == "ustaw":
            self.ustaw(str(zd.get("co")), zd.get("v"))
        elif t in ("skrzydla", "panel"):
            self.pokaz_ustawienia()
            s.pokaz_agentow()
        elif t == "plan_usun":
            self.usun_plan(nr)
        elif t in ("agent_stop", "agent_pokaz"):
            agent = s.agenci.agenci.get(nr)
            if (cel := s.czekanie.z_ucha(nr)) is not None:   # to nie agent, tylko coś, na co czeka (czekanie.py)
                if t == "agent_stop":
                    s.dosc_czekania(cel)
            elif (d := s.dyzury.z_ucha(nr)) is not None:     # ani to: strona pilnowana w tle (dyzur.py)
                if t == "agent_stop":
                    s.dyzury.skoncz(d)
                else:
                    s.dyzury.pokaz(d)
            elif agent is not None and t == "agent_stop":
                print(f"  (agent {nr} zatrzymany kliknięciem)")
                s.agenci.zatrzymaj(agent)
            elif agent is not None:
                with s.zamek:
                    s.podglad = [n for n in s.podglad if n != nr] + [nr]
                    s.pokaz_podglad()
        else:
            s.widgety.zdarzenie(zd)

    def stop(self):
        """Iks przy pracy znaczy to samo co „stop”."""
        s, z = self.sowa, self.sowa.jawne
        if s.na_glos.cicho():
            return
        if z is not None:
            s.przerwij(z, "klik w iks")
        elif s.pytanie_agenta is not None:
            s.zgoda_klikiem(False)
        else:
            s.zajete_do = 0.0
            s.pokaz("spoczynek")

    def usun_plan(self, nr: int):
        if (r := self.sowa.pory.odwolaj(nr)) is None:
            self.pokaz_ustawienia()
            return
        print(f"  (odwołane kliknięciem: {r.co})")
        with self.sowa.zamek:
            self.sowa.przypis(f"[Program: użytkownik odwołał rzecz {r.numer}: „{nazwa_rzeczy(r)}” ({kiedy_krotko(r, self.sowa.pory.teraz())}).]")
        self.odwolane(r)

    def odwolane(self, r: "pory.Rzecz"):
        """Odwołana kliknięciem albo słowem: przez chwilę można ją jeszcze przywrócić, pod tym samym numerem."""
        def wroc():
            if not self.sowa.pory.przywroc(r):
                raise pory.ZlaPora("Ta pora już minęła.")
            self.pokaz_ustawienia()
        self.cofnij(t("Odwołane: {co}", co=nazwa_rzeczy(r)), wroc, potem=t("Zostaje w planie."), opis=f"cofnął odwołanie „{nazwa_rzeczy(r)}”: zostaje w planie")

    def zapisane(self, r: "pory.Rzecz"):
        """Nowa rzecz na później."""
        self.cofnij(f"{nazwa_rzeczy(r)}, {kiedy_krotko(r, self.sowa.pory.teraz())}", lambda: self.sowa.pory.odwolaj(r.numer), potem=t("Nie ma tego w planie."),
                    opis=f"cofnął zaplanowanie „{nazwa_rzeczy(r)}”: nic się nie zrobi")


def cytat_wyslania(tekst: str) -> str:
    """Treść, która zaraz pójdzie w świat, do dymku przy pytaniu. Bez haseł. Z długiej widać początek i koniec, a także to, ile brakuje:
    zgoda na coś, co ucięte po cichu, nie jest zgodą na całość."""
    import tajemnice
    tresc = tajemnice.ukryj(" ".join(tekst.split()))
    return tresc if len(tresc) <= 400 else f"{tresc[:240]} {t('(…tu jeszcze {ile} znaków…)', ile=len(tresc) - 340)} {tresc[-100:]}"


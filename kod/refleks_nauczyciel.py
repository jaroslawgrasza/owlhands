"""Nauczyciel szybkiego oka: rozumie słowa, ale jedna klatka zajmuje mu ok. 0,3 s, więc nie patrzy sam, tylko uczy i sprawdza.

Opisuje kilka klatek (Grounding DINO, Apache 2.0), uczy na nich mikrosieć i co kilka sekund porównuje ją ze sobą na nowej klatce. Z tego porównania bierze się jakość, czyli to,
na ile wolno wierzyć temu, co widzi oko. Gdy gra zmieni wygląd i jakość spadnie, uczy od nowa z nowych klatek. Gdy czegoś nie znajduje albo nauka nie pomaga, bo sam się myli,
prosi Claude'a: ten zaznacza rzecz na jednej klatce i podaje lepsze opisy, a nauczyciel sprawdza na niej, który z nich rozumie. Gdy żadnego, uczy tylko z tego, co zaznaczył Claude.

    refleks_nauczyciel.py MODEL KATALOG   (wejście i wyjście: linie JSON)
"""
import contextlib
import copy
import json
import os
import queue
import sys
import threading
import time

import cv2
import numpy as np
import torch
from PIL import Image

import refleks_siec as siec
from refleks_pamiec_obrazu import Pamiec
from refleks_slad import wspolne

PROG, PEWNY = 0.30, 0.45                 # od tylu nauczyciel wierzy sobie i od tylu wierzy sobie bardziej niż gotowej sieci
WAHA_SIE, NIE_WIE = 0.12, 0.65           # od tylu w ogóle coś zauważa; od takiej części progu miejsce jest dla nauki „nie wiadomo” zamiast „tło”
PROGI = (0.30, 0.25, 0.20, 0.35, 0.40)   # przy jednych słowach mówi ciszej, przy innych głośniej: próg dla każdej rzeczy wychodzi z porównania z Claude'em
NA_START, NAJWIECEJ, NA_TRUDNYCH = 4, 24, 4      # z tylu klatek uczy pierwszy raz, tyle pamięta i po tylu trudnych douczy sieć, która poza nimi działa
UCZY_S, DOUCZA_S = 6.0, 5.0
CO_S, SPRAWDZA_CO_S = 0.12, 3.0          # przerwa między klatkami do nauki i między sprawdzeniami, gdy wszystko gra
DOBRA = 0.93                             # od takiej zgodności na trzech klatkach z rzędu mikrosieć już się nie douczy
ZLA = 0.55                               # poniżej takiej zgodności mikrosieć uczy się od nowa, z najnowszych klatek
PROSI_CO_S, PROSI_RAZY = 2.0, 6          # tak często i tyle razy woła Claude'a do jednej rzeczy
CIASNO = 0.75                            # od takiej wspólnej części ramka jest dość ciasna
ZEBATA = 0.85                            # poniżej takiej zgodności próbuje pomijać w nauce te piksele ramki, które wyglądają jak tło
ROZUMIE = 0.65                           # od takiej zgodności z Claude'em nauczyciel rozumie opis


def mow(**d):
    sys.stdout.write(json.dumps(d, ensure_ascii=False) + "\n")
    sys.stdout.flush()


class Slowa:
    """Grounding DINO: z opisu po angielsku robi ramki."""

    def __init__(self, model: str):
        from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor
        self.pr = AutoProcessor.from_pretrained(model)
        self.m = AutoModelForZeroShotObjectDetection.from_pretrained(model).to(siec.GPU).eval()
        self.kropka = self.pr.tokenizer.convert_tokens_to_ids(".")

    @torch.no_grad()
    def opisz(self, obraz: np.ndarray, opisy: list[str], prog: float = PROG) -> np.ndarray:
        """x0, y0, x1, y1, wynik, który opis. W opisie po przecinku mogą być synonimy."""
        czesci = [(i, s.strip().lower().replace(".", " ")) for i, o in enumerate(opisy) for s in o.split(",") if s.strip()]
        we = self.pr(images=Image.fromarray(cv2.cvtColor(obraz, cv2.COLOR_BGR2RGB)), text=" ".join(s + "." for _, s in czesci), return_tensors="pt").to(siec.GPU)
        o = self.m(**we)
        p, r, (h, w) = o.logits.sigmoid()[0].cpu().numpy(), o.pred_boxes[0].cpu().numpy(), obraz.shape[:2]
        od, zakresy = 1, []
        for i, t in enumerate(we.input_ids[0].tolist()):
            if t == self.kropka:
                zakresy.append((od, i))
                od = i + 1
        wyniki = np.stack([p[:, a:max(b, a + 1)].max(1) for a, b in zakresy[:len(czesci)]], 1)
        ktory, ile = wyniki.argmax(1), wyniki.max(1)
        z = ile > prog
        r = np.c_[(r[z, 0] - r[z, 2] / 2) * w, (r[z, 1] - r[z, 3] / 2) * h, (r[z, 0] + r[z, 2] / 2) * w, (r[z, 1] + r[z, 3] / 2) * h, ile[z], [czesci[min(k, len(czesci) - 1)][0] for k in ktory[z]]].reshape(-1, 6)
        zostaja = []
        for q in r[np.argsort(-r[:, 4])]:
            pole = (q[2] - q[0]) * (q[3] - q[1])
            # ramka na całe okno to nie rzecz, tylko „jakaś gra”, a ramka z inną, pewniejszą w środku to kilka rzeczy naraz
            if pole < 0.7 * w * h and not any(wspolne(q[None, :4], k[None, :4])[0, 0] > 0.6 or q[5] == k[5] and w_srodku(k, q) > 0.85 for k in zostaja):
                zostaja.append(q)
        return np.array(zostaja, np.float32).reshape(-1, 6)


def pewne(r: np.ndarray) -> np.ndarray:
    return r[r[:, 4] >= PROG]


def w_srodku(k: np.ndarray, q: np.ndarray) -> float:
    """Jaka część ramki k leży w ramce q."""
    return max(0.0, min(k[2], q[2]) - max(k[0], q[0])) * max(0.0, min(k[3], q[3]) - max(k[1], q[1])) / max(1.0, (k[2] - k[0]) * (k[3] - k[1]))


def bez_brzegu(r: np.ndarray, szer: int, najszersza: float) -> np.ndarray:
    """Bez kawałków rzeczy, która dopiero wjeżdża z boku albo już wyjeżdża: po nich nie widać, czy opis jest dobry."""
    return r[~(((r[:, 0] <= 3) | (r[:, 2] >= szer - 3)) & (r[:, 2] - r[:, 0] < 0.6 * najszersza))]


def zgodnosc(oko: np.ndarray, wzor: np.ndarray) -> float | None:
    """F1 między tym, co widzi oko, a tym, co wskazał nauczyciel; None, gdy żadne nic nie widzi. Ramka trafiona, ale za luźna, liczy się tylko w części: ptak rozbija się o prawdziwy brzeg, a nie o zgrubny."""
    if not len(oko) and not len(wzor):
        return None
    if not len(oko) or not len(wzor):
        return 0.0
    w = wspolne(oko, wzor)
    ile = 0.0
    while w.size and w.max() > 0.4:
        i, j = np.unravel_index(w.argmax(), w.shape)
        ile += min(1.0, float(w[i, j]) / CIASNO)
        w[i], w[:, j] = 0, 0
    return 2 * ile / (len(oko) + len(wzor))


class Rzecz:
    def __init__(self, nazwa: str, opis: str):
        self.nazwa, self.opis, self.coco = nazwa, opis, siec.z_coco(opis)
        self.uczy = opis                       # tak mówi o niej nauczycielowi: Claude mógł znaleźć lepsze słowa
        self.prog, self.najwieksza = PROG, 0.0
        self.zebata, self.probowana = False, False     # rzecz o postrzępionych brzegach: pomaga jej to, co innym szkodzi, więc rozstrzyga pomiar, i to raz
        self.wzory: list[tuple] = []           # klatki, na których zaznaczył ją Claude, i to, co przy różnych słowach widział na nich nauczyciel
        self.wzorcowa, self.sprawdzony = False, False      # czy na którejś było ją widać całą i czy opis zgodził się już na dwóch
        self.slabych, self.sam = 0, False      # ile razy z rzędu nauka nie pomogła; sam: nauczyciel jej nie rozumie wcale, więc uczy tylko to, co zaznaczył Claude
        self.jak = "gotowa" if self.coco else "mikro"
        self.jakosc, self.prob, self.nie_widac, self.prosil_o, self.prosil = None, 0, 0, 0.0, 0
        self.slepa, self.widziala = 0, False   # ile razy nauczyciel był pewny, że rzecz tu jest, a gotowa sieć nie widziała żadnej, i czy choć raz ją widziała

    def oceniona(self, z: float):
        self.jakosc = z if self.jakosc is None else 0.6 * self.jakosc + 0.4 * z
        self.prob += 1


class Nauczyciel:
    def __init__(self, model: str, katalog: str):
        self.model, self.katalog, self.slowa = model, katalog, None
        self.z = queue.Queue()
        self.wyniki: dict[int, dict] = {}
        self.przyszly, self.spi = threading.Event(), False
        self.zeruj()

    def zeruj(self):
        self.rzeczy: list[Rzecz] = []
        self.pamiec, self.okno, self.wersja = None, None, getattr(self, "wersja", 0) + 1
        self.klatki: list[list] = []         # [obraz, ramki] do nauki
        self.od_claude: list[tuple] = []
        self.siec, self.nauczona_z, self.ostatnia, self.sprawdzil_o = None, 0, None, 0.0
        self.trudne: list[np.ndarray] = []   # klatki, na których oko się wahało, jeszcze nieopisane
        self.trudnych = 0                    # i ile opisanych czeka na naukę
        self.czeka_klatek: dict[int, np.ndarray] = {}

    def sluchaj(self):
        for l in sys.stdin:
            d = json.loads(l)
            if d["t"] == "wynik":            # od szybkiego oka: co widziało na tej klatce
                self.wyniki[d["klatka"]] = d["rzeczy"]
                self.przyszly.set()
            else:
                self.z.put(d)
        self.z.put(None)

    def petla(self):
        threading.Thread(target=self.sluchaj, daemon=True).start()
        self.slowa = Slowa(self.model)
        self.slowa.opisz(np.zeros((256, 256, 3), np.uint8), ["thing"])
        mow(t="nauczyciel gotowy")
        while True:
            try:
                while True:
                    d = self.z.get(timeout=0.0 if self.pracuje() else 0.2)
                    if d is None:
                        return
                    try:
                        self.odbierz(d)
                    except (ValueError, OSError, RuntimeError, KeyError, cv2.error) as b:
                        mow(t="uwaga", tekst=f"nauczyciel: {type(b).__name__}: {b}"[:300])
            except queue.Empty:
                pass
            if self.pracuje():
                try:
                    self.krok()
                except (ValueError, OSError, RuntimeError, cv2.error) as b:      # okno mogło właśnie zniknąć: szybkie oko i tak o tym powie
                    mow(t="uwaga", tekst=f"nauczyciel: {type(b).__name__}: {b}"[:300])
                    time.sleep(0.5)

    def pracuje(self) -> bool:
        return bool(self.rzeczy and self.pamiec and not self.spi)

    def odbierz(self, d: dict):
        if d["t"] == "patrz":
            try:
                self.pamiec = Pamiec(d["plik"], d["W"], d["H"])
            except (OSError, ValueError):        # zanim nauczyciel tu doszedł, patrzymy już gdzie indziej: następne „patrz” jest w kolejce
                self.pamiec = None
        elif d["t"] == "szukaj":
            self.spi = False
            stare = {(r.nazwa, r.opis): r for r in self.rzeczy}
            nowe = [stare.get((n, o)) or Rzecz(n, o) for n, o in d["co"].items()]
            if [(r.nazwa, r.opis) for r in nowe] != [(r.nazwa, r.opis) for r in self.rzeczy] or d.get("okno") != self.okno:
                p, znane = self.pamiec, d.get("siec")
                self.zeruj()
                self.pamiec, self.rzeczy, self.okno = p, nowe, d.get("okno")
                if znane:
                    with contextlib.suppress(Exception):       # z zeszłego razu: oko patrzy od pierwszej klatki, a nauczyciel tylko sprawdza
                        n, moje = siec.nauka(znane), {r.nazwa: r for r in nowe}
                        s = siec.Mikro(len(n["nazwy"]))
                        s.load_state_dict(torch.load(znane, map_location="cpu", weights_only=True))
                        if [r.nazwa for r in nowe if r.nazwa in n["nazwy"]] == n["nazwy"]:
                            for x in n["nazwy"]:
                                r, (r_uczy, r_prog) = moje[x], n["opisy"][x]
                                r.jak, r.uczy, r.prog, r.sam, r.wzorcowa, r.zebata, r.probowana = "mikro", r_uczy, r_prog, x in n["sam"], True, x in n["zebate"], True
                            self.siec = s.to(siec.GPU)
        elif d["t"] == "ramki" and (o := self.czeka_klatek.get(d["klatka"])) is not None:
            i = next((i for i, r in enumerate(self.rzeczy) if r.nazwa == d["nazwa"]), None)
            if i is not None and d.get("ramki"):
                self.od_claude.append((o, i, np.array([[*r[:4], 0.9, i] for r in d["ramki"]], np.float32), [str(s) for s in d.get("opisy") or []]))
        elif d["t"] == "trudna":             # szybkie oko waha się na tej klatce: z takich uczy się najwięcej
            with contextlib.suppress(OSError):
                o = np.load(d["plik"])
                os.unlink(d["plik"])
                if self.siec is not None and self.klatki and o.shape == self.klatki[0][0].shape:
                    self.trudne.append(o)
        elif d["t"] in ("spij", "wstan"):
            self.spi = d["t"] == "spij"

    # ---- jedna klatka ----
    def mikro(self) -> list[Rzecz]:
        return [r for r in self.rzeczy if r.jak == "mikro"]

    def klatka(self):
        k = self.pamiec.klatka()
        if k is None:
            return None
        x0, y0, x1, y1 = self.okno or (0, 0, self.pamiec.W, self.pamiec.H)
        return k[0], k[2][y0:y1, x0:x1].copy()

    def krok(self):
        k = self.klatka()
        if k is None:
            time.sleep(0.05)
            return
        nr, obraz = k
        if self.trudne:
            o = self.trudne.pop(0)
            if len(pewne(r := self.opisz(o))) and not self.sam():
                self.klatki, self.trudnych = [*self.klatki, [o, r]][-NAJWIECEJ:], self.trudnych + 1
                self.ucz_moze()
            return
        mala = cv2.resize(cv2.cvtColor(obraz, cv2.COLOR_BGR2GRAY), (96, 72), interpolation=cv2.INTER_AREA)
        stoi = self.ostatnia is not None and cv2.absdiff(mala, self.ostatnia).max() < 12
        uczy_sie = any(r.jak == "mikro" for r in self.rzeczy) and (self.siec is None or len(self.klatki) < 2 * NA_START)
        if stoi and self.sprawdzil_o or not uczy_sie and time.time() - self.sprawdzil_o < SPRAWDZA_CO_S:
            time.sleep(0.05)
            return
        wszystkie = self.opisz(obraz)
        ramki = pewne(wszystkie)
        self.ostatnia, self.sprawdzil_o = mala, time.time()
        self.popros(nr, obraz, ramki)
        if self.siec is None:
            mow(t="ramki", klatka=nr, rzeczy={r.nazwa: ramki[ramki[:, 5] == i, :5].round(1).tolist() for i, r in enumerate(self.rzeczy)})     # zanim mikrosieć się nauczy, oko ma chociaż to
        self.sprawdz(nr, ramki)
        if len(ramki) and not self.sam():    # na klatce bez Claude'a brakowałoby rzeczy, której nauczyciel nie rozumie, a sieć uczyłaby się, że to tło
            self.klatki = [*self.klatki, [obraz, wszystkie]][-NAJWIECEJ:]
        while self.od_claude:
            self.przyjmij(*self.od_claude.pop(0))
        self.ucz_moze()

    def sam(self) -> bool:
        return any(r.sam for r in self.rzeczy)

    def opisy(self) -> list[str]:
        return [r.uczy for r in self.rzeczy]

    def opisz(self, obraz: np.ndarray) -> np.ndarray:
        """Także to, czego nauczyciel nie jest pewny (pewne() zostawia resztę)."""
        r = self.slowa.opisz(obraz, self.opisy(), WAHA_SIE)
        r[:, 4] = np.minimum(1.0, r[:, 4] * np.array([PROG / q.prog for q in self.rzeczy], np.float32)[r[:, 5].astype(int)])
        r = r[~np.isin(r[:, 5], [i for i, q in enumerate(self.rzeczy) if q.sam])]
        tak, moze = r[r[:, 4] >= PROG], r[(r[:, 4] < PROG) & (r[:, 4] >= NIE_WIE * PROG)]
        for i, q in enumerate(self.rzeczy):
            for x in tak[tak[:, 5] == i]:
                q.najwieksza = max(q.najwieksza, float((x[2] - x[0]) * (x[3] - x[1])))
        # Niepewna ramka na tle obok pewnej rzeczy uczyłaby sieć, że rzecz się rozlewa: po takiej nauce skały puchły na pół ekranu
        moze = [x for x in moze if (x[2] - x[0]) * (x[3] - x[1]) <= 1.5 * self.rzeczy[int(x[5])].najwieksza and not any(w_srodku(x, k) > 0.1 or w_srodku(k, x) > 0.1 for k in tak)]
        return np.concatenate([tak, np.array(moze, np.float32).reshape(-1, 6)])

    def przyjmij(self, o: np.ndarray, i: int, wzor: np.ndarray, opisy: list[str]):
        """Claude zaznaczył rzecz na jednej klatce i podał inne słowa. Zostają te, przy których nauczyciel widzi to samo co on, a dawne klatki opisuje od nowa."""
        rz, oceny = self.rzeczy[i], {}
        if rz.sam and self.siec is not None:       # tu nie ma nauczyciela, z którym można się porównać, więc jakość to zgodność z Claude'em na klatce, której sieć jeszcze nie widziała
            rz.oceniona(zgodnosc(self.siec.widz(o)[self.mikro().index(rz)], wzor) or 0.0)
        rz.wzory = [*rz.wzory, (o, wzor, {})][-3:]
        cala = [bool(((w[:, 0] > 3) & (w[:, 2] < x.shape[1] - 3)).any()) for x, w, _ in rz.wzory]
        najszersza = max(float((w[:, 2] - w[:, 0]).max()) for _, w, _ in rz.wzory)
        for s in dict.fromkeys([rz.uczy, *opisy]):
            for ob, _, widzial in rz.wzory:
                if s not in widzial:
                    w = self.slowa.opisz(ob, [s if q is rz else q.uczy for q in self.rzeczy], WAHA_SIE)
                    widzial[s] = w[w[:, 5] == i]
            for prog in PROGI:
                czastkowe = []
                for ob, wz, widzial in rz.wzory:
                    w = widzial[s][widzial[s][:, 4] >= prog]
                    w, wz = bez_brzegu(w, ob.shape[1], najszersza), bez_brzegu(wz, ob.shape[1], najszersza)
                    if (z := zgodnosc(w, wz)) is not None:
                        czastkowe.append(z + 0.1 * (float(w[:, 4].mean()) if len(w) else 0.0))      # przy równej zgodności lepszy jest opis, którego nauczyciel jest pewniejszy
                oceny[s, prog] = sum(czastkowe) / len(czastkowe) if czastkowe else 0.0
        s, prog = max(oceny, key=oceny.get)
        rozumie = oceny[s, prog] >= ROZUMIE
        rz.wzorcowa, rz.sprawdzony = rz.wzorcowa or any(cala), rozumie and sum(cala) >= 2
        wie_ze_nie = not rozumie and sum(cala) >= 2                  # z jednej klatki jeszcze nic nie wynika: rzecz mogła dopiero wjeżdżać
        najlepsze = {x: round(min(1.0, max(oceny[x, p] for p in PROGI)), 2) for x, _ in oceny}
        if rozumie or wie_ze_nie:
            mow(t="slowa", nazwa=rz.nazwa, oceny=najlepsze, prog=prog, sam=wie_ze_nie)
        if rozumie and (rz.sam or (s, prog) != (rz.uczy, rz.prog)):
            rz.uczy, rz.prog, rz.sam, rz.slabych, self.nauczona_z = s, prog, False, 0, 0
            self.klatki = [[x, self.opisz(x)] for x, _ in self.klatki[-NA_START * 2:]]
        elif wie_ze_nie and not rz.sam:
            rz.sam, rz.slabych, self.nauczona_z = True, 0, 0
            self.klatki = [[x, self._z_claude(x, i, w)] for x, w, _ in rz.wzory[:-1]]
        self.klatki = [*self.klatki, [o, self._z_claude(o, i, wzor)]][-NAJWIECEJ:]

    def _z_claude(self, o: np.ndarray, i: int, wzor: np.ndarray) -> np.ndarray:
        reszta = self.opisz(o)
        return np.concatenate([reszta[reszta[:, 5] != i], wzor])

    def popros(self, nr: int, obraz: np.ndarray, ramki: np.ndarray):
        for i, r in enumerate(self.rzeczy):
            r.nie_widac = 0 if (ramki[:, 5] == i).any() else r.nie_widac + 1
            widac = bool(((ramki[:, 5] == i) & (ramki[:, 0] > 3) & (ramki[:, 2] < obraz.shape[1] - 3)).any())
            # pierwszy raz od razu, gdy rzecz wjedzie cała: od dobrego opisu zależy wszystko, czego nauczy się sieć
            if (r.nie_widac >= 3 or r.slabych >= 2 and not r.sprawdzony or r.jak == "mikro" and not r.wzorcowa and widac) and r.prosil < PROSI_RAZY and time.time() - r.prosil_o > PROSI_CO_S * 2 ** max(0, r.prosil - 3):
                r.prosil_o, r.prosil = time.time(), r.prosil + 1
                self.czeka_klatek = dict([*self.czeka_klatek.items(), (nr, obraz)][-8:])
                ok, jpg = cv2.imencode(".jpg", obraz, [cv2.IMWRITE_JPEG_QUALITY, 88])
                plik = f"{self.katalog}/pomoz-{nr}-{i}.jpg"
                with open(plik, "wb") as f:
                    f.write(jpg.tobytes())
                mow(t="pomoz", nazwa=r.nazwa, opis=r.opis, klatka=nr, plik=plik)

    def sprawdz(self, nr: int, ramki: np.ndarray):
        """Pyta szybkie oko, co widziało na tej samej klatce."""
        self.przyszly.clear()
        mow(t="co widzisz", klatka=nr)
        koniec = time.time() + 0.5
        while nr not in self.wyniki and time.time() < koniec:
            self.przyszly.wait(0.05)
            self.przyszly.clear()
        widzi = self.wyniki.pop(nr, None)
        self.wyniki.clear()
        if widzi is None:
            return
        for i, r in enumerate(self.rzeczy):
            if r.nazwa not in widzi or r.sam or r.jak == "mikro" and self.siec is None:
                continue
            z = zgodnosc(np.array(widzi[r.nazwa], np.float32).reshape(-1, 5), ramki[ramki[:, 5] == i])
            if z is not None:
                r.oceniona(z)
            r.widziala = r.widziala or bool(widzi[r.nazwa])
            r.slepa += not widzi[r.nazwa] and bool((ramki[ramki[:, 5] == i, 4] > PEWNY).any())
        for r in self.rzeczy:
            # Samo nie wystarcza, że się nie zgadzają: w nocy gotowa sieć widzi auta lepiej niż nauczyciel, i zamiana zgubiła 9 z 13. Ale rysunkowy ptak z gry nie jest dla niej ptakiem wcale
            if r.jak == "gotowa" and not r.widziala and r.slepa >= 4:
                r.jak, r.jakosc, r.prob, self.siec, self.nauczona_z = "mikro", None, 0, None, 0
        self.stan()

    def stan(self, uczy: bool = False):
        mow(t="stan", uczy=uczy, rzeczy={r.nazwa: [r.jak, None if r.jakosc is None else round(r.jakosc, 2), r.prob, r.nie_widac] for r in self.rzeczy})

    def ucz_moze(self):
        m = self.mikro()
        if not m or len(self.klatki) < (1 if self.sam() else NA_START):
            return
        slabe = [r for r in m if r.jakosc is not None and r.prob >= (1 if r.sam else 2) and r.jakosc < ZLA]
        slaba = bool(slabe)
        dobra = all(r.jakosc is not None and r.prob >= 3 and r.jakosc >= DOBRA for r in m)     # działa: nauka zabierałaby tylko czas i prąd
        if self.siec is not None and not slaba and self.trudnych < NA_TRUDNYCH and (dobra or len(self.klatki) < 2 * self.nauczona_z or self.nauczona_z >= 3 * NA_START):
            return
        numery = [self.rzeczy.index(r) for r in m]
        def przepisz(r):
            r = r[np.isin(r[:, 5], numery)].copy()      # razem z tym, czego nauczyciel nie jest pewny: to dla sieci „nie wiadomo”
            r[:, 5] = [numery.index(int(v)) for v in r[:, 5]]
            return r
        klatki = self.klatki[-NA_START * 2:] if slaba and not self.sam() else self.klatki
        for r in m:                          # raz to jeszcze nic: gra mogła zmienić wygląd. Dwa razy z rzędu znaczy, że myli się nauczyciel, i wtedy pyta Claude'a (popros)
            r.slabych = r.slabych + 1 if r in slabe else 0 if r.jakosc is not None and r.jakosc >= ZLA else r.slabych
        self.stan(uczy=True)
        wersja = self.wersja
        opisane = [przepisz(r) for _, r in klatki]
        stara, probuje = copy.deepcopy(self.siec), []
        if stara is not None:
            probuje = [r for i, r in enumerate(m) if not r.probowana and self.ocen(stara, klatki, opisane, i) < ZEBATA]
            for r in probuje:
                r.zebata = r.probowana = True
        zebate = [i for i, r in enumerate(m) if r.zebata]
        self.siec, blad = siec.ucz([o for o, _ in klatki], [siec.maska(o.shape, r, PROG, o, zebate) for (o, _), r in zip(klatki, opisane)], len(m), DOUCZA_S if self.siec else UCZY_S, self.siec, przerwij=lambda: not self.z.empty() and self.z.queue[0] is None,
                                   odbijaj=not any(s in {"left", "right"} for r in m for s in r.opis.lower().split()))      # „left arrow” i „right arrow” to w odbiciu to samo
        self.nauczona_z, self.trudnych = len(self.klatki), 0
        if stara is not None and (nowa := self.ocen(self.siec, klatki, opisane)) + 0.03 < (dawna := self.ocen(stara, klatki, opisane)):      # czasem nauka psuje, a wtedy lepsza jest ta, która już patrzy
            self.siec = stara
            for r in probuje:
                r.zebata = False
            mow(t="gorsza", dawna=round(dawna, 2), nowa=round(nowa, 2))
            self.sprawdzil_o = 0.0
            return
        for r in m:
            r.jakosc, r.prob = None, 0
        plik = f"{self.katalog}/mikro-{wersja}-{time.time_ns()}.pt"
        torch.save({k: v.cpu() for k, v in self.siec.state_dict().items()}, plik)
        self.siec.zapisz(plik, *klatki[0][0].shape[:2], siec.najmniejsze([(o.shape[:2], pewne(r)) for (o, _), r in zip(klatki, opisane)], len(m)),
                         {"nazwy": [r.nazwa for r in m], "opisy": {r.nazwa: [r.uczy, r.prog] for r in m}, "sam": [r.nazwa for r in m if r.sam], "zebate": [r.nazwa for r in m if r.zebata]})
        mow(t="siec", plik=plik, nazwy=[r.nazwa for r in m], blad=round(blad, 3), klatek=len(klatki))
        self.sprawdzil_o = 0.0

    def ocen(self, s, klatki: list, opisane: list, ktora: int | None = None) -> float:
        """Średnia zgodność sieci z nauczycielem na ostatnich klatkach: jednej rzeczy albo wszystkich."""
        z = [w for (o, _), r in list(zip(klatki, opisane))[-8:] for i, q in enumerate(s.widz(o)) if ktora in (None, i) and (w := zgodnosc(q, pewne(r[r[:, 5] == i]))) is not None]
        return sum(z) / len(z) if z else 0.0


if __name__ == "__main__":
    Nauczyciel(sys.argv[1], sys.argv[2]).petla()

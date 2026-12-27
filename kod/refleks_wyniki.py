"""Wspólna pamięć, w której szybkie oko zostawia to, co widzi, a program i nadzór to czytają. Bez potoków i bez czekania jednego na drugie."""
import json
import mmap
import struct

POCZATEK, MIEJSC, MIEJSCE = 16384, 16, 32768         # numer ostatniej klatki, stan oka, a potem wyniki 16 ostatnich klatek
NAJWIECEJ = 60                                       # tyle rzeczy jednego rodzaju najwyżej


def zrob(plik: str):
    with open(plik, "wb") as f:
        f.truncate(POCZATEK + MIEJSC * MIEJSCE)


class Zapis:
    def __init__(self, plik: str):
        with open(plik, "r+b") as f:
            self.m = mmap.mmap(f.fileno(), 0)

    def klatka(self, n: int, t: float, rzeczy: dict):
        for ile in (NAJWIECEJ, 20, 5, 0):
            d = json.dumps({"t": t, "r": {k: v[:ile] for k, v in rzeczy.items()}}, separators=(",", ":")).encode()
            if len(d) < MIEJSCE - 16:
                break
        od = POCZATEK + n % MIEJSC * MIEJSCE
        struct.pack_into("Q", self.m, od, 0)          # czytający pozna po zerze, że wynik jest w trakcie pisania
        self.m[od + 16:od + 16 + len(d)] = d
        struct.pack_into("I", self.m, od + 8, len(d))
        struct.pack_into("Q", self.m, od, n)
        struct.pack_into("Q", self.m, 0, n)

    def stan(self, d: dict):
        t = json.dumps(d, separators=(",", ":")).encode()
        if len(t) < POCZATEK - 64:
            struct.pack_into("I", self.m, 8, 0)
            self.m[64:64 + len(t)] = t
            struct.pack_into("I", self.m, 8, len(t))

    def zeruj(self):
        """Nowe okno ma numery klatek od początku: stary wynik nie może udawać świeżego."""
        for i in range(MIEJSC):
            struct.pack_into("Q", self.m, POCZATEK + i * MIEJSCE, 0)
        struct.pack_into("Q", self.m, 0, 0)


class Odczyt:
    def __init__(self, plik: str):
        with open(plik, "rb") as f:
            self.m = mmap.mmap(f.fileno(), 0, prot=mmap.PROT_READ)

    def numer(self) -> int:
        return struct.unpack_from("Q", self.m, 0)[0]

    def klatka(self, n: int) -> tuple[float, dict] | None:
        """(czas klatki, {nazwa: [[nr, x0, y0, x1, y1, vx, vy, pewność, wiek, skąd x, skąd y, była x, była y, od kiedy], ...]})"""
        od = POCZATEK + n % MIEJSC * MIEJSCE
        nr, ile = struct.unpack_from("QI", self.m, od)
        if nr != n or not n or ile > MIEJSCE - 16:
            return None
        d = self.m[od + 16:od + 16 + ile]
        if struct.unpack_from("Q", self.m, od)[0] != n:
            return None
        try:
            d = json.loads(d)
        except ValueError:                            # pisany właśnie teraz
            return None
        return d["t"], d["r"]

    def stan(self) -> dict:
        ile = struct.unpack_from("I", self.m, 8)[0]
        try:
            return json.loads(self.m[64:64 + ile]) if 0 < ile < POCZATEK else {}
        except ValueError:
            return {}

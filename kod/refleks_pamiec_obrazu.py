"""Widok na klatki, które zerka wkłada do wspólnej pamięci. Bez zależności od reszty Owlhands, bo czyta je też szybkie oko z innego środowiska."""
import mmap
import struct

import cv2
import numpy as np


class Pamiec:
    def __init__(self, plik: str, W: int, H: int):
        self.plik, self.W, self.H = plik, W, H
        self.krok = (W * H * 4 + 16383) & ~16383
        with open(plik, "rb") as f:
            self.m = mmap.mmap(f.fileno(), 0, prot=mmap.PROT_READ)

    def numer(self) -> int:
        return struct.unpack_from("Q", self.m, 16)[0]

    def klatka(self, n: int = 0):
        """(numer, kiedy na ekranie, obraz BGR) najnowszej klatki albo tej o numerze n; None, gdy już jej nie ma."""
        n = n or self.numer()
        i = n % struct.unpack_from("I", self.m, 12)[0]
        o = cv2.cvtColor(np.frombuffer(self.m, np.uint8, self.W * self.H * 4, 16384 + i * self.krok).reshape(self.H, self.W, 4), cv2.COLOR_BGRA2BGR)
        nr, kiedy, _ = struct.unpack_from("Qdd", self.m, 64 + i * 64)
        return (n, kiedy, o) if nr == n and n else None

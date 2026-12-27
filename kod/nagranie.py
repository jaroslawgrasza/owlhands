"""Dźwięk, który gra na Macu (film, muzyka, rozmowa, gra, powiadomienie), prosto z systemu przez ScreenCaptureKit.

Mikrofon nie bierze w tym udziału, a głośność i wyciszenie Maca niczego nie zmieniają: nagrywa się to, co wysyłają programy.
Nagranie to zwykły plik na chwilę; kto o nie prosił, ten je kasuje.
"""
import tempfile
import threading
import time
import wave
from pathlib import Path

import CoreMedia
import numpy as np
import objc
import ScreenCaptureKit as SCK
from Foundation import NSObject

from sluch import BrakSluchu

HZ = 24000            # wystarcza mowie i muzyce, a minuta waży niecałe 3 MB
PROG_CISZY = 0.0005   # poniżej tego nic nie gra; zero cyfrowe ma dokładnie 0
CISZA_S = 5.0         # najkrócej tyle ciszy, zanim uznamy, że nic nie gra: pojedynczy odgłos może przyjść po chwili
FOLDER = Path(tempfile.gettempdir()) / "sowa-sluch"
CISZA = "Na Macu nic teraz nie gra."


class _Odbiorca(NSObject, protocols=[objc.protocolNamed("SCStreamOutput")]):
    def stream_didOutputSampleBuffer_ofType_(self, strumien, bufor, rodzaj):
        if rodzaj != SCK.SCStreamOutputTypeAudio:
            return
        blok = CoreMedia.CMSampleBufferGetDataBuffer(bufor)
        if blok is None:
            return
        blad, dane = CoreMedia.CMBlockBufferCopyDataBytes(blok, 0, CoreMedia.CMBlockBufferGetDataLength(blok), None)
        if blad == 0:
            self.probki.append(np.frombuffer(bytes(dane), np.float32))


def _poczekaj(funkcja, limit_s: float = 5.0):
    gotowe, wynik = threading.Event(), []

    def koniec(blad):  # musi nic nie zwracać: wartość z funkcji zwrotnej zamyka cały program
        wynik.append(blad)
        gotowe.set()

    funkcja(koniec)
    if not gotowe.wait(limit_s) or wynik[0] is not None:
        print(f"  (dźwięk: {wynik[0] if wynik else f'ScreenCaptureKit nie odpowiada przez {limit_s:.0f} s'})")
        raise BrakSluchu("Mac nie oddaje dźwięku. Powtórz za chwilę.")


class Strumien:
    """Dźwięk wszystkich programów naraz, na bieżąco w probki."""

    def __init__(self, filtr):
        k = SCK.SCStreamConfiguration.alloc().init()
        k.setCapturesAudio_(True)
        k.setExcludesCurrentProcessAudio_(True)
        k.setSampleRate_(HZ)
        k.setChannelCount_(1)
        k.setWidth_(2)             # obraz jest niepotrzebny, a wyłączyć się go nie da
        k.setHeight_(2)
        k.setMinimumFrameInterval_(CoreMedia.CMTimeMake(1, 1))
        self.odbiorca = _Odbiorca.alloc().init()
        self.odbiorca.probki = self.probki = []
        self.strumien = SCK.SCStream.alloc().initWithFilter_configuration_delegate_(filtr, k, None)
        for rodzaj in (SCK.SCStreamOutputTypeAudio, SCK.SCStreamOutputTypeScreen):  # bez odbiorcy obrazu macOS zasypuje dziennik ostrzeżeniami
            dodane, _ = self.strumien.addStreamOutput_type_sampleHandlerQueue_error_(self.odbiorca, rodzaj, None, None)
            if not dodane:
                raise BrakSluchu("Mac nie oddaje dźwięku. Powtórz za chwilę.")

    def start(self):
        _poczekaj(self.strumien.startCaptureWithCompletionHandler_)

    def zatrzymaj(self):
        self.strumien.stopCaptureWithCompletionHandler_(lambda blad: None)


def nagraj(filtr, sekundy: float, stop: threading.Event, zrodlo=Strumien) -> Path | None:
    """Plik z dokładnie tyloma sekundami tego, co gra. None po „stop”. Ciszy nie zapisuje: nie ma czego słuchać ani wysyłać."""
    s = zrodlo(filtr)
    glosno, policzone, ile = 0.0, 0, 0
    try:
        s.start()
        koniec = time.time() + sekundy + 5
        while ile < sekundy * HZ:
            if stop.wait(0.02):
                return None
            for p in s.probki[policzone:]:
                policzone, ile = policzone + 1, ile + len(p)
                glosno = max(glosno, float(np.abs(p).max(initial=0)))
            if glosno < PROG_CISZY and ile >= min(sekundy, max(CISZA_S, sekundy / 3)) * HZ:
                raise BrakSluchu(CISZA)
            if time.time() > koniec:
                break
    finally:
        s.zatrzymaj()
    if not ile:
        raise BrakSluchu("Mac nie oddaje dźwięku. Powtórz za chwilę.")
    x = np.concatenate(s.probki[:policzone])[:round(sekundy * HZ)]
    x = x * min(0.9 / glosno, 60)  # odtwarzacz bywa ustawiony cicho; Astra ma słyszeć, co w nim leci
    FOLDER.mkdir(mode=0o700, exist_ok=True)
    plik = Path(tempfile.mkstemp(suffix=".wav", dir=FOLDER)[1])  # mkstemp daje prawa tylko właścicielowi
    with wave.open(str(plik), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(HZ)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    return plik

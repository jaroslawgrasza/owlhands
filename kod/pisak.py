"""Pisak Sowy od strony zrzutu: dokąd dokładnie ma sięgnąć znak i gdzie na ekranie jest pusto. Rysuje wyspa.swift.

Model podaje ramkę z dokładnością do kilku pikseli. Przy przycisku tego nie widać, ale zakreślacz przesunięty o cztery punkty
przecina litery. Dlatego ramkę na tekście dociągamy do prawdziwych liter. Tu jest sama geometria na obrazie, bez ekranu i modelu.
"""

import numpy as np
from PIL import Image

RODZAJE = ("obrys", "kolko", "ksztalt", "podkreslenie", "zakreslacz", "strzalka", "trasa", "skreslenie", "numer")
KOLORY = ("bursztyn", "bialy", "czerwony", "zolty", "zielony", "niebieski", "fioletowy")
NA_TEKSCIE = {"podkreslenie", "zakreslacz", "skreslenie", "kolko"}  # te znaki muszą trafić w litery co do punktu
NAJWIECEJ = 6
BEZ_PODPISU_S, Z_PODPISEM_S = 9, 20  # tyle wisi rysunek, jeśli nic go wcześniej nie zmaże
SIATKA = (96, 62)
ZAPAS = 9  # tyle punktów wokół ramki oglądamy przy dociąganiu


def _odcinki(maska: np.ndarray, przerwa: int) -> list[tuple[int, int]]:
    """Ciągi prawdy jako (początek, koniec). Przerwy nie dłuższe niż `przerwa` ich nie dzielą."""
    gdzie = np.flatnonzero(maska)
    if not len(gdzie):
        return []
    ciecia = np.flatnonzero(np.diff(gdzie) > przerwa + 1)
    return list(zip(gdzie[np.r_[0, ciecia + 1]].tolist(), (gdzie[np.r_[ciecia, len(gdzie) - 1]] + 1).tolist()))


def _trafione(odcinki: list[tuple[int, int]], a: float, b: float) -> list[tuple[int, int]]:
    """Odcinki, które w większej części leżą między a i b."""
    return [(p, k) for p, k in odcinki if min(k, b) - max(p, a) >= 0.5 * (k - p)]


def dociagnij(obraz: Image.Image, k: float, poczatek: tuple[float, float],
              ramka: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    """Ramka (x, y, w, h w punktach) dopasowana do liter, które w niej leżą. `obraz` to wycinek ekranu od punktu `poczatek`,
    a `k` mówi, ile ma pikseli na punkt. Na zdjęciu, gradiencie albo gdy wynik byłby podejrzany, oddaje ramkę bez zmian."""
    x, y, w, h = ramka
    pelny = np.asarray(obraz.convert("L"), dtype=np.int16)
    lewo, gora = round((x - ZAPAS - poczatek[0]) * k), round((y - ZAPAS - poczatek[1]) * k)
    prawo, dol = round((x + w + ZAPAS - poczatek[0]) * k), round((y + h + ZAPAS - poczatek[1]) * k)
    lewo, gora = max(0, lewo), max(0, gora)
    g = pelny[gora:dol, lewo:prawo]
    if g.shape[0] < 6 or g.shape[1] < 6:
        return ramka
    odchylenie = np.abs(g - int(np.median(g)))
    if odchylenie.max() < 40:
        return ramka
    litery = odchylenie > max(28, odchylenie.max() * 0.35)
    if litery.mean() > 0.45:
        return ramka
    x0, x1 = (x - poczatek[0]) * k - lewo, (x + w - poczatek[0]) * k - lewo
    y0, y1 = (y - poczatek[1]) * k - gora, (y + h - poczatek[1]) * k - gora
    # Kropka nad „ż” i ogonek „ę” należą do wiersza, chociaż dzieli je od liter wąska przerwa.
    wiersze = _odcinki(litery[:, max(0, int(x0)):max(1, int(x1))].any(axis=1), round(1.5 * k))
    wiersze = [r for r in _trafione(wiersze, y0, y1) if r[1] - r[0] >= 3 * k]
    if not wiersze or wiersze[0][0] == 0 or wiersze[-1][1] == g.shape[0]:
        return ramka
    ny0, ny1 = wiersze[0][0], wiersze[-1][1]
    wysokosc = max(b - a for a, b in wiersze)
    slowa = _trafione(_odcinki(litery[ny0:ny1].any(axis=0), max(1, round(wysokosc * 0.22))), x0, x1)
    if not slowa:
        return ramka
    nx0, nx1 = slowa[0][0], slowa[-1][1]
    # Słowo wychodzi poza to, co oglądamy: zostaje brzeg od modelu, bo prawdziwego nie widać.
    if nx0 == 0:
        nx0 = x0
    if nx1 == g.shape[1]:
        nx1 = x1
    wynik = ((nx0 + lewo) / k + poczatek[0] - 1, (ny0 + gora) / k + poczatek[1] - 1, (nx1 - nx0) / k + 2, (ny1 - ny0) / k + 2)
    return wynik if 0.35 < wynik[2] * wynik[3] / max(1, w * h) < 2.2 else ramka


def gestosc(klatka: Image.Image) -> list[str]:
    """Siatka cyfr 0-9: ile się dzieje w każdym kawałku ekranu. Podpis siada tam, gdzie zera, więc nie zasłania tekstu."""
    kol, wier = SIATKA
    g = np.asarray(klatka.convert("L").resize((kol * 12, wier * 12), Image.LANCZOS), dtype=np.int16)
    krawedzie = np.zeros(g.shape, dtype=bool)
    krawedzie[:, 1:] |= np.abs(np.diff(g, axis=1)) > 9
    krawedzie[1:, :] |= np.abs(np.diff(g, axis=0)) > 9
    ile = krawedzie.reshape(wier, 12, kol, 12).mean(axis=(1, 3))
    return ["".join(map(str, wiersz)) for wiersz in np.clip(ile / 0.22 * 9, 0, 9).astype(int)]


def opis(znak: dict) -> str:
    """Znak w jednym kawałku wiersza dziennika."""
    dodatki = [znak[k] if k == "kolor" else f"„{znak[k]}”" for k in ("kolor", "podpis") if znak.get(k)]
    return znak["rodzaj"] + (f" ({', '.join(dodatki)})" if dodatki else "")

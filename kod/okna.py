"""Układanie okien przez drzewo dostępności macOS, bez klikania.

Model robił to przez menu Okno i przeciąganie: 3-8 tur i 9-24 s na jedno polecenie. Tutaj okno dowolnej aplikacji
dostaje ramkę wprost, a wynik sprawdzamy, czytając ją z powrotem, więc Sowa nie mówi „gotowe”, gdy okno się nie ruszyło.
"""

import subprocess
import time

import hamulec

import AppKit
import ApplicationServices as AX

import monitory
import przod
from dostepnosc import _atrybut, _ramka
from jezyk import t, wg
from monitory import Monitor
from skroty import otwieranie, ta_sama

# układ -> (lewy brzeg, górny brzeg, szerokość, wysokość) jako części wolnego miejsca na ekranie, na którym stoi okno
CZESCI = {
    "wypelnij": (0, 0, 1, 1),
    "lewa_polowa": (0, 0, .5, 1), "prawa_polowa": (.5, 0, .5, 1),
    "gorna_polowa": (0, 0, 1, .5), "dolna_polowa": (0, .5, 1, .5),
}
OPISY = {
    "wypelnij": "wypełnia ekran", "lewa_polowa": "jest na lewej połowie ekranu", "prawa_polowa": "jest na prawej połowie ekranu",
    "gorna_polowa": "jest na górnej połowie ekranu", "dolna_polowa": "jest na dolnej połowie ekranu",
    "pelny_ekran": "jest na pełnym ekranie", "wyjdz_z_pelnego_ekranu": "nie jest już na pełnym ekranie",
    "zminimalizuj": "jest zminimalizowane", "przenies": "jest",
}
UKLADY = tuple(OPISY)
# To samo w menu Okno, które macOS dokłada programom. Identyfikator to nazwa polecenia, więc nie zależy od języka systemu.
POLECENIA = {"wypelnij": "_zoomFill:", "lewa_polowa": "_zoomLeft:", "prawa_polowa": "_zoomRight:", "gorna_polowa": "_zoomTop:", "dolna_polowa": "_zoomBottom:"}
PARY = ({"lewa_polowa", "prawa_polowa"}, {"gorna_polowa", "dolna_polowa"})   # razem zajmują jeden ekran
TOLERANCJA = 24  # punkty: Terminal i podobne zaokrąglają rozmiar do całych wierszy


def czekaj(warunek, limit_s: float) -> bool:
    koniec = time.time() + limit_s
    while time.time() < koniec:
        hamulec.sprawdz()
        if warunek():
            return True
        time.sleep(0.03)
    return bool(warunek())


def obszar(m: Monitor) -> tuple[float, float, float, float]:
    """Wolne miejsce na tym ekranie: bez paska menu i Docka."""
    return monitory.wolne_miejsce(m)


def ekran_okna(pid: int) -> Monitor:
    """Ekran, na którym stoi okno tego programu."""
    w = okno(pid)
    return monitory.okna(_ramka(w) if w is not None else None)


def proces(sciezka: str):
    """Działająca aplikacja z tej ścieżki albo None."""
    for a in AppKit.NSWorkspace.sharedWorkspace().runningApplications():
        if ta_sama(a, sciezka) and not a.isTerminated() and not przod.bez_okna(int(a.processIdentifier())):
            return a
    return None


def okno(pid: int):
    aplikacja = AX.AXUIElementCreateApplication(pid)
    AX.AXUIElementSetMessagingTimeout(aplikacja, 0.5)
    znalezione = _atrybut(aplikacja, "AXFocusedWindow") or _atrybut(aplikacja, "AXMainWindow")
    if znalezione is None:
        znalezione = next(iter(_atrybut(aplikacja, "AXWindows") or []), None)
    return znalezione


def na_pelnym_ekranie(pid: int) -> bool:
    w = okno(pid)
    return w is not None and bool(_atrybut(w, "AXFullScreen"))


def na_wierzch(pid: int, w):
    hamulec.sprawdz()
    AX.AXUIElementPerformAction(w, "AXRaise")
    hamulec.sprawdz()
    AX.AXUIElementSetAttributeValue(AX.AXUIElementCreateApplication(pid), "AXFrontmost", True)


def _ustaw_ramke(w, ramka) -> bool:
    x, y, szer, wys = ramka
    rozmiar = AX.AXValueCreate(AX.kAXValueCGSizeType, (szer, wys))
    miejsce = AX.AXValueCreate(AX.kAXValueCGPointType, (x, y))

    def trafione():
        r = _ramka(w)
        return r is not None and all(abs(a - b) <= TOLERANCJA for a, b in zip(r, ramka))

    # z tym przełącznikiem (drzewo.py włącza go programom na CEF) macOS przesuwa okna animacją i gubi ramkę, więc na czas ustawiania go gasimy
    apl = _atrybut(w, "AXParent")
    animuje = apl is not None and bool(_atrybut(apl, "AXEnhancedUserInterface"))
    if animuje:
        hamulec.sprawdz()
        AX.AXUIElementSetAttributeValue(apl, "AXEnhancedUserInterface", False)
    try:
        # rozmiar dwa razy: macOS przycina okno do ekranu, na którym stoi teraz, więc pierwszy raz może się nie zmieścić
        for atrybut, wartosc in (("AXSize", rozmiar), ("AXPosition", miejsce), ("AXSize", rozmiar)):
            hamulec.sprawdz()
            AX.AXUIElementSetAttributeValue(w, atrybut, wartosc)
        return czekaj(trafione, 0.6)
    finally:
        if animuje:
            hamulec.sprawdz()
            AX.AXUIElementSetAttributeValue(apl, "AXEnhancedUserInterface", True)


def _znajdz_polecenie(element, nazwa: str, glebiej: int = 4):
    for d in _atrybut(element, "AXChildren") or []:
        if _atrybut(d, "AXIdentifier") == nazwa:
            return d
        if glebiej and (z := _znajdz_polecenie(d, nazwa, glebiej - 1)) is not None:
            return z
    return None


def powiedz_systemowi(pid: int, uklad: str) -> bool:
    """macOS pamięta układ, który sam nadał oknu, np. „wypełnij”, i nie wie, że Sowa ustawiła je inaczej. Przy najbliższej zmianie ekranów
    przywraca swój: Safari z połowy ekranu robiło się samo na cały (2026-12-23). Jego własne polecenie dla tego samego układu to poprawia."""
    aplikacja = AX.AXUIElementCreateApplication(pid)
    AX.AXUIElementSetMessagingTimeout(aplikacja, 0.5)
    pasek = _atrybut(aplikacja, "AXMenuBar")
    for menu in reversed(_atrybut(pasek, "AXChildren") or [] if pasek is not None else []):  # Okno stoi pod koniec paska
        if (p := _znajdz_polecenie(menu, POLECENIA[uklad])) is not None:
            return AX.AXUIElementPerformAction(p, "AXPress") == 0
    return False


def zminimalizuj(pid: int) -> bool:
    """Chowa okno dowolnej aplikacji do Docka. Gdy program na to nie pozwala albo nie pokazuje swoich okien (gry), ukrywa go całego."""
    w = okno(pid)
    if w is not None and _atrybut(w, "AXMinimized"):
        wszystkie = _atrybut(AX.AXUIElementCreateApplication(pid), "AXWindows") or []
        w = next((o for o in wszystkie if not _atrybut(o, "AXMinimized")), None)
        if w is None:
            return True
    if w is not None:
        if _atrybut(w, "AXFullScreen"):  # okna na pełnym ekranie macOS nie zminimalizuje
            hamulec.sprawdz()
            AX.AXUIElementSetAttributeValue(w, "AXFullScreen", False)
            czekaj(lambda: not _atrybut(w, "AXFullScreen"), 1.5)
            time.sleep(0.7)
        hamulec.sprawdz()
        AX.AXUIElementSetAttributeValue(w, "AXMinimized", True)
        if czekaj(lambda: bool(_atrybut(w, "AXMinimized")), 1.0):
            return True
    aplikacja = AX.AXUIElementCreateApplication(pid)
    hamulec.sprawdz()
    AX.AXUIElementSetAttributeValue(aplikacja, "AXHidden", True)  # NSRunningApplication.hide() na macOS 27 odmawia programom z tła
    return czekaj(lambda: bool(_atrybut(aplikacja, "AXHidden")), 1.0)


def _przeniesiona(ramka: tuple, skad: tuple, dokad: tuple) -> tuple:
    """Ta sama wielkość i to samo miejsce względem środka ekranu; za duże okno zmniejsza się do nowego ekranu."""
    wynik = []
    for i in (0, 1):
        dl = min(ramka[i + 2], dokad[i + 2])
        srodek = (ramka[i] + ramka[i + 2] / 2 - skad[i]) / skad[i + 2] * dokad[i + 2] + dokad[i]
        wynik.append((min(max(srodek - dl / 2, dokad[i]), dokad[i] + dokad[i + 2] - dl), dl))
    return wynik[0][0], wynik[1][0], wynik[0][1], wynik[1][1]


def uloz_okno(pid: int, uklad: str, gdzie: Monitor | None = None) -> bool:
    """Jedno okno aplikacji w podany układ. Prawda tylko wtedy, gdy okno naprawdę tam stoi.
    Zostaje na ekranie, na którym stało, chyba że podano gdzie."""
    w = okno(pid)
    if w is None:
        return False
    if _atrybut(w, "AXMinimized"):
        hamulec.sprawdz()
        AX.AXUIElementSetAttributeValue(w, "AXMinimized", False)
        czekaj(lambda: not _atrybut(w, "AXMinimized"), 1.0)
    pelny = bool(_atrybut(w, "AXFullScreen"))
    ramka = _ramka(w)   # przed wyjściem z pełnego ekranu: potem okno wraca tam, gdzie stało wcześniej, czasem na inny ekran
    tu = monitory.okna(ramka)
    cel = gdzie or tu
    if uklad == "przenies" and gdzie is None:
        inne = [m for m in monitory.wszystkie() if m is not tu]
        if len(inne) != 1:   # nie ma dokąd albo nie wiadomo, na który
            return False
        cel = inne[0]
    if uklad == "pelny_ekran" and (cel is tu or uloz_okno(pid, "przenies", cel)):   # pełny ekran robi się tam, gdzie stoi okno
        na_wierzch(pid, w)
        hamulec.sprawdz()
        AX.AXUIElementSetAttributeValue(w, "AXFullScreen", True)
        return czekaj(lambda: bool(_atrybut(w, "AXFullScreen")), 1.5)
    if uklad == "pelny_ekran":
        return False
    if pelny:
        hamulec.sprawdz()
        AX.AXUIElementSetAttributeValue(w, "AXFullScreen", False)
        if not czekaj(lambda: not _atrybut(w, "AXFullScreen"), 1.5):
            return False
        time.sleep(0.7)  # animacja wyjścia: w jej trakcie okno nie przyjmuje nowej ramki
    if uklad == "wyjdz_z_pelnego_ekranu":
        return pelny
    ox, oy, oszer, owys = obszar(cel)
    if uklad == "przenies":
        ramka = _ramka(w) or ramka
        if ramka is None:
            return False
        if monitory.okna(ramka) is cel:   # już tam stoi
            na_wierzch(pid, w)
            return True
        nowa = _przeniesiona(ramka, obszar(monitory.okna(ramka)), (ox, oy, oszer, owys))
    else:
        x, y, szer, wys = CZESCI[uklad]
        nowa = (ox + x * oszer, oy + y * owys, szer * oszer, wys * owys)
    gotowe = _ustaw_ramke(w, nowa)
    na_wierzch(pid, w)
    if gotowe and uklad in POLECENIA:
        powiedz_systemowi(pid, uklad)
    return gotowe


def uloz(uklad: list[tuple]) -> list[bool]:
    """[(nazwa, ścieżka .app, układ, ekran albo nic)] po kolei; ostatnia aplikacja zostaje na wierzchu. Aplikację, która nie działa, otwiera.
    Bez podanego ekranu każde okno zostaje na swoim; tylko dwie połówki jednego ekranu stają razem tam, gdzie pierwsze z okien."""
    wyniki = []
    razem, wspolny = {u[2] for u in uklad} in PARY, None
    for _, sciezka, jaki, *reszta in uklad:
        gdzie = reszta[0] if reszta else None
        apl = proces(sciezka)
        if jaki == "zminimalizuj":
            wyniki.append(apl is not None and zminimalizuj(apl.processIdentifier()))
            continue
        if apl is None or okno(apl.processIdentifier()) is None:
            if jaki == "wyjdz_z_pelnego_ekranu":
                wyniki.append(False)
                continue
            hamulec.sprawdz()
            subprocess.run(otwieranie(sciezka), capture_output=True)
            czekaj(lambda s=sciezka: (p := proces(s)) is not None and okno(p.processIdentifier()) is not None, 4)
            apl = proces(sciezka)
        if razem and gdzie is None and apl is not None:
            gdzie = wspolny or ekran_okna(apl.processIdentifier())
        wspolny = wspolny or gdzie
        wyniki.append(apl is not None and uloz_okno(apl.processIdentifier(), jaki, gdzie))
    return wyniki


def zapamietaj(uklad: list[tuple]) -> list[tuple]:
    """Jak te okna stoją teraz, żeby dało się je odstawić. Programu, który dopiero się otworzy, nie ma jeszcze skąd cofać."""
    stan = []
    for _, sciezka, *_ in uklad:
        if (apl := proces(sciezka)) is None or (w := okno(pid := int(apl.processIdentifier()))) is None or (ramka := _ramka(w)) is None:
            continue
        stan.append((pid, w, ramka, bool(_atrybut(w, "AXFullScreen")), bool(_atrybut(w, "AXMinimized"))))
    return stan


def przywroc(stan: list[tuple]):
    """Odwrotność uloz. Ostatnie wraca to, które stało na wierzchu, czyli pierwsze z zapamiętanych."""
    udane = []
    for pid, w, ramka, pelny, schowane in reversed(stan):
        hamulec.sprawdz()
        AX.AXUIElementSetAttributeValue(AX.AXUIElementCreateApplication(pid), "AXHidden", False)   # gra mogła schować się cała
        if _atrybut(w, "AXMinimized"):
            hamulec.sprawdz()
            AX.AXUIElementSetAttributeValue(w, "AXMinimized", False)
            czekaj(lambda w=w: not _atrybut(w, "AXMinimized"), 1.0)
        if _atrybut(w, "AXFullScreen") and not pelny:
            hamulec.sprawdz()
            AX.AXUIElementSetAttributeValue(w, "AXFullScreen", False)
            czekaj(lambda w=w: not _atrybut(w, "AXFullScreen"), 1.5)
            time.sleep(0.7)
        if pelny:
            hamulec.sprawdz()
            AX.AXUIElementSetAttributeValue(w, "AXFullScreen", True)
            udane.append(czekaj(lambda w=w: bool(_atrybut(w, "AXFullScreen")), 1.5))
            continue
        udane.append(_ustaw_ramke(w, ramka))
        if schowane:
            hamulec.sprawdz()
            AX.AXUIElementSetAttributeValue(w, "AXMinimized", True)
        else:
            na_wierzch(pid, w)
    if not all(udane):
        raise RuntimeError("okna nie wróciły na miejsce")


def _na_ktorym(sciezka: str, jaki: str) -> str:
    """„ (ekran 2, „Telewizor”)”, gdy ekranów jest kilka: „lewa połowa ekranu” nie mówi wtedy, którego."""
    if jaki == "zminimalizuj" or len(monitory.wszystkie()) < 2 or (apl := proces(sciezka)) is None:
        return ""
    m = ekran_okna(apl.processIdentifier())
    nazwa = wg(pl="„{}”", en="“{}”", es="«{}»").format(m.nazwa) if m.nazwa else ""
    if jaki == "przenies":
        return " " + (t("na głównym ekranie") if m.numer == 1 else t("na ekranie {numer}", numer=m.numer) + (f" ({nazwa})" if nazwa else ""))
    return " (" + (t("główny ekran") if m.numer == 1 else t("ekran {numer}", numer=m.numer) + (f", {nazwa}" if nazwa else "")) + ")"


def opis(uklad: list[tuple]) -> str:
    """„Safari jest na lewej połowie ekranu, a Claude na prawej.” Przy kilku ekranach mówi też, na którym."""
    gdzie = [_na_ktorym(sciezka, jaki) for _, sciezka, jaki, *_ in uklad]
    if len(set(gdzie)) == 1 and not any(u[2] == "przenies" for u in uklad):   # wszystko na jednym ekranie: wystarczy raz, na końcu
        gdzie[:-1] = [""] * (len(gdzie) - 1)
    if [u[2] for u in uklad] == ["lewa_polowa", "prawa_polowa"]:
        return t("{lewy} jest na lewej połowie ekranu{ktorego}, a {prawy} na prawej{drugiego}.", lewy=uklad[0][0], ktorego=gdzie[0], prawy=uklad[1][0], drugiego=gdzie[1])
    return wg(pl=", a ", en=", and ", es=", y ").join(f"{u[0]} {t(OPISY[u[2]])}{g}" for u, g in zip(uklad, gdzie)) + "."  # t: OPISY

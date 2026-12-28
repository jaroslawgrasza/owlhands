"""Drzewo dostępności macOS: nazwy i dokładne ramki widocznych przycisków we wszystkich oknach.

Do testu celności (wiadomo, gdzie naprawdę jest przycisk) i jako ściąga dla agenta.
"""

import functools
import sys
import threading
import time

import AppKit
import ApplicationServices as AX
import Quartz

import hamulec
import monitory
import przod
from jezyk import wg


_zamek_nazw = threading.RLock()


def po_jednym():
    """PyObjC szuka funkcji macOS dopiero przy pierwszym użyciu i nie spodziewa się przy tym dwóch wątków: drugi dostawał KeyError('AXValueGetType'),
    a pierwszy odczyt ekranu po starcie przepadał (25.12.2026). Zamek jest jeden, bo biblioteki szukają też w sobie nawzajem.
    Kto wczytuje następną bibliotekę później, woła to jeszcze raz: te już zamknięte zostają, jak były."""

    def z_zamkiem(nazwy, szukaj):
        @functools.wraps(szukaj)
        def __getattr__(nazwa):
            with _zamek_nazw:
                return nazwy[nazwa] if nazwa in nazwy else szukaj(nazwa)
        __getattr__.po_jednym = True
        return __getattr__
    for m in list(sys.modules.values()):
        nazwy = getattr(m, "__dict__", {})
        if hasattr(szukaj := nazwy.get("__getattr__"), "_pyobjc_funcmap") and not hasattr(szukaj, "po_jednym"):
            nazwy["__getattr__"] = z_zamkiem(nazwy, szukaj)


po_jednym()

KLIKALNE = {
    "AXButton", "AXMenuBarItem", "AXDockItem", "AXCheckBox", "AXRadioButton", "AXPopUpButton",
    "AXMenuButton", "AXLink", "AXTab", "AXDisclosureTriangle", "AXComboBox", "AXTextField", "AXSearchField",
}
ROLA_PL = {
    "AXButton": "przycisk", "AXMenuBarItem": "menu na pasku", "AXDockItem": "ikona w Docku", "AXCheckBox": "pole wyboru",
    "AXRadioButton": "przełącznik", "AXPopUpButton": "lista rozwijana", "AXMenuButton": "przycisk menu", "AXLink": "link",
    "AXTab": "karta", "AXDisclosureTriangle": "trójkąt rozwijania", "AXComboBox": "pole z listą",
    "AXTextField": "pole tekstowe", "AXSearchField": "pole wyszukiwania",
    "AXTextArea": "pole na dłuższy tekst", "AXSwitch": "przełącznik", "AXMenuItem": "pozycja menu", "AXSlider": "suwak",   # z drzewo.py
}
_PRZYCISKI_OKNA = {
    "AXCloseButton": ("czerwony przycisk zamykania okna", "close window button (red)", "cerrar ventana (botón rojo)"),
    "AXMinimizeButton": ("żółty przycisk minimalizacji okna", "minimize window button (yellow)", "minimizar ventana (botón amarillo)"),
    "AXFullScreenButton": ("zielony przycisk pełnego ekranu", "full screen button (green)", "pantalla completa (botón verde)"),
    "AXZoomButton": ("zielony przycisk powiększenia okna", "zoom window button (green)", "ampliar ventana (botón verde)"),
}
PODROLA_PL = {k: wg(pl=pl, en=en, es=es) for k, (pl, en, es) in _PRZYCISKI_OKNA.items()}
NAZWY_PODROL = frozenset(n for nazwy in _PRZYCISKI_OKNA.values() for n in nazwy)      # w każdym języku: mapy na dysku mogły powstać przed zmianą języka


def _atrybut(el, nazwa):
    blad, wartosc = AX.AXUIElementCopyAttributeValue(el, nazwa, None)
    return wartosc if blad == 0 else None


def _ramka(el):
    poz, roz = _atrybut(el, "AXPosition"), _atrybut(el, "AXSize")
    if poz is None or roz is None:
        return None
    ok1, p = AX.AXValueGetValue(poz, AX.kAXValueCGPointType, None)
    ok2, r = AX.AXValueGetValue(roz, AX.kAXValueCGSizeType, None)
    if not (ok1 and ok2):
        return None
    return (p.x, p.y, r.width, r.height)


def w_stronie(el) -> bool:
    """Czy element należy do strony internetowej, a nie do samego programu."""
    for _ in range(60):
        rola = _atrybut(el, "AXRole") if el is not None else None
        if rola == "AXWebArea":
            return True
        if rola in (None, "AXWindow", "AXApplication"):
            return False
        el = _atrybut(el, "AXParent")
    return False


JEDNOWIERSZOWE = {"AXTextField", "AXSearchField", "AXComboBox"}
NIEWIDOCZNE = " \n\t\r" + "".join(map(chr, (0xA0, 0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF)))   # odstępy i znaki bez szerokości


def milczy(pole: dict | None) -> bool:
    """Czy z tego pola nie da się wyczytać, co jest wpisane. Edytory na stronach (Dokumenty i Prezentacje Google) łapią klawisze ukrytym polem i zaraz
    je czyszczą, więc puste pole na stronie nie znaczy, że tekst przepadł: wklejony wtedy drugi raz dawał „GGdańsk” (2026-12-25)."""
    return pole is None or pole["wartosc"] is None or bool(pole.get("www")) and not pole["wartosc"].strip(NIEWIDOCZNE) and not zwykle_pole(pole)


def zwykle_pole(pole: dict) -> bool:
    """Pole formularza, które naprawdę pokazuje to, co w nim jest. Ukryte pola edytorów mają punkt szerokości albo są polem na dłuższy tekst. Bez tego
    puste pole formularza nic nie znaczyło i tekst, który przepadł, uchodził za wpisany (home.pl, 2026-12-26)."""
    r = pole.get("ramka")
    return pole.get("rola") in JEDNOWIERSZOWE and pole.get("podrola") != "AXSecureTextField" and r is not None and r[2] >= 40 and r[3] >= 12


def to_samo_pole(a: dict | None, b: dict | None) -> bool:
    return bool(a and b) and all(a.get(k) == b.get(k) for k in ("aplikacja", "pid", "rola", "nazwa", "ramka"))


def wprost(tresc: str, pole: dict) -> bool:
    """Wstawia całą zawartość jednowierszowego pola z fokusem bez klawiatury i schowka. Strona dostaje przy tym zwykłe zdarzenie zmiany.
    pole: to, które oglądaliśmy przed pisaniem. Gdy kursor stoi już gdzie indziej albo ktoś coś w nim dopisał, nie robi nic."""
    if not to_samo_pole(pole, teraz := fokus()) or teraz["wartosc"] != pole["wartosc"]:
        return False
    przednia = AppKit.NSWorkspace.sharedWorkspace().frontmostApplication()
    if przednia is None:
        return False
    aplikacja = AX.AXUIElementCreateApplication(przednia.processIdentifier())
    AX.AXUIElementSetMessagingTimeout(aplikacja, 0.5)
    el = _atrybut(aplikacja, "AXFocusedUIElement")
    if el is None or _atrybut(el, "AXRole") not in JEDNOWIERSZOWE or _atrybut(el, "AXSubrole") == "AXSecureTextField":
        return False
    hamulec.sprawdz()
    return AX.AXUIElementSetAttributeValue(el, "AXValue", tresc) == 0


def fokus() -> dict | None:
    """Element z fokusem klawiatury w aplikacji na wierzchu: do sprawdzenia, czy wpisany tekst naprawdę trafił do pola.
    None, gdy nie da się go odczytać (np. aplikacja nie udostępnia drzewa dostępności)."""
    przednia = AppKit.NSWorkspace.sharedWorkspace().frontmostApplication()
    if przednia is None:
        return None
    aplikacja = AX.AXUIElementCreateApplication(przednia.processIdentifier())
    AX.AXUIElementSetMessagingTimeout(aplikacja, 0.3)
    el = _atrybut(aplikacja, "AXFocusedUIElement")
    if el is None:
        return {"aplikacja": przednia.localizedName() or "", "pid": int(przednia.processIdentifier()), "rola": "", "nazwa": "", "wartosc": None, "kursor": None, "www": False}
    wartosc = _atrybut(el, "AXValue")
    zakres = _atrybut(el, "AXSelectedTextRange") if isinstance(wartosc, str) else None
    ok, kursor = AX.AXValueGetValue(zakres, AX.kAXValueCFRangeType, None) if zakres is not None else (False, None)
    return {"aplikacja": przednia.localizedName() or "", "pid": int(przednia.processIdentifier()), "rola": str(_atrybut(el, "AXRole") or ""),
            "podrola": str(_atrybut(el, "AXSubrole") or ""), "ramka": _ramka(el),
            "nazwa": str(_atrybut(el, "AXTitle") or _atrybut(el, "AXDescription") or _atrybut(el, "AXPlaceholderValue") or ""),
            "wartosc": wartosc if isinstance(wartosc, str) else None, "kursor": tuple(kursor) if ok else None, "www": w_stronie(el)}   # kursor: (gdzie, ile zaznaczone) w jednostkach UTF-16


def nazwa_pod(x: float, y: float) -> str:
    """Nazwa elementu, który macOS widzi w tym punkcie ekranu, albo jego najbliższego nazwanego rodzica (ikona w przycisku
    zwykle nazwy nie ma, przycisk tak). Pusty napis, gdy aplikacja nic nie mówi."""
    system = AX.AXUIElementCreateSystemWide()
    AX.AXUIElementSetMessagingTimeout(system, 0.3)
    blad, el = AX.AXUIElementCopyElementAtPosition(system, x, y, None)
    for _ in range(3):
        if blad != 0 or el is None:
            return ""
        nazwa = next((str(w).strip() for a in ("AXTitle", "AXDescription", "AXHelp") if (w := _atrybut(el, a))), "")
        if nazwa:
            return nazwa[:80]
        el = _atrybut(el, "AXParent")
        if el is not None and _atrybut(el, "AXRole") not in KLIKALNE:
            return ""  # nazwa okna albo całej strony nic nie mówi o tym, w co klikamy
    return ""


def okna_na_ekranie():
    """Okna od przedniego do tylnego: (pid, ramka, warstwa, nazwa właściciela)."""
    lista = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements, Quartz.kCGNullWindowID
    )
    wynik = []
    for w in lista:
        g = w["kCGWindowBounds"]
        if w.get("kCGWindowAlpha", 1) == 0:
            continue
        wynik.append((int(w["kCGWindowOwnerPID"]), (g["X"], g["Y"], g["Width"], g["Height"]),
                      int(w["kCGWindowLayer"]), w.get("kCGWindowOwnerName", "")))
    return wynik


PRZEZROCZYSTE = {"Dock", "Window Server", "Notification Centre", "Notification Center", "Centrum powiadomień", "Centro de notificaciones", "wyspa"}


def na_gorze(pid, x, y, okna) -> int | None:
    """Czyje okno leży na samej górze w punkcie (x, y). Przezroczyste nakładki systemu pomija, chyba że pyta o nie ich własny program."""
    for wpid, (wx, wy, ww, wh), _, nazwa in okna:
        if nazwa in PRZEZROCZYSTE and wpid != pid:
            continue
        if wx <= x < wx + ww and wy <= y < wy + wh:
            return wpid
    return None


def _widoczny(pid, x, y, okna):
    return na_gorze(pid, x, y, okna) == pid


def pelny_ekran(pid: int) -> bool:
    """Czy przednie okno programu jest na pełnym ekranie. Wtedy Dock i pasek menu są schowane,
    choć drzewo dostępności dalej podaje ich ramki, więc kliknięcie w nie trafiłoby w okno pod spodem."""
    aplikacja = AX.AXUIElementCreateApplication(pid)
    AX.AXUIElementSetMessagingTimeout(aplikacja, 0.3)
    okno = _atrybut(aplikacja, "AXFocusedWindow") or _atrybut(aplikacja, "AXMainWindow")
    if okno is None:
        return False
    ramka = _ramka(okno)
    gdzie = monitory.okna(ramka)
    if _atrybut(okno, "AXFullScreen"):   # przy osobnych biurkach na każdym ekranie główny zachowuje Dock i pasek menu
        return gdzie.numer == 1 or not monitory.osobne_biurka()
    return bool(ramka) and gdzie.numer == 1 and ramka[1] <= 0 and ramka[3] >= gdzie.ramka[3] - 1


def elementy(maks_wezlow=6000, glebokosc=60, limit_na_program_s=2.5, limit_calkowity_s=None) -> list[dict]:
    """Widoczne, nazwane elementy, w które da się kliknąć, ze wszystkich programów z oknami na ekranie.
    Najpierw program na wierzchu, potem pozostałe od przedniego okna do tylnego."""
    poczatek = time.time()
    okna = okna_na_ekranie()
    przedni = int(przod.aplikacja().processIdentifier())
    pidy = [przedni]
    for pid, _, _, nazwa in okna:
        if pid not in pidy and nazwa not in ("wyspa", "Window Server"):
            pidy.append(pid)
    schowane = pelny_ekran(przedni)  # Dock i pasek menu wyjeżdżają dopiero, gdy kursor dotknie krawędzi
    wynik = []
    for pid in pidy:
        if limit_calkowity_s is not None and time.time() - poczatek > limit_calkowity_s:
            break
        start = time.time()
        aplikacja = AX.AXUIElementCreateApplication(pid)
        AX.AXUIElementSetMessagingTimeout(aplikacja, 0.3)
        AX.AXUIElementSetAttributeValue(aplikacja, "AXManualAccessibility", True)  # Electron pokazuje wtedy swoje drzewo
        nazwa_apl = _atrybut(aplikacja, "AXTitle") or ""
        korzenie = list(_atrybut(aplikacja, "AXWindows") or [])
        if nazwa_apl == "Dock" and schowane:
            continue
        pasek = _atrybut(aplikacja, "AXMenuBar") if pid == przedni and not schowane else None  # widać tylko pasek przedniego programu
        if pasek is not None:
            korzenie.append(pasek)
        if nazwa_apl == "Dock":
            korzenie = list(_atrybut(aplikacja, "AXChildren") or [])
        stos = [(k, 0) for k in korzenie]
        wezly = 0
        while stos and wezly < maks_wezlow and time.time() - start < limit_na_program_s and (
                limit_calkowity_s is None or time.time() - poczatek < limit_calkowity_s):
            el, g = stos.pop()
            wezly += 1
            rola = _atrybut(el, "AXRole")
            if rola in KLIKALNE:
                ramka = _ramka(el)
                podrola = _atrybut(el, "AXSubrole") or ""
                nazwa = (_atrybut(el, "AXTitle") or _atrybut(el, "AXDescription") or "").strip()
                if not nazwa and podrola in PODROLA_PL:
                    nazwa = PODROLA_PL[podrola]
                if ramka and nazwa and ramka[2] >= 4 and ramka[3] >= 4:
                    x, y, w, h = ramka
                    sx, sy = x + w / 2, y + h / 2
                    if monitory.zawiera(sx, sy) and (rola == "AXMenuBarItem" or _widoczny(pid, sx, sy, okna)):
                        wynik.append({"aplikacja": nazwa_apl, "rola": rola, "podrola": podrola, "nazwa": nazwa,
                                      "ramka": [round(v, 1) for v in ramka]})
            if g < glebokosc and rola not in ("AXMenu",):
                for dziecko in _atrybut(el, "AXChildren") or []:
                    stos.append((dziecko, g + 1))
    return wynik


def lista_dla_modelu(el: list[dict], skala: float, maks=220, skala_y: float | None = None, ekrany: list | None = None) -> str:
    """Lista elementów ze środkami w pikselach zrzutu (skala = piksele zrzutu na punkt ekranu).
    Przy kilku ekranach (monitory.Monitor) każdy ma swoją część listy, w pikselach swojego zrzutu."""
    kilka = ekrany if ekrany and len(ekrany) > 1 else []
    linie, widziane = {m.numer: [] for m in kilka} or {0: []}, set()
    for e in el:
        x, y, w, h = e["ramka"]
        numer, sx, sy = 0, (x + w / 2) * skala, (y + h / 2) * (skala_y or skala)
        if kilka:
            m = next((m for m in kilka if m.zawiera(x + w / 2, y + h / 2)), None)
            if m is None:
                continue
            numer, (sx, sy) = m.numer, m.na_zrzut(x + w / 2, y + h / 2)
        sx, sy = round(sx), round(sy)
        klucz = (e["aplikacja"], e["nazwa"], numer, sx // 4, sy // 4)
        if klucz in widziane:
            continue
        widziane.add(klucz)
        nazwa = e["nazwa"].replace("\n", " ")[:80]
        linie[numer].append(f"{e['aplikacja']} | {ROLA_PL.get(e['rola'], e['rola'])} „{nazwa}” -> ({sx}, {sy})")
        if sum(map(len, linie.values())) >= maks:
            break
    if not kilka:
        return "\n".join(linie[0])
    return "\n".join(f"Ekran {n}:\n" + "\n".join(wiersze) for n, wiersze in linie.items() if wiersze)


if __name__ == "__main__":
    import json
    t = time.time()
    e = elementy()
    print(f"{len(e)} elementów w {time.time() - t:.2f} s")
    for x in e[:80]:
        print(json.dumps(x, ensure_ascii=False))

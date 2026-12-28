"""Czy ktoś siedzi przy Macu, i co Sowa pokazała, gdy nikogo przy nim nie było."""
import threading

from jezyk import t

NIE_MA_GO_S = 60.0        # tyle bez klawisza, kliku i przewinięcia: mógł odejść od Maca, więc po powrocie usłyszy to jeszcze raz
WROCIL_S = 5.0
NARAZ = 3                 # tyle najwyżej naraz po powrocie: reszta jest w rozmowie, można o nią zapytać


def od_ruchu() -> float:
    """Ile sekund temu ktoś ostatnio dotknął klawiatury albo myszy."""
    import Quartz
    return min(Quartz.CGEventSourceSecondsSinceLastEventType(Quartz.kCGEventSourceStateHIDSystemState, t)
               for t in (Quartz.kCGEventKeyDown, Quartz.kCGEventLeftMouseDown, Quartz.kCGEventScrollWheel))


def zablokowany() -> bool:
    import Quartz
    return bool((Quartz.CGSessionCopyCurrentDictionary() or {}).get("CGSSessionScreenIsLocked"))


class Przegapione:
    """Notch gaśnie po kilkunastu sekundach. Wynik, który przyszedł do pustego pokoju, przepadał, choć użytkownik na niego czekał."""

    def __init__(self, od_ruchu):
        self.od_ruchu, self.teksty, self.zamek = od_ruchu, [], threading.Lock()

    def pokazane(self, tekst: str):
        if self.od_ruchu() > NIE_MA_GO_S:
            with self.zamek:
                self.teksty.append(tekst)

    def po_powrocie(self) -> str:
        if not self.teksty or self.od_ruchu() > WROCIL_S:
            return ""
        with self.zamek:
            teksty, self.teksty = self.teksty, []
        reszta = len(teksty) - NARAZ
        return t("Gdy Cię nie było: {wiesci}", wiesci=" ".join(teksty[-NARAZ:])) + (" " + t("I jeszcze {ile}.", ile=reszta) if reszta > 0 else "")

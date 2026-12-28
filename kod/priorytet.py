"""Wątki, na które czeka użytkownik, mają pierwszeństwo przed resztą Maca.

Zwykły wątek dostaje tyle samo procesora co render w Blenderze. Przy zajętym Macu ta sama obróbka zrzutu trwała 68 ms, a z pierwszeństwem 44 ms, najgorsze 10%
94-115 ms i 50-57 ms (pomiar z 27.12.2026). Praca w tle (nauka, dyżury, obserwator) zostaje na zwykłym poziomie: ona ma ustępować."""
import ctypes

WAZNY = 0x21   # QOS_CLASS_USER_INTERACTIVE, ten sam poziom co refleks


def wazny() -> bool:
    """Dla wątku, który to woła. Wątki, które on założy, dostają zwykły poziom, więc każdy woła za siebie."""
    try:
        return ctypes.CDLL(None).pthread_set_qos_class_self_np(WAZNY, 0) == 0
    except (AttributeError, OSError):   # bez tego Sowa działa tak jak dotąd
        return False

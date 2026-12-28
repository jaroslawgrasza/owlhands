"""Zapiski z sesji Claude'a: co w nich użytkownik robił, co ustalił i gdzie co leży. Prowadzi je claude-mem, osobny program na tym Macu, a Sowa tylko czyta.

Pyta go o podsumowania sesji i notatki, nigdy o dawne wiadomości użytkownika: bywają w nich wklejone klucze (26.12.2026 był tam jawny klucz do Gemini).
Reszta przechodzi przez ten sam filtr, co własna pamięć Sowy. claude-mem to dodatek: gdy nie działa albo zwleka, Sowa szuka tylko u siebie.
"""

import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path

import linie
import pamiec
from jezyk import wg
from tajemnice import ukryj

DOM = Path.home() / ".claude-mem"
LIMIT_S = 0.8                      # na wszystkie pytania razem; zmierzone 26.12.2026: 10-20 ms, a szukanie po znaczeniu do 190 ms
SESJI, NOTATEK, NAJDLUZSZY = 4, 4, 700
OSTATNIO_DNI = 14
_OSTATNIO = {"ostatnio", "ostatnie", "ostatni", "ostatnia", "ostatniej"}
OGOLNE = wg(pl=_OSTATNIO, en=_OSTATNIO | {"recent", "recently", "lately", "latest", "last"}, es=_OSTATNIO | {"reciente", "recientes", "recientemente", "ultimamente", "ultimo", "ultimos", "ultima", "ultimas"})   # nic nie znajdują: pytają o najnowsze

OPIS = """
Linia „dziennik” przeszukuje też zapiski z sesji Claude'a, w których użytkownik programuje i pisze: co zrobiono, co ustalono, gdzie co leży. Są głównie po angielsku, \
""" + wg(pl="""więc pytaj słowami kluczowymi, z nazwą projektu i angielskim słowem obok polskiego, np. dziennik Kompas TestFlight wgranie upload.""",
         en="""więc pytaj angielskimi słowami kluczowymi, z nazwą projektu, np. dziennik Kompas TestFlight upload.""",
         es="""więc pytaj słowami kluczowymi, z nazwą projektu i angielskim słowem obok hiszpańskiego, np. dziennik Kompas TestFlight subida upload.""") + """ Sam dzień (dziennik wczoraj) albo \
dziennik ostatnio pokazuje, nad czym pracował. Sięgaj po nią także wtedy, gdy pyta o swój projekt, a Ty tego nie wiesz."""


def adres() -> str | None:
    """Prawdziwe zapiski czyta tylko sama Sowa: test ani pomiar nie ma czego w nich szukać."""
    podany = os.environ.get("SOWA_CLAUDE_MEM", "")
    if podany:
        return podany if podany.startswith("http://127.0.0.1:") else None
    if not pamiec.to_sowa():
        return None
    try:
        return f"http://127.0.0.1:{int(json.loads((DOM / 'worker.pid').read_text())['port'])}"
    except (OSError, ValueError, KeyError, TypeError):
        return None   # nie ma go na tym Macu albo właśnie nie działa


def _pytaj(gdzie: str, koniec: float, **q) -> dict:
    zostalo = koniec - time.time()
    if zostalo <= 0:
        return {}
    bez_posrednika = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with bez_posrednika.open(f"{gdzie}/api/search?{urllib.parse.urlencode({**q, 'format': 'json'})}", timeout=zostalo) as o:
        d = json.loads(o.read(1 << 20))
    return d if isinstance(d, dict) else {}


def _rozbierz(slowa: str, teraz: float) -> tuple[str, dict]:
    """Słowa do znalezienia tak, jak padły, i zakres dni, o który chodzi."""
    pary = [(s, "".join(pamiec._slowa(s))) for s in slowa.split()]
    czas = pamiec._kiedy([n for _, n in pary], teraz)
    zostaja = list(czas[2]) if czas else [n for _, n in pary]
    tresc = []
    for s, n in pary:
        if n in zostaja:
            zostaja.remove(n)
            if n and n not in pamiec.PUSTE | OGOLNE:
                tresc.append(s)
    return " ".join(tresc), {"dateStart": int(czas[0] * 1000), "dateEnd": int(czas[1] * 1000)} if czas else {}


def _wpis(w, *pola: str) -> str | None:
    if not isinstance(w, dict):
        return None
    co, wynik, dalej = (" ".join(str(w.get(p) or "").split()) for p in (*pola, "")[:3])
    kiedy = w.get("created_at_epoch")
    if not co or not isinstance(kiedy, (int, float)):
        return None
    glowa = f"[{time.strftime('%d.%m %H:%M', time.localtime(kiedy / 1000))}, {w.get('project') or '?'}] "
    # najpierw filtr, potem nożyczki: z uciętego klucza filtr już by go nie poznał
    co, wynik, dalej = (ukryj(linie.bez_ukrytych(x)) for x in (co, wynik, dalej))
    tekst = glowa + _utnij(co, 220) + (f" -> {_utnij(wynik, 300)}" if wynik else "") + (f" Dalej: {_utnij(dalej, 120)}" if dalej else "")
    return _utnij(tekst, NAJDLUZSZY)


def _utnij(t: str, ile: int) -> str:
    return t if len(t) <= ile else t[:ile - 1].rsplit(" ", 1)[0] + "…"


def szukaj(slowa: str, teraz: float | None = None) -> list[str]:
    """Zapiski o tym, o czym mówią te słowa: podsumowania sesji, potem notatki. Kłopot to pusta lista."""
    if not (gdzie := adres()):
        return []
    tresc, dni = _rozbierz(slowa, teraz or time.time())
    if not tresc and not dni:   # „dziennik ostatnio”; bez słów i bez dni claude-mem odmawia
        dni = {"dateStart": int(((teraz or time.time()) - OSTATNIO_DNI * 86400) * 1000)}
    jak = {"query": tresc, "orderBy": "relevance"} if tresc else {"orderBy": "date_desc"}
    koniec, wynik = time.time() + LIMIT_S, []
    try:
        sesje = _pytaj(gdzie, koniec, type="sessions", limit=SESJI if tresc else 2 * SESJI, **jak, **dni).get("sessions") or []
        wynik += [_wpis(w, "request", "completed", "next_steps") for w in sesje]
        if tresc:   # sam dzień to setki drobnych notatek: wtedy starczą podsumowania
            notatki = _pytaj(gdzie, koniec, type="observations", limit=NOTATEK, **jak, **dni).get("observations") or []
            wynik += [_wpis(w, "title", "narrative") for w in notatki]
    except (OSError, ValueError) as b:
        print(f"  (claude-mem: {b!r})")
    return [w for w in wynik if w]

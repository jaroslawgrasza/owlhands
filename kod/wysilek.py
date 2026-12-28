"""Ile myślenia dostaje polecenie. Proste ma iść od razu, wieloetapowe albo z liczeniem i porównywaniem ma prawo potrwać.

Poziom zmienia się w trwającej rozmowie w 2-4 ms i nie kasuje pamięci podręcznej (narzedzia/sonda_wysilku.py, 22.12.2026).
Trzy drogi w górę: słowa polecenia (tu), linia „pomyśl” od samego modelu, kłopoty po drodze (błąd akcji albo długa seria kroków).
"""
import os
import re

ZWYKLY = "medium"
TRUDNY = os.environ.get("SOWA_TRUDNE", "high")
KOLEJNOSC = ["low", "medium", "high", "xhigh", "max"]
DUZO_KROKOW = 5      # od tej rundy zadanie samo pokazało, że nie jest proste

SLADY = [re.compile(w, re.I) for w in (
    r"\bsprawd[źz]|\bprzejrzyj|\bprzeczytaj|\bdoczytaj", r"\bpor[óo]wna|\br[óo][żz]nic|\bprzewag", r"\bpolicz|\boblicz|\bile\b|\bprocent",
    r"\bdlaczego|\bczemu|\bwyja[śs]nij|\bczym ryzykuj", r"\bkt[óo]r(y|a|e|ych|ego|ej)\b|\bczy\b", r"\bnaj(ni[żz]|wy[żz]|szybc|szybsz|wcze[śs]n|p[óo][źz]n|ta[ńn]|lep|wi[ęe]k|mniej)",
    r"\bwszystk|\bka[żz]d|\b[żz]adn", r"\braport|\bpodsumuj|\bzbierz|\bprzeanalizuj|\bzaplanuj|\bu[łl][óo][żz] (w|z|plan|list)",
    r"\bzanim\b|\bje[śs]li\b|\bje[żz]eli\b|\bza[łl][óo][żz]my|\bgdyby", r"\bnajpierw\b|\bna koniec\b|\bpotem\b|\bnast[ęe]pnie\b|\ba jak ju[żz]")]


# dyktowany tekst bywa długi i pełen „jeśli” i „wszystkich”, ale dla Sowy to jedno wpisanie
DYKTANDO = re.compile(r"^\W*(?:(?:i|a|no|to|tak|okej|dobra|teraz|sowa|sowo|owl\W?hands|y+)\W+)*(?:dopisz|napisz|wpisz|zlec|zleć|odpisz|przeka[żz]|powiedz mu)\b", re.I)


def punkty(polecenie: str) -> int:
    if DYKTANDO.match(polecenie):
        return 0
    ile = len(re.findall(r"\w+", polecenie))
    return sum(w.search(polecenie) is not None for w in SLADY) + (ile >= 16) + (ile >= 28)


def ocen(polecenie: str, zwykly: str = ZWYKLY) -> str:
    """zwykly: ile myśli nad prostym, z suwaka „Namysł”. Trudne dostaje więcej niż proste, a nigdy mniej, niż ustawił użytkownik."""
    return zwykly if punkty(polecenie) < 2 else trudny(zwykly)


def trudny(zwykly: str) -> str:
    """Ile dostaje trudne przy tym ustawieniu suwaka. Tyle samo ma dostać zadanie, które okazało się długie: przy „Namyśle” na najniższym skakało dotąd od razu o dwa
    stopnie, na high, a to ok. 0,4 s na każdy z kilkudziesięciu kroków i ta sama trafność (pomiar z 27.12.2026)."""
    return ZWYKLY if zwykly == KOLEJNOSC[0] else wyzszy(zwykly, TRUDNY)


def wyzszy(a: str, b: str) -> str:
    return max(a, b, key=KOLEJNOSC.index)

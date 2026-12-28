"""Ruch notcha klatka po klatce, bez okna. Program przechodzi scenę 60 razy na sekundę i sam mówi, co na siebie nachodzi, co wyskoczyło albo znikło w jednej
klatce, co przeskoczyło i co wystaje. Patrzymy na wszystkie przejścia między stanami, na przejścia przerwane w połowie i na widgety, które naprawdę napisał model.

    python t_ruch.py            całość, około minuty
    python t_ruch.py 7 2000     z ziarna 7 dwa tysiące przerwanych przejść i tyle samo podyktowanych zdań"""
import json
import os
import random
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

TU = Path(__file__).parent
sys.path.insert(0, str(TU.parent))
import jezyk  # noqa: E402
import wyspa  # noqa: E402

BLEDY = []
foto = Path(tempfile.mkdtemp(prefix="sowa-ruch-"))
for nazwa, rozmiar in (("poziome", (1600, 1000)), ("pionowe", (900, 1350)), ("z0", (1600, 1000)), ("z1", (900, 1350)), ("z2", (1400, 1400)),
                       ("las", (1600, 1000)), ("szczyt", (900, 1350)), ("jezioro", (1600, 1000))):
    Image.effect_noise(rozmiar, 60).convert("RGB").save(foto / f"{nazwa}.jpg")
dane = json.loads((TU / "sceny_ruchu.json").read_text(encoding="utf-8").replace("FOTO/", f"{foto}/"))
STANY = dane["stany"]
wyspa.zbuduj()


def przejdz(scena: list, sekundy: float, spokojnie: bool = False) -> str:
    srodowisko = {**os.environ, **({"SPOKOJNIE": "1"} if spokojnie else {})}
    p = subprocess.run([str(wyspa.PROGRAM), "--przeglad", json.dumps(scena, ensure_ascii=False), str(sekundy)], capture_output=True, text=True, env=srodowisko, timeout=120)
    slowa = [w for w in (p.stdout + p.stderr).splitlines() if w.strip() and "IOServiceMatching" not in w]   # maszyna wirtualna narzeka na swoją kartę graficzną
    return "\n".join(slowa).strip() or f"kod {p.returncode}"


def w_czasie(stan: str, po: float, nr: int = 0) -> list:
    """Stan jako wiadomości od chwili po, a "po" w samym stanie liczy się od niej. nr odróżnia widgety, żeby ten sam stan dwa razy nie był tym samym widgetem."""
    return [{**m, "po": round(po + m.get("po", 0), 3), **({"nr": m["nr"] + nr} if m["t"] == "widget" else {})} for m in STANY[stan]]


def sprawdz(opis: str, zadania: list, **jak):
    """zadania: (nazwa, scena, sekundy). Każda scena to osobny program, więc idą obok siebie."""
    t = time.time()
    with ThreadPoolExecutor(max(4, (os.cpu_count() or 8) - 4)) as pula:
        wyniki = list(pula.map(lambda z: przejdz(z[1], z[2], **jak), zadania))
    zle = [(z[0], w) for z, w in zip(zadania, wyniki) if w != "czysto"]
    print(("FAIL " if zle else "PASS ") + f"{opis}: {len(zadania)} w {time.time() - t:.0f} s", flush=True)
    for nazwa, w in zle[:12]:
        print(f"   {nazwa}: " + " | ".join(w.split("\n")[:3]))
    if zle:
        BLEDY.append(opis)


def znaki(*kody: int) -> str:
    return "".join(map(chr, kody))


# Tego nikt nie pisze, ale strona, nazwa pliku albo model potrafią to przysłać. Nic nie może wystawać, leżeć na sobie ani wywrócić programu.
DZIWNE = {
    "bez spacji": "ążśźęćńół" * 555,
    "bez końca": "Bardzo długi tekst, który nigdy się nie kończy i ciągnie dalej. " * 78,
    "emoji": znaki(0x1F468, 0x200D, 0x1F469, 0x200D, 0x1F467, 0x1F1F5, 0x1F1F1, 0x1F44D, 0x1F3FD) * 200,
    "stos znamion": ("a" + znaki(0x301, 0x327, 0x308, 0x31B, 0x330) * 8) * 60,
    "same wiersze": "a\n" * 400,
    "sterujące": "Tekst" + znaki(0) + "z" + znaki(7) + "dziwnymi" + znaki(27) + "[31mznakami" + znaki(0x2028) + "i" + znaki(0x200B, 0xFEFF, 0x202E) + "wspak" + znaki(0x202C) + "\ttab\r\nkoniec",
    "od prawej": "שלום עולם, זה טקסט ארוך מאוד. " * 30,
    "znaczniki": "**" * 300 + " `" + "__" * 200 + "\n- \n- \n1. \n# \n> ",
    "cyfry": "9" * 400,
    "nic": "",
    "odstępy": (" " + znaki(0xA0) + "\n\t ") * 50,
}
NIE_TEKST = {"t", "rodzaj", "obraz", "adres", "kod", "klucz", "stan", "ikona", "kolor", "zmienna", "ile", "plik", "sciezka", "suwak", "wybor", "przelacznik", "licznik", "kiedy", "co"}


def podmien(x, na: str, klucz: str = ""):
    if isinstance(x, str):
        return x if klucz in NIE_TEKST else na
    if isinstance(x, list):
        return [podmien(q, na, klucz) for q in x]
    return {k: podmien(v, na, k) for k, v in x.items()} if isinstance(x, dict) else x


def dziwne() -> list:
    stany = [(f"{n}, {s}", podmien(w_czasie(s, 0.1), t), 2.6) for n, t in DZIWNE.items() for s in STANY]
    # Po jednym długim napisie naraz: tak przychodzi nazwa pliku na trzysta znaków albo całe zdanie w miejscu jednostki.
    kawalki = [(f"{n}, {k}", json.loads(json.dumps(s).replace('"TU"', json.dumps(t[:300]))), 2.2)
               for n, t in DZIWNE.items() for k, s in dane["dlugie"].items() if t.strip()]
    return stany + kawalki


def przerwane(ile: int, ziarno: int) -> list:
    """Drugi stan wchodzi, zanim pierwszy zdąży stanąć, a czasem jeszcze ktoś najedzie myszą. Tak wygląda prawdziwa rozmowa."""
    los, zadania = random.Random(ziarno), []
    while len(zadania) < ile:
        a, b, c = (los.choice(list(STANY)) for _ in range(3))
        if a == b or b == c:
            continue
        po, mysz = 2 + los.uniform(0.03, 0.43), los.random() < 0.35
        nad = [{"po": 1.4, "t": "mysz", "x": los.randint(-180, 180), "y": los.randint(20, 140)}] if mysz else []
        zadania.append((f"{a} -> {b} -> {c} po {po - 2:.2f} s" + (f", mysz {nad[0]['x']},{nad[0]['y']}" if nad else ""),
                        w_czasie(a, 0.1) + nad + w_czasie(b, 2, 200) + w_czasie(c, po, 400), 4.2))
    return zadania


# Zdania z tym, co przestawia słowa już stojące na wyspie: przecinki, wielkie litery, cudzysłowy, liczby, adresy, bardzo krótkie słowa i cztery wiersze naraz.
ZDANIA = [
    "Tak.", "Co to jest?", "Nie, nie to. Cofnij, proszę.", "A, dobra, nieważne, już jest.", "Otwórz Safari i znajdź pogodę na jutro.",
    "Sowa, zrób mi listę zakupów: chleb, masło i dwa pomidory.", "I ogólnie to ma nie znikać, czyli ma się zamykać X-em i tak dalej.",
    "Wejdź w ustawienia, zmień jasność ekranu na 40% i włącz tryb ciemny.", "Ile to jest 1250 podzielić na 4, plus 23% VAT?",
    "Kliknij \"Zbuduj i wgraj\", a potem przejdź do starego folderu, dodaj na przykład notatkę.", "Open the second tab, scroll down, and click Learn More.",
    "Wyślij to na adres biuro@przyklad.pl, a kopię do Ani i do Marka. Albo nie, tylko do Ani.", "Ustaw minutnik na dwanaście minut i przypomnij mi, że trzeba wyjąć ciasto.",
    "Że będzie widać postęp, planowanie, jakby w tym notchu, no nie?", "Bo numer 1 jest taki, że czasami, jak ktoś mówi \"tak\" lub \"Nie\", to tak krótkich słów Nie słychać. Drugi błąd.",
    "Skopiuj link do schowka. Potem podziel ekran na pół: po lewej Safari, po prawej Notatki, i wklej ten link w notatce, a pod spodem dopisz datę.",
    "Przeczytaj ten artykuł, ale tylko najważniejsze rzeczy, najlepiej w trzech punktach, tak żeby było wiadomo, co z tego wynika, i dopisz na końcu, kto to napisał, kiedy i czy można temu ufać. No.",
]
PRZESLYSZANE = {"i": "ich", "ekranu": "ekran", "tak": "tag", "notatkę": "notatkę ten", "na": "a na", "pół": "pułap", "safari": "za fary", "do": "to do", "punktach": "punkach"}


def podyktowane(ile: int, ziarno: int) -> list:
    """Zdanie dochodzi po kawałku, małymi literami i bez przecinków, czasem przesłyszane, a na koniec wraca poprawione. Dwie poprawki potrafią przyjść naraz,
    a ucho cofa czasem ostatnie słowa i słyszy je od nowa. Czasem Sowa robi już pierwszy krok, czasem dyktuje się pod otwartym widgetem albo nad przyciskiem
    „Cofnij”, a odpowiedź przychodzi, zanim słowa zdążą stanąć."""
    los, zadania = random.Random(ziarno), []
    for nr in range(ile):
        zdanie, przedtem, krok = los.choice(ZDANIA), los.choice(["", "", "lista", "tablica", "cofnij", "odpCofnij"]), los.random() < 0.35
        slowa = "".join(z for z in zdanie.lower() if z not in ".,!?:\"").split()
        padlo = [PRZESLYSZANE.get(s, s) if los.random() < 0.3 else s for s in slowa]
        po, i, scena, zrobiony = 1.4 if przedtem else 0.2, 0, w_czasie(przedtem, 0.1) if przedtem else [], False
        while i < len(slowa):
            i = max(1, i - los.randint(1, 3)) if i and los.random() < 0.12 else i + los.randint(1, 6)
            zrobiony = zrobiony or krok and i > 2
            scena.append({"po": round(po, 3), "t": "slychac", "tekst": " ".join(padlo[:i]), **({"robi": "Otwieram Safari"} if zrobiony else {})})
            po += los.uniform(0.005, 0.06) if los.random() < 0.15 else los.uniform(0.08, 0.4)
        if los.random() < 0.6:
            scena.append({"po": round(po, 3), "t": "slychac", "tekst": zdanie, **({"robi": "Otwieram Safari"} if krok else {})})
            po += los.uniform(0.05, 0.3)
        scena.append({"po": round(po, 3), "t": "slyszy", "tekst": zdanie})
        potem = los.choice(["robi", "plan", "odp", "odpDluga", "pyta", "karta", "pusto"])
        po += los.uniform(0.02 if potem == "robi" else 0.25, 0.9)  # odruch przychodzi od razu, a model najwcześniej po ćwierci sekundy
        dalej = [m for m in w_czasie(potem, po, 200) if m["t"] not in ("slychac", "slyszy")]  # to zdanie już padło
        zadania.append((f"{nr}: {zdanie[:30]} -> {potem}" + (f", po {przedtem}" if przedtem else "") + (", z krokiem" if krok else ""), scena + dalej, round(po + 1.8, 2)))
    return zadania


if len(sys.argv) > 1:
    ZIARNO, ILE = int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 400
    sprawdz(f"przejścia przerwane w połowie, ziarno {ZIARNO}", przerwane(ILE, ZIARNO))
    sprawdz(f"zdania podyktowane na żywo, ziarno {ZIARNO}", podyktowane(ILE, ZIARNO))
else:
    SCENY = [(n, s, t) for n, (s, t) in dane["sceny"].items()]
    sprawdz("sceny z życia Sowy", SCENY)
    # Stan ze starym zapisem nie rysuje nic, więc każda próba z nim przechodzi i niczego nie sprawdza. Dlatego każdy ma pokazać swoje słowo, a widget cokolwiek.
    sprawdz("każdy stan i każdy widget coś pokazuje", [(s, w_czasie(s, 0.1) + [{"po": 1.9, "t": "ma", "tekst": jezyk.t("Ustawienia") if s == "skrzydlaPuste" else dane["widac"][s]}], 1.95) for s in STANY if s != "pusto"]
            + [(n, [*s, {"po": t - 0.05, "t": "ma", "tekst": ""}], t) for n, s, t in dane["widgety"]])
    sprawdz("widgety napisane przez model", dane["widgety"])
    PARY = [(f"{a} -> {b}", w_czasie(a, 0.1) + w_czasie(b, 2.3, 200), 4.4) for a in STANY for b in STANY if a != b]
    sprawdz("każdy stan po każdym", PARY)
    sprawdz("przejścia przerwane w połowie", przerwane(400, 20261225))
    sprawdz("zdania podyktowane na żywo", podyktowane(500, 20261225))
    sprawdz("teksty, których nikt się nie spodziewa", dziwne())
    sprawdz("z ograniczonym ruchem: sceny, widgety i stany", SCENY + dane["widgety"] + PARY, spokojnie=True)

print("\nBŁĘDY:" if BLEDY else "\nWszystko przeszło.", *BLEDY, flush=True)
sys.exit(bool(BLEDY))

"""Nowa nazwa i stare wołanie: „Owlhands, …” i „Sowa, …” znaczą to samo, a sam program mówi o sobie tylko nową nazwą."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import agenci_proces as ap
import rozmowa
import skok
import sowa2
import ucho
import wysilek
import zgody

zle = 0


def sprawdz(dobrze, co, jest=""):
    global zle
    zle += not dobrze
    print(("ok   " if dobrze else "ŹLE  ") + co + ("" if dobrze else f": {jest!r}"))


for wolanie in ("Sowa", "Sowo", "Hej, Sowa", "Owlhands", "Hej, Owlhands", "owlhands", "Owl hands", "Owl-Hands", "Oulhends", "Olhands", "Awl hands"):
    m = sowa2.SLOWO.match(f"{wolanie}, otwórz Safari.")
    sprawdz(m is not None and m[1] == "otwórz Safari.", f"„{wolanie}, …” to polecenie do niej", m and m[1])
    sprawdz((m := sowa2.SLOWO.match(wolanie + ".")) is not None and not m[1].strip(" ."), f"samo „{wolanie}” ją przywołuje", m and m[1])
for zdanie in ("Otwórz Safari.", "Sowy latają nocą.", "All hands jest o dziesiątej.", "Hand Solo to film.", "Olgierd dzwonił.", "Ohendożkę kupiłem."):
    sprawdz(sowa2.SLOWO.match(zdanie) is None, f"„{zdanie}” to nie wołanie", zdanie)
for zdanie in ("Sowa, stop.", "Owlhands, stop.", "Owl hands, przestań!", "Oulhends, stop"):
    bez = re.sub(rf"^\W*(?:sow\w*|{sowa2.IMIE})\W+", "", zdanie, flags=re.I).strip(" .,!?")
    sprawdz(sowa2.STOP.fullmatch(bez) is not None, f"„{zdanie}” zatrzymuje", bez)
for zdanie in ("Tak, Owlhands.", "Tak, Owl hands, potwierdzam.", "Tak, Sowa."):
    sprawdz(zgody.od_razu(zdanie) == zgody.od_razu("Tak, Sowa.") and zgody.od_razu(zdanie) is not None, f"„{zdanie}” to zgoda", zgody.od_razu(zdanie))
sprawdz(wysilek.DYKTANDO.match("Owlhands, napisz do Ani") is not None, "dyktowanie po nowym imieniu")
sprawdz("owlhands" in skok.DODATKI and "Owlhands" in ucho.SLOWNIK and "Sowa" in ucho.SLOWNIK, "ucho zna obie nazwy")
for pismo in ("Wynik.\n\nDla Owlhands: szczegóły", "Wynik.\n\nDla Sowy: szczegóły"):
    sprawdz(ap.na_wyspe(pismo) == "Wynik.", "notatka agenta nie wychodzi na notch", ap.na_wyspe(pismo))
STARA = re.compile(r"(?<!„)\bSow(?:a|y|ie|ę|ą|o)\b")
for gdzie, tekst in (("rozmowa", sowa2.SYSTEM), ("głos", rozmowa.INSTRUKCJA), ("agent", ap.SYSTEM_PRACY), ("agent w programach", ap.SYSTEM_APLIKACJI), ("szukanie", ap.SYSTEM_SZUKANIA),
                     ("zgoda", zgody.SYSTEM_ODPOWIEDZI), ("wysyłanie", zgody.SYSTEM_WYSYLANIA), ("do niej", zgody.SYSTEM_DO_SOWY)):
    sprawdz(STARA.search(tekst) is None and "Owlhands" in tekst, f"instrukcja „{gdzie}” zna tylko nową nazwę", STARA.search(tekst))
print("Wszystko się zgadza." if not zle else f"Nie zgadza się: {zle}")
sys.exit(bool(zle))

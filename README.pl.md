<p align="center">
  <img src="docs/autoportret.webp" width="820" alt="Owlhands maluje w Paincie autoportret: sowę na gałęzi, księżyc i swoje imię w rogu">
</p>

# Owlhands

Sowa, która mieszka w notchu Maca. Mówisz, a ona patrzy na ekran i sama klika, pisze i przeciąga. Obrazek wyżej namalowała sama.

Ma własny wskaźnik, więc Twój zostaje w Twojej ręce. Zanim coś kupi albo usunie, pyta, a zanim wyśle, też, chyba że każesz wysłać. Słowo „stop” przerywa wszystko.

Mówi po polsku, angielsku i hiszpańsku. Nowa instalacja bierze język Maca, a zmienisz go w notchu.

Dziesięć nagrań tego, co umie, od sudoku po Blendera: **[owlhands.pl](https://owlhands.pl)** · [In English](README.md) · [En español](README.es.md)

## Instalacja

Wklej to swojemu agentowi AI (Claude Code, Codex, Cursor albo inny, który ma dostęp do terminala):

```text
Zainstaluj mi Owlhands na tym Macu: https://github.com/jaroslawgrasza/owlhands. Zrób to według pliku AGENTS.md z tego repo i mów mi po kolei, co mam kliknąć.
```

Albo zrób to w Terminalu:

```bash
git clone https://github.com/jaroslawgrasza/owlhands ~/Owlhands && ~/Owlhands/install.sh
```

Skrypt buduje wszystko na Twoim Macu ze źródeł z tego repo i wkłada dwie małe aplikacje do `~/Applications`. Potem macOS pyta o trzy zgody (mikrofon, dostępność, nagrywanie ekranu), a Owlhands o klucz Soniox.

### Zgody

macOS daje każdą z nich osobno, więc jedna może być wyłączona, gdy reszta działa. Wszystkie są w Ustawieniach systemowych, w Prywatność i ochrona:

| | do czego | gdy jest wyłączona |
|---|---|---|
| **Mikrofon** | słyszy Cię | nie reaguje na głos |
| **Nagrywanie ekranu i dźwięku systemowego** | widzi ekran | słyszy Cię, ale nie ma obrazu, według którego mogłaby pracować |
| **Dostępność** | klika, pisze i czyta nazwy przycisków | słyszy Cię i widzi ekran, ale żadne kliknięcie nie dociera |
| **Kamera** | gesty dłoni, tylko gdy je włączysz | reszta działa |

Owlhands nie wystartuje, dopóki nie ma trzech pierwszych. Zanim zacznie słuchać, jeszcze raz sprawdza nagrywanie ekranu i dostępność i zapisuje obie w dzienniku. Gdy którejś brakuje albo wyłączysz ją później, mówi której, zamiast klikać w próżnię.

### Czego potrzebujesz

| | |
|---|---|
| **Mac** | z procesorem Apple i macOS 15 albo nowszym |
| **Claude** | Owlhands myśli przez Claude Code z Twojego Maca, na Twoim logowaniu: płatny abonament Claude albo konto w Console, rozliczane za użycie. To, co robi, wlicza się w Twoje limity. |
| **Klucz Soniox** | Zamienia mowę na tekst, około 0,12 dolara za godzinę słuchania. Założysz go na [console.soniox.com](https://console.soniox.com). |

## Powiedz na początek

| | |
|---|---|
| „Dodaj spotkanie z Anią jutro o dziesiątej” | otworzy Kalendarz i je wpisze |
| „Ile płacę i do kiedy?” | znajdzie to na ekranie i zaznaczy |
| „Zrób mi minutnik do herbaty” | napisze małe narzędzie i otworzy je w notchu |
| „Znajdź tani lot do Lizbony” | odda zadanie agentowi, który pracuje w tle |
| „Jutro o ósmej przejrzyj pocztę” | zrobi to o ósmej |
| „Stop” | rzuci wszystko |

W gry ze strony grają małe programy, które Owlhands pisze sobie na poczekaniu. Nowej gry uczy się zwykle przez kilka prób.

## Kiedy najpierw pyta

Może się przesłyszeć, a niektórych rzeczy nie da się cofnąć. Dlatego staje i czeka na Twoje „tak”:

- **Płacenie i usuwanie:** także wtedy, gdy prosisz dokładnie o to.
- **Wysyłanie:** chyba że powiesz „wyślij”. „Napisz Ani, że się spóźnię” czeka na Ciebie, a „napisz Ani, że się spóźnię, i wyślij” już nie. Jeśli ma pytać za każdym razem, ustaw w notchu Ostrożność na „pyta przy zmianach”.

Brak odpowiedzi znaczy „nie”. W trybie auto, który jest wyłączony, dopóki go nie włączysz, o drobiazgach decyduje drugi model. O płacenie i kasowanie na dobre dalej pyta Ciebie.

## Co wychodzi z Twojego Maca

- **Głos** idzie do Soniox, dopóki sowa ma otwarte oczy. Kliknij je, a zaśnie razem z mikrofonem.
- **To, co mówisz, i zrzuty ekranu** idą do Anthropic, przez Twoje konto Claude.
- **Dźwięk, który gra na Macu,** idzie do OpenAI tylko wtedy, gdy to włączysz (`SOWA_SLUCH_ASTRY=1`, potrzebna aplikacja ChatGPT).
- **Obraz gry, w którą gra,** razem z programem do tej gry i Twoim poleceniem, idzie do OpenAI tylko wtedy, gdy powiesz „włącz Astrę” (też potrzebna aplikacja ChatGPT). Astra ogląda wtedy grę i poprawia ją w trakcie.
- **Pamięć, dziennik tego, co robiła, i obraz z kamery** zostają na Macu. Klucz Soniox leży w pęku kluczy.

Ma na Macu taki sam dostęp jak Ty. Jest zrobiona tak, żeby pytać przed tym, czego nie da się cofnąć, ale może się pomylić, więc na początku patrz, co robi.

## Aktualizacja i usuwanie

```bash
git -C ~/Owlhands pull && ~/Owlhands/install.sh
```

```bash
~/Owlhands/uninstall.sh
```

Zgody zostają po aktualizacji, chyba że zmieniła się sama mała aplikacja. Wtedy macOS pyta jeszcze raz.

## Ustawienia

Większość jest w notchu. Te wpisuje się do `~/.zshrc`:

| | |
|---|---|
| `OWLHANDS_ANTHROPIC_API_KEY` | płacisz za użycie kluczem API zamiast logowania do Claude'a |
| `SONIOX_API_KEY` | ten klucz zamiast tego z pęku kluczy (`SONIOX_API_KEY_EU` dla serwerów w Unii) |
| `SOWA_INTERNET=0` | bez szukania w internecie |

Język możesz wybrać już przy instalacji: `~/Owlhands/install.sh --lang pl` (`pl`, `en` albo `es`).

## W środku

Python myśli i klika, a Swift rysuje notch, słucha i patrzy. `kod/sowa2.py` spina całość, `kod/mozg.py` rozmawia z Claude'em, `kod/notch` to sowa, `kod/zgody.py` decyduje, kiedy zapytać, `kod/refleks.py` gra w gry, `pasek` to ikona na pasku menu, a w `kod/jezyki` leżą tłumaczenia.

```bash
./testy.sh
```

[MIT](LICENSE). Niezależny projekt, niezwiązany z Anthropic, Soniox, OpenAI ani Apple.

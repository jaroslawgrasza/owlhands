#!/bin/zsh
# Instaluje Owlhands na tym Macu, a uruchomiony drugi raz aktualizuje ją do tego, co leży w tym folderze.
# Wszystko buduje się tutaj, z tych źródeł. Program zostaje w tym folderze, a w ~/Applications stają dwie małe aplikacje, które go uruchamiają.
#
# ./install.sh               instalacja, logowanie do Claude'a, start
# ./install.sh --bez-startu  sama instalacja: bez logowania i bez uruchamiania
set -e
folder=${0:A:h}; programy="$HOME/Applications"; start=1
[[ "$1" == --bez-startu ]] && start=0
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

[[ "$(defaults read -g AppleLanguages 2>/dev/null | sed -n 2p)" == *pl* ]] && polski=1 || polski=0
mow() { (( polski )) && print -r -- "$1" || print -r -- "$2"; }
koniec() { print; mow "$1" "$2"; exit 1; }

# ---------- czy ten Mac się nadaje ----------
[[ "$(uname -s)" == Darwin ]] || koniec "Owlhands działa tylko na Macu." "Owlhands runs only on a Mac."
[[ "$(sysctl -n hw.optional.arm64 2>/dev/null)" == 1 ]] || koniec "Owlhands potrzebuje Maca z procesorem Apple (M1 albo nowszym)." "Owlhands needs a Mac with Apple silicon (M1 or newer)."
(( ${$(sw_vers -productVersion)%%.*} >= 15 )) || koniec "Owlhands potrzebuje macOS 15 albo nowszego." "Owlhands needs macOS 15 or newer."
if ! xcode-select -p >/dev/null 2>&1; then
  xcode-select --install >/dev/null 2>&1 || true
  koniec "Kliknij „Zainstaluj” w okienku systemu (narzędzia wiersza poleceń Apple), a gdy skończy, uruchom ten skrypt jeszcze raz." \
         "Click Install in the system dialog (Apple's command line tools). When it finishes, run this script again."
fi

# ---------- czego brakuje ----------
if ! command -v uv >/dev/null; then
  mow "Pobieram uv (Python i biblioteki)…" "Getting uv (Python and libraries)…"
  curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh >/dev/null 2>&1
fi
if ! command -v claude >/dev/null; then
  mow "Pobieram Claude Code (nim Owlhands myśli)…" "Getting Claude Code (Owlhands thinks with it)…"
  curl -fsSL https://claude.ai/install.sh | bash >/dev/null 2>&1
fi
command -v uv >/dev/null || koniec "Nie udało się zainstalować uv: https://docs.astral.sh/uv" "Could not install uv: https://docs.astral.sh/uv"
command -v claude >/dev/null || koniec "Nie udało się zainstalować Claude Code: https://code.claude.com" "Could not install Claude Code: https://code.claude.com"

mow "Pobieram biblioteki…" "Getting the libraries…"
(cd $folder/kod && uv sync --frozen --quiet)
mkdir -p $folder/kod/dziennik $programy; chmod 700 $folder/kod/dziennik   # tam trafiają zrzuty ekranu i słowa

# ---------- budowanie ----------
mow "Buduję Owlhands, to potrwa około minuty…" "Building Owlhands, this takes about a minute…"
$folder/kod/zbuduj.sh

# Zamykamy tylko aplikacje z ~/Applications. SIGTERM, bo Owlhands ma czas po sobie posprzątać i zapisać, czego się nauczyła.
zamknij() {
  local wzor="^$programy/$1.app/Contents/MacOS/"
  pkill -TERM -f "$wzor" 2>/dev/null || return 0
  for i in {1..75}; do pgrep -qf "$wzor" || return 0; sleep 0.2; done
  koniec "$1 nie chce się zamknąć. Zamknij ją i uruchom ten skrypt jeszcze raz." "$1 will not quit. Quit it and run this script again."
}
zamknij Owlhands; zamknij "Ikona Owlhands"
$folder/kod/aplikacja/zbuduj.sh $programy >/dev/null
$folder/pasek/zbuduj.sh $programy >/dev/null
(( start )) || { mow "Zainstalowane w ~/Applications." "Installed in ~/Applications."; exit 0; }

# ---------- Claude ----------
if ! claude auth status >/dev/null 2>&1 && [[ -z "$OWLHANDS_ANTHROPIC_API_KEY" ]]; then
  mow "Zaloguj się do Claude'a w przeglądarce, która zaraz się otworzy." "Sign in to Claude in the browser window that is about to open."
  claude auth login || koniec "Bez Claude'a Owlhands nie myśli. Zaloguj się poleceniem: claude auth login, i uruchom ten skrypt jeszcze raz." \
                              "Owlhands cannot think without Claude. Sign in with: claude auth login, then run this script again."
fi

open "$programy/Owlhands.app"
print
mow "Owlhands wstaje. macOS zapyta teraz po kolei o trzy zgody: mikrofon, dostępność i nagrywanie ekranu. Włącz każdą przy Owlhands.
Potem okienko poprosi o klucz Soniox, który zamienia mowę na tekst: https://console.soniox.com
Gdy w notchu pojawi się sowa, powiedz: „Owlhands, otwórz kalendarz”." \
"Owlhands is starting. macOS will now ask for three permissions, one at a time: microphone, accessibility and screen recording. Turn each one on for Owlhands.
Then a window will ask for a Soniox key, which turns speech into text: https://console.soniox.com
When the owl shows up in the notch, speak to it in Polish: „Owlhands, otwórz kalendarz”."

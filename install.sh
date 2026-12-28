#!/bin/zsh
# Instaluje Owlhands na tym Macu, a uruchomiony drugi raz aktualizuje ją do tego, co leży w tym folderze.
# Wszystko buduje się tutaj, z tych źródeł. Program zostaje w tym folderze, a w ~/Applications stają dwie małe aplikacje, które go uruchamiają.
#
# ./install.sh               instalacja, logowanie do Claude'a, start
# ./install.sh --bez-startu  sama instalacja: bez logowania i bez uruchamiania
# ./install.sh --lang es     Owlhands i instalator od razu po hiszpańsku (pl, en, es); bez tego bierze język Maca, a zmienia się go w notchu
set -e
folder=${0:A:h}; programy="$HOME/Applications"; start=1; wybrany=
while (( $# )); do
  case $1 in
    --bez-startu) start=0;;
    --lang) wybrany=$2; [[ "$wybrany" == (pl|en|es) ]] || { print -r -- "install.sh --lang pl|en|es"; exit 2; }; shift;;
    *) print -r -- "install.sh [--lang pl|en|es] [--bez-startu]"; exit 2;;
  esac
  shift
done
source $folder/kod/jezyk.sh
[[ -n "$wybrany" ]] && jezyk=$wybrany
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

koniec() { print; mow "$@"; exit 1; }

# ---------- czy ten Mac się nadaje ----------
[[ "$(uname -s)" == Darwin ]] || koniec "Owlhands działa tylko na Macu." "Owlhands runs only on a Mac." "Owlhands solo funciona en un Mac."
[[ "$(sysctl -n hw.optional.arm64 2>/dev/null)" == 1 ]] || koniec "Owlhands potrzebuje Maca z procesorem Apple (M1 albo nowszym)." "Owlhands needs a Mac with Apple silicon (M1 or newer)." "Owlhands necesita un Mac con chip de Apple (M1 o posterior)."
(( ${$(sw_vers -productVersion)%%.*} >= 15 )) || koniec "Owlhands potrzebuje macOS 15 albo nowszego." "Owlhands needs macOS 15 or newer." "Owlhands necesita macOS 15 o posterior."
if ! xcode-select -p >/dev/null 2>&1; then
  xcode-select --install >/dev/null 2>&1 || true
  koniec "Kliknij „Zainstaluj” w okienku systemu (narzędzia wiersza poleceń Apple), a gdy skończy, uruchom ten skrypt jeszcze raz." \
         "Click Install in the system dialog (Apple's command line tools). When it finishes, run this script again." \
         "Haz clic en Instalar en el cuadro de diálogo del sistema (herramientas de línea de comandos de Apple). Cuando termine, vuelve a ejecutar este script."
fi

# ---------- czego brakuje ----------
if ! command -v uv >/dev/null; then
  mow "Pobieram uv (Python i biblioteki)…" "Getting uv (Python and libraries)…" "Descargando uv (Python y bibliotecas)…"
  curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh >/dev/null 2>&1
fi
if ! command -v claude >/dev/null; then
  mow "Pobieram Claude Code (nim Owlhands myśli)…" "Getting Claude Code (Owlhands thinks with it)…" "Descargando Claude Code (Owlhands piensa con él)…"
  curl -fsSL https://claude.ai/install.sh | bash >/dev/null 2>&1
fi
command -v uv >/dev/null || koniec "Nie udało się zainstalować uv: https://docs.astral.sh/uv" "Could not install uv: https://docs.astral.sh/uv" "No se ha podido instalar uv: https://docs.astral.sh/uv"
command -v claude >/dev/null || koniec "Nie udało się zainstalować Claude Code: https://code.claude.com" "Could not install Claude Code: https://code.claude.com" "No se ha podido instalar Claude Code: https://code.claude.com"

mow "Pobieram biblioteki…" "Getting the libraries…" "Descargando las bibliotecas…"
(cd $folder/kod && uv sync --frozen --quiet)
mkdir -p $folder/kod/dziennik $programy; chmod 700 $folder/kod/dziennik   # tam trafiają zrzuty ekranu i słowa

# ---------- budowanie ----------
mow "Buduję Owlhands, to potrwa około minuty…" "Building Owlhands, this takes about a minute…" "Compilando Owlhands, tarda alrededor de un minuto…"
$folder/kod/zbuduj.sh

# Zamykamy tylko aplikacje z ~/Applications. SIGTERM, bo Owlhands ma czas po sobie posprzątać i zapisać, czego się nauczyła.
zamknij() {
  local wzor="^$programy/$1.app/Contents/MacOS/"
  pkill -TERM -f "$wzor" 2>/dev/null || return 0
  for i in {1..75}; do pgrep -qf "$wzor" || return 0; sleep 0.2; done
  koniec "$1 nie chce się zamknąć. Zamknij ją i uruchom ten skrypt jeszcze raz." "$1 will not quit. Quit it and run this script again." "$1 no se cierra. Ciérrala y vuelve a ejecutar este script."
}
zamknij Owlhands; zamknij "Ikona Owlhands"
$folder/kod/aplikacja/zbuduj.sh $programy >/dev/null
$folder/pasek/zbuduj.sh $programy >/dev/null
[[ -n "$wybrany" ]] && zapisz_jezyk $wybrany
(( start )) || { mow "Zainstalowane w ~/Applications." "Installed in ~/Applications." "Instalada en ~/Applications."; exit 0; }

# ---------- Claude ----------
if ! claude auth status >/dev/null 2>&1 && [[ -z "$OWLHANDS_ANTHROPIC_API_KEY" ]]; then
  mow "Zaloguj się do Claude'a w przeglądarce, która zaraz się otworzy." "Sign in to Claude in the browser window that is about to open." "Inicia sesión en Claude en la ventana del navegador que se abrirá ahora."
  claude auth login || koniec "Bez Claude'a Owlhands nie myśli. Zaloguj się poleceniem: claude auth login, i uruchom ten skrypt jeszcze raz." \
                              "Owlhands cannot think without Claude. Sign in with: claude auth login, then run this script again." \
                              "Sin Claude, Owlhands no piensa. Inicia sesión con: claude auth login, y vuelve a ejecutar este script."
fi

open "$programy/Owlhands.app"
print
mow "Owlhands wstaje. macOS zapyta teraz po kolei o trzy zgody: mikrofon, dostępność i nagrywanie ekranu. Włącz każdą przy Owlhands.
Potem okienko poprosi o klucz Soniox, który zamienia mowę na tekst: https://console.soniox.com
Gdy w notchu pojawi się sowa, powiedz: „Owlhands, otwórz kalendarz”." \
"Owlhands is starting. macOS will now ask for three permissions, one at a time: microphone, accessibility and screen recording. Turn each one on for Owlhands.
Then a window will ask for a Soniox key, which turns speech into text: https://console.soniox.com
When the owl shows up in the notch, say: “Owlhands, open the calendar”." \
"Owlhands se está iniciando. macOS te pedirá ahora tres permisos, uno tras otro: micrófono, accesibilidad y grabación de pantalla. Activa cada uno para Owlhands.
Luego una ventana te pedirá una clave de Soniox, que convierte la voz en texto: https://console.soniox.com
Cuando aparezca el búho en el notch, di: «Owlhands, abre el calendario»."

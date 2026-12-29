<p align="center">
  <img src="docs/autoportret.webp" width="820" alt="Owlhands pinta su autorretrato en Paint: un búho en una rama, la luna y su nombre en la esquina">
</p>

# Owlhands

Un búho que vive en el notch de tu Mac. Tú hablas, y él mira la pantalla y hace clic, escribe y arrastra. El dibujo de arriba lo pintó él solo.

Trabaja con su propio cursor, así que el tuyo sigue en tu mano. Antes de pagar o eliminar algo, pregunta, y antes de enviar también, salvo que le hayas dicho que envíe. Di «para» y lo deja todo.

Habla español, inglés y polaco. Una instalación nueva toma el idioma de tu Mac, y puedes cambiarlo en el notch.

Diez grabaciones de lo que sabe hacer, del sudoku a Blender: **[owlhands.pl](https://owlhands.pl/es/)** · [In English](README.md) · [Po polsku](README.pl.md)

## Instalación

Pega esto en tu agente de IA (Claude Code, Codex, Cursor o cualquier otro que pueda usar la terminal):

```text
Instala Owlhands en este Mac: https://github.com/jaroslawgrasza/owlhands. Sigue el archivo AGENTS.md de ese repositorio y dime, paso a paso, dónde tengo que hacer clic.
```

O hazlo tú en Terminal:

```bash
git clone https://github.com/jaroslawgrasza/owlhands ~/Owlhands && ~/Owlhands/install.sh
```

El script lo compila todo en tu Mac a partir del código de este repositorio y deja dos apps pequeñas en `~/Applications`. Después, macOS pide tres permisos (micrófono, accesibilidad y grabación de pantalla) y Owlhands pide una clave de Soniox.

### Permisos

macOS concede cada uno por separado, así que uno puede estar desactivado mientras los demás funcionan. Están todos en Ajustes del Sistema, en Privacidad y seguridad:

| | para qué sirve | si está desactivado |
|---|---|---|
| **Micrófono** | oírte | no reacciona a tu voz |
| **Grabación de pantalla y del audio del sistema** | ver la pantalla | te oye, pero no tiene imagen con la que trabajar |
| **Accesibilidad** | hacer clic, escribir y leer los nombres de los botones | te oye y ve la pantalla, pero ningún clic llega |
| **Cámara** | gestos con la mano, solo si los activas | todo lo demás funciona |

Owlhands no se inicia hasta que los tres primeros están activados. Antes de empezar a escuchar, comprueba otra vez la grabación de pantalla y la accesibilidad y anota las dos en su registro. Si falta una, o la desactivas más tarde, dice cuál en lugar de hacer clic en el vacío.

### Qué necesitas

| | |
|---|---|
| **Mac** | con chip de Apple y macOS 15 o posterior |
| **Claude** | Piensa con el Claude Code de tu Mac, con tu sesión: un plan de pago de Claude o una cuenta de Console con pago por uso. Lo que hace cuenta para tus límites. |
| **Clave de Soniox** | Convierte la voz en texto, por unos 0,12 dólares la hora de escucha. Se crea en [console.soniox.com](https://console.soniox.com). |

## Para empezar, di

| | |
|---|---|
| «Añade una reunión con Ana mañana a las diez» | abre Calendario y la añade |
| «¿Cuánto tengo que pagar y hasta cuándo?» | lo encuentra en la pantalla y lo señala |
| «Hazme un temporizador para el té» | escribe una pequeña herramienta y la abre en el notch |
| «Busca un vuelo barato a Lisboa» | se lo pasa a un agente que trabaja en segundo plano |
| «Mañana a las ocho, revisa mi correo» | lo hace a las ocho |
| «Para» | lo deja todo |

A los juegos de la web juegan pequeños programas que Owlhands escribe sobre la marcha. Con un juego nuevo suele necesitar varios intentos.

## Cuándo pregunta antes

Puede oírte mal, y hay cosas que no se pueden deshacer. Por eso se detiene y espera tu «sí»:

- **Pagar y eliminar:** también cuando le pides justo eso.
- **Enviar:** salvo que digas tú «envía». «Escríbele a Ana que llego tarde» te espera; «escríbele a Ana que llego tarde y envíalo», no. Si quieres que pregunte siempre, pon Cautela en el notch en «pregunta ante cambios».

Si no contestas, es un no. En el modo automático, desactivado hasta que lo actives, un segundo modelo decide sobre las cosas pequeñas. Pagar y eliminar para siempre te lo sigue preguntando a ti.

## Qué sale de tu Mac

- **Tu voz** va a Soniox mientras el búho tiene los ojos abiertos. Haz clic en ellos y se duerme, con el micrófono incluido.
- **Lo que dices y las capturas de pantalla** van a Anthropic, a través de tu propia cuenta de Claude.
- **El sonido que suena en el Mac** va a OpenAI solo si lo activas (`SOWA_SLUCH_ASTRY=1`, necesita la app ChatGPT).
- **Las imágenes del juego al que está jugando**, junto con el programa del juego y lo que le pediste, van a OpenAI solo si dices «activa Astra» (también necesita la app ChatGPT). Astra mira entonces la partida y la corrige sobre la marcha.
- **La memoria, el registro de lo que ha hecho y la imagen de la cámara** se quedan en el Mac. La clave de Soniox está en el llavero.

Tiene en tu Mac el mismo acceso que tú. Está hecho para preguntar antes de cualquier cosa que no se pueda deshacer, pero puede equivocarse, así que al principio no lo pierdas de vista.

## Actualizar y eliminar

```bash
git -C ~/Owlhands pull && ~/Owlhands/install.sh
```

```bash
~/Owlhands/uninstall.sh
```

Los permisos se conservan al actualizar, salvo que haya cambiado la propia app pequeña. En ese caso, macOS los vuelve a pedir.

## Ajustes

Casi todos están en el notch. Estos van en `~/.zshrc`:

| | |
|---|---|
| `OWLHANDS_ANTHROPIC_API_KEY` | pagas por uso con una clave de API en lugar de iniciar sesión en Claude |
| `SONIOX_API_KEY` | usa esta clave en lugar de la del llavero (`SONIOX_API_KEY_EU` para los servidores de la UE) |
| `SOWA_INTERNET=0` | sin búsquedas en internet |

Para elegir el idioma al instalar: `~/Owlhands/install.sh --lang es` (`pl`, `en` o `es`).

## Por dentro

Python piensa y hace clic; Swift dibuja el notch, escucha y mira. Los nombres y comentarios del código están en polaco, y las traducciones, en `kod/jezyki`. `kod/sowa2.py` lo une todo, `kod/mozg.py` habla con Claude, `kod/notch` es el búho, `kod/zgody.py` decide cuándo preguntar, `kod/refleks.py` juega y `pasek` es el icono de la barra de menús.

```bash
./testy.sh
```

[MIT](LICENSE). Un proyecto independiente, sin relación con Anthropic, Soniox, OpenAI ni Apple.

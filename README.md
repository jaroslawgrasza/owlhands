<p align="center">
  <img src="docs/autoportret.webp" width="820" alt="Owlhands paints a self-portrait in Paint: an owl on a branch, a moon, and its own name in the corner">
</p>

# Owlhands

An owl that lives in your Mac's notch. You talk, it looks at your screen and does the clicking, typing and dragging itself. It painted the picture above.

It works with its own pointer, so yours stays in your hand. Before it sends, pays for or deletes anything, it asks. Say "stop" and it stops.

It speaks English, Polish and Spanish. A new install takes your Mac's language, and you can switch in the notch.

Ten recordings of what it can do, from sudoku to Blender: **[owlhands.pl](https://owlhands.pl/en/)** · [Po polsku](README.pl.md) · [En español](README.es.md)

## Install

Paste this to your AI agent (Claude Code, Codex, Cursor or any other that can use a terminal):

```text
Install Owlhands on this Mac: https://github.com/jaroslawgrasza/owlhands. Follow AGENTS.md in that repo and tell me, one step at a time, what I have to click myself.
```

Or do it yourself in Terminal:

```bash
git clone https://github.com/jaroslawgrasza/owlhands ~/Owlhands && ~/Owlhands/install.sh
```

The script builds everything on your Mac from the source in this repo and puts two small apps in `~/Applications`. Then macOS asks for three permissions (microphone, accessibility, screen recording) and Owlhands asks for a Soniox key.

### What you need

| | |
|---|---|
| **Mac** | Apple silicon, macOS 15 or newer |
| **Claude** | It thinks with the Claude Code on your Mac, signed in by you: a paid Claude plan or a Console account billed per use. What it does counts toward your limits. |
| **Soniox key** | It turns speech into text, for about $0.12 per hour of listening. Get one at [console.soniox.com](https://console.soniox.com). |

## Try saying

| | |
|---|---|
| "Add a meeting with Anna tomorrow at ten" | opens Calendar and adds it |
| "How much do I have to pay, and by when?" | finds it on the screen and marks it |
| "Make me a tea timer" | writes a small tool and opens it in the notch |
| "Find a cheap flight to Lisbon" | gives the job to an agent in the background |
| "Tomorrow at eight, go through my email" | does it at eight |
| "Stop" | drops everything |

The games on the site are played by small programs that Owlhands writes for itself on the spot. A new game usually takes it a few tries.

## What leaves your Mac

- **Your voice** goes to Soniox while the owl's eyes are open. Click them and it falls asleep, microphone included.
- **What you said and screenshots** go to Anthropic, through your own Claude account.
- **Sound playing on the Mac** goes to OpenAI only if you turn that on (`SOWA_SLUCH_ASTRY=1`, needs the ChatGPT app).
- **Pictures of a game it is playing**, along with the game program and what you asked for, go to OpenAI only if you say "turn on Astra" (also needs the ChatGPT app). Astra then watches the game and corrects it as it goes.
- **Memory, the log of what it did, and the camera picture** stay on the Mac. The Soniox key sits in the Keychain.

It has the same access to your Mac as you do. It is made to ask before anything that can't be undone, but it can be wrong, so watch it at first.

## Update and remove

```bash
git -C ~/Owlhands pull && ~/Owlhands/install.sh
```

```bash
~/Owlhands/uninstall.sh
```

Permissions survive an update, unless the small app itself has changed. Then macOS asks again.

## Settings

Most of them are in the notch. These go in `~/.zshrc`:

| | |
|---|---|
| `OWLHANDS_ANTHROPIC_API_KEY` | pay per use with an API key instead of your Claude sign-in |
| `SONIOX_API_KEY` | use this key instead of the one in the Keychain (`SONIOX_API_KEY_EU` for servers in the EU) |
| `SOWA_INTERNET=0` | no web search |

To choose the language while installing: `~/Owlhands/install.sh --lang en` (`pl`, `en` or `es`).

## Inside

Python does the thinking and clicking, Swift draws the notch, listens and watches. Names and comments in the code are in Polish, and translations sit in `kod/jezyki`. `kod/sowa2.py` ties it together, `kod/mozg.py` talks to Claude, `kod/notch` is the owl, `kod/zgody.py` decides when to ask, `kod/refleks.py` plays the games, `pasek` is the menu bar icon.

```bash
./testy.sh
```

[MIT](LICENSE). An independent project, not affiliated with Anthropic, Soniox, OpenAI or Apple.

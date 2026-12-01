<div align="center">

# ⌨️ KeyClack

**Give your keyboard a real mechanical sound — system-wide, on Linux.**

Lightweight tray app that plays authentic switch sounds (Cherry MX Blue, NovelKeys Cream, typewriter, and more) on every keystroke, across every application.

<sub>PyQt6 · evdev · PipeWire/PulseAudio · Catppuccin-themed UI</sub>

</div>

---

## Why

I wanted the *feel* of a mechanical board without carrying one around — and every tool I found was Windows-only, a browser tab, or bloated. KeyClack is ~600 lines: it listens globally, plays a sampled switch sound per key, and stays out of the way in the system tray.

## Features

- **8 authentic sound profiles** — Cherry MX Blue, Cherry MX Black, NovelKeys Cream, Kailh Box White, Akko Lavender, typewriter, osu!, and a clean baseline.
- **System-wide** — works in every app, not just a text box (reads input devices directly).
- **Anti-machine-gun sampling** — never plays the same variation twice in a row, so fast typing sounds natural.
- **Dedicated space / enter / backspace** sounds per profile.
- **Lives in the tray** — volume slider, master toggle, live typing-test box, single-instance lock.
- **Light footprint** — pre-caches samples, bounds polyphony to avoid audio popping.

## Platform

**Linux only.** It depends on `evdev` (`/dev/input`) for global key capture and `paplay`/`pw-play` for audio — both Linux subsystems. Works on X11 and Wayland. A macOS/Windows port would need a different input + audio backend (not currently planned).

## Requirements

- Python 3.10+
- A PipeWire or PulseAudio system (`paplay` or `pw-play` on `PATH`)
- Read access to input devices (your user in the `input` group — see below)

## Install & run

```bash
git clone https://github.com/meet-the-1337/keyclack.git
cd keyclack
uv venv && source .venv/bin/activate
uv pip install -r requirements.txt
python main.py
```

### Input-device permission

Global key capture needs read access to `/dev/input`. One-time setup:

```bash
sudo usermod -aG input "$USER"
```

Log out and back in for the group to take effect. (This is the standard, least-privilege way — no root needed to run the app itself.)

## Sound profiles

| Profile | Character |
| :--- | :--- |
| Cherry MX Blue | Iconic loud tactile click |
| Cherry MX Black | Smooth heavy linear bottom-out |
| NovelKeys Cream | Deep velvety enthusiast thock |
| Kailh Box White | Sharp clickbar double-click |
| Akko CS Lavender | Poppy high-pitched tactile |
| Vintage Typewriter | Metal strikes + carriage feel |
| osu! | Ultra-crisp rhythm-game snap |
| Classic Click | Clean generic baseline |

## Config

Settings persist to `~/.config/keyclack/config.json` (profile, volume, enabled state). Delete it to reset to defaults.

## Project layout

```
main.py       # PyQt6 tray UI + app wiring
listener.py   # evdev global keyboard listener (background thread)
audio.py      # sample cache + playback engine (paplay/pw-play)
config.py     # profile definitions + config load/save
sounds/       # per-profile .wav samples
```

## License

GPL-3.0 — see [LICENSE](LICENSE).

Sound samples come from [Monkeytype](https://github.com/monkeytypegame/monkeytype) (GPL-3.0); full credit to its contributors.

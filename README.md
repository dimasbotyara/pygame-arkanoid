# 🧱 Arkanoid Deluxe

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Pygame CE](https://img.shields.io/badge/python--ce%20| pygame-2.5+-green.svg)](https://pyga.me/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A refined take on the arcade classic — built with **Python + pygame**. Fully
self-contained: all graphics and sounds are generated procedurally at runtime,
no external assets needed.

---

## 🌟 Key Features

### 🎨 Matte Visual Style (no neon)
- Soft dark palette with warm muted accents, gradient background, subtle
  vignette and drifting ambient dust.
- Pre-rendered brick sprites: bevel highlights, drop shadows, crack stages,
  brushed steel with rivets, translucent glass with shine strokes,
  hazard-striped TNT blocks, motion-chevron movers, mystery crates.
- Cheap-but-pretty particles (color-fade to background), gentle screen shake.

### ⚽ Solid Ball Physics
- Deflection by impact position + paddle momentum transfer.
- **Anti-stuck guarantees**: trajectories can never go (near-)horizontal, the
  ball is always pushed out of geometry, aim guide while stuck, auto-launch
  after ~4 s.
- Multi-ball (up to 12), fireball mode with ember trail.

### 🧱 10 Brick Types & 8 Levels
1. **Standard** (blue / rose / green / amber) — 1 hit.
2. **Hard** — 2 hits with visible cracks.
3. **Glass** — translucent, shatters with a chime.
4. **Explosive (TNT)** — chain detonation of neighbours.
5. **Unbreakable** — brushed steel.
6. **Moving** — oscillating, clearance-safe by construction.
7. **Spawner** — always drops a good capsule.
- 8 handcrafted levels with localized names + endless procedural generator
  (guaranteed completable).

### 🎁 10 Power-Ups
Wide paddle, laser guns, multi-ball, fireball, sticky magnet, energy shield
(2 hits), slow motion, extra life — plus two risky red capsules:
**narrow paddle** and **speed-up**. Weighted drop chances.

### 🖱️ Full Mouse & Keyboard UI
- Main menu, pause, settings and end screens are fully clickable with hover
  states; also keyboard-navigable.
- HUD: score, high score, level, combo chip, lives as mini paddles,
  active-effect timers.
- Ball-fall warning markers, wall-bounce flashes, level intro cards,
  perfect-clear bonus, stats on end screens.

### 🔊 Procedural Audio
- All SFX synthesized at runtime with slight pitch variation per play.
- Soft ambient music loop (Am–F–C–G pad), separate music toggle.
- Master volume setting.

### 💾 Persistent Settings
Language (EN/RU), control mode, sound FX, music, volume, particle quality,
screen shake, high score — validated on load and saved in the OS user config
folder (for example, `~/.config/Arkanoid Deluxe/` on Linux, `%APPDATA%` on
Windows, or `~/Library/Application Support/` on macOS).

---

## 🚀 Running

```bash
python -m pip install -r requirements.txt
python main.py
```

For development and tests, install `requirements-dev.txt` and run
`python -m pytest`. On Windows you can also use `run.bat` / `run.ps1`.

## 📦 Releases and standalone builds

Every pushed `v*` Git tag (for example, `v1.0.1`) runs the test suite and
builds standalone PyInstaller executables for Linux, Windows, and macOS. The
GitHub Release includes those platform builds and a versioned source ZIP with
the Python sources, dependency lists, launchers, bundled DejaVu fonts, and
their license. CI also runs on pull requests and pushes to `main`.

To build locally, install `requirements-build.txt` and run
`pyinstaller --clean --noconfirm ArkanoidDeluxe.spec`. The standalone app is
written to `dist/`.

## 🎮 Controls

| Action                     | Input                                   |
|----------------------------|-----------------------------------------|
| Move paddle                | Mouse **or** A/D, ←/→                   |
| Launch ball / shoot lasers | Space / Left click                      |
| Switch control mode        | Tab / C                                 |
| Pause                      | Esc                                     |
| Menu navigation            | Mouse, arrows/WASD + Enter              |
| Settings                   | S (from menu) or Settings button        |

## 📁 Project structure

```
main.py            entry point & window icon
game.py            state machine, menus, HUD, gameplay logic
levels.py          8 handcrafted layouts + procedural generator
brick.py           brick types & pre-rendered sprite cache
ball.py            physics, collisions, anti-stuck guarantees
paddle.py          controls, lasers, power-up states
powerup.py         capsules, vector icons, drop weighting
particles.py       particles, floating text, screen shake
sound_effects.py   procedural SFX & ambient music
config.py          persistent settings + EN/RU localization
paths.py           resource lookup + OS config folder selection
ui.py              cached text, panels, buttons
settings.py        palette, layout & tuning constants
requirements.txt   runtime dependencies
fonts/             bundled DejaVu Sans (+ license) — game looks
                   identical everywhere; falls back to system fonts
                   if the folder is missing
```

## License

MIT — see [LICENSE](LICENSE).

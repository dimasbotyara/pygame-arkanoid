# 🕹️ Cyberpunk Arkanoid

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Pygame CE](https://img.shields.io/badge/pygame--ce-2.5+-green.svg)](https://pyga.me/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A modern, high-tech **Arkanoid / Breakout** arcade game featuring vibrant cyberpunk neon aesthetics, dynamic physics (curve deflection, momentum, spin), procedural audio wave synthesis, 8 vector-styled power-ups, 7 brick types, interactive bilingual settings, and automatic configuration saving.

---

## 🌟 Key Features

### 🎨 Visual Effects & Cyberpunk Aesthetics
- **Neon Color Palette**: Saturated Cyberpunk tones (Cyan, Magenta, Gold, Neon Red, Green).
- **Particle System Engine**:
  - Motion trail particles following energy balls.
  - Debris and shockwave explosion rings upon brick destruction.
  - Metallic sparks on wall and paddle impacts.
- **Dynamic Screen Shake**: Screen rumble on heavy TNT block explosions.
- **Vector-Graphic Power-Up Icons**: Custom rendered procedural icons for all 8 powerups instead of basic letters!
- **Floating Score Popups**: Animated point popups with combo multipliers (+100, COMBO x3!).

### ⚽ Advanced Physics & Ball Mechanics
- **Curved Paddle Surface Model**: Bounce deflection angle scales smoothly based on impact distance from paddle center.
- **Momentum & Spin Transfer**: Moving paddle imparts horizontal momentum and spin to the ball.
- **Multi-Ball Engine**: Real-time handling of multiple concurrent balls.

### 🧱 7 Unique Brick Types
1. **Standard Bricks** — Glowing neon bricks (1 hit).
2. **Hard / Reinforced** — Heavy bricks with dynamic crack lines (2-3 hits).
3. **Unbreakable Steel** — Armored blocks with metallic rivets.
4. **TNT Explosive** — Explosive blocks triggering 3x3 chain detonations!
5. **Glass Bricks** — Translucent crystal blocks shattering into glass debris.
6. **Moving Bricks** — Horizontally oscillating obstacle bricks.
7. **Gold Spawner** — Guarantees a high-tier power-up drop.

### 🛡️ 8 Vector Power-Up Upgrades
- 🛡️ **Wide Paddle**: Expands paddle length by 50%.
- ⚡ **Laser Guns**: Equips dual laser cannons on paddle tips (`SPACE` / `LKM` to shoot).
- 🔮 **Multi-Ball (3x)**: Splits balls into 3 active energy spheres.
- 🔥 **Fireball**: Flame energy ball penetrating standard bricks without bouncing back.
- 🧲 **Sticky Magnet**: Catches the ball on impact for controlled launches.
- 🌌 **Bottom Shield**: Deploys a bottom forcefield net saving falling balls.
- ⏳ **Slow Motion**: Temporarily slows down ball speed.
- 💖 **Extra Life**: Awards +1 extra life.

### ⚙️ Bilingual Menu & Settings Persistence
- **Languages**: Full **English** and **Русский** localization support.
- **Settings Saved Automatically**: Language, Control mode, Sound FX toggle, Particle FX quality, and High Score persist across sessions in `config.json`.

### 🔊 Procedural Audio Synthesizer
Synthesizes all audio effects (laser shots, metal bounce, brick chimes, TNT explosions, powerup pickups, victory fanfare) dynamically in memory with zero external sound files required!

---

## 🎮 Controls

| Action | Mouse Mode | Keyboard Mode |
| :--- | :--- | :--- |
| **Move Paddle** | Move Mouse Cursor | `A` / `D` or `←` / `→` |
| **Launch Ball / Shoot Lasers** | Left Mouse Click | `SPACE` |
| **Toggle Control Mode** | `TAB` / `C` | `TAB` / `C` |
| **Pause Game** | `ESC` | `ESC` |
| **Open Settings** | `S` (on Main Menu) | `S` (on Main Menu) |

---

## 🚀 How to Run

### 🐧 Linux & macOS
```bash
./run.sh
```

### 🪟 Windows
Double-click `run.bat` or run in PowerShell:
```powershell
.\run.ps1
```

### 🐍 Or manually via Python
```bash
# 1. Create virtual environment & install dependencies
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install pygame-ce

# 2. Run game
python main.py
```

---

## 📄 License
This project is licensed under the [MIT License](LICENSE).

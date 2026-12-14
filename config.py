"""
Persistent Configuration and Localization Manager for Arkanoid Deluxe.
User preferences are stored in the operating system's per-user config folder.
"""
import json
from pathlib import Path

from paths import get_config_file

CONFIG_FILE = get_config_file()

DEFAULT_CONFIG = {
    "language": "en",           # "en" or "ru"
    "control_mode": 0,          # 0 = Mouse, 1 = Keyboard
    "sound_enabled": True,
    "music_enabled": True,
    "volume": 0.7,              # 0.0 to 1.0
    "particle_quality": "HIGH", # "HIGH", "MEDIUM", "LOW"
    "screen_shake": True,
    "high_score": 0,
}


class ConfigManager:
    def __init__(self, config_file=None):
        self.config_file = Path(config_file) if config_file is not None else CONFIG_FILE
        self.data = dict(DEFAULT_CONFIG)
        self.load()

    def load(self):
        if self.config_file.exists():
            try:
                with self.config_file.open("r", encoding="utf-8") as f:
                    saved = json.load(f)
                    self.data.update(saved)
            except Exception as e:
                print(f"[ConfigManager] Error loading config ({e}). Using defaults.")
        self._validate()

    def _validate(self):
        """Sanitize loaded values so a corrupted config can never crash the game."""
        if self.data.get("language") not in ("en", "ru"):
            self.data["language"] = DEFAULT_CONFIG["language"]
        if self.data.get("control_mode") not in (0, 1):
            self.data["control_mode"] = DEFAULT_CONFIG["control_mode"]
        if self.data.get("particle_quality") not in ("HIGH", "MEDIUM", "LOW"):
            self.data["particle_quality"] = DEFAULT_CONFIG["particle_quality"]
        for key in ("sound_enabled", "music_enabled", "screen_shake"):
            self.data[key] = bool(self.data.get(key, DEFAULT_CONFIG[key]))
        try:
            vol = float(self.data.get("volume", DEFAULT_CONFIG["volume"]))
        except (TypeError, ValueError):
            vol = DEFAULT_CONFIG["volume"]
        self.data["volume"] = max(0.0, min(1.0, vol))
        try:
            self.data["high_score"] = max(0, int(self.data.get("high_score", 0)))
        except (TypeError, ValueError):
            self.data["high_score"] = 0

    def save(self):
        try:
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            with self.config_file.open("w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"[ConfigManager] Error saving config ({e}).")

    def get(self, key):
        return self.data.get(key, DEFAULT_CONFIG.get(key))

    def set(self, key, value):
        self.data[key] = value
        self.save()


# Localization Dictionary
TRANSLATIONS = {
    "TITLE": {
        "en": "ARKANOID DELUXE",
        "ru": "АРКАНОИД ДЕЛЮКС"
    },
    "SUBTITLE": {
        "en": "A refined take on the arcade classic",
        "ru": "Классика аркад в новом исполнении"
    },
    "PLAY": {"en": "PLAY", "ru": "ИГРАТЬ"},
    "SETTINGS": {"en": "SETTINGS", "ru": "НАСТРОЙКИ"},
    "QUIT": {"en": "QUIT", "ru": "ВЫХОД"},
    "BACK": {"en": "BACK", "ru": "НАЗАД"},
    "RESUME": {"en": "RESUME", "ru": "ПРОДОЛЖИТЬ"},
    "RESTART": {"en": "RESTART", "ru": "ЗАНОВО"},
    "TO_MENU": {"en": "MAIN MENU", "ru": "В МЕНЮ"},
    "PLAY_AGAIN": {"en": "PLAY AGAIN", "ru": "ИГРАТЬ СНОВА"},
    "HIGH": {"en": "HIGH SCORE", "ru": "РЕКОРД"},
    "SCORE": {"en": "SCORE", "ru": "СЧЁТ"},
    "LEVEL": {"en": "LEVEL", "ru": "УРОВЕНЬ"},
    "COMBO": {"en": "COMBO", "ru": "КОМБО"},
    "NEW_RECORD": {"en": "NEW RECORD!", "ru": "НОВЫЙ РЕКОРД!"},
    "GAME_OVER": {"en": "GAME OVER", "ru": "ИГРА ОКОНЧЕНА"},
    "VICTORY": {"en": "VICTORY!", "ru": "ПОБЕДА!"},
    "LEVEL_CLEAR": {"en": "LEVEL CLEARED!", "ru": "УРОВЕНЬ ПРОЙДЕН!"},
    "CONTINUE": {"en": "Press SPACE / click to continue", "ru": "ПРОБЕЛ или клик, чтобы продолжить"},
    "NEXT_LEVEL": {"en": "Next: {name}", "ru": "Далее: {name}"},
    "LEVEL_BONUS": {"en": "Level bonus: +{pts}", "ru": "Бонус за уровень: +{pts}"},
    "PERFECT_BONUS": {"en": "Perfect clear: +{pts}", "ru": "Без потерь: +{pts}"},
    "STAT_BRICKS": {"en": "Bricks broken: {n}", "ru": "Разбито кирпичей: {n}"},
    "STAT_POWERUPS": {"en": "Power-ups caught: {n}", "ru": "Бонусов собрано: {n}"},
    "STAT_MAX_COMBO": {"en": "Best combo: {n}", "ru": "Лучшее комбо: {n}"},
    "LEVEL_ENDLESS": {"en": "Endless Zone", "ru": "Бесконечная Зона"},
    "PAUSED": {"en": "PAUSED", "ru": "ПАУЗА"},
    "HINT_RESUME": {"en": "[ESC] resume   [R] restart   [Q] menu", "ru": "[ESC] продолжить   [R] заново   [Q] в меню"},
    "LANGUAGE": {"en": "Language", "ru": "Язык"},
    "CONTROLS": {"en": "Control Mode", "ru": "Управление"},
    "CONTROL_MOUSE": {"en": "Mouse", "ru": "Мышь"},
    "CONTROL_KEYBOARD": {"en": "Keyboard", "ru": "Клавиатура"},
    "SOUND": {"en": "Sound FX", "ru": "Звуковые эффекты"},
    "MUSIC": {"en": "Music", "ru": "Музыка"},
    "VOLUME": {"en": "Volume", "ru": "Громкость"},
    "PARTICLES": {"en": "Particles", "ru": "Частицы"},
    "SCREEN_SHAKE": {"en": "Screen Shake", "ru": "Тряска экрана"},
    "RESET_HS": {"en": "Reset High Score", "ru": "Сбросить рекорд"},
    "HS_RESET_DONE": {"en": "High score reset", "ru": "Рекорд сброшен"},
    "ENABLED": {"en": "ON", "ru": "ВКЛ"},
    "DISABLED": {"en": "OFF", "ru": "ВЫКЛ"},
    "INSTRUCTIONS": [
        {"en": "Move: mouse or [A]/[D] / arrows", "ru": "Движение: мышь или [A]/[D] / стрелки"},
        {"en": "[SPACE / click] launch ball, shoot lasers", "ru": "[ПРОБЕЛ / клик] запуск мяча, стрельба"},
        {"en": "[TAB / C] switch mouse / keyboard", "ru": "[TAB / C] переключить мышь / клавиатуру"},
        {"en": "Catch capsules, avoid the red ones!", "ru": "Лови капсулы и избегай красных!"},
        {"en": "[ESC] pause   [S] settings", "ru": "[ESC] пауза   [S] настройки"},
    ],
    "POWERUPS": {
        "ENLARGE": {"en": "Wide Paddle", "ru": "Широкая Ракетка"},
        "LASER": {"en": "Laser Guns", "ru": "Лазерные Пушки"},
        "MULTIBALL": {"en": "Multi-Ball", "ru": "Мульти-Мяч"},
        "FIREBALL": {"en": "Fireball", "ru": "Огненный Шар"},
        "MAGNET": {"en": "Sticky Paddle", "ru": "Магнит"},
        "SHIELD": {"en": "Energy Shield", "ru": "Силовое Поле"},
        "SLOW": {"en": "Slow Motion", "ru": "Замедление"},
        "LIFE": {"en": "Extra Life", "ru": "Доп. Жизнь"},
        "SHRINK": {"en": "Narrow Paddle!", "ru": "Узкая Ракетка!"},
        "SPEED": {"en": "Speed Up!", "ru": "Ускорение!"},
    },
    "LEVEL_NAMES": [
        {"en": "First Steps", "ru": "Первые Шаги"},
        {"en": "Glass House", "ru": "Стеклянный Дом"},
        {"en": "Blast Mine", "ru": "Взрывная Шахта"},
        {"en": "The Bastion", "ru": "Бастион"},
        {"en": "The Conveyor", "ru": "Конвейер"},
        {"en": "The Fortress", "ru": "Крепость"},
        {"en": "Chaos Grid", "ru": "Сеть Хаоса"},
        {"en": "The Citadel", "ru": "Цитадель"},
    ],
}

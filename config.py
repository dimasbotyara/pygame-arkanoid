"""
Persistent Configuration and Localization Manager for Cyberpunk Arkanoid
Saves and loads user preferences to 'config.json' in the project directory.
"""
import os
import json

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

DEFAULT_CONFIG = {
    "language": "en",           # "en" or "ru"
    "control_mode": 0,          # 0 = Mouse, 1 = Keyboard
    "sound_enabled": True,
    "sound_volume": 0.6,        # 0.0 to 1.0
    "particle_quality": "HIGH", # "HIGH", "MEDIUM", "LOW"
    "high_score": 0
}

class ConfigManager:
    def __init__(self):
        self.data = dict(DEFAULT_CONFIG)
        self.load()

    def load(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                    self.data.update(saved)
            except Exception as e:
                print(f"[ConfigManager] Error loading config ({e}). Using defaults.")

    def save(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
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
        "en": "CYBERPUNK ARKANOID",
        "ru": "КИБЕРПАНК АРКАНОИД"
    },
    "SUBTITLE": {
        "en": "Advanced Physics & High-Tech Visual Effects",
        "ru": "Продвинутая Физика и Высокотехнологичные Эффекты"
    },
    "START_GAME": {
        "en": "PRESS SPACE / CLICK TO START",
        "ru": "НАЖМИТЕ ПРОБЕЛ ИЛИ КЛИК ДЛЯ СТАРТА"
    },
    "SETTINGS": {
        "en": "SETTINGS",
        "ru": "НАСТРОЙКИ"
    },
    "LANGUAGE": {
        "en": "Language",
        "ru": "Язык"
    },
    "CONTROLS": {
        "en": "Control Mode",
        "ru": "Управление"
    },
    "CONTROL_MOUSE": {
        "en": "Mouse (Cursor)",
        "ru": "Мышь (Курсор)"
    },
    "CONTROL_KEYBOARD": {
        "en": "Keyboard (A/D or Arrows)",
        "ru": "Клавиатура (A/D или Стрелки)"
    },
    "SOUND": {
        "en": "Sound FX",
        "ru": "Звуковые Эффекты"
    },
    "ENABLED": {
        "en": "ON",
        "ru": "ВКЛ"
    },
    "DISABLED": {
        "en": "OFF",
        "ru": "ВЫКЛ"
    },
    "PARTICLES": {
        "en": "Particle FX",
        "ru": "Частицы (Эффекты)"
    },
    "SAVE_BACK": {
        "en": "SAVE & RETURN",
        "ru": "СОХРАНИТЬ И ВЫЙТИ"
    },
    "PAUSED": {
        "en": "PAUSED",
        "ru": "ПАУЗА"
    },
    "RESUME": {
        "en": "Press [ESC] to Resume",
        "ru": "Нажмите [ESC] для продолжения"
    },
    "RESTART": {
        "en": "Press [R] to Restart Level",
        "ru": "Нажмите [R] для перезапуска уровня"
    },
    "TOGGLE_CTRL": {
        "en": "Press [TAB / C] to Switch Controls",
        "ru": "Нажмите [TAB / C] для смены управления"
    },
    "QUIT_MENU": {
        "en": "Press [Q] for Main Menu",
        "ru": "Нажмите [Q] для главного меню"
    },
    "GAME_OVER": {
        "en": "GAME OVER",
        "ru": "ИГРА ОКОНЧЕНА"
    },
    "VICTORY": {
        "en": "VICTORY UNLOCKED!",
        "ru": "ПОБЕДА РАЗБЛОКИРОВАНА!"
    },
    "LEVEL_CLEAR": {
        "en": "LEVEL CLEARED!",
        "ru": "УРОВЕНЬ ПРОЙДЕН!"
    },
    "CONTINUE": {
        "en": "Click or Press SPACE to Continue",
        "ru": "Кликните или нажмите ПРОБЕЛ для продолжения"
    },
    "SCORE": {
        "en": "SCORE",
        "ru": "СЧЁТ"
    },
    "HIGH": {
        "en": "HIGH",
        "ru": "РЕКОРД"
    },
    "LEVEL": {
        "en": "LEVEL",
        "ru": "УРОВЕНЬ"
    },
    "COMBO": {
        "en": "COMBO",
        "ru": "КОМБО"
    },
    "INSTRUCTIONS": [
        {
            "en": "Control Mode: {ctrl}",
            "ru": "Режим управления: {ctrl}"
        },
        {
            "en": "Press [TAB / C] to Toggle Mouse / Keyboard Controls",
            "ru": "Нажмите [TAB / C] для смены Мыши / Клавиатуры"
        },
        {
            "en": "Press [SPACE / Left Click] to Launch Ball / Shoot Lasers",
            "ru": "Нажмите [ПРОБЕЛ / ЛКМ] для запуска мяча или стрельбы"
        },
        {
            "en": "Collect Power-ups: Wide Paddle, Lasers, Multi-ball & TNT!",
            "ru": "Собирайте бонусы: Широкая ракетка, Лазеры, Мульти-мяч и TNT!"
        },
        {
            "en": "Press [S] for Settings  |  [ESC] to Pause",
            "ru": "Нажмите [S] для Настроек  |  [ESC] для Паузы"
        }
    ],
    "POWERUPS": {
        "ENLARGE": {"en": "Wide Paddle", "ru": "Широкая Ракетка"},
        "LASER": {"en": "Laser Guns", "ru": "Лазерные Пушки"},
        "MULTIBALL": {"en": "3x Multi-Ball", "ru": "Мульти-Мяч (3x)"},
        "FIREBALL": {"en": "Fireball", "ru": "Огненный Шар"},
        "MAGNET": {"en": "Sticky Magnet", "ru": "Магнит"},
        "SHIELD": {"en": "Bottom Shield", "ru": "Силовое Поле"},
        "SLOW": {"en": "Slow Motion", "ru": "Замедление"},
        "LIFE": {"en": "Extra Life", "ru": "Доп. Жизнь"}
    }
}

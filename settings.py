"""
Game Settings and Configuration Constants for Cyberpunk Arkanoid
"""
import pygame

# Screen Dimensions
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 750
FPS = 60

# Colors (Neon Cyberpunk Palette)
COLOR_BG = (10, 12, 24)
COLOR_GRID = (25, 30, 55)

# Neon Color Palette
COLOR_CYAN = (0, 240, 255)
COLOR_MAGENTA = (255, 0, 150)
COLOR_YELLOW = (255, 220, 0)
COLOR_GREEN = (0, 255, 128)
COLOR_ORANGE = (255, 100, 0)
COLOR_PURPLE = (170, 0, 255)
COLOR_RED = (255, 30, 60)
COLOR_WHITE = (245, 245, 255)
COLOR_GOLD = (255, 215, 0)
COLOR_GRAY = (120, 130, 150)
COLOR_DARK_GRAY = (40, 45, 60)

# Brick Colors by Type
BRICK_COLORS = {
    "standard_cyan": COLOR_CYAN,
    "standard_magenta": COLOR_MAGENTA,
    "standard_green": COLOR_GREEN,
    "standard_orange": COLOR_ORANGE,
    "hard": COLOR_YELLOW,
    "unbreakable": COLOR_GRAY,
    "explosive": COLOR_RED,
    "glass": (180, 240, 255),
    "moving": COLOR_PURPLE,
    "spawner": COLOR_GOLD,
}

# Brick Dimensions
BRICK_WIDTH = 76
BRICK_HEIGHT = 26
BRICK_PADDING = 6
BRICK_ROWS = 7
BRICK_COLS = 11
BRICK_OFFSET_TOP = 80
BRICK_OFFSET_LEFT = (SCREEN_WIDTH - (BRICK_COLS * (BRICK_WIDTH + BRICK_PADDING) - BRICK_PADDING)) // 2

# Paddle Settings
PADDLE_WIDTH_DEFAULT = 120
PADDLE_HEIGHT = 18
PADDLE_Y = SCREEN_HEIGHT - 50
PADDLE_SPEED = 12
PADDLE_ACCEL = 1.8
PADDLE_FRICTION = 0.82

# Ball Settings
BALL_RADIUS = 9
BALL_BASE_SPEED = 7.5
BALL_MAX_SPEED = 14.0
BALL_MIN_Y_SPEED = 2.5

# Laser Settings
LASER_SPEED = 16
LASER_COOLDOWN = 15  # frames

# Power-up Settings
POWERUP_SPEED = 3.2
POWERUP_RADIUS = 14
POWERUP_DURATION = 600  # frames (~10 seconds)

# Types of Power-ups
POWERUP_TYPES = [
    ("ENLARGE", COLOR_GREEN, "🛡️", "Wide Paddle"),
    ("LASER", COLOR_RED, "⚡", "Laser Guns"),
    ("MULTIBALL", COLOR_GOLD, "🔮", "3x Balls"),
    ("FIREBALL", COLOR_ORANGE, "🔥", "Fireball"),
    ("MAGNET", COLOR_CYAN, "🧲", "Sticky Paddle"),
    ("SHIELD", COLOR_PURPLE, "🌌", "Bottom Shield"),
    ("SLOW", COLOR_MAGENTA, "⏳", "Slow Ball"),
    ("LIFE", COLOR_YELLOW, "💖", "Extra Life")
]

# Control Settings
CONTROL_MOUSE = 0
CONTROL_KEYBOARD = 1

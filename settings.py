"""
Game Settings and Configuration Constants — Arkanoid Deluxe (Matte Arcade Edition)
All visuals are deliberately soft & muted: no neon glows, no grid, gentle contrast.
"""

# Screen Dimensions
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 750
FPS = 60

# Fallback font stack — only used if the bundled fonts/ files are missing
FONT_STACK = "dejavusans,segoeui,verdana,arial,helvetica"

# ---------------------------------------------------------------------------
# Layout: HUD bar, side walls, play area
# ---------------------------------------------------------------------------
HUD_HEIGHT = 42
WALL_W = 14
PLAY_LEFT = WALL_W
PLAY_RIGHT = SCREEN_WIDTH - WALL_W
PLAY_TOP = HUD_HEIGHT
PLAY_BOTTOM = SCREEN_HEIGHT

# ---------------------------------------------------------------------------
# Palette — matte, warm & calm
# ---------------------------------------------------------------------------
# Background gradient (top -> bottom)
BG_TOP = (32, 35, 46)
BG_BOTTOM = (16, 18, 25)
VIGNETTE_STRENGTH = 110

# Core UI colors
TEXT_PRIMARY = (236, 239, 246)
TEXT_MUTED = (152, 160, 178)
TEXT_FAINT = (104, 112, 130)

PANEL_COLOR = (36, 40, 52)
PANEL_LIGHT = (48, 53, 68)
PANEL_DARK = (25, 28, 37)
EDGE_DARK = (12, 14, 19)
WALL_COLOR = (38, 42, 55)
WALL_EDGE = (66, 73, 94)
SHADOW_ALPHA = 70

# Accents (muted but distinct)
ACCENT_AMBER = (230, 172, 92)
ACCENT_GREEN = (130, 178, 112)
ACCENT_RED = (208, 98, 90)
ACCENT_BLUE = (112, 156, 202)
ACCENT_PURPLE = (152, 130, 194)
ACCENT_GOLD = (210, 178, 98)
ACCENT_TEAL = (100, 164, 156)
ACCENT_ROSE = (198, 112, 130)

# ---------------------------------------------------------------------------
# Bricks
# ---------------------------------------------------------------------------
BRICK_WIDTH = 76
BRICK_HEIGHT = 26
BRICK_PADDING = 6
BRICK_COLS = 11
PITCH_X = BRICK_WIDTH + BRICK_PADDING          # horizontal cell size
PITCH_Y = BRICK_HEIGHT + BRICK_PADDING         # vertical cell size
BRICK_OFFSET_TOP = 84
BRICK_OFFSET_LEFT = (SCREEN_WIDTH - (BRICK_COLS * PITCH_X - BRICK_PADDING)) // 2

BRICK_COLORS = {
    "std_blue": ACCENT_BLUE,
    "std_rose": ACCENT_ROSE,
    "std_green": ACCENT_GREEN,
    "std_amber": ACCENT_AMBER,
    "hard": ACCENT_GOLD,
    "unbreakable": (94, 100, 114),
    "explosive": ACCENT_RED,
    "glass": (176, 208, 224),
    "moving": ACCENT_PURPLE,
    "spawner": ACCENT_TEAL,
}

# Points awarded per brick type
BRICK_POINTS = {
    "std_blue": 100,
    "std_rose": 100,
    "std_green": 100,
    "std_amber": 100,
    "hard": 200,
    "unbreakable": 0,
    "explosive": 250,
    "glass": 150,
    "moving": 200,
    "spawner": 200,
}

# Explosion chain radius (px) for TNT bricks
EXPLOSION_RADIUS = 130

# ---------------------------------------------------------------------------
# Paddle
# ---------------------------------------------------------------------------
PADDLE_WIDTH_DEFAULT = 120
PADDLE_HEIGHT = 16
PADDLE_Y = SCREEN_HEIGHT - 52
PADDLE_SPEED = 11.5
PADDLE_ACCEL = 1.7
PADDLE_FRICTION = 0.82

# ---------------------------------------------------------------------------
# Ball
# ---------------------------------------------------------------------------
BALL_RADIUS = 8
BALL_BASE_SPEED = 6.6
BALL_SPEED_PER_LEVEL = 0.14       # slight ramp per level
BALL_MAX_SPEED = 11.5
BALL_MIN_Y_SPEED = 2.3            # never allow (near-)horizontal flight
MAX_BALLS = 12                    # hard cap for multi-ball
BALL_MAX_STUCK_FRAMES = 240       # auto-launch after ~4 s

# ---------------------------------------------------------------------------
# Lasers
# ---------------------------------------------------------------------------
LASER_SPEED = 14
LASER_COOLDOWN = 16               # frames

# ---------------------------------------------------------------------------
# Power-ups
# ---------------------------------------------------------------------------
POWERUP_SPEED = 2.6
POWERUP_RADIUS = 13
POWERUP_DURATION = 540            # frames (~9 s)
POWERUP_DROP_CHANCE = 0.22        # normal brick drop chance
# (code, color, weight, is_bad)
POWERUP_TYPES = [
    ("ENLARGE", ACCENT_GREEN, 1.0, False),
    ("LASER", ACCENT_RED, 1.0, False),
    ("MULTIBALL", ACCENT_GOLD, 1.0, False),
    ("FIREBALL", ACCENT_AMBER, 0.8, False),
    ("MAGNET", ACCENT_TEAL, 0.9, False),
    ("SHIELD", ACCENT_BLUE, 0.8, False),
    ("SLOW", ACCENT_PURPLE, 0.7, False),
    ("LIFE", ACCENT_ROSE, 0.45, False),
    ("SHRINK", ACCENT_RED, 0.55, True),
    ("SPEED", ACCENT_RED, 0.55, True),
]

# Shield power-up
SHIELD_MAX_HP = 2

# ---------------------------------------------------------------------------
# Control Settings
# ---------------------------------------------------------------------------
CONTROL_MOUSE = 0
CONTROL_KEYBOARD = 1

# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
SCORE_LEVEL_CLEAR = 500
SCORE_PERFECT_CLEAR = 1000
SCORE_POWERUP_CATCH = 150
COMBO_DIVISOR = 4                 # combo tier = 1 + combo // COMBO_DIVISOR
COMBO_MAX_MULT = 5

# Number of handcrafted levels (beyond that: procedural)
LEVEL_COUNT = 8

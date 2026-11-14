"""
Power-Up Capsules for Arkanoid Deluxe: pre-rendered matte capsules with clean
vector icons. No pygame.draw.arc anywhere (it crashes on old pygame builds),
no emoji glyphs (they can crash old SDL_ttf) — shapes only, safe everywhere.
"""
import math
import random
import pygame
from settings import (
    POWERUP_RADIUS, POWERUP_SPEED, POWERUP_TYPES, SCREEN_HEIGHT,
    PANEL_DARK, ACCENT_RED,
)
from ui import lighten, darken

# ---------------------------------------------------------------------------
# Icon drawing (pure shapes — safe on every pygame/SDL_ttf version)
# ---------------------------------------------------------------------------
def draw_icon(surface, code, cx, cy, color):
    """Draw the vector icon of a power-up centered at (cx, cy)."""
    if code == "ENLARGE":
        pygame.draw.line(surface, color, (cx - 7, cy), (cx + 7, cy), 2)
        pygame.draw.polygon(surface, color, [(cx - 8, cy), (cx - 3, cy - 4), (cx - 3, cy + 4)])
        pygame.draw.polygon(surface, color, [(cx + 8, cy), (cx + 3, cy - 4), (cx + 3, cy + 4)])

    elif code == "SHRINK":
        pygame.draw.line(surface, color, (cx - 7, cy), (cx + 7, cy), 2)
        pygame.draw.polygon(surface, color, [(cx - 1, cy), (cx - 6, cy - 4), (cx - 6, cy + 4)])
        pygame.draw.polygon(surface, color, [(cx + 1, cy), (cx + 6, cy - 4), (cx + 6, cy + 4)])

    elif code == "LASER":
        for dx in (-4, 4):
            pygame.draw.rect(surface, color, (cx + dx - 1, cy - 6, 3, 11), border_radius=1)
            pygame.draw.circle(surface, lighten(color, 0.4), (cx + dx, cy - 6), 2)

    elif code == "MULTIBALL":
        for px, py in ((0, -5), (-5, 4), (5, 4)):
            pygame.draw.circle(surface, color, (cx + px, cy + py), 3)
            pygame.draw.circle(surface, lighten(color, 0.45), (cx + px - 1, cy + py - 1), 1)

    elif code == "FIREBALL":
        pts = [(cx, cy - 8), (cx + 4, cy - 3), (cx + 7, cy + 2), (cx + 3, cy + 7),
               (cx - 3, cy + 7), (cx - 7, cy + 2), (cx - 4, cy - 3)]
        pygame.draw.polygon(surface, color, pts)
        pygame.draw.circle(surface, lighten(color, 0.45), (cx, cy + 1), 3)

    elif code == "MAGNET":
        # U-shape built from a filled polygon (no arcs)
        pts = [
            (cx - 7, cy - 7), (cx - 3, cy - 7), (cx - 3, cy + 1),
            (cx + 3, cy + 1), (cx + 3, cy - 7), (cx + 7, cy - 7),
            (cx + 7, cy + 5), (cx - 7, cy + 5),
        ]
        pygame.draw.polygon(surface, color, pts)
        pygame.draw.rect(surface, (235, 235, 240), (cx - 8, cy + 3, 5, 3))
        pygame.draw.rect(surface, (235, 235, 240), (cx + 3, cy + 3, 5, 3))

    elif code == "SHIELD":
        pts = [(cx - 8, cy - 7), (cx + 8, cy - 7), (cx + 8, cy),
               (cx, cy + 8), (cx - 8, cy)]
        pygame.draw.polygon(surface, color, pts)
        pygame.draw.line(surface, lighten(color, 0.4), (cx, cy - 4), (cx, cy + 3), 2)

    elif code == "SLOW":
        pygame.draw.polygon(surface, color, [(cx - 6, cy - 7), (cx + 6, cy - 7), (cx, cy)])
        pygame.draw.polygon(surface, color, [(cx, cy), (cx + 6, cy + 7), (cx - 6, cy + 7)])
        pygame.draw.line(surface, (230, 230, 236), (cx - 7, cy - 7), (cx + 7, cy - 7), 2)
        pygame.draw.line(surface, (230, 230, 236), (cx - 7, cy + 7), (cx + 7, cy + 7), 2)

    elif code == "SPEED":
        for dx in (-6, 1):
            pygame.draw.polygon(surface, color, [(cx + dx, cy - 7), (cx + dx + 6, cy), (cx + dx, cy + 7)])

    elif code == "LIFE":
        pygame.draw.circle(surface, color, (cx - 3, cy - 2), 4)
        pygame.draw.circle(surface, color, (cx + 3, cy - 2), 4)
        pygame.draw.polygon(surface, color, [(cx - 7, cy), (cx + 7, cy), (cx, cy + 8)])
        pygame.draw.circle(surface, lighten(color, 0.45), (cx - 4, cy - 3), 1)


# ---------------------------------------------------------------------------
# Capsule sprite cache
# ---------------------------------------------------------------------------
_capsule_cache = {}


def _get_capsule_sprite(code, color, is_bad):
    key = (code, color, is_bad)
    sprite = _capsule_cache.get(key)
    if sprite is None:
        r = POWERUP_RADIUS
        size = r * 2 + 10
        canvas = pygame.Surface((size, size), pygame.SRCALPHA)
        cx = cy = size // 2
        # baked soft shadow
        pygame.draw.circle(canvas, (0, 0, 0, 55), (cx + 1, cy + 3), r)
        # body & ring
        body = (52, 44, 46) if is_bad else (46, 50, 62)
        ring = ACCENT_RED if is_bad else color
        pygame.draw.circle(canvas, body, (cx, cy), r)
        pygame.draw.circle(canvas, ring, (cx, cy), r, width=2)
        pygame.draw.circle(canvas, (*lighten(ring, 0.25),), (cx, cy - r + 4), 2)
        # icon
        draw_icon(canvas, code, cx, cy, ring if not is_bad else lighten(ring, 0.25))
        sprite = canvas
        _capsule_cache[key] = sprite
    return sprite


# ---------------------------------------------------------------------------
# PowerUp entity
# ---------------------------------------------------------------------------
class PowerUp:
    def __init__(self, x, y, p_type=None, force_good=False):
        self.x = float(x)
        self.y = float(y)
        self.radius = POWERUP_RADIUS
        self.speed = POWERUP_SPEED
        self.bob = random.uniform(0, math.pi * 2)

        if p_type is None:
            if force_good:
                pool = [pt for pt in POWERUP_TYPES if not pt[3]]
            else:
                pool = POWERUP_TYPES
            weights = [pt[2] for pt in pool]
            chosen = random.choices(pool, weights=weights, k=1)[0]
        else:
            chosen = next((pt for pt in POWERUP_TYPES if pt[0] == p_type), POWERUP_TYPES[0])

        self.type_code = chosen[0]
        self.color = chosen[1]
        self.is_bad = chosen[3]

        self.rect = pygame.Rect(int(self.x) - self.radius, int(self.y) - self.radius,
                                self.radius * 2, self.radius * 2)

    @property
    def is_good(self):
        return not self.is_bad

    def update(self):
        self.y += self.speed
        self.bob += 0.07
        self.rect.x = int(self.x) - self.radius
        self.rect.y = int(self.y) - self.radius
        return self.y < SCREEN_HEIGHT + 30

    def draw(self, surface, offset_x=0, offset_y=0):
        sprite = _get_capsule_sprite(self.type_code, self.color, self.is_bad)
        bob_y = math.sin(self.bob) * 1.5
        surface.blit(sprite, (int(self.x + offset_x) - sprite.get_width() // 2,
                              int(self.y + offset_y + bob_y) - sprite.get_height() // 2))

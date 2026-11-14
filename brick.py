"""
Brick Classes, Sprite Pre-rendering & Behavioral Logic for Arkanoid Deluxe.
Every brick look is rendered once into a cached sprite (with an integrated soft
shadow), so per-frame drawing is just two blits — fast and stable.
"""
import math
import random
import pygame
from settings import (
    BRICK_WIDTH, BRICK_HEIGHT, BRICK_COLORS, BRICK_POINTS,
    PANEL_DARK, EDGE_DARK, TEXT_PRIMARY,
)
from ui import lighten, darken, color_mix, get_font
from settings import BG_TOP

# ---------------------------------------------------------------------------
# Sprite cache
# ---------------------------------------------------------------------------
_sprite_cache = {}


def get_brick_sprite(b_type, damage_stage=0):
    """Return cached (Surface) sprite for a brick type & damage state."""
    key = (b_type, damage_stage)
    sprite = _sprite_cache.get(key)
    if sprite is None:
        sprite = _build_sprite(b_type, damage_stage)
        _sprite_cache[key] = sprite
    return sprite


def _draw_body(surface, rect, base, radius=5):
    """Standard matte brick body: base fill, top bevel, bottom shade, outline."""
    pygame.draw.rect(surface, base, rect, border_radius=radius)

    # Top bevel highlight
    bevel_h = max(3, rect.h // 3)
    pygame.draw.rect(surface, (*lighten(base, 0.18), 140), (rect.x, rect.y, rect.w, bevel_h), border_radius=radius)
    # Fix bevel bottom edge to be straight inside rounded corners
    pygame.draw.rect(surface, (*lighten(base, 0.18), 140), (rect.x, rect.y + bevel_h // 2, rect.w, bevel_h - bevel_h // 2))

    # Bottom shade
    shade_h = max(3, rect.h // 4)
    pygame.draw.rect(surface, (*darken(base, 0.28), 120), (rect.x, rect.bottom - shade_h, rect.w, shade_h))

    # Outline
    pygame.draw.rect(surface, darken(base, 0.45), rect, width=1, border_radius=radius)

    # Tiny top-left glint line
    pygame.draw.line(surface, (*lighten(base, 0.35), 120),
                     (rect.x + 4, rect.y + 2), (rect.right - 6, rect.y + 2), 1)


def _build_sprite(b_type, damage_stage=0):
    W, H = BRICK_WIDTH, BRICK_HEIGHT
    canvas = pygame.Surface((W + 4, H + 5), pygame.SRCALPHA)

    # Soft drop shadow baked into the sprite
    shadow = pygame.Rect(2, 3, W, H)
    pygame.draw.rect(canvas, (0, 0, 0, 55), shadow, border_radius=5)

    rect = pygame.Rect(0, 0, W, H)
    base = BRICK_COLORS.get(b_type, (120, 130, 150))

    if b_type == "unbreakable":
        # Brushed graphite steel with rivets
        pygame.draw.rect(canvas, base, rect, border_radius=5)
        for i in range(1, 4):
            y = rect.y + i * (H // 4)
            shade = lighten(base, 0.10) if i % 2 else darken(base, 0.10)
            pygame.draw.line(canvas, (*shade, 130), (rect.x + 3, y), (rect.right - 3, y), 1)
        pygame.draw.rect(canvas, darken(base, 0.5), rect, width=1, border_radius=5)
        pygame.draw.line(canvas, (*lighten(base, 0.3), 140), (rect.x + 4, rect.y + 3), (rect.right - 4, rect.y + 3), 1)
        for cx in (rect.x + 7, rect.right - 7):
            pygame.draw.circle(canvas, darken(base, 0.35), (cx, rect.centery), 3)
            pygame.draw.circle(canvas, lighten(base, 0.25), (cx - 1, rect.centery - 1), 1)

    elif b_type == "explosive":
        _draw_body(canvas, rect, base)
        # Diagonal hazard stripes, clipped inside a rounded area
        clip = canvas.get_rect().clip(rect.inflate(-6, -8))
        canvas.set_clip(clip)
        stripe = darken(base, 0.35)
        for sx in range(-H, W + H, 14):
            pygame.draw.line(canvas, (*stripe, 150),
                             (rect.x + sx, rect.bottom), (rect.x + sx + H, rect.top), 5)
        canvas.set_clip(None)
        # Warning triangle icon
        cx, cy = rect.centerx, rect.centery
        tri = [(cx, cy - 6), (cx + 7, cy + 5), (cx - 7, cy + 5)]
        pygame.draw.polygon(canvas, (235, 205, 120), tri)
        pygame.draw.line(canvas, (60, 40, 20), (cx, cy - 1), (cx, cy + 2), 2)
        pygame.draw.circle(canvas, (60, 40, 20), (cx, cy + 3), 1)

    elif b_type == "glass":
        # Translucent icy glass
        glass = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.rect(glass, (*base, 90), glass.get_rect(), border_radius=5)
        pygame.draw.rect(glass, (*lighten(base, 0.4), 190), glass.get_rect(), width=1, border_radius=5)
        # Diagonal shine strokes
        pygame.draw.line(glass, (255, 255, 255, 110), (8, H - 4), (20, 4), 3)
        pygame.draw.line(glass, (255, 255, 255, 70), (18, H - 4), (34, 4), 2)
        pygame.draw.line(glass, (255, 255, 255, 90), (W - 14, H - 4), (W - 6, 8), 2)
        canvas.blit(glass, rect.topleft)

    elif b_type == "moving":
        _draw_body(canvas, rect, base)
        # Motion chevrons
        cx, cy = rect.centerx, rect.centery
        for dx in (-1, 1):
            pts = [(cx + dx * 3, cy - 5), (cx + dx * 8, cy), (cx + dx * 3, cy + 5)]
            pygame.draw.polygon(canvas, (*darken(base, 0.4), 200), pts)
            pts2 = [(cx + dx * 9, cy - 5), (cx + dx * 14, cy), (cx + dx * 9, cy + 5)]
            pygame.draw.polygon(canvas, (*lighten(base, 0.3), 160), pts2)

    elif b_type == "spawner":
        _draw_body(canvas, rect, base)
        # "?" glyph rendered once into the sprite
        q = get_font(16, bold=True).render("?", True, (26, 44, 42))
        canvas.blit(q, q.get_rect(center=rect.center))

    else:
        # Standard & hard bricks
        _draw_body(canvas, rect, base)

        if damage_stage > 0:
            # Cracked look for damaged hard bricks
            crack_col = (*darken(base, 0.55), 230)
            cx, cy = rect.centerx, rect.centery
            pygame.draw.line(canvas, crack_col, (rect.x + 10, rect.y + 3), (cx - 6, cy), 2)
            pygame.draw.line(canvas, crack_col, (cx - 6, cy), (rect.right - 8, rect.bottom - 3), 2)
            pygame.draw.line(canvas, crack_col, (cx - 6, cy), (cx + 4, rect.y + 5), 2)
            pygame.draw.line(canvas, crack_col, (cx + 4, rect.y + 5), (rect.x + 6, rect.bottom - 5), 1)
            pygame.draw.circle(canvas, crack_col, (cx - 6, cy), 2)

    return canvas


# ---------------------------------------------------------------------------
# Brick entity
# ---------------------------------------------------------------------------
class Brick:
    def __init__(self, x, y, b_type="std_blue", width=BRICK_WIDTH, height=BRICK_HEIGHT):
        self.orig_x = float(x)
        self.x = float(x)
        self.y = float(y)
        self.width = width
        self.height = height
        self.b_type = b_type
        self.rect = pygame.Rect(int(x), int(y), width, height)

        # Defaults; overridden per type below
        self.max_hp = 1
        self.hp = 1
        self.points = BRICK_POINTS.get(b_type, 100)
        self.is_unbreakable = False
        self.is_explosive = False
        self.is_moving = False
        self.move_speed = 0.9
        self.move_range = 0          # symmetric oscillation range, computed from clearance
        self.move_dir = 1
        self.phase = random.uniform(0, math.pi * 2)

        if b_type == "hard":
            self.max_hp = 2
            self.hp = 2
        elif b_type == "unbreakable":
            self.max_hp = 999
            self.hp = 999
            self.is_unbreakable = True
            self.points = 0
        elif b_type == "explosive":
            self.is_explosive = True
        elif b_type == "moving":
            self.is_moving = True

    # ------------------------------------------------------------------
    def set_movement(self, move_range, speed=None):
        """Configure oscillation. move_range is clamped to be overlap-safe by the builder."""
        self.move_range = max(0.0, float(move_range))
        if speed is not None:
            self.move_speed = speed

    def damage_stage(self):
        """Sprite variant index for damaged bricks."""
        if self.max_hp > 1 and self.hp < self.max_hp:
            return 1
        return 0

    def color(self):
        """Base palette color for this brick type (used for score popups & FX)."""
        return BRICK_COLORS.get(self.b_type, (150, 156, 170))

    def update(self):
        """Advance animation / oscillation. Called once per frame by the game loop."""
        if self.is_moving and self.move_range > 0:
            self.phase += 0.02 * self.move_speed
            self.x = self.orig_x + math.sin(self.phase) * self.move_range
            self.rect.x = int(self.x)

    def hit(self, damage=1, force_destroy=False):
        """Register a hit. Returns True if the brick should be destroyed."""
        if self.is_unbreakable and not force_destroy:
            return False
        self.hp -= damage
        return self.hp <= 0 or force_destroy

    def contains_point(self, px, py):
        return self.rect.collidepoint(px, py)

    def draw(self, surface, offset_x=0, offset_y=0):
        sprite = get_brick_sprite(self.b_type, self.damage_stage())
        surface.blit(sprite, (self.rect.x + offset_x - 2, self.rect.y + offset_y - 2))

        # Explosive bricks get a subtle pulsing hint (alpha on a cached overlay)
        if self.is_explosive:
            overlay = get_brick_sprite("explosive", 2)  # pre-built pulse overlay
            alpha = int(46 + 34 * math.sin(pygame.time.get_ticks() * 0.004 + self.phase))
            overlay.set_alpha(max(20, alpha))
            surface.blit(overlay, (self.rect.x + offset_x - 2, self.rect.y + offset_y - 2))


def _build_explosive_pulse_overlay():
    """A faint light overlay used to animate explosive bricks."""
    W, H = BRICK_WIDTH, BRICK_HEIGHT
    canvas = pygame.Surface((W + 4, H + 5), pygame.SRCALPHA)
    rect = pygame.Rect(2, 2, W, H)
    pygame.draw.rect(canvas, (255, 230, 180, 255), rect, border_radius=5)
    return canvas


_sprite_cache[("explosive", 2)] = _build_explosive_pulse_overlay()

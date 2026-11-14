"""
Paddle Class for Arkanoid Deluxe: smooth mouse/keyboard control, laser cannons,
power-up states with visible timers, and a pre-rendered matte sprite.
"""
import math
import random
import pygame
from settings import (
    PADDLE_WIDTH_DEFAULT, PADDLE_HEIGHT, PADDLE_Y, SCREEN_WIDTH,
    PADDLE_SPEED, PADDLE_ACCEL, PADDLE_FRICTION,
    LASER_SPEED, LASER_COOLDOWN, POWERUP_DURATION, POWERUP_TYPES,
    ACCENT_BLUE, ACCENT_GREEN, ACCENT_RED, ACCENT_TEAL,
    PLAY_LEFT, PLAY_RIGHT, HUD_HEIGHT,
)
from ui import lighten, darken
from particles import ParticleManager  # noqa: F401 (type hint only)

# ---------------------------------------------------------------------------
# Paddle sprite cache: (width_bucket, accent) -> Surface
# ---------------------------------------------------------------------------
_paddle_sprites = {}


def _get_paddle_sprite(width, accent):
    bucket = int(width) // 2 * 2
    key = (bucket, accent)
    sprite = _paddle_sprites.get(key)
    if sprite is None:
        canvas = pygame.Surface((bucket + 10, PADDLE_HEIGHT + 12), pygame.SRCALPHA)
        # Soft baked shadow
        pygame.draw.rect(canvas, (0, 0, 0, 60), (7, 8, bucket, PADDLE_HEIGHT), border_radius=8)
        body = pygame.Rect(5, 4, bucket, PADDLE_HEIGHT)
        # Matte body with darker core and accent frame
        pygame.draw.rect(canvas, (44, 48, 62), body, border_radius=8)
        pygame.draw.rect(canvas, darken((44, 48, 62), 0.35), body, border_radius=8)
        pygame.draw.rect(canvas, accent, body, width=2, border_radius=8)
        # Accent strip in the middle
        strip_w = max(20, int(bucket * 0.5))
        strip = pygame.Rect(body.centerx - strip_w // 2, body.y + 5, strip_w, 4)
        pygame.draw.rect(canvas, accent, strip, border_radius=2)
        pygame.draw.rect(canvas, (*lighten(accent, 0.3),), (strip.x, strip.y, strip.w, 2), border_radius=2)
        # Rounded end caps highlight
        for cap_x in (body.x + 3, body.right - 5):
            pygame.draw.rect(canvas, (*lighten(accent, 0.25), 180),
                             (cap_x, body.y + 3, 2, PADDLE_HEIGHT - 6), border_radius=1)
        _paddle_sprites[key] = sprite = canvas
    return sprite


class LaserBeam:
    def __init__(self, x, y):
        self.x = x
        self.y = float(y)
        self.width = 4
        self.height = 12
        self.rect = pygame.Rect(int(x) - 2, int(y), self.width, self.height)
        self.speed = LASER_SPEED

    def update(self):
        self.y -= self.speed
        self.rect.y = int(self.y)
        return self.y > HUD_HEIGHT - 20

    def draw(self, surface, offset_x=0, offset_y=0):
        draw_rect = pygame.Rect(self.rect.x + int(offset_x), self.rect.y + int(offset_y),
                                self.width, self.height)
        pygame.draw.rect(surface, (200, 92, 84), draw_rect, border_radius=2)
        pygame.draw.rect(surface, (246, 226, 210), (draw_rect.x + 1, draw_rect.y, 2, draw_rect.h),
                         border_radius=1)


class Paddle:
    def __init__(self):
        self.width = float(PADDLE_WIDTH_DEFAULT)
        self.target_width = float(PADDLE_WIDTH_DEFAULT)
        self.height = PADDLE_HEIGHT
        self.x = (SCREEN_WIDTH - self.width) / 2.0
        self.y = PADDLE_Y
        self.vx = 0.0
        self.rect = pygame.Rect(int(self.x), int(self.y), int(self.width), self.height)

        # Active power-up timers (frames remaining)
        self.powerups = {
            "ENLARGE": 0,
            "LASER": 0,
            "MAGNET": 0,
            "SHRINK": 0,
        }
        self.laser_cooldown = 0
        self.lasers = []

    # ------------------------------------------------------------------
    # Power-up handling
    # ------------------------------------------------------------------
    def set_powerup(self, code, duration=POWERUP_DURATION):
        if code in self.powerups:
            self.powerups[code] = duration

    def has_powerup(self, code):
        return self.powerups.get(code, 0) > 0

    def active_powerups(self):
        return [(code, timer) for code, timer in self.powerups.items() if timer > 0]

    def accent_color(self):
        """Current accent depends on the strongest active effect."""
        if self.has_powerup("LASER"):
            return ACCENT_RED
        if self.has_powerup("SHRINK"):
            return ACCENT_RED
        if self.has_powerup("MAGNET"):
            return ACCENT_TEAL
        if self.has_powerup("ENLARGE"):
            return ACCENT_GREEN
        return ACCENT_BLUE

    # ------------------------------------------------------------------
    # Lasers
    # ------------------------------------------------------------------
    def shoot_lasers(self, particle_manager=None, sound_manager=None):
        if self.has_powerup("LASER") and self.laser_cooldown <= 0:
            self.lasers.append(LaserBeam(self.rect.left + 9, self.rect.top - 4))
            self.lasers.append(LaserBeam(self.rect.right - 9, self.rect.top - 4))
            self.laser_cooldown = LASER_COOLDOWN
            if sound_manager:
                sound_manager.play('laser')
            if particle_manager:
                particle_manager.create_sparks(self.rect.left + 9, self.rect.top - 2, (210, 110, 100), count=4)
                particle_manager.create_sparks(self.rect.right - 9, self.rect.top - 2, (210, 110, 100), count=4)

    def update_lasers(self):
        self.lasers = [laser for laser in self.lasers if laser.update()]

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, control_mode, mouse_pos=None, keys_pressed=None, particle_manager=None):
        # 1) Power-up timers & target width
        for code in self.powerups:
            if self.powerups[code] > 0:
                self.powerups[code] -= 1

        if self.has_powerup("SHRINK"):
            self.target_width = PADDLE_WIDTH_DEFAULT * 0.62
        elif self.has_powerup("ENLARGE"):
            self.target_width = PADDLE_WIDTH_DEFAULT * 1.45
        else:
            self.target_width = PADDLE_WIDTH_DEFAULT

        if abs(self.width - self.target_width) > 0.5:
            self.width += (self.target_width - self.width) * 0.16
        else:
            self.width = self.target_width

        # 2) Movement
        if control_mode == 0 and mouse_pos is not None:  # CONTROL_MOUSE
            target_x = mouse_pos[0] - self.width / 2.0
            self.vx = (target_x - self.x) * 0.35
            self.x += self.vx
        else:
            move_dir = 0
            if keys_pressed:
                if keys_pressed[pygame.K_LEFT] or keys_pressed[pygame.K_a]:
                    move_dir -= 1
                if keys_pressed[pygame.K_RIGHT] or keys_pressed[pygame.K_d]:
                    move_dir += 1
            if move_dir != 0:
                self.vx += move_dir * PADDLE_ACCEL
                self.vx = max(-PADDLE_SPEED, min(PADDLE_SPEED, self.vx))
            else:
                self.vx *= PADDLE_FRICTION
            self.x += self.vx

        # Clamp inside walls
        if self.x < PLAY_LEFT + 2:
            self.x = PLAY_LEFT + 2
            self.vx = 0
        elif self.x + self.width > PLAY_RIGHT - 2:
            self.x = PLAY_RIGHT - 2 - self.width
            self.vx = 0

        self.rect.x = int(self.x)
        self.rect.width = int(self.width)

        # Thruster dust when moving fast
        if particle_manager and abs(self.vx) > 2.5 and random.random() < 0.5:
            particle_manager.create_paddle_thrust(
                self.rect.centerx - self.vx * 1.5, self.rect.bottom + 2, vx_dir=self.vx)

        # 3) Lasers
        if self.laser_cooldown > 0:
            self.laser_cooldown -= 1
        self.update_lasers()

    # ------------------------------------------------------------------
    def draw(self, surface, offset_x=0, offset_y=0):
        for laser in self.lasers:
            laser.draw(surface, offset_x, offset_y)

        sprite = _get_paddle_sprite(self.rect.width, self.accent_color())
        surface.blit(sprite, (self.rect.x + int(offset_x) - 5, self.rect.y + int(offset_y) - 4))

        # Laser cannon tips when armed
        if self.has_powerup("LASER"):
            top = self.rect.y + int(offset_y)
            for cx in (self.rect.left + int(offset_x) + 9, self.rect.right + int(offset_x) - 9):
                pygame.draw.rect(surface, (120, 56, 52), (cx - 3, top - 6, 6, 6), border_radius=2)
                pygame.draw.rect(surface, (226, 140, 128), (cx - 2, top - 5, 4, 3), border_radius=1)

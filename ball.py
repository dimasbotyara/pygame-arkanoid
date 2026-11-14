"""
Ball Physics Engine for Arkanoid Deluxe.
Handles movement, wall/paddle/brick collisions with anti-stuck guarantees:
the ball can never fly near-horizontally, and is always pushed out of geometry.
"""
import math
import random
import pygame
from settings import (
    BALL_RADIUS, BALL_BASE_SPEED, BALL_MAX_SPEED,
    PLAY_LEFT, PLAY_RIGHT, PLAY_TOP, SCREEN_WIDTH, SCREEN_HEIGHT,
    HUD_HEIGHT, PADDLE_Y,
)

# Pre-rendered ball sprites: key -> (radius, style) style in {"normal", "fire"}
_ball_sprites = {}
_trail_sprite = None


def _get_ball_sprite(radius, style):
    key = (radius, style)
    sprite = _ball_sprites.get(key)
    if sprite is None:
        size = radius * 2 + 4
        sprite = pygame.Surface((size, size), pygame.SRCALPHA)
        cx = cy = size // 2
        if style == "fire":
            core = (235, 150, 70)
            rim = (190, 90, 55)
        else:
            core = (240, 238, 230)
            rim = (150, 152, 168)
        # soft rim shading
        pygame.draw.circle(sprite, (*rim, 200), (cx, cy), radius)
        pygame.draw.circle(sprite, (*core, 255), (cx - 1, cy - 1), max(1, radius - 2))
        # tiny highlight
        pygame.draw.circle(sprite, (255, 255, 255, 220), (cx - radius // 3, cy - radius // 3), max(1, radius // 3))
        _ball_sprites[key] = sprite
    return sprite


def _get_trail_sprite():
    global _trail_sprite
    if _trail_sprite is None:
        size = 16
        _trail_sprite = pygame.Surface((size, size), pygame.SRCALPHA)
        for r, a in ((7, 26), (5, 40), (3, 60)):
            pygame.draw.circle(_trail_sprite, (235, 235, 235, a), (size // 2, size // 2), r)
    return _trail_sprite


class Ball:
    def __init__(self, x=SCREEN_WIDTH / 2, y=None, radius=BALL_RADIUS):
        self.x = float(x)
        self.y = float(y if y is not None else PADDLE_Y - 24)
        self.radius = radius
        self.speed = BALL_BASE_SPEED
        self.vx = 0.0
        self.vy = -self.speed

        # State
        self.is_stuck = True
        self.stuck_offset_x = 0.0
        self.stuck_frames = 0
        self.is_fireball = False
        self.fireball_timer = 0

        # Visual trail history
        self.trail = []

    # ------------------------------------------------------------------
    # Powerup state
    # ------------------------------------------------------------------
    def set_fireball(self, duration=540):
        self.is_fireball = True
        self.fireball_timer = duration

    @property
    def color_key(self):
        return "fire" if self.is_fireball else "normal"

    # ------------------------------------------------------------------
    # Launching
    # ------------------------------------------------------------------
    def launch(self, speed_mult=1.0):
        """Launch the stuck ball. Direction depends on where it sits on the paddle."""
        if not self.is_stuck:
            return
        self.is_stuck = False
        self.stuck_frames = 0
        self.speed = min(BALL_MAX_SPEED, self.speed * speed_mult)
        # Aim from position on the paddle: centered -> straight up, edges -> tilted
        offset_norm = max(-1.0, min(1.0, self.stuck_offset_x / 60.0))
        angle = offset_norm * 0.45 + random.uniform(-0.05, 0.05)   # ~±26°
        self.vx = self.speed * math.sin(angle)
        self.vy = -self.speed * math.cos(angle)
        self._enforce_min_angles()

    def _enforce_min_angles(self):
        """Guarantee the trajectory keeps meaningful vertical & horizontal parts."""
        mag = math.hypot(self.vx, self.vy) or 1.0
        nx, ny = self.vx / mag, self.vy / mag
        # floor on |vy|
        if abs(ny) < 0.25:
            ny = 0.25 * (1 if ny >= 0 else -1)
            nx = math.copysign(math.sqrt(max(0.0, 1.0 - ny * ny)), nx or 1.0)
        # cap on |vx|
        if abs(nx) > 0.94:
            nx = 0.94 * (1 if nx >= 0 else -1)
            ny = math.copysign(math.sqrt(max(0.0, 1.0 - nx * nx)), ny or -1.0)
        self.vx = nx * self.speed
        self.vy = ny * self.speed

    def launch_up(self, spread_angle=0.0):
        """For multi-ball clones: launch from mid-flight in a spread direction."""
        self.is_stuck = False
        self.stuck_frames = 0
        base = math.atan2(self.vx, -self.vy) if (self.vx or self.vy) else 0.0
        angle = base + spread_angle
        self.vx = self.speed * math.sin(angle)
        self.vy = -self.speed * math.cos(angle)
        self._enforce_min_angles()

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, paddle=None, particle_manager=None):
        """Move the ball, handle walls. Returns 'ok' | 'left' | 'right' | 'top' | 'lost'."""
        # Fireball timer
        if self.is_fireball:
            self.fireball_timer -= 1
            if self.fireball_timer <= 0:
                self.is_fireball = False

        # Stuck to paddle
        if self.is_stuck:
            self.stuck_frames += 1
            if paddle:
                self.stuck_offset_x = max(-paddle.rect.width / 2 + self.radius + 2,
                                          min(paddle.rect.width / 2 - self.radius - 2, self.stuck_offset_x))
                self.x = paddle.rect.centerx + self.stuck_offset_x
                self.y = paddle.rect.top - self.radius - 2
            return "ok"

        # Trail history
        self.trail.append((self.x, self.y))
        if len(self.trail) > 7:
            self.trail.pop(0)

        # Subtle trail particles
        if particle_manager and random.random() < 0.45:
            if self.is_fireball:
                particle_manager.create_ember(self.x, self.y)
            else:
                particle_manager.create_ball_trail(self.x, self.y, (200, 205, 215), size=self.radius)

        # Move
        self.x += self.vx
        self.y += self.vy

        status = "ok"

        # Left wall
        if self.x - self.radius < PLAY_LEFT:
            self.x = PLAY_LEFT + self.radius
            self.vx = abs(self.vx)
            status = "left"
            if particle_manager:
                particle_manager.create_sparks(PLAY_LEFT, self.y, (200, 205, 215), count=5)
        # Right wall
        elif self.x + self.radius > PLAY_RIGHT:
            self.x = PLAY_RIGHT - self.radius
            self.vx = -abs(self.vx)
            status = "right"
            if particle_manager:
                particle_manager.create_sparks(PLAY_RIGHT, self.y, (200, 205, 215), count=5)
        # Top wall
        if self.y - self.radius < PLAY_TOP:
            self.y = PLAY_TOP + self.radius
            self.vy = abs(self.vy)
            status = "top"
            if particle_manager:
                particle_manager.create_sparks(self.x, PLAY_TOP, (200, 205, 215), count=5)

        # Anti-stuck: enforce trajectory bounds every frame
        self._enforce_min_angles()

        # Ball fully below the screen
        if self.y - self.radius > SCREEN_HEIGHT + 30:
            return "lost"

        return status

    # ------------------------------------------------------------------
    # Collisions
    # ------------------------------------------------------------------
    def check_paddle_collision(self, paddle, sound_manager=None, particle_manager=None):
        """Circle vs paddle rect. Deflects by hit position; magnet sticks the ball."""
        if self.is_stuck or self.vy <= 0:
            return False

        # Closest point on paddle rect to ball center (proper circle-rect test)
        closest_x = max(paddle.rect.left, min(self.x, paddle.rect.right))
        closest_y = max(paddle.rect.top, min(self.y, paddle.rect.bottom))
        dx = self.x - closest_x
        dy = self.y - closest_y
        if dx * dx + dy * dy > self.radius * self.radius:
            return False

        # Magnet: catch the ball
        if paddle.has_powerup("MAGNET"):
            self.is_stuck = True
            self.stuck_frames = 0
            self.stuck_offset_x = max(-paddle.rect.width / 2 + self.radius + 2,
                                      min(paddle.rect.width / 2 - self.radius - 2,
                                          self.x - paddle.rect.centerx))
            self.y = paddle.rect.top - self.radius - 2
            if sound_manager:
                sound_manager.play('paddle_hit')
            return True

        # Deflect by hit offset (-1 .. +1)
        relative = (self.x - paddle.rect.centerx) / (paddle.rect.width / 2.0)
        relative = max(-1.0, min(1.0, relative))
        max_bounce = math.radians(62)
        angle = relative * max_bounce

        self.speed = min(BALL_MAX_SPEED, self.speed + 0.08)
        self.vx = self.speed * math.sin(angle) + paddle.vx * 0.15
        self.vy = -self.speed * math.cos(angle)
        self._enforce_min_angles()

        # Place above paddle to avoid double hits
        self.y = paddle.rect.top - self.radius - 1

        if sound_manager:
            sound_manager.play('paddle_hit')
        if particle_manager:
            particle_manager.create_sparks(self.x, self.y + 6, (210, 214, 224), count=8)

        return True

    def check_brick_collision(self, brick):
        """Circle vs AABB brick. Resolves position and reflects velocity.
        Returns None | 'hit' | 'bounce'."""
        ball_rect = pygame.Rect(int(self.x - self.radius), int(self.y - self.radius),
                                self.radius * 2, self.radius * 2)
        if not brick.rect.colliderect(ball_rect):
            return None

        # Fireball burns through everything breakable without bouncing
        if self.is_fireball and not brick.is_unbreakable:
            return "hit"

        overlap_left = (self.x + self.radius) - brick.rect.left
        overlap_right = brick.rect.right - (self.x - self.radius)
        overlap_top = (self.y + self.radius) - brick.rect.top
        overlap_bottom = brick.rect.bottom - (self.y - self.radius)

        min_overlap = min(overlap_left, overlap_right, overlap_top, overlap_bottom)

        if min_overlap == overlap_top:
            self.y = brick.rect.top - self.radius
            self.vy = -abs(self.vy)
        elif min_overlap == overlap_bottom:
            self.y = brick.rect.bottom + self.radius
            self.vy = abs(self.vy)
        elif min_overlap == overlap_left:
            self.x = brick.rect.left - self.radius
            self.vx = -abs(self.vx)
        else:
            self.x = brick.rect.right + self.radius
            self.vx = abs(self.vx)

        self._enforce_min_angles()
        return "bounce" if brick.is_unbreakable else "hit"

    def push_out_of(self, brick):
        """Safety: if the ball center ended up inside a brick (teleport / moving brick),
        push it out along the smallest penetration axis without changing velocity."""
        if not brick.rect.collidepoint(int(self.x), int(self.y)):
            return False
        overlap_left = (self.x + self.radius) - brick.rect.left
        overlap_right = brick.rect.right - (self.x - self.radius)
        overlap_top = (self.y + self.radius) - brick.rect.top
        overlap_bottom = brick.rect.bottom - (self.y - self.radius)
        m = min(overlap_left, overlap_right, overlap_top, overlap_bottom)
        if m == overlap_top:
            self.y = brick.rect.top - self.radius
        elif m == overlap_bottom:
            self.y = brick.rect.bottom + self.radius
        elif m == overlap_left:
            self.x = brick.rect.left - self.radius
        else:
            self.x = brick.rect.right + self.radius
        return True

    # ------------------------------------------------------------------
    def draw(self, surface, offset_x=0, offset_y=0):
        draw_x = int(self.x + offset_x)
        draw_y = int(self.y + offset_y)

        # Fading trail via one cached soft sprite with per-blit alpha
        trail = _get_trail_sprite()
        n = len(self.trail)
        for i, (tx, ty) in enumerate(self.trail):
            trail.set_alpha(int(30 + 50 * (i + 1) / max(1, n)))
            surface.blit(trail, (int(tx + offset_x) - 8, int(ty + offset_y) - 8))

        sprite = _get_ball_sprite(self.radius, self.color_key)

        # Fireball nearing its end: blink
        if self.is_fireball and self.fireball_timer < 90 and (self.fireball_timer // 6) % 2 == 0:
            sprite.set_alpha(150)
            surface.blit(sprite, (draw_x - sprite.get_width() // 2, draw_y - sprite.get_height() // 2))
            sprite.set_alpha(255)
        else:
            surface.blit(sprite, (draw_x - sprite.get_width() // 2, draw_y - sprite.get_height() // 2))

    def draw_aim_guide(self, surface, paddle):
        """Dotted launch preview while the ball is stuck (subtle, alpha-free)."""
        if not self.is_stuck:
            return
        offset_norm = max(-1.0, min(1.0, self.stuck_offset_x / 60.0))
        angle = offset_norm * 0.45
        dx = math.sin(angle)
        dy = -math.cos(angle)
        for i in range(1, 11):
            px = self.x + dx * i * 16
            py = self.y + dy * i * 16
            if py < PLAY_TOP:
                break
            t = i / 10.0
            col = (
                int(236 + (60 - 236) * t),
                int(239 + (66 - 239) * t),
                int(246 + (84 - 246) * t),
            )
            r = max(1, 3 - i // 4)
            pygame.draw.circle(surface, col, (int(px), int(py)), r)

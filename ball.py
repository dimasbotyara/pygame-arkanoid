"""
Ball Physics Engine with Curved Reflection, Velocity Caps & Multi-ball Support
"""
import math
import random
import pygame
from settings import *

class Ball:
    def __init__(self, x=SCREEN_WIDTH/2, y=PADDLE_Y - 20, radius=BALL_RADIUS):
        self.x = float(x)
        self.y = float(y)
        self.radius = radius
        self.speed = BALL_BASE_SPEED
        self.vx = 0.0
        self.vy = -self.speed
        
        # State flags
        self.is_stuck = True
        self.stuck_offset_x = 0.0
        self.is_fireball = False
        self.fireball_timer = 0
        self.color = COLOR_CYAN
        
        # Visual trail history
        self.trail = []

    def launch(self, speed_mult=1.0):
        """Launch stuck ball upwards with optional speed multiplier."""
        if self.is_stuck:
            self.is_stuck = False
            # Initial random slant (-30 to +30 deg)
            angle = random.uniform(-math.pi / 6, math.pi / 6)
            self.speed = BALL_BASE_SPEED * speed_mult
            self.vx = self.speed * math.sin(angle)
            self.vy = -self.speed * math.cos(angle)

    def set_fireball(self, duration=POWERUP_DURATION):
        self.is_fireball = True
        self.fireball_timer = duration

    def update(self, paddle=None, particle_manager=None):
        """Update position, trail particles, and stuck state."""
        # 1. Update powerup timers
        if self.is_fireball:
            self.fireball_timer -= 1
            if self.fireball_timer <= 0:
                self.is_fireball = False

        self.color = COLOR_ORANGE if self.is_fireball else COLOR_CYAN

        # 2. If stuck to paddle
        if self.is_stuck:
            if paddle:
                self.x = paddle.rect.centerx + self.stuck_offset_x
                self.y = paddle.rect.top - self.radius - 2
            return True

        # 3. Save trail history
        self.trail.append((self.x, self.y))
        if len(self.trail) > 8:
            self.trail.pop(0)

        # 4. Add particle energy trail
        if particle_manager and random.random() < 0.7:
            particle_manager.create_ball_trail(
                self.x, self.y,
                self.color if not self.is_fireball else (255, random.randint(100, 200), 0),
                size=self.radius
            )

        # 5. Move ball according to velocity vector
        self.x += self.vx
        self.y += self.vy

        # 6. Wall collisions
        # Left wall
        if self.x - self.radius < 15:
            self.x = 15 + self.radius
            self.vx = abs(self.vx)
            if particle_manager:
                particle_manager.create_sparks(15, self.y, COLOR_WHITE, count=6)
            return "wall_hit"

        # Right wall
        elif self.x + self.radius > SCREEN_WIDTH - 15:
            self.x = SCREEN_WIDTH - 15 - self.radius
            self.vx = -abs(self.vx)
            if particle_manager:
                particle_manager.create_sparks(SCREEN_WIDTH - 15, self.y, COLOR_WHITE, count=6)
            return "wall_hit"

        # Top wall
        if self.y - self.radius < 40:
            self.y = 40 + self.radius
            self.vy = abs(self.vy)
            if particle_manager:
                particle_manager.create_sparks(self.x, 40, COLOR_WHITE, count=6)
            return "wall_hit"

        # Bottom boundary check (ball lost)
        if self.y - self.radius > SCREEN_HEIGHT + 20:
            return "lost"

        return "ok"

    def check_paddle_collision(self, paddle, sound_manager=None, particle_manager=None):
        """Check collision with paddle and calculate deflection physics."""
        if self.is_stuck or self.vy <= 0:
            return False

        # Ball circle vs Paddle rect
        ball_rect = pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)
        if ball_rect.colliderect(paddle.rect):
            # Magnet check: stick ball if magnet powerup active
            if paddle.powerups["MAGNET"] > 0:
                self.is_stuck = True
                self.stuck_offset_x = self.x - paddle.rect.centerx
                if sound_manager:
                    sound_manager.play('paddle_hit')
                return True

            # Calculate hit point normalized between -1.0 and +1.0
            relative_intersect_x = (self.x - paddle.rect.centerx) / (paddle.rect.width / 2.0)
            relative_intersect_x = max(-1.0, min(1.0, relative_intersect_x))

            # Bounce angle: max 65 degrees from vertical
            max_bounce_angle = math.radians(62)
            bounce_angle = relative_intersect_x * max_bounce_angle

            # Maintain or increment current speed slightly
            self.speed = min(BALL_MAX_SPEED, self.speed + 0.1)

            # Recalculate velocity vector with curve tilt & paddle momentum transfer
            self.vx = self.speed * math.sin(bounce_angle) + paddle.vx * 0.2
            self.vy = -self.speed * math.cos(bounce_angle)

            # Prevent overly horizontal trajectories
            if abs(self.vy) < BALL_MIN_Y_SPEED:
                self.vy = -BALL_MIN_Y_SPEED
                # Normalize total velocity back to self.speed
                cur_mag = math.hypot(self.vx, self.vy)
                if cur_mag > 0:
                    self.vx = (self.vx / cur_mag) * self.speed
                    self.vy = (self.vy / cur_mag) * self.speed

            # Reposition above paddle to avoid multi-collision glitch
            self.y = paddle.rect.top - self.radius - 1

            if sound_manager:
                sound_manager.play('paddle_hit')
            if particle_manager:
                particle_manager.create_sparks(self.x, self.y, COLOR_CYAN, count=10)

            return True

        return False

    def check_brick_collision(self, brick):
        """Circle vs AABB Brick collision with exact surface normal detection."""
        if not brick.rect.colliderect(
            pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)
        ):
            return None  # No collision

        # Fireball penetrates standard bricks without bouncing back
        if self.is_fireball and not brick.is_unbreakable:
            return "hit"

        # Determine hit side by checking overlap on X and Y axes
        prev_x = self.x - self.vx
        prev_y = self.y - self.vy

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
        elif min_overlap == overlap_right:
            self.x = brick.rect.right + self.radius
            self.vx = abs(self.vx)

        return "hit"

    def draw(self, surface, offset_x=0, offset_y=0):
        """Render glowing ball and motion tail."""
        draw_x = int(self.x + offset_x)
        draw_y = int(self.y + offset_y)

        # Draw motion trail
        for i, (tx, ty) in enumerate(self.trail):
            alpha = int(255 * (i + 1) / (len(self.trail) + 1) * 0.4)
            tr_size = max(2, int(self.radius * (i + 1) / len(self.trail)))
            trail_surf = pygame.Surface((tr_size * 2, tr_size * 2), pygame.SRCALPHA)
            pygame.draw.circle(trail_surf, (*self.color, alpha), (tr_size, tr_size), tr_size)
            surface.blit(trail_surf, (int(tx + offset_x) - tr_size, int(ty + offset_y) - tr_size))

        # Outer bloom glow
        glow_size = self.radius + 6
        glow_surf = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*self.color, 80), (glow_size, glow_size), glow_size)
        surface.blit(glow_surf, (draw_x - glow_size, draw_y - glow_size))

        # Solid Core
        pygame.draw.circle(surface, self.color, (draw_x, draw_y), self.radius)
        # Inner white shine highlight
        pygame.draw.circle(surface, COLOR_WHITE, (draw_x - 2, draw_y - 2), max(2, self.radius // 3))

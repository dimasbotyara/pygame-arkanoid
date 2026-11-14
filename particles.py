"""
Particle Engine, Visual Effects & Screen Shake System for Arkanoid Deluxe.
Particles fade by mixing their color towards the background (cheap, alpha-free),
keeping rendering fast even with hundreds of particles on screen.
"""
import random
import math
import pygame
from settings import BG_TOP, TEXT_PRIMARY, SCREEN_HEIGHT
from ui import render_text_uncached

MAX_PARTICLES = 420


class Particle:
    """One visual particle. Fade is simulated by lerping color to the background."""

    def __init__(self, x, y, color, vx=0.0, vy=0.0, size=3, lifetime=30, p_type="spark"):
        self.x = x
        self.y = y
        self.color = color
        self.vx = vx
        self.vy = vy
        self.size = size
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.p_type = p_type  # "spark", "debris", "smoke", "ring", "ember"
        self.angle = random.uniform(0, math.pi * 2)
        self.rot_speed = random.uniform(-0.15, 0.15)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.angle += self.rot_speed

        if self.p_type == "debris":
            self.vy += 0.22          # gravity
            self.vx *= 0.96
        elif self.p_type == "smoke":
            self.size += 0.15
            self.vy -= 0.08
            self.vx *= 0.95
        elif self.p_type == "ember":
            self.vy -= 0.04          # embers drift up
            self.vx *= 0.92
            self.vy *= 0.94
        else:
            self.vx *= 0.93
            self.vy *= 0.93

        self.lifetime -= 1
        return self.lifetime > 0

    def draw(self, surface, offset_x=0, offset_y=0):
        t = 1.0 - (self.lifetime / self.max_lifetime)          # 0 fresh -> 1 fading out
        draw_x = int(self.x + offset_x)
        draw_y = int(self.y + offset_y)

        if self.p_type == "debris":
            cur = max(1, int(self.size * (1.0 - t * 0.6)))
            pts = []
            for i in range(4):
                a = self.angle + i * (math.pi / 2)
                pts.append((draw_x + math.cos(a) * cur, draw_y + math.sin(a) * cur))
            pygame.draw.polygon(surface, _mix(self.color, t), pts)

        elif self.p_type == "ring":
            radius = int(t * self.size * 3) + 2
            if radius > 1:
                pygame.draw.circle(surface, _mix(self.color, t), (draw_x, draw_y), radius,
                                   width=1 if radius < 10 else 2)

        elif self.p_type == "smoke":
            pygame.draw.circle(surface, _mix(self.color, t, 0.5), (draw_x, draw_y), max(1, int(self.size)))

        else:  # spark / ember — soft dot
            cur = max(1, int(self.size * (1.0 - t * 0.7)))
            pygame.draw.circle(surface, _mix(self.color, t), (draw_x, draw_y), cur)


def _mix(color, t, extra=0.0):
    """Mix color towards the background as it fades (t: 0 fresh, 1 gone)."""
    k = min(1.0, t * 0.85 + extra)
    return (
        int(BG_TOP[0] + (color[0] - BG_TOP[0]) * (1.0 - k)),
        int(BG_TOP[1] + (color[1] - BG_TOP[1]) * (1.0 - k)),
        int(BG_TOP[2] + (color[2] - BG_TOP[2]) * (1.0 - k)),
    )


class FloatingText:
    def __init__(self, text, x, y, color=TEXT_PRIMARY, font_size=22, lifetime=50):
        self.text = text
        self.x = x
        self.y = y
        self.color = color
        self.font_size = font_size
        self.lifetime = lifetime
        self.max_lifetime = lifetime

    def update(self):
        self.y -= 0.9
        self.lifetime -= 1
        return self.lifetime > 0

    def draw(self, surface, offset_x=0, offset_y=0):
        surf = render_text_uncached(self.text, self.font_size, bold=True, color=self.color)
        alpha = max(0, min(255, int(255 * (self.lifetime / self.max_lifetime))))
        surf.set_alpha(alpha)
        rect = surf.get_rect(center=(int(self.x + offset_x), int(self.y + offset_y)))
        surface.blit(surf, rect)


class ParticleManager:
    def __init__(self, quality="HIGH", screen_shake=True):
        self.particles = []
        self.floating_texts = []
        self.shake_amount = 0.0
        self.shake_decay = 0.90
        self.quality = quality
        self.screen_shake_enabled = screen_shake

    def set_quality(self, quality):
        self.quality = quality

    def set_screen_shake(self, enabled):
        self.screen_shake_enabled = bool(enabled)

    def _mult(self):
        if self.quality == "LOW":
            return 0.35
        if self.quality == "MEDIUM":
            return 0.65
        return 1.0

    # ------------------------------------------------------------------
    def add_screen_shake(self, amount):
        if not self.screen_shake_enabled:
            return
        self.shake_amount = min(8.0, self.shake_amount + amount)

    def get_shake_offset(self):
        if self.shake_amount > 0.4:
            return (random.uniform(-self.shake_amount, self.shake_amount),
                    random.uniform(-self.shake_amount, self.shake_amount))
        return 0, 0

    def _push(self, particle):
        if len(self.particles) < MAX_PARTICLES:
            self.particles.append(particle)

    # ------------------------------------------------------------------
    def create_explosion(self, x, y, color, count=26):
        """Brick destruction burst: expanding ring + debris chunks."""
        self._push(Particle(x, y, color, size=22, lifetime=18, p_type="ring"))
        actual = int(count * self._mult())
        for _ in range(actual):
            speed = random.uniform(1.5, 6.5)
            angle = random.uniform(0, math.pi * 2)
            self._push(Particle(
                x, y, color,
                vx=math.cos(angle) * speed, vy=math.sin(angle) * speed - 1.0,
                size=random.uniform(3, 6), lifetime=random.randint(22, 40),
                p_type="debris",
            ))

    def create_sparks(self, x, y, color, count=10, speed_mult=1.0):
        actual = int(count * self._mult())
        for _ in range(actual):
            speed = random.uniform(1.0, 4.5) * speed_mult
            angle = random.uniform(0, math.pi * 2)
            self._push(Particle(
                x, y, color,
                vx=math.cos(angle) * speed, vy=math.sin(angle) * speed,
                size=random.uniform(1.5, 3.2), lifetime=random.randint(12, 26),
                p_type="spark",
            ))

    def create_shockwave(self, x, y, color, size=40):
        """Large expanding ring for explosions."""
        self._push(Particle(x, y, color, size=size, lifetime=24, p_type="ring"))

    def create_ball_trail(self, x, y, color, size=7):
        self._push(Particle(
            x, y, color,
            vx=random.uniform(-0.3, 0.3), vy=random.uniform(-0.3, 0.3),
            size=size * 0.55, lifetime=10, p_type="spark",
        ))

    def create_ember(self, x, y):
        """Fireball embers: warm, drifting up."""
        colors = [(230, 150, 70), (208, 98, 90), (240, 190, 110)]
        self._push(Particle(
            x + random.uniform(-3, 3), y + random.uniform(-3, 3), random.choice(colors),
            vx=random.uniform(-0.6, 0.6), vy=random.uniform(-0.4, 0.6),
            size=random.uniform(2, 3.6), lifetime=random.randint(14, 26),
            p_type="ember",
        ))

    def create_paddle_thrust(self, x, y, vx_dir=0.0):
        self._push(Particle(
            x, y, (150, 158, 176),
            vx=-vx_dir * 0.8 + random.uniform(-0.4, 0.4), vy=random.uniform(0.8, 2.2),
            size=random.uniform(1.5, 3.0), lifetime=random.randint(8, 14),
            p_type="smoke",
        ))

    def create_floating_text(self, text, x, y, color=TEXT_PRIMARY, font_size=22):
        self.floating_texts.append(FloatingText(text, x, min(y, SCREEN_HEIGHT - 30), color, font_size))

    # ------------------------------------------------------------------
    def update(self):
        self.particles = [p for p in self.particles if p.update()]
        self.floating_texts = [ft for ft in self.floating_texts if ft.update()]
        if self.shake_amount > 0.1:
            self.shake_amount *= self.shake_decay
        else:
            self.shake_amount = 0.0

    def clear(self):
        self.particles.clear()
        self.floating_texts.clear()

    def draw(self, surface, offset_x=0, offset_y=0):
        for p in self.particles:
            p.draw(surface, offset_x, offset_y)
        for ft in self.floating_texts:
            ft.draw(surface, offset_x, offset_y)

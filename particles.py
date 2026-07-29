"""
Particle Engine, Visual Effects & Screen Shake System for Arkanoid
"""
import random
import math
import pygame
from settings import *

class Particle:
    def __init__(self, x, y, color, vx=0.0, vy=0.0, size=3, lifetime=30, p_type="spark"):
        self.x = x
        self.y = y
        self.color = color
        self.vx = vx
        self.vy = vy
        self.size = size
        self.max_size = size
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.p_type = p_type  # "spark", "brick_debris", "smoke", "ring", "laser_spark"
        self.angle = random.uniform(0, math.pi * 2)
        self.rot_speed = random.uniform(-0.2, 0.2)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.angle += self.rot_speed
        
        if self.p_type == "brick_debris":
            self.vy += 0.25  # Gravity
            self.vx *= 0.96
        elif self.p_type == "smoke":
            self.size += 0.2
            self.vy -= 0.1
            self.vx *= 0.95
        else:
            self.vx *= 0.95
            self.vy *= 0.95

        self.lifetime -= 1
        return self.lifetime > 0

    def draw(self, surface, offset_x=0, offset_y=0):
        alpha = max(0, min(255, int(255 * (self.lifetime / self.max_lifetime))))
        cur_size = max(1, int(self.size * (self.lifetime / self.max_lifetime))) if self.p_type != "smoke" else int(self.size)

        draw_x = int(self.x + offset_x)
        draw_y = int(self.y + offset_y)

        if self.p_type == "brick_debris":
            # Rotating small polygon
            pts = []
            for i in range(4):
                a = self.angle + i * (math.pi / 2)
                px = draw_x + math.cos(a) * cur_size
                py = draw_y + math.sin(a) * cur_size
                pts.append((px, py))
            pygame.draw.polygon(surface, self.color, pts)

        elif self.p_type == "ring":
            # Expanding shockwave ring
            radius = int((1.0 - self.lifetime / self.max_lifetime) * self.size * 3) + 2
            if radius > 0:
                pygame.draw.circle(surface, self.color, (draw_x, draw_y), radius, width=2)

        elif self.p_type == "laser_spark":
            # Bright line spark
            end_x = draw_x - self.vx * 3
            end_y = draw_y - self.vy * 3
            pygame.draw.line(surface, self.color, (draw_x, draw_y), (end_x, end_y), width=max(1, cur_size))

        else:  # Standard glowing circle spark
            pygame.draw.circle(surface, self.color, (draw_x, draw_y), cur_size)


class FloatingText:
    def __init__(self, text, x, y, color=COLOR_WHITE, font_size=22, lifetime=45):
        self.text = text
        self.x = x
        self.y = y
        self.color = color
        self.font = pygame.font.SysFont("Arial", font_size, bold=True)
        self.lifetime = lifetime
        self.max_lifetime = lifetime

    def update(self):
        self.y -= 1.2  # Float upwards
        self.lifetime -= 1
        return self.lifetime > 0

    def draw(self, surface, offset_x=0, offset_y=0):
        alpha = max(0, min(255, int(255 * (self.lifetime / self.max_lifetime))))
        rendered = self.font.render(self.text, True, self.color)
        rendered.set_alpha(alpha)
        rect = rendered.get_rect(center=(int(self.x + offset_x), int(self.y + offset_y)))
        surface.blit(rendered, rect)


class ParticleManager:
    def __init__(self, quality="HIGH"):
        self.particles = []
        self.floating_texts = []
        self.shake_amount = 0.0
        self.shake_decay = 0.88
        self.quality = quality

    def set_quality(self, quality):
        self.quality = quality

    def _get_quality_mult(self):
        if self.quality == "LOW":
            return 0.35
        elif self.quality == "MEDIUM":
            return 0.65
        return 1.0

    def add_screen_shake(self, amount):
        """Add screenshake intensity."""
        self.shake_amount = min(25.0, self.shake_amount + amount)

    def get_shake_offset(self):
        """Return (dx, dy) random offset for screen shake."""
        if self.shake_amount > 0.5:
            dx = random.uniform(-self.shake_amount, self.shake_amount)
            dy = random.uniform(-self.shake_amount, self.shake_amount)
            return dx, dy
        return 0, 0

    def create_explosion(self, x, y, color, count=35):
        """Create explosive brick destruction particles."""
        actual_count = int(count * self._get_quality_mult())
        self.particles.append(Particle(x, y, color, size=25, lifetime=20, p_type="ring"))
        for _ in range(actual_count):
            speed = random.uniform(2.5, 9.0)
            angle = random.uniform(0, math.pi * 2)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            size = random.uniform(3, 7)
            lifetime = random.randint(25, 45)
            self.particles.append(Particle(x, y, color, vx, vy, size, lifetime, p_type="brick_debris"))

    def create_sparks(self, x, y, color, count=12, speed_mult=1.0):
        """Create sparks for ball/paddle impacts."""
        actual_count = int(count * self._get_quality_mult())
        for _ in range(actual_count):
            speed = random.uniform(1.5, 6.0) * speed_mult
            angle = random.uniform(0, math.pi * 2)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            size = random.uniform(2, 4)
            lifetime = random.randint(15, 30)
            self.particles.append(Particle(x, y, color, vx, vy, size, lifetime, p_type="spark"))

    def create_ball_trail(self, x, y, color, size=8):
        """Add subtle ball energy trail particle."""
        vx = random.uniform(-0.5, 0.5)
        vy = random.uniform(-0.5, 0.5)
        self.particles.append(Particle(x, y, color, vx, vy, size=size * 0.7, lifetime=12, p_type="spark"))

    def create_floating_text(self, text, x, y, color=COLOR_WHITE, font_size=22):
        """Add floating text popup (e.g. +100, COMBO x2)."""
        self.floating_texts.append(FloatingText(text, x, y, color, font_size))

    def update(self):
        """Update all particles, text popups, and decay screen shake."""
        self.particles = [p for p in self.particles if p.update()]
        self.floating_texts = [ft for ft in self.floating_texts if ft.update()]

        if self.shake_amount > 0.1:
            self.shake_amount *= self.shake_decay
        else:
            self.shake_amount = 0.0

    def draw(self, surface, offset_x=0, offset_y=0):
        """Render all visual effects."""
        for p in self.particles:
            p.draw(surface, offset_x, offset_y)
        for ft in self.floating_texts:
            ft.draw(surface, offset_x, offset_y)

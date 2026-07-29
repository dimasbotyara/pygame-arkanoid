"""
Power-Up Capsule Class & Effect Trigger System
"""
import math
import random
import pygame
from settings import *

class PowerUp:
    def __init__(self, x, y, p_type=None):
        self.x = float(x)
        self.y = float(y)
        self.radius = POWERUP_RADIUS
        self.speed = POWERUP_SPEED
        self.angle = 0.0

        if p_type is None:
            # Pick weighted random power-up
            p_tuple = random.choice(POWERUP_TYPES)
        else:
            p_tuple = next((pt for pt in POWERUP_TYPES if pt[0] == p_type), POWERUP_TYPES[0])

        self.type_code = p_tuple[0]
        self.color = p_tuple[1]
        self.icon = p_tuple[2]
        self.name = p_tuple[3]

        self.rect = pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)

    def update(self):
        """Move capsule downwards and rotate icon."""
        self.y += self.speed
        self.angle += 0.05
        self.rect.x = int(self.x - self.radius)
        self.rect.y = int(self.y - self.radius)
        return self.y < SCREEN_HEIGHT + 30

    def draw(self, surface, offset_x=0, offset_y=0):
        """Render glowing animated pill power-up."""
        draw_x = int(self.x + offset_x)
        draw_y = int(self.y + offset_y)

        # Outer pulsing glow
        pulse = (math.sin(self.angle * 3) + 1.0) * 3
        glow_r = int(self.radius + pulse)
        glow_surf = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*self.color, 70), (glow_r, glow_r), glow_r)
        surface.blit(glow_surf, (draw_x - glow_r, draw_y - glow_r))

        # Capsule pill body
        pygame.draw.circle(surface, COLOR_DARK_GRAY, (draw_x, draw_y), self.radius)
        pygame.draw.circle(surface, self.color, (draw_x, draw_y), self.radius, width=2)

        # Render Icon symbol or letter
        font = pygame.font.SysFont("Arial", 14, bold=True)
        txt = font.render(self.type_code[0], True, COLOR_WHITE)
        txt_rect = txt.get_rect(center=(draw_x, draw_y))
        surface.blit(txt, txt_rect)

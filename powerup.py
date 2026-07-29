"""
Power-Up Capsule Class with Vector Graphic Icons & Effect Triggers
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
        self.name = p_tuple[3]

        self.rect = pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)

    def update(self):
        """Move capsule downwards and spin icon angle."""
        self.y += self.speed
        self.angle += 0.05
        self.rect.x = int(self.x - self.radius)
        self.rect.y = int(self.y - self.radius)
        return self.y < SCREEN_HEIGHT + 30

    def draw(self, surface, offset_x=0, offset_y=0):
        """Render glowing animated pill capsule with vector graphic icon."""
        draw_x = int(self.x + offset_x)
        draw_y = int(self.y + offset_y)

        # 1. Outer pulsing halo glow
        pulse = (math.sin(self.angle * 3) + 1.0) * 3
        glow_r = int(self.radius + pulse)
        glow_surf = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*self.color, 70), (glow_r, glow_r), glow_r)
        surface.blit(glow_surf, (draw_x - glow_r, draw_y - glow_r))

        # 2. Capsule pill body
        pygame.draw.circle(surface, COLOR_DARK_GRAY, (draw_x, draw_y), self.radius)
        pygame.draw.circle(surface, self.color, (draw_x, draw_y), self.radius, width=2)

        # 3. Vector Graphic Icon Rendering
        self._draw_vector_icon(surface, draw_x, draw_y)

    def _draw_vector_icon(self, surface, cx, cy):
        """Draw high-quality custom vector graphics for each powerup type."""
        code = self.type_code

        if code == "ENLARGE":
            # Expansion bar [<==>]
            pygame.draw.line(surface, COLOR_GREEN, (cx - 7, cy), (cx + 7, cy), 2)
            # Left arrow head
            pygame.draw.polygon(surface, COLOR_GREEN, [(cx - 8, cy), (cx - 4, cy - 3), (cx - 4, cy + 3)])
            # Right arrow head
            pygame.draw.polygon(surface, COLOR_GREEN, [(cx + 8, cy), (cx + 4, cy - 3), (cx + 4, cy + 3)])

        elif code == "LASER":
            # Dual glowing laser cannon tips
            pygame.draw.line(surface, COLOR_RED, (cx - 4, cy + 5), (cx - 4, cy - 5), 2)
            pygame.draw.line(surface, COLOR_RED, (cx + 4, cy + 5), (cx + 4, cy - 5), 2)
            pygame.draw.circle(surface, COLOR_WHITE, (cx - 4, cy - 5), 2)
            pygame.draw.circle(surface, COLOR_WHITE, (cx + 4, cy - 5), 2)

        elif code == "MULTIBALL":
            # 3 glowing mini-orbs in triangle formation
            pygame.draw.circle(surface, COLOR_GOLD, (cx, cy - 4), 3)
            pygame.draw.circle(surface, COLOR_GOLD, (cx - 4, cy + 3), 3)
            pygame.draw.circle(surface, COLOR_GOLD, (cx + 4, cy + 3), 3)

        elif code == "FIREBALL":
            # Flame shape
            pts = [
                (cx, cy - 7),
                (cx + 4, cy - 2),
                (cx + 6, cy + 4),
                (cx, cy + 7),
                (cx - 6, cy + 4),
                (cx - 4, cy - 2)
            ]
            pygame.draw.polygon(surface, COLOR_ORANGE, pts)
            pygame.draw.circle(surface, COLOR_YELLOW, (cx, cy + 2), 3)

        elif code == "MAGNET":
            # Horseshoe Magnet U-Shape
            rect = pygame.Rect(cx - 5, cy - 5, 10, 10)
            pygame.draw.arc(surface, COLOR_CYAN, rect, 0, math.pi, 2)
            pygame.draw.line(surface, COLOR_CYAN, (cx - 5, cy), (cx - 5, cy + 5), 2)
            pygame.draw.line(surface, COLOR_CYAN, (cx + 5, cy), (cx + 5, cy + 5), 2)
            # Pole tips
            pygame.draw.rect(surface, COLOR_WHITE, (cx - 6, cy + 3, 3, 3))
            pygame.draw.rect(surface, COLOR_WHITE, (cx + 3, cy + 3, 3, 3))

        elif code == "SHIELD":
            # Shield arch with grid lines
            rect = pygame.Rect(cx - 7, cy - 6, 14, 12)
            pygame.draw.arc(surface, COLOR_PURPLE, rect, 0.2, math.pi - 0.2, 3)
            pygame.draw.line(surface, COLOR_WHITE, (cx - 6, cy + 2), (cx + 6, cy + 2), 2)

        elif code == "SLOW":
            # Hourglass icon
            pts_top = [(cx - 5, cy - 6), (cx + 5, cy - 6), (cx, cy)]
            pts_bot = [(cx, cy), (cx + 5, cy + 6), (cx - 5, cy + 6)]
            pygame.draw.polygon(surface, COLOR_MAGENTA, pts_top, width=1)
            pygame.draw.polygon(surface, COLOR_MAGENTA, pts_bot, width=1)
            pygame.draw.line(surface, COLOR_WHITE, (cx - 5, cy - 6), (cx + 5, cy - 6), 2)
            pygame.draw.line(surface, COLOR_WHITE, (cx - 5, cy + 6), (cx + 5, cy + 6), 2)

        elif code == "LIFE":
            # Heart icon
            pygame.draw.circle(surface, COLOR_RED, (cx - 3, cy - 2), 3)
            pygame.draw.circle(surface, COLOR_RED, (cx + 3, cy - 2), 3)
            pts = [(cx - 6, cy - 1), (cx + 6, cy - 1), (cx, cy + 6)]
            pygame.draw.polygon(surface, COLOR_RED, pts)

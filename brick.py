"""
Brick Classes and Behavioral Logic for Arkanoid
"""
import math
import random
import pygame
from settings import *

class Brick:
    def __init__(self, x, y, b_type="standard_cyan", width=BRICK_WIDTH, height=BRICK_HEIGHT):
        self.orig_x = x
        self.orig_y = y
        self.x = float(x)
        self.y = float(y)
        self.width = width
        self.height = height
        self.b_type = b_type
        self.rect = pygame.Rect(x, y, width, height)

        # Health & attributes by type
        self.max_hp = 1
        self.hp = 1
        self.points = 100
        self.is_unbreakable = False
        self.is_explosive = False
        self.is_moving = False
        self.move_speed = 1.5
        self.move_range = 60
        self.move_dir = 1
        self.flash_timer = 0.0

        self.color = BRICK_COLORS.get(b_type, COLOR_CYAN)
        self._init_type_attributes()

    def _init_type_attributes(self):
        if self.b_type == "hard":
            self.max_hp = 2
            self.hp = 2
            self.points = 200
        elif self.b_type == "unbreakable":
            self.max_hp = 999
            self.hp = 999
            self.points = 0
            self.is_unbreakable = True
        elif self.b_type == "explosive":
            self.max_hp = 1
            self.hp = 1
            self.points = 300
            self.is_explosive = True
        elif self.b_type == "glass":
            self.max_hp = 1
            self.hp = 1
            self.points = 150
        elif self.b_type == "moving":
            self.max_hp = 1
            self.hp = 1
            self.points = 250
            self.is_moving = True
        elif self.b_type == "spawner":
            self.max_hp = 1
            self.hp = 1
            self.points = 250

    def update(self):
        """Update brick animation / movement."""
        self.flash_timer += 0.08
        if self.is_moving:
            self.x += self.move_speed * self.move_dir
            if abs(self.x - self.orig_x) > self.move_range:
                self.move_dir *= -1
                self.x = self.orig_x + self.move_range * self.move_dir
            self.rect.x = int(self.x)

    def hit(self, damage=1, force_destroy=False):
        """Register hit on brick. Returns True if destroyed."""
        if self.is_unbreakable and not force_destroy:
            return False

        self.hp -= damage
        return self.hp <= 0 or force_destroy

    def draw(self, surface, offset_x=0, offset_y=0):
        """Render metallic, neon or cracked brick graphics."""
        draw_rect = pygame.Rect(
            self.rect.x + offset_x,
            self.rect.y + offset_y,
            self.width,
            self.height
        )

        if self.b_type == "unbreakable":
            # Dark steel brick with silver highlight border & rivets
            pygame.draw.rect(surface, COLOR_DARK_GRAY, draw_rect, border_radius=4)
            pygame.draw.rect(surface, COLOR_GRAY, draw_rect, width=2, border_radius=4)
            # Metallic shine line
            pygame.draw.line(surface, (180, 190, 210), (draw_rect.left + 4, draw_rect.top + 4), (draw_rect.right - 4, draw_rect.top + 4), 2)
            # Rivets
            pygame.draw.circle(surface, COLOR_GRAY, (draw_rect.left + 5, draw_rect.top + 5), 2)
            pygame.draw.circle(surface, COLOR_GRAY, (draw_rect.right - 5, draw_rect.top + 5), 2)
            pygame.draw.circle(surface, COLOR_GRAY, (draw_rect.left + 5, draw_rect.bottom - 5), 2)
            pygame.draw.circle(surface, COLOR_GRAY, (draw_rect.right - 5, draw_rect.bottom - 5), 2)

        elif self.b_type == "explosive":
            # Pulsing hazard stripes TNT brick
            pulse = math.sin(self.flash_timer * 4) * 40
            bg_color = (min(255, int(COLOR_RED[0] + pulse)), max(0, int(COLOR_RED[1] - pulse)), 0)
            pygame.draw.rect(surface, bg_color, draw_rect, border_radius=4)
            pygame.draw.rect(surface, COLOR_YELLOW, draw_rect, width=2, border_radius=4)
            # TNT symbol
            font = pygame.font.SysFont("Arial", 12, bold=True)
            txt = font.render("TNT", True, COLOR_YELLOW)
            txt_rect = txt.get_rect(center=draw_rect.center)
            surface.blit(txt, txt_rect)

        elif self.b_type == "glass":
            # Translucent crystal glass brick
            glass_surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            glass_surf.fill((180, 240, 255, 120))
            pygame.draw.rect(glass_surf, (220, 250, 255, 200), glass_surf.get_rect(), width=2, border_radius=4)
            # Diagonal shine line
            pygame.draw.line(glass_surf, (255, 255, 255, 220), (4, 4), (self.width - 4, self.height - 4), 2)
            surface.blit(glass_surf, draw_rect.topleft)

        else:
            # Standard & Hard & Moving neon bricks with glossy gradient top
            base_col = self.color
            pygame.draw.rect(surface, base_col, draw_rect, border_radius=4)
            
            # Gloss highlight top half
            highlight = (min(255, base_col[0] + 70), min(255, base_col[1] + 70), min(255, base_col[2] + 70))
            top_rect = pygame.Rect(draw_rect.x, draw_rect.y, draw_rect.width, draw_rect.height // 2)
            top_surf = pygame.Surface((top_rect.width, top_rect.height), pygame.SRCALPHA)
            top_surf.fill((*highlight, 90))
            surface.blit(top_surf, top_rect.topleft)

            # Border line
            pygame.draw.rect(surface, (255, 255, 255, 180), draw_rect, width=1, border_radius=4)

            # Render cracked lines if hard brick damaged
            if self.b_type == "hard" and self.hp < self.max_hp:
                # Crack lines
                cx, cy = draw_rect.centerx, draw_rect.centery
                pygame.draw.line(surface, COLOR_BG, (draw_rect.left + 6, draw_rect.top + 4), (cx, cy), 2)
                pygame.draw.line(surface, COLOR_BG, (cx, cy), (draw_rect.right - 8, draw_rect.bottom - 4), 2)
                pygame.draw.line(surface, COLOR_BG, (cx, cy), (draw_rect.left + 10, draw_rect.bottom - 4), 2)

            # Spawner glow icon
            if self.b_type == "spawner":
                pygame.draw.circle(surface, COLOR_WHITE, draw_rect.center, 5)

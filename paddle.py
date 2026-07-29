"""
Paddle Class handling control, smooth physics, laser cannons & powerup states
"""
import math
import random
import pygame
from settings import *
from particles import Particle

class LaserBeam:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 4
        self.height = 14
        self.rect = pygame.Rect(x - 2, y, self.width, self.height)
        self.speed = LASER_SPEED

    def update(self):
        self.y -= self.speed
        self.rect.y = int(self.y)
        return self.y > -20

    def draw(self, surface, offset_x=0, offset_y=0):
        draw_rect = pygame.Rect(self.rect.x + offset_x, self.rect.y + offset_y, self.width, self.height)
        pygame.draw.rect(surface, COLOR_RED, draw_rect, border_radius=2)
        # Laser core glow
        pygame.draw.line(surface, COLOR_WHITE, (draw_rect.centerx, draw_rect.top), (draw_rect.centerx, draw_rect.bottom), 2)


class Paddle:
    def __init__(self):
        self.width = PADDLE_WIDTH_DEFAULT
        self.target_width = PADDLE_WIDTH_DEFAULT
        self.height = PADDLE_HEIGHT
        self.x = (SCREEN_WIDTH - self.width) / 2.0
        self.y = PADDLE_Y
        self.vx = 0.0
        self.rect = pygame.Rect(int(self.x), int(self.y), self.width, self.height)

        # Powerup active durations (in frames)
        self.powerups = {
            "ENLARGE": 0,
            "LASER": 0,
            "MAGNET": 0,
        }
        self.laser_cooldown = 0
        self.lasers = []

        # Graphics animation
        self.tilt = 0.0

    def set_enlarged(self, duration=POWERUP_DURATION):
        self.powerups["ENLARGE"] = duration

    def set_laser(self, duration=POWERUP_DURATION):
        self.powerups["LASER"] = duration

    def set_magnet(self, duration=POWERUP_DURATION):
        self.powerups["MAGNET"] = duration

    def shoot_lasers(self, particle_manager=None, sound_manager=None):
        """Shoot dual lasers if LASER powerup is active and cooldown ready."""
        if self.powerups["LASER"] > 0 and self.laser_cooldown <= 0:
            self.lasers.append(LaserBeam(self.rect.left + 8, self.rect.top))
            self.lasers.append(LaserBeam(self.rect.right - 8, self.rect.top))
            self.laser_cooldown = LASER_COOLDOWN

            if sound_manager:
                sound_manager.play('laser')
            if particle_manager:
                particle_manager.create_sparks(self.rect.left + 8, self.rect.top, COLOR_RED, count=4)
                particle_manager.create_sparks(self.rect.right - 8, self.rect.top, COLOR_RED, count=4)

    def update(self, control_mode, mouse_pos=None, keys_pressed=None, particle_manager=None):
        """Update paddle position based on mouse or keyboard controls."""
        # 1. Update power-up durations & width smoothing
        for k in self.powerups:
            if self.powerups[k] > 0:
                self.powerups[k] -= 1

        if self.powerups["ENLARGE"] > 0:
            self.target_width = int(PADDLE_WIDTH_DEFAULT * 1.5)
        else:
            self.target_width = PADDLE_WIDTH_DEFAULT

        # Smooth width morphing
        if self.width != self.target_width:
            self.width += (self.target_width - self.width) * 0.15
            if abs(self.width - self.target_width) < 1:
                self.width = self.target_width

        # 2. Movement logic
        prev_x = self.x
        if control_mode == CONTROL_MOUSE and mouse_pos is not None:
            target_x = mouse_pos[0] - self.width / 2.0
            self.vx = (target_x - self.x) * 0.35
            self.x += self.vx
        else:
            # Keyboard controls with acceleration & friction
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

        # Clamp inside screen walls
        if self.x < 15:
            self.x = 15
            self.vx = 0
        elif self.x + self.width > SCREEN_WIDTH - 15:
            self.x = SCREEN_WIDTH - 15 - self.width
            self.vx = 0

        self.rect.x = int(self.x)
        self.rect.width = int(self.width)

        # Tilt angle based on velocity
        self.tilt = max(-6.0, min(6.0, self.vx * 0.6))

        # Thruster particle effects when moving fast
        if particle_manager and abs(self.vx) > 3.0 and random.random() < 0.6:
            particle_manager.particles.append(Particle(
                self.rect.centerx - self.vx * 2,
                self.rect.bottom + 2,
                COLOR_CYAN,
                vx=random.uniform(-0.5, 0.5),
                vy=random.uniform(1.0, 3.0),
                size=random.uniform(2, 4),
                lifetime=12,
                p_type="smoke"
            ))

        # 3. Update active laser beams
        if self.laser_cooldown > 0:
            self.laser_cooldown -= 1

        self.lasers = [laser for laser in self.lasers if laser.update()]

    def draw(self, surface, offset_x=0, offset_y=0):
        """Render glowing cyberpunk paddle with cannons and highlights."""
        draw_rect = pygame.Rect(
            self.rect.x + offset_x,
            self.rect.y + offset_y,
            self.rect.width,
            self.rect.height
        )

        # Base glow color depending on power-up
        main_color = COLOR_CYAN
        if self.powerups["LASER"] > 0:
            main_color = COLOR_RED
        elif self.powerups["MAGNET"] > 0:
            main_color = COLOR_GOLD
        elif self.powerups["ENLARGE"] > 0:
            main_color = COLOR_GREEN

        # Render lasers
        for laser in self.lasers:
            laser.draw(surface, offset_x, offset_y)

        # Outer glowing halo
        glow_surf = pygame.Surface((draw_rect.width + 12, draw_rect.height + 12), pygame.SRCALPHA)
        pygame.draw.rect(glow_surf, (*main_color, 60), glow_surf.get_rect(), border_radius=10)
        surface.blit(glow_surf, (draw_rect.x - 6, draw_rect.y - 6))

        # Metallic Gradient Body
        pygame.draw.rect(surface, (20, 25, 45), draw_rect, border_radius=8)
        pygame.draw.rect(surface, main_color, draw_rect, width=2, border_radius=8)

        # Center neon accent strip
        accent_w = int(draw_rect.width * 0.6)
        accent_rect = pygame.Rect(draw_rect.centerx - accent_w // 2, draw_rect.y + 4, accent_w, 3)
        pygame.draw.rect(surface, main_color, accent_rect, border_radius=2)

        # Laser cannons on sides if active
        if self.powerups["LASER"] > 0:
            cannon_l = pygame.Rect(draw_rect.left + 4, draw_rect.top - 6, 8, 8)
            cannon_r = pygame.Rect(draw_rect.right - 12, draw_rect.top - 6, 8, 8)
            pygame.draw.rect(surface, COLOR_RED, cannon_l, border_radius=2)
            pygame.draw.rect(surface, COLOR_RED, cannon_r, border_radius=2)

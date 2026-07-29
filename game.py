"""
Core Game Engine & State Manager for Cyberpunk Arkanoid
"""
import sys
import math
import random
import pygame
from settings import *
from sound_effects import SoundManager
from particles import ParticleManager
from paddle import Paddle
from ball import Ball
from brick import Brick
from powerup import PowerUp
from levels import LevelManager

# Game States
STATE_MENU = 0
STATE_PLAYING = 1
STATE_PAUSED = 2
STATE_LEVEL_CLEAR = 3
STATE_GAME_OVER = 4
STATE_VICTORY = 5

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("CYBERPUNK ARKANOID")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()

        # Engine Systems
        self.sound = SoundManager()
        self.particles = ParticleManager()

        # Game Session Variables
        self.state = STATE_MENU
        self.control_mode = CONTROL_MOUSE  # Default control mode
        self.score = 0
        self.high_score = 0
        self.lives = 3
        self.combo = 0
        self.max_combo = 0
        self.level = 1
        self.max_levels = 5

        # Entities
        self.paddle = None
        self.balls = []
        self.bricks = []
        self.powerups = []
        self.shield_active = False
        self.shield_timer = 0

        # UI Fonts
        self.font_title = pygame.font.SysFont("Arial", 54, bold=True)
        self.font_header = pygame.font.SysFont("Arial", 36, bold=True)
        self.font_body = pygame.font.SysFont("Arial", 22)
        self.font_hud = pygame.font.SysFont("Arial", 20, bold=True)

        self._reset_game()

    def _reset_game(self):
        """Reset score, lives and entities for a fresh game session."""
        self.score = 0
        self.lives = 3
        self.combo = 0
        self.max_combo = 0
        self.level = 1
        self.shield_active = False
        self.shield_timer = 0
        self._load_current_level()

    def _load_current_level(self):
        """Load paddle, balls, and bricks for current level."""
        self.paddle = Paddle()
        self.balls = [Ball()]
        self.bricks = LevelManager.load_level(self.level)
        self.powerups.clear()
        self.particles.particles.clear()
        self.particles.floating_texts.clear()
        self.shield_active = False

    def run(self):
        """Main Loop."""
        running = True
        while running:
            dt = self.clock.tick(FPS)
            running = self._handle_events()
            self._update()
            self._draw()

        pygame.quit()
        sys.exit()

    def _handle_events(self):
        """Process keyboard & mouse inputs."""
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == STATE_PLAYING:
                        self.state = STATE_PAUSED
                    elif self.state == STATE_PAUSED:
                        self.state = STATE_PLAYING

                if event.key == pygame.K_c or event.key == pygame.K_TAB:
                    # Toggle Control Mode
                    self.control_mode = CONTROL_KEYBOARD if self.control_mode == CONTROL_MOUSE else CONTROL_MOUSE
                    txt = "MODE: KEYBOARD" if self.control_mode == CONTROL_KEYBOARD else "MODE: MOUSE"
                    self.particles.create_floating_text(txt, SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 100, COLOR_CYAN)

                if self.state == STATE_MENU:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        self._reset_game()
                        self.state = STATE_PLAYING

                elif self.state == STATE_PLAYING:
                    if event.key == pygame.K_SPACE:
                        # Launch stuck ball(s) or shoot lasers
                        for ball in self.balls:
                            if ball.is_stuck:
                                ball.launch()
                        self.paddle.shoot_lasers(self.particles, self.sound)

                elif self.state == STATE_PAUSED:
                    if event.key == pygame.K_r:
                        self._reset_game()
                        self.state = STATE_PLAYING
                    elif event.key == pygame.K_q:
                        self.state = STATE_MENU

                elif self.state in (STATE_GAME_OVER, STATE_VICTORY, STATE_LEVEL_CLEAR):
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        if self.state == STATE_LEVEL_CLEAR:
                            self.level += 1
                            self._load_current_level()
                            self.state = STATE_PLAYING
                        else:
                            self._reset_game()
                            self.state = STATE_PLAYING

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == STATE_MENU:
                    self._reset_game()
                    self.state = STATE_PLAYING
                elif self.state == STATE_PLAYING:
                    # Launch stuck ball or fire laser on click
                    for ball in self.balls:
                        if ball.is_stuck:
                            ball.launch()
                    self.paddle.shoot_lasers(self.particles, self.sound)
                elif self.state in (STATE_GAME_OVER, STATE_VICTORY, STATE_LEVEL_CLEAR):
                    if self.state == STATE_LEVEL_CLEAR:
                        self.level += 1
                        self._load_current_level()
                        self.state = STATE_PLAYING
                    else:
                        self._reset_game()
                        self.state = STATE_PLAYING

        return True

    def _update(self):
        """Update game state logic."""
        self.particles.update()

        if self.state != STATE_PLAYING:
            return

        mouse_pos = pygame.mouse.get_pos()
        keys_pressed = pygame.key.get_pressed()

        # Update Paddle
        self.paddle.update(self.control_mode, mouse_pos, keys_pressed, self.particles)

        # Update laser collision with bricks
        for laser in list(self.paddle.lasers):
            for brick in list(self.bricks):
                if laser.rect.colliderect(brick.rect):
                    if laser in self.paddle.lasers:
                        self.paddle.lasers.remove(laser)
                    self._destroy_brick(brick)
                    break

        # Update Balls
        remaining_balls = []
        for ball in list(self.balls):
            status = ball.update(self.paddle, self.particles)

            # Check paddle collision
            ball.check_paddle_collision(self.paddle, self.sound, self.particles)

            # Check bottom shield
            if self.shield_active and ball.y + ball.radius >= SCREEN_HEIGHT - 12:
                ball.vy = -abs(ball.vy)
                ball.y = SCREEN_HEIGHT - 16
                self.sound.play('metal_hit')
                self.particles.create_sparks(ball.x, ball.y, COLOR_PURPLE, count=15)
                self.shield_active = False  # Shield breaks after 1 save!

            # Check brick collision
            for brick in list(self.bricks):
                brick.update()
                col_res = ball.check_brick_collision(brick)
                if col_res:
                    self._destroy_brick(brick, ball)
                    break

            if status != "lost":
                remaining_balls.append(ball)

        self.balls = remaining_balls

        # Check if all balls lost
        if len(self.balls) == 0:
            self.lives -= 1
            self.combo = 0
            self.sound.play('lose_life')
            self.particles.add_screen_shake(12.0)

            if self.lives <= 0:
                self.state = STATE_GAME_OVER
                if self.score > self.high_score:
                    self.high_score = self.score
            else:
                # Respawn 1 ball stuck to paddle
                self.balls = [Ball(self.paddle.rect.centerx, self.paddle.rect.top - 20)]

        # Update Power-ups
        for pu in list(self.powerups):
            if not pu.update():
                self.powerups.remove(pu)
            elif pu.rect.colliderect(self.paddle.rect):
                self._apply_powerup(pu)
                self.powerups.remove(pu)

        # Check level completion (no non-unbreakable bricks remaining)
        destructible_bricks = [b for b in self.bricks if not b.is_unbreakable]
        if len(destructible_bricks) == 0:
            self.sound.play('victory')
            self.score += 500  # Level completion bonus!
            if self.level >= self.max_levels:
                self.state = STATE_VICTORY
                if self.score > self.high_score:
                    self.high_score = self.score
            else:
                self.state = STATE_LEVEL_CLEAR

    def _destroy_brick(self, brick, ball=None):
        """Handle brick damage, TNT explosions, particle FX & powerup drops."""
        is_destroyed = brick.hit(damage=1, force_destroy=(ball.is_fireball if ball else False))

        if is_destroyed:
            if brick in self.bricks:
                self.bricks.remove(brick)

            # Score & Combo System
            self.combo += 1
            if self.combo > self.max_combo:
                self.max_combo = self.combo
            combo_mult = min(5, 1 + self.combo // 4)
            points_earned = brick.points * combo_mult
            self.score += points_earned

            # Floating text popup
            txt = f"+{points_earned}" if combo_mult == 1 else f"+{points_earned} (x{combo_mult})"
            self.particles.create_floating_text(txt, brick.rect.centerx, brick.rect.centery, brick.color)

            # Particle explosion & audio
            self.particles.create_explosion(brick.rect.centerx, brick.rect.centery, brick.color)
            self.particles.add_screen_shake(4.0)

            if brick.is_explosive:
                self.sound.play('explosion')
                self.particles.add_screen_shake(10.0)
                # Chain detonation of adjacent bricks in 3x3 radius
                for adj_b in list(self.bricks):
                    dist = math.hypot(adj_b.rect.centerx - brick.rect.centerx, adj_b.rect.centery - brick.rect.centery)
                    if dist < 120:
                        self._destroy_brick(adj_b, ball)
            else:
                self.sound.play('brick_hit')

            # Power-up drop chance (25% standard, 100% for spawner)
            if brick.b_type == "spawner" or random.random() < 0.22:
                self.powerups.append(PowerUp(brick.rect.centerx, brick.rect.centery))

        else:
            # Brick hit but not destroyed (Hard / Unbreakable)
            self.sound.play('metal_hit')
            self.particles.create_sparks(brick.rect.centerx, brick.rect.centery, COLOR_GRAY, count=8)

    def _apply_powerup(self, powerup):
        """Apply collected powerup effect."""
        self.sound.play('powerup')
        self.score += 200
        self.particles.create_floating_text(f"{powerup.name}!", self.paddle.rect.centerx, self.paddle.rect.top - 20, powerup.color, font_size=24)

        code = powerup.type_code
        if code == "ENLARGE":
            self.paddle.set_enlarged()
        elif code == "LASER":
            self.paddle.set_laser()
        elif code == "MAGNET":
            self.paddle.set_magnet()
        elif code == "MULTIBALL":
            # Split active balls into 3 balls
            new_balls = []
            for b in self.balls:
                b1 = Ball(b.x, b.y)
                b1.vx, b1.vy = -b.vx * 0.9, b.vy
                b1.is_stuck = False
                b2 = Ball(b.x, b.y)
                b2.vx, b2.vy = b.vx * 1.1, -abs(b.vy)
                b2.is_stuck = False
                new_balls.extend([b1, b2])
            self.balls.extend(new_balls)
        elif code == "FIREBALL":
            for b in self.balls:
                b.set_fireball()
        elif code == "SHIELD":
            self.shield_active = True
        elif code == "SLOW":
            for b in self.balls:
                b.speed = max(5.0, b.speed * 0.7)
                b.vx *= 0.7
                b.vy *= 0.7
        elif code == "LIFE":
            self.lives += 1

    def _draw(self):
        """Render entire frame including background grid, particles, HUD, and overlays."""
        # Screen shake offset
        off_x, off_y = self.particles.get_shake_offset()

        # 1. Dark Cyberpunk Background
        self.screen.fill(COLOR_BG)

        # Subtle neon grid overlay
        for x in range(0, SCREEN_WIDTH, 40):
            pygame.draw.line(self.screen, COLOR_GRID, (x + off_x, 0), (x + off_x, SCREEN_HEIGHT), 1)
        for y in range(0, SCREEN_HEIGHT, 40):
            pygame.draw.line(self.screen, COLOR_GRID, (0, y + off_y), (SCREEN_WIDTH, y + off_y), 1)

        # Top border barrier
        pygame.draw.line(self.screen, COLOR_CYAN, (0 + off_x, 40 + off_y), (SCREEN_WIDTH + off_x, 40 + off_y), 2)

        # Bottom Shield Line if active
        if self.shield_active:
            pygame.draw.line(self.screen, COLOR_PURPLE, (0 + off_x, SCREEN_HEIGHT - 10 + off_y), (SCREEN_WIDTH + off_x, SCREEN_HEIGHT - 10 + off_y), 6)
            pygame.draw.line(self.screen, COLOR_WHITE, (0 + off_x, SCREEN_HEIGHT - 10 + off_y), (SCREEN_WIDTH + off_x, SCREEN_HEIGHT - 10 + off_y), 2)

        # 2. Render Gameplay Entities
        for b in self.bricks:
            b.draw(self.screen, off_x, off_y)

        for pu in self.powerups:
            pu.draw(self.screen, off_x, off_y)

        if self.paddle:
            self.paddle.draw(self.screen, off_x, off_y)

        for ball in self.balls:
            ball.draw(self.screen, off_x, off_y)

        self.particles.draw(self.screen, off_x, off_y)

        # 3. Render HUD Header Bar
        self._draw_hud()

        # 4. Render State Overlay Windows (Menu, Pause, Game Over)
        if self.state == STATE_MENU:
            self._draw_menu_overlay()
        elif self.state == STATE_PAUSED:
            self._draw_pause_overlay()
        elif self.state == STATE_LEVEL_CLEAR:
            self._draw_banner_overlay("LEVEL CLEARED!", "Press SPACE for Next Level", COLOR_GREEN)
        elif self.state == STATE_GAME_OVER:
            self._draw_banner_overlay("GAME OVER", f"Final Score: {self.score} | Press SPACE to Restart", COLOR_RED)
        elif self.state == STATE_VICTORY:
            self._draw_banner_overlay("VICTORY UNLOCKED!", f"Congratulations! Score: {self.score}", COLOR_GOLD)

        pygame.display.flip()

    def _draw_hud(self):
        """Render HUD bar with Score, Level, Combo, Lives and Active Controls."""
        # Top HUD bar background
        pygame.draw.rect(self.screen, (15, 18, 32), (0, 0, SCREEN_WIDTH, 40))
        pygame.draw.line(self.screen, COLOR_GRID, (0, 40), (SCREEN_WIDTH, 40), 2)

        # Score & High Score
        txt_score = self.font_hud.render(f"SCORE: {self.score:06d}", True, COLOR_CYAN)
        txt_hi = self.font_hud.render(f"HIGH: {self.high_score:06d}", True, COLOR_GRAY)
        self.screen.blit(txt_score, (20, 10))
        self.screen.blit(txt_hi, (210, 10))

        # Level
        txt_lvl = self.font_hud.render(f"LEVEL {self.level}/{self.max_levels}", True, COLOR_YELLOW)
        self.screen.blit(txt_lvl, (SCREEN_WIDTH // 2 - 45, 10))

        # Combo
        if self.combo > 1:
            txt_combo = self.font_hud.render(f"COMBO x{self.combo}", True, COLOR_MAGENTA)
            self.screen.blit(txt_combo, (SCREEN_WIDTH - 280, 10))

        # Lives indicator (Mini Paddles)
        for i in range(self.lives):
            lx = SCREEN_WIDTH - 140 + i * 28
            ly = 16
            pygame.draw.rect(self.screen, COLOR_GREEN, (lx, ly, 22, 8), border_radius=3)

    def _draw_menu_overlay(self):
        """Render animated start menu screen."""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 12, 24, 210))
        self.screen.blit(overlay, (0, 0))

        # Title Text with Glow
        title = self.font_title.render("CYBERPUNK ARKANOID", True, COLOR_CYAN)
        t_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 200))
        self.screen.blit(title, t_rect)

        sub = self.font_body.render("Advanced Physics & High-Tech Visual Effects", True, COLOR_MAGENTA)
        s_rect = sub.get_rect(center=(SCREEN_WIDTH // 2, 260))
        self.screen.blit(sub, s_rect)

        # Controls & Info box
        box_rect = pygame.Rect(SCREEN_WIDTH // 2 - 250, 320, 500, 240)
        pygame.draw.rect(self.screen, (20, 25, 45), box_rect, border_radius=12)
        pygame.draw.rect(self.screen, COLOR_CYAN, box_rect, width=2, border_radius=12)

        ctrl_str = "MOUSE (Move Cursor)" if self.control_mode == CONTROL_MOUSE else "KEYBOARD (A / D or Arrow Keys)"
        info_lines = [
            f"Control Mode: {ctrl_str}",
            "Press [TAB / C] to Toggle Mouse / Keyboard Controls",
            "Press [SPACE / Left Click] to Launch Ball / Shoot Lasers",
            "Collect Power-ups: Wide Paddle, Lasers, 3x Multi-ball & TNT!",
            "Press [ESC] to Pause Game",
        ]

        for idx, line in enumerate(info_lines):
            col = COLOR_YELLOW if idx == 0 else COLOR_WHITE
            txt = self.font_body.render(line, True, col)
            self.screen.blit(txt, (box_rect.x + 30, box_rect.y + 30 + idx * 38))

        # Start prompt
        prompt = self.font_header.render("CLICK or PRESS SPACE TO START", True, COLOR_GREEN)
        p_rect = prompt.get_rect(center=(SCREEN_WIDTH // 2, 620))
        self.screen.blit(prompt, p_rect)

    def _draw_pause_overlay(self):
        """Render Pause overlay."""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 12, 24, 180))
        self.screen.blit(overlay, (0, 0))

        title = self.font_title.render("PAUSED", True, COLOR_YELLOW)
        self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 250)))

        txt1 = self.font_body.render("Press [ESC] to Resume", True, COLOR_WHITE)
        txt2 = self.font_body.render("Press [R] to Restart Level", True, COLOR_WHITE)
        txt3 = self.font_body.render("Press [TAB / C] to Switch Control Mode", True, COLOR_CYAN)
        txt4 = self.font_body.render("Press [Q] to Main Menu", True, COLOR_RED)

        self.screen.blit(txt1, txt1.get_rect(center=(SCREEN_WIDTH // 2, 350)))
        self.screen.blit(txt2, txt2.get_rect(center=(SCREEN_WIDTH // 2, 390)))
        self.screen.blit(txt3, txt3.get_rect(center=(SCREEN_WIDTH // 2, 430)))
        self.screen.blit(txt4, txt4.get_rect(center=(SCREEN_WIDTH // 2, 470)))

    def _draw_banner_overlay(self, title_text, sub_text, color):
        """Render banner window for Game Over / Victory / Level Clear."""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 12, 24, 210))
        self.screen.blit(overlay, (0, 0))

        box = pygame.Rect(SCREEN_WIDTH // 2 - 300, SCREEN_HEIGHT // 2 - 140, 600, 280)
        pygame.draw.rect(self.screen, (20, 25, 45), box, border_radius=16)
        pygame.draw.rect(self.screen, color, box, width=3, border_radius=16)

        t_surf = self.font_title.render(title_text, True, color)
        s_surf = self.font_body.render(sub_text, True, COLOR_WHITE)

        self.screen.blit(t_surf, t_surf.get_rect(center=(box.centerx, box.y + 70)))
        self.screen.blit(s_surf, s_surf.get_rect(center=(box.centerx, box.y + 140)))

        stats_txt = self.font_hud.render(f"SCORE: {self.score}   |   MAX COMBO: x{self.max_combo}", True, COLOR_CYAN)
        self.screen.blit(stats_txt, stats_txt.get_rect(center=(box.centerx, box.y + 190)))

        prompt = self.font_body.render("Click or Press SPACE to Continue", True, COLOR_YELLOW)
        self.screen.blit(prompt, prompt.get_rect(center=(box.centerx, box.y + 235)))

"""
Core Game Engine, Interactive Settings Menu & Localization Manager for Cyberpunk Arkanoid
"""
import sys
import math
import random
import pygame
from settings import *
from config import ConfigManager, TRANSLATIONS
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
STATE_SETTINGS = 6

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("CYBERPUNK ARKANOID")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()

        # Config & Localization
        self.config = ConfigManager()

        # Engine Systems
        self.sound = SoundManager()
        self.sound.enabled = self.config.get("sound_enabled")
        self.particles = ParticleManager(quality=self.config.get("particle_quality"))

        # Game Session Variables
        self.state = STATE_MENU
        self.control_mode = self.config.get("control_mode")
        self.score = 0
        self.high_score = self.config.get("high_score")
        self.lives = 3
        self.combo = 0
        self.max_combo = 0
        self.level = 1
        self.max_levels = 5

        # Settings Selection Index
        self.selected_setting_idx = 0

        # Entities
        self.paddle = None
        self.balls = []
        self.bricks = []
        self.powerups = []
        self.shield_active = False
        self.shield_timer = 0

        # UI Fonts
        self.font_title = pygame.font.SysFont("Arial", 52, bold=True)
        self.font_header = pygame.font.SysFont("Arial", 34, bold=True)
        self.font_body = pygame.font.SysFont("Arial", 21)
        self.font_hud = pygame.font.SysFont("Arial", 19, bold=True)

        self._reset_game()

    def t(self, key):
        """Helper to fetch localized string by key."""
        lang = self.config.get("language")
        val = TRANSLATIONS.get(key, {})
        if isinstance(val, dict):
            return val.get(lang, val.get("en", key))
        return key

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
        """Main Game Loop."""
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
                    elif self.state in (STATE_PAUSED, STATE_SETTINGS):
                        self.state = STATE_PLAYING if self.state == STATE_PAUSED else STATE_MENU

                if event.key in (pygame.K_c, pygame.K_TAB):
                    # Toggle Control Mode
                    self.control_mode = CONTROL_KEYBOARD if self.control_mode == CONTROL_MOUSE else CONTROL_MOUSE
                    self.config.set("control_mode", self.control_mode)
                    txt = f"MODE: {'KEYBOARD' if self.control_mode == CONTROL_KEYBOARD else 'MOUSE'}"
                    self.particles.create_floating_text(txt, SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 100, COLOR_CYAN)

                if self.state == STATE_MENU:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        self._reset_game()
                        self.state = STATE_PLAYING
                    elif event.key == pygame.K_s:
                        self.state = STATE_SETTINGS

                elif self.state == STATE_SETTINGS:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.selected_setting_idx = (self.selected_setting_idx - 1) % 5
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.selected_setting_idx = (self.selected_setting_idx + 1) % 5
                    elif event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d, pygame.K_RETURN, pygame.K_SPACE):
                        self._toggle_setting_option(self.selected_setting_idx)

                elif self.state == STATE_PLAYING:
                    if event.key == pygame.K_SPACE:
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
                    # Check if Settings button clicked
                    settings_btn_rect = pygame.Rect(SCREEN_WIDTH // 2 - 120, 560, 240, 45)
                    if settings_btn_rect.collidepoint(mouse_pos):
                        self.state = STATE_SETTINGS
                    else:
                        self._reset_game()
                        self.state = STATE_PLAYING

                elif self.state == STATE_SETTINGS:
                    self._handle_settings_click(mouse_pos)

                elif self.state == STATE_PLAYING:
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

    def _toggle_setting_option(self, idx):
        """Toggle value for setting at index idx."""
        if idx == 0:
            # Language (en <-> ru)
            cur = self.config.get("language")
            self.config.set("language", "ru" if cur == "en" else "en")
        elif idx == 1:
            # Control Mode
            self.control_mode = CONTROL_KEYBOARD if self.control_mode == CONTROL_MOUSE else CONTROL_MOUSE
            self.config.set("control_mode", self.control_mode)
        elif idx == 2:
            # Sound FX
            cur = self.config.get("sound_enabled")
            self.sound.enabled = not cur
            self.config.set("sound_enabled", self.sound.enabled)
        elif idx == 3:
            # Particle Quality
            quals = ["HIGH", "MEDIUM", "LOW"]
            cur = self.config.get("particle_quality")
            nxt = quals[(quals.index(cur) + 1) % len(quals)]
            self.config.set("particle_quality", nxt)
            self.particles.set_quality(nxt)
        elif idx == 4:
            # Save & Return
            self.state = STATE_MENU

    def _handle_settings_click(self, mouse_pos):
        """Check mouse clicks on settings items."""
        box_left = SCREEN_WIDTH // 2 - 250
        start_y = 230
        item_h = 55

        for i in range(4):
            rect = pygame.Rect(box_left, start_y + i * item_h, 500, 45)
            if rect.collidepoint(mouse_pos):
                self.selected_setting_idx = i
                self._toggle_setting_option(i)
                return

        back_rect = pygame.Rect(SCREEN_WIDTH // 2 - 120, 520, 240, 45)
        if back_rect.collidepoint(mouse_pos):
            self.state = STATE_MENU

    def _update(self):
        """Update game state logic."""
        self.particles.update()

        if self.state != STATE_PLAYING:
            return

        mouse_pos = pygame.mouse.get_pos()
        keys_pressed = pygame.key.get_pressed()

        # Update Paddle
        self.paddle.update(self.control_mode, mouse_pos, keys_pressed, self.particles)

        # Update lasers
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

            ball.check_paddle_collision(self.paddle, self.sound, self.particles)

            # Check bottom shield
            if self.shield_active and ball.y + ball.radius >= SCREEN_HEIGHT - 12:
                ball.vy = -abs(ball.vy)
                ball.y = SCREEN_HEIGHT - 16
                self.sound.play('metal_hit')
                self.particles.create_sparks(ball.x, ball.y, COLOR_PURPLE, count=15)
                self.shield_active = False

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
                    self.config.set("high_score", self.high_score)
            else:
                self.balls = [Ball(self.paddle.rect.centerx, self.paddle.rect.top - 20)]

        # Update Power-ups
        for pu in list(self.powerups):
            if not pu.update():
                self.powerups.remove(pu)
            elif pu.rect.colliderect(self.paddle.rect):
                self._apply_powerup(pu)
                self.powerups.remove(pu)

        # Check level completion
        destructible_bricks = [b for b in self.bricks if not b.is_unbreakable]
        if len(destructible_bricks) == 0:
            self.sound.play('victory')
            self.score += 500
            if self.level >= self.max_levels:
                self.state = STATE_VICTORY
                if self.score > self.high_score:
                    self.high_score = self.score
                    self.config.set("high_score", self.high_score)
            else:
                self.state = STATE_LEVEL_CLEAR

    def _destroy_brick(self, brick, ball=None):
        """Handle brick destruction, explosions, particle FX & powerups."""
        is_destroyed = brick.hit(damage=1, force_destroy=(ball.is_fireball if ball else False))

        if is_destroyed:
            if brick in self.bricks:
                self.bricks.remove(brick)

            self.combo += 1
            if self.combo > self.max_combo:
                self.max_combo = self.combo
            combo_mult = min(5, 1 + self.combo // 4)
            points_earned = brick.points * combo_mult
            self.score += points_earned

            txt = f"+{points_earned}" if combo_mult == 1 else f"+{points_earned} (x{combo_mult})"
            self.particles.create_floating_text(txt, brick.rect.centerx, brick.rect.centery, brick.color)

            self.particles.create_explosion(brick.rect.centerx, brick.rect.centery, brick.color)
            self.particles.add_screen_shake(4.0)

            if brick.is_explosive:
                self.sound.play('explosion')
                self.particles.add_screen_shake(10.0)
                for adj_b in list(self.bricks):
                    dist = math.hypot(adj_b.rect.centerx - brick.rect.centerx, adj_b.rect.centery - brick.rect.centery)
                    if dist < 120:
                        self._destroy_brick(adj_b, ball)
            else:
                self.sound.play('brick_hit')

            if brick.b_type == "spawner" or random.random() < 0.22:
                self.powerups.append(PowerUp(brick.rect.centerx, brick.rect.centery))

        else:
            self.sound.play('metal_hit')
            self.particles.create_sparks(brick.rect.centerx, brick.rect.centery, COLOR_GRAY, count=8)

    def _apply_powerup(self, powerup):
        """Apply powerup and show localized floating text."""
        self.sound.play('powerup')
        self.score += 200

        pu_name_dict = TRANSLATIONS.get("POWERUPS", {}).get(powerup.type_code, {})
        lang = self.config.get("language")
        display_name = pu_name_dict.get(lang, powerup.name)

        self.particles.create_floating_text(f"{display_name}!", self.paddle.rect.centerx, self.paddle.rect.top - 20, powerup.color, font_size=24)

        code = powerup.type_code
        if code == "ENLARGE":
            self.paddle.set_enlarged()
        elif code == "LASER":
            self.paddle.set_laser()
        elif code == "MAGNET":
            self.paddle.set_magnet()
        elif code == "MULTIBALL":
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
        """Render frame."""
        off_x, off_y = self.particles.get_shake_offset()

        self.screen.fill(COLOR_BG)

        # Neon Grid
        for x in range(0, SCREEN_WIDTH, 40):
            pygame.draw.line(self.screen, COLOR_GRID, (x + off_x, 0), (x + off_x, SCREEN_HEIGHT), 1)
        for y in range(0, SCREEN_HEIGHT, 40):
            pygame.draw.line(self.screen, COLOR_GRID, (0, y + off_y), (SCREEN_WIDTH, y + off_y), 1)

        pygame.draw.line(self.screen, COLOR_CYAN, (0 + off_x, 40 + off_y), (SCREEN_WIDTH + off_x, 40 + off_y), 2)

        if self.shield_active:
            pygame.draw.line(self.screen, COLOR_PURPLE, (0 + off_x, SCREEN_HEIGHT - 10 + off_y), (SCREEN_WIDTH + off_x, SCREEN_HEIGHT - 10 + off_y), 6)
            pygame.draw.line(self.screen, COLOR_WHITE, (0 + off_x, SCREEN_HEIGHT - 10 + off_y), (SCREEN_WIDTH + off_x, SCREEN_HEIGHT - 10 + off_y), 2)

        # Entities
        for b in self.bricks:
            b.draw(self.screen, off_x, off_y)

        for pu in self.powerups:
            pu.draw(self.screen, off_x, off_y)

        if self.paddle:
            self.paddle.draw(self.screen, off_x, off_y)

        for ball in self.balls:
            ball.draw(self.screen, off_x, off_y)

        self.particles.draw(self.screen, off_x, off_y)

        self._draw_hud()

        # Overlays
        if self.state == STATE_MENU:
            self._draw_menu_overlay()
        elif self.state == STATE_SETTINGS:
            self._draw_settings_overlay()
        elif self.state == STATE_PAUSED:
            self._draw_pause_overlay()
        elif self.state == STATE_LEVEL_CLEAR:
            self._draw_banner_overlay(self.t("LEVEL_CLEAR"), self.t("CONTINUE"), COLOR_GREEN)
        elif self.state == STATE_GAME_OVER:
            self._draw_banner_overlay(self.t("GAME_OVER"), f"{self.t('SCORE')}: {self.score} | {self.t('CONTINUE')}", COLOR_RED)
        elif self.state == STATE_VICTORY:
            self._draw_banner_overlay(self.t("VICTORY"), f"{self.t('SCORE')}: {self.score}", COLOR_GOLD)

        pygame.display.flip()

    def _draw_hud(self):
        """Render localized HUD."""
        pygame.draw.rect(self.screen, (15, 18, 32), (0, 0, SCREEN_WIDTH, 40))
        pygame.draw.line(self.screen, COLOR_GRID, (0, 40), (SCREEN_WIDTH, 40), 2)

        txt_score = self.font_hud.render(f"{self.t('SCORE')}: {self.score:06d}", True, COLOR_CYAN)
        txt_hi = self.font_hud.render(f"{self.t('HIGH')}: {self.high_score:06d}", True, COLOR_GRAY)
        self.screen.blit(txt_score, (20, 10))
        self.screen.blit(txt_hi, (210, 10))

        txt_lvl = self.font_hud.render(f"{self.t('LEVEL')} {self.level}/{self.max_levels}", True, COLOR_YELLOW)
        self.screen.blit(txt_lvl, (SCREEN_WIDTH // 2 - 45, 10))

        if self.combo > 1:
            txt_combo = self.font_hud.render(f"{self.t('COMBO')} x{self.combo}", True, COLOR_MAGENTA)
            self.screen.blit(txt_combo, (SCREEN_WIDTH - 280, 10))

        for i in range(self.lives):
            lx = SCREEN_WIDTH - 140 + i * 28
            ly = 16
            pygame.draw.rect(self.screen, COLOR_GREEN, (lx, ly, 22, 8), border_radius=3)

    def _draw_menu_overlay(self):
        """Render animated start menu with Settings button."""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 12, 24, 210))
        self.screen.blit(overlay, (0, 0))

        title = self.font_title.render(self.t("TITLE"), True, COLOR_CYAN)
        t_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 170))
        self.screen.blit(title, t_rect)

        sub = self.font_body.render(self.t("SUBTITLE"), True, COLOR_MAGENTA)
        s_rect = sub.get_rect(center=(SCREEN_WIDTH // 2, 225))
        self.screen.blit(sub, s_rect)

        # Info Box
        box_rect = pygame.Rect(SCREEN_WIDTH // 2 - 260, 275, 520, 240)
        pygame.draw.rect(self.screen, (20, 25, 45), box_rect, border_radius=12)
        pygame.draw.rect(self.screen, COLOR_CYAN, box_rect, width=2, border_radius=12)

        ctrl_str = self.t("CONTROL_MOUSE") if self.control_mode == CONTROL_MOUSE else self.t("CONTROL_KEYBOARD")
        instructions = TRANSLATIONS.get("INSTRUCTIONS", [])
        lang = self.config.get("language")

        for idx, item in enumerate(instructions):
            tmpl = item.get(lang, item.get("en", ""))
            line = tmpl.format(ctrl=ctrl_str)
            col = COLOR_YELLOW if idx == 0 else COLOR_WHITE
            txt = self.font_body.render(line, True, col)
            self.screen.blit(txt, (box_rect.x + 25, box_rect.y + 25 + idx * 40))

        # Start button prompt
        prompt = self.font_header.render(self.t("START_GAME"), True, COLOR_GREEN)
        p_rect = prompt.get_rect(center=(SCREEN_WIDTH // 2, 545))
        self.screen.blit(prompt, p_rect)

        # Settings button
        sett_btn = pygame.Rect(SCREEN_WIDTH // 2 - 120, 600, 240, 45)
        pygame.draw.rect(self.screen, (30, 38, 65), sett_btn, border_radius=8)
        pygame.draw.rect(self.screen, COLOR_CYAN, sett_btn, width=2, border_radius=8)
        txt_s = self.font_body.render(f"⚙️ {self.t('SETTINGS')} [S]", True, COLOR_CYAN)
        self.screen.blit(txt_s, txt_s.get_rect(center=sett_btn.center))

    def _draw_settings_overlay(self):
        """Render interactive Settings menu."""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 12, 24, 230))
        self.screen.blit(overlay, (0, 0))

        title = self.font_title.render(f"⚙️ {self.t('SETTINGS')}", True, COLOR_YELLOW)
        self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 140)))

        box_left = SCREEN_WIDTH // 2 - 250
        start_y = 230
        item_h = 55

        options = [
            (self.t("LANGUAGE"), "English" if self.config.get("language") == "en" else "Русский"),
            (self.t("CONTROLS"), self.t("CONTROL_MOUSE") if self.control_mode == CONTROL_MOUSE else self.t("CONTROL_KEYBOARD")),
            (self.t("SOUND"), self.t("ENABLED") if self.sound.enabled else self.t("DISABLED")),
            (self.t("PARTICLES"), self.config.get("particle_quality")),
        ]

        for i, (label, val_str) in enumerate(options):
            rect = pygame.Rect(box_left, start_y + i * item_h, 500, 45)
            is_sel = (self.selected_setting_idx == i)
            bg_col = (40, 50, 85) if is_sel else (20, 25, 45)
            border_col = COLOR_GOLD if is_sel else COLOR_GRID

            pygame.draw.rect(self.screen, bg_col, rect, border_radius=8)
            pygame.draw.rect(self.screen, border_col, rect, width=2 if is_sel else 1, border_radius=8)

            txt_lbl = self.font_body.render(label, True, COLOR_WHITE)
            txt_val = self.font_body.render(f"<  {val_str}  >", True, COLOR_CYAN if is_sel else COLOR_YELLOW)

            self.screen.blit(txt_lbl, (rect.x + 20, rect.centery - 10))
            self.screen.blit(txt_val, (rect.right - txt_val.get_width() - 20, rect.centery - 10))

        # Save & Back button
        back_rect = pygame.Rect(SCREEN_WIDTH // 2 - 130, 500, 260, 48)
        is_back_sel = (self.selected_setting_idx == 4)
        bg_col = (0, 180, 100) if is_back_sel else (0, 120, 60)
        pygame.draw.rect(self.screen, bg_col, back_rect, border_radius=8)
        pygame.draw.rect(self.screen, COLOR_GREEN, back_rect, width=2, border_radius=8)

        txt_b = self.font_body.render(f"✔ {self.t('SAVE_BACK')}", True, COLOR_WHITE)
        self.screen.blit(txt_b, txt_b.get_rect(center=back_rect.center))

    def _draw_pause_overlay(self):
        """Render Pause overlay."""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 12, 24, 180))
        self.screen.blit(overlay, (0, 0))

        title = self.font_title.render(self.t("PAUSED"), True, COLOR_YELLOW)
        self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 240)))

        txt1 = self.font_body.render(self.t("RESUME"), True, COLOR_WHITE)
        txt2 = self.font_body.render(self.t("RESTART"), True, COLOR_WHITE)
        txt3 = self.font_body.render(self.t("TOGGLE_CTRL"), True, COLOR_CYAN)
        txt4 = self.font_body.render(self.t("QUIT_MENU"), True, COLOR_RED)

        self.screen.blit(txt1, txt1.get_rect(center=(SCREEN_WIDTH // 2, 340)))
        self.screen.blit(txt2, txt2.get_rect(center=(SCREEN_WIDTH // 2, 385)))
        self.screen.blit(txt3, txt3.get_rect(center=(SCREEN_WIDTH // 2, 430)))
        self.screen.blit(txt4, txt4.get_rect(center=(SCREEN_WIDTH // 2, 475)))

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

        stats_txt = self.font_hud.render(f"{self.t('SCORE')}: {self.score}   |   {self.t('COMBO')} MAX: x{self.max_combo}", True, COLOR_CYAN)
        self.screen.blit(stats_txt, stats_txt.get_rect(center=(box.centerx, box.y + 190)))

        prompt = self.font_body.render(self.t("CONTINUE"), True, COLOR_YELLOW)
        self.screen.blit(prompt, prompt.get_rect(center=(box.centerx, box.y + 235)))

"""
Core Game Engine, Menus, Settings & Localization for Arkanoid Deluxe.
States: menu -> playing -> (paused / level clear / game over / victory) + settings.
"""
import math
import random
import pygame

from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS,
    BG_TOP, BG_BOTTOM, VIGNETTE_STRENGTH,
    TEXT_PRIMARY, TEXT_MUTED, TEXT_FAINT,
    PANEL_COLOR, PANEL_DARK, PANEL_LIGHT, EDGE_DARK,
    WALL_COLOR, WALL_EDGE,
    ACCENT_AMBER, ACCENT_GREEN, ACCENT_RED, ACCENT_BLUE, ACCENT_PURPLE,
    ACCENT_GOLD, ACCENT_TEAL, ACCENT_ROSE,
    HUD_HEIGHT, WALL_W, PLAY_LEFT, PLAY_RIGHT, PLAY_TOP,
    PADDLE_Y, BALL_BASE_SPEED, BALL_SPEED_PER_LEVEL, BALL_MAX_SPEED, MAX_BALLS,
    BALL_MAX_STUCK_FRAMES, POWERUP_DURATION, POWERUP_TYPES, POWERUP_DROP_CHANCE,
    SHIELD_MAX_HP, SCORE_LEVEL_CLEAR, SCORE_PERFECT_CLEAR, SCORE_POWERUP_CATCH,
    COMBO_DIVISOR, COMBO_MAX_MULT, LEVEL_COUNT, EXPLOSION_RADIUS,
    CONTROL_MOUSE, CONTROL_KEYBOARD,
)
from config import ConfigManager, TRANSLATIONS
from sound_effects import SoundManager
from particles import ParticleManager
from paddle import Paddle
from ball import Ball
from powerup import PowerUp, draw_icon
from levels import LevelManager
import ui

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
        pygame.display.set_caption("Arkanoid Deluxe")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()

        # Config & localization
        self.config = ConfigManager()

        # Engine systems
        self.sound = SoundManager()
        self.sound.enabled = self.sound.enabled and self.config.get("sound_enabled")
        self.sound.set_volume(self.config.get("volume"))
        self.sound.set_music_enabled(self.config.get("music_enabled"))
        self.sound.start_music()
        self.particles = ParticleManager(
            quality=self.config.get("particle_quality"),
            screen_shake=self.config.get("screen_shake"),
        )

        # Session state
        self.state = STATE_MENU
        self.state_frames = 0
        self.control_mode = self.config.get("control_mode")
        self.score = 0
        self.high_score = self.config.get("high_score")
        self.new_record = False
        self.lives = 3
        self.combo = 0
        self.max_combo = 0
        self.level = 1
        self.stats = {"bricks": 0, "powerups": 0}
        self.last_clear_bonus = {}

        # Entities
        self.paddle = None
        self.balls = []
        self.bricks = []
        self.powerups = []
        self.shield_hp = 0

        # FX state
        self.wall_flash = {"left": 0, "right": 0, "top": 0}
        self.intro_timer = 0
        self.dust = self._make_dust()

        # Background (pre-rendered once)
        self.background = self._build_background()
        self.overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self.overlay.fill((14, 16, 22, 185))

        # Selection indices
        self.menu_idx = 0
        self.pause_idx = 0
        self.end_idx = 0
        self.settings_idx = 0
        self.settings_feedback_timer = 0

        # Menu buttons
        cx = SCREEN_WIDTH // 2
        self.menu_buttons = [
            ui.Button(pygame.Rect(cx - 130, 420, 260, 50), lambda: self.t("PLAY"),
                      self._start_new_game, accent=ACCENT_GREEN),
            ui.Button(pygame.Rect(cx - 130, 482, 260, 50), lambda: self.t("SETTINGS"),
                      lambda: self._set_state(STATE_SETTINGS), accent=ACCENT_AMBER),
            ui.Button(pygame.Rect(cx - 130, 544, 260, 50), lambda: self.t("QUIT"),
                      self._quit_game, accent=ACCENT_RED),
        ]
        self.pause_buttons = [
            ui.Button(pygame.Rect(cx - 120, 330, 240, 46), lambda: self.t("RESUME"),
                      lambda: self._set_state(STATE_PLAYING), accent=ACCENT_GREEN),
            ui.Button(pygame.Rect(cx - 120, 388, 240, 46), lambda: self.t("RESTART"),
                      self._restart_session, accent=ACCENT_AMBER),
            ui.Button(pygame.Rect(cx - 120, 446, 240, 46), lambda: self.t("TO_MENU"),
                      self._quit_to_menu, accent=ACCENT_RED),
        ]
        self.end_buttons = [
            ui.Button(pygame.Rect(cx - 120, 462, 240, 46),
                      lambda: self.t("PLAY_AGAIN" if self.state == STATE_VICTORY else "RESTART"),
                      self._restart_session, accent=ACCENT_GREEN),
            ui.Button(pygame.Rect(cx - 120, 520, 240, 46), lambda: self.t("TO_MENU"),
                      self._quit_to_menu, accent=ACCENT_RED),
        ]

        self._reset_game()
        self.state = STATE_MENU

    # ------------------------------------------------------------------
    # Localization helpers
    # ------------------------------------------------------------------
    def t(self, key):
        val = TRANSLATIONS.get(key, {})
        if isinstance(val, dict):
            return val.get(self.config.get("language"), val.get("en", key))
        return key

    def level_name(self, level_num):
        names = TRANSLATIONS.get("LEVEL_NAMES", [])
        if 1 <= level_num <= len(names):
            return names[level_num - 1].get(self.config.get("language"),
                                            names[level_num - 1].get("en", ""))
        return self.t("LEVEL_ENDLESS")

    # ------------------------------------------------------------------
    # Static visuals
    # ------------------------------------------------------------------
    def _make_dust(self):
        return [
            {
                "x": random.uniform(0, SCREEN_WIDTH),
                "y": random.uniform(0, SCREEN_HEIGHT),
                "spd": random.uniform(0.08, 0.3),
                "phase": random.uniform(0, math.pi * 2),
                "r": random.choice((1, 1, 2)),
            }
            for _ in range(26)
        ]

    def _build_background(self):
        surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        for y in range(SCREEN_HEIGHT):
            pygame.draw.line(surf, ui.color_mix(BG_TOP, BG_BOTTOM, y / SCREEN_HEIGHT),
                             (0, y), (SCREEN_WIDTH, y))
        # Smooth rectangular vignette: many thin steps so no banding is visible
        vign = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        steps = 90
        inset_max = 210
        for i in range(steps):
            t = (i + 0.5) / steps
            inset = int(inset_max * t)
            alpha = int(VIGNETTE_STRENGTH * (t ** 1.6) / steps * 2.4)
            pygame.draw.rect(vign, (0, 0, 0, alpha),
                             (inset, inset, SCREEN_WIDTH - 2 * inset, SCREEN_HEIGHT - 2 * inset),
                             width=2)
        surf.blit(vign, (0, 0))
        return surf.convert()

    # ------------------------------------------------------------------
    # Session control
    # ------------------------------------------------------------------
    def _set_state(self, state):
        self.state = state
        self.state_frames = 0

    def _reset_game(self):
        """Fresh session: score, lives, level 1."""
        self.score = 0
        self.lives = 3
        self.combo = 0
        self.max_combo = 0
        self.level = 1
        self.new_record = False
        self.stats = {"bricks": 0, "powerups": 0}
        self._load_current_level()

    def _load_current_level(self):
        self.paddle = Paddle()
        self.balls = [Ball(self.paddle.rect.centerx, PADDLE_Y - 24)]
        ball_speed = min(BALL_MAX_SPEED, BALL_BASE_SPEED + BALL_SPEED_PER_LEVEL * (self.level - 1))
        for b in self.balls:
            b.speed = ball_speed
            b.vx, b.vy = 0.0, -b.speed
        self.bricks = LevelManager.load_level(self.level)
        self.powerups.clear()
        self.particles.clear()
        self.shield_hp = 0
        self.perfect_level = True
        self.intro_timer = 130
        self.wall_flash = {"left": 0, "right": 0, "top": 0}

    def _start_new_game(self):
        self._reset_game()
        self._set_state(STATE_PLAYING)

    def _restart_session(self):
        self._start_new_game()

    def _quit_to_menu(self):
        self._save_high_score()
        self._set_state(STATE_MENU)

    def _quit_game(self):
        self._save_high_score()
        pygame.quit()
        raise SystemExit(0)

    def _save_high_score(self):
        if self.score > self.high_score:
            self.high_score = self.score
            self.new_record = True
            self.config.set("high_score", self.high_score)

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS)
            running = self._handle_events()
            self._update()
            self._draw()
        self._save_high_score()
        pygame.quit()

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def _handle_events(self):
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB or event.key == pygame.K_c:
                    self._toggle_control_mode(mouse_pos)
                    continue

                if event.key == pygame.K_ESCAPE:
                    if self.state == STATE_PLAYING:
                        self._set_state(STATE_PAUSED)
                    elif self.state == STATE_PAUSED:
                        self._set_state(STATE_PLAYING)
                    elif self.state == STATE_SETTINGS:
                        self._set_state(STATE_MENU)
                    continue

                if self.state == STATE_MENU:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.menu_idx = (self.menu_idx - 1) % len(self.menu_buttons)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.menu_idx = (self.menu_idx + 1) % len(self.menu_buttons)
                    elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        self.menu_buttons[self.menu_idx].activate()
                    elif event.key == pygame.K_F10:
                        self._start_new_game()

                elif self.state == STATE_SETTINGS:
                    n = len(self._settings_options()) + 1  # +1 = back button
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.settings_idx = (self.settings_idx - 1) % n
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.settings_idx = (self.settings_idx + 1) % n
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        self._adjust_setting(self.settings_idx, -1)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        self._adjust_setting(self.settings_idx, +1)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self._adjust_setting(self.settings_idx, 0)

                elif self.state == STATE_PLAYING:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        self._launch_stuck_balls()
                        self.paddle.shoot_lasers(self.particles, self.sound)

                elif self.state == STATE_PAUSED:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.pause_idx = (self.pause_idx - 1) % len(self.pause_buttons)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.pause_idx = (self.pause_idx + 1) % len(self.pause_buttons)
                    elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        self.pause_buttons[self.pause_idx].activate()
                    elif event.key == pygame.K_r:
                        self._restart_session()
                    elif event.key == pygame.K_q:
                        self._quit_to_menu()

                elif self.state == STATE_LEVEL_CLEAR:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN) and self.state_frames > 25:
                        self.level += 1
                        self._load_current_level()
                        self._set_state(STATE_PLAYING)

                elif self.state in (STATE_GAME_OVER, STATE_VICTORY):
                    if self.state_frames > 25:
                        if event.key in (pygame.K_UP, pygame.K_w):
                            self.end_idx = (self.end_idx - 1) % len(self.end_buttons)
                        elif event.key in (pygame.K_DOWN, pygame.K_s):
                            self.end_idx = (self.end_idx + 1) % len(self.end_buttons)
                        elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                            self.end_buttons[self.end_idx].activate()

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == STATE_MENU:
                    for i, btn in enumerate(self.menu_buttons):
                        if btn.hit(mouse_pos):
                            self.menu_idx = i
                            btn.activate()
                            break

                elif self.state == STATE_SETTINGS:
                    self._handle_settings_click(mouse_pos)

                elif self.state == STATE_PLAYING:
                    self._launch_stuck_balls()
                    self.paddle.shoot_lasers(self.particles, self.sound)

                elif self.state == STATE_PAUSED:
                    for i, btn in enumerate(self.pause_buttons):
                        if btn.hit(mouse_pos):
                            self.pause_idx = i
                            btn.activate()
                            break

                elif self.state == STATE_LEVEL_CLEAR:
                    if self.state_frames > 25:
                        self.level += 1
                        self._load_current_level()
                        self._set_state(STATE_PLAYING)

                elif self.state in (STATE_GAME_OVER, STATE_VICTORY):
                    if self.state_frames > 25:
                        for i, btn in enumerate(self.end_buttons):
                            if btn.hit(mouse_pos):
                                self.end_idx = i
                                btn.activate()
                                break

        return True

    def _toggle_control_mode(self, mouse_pos):
        self.control_mode = CONTROL_KEYBOARD if self.control_mode == CONTROL_MOUSE else CONTROL_MOUSE
        self.config.set("control_mode", self.control_mode)
        if self.state == STATE_PLAYING:
            txt = "KEYBOARD" if self.control_mode == CONTROL_KEYBOARD else "MOUSE"
            self.particles.create_floating_text(f"{txt}", SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 80, ACCENT_TEAL)

    def _launch_stuck_balls(self):
        for ball in self.balls:
            ball.launch()

    # ------------------------------------------------------------------
    # Settings
    # ------------------------------------------------------------------
    def _settings_options(self):
        lang = self.config.get("language")
        return [
            ("LANGUAGE", "English" if lang == "en" else "Русский"),
            ("CONTROLS", self.t("CONTROL_MOUSE") if self.control_mode == CONTROL_MOUSE else self.t("CONTROL_KEYBOARD")),
            ("SOUND", self.t("ENABLED") if self.sound.enabled else self.t("DISABLED")),
            ("MUSIC", self.t("ENABLED") if self.config.get("music_enabled") else self.t("DISABLED")),
            ("VOLUME", f"{int(self.config.get('volume') * 100)}%"),
            ("PARTICLES", self.config.get("particle_quality")),
            ("SCREEN_SHAKE", self.t("ENABLED") if self.config.get("screen_shake") else self.t("DISABLED")),
            ("RESET_HS", ""),
        ]

    def _adjust_setting(self, idx, direction):
        """direction: 0 = cycle/activate, -1/+1 = prev/next value."""
        if idx == 0:
            self.config.set("language", "ru" if self.config.get("language") == "en" else "en")
        elif idx == 1:
            self.control_mode = CONTROL_KEYBOARD if self.control_mode == CONTROL_MOUSE else CONTROL_MOUSE
            self.config.set("control_mode", self.control_mode)
        elif idx == 2:
            self.sound.enabled = not self.sound.enabled
            self.config.set("sound_enabled", self.sound.enabled)
        elif idx == 3:
            music = not self.config.get("music_enabled")
            self.config.set("music_enabled", music)
            self.sound.set_music_enabled(music)
        elif idx == 4:
            vol = self.config.get("volume") + 0.1 * (direction if direction else 1)
            vol = max(0.0, min(1.0, round(vol, 2)))
            self.config.set("volume", vol)
            self.sound.set_volume(vol)
        elif idx == 5:
            quals = ["HIGH", "MEDIUM", "LOW"]
            cur = self.config.get("particle_quality")
            if direction < 0:
                cur = quals[(quals.index(cur) - 1) % len(quals)]
            else:
                cur = quals[(quals.index(cur) + 1) % len(quals)]
            self.config.set("particle_quality", cur)
            self.particles.set_quality(cur)
        elif idx == 6:
            shake = not self.config.get("screen_shake")
            self.config.set("screen_shake", shake)
            self.particles.set_screen_shake(shake)
        elif idx == 7:
            # Destructive action: only Enter / a click may wipe the record, never
            # the "previous value" arrow keys players scroll the list with.
            if direction != 0:
                return
            self.high_score = 0
            self.new_record = False
            self.config.set("high_score", 0)
            self.settings_feedback_timer = 90
        elif idx == 8:
            self._set_state(STATE_MENU)

    def _handle_settings_click(self, mouse_pos):
        rows = self._settings_options()
        box_left = SCREEN_WIDTH // 2 - 290
        start_y = 168
        row_h = 47
        for i in range(len(rows)):
            rect = pygame.Rect(box_left, start_y + i * row_h, 580, 42)
            if rect.collidepoint(mouse_pos):
                self.settings_idx = i
                if i == 4:  # volume row: click side to adjust
                    direction = 1 if mouse_pos[0] > rect.centerx else -1
                    self._adjust_setting(i, direction)
                else:
                    self._adjust_setting(i, 0)
                return
        back_rect = pygame.Rect(SCREEN_WIDTH // 2 - 130, start_y + len(rows) * row_h + 14, 260, 46)
        if back_rect.collidepoint(mouse_pos):
            self._set_state(STATE_MENU)
        else:
            self.settings_idx = len(rows)  # selects the back button for Enter key

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def _update(self):
        self.state_frames += 1
        self.particles.update()
        self._update_dust()
        self._sync_hover(pygame.mouse.get_pos())

        if self.settings_feedback_timer > 0:
            self.settings_feedback_timer -= 1
        for side in self.wall_flash:
            if self.wall_flash[side] > 0:
                self.wall_flash[side] -= 1

        if self.state != STATE_PLAYING:
            return

        mouse_pos = pygame.mouse.get_pos()
        keys_pressed = pygame.key.get_pressed()

        # Level intro countdown
        if self.intro_timer > 0:
            self.intro_timer -= 1

        # Paddle & bricks
        self.paddle.update(self.control_mode, mouse_pos, keys_pressed, self.particles)
        for brick in self.bricks:
            brick.update()

        # Lasers vs bricks
        for laser in list(self.paddle.lasers):
            for brick in list(self.bricks):
                if laser.rect.colliderect(brick.rect):
                    if laser in self.paddle.lasers:
                        self.paddle.lasers.remove(laser)
                    self.particles.create_sparks(laser.x, brick.rect.bottom, (220, 130, 110), count=6)
                    self._destroy_brick(brick)
                    break

        # Balls
        remaining = []
        for ball in list(self.balls):
            status = ball.update(self.paddle, self.particles)

            # Wall flash FX
            if status in ("left", "right", "top"):
                self.wall_flash[status] = 7

            ball.check_paddle_collision(self.paddle, self.sound, self.particles)

            # Shield bounce
            if self.shield_hp > 0 and ball.vy > 0 and ball.y + ball.radius >= SCREEN_HEIGHT - 14:
                ball.y = SCREEN_HEIGHT - 14 - ball.radius
                ball.vy = -abs(ball.vy)
                self.shield_hp -= 1
                self.sound.play('shield_bounce')
                self.particles.create_sparks(ball.x, SCREEN_HEIGHT - 12, ACCENT_BLUE, count=14)

            # Brick collisions
            for brick in list(self.bricks):
                col = ball.check_brick_collision(brick)
                if col == "hit":
                    self._destroy_brick(brick, ball)
                    break
                if col == "bounce":
                    self._destroy_brick(brick, ball)   # unbreakable: sound & sparks only
                    break

            # Safety: never let the ball stay inside geometry
            for brick in self.bricks:
                if ball.push_out_of(brick):
                    break

            if status != "lost":
                remaining.append(ball)

        self.balls = remaining

        # Auto-launch idle stuck balls
        for ball in self.balls:
            if ball.is_stuck and ball.stuck_frames > BALL_MAX_STUCK_FRAMES:
                ball.launch()

        # Life lost
        if not self.balls:
            self._lose_life()
            if self.state != STATE_PLAYING:
                return  # game over — do not run level-completion checks on a dead session

        # Power-ups
        for pu in list(self.powerups):
            if not pu.update():
                self.powerups.remove(pu)
            elif pu.rect.colliderect(self.paddle.rect.inflate(4, 8)):
                self._apply_powerup(pu)
                self.powerups.remove(pu)

        # Level completion
        if not any(not b.is_unbreakable for b in self.bricks):
            self._complete_level()

    def _lose_life(self):
        self.lives -= 1
        self.combo = 0
        self.perfect_level = False
        self.sound.play('lose_life')
        self.particles.add_screen_shake(7.0)
        if self.lives <= 0:
            self._save_high_score()
            self.sound.play('game_over')
            self._set_state(STATE_GAME_OVER)
            self.end_idx = 0
        else:
            ball = Ball(self.paddle.rect.centerx, PADDLE_Y - 24)
            ball.speed = min(BALL_MAX_SPEED, BALL_BASE_SPEED + BALL_SPEED_PER_LEVEL * (self.level - 1))
            self.balls = [ball]

    def _complete_level(self):
        bonus = {"level": SCORE_LEVEL_CLEAR, "perfect": 0}
        if self.perfect_level:
            bonus["perfect"] = SCORE_PERFECT_CLEAR
        self.score += bonus["level"] + bonus["perfect"]
        self.last_clear_bonus = bonus
        self._save_high_score()

        if self.level >= LEVEL_COUNT:
            self.sound.play('victory')
            self._set_state(STATE_VICTORY)
            self.end_idx = 0
        else:
            self.sound.play('level_clear')
            self._set_state(STATE_LEVEL_CLEAR)

    # ------------------------------------------------------------------
    # Bricks & powerups
    # ------------------------------------------------------------------
    def _combo_tier(self):
        return min(COMBO_MAX_MULT, 1 + self.combo // COMBO_DIVISOR)

    def _destroy_brick(self, brick, ball=None, chain=False):
        # A single frame can reach the same brick several times: TNT blasts keep
        # iterating snapshots that still contain bricks destroyed by an earlier
        # blast of the same chain. Ignoring ghosts keeps score, stats and combo
        # credited exactly once per brick and stops blast chains from recursing
        # through bricks that no longer exist.
        if brick not in self.bricks:
            return

        fireball = bool(ball and ball.is_fireball and not brick.is_unbreakable)
        destroyed = brick.hit(damage=1, force_destroy=fireball)

        if not destroyed:
            self.sound.play('metal_hit')
            self.particles.create_sparks(brick.rect.centerx, brick.rect.centery,
                                         (170, 176, 190), count=7)
            return

        self.bricks.remove(brick)
        self.stats["bricks"] += 1

        # Compare the combo tier before and after this brick so the "COMBO xN"
        # announcement fires only when the multiplier actually goes up.
        old_tier = self._combo_tier()
        self.combo += 1
        new_tier = self._combo_tier()
        self.max_combo = max(self.max_combo, self.combo)
        if new_tier > old_tier and new_tier > 1:
            self.sound.play('combo')
            self.particles.create_floating_text(
                f"{self.t('COMBO')} x{new_tier}!", brick.rect.centerx, brick.rect.top - 18, ACCENT_PURPLE)

        mult = self._combo_tier()
        points = brick.points * mult
        self.score += points
        if brick.points > 0:
            txt = f"+{points}" if mult == 1 else f"+{points} x{mult}"
            self.particles.create_floating_text(txt, brick.rect.centerx, brick.rect.centery, brick.color())

        self.particles.create_explosion(brick.rect.centerx, brick.rect.centery, brick.color())
        self.particles.add_screen_shake(2.5)

        if brick.b_type == "glass":
            self.sound.play('glass_hit')
        elif not brick.is_explosive:
            self.sound.play('brick_hit')

        if brick.is_explosive:
            self.sound.play('explosion')
            self.particles.add_screen_shake(6.0)
            self.particles.create_shockwave(brick.rect.centerx, brick.rect.centery, ACCENT_AMBER)
            for adj in list(self.bricks):
                dist = math.hypot(adj.rect.centerx - brick.rect.centerx,
                                  adj.rect.centery - brick.rect.centery)
                if dist < EXPLOSION_RADIUS:
                    self._destroy_brick(adj, ball, chain=True)

        # Drops: spawner always drops a good capsule; others weighted random
        if brick.b_type == "spawner":
            self.powerups.append(PowerUp(brick.rect.centerx, brick.rect.centery, force_good=True))
        elif chain:
            pass
        elif random.random() < POWERUP_DROP_CHANCE:
            self.powerups.append(PowerUp(brick.rect.centerx, brick.rect.centery))

    def _apply_powerup(self, pu):
        self.stats["powerups"] += 1
        names = TRANSLATIONS.get("POWERUPS", {})
        display = names.get(pu.type_code, {}).get(self.config.get("language"),
                                                  names.get(pu.type_code, {}).get("en", pu.type_code))
        color = ACCENT_RED if pu.is_bad else pu.color
        self.particles.create_floating_text(display, self.paddle.rect.centerx,
                                            self.paddle.rect.top - 24, color, font_size=24)
        self.particles.create_sparks(pu.x, pu.y, pu.color, count=12)

        code = pu.type_code
        if pu.is_bad:
            self.sound.play('bad_powerup')
            self.particles.add_screen_shake(3.0)
        else:
            self.sound.play('powerup')
            self.score += SCORE_POWERUP_CATCH

        if code == "ENLARGE":
            self.paddle.set_powerup("ENLARGE", POWERUP_DURATION)
        elif code == "SHRINK":
            self.paddle.set_powerup("SHRINK", POWERUP_DURATION)
        elif code == "LASER":
            self.paddle.set_powerup("LASER", POWERUP_DURATION)
        elif code == "MAGNET":
            self.paddle.set_powerup("MAGNET", POWERUP_DURATION)
        elif code == "MULTIBALL":
            parents = list(self.balls)[:MAX_BALLS]
            for b in parents:
                if len(self.balls) >= MAX_BALLS:
                    break
                for spread in (+0.5, -0.5):
                    if len(self.balls) >= MAX_BALLS:
                        break
                    nb = Ball(b.x, b.y)
                    nb.speed = b.speed
                    nb.vx, nb.vy = b.vx, b.vy
                    nb.launch_up(spread)
                    self.balls.append(nb)
        elif code == "FIREBALL":
            for b in self.balls:
                b.set_fireball(POWERUP_DURATION)
        elif code == "SLOW":
            for b in self.balls:
                self._rescale_ball(b, 0.75, floor=4.2)
        elif code == "SPEED":
            for b in self.balls:
                self._rescale_ball(b, 1.22, ceil=BALL_MAX_SPEED)
        elif code == "SHIELD":
            self.shield_hp = SHIELD_MAX_HP
        elif code == "LIFE":
            self.lives = min(9, self.lives + 1)

    @staticmethod
    def _rescale_ball(ball, factor, floor=None, ceil=None):
        new_speed = ball.speed * factor
        if floor is not None:
            new_speed = max(floor, new_speed)
        if ceil is not None:
            new_speed = min(ceil, new_speed)
        mag = math.hypot(ball.vx, ball.vy) or 1.0
        k = new_speed / mag
        ball.vx *= k
        ball.vy *= k
        ball.speed = new_speed

    # ------------------------------------------------------------------
    # Hover sync & ambient
    # ------------------------------------------------------------------
    def _sync_hover(self, mouse_pos):
        if self.state == STATE_MENU:
            for i, btn in enumerate(self.menu_buttons):
                if btn.hit(mouse_pos):
                    self.menu_idx = i
                    break
        elif self.state == STATE_PAUSED:
            for i, btn in enumerate(self.pause_buttons):
                if btn.hit(mouse_pos):
                    self.pause_idx = i
                    break
        elif self.state in (STATE_GAME_OVER, STATE_VICTORY):
            for i, btn in enumerate(self.end_buttons):
                if btn.hit(mouse_pos):
                    self.end_idx = i
                    break

    def _update_dust(self):
        for d in self.dust:
            d["y"] += d["spd"]
            d["phase"] += 0.01
            d["x"] += math.sin(d["phase"]) * 0.15
            if d["y"] > SCREEN_HEIGHT:
                d["y"] = -4
                d["x"] = random.uniform(0, SCREEN_WIDTH)

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def _draw(self):
        off_x, off_y = self.particles.get_shake_offset()

        self.screen.blit(self.background, (0, 0))
        self._draw_dust()
        self._draw_walls(off_x, off_y)

        in_game = self.state in (STATE_PLAYING, STATE_PAUSED, STATE_LEVEL_CLEAR,
                                 STATE_GAME_OVER, STATE_VICTORY)

        if in_game:
            # Field-only furniture: the shield must not leak onto the menu after
            # the player quits a run with an active shield.
            self._draw_shield(off_x, off_y)
            for brick in self.bricks:
                brick.draw(self.screen, off_x, off_y)
            for pu in self.powerups:
                pu.draw(self.screen, off_x, off_y)
            if self.paddle:
                self.paddle.draw(self.screen, off_x, off_y)
            for ball in self.balls:
                ball.draw_aim_guide(self.screen, self.paddle)
            for ball in self.balls:
                ball.draw(self.screen, off_x, off_y)

        self.particles.draw(self.screen, off_x, off_y)

        if in_game:
            self._draw_hud()
            self._draw_effects_bar()
            self._draw_fall_warnings()

        # Overlays
        if self.state == STATE_MENU:
            self._draw_menu()
        elif self.state == STATE_SETTINGS:
            self._draw_settings()
        elif self.state == STATE_PAUSED:
            self._draw_pause()
        elif self.state == STATE_LEVEL_CLEAR:
            self._draw_banner(
                self.t("LEVEL_CLEAR"), ACCENT_GREEN,
                extra_lines=self._clear_stats_lines())
        elif self.state == STATE_GAME_OVER:
            self._draw_banner(
                self.t("GAME_OVER"), ACCENT_RED,
                extra_lines=self._end_stats_lines(), buttons=self.end_buttons)
        elif self.state == STATE_VICTORY:
            self._draw_banner(
                self.t("VICTORY"), ACCENT_GOLD,
                extra_lines=self._end_stats_lines(), buttons=self.end_buttons)

        if self.state == STATE_PLAYING and self.intro_timer > 0:
            self._draw_intro()

        pygame.display.flip()

    def _draw_dust(self):
        for d in self.dust:
            t = 0.5 + 0.5 * math.sin(d["phase"] * 2)
            col = ui.color_mix(BG_TOP, (118, 126, 148), t * 0.5)
            pygame.draw.circle(self.screen, col, (int(d["x"]), int(d["y"])), d["r"])

    def _draw_walls(self, off_x=0, off_y=0):
        ox, oy = int(off_x), int(off_y)
        pygame.draw.rect(self.screen, WALL_COLOR, (-6 + ox, PLAY_TOP + oy, WALL_W + 6, SCREEN_HEIGHT))
        pygame.draw.rect(self.screen, WALL_COLOR, (SCREEN_WIDTH - WALL_W + ox, PLAY_TOP + oy, WALL_W + 6, SCREEN_HEIGHT))
        # Inner edges
        pygame.draw.line(self.screen, WALL_EDGE, (PLAY_LEFT + ox, PLAY_TOP + oy), (PLAY_LEFT + ox, SCREEN_HEIGHT + oy), 2)
        pygame.draw.line(self.screen, WALL_EDGE, (PLAY_RIGHT + ox, PLAY_TOP + oy), (PLAY_RIGHT + ox, SCREEN_HEIGHT + oy), 2)
        pygame.draw.line(self.screen, WALL_EDGE, (PLAY_LEFT + ox, PLAY_TOP + oy), (PLAY_RIGHT + ox, PLAY_TOP + oy), 2)
        # Bounce flashes
        for side, timer in self.wall_flash.items():
            if timer > 0:
                k = timer / 7.0
                col = ui.color_mix(WALL_EDGE, (235, 235, 240), k * 0.8)
                if side == "left":
                    pygame.draw.line(self.screen, col, (PLAY_LEFT + ox, PLAY_TOP + oy), (PLAY_LEFT + ox, SCREEN_HEIGHT + oy), 3)
                elif side == "right":
                    pygame.draw.line(self.screen, col, (PLAY_RIGHT + ox, PLAY_TOP + oy), (PLAY_RIGHT + ox, SCREEN_HEIGHT + oy), 3)
                else:
                    pygame.draw.line(self.screen, col, (PLAY_LEFT + ox, PLAY_TOP + oy), (PLAY_RIGHT + ox, PLAY_TOP + oy), 3)

    def _draw_shield(self, off_x=0, off_y=0):
        if self.shield_hp <= 0:
            return
        ox, oy = int(off_x), int(off_y)
        seg_w = (PLAY_RIGHT - PLAY_LEFT - 12) // SHIELD_MAX_HP
        for i in range(self.shield_hp):
            x = PLAY_LEFT + 6 + i * seg_w
            rect = pygame.Rect(x + ox, SCREEN_HEIGHT - 10 + oy, seg_w - 6, 6)
            pygame.draw.rect(self.screen, ACCENT_BLUE, rect, border_radius=3)
            pygame.draw.rect(self.screen, ui.lighten(ACCENT_BLUE, 0.4), (rect.x, rect.y, rect.w, 2), border_radius=2)

    def _draw_hud(self):
        pygame.draw.rect(self.screen, PANEL_DARK, (0, 0, SCREEN_WIDTH, HUD_HEIGHT))
        pygame.draw.line(self.screen, EDGE_DARK, (0, HUD_HEIGHT), (SCREEN_WIDTH, HUD_HEIGHT), 2)
        mid_y = HUD_HEIGHT // 2

        def blit_left(text, x, size, bold, color):
            surf = ui.get_text(text, size, bold, color)
            self.screen.blit(surf, surf.get_rect(midleft=(x, mid_y)))
            return surf.get_width()

        # Score
        lbl_w = blit_left(self.t("SCORE"), 24, 13, True, TEXT_FAINT)
        blit_left(f"{self.score:06d}", 30 + lbl_w, 19, True, TEXT_PRIMARY)

        # High score
        hl_w = blit_left(self.t("HIGH"), 250, 13, True, TEXT_FAINT)
        hi_color = ACCENT_GOLD if (self.score > 0 and self.score >= self.high_score) else TEXT_MUTED
        blit_left(f"{self.high_score:06d}", 256 + hl_w, 19, True, hi_color)

        # Level
        total = max(LEVEL_COUNT, self.level)
        ui.draw_text(self.screen, f"{self.t('LEVEL')} {self.level}/{total}", SCREEN_WIDTH // 2,
                     mid_y, size=17, bold=True, color=ACCENT_AMBER)

        # Combo chip
        if self.combo >= 2:
            tier = self._combo_tier()
            chip_txt = f"{self.t('COMBO')} x{tier}"
            chip_surf = ui.get_text(chip_txt, 15, True, TEXT_PRIMARY)
            chip_rect = pygame.Rect(0, 0, chip_surf.get_width() + 20, 26)
            chip_rect.right = SCREEN_WIDTH - 180
            chip_rect.centery = mid_y
            pygame.draw.rect(self.screen, (48, 40, 62), chip_rect, border_radius=13)
            pygame.draw.rect(self.screen, ACCENT_PURPLE, chip_rect, width=1, border_radius=13)
            self.screen.blit(chip_surf, chip_surf.get_rect(center=chip_rect.center))

        # Lives (mini paddles)
        shown = min(self.lives, 6)
        for i in range(shown):
            lx = SCREEN_WIDTH - 34 - i * 26
            pygame.draw.rect(self.screen, ACCENT_GREEN, (lx, mid_y - 3, 20, 7), border_radius=3)
            pygame.draw.rect(self.screen, ui.darken(ACCENT_GREEN, 0.4), (lx, mid_y - 3, 20, 7), width=1, border_radius=3)
        if self.lives > 6:
            surf = ui.get_text(f"x{self.lives}", 13, True, TEXT_MUTED)
            self.screen.blit(surf, surf.get_rect(midright=(SCREEN_WIDTH - 34 - 6 * 26 - 8, mid_y)))

    def _draw_effects_bar(self):
        """Active power-up icons with remaining-time bars (left, under HUD)."""
        effects = []
        for code, timer in self.paddle.active_powerups():
            effects.append((code, timer, POWERUP_DURATION,
                            ACCENT_RED if code == "SHRINK" else ACCENT_TEAL))
        if any(b.is_fireball for b in self.balls):
            ftimer = max((b.fireball_timer for b in self.balls if b.is_fireball), default=0)
            effects.append(("FIREBALL", ftimer, POWERUP_DURATION, ACCENT_AMBER))
        if self.shield_hp > 0:
            effects.append(("SHIELD", self.shield_hp, SHIELD_MAX_HP, ACCENT_BLUE))

        x = 26
        y = HUD_HEIGHT + 22
        for code, timer, full, color in effects:
            pygame.draw.circle(self.screen, PANEL_COLOR, (x, y), 12)
            pygame.draw.circle(self.screen, EDGE_DARK, (x, y), 12, width=1)
            draw_icon(self.screen, code, x, y, color)
            frac = max(0.0, min(1.0, timer / full))
            bar = pygame.Rect(x - 12, y + 16, 24, 3)
            ui.draw_progress_bar(self.screen, bar, frac, color)
            x += 34

    def _draw_fall_warnings(self):
        """Pulsing marker where a ball is about to fall off-screen."""
        tick = pygame.time.get_ticks() * 0.006
        for ball in self.balls:
            if ball.is_stuck or ball.vy <= 0 or ball.y < PADDLE_Y - 10:
                continue
            k = 0.5 + 0.5 * math.sin(tick * 3)
            x = max(PLAY_LEFT + 16, min(PLAY_RIGHT - 16, int(ball.x)))
            y = SCREEN_HEIGHT - 16
            col = ui.color_mix(ACCENT_RED, (235, 235, 240), k * 0.5)
            size = 5 + int(2 * k)
            pygame.draw.polygon(self.screen, col,
                                [(x, y + size), (x - size, y - size // 2), (x + size, y - size // 2)])

    # ------------------------------------------------------------------
    # Overlays
    # ------------------------------------------------------------------
    def _draw_menu(self):
        self.screen.blit(self.overlay, (0, 0))
        bob = math.sin(pygame.time.get_ticks() * 0.0018) * 2

        ui.draw_text(self.screen, self.t("TITLE"), SCREEN_WIDTH // 2, 150 + bob,
                     size=52, bold=True, color=TEXT_PRIMARY)
        # Amber underline
        underline_w = 220
        pygame.draw.rect(self.screen, ACCENT_AMBER,
                         (SCREEN_WIDTH // 2 - underline_w // 2, 186 + bob, underline_w, 3), border_radius=2)
        ui.draw_text(self.screen, self.t("SUBTITLE"), SCREEN_WIDTH // 2, 216 + bob,
                     size=17, color=TEXT_MUTED)

        # High score chip
        chip_txt = f"{self.t('HIGH')}: {self.high_score:06d}"
        chip_surf = ui.get_text(chip_txt, 15, True, ACCENT_GOLD)
        chip_rect = pygame.Rect(0, 0, chip_surf.get_width() + 28, 30)
        chip_rect.center = (SCREEN_WIDTH // 2, 262)
        ui.draw_panel(self.screen, chip_rect, body=PANEL_COLOR, border=EDGE_DARK, radius=15, shadow=False)
        self.screen.blit(chip_surf, chip_surf.get_rect(center=chip_rect.center))

        mouse_pos = pygame.mouse.get_pos()
        for i, btn in enumerate(self.menu_buttons):
            btn.draw(self.screen, mouse_pos, selected=(i == self.menu_idx))

        # Compact instructions
        y = 622
        for i, item in enumerate(TRANSLATIONS.get("INSTRUCTIONS", [])[:5]):
            line = item.get(self.config.get("language"), item.get("en", ""))
            ui.draw_text(self.screen, line, SCREEN_WIDTH // 2, y + i * 22, size=13,
                         color=TEXT_FAINT if i else ACCENT_TEAL)

        ui.draw_text(self.screen, "v2.0", SCREEN_WIDTH - 40, SCREEN_HEIGHT - 16, size=12, color=TEXT_FAINT)

    def _draw_settings(self):
        self.screen.blit(self.overlay, (0, 0))
        ui.draw_text(self.screen, self.t("SETTINGS"), SCREEN_WIDTH // 2, 108, size=36, bold=True, color=ACCENT_AMBER)

        rows = self._settings_options()
        box_left = SCREEN_WIDTH // 2 - 290
        start_y = 168
        row_h = 47
        mouse_pos = pygame.mouse.get_pos()

        for i, (key, value) in enumerate(rows):
            rect = pygame.Rect(box_left, start_y + i * row_h, 580, 42)
            is_sel = (i == self.settings_idx) or rect.collidepoint(mouse_pos)
            body = ui.lighten(PANEL_COLOR, 0.06) if is_sel else PANEL_COLOR
            accent = ACCENT_AMBER if i == self.settings_idx else EDGE_DARK
            ui.draw_panel(self.screen, rect, body=body, border=accent, radius=8, shadow=False,
                          border_w=1 if is_sel else 1)

            ui.draw_text(self.screen, self.t(key), rect.x + 18, rect.centery, size=17,
                         bold=is_sel, color=TEXT_PRIMARY, center=False)

            # Value on the right (right-aligned so long values stay inside the row)
            if key == "VOLUME":
                bar_rect = pygame.Rect(rect.right - 256, rect.centery - 7, 150, 14)
                ui.draw_progress_bar(self.screen, bar_rect, self.config.get("volume"), ACCENT_TEAL)
                surf = ui.get_text(f"< {value} >", 15, True, ACCENT_TEAL)
                self.screen.blit(surf, surf.get_rect(midright=(rect.right - 26, rect.centery)))
            elif value:
                color = ACCENT_TEAL if is_sel else TEXT_MUTED
                surf = ui.get_text(f"<  {value}  >", 15, True, color)
                self.screen.blit(surf, surf.get_rect(midright=(rect.right - 26, rect.centery)))

            if key == "RESET_HS" and self.settings_feedback_timer > 0:
                ui.draw_text(self.screen, self.t("HS_RESET_DONE"), rect.centerx, rect.y - 12,
                             size=13, color=ACCENT_GREEN)

        # Back button
        back_rect = pygame.Rect(SCREEN_WIDTH // 2 - 130, start_y + len(rows) * row_h + 14, 260, 46)
        ui.draw_button(self.screen, back_rect, self.t("BACK"), ACCENT_AMBER,
                       selected=self.settings_idx == len(rows))

    def _draw_pause(self):
        self.screen.blit(self.overlay, (0, 0))
        panel = pygame.Rect(SCREEN_WIDTH // 2 - 200, 240, 400, 290)
        ui.draw_panel(self.screen, panel, body=PANEL_COLOR, border=EDGE_DARK, radius=14)

        ui.draw_text(self.screen, self.t("PAUSED"), SCREEN_WIDTH // 2, panel.y + 52,
                     size=34, bold=True, color=ACCENT_AMBER)
        pygame.draw.rect(self.screen, ACCENT_AMBER,
                         (SCREEN_WIDTH // 2 - 60, panel.y + 78, 120, 2), border_radius=1)

        mouse_pos = pygame.mouse.get_pos()
        for i, btn in enumerate(self.pause_buttons):
            btn.draw(self.screen, mouse_pos, selected=(i == self.pause_idx))

        ui.draw_text(self.screen, self.t("HINT_RESUME"), SCREEN_WIDTH // 2, panel.bottom - 22,
                     size=13, color=TEXT_FAINT)

    def _clear_stats_lines(self):
        bonus = self.last_clear_bonus
        lines = [
            f"{self.t('SCORE')}: {self.score}",
            self.t("LEVEL_BONUS").format(pts=bonus.get("level", 0)),
        ]
        if bonus.get("perfect"):
            lines.append(self.t("PERFECT_BONUS").format(pts=bonus["perfect"]))
        nxt = self.level_name(self.level + 1) if self.level < LEVEL_COUNT else None
        if nxt:
            lines.append(self.t("NEXT_LEVEL").format(name=nxt))
        return lines

    def _end_stats_lines(self):
        lines = [f"{self.t('SCORE')}: {self.score}   |   {self.t('HIGH')}: {self.high_score:06d}"]
        if self.new_record and self.score > 0:
            lines.append(self.t("NEW_RECORD"))
        lines.append(self.t("STAT_BRICKS").format(n=self.stats["bricks"]))
        lines.append(self.t("STAT_POWERUPS").format(n=self.stats["powerups"]))
        lines.append(self.t("STAT_MAX_COMBO").format(n=self.max_combo))
        return lines

    def _draw_banner(self, title, color, extra_lines=None, buttons=None):
        self.screen.blit(self.overlay, (0, 0))
        panel = pygame.Rect(SCREEN_WIDTH // 2 - 320, 200, 640, 380)
        ui.draw_panel(self.screen, panel, body=PANEL_COLOR, border=color, radius=16, border_w=2)

        ui.draw_text(self.screen, title, SCREEN_WIDTH // 2, panel.y + 64, size=40, bold=True, color=color)
        pygame.draw.rect(self.screen, color, (SCREEN_WIDTH // 2 - 70, panel.y + 96, 140, 3), border_radius=1)

        y = panel.y + 136
        for i, line in enumerate(extra_lines or []):
            if line == self.t("NEW_RECORD"):
                ui.draw_text(self.screen, line, SCREEN_WIDTH // 2, y + i * 28, size=19, bold=True, color=ACCENT_GOLD)
            else:
                ui.draw_text(self.screen, line, SCREEN_WIDTH // 2, y + i * 28, size=16,
                             color=TEXT_PRIMARY if i == 0 else TEXT_MUTED)

        if buttons:
            mouse_pos = pygame.mouse.get_pos()
            for i, btn in enumerate(buttons):
                btn.draw(self.screen, mouse_pos, selected=(i == self.end_idx))
        else:
            if self.state_frames > 25 or (self.state_frames // 30) % 2 == 0:
                ui.draw_text(self.screen, self.t("CONTINUE"), SCREEN_WIDTH // 2, panel.bottom - 40,
                             size=15, color=ACCENT_TEAL)

    def _draw_intro(self):
        t = self.intro_timer
        if t > 100:
            alpha_k = (130 - t) / 30.0
        elif t < 30:
            alpha_k = t / 30.0
        else:
            alpha_k = 1.0
        alpha_k = max(0.0, min(1.0, alpha_k))

        panel = pygame.Rect(SCREEN_WIDTH // 2 - 260, 310, 520, 110)
        body = ui.color_mix(BG_TOP, PANEL_COLOR, alpha_k)
        border = ui.color_mix(BG_TOP, ACCENT_AMBER, alpha_k)
        pygame.draw.rect(self.screen, body, panel, border_radius=12)
        pygame.draw.rect(self.screen, border, panel, width=2, border_radius=12)

        num_col = ui.color_mix(BG_TOP, ACCENT_AMBER, alpha_k)
        name_col = ui.color_mix(BG_TOP, TEXT_PRIMARY, alpha_k)
        ui.draw_text(self.screen, f"{self.t('LEVEL')} {self.level}", SCREEN_WIDTH // 2, panel.y + 36,
                     size=26, bold=True, color=num_col)
        ui.draw_text(self.screen, self.level_name(self.level), SCREEN_WIDTH // 2, panel.y + 74,
                     size=19, bold=True, color=name_col)

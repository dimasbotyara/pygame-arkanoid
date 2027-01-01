"""Regression tests for gameplay bookkeeping and the sound/music toggles.

These cover bugs that are easy to reintroduce:
* TNT chains crediting the same brick more than once (score, stats, combo),
* the "COMBO xN" announcement firing on every brick instead of only when the
  multiplier steps up,
* music refusing to start while the sound-effect toggle is off.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config as config_module
import game as game_module
from brick import Brick
from settings import BRICK_POINTS
from sound_effects import SoundManager


class FakeSoundManager:
    """Silent stand-in so tests never touch the audio device or synth costs."""

    def __init__(self):
        self.enabled = True
        self.volume = 0.7
        self.music_enabled = True
        self.played = []

    def play(self, name):
        self.played.append(name)

    def set_volume(self, volume):
        self.volume = volume

    def set_music_enabled(self, enabled):
        self.music_enabled = bool(enabled)

    def start_music(self):
        pass

    def stop_music(self):
        pass


@pytest.fixture
def make_game(monkeypatch, tmp_path):
    """Build a real Game that never reads the user's config or audio device."""
    real_config_manager = config_module.ConfigManager
    monkeypatch.setattr(
        game_module, "ConfigManager",
        lambda: real_config_manager(config_file=tmp_path / "config.json"))
    monkeypatch.setattr(game_module, "SoundManager", FakeSoundManager)

    def factory():
        game = game_module.Game()
        game._start_new_game()
        return game

    return factory


def _bricks_row(count, b_type, x=100.0, y=100.0, step=82.0):
    return [Brick(x + i * step, y, b_type) for i in range(count)]


def test_tnt_chain_scores_each_brick_exactly_once(make_game):
    game = make_game()

    # A 3x3 cluster of TNT: every brick sits inside the blast radius of several
    # others, so chains keep walking snapshots that contain already-gone bricks.
    game.bricks = [Brick(100 + col * 82, 100 + row * 32, "explosive")
                   for row in range(3) for col in range(3)]
    game.score = 0
    game.combo = 0
    game.max_combo = 0
    game.stats = {"bricks": 0, "powerups": 0}

    game._destroy_brick(game.bricks[0])

    assert game.bricks == []
    assert game.stats["bricks"] == 9
    assert game.max_combo == 9
    # Combo tiers for 9 consecutive bricks are 1,1,1,2,2,2,2,3,3: each brick has
    # to be credited (and scored) exactly once.
    points = BRICK_POINTS["explosive"]
    assert game.score == points * 17


def test_tnt_chain_never_destroys_steel(make_game):
    game = make_game()

    game.bricks = _bricks_row(2, "explosive") + [Brick(264, 100, "unbreakable")]
    game._destroy_brick(game.bricks[0])

    assert [brick.b_type for brick in game.bricks] == ["unbreakable"]


def test_combo_announcement_only_on_tier_change(make_game):
    game = make_game()

    played = []
    game.sound.play = played.append
    game.particles.create_floating_text = lambda *args, **kwargs: None

    game.bricks = [Brick(52 + (i % 11) * 82, 84 + (i // 11) * 32, "std_blue")
                   for i in range(8)]
    for _ in range(8):
        game._destroy_brick(game.bricks[0])

    # Tiers go 1,1,1,2,2,2,2,3 -> the jingle fires twice, not on every brick.
    assert game.combo == 8
    assert played.count("combo") == 2


def test_spawner_always_drops_a_good_capsule(make_game):
    game = make_game()

    for _ in range(50):
        game.bricks = [Brick(200, 150, "spawner")]
        game.powerups = []
        game._destroy_brick(game.bricks[0])

        assert len(game.powerups) == 1
        assert game.powerups[0].is_good


def test_fireball_cannot_break_steel(make_game):
    game = make_game()

    steel = Brick(300, 300, "unbreakable")
    game.bricks = [steel]
    ball = game.balls[0]
    ball.is_stuck = False
    ball.set_fireball(60)
    # Park the ball just under the steel plate, moving upwards into it.
    ball.x = steel.rect.centerx
    ball.y = steel.rect.bottom + ball.radius - 1
    ball.vx, ball.vy = 0.0, -ball.speed

    assert ball.check_brick_collision(steel) == "bounce"
    game._destroy_brick(steel, ball)
    assert steel in game.bricks


def test_reset_high_score_needs_explicit_confirmation(make_game):
    game = make_game()
    game.high_score = 4200
    game.config.set("high_score", 4200)

    game._adjust_setting(7, -1)          # <- / + must not wipe the record
    game._adjust_setting(7, +1)
    assert game.high_score == 4200
    assert game.config.get("high_score") == 4200

    game._adjust_setting(7, 0)           # Enter / click asks for the reset
    assert game.high_score == 0
    assert game.config.get("high_score") == 0
    assert game.settings_feedback_timer > 0


def test_music_starts_even_when_sound_effects_are_off(monkeypatch):
    played = []

    class FakeChannel:
        def __init__(self, index):
            self.index = index

        def play(self, sound, loops=0, fade_ms=0):
            played.append((self.index, loops))

        def set_volume(self, volume):
            pass

        def stop(self):
            pass

    monkeypatch.setattr(pygame.mixer, "Channel", FakeChannel)

    manager = SoundManager.__new__(SoundManager)
    manager.sounds = {}
    manager.enabled = False          # "Sound FX" toggle switched off
    manager.volume = 0.7
    manager.music_enabled = True
    manager.music_sound = object()   # pretend the pad loop was generated
    manager._music_on = False

    manager.set_music_enabled(True)

    assert manager._music_on is True
    assert played and played[0][1] == -1   # looping playback on the music channel


def test_music_stays_silent_without_generated_track():
    manager = SoundManager.__new__(SoundManager)
    manager.sounds = {}
    manager.enabled = True
    manager.volume = 0.7
    manager.music_enabled = True
    manager.music_sound = None
    manager._music_on = False

    manager.start_music()

    assert manager._music_on is False

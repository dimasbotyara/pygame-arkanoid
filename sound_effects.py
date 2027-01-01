"""
Procedural Sound Engine for Arkanoid Deluxe.
Synthesizes all audio at runtime (no external assets): retro SFX with slight
per-play variation, plus a soft ambient music loop. Master volume supported.
"""
import math
import random
import struct
import pygame

SAMPLE_RATE = 44100


class SoundManager:
    """Generates and plays every sound in the game. Fails safe to silent mode."""

    MUSIC_CHANNEL = 0

    def __init__(self):
        self.sounds = {}          # name -> [variant, variant, ...]
        self.enabled = True
        self.volume = 0.7
        self.music_enabled = True
        self.music_sound = None
        self._music_on = False
        try:
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=512)
            self._generate_sfx()
            self._generate_music()
        except Exception as e:
            print(f"[SoundManager] Sound init failed ({e}). Running in silent mode.")
            self.enabled = False

    # ------------------------------------------------------------------
    # Wave helpers
    # ------------------------------------------------------------------
    def _render(self, gen, duration, volume=0.4):
        """Render generator(t, dur) -> float [-1, 1] into a mono->stereo Sound."""
        n = int(SAMPLE_RATE * duration)
        buf = bytearray()
        for i in range(n):
            t = i / SAMPLE_RATE
            # Short fade in/out to eliminate clicks
            fade = min(1.0, t / 0.004, (duration - t) / 0.01)
            val = gen(t, duration) * fade
            val = max(-1.0, min(1.0, val))
            sample = int(val * 32767 * volume)
            buf += struct.pack('<hh', sample, sample)
        return pygame.mixer.Sound(buffer=bytes(buf))

    def _jittered(self, gen_factory, duration, volume, count=3, jitter=0.06):
        """Create `count` pitch-jittered variants of one SFX."""
        variants = []
        for _ in range(count):
            k = 1.0 + random.uniform(-jitter, jitter)
            variants.append(self._render(lambda t, d: gen_factory(t, d, k), duration, volume))
        return variants

    # ------------------------------------------------------------------
    # SFX definitions
    # ------------------------------------------------------------------
    def _generate_sfx(self):
        rnd = random.Random(20240729)

        def paddle_gen(t, d, k):
            freq = (230 + math.sin(t * 50) * 70) * k
            env = math.exp(-t * 22)
            return math.sin(2 * math.pi * freq * t) * env
        self.sounds['paddle_hit'] = self._jittered(paddle_gen, 0.11, 0.5)

        def brick_gen(t, d, k):
            freq = (560 + (1.0 - t / d) * 280) * k
            env = math.exp(-t * 26)
            return (math.sin(2 * math.pi * freq * t) + 0.25 * math.sin(4 * math.pi * freq * t)) * env
        self.sounds['brick_hit'] = self._jittered(brick_gen, 0.1, 0.42)

        def metal_gen(t, d, k):
            env = math.exp(-t * 38)
            return (0.55 * math.sin(2 * math.pi * 1150 * k * t) +
                    0.4 * math.sin(2 * math.pi * 1800 * k * t)) * env
        self.sounds['metal_hit'] = self._jittered(metal_gen, 0.12, 0.36)

        def glass_gen(t, d, k):
            env = math.exp(-t * 30)
            f = 2000 * k
            return (math.sin(2 * math.pi * f * t) + 0.5 * math.sin(2 * math.pi * f * 2.7 * t)) * env * 0.7
        self.sounds['glass_hit'] = self._jittered(glass_gen, 0.14, 0.4)

        def explosion_gen(t, d, k):
            noise = rnd.random() * 2.0 - 1.0
            sub = math.sin(2 * math.pi * max(40, 110 - t * 280) * t) if t < 0.3 else 0
            env = math.exp(-t * 7)
            return (0.6 * noise + 0.45 * sub) * env
        self.sounds['explosion'] = self._jittered(explosion_gen, 0.38, 0.55, jitter=0.02)

        def laser_gen(t, d, k):
            freq = max(120, (1050 - t * 4200) * k)
            env = 1.0 - t / d
            return math.sin(2 * math.pi * freq * t) * env
        self.sounds['laser'] = self._jittered(laser_gen, 0.11, 0.3)

        def powerup_gen(t, d, k):
            step = int(t * 24)
            notes = [440, 554, 659, 880, 1108]
            freq = notes[min(step, len(notes) - 1)] * k
            env = 1.0 - (t / d)
            return math.sin(2 * math.pi * freq * t) * env
        self.sounds['powerup'] = self._jittered(powerup_gen, 0.22, 0.46)

        def bad_gen(t, d, k):
            freq = max(90, (430 - t * 500) * k)
            env = math.exp(-t * 6)
            return (math.sin(2 * math.pi * freq * t) + 0.4 * math.sin(2 * math.pi * freq * 0.5 * t)) * env
        self.sounds['bad_powerup'] = self._jittered(bad_gen, 0.3, 0.45)

        def shield_gen(t, d, k):
            env = math.exp(-t * 18)
            return (0.5 * math.sin(2 * math.pi * 520 * k * t) +
                    0.35 * math.sin(2 * math.pi * 780 * k * t)) * env
        self.sounds['shield_bounce'] = self._jittered(shield_gen, 0.16, 0.42)

        def combo_gen(t, d, k):
            step = int(t * 40)
            notes = [660, 880, 1174]
            freq = notes[min(step, len(notes) - 1)] * k
            env = math.exp(-t * 14)
            return math.sin(2 * math.pi * freq * t) * env
        self.sounds['combo'] = self._jittered(combo_gen, 0.14, 0.4)

        def lose_life_gen(t, d, k):
            freq = max(90, (380 - t * 560) * k)
            env = math.exp(-t * 5)
            return (math.sin(2 * math.pi * freq * t) + 0.2 * math.sin(3 * math.pi * freq * t)) * env
        self.sounds['lose_life'] = self._jittered(lose_life_gen, 0.42, 0.5)

        def level_clear_gen(t, d, k):
            step = int(t * 11)
            notes = [523, 659, 784, 1046]
            freq = notes[min(step, len(notes) - 1)] * k
            env = math.exp(-t * 3)
            return (math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(4 * math.pi * freq * t)) * env
        self.sounds['level_clear'] = self._jittered(level_clear_gen, 0.5, 0.45)

        def victory_gen(t, d, k):
            step = int(t * 12)
            notes = [523, 659, 784, 1046, 784, 1046, 1318]
            freq = notes[min(step, len(notes) - 1)] * k
            env = math.exp(-t * 2)
            return math.sin(2 * math.pi * freq * t) * env
        self.sounds['victory'] = self._jittered(victory_gen, 0.7, 0.48)

        def game_over_gen(t, d, k):
            step = int(t * 7)
            notes = [440, 392, 330, 262]
            freq = notes[min(step, len(notes) - 1)] * k
            env = math.exp(-t * 3)
            return math.sin(2 * math.pi * freq * t) * env
        self.sounds['game_over'] = self._jittered(game_over_gen, 0.7, 0.48)

    # ------------------------------------------------------------------
    # Music: soft ambient pad loop (Am - F - C - G), ~14 s, seamless
    # ------------------------------------------------------------------
    def _generate_music(self):
        chord_dur = 3.5
        chords = [
            (220.00, 261.63, 329.63),   # A3 C4 E4
            (174.61, 220.00, 261.63),   # F3 A3 C4
            (196.00, 261.63, 392.00),   # G3 C4 G4
            (196.00, 246.94, 293.66),   # G3 B3 D4
        ]
        bass = (110.0, 87.31, 98.0, 98.0)
        total = chord_dur * len(chords)
        n = int(SAMPLE_RATE * total)
        fade = int(SAMPLE_RATE * 0.12)  # crossfade tail into head for a seamless loop

        buf = bytearray()
        for i in range(n):
            t = i / SAMPLE_RATE
            ci = min(int(t / chord_dur), len(chords) - 1)
            lt = t - ci * chord_dur
            # gentle per-chord envelope
            env = math.sin(min(1.0, lt / 0.6) * math.pi / 2) * math.exp(-lt * 0.55)
            s = 0.0
            for f in chords[ci]:
                s += math.sin(2 * math.pi * f * t) + 0.35 * math.sin(2 * math.pi * f * 2.0 * t + 0.7)
            s *= 0.22 * env
            # soft slow bass
            s += 0.35 * math.sin(2 * math.pi * bass[ci] * t) * math.exp(-lt * 0.5) * 0.4
            # seamless loop: blend the head with the tail
            if i < fade:
                tail_t = (total - (fade - i) / SAMPLE_RATE)
                ci2 = min(int(tail_t / chord_dur), len(chords) - 1)
                lt2 = tail_t - ci2 * chord_dur
                env2 = math.sin(min(1.0, lt2 / 0.6) * math.pi / 2) * math.exp(-lt2 * 0.55)
                s2 = 0.0
                for f in chords[ci2]:
                    s2 += math.sin(2 * math.pi * f * tail_t) + 0.35 * math.sin(2 * math.pi * f * 2.0 * tail_t + 0.7)
                s2 *= 0.22 * env2
                s2 += 0.14 * math.sin(2 * math.pi * bass[ci2] * tail_t) * math.exp(-lt2 * 0.5)
                k = i / fade
                s = s * k + s2 * (1.0 - k)
            s = max(-1.0, min(1.0, s))
            sample = int(s * 32767 * 0.5)
            buf += struct.pack('<hh', sample, sample)

        self.music_sound = pygame.mixer.Sound(buffer=bytes(buf))

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def set_volume(self, volume):
        self.volume = max(0.0, min(1.0, float(volume)))
        if self._music_on:
            self._apply_music_volume()

    def _apply_music_volume(self):
        try:
            ch = pygame.mixer.Channel(self.MUSIC_CHANNEL)
            ch.set_volume(self.volume * 0.55)
        except Exception:
            pass

    def play(self, name):
        """Play SFX with a random pitch variant for less repetition."""
        if not self.enabled or name not in self.sounds:
            return
        try:
            variants = self.sounds[name]
            snd = random.choice(variants)
            snd.set_volume(self.volume)
            snd.play()
        except Exception:
            pass

    def start_music(self):
        """Start looping ambient music if enabled & available.

        Music is an independent toggle: muting the sound effects must not stop
        it (and ``enabled`` is also False in silent-fallback mode, where
        ``music_sound`` is None anyway).
        """
        if not self.music_enabled or self.music_sound is None:
            return
        try:
            ch = pygame.mixer.Channel(self.MUSIC_CHANNEL)
            ch.play(self.music_sound, loops=-1, fade_ms=800)
            self._music_on = True
            self._apply_music_volume()
        except Exception:
            pass

    def stop_music(self):
        try:
            pygame.mixer.Channel(self.MUSIC_CHANNEL).stop()
            self._music_on = False
        except Exception:
            pass

    def set_music_enabled(self, enabled):
        self.music_enabled = bool(enabled)
        if self.music_enabled:
            self.start_music()
        else:
            self.stop_music()

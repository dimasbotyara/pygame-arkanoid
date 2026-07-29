"""
Procedural Sound Generator for Arkanoid
Synthesizes retro/cyberpunk audio waves dynamically without external assets.
"""
import math
import struct
import pygame

class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.enabled = True
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self._generate_sounds()
        except Exception as e:
            print(f"[SoundManager] Warning: Sound init failed ({e}). Playing in silent mode.")
            self.enabled = False

    def _create_wave_sound(self, generator_func, duration=0.2, volume=0.4):
        """Helper to create a Pygame Sound object from a wave generator function."""
        sample_rate = 44100
        n_samples = int(sample_rate * duration)
        buf = bytearray()
        
        for i in range(n_samples):
            t = i / sample_rate
            val = generator_func(t, duration)
            # Clamp to [-1.0, 1.0]
            val = max(-1.0, min(1.0, val))
            # Convert to signed 16-bit int
            sample = int(val * 32767 * volume)
            # Stereo 16-bit samples (little endian)
            buf += struct.pack('<hh', sample, sample)

        sound = pygame.mixer.Sound(buffer=bytes(buf))
        return sound

    def _generate_sounds(self):
        # 1. Paddle hit (warm synth pulse)
        def paddle_gen(t, dur):
            freq = 220 + math.sin(t * 50) * 80
            env = math.exp(-t * 20)
            return math.sin(2 * math.pi * freq * t) * env
        self.sounds['paddle_hit'] = self._create_wave_sound(paddle_gen, 0.12, 0.5)

        # 2. Brick hit (bright synth chime)
        def brick_gen(t, dur):
            freq = 580 + (1.0 - t/dur) * 300
            env = math.exp(-t * 25)
            return (math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(4 * math.pi * freq * t)) * env
        self.sounds['brick_hit'] = self._create_wave_sound(brick_gen, 0.1, 0.45)

        # 3. Metal hit (metallic ping)
        def metal_gen(t, dur):
            freq1 = 1200
            freq2 = 1850
            env = math.exp(-t * 35)
            return (0.6 * math.sin(2 * math.pi * freq1 * t) + 0.4 * math.sin(2 * math.pi * freq2 * t)) * env
        self.sounds['metal_hit'] = self._create_wave_sound(metal_gen, 0.12, 0.4)

        # 4. Explosion (noise burst + low frequency drop)
        def explosion_gen(t, dur):
            import random
            noise = (random.random() * 2.0 - 1.0)
            sub = math.sin(2 * math.pi * (120 - t * 300) * t) if t < 0.3 else 0
            env = math.exp(-t * 8)
            return (0.7 * noise + 0.5 * sub) * env
        self.sounds['explosion'] = self._create_wave_sound(explosion_gen, 0.35, 0.6)

        # 5. Laser shoot (pew pew)
        def laser_gen(t, dur):
            freq = 1100 - t * 4500
            if freq < 100: freq = 100
            env = (1.0 - t / dur)
            return (math.sin(2 * math.pi * freq * t) if (freq * t * 2 % 1 > 0.5) else -1) * env * 0.4
        self.sounds['laser'] = self._create_wave_sound(laser_gen, 0.12, 0.35)

        # 6. Power-up pickup (ascending arpeggio)
        def powerup_gen(t, dur):
            step = int(t * 25)
            notes = [440, 554, 659, 880, 1108]
            freq = notes[min(step, len(notes) - 1)]
            env = 1.0 - (t / dur)
            return math.sin(2 * math.pi * freq * t) * env
        self.sounds['powerup'] = self._create_wave_sound(powerup_gen, 0.22, 0.5)

        # 7. Life lost (sad descending tone)
        def lose_life_gen(t, dur):
            freq = 400 - t * 600
            if freq < 80: freq = 80
            env = math.exp(-t * 4)
            return (math.sin(2 * math.pi * freq * t) + 0.2 * math.sin(3 * math.pi * freq * t)) * env
        self.sounds['lose_life'] = self._create_wave_sound(lose_life_gen, 0.4, 0.55)

        # 8. Victory fanfare (happy arpeggio)
        def victory_gen(t, dur):
            step = int(t * 12)
            notes = [523, 659, 784, 1046, 784, 1046]
            freq = notes[min(step, len(notes) - 1)]
            env = math.exp(-t * 2)
            return math.sin(2 * math.pi * freq * t) * env
        self.sounds['victory'] = self._create_wave_sound(victory_gen, 0.6, 0.5)

    def play(self, name):
        """Play sound effect by name."""
        if not self.enabled or name not in self.sounds:
            return
        try:
            self.sounds[name].play()
        except Exception:
            pass

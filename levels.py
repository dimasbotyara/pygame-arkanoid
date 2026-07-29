"""
Level Designs & Level Generator Engine for Arkanoid
"""
import random
from settings import *
from brick import Brick

class LevelManager:
    @staticmethod
    def load_level(level_num):
        """Build and return a list of Brick objects for the given level number."""
        bricks = []

        if level_num == 1:
            # Level 1: Neon Waves (Simple & Satisfying)
            layout = [
                ["glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass"],
                ["standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan"],
                ["standard_magenta", "standard_magenta", "hard", "standard_magenta", "hard", "standard_magenta", "hard", "standard_magenta", "hard", "standard_magenta", "standard_magenta"],
                ["standard_green", "standard_green", "standard_green", "spawner", "standard_green", "standard_green", "standard_green", "spawner", "standard_green", "standard_green", "standard_green"],
                ["standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange"],
            ]
            bricks = LevelManager._build_from_layout(layout)

        elif level_num == 2:
            # Level 2: Diamond Fortress (TNT Explosions + Moving Bricks)
            layout = [
                [None, None, None, None, "explosive", "unbreakable", "explosive", None, None, None, None],
                [None, None, None, "hard", "standard_magenta", "hard", "standard_magenta", "hard", None, None, None],
                [None, None, "moving", "standard_cyan", "spawner", "hard", "spawner", "standard_cyan", "moving", None, None],
                [None, "glass", "standard_green", "standard_green", "standard_green", "explosive", "standard_green", "standard_green", "standard_green", "glass", None],
                ["standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange"],
            ]
            bricks = LevelManager._build_from_layout(layout)

        elif level_num == 3:
            # Level 3: Explosive Grid (Heavy TNT Chain Reactions)
            layout = [
                ["explosive", "hard", "explosive", "hard", "explosive", "unbreakable", "explosive", "hard", "explosive", "hard", "explosive"],
                ["hard", "spawner", "hard", "spawner", "hard", "hard", "hard", "spawner", "hard", "spawner", "hard"],
                ["glass", "glass", "moving", "glass", "glass", "spawner", "glass", "glass", "moving", "glass", "glass"],
                ["standard_cyan", "standard_magenta", "standard_green", "standard_orange", "standard_cyan", "hard", "standard_cyan", "standard_orange", "standard_green", "standard_magenta", "standard_cyan"],
                ["explosive", "hard", "explosive", "hard", "explosive", "unbreakable", "explosive", "hard", "explosive", "hard", "explosive"],
            ]
            bricks = LevelManager._build_from_layout(layout)

        elif level_num == 4:
            # Level 4: Shielded Cyber Core
            layout = [
                ["unbreakable", "hard", "hard", "hard", "unbreakable", "unbreakable", "unbreakable", "hard", "hard", "hard", "unbreakable"],
                ["moving", "standard_magenta", "spawner", "standard_magenta", "hard", "spawner", "hard", "standard_magenta", "spawner", "standard_magenta", "moving"],
                ["hard", "glass", "explosive", "glass", "hard", "unbreakable", "hard", "glass", "explosive", "glass", "hard"],
                ["standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan", "spawner", "standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan", "standard_cyan"],
                ["glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass"]
            ]
            bricks = LevelManager._build_from_layout(layout)

        elif level_num == 5:
            # Level 5: The Fortress Citadel
            layout = [
                ["unbreakable", "explosive", "hard", "hard", "unbreakable", "spawner", "unbreakable", "hard", "hard", "explosive", "unbreakable"],
                ["moving", "glass", "moving", "glass", "moving", "glass", "moving", "glass", "moving", "glass", "moving"],
                ["hard", "hard", "hard", "hard", "hard", "unbreakable", "hard", "hard", "hard", "hard", "hard"],
                ["spawner", "standard_cyan", "spawner", "standard_magenta", "spawner", "standard_green", "spawner", "standard_orange", "spawner", "standard_cyan", "spawner"],
                ["glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass", "glass"],
                ["standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange", "standard_orange"]
            ]
            bricks = LevelManager._build_from_layout(layout)

        else:
            # Level 6+: Procedural Level Generator
            bricks = LevelManager._generate_procedural_level(level_num)

        return bricks

    @staticmethod
    def _build_from_layout(layout):
        bricks = []
        for r_idx, row in enumerate(layout):
            for c_idx, b_type in enumerate(row):
                if b_type:
                    bx = BRICK_OFFSET_LEFT + c_idx * (BRICK_WIDTH + BRICK_PADDING)
                    by = BRICK_OFFSET_TOP + r_idx * (BRICK_HEIGHT + BRICK_PADDING)
                    bricks.append(Brick(bx, by, b_type))
        return bricks

    @staticmethod
    def _generate_procedural_level(level_num):
        bricks = []
        types = ["standard_cyan", "standard_magenta", "standard_green", "standard_orange", "hard", "glass", "moving", "explosive", "spawner"]
        rows = min(8, 5 + (level_num - 5) // 2)

        for r in range(rows):
            for c in range(BRICK_COLS):
                # 80% chance of brick
                if random.random() < 0.85:
                    # Pick type biased by level depth
                    if random.random() < 0.1:
                        b_type = "unbreakable"
                    elif random.random() < 0.12:
                        b_type = "explosive"
                    elif random.random() < 0.15:
                        b_type = "spawner"
                    else:
                        b_type = random.choice(types)

                    bx = BRICK_OFFSET_LEFT + c * (BRICK_WIDTH + BRICK_PADDING)
                    by = BRICK_OFFSET_TOP + r * (BRICK_HEIGHT + BRICK_PADDING)
                    bricks.append(Brick(bx, by, b_type))
        return bricks

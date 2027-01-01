"""
Level Designs & Level Generator Engine for Arkanoid Deluxe.

Layout legend: "std_blue" "std_rose" "std_green" "std_amber" "hard"
"unbreakable" "explosive" "glass" "moving" "spawner", None = empty cell.

Moving bricks are clearance-aware: the builder computes how far each one may
travel (based on free neighbour cells) so bricks can never overlap each other
— this fixes the old "objects stuck inside each other" bug.
"""
import random
from settings import (
    BRICK_COLS, BRICK_OFFSET_LEFT, BRICK_OFFSET_TOP, PITCH_X, PITCH_Y,
    BRICK_WIDTH, BRICK_PADDING,
)
from brick import Brick

# Safe cap for a moving brick's half-travel (px). With cell pitch 82 and two
# movers sharing one free cell, 40 + 40 = 80 < 82 — mathematically overlap-proof.
MOVE_RANGE_CAP = 40.0


class LevelManager:
    level_count = 8

    # ------------------------------------------------------------------
    @staticmethod
    def load_level(level_num):
        """Build the brick list for a level. Levels 9+ are procedural."""
        layouts = LevelManager._layouts()
        if level_num <= len(layouts):
            return LevelManager._build_from_layout(layouts[level_num - 1])
        return LevelManager._generate_procedural_level(level_num)

    # ------------------------------------------------------------------
    @staticmethod
    def _layouts():
        L = None
        return [
            # --- Level 1: First Steps — gentle intro ----------------------
            [
                ["glass"] * 11,
                ["std_blue"] * 11,
                ["std_rose", "std_rose", "hard", "std_rose", "std_rose", "hard",
                 "std_rose", "std_rose", "hard", "std_rose", "std_rose"],
                ["std_green", "std_green", "spawner", "std_green", "std_green", "std_green",
                 "std_green", "spawner", "std_green", "std_green", "std_green"],
                ["std_amber"] * 11,
            ],
            # --- Level 2: Glass House -------------------------------------
            [
                ["glass", "glass", "hard", "glass", "glass", "glass", "glass", "glass", "hard", "glass", "glass"],
                ["glass", "std_rose", "std_rose", "std_rose", "glass", "spawner",
                 "glass", "std_rose", "std_rose", "std_rose", "glass"],
                ["glass", "std_rose", "hard", "glass", "glass", "glass",
                 "glass", "glass", "hard", "std_rose", "glass"],
                ["std_green", "std_green", "std_green", "glass", "std_green", "std_green",
                 "std_green", "glass", "std_green", "std_green", "std_green"],
                ["std_amber"] * 11,
            ],
            # --- Level 3: Blast Mine — chain reactions --------------------
            [
                ["hard", "hard", "explosive", "hard", "explosive", "hard",
                 "explosive", "hard", "explosive", "hard", "hard"],
                ["explosive", "glass", "glass", "explosive", "glass", "spawner",
                 "glass", "explosive", "glass", "glass", "explosive"],
                ["glass", "glass", "hard", "glass", "glass", "hard",
                 "glass", "glass", "hard", "glass", "glass"],
                ["std_blue", "std_rose", "std_green", "std_amber", "std_blue", "explosive",
                 "std_amber", "std_green", "std_rose", "std_blue", "std_blue"],
                ["explosive", "hard", "explosive", "glass", "explosive", "glass",
                 "explosive", "hard", "explosive", "glass", "explosive"],
            ],
            # --- Level 4: The Bastion --------------------------------------
            [
                ["unbreakable", "hard", "hard", "unbreakable", "hard", "spawner",
                 "hard", "unbreakable", "hard", "hard", "unbreakable"],
                ["hard", "glass", "glass", "hard", "glass", "glass",
                 "glass", "hard", "glass", "glass", "hard"],
                ["std_blue", "std_blue", "explosive", "std_blue", "hard", "hard",
                 "hard", "std_blue", "explosive", "std_blue", "std_blue"],
                ["glass", "glass", "glass", "unbreakable", "glass", "glass",
                 "glass", "unbreakable", "glass", "glass", "glass"],
                ["std_amber", "std_amber", "std_amber", "std_amber", "spawner",
                 "std_amber", "std_amber", "std_amber", "std_amber", "std_amber", "std_amber"],
            ],
            # --- Level 5: The Conveyor — moving bricks with clearance ------
            [
                [L, L, "moving", L, L, L, L, L, "moving", L, L],
                ["std_blue", "std_blue", "std_blue", "std_blue", "hard", "std_blue",
                 "hard", "std_blue", "std_blue", "std_blue", "std_blue"],
                [L, L, L, L, "moving", L, "moving", L, L, L, L],
                ["glass"] * 11,
                ["std_rose", "std_rose", "std_rose", "std_rose", "std_rose", "spawner",
                 "std_rose", "std_rose", "std_rose", "std_rose", "std_rose"],
            ],
            # --- Level 6: The Fortress --------------------------------------
            [
                ["unbreakable", "unbreakable", "hard", "hard", "hard", "spawner",
                 "hard", "hard", "hard", "unbreakable", "unbreakable"],
                ["hard", "glass", "glass", "explosive", "glass", "glass",
                 "glass", "explosive", "glass", "glass", "hard"],
                ["std_blue", "hard", "std_rose", "hard", "std_green", "hard",
                 "std_amber", "hard", "std_rose", "hard", "std_blue"],
                ["glass", "std_blue", "std_blue", "glass", "std_green", "std_green",
                 "glass", "std_amber", "std_amber", "glass", "glass"],
                ["std_amber"] * 11,
            ],
            # --- Level 7: Chaos Grid ----------------------------------------
            [
                ["std_blue", "explosive", "glass", "std_rose", "explosive", "std_green",
                 "explosive", "std_amber", "explosive", "std_blue", "glass"],
                ["hard", "glass", "hard", "glass", "spawner", "glass",
                 "spawner", "glass", "hard", "glass", "hard"],
                ["explosive", "std_green", "std_blue", "explosive", "std_rose", "std_blue",
                 "explosive", "std_green", "std_amber", "explosive", "std_rose"],
                ["glass", "hard", "glass", "hard", "glass", "hard",
                 "glass", "hard", "glass", "hard", "glass"],
                ["std_amber", "std_amber", "spawner", "std_rose", "std_rose",
                 "std_rose", "std_rose", "spawner", "std_amber", "std_amber", "std_amber"],
            ],
            # --- Level 8: The Citadel ---------------------------------------
            [
                ["unbreakable", "explosive", "hard", "hard", "unbreakable", "spawner",
                 "unbreakable", "hard", "hard", "explosive", "unbreakable"],
                [L, L, "moving", L, "hard", "glass", "hard", L, "moving", L, L],
                ["hard", "hard", "hard", "hard", "hard", "unbreakable",
                 "hard", "hard", "hard", "hard", "hard"],
                ["spawner", "std_blue", "spawner", "std_rose", "spawner", "std_green",
                 "spawner", "std_amber", "spawner", "std_blue", "spawner"],
                ["glass"] * 11,
                ["std_amber"] * 11,
            ],
        ]

    # ------------------------------------------------------------------
    @staticmethod
    def _build_from_layout(layout):
        bricks = []
        for r_idx, row in enumerate(layout):
            for c_idx, b_type in enumerate(row):
                if not b_type:
                    continue
                bx = BRICK_OFFSET_LEFT + c_idx * PITCH_X
                by = BRICK_OFFSET_TOP + r_idx * PITCH_Y
                brick = Brick(bx, by, b_type)
                if b_type == "moving":
                    # Compute overlap-safe travel from free neighbour cells
                    left_free = LevelManager._free_cells_left(layout, r_idx, c_idx)
                    right_free = LevelManager._free_cells_right(layout, r_idx, c_idx)
                    travel = min(MOVE_RANGE_CAP,
                                 left_free * PITCH_X,
                                 right_free * PITCH_X)
                    brick.set_movement(travel)
                bricks.append(brick)
        return bricks

    @staticmethod
    def _free_cells_left(layout, r, c):
        n = 0
        while c - 1 - n >= 0 and not layout[r][c - 1 - n]:
            n += 1
        return n

    @staticmethod
    def _free_cells_right(layout, r, c):
        n = 0
        while c + 1 + n < len(layout[r]) and not layout[r][c + 1 + n]:
            n += 1
        return n

    # ------------------------------------------------------------------
    @staticmethod
    def _generate_procedural_level(level_num):
        """Endless mode: dense mixed grids, guaranteed breakable, safe movers."""
        depth = level_num - LevelManager.level_count   # 1, 2, 3, ...
        rows = min(8, 5 + depth // 2)
        types = ["std_blue", "std_rose", "std_green", "std_amber", "hard", "glass"]

        for attempt in range(30):
            unbreakable_budget = max(2, 14 - attempt)
            grid = []
            for r in range(rows):
                row = []
                for c in range(BRICK_COLS):
                    # Reserve the cell immediately to the right of a mover so
                    # its clearance is known before that neighboring cell is built.
                    if row and row[-1] == "moving":
                        row.append(None)
                        continue
                    if random.random() > 0.84:
                        row.append(None)
                        continue
                    roll = random.random()
                    if roll < 0.07 and unbreakable_budget > 0:
                        unbreakable_budget -= 1
                        b_type = "unbreakable"
                    elif roll < 0.19:
                        b_type = "explosive"
                    elif roll < 0.30:
                        b_type = "spawner"
                    elif roll < 0.38 and LevelManager._mover_spot_ok(row, grid, r, c):
                        b_type = "moving"
                    else:
                        b_type = random.choice(types)
                        # Deeper procedural levels upgrade some plain bricks to
                        # tougher ones (never re-tag an already hard brick).
                        if (depth >= 2 and b_type != "hard"
                                and random.random() < min(0.3, 0.08 * depth)):
                            b_type = "hard"
                    row.append(b_type)
                grid.append(row)

            bricks = LevelManager._build_from_layout(grid)
            destructible = sum(1 for b in bricks if not b.is_unbreakable)
            if destructible >= 40:
                # Give movers a depth-scaled speed
                for b in bricks:
                    if b.is_moving:
                        b.move_speed = 0.9 + 0.12 * min(4, depth)
                return bricks

        # Fallback: strip unbreakables so the level is always completable
        for b in bricks:
            if b.is_unbreakable and random.random() < 0.8:
                b.is_unbreakable = False
                b.b_type = "hard"
                b.max_hp = b.hp = 2
                b.points = 200
        return bricks

    @staticmethod
    def _mover_spot_ok(row, grid, r, c):
        """A mover needs one free cell on each side. The generation loop
        reserves the cell to the right; this checks the already-built left cell."""
        if c < 1 or c >= BRICK_COLS - 1:
            return False
        return row[c - 1] is None

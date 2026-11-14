"""
Arkanoid Deluxe — Game Entry Point.
Run this script to start the game:
    python main.py
"""
import os
import sys

# Ensure active directory is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame


def make_window_icon():
    """Draw a small matte icon: ivory ball over an amber paddle."""
    icon = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.rect(icon, (36, 40, 52), (0, 0, 32, 32), border_radius=8)
    pygame.draw.rect(icon, (60, 66, 84), (0, 0, 32, 32), width=1, border_radius=8)
    # ball
    pygame.draw.circle(icon, (150, 152, 168), (16, 12), 7)
    pygame.draw.circle(icon, (240, 238, 230), (15, 11), 5)
    pygame.draw.circle(icon, (255, 255, 255), (13, 9), 2)
    # paddle
    pygame.draw.rect(icon, (230, 172, 92), (7, 24, 18, 5), border_radius=2)
    return icon


def main():
    pygame.init()
    pygame.display.set_icon(make_window_icon())

    from game import Game
    game = Game()
    game.run()


if __name__ == "__main__":
    main()

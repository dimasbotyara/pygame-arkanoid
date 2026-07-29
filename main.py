"""
Cyberpunk Arkanoid - Game Entry Point
Run this script to start the game:
    python main.py
"""
import os
import sys

# Ensure active directory is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from game import Game

def main():
    game = Game()
    game.run()

if __name__ == "__main__":
    main()

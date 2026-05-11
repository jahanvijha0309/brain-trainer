"""game_memory.py - Memory Flash logic (web version, no Pygame)."""
import random

def _grid_size(level):
    return min(3 + level // 2, 6)

def _num_tiles(level, grid):
    return min(3 + level, grid * grid - 1)

def _flash_ms(level):
    return max(400, 1200 - level * 80)

def _show_delay_ms(level):
    return max(300, 800 - level * 40)

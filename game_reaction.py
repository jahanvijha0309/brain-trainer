"""game_reaction.py - Reaction Test difficulty helpers (web version, no Pygame)."""

def _num_targets(level):
    return min(1 + level // 2, 5)

def _num_distractors(level):
    return min(level, 8)

def _target_radius(level):
    return max(18, 42 - level * 2)

def _lifetime_ms(level):
    return max(800, 2200 - level * 120)

def _spawn_interval_ms(level):
    return max(400, 1600 - level * 100)

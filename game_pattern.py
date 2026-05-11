"""game_pattern.py - Pattern Predict logic (web version, no Pygame)."""
import random

SHAPE_NAMES = ["red", "blue", "green", "yellow", "purple", "orange"]
SHAPE_TYPES = ["circle", "square", "triangle", "diamond"]

def _seq_len(level):
    return min(3 + level, 10)

def _num_choices(level):
    return min(3 + level // 2, 6)

def _pattern_types(level):
    if level < 3:   return ["color"]
    elif level < 6: return ["color", "shape"]
    else:           return ["color", "shape", "both"]

def _make_sequence(level):
    pattern_type = random.choice(_pattern_types(level))
    seq_len      = _seq_len(level)
    if pattern_type == "color":
        chosen_colors = random.sample(SHAPE_NAMES, min(3, len(SHAPE_NAMES)))
        shape         = random.choice(SHAPE_TYPES)
        seq = [(chosen_colors[i % len(chosen_colors)], shape) for i in range(seq_len)]
    elif pattern_type == "shape":
        color_name    = random.choice(SHAPE_NAMES)
        chosen_shapes = random.sample(SHAPE_TYPES, min(3, len(SHAPE_TYPES)))
        seq = [(color_name, chosen_shapes[i % len(chosen_shapes)]) for i in range(seq_len)]
    else:
        c_cycle = random.sample(SHAPE_NAMES, min(2, len(SHAPE_NAMES)))
        s_cycle = random.sample(SHAPE_TYPES, min(2, len(SHAPE_TYPES)))
        seq = [(c_cycle[i % len(c_cycle)], s_cycle[i % len(s_cycle)]) for i in range(seq_len)]
    return seq

def _make_choices(sequence, level):
    correct = sequence[-1]
    n       = _num_choices(level)
    choices = [correct]
    attempts = 0
    while len(choices) < n and attempts < 200:
        attempts += 1
        fake = (random.choice(SHAPE_NAMES), random.choice(SHAPE_TYPES))
        if fake not in choices:
            choices.append(fake)
    random.shuffle(choices)
    return choices, correct

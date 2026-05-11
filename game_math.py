"""game_math.py - Math Speed logic (web version, no Pygame)."""
import random

def _time_limit(level):
    return max(4.0, 12.0 - level * 0.6)

def _num_range(level):
    if level <= 2:   return 10
    elif level <= 4: return 20
    elif level <= 6: return 50
    elif level <= 9: return 100
    else:            return 200

def _ops_available(level):
    ops = ["+", "-"]
    if level >= 3: ops.append("×")
    if level >= 6: ops.append("÷")
    return ops

def _make_problem(level):
    op = random.choice(_ops_available(level))
    r  = _num_range(level)
    if op == "+":
        a, b   = random.randint(1, r), random.randint(1, r)
        answer = a + b
    elif op == "-":
        a      = random.randint(2, r)
        b      = random.randint(1, a)
        answer = a - b
    elif op == "×":
        a      = random.randint(2, min(r, 12))
        b      = random.randint(2, min(r, 12))
        answer = a * b
    else:
        b      = random.randint(2, min(r // 2, 12))
        answer = random.randint(2, min(r // b, 12))
        a      = b * answer
    return f"{a}  {op}  {b}  =", answer

def _make_choices(answer, level):
    n = min(3 + level // 3, 6)
    choices = [answer]
    spread  = max(3, answer // 4)
    attempts = 0
    while len(choices) < n and attempts < 300:
        attempts += 1
        fake = answer + random.randint(-spread, spread)
        if fake != answer and fake not in choices and fake >= 0:
            choices.append(fake)
    random.shuffle(choices)
    return choices

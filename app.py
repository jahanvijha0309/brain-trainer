"""
app.py - Brain Trainer Web Server
Flask backend: serves the UI and exposes game logic via JSON API.
All game question generation is reused from the original game_*.py modules
(Pygame drawing code is never called — only the pure-logic helpers).
"""

import random
import time
import math
from flask import Flask, jsonify, request, render_template, session
from database import (
    init_db, get_or_create_player, save_session,
    get_leaderboard, get_player_history, get_settings,
    save_settings, get_all_players
)

# ── Pure-logic imports (no Pygame) ────────────────────────────────────────────
# We import only the data-generating functions, not the run() / draw functions.

# Math Speed
from game_math import _make_problem, _make_choices as _math_choices, _time_limit, _num_range

# Memory Flash
from game_memory import _grid_size, _num_tiles, _flash_ms

# Pattern Predict
from game_pattern import _make_sequence, _make_choices as _pattern_choices, _seq_len, _num_choices

# Reaction Test — pure timing/difficulty helpers
from game_reaction import (
    _num_targets, _num_distractors, _target_radius, _lifetime_ms, _spawn_interval_ms
)

# Shape/colour data (needed for pattern & reaction)
SHAPE_COLORS = {
    "red":    "#ff5064",
    "blue":   "#50a0ff",
    "green":  "#50dc78",
    "yellow": "#ffdc32",
    "purple": "#be50ff",
    "orange": "#ff8c32",
}
SHAPE_NAMES = list(SHAPE_COLORS.keys())
SHAPE_TYPES = ["circle", "square", "triangle", "diamond"]

app = Flask(__name__)
app.secret_key = "brain-trainer-secret-2024"   # change in production

# ── DB init ───────────────────────────────────────────────────────────────────
with app.app_context():
    init_db()


# ─────────────────────────────────────────────────────────────────────────────
# Pages
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/game/<game_name>")
def game_page(game_name):
    valid = {"math", "memory", "pattern", "reaction"}
    if game_name not in valid:
        return "Not found", 404
    return render_template("game.html", game=game_name)


@app.route("/leaderboard")
def leaderboard_page():
    return render_template("leaderboard.html")


# ─────────────────────────────────────────────────────────────────────────────
# Player API
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/player/login", methods=["POST"])
def player_login():
    data = request.json or {}
    name = (data.get("name") or "").strip()[:30] or "Player"
    pid  = get_or_create_player(name)
    sett = get_settings(pid)
    session["player_id"]   = pid
    session["player_name"] = name
    return jsonify({"player_id": pid, "name": name, "settings": sett})


@app.route("/api/player/me")
def player_me():
    pid  = session.get("player_id")
    name = session.get("player_name", "Guest")
    if not pid:
        return jsonify({"error": "not logged in"}), 401
    return jsonify({"player_id": pid, "name": name})


@app.route("/api/players")
def all_players():
    return jsonify(get_all_players())


# ─────────────────────────────────────────────────────────────────────────────
# Leaderboard & History API
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/leaderboard")
def leaderboard():
    game  = request.args.get("game", "ALL")
    limit = int(request.args.get("limit", 10))
    return jsonify(get_leaderboard(game, limit))


@app.route("/api/history")
def history():
    pid  = session.get("player_id")
    if not pid:
        return jsonify({"error": "not logged in"}), 401
    game = request.args.get("game")
    return jsonify(get_player_history(pid, game or None))


# ─────────────────────────────────────────────────────────────────────────────
# Session save API
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/session/save", methods=["POST"])
def save_game_session():
    pid = session.get("player_id")
    if not pid:
        return jsonify({"error": "not logged in"}), 401
    d = request.json or {}
    save_session(
        player_id     = pid,
        game          = d.get("game", "unknown"),
        score         = int(d.get("score", 0)),
        level_reached = int(d.get("level_reached", 1)),
        accuracy      = float(d.get("accuracy", 0)),
        duration      = float(d.get("duration", 0)),
    )
    return jsonify({"ok": True})


# ─────────────────────────────────────────────────────────────────────────────
# ── MATH SPEED API ────────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/math/question", methods=["POST"])
def math_question():
    d     = request.json or {}
    level = max(1, min(int(d.get("level", 1)), 15))
    question, answer = _make_problem(level)
    choices          = _math_choices(answer, level)
    time_limit       = _time_limit(level)
    # Store correct answer server-side so client can't cheat
    session["math_answer"]    = answer
    session["math_q_time"]    = time.time()
    session["math_time_limit"]= time_limit
    return jsonify({
        "question":   question,
        "choices":    choices,
        "time_limit": time_limit,
        "level":      level,
    })


@app.route("/api/math/answer", methods=["POST"])
def math_answer():
    d          = request.json or {}
    chosen     = d.get("chosen")
    correct    = session.get("math_answer")
    q_time     = session.get("math_q_time", time.time())
    time_limit = session.get("math_time_limit", 10)
    elapsed    = time.time() - q_time
    timed_out  = elapsed > time_limit + 0.5   # 500ms grace

    if timed_out:
        ok = False
        reason = "timeout"
    else:
        ok = (chosen == correct)
        reason = "correct" if ok else "wrong"

    time_left   = max(0, time_limit - elapsed)
    speed_bonus = max(0, int(30 * (time_left / time_limit))) if ok else 0
    return jsonify({
        "correct":     ok,
        "reason":      reason,
        "right_answer":correct,
        "speed_bonus": speed_bonus,
        "elapsed":     round(elapsed, 2),
    })


# ─────────────────────────────────────────────────────────────────────────────
# ── MEMORY FLASH API ──────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/memory/round", methods=["POST"])
def memory_round():
    d     = request.json or {}
    level = max(1, min(int(d.get("level", 1)), 15))
    grid  = _grid_size(level)
    n     = _num_tiles(level, grid)
    pattern = random.sample(range(grid * grid), n)
    flash_duration = _flash_ms(level)
    session["memory_pattern"] = pattern
    return jsonify({
        "grid":           grid,
        "pattern":        pattern,
        "flash_ms":       flash_duration,
        "tiles_to_find":  n,
        "level":          level,
    })


@app.route("/api/memory/answer", methods=["POST"])
def memory_answer():
    d       = request.json or {}
    picks   = d.get("picks", [])
    pattern = session.get("memory_pattern", [])
    correct = set(picks) == set(pattern)
    missed  = [p for p in pattern if p not in picks]
    extra   = [p for p in picks   if p not in pattern]
    return jsonify({
        "correct": correct,
        "pattern": pattern,
        "missed":  missed,
        "extra":   extra,
    })


# ─────────────────────────────────────────────────────────────────────────────
# ── PATTERN PREDICT API ───────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/pattern/round", methods=["POST"])
def pattern_round():
    d        = request.json or {}
    level    = max(1, min(int(d.get("level", 1)), 15))
    sequence = _make_sequence(level)
    choices, correct = _pattern_choices(sequence, level)

    session["pattern_correct"] = correct

    # Convert tuples to lists for JSON
    def serialize(item):
        return {"color": item[0], "shape": item[1],
                "hex": SHAPE_COLORS.get(item[0], "#ffffff")}

    return jsonify({
        "sequence": [serialize(s) for s in sequence[:-1]],   # hide last
        "question_index": len(sequence) - 1,
        "choices":  [serialize(c) for c in choices],
        "level":    level,
    })


@app.route("/api/pattern/answer", methods=["POST"])
def pattern_answer():
    d       = request.json or {}
    chosen  = (d.get("color"), d.get("shape"))
    correct = tuple(session.get("pattern_correct", [None, None]))
    ok      = (chosen == correct)
    return jsonify({
        "correct":       ok,
        "right_answer":  {"color": correct[0], "shape": correct[1],
                          "hex": SHAPE_COLORS.get(correct[0], "#fff")},
    })


# ─────────────────────────────────────────────────────────────────────────────
# ── REACTION TEST API ─────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/reaction/wave", methods=["POST"])
def reaction_wave():
    """Generate a wave of circles (positions + metadata) for the client to render."""
    d            = request.json or {}
    level        = max(1, min(int(d.get("level", 1)), 15))
    target_color = random.choice(SHAPE_NAMES)
    n_tgt        = _num_targets(level)
    n_dis        = _num_distractors(level)
    radius       = _target_radius(level)
    lifetime     = _lifetime_ms(level)
    W, H         = 900, 520   # play area size sent to client

    placed   = []
    circles  = []

    def no_overlap(x, y):
        for ox, oy in placed:
            if math.hypot(x - ox, y - oy) < radius * 2.8:
                return False
        return True

    def rand_pos():
        return (
            random.randint(radius + 20, W - radius - 20),
            random.randint(radius + 20, H - radius - 20),
        )

    for _ in range(n_tgt):
        for __ in range(60):
            x, y = rand_pos()
            if no_overlap(x, y):
                placed.append((x, y))
                circles.append({
                    "x": x, "y": y, "radius": radius,
                    "color": target_color,
                    "hex": SHAPE_COLORS[target_color],
                    "is_target": True,
                    "id": len(circles),
                    "lifetime_ms": lifetime,
                    "wobble_phase":  random.uniform(0, 6.28),
                    "wobble_radius": random.uniform(20, 50),
                    "wobble_speed":  random.uniform(0.6, 1.4),
                })
                break

    dist_colors = [c for c in SHAPE_NAMES if c != target_color]
    for _ in range(n_dis):
        col = random.choice(dist_colors)
        for __ in range(60):
            x, y = rand_pos()
            if no_overlap(x, y):
                placed.append((x, y))
                circles.append({
                    "x": x, "y": y, "radius": radius,
                    "color": col,
                    "hex": SHAPE_COLORS[col],
                    "is_target": False,
                    "id": len(circles),
                    "lifetime_ms": lifetime,
                    "wobble_phase":  random.uniform(0, 6.28),
                    "wobble_radius": random.uniform(20, 50),
                    "wobble_speed":  random.uniform(0.6, 1.4),
                })
                break

    return jsonify({
        "target_color": target_color,
        "target_hex":   SHAPE_COLORS[target_color],
        "circles":      circles,
        "lifetime_ms":  lifetime,
        "level":        level,
        "spawn_interval_ms": _spawn_interval_ms(level),
    })


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

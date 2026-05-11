"""
database.py - SQLite database management for Brain Trainer
Handles player profiles, session scores, and leaderboard data.
"""

import sqlite3
import os
from datetime import datetime

# Use persistent disk on Render (/data), fall back to local directory in dev
_DATA_DIR = "/data" if os.path.isdir("/data") else os.path.dirname(os.path.abspath(__file__))
DB_PATH   = os.path.join(_DATA_DIR, "brain_trainer.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize all database tables."""
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_id INTEGER NOT NULL,
            game TEXT NOT NULL,
            score INTEGER NOT NULL,
            level_reached INTEGER NOT NULL,
            accuracy REAL NOT NULL,
            duration_seconds REAL NOT NULL,
            played_at TEXT NOT NULL,
            FOREIGN KEY(player_id) REFERENCES players(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            player_id INTEGER PRIMARY KEY,
            sound_on INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY(player_id) REFERENCES players(id)
        )
    """)

    conn.commit()
    conn.close()


def get_or_create_player(name: str) -> int:
    """Return player id, creating record if necessary."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id FROM players WHERE name = ?", (name,))
    row = c.fetchone()
    if row:
        pid = row["id"]
    else:
        now = datetime.now().isoformat()
        c.execute("INSERT INTO players (name, created_at) VALUES (?, ?)", (name, now))
        conn.commit()
        pid = c.lastrowid
        # create default settings
        c.execute("INSERT INTO settings (player_id, sound_on) VALUES (?, 1)", (pid,))
        conn.commit()
    conn.close()
    return pid


def save_session(player_id: int, game: str, score: int,
                 level_reached: int, accuracy: float, duration: float):
    """Persist a completed game session."""
    conn = get_connection()
    c = conn.cursor()
    now = datetime.now().isoformat()
    c.execute("""
        INSERT INTO sessions (player_id, game, score, level_reached, accuracy, duration_seconds, played_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (player_id, game, score, level_reached, round(accuracy, 2), round(duration, 2), now))
    conn.commit()
    conn.close()


def get_leaderboard(game: str = "ALL", limit: int = 5):
    """
    Return top `limit` scores.
    If game == 'ALL', aggregate across all games per player (best total session).
    """
    conn = get_connection()
    c = conn.cursor()
    if game == "ALL":
        c.execute("""
            SELECT p.name, s.game, s.score, s.level_reached, s.accuracy, s.played_at
            FROM sessions s
            JOIN players p ON p.id = s.player_id
            ORDER BY s.score DESC
            LIMIT ?
        """, (limit,))
    else:
        c.execute("""
            SELECT p.name, s.game, s.score, s.level_reached, s.accuracy, s.played_at
            FROM sessions s
            JOIN players p ON p.id = s.player_id
            WHERE s.game = ?
            ORDER BY s.score DESC
            LIMIT ?
        """, (game, limit))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def get_player_history(player_id: int, game: str = None):
    """Return all sessions for a player, optionally filtered by game."""
    conn = get_connection()
    c = conn.cursor()
    if game:
        c.execute("""
            SELECT game, score, level_reached, accuracy, played_at
            FROM sessions WHERE player_id = ? AND game = ?
            ORDER BY played_at ASC
        """, (player_id, game))
    else:
        c.execute("""
            SELECT game, score, level_reached, accuracy, played_at
            FROM sessions WHERE player_id = ?
            ORDER BY played_at ASC
        """, (player_id,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def get_settings(player_id: int) -> dict:
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT sound_on FROM settings WHERE player_id = ?", (player_id,))
    row = c.fetchone()
    conn.close()
    if row:
        return {"sound_on": bool(row["sound_on"])}
    return {"sound_on": True}


def save_settings(player_id: int, sound_on: bool):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO settings (player_id, sound_on) VALUES (?, ?)
        ON CONFLICT(player_id) DO UPDATE SET sound_on = excluded.sound_on
    """, (player_id, int(sound_on)))
    conn.commit()
    conn.close()


def get_all_players():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name FROM players ORDER BY name")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

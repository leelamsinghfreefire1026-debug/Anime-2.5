import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(os.getenv("ANIME_AI_DATABASE_PATH", "anime_ai.db"))
    connection.row_factory = sqlite3.Row
    return connection


def initialize_store() -> None:
    with _connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS characters (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL,
            appearance TEXT NOT NULL, personality TEXT NOT NULL,
            clothing TEXT NOT NULL, voice_notes TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, logline TEXT NOT NULL,
            animation_style TEXT NOT NULL, scenes_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        project_columns = {row["name"] for row in db.execute("PRAGMA table_info(projects)")}
        if "duration_seconds" not in project_columns:
            db.execute("ALTER TABLE projects ADD COLUMN duration_seconds INTEGER NOT NULL DEFAULT 60")
        db.execute("""CREATE TABLE IF NOT EXISTS character_assets (
            id TEXT PRIMARY KEY, character_id TEXT NOT NULL, filename TEXT NOT NULL,
            prompt TEXT NOT NULL, created_at TEXT NOT NULL,
            FOREIGN KEY(character_id) REFERENCES characters(id)
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS render_jobs (
            id TEXT PRIMARY KEY, project_id TEXT NOT NULL, status TEXT NOT NULL,
            output_path TEXT NOT NULL, error TEXT NOT NULL, created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(project_id) REFERENCES projects(id)
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS project_characters (
            project_id TEXT NOT NULL, character_id TEXT NOT NULL,
            PRIMARY KEY(project_id, character_id),
            FOREIGN KEY(project_id) REFERENCES projects(id),
            FOREIGN KEY(character_id) REFERENCES characters(id)
        )""")


def _profile(row: sqlite3.Row) -> dict[str, Any]:
    return dict(row)


def create_character(data: dict[str, Any]) -> dict[str, Any]:
    now, identifier = _now(), str(uuid.uuid4())
    with _connect() as db:
        db.execute(
            "INSERT INTO characters VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (identifier, data["name"], data["role"], data["appearance"],
             data["personality"], data.get("clothing", ""), data.get("voice_notes", ""),
             now, now),
        )
        row = db.execute("SELECT * FROM characters WHERE id = ?", (identifier,)).fetchone()
    return _profile(row)


def list_characters() -> list[dict[str, Any]]:
    with _connect() as db:
        rows = db.execute("SELECT * FROM characters ORDER BY updated_at DESC").fetchall()
    return [_profile(row) for row in rows]


def get_character(identifier: str) -> dict[str, Any] | None:
    with _connect() as db:
        row = db.execute("SELECT * FROM characters WHERE id = ?", (identifier,)).fetchone()
    return _profile(row) if row else None


def update_character(identifier: str, data: dict[str, Any]) -> dict[str, Any] | None:
    allowed = ("name", "role", "appearance", "personality", "clothing", "voice_notes")
    fields = {key: value for key, value in data.items() if key in allowed and value is not None}
    if not fields:
        return get_character(identifier)
    fields["updated_at"] = _now()
    assignments = ", ".join(f"{key} = ?" for key in fields)
    with _connect() as db:
        cursor = db.execute(
            f"UPDATE characters SET {assignments} WHERE id = ?",
            (*fields.values(), identifier),
        )
        if cursor.rowcount == 0:
            return None
        row = db.execute("SELECT * FROM characters WHERE id = ?", (identifier,)).fetchone()
    return _profile(row)


def save_project(data: dict[str, Any]) -> dict[str, Any]:
    project_id = str(uuid.uuid4())
    character_ids: list[str] = []
    with _connect() as db:
        db.execute(
            """INSERT INTO projects
               (id, title, logline, animation_style, scenes_json, created_at, duration_seconds)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (project_id, data["title"], data["logline"], data["animation_style"],
             json.dumps(data.get("scenes", [])), _now(), data.get("duration_seconds", 60)),
        )
        for character in data.get("characters", []):
            now, identifier = _now(), str(uuid.uuid4())
            db.execute(
                "INSERT INTO characters VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (identifier, character["name"], character["role"], character["appearance"],
                 character["personality"], character.get("clothing", ""),
                 character.get("voice_notes", ""), now, now),
            )
            db.execute(
                "INSERT INTO project_characters VALUES (?, ?)", (project_id, identifier)
            )
            character_ids.append(identifier)
    return {"project_id": project_id, "title": data["title"],
            "character_ids": character_ids, "saved": True}


def get_project(project_id: str) -> dict[str, Any] | None:
    with _connect() as db:
        project = db.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not project:
            return None
        characters = db.execute(
            """SELECT c.* FROM characters c JOIN project_characters pc
               ON c.id = pc.character_id WHERE pc.project_id = ?""", (project_id,)
        ).fetchall()
    result = dict(project)
    result["scenes"] = json.loads(result.pop("scenes_json"))
    result["characters"] = [_profile(row) for row in characters]
    return result


def create_character_asset(character_id: str, asset_id: str, filename: str, prompt: str) -> dict[str, Any]:
    created_at = _now()
    with _connect() as db:
        db.execute(
            "INSERT INTO character_assets VALUES (?, ?, ?, ?, ?)",
            (asset_id, character_id, filename, prompt, created_at),
        )
    return {"asset_id": asset_id, "character_id": character_id,
            "filename": filename, "prompt": prompt, "created_at": created_at}


def list_character_assets(character_id: str) -> list[dict[str, Any]]:
    with _connect() as db:
        rows = db.execute(
            "SELECT * FROM character_assets WHERE character_id = ? ORDER BY created_at DESC",
            (character_id,),
        ).fetchall()
    return [dict(row) for row in rows]



def create_render_job(project_id: str, output_path: str) -> dict[str, Any]:
    identifier, now = str(uuid.uuid4()), _now()
    with _connect() as db:
        db.execute(
            "INSERT INTO render_jobs VALUES (?, ?, ?, ?, ?, ?, ?)",
            (identifier, project_id, "queued", output_path, "", now, now),
        )
        row = db.execute("SELECT * FROM render_jobs WHERE id = ?", (identifier,)).fetchone()
    return dict(row)


def get_render_job(job_id: str) -> dict[str, Any] | None:
    with _connect() as db:
        row = db.execute("SELECT * FROM render_jobs WHERE id = ?", (job_id,)).fetchone()
    return dict(row) if row else None


def update_render_job(job_id: str, status: str, error: str = "") -> dict[str, Any] | None:
    with _connect() as db:
        cursor = db.execute(
            "UPDATE render_jobs SET status = ?, error = ?, updated_at = ? WHERE id = ?",
            (status, error[:2000], _now(), job_id),
        )
        if cursor.rowcount == 0:
            return None
        row = db.execute("SELECT * FROM render_jobs WHERE id = ?", (job_id,)).fetchone()
    return dict(row)


def set_render_job_output(job_id: str, output_path: str) -> None:
    with _connect() as db:
        db.execute(
            "UPDATE render_jobs SET output_path = ?, updated_at = ? WHERE id = ?",
            (output_path, _now(), job_id),
        )

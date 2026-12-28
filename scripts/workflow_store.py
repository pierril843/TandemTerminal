"""Private per-user index of explicitly registered TandemTerminal sessions."""

from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3
import time
import uuid


DAY_MS = 86_400_000
UNKNOWN = "Unknown or expired workflow."


def _now():
    return time.time_ns() // 1_000_000


@contextmanager
def _catalog(root, now_ms=None):
    """Serialize expiry with star changes and updates from independent launchers."""
    root = Path(root)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = root / "workflows.sqlite3"
    # The parent may already exist with a broader mode. Protect the paths inside.
    try:
        path.touch(mode=0o600, exist_ok=False)
    except FileExistsError:
        if path.is_symlink() or not path.is_file():
            raise OSError("Invalid workflow catalog location.")
    try:
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY, folder TEXT NOT NULL UNIQUE, title TEXT NOT NULL,
                changed INTEGER NOT NULL, added INTEGER NOT NULL, done INTEGER NOT NULL,
                starred INTEGER NOT NULL DEFAULT 0)""")
            db.execute("""CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY CHECK (id = 1), days INTEGER NOT NULL)""")
            db.execute("INSERT OR IGNORE INTO settings VALUES (1, 30)")
            days = db.execute("SELECT days FROM settings WHERE id = 1").fetchone()[0]
            now = _now() if now_ms is None else now_ms
            # An old log added explicitly gets a full window from registration.
            # Only remove index rows. Session directories are never modified.
            db.execute("""DELETE FROM sessions WHERE done AND NOT starred
                          AND max(changed, added) < ?""", (now - days * DAY_MS,))
            yield db, days
    except sqlite3.Error as exc:
        raise OSError("Unable to access workflow history.") from exc


def _activity(data):
    changed, done = data.get("changed"), data.get("done")
    if type(changed) is not int or not 0 <= changed < 2**63 or type(done) is not bool:
        raise ValueError("Invalid workflow activity.")
    return changed, done


def _title(data):
    for row in data["entries"]:
        if isinstance(row, list) and len(row) == 6 and row[3] == "mark":
            if isinstance(row[4], str):
                return " ".join(row[4].split())[:160] or "Untitled session"
            break
    return "Untitled session"


def register(root: Path, folder: Path, data: dict) -> str:
    """Register a trusted session, retaining its identifier and star on re-add."""
    folder = str(Path(folder).resolve())
    changed, done = _activity(data)
    title = _title(data)
    with _catalog(root) as (db, _):
        db.execute("""INSERT INTO sessions (id, folder, title, changed, added, done)
                      VALUES (?, ?, ?, ?, ?, ?)
                      ON CONFLICT(folder) DO UPDATE SET
                        title = excluded.title, changed = excluded.changed,
                        added = excluded.added, done = excluded.done""",
                   (uuid.uuid4().hex, folder, title, changed, _now(), done))
        return db.execute("SELECT id FROM sessions WHERE folder = ?", (folder,)).fetchone()[0]


def update(root: Path, folder: Path, data: dict):
    """Only registered, unfinished sessions can receive new activity."""
    changed, done = _activity(data)
    folder = str(Path(folder).resolve())
    with _catalog(root) as (db, _):
        db.execute("UPDATE sessions SET changed = ?, done = ? WHERE folder = ? AND NOT done",
                   (changed, done, folder))


def get_catalog(root: Path, now_ms=None) -> dict:
    with _catalog(root, now_ms) as (db, days):
        rows = db.execute("""SELECT id, title, changed, done, starred FROM sessions
                             ORDER BY changed DESC, rowid DESC""")
        return {"days": days, "sessions": [
            {"id": key, "title": title, "changed": changed, "done": bool(done),
             "starred": bool(starred)}
            for key, title, changed, done, starred in rows
        ]}


def get_folder(root: Path, session_id: str) -> Path:
    if not isinstance(session_id, str):
        raise ValueError(UNKNOWN)
    with _catalog(root) as (db, _):
        row = db.execute("SELECT folder FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if row is None:
        raise ValueError(UNKNOWN)
    folder = Path(row[0])
    if not folder.is_absolute() or folder.resolve() != folder:
        raise ValueError(UNKNOWN)
    return folder


def set_star(root: Path, session_id: str, starred: bool):
    if not isinstance(session_id, str) or type(starred) is not bool:
        raise ValueError("Invalid workflow or star setting.")
    with _catalog(root) as (db, _):
        result = db.execute("UPDATE sessions SET starred = ? WHERE id = ?", (starred, session_id))
        if not result.rowcount:
            raise ValueError(UNKNOWN)


def set_days(root: Path, days: int):
    if type(days) is not int or days not in (1, 7, 30):
        raise ValueError("Choose a history length of 1, 7 or 30 days.")
    with _catalog(root) as (db, _):
        db.execute("UPDATE settings SET days = ? WHERE id = 1", (days,))

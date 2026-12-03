"""SQLite bazasi. Fayl diskda saqlanadi, shuning uchun bot yangilansa ham ovozlar yo'qolmaydi."""
import os
import sqlite3
from typing import Optional

from . import config

_conn: Optional[sqlite3.Connection] = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS subjects (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS students (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name  TEXT NOT NULL,
    branch     TEXT NOT NULL DEFAULT '',
    school     TEXT NOT NULL DEFAULT '',
    subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    grp        TEXT NOT NULL CHECK (grp IN ('1-6', '7-11')),
    photo      TEXT,
    UNIQUE (full_name, subject_id, grp)
);
CREATE TABLE IF NOT EXISTS votes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject_id INTEGER NOT NULL,
    grp        TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (user_id, subject_id, grp)
);
CREATE INDEX IF NOT EXISTS idx_votes_student ON votes(student_id);
CREATE TABLE IF NOT EXISTS users (
    user_id   INTEGER PRIMARY KEY,
    full_name TEXT,
    username  TEXT,
    joined_at TEXT
);
"""


def conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        d = os.path.dirname(config.DB_PATH)
        if d:
            os.makedirs(d, exist_ok=True)
        _conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA journal_mode=WAL")
        _conn.execute("PRAGMA foreign_keys=ON")
    return _conn


def init() -> None:
    os.makedirs(config.PHOTOS_DIR, exist_ok=True)
    conn().executescript(SCHEMA)
    conn().commit()


# ---------- users ----------
def upsert_user(user_id: int, full_name: str, username: Optional[str]) -> None:
    c = conn()
    c.execute(
        """INSERT INTO users(user_id, full_name, username, joined_at) VALUES (?,?,?,?)
           ON CONFLICT(user_id) DO UPDATE SET full_name=excluded.full_name, username=excluded.username""",
        (user_id, full_name, username, config.now().isoformat(timespec="seconds")),
    )
    c.commit()


# ---------- subjects / students ----------
def get_or_create_subject(name: str) -> int:
    name = name.strip()
    c = conn()
    row = c.execute("SELECT id FROM subjects WHERE name = ? COLLATE NOCASE", (name,)).fetchone()
    if row:
        return row["id"]
    cur = c.execute("INSERT INTO subjects(name) VALUES (?)", (name,))
    c.commit()
    return cur.lastrowid


def subjects() -> list[sqlite3.Row]:
    """Kamida bitta o'quvchisi bor fanlar."""
    return conn().execute(
        """SELECT DISTINCT sub.id, sub.name FROM subjects sub
           JOIN students s ON s.subject_id = sub.id ORDER BY sub.name"""
    ).fetchall()


def subject(subject_id: int) -> Optional[sqlite3.Row]:
    return conn().execute("SELECT * FROM subjects WHERE id=?", (subject_id,)).fetchone()


def upsert_student(full_name, branch, school, subject_name, grp, photo=None) -> bool:
    """O'quvchini qo'shadi yoki yangilaydi. Yangi qo'shilsa True qaytaradi."""
    sid = get_or_create_subject(subject_name)
    c = conn()
    row = c.execute(
        "SELECT id FROM students WHERE full_name=? AND subject_id=? AND grp=?",
        (full_name, sid, grp),
    ).fetchone()
    if row:
        c.execute(
            "UPDATE students SET branch=?, school=?, photo=COALESCE(?, photo) WHERE id=?",
            (branch, school, photo, row["id"]),
        )
        c.commit()
        return False
    c.execute(
        "INSERT INTO students(full_name, branch, school, subject_id, grp, photo) VALUES (?,?,?,?,?,?)",
        (full_name, branch, school, sid, grp, photo),
    )
    c.commit()
    return True


def student(student_id: int) -> Optional[sqlite3.Row]:
    return conn().execute(
        """SELECT s.*, sub.name AS subject_name FROM students s
           JOIN subjects sub ON sub.id = s.subject_id WHERE s.id=?""",
        (student_id,),
    ).fetchone()


def set_photo(student_id: int, photo: str) -> bool:
    c = conn()
    cur = c.execute("UPDATE students SET photo=? WHERE id=?", (photo, student_id))
    c.commit()
    return cur.rowcount > 0


def delete_student(student_id: int) -> bool:
    c = conn()
    cur = c.execute("DELETE FROM students WHERE id=?", (student_id,))
    c.commit()
    return cur.rowcount > 0


def all_students_brief() -> list[sqlite3.Row]:
    return conn().execute(
        """SELECT s.id, s.full_name, s.branch, s.grp, sub.name AS subject_name,
                  s.photo IS NOT NULL AND s.photo != '' AS has_photo
           FROM students s JOIN subjects sub ON sub.id = s.subject_id
           ORDER BY sub.name, s.grp, s.full_name"""
    ).fetchall()


# ---------- results ----------
_RESULT_SQL = """
SELECT s.id, s.full_name, s.branch, s.school, s.grp, s.subject_id,
       sub.name AS subject_name, COUNT(v.id) AS votes
FROM students s
JOIN subjects sub ON sub.id = s.subject_id
LEFT JOIN votes v ON v.student_id = s.id
{where}
GROUP BY s.id
ORDER BY {order}
"""


def results(subject_id: int, grp: str) -> list[sqlite3.Row]:
    """Fan + sinf guruhi bo'yicha o'quvchilar ovozlar soni bilan (ko'pidan kamiga)."""
    return conn().execute(
        _RESULT_SQL.format(where="WHERE s.subject_id=? AND s.grp=?", order="votes DESC, s.full_name"),
        (subject_id, grp),
    ).fetchall()


def groups_with_students(subject_id: int) -> list[str]:
    rows = conn().execute("SELECT DISTINCT grp FROM students WHERE subject_id=?", (subject_id,)).fetchall()
    have = {r["grp"] for r in rows}
    return [g for g in config.GROUPS if g in have]


def students_alpha(subject_id: int, grp: str) -> list[sqlite3.Row]:
    return conn().execute(
        "SELECT * FROM students WHERE subject_id=? AND grp=? ORDER BY full_name",
        (subject_id, grp),
    ).fetchall()


def all_results() -> list[sqlite3.Row]:
    """Barcha o'quvchilar: fan, sinf, ovozlar bo'yicha tartiblangan."""
    return conn().execute(
        _RESULT_SQL.format(where="", order="sub.name, s.grp, votes DESC, s.full_name")
    ).fetchall()


def top(limit: int = 10) -> list[sqlite3.Row]:
    """Barcha fanlar bo'yicha eng ko'p ovoz olganlar (kamida 1 ovoz)."""
    rows = conn().execute(
        _RESULT_SQL.format(where="", order="votes DESC, s.full_name")
    ).fetchall()
    return [r for r in rows if r["votes"] > 0][:limit]


# ---------- votes ----------
def user_vote(user_id: int, subject_id: int, grp: str) -> Optional[sqlite3.Row]:
    return conn().execute(
        "SELECT * FROM votes WHERE user_id=? AND subject_id=? AND grp=?",
        (user_id, subject_id, grp),
    ).fetchone()


def add_vote(user_id: int, st: sqlite3.Row) -> bool:
    """Ovoz qo'shadi. Foydalanuvchi bu fan+sinfda allaqachon ovoz bergan bo'lsa False."""
    c = conn()
    try:
        c.execute(
            "INSERT INTO votes(user_id, student_id, subject_id, grp, created_at) VALUES (?,?,?,?,?)",
            (user_id, st["id"], st["subject_id"], st["grp"], config.now().isoformat(timespec="seconds")),
        )
        c.commit()
        return True
    except sqlite3.IntegrityError:
        c.rollback()
        return False


def stats() -> dict:
    c = conn()
    one = lambda q: c.execute(q).fetchone()[0]
    return {
        "users": one("SELECT COUNT(*) FROM users"),
        "voters": one("SELECT COUNT(DISTINCT user_id) FROM votes"),
        "votes": one("SELECT COUNT(*) FROM votes"),
        "students": one("SELECT COUNT(*) FROM students"),
        "subjects": one("SELECT COUNT(DISTINCT subject_id) FROM students"),
    }


def backup() -> str:
    """Bazaning nusxasini oladi va fayl yo'lini qaytaradi."""
    os.makedirs(config.BACKUP_DIR, exist_ok=True)
    path = os.path.join(config.BACKUP_DIR, f"bot_{config.now():%Y%m%d_%H%M%S}.db")
    dst = sqlite3.connect(path)
    conn().backup(dst)
    dst.close()
    return path


def reset_votes() -> int:
    """Barcha ovozlarni o'chiradi (o'quvchilar ro'yxati saqlanadi)."""
    c = conn()
    cur = c.execute("DELETE FROM votes")
    c.commit()
    return cur.rowcount

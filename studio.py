"""Shared SQLite register and permissions for the Halim Nexus clients."""

import hashlib
import json
import os
import secrets
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

import tutor_service
from app.dashboards import notifier
from database.storage import db_manager

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
BOOK = json.loads((ROOT / "campus" / "lessons.json").read_text(encoding="utf8"))
STATUSES = ("Present", "Absent", "Excused")


if os.getenv("HALIM_DATABASE"):
    db_manager.DATABASE_PATH = Path(os.environ["HALIM_DATABASE"]).expanduser().resolve()


def connect():
    db = sqlite3.connect(db_manager.DATABASE_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def initialize():
    if (
        os.getenv("HALIM_TEACHER_CODE")
        and not 16 <= len(os.environ["HALIM_TEACHER_CODE"].strip()) <= 512
    ):
        raise ValueError("Use 16 to 512 characters for HALIM_TEACHER_CODE.")
    db_manager.DatabaseManager().create_tables()
    with closing(connect()) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS attendance (
              student_id INTEGER NOT NULL REFERENCES students(student_id),
              day TEXT NOT NULL,
              status TEXT NOT NULL CHECK(status IN ('Present','Absent','Excused')),
              PRIMARY KEY(student_id, day)
            );
            CREATE TABLE IF NOT EXISTS assignments (
              assignment_id INTEGER PRIMARY KEY,
              student_id INTEGER NOT NULL REFERENCES students(student_id),
              topic TEXT NOT NULL,
              due TEXT NOT NULL,
              instruction TEXT NOT NULL,
              result_id INTEGER UNIQUE REFERENCES quiz_results(result_id)
            );
            CREATE UNIQUE INDEX IF NOT EXISTS open_assignment
                ON assignments(student_id,topic) WHERE result_id IS NULL;
            CREATE TABLE IF NOT EXISTS quiz_reviews (
              result_id INTEGER PRIMARY KEY REFERENCES quiz_results(result_id),
              review TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS register_policy (
              setting TEXT PRIMARY KEY CHECK(setting='require_access_code')
            );
            CREATE TABLE IF NOT EXISTS local_admin (
              singleton INTEGER PRIMARY KEY CHECK(singleton=1),
              salt BLOB NOT NULL,
              verifier BLOB NOT NULL
            );
            CREATE TABLE IF NOT EXISTS access_codes (
              student_id INTEGER NOT NULL REFERENCES students(student_id),
              role TEXT NOT NULL CHECK(role IN ('student','guardian')),
              digest TEXT NOT NULL UNIQUE,
              PRIMARY KEY(student_id,role)
            );
        """)
        if os.getenv("HALIM_TEACHER_CODE"):
            db.execute(
                "INSERT OR IGNORE INTO register_policy VALUES ('require_access_code')"
            )
        elif (
            protected_register(db)
            and not db.execute("SELECT 1 FROM local_admin").fetchone()
        ):
            raise ValueError(
                "This register requires a teacher code. Start with python start_private.py or set HALIM_TEACHER_CODE."
            )


def protected_register(db):
    return bool(
        db.execute("SELECT 1 FROM register_policy LIMIT 1").fetchone()
        or db.execute("SELECT 1 FROM access_codes LIMIT 1").fetchone()
    )


def text_field(value, size):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= size:
        raise ValueError()
    return value.strip()


def topic_at(index):
    if type(index) is not int or not 0 <= index < len(BOOK):
        raise ValueError()
    return BOOK[index]


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def verify_key(code, salt):
    return hashlib.scrypt(
        code.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=64 * 1024**2
    )


def protect(code):
    """Enroll one local teacher on an unprotected personal register."""
    code = text_field(code, 512)
    if len(code) < 16:
        raise ValueError("Use at least 16 characters for the teacher passphrase.")
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if protected_register(db) or os.getenv("HALIM_TEACHER_CODE"):
            raise ValueError("The register already has a teacher.")
        salt = secrets.token_bytes(16)
        db.execute(
            "INSERT INTO local_admin VALUES(1,?,?)", (salt, verify_key(code, salt))
        )
        db.execute("INSERT INTO register_policy VALUES ('require_access_code')")


def identity(db, credential):
    owner = os.environ.get("HALIM_TEACHER_CODE", "").strip()
    if not owner and not protected_register(db):
        return "owner", None
    if not isinstance(credential, str) or not 0 < len(credential) <= 512:
        return None, None
    if owner and secrets.compare_digest(owner.encode(), credential.encode()):
        return "owner", None
    if not owner:
        local = db.execute("SELECT salt,verifier FROM local_admin").fetchone()
        if local and secrets.compare_digest(local[1], verify_key(credential, local[0])):
            return "owner", None
    row = db.execute(
        "SELECT role,student_id FROM access_codes WHERE digest=?", (digest(credential),)
    ).fetchone()
    return tuple(row) if row else (None, None)


def state(db, role, student):
    def rows(sql, order, alias=""):
        clause = f" WHERE {alias}student_id=?" if student is not None else ""
        return [
            dict(row)
            for row in db.execute(
                sql + clause + " ORDER BY " + order,
                (student,) if student is not None else (),
            )
        ]

    marks = rows(
        """SELECT q.student_id id, subject, topic, score, total_marks total,
                    quiz_date day, review FROM quiz_results q LEFT JOIN quiz_reviews v
                    ON q.result_id=v.result_id""",
        "q.result_id DESC",
        "q.",
    )
    for mark in marks:
        mark["review"] = json.loads(mark["review"]) if mark["review"] else []
    tasks = rows(
        """SELECT assignment_id task, student_id id, topic, due, instruction,
                    result_id IS NOT NULL completed FROM assignments""",
        "due,assignment_id",
    )
    indices = {item["topic"]: i for i, item in enumerate(BOOK)}
    for task in tasks:
        task["lesson"] = indices.get(task["topic"], -1)
    return {
        "role": role,
        "protected": protected_register(db),
        "gemini": tutor_service.available(),
        "channels": notifier.channels() if role == "owner" else [],
        "students": rows(
            "SELECT student_id id, full_name name, class_name grade, section FROM students",
            "student_id",
        ),
        "results": marks,
        "attendance": rows(
            "SELECT student_id id, day, status FROM attendance", "day DESC"
        ),
        "assignments": tasks,
    }


def submit(db, body, student):
    lesson = topic_at(body["lesson"])
    answers = body["answers"]
    questions = lesson["questions"]
    if (
        not isinstance(answers, list)
        or len(answers) != len(questions)
        or any(
            type(a) is not int or a not in range(len(q[1]))
            for a, q in zip(answers, questions)
        )
    ):
        raise ValueError()
    review = [
        {
            "question": q[0],
            "chosen": q[1][a],
            "answer": q[1][q[2]],
            "why": q[3],
            "correct": a == q[2],
        }
        for a, q in zip(answers, questions)
    ]
    cursor = db.execute(
        "INSERT INTO quiz_results(student_id,subject,topic,score,total_marks,quiz_date) VALUES (?,?,?,?,?,?)",
        (
            student,
            lesson["subject"],
            lesson["topic"],
            sum(i["correct"] for i in review),
            len(questions),
            date.today().isoformat(),
        ),
    )
    result = cursor.lastrowid
    db.execute("INSERT INTO quiz_reviews VALUES (?,?)", (result, json.dumps(review)))
    db.execute(
        "UPDATE assignments SET result_id=? WHERE student_id=? AND topic=? AND result_id IS NULL",
        (result, student, lesson["topic"]),
    )


def dispatch(body):
    action = body["action"]
    with closing(connect()) as db, db:
        role, bound = identity(db, body.get("access"))
        if not role:
            return {"locked": True}
        if role == "guardian" and action != "load":
            return {"error": "A guardian can only read the report."}
        if role != "owner" and action not in ("load", "ask", "explain", "submit"):
            return {"error": "Only a teacher can change the register."}
        if action in ("ask", "explain"):
            if action == "explain":
                topic = text_field(body["topic"], 60)
                lesson = next((item for item in BOOK if item["topic"] == topic), None)
                if not lesson:
                    raise ValueError()
                return tutor_service.ask("Explain " + topic, [], lesson["note"])
            lesson = (
                topic_at(body["lesson"]) if body.get("lesson") is not None else None
            )
            return tutor_service.ask(
                body["question"],
                body.get("history", []),
                lesson["note"] if lesson else "",
            )
        if action == "add":
            fields = [
                text_field(body[k], n)
                for k, n in [("name", 70), ("grade", 16), ("section", 12)]
            ]
            db.execute(
                "INSERT INTO students(full_name,class_name,section) VALUES (?,?,?)",
                fields,
            )
        elif action != "load":
            student = body["id"]
            if type(student) is not int or (bound is not None and bound != student):
                raise ValueError()
            if not db.execute(
                "SELECT 1 FROM students WHERE student_id=?", (student,)
            ).fetchone():
                raise ValueError()
            if action == "notify":
                return notifier.notify(
                    body.get("channel"), body.get("recipient"), body.get("confirmed")
                )
            if action == "record":
                day = date.fromisoformat(body["day"])
                if day > date.today() or body["status"] not in STATUSES:
                    return {"error": "Select a valid status and a date up to today."}
                db.execute(
                    """INSERT INTO attendance VALUES (?,?,?) ON CONFLICT(student_id,day)
                              DO UPDATE SET status=excluded.status""",
                    (student, day.isoformat(), body["status"]),
                )
            elif action == "assign":
                due = date.fromisoformat(body["due"])
                if due < date.today():
                    return {"error": "The due date must be today or later."}
                try:
                    db.execute(
                        "INSERT INTO assignments(student_id,topic,due,instruction) VALUES (?,?,?,?)",
                        (
                            student,
                            topic_at(body["lesson"])["topic"],
                            due.isoformat(),
                            text_field(body["instruction"], 240),
                        ),
                    )
                except sqlite3.IntegrityError:
                    return {
                        "error": "This learner already has an unfinished task on that topic."
                    }
            elif action == "cancel":
                if type(body["task"]) is not int:
                    raise ValueError()
                db.execute(
                    "DELETE FROM assignments WHERE assignment_id=? AND student_id=? AND result_id IS NULL",
                    (body["task"], student),
                )
            elif action == "submit":
                submit(db, body, student)
            elif action in ("issue", "revoke"):
                target = body["role"]
                if not protected_register(db) or target not in (
                    "student",
                    "guardian",
                ):
                    raise ValueError()
                db.execute(
                    "DELETE FROM access_codes WHERE student_id=? AND role=?",
                    (student, target),
                )
                if action == "issue":
                    code = secrets.token_urlsafe(24)
                    db.execute(
                        "INSERT INTO access_codes VALUES (?,?,?)",
                        (student, target, digest(code)),
                    )
                    return {"code": code}
                return {"revoked": True}
            else:
                raise ValueError()
        return state(db, role, bound)


def run():
    try:
        initialize()
    except (ValueError, sqlite3.Error, OSError) as error:
        raise SystemExit(f"Unable to start Halim. {error}") from None
    from desk import serve

    serve(dispatch, 8721)


if __name__ == "__main__":
    run()

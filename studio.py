"""Halim Nexus II • single-operator student record and practice desk."""

import json
import sqlite3
from contextlib import closing
from datetime import date

from database.storage import db_manager
from desk import WEB, serve

BOOK = json.loads(
    (WEB / "lessons.js")
    .read_text(encoding="utf8")
    .split("=", 1)[1]
    .strip()
    .removesuffix(";")
)
STATUSES = ("Present", "Absent", "Excused")


def connect():
    connection = sqlite3.connect(db_manager.DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def initialize():
    db_manager.DatabaseManager().create_tables()
    with closing(connect()) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS attendance (
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            day TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('Present','Absent','Excused')),
            PRIMARY KEY(student_id, day))""")


def text_field(value, size):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= size:
        raise ValueError()
    return value.strip()


def state(db):
    def rows(query):
        return [dict(row) for row in db.execute(query)]

    return {
        "students": rows(
            "SELECT student_id id, full_name name, class_name grade, section FROM students ORDER BY student_id"
        ),
        "results": rows(
            "SELECT student_id id, subject, topic, score, total_marks total, quiz_date day FROM quiz_results ORDER BY result_id DESC"
        ),
        "attendance": rows(
            "SELECT student_id id, day, status FROM attendance ORDER BY day DESC"
        ),
    }


def dispatch(body):
    action = body["action"]
    if action == "explain":
        topic = text_field(body["topic"], 60)
        if topic not in [lesson["topic"] for lesson in BOOK]:
            raise ValueError()
        try:
            from core.ai_engine.ai_tutor import AITutor

            tutor = AITutor()
            if not tutor.client:
                raise ValueError()
            answer = tutor.generate_topic_explanation(topic)
            if not answer or answer.startswith("❌"):
                raise ValueError()
            return {"answer": answer}
        except Exception:
            return {
                "error": "Tutor unavailable. Check the optional Gemini setup or use the study note."
            }
    with closing(connect()) as db, db:
        if action == "add":
            name, grade, section = [
                text_field(body[k], n)
                for k, n in [("name", 70), ("grade", 16), ("section", 12)]
            ]
            db.execute(
                "INSERT INTO students(full_name, class_name, section) VALUES (?,?,?)",
                (name, grade, section),
            )
        elif action in ("record", "submit"):
            student = body["id"]
            if (
                type(student) is not int
                or not db.execute(
                    "SELECT 1 FROM students WHERE student_id=?", (student,)
                ).fetchone()
            ):
                raise ValueError()
            if action == "record":
                day = date.fromisoformat(body["day"])
                if day > date.today() or body["status"] not in STATUSES:
                    return {
                        "error": "Choose a valid attendance status and a date up to today."
                    }
                db.execute(
                    "INSERT INTO attendance VALUES (?,?,?) ON CONFLICT(student_id,day) DO UPDATE SET status=excluded.status",
                    (student, day.isoformat(), body["status"]),
                )
            else:
                index, answers = body["lesson"], body["answers"]
                if type(index) is not int or not 0 <= index < len(BOOK):
                    raise ValueError()
                lesson = BOOK[index]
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
                score = sum(a == q[2] for a, q in zip(answers, questions))
                db.execute(
                    "INSERT INTO quiz_results(student_id,subject,topic,score,total_marks,quiz_date) VALUES (?,?,?,?,?,?)",
                    (
                        student,
                        lesson["subject"],
                        lesson["topic"],
                        score,
                        len(questions),
                        date.today().isoformat(),
                    ),
                )
        elif action != "load":
            raise ValueError()
        return state(db)


if __name__ == "__main__":
    initialize()
    serve(dispatch, 8721)

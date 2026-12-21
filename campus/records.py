"""College schedule and coursework stored alongside the classroom register."""

import sqlite3
from contextlib import closing, contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

import studio


def initialize(path: Path):
    studio.db_manager.DATABASE_PATH = Path(path)
    studio.initialize()
    with closing(studio.connect()) as db, db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS modules(
           id INTEGER PRIMARY KEY,
           learner INTEGER NOT NULL REFERENCES students(student_id),
           name TEXT NOT NULL COLLATE NOCASE,
           goal INTEGER NOT NULL CHECK(goal BETWEEN 1 AND 100),
           UNIQUE(learner, name)
        );
        CREATE TABLE IF NOT EXISTS meetings(
           id INTEGER PRIMARY KEY,
           course INTEGER NOT NULL REFERENCES modules(id),
           weekday INTEGER NOT NULL CHECK(weekday BETWEEN 0 AND 6),
           starts TEXT NOT NULL, ends TEXT NOT NULL, room TEXT NOT NULL,
           CHECK(starts < ends)
        );
        CREATE TABLE IF NOT EXISTS roll(
           course INTEGER NOT NULL REFERENCES modules(id),
           day TEXT NOT NULL, slot TEXT NOT NULL,
           mark TEXT NOT NULL CHECK(mark IN ('Present','Absent','Excused')),
           PRIMARY KEY(course,day,slot)
        );
        CREATE TABLE IF NOT EXISTS coursework(
           id INTEGER PRIMARY KEY, course INTEGER NOT NULL REFERENCES modules(id),
           title TEXT NOT NULL, due TEXT NOT NULL, complete INTEGER NOT NULL DEFAULT 0 CHECK(complete IN (0,1))
        );
        CREATE TABLE IF NOT EXISTS focus_log(
           id INTEGER PRIMARY KEY, learner INTEGER NOT NULL REFERENCES students(student_id),
           day TEXT NOT NULL, minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 240)
        );
        """)


def attendance_summary(rows, goal):
    present = sum(r["mark"] == "Present" for r in rows)
    count = sum(r["mark"] != "Excused" for r in rows)
    if not count:
        return "No marks", "Excused classes are excluded."
    deficit = goal * count - 100 * present
    if deficit <= 0:
        detail = "At or above target"
    elif goal == 100:
        detail = "100% is no longer possible for this term."
    else:
        needed = (deficit + (100 - goal) - 1) // (100 - goal)
        detail = (
            f"Attend the next {needed} "
            + ("class" if needed == 1 else "classes")
            + " to reach your target."
        )
    return f"{100 * present / count:.1f}%   ·   {present}/{count}", detail


def recommend(state, learner):
    tasks = sorted(
        (
            a
            for a in state["assignments"]
            if a["id"] == learner and not a["completed"] and a["lesson"] >= 0
        ),
        key=lambda t: t["due"],
    )
    if tasks:
        return tasks[0]["lesson"], "Assigned practice"
    attempts = [r for r in state["results"] if r["id"] == learner and r["total"] > 0]
    scores, unseen = [], []
    for idx, lesson in enumerate(studio.BOOK):
        selected = [
            r
            for r in attempts
            if r["topic"] == lesson["topic"] and r["subject"] == lesson["subject"]
        ][:3]
        if selected:
            scores.append(
                (
                    sum(r["score"] for r in selected)
                    / sum(r["total"] for r in selected),
                    idx,
                )
            )
        else:
            unseen.append(idx)
    if scores and (min(scores)[0] < 0.75 or not unseen):
        return min(scores)[1], "Review your lowest recent score"
    return unseen[0], "Explore a new topic"


def next_meetings(events, now):
    def offset(event):
        days = (event["weekday"] - now.weekday()) % 7
        if days == 0 and event["ends"] <= now.strftime("%H:%M"):
            return 7
        return days

    return sorted(
        [(offset(m), m) for m in events], key=lambda x: (x[0], x[1]["starts"])
    )


class Registry:
    def __init__(self, access, learner):
        self.access = access
        self.learner = learner

    @contextmanager
    def authorized(self, permission="read"):
        with closing(studio.connect()) as db, db:
            if permission != "read":
                db.execute("BEGIN IMMEDIATE")
            role, bound = studio.identity(db, self.access)
            if not role or (bound is not None and bound != self.learner):
                raise PermissionError("Access expired. Sign in again.")
            if (
                permission == "owner"
                and role != "owner"
                or permission == "student"
                and role == "guardian"
            ):
                raise PermissionError("You cannot edit this record.")
            yield db

    def fetch(self):
        with self.authorized() as db:

            def rows(sql):
                return [dict(row) for row in db.execute(sql, (self.learner,))]

            return {
                "courses": rows("SELECT * FROM modules WHERE learner=? ORDER BY name"),
                "meetings": rows(
                    "SELECT m.*,c.name FROM meetings m JOIN modules c ON c.id=m.course WHERE c.learner=? ORDER BY weekday,starts"
                ),
                "tasks": rows(
                    "SELECT t.*,c.name FROM coursework t JOIN modules c ON c.id=t.course WHERE c.learner=? ORDER BY complete,due,t.id"
                ),
                "roll": rows(
                    "SELECT r.*,c.name FROM roll r JOIN modules c ON c.id=r.course WHERE c.learner=? ORDER BY day DESC,slot DESC"
                ),
                "focus": rows(
                    "SELECT day, SUM(minutes) minutes FROM focus_log WHERE learner=? GROUP BY day ORDER BY day DESC"
                ),
            }

    def course(self, name, goal):
        name = studio.text_field(name, 52)
        if type(goal) is not int or not 1 <= goal <= 100:
            raise ValueError("Choose an attendance target of 1–100%.")
        with self.authorized("owner") as db:
            try:
                db.execute(
                    "INSERT INTO modules (learner,name,goal) VALUES (?,?,?)",
                    (self.learner, name, goal),
                )
            except sqlite3.IntegrityError as error:
                raise ValueError("Use a different course name.") from error

    def require_course(self, db, course):
        if not db.execute(
            "SELECT 1 FROM modules WHERE learner=? AND id=?", (self.learner, course)
        ).fetchone():
            raise PermissionError("This course is unavailable.")

    def meeting(self, course, weekday, starts, ends, room):
        if not 0 <= weekday <= 6 or starts >= ends:
            raise ValueError("Choose a class ending after its start time.")
        for stamp in [starts, ends]:
            if datetime.strptime(stamp, "%H:%M").strftime("%H:%M") != stamp:
                raise ValueError("Use a valid time.")
        with self.authorized("owner") as db:
            self.require_course(db, course)
            if db.execute(
                "SELECT 1 FROM meetings m JOIN modules c ON m.course=c.id WHERE learner=? AND weekday=? AND starts<? AND ends>?",
                (self.learner, weekday, ends, starts),
            ).fetchone():
                raise ValueError(
                    "This overlaps an existing class. Choose a different time."
                )
            db.execute(
                "INSERT INTO meetings(course,weekday,starts,ends,room) VALUES(?,?,?,?,?)",
                (course, weekday, starts, ends, room.strip()[:54]),
            )

    def remove_meeting(self, event):
        with self.authorized("owner") as db:
            db.execute(
                "DELETE FROM meetings WHERE id=? AND course IN (SELECT id FROM modules WHERE learner=?)",
                (event, self.learner),
            )

    def mark(self, course, day, slot, status):
        if date.fromisoformat(day) > date.today() or status not in studio.STATUSES:
            raise ValueError("Attendance can be marked for today or an earlier date.")
        if datetime.strptime(slot, "%H:%M").strftime("%H:%M") != slot:
            raise ValueError("Use a valid start time.")
        with self.authorized("owner") as db:
            self.require_course(db, course)
            db.execute(
                "INSERT INTO roll VALUES(?,?,?,?) ON CONFLICT(course,day,slot) DO UPDATE SET mark=excluded.mark",
                (course, day, slot, status),
            )

    def task(self, course, title, due):
        with self.authorized("student") as db:
            self.require_course(db, course)
            db.execute(
                "INSERT INTO coursework(course,title,due) VALUES (?,?,?)",
                (
                    course,
                    studio.text_field(title, 120),
                    date.fromisoformat(due).isoformat(),
                ),
            )

    def toggle(self, task):
        with self.authorized("student") as db:
            db.execute(
                "UPDATE coursework SET complete=1-complete WHERE id=? AND course IN (SELECT id FROM modules WHERE learner=?)",
                (task, self.learner),
            )

    def focus(self, minutes):
        if type(minutes) is not int or not 1 <= minutes <= 240:
            raise ValueError("Choose a duration between 1 and 240 minutes.")
        with self.authorized("student") as db:
            db.execute(
                "INSERT INTO focus_log(learner,day,minutes) VALUES (?,?,?)",
                (self.learner, date.today().isoformat(), minutes),
            )


def week_minutes(rows, today=None):
    today = today or date.today()
    values = {r["day"]: r["minutes"] for r in rows}
    return [
        (
            (today - timedelta(days=n)).strftime("%a"),
            values.get((today - timedelta(days=n)).isoformat(), 0),
        )
        for n in range(6, -1, -1)
    ]

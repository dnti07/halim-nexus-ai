import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import studio
from campus import guide, records


class Campus(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(patch.stopall)
        patch.dict(
            os.environ,
            {"HALIM_TEACHER_CODE": "", "HALIM_NOTIFICATIONS": "", "GEMINI_API_KEY": ""},
        ).start()
        path = Path(directory.name) / "test.db"
        patch.object(studio.db_manager, "DATABASE_PATH", path).start()
        records.initialize(path)
        for learner in ("Test learner", "Second learner"):
            studio.dispatch(dict(action="add", name=learner, grade="1", section="A"))
        self.registry = records.Registry("", 1)

    def test_meetings_do_not_overlap(self):
        db = self.registry
        db.course("Calculus", 75)
        db.course("Physics", 80)
        db.meeting(1, 1, "10:00", "11:00", "A")
        with self.assertRaises(ValueError):
            db.meeting(2, 1, "10:15", "11:30", "B")
        db.meeting(2, 1, "11:00", "12:00", "B")
        db.remove_meeting(1)
        self.assertEqual(len(db.fetch()["meetings"]), 1)

    def test_marks_goals_and_deadlines(self):
        db = self.registry
        db.course("Calculus", 75)
        day = date.today().isoformat()
        db.mark(1, day, "08:30", "Present")
        db.mark(1, day, "08:30", "Absent")
        db.mark(1, day, "09:30", "Excused")
        self.assertEqual(len(db.fetch()["roll"]), 2)
        self.assertIn(
            "next 3 classes", records.attendance_summary(db.fetch()["roll"], 75)[1]
        )
        db.focus(25)
        self.assertEqual(records.week_minutes(db.fetch()["focus"])[-1][1], 25)
        db.task(1, "Homework", day)
        db.toggle(1)
        studio.initialize()
        self.assertEqual(db.fetch()["tasks"][0]["complete"], 1)

    def test_role_codes_and_classroom_isolation(self):
        self.registry.course("Calculus", 75)
        code = "only a temporary verification passphrase"
        studio.protect(code)
        studio.initialize()
        with self.assertRaises(ValueError):
            studio.protect(code)
        with self.assertRaises(PermissionError):
            self.registry.fetch()

        def issue(role):
            return studio.dispatch(dict(action="issue", id=1, role=role, access=code))[
                "code"
            ]

        guardian = records.Registry(issue("guardian"), 1)
        student = records.Registry(issue("student"), 1)
        with self.assertRaises(PermissionError):
            guardian.focus(25)
        with self.assertRaises(PermissionError):
            student.course("Chemistry", 85)
        with self.assertRaises(PermissionError):
            records.Registry(student.access, 2).fetch()
        student.task(1, "Set", date.today().isoformat())
        self.assertEqual(len(guardian.fetch()["tasks"]), 1)
        issue("student")
        with self.assertRaises(PermissionError):
            student.fetch()

    def test_checked_study_guide(self):
        self.assertEqual(guide.match("voltage"), 4)
        for question, expected in [
            ("Solve 3x + 4 = 19", "x = 5"),
            ("Solve -x-2=4", "x = -6"),
            ("Force 3 kg 4 m/s²", "12 N"),
            ("Current 12 V 3 ohms", "4 A"),
            ("1/0", "undefined"),
        ]:
            self.assertIn(expected, guide.calculate(question))
        self.assertIsNone(guide.calculate('__import__("os")'))
        self.assertEqual(len(studio.BOOK), 12)
        for idx in range(12):
            self.assertGreater(guide.drill(idx)[1], 0)
        original = Path(__file__).parent / "web" / "lessons.js"
        self.assertEqual(
            studio.BOOK,
            json.loads(
                original.read_text(encoding="utf8")
                .split("=", 1)[1]
                .strip()
                .removesuffix(";")
            ),
        )

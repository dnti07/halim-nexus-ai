"""Run with python -m unittest. No external services or real learners required."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import studio


class Classroom(unittest.TestCase):
    def setUp(self):
        sandbox = patch.dict(
            os.environ, {"HALIM_TEACHER_CODE": "", "GEMINI_API_KEY": ""}
        )
        sandbox.start()
        self.addCleanup(sandbox.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        change = patch.object(
            studio.db_manager, "DATABASE_PATH", Path(tmp.name) / "desk.db"
        )
        change.start()
        self.addCleanup(change.stop)
        studio.initialize()
        self.add = {"action": "add", "name": "Example", "grade": "10", "section": "A"}
        studio.dispatch(self.add)

    def test_same_file_migration(self):
        studio.initialize()
        data = studio.dispatch({"action": "load"})
        self.assertEqual(len(data["students"]), 1)
        self.assertEqual(set(data["students"][0]), {"id", "name", "grade", "section"})
        self.assertEqual(data["results"], [])

    def test_score_derived_from_answers(self):
        result = studio.dispatch(
            {
                "action": "submit",
                "lesson": 0,
                "id": 1,
                "score": 95,
                "answers": [1, 0, 0],
            }
        )
        self.assertEqual(result["results"][0]["score"], 2)
        for answers in [[1], [0, 1, False], [0, 0, 3]]:
            with self.assertRaises(ValueError):
                studio.dispatch(
                    {"action": "submit", "lesson": 0, "id": 1, "answers": answers}
                )

    def test_correct_attendance(self):
        record = {"action": "record", "id": 1, "day": "2024-02-29", "status": "Absent"}
        studio.dispatch(record)
        data = studio.dispatch(dict(record, status="Present"))
        self.assertEqual(
            data["attendance"], [{"id": 1, "day": "2024-02-29", "status": "Present"}]
        )
        self.assertIn("error", studio.dispatch(dict(record, day="2999-01-01")))
        with self.assertRaises(ValueError):
            studio.dispatch(dict(record, id=44))

    def test_validation(self):
        for bad in ["  ", [], 3, "a" * 71]:
            with self.assertRaises(ValueError):
                studio.dispatch(dict(self.add, name=bad))

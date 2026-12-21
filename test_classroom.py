import json
import os
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

import studio
import tutor_service


class ClassroomV3(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        directory = patch.object(
            studio.db_manager, "DATABASE_PATH", Path(temp.name) / "test.db"
        )
        directory.start()
        self.addCleanup(directory.stop)
        protect = patch.dict(
            os.environ,
            {"HALIM_TEACHER_CODE": "classroom-test-only-key", "GEMINI_API_KEY": ""},
        )
        protect.start()
        self.addCleanup(protect.stop)
        self.teacher = os.environ["HALIM_TEACHER_CODE"]
        studio.initialize()
        for name in ("First", "Second"):
            self.call("add", name=name, grade="12", section="A")
        self.student = self.call("issue", id=1, role="student")["code"]
        self.guardian = self.call("issue", id=1, role="guardian")["code"]

    def call(self, action, access=None, **data):
        return studio.dispatch(
            dict(
                data,
                action=action,
                access=access if access is not None else self.teacher,
            )
        )

    def test_missing_server_configuration_never_reopens_private_records(self):
        with patch.dict(os.environ, {"HALIM_TEACHER_CODE": ""}):
            with self.assertRaises(ValueError):
                studio.initialize()
            self.assertTrue(self.call("load", "")["locked"])

    def test_identity_and_revocation(self):
        self.assertEqual(self.call("load", ""), {"locked": True})
        self.assertEqual(
            [s["id"] for s in self.call("load", self.student)["students"]], [1]
        )
        self.assertIn("error", self.call("add", self.student))
        self.assertIn("error", self.call("notify", self.student, id=1))
        self.assertIn("error", self.call("notify", self.guardian, id=1))
        self.assertIn("error", self.call("record", self.guardian))
        self.assertIn("error", self.call("ask", self.guardian))
        self.assertIn("error", self.call("submit", self.guardian, id=1))
        with self.assertRaises(ValueError):
            self.call("submit", self.student, id=2, lesson=0, answers=[0, 1, 2])
        self.call("issue", id=1, role="student")
        self.assertEqual(self.call("load", self.student), {"locked": True})
        self.call("revoke", id=1, role="guardian")
        self.assertTrue(self.call("load", self.guardian)["locked"])

    def test_registration_and_review_survive_restart(self):
        task = dict(
            id=1, lesson=0, instruction="Review motion", due=date.today().isoformat()
        )
        self.call("assign", **task)
        self.assertIn("error", self.call("assign", **task))
        self.call("submit", self.student, id=1, lesson=0, answers=[1, 0, 0], score=99)
        self.call("submit", id=2, lesson=0, answers=[1, 0, 2])
        studio.initialize()
        data = self.call("load", self.guardian)
        self.assertEqual(len(data["results"]), 1)
        self.assertEqual(data["results"][0]["score"], 2)
        self.assertFalse(data["results"][0]["review"][2]["correct"])
        self.assertTrue(data["assignments"][0]["completed"])
        self.call("assign", **task)
        self.call("cancel", id=1, task=2)
        self.assertEqual(len(self.call("load")["assignments"]), 1)

    def test_gemini_contract_minimizes_data(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"thought": True, "text": "skip"},
                                {"text": "Example answer"},
                            ]
                        }
                    }
                ]
            }
        ).encode()
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "nonfunctional-test-key"}),
            patch.object(
                tutor_service.request, "urlopen", return_value=response
            ) as urlopen,
        ):
            reply = self.call(
                "ask",
                self.student,
                question="Why?",
                lesson=0,
                history=[
                    {"role": "user", "content": "motion"},
                    {"role": "assistant", "content": "example"},
                ],
            )
            self.assertEqual(reply["answer"], "Example answer")
            req = urlopen.call_args.args[0]
            self.assertNotIn(self.student, str(req.data))
            self.assertNotIn("nonfunctional-test-key", req.full_url)
            self.assertEqual(json.loads(req.data)["contents"][1]["role"], "model")
        self.assertIn("error", self.call("ask", self.student, question="Hello"))
        with self.assertRaises(ValueError):
            self.call("ask", self.student, question="x" * 801)
        with self.assertRaises(ValueError):
            self.call("ask", self.student, question="x", history=[{}, {}])

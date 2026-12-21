"""Streamlit integration tests with separate in-memory sessions and a temporary SQLite file."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.dashboards import notifier

ROOT = Path(__file__).resolve().parents[1]


def get(widgets, label):
    return next(widget for widget in widgets if widget.label == label)


def check(session):
    assert not list(session.exception), session.exception
    assert not list(session.error), session.error


def login(code):
    app = AppTest.from_file(str(ROOT / "main.py")).run()
    check(app)
    app.text_input[0].set_value(code)
    get(app.button, "Open classroom").click().run()
    check(app)
    return app


with TemporaryDirectory() as tmp:
    db = Path(tmp) / "private.db"
    os.environ.update(
        HALIM_TEACHER_CODE="",
        HALIM_DATABASE=str(db),
        GEMINI_API_KEY="",
        HALIM_NOTIFICATIONS="",
    )
    public = AppTest.from_file(str(ROOT / "main.py")).run()
    check(public)
    assert not db.exists()
    assert not list(public.text_input)
    teacher_code = os.environ["HALIM_TEACHER_CODE"] = "only-for-this-session"
    teacher = login(teacher_code)
    get(teacher.text_input, "Name or alias").set_value("Learner")
    get(teacher.button, "Add learner").click().run()
    check(teacher)
    assert db.exists()
    get(teacher.selectbox, "Status").select("Absent").run()
    get(teacher.button, "Save attendance").click().run()
    check(teacher)
    get(teacher.button, "Assign practice").click().run()
    check(teacher)
    codes = {}
    for role in ["student", "guardian"]:
        get(teacher.selectbox, "Role").select(role).run()
        teacher.checkbox[0].check().run()
        get(teacher.button, "Create code").click().run()
        check(teacher)
        codes[role] = teacher.code[0].value
    get(teacher.button, "Sign out").click().run()
    assert teacher.text_input[0].label.endswith("code")
    learner = login(codes["student"])
    assert len(learner.radio) == 3
    for radio, choice in zip(learner.radio, [1, 0, 2]):
        radio.set_value(choice)
    get(learner.button, "Submit quiz").click().run()
    check(learner)
    guardian = login(codes["guardian"])
    assert not list(guardian.radio)
    assert [x.value for x in guardian.metric] == ["3/3", "0/1", "0"]
    assert "Completed" in str([x.value for x in guardian.text])
    print(
        "Streamlit public isolation, login, attendance, assignments, codes, grading and guardian report passed."
    )

# Verify an optional SDK call against a local test double only.

with (
    patch.dict(
        os.environ,
        {
            "HALIM_NOTIFICATIONS": "1",
            "TWILIO_ACCOUNT_SID": "test",
            "TWILIO_AUTH_TOKEN": "test",
            "TWILIO_FROM_NUMBER": "+12025550100",
        },
    ),
    patch("twilio.rest.Client") as client,
):
    message = client.return_value.messages.create.return_value
    message.sid, message.status = "test", "queued"
    assert notifier.notify("SMS", "+12025550101", True) == {"accepted": True}
    assert notifier.notify("SMS", "missing-country-code", True).get("error")
    client.return_value.messages.create.assert_called_once()
    message.status = "failed"
    assert "error" in notifier.notify("SMS", "+12025550101", True)

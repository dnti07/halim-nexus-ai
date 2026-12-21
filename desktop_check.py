"""Headless Qt integration checks. No real roster, network service or credentials."""

import os
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ["QT_QPA_PLATFORM"] = "offscreen"
for key in (
    "HALIM_TEACHER_CODE",
    "GEMINI_API_KEY",
    "HALIM_NOTIFICATIONS",
    "HALIM_DATABASE",
):
    os.environ.pop(key, None)
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton, QRadioButton

from desktop import Window, records, theme


def run():
    app = QApplication([])
    theme.setup(app)
    with TemporaryDirectory() as tmp:
        records.initialize(Path(tmp) / "desktop.db")
        w = Window(Path(os.getenv("HALIM_MODEL_DIR", tmp)))
        w.show()
        app.processEvents()

        def click(key):
            item = next(
                x
                for x in w.findChildren(QPushButton)
                if x.isVisible() and x.property("key") == key
            )
            item.click()
            app.processEvents()

        name = next(
            f
            for f in w.content.findChildren(QLineEdit)
            if f.accessibleName() == "Your name or alias"
        )
        name.setText("Test learner")
        click("Create my desk   →")
        assert w.person["name"] == "Test learner"
        w.db.course("Physics", 75)
        w.db.meeting(1, 1, "08:00", "09:00", "Lab 1")
        for view in ["Timetable", "Classroom", "Coursework", "Reports", "AI Tutor"]:
            click("   " + view)
            assert w.page == view
        w.tutor.question.setText("Solve 3x + 4 = 19")
        click("Send   →")
        assert "x = 5" in w.tutor.output.toPlainText()
        w.practice.open(0)
        for n, c in enumerate([1, 0, 0]):
            next(
                r
                for r in w.content.findChildren(QRadioButton)
                if r.property("key") == f"answer-{n}-{c}"
            ).click()
        click("Submit quiz")
        assert w.state["results"][0]["score"] == 2
        click("Explain this step  →")
        assert "Worked review".upper() in w.tutor.output.toPlainText()
        if "--device" in sys.argv:
            from campus.device import available

            assert available(w.tutor.folder)
            w.tutor.choice.setCurrentIndex(1)
            w.tutor.select(1)
            w.tutor.question.setText(
                "What is the SI unit of force? Give its name and symbol."
            )
            w.tutor.submit()
            start = time.monotonic()
            streamed = False
            while w.tutor.busy and time.monotonic() - start < 150:
                app.processEvents()
                time.sleep(0.025)
                streamed |= bool(w.tutor.partial)
            print(w.tutor.output.toPlainText()[-240:])
            assert not w.tutor.busy and "newton" in w.tutor.history[-1][-1].lower()
            print("Device generation passed. Intermediate replies observed", streamed)
        w.lock() if w.state["protected"] else w.tutor.reset()
        w.close()
        app.processEvents()
        print("Qt enrollment, schedule, quiz, mistake review and tutor checks passed.")


if __name__ == "__main__":
    run()

"""Launch the native Halim Nexus Campus app. Python 3.12 recommended."""

import argparse
import os
import sys
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QStandardPaths, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

import studio
from campus import records, theme
from campus.window import Window


def example():
    for name in ["Noor Ali", "Kabir Roy"]:
        studio.dispatch(dict(action="add", name=name, grade="Semester 1", section="A"))
    desk = records.Registry("", 1)
    for course in ["Engineering mathematics", "Digital electronics", "Applied physics"]:
        desk.course(course, 75)
    for i, day in enumerate([1, 1, 2, 3, 4]):
        start = [9, 11, 10, 9, 11][i]
        desk.meeting(
            i % 3 + 1,
            (date.today().weekday() + day) % 7,
            f"{start:02}:00",
            f"{start + 1:02}:00",
            ["Hall 05", "Circuit lab", "Room 08"][i % 3],
        )
    for i, task in enumerate(
        ["Complete the problem set", "Review the logic gates lab"]
    ):
        desk.task(i + 1, task, (date.today() + timedelta(days=i + 2)).isoformat())
    with studio.connect() as db:
        for n, minutes in enumerate([25, 45, 0, 65, 35, 50, 25]):
            if minutes:
                db.execute(
                    "INSERT INTO focus_log(learner,day,minutes) VALUES (1,?,?)",
                    ((date.today() - timedelta(days=6 - n)).isoformat(), minutes),
                )
    db.close()
    studio.dispatch(dict(action="submit", id=1, lesson=0, answers=[1, 1, 0]))


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Open an isolated fictional semester, cleared on exit",
    )
    parser.add_argument(
        "--smoke", action="store_true", help="Check a temporary desktop and exit"
    )
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Halim Nexus Campus")
    theme.setup(app)
    home = Path(
        QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppLocalDataLocation
        )
    )
    demo = args.demo or args.smoke
    temp = TemporaryDirectory() if demo else None
    if demo:
        for name in ("HALIM_TEACHER_CODE", "GEMINI_API_KEY", "HALIM_NOTIFICATIONS"):
            os.environ.pop(name, None)
    db = (
        Path(temp.name) / "demo.db"
        if demo
        else Path(os.getenv("HALIM_DATABASE") or home / "campus.db")
        .expanduser()
        .resolve()
    )
    try:
        records.initialize(db)
        if demo:
            example()
        win = Window(home / "models" / "qwen", demo)
        win.show()
        if args.smoke:
            assert win.page == "Today" and win.person and not win.locked
            QTimer.singleShot(400, app.quit)
        return app.exec()
    except Exception as error:
        if args.smoke:
            raise
        QMessageBox.critical(None, "Unable to open the register", str(error))
        return 1
    finally:
        if temp:
            temp.cleanup()


if __name__ == "__main__":
    sys.exit(run())

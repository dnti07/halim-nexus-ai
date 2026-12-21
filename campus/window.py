"""Halim Nexus desktop window. All screens use native Qt widgets."""

import csv
import os
import sqlite3
from datetime import date, datetime, timedelta
from functools import partial

from PySide6.QtCore import QDate, QSize, Qt, QTime, QTimer
from PySide6.QtWidgets import (
    QDateEdit,
    QDialog,
    QFileDialog,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QSpinBox,
    QTimeEdit,
)

import studio

from . import records
from .practice import Practice
from .theme import (
    GOLD,
    INK,
    MINT,
    MUTED,
    Sky,
    Week,
    box,
    btn,
    column,
    combo,
    eyebrow,
    field,
    fill,
    panel,
    row,
    rule,
    symbol,
    text,
    title,
)
from .tutor import Tutor

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def date_field(offset=0, past=False):
    widget = QDateEdit(QDate.currentDate().addDays(offset))
    widget.setCalendarPopup(True)
    widget.setDisplayFormat("ddd, d MMM yyyy")
    if past:
        widget.setMaximumDate(QDate.currentDate())
    return widget


def time_field(hour):
    t = QTimeEdit(QTime(hour, 0))
    t.setDisplayFormat("HH:mm")
    return t


def number(value, minimum=1, maximum=100):
    n = QSpinBox()
    n.setRange(minimum, maximum)
    n.setValue(value)
    return n


def nice(day):
    return date.fromisoformat(day).strftime("%d %b %Y")


def safe_cell(value):
    v = str(value)
    return "'" + v if v.lstrip().startswith(("+", "-", "=", "@")) else v


def report_rows(state, extra, who):
    for r in state["results"]:
        if r["id"] == who:
            yield [r["day"], "Quiz", r["topic"], f"{r['score']} / {r['total']}"]
    for r in state["attendance"]:
        if r["id"] == who:
            yield [r["day"], "Register", "Daily attendance", r["status"]]
    for r in state["assignments"]:
        if r["id"] == who:
            yield [
                r["due"],
                "Assignment",
                r["topic"],
                "Complete" if r["completed"] else "Open",
            ]
    for r in extra["roll"]:
        yield [r["day"], "Class at " + r["slot"], r["name"], r["mark"]]
    for r in extra["tasks"]:
        yield [r["due"], r["name"], r["title"], "Complete" if r["complete"] else "Open"]
    for r in extra["focus"]:
        yield [r["day"], "Focus", "Minutes", r["minutes"]]


class Window(QMainWindow):
    def __init__(self, model_folder, demo=False):
        super().__init__()
        self.setWindowTitle("Halim Nexus  ·  Campus")
        self.demo = demo
        self.resize(1280, 858)
        self.setMinimumSize(890, 620)
        self.page = "Today"
        self.access = ""
        self.learner = None
        self.animate = os.getenv("HALIM_REDUCE_MOTION") != "1"
        self.tutor = Tutor(self, model_folder)
        self.practice = Practice(self)
        self.notice = text("", 13, MINT, wrap=True)
        self.notice.hide()
        self.expiry = QTimer(self, singleShot=True, interval=5800)
        self.expiry.timeout.connect(self.notice.hide)
        self.side = box(True, 6, 17, "side")
        self.side.setFixedWidth(210)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setCentralWidget(
            row(self.side, (column(self.notice, (self.scroll, 1), space=0), 1), space=0)
        )
        self.refresh()

    def toast(self, message):
        self.notice.setText("      " + str(message))
        self.notice.setMinimumHeight(40)
        self.notice.show()
        self.expiry.start()

    def call(self, action, **params):
        result = studio.dispatch(dict(params, action=action, access=self.access))
        if result.get("locked") and action != "load":
            raise PermissionError("Your access code has expired.")
        if "error" in result:
            raise ValueError(result["error"])
        return result

    def problem(self, error):
        if isinstance(error, PermissionError):
            self.lock()
        message = str(error) or "Check all required fields."
        if isinstance(error, sqlite3.Error):
            message = "The register could not save that change. Check the data folder."
        self.toast(message)

    def save(self, fn, success="Saved"):
        try:
            fn()
        except (ValueError, sqlite3.Error, PermissionError, OSError) as error:
            self.problem(error)
            return
        self.refresh()
        self.toast(success)

    def form(self, heading, fields, commit, accept="Save", note=""):
        dialog = QDialog(self)
        dialog.setWindowTitle(heading)
        dialog.setMinimumWidth(415)
        root = panel(12, 23)
        from PySide6.QtWidgets import QVBoxLayout

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(root)
        fill(root, title(heading, 36))
        if note:
            fill(root, text(note, 13, MUTED, wrap=True))
        for name, widget in fields:
            widget.setAccessibleName(name)
            fill(root, column(text(name, 13, MUTED), widget))
        warning = text("", 13, "#ffb59f", wrap=True)
        warning.hide()

        def submit():
            try:
                commit()
            except (ValueError, sqlite3.Error, PermissionError, OSError) as error:
                warning.setText(str(error) or "Complete all required fields.")
                warning.show()
                return
            dialog.accept()

        yes = btn(accept, submit, "gold", "confirm")
        yes.setDefault(True)
        fill(root, warning, row(None, btn("Cancel", dialog.reject), yes))
        if dialog.exec():
            self.refresh()
            return True
        return False

    def lock(self):
        self.access = ""
        self.learner = None
        self.page = "Today"
        self.tutor.reset()
        self.notice.hide()
        self.refresh()

    def select(self, learner):
        self.learner = learner
        self.tutor.reset()
        self.refresh()

    def go(self, name):
        self.page = name
        self.refresh()

    def refresh(self):
        self.state = self.call("load")
        self.locked = self.state.get("locked", False)
        learners = self.state.get("students", [])
        self.owner = self.state.get("role") == "owner"
        self.guard = self.state.get("role") == "guardian"
        if self.locked:
            self.learner = None
            self.tutor.reset()
        self.person = next(
            (s for s in learners if s["id"] == self.learner),
            learners[0] if learners else None,
        )
        if self.person:
            self.learner = self.person["id"]
            self.db = records.Registry(self.access, self.learner)
            self.extra = self.db.fetch()
            self.lesson, self.reason = records.recommend(self.state, self.learner)
        pages = ["Today", "Timetable", "Coursework", "Practice", "AI Tutor"]
        if self.owner:
            pages += ["Classroom"]
        pages += ["Reports"]
        if self.guard:
            pages = ["Reports"]
        if self.page not in pages:
            self.page = pages[0]
        while self.side.layout().count():
            item = self.side.layout().takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()
        mark = text("")
        mark.setPixmap(symbol("logo", GOLD, 37).pixmap(37, 37))
        fill(
            self.side,
            9,
            row(
                mark,
                column(title("Halim Nexus", 27), eyebrow("Campus   /   IV"), space=1),
                None,
                space=9,
            ),
            27,
        )
        if self.person:
            fill(self.side, eyebrow("Workspace", MUTED), 4)
            for view in pages:
                b = btn("   " + view, partial(self.go, view), "nav")
                b.setIcon(symbol(view, GOLD if view == self.page else MUTED))
                b.setIconSize(QSize(20, 20))
                b.setCheckable(True)
                b.setChecked(view == self.page)
                fill(self.side, b)
        fill(self.side, None)
        if self.person:
            if self.owner and len(learners) > 1:
                picker = combo(
                    [(s["name"], s["id"]) for s in learners],
                    "Active learner",
                    learners.index(self.person),
                )
                picker.currentIndexChanged.connect(
                    lambda _i: self.select(picker.currentData())
                )
                fill(self.side, picker)
            else:
                fill(
                    self.side,
                    text(self.person["name"][:22], 14, INK, strong=True, wrap=True),
                )
            role = (
                "Teacher"
                if self.owner and self.state["protected"]
                else "Personal"
                if self.owner
                else self.state["role"].title()
            )
            fill(
                self.side,
                text(
                    f"{role}   /   {self.person['grade']} {self.person['section']}",
                    12,
                    MUTED,
                    wrap=True,
                ),
            )
        if self.state.get("protected"):
            fill(self.side, btn("Sign out", self.lock, "link"))
        fill(
            self.side,
            6,
            rule(),
            8,
            eyebrow("Sample  /  Temporary" if self.demo else "Local  /  SQLite", MINT),
            5,
        )
        self.content = box(True, 18, 29, "page")
        self.content.layout().setAlignment(Qt.AlignmentFlag.AlignTop)
        if not self.person:
            self.welcome()
        else:
            top = row(
                eyebrow(self.page, GOLD),
                None,
                text(date.today().strftime("%A   /   %d %B %Y"), 13, MUTED),
                btn("Refresh", self.refresh, "link"),
                space=22,
            )
            fill(self.content, top)
            display = {
                "Today": self.today,
                "Timetable": self.timetable,
                "Coursework": self.work,
                "Classroom": self.classroom,
                "Reports": self.reports,
                "AI Tutor": self.tutor.show,
                "Practice": self.practice.show,
            }
            display[self.page]()
        old = self.scroll.takeWidget()
        if old:
            old.deleteLater()
        self.scroll.setWidget(self.content)
        self.scroll.verticalScrollBar().setValue(0)

    def welcome(self):
        intro = Sky(self.animate)
        fill(
            intro,
            eyebrow("HALIM NEXUS    /    CAMPUS"),
            None,
            title("A desk of your own.", 55),
            text("Keep classes, deadlines and practice together.", 15, MUTED),
            None,
            eyebrow("Python    /    On this computer", MINT),
        )
        box1 = panel()
        if self.locked:
            password = field("Teacher, student or guardian code", 512)
            password.setEchoMode(QLineEdit.EchoMode.Password)

            def unlock():
                self.access = password.text().strip()
                if self.call("load").get("locked"):
                    self.access = ""
                    password.clear()
                    return self.toast("That code was not recognised.")
                self.refresh()

            password.returnPressed.connect(unlock)
            fill(
                box1,
                title("Private classroom"),
                password,
                btn("Open desk", unlock, "gold"),
            )
        else:
            name = field("Your name or alias", 70)
            grade = field("Semester or class", 16)
            section = field("Section", 12)

            def create():
                self.save(
                    lambda: self.call(
                        "add",
                        name=name.text(),
                        grade=grade.text() or "Semester 1",
                        section=section.text() or "A",
                    ),
                    "Desk created. Add your first course under Timetable.",
                )

            fill(
                box1,
                title("Set up your desk"),
                text("Name or alias", 13, MUTED),
                name,
                row(
                    column(text("Semester or class", 13, MUTED), grade),
                    column(text("Section", 13, MUTED), section),
                ),
                text(
                    "Defaults to Semester 1 and Section A. Add access codes in Classroom before sharing this device.",
                    13,
                    MUTED,
                    wrap=True,
                ),
                btn("Create my desk   →", create, "gold"),
            )
            name.returnPressed.connect(create)
        info = fill(
            panel(),
            eyebrow("Getting started"),
            title("Three ways in", 30),
            text(
                "01    Add your weekly classes and set an attendance target for each course.",
                14,
                MUTED,
                wrap=True,
            ),
            text(
                "02    Take a short quiz and work through the steps you missed.",
                14,
                MUTED,
                wrap=True,
            ),
            text(
                "03    Ask the study guide instantly. Device AI has a separate, optional download.",
                14,
                MUTED,
                wrap=True,
            ),
            None,
        )
        fill(self.content, intro, row((box1, 6), (info, 4), space=18))

    def today(self):
        current = datetime.now()
        first = self.person["name"].split()[0][:12]
        heading = (
            "Good morning"
            if current.hour < 12
            else "Good afternoon"
            if current.hour < 18
            else "Good evening"
        )
        hero = Sky(self.animate)
        upcoming = records.next_meetings(self.extra["meetings"], current)
        tasks = [r for r in self.extra["tasks"] if not r["complete"]]
        caption = f"{len(tasks)} pending coursework items   /   {len(self.extra['courses'])} courses"
        fill(
            hero,
            eyebrow("Your study journal"),
            None,
            title(heading + ",", 45),
            text(first + ".", 55, GOLD, serif=True, italic=True),
            text(caption, 14, MUTED),
            None,
            row(
                btn("Ask Halim   →", lambda: self.go("AI Tutor"), "gold"),
                btn("Open timetable", lambda: self.go("Timetable")),
                None,
            ),
        )
        left = panel()
        fill(
            left,
            row(
                title("Next classes", 32),
                None,
                btn("Full week  →", lambda: self.go("Timetable"), "link"),
            ),
        )
        if not upcoming:
            fill(
                left,
                text(
                    "Add a course and its weekly meeting times to see the next class here.",
                    14,
                    MUTED,
                    wrap=True,
                ),
            )
            if self.owner:
                fill(left, btn("Add a course", self.new_course, "link"))
        for days, item in upcoming[:3]:
            day = (
                ["Today", "Tomorrow"][days]
                if days < 2
                else (date.today() + timedelta(days=days)).strftime("%a %d")
            )
            fill(
                left,
                rule(),
                row(
                    column(eyebrow(day), text(item["starts"], 15, INK, mono=True)),
                    20,
                    (
                        column(
                            text(item["name"], 15, INK, strong=True, wrap=True),
                            text(item["room"] or "Room pending", 13, MUTED, wrap=True),
                        ),
                        1,
                    ),
                ),
            )
        fill(left, None)
        minutes = records.week_minutes(self.extra["focus"])
        right = fill(
            panel(),
            row(title("Focus time", 32), None, eyebrow("7 days")),
            Week(minutes),
            row(
                text(f"{sum(n for _, n in minutes)} minutes", 13, MUTED),
                None,
                btn("Start focus", self.focus, "link"),
            ),
        )
        lesson = studio.BOOK[self.lesson]
        foot = fill(
            panel(),
            row(
                (
                    column(
                        eyebrow(self.reason),
                        title(lesson["topic"], 31),
                        text(lesson["subject"] + "    /    3 questions", 13, MUTED),
                    ),
                    1,
                ),
                btn(
                    "Begin practice   →",
                    lambda: self.practice.open(self.lesson),
                    "gold",
                ),
            ),
        )
        fill(self.content, hero, row((left, 6), (right, 5), space=18), foot)

    def focus(self):
        from time import monotonic

        d = QDialog(self)
        d.setWindowTitle("Focus time")
        d.setMinimumWidth(390)
        from PySide6.QtWidgets import QVBoxLayout

        layout = QVBoxLayout(d)
        size = number(25, 1, 180)
        size.setSuffix(" min")
        clock = title("25:00", 75, GOLD)
        clock.setAlignment(Qt.AlignmentFlag.AlignCenter)
        size.valueChanged.connect(lambda n: clock.setText(f"{n:02}:00"))
        start = btn("Begin", None, "gold")
        timer = QTimer(d, interval=250)
        deadline = 0

        def begin():
            nonlocal deadline
            start.setDisabled(True)
            size.setDisabled(True)
            deadline = monotonic() + 60 * size.value()
            timer.start()

        def tick():
            from math import ceil

            left = max(0, ceil(deadline - monotonic()))
            clock.setText(f"{left // 60:02}:{left % 60:02}")
            if left == 0:
                timer.stop()
                d.accept()

        timer.timeout.connect(tick)
        start.clicked.connect(begin)
        layout.addWidget(
            fill(
                panel(),
                eyebrow("Deep work"),
                clock,
                size,
                start,
                btn("Cancel session", d.reject),
            )
        )
        if d.exec():
            self.save(lambda: self.db.focus(size.value()), "Session complete")

    def choices(self):
        return combo([(r["name"], r["id"]) for r in self.extra["courses"]], "Course")

    def new_course(self):
        name = field("Course name", 52)
        goal = number(75)
        goal.setSuffix("%")
        self.form(
            "Add a course",
            [("Course name", name), ("Attendance target", goal)],
            lambda: self.db.course(name.text(), goal.value()),
            note="Choose your own target. The default is a planning preference.",
        )

    def new_meeting(self):
        course = self.choices()
        day = combo(DAYS, "Day", date.today().weekday())
        start, end = time_field(9), time_field(10)
        room = field("Room or location", 54)
        self.form(
            "Schedule a class",
            [
                ("Course", course),
                ("Day", day),
                ("Start", start),
                ("End", end),
                ("Room or location", room),
            ],
            lambda: self.db.meeting(
                course.currentData(),
                day.currentIndex(),
                start.time().toString("HH:mm"),
                end.time().toString("HH:mm"),
                room.text(),
            ),
        )

    def mark(self):
        course = self.choices()
        day = date_field(past=True)
        slot = time_field(9)
        mark = combo(studio.STATUSES, "Status")
        self.form(
            "Mark attendance",
            [
                ("Course", course),
                ("Class date", day),
                ("Class start", slot),
                ("Status", mark),
            ],
            lambda: self.db.mark(
                course.currentData(),
                day.date().toString("yyyy-MM-dd"),
                slot.time().toString("HH:mm"),
                mark.currentText(),
            ),
            note="A correction replaces the mark for that course, date and start time.",
        )

    def timetable(self):
        actions = row(title("My week", 45), None)
        if self.owner:
            fill(actions, btn("Add course", self.new_course))
            if self.extra["courses"]:
                fill(
                    actions,
                    btn("Mark attendance", self.mark),
                    btn("Schedule class", self.new_meeting, "gold"),
                )
        fill(self.content, actions)
        if not self.extra["courses"]:
            fill(
                self.content,
                fill(
                    panel(),
                    title("Start with a course"),
                    text(
                        "Courses, weekly class times and attendance will appear here.",
                        14,
                        MUTED,
                        wrap=True,
                    ),
                ),
            )
            return
        plan = panel()
        fill(plan, eyebrow("Weekly timetable"))
        for i, day in enumerate(DAYS):
            events = [m for m in self.extra["meetings"] if m["weekday"] == i]
            if not events:
                continue
            fill(plan, rule(), eyebrow(day, MINT))
            for m in events:

                def remove(item=m):
                    if (
                        QMessageBox.question(
                            self,
                            "Remove class",
                            "Remove this weekly class from the timetable? Existing marks will stay.",
                        )
                        == QMessageBox.StandardButton.Yes
                    ):
                        self.save(lambda: self.db.remove_meeting(item["id"]))

                fill(
                    plan,
                    row(
                        text(m["starts"] + " – " + m["ends"], 13, GOLD, mono=True),
                        (text(m["name"], 14, wrap=True), 1),
                        text(m["room"][:22], 13, MUTED),
                        *([btn("Remove", remove, "link")] if self.owner else []),
                    ),
                )
        if not self.extra["meetings"]:
            fill(
                plan,
                text(
                    "Use Schedule class to add a recurring meeting.",
                    14,
                    MUTED,
                    wrap=True,
                ),
            )
        fill(plan, None)
        roll = panel()
        fill(roll, eyebrow("Attendance by course"))
        for c in self.extra["courses"]:
            rows = [r for r in self.extra["roll"] if r["course"] == c["id"]]
            rate, detail = records.attendance_summary(rows, c["goal"])
            fill(
                roll,
                rule(),
                text(c["name"], 15, INK, strong=True, wrap=True),
                text(f"{rate}   /   Target {c['goal']}%", 14, MINT, wrap=True),
                text(detail, 13, MUTED, wrap=True),
            )
        fill(roll, None)
        fill(self.content, row((plan, 6), (roll, 4), space=16))

    def add_task(self):
        c = self.choices()
        item = field("Coursework title", 120)
        due = date_field(3)
        self.form(
            "New coursework",
            [("Course", c), ("Title", item), ("Due date", due)],
            lambda: self.db.task(
                c.currentData(), item.text(), due.date().toString("yyyy-MM-dd")
            ),
        )

    def work(self):
        tasks = self.extra["tasks"]
        top = row(title("Coursework", 45), None)
        if self.extra["courses"]:
            fill(top, btn("New task   +", self.add_task, "gold"))
        elif self.owner:
            fill(top, btn("Add a course", self.new_course, "gold"))
        fill(self.content, top)
        for complete in (0, 1):
            items = [item for item in tasks if item["complete"] == complete]
            p = fill(
                panel(),
                eyebrow(
                    ("Finished" if complete else "To do") + f"    /    {len(items)}"
                ),
            )
            for item in items:
                stamp = nice(item["due"])
                if not complete and item["due"] < date.today().isoformat():
                    stamp = "Overdue · " + stamp
                fill(
                    p,
                    rule(),
                    row(
                        (
                            column(
                                text(item["title"], 16, INK, strong=True, wrap=True),
                                text(
                                    item["name"] + "    /    " + stamp,
                                    13,
                                    MUTED,
                                    wrap=True,
                                ),
                            ),
                            1,
                        ),
                        btn(
                            "Reopen" if complete else "Complete",
                            lambda i=item["id"]: self.save(lambda: self.db.toggle(i)),
                        ),
                    ),
                )
            if not items:
                fill(p, text("No items here yet.", 14, MUTED))
            fill(self.content, p)
        for a in self.state["assignments"]:
            if a["id"] == self.learner and not a["completed"] and a["lesson"] >= 0:
                fill(
                    self.content,
                    fill(
                        panel(),
                        row(
                            eyebrow("Assigned quiz"),
                            None,
                            text(nice(a["due"]), 13, MUTED),
                        ),
                        title(a["topic"]),
                        text(a["instruction"], 14, MUTED, wrap=True),
                        btn(
                            "Begin assignment",
                            lambda i=a["lesson"]: self.practice.open(i),
                            "gold",
                        ),
                    ),
                )

    def add_learner(self):
        name, grade, section = (
            field("Name", 70),
            field("Class or semester", 16),
            field("Section", 12),
        )

        def add():
            data = self.call(
                "add", name=name.text(), grade=grade.text(), section=section.text()
            )
            self.learner = data["students"][-1]["id"]
            self.tutor.reset()

        self.form(
            "New learner",
            [("Name", name), ("Class or semester", grade), ("Section", section)],
            add,
        )

    def assign(self):
        lesson = combo([(q["topic"], i) for i, q in enumerate(studio.BOOK)], "Lesson")
        due = date_field(3)
        due.setMinimumDate(QDate.currentDate())
        item = field("Instructions", 240)
        item.setText("Try all questions and review each error.")
        self.form(
            "Assign practice",
            [("Lesson", lesson), ("Due", due), ("Instructions", item)],
            lambda: self.call(
                "assign",
                id=self.learner,
                lesson=lesson.currentData(),
                due=due.date().toString("yyyy-MM-dd"),
                instruction=item.text(),
            ),
            note="Assign to " + self.person["name"],
        )

    def protect(self):
        first, second = field("New passphrase", 512), field("Confirm", 512)
        for item in (first, second):
            item.setEchoMode(QLineEdit.EchoMode.Password)

        def commit():
            if first.text() != second.text():
                raise ValueError("The two passphrases differ.")
            studio.protect(first.text())
            self.access = first.text().strip()

        self.form(
            "Protect the register",
            [("Teacher passphrase", first), ("Confirm", second)],
            commit,
            "Enable access codes",
            "Use at least 16 characters. Keep a private copy. Signing out will require this passphrase or a learner or guardian code. This does not encrypt the database.",
        )

    def code(self, role, action):
        if (
            QMessageBox.question(
                self,
                "Confirm change",
                f"Invalidate any current {role} code for {self.person['name']}?",
            )
            != QMessageBox.StandardButton.Yes
        ):
            return

        def change():
            reply = self.call(action, id=self.learner, role=role)
            if action == "issue":
                dialog = QMessageBox(self)
                dialog.setWindowTitle("Save this code privately")
                dialog.setTextFormat(Qt.TextFormat.PlainText)
                dialog.setText(f"{role.title()} access · copy now\n\n" + reply["code"])
                dialog.setTextInteractionFlags(
                    Qt.TextInteractionFlag.TextSelectableByMouse
                    | Qt.TextInteractionFlag.TextSelectableByKeyboard
                )
                dialog.exec()

        self.save(change, "Access updated.")

    def classroom(self):
        def attendance():
            d = date_field(past=True)
            status = combo(studio.STATUSES, "Status")
            self.form(
                "Daily register",
                [("Date", d), ("Status", status)],
                lambda: self.call(
                    "record",
                    id=self.learner,
                    day=d.date().toString("yyyy-MM-dd"),
                    status=status.currentText(),
                ),
                note="For "
                + self.person["name"]
                + ". For individual course meetings, use Timetable.",
            )

        fill(
            self.content,
            row(
                title("Classroom", 44),
                None,
                btn("New learner", self.add_learner),
                btn("Daily register", attendance),
                btn("Assign quiz", self.assign, "gold"),
            ),
        )
        roster = panel()
        fill(roster, eyebrow("Choose a learner"))
        for s in self.state["students"]:
            attempts = [r for r in self.state["results"] if r["id"] == s["id"]]
            fill(
                roster,
                rule(),
                row(
                    (
                        column(
                            text(s["name"], 15, INK, strong=True, wrap=True),
                            text(
                                f"{s['grade']} {s['section']}  /  {len(attempts)} quizzes",
                                13,
                                MUTED,
                            ),
                        ),
                        1,
                    ),
                    btn(
                        "Selected" if s["id"] == self.learner else "Select",
                        lambda i=s["id"]: self.select(i),
                        "link",
                    ),
                ),
            )
        fill(roster, None)
        codes = fill(
            panel(),
            eyebrow("Register access"),
            text(self.person["name"], 24, serif=True, wrap=True),
        )
        if not self.state["protected"]:
            fill(
                codes,
                text(
                    "Anyone using this personal desk can change the register. Enable sign-in before sharing.",
                    14,
                    MUTED,
                    wrap=True,
                ),
                btn("Protect register", self.protect),
            )
        else:
            for role in ("student", "guardian"):
                fill(
                    codes,
                    rule(),
                    text(role.title(), 14, MUTED),
                    row(
                        btn("Create code", partial(self.code, role, "issue")),
                        btn("Revoke", partial(self.code, role, "revoke"), "link"),
                        None,
                    ),
                )
        fill(codes, None)
        fill(self.content, row((roster, 5), (codes, 5), space=18))
        tasks = fill(panel(), eyebrow("Assigned practice"))
        for t in self.state["assignments"]:
            if t["id"] != self.learner:
                continue

            def cancel(task=t):
                if (
                    QMessageBox.question(
                        self, "Cancel assignment", "Cancel this open assignment?"
                    )
                    == QMessageBox.StandardButton.Yes
                ):
                    self.save(
                        lambda: self.call("cancel", task=task["task"], id=self.learner)
                    )

            fill(
                tasks,
                rule(),
                row(
                    (text(t["topic"], 15, wrap=True), 1),
                    text(nice(t["due"]), 13, MUTED),
                    text("Completed", 13, MINT)
                    if t["completed"]
                    else btn("Cancel", cancel, "link"),
                ),
            )
        if tasks.layout().count() == 1:
            fill(tasks, text("No practice assigned yet.", 14, MUTED))
        fill(self.content, tasks)

    def export(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export the active learner’s report",
            "Halim-report.csv",
            "Spreadsheet (*.csv)",
        )
        if not path:
            return
        try:
            state = self.call("load")
            if state.get("locked"):
                raise PermissionError()
            extra = self.db.fetch()
            with open(path, "w", encoding="utf-8-sig", newline="") as target:
                writer = csv.writer(target)
                writer.writerow(["Learner", "Date", "Record", "Topic", "Result"])
                for values in report_rows(state, extra, self.learner):
                    writer.writerow(
                        [safe_cell(v) for v in [self.person["name"], *values]]
                    )
            self.toast("Report exported")
        except (PermissionError, OSError, sqlite3.Error) as e:
            self.problem(e)

    def reports(self):
        scores = [r for r in self.state["results"] if r["id"] == self.learner]
        total = sum(r["total"] for r in scores)
        score = sum(r["score"] for r in scores)
        attendance = [r for r in self.state["attendance"] if r["id"] == self.learner]
        fill(
            self.content,
            row(
                title("Progress report", 42),
                None,
                btn("Export CSV", self.export, "gold"),
            ),
        )
        headline = fill(
            panel(),
            text(self.person["name"], 24, serif=True, wrap=True),
            rule(),
            row(
                (
                    column(
                        eyebrow("Quiz marks"),
                        title(f"{score} / {total}" if total else "No quizzes", 31),
                    ),
                    1,
                ),
                (
                    column(
                        eyebrow("Daily register"),
                        title(
                            f"{sum(r['status'] == 'Present' for r in attendance)} / {len(attendance)} present"
                            if attendance
                            else "No days marked",
                            31,
                        ),
                    ),
                    1,
                ),
                (
                    column(
                        eyebrow("Suggested topic"),
                        text(
                            studio.BOOK[self.lesson]["topic"], 27, serif=True, wrap=True
                        ),
                    ),
                    1,
                ),
            ),
        )
        fill(self.content, headline)
        p = fill(panel(), eyebrow("History"))
        rows = sorted(
            report_rows(self.state, self.extra, self.learner),
            key=lambda r: r[0],
            reverse=True,
        )
        if not rows:
            fill(
                p,
                text(
                    "New attendance, coursework and quiz results will appear here.",
                    14,
                    MUTED,
                    wrap=True,
                ),
            )
        for day, k, subject, result in rows[:100]:
            fill(
                p,
                rule(),
                row(
                    text(day[:10], 13, MUTED, mono=True),
                    (text(k, 13, MUTED, wrap=True), 1),
                    (text(subject, 14, INK, wrap=True), 2),
                    text(str(result), 14, MINT),
                ),
            )
        if len(rows) > 100:
            fill(
                p,
                text(
                    "Showing the latest 100 records. CSV includes all records.",
                    13,
                    MUTED,
                ),
            )
        fill(self.content, p)

    def closeEvent(self, event):
        self.tutor.reset()
        super().closeEvent(event)

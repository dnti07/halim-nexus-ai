"""Graded questions and ungraded exercise rounds."""

from PySide6.QtWidgets import QButtonGroup, QRadioButton

from studio import BOOK

from .guide import drill
from .theme import (
    GOLD,
    MINT,
    MUTED,
    btn,
    combo,
    eyebrow,
    field,
    fill,
    panel,
    row,
    rule,
    text,
    title,
)


class Practice:
    def __init__(self, window):
        self.w = window
        self.index = None
        self.learner = None

    def open(self, index):
        self.learner = self.w.learner
        self.index = index
        self.w.go("Practice")

    def show(self):
        w = self.w
        if self.index is None or self.learner != w.learner:
            self.learner = w.learner
            self.index = w.lesson
        lesson = BOOK[self.index]
        select = combo(
            [(l["subject"] + "  /  " + l["topic"], n) for n, l in enumerate(BOOK)],
            "Lesson",
            self.index,
        )
        select.setMinimumWidth(295)
        select.activated.connect(self.open)
        fill(w.content, row(title("Practice", 44), None, select))
        fill(
            w.content,
            fill(
                panel(),
                eyebrow(lesson["subject"]),
                title(lesson["topic"], 38),
                text(lesson["note"], 15, wrap=True),
                text(lesson["example"], 14, MUTED, wrap=True),
                btn(
                    "Ask Halim about this lesson  →",
                    lambda: w.tutor.open(self.index),
                    "link",
                ),
            ),
        )
        q, answer, why = drill(self.index)
        attempt = field("Numerical answer", 14)
        feedback = text("", 14, MINT, wrap=True)

        def check():
            try:
                correct = int(attempt.text()) == answer
            except ValueError:
                feedback.setText("Enter a whole number.")
                return
            feedback.setText(
                ("Correct   /   " if correct else "Check your work   /   ")
                + f"{why} = {answer}"
            )

        attempt.returnPressed.connect(check)
        fill(
            w.content,
            fill(
                panel(),
                eyebrow("Extra practice   /   ungraded"),
                text(q, 16, wrap=True),
                row(
                    (attempt, 1),
                    btn("Check", check),
                    btn("Another question", lambda: self.open(self.index)),
                ),
                feedback,
            ),
        )
        paper = fill(panel(), eyebrow("Graded quiz   /   Three marks"))
        groups = []
        for i, (question, options, _, _) in enumerate(lesson["questions"]):
            group = QButtonGroup(paper)
            groups.append(group)
            fill(paper, rule(), text(f"{i + 1}.  {question}", 16, wrap=True))
            for ix, value in enumerate(options):
                radio = QRadioButton(value.replace("&", "&&"))
                radio.setProperty("key", f"answer-{i}-{ix}")
                group.addButton(radio, ix)
                fill(paper, radio)
            hint = text(lesson["hints"][i], 14, GOLD, wrap=True)
            hint.hide()
            fill(
                paper,
                btn("Hint", lambda h=hint: h.setVisible(not h.isVisible()), "link"),
                hint,
            )

        def submit():
            answers = [g.checkedId() for g in groups]
            if -1 in answers:
                w.toast("Choose an answer for each of the three questions.")
                return
            w.save(
                lambda: w.call(
                    "submit", lesson=self.index, id=w.learner, answers=answers
                ),
                "Quiz marked. Review your answers above.",
            )

        fill(paper, btn("Submit quiz", submit, "gold"))
        recent = next(
            (
                r
                for r in w.state["results"]
                if r["id"] == w.learner
                and r["topic"] == lesson["topic"]
                and r["review"]
            ),
            None,
        )
        if recent:
            review = fill(
                panel(),
                row(
                    title("Latest review"),
                    None,
                    title(f"{recent['score']} / {recent['total']}", 32, GOLD),
                ),
            )
            for record in recent["review"]:
                fill(
                    review,
                    rule(),
                    eyebrow(
                        "Correct" if record["correct"] else "Review",
                        MINT if record["correct"] else GOLD,
                    ),
                    text(record["question"], 15, wrap=True),
                    text(
                        "You chose "
                        + record["chosen"]
                        + "   /   Answer · "
                        + record["answer"],
                        14,
                        MUTED,
                        wrap=True,
                    ),
                    text(record["why"], 14, wrap=True),
                )
                if not record["correct"]:
                    fill(
                        review,
                        btn(
                            "Explain this step  →",
                            lambda item=record: w.tutor.open(self.index, item),
                            "link",
                        ),
                    )
            fill(w.content, review)
        fill(w.content, paper)

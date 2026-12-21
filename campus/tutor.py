"""Study guide plus opt-in device and cloud responses on background threads."""

from threading import Event, Thread

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMessageBox, QPlainTextEdit

from studio import BOOK

from . import device, guide
from .theme import (
    MINT,
    MUTED,
    btn,
    combo,
    eyebrow,
    field,
    fill,
    font,
    panel,
    row,
    text,
    title,
)


class Tutor(QObject):
    incoming = Signal(int, str, str)

    def __init__(self, window, folder):
        super().__init__(window)
        self.w = window
        self.folder = folder
        self.model = None
        self.serial = 0
        self.cancelled = Event()
        self.incoming.connect(self.handle)
        self.reset()

    def reset(self):
        self.serial += 1
        self.cancelled.set()
        self.history = []
        self.topic = None
        self.provider = "guide"
        self.partial = ""
        self.message = ""
        self.draft = ""
        self.busy = False

    def open(self, index, review=None):
        if self.busy:
            self.stop()
        self.topic = index
        if review:
            self.history.append(
                (
                    "review",
                    "",
                    "Worked review",
                    review["question"]
                    + "\n\n"
                    + review["why"]
                    + "\nAnswer · "
                    + review["answer"],
                )
            )
            self.draft = (
                "Explain this example in simpler steps. "
                + review["question"]
                + " Answer · "
                + review["answer"]
            )
        else:
            self.draft = "Explain " + BOOK[index]["topic"].lower()
        self.w.go("AI Tutor")

    def show(self):
        w = self.w
        if self.topic is None:
            self.topic = w.lesson
        options = [("Study guide", "guide"), ("Device AI · Qwen", "local")]
        if w.state["gemini"]:
            options.append(("Gemini · Cloud", "cloud"))
        self.choice = combo(options, "Tutor mode")
        self.choice.setMinimumWidth(210)
        self.choice.setCurrentIndex(max(0, self.choice.findData(self.provider)))
        self.choice.activated.connect(self.select)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setAccessibleName("Tutor conversation")
        self.output.setFont(font(15))
        self.output.setMinimumHeight(247)
        self.question = field("Ask a question or follow up…", 800)
        self.question.setText(self.draft)
        self.question.textChanged.connect(self.save_draft)
        self.question.returnPressed.connect(self.submit)
        self.status = text("", 13, MINT, wrap=True)
        self.send = btn("Send   →", self.submit, "gold")
        self.halt = btn("Stop", self.stop)
        self.install = btn("Install model", lambda: self.start(True))
        self.disclosure = text("", 13, MUTED, wrap=True)

        def clear():
            self.reset()
            w.refresh()

        fill(
            w.content,
            row(title("Ask Halim.", 48), None, btn("New conversation", clear)),
        )
        main = fill(
            panel(),
            row(self.choice, None, self.install),
            self.disclosure,
            self.output,
            row((self.question, 1), self.send, self.halt),
            self.status,
        )
        self.topic_title = title("", 30)
        self.topic_title.setWordWrap(True)
        self.note = text("", 14, MUTED, wrap=True)
        right = fill(
            panel(),
            eyebrow("Reference lesson"),
            self.topic_title,
            self.note,
            btn("Start practice  →", lambda: w.practice.open(self.topic), "link"),
            16,
            eyebrow("Try a question"),
        )
        for prompt in [
            "Solve 3x + 4 = 19",
            "Force 3 kg 4 m/s²",
            "What should I revise?",
            "Current 12 V 3 ohms",
        ]:
            fill(right, btn(prompt, lambda q=prompt: self.prefill(q), "link"))
        fill(right, None)
        fill(
            w.content,
            row((main, 7), (right, 3), space=16),
            text(
                "Chat stays in memory until you clear it or change learners. Check generated answers against your class notes.",
                13,
                MUTED,
                wrap=True,
            ),
        )
        self.update_panel()

    def save_draft(self, value):
        self.draft = value

    def prefill(self, q):
        if not self.busy:
            self.question.setText(q)
            self.question.setFocus()

    def select(self, _index):
        self.provider = self.choice.currentData()
        self.message = ""
        self.update_panel()

    def update_panel(self):
        if self.w.page != "AI Tutor" or not self.w.person or self.w.locked:
            return
        self.choice.setEnabled(not self.busy)
        self.question.setEnabled(not self.busy)
        self.send.setVisible(not self.busy)
        self.halt.setVisible(self.busy)
        self.install.setVisible(
            self.provider == "local" and not self.busy and self.model is None
        )
        self.install.setText(
            "Reinstall" if device.available(self.folder) else "Install model"
        )
        desc = {
            "guide": "Immediate answers from course notes and the calculator. Select Device AI for open questions.",
            "local": "Qwen runs on this computer after a one-time 519 MB download. Answers can contain mistakes.",
            "cloud": "Sends your question, a lesson note and up to two prior Gemini exchanges to Google. Leave out personal details. Fees may apply.",
        }
        self.disclosure.setText(desc[self.provider])
        self.status.setText(self.message or "Enter to send")
        index = self.topic if self.topic is not None else self.w.lesson
        self.topic_title.setText(BOOK[index]["topic"])
        self.note.setText(BOOK[index]["note"])
        lines = []
        for _, q, source, a in self.history:
            if q:
                lines.append("YOU\n" + q)
            lines.append(source.upper() + "\n" + a)
        if self.partial:
            lines.append(self.partial)
        self.output.setPlainText(
            "\n\n".join(lines)
            or "What are you curious about?\n\nTry a concept, an equation or a revision plan."
        )
        self.output.verticalScrollBar().setValue(
            self.output.verticalScrollBar().maximum()
        )

    def answer(self, source, result):
        self.history.append((self.provider, self.draft, source, result))
        self.history = self.history[-12:]
        self.question.clear() if self.w.page == "AI Tutor" else None
        self.draft = ""
        self.message = ""
        self.partial = ""
        self.busy = False
        self.update_panel()
        if self.w.page == "AI Tutor":
            self.question.setFocus()

    def submit(self):
        if self.busy:
            return
        self.draft = self.question.text().strip()
        if not self.draft:
            return
        item = guide.match(self.draft)
        if item is not None:
            self.topic = item
        if self.provider == "guide" or guide.calculate(self.draft):
            source, answer = guide.explain(self.draft, self.topic, self.w.lesson)
            if source == "Study plan":
                self.topic = self.w.lesson
            self.answer(source, answer)
        else:
            self.start(False)

    def start(self, install):
        if self.busy:
            return
        mode = self.provider
        download = install or (
            mode == "local" and self.model is None and not device.available(self.folder)
        )
        if (
            download
            and QMessageBox.question(
                self.w,
                "Download Device AI",
                "Download approximately 519 MB from Hugging Face? Qwen runs locally on the CPU. The model is separate from the app.",
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        self.cancelled = stop = Event()
        self.serial += 1
        identity = self.serial
        self.busy = True
        self.message = "Preparing the tutor…"
        self.partial = ""
        self.update_panel()
        history = []
        for channel, q, _, a in self.history:
            if channel == mode and q:
                history.extend(
                    [
                        {"role": "user", "content": q},
                        {"role": "assistant", "content": a[:1500]},
                    ]
                )
        question, topic, access = self.draft, self.topic, self.w.access

        def emit(kind, value):
            if not stop.is_set():
                self.incoming.emit(identity, kind, value)

        def work():
            try:
                if mode == "local":
                    if self.model is None or install:
                        model = device.DeviceTutor(
                            self.folder, stop, lambda s: emit("status", s), download
                        )
                        if stop.is_set():
                            return
                        self.model = model
                    if install:
                        emit("installed", "Qwen is ready.")
                        return
                    emit("status", "Writing on this computer…")
                    reply = self.model.reply(
                        question,
                        BOOK[topic]["note"]
                        if guide.match(question) is not None
                        else "",
                        history[-4:],
                        stop,
                        lambda s: emit("partial", s),
                    )
                else:
                    import studio

                    result = studio.dispatch(
                        dict(
                            action="ask",
                            access=access,
                            lesson=topic,
                            question=question,
                            history=history[-4:],
                        )
                    )
                    if "answer" not in result:
                        emit(
                            "error",
                            result.get("error", "Access expired. Sign in again."),
                        )
                        return
                    reply = result["answer"]
                emit("done", reply)
            except ValueError as exc:
                emit("error", str(exc))
            except Exception:
                emit(
                    "error",
                    "The model could not start. Check the download, memory and connection or return to Study guide.",
                )

        Thread(target=work, daemon=True).start()

    def handle(self, serial, kind, value):
        if serial != self.serial:
            return
        if kind == "done":
            self.answer(
                "Qwen · Device AI" if self.provider == "local" else "Gemini · Cloud",
                value,
            )
            return
        if kind == "partial":
            self.partial = self.draft + "\n\n" + value
        else:
            self.message = value
        if kind in ("installed", "error"):
            self.busy = False
            self.partial = ""
        self.update_panel()

    def stop(self):
        self.serial += 1
        self.cancelled.set()
        self.busy = False
        self.message = "Stopped. No answer was saved."
        self.partial = ""
        self.update_panel()

# Halim Nexus AI · Campus

**Version 4** · Native Python desktop for Windows, Linux and macOS. Built by [Mohammad Hammad Faridi](https://github.com/dnti07).

[Desktop guide](docs/DESKTOP.md) · [Windows builds](https://github.com/dnti07/halim-nexus-ai/actions/workflows/desktop.yml) · [Version 3 snapshot](https://github.com/dnti07/halim-nexus-ai/tree/v3-original) · [Version 2](https://github.com/dnti07/halim-nexus-ai/tree/v2-original) · [Version 1](https://github.com/dnti07/halim-nexus-ai/tree/v1-original)

![Native desktop with a hand-drawn observatory and clearly marked fictional semester](docs/campus.jpg)

The desktop app connects a weekly timetable, coursework deadlines and course attendance to the learning desk. Ask the Python tutor about a missed step, take a different practice question and export a guardian report. All desktop controls and illustrations use PySide6 and QPainter. The CPU tutor uses ONNX Runtime with an optional verified Qwen download. The desktop package runs without a browser.

On Windows with Python 3.12, open **Start-Halim.cmd**. From a virtual environment on other platforms run the following.

```sh
python -m pip install -r requirements-desktop.txt
python desktop.py
```

The default register is empty. Use `python desktop.py --demo` for a temporary sample. Open [the setup guide](docs/DESKTOP.md) for data migration, privacy and the Windows package.

---

## Version 3 · Browser and Streamlit editions

**Version 3 · The learning desk** &nbsp; [Ask Halim](https://dnti07.github.io/resume/studio/halim.html#tutor) · [Open the classroom](https://dnti07.github.io/resume/studio/halim.html) · [Classroom checks](https://github.com/dnti07/halim-nexus-ai/actions/workflows/classroom.yml)

A student gets a question wrong. What would help them solve the next one? This independent project by [Mohammad Hammad Faridi](https://github.com/dnti07) connects a tutor, a teacher’s register and an individual guardian report.

![Halim Nexus student desk showing the fictional sample class and its practice history](docs/preview.jpg)

## Try a lesson

1. Open [AI Tutor](https://dnti07.github.io/resume/studio/halim.html#tutor) and type `Solve 3x + 4 = 19`. The calculator shows each operation. Try `Force 3 kg 4 m/s²` to move to physics.
2. Use **Try a fresh question** to check a new example. These drills never count towards a grade.
3. Choose **Start practice** for a graded three-question quiz. Every question has a hint. Choose **Help me understand this step** on an incorrect answer to bring the worked solution into the tutor.
4. In **Teacher**, assign a lesson and record attendance. Complete the assignment in **Student**, then open **Guardian** to download a text report or print to PDF.

The public desk starts with a fictional sample that resets when you reload. **Create my own desk** saves records to this browser. Use an alias on a private device. A browser desk has no separate accounts or cross-device sync. Clearing site storage or using **Erase device records** removes that browser’s saved class.

## Choose how to study

| Tutor mode | What it does | Requirements |
| --- | --- | --- |
| Study guide | Matches questions to class notes with a small topic classifier, solves supported calculations and suggests revision. | Available immediately. No API key. |
| Device AI · Qwen | Generates open-ended replies in a dedicated browser worker and shows text as it arrives. | Choose **Try Device AI** and then **Load device AI**. Allow about 550 MB for the model, additional working memory and time for the first reply. |
| Gemini · Cloud | Sends the question, a matching note and up to two previous exchanges to Google when explicitly selected. | Operator-configured server key in a Python edition. Quotas and charges can apply. |

Device AI uses [Qwen2.5-0.5B-Instruct](https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct) through Transformers.js and WebAssembly. The browser requests model files from Hugging Face and runtime files from jsDelivr. Caching depends on your browser. Reloading or switching learners can require another download. Use a current desktop browser over HTTPS or loopback. The guide remains available if the model cannot load. Use **Stop** to cancel a download or generation.

Generated explanations can be wrong. Check important steps with your teacher. A fixed answer key scores graded quizzes. All modes use calculation code for recognised equations and unit formats. Questions and solutions are distributed with the app, so these quizzes are for practice.

![Tutor showing a checked equation, reference lesson and a separate ungraded algebra exercise](docs/tutor.jpg)

## Run your own register

Download the [source ZIP](https://github.com/dnti07/halim-nexus-ai/archive/refs/heads/main.zip), extract it and open the extracted directory. The local edition runs on Python 3.10 or newer with no required packages. Back up an existing database before upgrading.

**Private classroom** · On Windows with Python installed, double-click `Start-Halim.cmd`. On any platform run

```sh
python start_private.py
```

The operator supplies a 16–512 character teacher code for the running server. Open the printed address, enter this code and create a learner. In **Teacher → Private access**, select the learner and role, then create a code. Keep it private. Sign out before handing the device to a learner or guardian. Each code works for that learner only. Reissuing or revoking it invalidates the previous one.

**Personal study** · For a single trusted operator without access codes, run `python studio.py`. Open **Open local register** from the sample to start. The default address is [127.0.0.1:8721](http://127.0.0.1:8721/). Press Ctrl+C to stop. A register previously opened with access codes requires a teacher code on subsequent launches.

**Streamlit** · In a Python 3.12 virtual environment, run `python -m pip install -r requirements.txt` and `python -m streamlit run main.py`. Without a teacher code this entry point shows the browser classroom and leaves SQLite closed. With `HALIM_TEACHER_CODE` set, separate sessions can work from the same register. Use private hosting and persistent storage. See [configuration and verification](docs/OPERATIONS.md).

## What is included

- Physics covers motion, forces, circuits and waves. Mathematics covers algebra, quadratics, differentiation and probability. Chemistry covers atomic structure, bonding, moles, acids and bases.
- The bank contains 36 graded questions plus 12 numerical exercise generators. The desk prioritises the earliest unfinished assignment, then the lowest recent topic below 75%, then unseen material. The priority score uses up to three recent attempts per topic. The chart and guardian score include all graded points, with the latest seven attempts drawn in the chart.
- Attendance corrections replace one learner’s row for the selected date. Teachers can export CSV. Optional email and SMS reminders require an enabled provider and explicit teacher action.
- See the [engineering record](docs/OPERATIONS.md#release-record), [Version 2](https://github.com/dnti07/halim-nexus-ai/tree/v2-original) and [original Version 1](https://github.com/dnti07/halim-nexus-ai/tree/v1-original).

[Software license](LICENSE) · [Bundled font licenses](web/fonts) · Model and runtime downloads are governed by their respective upstream terms.

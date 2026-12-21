# Halim Nexus Campus · Native desktop, version 4

## Start on Windows

Download the latest successful [Native desktop build](https://github.com/dnti07/halim-nexus-ai/actions/workflows/desktop.yml). Open its artifacts, download **Halim-Nexus-Campus-Windows-x64** and extract the entire folder. Keep the executable alongside the _internal folder. Launch **Halim-Nexus-Campus.exe**. The build is unsigned and produced by GitHub Actions. GitHub may require sign-in for build artifacts.

For the [source edition](https://github.com/dnti07/halim-nexus-ai/archive/refs/heads/main.zip), install Python 3.12 and extract the archive. Run **Start-Halim.cmd**. The first launch downloads the Python dependencies into an isolated environment. Later launches reuse that environment.

On macOS or Linux, use Python 3.12 in a virtual environment.

```sh
python -m pip install -r requirements-desktop.txt
python desktop.py
```

To see a fictional semester without touching your own records, run `python desktop.py --demo` or launch the executable with `--demo`. That register is removed on exit.

## Your first week

1. Enter a name or alias, semester and section. For a shared device, open **Classroom → Protect register** immediately. Store the teacher passphrase privately. Create separate codes for students and guardians and sign out before handing over the screen.
2. Add courses and choose personal attendance targets in **Timetable**. Add weekly classes. Conflicting times are rejected. Record a meeting using its course, date and start time. Saving the same meeting again corrects it. Excused classes do not count towards the target.
3. Track deadlines in **Coursework**. Under **Classroom**, the teacher can assign graded quizzes and maintain the separate daily roll.
4. Use **Practice** for a numerical drill or a three-question quiz. Only the quiz counts towards marks. On a missed answer, open the explanation in **AI Tutor**.
5. Choose **Reports** to review attendance, attempts, time spent and open work. Export the active learner’s data as a CSV. Keep that file private.

## AI and data

The study guide uses course notes, a local topic classifier and exact fractional arithmetic for supported inputs. Try `Solve 3x + 4 = 19` or `Force 3 kg 4 m/s²`. The 12 practice topics cover foundational physics, mathematics and chemistry. Adding a timetable entry does not create a new question bank.

Choose **AI Tutor → Device AI · Qwen → Install model** to download approximately 519 MB from [Hugging Face](https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct). Model files are verified against pinned hashes. Replies stream from an ONNX Runtime CPU session on the computer. Allow sufficient RAM. The first response can take longer. Use Stop to interrupt generation or switch back to the guide. Check important answers independently. Grading uses a fixed answer key.

Optional Gemini uses a privately configured GEMINI_API_KEY environment variable. Selecting Gemini sends the question, reference note and up to two earlier Gemini turns to Google. Fees can apply. Never put secrets or identifying information in questions. Chat is transient.

The native app opens no browser or HTTP server. It keeps campus.db and the optional models in the operating system’s application data directory for Halim Nexus Campus. On Windows this is normally under %LOCALAPPDATA%. To select another register use HALIM_DATABASE with the path to a **backup copy** of a V3 file, with the old application closed. Importing adds tables. Protected V3 files require the operator’s HALIM_TEACHER_CODE. Do not point an old app at an upgraded register.

Role codes restrict the interface. The files are ordinary SQLite files. Protect the operating system account and backups. An operator who controls the data folder or environment can override app access. A guardian can only read the assigned learner’s report. The personal desk is open to anyone who can launch it until protected. To disable the decorative animation, set HALIM_REDUCE_MOTION=1.

## Developer checks

Run `python -m unittest`, `python desktop_check.py` and `python desktop.py --smoke`. For optional real inference, point HALIM_MODEL_DIR at a folder containing the verified tokenizer.json and model_quantized.onnx and run `python desktop_check.py --device`. This uses fictional records. The Windows workflow builds and launches a self-contained folder. The older web and Streamlit clients remain available separately. Email and SMS reminders belong to the server edition.

The original app code is MIT licensed. PySide6 and Qt are used as separately distributed, dynamically linked libraries. Fonts ship with their original license notices. Model files are separate downloads under their upstream terms.

# Halim Nexus AI

**Version 2 · Learning desk** &nbsp; / &nbsp; [Open the sample classroom](https://dnti07.github.io/resume/studio/halim.html) &nbsp; / &nbsp; [Version 1 · Original Streamlit application](https://github.com/dnti07/halim-nexus-ai/tree/v1-original)

An independent classroom project by [Mohammad Hammad Faridi](https://github.com/dnti07). One question shaped this edition. After a learner finishes a quiz, what should they work on next?

![Student dashboard with a hand-drawn observatory, subject marks and quiz history. The sample class is fictional.](docs/preview.jpg)

## Try it

Use Python 3.10 or later from the project folder. The local desk uses the Python standard library.

```sh
python studio.py
```

Your browser opens at [127.0.0.1:8721](http://127.0.0.1:8721/). Use Ctrl+C in the terminal to stop the server. You can also open [web/index.html](web/index.html) from a downloaded copy for a temporary sample classroom. The sample uses fictional data in memory and resets on reload.

1. Choose **Open local register** in the footer. A new database opens in sample mode until the first learner is saved.
2. On **Teacher**, add a learner and choose a dated attendance status. Corrections replace that learner’s entry for the same date.
3. Switch to **Student** to practise motion, algebra or atomic structure. Each topic has three questions and a worked review.
4. Open **Guardian** to inspect marks and attendance. Use the print dialog to save a PDF.

## How to read the results

Subject scores are total earned marks divided by all available marks in that subject. Unattempted topics come first in the practice suggestion, then the lowest subject percentage. The chart shows up to seven attempts in entry order, including retries. These are practice scores. The questions and answers ship with the app and are unsuitable for secure exams.

## Local data and optional services

The Python edition opens the original SQLite file at `data/halim_nexus.db` and adds an attendance table with one row per learner and date. Back up an existing file with the app closed before using a new version. Contact columns stay out of the desk response. **The three views share one trusted operator.** Anyone with access to the running desk can switch views. Use a private device, keep it on loopback and avoid sensitive student records.

The local edition can request a topic explanation if the Google Gen AI SDK and a server-side `GEMINI_API_KEY` are configured. This sends the selected topic title only when you ask. Provider fees and errors are possible. Verify responses independently. Practice, scores, reports and attendance work without a key. V2 sends no text messages or email.

## Development

- [studio.py](studio.py) validates submissions and applies the SQLite changes. [desk.py](desk.py) restricts assets and checks a session token on local API requests.
- [web/lessons.js](web/lessons.js) is the shared question bank. Keep the array valid JSON after the assignment so Python and the browser score the same answers.
- [web/sky.js](web/sky.js) draws the observatory using SVG. Motion follows the system setting.
- Run `python -m unittest` to check migration, local request boundaries, attendance corrections, validation and grading.
- The earlier interface is still available through `streamlit run main.py` after installing `requirements.txt` in its own environment. Its optional messaging and AI integrations have separate service requirements.

See [LICENSE](LICENSE) for the software license. Inter, Instrument Serif and IBM Plex Mono are bundled with their licenses in [web/fonts](web/fonts).

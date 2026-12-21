# Running and checking Halim Nexus III

## Pick a deployment

**Browser classroom.** The public build lives at [the portfolio studio](https://dnti07.github.io/resume/studio/halim.html). To serve the same interface yourself, publish only `web/` from this repository to an HTTPS static host. Keep the fonts, scripts and worker together. Opening a file directly does not enable Device AI. For a quick local preview run `python -m http.server 8080 --bind 127.0.0.1 --directory web`.

**Single machine.** With Python 3.10 or later, use `python start_private.py` for role codes or `python studio.py` for a trusted single operator. Both serve the interface on loopback. The browser posts JSON to a session-bound endpoint, which checks the host and a per-process token. Only the web assets are served. No database or server credentials belong in the web directory.

**Shared register.** In a private Python 3.12 environment install [requirements.txt](../requirements.txt). Configure a persistent, writable directory for the database and a strong teacher code. Then run

```sh
python -m streamlit run main.py --server.address 127.0.0.1
```

Use a trusted private network or an authenticated HTTPS gateway for remote access. Keep one application instance on a persistent host. Avoid unauthenticated public hosting for real learners. The protected Streamlit views use the same actions and checks as the local desk. Streamlit keeps each signed-in session separate. Reload the report to pick up another session’s changes. The linked browser tutor has separate storage and does not import the private roster.

## Operator configuration

Set these as environment variables before launching the process. For a managed deployment use the host’s private server settings. Do not commit a local environment file, contacts, codes or sent messages. No hosted account or provider subscription is included.

| Variable | Purpose |
| --- | --- |
| `HALIM_TEACHER_CODE` | A private random value of 16–512 characters. Required for a protected register. Rotate by restarting with a different code. |
| `HALIM_DATABASE` | Optional path to the SQLite file. Default is `data/halim_nexus.db`. Use a separate path for test data. |
| `GEMINI_API_KEY` | Optional server-side Gemini access. The Python register offers Gemini after this is configured. |
| `GEMINI_MODEL` | Optional Gemini model identifier. Defaults to `gemini-flash-latest`. A configured key can still encounter access, model or quota errors. |
| `HALIM_NOTIFICATIONS` | Set to `1` to opt into teacher-confirmed reminders on a protected register. Leave unset to disable them. |
| `HALIM_SMTP_HOST`, `HALIM_EMAIL_FROM`, `SYSTEM_EMAIL_PASSWORD` | SMTP over TLS on port 465. The sender address is the login name. Use a dedicated app password. |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER` | Optional SMS through the Twilio package in the requirements file. Use an approved sender and international numbers beginning with +. |

A guardian reminder contains a fixed request to open the report. The teacher enters the destination for that one request and confirms it. The app does not infer or verify the relationship between the recipient and the learner. Verify contact consent and local requirements before use. Provider acceptance cannot establish delivery. If the result is ambiguous, inspect the provider record before retrying. No automatic messages are sent after a quiz or attendance change.

## Privacy and recovery

- Browser records in `halim.desk.v3` are readable by other scripts with the same origin and by users with access to that browser. Use fictional names or aliases. Clearing the sample does not delete an existing personal desk.
- The operator controls the teacher code at process startup. The code is not a disk encryption key. The database stores a protection flag, hashes of random student and guardian codes, registration fields, results, worked reviews, assignments and attendance. Old files may also have legacy contact fields. These are excluded from register responses.
- Existing registers migrate on startup. Stop all instances, copy the database and any adjacent journal files to a private backup before upgrading. Test the upgrade on a copy using `HALIM_DATABASE`. To restore, stop the service and replace the whole database with a consistent backup. Avoid opening real registers using older editions that lack the current access checks.
- The teacher can revoke individual codes. An already rendered page may still show its last report until refreshed. A revoked code fails on the next request. Clear or lock shared screens before leaving them. Anyone able to modify the host, the database or the environment can override the app’s access checks.
- The browser conversation is kept in memory. The worker receives lesson context and prompt history without automatically attaching student records. A cloud request goes to Google only when Gemini is selected and submitted. Never type private learner information in a prompt. Browser and server exports are ordinary unencrypted files.
- Public classroom roles share a desk. The Python and Streamlit access checks are for private demonstrations. Wider institutional use would require operator-managed authentication, rate limits, a retention policy and a deployment-specific privacy and security assessment.

## Verification

Run these commands in a disposable development environment from the repository root.

```sh
python -m unittest -v
node --test tests/tutor.test.cjs
python -m pip install -r requirements.txt playwright==1.55.0
python -m playwright install chromium
python tests/portals.py
python tests/browser.py
```

For the opt-in download run `python tests/inference.py`. It loads the model in two isolated origins, sends a synthetic physics question through the actual UI and checks both streaming and the final answer. Allow enough bandwidth for two downloads. A single smoke question cannot establish teaching quality. The provider contract tests use substitutes for Google, SMTP and Twilio and never send real messages.

To run the same browser checks against the public build, set `HALIM_PREVIEW` to the full URL of a disposable edition or the portfolio classroom. Tests use fresh browser contexts with fictional data. [Classroom checks](https://github.com/dnti07/halim-nexus-ai/actions/workflows/classroom.yml) also exposes manual options for these checks. For release pushes, `[inference]` requests the real model test and `[deployed]` on main points the browser tests at the published site.

## Release record

**21 December 2026 · Version 3**

- [Web app](../web/) adds conversational tutoring, checked calculations, generated numerical drills, worked mistake reviews and browser-local storage. [brain.js](../web/brain.js) owns the optional model and can be stopped independently.
- [studio.py](../studio.py) adds role checks, assignment completion and quiz review records. [desk.py](../desk.py) serves the local interface. [main.py](../main.py) and [dashboards](../app/dashboards/) use the same register in protected Streamlit sessions.
- [Cloud tutoring](../tutor_service.py) and [reminders](../app/dashboards/notifier.py) are optional. Hosted provider acceptance and real recipient delivery remain unverified without private credentials.
- Local checks included Python and Node suites, Streamlit sessions, a Chrome classroom walkthrough and automated accessibility scans across the four main views at 320, 390 and 1440 pixels. The browser test covers sign-in, attendance, assignment, review, exports and guardian access. Screen reader and physical phone testing remain separate work.
- The public edition is built by [the portfolio builder](https://github.com/dnti07/resume/blob/main/scripts/build_studios.py). Rebuild that copy after changing the web assets. After a deployment, rerun the public-site and model checks. Before a wider pilot, verify provider quotas and delivery with a consenting test account, then exercise backup recovery on the intended host.

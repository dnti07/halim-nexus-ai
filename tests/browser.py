"""Exercise both the public browser desk and private SQLite edition in Chromium."""

import functools
import http.server
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import threading

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import studio
from desk import create_server


class Static(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}/"


def check_width(page):
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def navigate(page, view):
    page.click(f"nav [data-view={view}]")
    check_width(page)


def sign_in(page, code):
    page.fill("#unlock input", code)
    page.click("#unlock button")


def enrol(page):
    page.fill("#add [name=name]", "Study <A>")
    page.click("#add button")
    expect(page.locator(".hero h1")).to_contain_text("Study")


def assign(page):
    navigate(page, "teacher")
    page.select_option("select[data-attend]", "Present")
    expect(page.locator("#notice")).to_have_text("Attendance recorded")
    page.select_option("#assign [name=lesson]", "0")
    page.fill("#assign textarea", "Please try all three questions")
    page.click("#assign button")
    expect(page.locator(".assignment")).to_contain_text("Please try")
    with page.expect_download() as download:
        page.click("[data-act=csv]")
    assert '"Present"' in download.value.path().read_text(encoding="utf8")
    check_width(page)


def finish(page):
    page.click(".tasks [data-lesson]")
    page.click(".hint summary")
    expect(page.locator(".hint p")).to_be_visible()
    for choice in [1, 0, 0]:
        page.check(f'#quiz input[value="{choice}"]')
        page.click("#quiz button")
    expect(page.locator("main")).to_contain_text("2 / 3")
    page.click("[data-coach]")
    expect(page.locator(".bubble.assistant")).to_contain_text("Quiz review")
    page.click("#ask button[type=submit]")
    expect(page.locator(".bubble.assistant").last).to_contain_text("Worked review")
    navigate(page, "study")
    expect(page.locator("main")).to_contain_text("Revisit these steps")
    expect(page.locator(".assignment")).to_contain_text("Completed")


def report(page):
    expect(page.locator("h1")).to_have_text("Study <A>")
    expect(page.locator(".assignment")).to_contain_text("Completed")
    with page.expect_download() as download:
        page.click("[data-act=report]")
    text = download.value.path().read_text(encoding="utf8")
    assert all(word in text for word in ("2/3", "Present", "Completed", "Motion"))
    check_width(page)


def guest(page, url):
    page.goto(url + "#tutor")
    expect(page.locator("#provider")).to_have_value("guide")
    expect(page.locator("#provider [value=gemini]")).to_have_count(0)
    page.fill("#drill input", "0")
    page.click("#drill .primary")
    expect(page.locator("#feedback")).to_contain_text("Check your working.")
    page.click("#another")
    expect(page.locator("#feedback")).to_be_empty()
    page.click("#try-device")
    expect(page.locator("#enable")).to_be_visible()
    page.select_option("#provider", "guide")
    for question, answer in [
        ("Solve 3x + 4 = 19", "x = 5"),
        ("Force 3 kg 4 m/s²", "12 N"),
        ("Explain motion", "Average acceleration"),
        ("another example", "smaller steps"),
    ]:
        page.fill("#question", question)
        page.click("#ask button[type=submit]")
        expect(page.locator(".bubble.assistant").last).to_contain_text(answer)
        check_width(page)
    page.click("[data-act=clear]")
    expect(page.locator(".bubble")).to_have_count(0)
    navigate(page, "study")
    expect(page.locator(".course")).to_have_count(12)
    page.click("[data-filter=Physics]")
    expect(page.locator(".course")).to_have_count(4)
    page.click(".hero [data-act=mode]")
    enrol(page)
    assign(page)
    navigate(page, "study")
    finish(page)
    page.reload()
    navigate(page, "guardian")
    report(page)
    page.click("[data-act=delete]")
    expect(page.locator("#mode")).to_have_text("Sample class")
    assert not page.evaluate("localStorage.getItem('halim.desk.v3')")


def protected(page, url, teacher):
    page.goto(url)
    sign_in(page, "wrong")
    expect(page.locator("#notice")).to_contain_text("Check your access")
    sign_in(page, teacher)
    enrol(page)
    assign(page)
    codes = {}
    for role in ["student", "guardian"]:
        page.select_option("#access [name=role]", role)
        page.click("#access [value=issue]")
        expect(page.locator("#new-code")).not_to_be_empty()
        codes[role] = page.inner_text("#new-code")
    assert codes["student"] != codes["guardian"]
    page.click("[data-act=lock]")
    sign_in(page, codes["student"])
    expect(page.locator(".hero")).to_be_visible()
    expect(page.locator("nav [data-view=teacher]")).to_be_hidden()
    expect(page.locator("nav [data-view=guardian]")).to_be_hidden()
    finish(page)
    page.reload()
    sign_in(page, codes["guardian"])
    report(page)
    expect(page.locator("nav button:visible")).to_have_count(1)
    page.click("[data-act=lock]")
    expect(page.locator("#unlock")).to_be_visible()


def run():
    with TemporaryDirectory() as tmp, sync_playwright() as playwright:
        studio.db_manager.DATABASE_PATH = Path(tmp) / "test.db"
        teacher = os.environ["HALIM_TEACHER_CODE"] = "temporary-teacher-access"
        os.environ["GEMINI_API_KEY"] = ""
        studio.initialize()
        handler = functools.partial(Static, directory=str(studio.WEB))
        with (
            http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as site,
            create_server(studio.dispatch, 0) as desk,
        ):
            browser = playwright.chromium.launch(
                executable_path=os.getenv("HALIM_CHROMIUM")
            )
            public = os.getenv("HALIM_PREVIEW") or start(site)
            private = start(desk)
            errors = []
            for width in [360, 1440]:
                page = browser.new_page(
                    viewport=dict(width=width, height=900), reduced_motion="reduce"
                )
                page.set_default_timeout(6000)
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.on("dialog", lambda dialog: dialog.accept())
                guest(page, public)
                print(f"Browser class passed at {width}px", flush=True)
                if width == 360:
                    protected(page, private, teacher)
                    print("Teacher → Student → Guardian passed", flush=True)
                page.close()
            assert not errors, errors
            browser.close()
            desk.shutdown()
            if not os.getenv("HALIM_PREVIEW"):
                site.shutdown()


if __name__ == "__main__":
    run()

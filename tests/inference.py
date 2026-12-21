"""Opt-in real inference through the interface. Never uses saved learner data."""

import functools
import http.server
import os
import pathlib
import re
import sys
import threading

from playwright.sync_api import expect, sync_playwright

root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from desk import create_server

handler = functools.partial(
    http.server.SimpleHTTPRequestHandler, directory=str(root / "web")
)
with (
    http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as static,
    create_server(lambda _: {"students": []}, 0) as local,
    sync_playwright() as playwright,
):
    browser = playwright.chromium.launch(executable_path=os.getenv("HALIM_CHROMIUM"))
    page = browser.new_page()
    page.on("console", lambda x: print(x.type, x.text[:220], flush=True))
    page.on(
        "requestfailed",
        lambda r: print(r.url.split("?")[0][:125], r.failure, flush=True),
    )
    for site in (static, local):
        threading.Thread(target=site.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{site.server_port}/"
        if site is static and os.getenv("HALIM_PREVIEW"):
            url = os.environ["HALIM_PREVIEW"]
        page.goto(url + "#tutor")
        page.select_option("#provider", "device")
        page.click("#enable")
        page.wait_for_function(
            "!document.querySelector('#stop') || document.querySelector('#stop').hidden",
            timeout=380000,
        )
        print(url, page.inner_text("#ai-status"), flush=True)
        expect(page.locator("#ai-status")).to_contain_text("ready")
        page.evaluate("""() => {
            window.streamed = false;
            new MutationObserver(() => {
                if (document.querySelector('#stream')?.textContent) window.streamed = true;
            }).observe(document.querySelector('#stream'), {childList: true, subtree:true});
        }""")
        page.fill(
            "#question", "What is the SI unit of force? Give its name and symbol."
        )
        page.click("#ask button[type=submit]")
        reply = page.locator(".bubble.assistant")
        expect(reply).to_contain_text("Qwen", timeout=180000)
        print("Model response", reply.inner_text()[:740], flush=True)
        expect(reply).to_contain_text(re.compile("newton", re.I))
        assert page.evaluate("window.streamed")
        page.click("[data-act=clear]")
        expect(reply).to_have_count(0)
        site.shutdown()
    browser.close()

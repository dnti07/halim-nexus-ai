"""Real model smoke test. No account, external prompt service or learner data."""
import functools
import http.server
import pathlib
import threading

from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parents[1] / 'web'
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as site, sync_playwright() as playwright:
    threading.Thread(target=site.serve_forever, daemon=True).start()
    browser = playwright.chromium.launch()
    page = browser.new_page()
    page.on('console', lambda x: print(x.type, x.text[:260], flush=True))
    page.on('requestfailed', lambda r: print(r.url.split('?')[0][:125], r.failure, flush=True))
    page.goto(f'http://127.0.0.1:{site.server_port}/')
    page.evaluate("""() => {
      window.probe = new Worker('brain.js', {type:'module'});
      window.chunks = '';
      probe.onerror = e => {console.error(e.message); window.result = {kind:'failed'}};
      probe.onmessage = ({data}) => {
        if(data.kind==='delta') window.chunks+=data.text;
        if(['answer','failed'].includes(data.kind)) window.result=data
      };
      probe.postMessage({question:'What is the SI unit of force? Give its name and symbol.',history:[],note:'Force is measured in newtons (N).'})
    }""")
    page.wait_for_function("window.result !== undefined", timeout=360000)
    reply = page.evaluate('window.result')
    print('Model response', reply, flush=True)
    assert reply['kind']=='answer' and 'newton' in reply['text'].lower()
    assert page.evaluate('window.chunks.length') > 0
    browser.close()
    site.shutdown()

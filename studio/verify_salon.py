"""Exercise each offline replay in a portrait phone viewport."""

import sys
from pathlib import Path

from .film import browser, sync_playwright


def verify(url):
    with sync_playwright() as pw:
        p = browser(pw, url, 390, 844, film=False)
        p.context.set_offline(True)
        errors = []
        p.on("pageerror", lambda error: errors.append(str(error)))
        p.set_default_timeout(90000)
        p.wait_for_function("document.getElementById('label').textContent==='Finished oil'")
        assert p.evaluate("document.body.scrollWidth<=innerWidth")
        p.click("#back")
        p.wait_for_function("document.getElementById('label').textContent==='Travel'")
        p.select_option("#speed", "clock")
        p.click("#run")
        p.wait_for_function("Number(document.getElementById('seek').value)>.001")
        p.click("#run")
        p.click("#grip")
        assert p.locator("#grip").get_attribute("aria-pressed") == "true"
        p.locator("#seek").evaluate("s=>{s.value=5.65;s.dispatchEvent(new Event('input'))}")
        p.wait_for_function("document.getElementById('label').textContent==='flat'")
        p.click("#texture")
        p.click("#home")
        p.locator("#seek").evaluate("s=>{s.value=s.max;s.dispatchEvent(new Event('input'))}")
        p.wait_for_function("document.getElementById('label').textContent==='Finished oil'")
        assert not errors, errors
        print(url.name, p.locator("#count").inner_text(), flush=True)
        p.context.browser.close()


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        verify(Path(arg))

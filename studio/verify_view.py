"""Check the standalone studio offline at phone size and after resizing."""

import sys

from playwright.sync_api import sync_playwright

from .film import browser


def verify(url):
    with sync_playwright() as pw:
        p = browser(pw, url, 390, 844, film=False)
        errors = []
        p.on("pageerror", lambda error: errors.append(str(error)))
        p.context.set_offline(True)
        p.wait_for_function("document.getElementById('label').textContent==='Finished oil'")
        p.click("#grip")
        p.wait_for_function("document.getElementById('label').textContent==='liner'")
        assert p.locator("#grip").get_attribute("aria-pressed") == "true"
        p.click("#run")
        p.wait_for_function("Number(document.getElementById('seek').value)>695.54")
        p.click("#run")
        p.click("#home")
        assert p.locator("#grip").get_attribute("aria-pressed") == "false"
        p.click("#back")
        p.wait_for_function("document.getElementById('label').textContent==='knife'")
        assert p.locator("#count").inner_text() == "Palette"
        p.select_option("#speed", ".6")
        p.click("#run")
        p.wait_for_function("Number(document.getElementById('seek').value)>-5.86")
        p.click("#run")
        p.click("#texture")
        assert p.locator("#texture").get_attribute("aria-pressed") == "true"
        for v, expected in [(-2.5, "wipe"), (0, "liner"), (17.4, "flat"), (672.2, "liner")]:
            p.locator("#seek").evaluate("(s,x)=>{s.value=x;s.dispatchEvent(new Event('input'))}", v)
            p.wait_for_function("x=>document.getElementById('label').textContent===x", arg=expected)
        assert p.evaluate("document.body.scrollWidth<=innerWidth")
        p.mouse.move(180, 393)
        p.mouse.down()
        p.mouse.move(257, 385, steps=5)
        p.mouse.up()
        p.mouse.wheel(0, -211)
        p.set_viewport_size({"width": 1024, "height": 725})
        p.click("#home")
        p.locator("#seek").evaluate("s=>{s.value=s.max;s.dispatchEvent(new Event('input'))}")
        p.wait_for_function("document.getElementById('label').textContent==='Finished oil'")
        assert not errors, errors
        print("Viewer OK", p.locator("#count").inner_text())
        p.context.browser.close()


if __name__ == "__main__":
    verify(sys.argv[1])

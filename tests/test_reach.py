"""Offline checks on the actual example, including the print palette."""
import os
from pathlib import Path
import re
import unittest

from broots.look import CSS
from ci.demo import plain


def luminance(color):
    def channel(value):
        v = int(value, 16) / 255
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4

    return sum(channel(pair) * weight for pair, weight in
               zip(re.findall(r"..", color), (.2126, .7152, .0722)))


class ReachTest(unittest.TestCase):
    def test_reading_surfaces(self):
        colors = dict(re.findall(r"--([a-z]+):#([0-9a-f]{6})", CSS))
        for surface in ("paper", "card", "memory", "ffffff"):
            for ink in ("ink", "warm", "soft", "accent"):
                ratio = (luminance(colors.get(surface, surface)) + .05) / (luminance(colors[ink]) + .05)
                self.assertGreaterEqual(ratio, 4.5, (ink, surface))
        for ink in ("d9cfbb", "f6efe2", "ffffff"):
            self.assertGreaterEqual((luminance(ink) + .05) / (luminance(colors["deep"]) + .05), 4.5)

    def test_generated_book(self):
        page = plain()
        self.assertEqual(page.count("<h1>"), 1)
        for part in ('<html lang="en"', '<main>', '<nav>', 'Picture without a description',
                     "aria-current", 'target.focus(', ':focus-visible{outline:', 'font:1.125rem/',
                     'nav .in{display:flex', 'minmax(min(100%,16rem),1fr)'):
            self.assertIn(part, page, part)
        for label in ("W.sections||", "W.picture||", "W.document||", "'aria-label',title.textContent"):
            self.assertIn(label, page)
        self.assertRegex(CSS, r'nav [.]in[{][^}]*flex-wrap:wrap')
        self.assertNotRegex(page, r'tabindex="[1-9]')
        picker = page.split('<select id="centre">', 1)[1].split('</select>', 1)[0]
        choices = re.findall(r'<option value="([^"]+)">([^<]+)</option>', picker)
        self.assertTrue(choices)
        for pid, name in choices:
            self.assertIn(f'data-fan="{pid}" tabindex="0" role="group" aria-label="Ancestors of {name}"', page)
            self.assertIn(f'href="#p-{pid}" class="centre" aria-label="{name}', page)
        parts = re.findall(r'<a [^>]*class="part(?: open)?"[^>]*>', page)
        self.assertTrue(parts)
        for link in parts:
            self.assertRegex(link, r'aria-label="[^"]+"')

    @unittest.skipUnless(os.environ.get("BROOTS_BROWSER_TEST"), "optional local browser check")
    def test_browser(self):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as runner:
            browser = runner.chromium.launch()
            page = browser.new_page(viewport={"width": 1150, "height": 800})
            page.set_content(plain())
            print("Chromium", browser.version)
            if os.environ.get("BROOTS_SCREENSHOT"):
                path = Path(os.environ["BROOTS_SCREENSHOT"])
                with path.open("xb") as output:
                    output.write(page.screenshot())
            current = page.locator('nav a[aria-current="page"]')
            self.assertEqual(current.get_attribute("href"), "#contents")
            page.keyboard.press("Tab")
            self.assertEqual(page.locator(":focus").get_attribute("href"), "#contents")
            page.evaluate("location.hash='figures'")
            page.wait_for_selector("#figures:focus")
            self.assertEqual(current.get_attribute("href"), "#contents")
            page.locator("a.cover[data-bg]").first.press("Enter")
            page.wait_for_selector("section.chapter.on")
            self.assertEqual(page.locator("section.on:focus").count(), 1)
            self.assertEqual(current.count(), 0)
            page.locator('section.on a[href^="#d-"]').first.press("Enter")
            page.wait_for_selector("dialog[open]")
            page.keyboard.press("Escape")
            self.assertEqual(page.locator("dialog[open]").count(), 0)
            page.locator('nav a[href="#map"]').press("Enter")
            page.wait_for_selector("#map.on")
            play = page.locator("#play")
            year = page.locator("#until")
            play.press("Space")
            self.assertEqual(play.inner_text(), "Pause")
            play.press("Space")
            self.assertEqual(play.inner_text(), "Play")
            stopped = year.input_value()
            page.wait_for_timeout(250)
            self.assertEqual(year.input_value(), stopped)
            play.press("Enter")
            self.assertGreaterEqual(int(year.input_value()), int(stopped))
            page.locator('nav a[href="#contents"]').press("Enter")
            page.wait_for_selector("#contents.on")
            self.assertEqual(play.text_content(), "Play")
            page.set_viewport_size({"width": 320, "height": 740})
            page.add_style_tag(content="html{font-size:200%}")
            tabs = page.locator("nav a").evaluate_all("nodes => nodes.map(n=>n.hash.slice(1))")
            # The people page has its anchor on the heading.
            keys = page.locator("section").evaluate_all("nodes => nodes.map(n=>n.id || n.querySelector('h2[id]').id)")
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme)
                for key in keys:
                    page.evaluate("id => { location.hash=id }", key)
                    page.wait_for_function("id => document.getElementById(id).closest('section.on')", arg=key)
                    if key in tabs:
                        self.assertEqual(current.get_attribute("href"), "#" + key)
                    else:
                        self.assertEqual(current.count(), 0)
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 320, key)
            browser.close()

import logging
import time

from playwright.sync_api import sync_playwright
from playwright.sync_api._generated import Page

# Real Chrome user-agent to avoid bot detection
_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

# Browser args that hide headless indicators
_STEALTH_ARGS = [
    "--disable-blink-features=AutomationControlled",
    "--no-sandbox",
    "--disable-dev-shm-usage",
]


class BaseDownloader:

    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)

    def _sleep_between_actions(self, seconds: int = 2) -> None:
        time.sleep(seconds)

    def resolve_cookies_popup(self, page: Page, resolve_cookies_selector: str) -> None:
        try:
            page.click(resolve_cookies_selector, timeout=8000)
            page.wait_for_selector(resolve_cookies_selector, state="hidden", timeout=5000)
            self.logger.info(f"Cookies resolved for {page.url}.")
        except Exception:
            self.logger.warning(f"No cookies found for {page.url}. Continuing...")

    def start_navigation(self, url: str, headless: bool = True) -> object:
        class PageContext:
            def __enter__(inner_self):
                self._pw = sync_playwright().start()
                self._browser = self._pw.chromium.launch(
                    headless=headless,
                    args=_STEALTH_ARGS,
                )
                self._context = self._browser.new_context(
                    user_agent=_USER_AGENT,
                    viewport={"width": 1280, "height": 800},
                    locale="en-US",
                )
                # Hide webdriver flag that sites use to detect automation
                self._context.add_init_script(
                    "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
                )
                self._page = self._context.new_page()
                self.logger.info(f"Navigating to {url}...")
                # domcontentloaded is enough — CBOE's "load" event never fires cleanly
                self._page.goto(url, wait_until="domcontentloaded", timeout=90000)
                return self._page

            def __exit__(inner_self, exc_type, exc_val, exc_tb):
                self.logger.warning("Closing playwright context.")
                self._browser.close()
                self._pw.stop()

        return PageContext()

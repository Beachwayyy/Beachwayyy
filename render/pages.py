"""Takes the pictures of the web pages that stand in the water.   python render/pages.py"""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

HERE = Path(__file__).resolve().parent / "pages"
PAGES = {"arc": "https://arc.pe/en", "mamaqay": "https://mamaqay.org", "qr": "https://qrcode.arc.pe"}


async def shoot(browser, name, url):
    page = await (await browser.new_context(viewport=dict(width=1280, height=800), device_scale_factor=2, locale="en-US")).new_page()
    await page.goto(url, wait_until="load"); await page.wait_for_timeout(5000)
    # The robot check is not part of the page's design
    await page.evaluate("document.querySelectorAll('[name=cf-turnstile-response]').forEach(e => { e.closest('div').parentElement.style.visibility = 'hidden' })")
    await page.screenshot(path=HERE / f"{name}.png"); print(name, page.url)


async def main():
    HERE.mkdir(exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-angle=gl", "--enable-gpu", "--ignore-gpu-blocklist"])
        await asyncio.gather(*(shoot(b, *x) for x in PAGES.items())); await b.close()

asyncio.run(main())

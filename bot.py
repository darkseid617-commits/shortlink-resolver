import os
import re
import socket
import ipaddress
from urllib.parse import urlparse

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

from playwright.async_api import async_playwright

TOKEN = os.getenv("BOT_TOKEN")


def safe_url(url):
    try:
        p = urlparse(url)

        if p.scheme not in ("http", "https"):
            return False

        if not p.hostname:
            return False

        if p.username or p.password:
            return False

        addresses = socket.getaddrinfo(
            p.hostname, None
        )

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                return False

        return True

    except Exception:
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔗 ShortLink Resolver V4\n\n"
        "Send a URL to inspect its page."
    )


async def resolve(update: Update, context: ContextTypes.DEFAULT_TYPE):

    url = update.message.text.strip()

    if not safe_url(url):
        await update.message.reply_text("❌ Invalid or unsafe URL.")
        return

    msg = await update.message.reply_text(
        "🔍 V4 is inspecting the page..."
    )

    try:
        async with async_playwright() as p:

            browser = await p.chromium.launch(
                headless=True,
                args=["--no-sandbox"]
            )

            page = await browser.new_page()

            history = []

            page.on(
                "framenavigated",
                lambda frame: history.append(frame.url)
                if frame == page.main_frame else None
            )

            await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            await page.wait_for_timeout(4000)

            title = await page.title()
            current_url = page.url

            buttons = await page.locator(
                "button, input[type=submit], input[type=button]"
            ).evaluate_all("""
                els => els.map(e =>
                    (e.innerText || e.value || '').trim()
                ).filter(Boolean).slice(0, 15)
            """)

            links = await page.locator(
                "a[href]"
            ).evaluate_all("""
                els => els.map(e => ({
                    text: e.innerText.trim(),
                    url: e.href
                })).filter(e =>
                    e.url.startsWith('http')
                ).slice(0, 10)
            """)

            forms = await page.locator(
                "form"
            ).count()

            timers = await page.locator(
                "time, [id*=timer i], [class*=timer i], "
                "[id*=countdown i], [class*=countdown i]"
            ).evaluate_all("""
                els => els.map(e =>
                    e.innerText.trim()
                ).filter(Boolean).slice(0, 5)
            """)

            await browser.close()

        result = (
            "✅ V4 INSPECTION COMPLETE\n\n"
            f"📄 Page: {title[:120]}\n\n"
            f"🔗 Current URL:\n{current_url}\n\n"
            f"🔄 Redirects: {len(history)}\n"
            f"📝 Forms: {forms}\n"
        )

        result += "\n🔘 BUTTONS:\n"

        result += "\n".join(
            f"• {b[:70]}" for b in buttons
        ) or "None detected"

        result += "\n\n⏱️ TIMERS:\n"

        result += "\n".join(
            f"• {t[:70]}" for t in timers
        ) or "None detected"

        result += "\n\n🌐 LINKS:\n"

        for item in links:
            result += (
                f"\n• {item['text'][:50] or 'Link'}\n"
                f"{item['url'][:180]}\n"
            )

        await msg.edit_text(result[:4000])

    except Exception as e:
        await msg.edit_text(
            f"⚠️ Inspection error:\n{str(e)[:250]}"
        )


def main():

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            resolve
        )
    )

    app.run_polling()


if __name__ == "__main__":
    main()

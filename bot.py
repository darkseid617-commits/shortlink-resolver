import os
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

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔗 ShortLink Resolver V3\n\n"
        "Send a shortened URL to inspect it."
    )

async def resolve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        await update.message.reply_text("Invalid URL.")
        return

    msg = await update.message.reply_text("🔍 Inspecting link...")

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

            await page.wait_for_timeout(5000)

            title = await page.title()
            final_url = page.url

            links = await page.locator("a[href]").evaluate_all(
                """elements => elements.map(a => ({
                    text: a.innerText.trim(),
                    url: a.href
                })).filter(a => a.url.startsWith('http'))
                .slice(0, 15)"""
            )

            text_content = (
                await page.locator("body").inner_text()
            ).lower()

            verification_words = [
                "captcha",
                "verify you are human",
                "human verification",
                "complete verification",
                "subscribe to continue"
            ]

            detected = [
                word for word in verification_words
                if word in text_content
            ]

            await browser.close()

        result = (
            "✅ V3 Inspection Complete\n\n"
            f"📄 Page: {title[:150]}\n\n"
            f"🔗 Current URL:\n{final_url}\n\n"
            f"🔄 Redirects recorded: {len(history)}\n"
        )

        if detected:
            result += (
                "\n⚠️ Possible verification detected:\n"
                + ", ".join(detected)
            )

        if links:
            result += "\n\n🌐 Publicly accessible links:\n"

            for item in links:
                result += (
                    f"\n• {item['text'][:50] or 'Link'}\n"
                    f"{item['url'][:250]}\n"
                )

        await msg.edit_text(result[:4000])

    except Exception as e:
        await msg.edit_text(
            f"⚠️ Inspection failed:\n{str(e)[:300]}"
        )

def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, resolve)
    )

    app.run_polling()

if __name__ == "__main__":
    main()

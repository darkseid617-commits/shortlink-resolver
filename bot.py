import os
import asyncio
from urllib.parse import urlparse

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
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
        "🔗 ShortLink Resolver V2\n\n"
        "Send me a shortened URL to inspect it."
    )

async def resolve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        await update.message.reply_text("❌ Invalid URL.")
        return

    msg = await update.message.reply_text(
        "🔍 Opening link in cloud browser..."
    )

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=["--no-sandbox"]
            )

            page = await browser.new_page()

            await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            await page.wait_for_timeout(5000)

            final_url = page.url
            title = await page.title()

            await browser.close()

        await msg.edit_text(
            f"✅ Inspection complete\n\n"
            f"Page: {title}\n\n"
            f"Current URL:\n{final_url}\n\n"
            "If verification is required, complete it manually."
        )

    except Exception as e:
        await msg.edit_text(
            f"⚠️ Unable to inspect link.\n{str(e)[:300]}"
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

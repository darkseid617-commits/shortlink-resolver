import os
import httpx
from bs4 import BeautifulSoup
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to ShortLink Resolver!\n\n"
        "Send me a shortened URL to inspect it."
    )

async def resolve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    if not url.startswith(("http://", "https://")):
        await update.message.reply_text("Please send a valid HTTP/HTTPS link.")
        return

    await update.message.reply_text("🔍 Inspecting your link...")

    try:
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=20,
            headers={"User-Agent": "Mozilla/5.0"}
        ) as client:
            response = await client.get(url)

        soup = BeautifulSoup(response.text, "html.parser")

        result = str(response.url)

        await update.message.reply_text(
            f"✅ Inspection complete!\n\n"
            f"Destination:\n{result}"
        )

    except Exception:
        await update.message.reply_text(
            "Unable to inspect this link. It may require manual verification."
        )

def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, resolve))

    app.run_polling()

if __name__ == "__main__":
    main()

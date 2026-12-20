import os
from urllib.parse import urlparse

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("BOT_TOKEN")

sessions = {}


def valid_url(url):
    try:
        p = urlparse(url)
        return (
            p.scheme in ("http", "https")
            and bool(p.hostname)
            and not p.username
            and not p.password
        )
    except Exception:
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔗 ShortLink Resolver V5\n\n"
        "Send me your detected destination URL."
    )


async def receive_link(update: Update, context: ContextTypes.DEFAULT_TYPE):

    url = update.message.text.strip()

    if not valid_url(url):
        await update.message.reply_text("❌ Invalid URL.")
        return

    chat_id = update.effective_chat.id

    sessions[chat_id] = {
        "url": url,
        "waiting": False
    }

    keyboard = [
        [
            InlineKeyboardButton(
                "🌐 Open Page",
                url=url
            )
        ],
        [
            InlineKeyboardButton(
                "✅ Verification Completed",
                callback_data="completed"
            )
        ]
    ]

    await update.message.reply_text(
        "🔗 Link saved!\n\n"
        f"Current page:\n{url}\n\n"
        "Open the page and complete any required "
        "verification yourself.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def completed(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    chat_id = query.message.chat_id

    if chat_id not in sessions:
        await query.message.reply_text("No active link session.")
        return

    sessions[chat_id]["waiting"] = True

    await query.message.reply_text(
        "✅ Great!\n\n"
        "Send me the resulting URL from your browser."
    )


async def final_url(update: Update, context: ContextTypes.DEFAULT_TYPE):

    chat_id = update.effective_chat.id

    if chat_id not in sessions:
        await update.message.reply_text(
            "Send a link first."
        )
        return

    if not sessions[chat_id]["waiting"]:
        await update.message.reply_text(
            "First open your page and press Verification Completed."
        )
        return

    url = update.message.text.strip()

    if not valid_url(url):
        await update.message.reply_text(
            "❌ Please send a valid HTTP/HTTPS URL."
        )
        return

    sessions[chat_id]["url"] = url
    sessions[chat_id]["waiting"] = False

    await update.message.reply_text(
        "🎉 URL received!\n\n"
        f"🔗 Final URL:\n{url}\n\n"
        "This confirms the URL format, not that "
        "the destination is accessible."
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):

    sessions.pop(update.effective_chat.id, None)

    await update.message.reply_text(
        "Session cleared."
    )


def main():

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))

    app.add_handler(
        CallbackQueryHandler(
            completed,
            pattern="^completed$"
        )
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            receive_link
        )
    )

    # Replace the text handler with a state-aware handler
    app.handlers[0] = app.handlers[0]

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            final_url
        ),
        group=1
    )

    app.run_polling()


if __name__ == "__main__":
    

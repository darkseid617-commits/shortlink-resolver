import os
import logging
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

# CONFIGURATION

TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)

sessions = {}


# URL VALIDATION

def valid_url(url):
    try:
        parsed = urlparse(url)

        return (
            parsed.scheme in ("http", "https")
            and bool(parsed.hostname)
            and not parsed.username
            and not parsed.password
        )

    except Exception:
        return False


# START

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "🔗 SHORTLINK RESOLVER V5\n\n"
        "Welcome!\n\n"
        "Send me a shortened URL to inspect."
    )


# CANCEL

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):

    sessions.pop(update.effective_user.id, None)

    await update.message.reply_text(
        "❌ Session cancelled."
    )


# RECEIVE LINK

async def receive_link(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id
    url = update.message.text.strip()

    if not valid_url(url):

        await update.message.reply_text(
            "❌ Invalid URL.\n"
            "Send a valid HTTP or HTTPS link."
        )
        return

    sessions[user_id] = {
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
        ],
        [
            InlineKeyboardButton(
                "❌ Cancel",
                callback_data="cancel"
            )
        ]
    ]

    await update.message.reply_text(
        "✅ LINK SAVED\n\n"
        f"🔗 Current URL:\n{url}\n\n"
        "Open the page and complete any required "
        "verification normally.\n\n"
        "Return here when finished.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True
    )


# VERIFICATION COMPLETED

async def completed(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query

    await query.answer()

    user_id = query.from_user.id

    if user_id not in sessions:

        await query.message.reply_text(
            "No active session. Send a URL first."
        )
        return

    sessions[user_id]["waiting"] = True

    await query.message.reply_text(
        "✅ Verification marked as completed.\n\n"
        "Send the resulting URL from your browser."
    )


# FINAL URL

async def final_url(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id
    url = update.message.text.strip()

    if user_id not in sessions:

        await update.message.reply_text(
            "Send a URL first using /start."
        )
        return

    if not sessions[user_id]["waiting"]:

        await update.message.reply_text(
            "First open the saved page and press "
            "'Verification Completed'."
        )
        return

    if not valid_url(url):

        await update.message.reply_text(
            "❌ Invalid URL."
        )
        return

    sessions[user_id]["url"] = url
    sessions[user_id]["waiting"] = False

    keyboard = [
        [
            InlineKeyboardButton(
                "🔗 Open Final URL",
                url=url
            )
        ]
    ]

    await update.message.reply_text(
        "🎉 FINAL URL RECEIVED!\n\n"
        f"🔗 {url}\n\n"
        "URL format validated successfully.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True
    )


# MESSAGE ROUTER

async def route(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    if (
        user_id in sessions
        and sessions[user_id]["waiting"]
    ):

        await final_url(update, context)

    else:

        await receive_link(update, context)


# BUTTON HANDLER

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query

    if query.data == "completed":

        await completed(update, context)

    elif query.data == "cancel":

        await query.answer()

        sessions.pop(query.from_user.id, None)

        await query.message.reply_text(
            "❌ Session cancelled."
        )


# ERROR HANDLER

async def error_handler(update, context):

    logger.error(
        "Telegram error: %s",
        context.error
    )


# MAIN

def main():

    if not TOKEN:

        raise RuntimeError(
            "BOT_TOKEN environment variable is missing."
        )

    app = Application.builder().token(TOKEN).build()

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        CommandHandler("cancel", cancel)
    )

    app.add_handler(
        CallbackQueryHandler(button_handler)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            route
        )
    )

    app.add_error_handler(error_handler)

    logger.info(
        "ShortLink Resolver V5 starting..."
    )

    app.run_polling(
        drop_pending_updates=True
    )


if __name__ == "__main__":

    main()



import os
import logging

from anthropic import AsyncAnthropic
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# ---------------- CONFIGURATION ----------------

TOKEN = os.getenv("TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OWNER_CHAT_ID = os.getenv("OWNER_CHAT_ID")

OWNER_CHAT_ID = int(OWNER_CHAT_ID) if OWNER_CHAT_ID else None

MODEL = "claude-sonnet-4-6"

client = (
    AsyncAnthropic(api_key=ANTHROPIC_API_KEY)
    if ANTHROPIC_API_KEY else None
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)

# ---------------- PAYMENT INFORMATION ----------------

PAYMENT_INFO = """
💳 የክፍያ መረጃ

ከሚከተሉት አንዱን ይምረጡ፦

🏦 1. ኢትዮጵያ ንግድ ባንክ (CBE)
Account: 1000025033713

🏦 2. አዋሽ ባንክ
Account: 01320700443800

📱 3. ቴሌብር
Phone: 0912202337

📸 ክፍያውን ከፈጸሙ በኋላ
የክፍያ ማረጋገጫ Screenshot
ወደዚህ Bot ይላኩ።

አስተዳዳሪው ክፍያውን ካረጋገጠ
የማረጋገጫ መልዕክት ይደርስዎታል።

🙏 እናመሰግናለን!
Dawit Wendwse
"""

# ---------------- MAIN MENU ----------------

def main_menu():
    keyboard = [
        [
            InlineKeyboardButton(
                "💳 የክፍያ መረጃ",
                callback_data="payment"
            )
        ],
        [
            InlineKeyboardButton(
                "📸 የክፍያ ደረሰኝ ላክ",
                callback_data="receipt"
            )
        ],
        [
            InlineKeyboardButton(
                "🤖 AI Chat",
                callback_data="ai"
            )
        ],
        [
            InlineKeyboardButton(
                "ℹ️ Help",
                callback_data="help"
            )
        ]
    ]

    return InlineKeyboardMarkup(keyboard)


# ---------------- START COMMAND ----------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    message = f"""
👋 ሰላም {user.first_name}!

ወደ Dawit Wendwse Telegram Bot
በደህና መጡ።

እዚህ የሚከተሉትን ማግኘት ይችላሉ፦

🤖 AI Chat
💳 የክፍያ መረጃ
📸 የክፍያ ማረጋገጫ
💬 የደንበኛ እርዳታ

ከታች ያለውን ይምረጡ።
"""

    await update.message.reply_text(
        message,
        reply_markup=main_menu()
    )


# ---------------- PAYMENT COMMAND ----------------

async def payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(PAYMENT_INFO)


# ---------------- USER ID ----------------

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Your Telegram ID: {update.effective_user.id}"
    )


# ---------------- HELP ----------------

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        """
📌 የአጠቃቀም መመሪያ

/start - ዋና ምናሌ
/payment - የክፍያ መረጃ
/myid - Telegram ID
/help - እገዛ

ለAI ጥያቄዎችዎን በቀጥታ ይጻፉ።
"""
    )


# ---------------- BUTTON HANDLER ----------------

async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    if query.data == "payment":
        await query.message.reply_text(PAYMENT_INFO)

    elif query.data == "receipt":
        await query.message.reply_text(
            "📸 እባክዎ የክፍያ ደረሰኝ Screenshot እዚህ ይላኩ።"
        )

    elif query.data == "ai":
        await query.message.reply_text(
            "🤖 ጥያቄዎን በአማርኛ ወይም English ይጻፉ።"
        )

    elif query.data == "help":
        await query.message.reply_text(
            "ለእገዛ /help ይጻፉ።"
        )


# ---------------- RECEIVE PAYMENT RECEIPT ----------------

async def receive_receipt(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user = update.effective_user
    photo = update.message.photo[-1]

    if not OWNER_CHAT_ID:
        await update.message.reply_text(
            "ይቅርታ። የአስተዳዳሪ መለያ ገና አልተዋቀረም።"
        )
        return

    username = f"@{user.username}" if user.username else "No username"
    caption = update.message.caption or "No caption"

    admin_message = f"""
📥 NEW PAYMENT RECEIPT

👤 Name: {user.full_name}
🆔 User ID: {user.id}
📱 Username: {username}

📝 User note:
{caption}

የክፍያውን መረጃ በባንክ ያረጋግጡ።
"""

    await context.bot.send_photo(
        chat_id=OWNER_CHAT_ID,
        photo=photo.file_id,
        caption=admin_message
    )

    await update.message.reply_text(
        "✅ የክፍያ ማረጋገጫዎ ተቀብሏል።\n"
        "አስተዳዳሪው ከገመገመው በኋላ ምላሽ ይደርስዎታል።"
    )


# ---------------- ADMIN SECURITY ----------------

def is_admin(update: Update):
    return (
        OWNER_CHAT_ID is not None
        and update.effective_chat is not None
        and update.effective_chat.id == OWNER_CHAT_ID
    )


# ---------------- CONFIRM PAYMENT ----------------

async def confirm_payment(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not is_admin(update):
        await update.message.reply_text("⛔ Access denied.")
        return

    if not context.args:
        await update.message.reply_text(
            "Usage: /confirm USER_ID [TICKET]"
        )
        return

    try:
        user_id = int(context.args[0])
        ticket = " ".join(context.args[1:]) or "N/A"

        await context.bot.send_message(
            chat_id=user_id,
            text=(
                "✅ ክፍያዎ በአስተዳዳሪው ተረጋግጧል።\n"
                f"Reference: {ticket}\n"
                "እናመሰግናለን!"
            )
        )

        await update.message.reply_text(
            "✅ Payment confirmation sent."
        )

    except ValueError:
        await update.message.reply_text("Invalid USER_ID.")

    except Exception:
        logger.exception("Confirmation failed")
        await update.message.reply_text(
            "Could not send confirmation."
        )


# ---------------- REJECT PAYMENT ----------------

async def reject_payment(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not is_admin(update):
        await update.message.reply_text("⛔ Access denied.")
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /reject USER_ID REASON"
        )
        return

    try:
        user_id = int(context.args[0])
        reason = " ".join(context.args[1:])

        await context.bot.send_message(
            chat_id=user_id,
            text=f"❌ ክፍያዎ አልተረጋገጠም።\nምክንያት: {reason}"
        )

        await update.message.reply_text(
            "Rejection message sent."
        )

    except ValueError:
        await update.message.reply_text("Invalid USER_ID.")

    except Exception:
        logger.exception("Rejection failed")
        await update.message.reply_text(
            "Could not send rejection."
        )


# ---------------- ADMIN REPLY ----------------

async def admin_reply(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not is_admin(update):
        await update.message.reply_text("⛔ Access denied.")
        return

    parts = update.message.text.split(maxsplit=2)

    if len(parts) < 3:
        await update.message.reply_text(
            "Usage: /reply USER_ID MESSAGE"
        )
        return

    try:
        user_id = int(parts[1])
        message = parts[2]

        await context.bot.send_message(
            chat_id=user_id,
            text=f"📩 የአስተዳዳሪ መልዕክት:\n\n{message}"
        )

        await update.message.reply_text("Message sent.")

    except ValueError:
        await update.message.reply_text("Invalid USER_ID.")

    except Exception:
        logger.exception("Admin reply failed")
        await update.message.reply_text("Message could not be sent.")


# ---------------- ADMIN HELP ----------------

async def admin_help(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not is_admin(update):
        await update.message.reply_text("⛔ Access denied.")
        return

    await update.message.reply_text(
        """
🔐 ADMIN COMMANDS

/confirm USER_ID TICKET
/reject USER_ID REASON
/reply USER_ID MESSAGE
/myid

የክፍያ Screenshot ወደዚህ መለያ ይመጣል።
ክፍያን በባንክ ካረጋገጡ በኋላ ብቻ Confirm ያድርጉ።
"""
    )


# ---------------- AI CHAT ----------------

async def ai_chat(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user_text = update.message.text

    if not client:
        await update.message.reply_text(
            "🤖 AI service ገና አልተዋቀረም።"
        )
        return

    await update.message.chat.send_action("typing")

    try:
        response = await client.messages.create(
            model=MODEL,
            max_tokens=800,
            system=(
                "You are Dawit Wendwse Bot. "
                "Help users politely in Amharic and English. "
                "Answer clearly and accurately. "
                "Do not claim that a payment is verified. "
                "Only the administrator can confirm payments."
            ),
            messages=[
                {
                    "role": "user",
                    "content": user_text
                }
            ]
        )

        answer = "\n".join(
            block.text
            for block in response.content
            if getattr(block, "type", None) == "text"
        )

        if answer:
            # Telegram messages have a length limit.
            for i in range(0, len(answer), 4000):
                await update.message.reply_text(answer[i:i + 4000])
        else:
            await update.message.reply_text(
                "AI did not return a text response."
            )

    except Exception:
        logger.exception("AI request failed")
        await update.message.reply_text(
            "ይቅርታ። AI አገልግሎቱ ላይ ችግር ተፈጥሯል።"
        )


# ---------------- ERROR HANDLER ----------------

async def error_handler(
    update: object,
    context: ContextTypes.DEFAULT_TYPE
):
    logger.error(
        "An error occurred",
        exc_info=context.error
    )


# ---------------- RUN BOT ----------------

def main():
    if not TOKEN:
        raise RuntimeError(
            "TELEGRAM_TOKEN environment variable is missing."
        )

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("payment", payment))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("help", help_command))

    app.add_handler(CommandHandler("confirm", confirm_payment))
    app.add_handler(CommandHandler("reject", reject_payment))
    app.add_handler(CommandHandler("reply", admin_reply))
    app.add_handler(CommandHandler("admin", admin_help))

    app.add_handler(
        CallbackQueryHandler(button_handler)
    )

    app.add_handler(
        MessageHandler(
            filters.PHOTO & ~filters.COMMAND,
            receive_receipt
        )
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            ai_chat
        )
    )

    app.add_error_handler(error_handler)

    logger.info("Dawit Wendwse Bot is starting...")
    app.run_polling()


if __name__ == "__main__":
    main()

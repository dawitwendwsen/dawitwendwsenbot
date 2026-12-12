
import os
import logging

from google import genai
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# Logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Configuration
TOKEN = os.getenv("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

MODEL = "gemini-3.8-flash"

if not TOKEN:
    raise RuntimeError("TELEGRAM_TOKEN is missing")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing")

client = genai.Client(api_key=GEMINI_API_KEY)


# Start command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = (
        "👋 ሰላም! እንኳን ወደ Dawit Wendwsenbot በደህና መጡ!\n\n"
        "🤖 እኔ AI Assistant ነኝ።\n"
        "በአማርኛ ወይም በEnglish ጥያቄ ጠይቁኝ።\n\n"
        "ለመጀመር ጥያቄዎን ይላኩ።"
    )
    await update.message.reply_text(message)


# Help command
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = (
        "📚 Dawit Wendwsenbot Help\n\n"
        "/start - ቦቱን ለመጀመር\n"
        "/help - እገዛ ለማግኘት\n\n"
        "ጥያቄዎን በቀጥታ ይላኩ። "
        "በአማርኛና በእንግሊዝኛ እመልሳለሁ።"
    )
    await update.message.reply_text(message)


# AI message handler
async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user_message = update.message.text

    if not user_message:
        return

    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action=ChatAction.TYPING,
    )

    prompt = (
        "You are Dawit Wendwsenbot, a helpful AI assistant. "
        "Answer clearly, accurately, and politely. "
        "If the user writes in Amharic, answer in Amharic. "
        "If the user writes in English, answer in English. "
        "You may also understand Afaan Oromo. "
        "Never claim to know something if you are unsure.\n\n"
        f"User message:\n{user_message}"
    )

    try:
        response = await client.aio.models.generate_content(
            model=MODEL,
            contents=prompt,
        )

        answer = response.text

        if not answer:
            answer = "ይቅርታ፣ መልስ ማዘጋጀት አልቻልኩም። እንደገና ይሞክሩ።"

        # Telegram message length limit
        for i in range(0, len(answer), 4000):
            await update.message.reply_text(answer[i:i + 4000])

    except Exception:
        logger.exception("Gemini request failed")
        await update.message.reply_text(
            "ይቅርታ! በAI ግንኙነት ላይ ችግር ተፈጥሯል። "
            "እባክዎ ቆይተው እንደገና ይሞክሩ።"
        )


# Main function
def main():
    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    logger.info("Dawit Wendwsenbot is starting...")
    application.run_polling()


if __name__ == "__main__":
    main()

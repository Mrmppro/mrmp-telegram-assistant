import asyncio
import base64
import functools
import logging
import os
import tempfile

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters

import fa
import ai

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
# httpx logs every Telegram URL, and that URL contains the bot token: keep it quiet
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

MAX_TG_MESSAGE = 4096


async def check_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in fa.ALLOWED_USERS:
        await update.effective_message.reply_text(fa.UNAUTHORIZED_MSG)
        return False
    return True


def guarded(handler):
    """کاربر را بررسی می‌کند و هر خطایی را با پیام فارسی API_ERROR_MSG جواب می‌دهد."""
    @functools.wraps(handler)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await check_user(update, context):
            return
        try:
            await handler(update, context)
        except Exception:
            logger.exception("Handler %s failed", handler.__name__)
            await update.effective_message.reply_text(fa.API_ERROR_MSG)
    return wrapper


def current_mode_text(user_id):
    model = ai.get_model_name(user_id)
    mode = next((m for m, name in fa.MODES.items() if name == model), model)
    return fa.CURRENT_MODE_MSG.format(name=fa.MODE_NAMES.get(mode, mode), mode=mode)


async def send_long(update: Update, text: str):
    for i in range(0, len(text), MAX_TG_MESSAGE):
        await update.effective_message.reply_text(text[i:i + MAX_TG_MESSAGE])


async def answer(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str, image_data=None):
    """متن (و عکس اختیاری) را به مدل می‌دهد و جواب را با خط «جواب از» می‌فرستد."""
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.TYPING)
    reply, route = await asyncio.to_thread(ai.chat_with_ai, update.effective_user.id, text, image_data)
    if not reply:
        await update.effective_message.reply_text(fa.API_ERROR_MSG)
        return
    await send_long(update, f"{reply}\n\n{fa.ROUTE_LINE.format(route=route)}")


@guarded
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        f"{fa.WELCOME_MSG}\n{fa.HELP_MSG}\n{current_mode_text(update.effective_user.id)}"
    )


# /help همان راهنمای /start است
help_command = start


@guarded
async def new_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ai.clear_history(update.effective_user.id)
    await update.effective_message.reply_text(fa.HISTORY_CLEARED_MSG)


def make_mode_handler(mode: str):
    @guarded
    async def set_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
        ai.set_model(update.effective_user.id, fa.MODES[mode])
        await update.effective_message.reply_text(
            fa.MODE_SET_MSG.format(name=fa.MODE_NAMES[mode], mode=mode)
        )
    set_mode.__name__ = f"set_mode_{mode}"
    return set_mode


@guarded
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await answer(update, context, update.effective_message.text)


@guarded
async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    media = message.voice or message.audio
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.TYPING)

    suffix = ".ogg"
    if message.audio and message.audio.file_name and "." in message.audio.file_name:
        suffix = os.path.splitext(message.audio.file_name)[1]

    tg_file = await media.get_file()
    fd, path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    try:
        await tg_file.download_to_drive(path)
        text = await asyncio.to_thread(ai.transcribe_audio, path)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass

    text = (text or "").strip()
    if not text:
        await message.reply_text(fa.EMPTY_TRANSCRIPT_MSG)
        return

    await send_long(update, fa.TRANSCRIPT_MSG.format(text=text))
    await answer(update, context, text)


@guarded
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.TYPING)
    largest = message.photo[-1]  # تلگرام سایزها را از کوچک به بزرگ می‌فرستد
    tg_file = await largest.get_file()
    data = await tg_file.download_as_bytearray()
    image_b64 = base64.b64encode(bytes(data)).decode("ascii")
    await answer(update, context, message.caption or fa.DEFAULT_PHOTO_PROMPT, image_b64)


@guarded
async def image_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt = " ".join(context.args or []).strip()
    if not prompt:
        await update.effective_message.reply_text(fa.IMG_USAGE_MSG)
        return
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.UPLOAD_PHOTO)
    photo = await asyncio.to_thread(ai.generate_image, prompt)  # bytes یا url
    await update.effective_message.reply_photo(photo=photo, caption=prompt[:1024])


@guarded
async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = " ".join(context.args or []).strip()
    if not query:
        await update.effective_message.reply_text(fa.SEARCH_USAGE_MSG)
        return
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.TYPING)
    results = await asyncio.to_thread(ai.search_web, query)
    reply, route = await asyncio.to_thread(ai.answer_from_search, update.effective_user.id, query, results)
    if not reply:
        await update.effective_message.reply_text(fa.API_ERROR_MSG)
        return
    await send_long(update, f"{reply}\n\n{fa.ROUTE_LINE.format(route=route)}")


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """آخرین سد: هر خطای پیش‌بینی‌نشده با پیام فارسی جواب داده می‌شود."""
    logger.error("Unhandled error", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(fa.API_ERROR_MSG)
        except Exception:
            logger.exception("Could not send error message")


def build_app():
    app = ApplicationBuilder().token(fa.TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("new", new_chat))
    for mode in fa.MODES:
        app.add_handler(CommandHandler(mode, make_mode_handler(mode)))
    app.add_handler(CommandHandler("img", image_command))
    app.add_handler(CommandHandler("search", search_command))
    app.add_handler(MessageHandler(filters.VOICE | filters.AUDIO, handle_voice))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
    app.add_error_handler(error_handler)
    return app


if __name__ == '__main__':
    build_app().run_polling()

import asyncio
import logging
import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from telegram import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
    WebAppInfo,
)
from telegram.constants import ChatMemberStatus
from telegram.error import BadRequest, Forbidden, RetryAfter, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID", "@Matematika_online_tayyorlanish")
CHANNEL_URL = os.getenv(
    "CHANNEL_URL",
    "https://t.me/Matematika_online_tayyorlanish",
)
WEBAPP_URL = os.getenv(
    "WEBAPP_URL",
    "https://mockapp-production.up.railway.app",
)
PROMO_URL = os.getenv(
    "PROMO_URL",
    "https://aoxarchitects.lovable.app",
)
PROMO_NAME = os.getenv("PROMO_NAME", "AOX ARCHITECT")
PROMO_TIMEZONE = os.getenv("PROMO_TIMEZONE", "Asia/Tashkent")
DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", str(Path(BASE_DIR) / "subscribers.db"))
)


def normalize_channel_id(value: str) -> str:
    value = value.strip().rstrip("/")
    if "t.me/" in value:
        value = value.rsplit("/", 1)[-1]
    value = value.split("?", 1)[0]
    if value.startswith("-100") or value.startswith("@"):
        return value
    if value:
        return f"@{value}"
    return value


CHANNEL_ID = normalize_channel_id(CHANNEL_ID)

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
# Token loglarda ochiq ko'rinib qolmasligi uchun httpx loglarini cheklaymiz
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


def init_database() -> None:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS subscribers (
                user_id INTEGER PRIMARY KEY,
                chat_id INTEGER NOT NULL,
                subscribed_at TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            )
            """
        )


def add_subscriber(user_id: int, chat_id: int) -> None:
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            """
            INSERT INTO subscribers (user_id, chat_id, subscribed_at, active)
            VALUES (?, ?, ?, 1)
            ON CONFLICT(user_id) DO UPDATE SET
                chat_id = excluded.chat_id,
                active = 1
            """,
            (user_id, chat_id, datetime.now(ZoneInfo(PROMO_TIMEZONE)).isoformat()),
        )


def remove_subscriber(user_id: int) -> None:
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            "UPDATE subscribers SET active = 0 WHERE user_id = ?",
            (user_id,),
        )


def remove_subscriber_by_chat_id(chat_id: int) -> None:
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            "UPDATE subscribers SET active = 0 WHERE chat_id = ?",
            (chat_id,),
        )


def get_active_subscribers() -> list[int]:
    with sqlite3.connect(DATABASE_PATH) as connection:
        rows = connection.execute(
            "SELECT chat_id FROM subscribers WHERE active = 1"
        ).fetchall()
    return [row[0] for row in rows]


async def check_subscription(bot, user_id: int) -> bool | None:
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)

        subscribed_statuses = {
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
        }
        if member.status in subscribed_statuses:
            return True

        if member.status == ChatMemberStatus.RESTRICTED:
            return bool(getattr(member, "is_member", False))

        return False

    except BadRequest as error:
        logger.error(
            "Obunani tekshirish imkonsiz: CHANNEL_ID=%s, xato=%s",
            CHANNEL_ID,
            error,
        )
        return None
    except TelegramError as error:
        logger.error(
            "Obunani tekshirishda Telegram xatolik: CHANNEL_ID=%s, xato=%s",
            CHANNEL_ID,
            error,
        )
        return None


def subscription_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(
                "KANALGA OBUNA BO'LISH",
                url=CHANNEL_URL,
            )
        ],
        [
            InlineKeyboardButton(
                "OBUNA BO'LDIM",
                callback_data="check_subscription",
            )
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def app_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(
                "TEST ZONE'GA KIRISH",
                web_app=WebAppInfo(url=WEBAPP_URL),
            )
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


async def send_access_message(message, bot, user_id: int) -> None:
    if message is None:
        logger.warning("Foydalanuvchiga yuborish uchun xabar topilmadi")
        return

    status = await check_subscription(bot, user_id)

    if status is None:
        await message.reply_text(
            "Obunani tekshirishda xatolik yuz berdi.\n"
            "Keyinroq qayta urinib ko'ring."
        )
        return

    if status:
        await message.reply_text(
            "ASSALOMU ALAYKUM!\n\n"
            "TEST ZONE botiga xush kelibsiz!\n\n"
            "Kanalga obunangiz tasdiqlandi.\n"
            "Endi Mini App xizmatlaridan foydalanishingiz mumkin.",
            reply_markup=app_keyboard(),
        )
        return

    await message.reply_text(
        "TEST ZONE BOTIGA XUSH KELIBSIZ!\n\n"
        "Botdan foydalanish uchun avval kanalimizga obuna bo'ling.\n\n"
        "Matematika Online Tayyorlanish\n\n"
        "Obuna bo'lgach, quyidagi tugmani bosing:",
        reply_markup=subscription_keyboard(),
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None or update.effective_chat is None:
        return

    add_subscriber(update.effective_user.id, update.effective_chat.id)
    await send_access_message(
        update.effective_message,
        context.bot,
        update.effective_user.id,
    )


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None:
        return

    remove_subscriber(update.effective_user.id)
    if update.effective_message is not None:
        await update.effective_message.reply_text(
            "Haftalik reklamalarni olmaslik sozlamasi yoqildi."
        )


async def send_weekly_promotion(context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        f"{PROMO_NAME} bilan professional me'moriy xizmatlar!\n\n"
        f"{PROMO_URL}"
    )

    for chat_id in get_active_subscribers():
        try:
            await context.bot.send_message(chat_id=chat_id, text=text)
            await asyncio.sleep(0.05)  # Telegram spam limitidan saqlanish
        except RetryAfter as error:
            await asyncio.sleep(error.retry_after)
            try:
                await context.bot.send_message(chat_id=chat_id, text=text)
            except TelegramError as retry_err:
                logger.warning(
                    "Qayta urinishda reklama yuborilmadi: chat_id=%s, xato=%s",
                    chat_id,
                    retry_err,
                )
        except Forbidden:
            remove_subscriber_by_chat_id(chat_id)
            logger.warning("Foydalanuvchi botni bloklagan: chat_id=%s", chat_id)
        except TelegramError as error:
            logger.warning("Reklama yuborilmadi: chat_id=%s, xato=%s", chat_id, error)


async def check_button(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    query = update.callback_query
    if query is None:
        return

    status = await check_subscription(context.bot, query.from_user.id)

    if status is None:
        await query.answer(
            "Tekshirishda xatolik yuz berdi.",
            show_alert=True,
        )
        return

    if status:
        await query.answer("Obuna tasdiqlandi!")
        await query.edit_message_text(
            "OBUNA TASDIQLANDI!\n\n"
            "TEST ZONE xizmatlariga xush kelibsiz!\n\n"
            "Quyidagi tugma orqali Mini App'ga kiring.",
            reply_markup=app_keyboard(),
        )
        return

    await query.answer(
        "Siz hali kanalga obuna bo'lmagansiz!",
        show_alert=True,
    )


async def validate_channel(application: Application) -> None:
    me = await application.bot.get_me()
    await application.bot.set_my_commands(
        [
            BotCommand("start", "Botni ishga tushirish"),
            BotCommand("stop", "Haftalik reklamalarni o'chirish"),
        ]
    )
    try:
        member = await application.bot.get_chat_member(
            chat_id=CHANNEL_ID,
            user_id=me.id,
        )
        if member.status not in {
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
        }:
            logger.warning(
                "Bot %s kanalida administrator emas (status=%s). "
                "Obunani tekshirish ishlashi uchun botni admin qiling.",
                CHANNEL_ID,
                member.status,
            )
        else:
            logger.info("Kanal obuna tekshiruvi sozlandi: %s", CHANNEL_ID)
    except TelegramError as error:
        logger.error(
            "Bot kanalni tekshira olmaydi: CHANNEL_ID=%s. "
            "Kanal ID sini tekshiring va botni kanalga administrator qiling. Xato=%s",
            CHANNEL_ID,
            error,
        )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Kutilmagan xatolik yuz berdi: %s", context.error)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN .env faylida mavjud emas!")

    if "replace_with" in BOT_TOKEN or "your_" in BOT_TOKEN:
        raise RuntimeError(
            "Haqiqiy bot tokeni .env ichiga kiritilmagan. "
            "BotFather'dan yangi token oling."
        )

    if not CHANNEL_ID:
        raise RuntimeError("CHANNEL_ID .env faylida mavjud emas!")

    init_database()
    app = Application.builder().token(BOT_TOKEN).post_init(validate_channel).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stop", stop))
    app.add_handler(
        CallbackQueryHandler(
            check_button,
            pattern=r"^check_subscription$",
        )
    )
    app.add_error_handler(error_handler)

    timezone = ZoneInfo(PROMO_TIMEZONE)
    now = datetime.now(timezone)
    days_until_monday = (7 - now.weekday()) % 7
    if days_until_monday == 0 and (
        now.hour > 8 or (now.hour == 8 and now.minute >= 0)
    ):
        days_until_monday = 7
    first_run = now.replace(
        hour=8,
        minute=0,
        second=0,
        microsecond=0,
    ) + timedelta(days=days_until_monday)

    app.job_queue.run_repeating(
        send_weekly_promotion,
        interval=timedelta(days=7),
        first=first_run,
        name="weekly_aox_promotion",
    )

    logger.info("TEST ZONE BOT ISHGA TUSHDI")
    app.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True,
    )


if __name__ == "__main__":
    main()

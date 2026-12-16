import asyncio
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from telegram import Bot
from telegram.error import Forbidden, TelegramError


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)

BOT_TOKEN = os.getenv("BOT_TOKEN")
PROMO_URL = os.getenv("PROMO_URL", "https://aoxarchitects.lovable.app")
DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", str(BASE_DIR / "subscribers.db"))
)


def get_active_subscribers() -> list[int]:
    with sqlite3.connect(DATABASE_PATH) as connection:
        rows = connection.execute(
            "SELECT chat_id FROM subscribers WHERE active = 1"
        ).fetchall()
    return [row[0] for row in rows]


def deactivate_subscriber(chat_id: int) -> None:
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            "UPDATE subscribers SET active = 0 WHERE chat_id = ?",
            (chat_id,),
        )


async def main() -> None:
    if not BOT_TOKEN or "replace_with" in BOT_TOKEN or "your_" in BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN .env ichida haqiqiy qiymatga almashtirilmagan")

    bot = Bot(BOT_TOKEN)
    await bot.initialize()
    try:
        me = await bot.get_me()
        print(f"BOT_OK: @{me.username}")

        chat_ids = get_active_subscribers()
        text = (
            "AOX ARCHITECT\n\n"
            "Zamonaviy arxitektura va dizayn yechimlari.\n\n"
            f"{PROMO_URL}\n\n"
            "Saytimiz bilan tanishing."
        )

        sent = 0
        for chat_id in chat_ids:
            try:
                await bot.send_message(chat_id=chat_id, text=text)
                sent += 1
            except Forbidden:
                deactivate_subscriber(chat_id)
                print(f"INACTIVE_CHAT: {chat_id}")
            except TelegramError as error:
                print(f"SEND_ERROR: chat_id={chat_id}, error={error}")

        print(f"TEST_COMPLETE: sent={sent}, total={len(chat_ids)}")
    finally:
        await bot.shutdown()


if __name__ == "__main__":
    asyncio.run(main())

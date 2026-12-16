import unittest
import sqlite3
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from telegram.constants import ChatMemberStatus

import bot


class CheckSubscriptionTests(unittest.IsolatedAsyncioTestCase):
    async def test_member_is_subscribed(self):
        bot_api = SimpleNamespace(
            get_chat_member=AsyncMock(
                return_value=SimpleNamespace(status=ChatMemberStatus.MEMBER)
            )
        )

        self.assertTrue(await bot.check_subscription(bot_api, 123))

    async def test_non_member_is_not_subscribed(self):
        bot_api = SimpleNamespace(
            get_chat_member=AsyncMock(
                return_value=SimpleNamespace(status=ChatMemberStatus.LEFT)
            )
        )

        self.assertFalse(await bot.check_subscription(bot_api, 123))

    async def test_restricted_member_is_subscribed(self):
        bot_api = SimpleNamespace(
            get_chat_member=AsyncMock(
                return_value=SimpleNamespace(
                    status=ChatMemberStatus.RESTRICTED,
                    is_member=True,
                )
            )
        )

        self.assertTrue(await bot.check_subscription(bot_api, 123))

    async def test_channel_setup_rejects_bot_that_is_not_admin(self):
        bot_api = SimpleNamespace(
            get_me=AsyncMock(return_value=SimpleNamespace(id=1)),
            set_my_commands=AsyncMock(),
            get_chat_member=AsyncMock(
                return_value=SimpleNamespace(status=ChatMemberStatus.MEMBER)
            ),
        )

        with self.assertRaisesRegex(RuntimeError, "administrator"):
            await bot.validate_channel(SimpleNamespace(bot=bot_api))


class KeyboardTests(unittest.TestCase):
    def test_subscription_keyboard_is_created(self):
        keyboard = bot.subscription_keyboard()
        self.assertTrue(keyboard.inline_keyboard)

    def test_app_keyboard_is_created(self):
        keyboard = bot.app_keyboard()
        self.assertTrue(keyboard.inline_keyboard)


class SubscriberDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        bot.DATABASE_PATH = Path(self.temp_dir.name) / "data" / "subscribers.db"
        bot.init_database()

    def tearDown(self):
        bot.DATABASE_PATH = Path(bot.BASE_DIR) / "subscribers.db"
        self.temp_dir.cleanup()

    def test_subscriber_is_added_and_removed(self):
        bot.add_subscriber(123, 123)
        self.assertIn(123, bot.get_active_subscribers())

        bot.remove_subscriber(123)
        self.assertNotIn(123, bot.get_active_subscribers())

    def test_subscriber_can_be_removed_by_chat_id(self):
        bot.add_subscriber(123, -100123)

        bot.remove_subscriber_by_chat_id(-100123)

        self.assertNotIn(-100123, bot.get_active_subscribers())


class PromotionConfigurationTests(unittest.TestCase):
    def test_promo_name_and_url_are_configured(self):
        self.assertEqual(bot.PROMO_NAME, "AOX ARCHITECT")
        self.assertEqual(
            bot.PROMO_URL,
            "https://aoxarchitects.lovable.app",
        )

    def test_channel_id_is_normalized(self):
        self.assertEqual(
            bot.normalize_channel_id("Matematika_online_tayyorlanish"),
            "@Matematika_online_tayyorlanish",
        )
        self.assertEqual(
            bot.normalize_channel_id("https://t.me/Matematika_online_tayyorlanish"),
            "@Matematika_online_tayyorlanish",
        )
        self.assertEqual(
            bot.normalize_channel_id("https://t.me/Matematika_online_tayyorlanish/"),
            "@Matematika_online_tayyorlanish",
        )
        self.assertEqual(
            bot.normalize_channel_id("-1001234567890"),
            "-1001234567890",
        )


if __name__ == "__main__":
    unittest.main()

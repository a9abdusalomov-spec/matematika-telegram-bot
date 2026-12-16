# TEST ZONE Telegram Bot

## Ishga tushirish

1. Virtual muhitni yoqing:

   ```bat
   .venv\Scripts\activate
   ```

2. Kutubxonalarni o'rnating:

   ```bat
   pip install -r requirements.txt
   ```

3. `.env.example` asosida `test_zone_bot\.env` faylini yarating.
4. `test_zone_bot\run_bot.bat` faylini ishga tushiring.

## Muhim sozlamalar

- `BOT_TOKEN`: BotFather bergan yangi token.
- `CHANNEL_ID`: Bot admin bo'lgan kanal identifikatori yoki `@kanal_nomi`.
- `CHANNEL_URL`: Kanal havolasi.
- `WEBAPP_URL`: HTTPS mini app havolasi.

Bot kanal a'zoligini tekshirishi uchun bot kanalga administrator qilib qo'shilgan bo'lishi kerak.

## Haftalik reklama

- Foydalanuvchi `/start` yuborgach, o'z chat identifikatori SQLite bazasiga yoziladi.
- Reklama har dushanba kuni ertalab soat 08:00da `Asia/Tashkent` vaqt bo'yicha barcha faol chatlarga yuboriladi.
- Foydalanuvchi `/stop` yuborsa, reklama ro'yxatdan chiqariladi.
- Reklama havolasi `PROMO_URL` orqali `.env` faylidan sozlanadi.

## Railway'da joylash

1. GitHub'dagi repozitoriyani Railway'da yangi service sifatida ulang.
2. Service uchun start command: `python bot.py`.
3. Railway Variables bo'limida `.env.example` dagi qiymatlarni kiriting.
   `BOT_TOKEN` qiymatini GitHub'ga joylamang.
4. Persistent volume yarating va uni `/data` yo'liga ulang.
5. `DATABASE_PATH` qiymatini `/data/subscribers.db` qilib belgilang.

Railway Free rejasi servisni bir muddat faollik bo'lmasa uxlatishi mumkin.
Shu sababli bepul rejada 24/7 ishlash kafolatlanmaydi.

"""
StarForge Casino — Telegram Bot Backend
Обрабатывает платежи через Telegram Stars и выводы через Gifts

Установка:
  pip install python-telegram-bot==21.0 aiosqlite

Запуск:
  BOT_TOKEN=your_token python bot.py
"""

import os
import logging
import asyncio
import aiosqlite
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    LabeledPrice, WebAppInfo, MenuButtonWebApp
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    PreCheckoutQueryHandler, CallbackQueryHandler,
    ContextTypes, filters
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "8641932641:AAEwTSsGsbMgr9yDdKrufVmx-dKYNiZzH8w")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://yourdomain.com")  # URL вашего Mini App
DB_PATH = "casino.db"

# ═══════════════════ DATABASE ═══════════════════
async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                balance INTEGER DEFAULT 0,
                total_won INTEGER DEFAULT 0,
                total_lost INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                type TEXT,  -- 'deposit', 'withdraw', 'win', 'lose'
                amount INTEGER,
                meta TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

async def get_or_create_user(user_id: int, username: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        )
        user = await cursor.fetchone()
        if not user:
            await db.execute(
                "INSERT INTO users (user_id, username) VALUES (?, ?)",
                (user_id, username)
            )
            await db.commit()
            cursor = await db.execute(
                "SELECT * FROM users WHERE user_id = ?", (user_id,)
            )
            user = await cursor.fetchone()
        return dict(user)

async def update_balance(user_id: int, delta: int, tx_type: str, meta: str = ""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (delta, user_id)
        )
        await db.execute(
            "INSERT INTO transactions (user_id, type, amount, meta) VALUES (?, ?, ?, ?)",
            (user_id, tx_type, abs(delta), meta)
        )
        if delta > 0:
            await db.execute(
                "UPDATE users SET total_won = total_won + ? WHERE user_id = ?",
                (delta, user_id)
            )
        else:
            await db.execute(
                "UPDATE users SET total_lost = total_lost + ? WHERE user_id = ?",
                (abs(delta), user_id)
            )
        await db.commit()

async def get_balance(user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT balance FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        return row[0] if row else 0

# ═══════════════════ STAR PACKAGES ═══════════════════
STAR_PACKAGES = {
    "stars_100":  {"stars": 100,  "price": 100,  "label": "100 ⭐ Стартовый",  "emoji": "⭐"},
    "stars_500":  {"stars": 500,  "price": 499,  "label": "500 ⭐ Фаворит",    "emoji": "🌟"},
    "stars_1000": {"stars": 1000, "price": 990,  "label": "1000 ⭐ Про",       "emoji": "💫"},
    "stars_5000": {"stars": 5000, "price": 4900, "label": "5000 ⭐ Легенда",   "emoji": "🔮"},
}

# Gift catalog for withdrawals
GIFT_CATALOG = {
    "gift_flower": {"name": "Цветок",            "cost": 50,   "emoji": "🌸", "gift_id": "5170233102089322756"},
    "gift_cake":   {"name": "Торт",              "cost": 150,  "emoji": "🎂", "gift_id": "5170144170496491616"},
    "gift_crown":  {"name": "Корона",            "cost": 300,  "emoji": "👑", "gift_id": "5168043875654172773"},
    "gift_trophy": {"name": "Золотой кубок",     "cost": 1000, "emoji": "🏆", "gift_id": "5170192455851376641"},
    "gift_crystal":{"name": "Кристальный шар",  "cost": 5000, "emoji": "🔮", "gift_id": "5170020828584263735"},
}

# ═══════════════════ HANDLERS ═══════════════════

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await get_or_create_user(user.id, user.username)
    balance = await get_balance(user.id)

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "🎮 Открыть StarForge Casino",
            web_app=WebAppInfo(url=WEBAPP_URL)
        )],
        [
            InlineKeyboardButton("💳 Пополнить", callback_data="deposit_menu"),
            InlineKeyboardButton("🎁 Вывести", callback_data="withdraw_menu"),
        ],
        [InlineKeyboardButton("📊 Мой баланс", callback_data="my_balance")],
    ])

    await update.message.reply_text(
        f"⭐ *StarForge Casino*\n\n"
        f"Привет, {user.first_name}! 👋\n\n"
        f"Твой баланс: *{balance} ⭐*\n\n"
        f"🔮 Уникальная механика _Star Forge_ — "
        f"рискуй и кузни свои звёзды в богатство!\n\n"
        f"💳 Пополнение через Telegram Stars\n"
        f"🎁 Вывод через Telegram Gifts",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )

async def my_balance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    user = await get_or_create_user(user_id)
    balance = user['balance']

    await query.message.reply_text(
        f"💎 *Твой кошелёк*\n\n"
        f"Баланс: *{balance} ⭐*\n"
        f"Всего выиграно: *{user['total_won']} ⭐*\n"
        f"Всего проиграно: *{user['total_lost']} ⭐*",
        parse_mode="Markdown"
    )

async def deposit_menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    buttons = []
    for pkg_id, pkg in STAR_PACKAGES.items():
        buttons.append([InlineKeyboardButton(
            f"{pkg['emoji']} {pkg['label']} — {pkg['price']} Stars",
            callback_data=f"buy_{pkg_id}"
        )])
    buttons.append([InlineKeyboardButton("← Назад", callback_data="back_main")])

    await query.message.reply_text(
        "⭐ *Пополнение через Telegram Stars*\n\n"
        "Выбери пакет:\n"
        "_Оплата через встроенную систему Stars Telegram_",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )

async def buy_stars_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    pkg_id = query.data.replace("buy_", "")
    pkg = STAR_PACKAGES.get(pkg_id)
    if not pkg:
        return

    await ctx.bot.send_invoice(
        chat_id=query.from_user.id,
        title=pkg["label"],
        description=f"Пополнение баланса StarForge Casino на {pkg['stars']} ⭐",
        payload=f"deposit_{pkg_id}_{query.from_user.id}",
        currency="XTR",  # Telegram Stars currency code
        prices=[LabeledPrice(label=pkg["label"], amount=pkg["price"])],
        provider_token="",  # Stars не требует provider_token
    )

async def precheckout(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.pre_checkout_query
    # Always approve — validation happens in successful_payment
    await query.answer(ok=True)

async def successful_payment(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    payment = update.message.successful_payment
    payload = payment.invoice_payload  # "deposit_stars_500_123456789"

    parts = payload.split("_")
    if parts[0] == "deposit" and len(parts) >= 4:
        pkg_key = parts[1] + "_" + parts[2]  # "stars_500"
        user_id = int(parts[3])
        pkg = STAR_PACKAGES.get(pkg_key)

        if pkg:
            await update_balance(user_id, pkg["stars"], "deposit", pkg_key)
            balance = await get_balance(user_id)

            await update.message.reply_text(
                f"✅ *Успешное пополнение!*\n\n"
                f"Зачислено: *+{pkg['stars']} ⭐*\n"
                f"Текущий баланс: *{balance} ⭐*\n\n"
                f"Удачи в StarForge! 🔮",
                parse_mode="Markdown"
            )

async def withdraw_menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    balance = await get_balance(user_id)

    buttons = []
    for gift_id, gift in GIFT_CATALOG.items():
        affordable = "✅" if balance >= gift["cost"] else "❌"
        buttons.append([InlineKeyboardButton(
            f"{affordable} {gift['emoji']} {gift['name']} — {gift['cost']} ⭐",
            callback_data=f"withdraw_{gift_id}"
        )])
    buttons.append([InlineKeyboardButton("← Назад", callback_data="back_main")])

    await query.message.reply_text(
        f"🎁 *Вывод через Telegram Gifts*\n\n"
        f"Твой баланс: *{balance} ⭐*\n\n"
        f"Выбери подарок для вывода средств:\n"
        f"_Подарок будет отправлен тебе в Telegram_",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )

async def process_withdraw(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    gift_key = query.data.replace("withdraw_", "")
    gift = GIFT_CATALOG.get(gift_key)

    if not gift:
        return

    balance = await get_balance(user_id)
    if balance < gift["cost"]:
        await query.message.reply_text(
            f"❌ Недостаточно средств!\n"
            f"Нужно: {gift['cost']} ⭐\n"
            f"У тебя: {balance} ⭐"
        )
        return

    # Подтверждение
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Подтвердить", callback_data=f"confirm_withdraw_{gift_key}"),
            InlineKeyboardButton("❌ Отмена", callback_data="withdraw_menu"),
        ]
    ])

    await query.message.reply_text(
        f"🎁 *Подтверди вывод*\n\n"
        f"Подарок: {gift['emoji']} {gift['name']}\n"
        f"Стоимость: {gift['cost']} ⭐\n"
        f"Баланс после: {balance - gift['cost']} ⭐\n\n"
        f"_Подарок будет отправлен тебе в Telegram_",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )

async def confirm_withdraw(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Обрабатываем вывод...")
    user_id = query.from_user.id
    gift_key = query.data.replace("confirm_withdraw_", "")
    gift = GIFT_CATALOG.get(gift_key)

    if not gift:
        return

    balance = await get_balance(user_id)
    if balance < gift["cost"]:
        await query.message.reply_text("❌ Недостаточно средств!")
        return

    # Списываем баланс
    await update_balance(user_id, -gift["cost"], "withdraw", gift_key)

    # Отправляем подарок через Telegram API
    try:
        await ctx.bot.send_gift(
            user_id=user_id,
            gift_id=gift["gift_id"],
            text=f"🎁 Вывод из StarForge Casino!\nСумма: {gift['cost']} ⭐"
        )
        new_balance = await get_balance(user_id)
        await query.message.reply_text(
            f"✅ *Вывод выполнен!*\n\n"
            f"Отправлен подарок: {gift['emoji']} {gift['name']}\n"
            f"Списано: -{gift['cost']} ⭐\n"
            f"Баланс: {new_balance} ⭐",
            parse_mode="Markdown"
        )
    except Exception as e:
        # Возвращаем средства при ошибке
        await update_balance(user_id, gift["cost"], "refund", f"error: {str(e)}")
        logger.error(f"Gift send error: {e}")
        await query.message.reply_text(
            "❌ Ошибка отправки подарка. Средства возвращены.\n"
            "Попробуй ещё раз или обратись в поддержку."
        )

# ═══════════════════ WEBAPP DATA HANDLER ═══════════════════
async def webapp_data(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """
    Принимает данные из Mini App (результаты игр).
    Mini App отправляет: { action, bet, multiplier, result }
    """
    import json
    data = json.loads(update.message.web_app_data.data)
    user_id = update.effective_user.id

    action = data.get("action")
    if action == "game_result":
        bet = data.get("bet", 0)
        multiplier = data.get("multiplier", 1.0)
        result = data.get("result")  # "win" or "lose"
        win_amount = data.get("win_amount", 0)

        if result == "win":
            profit = win_amount - bet
            await update_balance(user_id, profit, "win", f"mult:{multiplier}")
        elif result == "lose":
            await update_balance(user_id, -bet, "lose", f"crash:{multiplier}")

        balance = await get_balance(user_id)
        # Отправляем обновлённый баланс обратно в Mini App
        await ctx.bot.answer_web_app_query(
            web_app_query_id=data.get("query_id"),
            result={"balance": balance}
        )

# ═══════════════════ MAIN ═══════════════════
async def setup_db_and_menu(app):
    await init_db()
    try:
        await app.bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text="🎮 Играть",
                web_app=WebAppInfo(url=WEBAPP_URL)
            )
        )
    except Exception as e:
        logger.warning(f"Could not set menu button: {e}")

def main():
    import sys
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    app = Application.builder().token(BOT_TOKEN).build()

    # Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(my_balance, pattern="^my_balance$"))
    app.add_handler(CallbackQueryHandler(deposit_menu, pattern="^deposit_menu$"))
    app.add_handler(CallbackQueryHandler(buy_stars_handler, pattern="^buy_stars_"))
    app.add_handler(CallbackQueryHandler(withdraw_menu, pattern="^withdraw_menu$"))
    app.add_handler(CallbackQueryHandler(process_withdraw, pattern="^withdraw_gift_"))
    app.add_handler(CallbackQueryHandler(confirm_withdraw, pattern="^confirm_withdraw_"))
    app.add_handler(PreCheckoutQueryHandler(precheckout))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, webapp_data))

    # Init DB and menu button on startup
    app.post_init = setup_db_and_menu

    logger.info("StarForge Casino bot started!")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
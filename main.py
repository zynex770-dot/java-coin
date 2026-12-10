
import os
import sqlite3
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# =========================
# SETTINGS
# =========================

BOT_TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

DB_NAME = "java_coin.db"

LANGUAGES = {
    "ru": "🇷🇺 РУССКИЙ ЯЗЫК",
    "uz": "🇺🇿 ЎЗБЕК ТИЛИ",
    "ky": "🇰🇬 КЫРГЫЗ ТИЛИ",
    "kk": "🇰🇿 ҚАЗАҚ ТІЛІ",
    "en": "🇬🇧 ENGLISH",
}

TEXTS = {
    "ru": {
        "welcome": "Добро пожаловать в JAVA COIN! 🪙",
        "menu": "Главное меню:",
        "profile": "👤 Профиль",
        "balance": "💰 Баланс: {balance} COIN\n🆔 ID: {user_id}",
        "language": "🌍 Выберите язык:",
    },
    "uz": {
        "welcome": "JAVA COIN'га хуш келибсиз! 🪙",
        "menu": "Асосий меню:",
        "profile": "👤 Профиль",
        "balance": "💰 Баланс: {balance} COIN\n🆔 ID: {user_id}",
        "language": "🌍 Тилни танланг:",
    },
    "ky": {
        "welcome": "JAVA COIN'го кош келиңиз! 🪙",
        "menu": "Башкы меню:",
        "profile": "👤 Профиль",
        "balance": "💰 Баланс: {balance} COIN\n🆔 ID: {user_id}",
        "language": "🌍 Тилди тандаңыз:",
    },
    "kk": {
        "welcome": "JAVA COIN-ге қош келдіңіз! 🪙",
        "menu": "Басты мәзір:",
        "profile": "👤 Профиль",
        "balance": "💰 Баланс: {balance} COIN\n🆔 ID: {user_id}",
        "language": "🌍 Тілді таңдаңыз:",
    },
    "en": {
        "welcome": "Welcome to JAVA COIN! 🪙",
        "menu": "Main menu:",
        "profile": "👤 Profile",
        "balance": "💰 Balance: {balance} COIN\n🆔 ID: {user_id}",
        "language": "🌍 Choose your language:",
    },
}

# =========================
# DATABASE
# =========================

def init_db():
    with sqlite3.connect(DB_NAME) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                language TEXT DEFAULT 'ru',
                balance INTEGER DEFAULT 0
            )
        """)
        db.commit()


def save_user(user_id, username, language):
    with sqlite3.connect(DB_NAME) as db:
        db.execute("""
            INSERT INTO users (user_id, username, language)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                language = excluded.language
        """, (user_id, username, language))
        db.commit()


def get_user(user_id):
    with sqlite3.connect(DB_NAME) as db:
        return db.execute(
            "SELECT user_id, language, balance FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()


# =========================
# KEYBOARDS
# =========================

def language_keyboard():
    buttons = [
        [InlineKeyboardButton(name, callback_data=f"lang:{code}")]
        for code, name in LANGUAGES.items()
    ]
    return InlineKeyboardMarkup(buttons)


def main_keyboard(lang):
    t = TEXTS[lang]
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t["profile"], callback_data="profile")]
    ])


# =========================
# BOT HANDLERS
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    existing = get_user(user.id)

    if existing:
        lang = existing[1]
        t = TEXTS[lang]

        await update.message.reply_text(
            f"{t['welcome']}\n\n{t['menu']}",
            reply_markup=main_keyboard(lang)
        )
        return

    await update.message.reply_text(
        "🌍 JAVA COIN\n\nChoose your language / Выберите язык:",
        reply_markup=language_keyboard()
    )


async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user = query.from_user

    if query.data.startswith("lang:"):
        lang = query.data.split(":")[1]

        if lang not in LANGUAGES:
            return

        save_user(user.id, user.username or "", lang)
        t = TEXTS[lang]

        await query.edit_message_text(
            f"{t['welcome']}\n\n{t['menu']}",
            reply_markup=main_keyboard(lang)
        )

    elif query.data == "profile":
        record = get_user(user.id)

        if not record:
            await query.edit_message_text(
                "Please use /start first."
            )
            return

        _, lang, balance = record
        t = TEXTS[lang]

        await query.edit_message_text(
            t["balance"].format(
                balance=balance,
                user_id=user.id
            ),
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(
                    t["language"],
                    callback_data="change_language"
                )]
            ])
        )

    elif query.data == "change_language":
        await query.edit_message_text(
            "🌍 Choose your language:",
            reply_markup=language_keyboard()
        )


# =========================
# FASTAPI SERVER
# =========================

bot_app = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot_app

    init_db()

    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing")

    bot_app = Application.builder().token(BOT_TOKEN).build()

    bot_app.add_handler(CommandHandler("start", start))
    bot_app.add_handler(CallbackQueryHandler(callbacks))

    await bot_app.initialize()
    await bot_app.start()
    await bot_app.updater.start_polling()

    logging.info("JAVA COIN BOT STARTED")

    yield

    await bot_app.updater.stop()
    await bot_app.stop()
    await bot_app.shutdown()


app = FastAPI(
    title="JAVA COIN API",
    lifespan=lifespan
)


@app.get("/")
async def home():
    return {
        "project": "JAVA COIN",
        "status": "online"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}

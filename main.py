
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

BOT_TOKEN = os.getenv("BOT_TOKEN")
DB_NAME = "java_coin.db"

logging.basicConfig(level=logging.INFO)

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
        "earn": "🪙 Заработать COIN",
        "channels": "📢 Подписка на каналы",
        "referral": "👥 Реферал",
        "services": "🛍 Услуги",
        "profile": "👤 Профиль",
        "balance": "💰 Баланс: {balance} COIN\n🆔 ID: {user_id}",
        "language": "🌍 Выберите язык",
        "back": "⬅️ Главное меню",
        "soon": "Этот раздел пока настраивается. Скоро будет доступен! 🔧",
        "ref_text": "👥 Ваша реферальная ссылка:\n{link}\n\nПриглашайте друзей по этой ссылке!",
        "earn_text": "🪙 Здесь будут задания для получения COIN.",
        "channels_text": "📢 Здесь будут доступны задания на подписку.",
        "services_text": "🛍 Здесь появятся доступные услуги.",
    },
    "uz": {
        "welcome": "JAVA COIN'га хуш келибсиз! 🪙",
        "menu": "Асосий меню:",
        "earn": "🪙 COIN ишлаш",
        "channels": "📢 Каналга обуна",
        "referral": "👥 Реферал",
        "services": "🛍 Хизматлар",
        "profile": "👤 Профиль",
        "balance": "💰 Баланс: {balance} COIN\n🆔 ID: {user_id}",
        "language": "🌍 Тилни танланг",
        "back": "⬅️ Асосий меню",
        "soon": "Бу бўлим ҳали тайёрланмоқда. Тез орада ишга тушади! 🔧",
        "ref_text": "👥 Сизнинг реферал ҳаволангиз:\n{link}\n\nДўстларингизни шу ҳавола орқали таклиф қилинг!",
        "earn_text": "🪙 Бу ерда COIN ишлаш топшириқлари бўлади.",
        "channels_text": "📢 Бу ерда каналга обуна бўлиш топшириқлари бўлади.",
        "services_text": "🛍 Бу ерда мавжуд хизматлар кўрсатилади.",
    },
    "ky": {
        "welcome": "JAVA COIN'го кош келиңиз! 🪙",
        "menu": "Башкы меню:",
        "earn": "🪙 COIN табуу",
        "channels": "📢 Каналга жазылуу",
        "referral": "👥 Реферал",
        "services": "🛍 Кызматтар",
        "profile": "👤 Профиль",
        "balance": "💰 Баланс: {balance} COIN\n🆔 ID: {user_id}",
        "language": "🌍 Тилди тандаңыз",
        "back": "⬅️ Башкы меню",
        "soon": "Бул бөлүм азыр даярдалып жатат! 🔧",
        "ref_text": "👥 Сиздин реферал шилтемеңиз:\n{link}",
        "earn_text": "🪙 Бул жерде COIN табуу тапшырмалары болот.",
        "channels_text": "📢 Бул жерде каналга жазылуу тапшырмалары болот.",
        "services_text": "🛍 Бул жерде кызматтар көрсөтүлөт.",
    },
    "kk": {
        "welcome": "JAVA COIN-ге қош келдіңіз! 🪙",
        "menu": "Басты мәзір:",
        "earn": "🪙 COIN табу",
        "channels": "📢 Арнаға жазылу",
        "referral": "👥 Реферал",
        "services": "🛍 Қызметтер",
        "profile": "👤 Профиль",
        "balance": "💰 Баланс: {balance} COIN\n🆔 ID: {user_id}",
        "language": "🌍 Тілді таңдаңыз",
        "back": "⬅️ Басты мәзір",
        "soon": "Бұл бөлім әзірленіп жатыр! 🔧",
        "ref_text": "👥 Сіздің реферал сілтемеңіз:\n{link}",
        "earn_text": "🪙 Мұнда COIN табу тапсырмалары болады.",
        "channels_text": "📢 Мұнда арнаға жазылу тапсырмалары болады.",
        "services_text": "🛍 Мұнда қолжетімді қызметтер болады.",
    },
    "en": {
        "welcome": "Welcome to JAVA COIN! 🪙",
        "menu": "Main menu:",
        "earn": "🪙 Earn COIN",
        "channels": "📢 Subscribe to channels",
        "referral": "👥 Referral",
        "services": "🛍 Services",
        "profile": "👤 Profile",
        "balance": "💰 Balance: {balance} COIN\n🆔 ID: {user_id}",
        "language": "🌍 Choose language",
        "back": "⬅️ Main menu",
        "soon": "This section is being prepared. Coming soon! 🔧",
        "ref_text": "👥 Your referral link:\n{link}",
        "earn_text": "🪙 Tasks for earning COIN will appear here.",
        "channels_text": "📢 Channel subscription tasks will appear here.",
        "services_text": "🛍 Available services will appear here.",
    },
}


def db_connect():
    return sqlite3.connect(DB_NAME)


def init_db():
    with db_connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                language TEXT DEFAULT 'ru',
                balance INTEGER DEFAULT 0,
                referred_by INTEGER
            )
        """)
        columns = [
            row[1] for row in db.execute(
                "PRAGMA table_info(users)"
            ).fetchall()
        ]
        if "referred_by" not in columns:
            db.execute(
                "ALTER TABLE users ADD COLUMN referred_by INTEGER"
            )


def save_user(user_id, username, language):
    with db_connect() as db:
        db.execute("""
            INSERT INTO users (user_id, username, language)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username
        """, (user_id, username, language))


def get_user(user_id):
    with db_connect() as db:
        return db.execute("""
            SELECT user_id, language, balance
            FROM users WHERE user_id = ?
        """, (user_id,)).fetchone()


def set_language(user_id, language):
    with db_connect() as db:
        db.execute(
            "UPDATE users SET language = ? WHERE user_id = ?",
            (language, user_id)
        )


def language_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(name, callback_data=f"lang:{code}")]
        for code, name in LANGUAGES.items()
    ])


def main_keyboard(lang):
    t = TEXTS[lang]
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                t["earn"], callback_data="earn"
            )
        ],
        [
            InlineKeyboardButton(
                t["channels"], callback_data="channels"
            )
        ],
        [
            InlineKeyboardButton(
                t["referral"], callback_data="referral"
            )
        ],
        [
            InlineKeyboardButton(
                t["services"], callback_data="services"
            )
        ],
        [
            InlineKeyboardButton(
                t["profile"], callback_data="profile"
            )
        ],
    ])


def back_keyboard(lang):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(
            TEXTS[lang]["back"],
            callback_data="main"
        )
    ]])


async def show_main(message, lang):
    t = TEXTS[lang]
    await message.reply_text(
        f"{t['welcome']}\n\n{t['menu']}",
        reply_markup=main_keyboard(lang)
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    existing = get_user(user.id)

    if existing:
        await show_main(
            update.message,
            existing[1]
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
    data = query.data

    record = get_user(user.id)

    if data.startswith("lang:"):
        lang = data.split(":", 1)[1]

        if lang not in LANGUAGES:
            return

        if record:
            set_language(user.id, lang)
        else:
            save_user(user.id, user.username or "", lang)

        await query.edit_message_text(
            f"{TEXTS[lang]['welcome']}\n\n{TEXTS[lang]['menu']}",
            reply_markup=main_keyboard(lang)
        )
        return

    if not record:
        await query.edit_message_text(
            "Please use /start first."
        )
        return

    lang = record[1]
    t = TEXTS[lang]

    if data == "main":
        await query.edit_message_text(
            f"{t['welcome']}\n\n{t['menu']}",
            reply_markup=main_keyboard(lang)
        )

    elif data == "profile":
        await query.edit_message_text(
            t["balance"].format(
                balance=record[2],
                user_id=user.id
            ),
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(
                    t["language"],
                    callback_data="change_language"
                )],
                [InlineKeyboardButton(
                    t["back"],
                    callback_data="main"
                )]
            ])
        )

    elif data == "change_language":
        await query.edit_message_text(
            t["language"],
            reply_markup=language_keyboard()
        )

    elif data == "earn":
        await query.edit_message_text(
            t["earn_text"],
            reply_markup=back_keyboard(lang)
        )

    elif data == "channels":
        await query.edit_message_text(
            t["channels_text"],
            reply_markup=back_keyboard(lang)
        )

    elif data == "services":
        await query.edit_message_text(
            t["services_text"],
            reply_markup=back_keyboard(lang)
        )

    elif data == "referral":
        bot_info = await context.bot.get_me()
        link = (
            f"https://t.me/{bot_info.username}"
            f"?start=ref_{user.id}"
        )
        await query.edit_message_text(
            t["ref_text"].format(link=link),
            reply_markup=back_keyboard(lang)
        )


bot_app = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot_app

    init_db()

    if not BOT_TOKEN:
        raise RuntimeError(
            "BOT_TOKEN environment variable is missing"
        )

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

import os
import logging
from datetime import datetime, timedelta
from aiogram import Router, F, Bot
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, BotCommand, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from dotenv import load_dotenv

load_dotenv()

router = Router()
logger = logging.getLogger(__name__)

PRO_PRICE = int(os.getenv("PRO_PRICE", 299))
FREE_LIMIT = 1

PRO_KEYBOARD = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="💳 Карта (ЮKassa)", callback_data="buy_pro_card")],
    [InlineKeyboardButton(text="⭐ Telegram Stars", callback_data="buy_pro_stars")],
    [InlineKeyboardButton(text="₿ Крипта (CryptoBot)", callback_data="buy_pro_crypto")]
])

POPULAR_SUBS = {
    "🎬 Netflix": "Netflix",
    "🎵 Spotify": "Spotify", 
    "▶️ YouTube": "YouTube",
    "🎥 Кинопоиск": "Кинопоиск",
    "🟢 Яндекс Плюс": "Яндекс Плюс",
    "🤖 ChatGPT": "ChatGPT",
    "🔐 NordVPN": "NordVPN",
    "🏰 Disney+": "Disney+",
    "📺 HBO": "HBO",
    "✈️ Telegram Premium": "Telegram Premium",
    "🏋️ Спортзал": "Спортзал",
    "📡 Интернет": "Интернет",
    "📱 Мобильный": "Мобильный",
    "➕ Другое": "Другое"
}

REQUIRED_CHANNEL = "https://t.me/Stopspisanie"
REQUIRED_CHANNEL_ID = -1002078749490

CATEGORIES = {
    "Развлечения": ["netflix", "spotify", "youtube", "kinopoisk", "disney", "hbo", "ivi", "wink", "steam", "playstation"],
    "Работа": ["notion", "slack", "zoom", "figma", "microsoft", "google", "chatgpt"],
    "Софт": ["vpn", "nordvpn", "adguard", "1password"],
    "Образование": ["duolingo", "skillbox", "coursera"],
    "Жизнь": ["интернет", "мобильный", "спортзал", "аренда"]
}

FUN_MESSAGES = {
    10000: "💸 Многовато, но пока норм",
    30000: "💰 Ого, уже 30к₽ в год!",
    50000: "😱 Пятьдесят тысяч! Можно было бы копить на отпуск",
    70000: "🎯 Да ты серьёзный подписчик!",
    100000: "😱 На эти деньги можно iPhone купить!"
}


class AddSub(StatesGroup):
    title = State()
    amount = State()
    period = State()
    date = State()


async def get_main_keyboard(is_pro: bool = False, has_subscription: bool = False, is_admin: bool = False) -> ReplyKeyboardMarkup:
    kb = [
        [KeyboardButton(text="📋 Мои подписки")],
        [KeyboardButton(text="➕ Добавить подписку")]
    ]
    if has_subscription:
        kb.append([KeyboardButton(text="❌ Удалить подписку")])
    if not is_pro:
        kb.append([KeyboardButton(text="⭐ Улучшить до PRO")])
    if is_admin:
        kb.append([KeyboardButton(text="⚙️ Админ-панель")])
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def get_annual_spending(subs):
    if not subs:
        return 0
    return sum(s.amount * 12 if s.period == "месяц" else (s.amount * 52 if s.period == "��еделя" else s.amount * 365) for s in subs)


@router.message(Command("start"))
async def cmd_start(message: Message, bot: Bot):
    from db import get_or_create_user, get_user_subscriptions, get_db
    
    db = next(get_db())
    try:
        username = message.from_user.username
        user = get_or_create_user(db, message.from_user.id, username)
        
        if user.is_banned:
            await message.answer("⛔ Вы заблокированы")
            return
        
        try:
            member = await bot.get_chat_member(chat_id=REQUIRED_CHANNEL_ID, user_id=message.from_user.id)
            if member.status in ["left", "kicked"]:
                await message.answer(
                    "📢 <b>Для использования бота подпишись на канал!</b>\n\n"
                    f"👉 {REQUIRED_CHANNEL}\n\n"
                    "После подписки нажми /start",
                    parse_mode="HTML",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="📢 Подписаться", url=REQUIRED_CHANNEL)],
                        [InlineKeyboardButton(text="🔄 Проверить", callback_data="check_subscription")]
                    ])
                )
                return
        except:
            pass
        
        import os
        admin_ids = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]
        is_admin = message.from_user.id in admin_ids
        
        await bot.set_my_commands([
            BotCommand(command="start", description="Главная"),
            BotCommand(command="subscriptions", description="Мои подписки"),
            BotCommand(command="add", description="Добавить"),
            BotCommand(command="delete", description="Удалить"),
        ])
        
        subs = get_user_subscriptions(db, user.id)
        annual = get_annual_spending(subs)
        
        if annual > 0:
            fun_msg = ""
            for threshold, msg in sorted(FUN_MESSAGES.items()):
                if annual >= threshold:
                    fun_msg = f"\n\n{msg}"
            
            text = f"""👋 Добро пожаловать!

💸 <b>Твои траты на подписки:</b>

📊 В месяц: <b>{annual/12:.0f}₽</b>
💰 В год: <b>{annual:.0f}₽</b> 😬{fun_msg}

📋 Управляй подписками в один клик!"""
        else:
            text = """👋 Добро пожаловать!

💡 <b>Контролируй все подписки в одном месте</b>

✅ Напомню о списаниях
✅ Покажу куда уходят деньги
✅ Помогу сэкономить

➕ Добавь первую подписку!"""
        
        await message.answer(text, reply_markup=await get_main_keyboard(user.is_pro, len(subs) > 0, is_admin), parse_mode="HTML")
    finally:
        db.close()


@router.message(Command("subscriptions"))
async def cmd_subscriptions(message: Message, bot: Bot):
    from db import get_or_create_user, get_user_subscriptions, get_db
    
    db = next(get_db())
    try:
        user = get_or_create_user(db, message.from_user.id, message.from_user.username)
        subs = get_user_subscriptions(db, user.id)
        
        if not subs:
            await bot.send_message(message.from_user.id, "📋 У тебя пока нет подписок.\n➕ Нажми /add чтобы добавить!")
            return
        
        cats = {cat: [] for cat in CATEGORIES}
        cats["Другое"] = []
        
        for s in subs:
            found = False
            for cat, keywords in CATEGORIES.items():
                if any(kw.lower() in s.title.lower() for kw in keywords):
                    cats[cat].append(s)
                    found = True
                    break
            if not found:
                cats["Другое"].append(s)
        
        text = "📋 <b>Твои подписки:</b>\n\n"
        total_monthly = 0
        
        for cat, sub_list in cats.items():
            if sub_list:
                text += f"<b>{cat}:</b>\n"
                for s in sub_list:
                    period_text = s.period
                    text += f"• {s.title} — <b>{s.amount}₽/{period_text}</b>\n"
                    if s.period == "месяц":
                        total_monthly += s.amount
                    elif s.period == "неделя":
                        total_monthly += s.amount * 4.3
                    elif s.period == "год":
                        total_monthly += s.amount / 12
        
        text += f"\n💰 <b>В месяц: {total_monthly:.0f}₽</b>\n"
        text += f"💸 <b>В год: {total_monthly*12:.0f}₽</b>"
        
        await bot.send_message(message.from_user.id, text, parse_mode="HTML")
    finally:
        db.close()


@router.message(Command("add"))
async def cmd_add(message: Message, bot: Bot, state):
    from db import get_or_create_user, get_user_subscriptions, get_db
    
    db = next(get_db())
    try:
        user = get_or_create_user(db, message.from_user.id, message.from_user.username)
        subs = get_user_subscriptions(db, user.id)
        
        if not user.is_pro and len(subs) >= FREE_LIMIT:
            await bot.send_message(message.from_user.id,
                f"⚠️ <b>Лимит!</b> Бесплатно можно {FREE_LIMIT} подписку.\n\n"
                "⭐ Улучши до PRO за 299₽/мес",
                reply_markup=PRO_KEYBOARD,
                parse_mode="HTML")
            return
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=name, callback_data=f"sub_{key}")]
            for name, key in POPULAR_SUBS.items()
        ])
        
        await bot.send_message(message.from_user.id,
            "📦 <b>Выбери подписку</b>\nНажми на кнопку или введи название:",
            reply_markup=keyboard,
            parse_mode="HTML")
        await state.set_state(AddSub.title)
    finally:
        db.close()


@router.message(Command("delete"))
async def cmd_delete(message: Message, bot: Bot):
    from db import get_or_create_user, get_user_subscriptions, get_db
    
    db = next(get_db())
    try:
        user = get_or_create_user(db, message.from_user.id, message.from_user.username)
        subs = get_user_subscriptions(db, user.id)
        
        if not subs:
            await bot.send_message(message.from_user.id, "📋 У тебя нет подписок")
            return
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"❌ {s.title}", callback_data=f"delete_{s.id}")]
            for s in subs
        ])
        
        await bot.send_message(message.from_user.id, "❌ <b>Выбери подписку для удаления:</b>",
            reply_markup=keyboard, parse_mode="HTML")
    finally:
        db.close()


@router.message(AddSub.title)
async def add_title(message: Message, bot: Bot, state):
    await state.update_data(title=message.text)
    await bot.send_message(message.from_user.id, "💰 <b>Сколько стоит?</b>\nВведи сумму в рублях:", parse_mode="HTML")
    await state.set_state(AddSub.amount)


@router.message(AddSub.amount)
async def add_amount(message: Message, bot: Bot, state):
    try:
        amount = float(message.text.replace("₽", "").replace(",", "."))
    except:
        await bot.send_message(message.from_user.id, "Введи число, например: 599")
        return
    
    await state.update_data(amount=amount)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 В месяц", callback_data="period_месяц"), InlineKeyboardButton(text="📅 В неделю", callback_data="period_неделя")],
        [InlineKeyboardButton(text="📅 В год", callback_data="period_год"), InlineKeyboardButton(text="🔙 Назад", callback_data="back_amount")]
    ])
    await bot.send_message(message.from_user.id, "📅 <b>Как часто?</b>", reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AddSub.period)


@router.message(AddSub.period)
async def add_period(message: Message, bot: Bot, state):
    text = message.text.lower()
    if "год" in text:
        period = "год"
    elif "недел" in text:
        period = "неделя"
    else:
        period = "месяц"
    
    await state.update_data(period=period)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Сегодня", callback_data="date_0"), InlineKeyboardButton(text="📅 Завтра", callback_data="date_1")],
        [InlineKeyboardButton(text="📅 Через неделю", callback_data="date_7"), InlineKeyboardButton(text="📅 Через месяц", callback_data="date_30")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_period")]
    ])
    await bot.send_message(message.from_user.id, "📅 <b>Когда первое списание?</b>", reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AddSub.date)


@router.message(AddSub.date)
async def add_date(message: Message, bot: Bot, state):
    from db import add_subscription, get_or_create_user, get_db
    
    text = message.text.lower()
    now = datetime.now()
    
    if "сегодня" in text:
        next_date = now.date()
    elif "завтра" in text:
        next_date = (now + timedelta(days=1)).date()
    elif "недел" in text:
        next_date = (now + timedelta(days=7)).date()
    elif "месяц" in text:
        next_date = (now + timedelta(days=30)).date()
    else:
        next_date = now.date()
    
    data = await state.get_data()
    
    db = next(get_db())
    try:
        user = get_or_create_user(db, message.from_user.id, message.from_user.username)
        add_subscription(db, user.id, data["title"], data["amount"], data["period"], next_date)
        
        period_text = data["period"]
        
        import os
        admin_ids = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]
        is_admin = message.from_user.id in admin_ids
        subs = get_user_subscriptions(db, user.id)
        
        await bot.send_message(message.from_user.id,
            f"✅ <b>Подписка добавлена!</b>\n\n"
            f"{data['title']} — {data['amount']}₽/{period_text}\n"
            f"📅 Списание: {next_date.strftime('%d.%m')}",
            reply_markup=await get_main_keyboard(user.is_pro, len(subs) > 0, is_admin),
            parse_mode="HTML")
    finally:
        db.close()
    
    await state.clear()


@router.callback_query(F.data == "check_subscription")
async def check_subscription(callback: CallbackQuery, bot: Bot):
    from db import get_or_create_user, get_user_subscriptions, get_db
    
    try:
        await bot.delete_message(callback.from_user.id, callback.message.message_id)
    except:
        pass
    
    try:
        member = await bot.get_chat_member(chat_id=REQUIRED_CHANNEL_ID, user_id=callback.from_user.id)
        if member.status in ["left", "kicked"]:
            await bot.send_message(callback.from_user.id, "❌ Ты всё ещё не подписан!\n\nПодпишись и нажми /start")
            await callback.answer()
            return
    except:
        pass
    
    db = next(get_db())
    try:
        user = get_or_create_user(db, callback.from_user.id, callback.from_user.username)
        import os
        admin_ids = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]
        is_admin = callback.from_user.id in admin_ids
        
        subs = get_user_subscriptions(db, user.id)
        annual = get_annual_spending(subs)
        
        if annual > 0:
            text = f"""👋 Добро пожаловать!

💸 <b>Твои траты:</b>

📊 В месяц: <b>{annual/12:.0f}₽</b>
💰 В год: <b>{annual:.0f}₽</b>"""
        else:
            text = "👋 Добро пожаловать!\n\n➕ Добавь первую подписку!"
        
        await bot.send_message(callback.from_user.id, text,
            reply_markup=await get_main_keyboard(user.is_pro, len(subs) > 0, is_admin), parse_mode="HTML")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data.startswith("sub_"))
async def select_sub(callback: CallbackQuery, bot: Bot, state):
    key = callback.data.replace("sub_", "")
    
    if key == "Другое":
        await bot.send_message(callback.from_user.id, "📦 <b>Введи название подписки:</b>", parse_mode="HTML")
        await state.set_state(AddSub.title)
        await callback.answer()
        return
    
    sub_name = POPULAR_SUBS.get(key, key)
    await state.update_data(title=sub_name)
    
    try:
        await bot.delete_message(callback.from_user.id, callback.message.message_id)
    except:
        pass
    
    await bot.send_message(callback.from_user.id, f"📦 {sub_name}\n\n💰 Введи сумму:", parse_mode="HTML")
    await state.set_state(AddSub.amount)
    await callback.answer()


@router.callback_query(F.data.startswith("period_"))
async def select_period(callback: CallbackQuery, bot: Bot, state):
    period = callback.data.replace("period_", "")
    await state.update_data(period=period)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Сегодня", callback_data="date_0"), InlineKeyboardButton(text="📅 Через неделю", callback_data="date_7")],
        [InlineKeyboardButton(text="📅 Через месяц", callback_data="date_30"), InlineKeyboardButton(text="🔙 Назад", callback_data="back_period2")]
    ])
    
    try:
        await bot.edit_message_text("📅 <b>Когда первое списание?</b>", callback.from_user.id, callback.message.message_id,
            reply_markup=keyboard, parse_mode="HTML")
    except:
        await bot.send_message(callback.from_user.id, "📅 <b>Когда первое списание?</b>",
            reply_markup=keyboard, parse_mode="HTML")
    
    await state.set_state(AddSub.date)
    await callback.answer()


@router.callback_query(F.data.startswith("date_"))
async def select_date(callback: CallbackQuery, bot: Bot, state):
    days = int(callback.data.replace("date_", ""))
    next_date = (datetime.now() + timedelta(days=days)).date()
    
    data = await state.get_data()
    
    from db import add_subscription, get_or_create_user, get_db
    
    db = next(get_db())
    try:
        user = get_or_create_user(db, callback.from_user.id, callback.from_user.username)
        add_subscription(db, user.id, data["title"], data["amount"], data.get("period", "месяц"), next_date)
        
        period_text = data.get("period", "месяц")
        
        import os
        admin_ids = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]
        is_admin = callback.from_user.id in admin_ids
        subs = get_user_subscriptions(db, user.id)
        
        try:
            await bot.edit_message_text(
                f"✅ <b>Подписка добавлена!</b>\n\n{data['title']} — {data['amount']}₽/{period_text}\n📅 {next_date.strftime('%d.%m')}",
                callback.from_user.id, callback.message.message_id, parse_mode="HTML")
        except:
            await bot.send_message(callback.from_user.id,
                f"✅ <b>Подписка добавлена!</b>\n\n{data['title']} — {data['amount']}₽/{period_text}\n📅 {next_date.strftime('%d.%m')}",
                reply_markup=await get_main_keyboard(user.is_pro, len(subs) > 0, is_admin), parse_mode="HTML")
    finally:
        db.close()
    
    await state.clear()
    await callback.answer()


@router.callback_query(F.data.startswith("delete_"))
async def delete_sub(callback: CallbackQuery, bot: Bot):
    sub_id = int(callback.data.split("_")[1])
    from db import delete_subscription, get_db
    
    db = next(get_db())
    try:
        delete_subscription(db, sub_id)
        try:
            await bot.edit_message_text("✅ Подписка удалена!", callback.from_user.id, callback.message.message_id, reply_markup=None)
        except:
            await bot.send_message(callback.from_user.id, "✅ Подписка удалена!")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data == "buy_pro_stars")
async def buy_pro_stars(callback: CallbackQuery, bot: Bot):
    price_stars = int(PRO_PRICE * 100 / 182 * 1.15)
    try:
        await bot.edit_message_text(
            f"⭐ <b>Telegram Stars</b>\n\n"
            f"Цена: {PRO_PRICE}₽ = {price_stars}⭐\n\n"
            "Нажмите ниже для оплаты",
            callback.from_user.id, callback.message.message_id, parse_mode="HTML"
        )
    except:
        await bot.send_message(callback.from_user.id,
            f"⭐ <b>Telegram Stars</b>\n\nЦена: {PRO_PRICE}₽ = {price_stars}⭐", parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data == "back_amount")
async def back_to_amount(callback: CallbackQuery, bot: Bot, state):
    try:
        await bot.delete_message(callback.from_user.id, callback.message.message_id)
    except:
        pass
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=name, callback_data=f"sub_{key}")]
        for name, key in POPULAR_SUBS.items()
    ])
    
    await bot.send_message(callback.from_user.id, "📦 <b>Выбери подписку</b>",
        reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AddSub.title)
    await callback.answer()


@router.callback_query(F.data == "back_period")
async def back_to_period(callback: CallbackQuery, bot: Bot, state):
    try:
        await bot.delete_message(callback.from_user.id, callback.message.message_id)
    except:
        pass
    
    await bot.send_message(callback.from_user.id, "💰 <b>Сколько стоит?</b>\nВведи сумму:", parse_mode="HTML")
    await state.set_state(AddSub.amount)
    await callback.answer()


@router.callback_query(F.data == "back_period2")
async def back_to_period2(callback: CallbackQuery, bot: Bot, state):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 В месяц", callback_data="period_месяц"), InlineKeyboardButton(text="📅 В год", callback_data="period_год")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_period")]
    ])
    
    try:
        await bot.edit_message_text("📅 <b>Как часто?</b>", callback.from_user.id, callback.message.message_id,
            reply_markup=keyboard, parse_mode="HTML")
    except:
        await bot.send_message(callback.from_user.id, "📅 <b>Как часто?</b>", reply_markup=keyboard, parse_mode="HTML")
    
    await state.set_state(AddSub.period)
    await callback.answer()


# === КНОПКИ МЕНЮ ===

@router.message(F.text == "📋 Мои подписки")
async def my_subscriptions(message: Message, bot: Bot):
    from db import get_or_create_user, get_user_subscriptions, get_db
    
    db = next(get_db())
    try:
        user = get_or_create_user(db, message.from_user.id, message.from_user.username)
        subs = get_user_subscriptions(db, user.id)
        
        if not subs:
            await bot.send_message(message.from_user.id, "📋 У тебя пока нет подписок.\n➕ Нажми /add!")
            return
        
        text = "📋 <b>Твои подписки:</b>\n\n"
        total_monthly = 0
        for s in subs:
            text += f"• {s.title} — <b>{s.amount}₽/{s.period}</b>\n"
            if s.period == "месяц":
                total_monthly += s.amount
            elif s.period == "неделя":
                total_monthly += s.amount * 4.3
            elif s.period == "год":
                total_monthly += s.amount / 12
        
        text += f"\n💰 <b>В месяц: {total_monthly:.0f}₽</b>\n💸 <b>В год: {total_monthly*12:.0f}₽</b>"
        
        await bot.send_message(message.from_user.id, text, parse_mode="HTML")
    finally:
        db.close()


@router.message(F.text == "➕ Добавить подписку")
async def add_subscription_btn(message: Message, bot: Bot, state):
    from db import get_or_create_user, get_user_subscriptions, get_db
    
    db = next(get_db())
    try:
        user = get_or_create_user(db, message.from_user.id, message.from_user.username)
        subs = get_user_subscriptions(db, user.id)
        
        if not user.is_pro and len(subs) >= FREE_LIMIT:
            await bot.send_message(message.from_user.id,
                f"⚠️ <b>Лимит!</b> Бесплатно {FREE_LIMIT} подписка.\n\n"
                "⭐ Улучши до PRO",
                reply_markup=PRO_KEYBOARD, parse_mode="HTML")
            return
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=name, callback_data=f"sub_{key}")]
            for name, key in POPULAR_SUBS.items()
        ])
        
        await bot.send_message(message.from_user.id, "📦 <b>Выбери подписку</b>",
            reply_markup=keyboard, parse_mode="HTML")
        await state.set_state(AddSub.title)
    finally:
        db.close()


@router.message(F.text == "❌ Удалить подписку")
async def delete_subscription_btn(message: Message, bot: Bot):
    from db import get_or_create_user, get_user_subscriptions, get_db
    
    db = next(get_db())
    try:
        user = get_or_create_user(db, message.from_user.id, message.from_user.username)
        subs = get_user_subscriptions(db, user.id)
        
        if not subs:
            await bot.send_message(message.from_user.id, "📋 Нет подписок")
            return
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"❌ {s.title}", callback_data=f"delete_{s.id}")]
            for s in subs
        ])
        
        await bot.send_message(message.from_user.id, "❌ <b>Выбери для удаления:</b>",
            reply_markup=keyboard, parse_mode="HTML")
    finally:
        db.close()


@router.message(F.text == "⭐ Улучшить до PRO")
async def upgrade_pro(message: Message, bot: Bot):
    await bot.send_message(message.from_user.id,
        "⭐ <b>PRO за 299₽/мес</b>\n\n"
        "💎 <b>Что входит:</b>\n"
        "• ∞ подписок\n"
        "• 📊 Статистика\n"
        "• 📂 Категории\n"
        "• 🔔 Напоминания",
        reply_markup=PRO_KEYBOARD, parse_mode="HTML")


@router.message(F.text == "🔙 Назад")
async def back_to_main_menu(message: Message, bot: Bot):
    from db import get_or_create_user, get_user_subscriptions, get_db
    
    db = next(get_db())
    try:
        user = get_or_create_user(db, message.from_user.id, message.from_user.username)
        import os
        admin_ids = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]
        is_admin = message.from_user.id in admin_ids
        
        subs = get_user_subscriptions(db, user.id)
        annual = get_annual_spending(subs)
        
        if annual > 0:
            text = f"""👋 Главное меню

💸 Траты: {annual/12:.0f}₽/мес
💰 В год: {annual:.0f}₽"""
        else:
            text = "👋 Главное меню\n\n➕ Добавь подписку!"
        
        await bot.send_message(message.from_user.id, text,
            reply_markup=await get_main_keyboard(user.is_pro, len(subs) > 0, is_admin), parse_mode="HTML")
    finally:
        db.close()


# === АДМИН-ПАНЕЛЬ ===

@router.message(F.text == "⚙️ Админ-панель")
async def admin_panel(message: Message, bot: Bot):
    import os
    admin_ids = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]
    if message.from_user.id not in admin_ids:
        await bot.send_message(message.from_user.id, "⛔ Доступ запрещён")
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="💳 Платежи", callback_data="admin_payments")],
        [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="🔔 Тест уведомлений", callback_data="admin_test_notify")],
        [InlineKeyboardButton(text="⭐ Выдать PRO", callback_data="admin_give_pro")],
        [InlineKeyboardButton(text="❌ Отозвать PRO", callback_data="admin_revoke_pro")],
        [InlineKeyboardButton(text="⛔ Заблокировать", callback_data="admin_ban")],
        [InlineKeyboardButton(text="🔓 Разблокировать", callback_data="admin_unban")],
        [InlineKeyboardButton(text="👥 Все пользователи", callback_data="admin_users")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
    ])
    await bot.send_message(message.from_user.id, "⚙️ <b>Админ-панель</b>",
        reply_markup=keyboard, parse_mode="HTML")


@router.callback_query(F.data == "admin_back")
async def admin_back_callback(callback: CallbackQuery, bot: Bot):
    import os
    admin_ids = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]
    if callback.from_user.id not in admin_ids:
        await callback.answer()
        return
    
    from db import get_or_create_user, get_user_subscriptions, get_db
    
    db = next(get_db())
    try:
        user = get_or_create_user(db, callback.from_user.id, callback.from_user.username)
        
        subs = get_user_subscriptions(db, user.id)
        annual = sum(s.amount * 12 if s.period == "month" else (s.amount * 52 if s.period == "week" else s.amount * 365) for s in subs) if subs else 0
        
        if annual > 0:
            text = f"""👋 Добро пожаловать!

💸 <b>Твои траты на подписки:</b>

📊 В месяц: <b>{annual/12:.0f}₽</b>
💰 В год: <b>{annual:.0f}₽</b> 😬

📋 Управляй подписками в один клик!"""
        else:
            text = """👋 Добро пожаловать!

💡 <b>Контролируй все подписки в одном месте</b>

✅ Напомню о списаниях
✅ Покажу куда уходят деньги
✅ Помогу сэкономить

➕ Добавь первую подписку!"""
        
        await bot.send_message(callback.from_user.id, text, reply_markup=await get_main_keyboard(user.is_pro, len(subs) > 0, True), parse_mode="HTML")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery, bot: Bot):
    from db import get_db, count_users, count_new_users_today, count_pro_users, get_all_users, Payment
    from datetime import datetime, timedelta
    
    db = next(get_db())
    try:
        total = count_users(db)
        today = count_new_users_today(db)
        pro = count_pro_users(db)
        
        now = datetime.utcnow()
        today_payments = db.query(Payment).filter(Payment.date >= now.replace(hour=0, minute=0)).all()
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)
        week_payments = db.query(Payment).filter(Payment.date >= week_ago).all()
        month_payments = db.query(Payment).filter(Payment.date >= month_ago).all()
        
        text = f"""📊 <b>Статистика</b>

👥 Всего: <b>{total}</b>
🆕 Сегодня: <b>{today}</b>
⭐ PRO: <b>{pro}</b>

💰 <b>Доход:</b>
📅 Сегодня: <b>{sum(p.amount for p in today_payments)}₽</b>
📆 Неделя: <b>{sum(p.amount for p in week_payments)}₽</b>
📆 Месяц: <b>{sum(p.amount for p in month_payments)}₽</b>"""
        
        try:
            await bot.edit_message_text(text, callback.from_user.id, callback.message.message_id, parse_mode="HTML")
        except:
            await bot.send_message(callback.from_user.id, text, parse_mode="HTML")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data == "admin_payments")
async def admin_payments(callback: CallbackQuery, bot: Bot):
    from db import get_db, get_recent_payments
    
    db = next(get_db())
    try:
        payments = get_recent_payments(db, 10)
        
        if not payments:
            text = "💳 Платёжей пока нет"
        else:
            text = "💳 <b>Последние платежи</b>\n\n"
            for p in payments:
                text += f"👤 {p.user_id} | {p.amount}₽ | {p.method}\n"
        
        try:
            await bot.edit_message_text(text, callback.from_user.id, callback.message.message_id, parse_mode="HTML")
        except:
            await bot.send_message(callback.from_user.id, text, parse_mode="HTML")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast(callback: CallbackQuery, bot: Bot):
    try:
        await bot.edit_message_text("📢 <b>Рассылка</b>\n\nНапиши /broadcast <текст>",
            callback.from_user.id, callback.message.message_id, parse_mode="HTML")
    except:
        await bot.send_message(callback.from_user.id, "📢 <b>Рассылка</b>\n\nНапиши /broadcast <текст>", parse_mode="HTML")
    
    await callback.answer()


@router.callback_query(F.data == "admin_test_notify")
async def admin_test_notify(callback: CallbackQuery, bot: Bot):
    try:
        await bot.edit_message_text("🔔 Тест уведомлений\n\nНапиши /test_reminders",
            callback.from_user.id, callback.message.message_id)
    except:
        await bot.send_message(callback.from_user.id, "🔔 Тест уведомлений\n\nНапиши /test_reminders")
    
    await callback.answer()


@router.callback_query(F.data == "admin_give_pro")
async def admin_give_pro(callback: CallbackQuery, bot: Bot):
    from db import get_db, get_all_users
    
    db = next(get_db())
    try:
        users = get_all_users(db)
        non_pro = [u for u in users if not u.is_pro and not u.is_banned]
        
        if not non_pro:
            try:
                await bot.edit_message_text("⭐ Все пользователи уже PRO",
                    callback.from_user.id, callback.message.message_id)
            except:
                await bot.send_message(callback.from_user.id, "⭐ Все пользователи уже PRO")
            await callback.answer()
            return
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"⭐ {u.username or u.id}", callback_data=f"give_pro_user_{u.id}")]
            for u in non_pro[:50]
        ])
        keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")])
        
        try:
            await bot.edit_message_text("⭐ <b>Выдать PRO</b>\nВыбери пользователя:",
                callback.from_user.id, callback.message.message_id, reply_markup=keyboard, parse_mode="HTML")
        except:
            await bot.send_message(callback.from_user.id, "⭐ <b>Выдать PRO</b>\nВыбери пользователя:",
                reply_markup=keyboard, parse_mode="HTML")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data.startswith("give_pro_user_"))
async def give_pro_user(callback: CallbackQuery, bot: Bot):
    user_id = int(callback.data.split("_")[3])
    from db import get_db, set_user_pro
    
    db = next(get_db())
    try:
        set_user_pro(db, user_id, True)
        try:
            await bot.edit_message_text(f"✅ PRO выдан пользователю {user_id}",
                callback.from_user.id, callback.message.message_id)
        except:
            await bot.send_message(callback.from_user.id, f"✅ PRO выдан пользователю {user_id}")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data == "admin_revoke_pro")
async def admin_revoke_pro(callback: CallbackQuery, bot: Bot):
    from db import get_db, get_all_users
    
    db = next(get_db())
    try:
        users = get_all_users(db)
        pro_users = [u for u in users if u.is_pro]
        
        if not pro_users:
            try:
                await bot.edit_message_text("❌ Нет PRO пользователей",
                    callback.from_user.id, callback.message.message_id)
            except:
                await bot.send_message(callback.from_user.id, "❌ Нет PRO пользователей")
            await callback.answer()
            return
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"❌ {u.username or u.id}", callback_data=f"revoke_pro_user_{u.id}")]
            for u in pro_users[:50]
        ])
        keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")])
        
        try:
            await bot.edit_message_text("❌ <b>Отозвать PRO</b>\nВыбери пользователя:",
                callback.from_user.id, callback.message.message_id, reply_markup=keyboard, parse_mode="HTML")
        except:
            await bot.send_message(callback.from_user.id, "❌ <b>Отозвать PRO</b>\nВыбери пользователя:",
                reply_markup=keyboard, parse_mode="HTML")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data.startswith("revoke_pro_user_"))
async def revoke_pro_user(callback: CallbackQuery, bot: Bot):
    user_id = int(callback.data.split("_")[3])
    from db import get_db, set_user_pro
    
    db = next(get_db())
    try:
        set_user_pro(db, user_id, False)
        try:
            await bot.edit_message_text(f"❌ PRO отозван у пользователя {user_id}",
                callback.from_user.id, callback.message.message_id)
        except:
            await bot.send_message(callback.from_user.id, f"❌ PRO отозван у пользователя {user_id}")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data == "admin_ban")
async def admin_ban(callback: CallbackQuery, bot: Bot):
    from db import get_db, get_all_users
    
    db = next(get_db())
    try:
        users = get_all_users(db)
        not_banned = [u for u in users if not u.is_banned]
        
        if not not_banned:
            try:
                await bot.edit_message_text("⛔ Все уже заблокированы",
                    callback.from_user.id, callback.message.message_id)
            except:
                await bot.send_message(callback.from_user.id, "⛔ Все уже заблокированы")
            await callback.answer()
            return
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"⛔ {u.username or u.id}", callback_data=f"ban_user_{u.id}")]
            for u in not_banned[:50]
        ])
        keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")])
        
        try:
            await bot.edit_message_text("⛔ <b>Заблокировать</b>\nВыбери пользователя:",
                callback.from_user.id, callback.message.message_id, reply_markup=keyboard, parse_mode="HTML")
        except:
            await bot.send_message(callback.from_user.id, "⛔ <b>Заблокировать</b>\nВыбери пользователя:",
                reply_markup=keyboard, parse_mode="HTML")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data.startswith("ban_user_"))
async def ban_user(callback: CallbackQuery, bot: Bot):
    user_id = int(callback.data.split("_")[2])
    from db import get_db, ban_user
    
    db = next(get_db())
    try:
        ban_user(db, user_id)
        try:
            await bot.edit_message_text(f"⛔ Пользователь {user_id} заблокирован",
                callback.from_user.id, callback.message.message_id)
        except:
            await bot.send_message(callback.from_user.id, f"⛔ Пользователь {user_id} заблокирован")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data == "admin_unban")
async def admin_unban(callback: CallbackQuery, bot: Bot):
    from db import get_db, get_all_users
    
    db = next(get_db())
    try:
        users = get_all_users(db)
        banned = [u for u in users if u.is_banned]
        
        if not banned:
            try:
                await bot.edit_message_text("🔓 Нет заблокированных",
                    callback.from_user.id, callback.message.message_id)
            except:
                await bot.send_message(callback.from_user.id, "🔓 Нет заблокированных")
            await callback.answer()
            return
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"🔓 {u.username or u.id}", callback_data=f"unban_user_{u.id}")]
            for u in banned[:50]
        ])
        keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")])
        
        try:
            await bot.edit_message_text("🔓 <b>Разблокировать</b>\nВыбери пользователя:",
                callback.from_user.id, callback.message.message_id, reply_markup=keyboard, parse_mode="HTML")
        except:
            await bot.send_message(callback.from_user.id, "🔓 <b>Разблокировать</b>\nВыбери пользователя:",
                reply_markup=keyboard, parse_mode="HTML")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data.startswith("unban_user_"))
async def unban_user(callback: CallbackQuery, bot: Bot):
    user_id = int(callback.data.split("_")[2])
    from db import get_db, unban_user
    
    db = next(get_db())
    try:
        unban_user(db, user_id)
        try:
            await bot.edit_message_text(f"🔓 Пользователь {user_id} разблокирован",
                callback.from_user.id, callback.message.message_id)
        except:
            await bot.send_message(callback.from_user.id, f"🔓 Пользователь {user_id} разблокирован")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data == "admin_users")
async def admin_users(callback: CallbackQuery, bot: Bot):
    from db import get_db, get_all_users
    
    db = next(get_db())
    try:
        users = get_all_users(db)
        
        if not users:
            try:
                await bot.edit_message_text("👥 Пользователей пока нет",
                    callback.from_user.id, callback.message.message_id)
            except:
                await bot.send_message(callback.from_user.id, "👥 Пользователей пока нет")
            await callback.answer()
            return
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"👤 {u.username or u.id}", callback_data=f"admin_user_{u.id}")]
            for u in users[:50]
        ])
        keyboard.inline_keyboard.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")])
        
        try:
            await bot.edit_message_text("👥 <b>Все пользователи</b>",
                callback.from_user.id, callback.message.message_id, reply_markup=keyboard, parse_mode="HTML")
        except:
            await bot.send_message(callback.from_user.id, "👥 <b>Все пользователи</b>",
                reply_markup=keyboard, parse_mode="HTML")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query(F.data.startswith("admin_user_"))
async def admin_user_action(callback: CallbackQuery, bot: Bot):
    user_id = int(callback.data.split("_")[2])
    from db import get_db, get_user_subscriptions
    
    db = next(get_db())
    try:
        from db import User
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            await callback.answer()
            return
        
        subs = get_user_subscriptions(db, user_id)
        status = "⭐ PRO" if user.is_pro else "free"
        status = "⛔" if user.is_banned else status
        
        text = f"""👤 <b>{user.username or user_id}</b>
Статус: {status}
Подписок: {len(subs)}"""
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⭐ Выдать PRO", callback_data=f"give_pro_user_{user_id}")] if not user.is_pro else
            [InlineKeyboardButton(text="❌ Отозвать PRO", callback_data=f"revoke_pro_user_{user_id}")],
            [InlineKeyboardButton(text="⛔ Заблокировать", callback_data=f"ban_user_{user_id}")] if not user.is_banned else
            [InlineKeyboardButton(text="🔓 Разблокировать", callback_data=f"unban_user_{user_id}")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        try:
            await bot.edit_message_text(text, callback.from_user.id, callback.message.message_id,
                reply_markup=keyboard, parse_mode="HTML")
        except:
            await bot.send_message(callback.from_user.id, text, reply_markup=keyboard, parse_mode="HTML")
    finally:
        db.close()
    
    await callback.answer()


@router.callback_query()
async def other_callbacks(callback: CallbackQuery, bot: Bot):
    await callback.answer()
import logging
import os

logger = logging.getLogger(__name__)

ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]

def is_admin(user_id: int):
    return user_id in ADMIN_IDS

def get_admin_keyboard():
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = [
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="⭐ Выдать PRO", callback_data="admin_give_pro")],
        [InlineKeyboardButton(text="❌ Забрать PRO", callback_data="admin_revoke_pro")],
        [InlineKeyboardButton(text="🚫 Бан", callback_data="admin_ban")],
        [InlineKeyboardButton(text="💳 Платежи", callback_data="admin_payments")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_main")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

async def send_stats(bot, admin_id: int):
    from db import get_stats
    
    stats = await get_stats()
    
    text = f"""📊 <b>Статистика</b>

👥 Всего: {stats['total_users']}
🆕 Новых сегодня: {stats['new_today']}
⭐ PRO: {stats['pro_users']}

💰 <b>Доход</b>
📅 За сегодня: <b>{stats['income_today']/100:.0f}₽</b>
📅 За неделю: <b>{stats['income_week']/100:.0f}₽</b>
📅 За месяц: <b>{stats['income_month']/100:.0f}₽</b>
📅 За всё: <b>{stats['income_all']/100:.0f}₽</b>"""
    
    await bot.send_message(admin_id, text, parse_mode="HTML", reply_markup=get_admin_keyboard())

async def broadcast_message(bot, admin_id: int, text: str):
    from db import get_all_users
    
    users = await get_all_users()
    sent = 0
    failed = 0
    
    for user in users:
        if user.get("is_banned"):
            continue
        try:
            await bot.send_message(user["telegram_id"], text)
            sent += 1
        except Exception as e:
            failed += 1
    
    return sent, failed

async def find_user_by_identifier(identifier: str):
    from db import get_user, get_user_by_username, get_all_users
    
    try:
        user_id = int(identifier)
        user = await get_user(user_id)
        if user:
            return user
    except ValueError:
        pass
    
    user = await get_user_by_username(identifier)
    if user:
        return user
    
    users = await get_all_users()
    for u in users:
        if u.get("username") and u["username"].lower() == identifier.lower():
            return u
    
    return None

async def give_pro(bot, admin_id: int, identifier: str, days: int = 30):
    from db import update_user_pro
    
    user = await find_user_by_identifier(identifier)
    if not user:
        await bot.send_message(admin_id, "❌ Пользователь не найден")
        return
    
    await update_user_pro(user["telegram_id"], True)
    await bot.send_message(admin_id, f"✅ PRO выдан @{user.get('username', user['telegram_id'])}")
    try:
        await bot.send_message(user["telegram_id"], "🎉 Тебе выдан PRO! Спасибо!")
    except:
        pass

async def revoke_pro(bot, admin_id: int, identifier: str):
    from db import update_user_pro
    
    user = await find_user_by_identifier(identifier)
    if not user:
        await bot.send_message(admin_id, "❌ Пользователь не найден")
        return
    
    await update_user_pro(user["telegram_id"], False)
    await bot.send_message(admin_id, f"✅ PRO забран у @{user.get('username', user['telegram_id'])}")

async def user_ban(bot, admin_id: int, identifier: str):
    from db import ban_user
    
    user = await find_user_by_identifier(identifier)
    if not user:
        await bot.send_message(admin_id, "❌ Пользователь не найден")
        return
    
    await ban_user(user["telegram_id"])
    await bot.send_message(admin_id, f"🚫 Забанен @{user.get('username', user['telegram_id'])}")

async def show_payments(bot, admin_id: int):
    from db import get_recent_payments
    
    payments = await get_recent_payments()
    
    if not payments:
        await bot.send_message(admin_id, "Платежей нет")
        return
    
    text = "💳 <b>Последние платежи</b>\n\n"
    
    for p in payments[:15]:
        date = p["payment_date"].strftime("%d.%m %H:%M") if hasattr(p["payment_date"], 'strftime') else str(p["payment_date"])[:16]
        method = p.get("method", "unknown")
        text += f"{date} | {p['amount']/100:.0f}₽ | {method}\n"
    
    await bot.send_message(admin_id, text, parse_mode="HTML")
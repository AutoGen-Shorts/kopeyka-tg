import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from db import get_all_subscriptions, get_user

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()

async def check_reminders(bot):
    try:
        subscriptions = get_all_subscriptions()
        today = datetime.now().date()
        
        for sub in subscriptions:
            sub_date = sub["next_payment_date"]
            if isinstance(sub_date, str):
                sub_date = datetime.strptime(sub_date, "%Y-%m-%d").date()
            else:
                sub_date = sub_date.date()
            
            days_until = (sub_date - today).days
            reminder_days = sub.get("reminder_days", 3)
            
            if days_until <= reminder_days and days_until >= 0:
                user = get_user(sub["user_id"])
                if user and not user.get("is_banned"):
                    telegram_id = user.get("telegram_id") or sub.get("user_telegram_id")
                    if days_until == 0:
                        text = f"""😳 <b>Списание сегодня!</b>

<b>{sub['title']}</b> — {sub['amount']}₽
Спишется сейчас! 😰"""
                    elif days_until == 1:
                        text = f"""⚠️ <b>Завтра!</b>

<b>{sub['title']}</b> — {sub['amount']}₽
Спишется завтра!"""
                    else:
                        text = f"""📅 <b>Напоминание</b>

<b>{sub['title']}</b> — {sub['amount']}₽
Спишется через {days_until} дней"""
                    
                    try:
                        await bot.send_message(telegram_id, text, parse_mode="HTML")
                    except Exception as e:
                        logger.error(f"Failed to send reminder: {e}")
        
        if subscriptions:
            logger.info(f"Checked {len(subscriptions)} subscriptions")
    except Exception as e:
        logger.error(f"Scheduler error: {e}")

def start_scheduler(bot):
    scheduler.add_job(
        check_reminders,
        "cron",
        hour=9,
        minute=0,
        args=[bot],
        id="reminder_check"
    )
    scheduler.start()
    logger.info("Scheduler started - reminders at 9:00 AM")
import os
import uuid
import logging
import requests
from aiogram import Bot
from aiogram.types import LabeledPrice

logger = logging.getLogger(__name__)

YOOKASSA_SHOP_ID = os.getenv("YOOKASSA_SHOP_ID", "")
YOOKASSA_SECRET_KEY = os.getenv("YOOKASSA_SECRET_KEY", "")
PRO_PRICE = 29900

def create_yookassa_payment(user_id: int, amount: int = PRO_PRICE):
    if not YOOKASSA_SHOP_ID or not YOOKASSA_SECRET_KEY:
        logger.warning("YooKassa not configured")
        return None
    
    payment_id = str(uuid.uuid4())
    
    try:
        response = requests.post(
            "https://api.yookassa.ru/v3/payments",
            json={
                "amount": {
                    "value": f"{amount / 100:.2f}",
                    "currency": "RUB"
                },
                "payment_method_data": {
                    "type": "bank_card"
                },
                "confirmation": {
                    "type": "redirect",
                    "return_url": "https://t.me/your_bot_username"
                },
                "description": "Подписка SubTracker PRO",
                "metadata": {
                    "user_id": user_id,
                    "payment_id": payment_id
                }
            },
            auth=(YOOKASSA_SHOP_ID, YOOKASSA_SECRET_KEY),
            headers={
                "Idempotence-Key": payment_id
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            return {
                "payment_id": payment_id,
                "confirmation_url": data.get("confirmation", {}).get("confirmation_url"),
                "yookassa_id": data.get("id")
            }
    except Exception as e:
        logger.error(f"YooKassa error: {e}")

async def create_telegram_stars_invoice(bot: Bot, user_id: int):
    return await bot.create_invoice(
        title="SubTracker PRO",
        description="Безлимит подписок + аналитика",
        prices=[LabeledPrice(label="PRO подписка", amount=299)],
        payload=f"pro_subscription_{user_id}",
        provider_token="",
        currency="XTR"
    )

async def handle_stars_payment(user_id: int, stars_amount: int):
    if stars_amount >= 299:
        logger.info(f"Stars payment received from user {user_id}: {stars_amount} stars")
        return True
    return False

def format_payment_info(method: str):
    methods = {
        "stars": "Telegram Stars",
        "yookassa": "Банковская карта / СБП"
    }
    return methods.get(method, method)
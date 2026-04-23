# SubTracker — Telegram Bot for Subscription Management

## Features

- Add subscriptions (name, amount, period, date)
- Notifications before charges
- View subscription list
- Analytics (month / year)
- Freemium model (3 free subscriptions, then 299₽/month)
- Payment via Telegram Stars or YooKassa
- Admin panel with stats, broadcast, PRO management

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Copy `.env.example` to `.env` and fill in:

```env
BOT_TOKEN=your_bot_token_here
ADMIN_IDS=123456789,987654321
YOOKASSA_SHOP_ID=your_shop_id
YOOKASSA_SECRET_KEY=your_secret_key
```

## Running

```bash
python bot.py
```

## Commands

### User
- `/start` — Start bot
- `/add` — Add subscription
- `/view` — View subscriptions
- `/stats` — Analytics

### Admin
- `/admin` — Statistics
- `/broadcast <message>` — Broadcast
- `/give_pro <user_id> [days]` — Give PRO
- `/ban <user_id>` — Ban user
- `/payments` — Recent payments
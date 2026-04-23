import os
import logging
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey, BigInteger
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///subscriptions.db")

if DATABASE_URL.startswith("postgresql"):
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
else:
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def init_db():
    """Создаёт таблицы в базе данных"""
    Base.metadata.create_all(bind=engine)
    migrate_telegram_id()


def migrate_telegram_id():
    """Миграция: добавляет telegram_id и исправляет автоинкремент"""
    if DATABASE_URL.startswith("postgresql"):
        from sqlalchemy import text
        db = SessionLocal()
        try:
            db.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS telegram_id BIGINT"))
            db.execute(text("UPDATE users SET telegram_id = id WHERE telegram_id IS NULL"))
            
            existing_sequence = db.execute(text("SELECT 1 FROM information_schema.sequences WHERE sequence_name = 'users_id_seq'")).fetchone()
            if not existing_sequence:
                db.execute(text("CREATE SEQUENCE IF NOT EXISTS users_id_seq START WITH 1"))
                db.execute(text("ALTER TABLE users ALTER COLUMN id SET DEFAULT nextval('users_id_seq')"))
                db.execute(text("ALTER TABLE users ALTER COLUMN id SET NOT NULL"))
                db.execute(text("SELECT setval('users_id_seq', (SELECT MAX(id) FROM users))"))
            
            db.execute(text("ALTER TABLE subscriptions ADD COLUMN IF NOT EXISTS period VARCHAR(50)"))
            db.execute(text("UPDATE subscriptions SET period = 'monthly' WHERE period IS NULL"))
            
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"Migration error: {e}")
        finally:
            db.close()
    else:
        db = SessionLocal()
        try:
            users = db.query(User).filter(User.telegram_id == None).all()
            for i, user in enumerate(users, start=1):
                user.telegram_id = 1000000 + i
            db.commit()
        except:
            db.rollback()
        finally:
            db.close()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String, nullable=True)
    is_pro = Column(Boolean, default=False)
    is_banned = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    subscriptions = relationship("Subscription", back_populates="user")
    payments = relationship("Payment", back_populates="user")


class Subscription(Base):
    __tablename__ = "subscriptions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String)
    amount = Column(Float)
    period = Column(String)
    next_payment_date = Column(DateTime)
    reminder_days = Column(Integer, default=1)
    user = relationship("User", back_populates="subscriptions")


class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    amount = Column(Float)
    date = Column(DateTime, default=datetime.utcnow)
    method = Column(String)
    user = relationship("User", back_populates="payments")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_or_create_user(db, telegram_id: int, username: str = None) -> User:
    user = db.query(User).filter(User.telegram_id == telegram_id).first()
    if not user:
        user = User(telegram_id=telegram_id, username=username)
        db.add(user)
        db.commit()
    elif username and user.username != username:
        user.username = username
        db.commit()
    return user


def get_user_subscriptions(db, user_id: int):
    return db.query(Subscription).filter(Subscription.user_id == user_id).all()


def add_subscription(db, user_id: int, title: str, amount: float, period: str, next_payment_date):
    sub = Subscription(
        user_id=user_id,
        title=title,
        amount=amount,
        period=period,
        next_payment_date=next_payment_date
    )
    db.add(sub)
    db.commit()
    return sub


def delete_subscription(db, sub_id: int):
    sub = db.query(Subscription).filter(Subscription.id == sub_id).first()
    if sub:
        db.delete(sub)
        db.commit()
        return True
    return False


def get_all_users(db):
    return db.query(User).all()


def get_active_subscriptions_for_reminder(db):
    return db.query(Subscription).all()


def get_user_by_telegram_id(db, telegram_id: int) -> User:
    return db.query(User).filter(User.telegram_id == telegram_id).first()


def get_recent_payments(db, limit: int = 10):
    return db.query(Payment).order_by(Payment.date.desc()).limit(limit).all()


def set_user_pro(db, user_id: int, is_pro: bool):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.is_pro = is_pro
        db.commit()
        return True
    return False


def ban_user(db, user_id: int):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.is_banned = True
        db.commit()
        return True
    return False


def unban_user(db, user_id: int):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.is_banned = False
        db.commit()
        return True
    return False


def get_user_by_username(db, username: str) -> User:
    return db.query(User).filter(User.username == username).first()


def add_payment(db, user_id: int, amount: float, method: str):
    payment = Payment(user_id=user_id, amount=amount, method=method)
    db.add(payment)
    db.commit()
    return payment


def count_users(db):
    return db.query(User).count()


def count_new_users_today(db):
    from datetime import timedelta
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    return db.query(User).filter(User.created_at >= today_start).count()


def count_pro_users(db):
    return db.query(User).filter(User.is_pro == True).count()


def get_all_subscriptions():
    db = SessionLocal()
    try:
        subs = db.query(Subscription).all()
        return [
            {
                "id": sub.id,
                "user_id": sub.user_id,
                "title": sub.title,
                "amount": sub.amount,
                "period": sub.period,
                "next_payment_date": sub.next_payment_date,
                "reminder_days": sub.reminder_days,
                "user_telegram_id": sub.user.telegram_id if sub.user else None
            }
            for sub in subs
        ]
    finally:
        db.close()


def get_user(user_id: int):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            return {
                "id": user.id,
                "telegram_id": user.telegram_id,
                "username": user.username,
                "is_pro": user.is_pro,
                "is_banned": user.is_banned
            }
        return None
    finally:
        db.close()

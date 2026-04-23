-- Таблица пользователей
CREATE TABLE IF NOT EXISTS users (
    id BIGINT PRIMARY KEY,
    username TEXT,
    is_pro BOOLEAN DEFAULT FALSE,
    is_banned BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Таблица подписок
CREATE TABLE IF NOT EXISTS subscriptions (
    id SERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(id) ON DELETE CASCADE,
    title TEXT,
    amount REAL,
    period TEXT,
    next_payment_date TIMESTAMP,
    reminder_days INTEGER DEFAULT 1
);

-- Таблица платежей
CREATE TABLE IF NOT EXISTS payments (
    id SERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(id) ON DELETE CASCADE,
    amount REAL,
    date TIMESTAMP DEFAULT NOW(),
    method TEXT
);

-- Включить RLS
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE subscriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments ENABLE ROW LEVEL SECURITY;

-- Разрешения для всех
GRANT ALL ON users TO postgres;
GRANT ALL ON subscriptions TO postgres;
GRANT ALL ON payments TO postgres;
GRANT ALL ON SEQUENCE subscriptions_id_seq TO postgres;
GRANT ALL ON SEQUENCE payments_id_seq TO postgres;
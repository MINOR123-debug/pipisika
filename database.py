import sqlite3
import os
from datetime import timedelta
from datetime import datetime
from typing import Optional, List, Tuple, Dict, Any
import logging
import uuid

logger = logging.getLogger(__name__)

DB_PATH = "sisika_bot.db"

def init_db():
    """Ініціалізація бази даних з структурованими таблицями"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 📊 ТАБЛИЦЯ КОРИСТУВАЧІВ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            created_at TEXT,
            total_coins INTEGER DEFAULT 0,
            total_games INTEGER DEFAULT 0,
            last_active TEXT,
            language_code TEXT DEFAULT 'uk',
            referral_code TEXT UNIQUE,
            referred_by INTEGER,
            total_referrals INTEGER DEFAULT 0
        )
    ''')
    
    # 💎 ТАБЛИЦЯ ПІДПИСОК
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            subscription_type TEXT,
            status TEXT DEFAULT 'active',
            starts_at TEXT,
            expires_at TEXT,
            created_at TEXT,
            updated_at TEXT,
            payment_method TEXT DEFAULT 'stars',
            transaction_id TEXT,
            stars_amount INTEGER DEFAULT 0,
            bonus_coins INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    ''')
    
    # ⭐ ТАБЛИЦЯ STARS ПЛАТЕЖІВ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stars_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            subscription_type TEXT,
            stars_amount INTEGER,
            bonus_coins INTEGER,
            status TEXT DEFAULT 'completed',
            created_at TEXT,
            transaction_id TEXT,
            receipt_sent BOOLEAN DEFAULT 0,
            invoice_payload TEXT,
            telegram_payment_charge_id TEXT,
            provider_payment_charge_id TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    ''')
    
    # 👑 ТАБЛИЦЯ АДМІНІВ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            role TEXT DEFAULT 'moderator',
            permissions TEXT DEFAULT 'basic',
            created_at TEXT,
            last_active TEXT,
            is_active BOOLEAN DEFAULT 1
        )
    ''')
    
    # 🎮 ТАБЛИЦЯ РОЗМІРІВ ПО ЧАТАХ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_sizes (
            user_id INTEGER,
            chat_id INTEGER,
            sisika_size INTEGER DEFAULT 0,
            last_play_date TEXT,
            daily_streak INTEGER DEFAULT 0,
            last_streak_date TEXT,
            premium_bonus_applied BOOLEAN DEFAULT 0,
            PRIMARY KEY (user_id, chat_id)
        )
    ''')
    
    # 💬 ТАБЛИЦЯ ЧАТІВ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chats (
            chat_id INTEGER PRIMARY KEY,
            chat_title TEXT,
            created_at TEXT,
            last_active TEXT,
            total_games INTEGER DEFAULT 0,
            is_active BOOLEAN DEFAULT 1
        )
    ''')
    
    # 🎁 ТАБЛИЦЯ ПРОМОКОДІВ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS promocodes (
            code TEXT PRIMARY KEY,
            bonus_size INTEGER,
            uses_left INTEGER,
            expires_at TEXT,
            created_by INTEGER,
            created_at TEXT,
            is_active BOOLEAN DEFAULT 1,
            promo_type TEXT DEFAULT 'size'  -- 'size', 'coins', 'subscription'
        )
    ''')
    
    # 📈 ТАБЛИЦЯ СТАТИСТИКИ ПЛАТЕЖІВ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS payment_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            subscription_type TEXT,
            amount REAL,
            currency TEXT DEFAULT 'EUR',
            status TEXT DEFAULT 'completed',
            created_at TEXT,
            stars_amount INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    ''')
    
    # 🔔 ТАБЛИЦЯ СПОВІЩЕНЬ ПРО ПІДПИСКИ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS subscription_announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            subscription_type TEXT,
            announcement_type TEXT,
            chat_id INTEGER,
            message_id INTEGER,
            created_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    ''')
    
    # 🎯 ТАБЛИЦЯ БОНУСІВ ТА АКЦІЙ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_bonuses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            bonus_type TEXT,  -- 'daily', 'referral', 'streak', 'promo', 'subscription'
            bonus_coins INTEGER,
            bonus_size INTEGER,
            description TEXT,
            created_at TEXT,
            expires_at TEXT,
            is_used BOOLEAN DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    ''')
    
    # 🤝 ТАБЛИЦЯ РЕФЕРАЛЬНОЇ СИСТЕМИ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referrer_id INTEGER,
            referred_id INTEGER,
            status TEXT DEFAULT 'pending',  -- 'pending', 'completed', 'rewarded'
            reward_coins INTEGER DEFAULT 0,
            created_at TEXT,
            completed_at TEXT,
            FOREIGN KEY (referrer_id) REFERENCES users (user_id),
            FOREIGN KEY (referred_id) REFERENCES users (user_id),
            UNIQUE(referred_id)
        )
    ''')
    
    # 📊 ТАБЛИЦЯ СТАТИСТИКИ ВИНАГОРОД
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reward_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            reward_type TEXT,  -- 'game', 'daily_login', 'streak', 'referral', 'subscription'
            coins_earned INTEGER,
            size_increase INTEGER,
            created_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    ''')
    
    # 💫 ТАБЛИЦЯ ЩОДЕННИХ НАГОРОД
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS daily_rewards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            reward_date TEXT,
            streak_count INTEGER DEFAULT 1,
            coins_rewarded INTEGER,
            size_bonus INTEGER,
            claimed_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id),
            UNIQUE(user_id, reward_date)
        )
    ''')

    # 🎯 ТАБЛИЦЯ ПАРТНЕРІВ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS partners (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            partner_code TEXT UNIQUE NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            created_at TEXT NOT NULL,
            total_earned_coins INTEGER DEFAULT 0,
            total_referrals INTEGER DEFAULT 0,
            total_conversions INTEGER DEFAULT 0,
            last_activity TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    ''')
    
    # 📊 ТАБЛИЦЯ РЕФЕРАЛІВ ПАРТНЕРІВ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS partner_referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            partner_id INTEGER NOT NULL,
            referred_user_id INTEGER NOT NULL,
            partner_code TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            visit_count INTEGER DEFAULT 1,
            first_visit_at TEXT NOT NULL,
            last_visit_at TEXT,
            converted_at TEXT,
            conversion_type TEXT,
            conversion_value INTEGER DEFAULT 0,
            reward_coins INTEGER DEFAULT 0,
            rewarded_at TEXT,
            FOREIGN KEY (partner_id) REFERENCES partners (user_id),
            FOREIGN KEY (referred_user_id) REFERENCES users (user_id),
            UNIQUE(referred_user_id)
        )
    ''')
    
    # 🔗 ТАБЛИЦЯ ПАРТНЕРСЬКИХ ПОСИЛАНЬ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS partner_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            partner_id INTEGER NOT NULL,
            link_code TEXT UNIQUE NOT NULL,
            campaign_name TEXT DEFAULT 'main',
            target_url TEXT,
            total_clicks INTEGER DEFAULT 0,
            total_conversions INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            FOREIGN KEY (partner_id) REFERENCES partners (user_id)
        )
    ''')
    
    # 💰 ТАБЛИЦЯ ВИПЛАТ ПАРТНЕРІВ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS partner_payouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            partner_id INTEGER NOT NULL,
            amount_coins INTEGER NOT NULL,
            payout_type TEXT DEFAULT 'referral',
            description TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (partner_id) REFERENCES partners (user_id)
        )
    ''')
    
    conn.commit()
    # --- МІГРАЦІЯ: переконаємось, що колонка last_active присутня в chats (старі схеми могли її не мати)
    try:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(chats)")
        cols = [row[1] for row in cursor.fetchall()]
        if 'last_active' not in cols:
            cursor.execute("ALTER TABLE chats ADD COLUMN last_active TEXT")
            conn.commit()
            logger.info("Міграція: додано колонку 'last_active' в таблицю chats")
    except Exception:
        pass

    # --- МІГРАЦІЯ: переконаємось, що таблиця subscriptions містить очікувані колонки
    try:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(subscriptions)")
        subs_cols = [row[1] for row in cursor.fetchall()]
        if 'payment_method' not in subs_cols:
            cursor.execute("ALTER TABLE subscriptions ADD COLUMN payment_method TEXT DEFAULT 'stars'")
            conn.commit()
            logger.info("Міграція: додано колонку 'payment_method' в таблицю subscriptions")
        if 'stars_amount' not in subs_cols:
            cursor.execute("ALTER TABLE subscriptions ADD COLUMN stars_amount INTEGER DEFAULT 0")
            conn.commit()
            logger.info("Міграція: додано колонку 'stars_amount' в таблицю subscriptions")
        if 'bonus_coins' not in subs_cols:
            cursor.execute("ALTER TABLE subscriptions ADD COLUMN bonus_coins INTEGER DEFAULT 0")
            conn.commit()
            logger.info("Міграція: додано колонку 'bonus_coins' в таблицю subscriptions")
    except Exception:
        pass

    conn.close()
    logger.info("✅ Оновлена структурована база даних ініціалізована")

# 👤 ФУНКЦІЇ ДЛЯ КОРИСТУВАЧІВ
def get_user_data(user_id: int) -> Optional[tuple]:
    """Отримати дані користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user

def update_user_data(user_id: int, username: str, first_name: str, last_name: str):
    """Оновити дані користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    user_data = get_user_data(user_id)
    
    if user_data:
        cursor.execute('''
            UPDATE users SET username = ?, first_name = ?, last_name = ?, last_active = ?
            WHERE user_id = ?
        ''', (username, first_name, last_name, datetime.now().isoformat(), user_id))
    else:
        cursor.execute('''
            INSERT INTO users 
            (user_id, username, first_name, last_name, created_at, last_active)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, username, first_name, last_name, datetime.now().isoformat(), datetime.now().isoformat()))
    
    conn.commit()
    conn.close()

def add_user_coins(user_id: int, coins: int):
    """Додати монети користувачу"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET total_coins = total_coins + ? WHERE user_id = ?",
        (coins, user_id)
    )
    conn.commit()
    conn.close()

def get_user_total_coins(user_id: int) -> int:
    """Отримати загальну кількість монет користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT total_coins FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else 0

# 💎 ФУНКЦІЇ ДЛЯ ПІДПИСОК
def get_user_subscription(user_id: int) -> Dict:
    """Отримати інформацію про активну підписку користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM subscriptions 
        WHERE user_id = ? AND status = 'active' AND expires_at > ?
        ORDER BY expires_at DESC 
        LIMIT 1
    ''', (user_id, datetime.now().isoformat()))
    
    subscription = cursor.fetchone()
    conn.close()
    
    if subscription:
        # Безпечне зчитування полів на випадок, якщо схема стара або колонки відсутні
        def get_col(idx, default=None):
            try:
                return subscription[idx]
            except Exception:
                return default

        return {
            'id': get_col(0),
            'user_id': get_col(1),
            'type': get_col(2),
            'status': get_col(3),
            'starts_at': get_col(4),
            'until': get_col(5),
            'created_at': get_col(6),
            'payment_method': get_col(8, 'stars'),
            'stars_amount': get_col(10, 0),
            'bonus_coins': get_col(11, 0),
            'is_active': True
        }
    else:
        return {'type': 'none', 'until': None, 'is_active': False}

def update_subscription(user_id: int, sub_type: str, duration_days: int, payment_method: str = 'stars', stars_amount: int = 0, bonus_coins: int = 0):
    """Оновити або створити підписку користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    starts_at = datetime.now()
    expires_at = starts_at + timedelta(days=duration_days)
    
    # Деактивуємо старі активні підписки
    cursor.execute('''
        UPDATE subscriptions SET status = 'expired', updated_at = ?
        WHERE user_id = ? AND status = 'active'
    ''', (datetime.now().isoformat(), user_id))
    
    # Створюємо нову підписку
    cursor.execute('''
        INSERT INTO subscriptions 
        (user_id, subscription_type, status, starts_at, expires_at, created_at, updated_at, payment_method, stars_amount, bonus_coins)
        VALUES (?, ?, 'active', ?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, sub_type, starts_at.isoformat(), expires_at.isoformat(), 
          datetime.now().isoformat(), datetime.now().isoformat(), payment_method, stars_amount, bonus_coins))
    
    # Додаємо запис в статистику платежів
    if payment_method == 'stars':
        cursor.execute('''
            INSERT INTO payment_stats 
            (user_id, subscription_type, amount, stars_amount, status, created_at)
            VALUES (?, ?, ?, ?, 'completed', ?)
        ''', (user_id, sub_type, stars_amount * 0.01, stars_amount, datetime.now().isoformat()))
    
    conn.commit()
    conn.close()
    return True

def get_subscription_stats():
    """Отримати статистику підписок"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Активні підписки
    cursor.execute('''
        SELECT subscription_type, COUNT(*) FROM subscriptions 
        WHERE status = 'active' AND expires_at > ?
        GROUP BY subscription_type
    ''', (datetime.now().isoformat(),))
    active_stats = cursor.fetchall()
    
    # Загальна кількість підписок
    cursor.execute("SELECT COUNT(*) FROM subscriptions")
    total_subs = cursor.fetchone()[0]
    
    # Нові підписки за тиждень
    cursor.execute('''
        SELECT COUNT(*) FROM subscriptions 
        WHERE created_at >= datetime('now', '-7 days')
    ''')
    new_this_week = cursor.fetchone()[0]
    
    # Доходи в Stars
    cursor.execute('''
        SELECT SUM(stars_amount) FROM payment_stats 
        WHERE status = 'completed'
    ''')
    total_revenue_stars = cursor.fetchone()[0] or 0
    
    conn.close()
    
    return {
        'active_stats': dict(active_stats),
        'total_subs': total_subs,
        'new_this_week': new_this_week,
        'total_revenue_stars': total_revenue_stars
    }

def get_all_subscribers():
    """Отримати всіх активних підписників"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT DISTINCT user_id FROM subscriptions 
        WHERE status = 'active' AND expires_at > ?
    ''', (datetime.now().isoformat(),))
    subscribers = [row[0] for row in cursor.fetchall()]
    conn.close()
    return subscribers

# ⭐ ФУНКЦІЇ ДЛЯ STARS ПЛАТЕЖІВ
def save_stars_payment(user_id: int, subscription_type: str, stars_amount: int, bonus_coins: int, 
                      transaction_id: str = None, invoice_payload: str = None,
                      telegram_payment_charge_id: str = None, provider_payment_charge_id: str = None):
    """Зберегти інформацію про Stars платіж"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO stars_payments 
        (user_id, subscription_type, stars_amount, bonus_coins, status, created_at, 
         transaction_id, invoice_payload, telegram_payment_charge_id, provider_payment_charge_id)
        VALUES (?, ?, ?, ?, 'completed', ?, ?, ?, ?, ?)
    ''', (user_id, subscription_type, stars_amount, bonus_coins, datetime.now().isoformat(),
          transaction_id, invoice_payload, telegram_payment_charge_id, provider_payment_charge_id))
    
    conn.commit()
    conn.close()
    return True

def get_user_stars_payments(user_id: int):
    """Отримати історію Stars платежів користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM stars_payments 
        WHERE user_id = ? 
        ORDER BY created_at DESC
        LIMIT 10
    ''', (user_id,))
    payments = cursor.fetchall()
    conn.close()
    return payments

def get_total_stars_revenue():
    """Отримати загальний дохід у Stars"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT SUM(stars_amount) FROM stars_payments 
        WHERE status = 'completed'
    ''')
    total = cursor.fetchone()[0] or 0
    conn.close()
    return total

# 🎯 ФУНКЦІЇ ДЛЯ БОНУСІВ ТА ВИНАГОРОД
def add_user_bonus(user_id: int, bonus_type: str, bonus_coins: int = 0, bonus_size: int = 0, 
                  description: str = "", expires_days: int = 30):
    """Додати бонус користувачу"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    expires_at = datetime.now() + timedelta(days=expires_days)
    
    cursor.execute('''
        INSERT INTO user_bonuses 
        (user_id, bonus_type, bonus_coins, bonus_size, description, created_at, expires_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, bonus_type, bonus_coins, bonus_size, description, 
          datetime.now().isoformat(), expires_at.isoformat()))
    
    # Якщо є монети, додаємо їх користувачу
    if bonus_coins > 0:
        add_user_coins(user_id, bonus_coins)
    
    conn.commit()
    conn.close()
    return True

def get_active_user_bonuses(user_id: int):
    """Отримати активні бонуси користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM user_bonuses 
        WHERE user_id = ? AND is_used = 0 AND expires_at > ?
        ORDER BY created_at DESC
    ''', (user_id, datetime.now().isoformat()))
    bonuses = cursor.fetchall()
    conn.close()
    return bonuses

def use_bonus(bonus_id: int):
    """Позначити бонус як використаний"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE user_bonuses SET is_used = 1 
        WHERE id = ?
    ''', (bonus_id,))
    conn.commit()
    conn.close()
    return True

# 🤝 ФУНКЦІЇ РЕФЕРАЛЬНОЇ СИСТЕМИ
def create_referral_code(user_id: int, code: str):
    """Створити реферальний код для користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            UPDATE users SET referral_code = ? 
            WHERE user_id = ?
        ''', (code, user_id))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_user_by_referral_code(code: str):
    """Отримати користувача за реферальним кодом"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT user_id, username FROM users 
        WHERE referral_code = ?
    ''', (code,))
    user = cursor.fetchone()
    conn.close()
    return user

def add_referral(referrer_id: int, referred_id: int):
    """Додати реферальне посилання"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO referrals (referrer_id, referred_id, created_at)
        VALUES (?, ?, ?)
    ''', (referrer_id, referred_id, datetime.now().isoformat()))
    
    # Оновлюємо кількість рефералів у користувача
    cursor.execute('''
        UPDATE users SET total_referrals = total_referrals + 1 
        WHERE user_id = ?
    ''', (referrer_id,))
    
    conn.commit()
    conn.close()
    return True

def complete_referral(referred_id: int, reward_coins: int = 50):
    """Завершити реферал та нагородити користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE referrals SET status = 'completed', reward_coins = ?, completed_at = ?
        WHERE referred_id = ? AND status = 'pending'
    ''', (reward_coins, datetime.now().isoformat(), referred_id))
    
    # Знаходимо того, хто запросив
    cursor.execute('''
        SELECT referrer_id FROM referrals 
        WHERE referred_id = ?
    ''', (referred_id,))
    result = cursor.fetchone()
    
    if result:
        referrer_id = result[0]
        # Нагороджуємо того, хто запросив
        add_user_coins(referrer_id, reward_coins)
        add_user_bonus(referrer_id, 'referral', reward_coins, 0, f"Нагорода за запрошення друга")
        
        # Нагороджуємо нового користувача
        add_user_coins(referred_id, reward_coins // 2)
        add_user_bonus(referred_id, 'referral', reward_coins // 2, 0, f"Бонус за реєстрацію по запрошенню")
    
    conn.commit()
    conn.close()
    return True

# 💫 ФУНКЦІЇ ЩОДЕННИХ НАГОРОД
def claim_daily_reward(user_id: int, coins_rewarded: int, size_bonus: int, streak_count: int = 1):
    """Отримати щоденну нагороду"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    today = datetime.now().date().isoformat()
    
    cursor.execute('''
        INSERT OR REPLACE INTO daily_rewards 
        (user_id, reward_date, streak_count, coins_rewarded, size_bonus, claimed_at)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, today, streak_count, coins_rewarded, size_bonus, datetime.now().isoformat()))
    
    # Додаємо монети користувачу
    if coins_rewarded > 0:
        add_user_coins(user_id, coins_rewarded)
    
    conn.commit()
    conn.close()
    return True

def get_user_daily_reward(user_id: int):
    """Отримати сьогоднішню нагороду користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    today = datetime.now().date().isoformat()
    
    cursor.execute('''
        SELECT * FROM daily_rewards 
        WHERE user_id = ? AND reward_date = ?
    ''', (user_id, today))
    reward = cursor.fetchone()
    conn.close()
    return reward

def get_user_streak(user_id: int):
    """Отримати поточний стрик користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT streak_count FROM daily_rewards 
        WHERE user_id = ? 
        ORDER BY reward_date DESC 
        LIMIT 1
    ''', (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else 0

# 📊 ФУНКЦІЇ СТАТИСТИКИ ВИНАГОРОД
def add_reward_stat(user_id: int, reward_type: str, coins_earned: int = 0, size_increase: int = 0):
    """Додати запис про винагороду"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO reward_stats 
        (user_id, reward_type, coins_earned, size_increase, created_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, reward_type, coins_earned, size_increase, datetime.now().isoformat()))
    
    conn.commit()
    conn.close()
    return True

def get_user_reward_stats(user_id: int, days: int = 30):
    """Отримати статистику винагород користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT reward_type, SUM(coins_earned), SUM(size_increase) 
        FROM reward_stats 
        WHERE user_id = ? AND created_at >= datetime('now', ?)
        GROUP BY reward_type
    ''', (user_id, f'-{days} days'))
    stats = cursor.fetchall()
    conn.close()
    return stats

# 👑 ФУНКЦІЇ ДЛЯ АДМІНІВ
def add_admin(user_id: int, username: str, first_name: str, last_name: str, role: str = 'moderator'):
    """Додати адміністратора"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT OR REPLACE INTO admins 
        (user_id, username, first_name, last_name, role, created_at, last_active)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, username, first_name, last_name, role, 
          datetime.now().isoformat(), datetime.now().isoformat()))
    
    conn.commit()
    conn.close()
    return True

def remove_admin(user_id: int):
    """Видалити адміністратора"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM admins WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    return True

def is_admin(user_id: int) -> bool:
    """Перевірити чи є користувач адміном"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT user_id FROM admins 
        WHERE user_id = ? AND is_active = 1
    ''', (user_id,))
    result = cursor.fetchone() is not None
    conn.close()
    return result

def get_all_admins():
    """Отримати всіх адміністраторів"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT user_id, username, first_name, last_name, role, is_active FROM admins
    ''')
    admins = cursor.fetchall()
    conn.close()
    return admins

def get_admin_role(user_id: int):
    """Повернути роль адміністратора (role) та статус is_active, або None якщо не адмін"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT role, is_active FROM admins WHERE user_id = ?
    ''', (user_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {'role': row[0], 'is_active': bool(row[1])}
    return None
    cursor.execute("SELECT * FROM admins WHERE is_active = 1")
    admins = cursor.fetchall()
    conn.close()
    return admins

# 🎮 ФУНКЦІЇ ДЛЯ РОЗМІРІВ ТА ГРИ
def get_user_size_data(user_id: int, chat_id: int) -> Optional[tuple]:
    """Отримати дані розміру користувача в конкретному чаті"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM user_sizes WHERE user_id = ? AND chat_id = ?", 
        (user_id, chat_id)
    )
    data = cursor.fetchone()
    conn.close()
    return data

def update_user_size_data(user_id: int, chat_id: int, sisika_size: int, 
                         increment_games: bool = False, update_streak: bool = False,
                         premium_bonus: bool = False):
    """Оновити дані розміру користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    size_data = get_user_size_data(user_id, chat_id)
    
    # Обробка стрику
    daily_streak = 0
    last_streak_date = None
    
    if size_data:
        daily_streak = size_data[4]
        last_streak_date = size_data[5]
        
        if update_streak:
            today = datetime.now().date()
            last_play = datetime.fromisoformat(last_streak_date).date() if last_streak_date else None
            
            if last_play == today - timedelta(days=1):
                daily_streak += 1
            elif last_play != today:
                daily_streak = 1
            last_streak_date = datetime.now().isoformat()
    
    cursor.execute('''
        INSERT OR REPLACE INTO user_sizes 
        (user_id, chat_id, sisika_size, last_play_date, daily_streak, last_streak_date, premium_bonus_applied)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, chat_id, sisika_size, datetime.now().isoformat(),
          daily_streak, last_streak_date or datetime.now().isoformat(), 
          1 if premium_bonus else 0))
    
    # Оновлення загальної статистики
    if increment_games:
        cursor.execute('''
            UPDATE users SET total_games = total_games + 1, last_active = ?
            WHERE user_id = ?
        ''', (datetime.now().isoformat(), user_id))
        
        # Оновлення чату
        cursor.execute('''
            INSERT OR REPLACE INTO chats (chat_id, chat_title, created_at, last_active, total_games)
            VALUES (?, ?, ?, ?, COALESCE((SELECT total_games FROM chats WHERE chat_id = ?), 0) + 1)
        ''', (chat_id, "Chat", datetime.now().isoformat(), datetime.now().isoformat(), chat_id))
    
    conn.commit()
    conn.close()

def get_chat_top(chat_id: int, limit: int = 10) -> List[tuple]:
    """Отримати топ гравців чату"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT us.user_id, u.username, u.first_name, u.last_name, us.sisika_size 
        FROM user_sizes us
        JOIN users u ON us.user_id = u.user_id
        WHERE us.chat_id = ? 
        ORDER BY us.sisika_size DESC 
        LIMIT ?
    ''', (chat_id, limit))
    top = cursor.fetchall()
    conn.close()
    return top

def get_global_top(limit: int = 10) -> List[tuple]:
    """Отримати глобальний топ"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT u.user_id, u.username, u.first_name, u.last_name, 
               SUM(us.sisika_size) as total_size
        FROM users u
        JOIN user_sizes us ON u.user_id = us.user_id
        GROUP BY u.user_id, u.username, u.first_name, u.last_name
        ORDER BY total_size DESC 
        LIMIT ?
    ''', (limit,))
    top = cursor.fetchall()
    conn.close()
    return top

def get_user_position(user_id: int, chat_id: int) -> int:
    """Отримати позицію користувача в чаті"""
    top = get_chat_top(chat_id, 1000)
    for i, (uid, username, first_name, last_name, size) in enumerate(top, 1):
        if uid == user_id:
            return i
    return len(top) + 1

def get_global_user_position(user_id: int) -> int:
    """Отримати глобальну позицію користувача"""
    top = get_global_top(1000)
    for i, (uid, username, first_name, last_name, total_size) in enumerate(top, 1):
        if uid == user_id:
            return i
    return len(top) + 1

# 💬 ФУНКЦІЇ ДЛЯ ЧАТІВ
def get_all_chats() -> List[Dict[str, Any]]:
    """Отримати всі чати з інформацією"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT chat_id, chat_title, created_at, last_active, total_games FROM chats WHERE is_active = 1")
    chats_data = cursor.fetchall()
    conn.close()
    
    chats = []
    for chat in chats_data:
        chats.append({
            'chat_id': chat[0],
            'chat_title': chat[1],
            'created_at': chat[2],
            'last_active': chat[3],
            'total_games': chat[4]
        })
    return chats

def update_chat_info(chat_id: int, chat_title: str):
    """Оновити інформацію про чат"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT OR REPLACE INTO chats (chat_id, chat_title, created_at, last_active, is_active)
        VALUES (?, ?, COALESCE((SELECT created_at FROM chats WHERE chat_id = ?), ?), ?, 1)
    ''', (chat_id, chat_title, chat_id, datetime.now().isoformat(), datetime.now().isoformat()))
    
    conn.commit()
    conn.close()

# 📊 ФУНКЦІЇ СТАТИСТИКИ
def get_bot_stats() -> Dict[str, Any]:
    """Отримати статистику бота"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(DISTINCT chat_id) FROM chats WHERE is_active = 1")
    chats_count = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM users")
    users_count = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT SUM(sisika_size) FROM user_sizes")
    total_size = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM user_sizes WHERE DATE(last_play_date) = DATE('now')")
    today_plays = cursor.fetchone()[0] or 0
    
    cursor.execute('''
        SELECT COUNT(DISTINCT user_id) FROM subscriptions 
        WHERE status = 'active' AND expires_at > ?
    ''', (datetime.now().isoformat(),))
    premium_users = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT SUM(total_games) FROM users")
    total_games = cursor.fetchone()[0] or 0
    
    # Статистика підписок
    sub_stats = get_subscription_stats()
    
    # Статистика Stars
    total_stars = get_total_stars_revenue()
    
    conn.close()
    
    return {
        'chats_count': chats_count,
        'users_count': users_count,
        'total_size': total_size,
        'today_plays': today_plays,
        'premium_users': premium_users,
        'total_games': total_games,
        'total_stars_revenue': total_stars,
        'subscription_stats': sub_stats
    }

def reset_all_sizes():
    """Скинути всі розміри"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE user_sizes SET sisika_size = 0, premium_bonus_applied = 0")
    conn.commit()
    conn.close()
    logger.info("✅ Всі розміри скинуті")
    return True

# 🎁 ФУНКЦІЇ ДЛЯ ПРОМОКОДІВ
def create_promocode(code: str, bonus_size: int, uses_left: int, expires_at: str, created_by: int, promo_type: str = 'size'):
    """Створити промокод"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO promocodes 
        (code, bonus_size, uses_left, expires_at, created_by, created_at, promo_type)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (code, bonus_size, uses_left, expires_at, created_by, datetime.now().isoformat(), promo_type))
    
    conn.commit()
    conn.close()
    return True

def get_promocode(code: str):
    """Отримати інформацію про промокод"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM promocodes 
        WHERE code = ? AND is_active = 1 AND uses_left > 0 AND expires_at > ?
    ''', (code, datetime.now().isoformat()))
    promocode = cursor.fetchone()
    conn.close()
    return promocode

def use_promocode(code: str):
    """Використати промокод"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE promocodes SET uses_left = uses_left - 1 
        WHERE code = ? AND uses_left > 0
    ''', (code,))
    conn.commit()
    conn.close()
    return True

# 🆕 ДОДАТКОВІ ФУНКЦІЇ
def get_all_users() -> List[Dict[str, Any]]:
    """Отримати всіх користувачів"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id, username, first_name, last_name, created_at, total_games, last_active FROM users")
    users_data = cursor.fetchall()
    conn.close()
    
    users = []
    for user in users_data:
        users.append({
            'user_id': user[0],
            'username': user[1],
            'first_name': user[2],
            'last_name': user[3],
            'created_at': user[4],
            'total_games': user[5],
            'last_active': user[6]
        })
    return users

def get_user_stats(user_id: int) -> Dict[str, Any]:
    """Отримати детальну статистику користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Основна інформація
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user_data = cursor.fetchone()
    
    if not user_data:
        conn.close()
        return {}
    
    # Розміри по чатах
    cursor.execute('''
        SELECT chat_id, sisika_size, daily_streak, last_play_date 
        FROM user_sizes WHERE user_id = ?
    ''', (user_id,))
    sizes_data = cursor.fetchall()
    
    # Підписка
    subscription = get_user_subscription(user_id)
    
    # Бонуси
    bonuses = get_active_user_bonuses(user_id)
    
    # Stars платежі
    stars_payments = get_user_stars_payments(user_id)
    
    conn.close()
    
    return {
        'user_id': user_data[0],
        'username': user_data[1],
        'first_name': user_data[2],
        'last_name': user_data[3],
        'created_at': user_data[4],
        'total_coins': user_data[5],
        'total_games': user_data[6],
        'last_active': user_data[7],
        'referral_code': user_data[9],
        'total_referrals': user_data[11],
        'sizes': sizes_data,
        'subscription': subscription,
        'bonuses': bonuses,
        'stars_payments': stars_payments
    }

def reset_user_size(user_id: int, chat_id: int = None):
    """Скинути розмір користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    if chat_id:
        cursor.execute('''
            UPDATE user_sizes SET sisika_size = 0 
            WHERE user_id = ? AND chat_id = ?
        ''', (user_id, chat_id))
    else:
        cursor.execute('''
            UPDATE user_sizes SET sisika_size = 0 
            WHERE user_id = ?
        ''', (user_id,))
    
    conn.commit()
    conn.close()
    return True





















# 🤝 ФУНКЦІЇ ПАРТНЕРСЬКОЇ ПРОГРАМИ

def register_partner(user_id: int, username: str = "", first_name: str = "", last_name: str = "") -> bool:
    """Зареєструвати користувача як партнера"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Генерація унікального коду партнера
        partner_code = f"PARTNER_{user_id}_{uuid.uuid4().hex[:8].upper()}"
        
        cursor.execute('''
            INSERT INTO partners 
            (user_id, username, first_name, last_name, partner_code, created_at, last_activity)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, username, first_name, last_name, partner_code, 
              datetime.now().isoformat(), datetime.now().isoformat()))
        
        # Створення основного посилання
        cursor.execute('''
            INSERT INTO partner_links 
            (partner_id, link_code, campaign_name, target_url, created_at)
            VALUES (?, ?, 'main', ?, ?)
        ''', (user_id, partner_code, f"https://t.me/your_bot?start=ref_{partner_code}", 
              datetime.now().isoformat()))
        
        conn.commit()
        logger.info(f"✅ Зареєстровано партнера: {user_id} з кодом {partner_code}")
        return True
        
    except sqlite3.IntegrityError:
        logger.warning(f"⚠️ Користувач {user_id} вже є партнером")
        return False
    except Exception as e:
        logger.error(f"❌ Помилка реєстрації партнера {user_id}: {e}")
        return False
    finally:
        conn.close()

def get_partner(user_id: int) -> Optional[tuple]:
    """Отримати дані партнера"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM partners WHERE user_id = ?", (user_id,))
    partner = cursor.fetchone()
    conn.close()
    return partner

def is_partner(user_id: int) -> bool:
    """Перевірити чи є користувач партнером"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM partners WHERE user_id = ? AND is_active = 1", (user_id,))
    result = cursor.fetchone() is not None
    conn.close()
    return result

def process_partner_visit(referred_user_id: int, partner_code: str) -> bool:
    """Обробити відвідування по партнерському посиланню"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Знаходимо партнера за кодом
        cursor.execute('''
            SELECT user_id FROM partners 
            WHERE partner_code = ? AND is_active = 1
        ''', (partner_code,))
        result = cursor.fetchone()
        
        if not result:
            return False
            
        partner_id = result[0]
        
        # Перевіряємо, чи це новий реферал
        cursor.execute('''
            SELECT id FROM partner_referrals WHERE referred_user_id = ?
        ''', (referred_user_id,))
        if cursor.fetchone():
            # Оновлюємо лічильник відвідувань
            cursor.execute('''
                UPDATE partner_referrals 
                SET visit_count = visit_count + 1, last_visit_at = ?
                WHERE referred_user_id = ?
            ''', (datetime.now().isoformat(), referred_user_id))
        else:
            # Створюємо новий запис реферала
            cursor.execute('''
                INSERT INTO partner_referrals 
                (partner_id, referred_user_id, partner_code, first_visit_at, last_visit_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (partner_id, referred_user_id, partner_code, 
                  datetime.now().isoformat(), datetime.now().isoformat()))
            
            # Оновлюємо статистику партнера
            cursor.execute('''
                UPDATE partners SET 
                total_referrals = total_referrals + 1,
                last_activity = ?
                WHERE user_id = ?
            ''', (datetime.now().isoformat(), partner_id))
        
        # Оновлюємо кліки в посиланнях
        cursor.execute('''
            UPDATE partner_links SET 
            total_clicks = total_clicks + 1
            WHERE partner_id = ? AND is_active = 1
        ''', (partner_id,))
        
        conn.commit()
        logger.info(f"✅ Партнерське відвідування: {referred_user_id} від {partner_id}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Помилка обробки партнерського відвідування: {e}")
        return False
    finally:
        conn.close()

def process_partner_conversion(referred_user_id: int, conversion_type: str, conversion_value: int = 0) -> bool:
    """Обробити конверсію реферала (підписка, покупка)"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Знаходимо реферальний запис
        cursor.execute('''
            SELECT partner_id, id FROM partner_referrals 
            WHERE referred_user_id = ? AND status IN ('pending', 'active')
        ''', (referred_user_id,))
        result = cursor.fetchone()
        
        if not result:
            return False
            
        partner_id, referral_id = result
        
        # Розраховуємо винагороду
        reward_coins = calculate_referral_reward(conversion_type, conversion_value)
        
        # Оновлюємо реферальний запис
        cursor.execute('''
            UPDATE partner_referrals SET 
            status = 'converted',
            converted_at = ?,
            conversion_type = ?,
            conversion_value = ?,
            reward_coins = ?
            WHERE id = ?
        ''', (datetime.now().isoformat(), conversion_type, conversion_value, 
              reward_coins, referral_id))
        
        # Виплачуємо винагороду партнеру
        if reward_coins > 0:
            # Додаємо монети партнеру
            add_user_coins(partner_id, reward_coins)
            
            # Оновлюємо статистику партнера
            cursor.execute('''
                UPDATE partners SET 
                total_conversions = total_conversions + 1,
                total_earned_coins = total_earned_coins + ?,
                last_activity = ?
                WHERE user_id = ?
            ''', (reward_coins, datetime.now().isoformat(), partner_id))
            
            # Записуємо виплату
            cursor.execute('''
                INSERT INTO partner_payouts 
                (partner_id, amount_coins, payout_type, description, created_at)
                VALUES (?, ?, 'referral', ?, ?)
            ''', (partner_id, reward_coins, f"Конверсія: {conversion_type}", 
                  datetime.now().isoformat()))
            
            # Оновлюємо конверсії в посиланнях
            cursor.execute('''
                UPDATE partner_links SET 
                total_conversions = total_conversions + 1
                WHERE partner_id = ? AND is_active = 1
            ''', (partner_id,))
        
        conn.commit()
        logger.info(f"✅ Партнерська конверсія: {referred_user_id} - {conversion_type} на {conversion_value}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Помилка обробки партнерської конверсії: {e}")
        return False
    finally:
        conn.close()

def calculate_referral_reward(conversion_type: str, conversion_value: int) -> int:
    """Розрахувати винагороду за тип конверсії"""
    base_rewards = {
        'subscription': 100,      # За підписку
        'purchase': 50,           # За покупку
        'premium_purchase': 150,  # За преміум покупку
    }
    
    base_reward = base_rewards.get(conversion_type, 0)
    
    # Додаткові монети за вартість
    if conversion_value > 0:
        base_reward += conversion_value // 5  # 20% від суми
    
    return base_reward

def get_partner_stats(partner_id: int) -> Dict:
    """Отримати статистику партнера"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Основна статистика
        cursor.execute('''
            SELECT * FROM partners WHERE user_id = ?
        ''', (partner_id,))
        partner_data = cursor.fetchone()
        
        if not partner_data:
            return {}
        
        # Статистика по рефералах
        cursor.execute('''
            SELECT status, COUNT(*), SUM(conversion_value) 
            FROM partner_referrals 
            WHERE partner_id = ?
            GROUP BY status
        ''', (partner_id,))
        referral_stats = cursor.fetchall()
        
        # Статистика по посиланнях
        cursor.execute('''
            SELECT campaign_name, total_clicks, total_conversions 
            FROM partner_links 
            WHERE partner_id = ? AND is_active = 1
        ''', (partner_id,))
        links_stats = cursor.fetchall()
        
        # Останні виплати
        cursor.execute('''
            SELECT amount_coins, payout_type, created_at 
            FROM partner_payouts 
            WHERE partner_id = ? 
            ORDER BY created_at DESC 
            LIMIT 5
        ''', (partner_id,))
        payouts = cursor.fetchall()
        
        conn.close()
        
        return {
            'user_id': partner_data[0],
            'username': partner_data[1],
            'partner_code': partner_data[4],
            'is_active': bool(partner_data[5]),
            'created_at': partner_data[6],
            'total_earned_coins': partner_data[7],
            'total_referrals': partner_data[8],
            'total_conversions': partner_data[9],
            'last_activity': partner_data[10],
            'referral_breakdown': dict(referral_stats),
            'links': [
                {'campaign': link[0], 'clicks': link[1], 'conversions': link[2]}
                for link in links_stats
            ],
            'recent_payouts': [
                {'amount': payout[0], 'type': payout[1], 'date': payout[2]}
                for payout in payouts
            ]
        }
        
    except Exception as e:
        logger.error(f"❌ Помилка отримання статистики партнера {partner_id}: {e}")
        return {}
    finally:
        conn.close()

def create_partner_link(partner_id: int, campaign_name: str = "custom") -> str:
    """Створити додаткове партнерське посилання"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Отримуємо код партнера
        cursor.execute('SELECT partner_code FROM partners WHERE user_id = ?', (partner_id,))
        result = cursor.fetchone()
        
        if not result:
            return ""
            
        partner_code = result[0]
        link_code = f"{partner_code}_{campaign_name}"
        
        cursor.execute('''
            INSERT INTO partner_links 
            (partner_id, link_code, campaign_name, target_url, created_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (partner_id, link_code, campaign_name, 
              f"https://t.me/your_bot?start=ref_{link_code}", 
              datetime.now().isoformat()))
        
        conn.commit()
        return link_code
        
    except sqlite3.IntegrityError:
        logger.warning(f"⚠️ Посилання вже існує для партнера {partner_id}")
        return ""
    except Exception as e:
        logger.error(f"❌ Помилка створення посилання для партнера {partner_id}: {e}")
        return ""
    finally:
        conn.close()

def get_partner_links(partner_id: int) -> List[Dict]:
    """Отримати всі посилання партнера"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT link_code, campaign_name, total_clicks, total_conversions, created_at 
            FROM partner_links 
            WHERE partner_id = ? AND is_active = 1
            ORDER BY created_at DESC
        ''', (partner_id,))
        
        links = []
        for row in cursor.fetchall():
            conversion_rate = (row[3] / row[2] * 100) if row[2] > 0 else 0
            links.append({
                'code': row[0],
                'campaign': row[1],
                'clicks': row[2],
                'conversions': row[3],
                'created_at': row[4],
                'conversion_rate': round(conversion_rate, 1)
            })
        
        return links
        
    except Exception as e:
        logger.error(f"❌ Помилка отримання посилань партнера {partner_id}: {e}")
        return []
    finally:
        conn.close()

def get_top_partners(limit: int = 10) -> List[Dict]:
    """Отримати топ партнерів"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT 
                p.user_id,
                p.username,
                p.first_name,
                p.total_earned_coins,
                p.total_conversions,
                p.total_referrals
            FROM partners p
            WHERE p.is_active = 1
            ORDER BY p.total_earned_coins DESC
            LIMIT ?
        ''', (limit,))
        
        top_partners = []
        for row in cursor.fetchall():
            top_partners.append({
                'user_id': row[0],
                'username': row[1],
                'first_name': row[2],
                'earned_coins': row[3],
                'conversions': row[4],
                'referrals': row[5]
            })
        
        return top_partners
        
    except Exception as e:
        logger.error(f"❌ Помилка отримання топ партнерів: {e}")
        return []
    finally:
        conn.close()

def get_all_partners() -> List[Dict]:
    """Отримати всіх партнерів"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT 
                p.user_id,
                p.username,
                p.first_name,
                p.partner_code,
                p.is_active,
                p.total_earned_coins,
                p.total_referrals,
                p.total_conversions,
                p.created_at
            FROM partners p
            ORDER BY p.total_earned_coins DESC
        ''')
        
        partners = []
        for row in cursor.fetchall():
            partners.append({
                'user_id': row[0],
                'username': row[1],
                'first_name': row[2],
                'partner_code': row[3],
                'is_active': bool(row[4]),
                'earned_coins': row[5],
                'referrals': row[6],
                'conversions': row[7],
                'created_at': row[8]
            })
        
        return partners
        
    except Exception as e:
        logger.error(f"❌ Помилка отримання всіх партнерів: {e}")
        return []
    finally:
        conn.close()
















def delete_user_data(user_id: int):
    """Видалити всі дані користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM user_sizes WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM subscriptions WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM stars_payments WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM user_bonuses WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM referrals WHERE referrer_id = ? OR referred_id = ?", (user_id, user_id))
    cursor.execute("DELETE FROM daily_rewards WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM reward_stats WHERE user_id = ?", (user_id,))
    
    conn.commit()
    conn.close()
    return True

# Ініціалізуємо базу даних при імпорті
init_db()
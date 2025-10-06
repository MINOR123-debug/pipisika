import sqlite3
import os
from datetime import timedelta
from datetime import datetime
from typing import Optional, List, Tuple, Dict
import logging

logger = logging.getLogger(__name__)

DB_PATH = "sisika_bot.db"

def init_db():
    """Ініціалізація бази даних"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Таблиця користувачів
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            created_at TEXT,
            subscription_type TEXT DEFAULT 'none',
            subscription_until TEXT,
            total_coins INTEGER DEFAULT 0,
            total_games INTEGER DEFAULT 0
        )
    ''')
    
    # Таблиця розмірів по чатах
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_sizes (
            user_id INTEGER,
            chat_id INTEGER,
            sisika_size INTEGER DEFAULT 0,
            last_play_date TEXT,
            daily_streak INTEGER DEFAULT 0,
            last_streak_date TEXT,
            PRIMARY KEY (user_id, chat_id)
        )
    ''')
    
    # Таблиця чатів
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chats (
            chat_id INTEGER PRIMARY KEY,
            chat_title TEXT,
            created_at TEXT,
            last_active TEXT,
            total_games INTEGER DEFAULT 0
        )
    ''')
    
    # Таблиця промокодів
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS promocodes (
            code TEXT PRIMARY KEY,
            bonus_size INTEGER,
            uses_left INTEGER,
            expires_at TEXT,
            created_by INTEGER,
            created_at TEXT
        )
    ''')
    
    conn.commit()
    conn.close()
    logger.info("✅ База даних ініціалізована")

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
            UPDATE users SET username = ?, first_name = ?, last_name = ?
            WHERE user_id = ?
        ''', (username, first_name, last_name, user_id))
    else:
        cursor.execute('''
            INSERT INTO users 
            (user_id, username, first_name, last_name, created_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, username, first_name, last_name, datetime.now().isoformat()))
    
    conn.commit()
    conn.close()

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
                         increment_games: bool = False, update_streak: bool = False):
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
        (user_id, chat_id, sisika_size, last_play_date, daily_streak, last_streak_date)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, chat_id, sisika_size, datetime.now().isoformat(),
          daily_streak, last_streak_date or datetime.now().isoformat()))
    
    # Оновлення загальної статистики
    if increment_games:
        cursor.execute('''
            UPDATE users SET total_games = total_games + 1 
            WHERE user_id = ?
        ''', (user_id,))
        
        # Оновлення чату
        cursor.execute('''
            INSERT OR REPLACE INTO chats (chat_id, chat_title, created_at, last_active, total_games)
            VALUES (?, ?, ?, ?, COALESCE((SELECT total_games FROM chats WHERE chat_id = ?), 0) + 1)
        ''', (chat_id, "Chat", datetime.now().isoformat(), datetime.now().isoformat(), chat_id))
    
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

def get_user_subscription(user_id: int) -> Dict:
    """Отримати інформацію про підписку користувача"""
    user_data = get_user_data(user_id)
    if not user_data:
        return {'type': 'none', 'until': None, 'is_active': False}
    
    sub_type = user_data[5]
    sub_until = user_data[6]
    
    is_active = sub_until and datetime.fromisoformat(sub_until) > datetime.now()
    
    return {
        'type': sub_type if is_active else 'none',
        'until': sub_until if is_active else None,
        'is_active': is_active
    }

def update_subscription(user_id: int, sub_type: str, duration_days: int):
    """Оновити підписку користувача"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    new_until = (datetime.now() + timedelta(days=duration_days)).isoformat()
    
    cursor.execute(
        "UPDATE users SET subscription_type = ?, subscription_until = ? WHERE user_id = ?",
        (sub_type, new_until, user_id)
    )
    
    conn.commit()
    conn.close()
    return True

def get_all_chats() -> List[int]:
    """Отримати всі чати"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT chat_id FROM chats")
    chats = [row[0] for row in cursor.fetchall()]
    conn.close()
    return chats

def get_bot_stats():
    """Отримати статистику бота"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(DISTINCT chat_id) FROM chats")
    chats_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM users")
    users_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT SUM(sisika_size) FROM user_sizes")
    total_size = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM user_sizes WHERE DATE(last_play_date) = DATE('now')")
    today_plays = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM users WHERE subscription_type != 'none'")
    premium_users = cursor.fetchone()[0]
    
    cursor.execute("SELECT SUM(total_games) FROM users")
    total_games = cursor.fetchone()[0] or 0
    
    conn.close()
    
    return {
        'chats_count': chats_count,
        'users_count': users_count,
        'total_size': total_size,
        'today_plays': today_plays,
        'premium_users': premium_users,
        'total_games': total_games
    }

def reset_all_sizes():
    """Скинути всі розміри"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE user_sizes SET sisika_size = 0")
    conn.commit()
    conn.close()
    return True
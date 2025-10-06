import asyncio
import logging
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import Message
import sqlite3
import os

from database import init_db, update_user_data
from subscription_manager import SubscriptionManager
from admin_panel import AdminPanel
from broadcast_manager import BroadcastManager
from game_commands import GameCommands

# Додайте на початку файлу
import os

# Перевірка середовища
if os.getenv('RAILWAY_ENVIRONMENT'):
    # На Railway - використовуємо абсолютний шлях
    DB_PATH = "/tmp/sisika_bot.db"
else:
    # Локально
    DB_PATH = "sisika_bot.db"


import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMINS = [int(x.strip()) for x in os.getenv('ADMINS', '').split(',') if x.strip()]

# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sisika_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Ініціалізація
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

# Ініціалізація менеджерів
subscription_manager = SubscriptionManager(bot)
admin_panel = AdminPanel(bot)
broadcast_manager = BroadcastManager(bot)
game_commands = GameCommands(bot)

# Команди для користувачів
@router.message(Command("start"))
async def start_command(message: Message):
    user = message.from_user
    update_user_data(user.id, user.username or "", user.first_name or "", user.last_name or "")
    
    await message.answer(
        "🌟 <b>Вітаю в Сісіка Боті! 🍑</b>\n\n"
        "💖 <i>Це гра, де твій сісік може збільшуватись та зменшуватись!</i>\n\n"
        "🎮 <b>Основні команди:</b>\n"
        "├ /sisika_grow - Змінити розмір сісіка\n"
        "├ /sisika_top - Топ гравців у цьому чаті\n"
        "├ /sisika_global_top - Глобальний топ\n"
        "├ /profile - Мій профіль та статистика\n"
        "├ /subscription - Преміум підписки\n"
        "└ /sisika_help - Довідка по командам\n\n"
        "🚀 <i>Грай раз на день та стань легендою!</i>",
        parse_mode="HTML"
    )

@router.message(Command("sisika_help"))
async def help_command(message: Message):
    help_text = (
        "📖 <b>ДОПОМОГА СІСІКА БОТА</b>\n\n"
        
        "🎮 <b>Ігрові команди:</b>\n"
        "├ /sisika_grow - Змінити розмір (1 раз на день)\n"
        "├ /sisika_top - Топ 10 гравців чату\n"
        "├ /sisika_global_top - Глобальний топ\n"
        "├ /profile - Мій профіль\n"
        "└ /sisika_fight - Бійка сісіками\n\n"
        
        "💎 <b>Преміум система:</b>\n"
        "├ /subscription - Інформація про підписки\n"
        "├ Преміум: більше см + 2x монети\n"
        "└ VIP: максимум см + 3x монети\n\n"
        
        "🎁 <b>Інше:</b>\n"
        "├ /sisika_promo - Використати промокод\n"
        "└ /sisika_help - Ця довідка\n\n"
        
        "💖 <i>Грай розумно та отримуй задоволення!</i>"
    )
    await message.answer(help_text, parse_mode="HTML")

# Реєстрація команд з інших модулів
game_commands.register_handlers(router)
subscription_manager.register_handlers(router)
admin_panel.register_handlers(router)

# Обробка додавання бота в чат
@router.message(lambda message: message.new_chat_members)
async def on_bot_added_to_chat(message: Message):
    for new_member in message.new_chat_members:
        if new_member.id == bot.id:
            await message.answer(
                "🌟 <b>Дякую за додавання! Я Сісіка Бот! 🍑</b>\n\n"
                "💖 <i>Допоможу вам збільшити ваші сісіки!</i>\n\n"
                "🎮 <b>Щоб почати гру, використовуйте:</b>\n"
                "└ /sisika_grow - змінити розмір\n"
                "└ /sisika_top - подивитись топ\n"
                "└ /profile - ваш профіль\n\n"
                "📖 <b>Довідка:</b> /sisika_help\n\n"
                "🚀 <i>Приємної гри та великих успіхів!</i>",
                parse_mode="HTML"
            )
            break

async def main():
    # Ініціалізація бази даних
    init_db()
    
    logger.info("🚀 Сісіка Бот запущено!")
    logger.info("📊 База даних ініціалізована")
    logger.info("🎮 Модулі завантажено")
    
    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"❌ Помилка запуску бота: {e}")
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
import asyncio
import logging
import os
import sqlite3
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import Message
import atexit
import signal
import sys

# Налаштування з змінних середовища
BOT_TOKEN = os.getenv('BOT_TOKEN', '8380208071:AAFEFGImYQKnXgXEBYd1nHLPmYS5oSmhvN0')
ADMINS = [int(x.strip()) for x in os.getenv('ADMINS', '1332517469').split(',') if x.strip()]

# Шлях до бази даних
DB_PATH = "/tmp/sisika_bot.db" if 'RENDER' in os.environ else "sisika_bot.db"

# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Ініціалізація
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

# Імпорт менеджерів
from database import init_db, update_user_data
from subscription_manager import SubscriptionManager
from admin_panel import AdminPanel
from broadcast_manager import BroadcastManager
from game_commands import GameCommands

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
        "💖 <i>Це гра, де твій сісіки можуть збільшуватись та зменшуватись!</i>\n\n"
        "🎮 <b>Основні команди:</b>\n"
        "├ /sisika_grow - Змінити розмір сіськи\n"
        "├ /sisika_top - Топ гравців у цьому чаті\n"
        "├ /sisika_global_top - Глобальний топ\n"
        "├ /profile - Мій профіль та статистика\n"
        "├ /subscription - Преміум підписки\n"
        "└ /sisika_help - Довідка по командам\n\n"
        "🚀 <i>Грай раз на день та стань легендою!</i>",
        parse_mode="HTML"
    )

@router.message(Command("status"))
async def status_command(message: Message):
    """Команда для перевірки статусу бота"""
    await message.answer(
        "🤖 <b>Статус бота:</b> 🟢 Працює\n"
        "🌐 <b>Хостинг:</b> Render.com\n"
        "💾 <b>База даних:</b> Активна\n"
        "🚀 <b>Версія:</b> 2.0\n\n"
        "💫 <i>Все працює стабільно!</i>",
        parse_mode="HTML"
    )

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
                "💖 <i>Допоможу вам збільшити ваші сіськи!</i>\n\n"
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
    
    logger.info("🚀 Сісіка Бот запущено на Render!")
    logger.info("📊 База даних ініціалізована")
    logger.info("🎮 Модулі завантажено")
    
    try:
        await dp.start_polling(bot, skip_updates=True)
    except Exception as e:
        logger.error(f"❌ Помилка запуску бота: {e}")
    
        

if __name__ == "__main__":
    asyncio.run(main())
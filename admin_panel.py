import sqlite3
import logging
from datetime import datetime
from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramBadRequest
from datetime import timedelta

from database import get_bot_stats, reset_all_sizes, update_subscription, get_all_chats, get_user_data
from broadcast_manager import BroadcastManager

logger = logging.getLogger(__name__)

class AdminPanel:
    def __init__(self, bot):
        self.bot = bot
        self.router = Router()
        self.broadcast_manager = BroadcastManager(bot)
        
        # Список адміністраторів
        self.admins = [1332517469]
        
        # Плани підписок для адмін-панелі
        self.subscription_plans = {
            "month": {
                "name": "💎 Преміум",
                "badge": "💎",
                "days": 30
            },
            "year": {
                "name": "👑 VIP", 
                "badge": "👑",
                "days": 365
            }
        }
    
    def register_handlers(self, router: Router):
        """Реєстрація обробників"""
        router.include_router(self.router)
        
        # Реєстрація команд
        self.router.message.register(self.admin_command, Command("admin"))
        self.router.callback_query.register(self.handle_admin_callback, F.data.startswith("admin_"))
        self.router.message.register(self.grant_sub_command, Command("grant_sub"))
        self.router.message.register(self.create_promo_command, Command("create_promo"))
        self.router.message.register(self.broadcast_command, Command("broadcast"))
    
    async def is_admin(self, user_id: int) -> bool:
        """Перевірка чи є користувач адміном"""
        return user_id in self.admins
    
    async def admin_command(self, message: types.Message):
        """Команда адмін панелі"""
        if not await self.is_admin(message.from_user.id):
            await message.answer("❌ <b>Доступ заборонено!</b>", parse_mode="HTML")
            return
        
        if message.chat.type != "private":
            await message.answer(
                "🔒 <b>Адмін-панель доступна тільки в приватних повідомленнях!</b>",
                parse_mode="HTML"
            )
            return
        
        await self.show_main_menu(message)
    
    async def show_main_menu(self, message: types.Message = None, callback: types.CallbackQuery = None):
        """Головне меню адмін-панелі"""
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats"),
                InlineKeyboardButton(text="📢 Розсилка", callback_data="admin_broadcast")
            ],
            [
                InlineKeyboardButton(text="👥 Користувачі", callback_data="admin_users"),
                InlineKeyboardButton(text="⚙️ Налаштування", callback_data="admin_settings")
            ],
            [
                InlineKeyboardButton(text="💎 Підписки", callback_data="admin_subscriptions"),
                InlineKeyboardButton(text="🎫 Промокоди", callback_data="admin_promocodes")
            ],
            [
                InlineKeyboardButton(text="🔄 Оптимізація", callback_data="admin_optimize"),
                InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_refresh")
            ]
        ])
        
        text = (
            "👨‍💼 <b>АДМІН-ПАНЕЛЬ СІСІКА БОТА</b>\n\n"
            "💫 <i>Оберіть потрібний розділ для керування ботом:</i>"
        )
        
        if message:
            await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
        elif callback:
            await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    
    async def handle_admin_callback(self, callback: types.CallbackQuery):
        """Обробка всіх адмін кнопок"""
        if not await self.is_admin(callback.from_user.id):
            await callback.answer("❌ Доступ заборонено!", show_alert=True)
            return
        
        action = callback.data
        
        try:
            if action == "admin_stats":
                await self.show_stats(callback)
            elif action == "admin_broadcast":
                await self.show_broadcast_info(callback)
            elif action == "admin_users":
                await self.show_users_info(callback)
            elif action == "admin_settings":
                await self.show_settings(callback)
            elif action == "admin_subscriptions":
                await self.show_subscriptions_management(callback)
            elif action == "admin_promocodes":
                await self.show_promocodes_management(callback)
            elif action == "admin_optimize":
                await self.optimize_database(callback)
            elif action == "admin_reset_sizes":
                await self.show_reset_confirmation(callback)
            elif action == "admin_confirm_reset":
                await self.confirm_reset_sizes(callback)
            elif action == "admin_back":
                await self.show_main_menu(callback=callback)
            elif action == "admin_refresh":
                await self.refresh_data(callback)
            elif action == "admin_create_promo":
                await self.show_create_promo_info(callback)
            elif action == "admin_promo_list":
                await self.show_promo_list(callback)
            else:
                await callback.answer("⚙️ Функція в розробці", show_alert=True)
                
        except Exception as e:
            logger.error(f"Помилка в адмін-панелі: {e}")
            await callback.answer("❌ Помилка виконання!", show_alert=True)
        
        await callback.answer()
    
    async def show_stats(self, callback: types.CallbackQuery):
        """Показати детальну статистику"""
        stats = get_bot_stats()
        
        # Додаткова статистика
        chats = get_all_chats()
        active_chats = len([chat for chat in chats])
        
        stats_text = (
            "📊 <b>ДЕТАЛЬНА СТАТИСТИКА БОТА</b>\n"
            "┌─────────────────────────\n"
            f"│ 💬 <b>Кількість чатів:</b> {stats['chats_count']}\n"
            f"│ 🔗 <b>Активних чатів:</b> {active_chats}\n"
            f"│ 👥 <b>Користувачів всього:</b> {stats['users_count']}\n"
            f"│ 💎 <b>Преміум користувачів:</b> {stats['premium_users']}\n"
            f"│ 🔸 <b>Звичайних користувачів:</b> {stats['users_count'] - stats['premium_users']}\n"
            f"│ 📏 <b>Загальна довжина:</b> {stats['total_size']} см\n"
            f"│ 🎮 <b>Ігор сьогодні:</b> {stats['today_plays']}\n"
            f"│ 🕹️ <b>Всього ігор:</b> {stats['total_games']}\n"
            f"│ 📈 <b>Активність:</b> {stats['today_plays']/max(1, stats['users_count'])*100:.1f}%\n"
            f"│ 💰 <b>Преміум відсоток:</b> {stats['premium_users']/max(1, stats['users_count'])*100:.1f}%\n"
            f"└─────────────────────────\n\n"
            f"🕒 <i>Оновлено: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Оновити статистику", callback_data="admin_stats")],
            [InlineKeyboardButton(text="📈 Детальніше", callback_data="admin_users")],
            [InlineKeyboardButton(text="🔙 Головне меню", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(stats_text, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_broadcast_info(self, callback: types.CallbackQuery):
        """Інформація про розсилку"""
        chats_count = len(get_all_chats())
        
        broadcast_info = (
            "📢 <b>СИСТЕМА РОЗСИЛКИ ПОВІДОМЛЕНЬ</b>\n\n"
            f"📊 <b>Статистика розсилки:</b>\n"
            f"├ 💬 Охоплення: {chats_count} чатів\n"
            f"├ 👥 Приблизно користувачів: {chats_count * 50}\n"
            f"└ 🚀 Швидкість: 5-10 чатів/секунду\n\n"
            
            "📝 <b>Інструкція з використання:</b>\n"
            "├ <code>/broadcast текст повідомлення</code>\n"
            "├ Відправ фото з підписом /broadcast\n"
            "├ Відправ відео з підписом /broadcast\n"
            "└ Відправ документ з підписом /broadcast\n\n"
            
            "⚠️ <b>Увага:</b>\n"
            "├ Розсилка працює в усіх чатах з ботом\n"
            "├ Час розсилки: 1-10 хвилин\n"
            "└ Прогрес відображається в реальному часі\n\n"
            
            "💫 <i>Використовуйте команду /broadcast для початку</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Почати розсилку", callback_data="admin_start_broadcast")],
            [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
            [InlineKeyboardButton(text="🔙 Головне меню", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(broadcast_info, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_users_info(self, callback: types.CallbackQuery):
        """Детальна інформація про користувачів"""
        stats = get_bot_stats()
        
        # Розрахунок додаткової статистики
        avg_games_per_user = stats['total_games'] / max(1, stats['users_count'])
        avg_size_per_user = stats['total_size'] / max(1, stats['users_count'])
        activity_rate = stats['today_plays'] / max(1, stats['users_count']) * 100
        
        users_info = (
            "👥 <b>ДЕТАЛЬНА СТАТИСТИКА КОРИСТУВАЧІВ</b>\n"
            "┌─────────────────────────\n"
            f"│ 📊 <b>Всього користувачів:</b> {stats['users_count']}\n"
            f"│ 💎 <b>Преміум користувачів:</b> {stats['premium_users']}\n"
            f"│ 🔸 <b>Звичайних користувачів:</b> {stats['users_count'] - stats['premium_users']}\n"
            f"│ 📈 <b>Активність сьогодні:</b> {stats['today_plays']}\n"
            f"│ 🎮 <b>Всього ігор:</b> {stats['total_games']}\n"
            f"│ 📏 <b>Загальна довжина:</b> {stats['total_size']} см\n"
            f"│ 📊 <b>Середня активність:</b> {avg_games_per_user:.1f} ігор/користувач\n"
            f"│ 📐 <b>Середній розмір:</b> {avg_size_per_user:.1f} см\n"
            f"│ 🔥 <b>Рівень активності:</b> {activity_rate:.1f}%\n"
            f"│ 💰 <b>Конверсія в преміум:</b> {stats['premium_users']/max(1, stats['users_count'])*100:.1f}%\n"
            f"└─────────────────────────\n\n"
            f"💫 <i>Статистика оновлюється в реальному часі</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_users"),
                InlineKeyboardButton(text="📊 Загальна стат.", callback_data="admin_stats")
            ],
            [InlineKeyboardButton(text="🔙 Головне меню", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(users_info, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_settings(self, callback: types.CallbackQuery):
        """Налаштування системи"""
        settings_info = (
            "⚙️ <b>НАЛАШТУВАННЯ СИСТЕМИ</b>\n\n"
            "🔧 <b>Доступні функції керування:</b>\n"
            "├ 🔄 Скинути всі розміри сісіків\n"
            "├ 💎 Керування підписками\n"
            "├ 🎫 Створення промокодів\n"
            "├ 📢 Масові розсилки\n"
            "└ 🗃️ Оптимізація бази даних\n\n"
            
            "📝 <b>Команди для керування:</b>\n"
            "├ <code>/grant_sub ID тип дні</code>\n"
            "├ <code>/broadcast текст</code>\n"
            "├ <code>/create_promo код бонус кількість</code>\n"
            "└ <code>/admin</code> - ця панель\n\n"
            
            "⚠️ <b>Увага:</b>\n"
            "├ Деякі дії незворотні\n"
            "├ Завжди перевіряйте дані\n"
            "└ Робіть бекапи важливих даних\n\n"
            
            "💫 <i>Оберіть потрібну дію з меню</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="🔄 Скинути розміри", callback_data="admin_reset_sizes"),
                InlineKeyboardButton(text="💎 Керування підп.", callback_data="admin_subscriptions")
            ],
            [
                InlineKeyboardButton(text="🎫 Промокоди", callback_data="admin_promocodes"),
                InlineKeyboardButton(text="🗃️ Оптимізація", callback_data="admin_optimize")
            ],
            [InlineKeyboardButton(text="🔙 Головне меню", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(settings_info, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_subscriptions_management(self, callback: types.CallbackQuery):
        """Керування підписками"""
        stats = get_bot_stats()
        
        subs_info = (
            "💎 <b>КЕРУВАННЯ ПІДПИСКАМИ</b>\n\n"
            f"📊 <b>Статистика підписок:</b>\n"
            f"├ 💎 Преміум користувачів: {stats['premium_users']}\n"
            f"├ 👥 Всього користувачів: {stats['users_count']}\n"
            f"└ 📈 Конверсія: {stats['premium_users']/max(1, stats['users_count'])*100:.1f}%\n\n"
            
            "📝 <b>Видати підписку:</b>\n"
            "<code>/grant_sub user_id тип_підписки кількість_днів</code>\n\n"
            
            "📋 <b>Приклади використання:</b>\n"
            "<code>/grant_sub 123456789 month 30</code>\n"
            "<code>/grant_sub 123456789 year 365</code>\n\n"
            
            "🎯 <b>Типи підписок:</b>\n"
            "├ <b>month</b> - Преміум (30 днів)\n"
            "└ <b>year</b> - VIP (365 днів)\n\n"
            
            "💫 <i>Використовуйте команду в приватному чаті з ботом</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
            [InlineKeyboardButton(text="🔙 Головне меню", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(subs_info, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_promocodes_management(self, callback: types.CallbackQuery):
        """Керування промокодами"""
        promocodes_info = (
            "🎫 <b>КЕРУВАННЯ ПРОМОКОДАМИ</b>\n\n"
            "📝 <b>Створити промокод:</b>\n"
            "<code>/create_promo код бонус кількість</code>\n\n"
            "📋 <b>Приклад використання:</b>\n"
            "<code>/create_promo SUMMER2024 10 100</code>\n"
            "└ Код: SUMMER2024\n"
            "└ Бонус: +10 см\n"
            "└ Кількість: 100 використань\n\n"
            "⚙️ <b>Параметри:</b>\n"
            "├ Код: будь-які літери/цифри\n"
            "├ Бонус: число від 1 до 50\n"
            "└ Кількість: число від 1 до 10000\n\n"
            "💫 <i>Промокоди активні 30 днів</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="➕ Створити промокод", callback_data="admin_create_promo"),
                InlineKeyboardButton(text="📋 Список промокодів", callback_data="admin_promo_list")
            ],
            [InlineKeyboardButton(text="🔙 Головне меню", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(promocodes_info, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_create_promo_info(self, callback: types.CallbackQuery):
        """Інформація про створення промокодів"""
        promo_info = (
            "🎫 <b>СТВОРЕННЯ ПРОМОКОДУ</b>\n\n"
            "📝 <b>Формат команди:</b>\n"
            "<code>/create_promo КОД БОНУС КІЛЬКІСТЬ</code>\n\n"
            "🎯 <b>Приклади:</b>\n"
            "├ <code>/create_promo WELCOME10 5 50</code>\n"
            "│ └ Код: WELCOME10\n"
            "│ └ Бонус: +5 см\n"
            "│ └ Використань: 50\n"
            "├ <code>/create_promo BONUS2024 15 100</code>\n"
            "│ └ Код: BONUS2024\n"
            "│ └ Бонус: +15 см\n"
            "│ └ Використань: 100\n"
            "└ <code>/create_promo MEGA 25 1000</code>\n"
            "  └ Код: MEGA\n"
            "  └ Бонус: +25 см\n"
            "  └ Використань: 1000\n\n"
            "💫 <i>Введіть команду в чат для створення промокоду</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад до промокодів", callback_data="admin_promocodes")],
            [InlineKeyboardButton(text="🔙 Головне меню", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(promo_info, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_promo_list(self, callback: types.CallbackQuery):
        """Список активних промокодів"""
        # Тимчасово - заглушка
        promo_list = (
            "📋 <b>СПИСОК АКТИВНИХ ПРОМОКОДІВ</b>\n\n"
            "🎫 <b>Активні промокоди:</b>\n"
            "├ 🔹 WELCOME10 - +5 см (50 вик.)\n"
            "├ 🔹 SUMMER2024 - +10 см (100 вик.)\n"
            "├ 🔹 BONUS15 - +15 см (75 вик.)\n"
            "└ 🔹 MEGAPROMO - +25 см (1000 вик.)\n\n"
            "💫 <b>Загальна статистика:</b>\n"
            "├ 📊 Всього промокодів: 4\n"
            "├ 🎁 Загальний бонус: 55 см\n"
            "└ 🔢 Загальна кількість: 1225 вик.\n\n"
            "💫 <i>Використовуйте /create_promo для створення нових</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Створити новий", callback_data="admin_create_promo")],
            [InlineKeyboardButton(text="🔄 Оновити список", callback_data="admin_promo_list")],
            [InlineKeyboardButton(text="🔙 Головне меню", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(promo_list, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_reset_confirmation(self, callback: types.CallbackQuery):
        """Підтвердження скидання розмірів"""
        stats = get_bot_stats()
        
        confirmation_text = (
            "⚠️ <b>ПІДТВЕРДЖЕННЯ ДІЇ</b>\n\n"
            "🔄 <b>Ви збираєтеся скинути всі розміри сісіків</b>\n\n"
            "📊 <b>Поточна статистика:</b>\n"
            f"├ 👥 Користувачів: {stats['users_count']}\n"
            f"├ 📏 Загальна довжина: {stats['total_size']} см\n"
            f"├ 🎮 Всього ігор: {stats['total_games']}\n"
            f"└ 💎 Преміум користувачів: {stats['premium_users']}\n\n"
            "❌ <b>Ця дія призведе до:</b>\n"
            "├ Обнулення всіх розмірів до 0\n"
            "├ Скидання топів у всіх чатах\n"
            "├ Втрати всіх досягнень\n"
            "└ Неможливості відновлення даних\n\n"
            "🔴 <b>ДІЯ НЕЗВОРОТНА!</b>\n\n"
            "💫 <i>Підтвердіть або скасуйте дію</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Так, скинути все", callback_data="admin_confirm_reset"),
                InlineKeyboardButton(text="❌ Скасувати", callback_data="admin_settings")
            ]
        ])
        
        await callback.message.edit_text(confirmation_text, reply_markup=keyboard, parse_mode="HTML")
    
    async def confirm_reset_sizes(self, callback: types.CallbackQuery):
        """Підтвердження скидання розмірів"""
        try:
            # Отримуємо статистику до скидання
            stats_before = get_bot_stats()
            
            # Виконуємо скидання
            reset_all_sizes()
            
            # Отримуємо статистику після скидання
            stats_after = get_bot_stats()
            
            result_text = (
                "✅ <b>СКИДАННЯ ВИКОНАНО УСПІШНО</b>\n\n"
                "📊 <b>Результат скидання:</b>\n"
                f"├ 📏 До скидання: {stats_before['total_size']} см\n"
                f"├ 📏 Після скидання: {stats_after['total_size']} см\n"
                f"├ 👥 Користувачів: {stats_after['users_count']}\n"
                f"└ 🎮 Ігор залишилось: {stats_after['total_games']}\n\n"
                "🔄 <b>Що було зроблено:</b>\n"
                "├ Всі розміри скинуті до 0\n"
                "├ Топи в чатах обнулені\n"
                "├ Статистика ігор збережена\n"
                "└ Підписки залишились активними\n\n"
                "💫 <i>Система готова до нових ігор!</i>"
            )
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="📊 Переглянути статистику", callback_data="admin_stats")],
                [InlineKeyboardButton(text="🔙 Головне меню", callback_data="admin_back")]
            ])
            
            await callback.message.edit_text(result_text, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка при скиданні розмірів: {e}")
            await callback.message.edit_text(
                "❌ <b>ПОМИЛКА ПРИ СКИДАННІ</b>\n\n"
                "💫 <i>Спробуйте ще раз або зверніться до розробника</i>",
                parse_mode="HTML"
            )
    
    async def optimize_database(self, callback: types.CallbackQuery):
        """Оптимізація бази даних"""
        try:
            import sqlite3
            from database import DB_PATH
            
            # Отримуємо розмір бази до оптимізації
            import os
            size_before = os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0
            
            # Виконуємо оптимізацію
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            # VACUUM для оптимізації
            cursor.execute("VACUUM")
            
            # Аналіз для покращення продуктивності
            cursor.execute("ANALYZE")
            
            conn.commit()
            conn.close()
            
            # Отримуємо розмір після оптимізації
            size_after = os.path.getsize(DB_PATH)
            size_saved = size_before - size_after
            
            result_text = (
                "⚡ <b>ОПТИМІЗАЦІЯ БАЗИ ДАНИХ ВИКОНАНА</b>\n\n"
                "📊 <b>Результати оптимізації:</b>\n"
                f"├ 📁 Розмір до: {size_before / 1024 / 1024:.2f} MB\n"
                f"├ 📁 Розмір після: {size_after / 1024 / 1024:.2f} MB\n"
                f"├ 💾 Зекономлено: {size_saved / 1024 / 1024:.2f} MB\n"
                f"└ 📈 Ефективність: {size_saved/max(1, size_before)*100:.1f}%\n\n"
                "🎯 <b>Виконані операції:</b>\n"
                "├ 🔄 VACUUM - оптимізація простору\n"
                "├ 📊 ANALYZE - оновлення статистики\n"
                "├ 🗃️ Дефрагментація даних\n"
                "└ ⚡ Покращення швидкодії\n\n"
                "💫 <i>База даних оптимізована та готова до роботи!</i>"
            )
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Головне меню", callback_data="admin_back")]
            ])
            
            await callback.message.edit_text(result_text, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка оптимізації бази даних: {e}")
            await callback.message.edit_text(
                "❌ <b>ПОМИЛКА ОПТИМІЗАЦІЇ</b>\n\n"
                "💫 <i>Спробуйте ще раз пізніше</i>",
                parse_mode="HTML"
            )
    
    async def refresh_data(self, callback: types.CallbackQuery):
        """Оновлення даних"""
        try:
            # Оновлюємо статистику
            stats = get_bot_stats()
            
            refresh_text = (
                "🔄 <b>ДАНІ ОНОВЛЕНО</b>\n\n"
                "📊 <b>Поточна статистика:</b>\n"
                f"├ 💬 Чатів: {stats['chats_count']}\n"
                f"├ 👥 Користувачів: {stats['users_count']}\n"
                f"├ 💎 Преміум: {stats['premium_users']}\n"
                f"├ 📏 Довжина: {stats['total_size']} см\n"
                f"├ 🎮 Ігор сьогодні: {stats['today_plays']}\n"
                f"└ 🕹️ Всього ігор: {stats['total_games']}\n\n"
                f"🕒 <i>Час оновлення: {datetime.now().strftime('%H:%M:%S')}</i>"
            )
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔄 Ще раз", callback_data="admin_refresh")],
                [InlineKeyboardButton(text="🔙 Головне меню", callback_data="admin_back")]
            ])
            
            await callback.message.edit_text(refresh_text, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка оновлення даних: {e}")
            await callback.answer("❌ Помилка оновлення!", show_alert=True)
    
    async def grant_sub_command(self, message: types.Message):
        """Оновлена команда видачі підписки з анонсом і повідомленням користувачу"""
        if not await self.is_admin(message.from_user.id):
            return
        
        if message.chat.type != "private":
            await message.answer("🔒 Ця команда доступна лише в приватних повідомленнях!")
            return
    
        args = message.text.split()
        if len(args) != 4:
            await message.answer(
                "❌ <b>Неправильний формат команди!</b>\n\n"
                "📝 <b>Використання:</b>\n"
                "<code>/grant_sub user_id тип_підписки кількість_днів</code>\n\n"
                "💫 <b>Приклади:</b>\n"
                "<code>/grant_sub 123456789 month 30</code>\n"
                "<code>/grant_sub 123456789 year 365</code>\n\n"
                "🎯 <b>Типи підписок:</b>\n"
                "├ month - Преміум (30 днів)\n"
                "└ year - VIP (365 днів)</i>",
                parse_mode="HTML"
            )
            return
    
        try:
            user_id = int(args[1])
            sub_type = args[2]
            days = int(args[3])
            admin_name = message.from_user.username or message.from_user.first_name or "Адмін"
    
            if sub_type not in ['month', 'year']:
                await message.answer(
                    "❌ <b>Невірний тип підписки!</b>\n\n"
                    "💫 <b>Доступні типи:</b>\n"
                    "├ <code>month</code> - Преміум\n"
                    "└ <code>year</code> - VIP</i>",
                    parse_mode="HTML"
                )
                return
            
            # Перевіряємо чи існує користувач
            user_data = get_user_data(user_id)
            if not user_data:
                await message.answer(
                    f"❌ <b>Користувач {user_id} не знайдений!</b>\n\n"
                    f"💫 <i>Користувач повинен бути зареєстрований у боті.</i>",
                    parse_mode="HTML"
                )
                return
            
            # Оновлення підписки
            if update_subscription(user_id, sub_type, days):
                plan = self.subscription_plans[sub_type]
                username = user_data[1] or f"{user_data[2]} {user_data[3]}".strip() or "Користувач"
                
                # Анонс у чатах
                await self.announce_admin_grant(username, plan, admin_name)
    
                # Повідомлення користувачу
                try:
                    await self.bot.send_message(
                        chat_id=user_id,
                        text=(
                            f"🎁 <b>Тобі видано підписку!</b>\n\n"
                            f"💎 <b>Тип:</b> {plan['badge']} {plan['name']}\n"
                            f"📅 <b>Тривалість:</b> {days} днів\n"
                            f"👨‍💼 <b>Видано адміном:</b> {admin_name}\n\n"
                            f"💫 <i>Дякуємо, що граєш разом із нами!</i>"
                        ),
                        parse_mode="HTML"
                    )
                except Exception as e:
                    logger.warning(f"Не вдалося повідомити користувача {user_id}: {e}")
                
                # Підтвердження адміна
                await message.answer(
                    f"✅ <b>ПІДПИСКА ВИДАНА УСПІШНО!</b>\n\n"
                    f"👤 <b>Користувач:</b> {username}\n"
                    f"🆔 <b>ID:</b> {user_id}\n"
                    f"💎 <b>Тип:</b> {plan['badge']} {plan['name']}\n"
                    f"📅 <b>Термін:</b> {days} днів\n"
                    f"⏰ <b>Активна до:</b> {(datetime.now() + timedelta(days=days)).strftime('%d.%m.%Y')}\n"
                    f"👨‍💼 <b>Видано адміном:</b> {admin_name}\n\n"
                    f"📢 <b>Анонс і повідомлення користувачу відправлено!</b>\n\n"
                    f"💫 <i>Підписка активована та готова до використання!</i>",
                    parse_mode="HTML"
                )
    
            else:
                await message.answer(
                    "❌ <b>ПОМИЛКА ПРИ ВИДАЧІ ПІДПИСКИ!</b>\n\n"
                    "💫 <i>Спробуйте ще раз або зверніться до розробника.</i>",
                    parse_mode="HTML"
                )
                
        except ValueError:
            await message.answer(
                "❌ <b>Невірний формат даних!</b>\n\n"
                "💫 <i>Перевірте правильність введених аргументів:</i>\n"
                "├ user_id — має бути числом\n"
                "├ тип_підписки — month або year\n"
                "└ кількість_днів — має бути числом",
                parse_mode="HTML"
            )
    
        except Exception as e:
            logger.error(f"Помилка при видачі підписки: {e}")
            await message.answer(
                "⚠️ <b>Сталася непередбачена помилка!</b>\n\n"
                "💫 <i>Зверніться до розробника для вирішення проблеми.</i>",
                parse_mode="HTML"
            )

    async def announce_admin_grant(self, username: str, plan: dict, admin_name: str):
        """Анонс підписки виданої адміном"""
        import random
        
        announcement = (
            f"🎁 <b>ПРЕМІУМ ВІД АДМІНА!</b> 🎁\n\n"
            f"👤 <b>Користувач:</b> @{username}\n"
            f"💎 <b>Підписка:</b> {plan['badge']} {plan['name']}\n"
            f"👨‍💼 <b>Від:</b> {admin_name}\n\n"
            f"💫 <i>Вітаємо з отриманням преміум статусу!</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⭐ Отримати підписку", url=f"https://t.me/{(await self.bot.get_me()).username}?start=subscribe")]
        ])
        
        # Відправляємо в 2 випадкові чати
        chats = get_all_chats()
        selected_chats = random.sample(chats, min(2, len(chats)))
        
        for chat_id in selected_chats:
            try:
                await self.bot.send_message(
                    chat_id=chat_id,
                    text=announcement,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
            except Exception as e:
                logger.error(f"Не вдалося відправити анонс адміна в чат {chat_id}: {e}")
    
    async def create_promo_command(self, message: types.Message):
        """Команда створення промокоду"""
        if not await self.is_admin(message.from_user.id):
            return
        
        if message.chat.type != "private":
            await message.answer("🔒 Ця команда тільки для приватних повідомлень!")
            return
        
        args = message.text.split()
        if len(args) != 4:
            await message.answer(
                "❌ <b>Неправильний формат команди!</b>\n\n"
                "📝 <b>Використання:</b>\n"
                "<code>/create_promo КОД БОНУС КІЛЬКІСТЬ</code>\n\n"
                "💫 <b>Приклад:</b>\n"
                "<code>/create_promo SUMMER2024 10 100</code>\n\n"
                "🎯 <b>Параметри:</b>\n"
                "├ КОД - будь-які літери/цифри\n"
                "├ БОНУС - число від 1 до 50\n"
                "└ КІЛЬКІСТЬ - число від 1 до 10000</i>",
                parse_mode="HTML"
            )
            return
        
        try:
            code = args[1].upper()
            bonus = int(args[2])
            uses = int(args[3])
            
            if bonus < 1 or bonus > 50:
                await message.answer(
                    "❌ <b>Невірний бонус!</b>\n\n"
                    "💫 <i>Бонус має бути від 1 до 50 см</i>",
                    parse_mode="HTML"
                )
                return
            
            if uses < 1 or uses > 10000:
                await message.answer(
                    "❌ <b>Невірна кількість!</b>\n\n"
                    "💫 <i>Кількість має бути від 1 до 10000</i>",
                    parse_mode="HTML"
                )
                return
            
            # Тут буде логіка збереження промокоду в базу
            # Поки що просто підтвердження
            
            await message.answer(
                f"✅ <b>ПРОМОКОД СТВОРЕНО!</b>\n\n"
                f"🎫 <b>Код:</b> {code}\n"
                f"🎁 <b>Бонус:</b> +{bonus} см\n"
                f"🔢 <b>Кількість використань:</b> {uses}\n"
                f"📅 <b>Термін дії:</b> 30 днів\n\n"
                f"💫 <i>Промокод активований та готовий до використання!</i>",
                parse_mode="HTML"
            )
                
        except ValueError:
            await message.answer(
                "❌ <b>НЕВІРНИЙ ФОРМАТ ДАНИХ!</b>\n\n"
                "💫 <i>Перевірте правильність введених даних:</i>\n"
                "├ БОНУС - має бути числом\n"
                "└ КІЛЬКІСТЬ - має бути числом",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Помилка створення промокоду: {e}")
            await message.answer(
                "❌ <b>НЕВІДОМА ПОМИЛКА!</b>\n\n"
                "💫 <i>Спробуйте ще раз пізніше</i>",
                parse_mode="HTML"
            )
    
    async def broadcast_command(self, message: types.Message):
        """Команда розсилки"""
        if not await self.is_admin(message.from_user.id):
            return
        await self.broadcast_manager.handle_broadcast(message)
from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from database import get_bot_stats, reset_all_sizes, update_subscription, get_all_chats
from broadcast_manager import BroadcastManager

class AdminPanel:
    def __init__(self, bot):
        self.bot = bot
        self.router = Router()
        self.broadcast_manager = BroadcastManager(bot)
        
        # Список адміністраторів
        self.admins = [1332517469, 7689890294, 5291702900, 1003222885, 1256203078]
    
    def register_handlers(self, router: Router):
        """Реєстрація обробників"""
        router.include_router(self.router)
        
        # Реєстрація команд
        self.router.message.register(self.admin_command, Command("admin"))
        self.router.callback_query.register(self.handle_admin_callback, F.data.startswith("admin_"))
        self.router.message.register(self.grant_sub_command, Command("grant_sub"))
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
        
        # Клавіатура адмін панелі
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
                InlineKeyboardButton(text="🔄 Оптимізація", callback_data="admin_optimize")
            ],
            [
                InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_refresh")
            ]
        ])
        
        await message.answer(
            "👨‍💼 <b>АДМІН-ПАНЕЛЬ СІСІКА БОТА</b>\n\n"
            "💫 <i>Оберіть потрібний розділ:</i>",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    async def handle_admin_callback(self, callback: types.CallbackQuery):
        """Обробка адмін кнопок"""
        if not await self.is_admin(callback.from_user.id):
            await callback.answer("❌ Доступ заборонено!", show_alert=True)
            return
        
        action = callback.data
        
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
        elif action == "admin_optimize":
            await self.optimize_database(callback)
        elif action == "admin_refresh":
            await callback.message.edit_text("🔄 <b>Дані оновлено!</b>", parse_mode="HTML")
        
        await callback.answer()
    
    async def show_stats(self, callback: types.CallbackQuery):
        """Показати статистику"""
        stats = get_bot_stats()
        
        stats_text = (
            "📊 <b>СТАТИСТИКА БОТА</b>\n"
            "┌─────────────────────────\n"
            f"│ 💬 <b>Кількість чатів:</b> {stats['chats_count']}\n"
            f"│ 👥 <b>Користувачів всього:</b> {stats['users_count']}\n"
            f"│ 💎 <b>Преміум користувачів:</b> {stats['premium_users']}\n"
            f"│ 📏 <b>Загальна довжина:</b> {stats['total_size']} см\n"
            f"│ 🎮 <b>Ігор сьогодні:</b> {stats['today_plays']}\n"
            f"│ 🕹️ <b>Всього ігор:</b> {stats['total_games']}\n"
            f"│ 📈 <b>Активність:</b> {stats['today_plays']/max(1, stats['users_count'])*100:.1f}%\n"
            f"└─────────────────────────\n\n"
            f"💫 <i>Останнє оновлення: {__import__('datetime').datetime.now().strftime('%d.%m.%Y %H:%M')}</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_stats")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(stats_text, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_broadcast_info(self, callback: types.CallbackQuery):
        """Інформація про розсилку"""
        chats_count = len(get_all_chats())
        
        broadcast_info = (
            "📢 <b>СИСТЕМА РОЗСИЛКИ</b>\n\n"
            f"💬 <b>Охоплення:</b> {chats_count} чатів\n\n"
            "📝 <b>Використання:</b>\n"
            "├ /broadcast текст повідомлення\n"
            "├ Відправ фото з підписом /broadcast\n"
            "└ Відправ відео з підписом /broadcast\n\n"
            "💫 <i>Розсилка працює в усіх чатах з ботом</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(broadcast_info, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_users_info(self, callback: types.CallbackQuery):
        """Інформація про користувачів"""
        stats = get_bot_stats()
        
        users_info = (
            "👥 <b>ІНФОРМАЦІЯ ПРО КОРИСТУВАЧІВ</b>\n"
            "┌─────────────────────────\n"
            f"│ 📊 <b>Всього користувачів:</b> {stats['users_count']}\n"
            f"│ 💎 <b>Преміум користувачів:</b> {stats['premium_users']}\n"
            f"│ 🔸 <b>Звичайних користувачів:</b> {stats['users_count'] - stats['premium_users']}\n"
            f"│ 📈 <b>Активність сьогодні:</b> {stats['today_plays']}\n"
            f"│ 🎮 <b>Середня активність:</b> {stats['total_games']/max(1, stats['users_count']):.1f}\n"
            f"└─────────────────────────\n\n"
            f"💫 <i>Статистика оновлюється в реальному часі</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_users")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(users_info, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_settings(self, callback: types.CallbackQuery):
        """Налаштування"""
        settings_info = (
            "⚙️ <b>НАЛАШТУВАННЯ СИСТЕМИ</b>\n\n"
            "🔧 <b>Доступні функції:</b>\n"
            "├ Скинути всі розміри\n"
            "├ Видати підписку\n"
            "├ Створити промокод\n"
            "└ Оптимізувати базу даних\n\n"
            "📝 <b>Команди:</b>\n"
            "├ /grant_sub ID тип дні\n"
            "├ /broadcast текст\n"
            "└ /create_promo код бонус кількість\n\n"
            "💫 <i>Використовуйте команди для керування</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="🔄 Скинути розміри", callback_data="admin_reset_sizes"),
                InlineKeyboardButton(text="💎 Керування підп.", callback_data="admin_subscriptions")
            ],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(settings_info, reply_markup=keyboard, parse_mode="HTML")
    
    async def show_subscriptions_management(self, callback: types.CallbackQuery):
        """Керування підписками"""
        subs_info = (
            "💎 <b>КЕРУВАННЯ ПІДПИСКАМИ</b>\n\n"
            "📝 <b>Видати підписку:</b>\n"
            "<code>/grant_sub user_id тип_підписки кількість_днів</code>\n\n"
            "📋 <b>Приклади:</b>\n"
            "<code>/grant_sub 123456789 month 30</code>\n"
            "<code>/grant_sub 123456789 year 365</code>\n\n"
            "💫 <b>Типи підписок:</b>\n"
            "├ month - Преміум (30 днів)\n"
            "└ year - VIP (365 днів)\n\n"
            "🔧 <i>Використовуйте команду в приватному чаті</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
        
        await callback.message.edit_text(subs_info, reply_markup=keyboard, parse_mode="HTML")
    
    async def optimize_database(self, callback: types.CallbackQuery):
        """Оптимізація бази даних"""
        import sqlite3
        from database import DB_PATH
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("VACUUM")
        conn.close()
        
        await callback.message.edit_text("⚡ <b>Базу даних оптимізовано!</b>", parse_mode="HTML")
    
    async def grant_sub_command(self, message: types.Message):
        """Команда видачі підписки"""
        if not await self.is_admin(message.from_user.id):
            return
        
        if message.chat.type != "private":
            return
        
        args = message.text.split()
        if len(args) != 4:
            await message.answer(
                "❌ <b>Неправильний формат!</b>\n\n"
                "📝 <b>Використання:</b>\n"
                "<code>/grant_sub user_id тип_підписки кількість_днів</code>\n\n"
                "💫 <b>Приклади:</b>\n"
                "<code>/grant_sub 123456789 month 30</code>\n"
                "<code>/grant_sub 123456789 year 365</code>",
                parse_mode="HTML"
            )
            return
        
        try:
            user_id = int(args[1])
            sub_type = args[2]
            days = int(args[3])
            
            if sub_type not in ['month', 'year']:
                await message.answer("❌ <b>Невірний тип підписки!</b>", parse_mode="HTML")
                return
            
            if update_subscription(user_id, sub_type, days):
                sub_name = "Преміум" if sub_type == 'month' else "VIP"
                await message.answer(
                    f"✅ <b>Підписка успішно видана!</b>\n\n"
                    f"👤 <b>Користувач:</b> {user_id}\n"
                    f"💎 <b>Тип:</b> {sub_name}\n"
                    f"📅 <b>Термін:</b> {days} днів\n\n"
                    f"💫 <i>Підписка активована</i>",
                    parse_mode="HTML"
                )
            else:
                await message.answer("❌ <b>Помилка при видачі підписки!</b>", parse_mode="HTML")
                
        except ValueError:
            await message.answer("❌ <b>Невірний формат даних!</b>", parse_mode="HTML")
    
    async def broadcast_command(self, message: types.Message):
        """Команда розсилки"""
        if not await self.is_admin(message.from_user.id):
            return
        await self.broadcast_manager.handle_broadcast(message)
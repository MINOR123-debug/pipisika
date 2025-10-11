import random
import asyncio
from datetime import datetime
from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from database import (
    get_user_data, get_user_size_data, update_user_size_data, 
    add_user_coins, get_user_position, get_global_user_position,
    get_user_subscription, update_user_data, get_chat_top, get_global_top
)

import logging

logger = logging.getLogger(__name__)

class GameCommands:
    def __init__(self, bot):
        self.bot = bot
        self.router = Router()
        
        # Додаємо плани підписок для профілю
        self.subscription_plans = {
            "starter": {
            "name": "⭐ Стартер",
            "badge": "⭐", 
            "color": "starter",
            "days": 7
            },
            "month": {
                "name": "💎 Преміум",
                "badge": "💎",
                "color": "premium",
                "days": 30
            },
            "year": {
                "name": "👑 VIP", 
                "badge": "👑",
                "color": "vip",
                "days": 365
            }
        }
        
        self.active_fights = {}

        # Реєстрація обробників ВСЕРЕДИНИ __init__
        self.router.message.register(self.sisika_grow_command, Command("sisika_grow"))
        self.router.message.register(self.profile_command, Command("profile"))
        self.router.message.register(self.sisika_top_command, Command("sisika_top"))
        self.router.message.register(self.global_top_command, Command("sisika_global_top"))
        self.router.message.register(self.sisika_fight_command, Command("sisika_fight"))
        self.router.message.register(self.sisika_promo_command, Command("sisika_promo"))
        self.router.message.register(self.coins_command, Command("coins"))
        self.router.message.register(self.accept_fight_command, Command("go"))
        self.router.message.register(self.decline_fight_command, Command("decline"))
    
    def register_handlers(self, router: Router):
        """Реєстрація обробників - ПРОСТО ДОДАЄМО РОУТЕР"""
        router.include_router(self.router)
    
    async def update_user_info(self, message: types.Message):
        """Оновити інформацію про користувача"""
        user = message.from_user
        update_user_data(
            user.id,
            user.username or "",
            user.first_name or "",
            user.last_name or ""
        )
    
    async def sisika_grow_command(self, message: types.Message):
        """Команда зміни розміру сісіка"""
        try:
            user_id = message.from_user.id
            chat_id = message.chat.id
            user = message.from_user
            
            logger.info(f"Обробка команди /sisika_grow для користувача {user_id} в чаті {chat_id}")
            
            # Оновлюємо дані користувача
            await self.update_user_info(message)
            
            size_data = get_user_size_data(user_id, chat_id)
            logger.info(f"Дані розміру: {size_data}")
            
            # Перевірка чи вже грав сьогодні
            if size_data and size_data[3]:
                last_play_date = datetime.fromisoformat(size_data[3])
                if last_play_date.date() == datetime.now().date():
                    position = get_user_position(user_id, chat_id)
                    username = user.username or user.first_name
                    
                    await message.answer(
                        f"💫 <b>@{username}</b>, сьогодні ти вже проявив(ла) активність!\n\n"
                        f"📏 <b>Поточний розмір:</b> {size_data[2]} см\n"
                        f"🏆 <b>Позиція в топі:</b> #{position}\n"
                        f"🔥 <b>Серія днів:</b> {size_data[4]}\n\n"
                        f"⏰ <i>Наступна можливість - завтра!</i>",
                        parse_mode="HTML"
                    )
                    return
            
            # Отримуємо підписку для бонусів
            subscription = get_user_subscription(user_id)
            logger.info(f"Підписка користувача: {subscription}")
            
            # Перша гра - гарантоване збільшення
            if not size_data:
                change = random.randint(3, 8)
                message_type = "first_growth"
            else:
                # Звичайна гра
                if random.random() < 0.75:  # 75% збільшення
                    base_change = random.randint(1, 8)
                    if subscription['is_active']:
                        bonus = 3 if subscription['type'] == 'year' else 2
                        base_change += bonus
                    change = base_change
                    message_type = "growth"
                else:  # 25% зменшення (максимум -5)
                    change = -random.randint(1, 5)
                    message_type = "decrease"
            
            current_size = (size_data[2] if size_data else 0) + change
            current_size = max(0, current_size)
            
            # Додаємо монети за гру
            coins_earned = 1
            if subscription['is_active']:
                coins_earned = 3 if subscription['type'] == 'year' else 2
            
            update_user_size_data(
                user_id, chat_id, current_size,
                increment_games=True, update_streak=True
            )
            add_user_coins(user_id, coins_earned)
            
            position = get_user_position(user_id, chat_id)
            username = user.username or user.first_name
            
            # Різні повідомлення
            messages = {
                "first_growth": [
                    f"🎊 <b>Вітаю з першою грою, @{username}!</b>\n+{change} см до твого сісіка!",
                    f"🌟 <b>Прекрасний початок, @{username}!</b>\nТвій сісік виріс на {change} см!",
                    f"🚀 <b>Відмінно, @{username}!</b>\n+{change} см - чудовий старт!"
                ],
                "growth": [
                    f"📈 <b>Зростання!</b>\n@{username}, +{change} см!",
                    f"💖 <b>Успіх!</b>\n@{username}, сісік виріс на {change} см!",
                    f"🎯 <b>Влучно!</b>\n@{username}, додано {change} см!"
                ],
                "decrease": [
                    f"📉 <b>Не пощастило...</b>\n@{username}, -{abs(change)} см",
                    f"😔 <b>Тимчасові труднощі</b>\n@{username}, втрата {abs(change)} см",
                    f"💫 <b>Не біда!</b>\n@{username}, мінус {abs(change)} см"
                ]
            }
            
            main_message = random.choice(messages[message_type])
            
            # Бейдж підписки
            subscription_badge = ""
            if subscription['is_active']:
                sub_icon = "💎" if subscription['type'] == 'month' else "👑"
                subscription_badge = f" {sub_icon}"
            
            response = (
                f"{main_message}\n\n"
                f"📊 <b>Результат:</b>\n"
                f"├ 📏 <b>Новий розмір:</b> {current_size} см{subscription_badge}\n"
                f"├ 🏆 <b>Позиція в топі:</b> #{position}\n"
                f"├ 🪙 <b>Зароблено монет:</b> +{coins_earned}\n"
                f"└ ⏰ <b>Наступна гра:</b> завтра\n\n"
                f"💫 <i>Продовжуй у тому ж дусі!</i>"
            )
            
            await message.answer(response, parse_mode="HTML")
            logger.info(f"Успішно оброблено команду /sisika_grow для {username}")
            
        except Exception as e:
            logger.error(f"Помилка в sisika_grow_command: {e}")
            await message.answer(
                "❌ <b>Сталася помилка!</b>\n\n"
                "🔧 <i>Спробуйте ще раз або зверніться до адміністрації</i>",
                parse_mode="HTML"
            )
    
    async def profile_command(self, message: types.Message):
        """МЕГА-КРУТА КОМАНДА ПРОФІЛЮ З АХУЄННИМ ДИЗАЙНОМ"""
        try:
            user_id = message.from_user.id
            chat_id = message.chat.id

            logger.info(f"Обробка команди /profile для користувача {user_id}")

            user_data = get_user_data(user_id)
            size_data = get_user_size_data(user_id, chat_id)

            if not user_data:
                # Крутий дизайн для новачків
                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🚀 РОЗПОЧАТИ ПРИГОДУ", callback_data="start_adventure")],
                    [InlineKeyboardButton(text="💎 ДІЗНАТИСЯ БІЛЬШЕ", callback_data="learn_more")]
                ])
                
                await message.answer(
                    "🎮 <b>🚀 ЛАСКАВО ПРОСИМО ДО ГРИ СІСІК-РІСТ! 🚀</b>\n\n"
                    "╔══════════════════════════════╗\n"
                    "║ 🎯 <b>ТИ ЩЕ НЕ ГРАВ(ЛА)!</b>          ║\n"
                    "║                              ║\n"
                    "║ 🌟 <b>ЩО ЧЕКАЄ НА ТЕБЕ:</b>         ║\n"
                    "║ • 📏 ЗРОСТАННЯ СІСІКА       ║\n"
                    "║ • 🏆 ТОПИ ТА РЕЙТИНГИ       ║\n"
                    "║ • 💎 ПРЕМІУМ ПЕРЕВАГИ       ║\n"
                    "║ • 🎁 ЩОДЕННІ НАГОРОДИ       ║\n"
                    "║ • ⚔️  БИТВИ З ДРУЗЯМИ       ║\n"
                    "║                              ║\n"
                    "║ 💫 <i>Це твій шанс стати</i>     ║\n"
                    "║ <i>     справжньою легендою!</i>  ║\n"
                    "╚══════════════════════════════╝\n\n"
                    "🎮 <b>Команда для старту:</b> <code>/sisika_grow</code>",
                    parse_mode="HTML",
                    reply_markup=keyboard
                )
                return
            
            # Отримуємо всі дані
            subscription = get_user_subscription(user_id)
            position = get_user_position(user_id, chat_id)
            global_position = get_global_user_position(user_id)
            
            size = size_data[2] if size_data else 0
            total_games = user_data[6] if user_data else 0
            daily_streak = size_data[4] if size_data else 0
            total_coins = user_data[5] if user_data else 0
            username = message.from_user.username or message.from_user.first_name or "Гравець"
            # Перевіряємо, чи є користувач в таблиці адміністраторів
            admin_info = None
            try:
                from database import get_admin_role
                admin_info = get_admin_role(user_id)
            except Exception:
                admin_info = None
            admin_line = (f"🔐 <b>АДМІН:</b> {admin_info['role']}\n" if admin_info and admin_info.get('is_active') else "")
            
            # Визначаємо рівень гравця на основі розміру
            level_info = self._get_player_level(size)
            
            # Прогрес до наступного рівня
            progress_percentage = self._calculate_level_progress(size, level_info)
            progress_bar = self._create_progress_bar(progress_percentage)
            
            # Визначення статусу та дизайну
            if subscription and subscription.get('is_active'):
                # Безпечний доступ до плану підписки
                if subscription.get('type') in self.subscription_plans:
                    plan = self.subscription_plans[subscription.get('type')]
                else:
                    plan = {'name': '⭐ Спеціальна', 'badge': '⭐', 'color': 'special'}
                
                days_left = 0
                try:
                    if subscription.get('until'):
                        days_left = (datetime.fromisoformat(subscription.get('until')) - datetime.now()).days
                except Exception:
                    days_left = 0
                
                color = plan.get('color') if plan else None
                
                if color == 'vip':
                    # 👑 VIP ПРОФІЛЬ - МЕГА АХУЄННИЙ (адаптовано без синтаксичних помилок)
                    profile_text = (
                        f"<b>👑 ВІП ПРОФІЛЬ 👑</b>\n"
                        f"{level_info['icon']} <b>{level_info['title'].upper()}</b>\n"
                        f"🎮 <b>ГРАВЕЦЬ:</b> @{username}\n"
                            f"👑 <b>СТАТУС:</b> ВІП ЛЕГЕНДА\n" + admin_line + f"⏰ <b>ПІДПИСКА:</b> {days_left} днів\n"
                        f"\n"
                        f"{level_info['icon']} <b>РОЗМІР:</b> {size} см\n"
                        f"🎯 <b>ІГОР:</b> {total_games}\n"
                        f"🔥 <b>СЕРІЯ:</b> {daily_streak} днів\n"
                        f"💰 <b>МОНЕТ:</b> {total_coins}\n"
                        f"\n"
                        f"🏆 <b>ПОЗИЦІЯ:</b> #{position} у чаті\n"
                        f"🌍 <b>ГЛОБАЛЬНА:</b> #{global_position} у світі\n"
                        f"\n"
                        f"{progress_bar}\n"
                        f"📊 <b>ПРОГРЕС:</b> {progress_percentage}% до {level_info['next_level']}\n"
                        f"\n"
                        f"💎 <b>ПЕРЕВАГИ:</b> АКТИВНІ\n"
                        f"\n"
                        f"<i>🌟 Ти - частина ВІП еліти! Продовжуй вражати! 🌟</i>"
                    )
                elif color == 'premium':
                    profile_text = (
                        f"<b>💎 ПРЕМІУМ ПРОФІЛЬ 💎</b>\n"
                        f"{level_info['icon']} <b>{level_info['title'].upper()}</b>\n"
                        f"🎮 <b>ГРАВЕЦЬ:</b> @{username}\n"
                        f"💎 <b>СТАТУС:</b> ПРЕМІУМ ПРОФІЛЬ\n" + admin_line + f"⏰ <b>ПІДПИСКА:</b> {days_left} днів\n"
                        f"\n"
                        f"{level_info['icon']} <b>РОЗМІР:</b> {size} см\n"
                        f"🎯 <b>ІГОР:</b> {total_games}\n"
                        f"🔥 <b>СЕРІЯ:</b> {daily_streak} днів\n"
                        f"💰 <b>МОНЕТ:</b> {total_coins}\n"
                        f"\n"
                        f"🏆 <b>ПОЗИЦІЯ:</b> #{position} у чаті\n"
                        f"🌍 <b>ГЛОБАЛЬНА:</b> #{global_position} у світі\n"
                        f"\n"
                        f"{progress_bar}\n"
                        f"📊 <b>ПРОГРЕС:</b> {progress_percentage}% до {level_info['next_level']}\n"
                        f"\n"
                        f"⭐ <b>БОНУСИ:</b> АКТИВНІ\n"
                        f"\n"
                        f"<i>💫 Ти на преміум рівні! Час домінувати! 💫</i>"
                    )
                else:
                    profile_text = (
                        f"<b>⭐ СТАРТЕР ПРОФІЛЬ ⭐</b>\n"
                        f"{level_info['icon']} <b>{level_info['title'].upper()}</b>\n"
                        f"🎮 <b>ГРАВЕЦЬ:</b> @{username}\n"
                        f"⭐ <b>СТАТУС:</b> СТАРТЕР\n" + admin_line + f"⏰ <b>ПІДПИСКА:</b> {days_left} днів\n"
                        f"\n"
                        f"{level_info['icon']} <b>РОЗМІР:</b> {size} см\n"
                        f"🎯 <b>ІГОР:</b> {total_games}\n"
                        f"🔥 <b>СЕРІЯ:</b> {daily_streak} днів\n"
                        f"💰 <b>МОНЕТ:</b> {total_coins}\n"
                        f"\n"
                        f"🏆 <b>ПОЗИЦІЯ:</b> #{position} у чаті\n"
                        f"🌍 <b>ГЛОБАЛЬНА:</b> #{global_position} у світі\n"
                        f"\n"
                        f"{progress_bar}\n"
                        f"📊 <b>ПРОГРЕС:</b> {progress_percentage}% до {level_info['next_level']}\n"
                        f"\n"
                        f"✨ <b>БОНУСИ:</b> АКТИВНІ\n"
                        f"\n"
                        f"<i>🚀 Чудовий старт! Продовжуй у тому ж дусі! 🚀</i>"
                    )
                
                # Клавіатура для преміум користувачів
                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="👑 МОЯ ПІДПИСКА", callback_data="my_subscription"),
                     InlineKeyboardButton(text="💎 ПЕРЕВАГИ", callback_data="premium_benefits")],
                    [InlineKeyboardButton(text="🎮 ГРАТИ", callback_data="play_game"),
                     InlineKeyboardButton(text="📊 СТАТИСТИКА", callback_data="stats")],
                    [InlineKeyboardButton(text="🏆 ТОПИ", callback_data="top_list")]
                ])
                
            else:
                # 🎯 БАЗОВИЙ ПРОФІЛЬ - АЛЕ ТЕЖ ДУЖЕ КРУТИЙ
                profile_text = (
                    f"<b>🎮 ПРОФІЛЬ ГРАВЦЯ 🎮</b>\n"
                    f"{level_info['icon']} <b>{level_info['title'].upper()}</b>\n"
                    f"🎮 <b>ГРАВЕЦЬ:</b> @{username}\n"
                    f"{level_info['icon']} <b>СТАТУС:</b> {level_info['title']}\n" + admin_line + f"🔸 <b>ПІДПИСКА:</b> БАЗОВИЙ\n"
                    f"\n"
                    f"{level_info['icon']} <b>РОЗМІР СІСІКА:</b> {size} см\n"
                    f"🎯 <b>ВСЬОГО ІГОР:</b> {total_games}\n"
                    f"🔥 <b>СЕРІЯ ДНІВ:</b> {daily_streak} днів\n"
                    f"💰 <b>МОНЕТИ:</b> {total_coins}\n"
                    f"\n"
                    f"🏆 <b>ПОЗИЦІЯ В ЧАТІ:</b> #{position}\n"
                    f"🌍 <b>ГЛОБАЛЬНА ПОЗИЦІЯ:</b> #{global_position}\n"
                    f"\n"
                    f"{progress_bar}\n"
                    f"📊 <b>ПРОГРЕС:</b> {progress_percentage}% до {level_info['next_level']}\n"
                    f"\n"
                    f"💎 <b>ПРЕМІУМ:</b> НЕ АКТИВНИЙ\n"
                    f"\n"
                    f"<i>🚀 Придбай підписку для розблокування повного потенціалу! 🚀</i>"
                )
                
                # Проста клавіатура для базових користувачів
                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="💎 ОТРИМАТИ ПІДПИСКУ", callback_data="get_premium")],
                    [InlineKeyboardButton(text="🎮 ПОЧАТИ ГРУ", callback_data="play_game"),
                     InlineKeyboardButton(text="📊 СТАТИСТИКА", callback_data="stats")],
                    [InlineKeyboardButton(text="🏆 ТОП ГРАВЦІВ", callback_data="top_players")]
                ])
            
            await message.answer(profile_text, reply_markup=keyboard, parse_mode="HTML")
            logger.info(f"Успішно показано профіль для {username}")
            
        except Exception as e:
            logger.error(f"Помилка в profile_command: {e}", exc_info=True)
            # Резервний варіант - але теж крутий
            username = message.from_user.username or message.from_user.first_name or "Гравець"
            backup_text = (
                f"<b>🎮 ПРОФІЛЬ ГРАВЦЯ 🎮</b>\n\n"
                f"╔══════════════════════╗\n"
                f"║ 👤 <b>ГРАВЕЦЬ:</b> @{username} ║\n"
                f"║ 📏 <b>РОЗМІР:</b> 0 см 🌱    ║\n"
                f"║ 🎯 <b>ІГОР:</b> 0           ║\n"
                f"║ 💰 <b>МОНЕТ:</b> 0           ║\n"
                f"║ 🌟 <b>СТАТУС:</b> НОВАЧОК    ║\n"
                f"╚══════════════════════╝\n\n"
                f"<i>🎮 Використай /sisika_grow щоб почати гру!</i>"
            )
            await message.answer(backup_text, parse_mode="HTML")

    def _get_player_level(self, size: int) -> dict:
        """Визначення рівня гравця на основі розміру"""
        if size >= 500:
            return {"title": "БОГ", "icon": "🌟", "next_level": "MAX", "min_size": 500}
        elif size >= 300:
            return {"title": "МІФ", "icon": "⚡", "next_level": "БОГ", "min_size": 300}
        elif size >= 200:
            return {"title": "ЛЕГЕНДА", "icon": "🚀", "next_level": "МІФ", "min_size": 200}
        elif size >= 150:
            return {"title": "МАЙСТЕР", "icon": "👑", "next_level": "ЛЕГЕНДА", "min_size": 150}
        elif size >= 100:
            return {"title": "ЕКСПЕРТ", "icon": "💎", "next_level": "МАЙСТЕР", "min_size": 100}
        elif size >= 75:
            return {"title": "ПРОФІ", "icon": "🔥", "next_level": "ЕКСПЕРТ", "min_size": 75}
        elif size >= 50:
            return {"title": "ДОСВІДЧЕНИЙ", "icon": "⭐", "next_level": "ПРОФІ", "min_size": 50}
        elif size >= 25:
            return {"title": "ПОЧАТКІВЕЦЬ", "icon": "🌻", "next_level": "ДОСВІДЧЕНИЙ", "min_size": 25}
        elif size >= 10:
            return {"title": "НОВАЧОК", "icon": "🌿", "next_level": "ПОЧАТКІВЕЦЬ", "min_size": 10}
        else:
            return {"title": "ЗАРОДОК", "icon": "🌱", "next_level": "НОВАЧОК", "min_size": 0}

    def _calculate_level_progress(self, size: int, level_info: dict) -> int:
        """Розрахунок прогресу до наступного рівня"""
        level_thresholds = {
            "ЗАРОДОК": 10, "НОВАЧОК": 25, "ПОЧАТКІВЕЦЬ": 50,
            "ДОСВІДЧЕНИЙ": 75, "ПРОФІ": 100, "ЕКСПЕРТ": 150,
            "МАЙСТЕР": 200, "ЛЕГЕНДА": 300, "МІФ": 500
        }
        
        current_level = level_info['title']
        if current_level == "БОГ":
            return 100
        
        next_level_min = level_thresholds.get(current_level, 100)
        current_min = level_info['min_size']
        
        try:
            progress = ((size - current_min) / (next_level_min - current_min)) * 100
        except Exception:
            progress = 0
        return min(100, max(0, int(progress)))

    def _create_progress_bar(self, percentage: int) -> str:
        """Створення візуальної шкали прогресу"""
        bars = 20
        filled_bars = int(percentage / 100 * bars)
        empty_bars = bars - filled_bars
        
        # Різні стилі прогресу в залежності від відсотка
        if percentage < 25:
            filled_char = "░"
        elif percentage < 50:
            filled_char = "▒"
        elif percentage < 75:
            filled_char = "▓"
        else:
            filled_char = "█"
        
        empty_char = "─"
        
        progress_bar = f"{filled_char * filled_bars}{empty_char * empty_bars}"
        return f"[{progress_bar}]"
    
    async def sisika_top_command(self, message: types.Message):
        """Топ гравців чату"""
        try:
            chat_id = message.chat.id
            logger.info(f"Обробка команди /sisika_top для чату {chat_id}")
            
            top = get_chat_top(chat_id, 10)
            
            if not top:
                await message.answer(
                    "📊 <b>У цьому чаті ще ніхто не грав!</b>\n\n"
                    "🎮 Будь першим - використай /sisika_grow\n"
                    "💫 І твоє ім'я з'явиться тут!",
                    parse_mode="HTML"
                )
                return
            
            top_text = "🏆 <b>ТОП 10 ГРАВЦІВ ЧАТУ</b>\n┌─────────────────────────\n"
            
            for i, (user_id, username, first_name, last_name, size) in enumerate(top, 1):
                if username:
                    display_name = f"@{username}"
                else:
                    display_name = f"{first_name} {last_name}".strip()
                    if not display_name:
                        display_name = f"Гравець {i}"
                
                # Медалі для перших трьох місць
                if i == 1:
                    medal = "🥇"
                elif i == 2:
                    medal = "🥈"
                elif i == 3:
                    medal = "🥉"
                else:
                    medal = f"{i}."
                
                top_text += f"│ {medal} {display_name} — <b>{size} см</b>\n"
            
            top_text += "└─────────────────────────\n💫 <i>Грай та піднімайся в рейтингу!</i>"
            
            await message.answer(top_text, parse_mode="HTML")
            logger.info(f"Успішно показано топ для чату {chat_id}")
            
        except Exception as e:
            logger.error(f"Помилка в sisika_top_command: {e}")
            await message.answer(
                "❌ <b>Помилка при завантаженні топу!</b>\n\n"
                "🔧 <i>Спробуйте ще раз</i>",
                parse_mode="HTML"
            )
    
    async def global_top_command(self, message: types.Message):
        """Глобальний топ"""
        try:
            logger.info("Обробка команди /sisika_global_top")
            
            top = get_global_top(10)
            
            if not top:
                await message.answer(
                    "🌍 <b>Ще ніхто не грав у грі!</b>\n\n"
                    "🎮 Стань першим - /sisika_grow\n"
                    "💫 Завоюй світове визнання!",
                    parse_mode="HTML"
                )
                return
            
            top_text = "🌍 <b>ГЛОБАЛЬНИЙ ТОП 10</b>\n┌─────────────────────────\n"
            
            for i, (user_id, username, first_name, last_name, total_size) in enumerate(top, 1):
                if username:
                    display_name = f"@{username}"
                else:
                    display_name = f"{first_name} {last_name}".strip()
                    if not display_name:
                        display_name = f"Гравець {i}"
                
                if i == 1:
                    medal = "👑"
                elif i == 2:
                    medal = "💎"
                elif i == 3:
                    medal = "⭐"
                else:
                    medal = f"{i}."
                
                top_text += f"│ {medal} {display_name} — <b>{total_size} см</b>\n"
            
            top_text += "└─────────────────────────\n🌟 <i>Найкращі гравці з усіх чатів!</i>"
            
            await message.answer(top_text, parse_mode="HTML")
            logger.info("Успішно показано глобальний топ")
            
        except Exception as e:
            logger.error(f"Помилка в global_top_command: {e}")
            await message.answer(
                "❌ <b>Помилка при завантаженні глобального топу!</b>\n\n"
                "🔧 <i>Спробуйте ще раз</i>",
                parse_mode="HTML"
            )
    
    async def sisika_fight_command(self, message: types.Message):
        """Покращена система бійки сісіками з підтвердженням"""
        try:
            if not message.reply_to_message:
                await message.answer(
                    "⚔️ <b>СИСТЕМА БІЙКИ СІСІКАМИ</b>\n\n"
                    "🎯 <b>Як це працює:</b>\n"
                    "1. Знайди повідомлення противника\n"
                    "2. Відповідай на нього командою /sisika_fight\n"
                    "3. Противник має підтвердити бійку\n"
                    "4. Дивись результат битви!\n\n"
                    "💫 <b>Правила:</b>\n"
                    "• 🏆 Переможець: +1-3 см\n"
                    "• 💔 Програвший: -1-3 см\n"
                    "• ⚡ Бонуси за підписку\n"
                    "• 🎲 Елемент удачі\n\n"
                    "📝 <i>Відповідай на повідомлення гравця цією командою!</i>",
                    parse_mode="HTML"
                )
                return
            
            user1 = message.from_user  # Той, хто кидає виклик
            user2 = message.reply_to_message.from_user  # Той, кому кидають виклик
            
            if user1.id == user2.id:
                await message.answer(
                    "🤔 <b>Самобійка заборонена!</b>\n\n"
                    "💫 <i>Знайди справжнього противника для більш захоплюючої битви!</i>",
                    parse_mode="HTML"
                )
                return
            
            chat_id = message.chat.id
            fight_id = f"{user1.id}_{user2.id}_{chat_id}_{int(datetime.now().timestamp())}"
            
            # Перевіряємо, чи не надто часто кидають виклик
            if self._is_fight_cooldown(user1.id):
                await message.answer(
                    "⏰ <b>Занадто часто!</b>\n\n"
                    "💫 <i>Зачекай 5 хвилин перед наступною бійкою з цим гравцем</i>",
                    parse_mode="HTML"
                )
                return
            
            # Зберігаємо інформацію про виклик
            self.active_fights[fight_id] = {
                'challenger': user1,
                'opponent': user2,
                'chat_id': chat_id,
                'message_id': message.message_id,
                'created_at': datetime.now(),
                'status': 'pending'
            }
            
            # Надсилаємо запит на підтвердження
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ ПРИЙНЯТИ БІЙКУ /go", callback_data=f"accept_fight_{fight_id}")],
                [InlineKeyboardButton(text="❌ ВІДМОВИТИСЯ /decline", callback_data=f"decline_fight_{fight_id}")]
            ])
            
            challenge_text = (
                f"🎯 <b>ВИКЛИК НА БІЙКУ!</b>\n\n"
                f"⚔️ <b>{user1.first_name}</b> викликає тебе на бійку сіськами!\n\n"
                f"💫 <b>Для підтвердження:</b>\n"
                f"• Натисни кнопку нижче\n"
                f"• Або відповідь на це повідомлення командою <code>/go</code>\n\n"
                f"⏰ <i>Запит дійсний 2 хвилини</i>"
            )
            
            challenge_msg = await message.answer(challenge_text, parse_mode="HTML", reply_markup=keyboard)
            
            # Зберігаємо ID повідомлення для подальшого оновлення
            self.active_fights[fight_id]['challenge_message_id'] = challenge_msg.message_id
            
            # Встановлюємо таймер на видалення простроченого виклику
            asyncio.create_task(self._expire_fight_request(fight_id))
            
        except Exception as e:
            logger.error(f"Помилка в sisika_fight_command: {e}", exc_info=True)
            await message.answer(
                "❌ <b>Помилка при створенні виклику!</b>\n\n"
                "🔧 <i>Спробуй ще раз через декілька хвилин</i>",
                parse_mode="HTML"
            )

    async def accept_fight_command(self, message: types.Message):
        """Обробка команди підтвердження бою /go"""
        try:
            if not message.reply_to_message:
                await message.answer(
                    "❌ <b>Потрібно відповісти на виклик!</b>\n\n"
                    "💫 <i>Відповідай на повідомлення з викликом командою /go</i>",
                    parse_mode="HTML"
                )
                return
            
            # Шукаємо активний виклик за ID повідомлення
            challenge_message_id = message.reply_to_message.message_id
            fight_id = None
            
            for fid, fight_data in self.active_fights.items():
                if fight_data.get('challenge_message_id') == challenge_message_id:
                    fight_id = fid
                    break
            
            if not fight_id:
                await message.answer(
                    "❌ <b>Виклик не знайдений або прострочений!</b>\n\n"
                    "💫 <i>Запит на бійку дійсний лише 2 хвилини</i>",
                    parse_mode="HTML"
                )
                return
            
            await self._process_fight(fight_id, message)
            
        except Exception as e:
            logger.error(f"Помилка в accept_fight_command: {e}", exc_info=True)
            await message.answer(
                "❌ <b>Помилка при підтвердженні бою!</b>\n\n"
                "🔧 <i>Спробуй ще раз</i>",
                parse_mode="HTML"
            )

    async def decline_fight_command(self, message: types.Message):
        """Обробка команди відмови від бою /decline"""
        try:
            if not message.reply_to_message:
                await message.answer(
                    "❌ <b>Потрібно відповісти на виклик!</b>\n\n"
                    "💫 <i>Відповідай на повідомлення з викликом командою /decline</i>",
                    parse_mode="HTML"
                )
                return
            
            # Шукаємо активний виклик
            challenge_message_id = message.reply_to_message.message_id
            fight_id = None
            
            for fid, fight_data in self.active_fights.items():
                if fight_data.get('challenge_message_id') == challenge_message_id:
                    fight_id = fid
                    break
            
            if not fight_id:
                await message.answer(
                    "❌ <b>Виклик не знайдений!</b>",
                    parse_mode="HTML"
                )
                return
            
            fight_data = self.active_fights[fight_id]
            
            # Видаляємо виклик
            del self.active_fights[fight_id]
            
            await message.answer(
                f"❌ <b>Бійку відхилено!</b>\n\n"
                f"💫 <i>{fight_data['opponent'].first_name} відмовився від битви з {fight_data['challenger'].first_name}</i>",
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Помилка в decline_fight_command: {e}", exc_info=True)

    async def _process_fight(self, fight_id: str, message: types.Message):
        """Обробка самої бійки"""
        try:
            fight_data = self.active_fights.get(fight_id)
            if not fight_data:
                return
            
            # Позначаємо бійку як активну
            fight_data['status'] = 'active'
            
            user1 = fight_data['challenger']
            user2 = fight_data['opponent']
            chat_id = fight_data['chat_id']
            
            # Отримуємо дані гравців
            user1_data = get_user_size_data(user1.id, chat_id)
            user2_data = get_user_size_data(user2.id, chat_id)
            
            size1 = user1_data[2] if user1_data else random.randint(5, 15)
            size2 = user2_data[2] if user2_data else random.randint(5, 15)
            
            # Покращена система бою з бонусами
            base_luck = random.randint(-15, 20)
            
            # Бонуси за підписку
            sub1 = get_user_subscription(user1.id)
            sub2 = get_user_subscription(user2.id)
            
            sub_bonus1 = 5 if sub1 and sub1.get('is_active') else 0
            sub_bonus2 = 5 if sub2 and sub2.get('is_active') else 0
            
            # Фактор досвіду (більше ігор = більше вміння)
            user1_games = get_user_data(user1.id)[6] if get_user_data(user1.id) else 0
            user2_games = get_user_data(user2.id)[6] if get_user_data(user2.id) else 0
            
            exp_bonus1 = min(user1_games // 50, 10)
            exp_bonus2 = min(user2_games // 50, 10)
            
            # Фактор активності (стрик)
            streak_bonus1 = min((user1_data[4] if user1_data else 0) // 7, 5)
            streak_bonus2 = min((user2_data[4] if user2_data else 0) // 7, 5)
            
            total1 = size1 + base_luck + sub_bonus1 + exp_bonus1 + streak_bonus1
            total2 = size2 + base_luck + sub_bonus2 + exp_bonus2 + streak_bonus2
            
            # Гарантуємо мінімальний результат
            total1 = max(1, total1)
            total2 = max(1, total2)
            
            if total1 > total2:
                winner = user1
                loser = user2
                winner_size = size1
                loser_size = size2
                diff = total1 - total2
            else:
                winner = user2
                loser = user1
                winner_size = size2
                loser_size = size1
                diff = total2 - total1
            
            # Розраховуємо зміни розміру (обмеження +3/-3)
            size_change_winner = min(3, max(1, diff // 10 + 1))
            size_change_loser = min(3, max(1, diff // 10 + 1))
            
            # Застосовуємо зміни
            new_winner_size = winner_size + size_change_winner
            new_loser_size = max(0, loser_size - size_change_loser)
            
            # Оновлюємо розміри в базі
            update_user_size_data(winner.id, chat_id, new_winner_size)
            update_user_size_data(loser.id, chat_id, new_loser_size)
            
            # Додаємо монети переможцю
            coins_reward = min(diff // 5, 10)
            add_user_coins(winner.id, coins_reward)
            
            # Генеруємо результат битви
            result_text = self._generate_fight_result(
                winner, loser, winner_size, loser_size, 
                new_winner_size, new_loser_size,
                total1, total2, diff, size_change_winner, size_change_loser,
                coins_reward, sub_bonus1, sub_bonus2, exp_bonus1, exp_bonus2
            )
            
            await message.answer(result_text, parse_mode="HTML")
            
            # Видаляємо виклик після обробки
            if fight_id in self.active_fights:
                del self.active_fights[fight_id]
                
        except Exception as e:
            logger.error(f"Помилка в _process_fight: {e}", exc_info=True)

    def _generate_fight_result(self, winner, loser, winner_size, loser_size, 
                              new_winner_size, new_loser_size, total1, total2, diff,
                              size_change_winner, size_change_loser, coins_reward,
                              sub_bonus1, sub_bonus2, exp_bonus1, exp_bonus2):
        """Генерація красивого результату битви"""
        
        winner_name = winner.username or winner.first_name
        loser_name = loser.username or loser.first_name
        
        # Визначаємо тип перемоги
        if diff > 30:
            comment = "💀 АБСОЛЮТНЕ ЗНИЩЕННЯ!"
            emoji = "💀"
        elif diff > 20:
            comment = "💥 РОЗГРОМНА ПЕРЕМОГА!"
            emoji = "💥"
        elif diff > 15:
            comment = "🔥 ВПЕВНЕНА ПЕРЕМОГА!"
            emoji = "🔥"
        elif diff > 10:
            comment = "⚡ СИЛЬНА ПЕРЕМОГА!"
            emoji = "⚡"
        elif diff > 5:
            comment = "🎯 НАПРУЖЕНА БИТВА!"
            emoji = "🎯"
        else:
            comment = "⚔️ МАЙЖЕ НІЧИЯ!"
            emoji = "⚔️"
        
        # Бонусна інформація
        bonus_info = []
        if sub_bonus1 > 0 or sub_bonus2 > 0:
            bonus_info.append("💎 Преміум бонуси")
        if exp_bonus1 > 0 or exp_bonus2 > 0:
            bonus_info.append("🎯 Досвід битв")
        if coins_reward > 5:
            bonus_info.append("💰 Велика нагорода")
        
        bonus_text = " | ".join(bonus_info) if bonus_info else "⚔️ Чиста сила"
        
        fight_text = (
            f"{emoji} <b>РЕЗУЛЬТАТ БІЙКИ СІСІКАМИ</b> {emoji}\n"
            f"╔{'═' * 35}╗\n"
            f"║ {comment:<33} ║\n"
            f"║ {bonus_text:<33} ║\n"
            f"╠{'═' * 35}╣\n"
            f"║ 🥊 <b>{winner_name}</b> ({winner_size} см){' ' * (15 - len(winner_name))} ║\n"
            f"║ {'VS':^35} ║\n"
            f"║ 🥊 <b>{loser_name}</b> ({loser_size} см){' ' * (16 - len(loser_name))} ║\n"
            f"╠{'═' * 35}╣\n"
            f"║ 🏆 <b>ПЕРЕМОЖЕЦЬ:</b> {winner_name}{' ' * (18 - len(winner_name))} ║\n"
            f"║ 💔 <b>ПОРАЗКА:</b> {loser_name}{' ' * (20 - len(loser_name))} ║\n"
            f"║ 📊 <b>ФІНАЛЬНИЙ РАХУНОК:</b> {max(total1, total2)}:{min(total1, total2)}{' ' * 6} ║\n"
            f"║ 📈 <b>ПЕРЕВАГА:</b> {diff} см{' ' * (22 - len(str(diff)))} ║\n"
            f"╠{'═' * 35}╣\n"
            f"║ 📏 <b>НОВИЙ РОЗМІР {winner_name}:</b> {new_winner_size} см (+{size_change_winner}){' ' * (5 - len(str(new_winner_size)))} ║\n"
            f"║ 📏 <b>НОВИЙ РОЗМІР {loser_name}:</b> {new_loser_size} см (-{size_change_loser}){' ' * (6 - len(str(new_loser_size)))} ║\n"
        )
        
        if coins_reward > 0:
            fight_text += f"║ 💰 <b>НАГОРОДА ПЕРЕМОЖЦЯ:</b> +{coins_reward} монет{' ' * (10 - len(str(coins_reward)))} ║\n"
        
        fight_text += (
            f"╚{'═' * 35}╝\n\n"
            f"💫 <i>Готовий до наступної битви? Кидай виклик!</i>"
        )
        
        return fight_text

    def _is_fight_cooldown(self, user_id: int) -> bool:
        """Перевірка кд на бійки"""
        current_time = datetime.now()
        for fight_data in self.active_fights.values():
            if (fight_data['challenger'].id == user_id and 
                (current_time - fight_data['created_at']).total_seconds() < 300):  # 5 хвилин
                return True
        return False

    async def _expire_fight_request(self, fight_id: str):
        """Автоматичне видалення прострочених викликів"""
        await asyncio.sleep(120)  # 2 хвилини
        
        if fight_id in self.active_fights and self.active_fights[fight_id]['status'] == 'pending':
            del self.active_fights[fight_id]
    
    async def sisika_promo_command(self, message: types.Message):
        """Використання промокоду"""
        try:
            args = message.text.split()
            if len(args) < 2:
                await message.answer(
                    "🎁 <b>Використання промокоду</b>\n\n"
                    "📝 <b>Формат:</b> /sisika_promo КОД\n"
                    "💫 <b>Приклад:</b> /sisika_promo WELCOME2024\n\n"
                    "✨ <i>Промокоди дають бонуси до розміру!</i>",
                    parse_mode="HTML"
                )
                return
            
            code = args[1].upper()
            
            # Тимчасово - фіктивні промокоди
            promocodes = {
                "WELCOME": 5,
                "START": 3,
                "BONUS": 7
            }
            
            if code in promocodes:
                bonus = promocodes[code]
                user_id = message.from_user.id
                chat_id = message.chat.id
                
                size_data = get_user_size_data(user_id, chat_id)
                current_size = (size_data[2] if size_data else 0) + bonus
                
                update_user_size_data(user_id, chat_id, current_size)
                
                await message.answer(
                    f"🎉 <b>ПРОМОКОД АКТИВОВАНО!</b>\n\n"
                    f"✨ <b>Код:</b> {code}\n"
                    f"📏 <b>Бонус:</b> +{bonus} см\n"
                    f"💫 <b>Новий розмір:</b> {current_size} см\n\n"
                    f"🌟 <i>Дякуємо за використання!</i>",
                    parse_mode="HTML"
                )
            else:
                await message.answer(
                    "❌ <b>НЕДІЙСНИЙ ПРОМОКОД</b>\n\n"
                    "💫 <i>Перевір правильність коду або спробуй інший</i>",
                    parse_mode="HTML"
                )
                
        except Exception as e:
            logger.error(f"Помилка в sisika_promo_command: {e}")
            await message.answer(
                "❌ <b>Помилка при активації промокоду!</b>\n\n"
                "🔧 <i>Спробуйте ще раз</i>",
                parse_mode="HTML"
            )
    
    async def coins_command(self, message: types.Message):
        """Перевірити баланс монет"""
        try:
            user_id = message.from_user.id
            user_data = get_user_data(user_id)
            
            if not user_data:
                await message.answer(
                    "❌ <b>Ти ще не грав(ла) в грі!</b>\n\n"
                    "🎮 Використай команду /sisika_grow щоб розпочати!",
                    parse_mode="HTML"
                )
                return
            
            total_coins = user_data[5]
            subscription = get_user_subscription(user_id)
            
            response = (
                f"💰 <b>ТВІЙ ГАМАНЕЦЬ</b>\n\n"
                f"🪙 <b>Монети:</b> {total_coins}\n"
                f"💎 <b>Статус:</b> {'Преміум' if subscription['is_active'] else 'Базовий'}\n\n"
            )
            
            if subscription['is_active']:
                if subscription['type'] == 'year':
                    response += f"👑 <b>VIP бонус:</b> 3x монети за гру\n"
                else:
                    response += f"💎 <b>Преміум бонус:</b> 2x монети за гру\n"
            
            response += f"\n💫 <i>Грай більше - отримуй більше монет!</i>"
            
            await message.answer(response, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка в coins_command: {e}")
            await message.answer(
                "❌ <b>Помилка при перевірці балансу!</b>\n\n"
                "🔧 <i>Спробуйте ще раз</i>",
                parse_mode="HTML"
            )
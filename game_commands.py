import random
from datetime import datetime
from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from database import (
    get_user_data, get_user_size_data, update_user_size_data, 
    add_user_coins, get_user_position, get_global_user_position,
    get_user_subscription, update_user_data, get_chat_top, get_global_top
)

class GameCommands:
    def __init__(self, bot):
        self.bot = bot
        self.router = Router()
    
    def register_handlers(self, router: Router):
        """Реєстрація обробників"""
        router.include_router(self.router)
        
        # Реєстрація команд
        self.router.message.register(self.sisika_grow_command, Command("sisika_grow"))
        self.router.message.register(self.profile_command, Command("profile"))
        self.router.message.register(self.sisika_top_command, Command("sisika_top"))
        self.router.message.register(self.global_top_command, Command("sisika_global_top"))
        self.router.message.register(self.sisika_fight_command, Command("sisika_fight"))
        self.router.message.register(self.sisika_promo_command, Command("sisika_promo"))
    
    async def sisika_grow_command(self, message: types.Message):
        """Команда зміни розміру сісіка"""
        user_id = message.from_user.id
        chat_id = message.chat.id
        user = message.from_user
        
        # Оновлюємо дані користувача
        update_user_data(user_id, user.username or "", user.first_name or "", user.last_name or "")
        
        size_data = get_user_size_data(user_id, chat_id)
        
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
    
    async def profile_command(self, message: types.Message):
        """Команда профілю"""
        user_id = message.from_user.id
        chat_id = message.chat.id
        
        user_data = get_user_data(user_id)
        size_data = get_user_size_data(user_id, chat_id)
        
        if not user_data:
            await message.answer(
                "❌ <b>Ти ще не грав(ла) в грі!</b>\n\n"
                "🎮 Використай команду /sisika_grow щоб розпочати свою пригоду!\n"
                "💫 Це твій шанс стати легендою!",
                parse_mode="HTML"
            )
            return
        
        subscription = get_user_subscription(user_id)
        position = get_user_position(user_id, chat_id)
        global_position = get_global_user_position(user_id)
        
        size = size_data[2] if size_data else 0
        total_games = user_data[8]
        daily_streak = size_data[4] if size_data else 0
        total_coins = user_data[7]
        username = message.from_user.username or message.from_user.first_name
        
        # Визначення статусу
        if size >= 100:
            status = "💎 Легенда"
            status_icon = "💎"
            status_desc = "Ти досяг(ла) вершин!"
        elif size >= 50:
            status = "🔥 Профі" 
            status_icon = "🔥"
            status_desc = "Досвідчений гравець!"
        elif size >= 20:
            status = "⭐ Досвідчений"
            status_icon = "⭐"
            status_desc = "Хороші результати!"
        else:
            status = "🌱 Новачок"
            status_icon = "🌱"
            status_desc = "Тільки починаєш!"
        
        # Інформація про підписку
        if subscription['is_active']:
            days_left = (datetime.fromisoformat(subscription['until']) - datetime.now()).days
            sub_icon = "💎" if subscription['type'] == 'month' else "👑"
            sub_name = "Преміум" if subscription['type'] == 'month' else "VIP"
            sub_text = f"{sub_icon} {sub_name} ({days_left} дн.)"
        else:
            sub_text = "🔸 Без підписки"
        
        # Красивий профіль
        profile_text = (
            f"👤 <b>ПРОФІЛЬ ГРАВЦЯ</b>\n"
            f"┌─────────────────────────\n"
            f"│ 🆔 <b>Гравець:</b> @{username}\n"
            f"│ {status_icon} <b>Статус:</b> {status}\n"
            f"│ 💎 <b>Підписка:</b> {sub_text}\n"
            f"├─────────────────────────\n"
            f"│ 📏 <b>Розмір сісіка:</b> {size} см\n"
            f"│ 🎮 <b>Всього ігор:</b> {total_games}\n"
            f"│ 🔥 <b>Серія днів:</b> {daily_streak}\n"
            f"│ 🪙 <b>Монети:</b> {total_coins}\n"
            f"├─────────────────────────\n"
            f"│ 🏆 <b>Позиція в чаті:</b> #{position}\n"
            f"│ 🌍 <b>Глобальна позиція:</b> #{global_position}\n"
            f"└─────────────────────────\n\n"
            f"💫 <i>{status_desc}</i>"
        )
        
        await message.answer(profile_text, parse_mode="HTML")
    
    async def sisika_top_command(self, message: types.Message):
        """Топ гравців чату"""
        chat_id = message.chat.id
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
            
            # Іконки для різних розмірів
            if size >= 100:
                icon = "💎"
            elif size >= 50:
                icon = "🔥"
            elif size >= 20:
                icon = "⭐"
            else:
                icon = "🌱"
            
            top_text += f"│ {medal} {icon} {display_name} — <b>{size} см</b>\n"
        
        top_text += "└─────────────────────────\n💫 <i>Грай та піднімайся в рейтингу!</i>"
        
        await message.answer(top_text, parse_mode="HTML")
    
    async def global_top_command(self, message: types.Message):
        """Глобальний топ"""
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
    
    async def sisika_fight_command(self, message: types.Message):
        """Бійка сісіками"""
        if not message.reply_to_message:
            await message.answer(
                "⚔️ <b>Бійка сісіками</b>\n\n"
                "❌ <b>Потрібно вибрати противника!</b>\n\n"
                "📝 <i>Відповідай на повідомлення гравця цією командою</i>\n"
                "💥 <i>І перевір, чий сісік сильніший!</i>",
                parse_mode="HTML"
            )
            return
        
        user1 = message.from_user
        user2 = message.reply_to_message.from_user
        
        if user1.id == user2.id:
            await message.answer(
                "🤔 <b>Не можна битися з самим собою!</b>\n\n"
                "💫 <i>Знайди справжнього противника!</i>",
                parse_mode="HTML"
            )
            return
        
        chat_id = message.chat.id
        
        user1_data = get_user_size_data(user1.id, chat_id)
        user2_data = get_user_size_data(user2.id, chat_id)
        
        size1 = user1_data[2] if user1_data else random.randint(5, 15)
        size2 = user2_data[2] if user2_data else random.randint(5, 15)
        
        # Система бою з випадковістю
        luck1 = random.randint(-10, 15)
        luck2 = random.randint(-10, 15)
        
        total1 = size1 + luck1
        total2 = size2 + luck2
        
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
        
        winner_name = winner.username or winner.first_name
        loser_name = loser.username or loser.first_name
        
        # Різні коментарі
        if diff > 20:
            comment = "💥 РОЗГРОМНА ПЕРЕМОГА!"
            desc = "Суперник розгромлений!"
        elif diff > 10:
            comment = "🔥 ВПЕВНЕНА ПЕРЕМОГА!"
            desc = "Чудовий результат!"
        else:
            comment = "⚔️ НАПРУЖЕНА БИТВА!"
            desc = "Боролися до останнього!"
        
        fight_text = (
            f"⚔️ <b>БІЙКА СІСІКАМИ</b>\n"
            f"┌─────────────────────────\n"
            f"│ {comment}\n"
            f"├─────────────────────────\n"
            f"│ 🥊 <b>{winner_name}</b> ({winner_size} см)\n"
            f"│ 🆚\n"
            f"│ 🥊 <b>{loser_name}</b> ({loser_size} см)\n"
            f"├─────────────────────────\n"
            f"│ 🏆 <b>ПЕРЕМОЖЕЦЬ:</b> {winner_name}!\n"
            f"│ 💔 <b>ПОРАЗКА:</b> {loser_name}\n"
            f"│ 🎯 <b>РАХУНОК:</b> {max(total1, total2)} - {min(total1, total2)}\n"
            f"└─────────────────────────\n\n"
            f"💫 <i>{desc}</i>"
        )
        
        await message.answer(fight_text, parse_mode="HTML")
    
    async def sisika_promo_command(self, message: types.Message):
        """Використання промокоду"""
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
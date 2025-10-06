import json
import os
from datetime import datetime, timedelta
from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from database import get_user_data, get_user_subscription, update_subscription

class SubscriptionManager:
    def __init__(self, bot):
        self.bot = bot
        self.router = Router()
        
        # Плани підписок
        self.subscription_plans = {
            "month": {
                "name": "💎 Преміум (1 місяць)",
                "price": "2.99€",
                "days": 30,
                "features": [
                    "🎮 Більше см за кожну гру",
                    "🪙 2x монети за гру",
                    "🌟 Преміум статус",
                    "📊 Розширена статистика",
                    "🎁 Ексклюзивні функції",
                    "⚡ Пріоритетна підтримка"
                ]
            },
            "year": {
                "name": "👑 VIP (1 рік)",
                "price": "19.99€",
                "days": 365,
                "features": [
                    "🚀 Максимум см за гру",
                    "💎 3x монети за гру",
                    "👑 VIP статус",
                    "📈 Пріоритет в топах",
                    "🎯 Ексклюзивні можливості",
                    "⭐ Без реклами",
                    "💫 Особистий помічник"
                ]
            }
        }
    
    def register_handlers(self, router: Router):
        """Реєстрація обробників"""
        router.include_router(self.router)
        
        # Реєстрація команд
        self.router.message.register(self.subscription_command, Command("subscription"))
        self.router.callback_query.register(self.handle_subscription_callback, F.data.startswith("sub_"))
    
    async def subscription_command(self, message: types.Message):
        """Команда підписки"""
        user_id = message.from_user.id
        subscription = get_user_subscription(user_id)
        user_data = get_user_data(user_id)
        total_coins = user_data[7] if user_data else 0
        
        # Клавіатура
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💎 Преміум (1 місяць)", callback_data="sub_month")],
            [InlineKeyboardButton(text="👑 VIP (1 рік)", callback_data="sub_year")],
            [InlineKeyboardButton(text="🎁 Акції та бонуси", callback_data="sub_bonus")],
            [InlineKeyboardButton(text="ℹ️ Детальна інформація", callback_data="sub_info")]
        ])
        
        # Статус поточної підписки
        if subscription['is_active']:
            days_left = (datetime.fromisoformat(subscription['until']) - datetime.now()).days
            sub_icon = "💎" if subscription['type'] == 'month' else "👑"
            sub_name = "Преміум" if subscription['type'] == 'month' else "VIP"
            status_text = f"🟢 Активна ({days_left} днів залишилось)"
            current_sub = f"{sub_icon} {sub_name}"
        else:
            status_text = "🔴 Не активна"
            current_sub = "Без підписки"
        
        response = (
            f"💎 <b>СИСТЕМА ПРЕМІУМ ПІДПИСОК</b>\n\n"
            
            f"📊 <b>Твій статус:</b>\n"
            f"├ 💼 Поточна підписка: {current_sub}\n"
            f"├ 🔸 Статус: {status_text}\n"
            f"└ 🪙 Твої монети: {total_coins}\n\n"
            
            f"🚀 <b>Доступні підписки:</b>\n"
            f"├ 💎 Преміум - {self.subscription_plans['month']['price']}\n"
            f"└ 👑 VIP - {self.subscription_plans['year']['price']}\n\n"
            
            f"💫 <i>Обери підписку та отримуй бонуси!</i>"
        )
        
        await message.answer(response, reply_markup=keyboard, parse_mode="HTML")
    
    async def handle_subscription_callback(self, callback: types.CallbackQuery):
        """Обробка кнопок підписки"""
        user_id = callback.from_user.id
        data = callback.data
        
        if data == "sub_month":
            await self.show_subscription_details(callback, "month")
        elif data == "sub_year":
            await self.show_subscription_details(callback, "year")
        elif data == "sub_bonus":
            await self.show_bonus_info(callback)
        elif data == "sub_info":
            await self.show_detailed_info(callback)
    
    async def show_subscription_details(self, callback: types.CallbackQuery, sub_type: str):
        """Показати деталі підписки"""
        plan = self.subscription_plans[sub_type]
        
        # Клавіатура для покупки
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"✅ Купити за {plan['price']}", callback_data=f"buy_{sub_type}")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="sub_back")]
        ])
        
        features_text = "\n".join([f"├ {feature}" for feature in plan['features']])
        
        response = (
            f"{plan['name']}\n\n"
            f"💰 <b>Ціна:</b> {plan['price']}\n"
            f"📅 <b>Термін:</b> {plan['days']} днів\n\n"
            f"🎁 <b>Що отримуєш:</b>\n"
            f"{features_text}\n\n"
            f"💫 <i>Натисни кнопку нижче для покупки</i>"
        )
        
        await callback.message.edit_text(response, reply_markup=keyboard, parse_mode="HTML")
        await callback.answer()
    
    async def show_bonus_info(self, callback: types.CallbackQuery):
        """Інформація про акції"""
        response = (
            "🎁 <b>АКЦІЇ ТА БОНУСИ</b>\n\n"
            
            "✨ <b>Поточні пропозиції:</b>\n"
            "├ 🎊 Перша гра: гарантоване збільшення\n"
            "├ 🔥 Серія днів: додаткові бонуси\n"
            "├ 💫 Активність: монети за кожну гру\n"
            "└ 🌟 Промокоди: бонуси до розміру\n\n"
            
            "📢 <b>Спеціальні пропозиції:</b>\n"
            "├ 🎯 Сезонні знижки\n"
            "├ 💝 Подарунки за активність\n"
            "└ 🏆 Турніри та конкурси\n\n"
            "💫 <i>Слідкуй за оновленнями!</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="sub_back")]
        ])
        
        await callback.message.edit_text(response, reply_markup=keyboard, parse_mode="HTML")
        await callback.answer()
    
    async def show_detailed_info(self, callback: types.CallbackQuery):
        """Детальна інформація про підписки"""
        response = (
            "ℹ️ <b>ДЕТАЛЬНА ІНФОРМАЦІЯ ПРО ПІДПИСКИ</b>\n\n"
            
            "💎 <b>Преміум (1 місяць):</b>\n"
            "├ 🎮 +2-5 см до кожної гри\n"
            "├ 🪙 2x монети за гру\n"
            "├ 🌟 Спеціальний статус\n"
            "├ 📊 Детальна статистика\n"
            "├ 🎁 Додаткові функції\n"
            "└ ⚡ Швидка підтримка\n\n"
            
            "👑 <b>VIP (1 рік):</b>\n"
            "├ 🚀 +3-8 см до кожної гри\n"
            "├ 💎 3x монети за гру\n"
            "├ 👑 Ексклюзивний статус\n"
            "├ 📈 Пріоритет в рейтингах\n"
            "├ 🎯 Унікальні можливості\n"
            "├ ⭐ Відсутність реклами\n"
            "└ 💫 Персональний супровід\n\n"
            
            "💫 <i>Підписка - це інвестиція в твій успіх!</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="sub_back")]
        ])
        
        await callback.message.edit_text(response, reply_markup=keyboard, parse_mode="HTML")
        await callback.answer()
    
    async def process_purchase(self, callback: types.CallbackQuery, sub_type: str):
        """Обробка покупки підписки"""
        user_id = callback.from_user.id
        
        # Для тестування - активація без оплати
        plan = self.subscription_plans[sub_type]
        
        if update_subscription(user_id, sub_type, plan['days']):
            await callback.message.edit_text(
                f"🎉 <b>ВІТАЮ З ПОКУПКОЮ!</b>\n\n"
                f"✨ <b>Підписка активована:</b> {plan['name']}\n"
                f"📅 <b>Термін дії:</b> {plan['days']} днів\n"
                f"🌟 <b>Статус:</b> АКТИВНИЙ\n\n"
                f"🎁 <b>Тепер ти отримуєш:</b>\n"
                f"{chr(10).join(['├ ' + feature for feature in plan['features']])}\n\n"
                f"💫 <i>Дякуємо за довіру! Грай з задоволенням!</i>",
                parse_mode="HTML"
            )
        else:
            await callback.answer("❌ Помилка при активації підписки!", show_alert=True)
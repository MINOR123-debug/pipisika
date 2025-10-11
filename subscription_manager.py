import json
import os
import random
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from io import BytesIO
import logging

from aiogram import Router, types, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    InlineKeyboardMarkup, 
    InlineKeyboardButton, 
    LabeledPrice,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove
)
from aiogram.exceptions import TelegramBadRequest

from database import (
    get_user_data, 
    get_user_subscription, 
    update_subscription, 
    get_all_chats, 
    get_all_subscribers,
    add_user_coins,
    get_user_size_data,
    save_stars_payment
)

logger = logging.getLogger(__name__)

# Стани для FSM
class SubscriptionStates(StatesGroup):
    waiting_promo_code = State()
    confirming_purchase = State()

class UltraStarsSubscriptionManager:
    """
    🌟 УЛЬТРА-МЕГА-ГІПЕР-ОПТИМІЗОВАНА СИСТЕМА ПІДПИСОК НА STARS 🌟
    ВЕРСІЯ 4.0 - ПОВНИЙ ФУНКЦІОНАЛ БЕЗ ЗАЙВИХ ФУНКЦІЙ
    """

    def __init__(self, bot):
        self.bot = bot
        self.router = Router()
        
        # Конфігурація платежів - ТІЛЬКИ STARS
        self.PAYMENT_PROVIDERS = {
            'test': '1744374395:TEST:MTc0NDM3NDM5NQ',
            'live': '1744374395:LIVE:YOUR_LIVE_TOKEN'
        }
        self.current_provider = 'test'
        
        # 🎯 МЕГА-УЛЬТРА-ПЛАНИ ПІДПИСОК
        self.subscription_plans = {
            "starter": {
                "name": "🚀 СТАРТ",
                "full_name": "🚀 СТАРТ ПІДПИСКА (7 ДНІВ)",
                "stars_price": 29,
                "days": 7,
                "badge": "🚀",
                "icon": "🚀",
                "color": "purple",
                "level": 1,
                "features": [
                    "🎮 +35% до збільшення сісіка",
                    "🪙 1.6x монети за гру",
                    "🌟 Стартовий преміум статус",
                    "📊 ПОВНА розширена статистика",
                    "🎁 75 монет бонусу",
                    "⚡ Пріоритетна підтримка 24/7",
                    "✨ Золоті емодзі в рейтингах",
                    "🎯 Додаткові щоденні нагороди",
                    "🔔 Персональні сповіщення",
                    "🏆 Спеціальні досягнення",
                    "📈 Базова аналітика гри",
                    "🎨 Кастомні кольори профілю"
                ],
                "limitations": [
                    "⏰ 7 днів доступу",
                    "📊 Стандартна статистика"
                ],
                "saving": "17%",
                "popular": True,
                "recommended": True,
                "bonus_coins": 75,
                "max_boost": 1.6
            },
            "premium": {
                "name": "💎 ПРЕМІУМ",
                "full_name": "💎 ПРЕМІУМ ПІДПИСКА (30 ДНІВ)",
                "stars_price": 99,
                "days": 30,
                "badge": "💎",
                "icon": "💎",
                "color": "gold",
                "level": 2,
                "features": [
                    "🚀 +60% до збільшення сісіка",
                    "💎 2.0x монети за кожну гру",
                    "👑 ЕКСКЛЮЗИВНИЙ ПРЕМІУМ статус",
                    "📈 ПРІОРИТЕТ у всіх топах",
                    "🎁 300 монет бонусу",
                    "⭐ ПОВНЕ видалення реклами",
                    "💫 ОСОБИСТИЙ game-помічник",
                    "🏆 ЕКСКЛЮЗИВНІ легендарні досягнення",
                    "🌟 ЗОЛОТА анімована рамка профілю",
                    "⚡ МАКСИМАЛЬНИЙ пріоритет підтримки",
                    "🎪 СПЕЦІАЛЬНІ івенти тільки для ПРЕМІУМ",
                    "💌 ПЕРСОНАЛЬНІ пропозиції від розробників",
                    "📊 ДЕТАЛЬНА аналітика гри",
                    "🎮 РАННІЙ доступ до нових функцій",
                    "🤝 ПРЕМІУМ спільнота",
                    "🎁 + щоденні бонуси!",
                    "🔧 Розширені налаштування",
                    "📱 Мобільні сповіщення"
                ],
                "limitations": [
                    "💫 Тільки для найвідданіших гравців"
                ],
                "saving": "52%",
                "popular": False,
                "recommended": False,
                "bonus_coins": 300,
                "max_boost": 2.0
            },
            "vip_year": {
                "name": "👑 VIP РІК",
                "full_name": "👑 VIP РІЧНА ПІДПИСКА (365 ДНІВ)",
                "stars_price": 499,
                "days": 365,
                "badge": "👑",
                "icon": "👑",
                "color": "premium",
                "level": 3,
                "features": [
                    "🚀 +100% до збільшення сісіка",
                    "💎 3.0x монети за кожну гру",
                    "👑 ЛЕГЕНДАРНИЙ VIP статус",
                    "📈 АБСОЛЮТНИЙ пріоритет у всіх топах",
                    "🎁 1000 монет бонусу",
                    "⭐ ПОВНЕ видалення реклами назавжди",
                    "💫 ПЕРСОНАЛЬНИЙ game-менеджер",
                    "🏆 УНІКАЛЬНІ легендарні досягнення",
                    "🌟 ДІАМАНТНА анімована рамка профілю",
                    "⚡ МИТТЄВА підтримка 24/7",
                    "🎪 ЕКСКЛЮЗИВНІ івенти тільки для VIP",
                    "💌 ОСОБИСТІ пропозиції від розробників",
                    "📊 ПОВНА детальна аналітика гри",
                    "🎮 ЕКСКЛЮЗИВНИЙ доступ до нових функцій",
                    "🤝 VIP спільнота",
                    "🎁 + щоденні мега-бонуси!",
                    "💰 Найкраща ціна за день!",
                    "🔒 Гарантія найкращого досвіду!",
                    "🎨 ПОВНА кастомізація",
                    "📊 AI-аналітика гри",
                    "🔔 ПЕРСОНАЛЬНІ нагадування"
                ],
                "limitations": [
                    "💫 Тільки для істинних легенд гри"
                ],
                "saving": "85%",
                "popular": False,
                "recommended": True,
                "bonus_coins": 1000,
                "max_boost": 3.0
            },
            "ultimate": {
                "name": "🌟 ULTIMATE",
                "full_name": "🌟 ULTIMATE ПІДПИСКА (90 ДНІВ)",
                "stars_price": 199,
                "days": 90,
                "badge": "🌟",
                "icon": "🌟",
                "color": "vip",
                "level": 4,
                "features": [
                    "🚀 +80% до збільшення сісіка",
                    "💎 2.5x монети за кожну гру",
                    "🌟 ULTIMATE статус",
                    "📈 МАКСИМАЛЬНИЙ пріоритет у топах",
                    "🎁 500 монет бонусу",
                    "⭐ ПОВНЕ видалення реклами",
                    "💫 ПЕРСОНАЛЬНИЙ game-консультант",
                    "🏆 ЕКСКЛЮЗИВНІ досягнення",
                    "🌟 ПЛАТИНОВА анімована рамка",
                    "⚡ ЕКСТРЕНА підтримка",
                    "🎪 ПЕРСОНАЛЬНІ івенти",
                    "💌 ІНДИВІДУАЛЬНІ пропозиції",
                    "📊 РОЗШИРЕНА аналітика",
                    "🎮 ПРІОРИТЕТНИЙ доступ до функцій",
                    "🤝 ULTIMATE спільнота",
                    "🎁 + щоденні преміум-бонуси!",
                    "🔧 РОЗШИРЕНА кастомізація",
                    "📱 ЕКСКЛЮЗИВНІ сповіщення",
                    "🎯 ПЕРСОНАЛЬНІ рекомендації",
                    "📊 ДЕТАЛЬНІ звіти"
                ],
                "limitations": [
                    "💫 Для найамбітніших гравців"
                ],
                "saving": "60%",
                "popular": False,
                "recommended": True,
                "bonus_coins": 500,
                "max_boost": 2.5
            }
        }
        
        # 🌟 РОЗШИРЕНА СИСТЕМА ПРОМОКОДІВ
        self.active_promocodes = {
            "WELCOME10": {"discount": 10, "type": "stars", "uses_left": 100, "min_plan": "starter"},
            "PREMIUM25": {"discount": 25, "type": "stars", "uses_left": 50, "min_plan": "premium"},
            "VIP50": {"discount": 50, "type": "stars", "uses_left": 25, "min_plan": "vip_year"},
            "ULTIMATE70": {"discount": 70, "type": "stars", "uses_left": 10, "min_plan": "ultimate"},
            "MEGADEAL30": {"discount": 30, "type": "stars", "uses_left": 30, "min_plan": "starter"},
            "SPECIAL2024": {"discount": 20, "type": "stars", "uses_left": 100, "min_plan": "starter"}
        }
        
        # 📊 РОЗШИРЕНА СТАТИСТИКА
        self.stats = {
            'total_sales': 0,
            'total_revenue_stars': 0,
            'active_subscriptions': 0,
            'popular_plan': 'starter',
            'daily_revenue': 0,
            'weekly_revenue': 0,
            'monthly_revenue': 0,
            'conversion_rate': 0.0,
            'user_satisfaction': 95.0
        }
        
        # 🎯 СИСТЕМИ ВІДСТЕЖЕННЯ
        self.user_sessions = {}
        self.payment_sessions = {}
        self.invoice_messages = {}
        
        # 🚀 Управление фоновой задачей очистки — не создаём таск в конструкторе
        # background task will be created when the bot's event loop is running via start()/stop()
        # will hold the background cleanup task; created in start()
        self._cleanup_task = None  # type: Optional[asyncio.Task]

    # ==================== ОСНОВНІ КОМАНДИ ====================

    async def subscription_command(self, message: types.Message):
        """✨ МЕГА-КОМАНДА ПІДПИСОК ✨"""
        try:
            user_id = message.from_user.id
            user_data = get_user_data(user_id)
            
            if not user_data:
                await self._send_epic_error(message, 
                    "❌ <b>РЕЄСТРАЦІЯ ПОТРІБНА!</b>",
                    "🚀 Використай /start для реєстрації в грі!"
                )
                return
            
            subscription = get_user_subscription(user_id)
            total_coins = user_data[5]
            
            # 🎨 ГЕНЕРАЦІЯ ЕПІЧНОГО ІНТЕРФЕЙСУ
            interface = await self._generate_ultra_interface(user_id, subscription, user_data)
            
            await message.answer(
                interface['response'], 
                reply_markup=interface['keyboard'], 
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Помилка в subscription_command: {e}", exc_info=True)
            await self._send_epic_error(message)

    async def premium_profile_command(self, message: types.Message):
        """👑 КОМАНДА ПРЕМІУМ ПРОФІЛЮ"""
        try:
            user_id = message.from_user.id
            user_data = get_user_data(user_id)
            
            if not user_data:
                await self._send_epic_error(message,
                    "❌ <b>РЕЄСТРАЦІЯ ПОТРІБНА!</b>",
                    "🎮 Почни гру з /start!"
                )
                return
            
            subscription = get_user_subscription(user_id)
            profile_data = await self._generate_premium_profile(user_id, user_data, subscription)
            
            await message.answer(
                profile_data['response'],
                reply_markup=profile_data['keyboard'],
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Помилка в premium_profile_command: {e}", exc_info=True)
            await self._send_epic_error(message)

    async def subscription_status_command(self, message: types.Message):
        """📊 КОМАНДА СТАТУСУ ПІДПИСКИ"""
        try:
            user_id = message.from_user.id
            subscription = get_user_subscription(user_id)
            user_data = get_user_data(user_id)
            
            status_data = await self._generate_animated_status(user_id, subscription, user_data)
            
            await message.answer(
                status_data['response'],
                reply_markup=status_data['keyboard'],
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Помилка в subscription_status_command: {e}", exc_info=True)
            await self._send_epic_error(message)

    # ==================== CALLBACK ОБРОБНИКИ ====================

    async def handle_main_menu_callback(self, callback: types.CallbackQuery):
        """⚡ УЛЬТРА-ОПТИМІЗОВАНИЙ ОБРОБНИК ГОЛОВНОГО МЕНЮ"""
        try:
            action = callback.data.replace("sub_", "")
            
            action_handlers = {
                "plans": self.show_all_plans,
                "my": self.show_my_subscription,
                "bonus": self.show_bonus_info,
                "help": self.show_help_info,
                "stats": self.show_global_stats,
                "payment": self.show_payment_methods,
                "profile": self.show_premium_profile
            }
            
            handler = action_handlers.get(action)
            if handler:
                await handler(callback)
            else:
                await callback.answer("🔍 Функція в розробці!", show_alert=True)
            
            await callback.answer()
            
        except Exception as e:
            logger.error(f"Помилка в handle_main_menu_callback: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def handle_plan_callback(self, callback: types.CallbackQuery):
        """🎯 ОБРОБНИК ВИБОРУ ПЛАНУ"""
        try:
            plan_type = callback.data.replace("plan_", "")
            
            if plan_type in self.subscription_plans:
                await self.show_plan_details(callback, plan_type)
            else:
                await callback.answer("❌ План не знайдено", show_alert=True)
            
            await callback.answer()
            
        except Exception as e:
            logger.error(f"Помилка в handle_plan_callback: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def handle_payment_callback(self, callback: types.CallbackQuery, state: FSMContext):
        """💳 ОБРОБНИК ОПЛАТИ"""
        try:
            data = callback.data.replace("pay_", "")
            parts = data.split("_")
            
            if len(parts) >= 2:
                plan_type = parts[0]
                payment_method = parts[1]
                
                await self.process_payment_selection(callback, plan_type, payment_method, state)
            else:
                await callback.answer("❌ Помилка вибору оплати", show_alert=True)
            
            await callback.answer()
            
        except Exception as e:
            logger.error(f"Помилка в handle_payment_callback: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def handle_back_callback(self, callback: types.CallbackQuery):
        """🔙 УЛЬТРА-ОПТИМІЗОВАНИЙ ОБРОБНИК НАЗАД"""
        try:
            data = callback.data.replace("back_", "")
            parts = data.split("_")
            
            navigation_map = {
                "main": self.subscription_command,
                "plans": self.show_all_plans,
                "profile": self.premium_profile_command
            }
            
            if len(parts) == 1:
                handler = navigation_map.get(parts[0])
                if handler:
                    await handler(callback.message)
            elif len(parts) == 2 and parts[0] == "details":
                plan_type = parts[1]
                if plan_type in self.subscription_plans:
                    await self.show_plan_details(callback, plan_type)
                else:
                    await self.show_all_plans(callback)
            else:
                await self.subscription_command(callback.message)
            
            await callback.answer()
            
        except Exception as e:
            logger.error(f"Помилка в handle_back_callback: {e}", exc_info=True)
            await self._send_callback_error(callback)

    # ==================== ПЛАТЕЖНА СИСТЕМА STARS ====================

    async def process_payment_selection(self, callback: types.CallbackQuery, plan_type: str, payment_method: str, state: FSMContext):
        """💫 ОБРОБКА ВИБОРУ ОПЛАТИ"""
        try:
            plan = self.subscription_plans[plan_type]
            user_id = callback.from_user.id
            
            # 🔍 ПЕРЕВІРКА ПОТОЧНОЇ ПІДПИСКИ
            current_sub = get_user_subscription(user_id)
            if current_sub['is_active'] and current_sub['type'] == plan_type:
                await callback.answer(
                    "✅ У тебе вже активована ця підписка!\n"
                    "📊 Деталі: /mysub",
                    show_alert=True
                )
                return
            
            if payment_method == 'stars':
                await self.create_ultra_stars_invoice(callback, plan_type)
            else:
                await callback.answer("❌ Невідомий спосіб оплати", show_alert=True)
                
        except Exception as e:
            logger.error(f"Помилка в process_payment_selection: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def create_ultra_stars_invoice(self, callback: types.CallbackQuery, plan_type: str):
        """✨ СТВОРЕННЯ УЛЬТРА-ІНВОЙСУ ДЛЯ STARS"""
        try:
            plan = self.subscription_plans[plan_type]
            user_id = callback.from_user.id
            
            # 💾 ЗБЕРІГАЄМО СЕСІЮ ІНВОЙСУ
            invoice_id = f"{user_id}_{int(datetime.now().timestamp())}"
            self.payment_sessions[invoice_id] = {
                'user_id': user_id,
                'plan_type': plan_type,
                'message_id': callback.message.message_id,
                'created_at': datetime.now()
            }
            
            prices = [LabeledPrice(label=plan['full_name'], amount=plan['stars_price'])]
            
            description = await self._generate_ultra_invoice_description(plan, user_id)

            provider_token = self._get_provider_token()
            if not provider_token:
                await callback.answer(
                    "❌ Платіжна система тимчасово недоступна\n"
                    "📞 Зверніться до підтримки: @sisika_support",
                    show_alert=True
                )
                return

            try:
                # 🎨 ВІДПРАВЛЯЄМО ЕПІЧНИЙ ІНВОЙС
                sent_message = await self.bot.send_invoice(
                    chat_id=callback.message.chat.id,
                    title=f"⭐ {plan['full_name']}",
                    description=description,
                    payload=f"subscription_{plan_type}_stars_{invoice_id}",
                    provider_token=provider_token,
                    currency="XTR",
                    prices=prices,
                    start_parameter=f"stars_{plan_type}",
                    need_email=False,
                    need_phone_number=False,
                    need_shipping_address=False,
                    is_flexible=False,
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text=f"⭐ ОПЛАТИТИ {plan['stars_price']} STARS", pay=True)],
                        [InlineKeyboardButton(text="🎁 Активні промокоди", callback_data="promo_list")],
                        [InlineKeyboardButton(text="💎 Інші плани", callback_data="sub_plans")],
                        [InlineKeyboardButton(text="🔙 Головне меню", callback_data="back_main")]
                    ])
                )
                
                # 💾 ЗБЕРІГАЄМО ID ПОВІДОМЛЕННЯ
                self.invoice_messages[invoice_id] = sent_message.message_id
                
            except TelegramBadRequest as e:
                error_msg = str(e)
                logger.error(f"Помилка створення інвойсу: {error_msg}")
                
                if 'PAYMENT_PROVIDER_INVALID' in error_msg.upper():
                    await callback.answer("❌ Помилка платіжної системи", show_alert=True)
                else:
                    await callback.answer("❌ Помилка створення рахунку", show_alert=True)
            
        except Exception as e:
            logger.error(f"Критична помилка створення інвойсу: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def process_pre_checkout_query(self, pre_checkout_query: types.PreCheckoutQuery):
        """🔐 ОБРОБКА PRE-CHECKOUT"""
        try:
            await self.bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)
            logger.info(f"Pre-checkout успішний для {pre_checkout_query.from_user.id}")
            
        except Exception as e:
            logger.error(f"Помилка pre-checkout: {e}", exc_info=True)
            await self.bot.answer_pre_checkout_query(
                pre_checkout_query.id, 
                ok=False, 
                error_message="Помилка обробки запиту"
            )

    async def process_successful_payment(self, message: types.Message):
        """🎉 УЛЬТРА-ОБРОБКА УСПІШНОЇ ОПЛАТИ STARS"""
        try:
            user_id = message.from_user.id
            payment_info = message.successful_payment
            user_data = get_user_data(user_id)
            
            if not user_data:
                await message.answer(
                    "❌ <b>ПОМИЛКА АКТИВАЦІЇ!</b>\n\n"
                    "💫 Користувач не знайдений в системі.\n"
                    "📞 Зверніться до підтримки: @sisika_support",
                    parse_mode="HTML"
                )
                return
            
            # 🔍 АНАЛІЗ PAYLOAD
            payload_parts = payment_info.invoice_payload.split('_')
            plan_type = payload_parts[1] if len(payload_parts) > 1 else 'starter'
            invoice_id = payload_parts[3] if len(payload_parts) > 3 else None
            
            plan = self.subscription_plans.get(plan_type, self.subscription_plans['starter'])
            username = user_data[1] or "Гравець"
            
            # 🗑️ ВИДАЛЯЄМО СТАРИЙ ІНВОЙС
            if invoice_id and invoice_id in self.invoice_messages:
                try:
                    await self.bot.delete_message(
                        chat_id=message.chat.id,
                        message_id=self.invoice_messages[invoice_id]
                    )
                    del self.invoice_messages[invoice_id]
                except Exception as e:
                    logger.warning(f"Не вдалося видалити інвойс: {e}")
            
            # ✅ АКТИВУЄМО ПІДПИСКУ
            if update_subscription(user_id, plan_type, plan['days'], 'stars', plan['stars_price'], plan['bonus_coins']):
                # 💰 ДОДАЄМО БОНУСНІ МОНЕТИ
                bonus_coins = plan['bonus_coins']
                add_user_coins(user_id, bonus_coins)
                
                # 💾 ЗБЕРІГАЄМО ПЛАТІЖ
                save_stars_payment(user_id, plan_type, payment_info.total_amount, bonus_coins)
                
                # 📈 ОНОВЛЮЄМО СТАТИСТИКУ
                self._update_ultra_stats(plan['stars_price'])
                
                # 🎨 ГЕНЕРУЄМО ПОВІДОМЛЕННЯ ПРО УСПІХ
                success_message = await self._generate_ultra_success_message(plan, payment_info, username, bonus_coins)
                await message.answer(success_message, parse_mode="HTML")
                
                # 🧾 ВІДПРАВЛЯЄМО ЕПІЧНИЙ ЧЕК
                await self.send_ultra_receipt(message, plan, payment_info, user_data)
                
                # 📢 АНОНСУЄМО НОВУ ПІДПИСКУ
                await self.announce_ultra_subscription(username, plan, user_id, 'stars')
                
            else:
                await message.answer(
                    "❌ <b>ПОМИЛКА АКТИВАЦІЇ!</b>\n\n"
                    "💫 Не вдалося активувати підписку.\n"
                    "📞 Зверніться до підтримки: @sisika_support",
                    parse_mode="HTML"
                )
                
        except Exception as e:
            logger.error(f"Критична помилка обробки платежу: {e}", exc_info=True)
            await message.answer(
                "❌ <b>КРИТИЧНА ПОМИЛКА!</b>\n\n"
                "💫 Сталася непередбачена помилка.\n"
                "📞 Негайно зверніться до підтримки: @sisika_support",
                parse_mode="HTML"
            )

    # ==================== СИСТЕМА ЧЕКІВ ====================

    async def send_ultra_receipt(self, message: types.Message, plan: dict, payment_info, user_data: tuple):
        """🧾 ВІДПРАВКА УЛЬТРА-ЧЕКА"""
        try:
            username = user_data[1] or f"{user_data[2]} {user_data[3]}".strip() or "Гравець"
            
            receipt_text = (
                "🧾 <b>ЕЛЕКТРОННИЙ ЧЕК ОПЛАТИ</b>\n\n"
                f"├ 📅 <b>Дата:</b> {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
                f"├ 👤 <b>Користувач:</b> {username}\n"
                f"├ 🆔 <b>ID:</b> {user_data[0]}\n"
                f"├ 💎 <b>Послуга:</b> {plan['full_name']}\n"
                f"├ 📅 <b>Термін:</b> {plan['days']} днів\n"
                f"├ ⭐ <b>Сума:</b> {payment_info.total_amount} Stars\n"
                f"├ 🎁 <b>Бонуси:</b> +{plan['bonus_coins']} монет\n"
                f"├ 💰 <b>Множник:</b> {plan.get('max_boost', 1.0)}x\n"
                f"├ 🔧 <b>Підтримка:</b> @sisika_support\n"
                f"└ 📄 <b>Чек ID:</b> {int(datetime.now().timestamp())}\n\n"
                "💫 <b>Цей чек є підтвердженням оплати!</b>\n"
                "📊 <i>Збережіть для звітності</i>"
            )
            
            await message.answer(receipt_text, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка створення чека: {e}", exc_info=True)

    # ==================== ІНФОРМАЦІЙНІ ЕКРАНИ ====================

    async def show_all_plans(self, callback: types.CallbackQuery):
        """🚀 ВІДОБРАЖЕННЯ ВСІХ ПЛАНІВ"""
        try:
            user_id = callback.from_user.id
            user_data = get_user_data(user_id)
            
            response = "🎯 <b>ДОСТУПНІ ПЛАНИ ПІДПИСОК</b>\n\n"
            
            # 📊 СОРТУЄМО ПЛАНИ ЗА РІВНЕМ
            sorted_plans = sorted(
                self.subscription_plans.items(),
                key=lambda x: x[1]['level']
            )
            
            for plan_id, plan in sorted_plans:
                plan_card = await self._generate_ultra_plan_card(plan_id, plan, user_data)
                response += f"{plan_card}\n"
            
            response += "\n💫 <b>Обери план для детального перегляду!</b>"
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🚀 СТАРТ (29⭐)", callback_data="plan_starter")],
                [InlineKeyboardButton(text="💎 ПРЕМІУМ (99⭐)", callback_data="plan_premium")],
                [InlineKeyboardButton(text="🌟 ULTIMATE (199⭐)", callback_data="plan_ultimate")],
                [InlineKeyboardButton(text="👑 VIP РІК (499⭐)", callback_data="plan_vip_year")],
                [InlineKeyboardButton(text="🔙 Головне меню", callback_data="back_main")]
            ])
            
            await callback.message.edit_text(response, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка в show_all_plans: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def show_plan_details(self, callback: types.CallbackQuery, plan_type: str):
        """🔍 ДЕТАЛЬНА ІНФОРМАЦІЯ ПРО ПЛАН"""
        try:
            plan = self.subscription_plans[plan_type]
            user_id = callback.from_user.id
            current_sub = get_user_subscription(user_id)
            user_data = get_user_data(user_id)
            
            response = await self._generate_ultra_plan_details(plan_type, plan, current_sub, user_data)
            keyboard = self._create_ultra_plan_keyboard(plan_type, current_sub, user_id)
            
            await callback.message.edit_text(response, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка в show_plan_details: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def show_my_subscription(self, callback: types.CallbackQuery):
        """📊 ДЕТАЛЬНА ІНФОРМАЦІЯ ПРО ПІДПИСКУ"""
        try:
            user_id = callback.from_user.id
            subscription = get_user_subscription(user_id)
            user_data = get_user_data(user_id)
            
            response = await self._generate_ultra_subscription_info(subscription, user_data)
            keyboard = self._create_management_keyboard(subscription, user_id)
            
            await callback.message.edit_text(response, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка в show_my_subscription: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def show_premium_profile(self, callback: types.CallbackQuery):
        """👑 ПРЕМІУМ ПРОФІЛЬ КОРИСТУВАЧА"""
        try:
            user_id = callback.from_user.id
            user_data = get_user_data(user_id)
            subscription = get_user_subscription(user_id)
            
            profile_data = await self._generate_premium_profile(user_id, user_data, subscription)
            
            await callback.message.edit_text(
                profile_data['response'],
                reply_markup=profile_data['keyboard'],
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"Помилка в show_premium_profile: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def show_bonus_info(self, callback: types.CallbackQuery):
        """🎁 ІНФОРМАЦІЯ ПРО БОНУСИ"""
        try:
            response = await self._generate_ultra_bonus_info()
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🎁 Активні промокоди", callback_data="promo_list")],
                [InlineKeyboardButton(text="💎 Купити підписку", callback_data="sub_plans")],
                [InlineKeyboardButton(text="🔙 Головне меню", callback_data="back_main")]
            ])
            
            await callback.message.edit_text(response, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка в show_bonus_info: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def show_help_info(self, callback: types.CallbackQuery):
        """❓ ДОПОМОГА ТА ПІДТРИМКА"""
        try:
            response = await self._generate_ultra_help_info()
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💳 Способи оплати", callback_data="info_payment")],
                [InlineKeyboardButton(text="📞 Зв'язатися з підтримкою", url="https://t.me/sisika_support")],
                [InlineKeyboardButton(text="🔙 Головне меню", callback_data="back_main")]
            ])
            
            await callback.message.edit_text(response, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка в show_help_info: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def show_payment_methods(self, callback: types.CallbackQuery):
        """💳 ІНФОРМАЦІЯ ПРО СПОСОБИ ОПЛАТИ"""
        try:
            response = await self._generate_ultra_payment_methods_info()
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💎 Переглянути плани", callback_data="sub_plans")],
                [InlineKeyboardButton(text="🔙 Головне меню", callback_data="back_main")]
            ])
            
            await callback.message.edit_text(response, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка в show_payment_methods: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def show_global_stats(self, callback: types.CallbackQuery):
        """📊 ГЛОБАЛЬНА СТАТИСТИКА"""
        try:
            response = await self._generate_ultra_global_stats()
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔄 Оновити", callback_data="sub_stats")],
                [InlineKeyboardButton(text="🔙 Головне меню", callback_data="back_main")]
            ])
            
            await callback.message.edit_text(response, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка в show_global_stats: {e}", exc_info=True)
            await self._send_callback_error(callback)

    async def show_active_promocodes(self, callback: types.CallbackQuery):
        """🎫 АКТИВНІ ПРОМОКОДИ"""
        try:
            response = "🎫 <b>АКТИВНІ ПРОМОКОДИ ДЛЯ STARS</b>\n\n"
            
            for code, details in self.active_promocodes.items():
                discount_text = f"{details['discount']}⭐"
                response += f"├ 🎁 <b>{code}</b> - знижка {discount_text}\n"
                response += f"└ 🔢 Залишилось: {details['uses_left']} використань\n\n"
            
            response += "💫 <i>Використовуй промокоди при оплаті для отримання знижки!</i>"
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Назад", callback_data="sub_bonus")]
            ])
            
            await callback.message.edit_text(response, reply_markup=keyboard, parse_mode="HTML")
            
        except Exception as e:
            logger.error(f"Помилка в show_active_promocodes: {e}", exc_info=True)
            await self._send_callback_error(callback)

    # ==================== УЛЬТРА-ГЕНЕРАТОРИ ТЕКСТУ ====================

    async def _generate_ultra_interface(self, user_id: int, subscription: dict, user_data: tuple) -> Dict[str, Any]:
        """🎨 ГЕНЕРАЦІЯ УЛЬТРА-ІНТЕРФЕЙСУ"""
        header = await self._generate_epic_header()
        status_block = await self._generate_ultra_status_block(subscription, user_data)
        plans_overview = await self._generate_ultra_plans_overview()
        user_stats = await self._generate_ultra_user_stats(user_id, subscription, user_data)
        special_offers = await self._generate_ultra_special_offers(user_id, subscription)
        
        response = (
            f"{header}\n\n"
            f"{status_block}\n"
            f"{user_stats}\n"
            f"{special_offers}\n"
            f"{plans_overview}\n"
            f"💫 <b><i>Обери ідеальну підписку для свого успіху!</i></b>"
        )
        
        keyboard = self._create_ultra_main_keyboard(subscription, user_id)
        
        return {'response': response, 'keyboard': keyboard}

    async def _generate_ultra_status_block(self, subscription: dict, user_data: tuple) -> str:
        """📊 ГЕНЕРАЦІЯ УЛЬТРА-СТАТУСУ"""
        if subscription['is_active']:
            days_left = (datetime.fromisoformat(subscription['until']) - datetime.now()).days
            plan = self.subscription_plans.get(subscription['type'], {})
            plan_name = plan.get('name', subscription['type'].capitalize())
            badge = plan.get('badge', '💎')
            
            # 🎯 ПРОГРЕС БАР
            total_days = plan.get('days', 30)
            progress_percent = min(100, int((1 - days_left / total_days) * 100))
            progress_bar = self._create_animated_progress_bar(progress_percent)
            
            return (
                f"✅ <b>ТВІЙ СТАТУС:</b> {badge} <b>{plan_name}</b>\n"
                f"├ ⏰ Залишилось: <code>{days_left}</code> днів\n"
                f"├ 📊 Прогрес: {progress_bar} {progress_percent}%\n"
                f"├ 🎁 Переваги: <code>{len(plan.get('features', []))}</code>\n"
                f"├ 💰 Множник: <code>{plan.get('max_boost', 1.0)}x</code>\n"
                f"└ 💫 Рівень: <b>ПРЕМІУМ</b> 🟢\n"
            )
        else:
            return (
                "🔸 <b>ТВІЙ СТАТУС:</b> Базовий акаунт\n"
                "├ 🎮 Доступні: Базові функції\n"
                "├ 🔸 Обмеження: Стандартні\n"
                "├ 💰 Множник: <code>1.0x</code>\n"
                "└ 💫 Рівень: <b>СТАНДАРТ</b> 🔴\n"
            )

    async def _generate_ultra_plan_card(self, plan_id: str, plan: dict, user_data: tuple) -> str:
        """🎴 ГЕНЕРАЦІЯ УЛЬТРА-КАРТКИ ПЛАНУ"""
        badges = []
        if plan.get('popular'):
            badges.append("🔥")
        if plan.get('recommended'):
            badges.append("💫")
            
        badge_text = " ".join(badges)
        price_text = f"⭐ {plan['stars_price']} Stars"
        
        return (
            f"{badge_text} {plan['icon']} <b>{plan['name']}</b>\n"
            f"├ 💰 Ціна: {price_text}\n"
            f"├ 📅 Термін: {plan['days']} днів\n"
            f"├ 💰 Економія: {plan['saving']}\n"
            f"├ 🎁 Бонуси: {len(plan['features'])} переваг\n"
            f"└ 💰 Множник: {plan.get('max_boost', 1.0)}x\n"
        )

    async def _generate_ultra_plan_details(self, plan_type: str, plan: dict, current_sub: dict, user_data: tuple) -> str:
        """🔍 ГЕНЕРАЦІЯ УЛЬТРА-ДЕТАЛЕЙ ПЛАНУ"""
        # 🎯 ОСОБЛИВОСТІ ДЛЯ ПОТОЧНИХ КОРИСТУВАЧІВ
        special_offer = ""
        if current_sub['is_active'] and current_sub['type'] == plan_type:
            days_left = (datetime.fromisoformat(current_sub['until']) - datetime.now()).days
            special_offer = (
                f"\n🎉 <b>У ТЕБЕ ВЖЕ АКТИВОВАНО ЦЮ ПІДПИСКУ!</b>\n"
                f"⏰ Залишилось: {days_left} днів\n\n"
            )
        
        price_text = f"⭐ {plan['stars_price']} Stars"
        
        # 🎁 ФІЧІ
        features_text = "\n".join([f"├ {feature}" for feature in plan['features'][:10]])
        if len(plan['features']) > 10:
            features_text += f"\n└ ... та ще {len(plan['features']) - 10} переваг!"
        
        # ⚠️ ОБМЕЖЕННЯ
        limitations_text = "\n".join([f"├ {limitation}" for limitation in plan.get('limitations', [])])
        
        return (
            f"{plan['icon']} <b>{plan['full_name']}</b>\n\n"
            f"💰 <b>ІНВЕСТИЦІЯ В УСПІХ:</b>\n"
            f"├ ⭐ Вартість: <code>{price_text}</code>\n"
            f"├ 📅 Термін: <code>{plan['days']} днів</code>\n"
            f"├ 🎁 Бонусні монети: +{plan['bonus_coins']}\n"
            f"├ 💰 Економія: <b>{plan['saving']}</b>\n"
            f"└ 💎 Множник: <b>{plan.get('max_boost', 1.0)}x</b>\n\n"
            f"{special_offer}"
            f"🎁 <b>ЩО ТИ ОТРИМУЄШ:</b>\n"
            f"{features_text}\n\n"
            f"⚠️ <b>ОБМЕЖЕННЯ:</b>\n"
            f"{limitations_text}\n\n"
            f"💫 <i>Обери спосіб оплати та отримуй переваги!</i>"
        )

    async def _generate_premium_profile(self, user_id: int, user_data: tuple, subscription: dict) -> Dict[str, Any]:
        """👑 ГЕНЕРАЦІЯ ПРЕМІУМ ПРОФІЛЮ"""
        total_coins = user_data[5]
        size_data = get_user_size_data(user_id, user_id)
        total_size = size_data[2] if size_data else 0
        
        if subscription['is_active']:
            plan = self.subscription_plans.get(subscription['type'], {})
            days_left = (datetime.fromisoformat(subscription['until']) - datetime.now()).days
            status_icon = "🟢"
            status_text = "АКТИВНА"
        else:
            plan = {}
            days_left = 0
            status_icon = "🔴"
            status_text = "НЕАКТИВНА"
        
        response = (
            f"👑 <b>ПРЕМІУМ ПРОФІЛЬ</b>\n\n"
            f"📊 <b>ОСНОВНА ІНФОРМАЦІЯ:</b>\n"
            f"├ 👤 Користувач: @{user_data[1] or 'Гравець'}\n"
            f"├ 🆔 ID: <code>{user_id}</code>\n"
            f"├ 🪙 Монети: <code>{total_coins}</code>\n"
            f"└ 📏 Розмір: <code>{total_size} см</code>\n\n"
            f"💎 <b>ПІДПИСКА:</b>\n"
            f"├ Статус: {status_icon} {status_text}\n"
        )
        
        if subscription['is_active']:
            response += (
                f"├ Тип: {plan.get('badge', '💎')} {plan.get('name', 'Преміум')}\n"
                f"├ Залишилось: <code>{days_left}</code> днів\n"
                f"├ Множник: <code>{plan.get('max_boost', 1.0)}x</code>\n"
                f"└ Бонуси: <code>{len(plan.get('features', []))}</code>\n\n"
            )
        else:
            response += "└ 💫 <i>Підписка не активована</i>\n\n"
        
        response += (
            f"🎯 <b>СТАТИСТИКА:</b>\n"
            f"├ Загальний розмір: <code>{total_size} см</code>\n"
            f"├ Загалом монет: <code>{total_coins}</code>\n"
            f"└ Статус: {'Преміум 🟢' if subscription['is_active'] else 'Стандарт 🔴'}\n\n"
            f"🎯 <i>Твій шлях до легенди починається тут!</i>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💎 Оновити підписку", callback_data="sub_plans")],
            [InlineKeyboardButton(text="📊 Статистика", callback_data="sub_stats")],
            [InlineKeyboardButton(text="🔙 Головне меню", callback_data="back_main")]
        ])
        
        return {'response': response, 'keyboard': keyboard}

    async def _generate_animated_status(self, user_id: int, subscription: dict, user_data: tuple) -> Dict[str, Any]:
        """📈 ГЕНЕРАЦІЯ АНІМОВАНОГО СТАТУСУ"""
        if subscription['is_active']:
            days_left = (datetime.fromisoformat(subscription['until']) - datetime.now()).days
            plan = self.subscription_plans.get(subscription['type'], {})
            
            # 🎯 ПРОГРЕС БАР
            total_days = plan.get('days', 30)
            progress_percent = min(100, int((1 - days_left / total_days) * 100))
            progress_bar = self._create_animated_progress_bar(progress_percent)
            
            response = (
                f"🎯 <b>СТАТУС ТВОЄЇ ПІДПИСКИ</b>\n\n"
                f"💎 <b>АКТИВНА ПІДПИСКА:</b>\n"
                f"├ Тип: {plan.get('badge', '💎')} <b>{plan.get('name', 'Преміум')}</b>\n"
                f"├ Залишилось: <code>{days_left}</code> днів\n"
                f"├ Множник: <code>{plan.get('max_boost', 1.0)}x</code>\n"
                f"└ Переваги: <code>{len(plan.get('features', []))}</code>\n\n"
                f"📊 <b>ПРОГРЕС:</b>\n"
                f"├ {progress_bar} {progress_percent}%\n"
                f"├ Використано: {total_days - days_left} з {total_days} днів\n"
                f"└ Щоденна вартість: {plan.get('stars_price', 0) / total_days:.1f}⭐\n\n"
                f"💫 <i>Ти частина преміум спільноти!</i>"
            )
        else:
            response = (
                "🎯 <b>СТАТУС ТВОЄЇ ПІДПИСКИ</b>\n\n"
                "🔸 <b>Поточна підписка:</b> Базовий акаунт\n\n"
                "💫 <b>ЩО ТИ ВТРАЧАЄШ:</b>\n"
                "├ 🎮 Більше см за гру\n"
                "├ 🪙 2-3x монети\n"
                "├ 🌟 Преміум статус\n"
                "├ 📊 Детальну статистику\n"
                "├ 🎁 Ексклюзивні функції\n"
                "├ ⚡ Пріоритетну підтримку\n"
                "└ 🏆 Спеціальні досягнення\n\n"
                "🚀 <i>Придбай підписку та отримай повний доступ!</i>"
            )
        
        keyboard = self._create_management_keyboard(subscription, user_id)
        
        return {'response': response, 'keyboard': keyboard}

    async def _generate_ultra_subscription_info(self, subscription: dict, user_data: tuple) -> str:
        """📋 ГЕНЕРАЦІЯ УЛЬТРА-ІНФОРМАЦІЇ ПРО ПІДПИСКУ"""
        if subscription['is_active']:
            days_left = (datetime.fromisoformat(subscription['until']) - datetime.now()).days
            plan = self.subscription_plans.get(subscription['type'], {})
            plan_name = plan.get('name', subscription['type'].capitalize())
            badge = plan.get('badge', '💎')
            
            # Прогрес бар
            total_days = plan.get('days', 30)
            progress_percent = min(100, int((1 - days_left / total_days) * 100))
            progress_bar = self._create_animated_progress_bar(progress_percent)
            
            features_preview = "\n".join([f"├ {feature}" for feature in plan.get('features', [])[:3]])
            
            return (
                f"{badge} <b>ТВОЯ ПІДПИСКА</b>\n\n"
                f"📊 <b>ДЕТАЛІ:</b>\n"
                f"├ 🎯 Тип: {badge} <b>{plan_name}</b>\n"
                f"├ ⏰ Залишилось: <code>{days_left}</code> днів\n"
                f"├ 📅 Завершення: {datetime.fromisoformat(subscription['until']).strftime('%d.%m.%Y %H:%M')}\n"
                f"└ 💰 Вартість: {plan.get('stars_price', 0)}⭐ еквівалент\n\n"
                f"📈 <b>ПРОГРЕС:</b>\n"
                f"├ {progress_bar} {progress_percent}%\n"
                f"├ Використано: {total_days - days_left} з {total_days} днів\n"
                f"└ Щоденна вартість: {plan.get('stars_price', 0) / total_days:.1f}⭐\n\n"
                f"🎁 <b>ТВОЇ ПЕРЕВАГИ:</b>\n"
                f"{features_preview}\n"
                f"└ ... та ще {len(plan.get('features', [])) - 3} переваг!\n\n"
                f"💫 <i>Ти частина преміум спільноти!</i>"
            )
        else:
            return (
                "🔸 <b>ТВІЙ СТАТУС</b>\n\n"
                "📊 <b>Поточна підписка:</b> Базовий акаунт\n\n"
                "💫 <b>ЩО ТИ ВТРАЧАЄШ:</b>\n"
                "├ 🎮 Більше см за гру\n"
                "├ 🪙 2-3x монети\n"
                "├ 🌟 Преміум статус\n"
                "├ 📊 Детальну статистику\n"
                "├ 🎁 Ексклюзивні функції\n"
                "├ ⚡ Пріоритетну підтримку\n"
                "└ 🏆 Спеціальні досягнення\n\n"
                "🚀 <i>Придбай підписку та отримай повний доступ!</i>"
            )

    # ==================== УЛЬТРА-КЛАВІАТУРИ ====================

    def _create_ultra_main_keyboard(self, subscription: dict, user_id: int) -> InlineKeyboardMarkup:
        """🎹 СТВОРЕННЯ УЛЬТРА-ГОЛОВНОЇ КЛАВІАТУРИ"""
        buttons = []
        
        if subscription['is_active']:
            buttons.append([InlineKeyboardButton(text="📊 Моя підписка", callback_data="sub_my")])
            buttons.append([InlineKeyboardButton(text="👑 Мій профіль", callback_data="sub_profile")])
        else:
            buttons.append([InlineKeyboardButton(text="💎 Переглянути плани", callback_data="sub_plans")])
        
        buttons.extend([
            [InlineKeyboardButton(text="🎁 Акції та бонуси", callback_data="sub_bonus")],
            [
                InlineKeyboardButton(text="💳 Оплата", callback_data="sub_payment"),
                InlineKeyboardButton(text="❓ Допомога", callback_data="sub_help")
            ],
            [InlineKeyboardButton(text="📊 Статистика", callback_data="sub_stats")]
        ])
        
        return InlineKeyboardMarkup(inline_keyboard=buttons)

    def _create_ultra_plan_keyboard(self, plan_type: str, current_sub: dict, user_id: int) -> InlineKeyboardMarkup:
        """🎹 СТВОРЕННЯ УЛЬТРА-КЛАВІАТУРИ ПЛАНУ"""
        buttons = []
        plan = self.subscription_plans[plan_type]
        
        if not current_sub['is_active'] or current_sub['type'] != plan_type:
            payment_button = InlineKeyboardButton(
                text=f"⭐ ОПЛАТИТИ {plan['stars_price']} STARS", 
                callback_data=f"pay_{plan_type}_stars"
            )
            buttons.append([payment_button])
        
        buttons.extend([
            [InlineKeyboardButton(text="🎁 Активні промокоди", callback_data="promo_list")],
            [InlineKeyboardButton(text="💎 Всі плани", callback_data="sub_plans")],
            [InlineKeyboardButton(text="🔙 Головне меню", callback_data="back_main")]
        ])
        
        return InlineKeyboardMarkup(inline_keyboard=buttons)

    def _create_management_keyboard(self, subscription: dict, user_id: int) -> InlineKeyboardMarkup:
        """🔧 СТВОРЕННЯ КЛАВІАТУРИ КЕРУВАННЯ"""
        buttons = []
        
        if subscription['is_active']:
            buttons.append([InlineKeyboardButton(text="🔄 Продовжити підписку", callback_data="sub_plans")])
        else:
            buttons.append([InlineKeyboardButton(text="💎 Купити підписку", callback_data="sub_plans")])
        
        buttons.append([InlineKeyboardButton(text="🔙 Головне меню", callback_data="back_main")])
        
        return InlineKeyboardMarkup(inline_keyboard=buttons)

    # ==================== УЛЬТРА-СИСТЕМА ПОВІДОМЛЕНЬ ====================

    async def _generate_ultra_success_message(self, plan: dict, payment_info, username: str, bonus_coins: int) -> str:
        """🎉 ГЕНЕРАЦІЯ УЛЬТРА-ПОВІДОМЛЕННЯ ПРО УСПІХ"""
        features_preview = "\n".join([f"├ {feature}" for feature in plan['features'][:8]])
        
        return (
            f"🎉 <b>ВІТАЄМО З УСПІШНОЮ ОПЛАТОЮ!</b> 🎉\n\n"
            f"📦 <b>ДЕТАЛІ ЗАМОВЛЕННЯ:</b>\n"
            f"├ 👤 Користувач: @{username}\n"
            f"├ 💎 Підписка: {plan['full_name']}\n"
            f"├ 📅 Термін: {plan['days']} днів\n"
            f"├ ⭐ Оплачено: {payment_info.total_amount} Stars\n"
            f"├ 🎁 Бонусні монети: +{bonus_coins}\n"
            f"├ 💰 Множник: {plan.get('max_boost', 1.0)}x\n"
            f"└ 🕒 Активна до: {(datetime.now() + timedelta(days=plan['days'])).strftime('%d.%m.%Y %H:%M')}\n\n"
            f"🎁 <b>ТЕПЕР ТИ ОТРИМУЄШ:</b>\n"
            f"{features_preview}\n"
            f"└ ... та ще {len(plan['features']) - 8} переваг!\n\n"
            f"💫 <b>ЛАСКАВО ПРОСИМО ДО ПРЕМІУМ СПІЛЬНОТИ!</b>\n\n"
            f"<i>Дякуємо за довіру! Твій успіх починається зараз! 🚀</i>"
        )

    async def _generate_ultra_invoice_description(self, plan: dict, user_id: int) -> str:
        """📝 ГЕНЕРАЦІЯ УЛЬТРА-ОПИСУ ІНВОЙСУ"""
        return (
            f"⭐ {plan['name']} підписка за {plan['stars_price']} Stars\n"
            f"Термін: {plan['days']} днів | Переваги: {len(plan['features'])}\n"
            f"Бонуси: +{plan['bonus_coins']} монет | Множник: {plan.get('max_boost', 1.0)}x\n"
            f"Підтримка: @sisika_support | ID: {user_id}"
        )

    # ==================== ДОДАТКОВІ ГЕНЕРАТОРИ ====================

    async def _generate_epic_header(self) -> str:
        """🌠 ГЕНЕРАЦІЯ ЕПІЧНОГО ЗАГОЛОВКА"""
        headers = [
            "🌟<b>✨ ПРЕМІУМ СИСТЕМА СІСІКА БОТА ✨</b>🌟",
            "💎<b>🚀 ПІДПИСКИ НА TELEGRAM STARS 🚀</b>💎", 
            "⭐<b>👑 СТАНЬ ЛЕГЕНДОЮ СІСІКА! 👑</b>⭐",
            "🎯<b>💫 ІНВЕСТУЙ В СВІЙ УСПІХ! 💫</b>🎯"
        ]
        return random.choice(headers)

    async def _generate_ultra_user_stats(self, user_id: int, subscription: dict, user_data: tuple) -> str:
        """📈 ГЕНЕРАЦІЯ УЛЬТРА-СТАТИСТИКИ КОРИСТУВАЧА"""
        total_coins = user_data[5]
        size_data = get_user_size_data(user_id, user_id)
        total_size = size_data[2] if size_data else 0
        
        return (
            f"📊 <b>ТВОЯ СТАТИСТИКА:</b>\n"
            f"├ 🪙 Монети: <code>{total_coins}</code>\n"
            f"├ 📏 Загальний розмір: <code>{total_size} см</code>\n"
            f"└ 💎 Преміум: {'🟢' if subscription['is_active'] else '🔴'}\n"
        )

    async def _generate_ultra_plans_overview(self) -> str:
        """💰 ГЕНЕРАЦІЯ УЛЬТРА-ОГЛЯДУ ПЛАНІВ"""
        return (
            "💰 <b>ІНВЕСТИЦІЇ В УСПІХ:</b>\n"
            "├ 🚀 <b>СТАРТ</b> - 29⭐ (7 днів) 💎\n"
            "├ 💎 <b>ПРЕМІУМ</b> - 99⭐ (30 днів) 👑\n"
            "├ 🌟 <b>ULTIMATE</b> - 199⭐ (90 днів) 🏆\n"
            "└ 👑 <b>VIP РІК</b> - 499⭐ (365 днів) ⭐\n"
        )

    async def _generate_ultra_special_offers(self, user_id: int, subscription: dict) -> str:
        """🎁 ГЕНЕРАЦІЯ УЛЬТРА-СПЕЦПРОПОЗИЦІЙ"""
        if subscription['is_active']:
            days_left = (datetime.fromisoformat(subscription['until']) - datetime.now()).days
            if days_left <= 3:
                return "🎁 <b>🔥 АКЦІЯ!</b> Продовжи підписку зараз та отримай +10% бонусних монет! 🔥\n\n"
            return "💫 <b>🌟 НЕ ПРОПУСТИ!</b> Stars оплата - найвигідніша на ринку! 🌟\n\n"
        else:
            return "🎯 <b>🎁 СПЕЦПРОПОЗИЦІЯ!</b> Отримай максимум переваг з преміум підпискою! 🎁\n\n"

    async def _generate_ultra_bonus_info(self) -> str:
        """🎊 ГЕНЕРАЦІЯ УЛЬТРА-ІНФОРМАЦІЇ ПРО БОНУСИ"""
        return (
            "🎁 <b>АКЦІЇ ТА БОНУСИ ДЛЯ STARS</b>\n\n"
            "🔥 <b>ПОСТІЙНІ АКЦІЇ:</b>\n"
            "├ ⭐ <b>Stars</b> - найвигідніші ціни!\n"
            "├ 🌟 <b>Старт підписка</b> - найпопулярніший вибір\n"
            "└ 🚀 <b>Преміум</b> - максимальна економія 52%\n\n"
            "🎊 <b>СПЕЦІАЛЬНІ ПРОПОЗИЦІЇ:</b>\n"
            "├ 🎄 Сезонні знижки до -60%\n"
            "├ 🎯 Турніри з безкоштовними підписками\n"
            "├ 🤝 Реферальна програма\n"
            "└ 🎪 Ексклюзивні івенти\n\n"
            "💎 <b>ДЛЯ ПРЕМІУМ КОРИСТУВАЧІВ:</b>\n"
            "├ ⭐ Додаткові бонуси\n"
            "├ 🎯 Пріоритет в акціях\n"
            "├ 💫 Ранній доступ до нових функцій\n"
            "└ 🏆 Ексклюзивні заходи\n\n"
            "📢 <b>СЛІДКУЙ ЗА ОНОВЛЕННЯМИ!</b>\n\n"
            "💫 <i>Не пропускай вигідні пропозиції!</i>"
        )

    async def _generate_ultra_help_info(self) -> str:
        """❓ ГЕНЕРАЦІЯ УЛЬТРА-ІНФОРМАЦІЇ ДОПОМОГИ"""
        return (
            "❓ <b>ДОПОМОГА ТА ПІДТРИМКА</b>\n\n"
            "💎 <b>ЩО ТАКЕ ПРЕМІУМ ПІДПИСКА?</b>\n"
            "Це спеціальний статус, який відкриває додаткові можливості в грі.\n\n"
            "🎯 <b>ЯК ПРАЦЮЄ ПІДПИСКА?</b>\n"
            "├ Активується на певний термін\n"
            "├ Дає доступ до преміум функцій\n"
            "├ Автоматично не продовжується\n"
            "└ Можна купити знову після закінчення\n\n"
            "🔄 <b>ЯК АКТИВУВАТИ?</b>\n"
            "1. Обери тип підписки\n"
            "2. Оплати через Telegram Stars\n"
            "3. Отримай доступ до переваг\n"
            "4. Насолоджуйся грою!\n\n"
            "💳 <b>СПОСОБИ ОПЛАТИ:</b>\n"
            "├ ⭐ <b>Telegram Stars</b> - миттєво та безпечно\n"
            "├ 📱 Зручно в додатку Telegram\n"
            "└ 🔐 Всі платежі захищені\n\n"
            "⚠️ <b>ВАЖЛИВО:</b>\n"
            "├ 💰 Коши не підлягають поверненню\n"
            "├ 📄 Чеки надаються\n"
            "├ 🔧 Технічні проблеми - звертайтесь\n"
            "└ 📞 Підтримка: @sisika_support\n\n"
            "💫 <i>Грай з комфортом та отримуй максимум від гри!</i>"
        )

    async def _generate_ultra_payment_methods_info(self) -> str:
        """💳 ГЕНЕРАЦІЯ УЛЬТРА-ІНФОРМАЦІЇ ПРО ОПЛАТУ"""
        return (
            "💳 <b>СПОСОБИ ОПЛАТИ - TELEGRAM STARS</b>\n\n"
            "⭐ <b>TELEGRAM STARS:</b>\n"
            "├ ⚡ Миттєва оплата\n"
            "├ 🔒 Максимальна безпека\n"
            "├ 📱 Зручно в Telegram\n"
            "├ 💰 Вигідні курси\n"
            "└ 🌍 Доступно по всьому світу\n\n"
            "🔄 <b>ЯК ОПЛАТИТИ?</b>\n"
            "1. Обери підписку\n"
            "2. Натисни 'Оплатити Stars'\n"
            "3. Підтвердь оплату в Telegram\n"
            "4. Отримай доступ миттєво!\n\n"
            "⚠️ <b>ВАЖЛИВО:</b>\n"
            "├ 🔒 Всі платежі захищені\n"
            "├ 📞 Підтримка: @sisika_support\n"
            "├ 💰 Коши не повертаються\n"
            "└ 📄 Чеки надаються\n\n"
            "💫 <i>Обери зручний спосіб та отримуй переваги!</i>"
        )

    async def _generate_ultra_global_stats(self) -> str:
        """📊 ГЕНЕРАЦІЯ УЛЬТРА-ГЛОБАЛЬНОЇ СТАТИСТИКИ"""
        total_users = len(get_all_subscribers())
        active_subs = sum(1 for user_id in get_all_subscribers() if get_user_subscription(user_id)['is_active'])
        
        return (
            "📊 <b>ГЛОБАЛЬНА СТАТИСТИКА STARS</b>\n\n"
            f"👥 <b>Всього користувачів:</b> {total_users}\n"
            f"💎 <b>Активних підписок:</b> {active_subs}\n"
            f"💰 <b>Конверсія:</b> {active_subs/max(1, total_users)*100:.1f}%\n"
            f"🎯 <b>Популярний план:</b> {self.stats['popular_plan']}\n"
            f"📈 <b>Всього продажів:</b> {self.stats['total_sales']}\n"
            f"⭐ <b>Зібрано Stars:</b> {self.stats['total_revenue_stars']}\n\n"
            "💫 <i>Статистика оновлюється в реальному часі</i>"
        )

    # ==================== СИСТЕМА ОЧИЩЕННЯ ====================

    async def _cleanup_worker(self):
        """🧹 ФОНОВЕ ОЧИЩЕННЯ ДАНИХ"""
        while True:
            try:
                await asyncio.sleep(3600)  # Кожну годину
                current_time = datetime.now()
                
                # 🗑️ ОЧИЩЕННЯ СТАРИХ СЕСІЙ
                expired_sessions = [
                    invoice_id for invoice_id, session in self.payment_sessions.items()
                    if (current_time - session['created_at']).total_seconds() > 3600  # 1 година
                ]
                
                for invoice_id in expired_sessions:
                    del self.payment_sessions[invoice_id]
                
                # 🗑️ ОЧИЩЕННЯ СТАРИХ ІНВОЙСІВ
                expired_invoices = [
                    invoice_id for invoice_id, message_id in self.invoice_messages.items()
                    if invoice_id not in self.payment_sessions
                ]
                
                for invoice_id in expired_invoices:
                    del self.invoice_messages[invoice_id]
                
                logger.info(f"Очищено {len(expired_sessions)} сесій та {len(expired_invoices)} інвойсів")
                
            except Exception as e:
                logger.error(f"Помилка очищення: {e}")

        # ==================== START / STOP ФОНОВИХ ПРОЦЕСІВ ====================

        async def start(self):
            """Start background workers. Must be called from a running event loop."""
            if self._cleanup_task is None or self._cleanup_task.done():
                self._cleanup_task = asyncio.create_task(self._cleanup_worker())

        async def stop(self):
            """Stop background workers gracefully."""
            if self._cleanup_task is not None:
                self._cleanup_task.cancel()
                try:
                    await self._cleanup_task
                except asyncio.CancelledError:
                    pass
                self._cleanup_task = None

    # ==================== УТИЛІТИ ====================

    def _create_animated_progress_bar(self, percent: int) -> str:
        """🎨 СТВОРЕННЯ АНІМОВАНОГО ПРОГРЕС БАРА"""
        bars = ["░", "▒", "▓", "█"]
        filled_bars = percent // 10
        animated_bar = ""
        
        for i in range(10):
            if i < filled_bars:
                animated_bar += bars[3]  # Заповнений
            elif i == filled_bars:
                animated_bar += bars[2]  # Напівзаповнений
            else:
                animated_bar += bars[0]  # Порожній
                
        return animated_bar

    def _update_ultra_stats(self, stars_amount: float):
        """📊 ОНОВЛЕННЯ УЛЬТРА-СТАТИСТИКИ"""
        self.stats['total_sales'] += 1
        self.stats['total_revenue_stars'] += stars_amount
        self.stats['active_subscriptions'] = len([uid for uid in get_all_subscribers() 
                                                if get_user_subscription(uid)['is_active']])

    def _get_provider_token(self) -> Optional[str]:
        """🔐 ОТРИМАННЯ ТОКЕНУ ПЛАТІЖНОГО ПРОВАЙДЕРА"""
        return self.PAYMENT_PROVIDERS.get(self.current_provider)

    # ==================== СИСТЕМА ПОМИЛОК ====================

    async def _send_epic_error(self, message: types.Message, title: str = None, description: str = None):
        """❌ ВІДПРАВКА ЕПІЧНОЇ ПОМИЛКИ"""
        error_title = title or "❌ <b>СТАЛАСЯ ПОМИЛКА!</b>"
        error_desc = description or "💫 Будь ласка, спробуйте пізніше або зверніться до підтримки: @sisika_support"
        
        await message.answer(
            f"{error_title}\n\n{error_desc}",
            parse_mode="HTML"
        )

    async def _send_callback_error(self, callback: types.CallbackQuery):
        """❌ ВІДПРАВКА ПОМИЛКИ CALLBACK"""
        await callback.answer("❌ Помилка обробки запиту", show_alert=True)

    # ==================== СИСТЕМА АНОНСІВ ====================

    async def announce_ultra_subscription(self, username: str, plan: dict, user_id: int, payment_method: str):
        """📢 АНОНС УЛЬТРА-ПІДПИСКИ"""
        try:
            announcement = (
                f"⭐ <b>НОВА ПРЕМІУМ ПІДПИСКА!</b> ⭐\n\n"
                f"🎉 @{username} придбав(ла) {plan['badge']} <b>{plan['name']}</b>\n"
                f"💰 Інвестиція: {plan['stars_price']}⭐\n"
                f"📅 Термін: {plan['days']} днів\n\n"
                f"💫 <i>Вітаємо з вибором найкращого!</i>"
            )
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💎 Отримати підписку", 
                                    url=f"https://t.me/{(await self.bot.get_me()).username}?start=premium")]
            ])
            
            # 📢 ВІДПРАВЛЯЄМО В ВИПАДКОВІ ЧАТИ
            chats = get_all_chats()
            if chats:
                selected_chats = random.sample(chats, min(3, len(chats)))
                
                for chat_id in selected_chats:
                    try:
                        await self.bot.send_message(
                            chat_id=chat_id,
                            text=announcement,
                            reply_markup=keyboard,
                            parse_mode="HTML"
                        )
                    except Exception as e:
                        logger.warning(f"Не вдалося відправити анонс в чат {chat_id}: {e}")
                        
        except Exception as e:
            logger.error(f"Помилка анонсу: {e}")

    # ==================== РЕЄСТРАЦІЯ ОБРОБНИКІВ ====================

    def register_handlers(self, router: Router):
        """🔧 РЕЄСТРАЦІЯ ВСІХ ОБРОБНИКІВ"""
        router.include_router(self.router)
        
        # 🎯 КОМАНДИ
        self.router.message.register(self.subscription_command, Command("subscription"))
        self.router.message.register(self.subscription_command, Command("premium"))
        self.router.message.register(self.subscription_command, Command("vip"))
        self.router.message.register(self.subscription_command, Command("stars"))
        self.router.message.register(self.subscription_command, Command("buy"))
        self.router.message.register(self.subscription_status_command, Command("mysub"))
        self.router.message.register(self.subscription_status_command, Command("mystatus"))
        self.router.message.register(self.premium_profile_command, Command("myprofile"))
        self.router.message.register(self.premium_profile_command, Command("profile"))
        
        # 🔄 CALLBACK ОБРОБНИКИ
        self.router.callback_query.register(self.handle_main_menu_callback, F.data.startswith("sub_"))
        self.router.callback_query.register(self.handle_payment_callback, F.data.startswith("pay_"))
        self.router.callback_query.register(self.handle_plan_callback, F.data.startswith("plan_"))
        self.router.callback_query.register(self.handle_back_callback, F.data.startswith("back_"))
        self.router.callback_query.register(self.handle_promo_callback, F.data.startswith("promo_"))
        self.router.callback_query.register(self.handle_info_callback, F.data.startswith("info_"))
        
        # FSM обробники
        self.router.message.register(self.process_promo_code, SubscriptionStates.waiting_promo_code)
        
        # 💳 ПЛАТЕЖІ
        self.router.pre_checkout_query.register(self.process_pre_checkout_query)
        self.router.message.register(self.process_successful_payment, F.successful_payment)

    # ==================== ПРОМОКОДИ ====================

    async def handle_promo_callback(self, callback: types.CallbackQuery, state: FSMContext):
        """🎫 ОБРОБКА ПРОМОКОДІВ"""
        try:
            action = callback.data.replace("promo_", "")
            
            if action == "list":
                await self.show_active_promocodes(callback)
            elif action == "enter":
                await self.enter_promo_code(callback, state)
            
            await callback.answer()
        except Exception as e:
            logger.error(f"Помилка в handle_promo_callback: {e}", exc_info=True)
            await callback.answer("❌ Помилка обробки промокоду", show_alert=True)

    async def enter_promo_code(self, callback: types.CallbackQuery, state: FSMContext):
        """⌨️ ВВЕДЕННЯ ПРОМОКОДУ"""
        try:
            await state.set_state(SubscriptionStates.waiting_promo_code)
            await callback.message.answer(
                "🎫 <b>ВВЕДІТЬ ПРОМОКОД:</b>\n\n"
                "💫 <i>Напишіть промокод для отримання знижки на підписку</i>",
                parse_mode="HTML",
                reply_markup=ReplyKeyboardMarkup(
                    keyboard=[[KeyboardButton(text="❌ Скасувати")]],
                    resize_keyboard=True
                )
            )
            await callback.answer()
        except Exception as e:
            logger.error(f"Помилка в enter_promo_code: {e}", exc_info=True)
            await callback.answer("❌ Помилка введення промокоду", show_alert=True)

    async def process_promo_code(self, message: types.Message, state: FSMContext):
        """🔍 ОБРОБКА ВВЕДЕНОГО ПРОМОКОДУ"""
        try:
            promo_code = message.text.upper().strip()
            
            if promo_code == "❌ СКАСУВАТИ":
                await state.clear()
                await message.answer(
                    "❌ <b>ВВЕДЕННЯ ПРОМОКОДУ СКАСОВАНО</b>",
                    parse_mode="HTML",
                    reply_markup=ReplyKeyboardRemove()
                )
                return
            
            if promo_code in self.active_promocodes:
                details = self.active_promocodes[promo_code]
                discount_text = f"{details['discount']}⭐"
                
                await message.answer(
                    f"🎉 <b>ПРОМОКОД АКТИВОВАНО!</b>\n\n"
                    f"🎁 Код: <code>{promo_code}</code>\n"
                    f"💰 Знижка: {discount_text}\n"
                    f"🔢 Залишилось: {details['uses_left']} використань\n\n"
                    f"💫 <i>Знижка буде застосована при оплаті підписки!</i>",
                    parse_mode="HTML",
                    reply_markup=ReplyKeyboardRemove()
                )
                
                # Зменшуємо кількість використань
                self.active_promocodes[promo_code]['uses_left'] -= 1
                if self.active_promocodes[promo_code]['uses_left'] <= 0:
                    del self.active_promocodes[promo_code]
                
            else:
                await message.answer(
                    "❌ <b>НЕВІРНИЙ ПРОМОКОД</b>\n\n"
                    "💫 <i>Перевірте правильність коду або спробуйте інший</i>",
                    parse_mode="HTML",
                    reply_markup=ReplyKeyboardRemove()
                )
            
            await state.clear()
            
        except Exception as e:
            logger.error(f"Помилка в process_promo_code: {e}", exc_info=True)
            await message.answer(
                "❌ <b>ПОМИЛКА ОБРОБКИ ПРОМОКОДУ</b>",
                parse_mode="HTML",
                reply_markup=ReplyKeyboardRemove()
            )
            await state.clear()

    async def handle_info_callback(self, callback: types.CallbackQuery):
        """ℹ️ ОБРОБКА ІНФОРМАЦІЙНИХ КНОПОК"""
        try:
            action = callback.data.replace("info_", "")
            
            if action == "payment":
                await self.show_payment_methods(callback)
            
            await callback.answer()
        except Exception as e:
            logger.error(f"Помилка в handle_info_callback: {e}", exc_info=True)
            await callback.answer("❌ Помилка завантаження інформації", show_alert=True)

# 🚀 ЕКСПОРТ КЛАСУ
SubscriptionManager = UltraStarsSubscriptionManager
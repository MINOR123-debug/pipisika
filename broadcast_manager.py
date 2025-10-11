import asyncio
import logging
from datetime import datetime
from typing import Optional
from aiogram import Bot
from aiogram.types import Message
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from database import get_all_chats

logger = logging.getLogger(__name__)

class BroadcastManager:
    def __init__(self, bot: Bot):
        self.bot = bot
        self.stats = {"total_sent": 0, "total_failed": 0}

    async def handle_broadcast(self, message: Message):
        """Обробка команди розсилки"""
        try:
            if message.photo:
                if message.caption and message.caption.startswith('/broadcast'):
                    broadcast_text = message.caption.replace('/broadcast', '', 1).strip()
                    await self.send_broadcast(message, broadcast_text, photo=message.photo[-1].file_id)
                else:
                    await message.answer("❌ Додайте підпис /broadcast")
                    
            elif message.video:
                if message.caption and message.caption.startswith('/broadcast'):
                    broadcast_text = message.caption.replace('/broadcast', '', 1).strip()
                    await self.send_broadcast(message, broadcast_text, video=message.video.file_id)
                else:
                    await message.answer("❌ Додайте підпис /broadcast")
                    
            elif message.document:
                if message.caption and message.caption.startswith('/broadcast'):
                    broadcast_text = message.caption.replace('/broadcast', '', 1).strip()
                    await self.send_broadcast(message, broadcast_text, document=message.document.file_id)
                else:
                    await message.answer("❌ Додайте підпис /broadcast")
                    
            elif message.text:
                parts = message.text.split(maxsplit=1)
                if len(parts) < 2:
                    await message.answer("❌ Введіть текст після /broadcast")
                    return
                
                broadcast_text = parts[1]
                await self.send_broadcast(message, broadcast_text)
                
            else:
                await message.answer("❌ Непідтримуваний тип повідомлення")
                
        except Exception as e:
            logger.error(f"Помилка розсилки: {e}")
            await message.answer(f"❌ Помилка: {str(e)}")

    async def send_broadcast(self, message: Message, broadcast_text: str, 
                           photo: Optional[str] = None, video: Optional[str] = None, 
                           document: Optional[str] = None):
        """Виконання розсилки"""
        chats = get_all_chats()
        total_chats = len(chats)
        success = 0
        failed = 0
        
        if not broadcast_text and not photo and not video and not document:
            await message.answer("❌ Немає контенту для розсилки!")
            return
        
        # Стартове повідомлення
        progress_msg = await message.answer(
            f"📢 <b>РОЗПОЧАТО РОЗСИЛКУ</b>\n"
            f"├ 💬 Чатів: {total_chats}\n"
            f"├ ⏰ Старт: {datetime.now().strftime('%H:%M:%S')}\n"
            f"└ 🔄 Підготовка...",
            parse_mode="HTML"
        )
        
        # Батчова обробка для швидкості
        batch_size = 5
        for i in range(0, len(chats), batch_size):
            batch = chats[i:i + batch_size]
            tasks = []
            
            for chat_id in batch:
                task = self.send_to_chat(chat_id, broadcast_text, photo, video, document)
                tasks.append(task)
            
            # Виконуємо батч паралельно
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in results:
                if result is True:
                    success += 1
                else:
                    failed += 1
            
            # Оновлення прогресу
            current = i + len(batch)
            progress = int((current) / total_chats * 100)
            bars = "█" * (progress // 5) + "░" * (20 - progress // 5)
            
            try:
                await progress_msg.edit_text(
                    f"📢 <b>РОЗСИЛКА В ПРОЦЕСІ</b>\n"
                    f"├ 📊 Прогрес: {current}/{total_chats}\n"
                    f"├ {bars} {progress}%\n"
                    f"├ ✅ Успішно: {success}\n"
                    f"├ ❌ Помилок: {failed}\n"
                    f"└ ⏳ Час: {datetime.now().strftime('%H:%M:%S')}",
                    parse_mode="HTML"
                )
            except Exception as e:
                logger.error(f"Помилка оновлення прогресу: {e}")
            
            # Пауза між батчами
            await asyncio.sleep(0.3)
        
        # Фінальна статистика
        self.stats["total_sent"] += success
        self.stats["total_failed"] += failed
        
        result_text = (
            f"🎉 <b>РОЗСИЛКА ЗАВЕРШЕНА</b>\n"
            f"┌─────────────────────────\n"
            f"│ 💬 Всього чатів: {total_chats}\n"
            f"│ ✅ Успішно: {success}\n"
            f"│ ❌ Помилок: {failed}\n"
            f"│ 📊 Успішність: {success/max(1, total_chats)*100:.1f}%\n"
            f"│ ⏰ Час: {datetime.now().strftime('%H:%M:%S')}\n"
            f"│ 📈 Загалом: {self.stats['total_sent']} відправлено\n"
            f"└─────────────────────────\n\n"
            f"💫 <i>Розсилка успішно завершена</i>"
        )
        
        await progress_msg.edit_text(result_text, parse_mode="HTML")

    async def send_to_chat(self, chat_id: int, text: str, photo: str = None, 
                          video: str = None, document: str = None) -> bool:
        """Відправка повідомлення в конкретний чат"""
        try:
            if photo and text:
                await self.bot.send_photo(chat_id=chat_id, photo=photo, caption=text, parse_mode="HTML")
            elif photo:
                await self.bot.send_photo(chat_id=chat_id, photo=photo)
            elif video and text:
                await self.bot.send_video(chat_id=chat_id, video=video, caption=text, parse_mode="HTML")
            elif video:
                await self.bot.send_video(chat_id=chat_id, video=video)
            elif document and text:
                await self.bot.send_document(chat_id=chat_id, document=document, caption=text, parse_mode="HTML")
            elif document:
                await self.bot.send_document(chat_id=chat_id, document=document)
            elif text:
                await self.bot.send_message(chat_id=chat_id, text=text, parse_mode="HTML")
            
            return True
            
        except (TelegramForbiddenError, TelegramBadRequest):
            return False
        except Exception as e:
            logger.error(f"Помилка відправки в чат {chat_id}: {e}")
            return False

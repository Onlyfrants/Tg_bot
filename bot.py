import logging
from datetime import datetime, time, timedelta
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    CallbackContext
)
import json
import os
import sys
import asyncio
from typing import Dict, List
import threading
import time as tm
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Файлы
DATA_FILE = 'users_data.json'
CONFIG_FILE = 'config.json'
TOKEN_FILE = 'token.txt'


class AutoStartBot:
    def __init__(self):
        self.app = None
        self.scheduler = None
        self.setup_directories()

    def setup_directories(self):
        """Настраивает рабочую директорию"""
        # Если запущен как exe
        if getattr(sys, 'frozen', False):
            os.chdir(os.path.dirname(sys.executable))
        else:
            # Если запущен как скрипт
            os.chdir(os.path.dirname(os.path.abspath(__file__)))

        logger.info(f"Рабочая директория: {os.getcwd()}")

    def get_token(self):
        """Получает токен из файла или запрашивает"""
        # Сначала проверяем token.txt
        if os.path.exists(TOKEN_FILE):
            try:
                with open(TOKEN_FILE, 'r') as f:
                    token = f.read().strip()
                    if token:
                        logger.info("Токен загружен из token.txt")
                        return token
            except:
                pass

        # Проверяем config.json
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    config = json.load(f)
                    token = config.get('token', '')
                    if token:
                        logger.info("Токен загружен из config.json")
                        return token
            except:
                pass

        # Запрашиваем у пользователя
        print("\n" + "=" * 50)
        print("🤖 НАСТРОЙКА TELEGRAM БОТА")
        print("=" * 50)
        print("\nЧтобы получить токен:")
        print("1. Откройте Telegram")
        print("2. Найдите @BotFather")
        print("3. Отправьте /newbot")
        print("4. Следуйте инструкциям")
        print("5. Скопируйте полученный токен")
        print("\n" + "=" * 50)

        token = input("\nВведите токен бота: ").strip()

        # Сохраняем в token.txt
        with open(TOKEN_FILE, 'w') as f:
            f.write(token)

        # Сохраняем в config.json
        config = self.load_config()
        config['token'] = token
        self.save_config(config)

        logger.info("Токен сохранен")
        return token

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    return json.load(f)
            except:
                return {'token': '', 'users': []}
        return {'token': '', 'users': []}

    def save_config(self, config):
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=2)

    def load_data(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_data(self, data):
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        chat_id = str(update.effective_chat.id)

        data = self.load_data()

        if chat_id not in data:
            data[chat_id] = {
                'name': user.first_name,
                'username': user.username or user.first_name,
                'weights': [],
                'dates': [],
                'joined': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            self.save_data(data)

            await update.message.reply_text(
                f"👋 Привет, {user.first_name}!\n\n"
                f"🤖 Я бот для отслеживания веса.\n"
                f"📊 Просто отправляйте свой вес числом.\n"
                f"⏰ Каждый день в 10:00 я буду спрашивать ваш вес.\n"
                f"📈 Используйте /stats для статистики.\n\n"
                f"⚖️ Отправьте свой текущий вес (например: 75.5)"
            )
            logger.info(f"Новый пользователь: {user.first_name} (id: {chat_id})")
        else:
            await update.message.reply_text(
                f"С возвращением, {user.first_name}! 😊\n"
                f"Ваш последний вес: {data[chat_id]['weights'][-1] if data[chat_id]['weights'] else 'нет данных'} кг"
            )

    async def ask_weight_daily(self, context: CallbackContext):
        """Ежедневный запрос веса в 10:00"""
        data = self.load_data()

        if not data:
            logger.info("Нет пользователей для запроса")
            return

        today = datetime.now().strftime('%Y-%m-%d')
        asked_count = 0

        for chat_id_str, user_data in data.items():
            try:
                chat_id = int(chat_id_str)

                # Проверяем, не отправлен ли уже вес за сегодня
                if user_data['dates'] and user_data['dates'][-1] == today:
                    logger.info(f"Пользователь {user_data['name']} уже отправил вес сегодня")
                    continue

                await context.bot.send_message(
                    chat_id=chat_id,
                    text=f"⚖️ Доброе утро, {user_data['name']}!\n\n"
                         f"Какой у вас сегодня вес?\n"
                         f"Отправьте число (например: 75.5)",
                    parse_mode='Markdown'
                )
                asked_count += 1
                logger.info(f"Запрос отправлен {user_data['name']}")

            except Exception as e:
                logger.error(f"Ошибка отправки {chat_id_str}: {e}")

        logger.info(f"Отправлено запросов: {asked_count} из {len(data)} пользователей")

    async def handle_weight(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            text = update.message.text.replace(',', '.')
            weight = float(text)

            if weight < 30 or weight > 300:
                await update.message.reply_text("🤔 Вес должен быть от 30 до 300 кг")
                return

            chat_id = str(update.effective_chat.id)
            data = self.load_data()

            if chat_id not in data:
                await update.message.reply_text("Сначала отправьте /start")
                return

            today = datetime.now().strftime('%Y-%m-%d')
            user_data = data[chat_id]

            # Добавляем или обновляем
            if user_data['dates'] and user_data['dates'][-1] == today:
                user_data['weights'][-1] = weight
                action = "обновлен"
            else:
                user_data['weights'].append(weight)
                user_data['dates'].append(today)
                action = "сохранен"

            # Ограничиваем историю
            if len(user_data['weights']) > 365:
                user_data['weights'] = user_data['weights'][-365:]
                user_data['dates'] = user_data['dates'][-365:]

            self.save_data(data)

            await update.message.reply_text(
                f"✅ Вес {weight} кг {action}!\n"
                f"📅 Дата: {today}\n"
                f"📊 Всего записей: {len(user_data['weights'])}"
            )

            logger.info(f"Вес сохранен: {user_data['name']} - {weight} кг")

            # Проверяем всех пользователей
            await self.check_all_answered(context.bot)

        except ValueError:
            # Не числовое сообщение - игнорируем
            pass

    async def check_all_answered(self, bot):
        """Проверяет, все ли ответили за сегодня"""
        data = self.load_data()

        if len(data) < 2:
            return

        today = datetime.now().strftime('%Y-%m-%d')
        all_answered = True

        for user_data in data.values():
            if not user_data['dates'] or user_data['dates'][-1] != today:
                all_answered = False
                break

        if all_answered:
            logger.info("Все пользователи ответили, отправляю статистику")
            for chat_id_str, user_data in data.items():
                try:
                    stats = self.generate_stats(user_data, True)
                    await bot.send_message(
                        chat_id=int(chat_id_str),
                        text=stats,
                        parse_mode='Markdown'
                    )
                except Exception as e:
                    logger.error(f"Ошибка отправки статистики: {e}")

    def generate_stats(self, user_data, include_all=False):
        if not user_data['weights']:
            return "📊 Нет данных о весе"

        text = f"📊 *Статистика {user_data['name']}*\n\n"
        text += f"⚖️ Текущий вес: *{user_data['weights'][-1]} кг*\n"
        text += f"📅 Дата: {user_data['dates'][-1]}\n"
        text += f"📋 Всего записей: {len(user_data['weights'])}\n"

        if len(user_data['weights']) > 1:
            first = user_data['weights'][0]
            last = user_data['weights'][-1]
            change = last - first
            percent = (change / first * 100) if first != 0 else 0

            text += f"📈 Изменение: {change:+.1f} кг ({percent:+.1f}%)\n"

        if include_all:
            data = self.load_data()
            if len(data) > 1:
                text += "\n👥 *Все пользователи:*\n"
                for uid, udata in data.items():
                    if uid != 'current' and udata['weights']:
                        text += f"• {udata['name']}: {udata['weights'][-1]} кг\n"

        return text

    async def stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        chat_id = str(update.effective_chat.id)
        data = self.load_data()

        if chat_id not in data:
            await update.message.reply_text("Сначала /start")
            return

        user_data = data[chat_id]
        stats_text = self.generate_stats(user_data, True)
        await update.message.reply_text(stats_text, parse_mode='Markdown')

    async def ask(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Ручной запрос веса у всех"""
        data = self.load_data()

        if len(data) < 2:
            await update.message.reply_text("Нужно минимум 2 пользователя")
            return

        today = datetime.now().strftime('%Y-%m-%d')

        for chat_id_str, user_data in data.items():
            try:
                if not user_data['dates'] or user_data['dates'][-1] != today:
                    await context.bot.send_message(
                        chat_id=int(chat_id_str),
                        text="⚖️ Пожалуйста, отправьте сегодняшний вес"
                    )
            except:
                pass

        await update.message.reply_text("✅ Запросы отправлены!")

    async def help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        text = (
            "🤖 *Weight Tracker Bot*\n\n"
            "📋 *Команды:*\n"
            "/start - начать работу\n"
            "/stats - статистика\n"
            "/ask - запросить вес у всех\n"
            "/help - справка\n\n"
            "⚖️ *Как использовать:*\n"
            "1. Отправьте /start\n"
            "2. Добавьте второго пользователя (он тоже /start)\n"
            "3. Отправляйте вес числом\n"
            "4. Бот автоматически запрашивает вес в 10:00\n"
            "5. Когда оба ответят - получите статистику\n\n"
            "📊 Данные сохраняются автоматически"
        )
        await update.message.reply_text(text, parse_mode='Markdown')

    def setup_scheduler(self, app):
        """Настраивает планировщик"""
        self.scheduler = AsyncIOScheduler()

        # Ежедневно в 10:00
        self.scheduler.add_job(
            self.ask_weight_daily,
            CronTrigger(hour=10, minute=0, timezone='Europe/Moscow'),
            args=[CallbackContext.from_update(None, app)]
        )

        # Напоминание в 20:00
        self.scheduler.add_job(
            self.send_reminder,
            CronTrigger(hour=20, minute=0, timezone='Europe/Moscow'),
            args=[CallbackContext.from_update(None, app)]
        )

        self.scheduler.start()
        logger.info("Планировщик запущен")

    async def send_reminder(self, context: CallbackContext):
        """Напоминание в 20:00"""
        data = self.load_data()
        today = datetime.now().strftime('%Y-%m-%d')

        for chat_id_str, user_data in data.items():
            if not user_data['dates'] or user_data['dates'][-1] != today:
                try:
                    await context.bot.send_message(
                        chat_id=int(chat_id_str),
                        text="⏰ *Напоминание!*\n\nВы еще не отправили вес сегодня."
                    )
                except:
                    pass

    def run(self):
        """Запускает бота"""
        token = self.get_token()

        if not token:
            logger.error("Токен не найден!")
            input("Нажмите Enter для выхода...")
            return

        logger.info("Создание приложения...")
        app = Application.builder().token(token).build()

        # Добавляем обработчики
        app.add_handler(CommandHandler("start", self.start))
        app.add_handler(CommandHandler("stats", self.stats))
        app.add_handler(CommandHandler("ask", self.ask))
        app.add_handler(CommandHandler("help", self.help))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_weight))

        # Настраиваем планировщик
        self.setup_scheduler(app)

        logger.info("=" * 50)
        logger.info("🤖 БОТ ЗАПУЩЕН И РАБОТАЕТ!")
        logger.info(f"📁 Данные: {DATA_FILE}")
        logger.info(f"📝 Логи: bot.log")
        logger.info("⏰ Ежедневный запрос: 10:00")
        logger.info("⏰ Напоминание: 20:00")
        logger.info("🚫 Для остановки закройте это окно")
        logger.info("=" * 50)

        try:
            app.run_polling()
        except KeyboardInterrupt:
            logger.info("Бот остановлен пользователем")
        except Exception as e:
            logger.error(f"Ошибка: {e}")
            input("Нажмите Enter для выхода...")
        finally:
            if self.scheduler:
                self.scheduler.shutdown()


def main():
    bot = AutoStartBot()
    bot.run()


if __name__ == '__main__':
    main()
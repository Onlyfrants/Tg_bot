@echo off
chcp 65001 > nul
title Weight Telegram Bot
echo Starting Telegram Weight Bot...

REM Переходим в папку со скриптом
cd /d "C:\Users\OnlyFrants\PycharmProjects\Tg_bot"

REM Активируем виртуальное окружение если есть
if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
)

REM Запускаем бота
python bot.py

REM Если бот упал - выводим ошибку
if %errorlevel% neq 0 (
    echo Bot crashed with error code: %errorlevel%
    timeout /t 30
)

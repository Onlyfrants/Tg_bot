@echo off
chcp 65001 > nul
title Установка Weight Bot

echo ========================================
echo        УСТАНОВКА TELEGRAM БОТА
echo ========================================
echo.

echo Шаг 1: Установка зависимостей...
pip install python-telegram-bot apscheduler

echo.
echo Шаг 2: Создание автозапуска...
python create_autostart.py

echo.
echo Шаг 3: Настройка бота...
echo Запустите бот вручную один раз для ввода токена
echo.
pause

echo.
echo Запуск бота...
python bot.py

pause
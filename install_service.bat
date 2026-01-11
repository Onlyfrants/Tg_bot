@echo off
chcp 65001
title Установка службы Weight Bot

echo Установка службы Windows...
python bot_service.py install

echo Запуск службы...
python bot_service.py start

echo.
echo Служба установлена!
echo Имя службы: WeightBotService
echo.
echo Команды управления:
echo   Остановить: python bot_service.py stop
echo   Запустить: python bot_service.py start
echo   Удалить: python bot_service.py remove
echo.
pause
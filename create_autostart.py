import os
import sys
import json
from pathlib import Path


def create_bot_starter():
    """Создает файлы для запуска бота при старте Windows"""

    # Пути
    script_dir = Path(__file__).parent.absolute()
    startup_dir = Path(os.getenv('APPDATA')) / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs' / 'Startup'

    # 1. Создаем BAT файл для запуска бота
    bat_content = f'''@echo off
chcp 65001 > nul
title Weight Telegram Bot
echo Starting Telegram Weight Bot...

REM Переходим в папку со скриптом
cd /d "{script_dir}"

REM Активируем виртуальное окружение если есть
if exist ".venv\\Scripts\\activate.bat" (
    call ".venv\\Scripts\\activate.bat"
)

REM Запускаем бота
python bot.py

REM Если бот упал - выводим ошибку
if %errorlevel% neq 0 (
    echo Bot crashed with error code: %errorlevel%
    timeout /t 30
)
'''

    bat_path = script_dir / 'start_bot.bat'
    with open(bat_path, 'w', encoding='utf-8') as f:
        f.write(bat_content)

    print(f"✅ Создан BAT файл: {bat_path}")

    # 2. Создаем VBS скрипт для скрытого запуска
    vbs_content = f'''Set WshShell = CreateObject("WScript.Shell")
WshShell.Run chr(34) & "{bat_path}" & chr(34), 0
Set WshShell = Nothing
'''

    vbs_path = startup_dir / 'WeightBot.vbs'
    with open(vbs_path, 'w', encoding='utf-8') as f:
        f.write(vbs_content)

    print(f"✅ VBS скрипт добавлен в автозагрузку: {vbs_path}")

    # 3. Создаем конфиг если его нет
    config_path = script_dir / 'config.json'
    if not config_path.exists():
        config = {
            "autostart": True,
            "token": "",
            "users": []
        }
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2)
        print(f"✅ Создан файл конфигурации: {config_path}")

    print("\n📋 Что нужно сделать дальше:")
    print("1. Убедитесь что bot.py находится в той же папке")
    print("2. Запустите бот вручную один раз для настройки:")
    print(f"   {script_dir}\\start_bot.bat")
    print("3. Введите токен бота когда спросят")
    print("4. Перезагрузите компьютер")
    print("\n✅ Бот будет запускаться автоматически при каждом старте Windows!")


if __name__ == '__main__':
    create_bot_starter()
    input("\nНажмите Enter для выхода...")
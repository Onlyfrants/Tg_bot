import sys
import os
import ctypes
import json
from pathlib import Path


def create_startup_shortcut():
    """Создает ярлык в автозагрузке"""
    startup_path = Path(os.getenv('APPDATA')) / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs' / 'Startup'
    startup_path.mkdir(parents=True, exist_ok=True)

    exe_path = sys.executable if getattr(sys, 'frozen', False) else sys.argv[0]
    shortcut_path = startup_path / 'WeightBot.lnk'

    # Создаем ярлык через PowerShell
    ps_script = f'''
    $WshShell = New-Object -comObject WScript.Shell
    $Shortcut = $WshShell.CreateShortcut("{shortcut_path}")
    $Shortcut.TargetPath = "{exe_path}"
    $Shortcut.WorkingDirectory = "{os.path.dirname(exe_path)}"
    $Shortcut.Save()
    '''

    import subprocess
    subprocess.run(['powershell', '-Command', ps_script], capture_output=True)


def is_admin():
    """Проверяет, запущено ли с правами администратора"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False


def main():
    """Основная функция"""
    print("Настройка автозапуска бота...")

    # Запрашиваем права администратора если нужно
    if not is_admin():
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, " ".join(sys.argv), None, 1
        )
        return

    # Создаем ярлык в автозагрузке
    create_startup_shortcut()

    print("✅ Бот добавлен в автозагрузку!")
    print(
        f"📁 Ярлык создан в: {Path(os.getenv('APPDATA')) / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs' / 'Startup'}")

    input("Нажмите Enter для выхода...")


if __name__ == '__main__':
    main()
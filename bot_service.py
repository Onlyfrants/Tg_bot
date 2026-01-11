import win32serviceutil
import win32service
import win32event
import servicemanager
import socket
import sys
import os
import time
import subprocess
import threading
from pathlib import Path


class WeightBotService(win32serviceutil.ServiceFramework):
    _svc_name_ = "WeightBotService"
    _svc_display_name_ = "Telegram Weight Bot"
    _svc_description_ = "Telegram бот для отслеживания веса"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        socket.setdefaulttimeout(60)
        self.process = None
        self.is_running = True

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        self.is_running = False
        if self.process:
            self.process.terminate()
        win32event.SetEvent(self.hWaitStop)

    def SvcDoRun(self):
        # Логирование
        log_dir = Path("C:/WeightBot/logs")
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "service.log"

        with open(log_file, 'a') as f:
            f.write(f"Service started at {time.ctime()}\n")

        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, '')
        )

        # Директория с ботом
        script_dir = Path(__file__).parent.absolute()

        # Запускаем бота в отдельном процессе
        while self.is_running:
            try:
                self.process = subprocess.Popen(
                    [sys.executable, "bot.py"],
                    cwd=script_dir,
                    stdout=open(log_dir / "bot_stdout.log", 'a'),
                    stderr=open(log_dir / "bot_stderr.log", 'a'),
                    creationflags=subprocess.CREATE_NO_WINDOW
                )

                # Ждем завершения процесса
                return_code = self.process.wait()

                with open(log_file, 'a') as f:
                    f.write(f"Bot process exited with code {return_code} at {time.ctime()}\n")

                # Ждем 30 секунд перед перезапуском
                if self.is_running:
                    time.sleep(30)

            except Exception as e:
                with open(log_file, 'a') as f:
                    f.write(f"Error: {str(e)}\n")
                time.sleep(60)


def install_service():
    """Установка службы"""
    script_path = os.path.abspath(__file__)
    subprocess.run([
        sys.executable, script_path, 'install'
    ])


def uninstall_service():
    """Удаление службы"""
    script_path = os.path.abspath(__file__)
    subprocess.run([
        sys.executable, script_path, 'remove'
    ])


if __name__ == '__main__':
    if len(sys.argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(WeightBotService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(WeightBotService)
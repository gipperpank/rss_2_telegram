@echo off
chcp 65001 >nul
title Python Script Launcher - DEBUG MODE
color 0A

echo ========================================
echo    ЗАПУСК С ОТЛАДКОЙ
echo ========================================
echo.

echo 1. Активация виртуального окружения...
call venv\Scripts\activate
echo [OK] Виртуальное окружение активировано
echo.

echo 2. Проверка Python-скрипта...
if not exist "rss_bot.py" (
    echo [ERROR] Файл rss_bot.py не найден!
    pause
    exit /b 1
)
echo [OK] Скрипт найден
echo.

echo 3. Запуск Python-скрипта...
echo ========================================
python -u rss_bot.py
echo ========================================
echo.

echo 4. Программа завершена с кодом: %errorlevel%
echo Деактивация виртуального окружения...
call deactivate

echo.
echo Нажмите любую клавишу для закрытия окна...
pause >nul
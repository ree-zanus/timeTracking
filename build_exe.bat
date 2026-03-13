@echo off
chcp 65001 >nul
title Сборка TimeTrack (Desktop)

echo ========================================
echo   СБОРКА TIMETRACK (ТОЛЬКО ДЕСКТОП)
echo ========================================
echo.

REM Устанавливаем PyInstaller
pip install pyinstaller

REM Устанавливаем только десктоп-зависимости
pip install PyQt6 pandas openpyxl XlsxWriter pillow reportlab

REM Сборка
pyinstaller ^
    --onefile ^
    --windowed ^
    --name="TimeTrack" ^
    --icon="icon.ico" ^
    --add-data="ui;ui" ^
    --add-data="database;database" ^
    --add-data="config;config" ^
    --hidden-import="database.db_manager" ^
    --hidden-import="database.db_config" ^
    --hidden-import="database.scheduler" ^
    --hidden-import="pandas" ^
    --hidden-import="openpyxl" ^
    --hidden-import="XlsxWriter" ^
    --hidden-import="PIL" ^
    --hidden-import="reportlab" ^
    --collect-all="pandas" ^
    run.py

echo.
echo Готово! Файл: dist\TimeTrack.exe
pause
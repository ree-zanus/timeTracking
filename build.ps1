# build.ps1
$ErrorActionPreference = "Stop"
$Host.UI.RawUI.WindowTitle = "Сборка TimeTrack"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "      СБОРКА TIMETRACK В EXE" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Проверка Python
try {
    $pythonVersion = python --version 2>&1
    Write-Host "[✓] Python: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "[❌] Python не найден!" -ForegroundColor Red
    Write-Host "    Установите Python с python.org" -ForegroundColor Yellow
    Read-Host "Нажмите Enter для выхода"
    exit 1
}

# Проверка/установка PyInstaller
Write-Host ""
Write-Host "[1/5] Проверка PyInstaller..." -ForegroundColor Yellow
$pyinstaller = pip show pyinstaller 2>$null
if (-not $pyinstaller) {
    Write-Host "    Устанавливаем PyInstaller..." -ForegroundColor Gray
    pip install pyinstaller
} else {
    Write-Host "    PyInstaller уже установлен" -ForegroundColor Green
}

# Установка зависимостей
Write-Host ""
Write-Host "[2/5] Проверка зависимостей..." -ForegroundColor Yellow
pip install -r requirements.txt

# Подготовка файлов
Write-Host ""
Write-Host "[3/5] Подготовка файлов..." -ForegroundColor Yellow
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }

# Создание иконки
if (-not (Test-Path "icon.ico")) {
    Write-Host "    Создаем иконку..." -ForegroundColor Gray
    $iconScript = @"
from PIL import Image, ImageDraw
img = Image.new('RGB', (256,256), '#2c3e50')
d = ImageDraw.Draw(img)
d.ellipse([48,48,208,208], outline='#3498db', width=12)
d.ellipse([78,78,178,178], outline='white', width=4)
d.rectangle([123,68,133,128], fill='white')
d.rectangle([123,123,188,133], fill='white')
img.save('icon.ico')
"@
    try {
        python -c $iconScript
        Write-Host "    [✓] Иконка создана" -ForegroundColor Green
    } catch {
        Write-Host "    [⚠] Не удалось создать иконку" -ForegroundColor Yellow
    }
}

# Сборка
Write-Host ""
Write-Host "[4/5] Сборка приложения..." -ForegroundColor Yellow
Write-Host "    (это может занять несколько минут)" -ForegroundColor Gray
Write-Host ""

$pyinstallerArgs = @(
    "--onefile",
    "--windowed",
    "--name=TimeTrack",
    "--icon=icon.ico",
    "--add-data=ui;ui",
    "--add-data=database;database",
    "--add-data=config;config",
    "--hidden-import=database.db_manager",
    "--hidden-import=database.db_config",
    "--hidden-import=database.scheduler",
    "--hidden-import=apscheduler",
    "--hidden-import=httpx",
    "--hidden-import=python_telegram_bot",
    "--hidden-import=reportlab",
    "--hidden-import=pandas",
    "--hidden-import=openpyxl",
    "--hidden-import=XlsxWriter",
    "--hidden-import=PIL",
    "--hidden-import=cryptography",
    "--collect-all=apscheduler",
    "--collect-all=httpx",
    "--collect-all=reportlab",
    "--collect-all=pandas",
    "run.py"
)

$result = pyinstaller $pyinstallerArgs 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "[5/5] Сборка завершена!" -ForegroundColor Green
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "      ✅ УСПЕХ! ✅" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Исполняемый файл: dist\TimeTrack.exe" -ForegroundColor White
    $fileInfo = Get-Item "dist\TimeTrack.exe" -ErrorAction SilentlyContinue
    if ($fileInfo) {
        $size = [math]::Round($fileInfo.Length / 1MB, 2)
        Write-Host "Размер: $size MB" -ForegroundColor Gray
    }
    Write-Host ""
    Write-Host "Для запуска дважды кликните на файл" -ForegroundColor Yellow
} else {
    Write-Host ""
    Write-Host "[❌] Ошибка при сборке!" -ForegroundColor Red
    Write-Host $result -ForegroundColor Red
}

Read-Host "Нажмите Enter для выхода"
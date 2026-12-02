
# TRIG. — Trigonometry Formula Trainer

Минималистичный тренажёр для изучения и запоминания тригонометрических формул.

## Технологии

- Python 3.13
- Kivy 2.3.2 — интерфейс
- SymPy — математическая проверка ответов
- SQLite — хранение формул
- Nuitka — компиляция Windows-версии
- Buildozer / python-for-android — сборка Android APK

## Возможности

- Каталог тригонометрических формул
- Случайные тренировки
- Проверка математической эквивалентности выражений
- Научная экранная клавиатура
- Ввод с физической клавиатуры
- Переключение между двумя режимами ввода
- Локальная база SQLite

## Установка на Windows

Открой PowerShell в папке проекта.

Создай виртуальное окружение:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Установи зависимости:

```powershell
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements.txt
```

## Запуск приложения

```powershell
python app.py
```

## Компиляция Windows — Nuitka

Установи Nuitka:

```powershell
python -m pip install nuitka
```

Запусти компиляцию:

```powershell
python -m nuitka --mode=standalone --windows-console-mode=disable --output-dir=build --output-filename=TRIG.exe app.py
```

Результат сборки:

```text
build/
    app.dist/
        TRIG.exe
        ...
```

ВАЖНО: передавать нужно всю папку `app.dist`, а не только TRIG.exe.

Для распространения можно упаковать её в ZIP:

```powershell
Compress-Archive -Path build\app.dist\* -DestinationPath TRIG-Windows.zip -Force
```

## Компиляция Android — Buildozer

Android APK собирается через Buildozer и python-for-android.

Для этого нужна Linux-среда (например, Ubuntu или WSL2).

Установка инструментов:

```bash
pip install buildozer cython==0.29.36
```

Сборка APK:

```bash
buildozer android debug
```

APK появится в папке:

```text
bin/
```

## GitHub Actions

Если в репозитории настроен workflow:

1. Отправь проект на GitHub.
2. Открой вкладку Actions.
3. Выбери workflow сборки TRIG.
4. Нажми Run workflow.
5. Дождись завершения сборки.
6. Скачай готовые артефакты из Artifacts.

## Структура проекта

```text
TRIG/
├── app.py
├── formulas.py
├── database.py
├── checker.py
├── requirements.txt
├── config.yaml
├── buildozer.spec
├── .gitignore
├── README.md
└── .github/
    └── workflows/
        └── build.yml
```

## Лицензия

Personal project.

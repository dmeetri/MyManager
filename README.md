# MyManager (MyFiles)

Внутреннее приложение для хранения и управления документами организации:
категории, теги, отделы, версии файлов, корзина, срок хранения.

## Стек

- Python 3.10+
- Django 4.2+
- SQLite (по умолчанию, можно заменить на PostgreSQL)

## Быстрый старт

### 1. Перейти в папку проекта

```bash
cd MyManager
```

где лежит `manage.py`.

### 2. Создать виртуальное окружение

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (cmd):**

```bat
python -m venv venv
venv\Scripts\activate.bat
```

### 3. Установить зависимости

```bash
pip install django
```

Если в репозитории есть `requirements.txt`:

```bash
pip install -r requirements.txt
```

### 4. Применить миграции

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Заполнить БД базовыми справочниками

```bash
python manage.py seed_base_data
```

Создаст базовые категории, теги и отделы. Команду можно запускать повторно — дубликатов не будет.

### 6. Создать администратора

```bash
python manage.py createsuperuser
```

Пригодится для входа в `/admin/`.

### 7. Запустить сервер

```bash
python manage.py runserver
```

Открыть в браузере: <http://127.0.0.1:8000/files/>

## Команды

### `seed_base_data`

Наполняет БД базовыми справочниками:

- **Отделы** — Руководство, Бухгалтерия, Отдел кадров, Юридический, Канцелярия, IT, Снабжение, СБ, Охрана труда.
- **Категории** — сгруппированы по разделам (орг-расп., технические, финансовые, учётные, кадровые, общие).
- **Теги** — по категориям: формат (`pdf`, `docx`, `xlsx`…), тип содержимого (`скан`, `оригинал`…), тема (`отчётность`, `договор`…), год (`2023`–`2026`).

```bash
python manage.py seed_base_data
```

Идемпотентна — если запись уже есть, второй раз не создастся.

## Структура проекта

```
MyManager/
├── manage.py
├── README.md
├── MyManager/              # настройки проекта
│   ├── settings.py
│   └── urls.py
├── files/                  # приложение файлов
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   ├── urls.py
│   └── management/
│       └── commands/
│           └── seed_base_data.py
├── templates/
│   ├── base.html
│   └── files/
│       ├── list.html
│       ├── create.html
│       ├── detail.html
│       └── ...
├── static/
│   ├── css/
│   └── icons/
└── media/                  # загруженные файлы (создаётся автоматически)
```

## Траблшутинг

### Стили не грузятся

В `MyManager/settings.py`:

```python
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
```

### Файлы не скачиваются (404 при `/media/`)

```python
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
```

И в `MyManager/urls.py` для `DEBUG = True`:

```python
from django.conf import settings
from django.conf.urls.static import static

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

### Команда `seed_base_data` не находится

Проверь, что созданы (пустые) файлы:

- `files/management/__init__.py`
- `files/management/commands/__init__.py`

### Уже есть база, но после правок в моделях появился `help_text`

Сначала применить миграцию, потом уже сидить:

```bash
python manage.py makemigrations files
python manage.py migrate
python manage.py seed_base_data
```

### Сбросить БД начисто

```bash
rm db.sqlite3
python manage.py migrate
python manage.py seed_base_data
```

## Полезные команды

```bash
python manage.py showmigrations       # список миграций
python manage.py shell                # интерактивная консоль Django
python manage.py makemigrations files # миграции только для files
```
import hashlib
import mimetypes
import os
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

# TODO Добавить шифрование

# Формируем стабильный путь по UUID документа, чтобы имена файлов не конфликтовали
def document_upload_path(instance, filename):
    return f"documents/{instance.uuid}/{filename}"


# Подразделение / организация, к которой относится документ
class Department(models.Model):
    name = models.CharField(
        max_length=255, unique=True,
        help_text="Название подразделения. Пример: Бухгалтерия",
    )
    code = models.CharField(
        max_length=50, blank=True,
        help_text="Внутренний код для интеграций. Пример: BUH-01",
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
        help_text="Родительский отдел в иерархии. Пример: Администрация",
    )

    def __str__(self):
        return self.name


# Тип документа: рапорт, дефектный акт, приказ и т.д.
# Дерево нужно, чтобы группировать типы по разделам
class DocumentCategory(models.Model):
    name = models.CharField(
        max_length=255, unique=True,
        help_text="Название категории документов. Пример: Дефектные акты",
    )
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    description = models.TextField(
        blank=True,
        help_text="Для чего эта категория нужна. Пример: Акты осмотра оборудования",
    )
    parent = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="children",
        help_text="Родительская категория в дереве. Пример: Техническая документация",
    )

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


# Категория тега: "формат", "тема", "проект" и т.п.
# Нужна, чтобы отделять теги формата (pdf/excel/word/image) от смысловых
class TagCategory(models.Model):
    name = models.CharField(
        max_length=100, unique=True,
        help_text="Название группы тегов. Пример: Формат / Тема / Проект",
    )
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


# Тег для поиска: pdf, excel, word, image, "отчётность", "2024" и т.п.
class Tag(models.Model):
    name = models.CharField(
        max_length=100,
        help_text="Название тега. Пример: скан, pdf, 2024",
    )
    slug = models.SlugField(max_length=100, blank=True)
    category = models.ForeignKey(
        TagCategory, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="tags",
        help_text="Группа, к которой относится тег. Пример: Формат",
    )

    class Meta:
        unique_together = ("name", "category")
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


# Сам документ
class Document(models.Model):
    RETENTION_WARNING_DAYS = 5

    class Status(models.TextChoices):
        DRAFT = "draft", "Черновик"
        ACTIVE = "active", "Действующий"
        ARCHIVED = "archived", "В архиве"
        SUPERSEDED = "superseded", "Заменён"

    # Уровень доступа
    class Confidentiality(models.TextChoices):
        PUBLIC = "public", "Публичный"
        INTERNAL = "internal", "Внутренний"
        CONFIDENTIAL = "confidential", "Конфиденциальный"
        SECRET = "secret", "Секретный"

    # UUID отдельно от pk — для стабильных путей к файлам
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)

    # --- Реквизиты документа ---
    title = models.CharField(
        max_length=500,
        help_text="Короткое понятное название для поиска. Пример: Акт приёма-передачи за март",
    )
    description = models.TextField(
        blank=True,
        help_text="Подробности о содержимом файла. Пример: Скан с приложениями на 5 листах",
    )
    document_number = models.CharField(
        max_length=100, blank=True,
        help_text="Регистрационный номер документа. Пример: 2024/АПП-015",
    )
    category = models.ForeignKey(
        DocumentCategory, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="documents",
        help_text="Тип документа из справочника. Пример: Дефектный акт",
    )

    # --- Даты ---
    document_date = models.DateField(
        null=True, blank=True,
        help_text="Дата, указанная на самом документе. Пример: 15.03.2024",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # --- Файл и его метаданные ---
    file = models.FileField(
        upload_to=document_upload_path,
        help_text="Сам файл для загрузки. Пример: akt_mart_2024.pdf",
    )
    original_filename = models.CharField(max_length=500, blank=True)
    file_size = models.BigIntegerField(default=0)
    mime_type = models.CharField(max_length=255, blank=True)
    extension = models.CharField(max_length=20, blank=True, db_index=True)
    checksum = models.CharField(max_length=64, blank=True, db_index=True)
    pages_count = models.PositiveIntegerField(null=True, blank=True)

    # --- Авторство и принадлежность ---
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name="uploaded_documents",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="updated_documents",
    )
    author = models.CharField(
        max_length=255, blank=True,
        help_text="Кто подготовил документ. Пример: Иванов И.И.",
    )
    signed_by = models.CharField(
        max_length=255, blank=True,
        help_text="Кто подписал документ. Пример: Петров П.П., главный инженер",
    )
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="documents",
        help_text="Отдел-владелец документа. Пример: Бухгалтерия",
    )
    source = models.CharField(
        max_length=255, blank=True,
        help_text="Откуда поступил файл. Пример: сканер / ЭДО / email",
    )

    # --- Состояние ---
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE,
        help_text="Текущее состояние в жизненном цикле. Пример: Действующий",
    )
    confidentiality = models.CharField(
        max_length=20, choices=Confidentiality.choices,
        default=Confidentiality.INTERNAL,
        help_text="Уровень доступа к файлу. Пример: Внутренний",
    )
    language = models.CharField(
        max_length=10, blank=True,
        help_text="Язык документа по ISO 639-1. Пример: ru / en",
    )

    # --- Версионирование ---
    version = models.PositiveIntegerField(default=1)
    is_latest = models.BooleanField(default=True, db_index=True)
    previous_version = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="next_versions",
    )

    # --- Мягкое удаление с аудитом ---
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deleted_documents",
    )
    deletion_reason = models.CharField(max_length=500, blank=True)

    # --- Хранение ---
    # Дата, после которой документ можно окончательно утилизировать
    retention_until = models.DateField(
        null=True, blank=True,
        help_text="Дата, после которой можно утилизировать. Пример: 31.12.2029",
    )

    # --- Связи ---
    tags = models.ManyToManyField(
        Tag, blank=True, related_name="documents",
        help_text="Метки для поиска и группировки. Пример: отчётность, 2024, скан",
    )
    related_documents = models.ManyToManyField(
        "self", blank=True, symmetrical=False, related_name="related_to",
        help_text="Другие файлы, связанные с этим. Пример: приложение к акту",
    )

    class Meta:
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(fields=["category", "document_date"]),
            models.Index(fields=["status", "is_deleted"]),
            models.Index(fields=["department", "-uploaded_at"]),
        ]

    def save(self, *args, **kwargs):
        # Автозаполняем метаданные файла при каждом сохранении
        if self.file:
            self.original_filename = os.path.basename(self.file.name)
            self.extension = os.path.splitext(self.original_filename)[1].lower().lstrip(".")
            self.mime_type = mimetypes.guess_type(self.original_filename)[0] or ""
            self.file_size = getattr(self.file, "size", 0) or 0
            # Хеш считаем только при первой загрузке (файл мог не измениться)
            if not self.checksum:
                self.file.seek(0)
                hasher = hashlib.sha256()
                for chunk in self.file.chunks():
                    hasher.update(chunk)
                self.checksum = hasher.hexdigest()
                self.file.seek(0)
        # Автоматическая простановка/сброс даты удаления
        if self.is_deleted and not self.deleted_at:
            self.deleted_at = timezone.now()
        if not self.is_deleted:
            self.deleted_at = None
        super().save(*args, **kwargs)

    @property
    def days_until_retention(self):
        """Сколько дней осталось до конца хранения (может быть отрицательным)."""
        if not self.retention_until:
            return None
        return (self.retention_until - timezone.localdate()).days

    @property
    def is_retention_expiring(self):
        """True, если срок хранения истекает в ближайшие RETENTION_WARNING_DAYS дней."""
        d = self.days_until_retention
        return d is not None and 0 <= d <= self.RETENTION_WARNING_DAYS

    @property
    def is_retention_expired(self):
        """True, если срок хранения уже прошёл."""
        d = self.days_until_retention
        return d is not None and d < 0

    def __str__(self):
        return self.title

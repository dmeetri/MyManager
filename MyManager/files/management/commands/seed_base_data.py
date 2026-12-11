from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from files.models import Department, DocumentCategory, Tag, TagCategory


# ---------- ОТДЕЛЫ ----------
# Универсальные, которые есть практически в любой организации.
DEPARTMENTS = [
    "Руководство",
    "Бухгалтерия",
    "Отдел кадров",
    "Юридический отдел",
    "Канцелярия",
    "IT-отдел",
    "Отдел снабжения",
    "Служба безопасности",
    "Отдел охраны труда",
]


# ---------- КАТЕГОРИИ ДОКУМЕНТОВ ----------
# parent -> [дети]
CATEGORY_TREE = {
    "Организационно-распорядительные": [
        "Рапорт",
        "Заявление",
        "Приказ",
        "Распоряжение",
        "Служебная записка",
        "Протокол",
    ],
    "Технические": [
        "Дефектный акт",
        "Технический акт",
        "Инструкция",
        "Схема",
        "Чертёж",
        "Паспорт изделия",
    ],
    "Финансовые": [
        "Договор",
        "Счёт",
        "Акт выполненных работ",
        "Накладная",
        "Смета",
    ],
    "Учётные и отчётные": [
        "Отчёт",
        "Ведомость",
        "Табель",
        "Баланс",
    ],
    "Кадровые": [
        "Трудовой договор",
        "Личная карточка",
        "Приказ по личному составу",
    ],
    "Общие": [
        "Положение",
        "Устав",
        "Доверенность",
    ],
}


# ---------- ТЕГИ ----------
# Категория тега -> [теги]
TAG_TREE = {
    "Формат": [
        "pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx",
        "txt", "csv", "xml",
        "jpg", "jpeg", "png", "tiff",
        "zip", "rar",
        "dwg", "cdw",
    ],
    "Тип содержимого": [
        "скан",
        "оригинал",
        "копия",
        "черновик",
        "подписано",
        "архив",
    ],
    "Тема": [
        "отчётность",
        "договор",
        "приказ",
        "акт",
        "проект",
        "регламент",
        "инструкция",
        "финансы",
        "кадры",
    ],
    "Год": ["2023", "2024", "2025", "2026"],
}


class Command(BaseCommand):
    help = "Заполняет БД базовыми справочниками: категории, теги, отделы."

    @transaction.atomic
    def handle(self, *args, **options):
        dep_created = self._seed_departments()
        cat_created = self._seed_categories()
        tag_created = self._seed_tags()

        self.stdout.write(self.style.SUCCESS("Готово. Добавлено новых записей:"))
        self.stdout.write(f"  Отделов:    {dep_created}")
        self.stdout.write(f"  Категорий:  {cat_created}")
        self.stdout.write(f"  Тегов:      {tag_created}")
        self.stdout.write(
            "Повторный запуск безопасен — существующие записи не дублируются."
        )

    # ------------------------------------------------------------------ отделы
    def _seed_departments(self) -> int:
        created = 0
        for name in DEPARTMENTS:
            _, was_created = Department.objects.get_or_create(name=name)
            if was_created:
                created += 1
        return created

    # --------------------------------------------------------------- категории
    def _seed_categories(self) -> int:
        created = 0
        for parent_name, children in CATEGORY_TREE.items():
            parent, parent_created = DocumentCategory.objects.get_or_create(
                name=parent_name,
                defaults={"slug": slugify(parent_name, allow_unicode=True)},
            )
            if parent_created:
                created += 1
            for child_name in children:
                _, child_created = DocumentCategory.objects.get_or_create(
                    name=child_name,
                    defaults={
                        "parent": parent,
                        "slug": slugify(child_name, allow_unicode=True),
                    },
                )
                if child_created:
                    created += 1
        return created

    # -------------------------------------------------------------------- теги
    def _seed_tags(self) -> int:
        created = 0
        for cat_name, tags in TAG_TREE.items():
            tag_cat, _ = TagCategory.objects.get_or_create(
                name=cat_name,
                defaults={"slug": slugify(cat_name, allow_unicode=True)},
            )
            for tag_name in tags:
                _, was_created = Tag.objects.get_or_create(
                    name=tag_name,
                    category=tag_cat,
                    defaults={"slug": slugify(tag_name, allow_unicode=True)},
                )
                if was_created:
                    created += 1
        return created

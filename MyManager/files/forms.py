from django import forms

from .models import (
    Department,
    Document,
    DocumentCategory,
    Tag,
    TagCategory,
)


class DocumentFilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        label="",
        widget=forms.TextInput(attrs={"placeholder": "Поиск по названию, автору, номеру…"}),
    )
    category = forms.ModelChoiceField(
        queryset=DocumentCategory.objects.all(),
        required=False, label="", empty_label="Все категории",
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False, label="", empty_label="Все подразделения",
    )
    status = forms.ChoiceField(
        required=False, label="",
        choices=[("", "Все статусы")] + list(Document.Status.choices),
    )
    tag = forms.ModelChoiceField(
        queryset=Tag.objects.all(),
        required=False, label="", empty_label="Все теги",
    )
    expiring_days = forms.ChoiceField(
        required=False,
        label="",
        choices=[
            ("",  "Срок хранения: все"),
            ("3", "Истекает ≤ 3 дней"),
            ("5", "Истекает ≤ 5 дней"),
            ("7", "Истекает ≤ 7 дней"),
            ("14","Истекает ≤ 14 дней"),
            ("30","Истекает ≤ 30 дней"),
        ],
    )


class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = [
            "title", "description", "document_number",
            "category", "document_date",
            "file",
            "author", "signed_by", "department", "source",
            "status", "confidentiality", "language",
            "retention_until",
            "tags", "related_documents",
        ]
        labels = {
            "title": "Название",
            "description": "Описание",
            "document_number": "Номер документа",
            "category": "Категория",
            "document_date": "Дата документа",
            "file": "Файл",
            "author": "Автор",
            "signed_by": "Подписал",
            "department": "Отдел",
            "source": "Источник",
            "status": "Статус",
            "confidentiality": "Конфиденциальность",
            "language": "Язык",
            "retention_until": "Хранить до",
            "tags": "Теги",
            "related_documents": "Связанные документы",
        }
        help_texts = {
            "document_date": "Необязательно",
            "retention_until": "Дата, после которой документ можно утилизировать",
            "tags": "Удерживайте Ctrl / ⌘ для выбора нескольких",
            "related_documents": "Удерживайте Ctrl / ⌘ для выбора нескольких",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "document_date": forms.DateInput(attrs={"type": "date"}),
            "retention_until": forms.DateInput(attrs={"type": "date"}),
            "tags": forms.SelectMultiple(attrs={"size": 6}),
            "related_documents": forms.SelectMultiple(attrs={"size": 6}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["file"].required = False
            self.fields["file"].help_text = "Оставьте пустым, чтобы не менять файл."


class DocumentCategoryForm(forms.ModelForm):
    class Meta:
        model = DocumentCategory
        fields = ["name", "description", "parent"]
        labels = {
            "name": "Название",
            "description": "Описание",
            "parent": "Родительская категория",
        }


class TagCategoryForm(forms.ModelForm):
    class Meta:
        model = TagCategory
        fields = ["name"]
        labels = {"name": "Название"}


class TagForm(forms.ModelForm):
    class Meta:
        model = Tag
        fields = ["name", "category"]
        labels = {"name": "Название", "category": "Категория"}


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ["name", "code", "parent"]
        labels = {
            "name": "Название",
            "code": "Код",
            "parent": "Родительский отдел",
        }
from django import forms

from . import models

class FilterForm(forms.Form):
    department = forms.ModelChoiceField(
        queryset=models.Department.objects.all(),
        required=False,
        empty_label="-- Отдел --"
    )
    docs_category = forms.ModelChoiceField(
        queryset=models.DocumentCategory.objects.all(),
        required=False,
        empty_label="-- Категория --"
    )
    category = forms.ModelChoiceField(
        queryset=models.TagCategory.objects.all(),
        required=False,
        empty_label="-- Категория --"
    )
    tag = forms.ModelChoiceField(
        queryset=models.Tag.objects.all(),
        required=False,
        empty_label="-- Категория --"
    )

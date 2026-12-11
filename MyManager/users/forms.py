from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission

User = get_user_model()

PERMISSION_ACTION_LABELS = {
    "add":    "Добавлять",
    "change": "Изменять",
    "delete": "Удалять",
    "view":   "Просматривать",
}

MODEL_LABELS = {
    ("files", "document"):          "Документы",
    ("files", "documentcategory"):  "Категории документов",
    ("files", "tag"):               "Теги",
    ("files", "tagcategory"):       "Категории тегов",
    ("files", "department"):        "Отделы",
    ("auth", "user"):               "Пользователи",
    ("auth", "group"):              "Группы",
    ("admin", "logentry"):          "Журнал действий",
    ("sessions", "session"):        "Сессии",
}


def _model_label(perm):
    return MODEL_LABELS.get(
        (perm.content_type.app_label, perm.content_type.model),
        f"{perm.content_type.app_label}.{perm.content_type.model}",
    )


def _action_label(perm):
    action = perm.codename.split("_", 1)[0]
    return PERMISSION_ACTION_LABELS.get(action, action)


# ---------------------------------------------------------------- пользователи

class BaseUserForm(forms.ModelForm):
    password1 = forms.CharField(
        label="Пароль", required=False, widget=forms.PasswordInput,
        min_length=8, help_text="Оставьте пустым, чтобы не менять",
    )
    password2 = forms.CharField(
        label="Повторите пароль", required=False, widget=forms.PasswordInput,
    )

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password1")
        p2 = cleaned.get("password2")
        if (p1 or p2) and p1 != p2:
            raise forms.ValidationError("Пароли не совпадают.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get("password1"):
            user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
            self.save_m2m()
        return user


class UserCreateForm(BaseUserForm):
    password1 = forms.CharField(
        label="Пароль", required=True, widget=forms.PasswordInput, min_length=8,
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email",
                  "is_active", "is_staff", "groups"]
        labels = {
            "username":   "Логин",
            "first_name": "Имя",
            "last_name":  "Фамилия",
            "email":      "Email",
            "is_active":  "Активен",
            "is_staff":   "Доступ к администраторским страницам",
            "groups":     "Группы",
        }
        help_texts = {
            "is_staff": "Разрешает открывать дашборд.",
            "groups":   "Права берутся из групп. Удерживайте Ctrl / ⌘ для выбора нескольких",
        }


class UserUpdateForm(BaseUserForm):
    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email",
                  "is_active", "is_staff", "groups"]
        labels = UserCreateForm.Meta.labels
        help_texts = UserCreateForm.Meta.help_texts


class SelfUpdateForm(BaseUserForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
        labels = {"first_name": "Имя", "last_name": "Фамилия", "email": "Email"}


class UserFilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            "placeholder": "Поиск по логину, имени, email…",
            "class": "users-filters__input",
        }),
    )
    group = forms.ModelChoiceField(
        queryset=Group.objects.all(),
        required=False,
        empty_label="Все группы",
    )
    status = forms.ChoiceField(
        required=False,
        choices=[
            ("",          "Все статусы"),
            ("active",    "Активные"),
            ("inactive",  "Заблокированные"),
            ("staff",     "Staff"),
            ("superuser", "Суперпользователи"),
        ],
    )


# --------------------------------------------------------------------- группы

class GroupForm(forms.ModelForm):
    """Группа + права. Права не в Meta.fields, а рендерятся вручную —
    сгруппированы по моделям, чтобы было читаемо."""

    class Meta:
        model = Group
        fields = ["name"]
        labels = {"name": "Название группы"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.data:
            self.selected_perm_ids = {
                int(x) for x in self.data.getlist("permissions") if x.isdigit()
            }
        elif self.instance and self.instance.pk:
            self.selected_perm_ids = set(
                self.instance.permissions.values_list("pk", flat=True)
            )
        else:
            self.selected_perm_ids = set()

        self.permission_groups = self._build_permission_groups()

    def _build_permission_groups(self):
        perms = Permission.objects.select_related("content_type").order_by(
            "content_type__app_label", "content_type__model", "codename",
        )
        groups = {}
        for perm in perms:
            label = _model_label(perm)
            groups.setdefault(label, []).append({
                "pk":           perm.pk,
                "action_label": _action_label(perm),
            })
        return [
            {"label": label, "permissions": items, "count": len(items)}
            for label, items in sorted(groups.items())
        ]

    def save(self, commit=True):
        group = super().save(commit=commit)
        if commit:
            perm_ids = [x for x in self.data.getlist("permissions") if x.isdigit()]
            group.permissions.set(perm_ids)
        return group
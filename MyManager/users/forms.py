from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission

User = get_user_model()


class PermissionChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.content_type.app_label} · {obj.content_type.model} — {obj.name}"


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
            "username": "Логин",
            "first_name": "Имя",
            "last_name": "Фамилия",
            "email": "Email",
            "is_active": "Активен",
            "is_staff": "Доступ в админку",
            "groups": "Группы",
        }


class UserUpdateForm(BaseUserForm):
    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email",
                  "is_active", "is_staff", "groups"]
        labels = UserCreateForm.Meta.labels


class SelfUpdateForm(BaseUserForm):
    """Свой профиль — без прав, групп и is_active."""
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
        labels = {"first_name": "Имя", "last_name": "Фамилия", "email": "Email"}


class GroupForm(forms.ModelForm):
    permissions = PermissionChoiceField(
        queryset=Permission.objects.select_related("content_type").order_by(
            "content_type__app_label", "content_type__model", "codename",
        ),
        widget=forms.CheckboxSelectMultiple,
        label="Права",
        required=False,
    )

    class Meta:
        model = Group
        fields = ["name", "permissions"]
        labels = {"name": "Название группы"}
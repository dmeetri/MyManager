from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth.models import Group
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView, DeleteView, ListView, UpdateView,
)

from django.db.models import Q
from .forms import (
    GroupForm, SelfUpdateForm, UserCreateForm, UserFilterForm, UserUpdateForm,
)

User = get_user_model()


# ----- Аутентификация -----

class UserLoginView(LoginView):
    template_name = "users/login.html"
    redirect_authenticated_user = True


class UserLogoutView(LogoutView):
    next_page = "login"


# ----- Свой профиль -----

class ProfileView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    model = User
    form_class = SelfUpdateForm
    template_name = "users/profile.html"
    success_url = reverse_lazy("users:profile")
    success_message = "Профиль обновлён."

    def get_object(self, queryset=None):
        return self.request.user


# ----- Пользователи -----

class UserListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = User
    template_name = "users/user_list.html"
    context_object_name = "users"
    permission_required = "auth.view_user"
    paginate_by = 30

    def get_queryset(self):
        qs = User.objects.prefetch_related("groups").order_by("username")
        g = self.request.GET

        if g.get("q"):
            q = g["q"]
            qs = qs.filter(
                Q(username__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(email__icontains=q)
            )

        if g.get("group"):
            qs = qs.filter(groups__pk=g["group"])

        status = g.get("status")
        if status == "active":
            qs = qs.filter(is_active=True)
        elif status == "inactive":
            qs = qs.filter(is_active=False)
        elif status == "staff":
            qs = qs.filter(is_staff=True, is_superuser=False)
        elif status == "superuser":
            qs = qs.filter(is_superuser=True)

        return qs.distinct()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["filter_form"] = UserFilterForm(self.request.GET or None)
        return ctx


class UserCreateView(LoginRequiredMixin, PermissionRequiredMixin,
                    SuccessMessageMixin, CreateView):
    model = User
    form_class = UserCreateForm
    template_name = "users/user_form.html"
    permission_required = "auth.add_user"
    success_url = reverse_lazy("users:user_list")
    success_message = "Пользователь создан."


class UserUpdateView(LoginRequiredMixin, PermissionRequiredMixin,
                    SuccessMessageMixin, UpdateView):
    model = User
    form_class = UserUpdateForm
    template_name = "users/user_form.html"
    permission_required = "auth.change_user"
    success_url = reverse_lazy("users:user_list")
    success_message = "Пользователь обновлён."


class UserDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = User
    template_name = "users/user_confirm_delete.html"
    permission_required = "auth.delete_user"
    success_url = reverse_lazy("users:user_list")

    def get_queryset(self):
        # нельзя удалить самого себя
        return super().get_queryset().exclude(pk=self.request.user.pk)


# ----- Группы -----

class GroupListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Group
    template_name = "users/group_list.html"
    context_object_name = "groups"
    permission_required = "auth.view_group"
    paginate_by = 30

    def get_queryset(self):
        return Group.objects.prefetch_related("permissions").order_by("name")


class GroupCreateView(LoginRequiredMixin, PermissionRequiredMixin,
                     SuccessMessageMixin, CreateView):
    model = Group
    form_class = GroupForm
    template_name = "users/group_form.html"
    permission_required = "auth.add_group"
    success_url = reverse_lazy("users:group_list")
    success_message = "Группа создана."


class GroupUpdateView(LoginRequiredMixin, PermissionRequiredMixin,
                     SuccessMessageMixin, UpdateView):
    model = Group
    form_class = GroupForm
    template_name = "users/group_form.html"
    permission_required = "auth.change_group"
    success_url = reverse_lazy("users:group_list")
    success_message = "Группа обновлена."


class GroupDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Group
    template_name = "users/group_confirm_delete.html"
    permission_required = "auth.delete_group"
    success_url = reverse_lazy("users:group_list")
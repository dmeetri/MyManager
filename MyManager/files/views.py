import os

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .models import (
    Department,
    Document,
    DocumentCategory,
    Tag,
    TagCategory,
)


# =============================================================================
# Вспомогательные функции
# =============================================================================

def _build_version_chain(doc: Document):
    """Возвращает список всех версий документа (от первой к последней)."""
    root = doc
    while root.previous_version_id:
        root = root.previous_version

    versions = []
    current = root
    while current is not None:
        versions.append(current)
        current = current.next_versions.first()
    return versions


# =============================================================================
# ДОКУМЕНТЫ / ФАЙЛЫ
# =============================================================================

class DocumentListView(LoginRequiredMixin, ListView):
    """Список активных (не удалённых) файлов/документов с фильтрами."""
    model = Document
    template_name = "files/document_list.html"
    context_object_name = "documents"
    paginate_by = 25

    def get_queryset(self):
        qs = (
            Document.objects
            .filter(is_deleted=False)
            .select_related("category", "department", "uploaded_by")
            .prefetch_related("tags")
        )

        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(description__icontains=q)
                | Q(document_number__icontains=q)
                | Q(author__icontains=q)
                | Q(signed_by__icontains=q)
                | Q(original_filename__icontains=q)
            )

        category_id = self.request.GET.get("category")
        if category_id:
            qs = qs.filter(category_id=category_id)

        department_id = self.request.GET.get("department")
        if department_id:
            qs = qs.filter(department_id=department_id)

        status = self.request.GET.get("status")
        if status:
            qs = qs.filter(status=status)

        tag_id = self.request.GET.get("tag")
        if tag_id:
            qs = qs.filter(tags__id=tag_id)

        return qs.distinct()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["categories"] = DocumentCategory.objects.all()
        ctx["departments"] = Department.objects.all()
        ctx["tags"] = Tag.objects.select_related("category").all()
        ctx["statuses"] = Document.Status.choices
        ctx["filters"] = self.request.GET
        return ctx


class DocumentDetailView(LoginRequiredMixin, DetailView):
    model = Document
    template_name = "files/document_detail.html"
    context_object_name = "document"

    def get_queryset(self):
        return Document.objects.select_related(
            "category", "department", "uploaded_by", "updated_by",
            "previous_version", "deleted_by",
        ).prefetch_related("tags", "related_documents")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["versions"] = _build_version_chain(self.object)
        return ctx


class DocumentCreateView(LoginRequiredMixin, CreateView):
    model = Document
    template_name = "files/document_form.html"
    fields = [
        "title", "description", "document_number",
        "category", "document_date",
        "file",
        "author", "signed_by", "department", "source",
        "status", "confidentiality", "language",
        "retention_until",
        "tags", "related_documents",
    ]

    def form_valid(self, form):
        form.instance.uploaded_by = self.request.user
        messages.success(self.request, "Файл успешно загружен.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("files:document_detail", kwargs={"pk": self.object.pk})


class DocumentUpdateView(LoginRequiredMixin, UpdateView):
    model = Document
    template_name = "files/document_form.html"
    fields = [
        "title", "description", "document_number",
        "category", "document_date",
        "author", "signed_by", "department", "source",
        "status", "confidentiality", "language",
        "retention_until",
        "tags", "related_documents",
    ]

    def form_valid(self, form):
        form.instance.updated_by = self.request.user
        messages.success(self.request, "Документ обновлён.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("files:document_detail", kwargs={"pk": self.object.pk})


class DocumentDeleteView(LoginRequiredMixin, View):
    """Мягкое удаление (POST)."""

    def post(self, request, pk):
        doc = get_object_or_404(Document, pk=pk)
        doc.is_deleted = True
        doc.deleted_by = request.user
        doc.deletion_reason = request.POST.get("reason", "")[:500]
        doc.save()
        messages.success(request, f"Документ «{doc.title}» перемещён в корзину.")
        return redirect("files:document_list")


class DocumentRestoreView(LoginRequiredMixin, View):
    """Восстановление из корзины (POST)."""

    def post(self, request, pk):
        doc = get_object_or_404(Document, pk=pk)
        doc.is_deleted = False
        doc.deletion_reason = ""
        doc.save()
        messages.success(request, f"Документ «{doc.title}» восстановлен.")
        return redirect("files:document_detail", pk=pk)


class DocumentTrashView(LoginRequiredMixin, ListView):
    """Корзина — мягко удалённые документы."""
    model = Document
    template_name = "files/document_trash.html"
    context_object_name = "documents"
    paginate_by = 25

    def get_queryset(self):
        return (
            Document.objects
            .filter(is_deleted=True)
            .select_related("deleted_by", "category", "department")
            .order_by("-deleted_at")
        )


class DocumentDownloadView(LoginRequiredMixin, View):
    """Отдача файла (inline/download)."""

    def get(self, request, pk):
        doc = get_object_or_404(Document, pk=pk, is_deleted=False)
        if not doc.file:
            raise Http404("Файл отсутствует.")

        # Простейшая проверка конфиденциальности — секретные только персоналу.
        if (
            doc.confidentiality == Document.Confidentiality.SECRET
            and not request.user.is_staff
        ):
            raise Http404("Файл недоступен.")

        as_attachment = request.GET.get("inline") != "1"
        filename = doc.original_filename or os.path.basename(doc.file.name)
        return FileResponse(
            doc.file.open("rb"),
            as_attachment=as_attachment,
            filename=filename,
        )


class DocumentVersionsView(LoginRequiredMixin, DetailView):
    """История версий конкретного документа."""
    model = Document
    template_name = "files/document_versions.html"
    context_object_name = "document"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["versions"] = _build_version_chain(self.object)
        return ctx


class DocumentNewVersionView(LoginRequiredMixin, View):
    """Загрузка новой версии (POST: file + опционально comment)."""

    def post(self, request, pk):
        old = get_object_or_404(Document, pk=pk)
        new_file = request.FILES.get("file")
        if not new_file:
            messages.error(request, "Файл не выбран.")
            return redirect("files:document_detail", pk=pk)

        new_doc = Document(
            title=old.title,
            description=old.description,
            document_number=old.document_number,
            category=old.category,
            document_date=old.document_date,
            file=new_file,
            uploaded_by=request.user,
            author=old.author,
            signed_by=old.signed_by,
            department=old.department,
            source=old.source,
            status=old.status,
            confidentiality=old.confidentiality,
            language=old.language,
            version=old.version + 1,
            previous_version=old,
            is_latest=True,
            retention_until=old.retention_until,
        )
        new_doc.save()
        new_doc.tags.set(old.tags.all())

        old.is_latest = False
        old.save(update_fields=["is_latest"])

        messages.success(request, f"Создана версия v{new_doc.version}.")
        return redirect("files:document_detail", pk=new_doc.pk)


# =============================================================================
# КАТЕГОРИИ ДОКУМЕНТОВ (дерево)
# =============================================================================

class DocumentCategoryListView(LoginRequiredMixin, ListView):
    model = DocumentCategory
    template_name = "files/category_list.html"
    context_object_name = "categories"

    def get_queryset(self):
        return DocumentCategory.objects.select_related("parent").order_by("name")


class DocumentCategoryCreateView(LoginRequiredMixin, CreateView):
    model = DocumentCategory
    template_name = "files/category_form.html"
    fields = ["name", "description", "parent"]
    success_url = reverse_lazy("files:category_list")


class DocumentCategoryUpdateView(LoginRequiredMixin, UpdateView):
    model = DocumentCategory
    template_name = "files/category_form.html"
    fields = ["name", "description", "parent"]
    success_url = reverse_lazy("files:category_list")


class DocumentCategoryDeleteView(LoginRequiredMixin, DeleteView):
    model = DocumentCategory
    template_name = "files/confirm_delete.html"
    success_url = reverse_lazy("files:category_list")


# =============================================================================
# КАТЕГОРИИ ТЕГОВ
# =============================================================================

class TagCategoryListView(LoginRequiredMixin, ListView):
    model = TagCategory
    template_name = "files/tagcategory_list.html"
    context_object_name = "categories"


class TagCategoryCreateView(LoginRequiredMixin, CreateView):
    model = TagCategory
    template_name = "files/tagcategory_form.html"
    fields = ["name"]
    success_url = reverse_lazy("files:tagcategory_list")


class TagCategoryUpdateView(LoginRequiredMixin, UpdateView):
    model = TagCategory
    template_name = "files/tagcategory_form.html"
    fields = ["name"]
    success_url = reverse_lazy("files:tagcategory_list")


class TagCategoryDeleteView(LoginRequiredMixin, DeleteView):
    model = TagCategory
    template_name = "files/confirm_delete.html"
    success_url = reverse_lazy("files:tagcategory_list")


# =============================================================================
# ТЕГИ
# =============================================================================

class TagListView(LoginRequiredMixin, ListView):
    model = Tag
    template_name = "files/tag_list.html"
    context_object_name = "tags"

    def get_queryset(self):
        return Tag.objects.select_related("category").order_by("name")


class TagCreateView(LoginRequiredMixin, CreateView):
    model = Tag
    template_name = "files/tag_form.html"
    fields = ["name", "category"]
    success_url = reverse_lazy("files:tag_list")


class TagUpdateView(LoginRequiredMixin, UpdateView):
    model = Tag
    template_name = "files/tag_form.html"
    fields = ["name", "category"]
    success_url = reverse_lazy("files:tag_list")


class TagDeleteView(LoginRequiredMixin, DeleteView):
    model = Tag
    template_name = "files/confirm_delete.html"
    success_url = reverse_lazy("files:tag_list")


# =============================================================================
# ПОДРАЗДЕЛЕНИЯ
# =============================================================================

class DepartmentListView(LoginRequiredMixin, ListView):
    model = Department
    template_name = "files/department_list.html"
    context_object_name = "departments"

    def get_queryset(self):
        return Department.objects.select_related("parent").order_by("name")


class DepartmentCreateView(LoginRequiredMixin, CreateView):
    model = Department
    template_name = "files/department_form.html"
    fields = ["name", "code", "parent"]
    success_url = reverse_lazy("files:department_list")


class DepartmentUpdateView(LoginRequiredMixin, UpdateView):
    model = Department
    template_name = "files/department_form.html"
    fields = ["name", "code", "parent"]
    success_url = reverse_lazy("files:department_list")


class DepartmentDeleteView(LoginRequiredMixin, DeleteView):
    model = Department
    template_name = "files/confirm_delete.html"
    success_url = reverse_lazy("files:department_list")
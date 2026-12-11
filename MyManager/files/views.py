import os
from datetime import timedelta

from django.utils import timezone
from django.db.models import Q
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    CreateView, DeleteView, DetailView, ListView, UpdateView,
)

from .forms import (
    DepartmentForm, DocumentCategoryForm, DocumentFilterForm,
    DocumentForm, TagCategoryForm, TagForm,
)
from .models import (
    Department, Document, DocumentCategory, Tag, TagCategory,
)

TOGGLEABLE_COLUMNS = [
    ("document_number",   "Номер"),
    ("category",          "Категория"),
    ("department",        "Отдел"),
    ("author",            "Автор"),
    ("signed_by",         "Подписал"),
    ("source",            "Источник"),
    ("status",            "Статус"),
    ("confidentiality",   "Конфиденциальность"),
    ("extension",         "Тип файла"),
    ("file_size",         "Размер"),
    ("version",           "Версия"),
    ("document_date",     "Дата документа"),
    ("uploaded_at",       "Дата загрузки"),
    ("retention_until",   "Хранить до"),
    ("retention_status",  "Истекает"),
]
DEFAULT_COLUMNS   = ["category", "department", "status", "file_size", "uploaded_at", "retention_status"]
VALID_COLUMN_KEYS = {k for k, _ in TOGGLEABLE_COLUMNS}


def _build_version_chain(doc: Document):
    root = doc
    while root.previous_version_id:
        root = root.previous_version
    chain, current = [], root
    while current is not None:
        chain.append(current)
        current = current.next_versions.first()
    return chain


# ---------------------------------------------------------------- ДОКУМЕНТЫ

class DocumentListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Document
    template_name = "files/list.html"
    context_object_name = "documents"
    paginate_by = 25
    permission_required = "files.view_document"

    def get_queryset(self):
        qs = (
            Document.objects
            .filter(is_deleted=False)
            .select_related("category", "department", "uploaded_by")
            .prefetch_related("tags")
        )
        g = self.request.GET
        if g.get("q"):
            q = g["q"]
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(description__icontains=q)
                | Q(document_number__icontains=q)
                | Q(author__icontains=q)
                | Q(original_filename__icontains=q)
            )
        if g.get("category"):
            qs = qs.filter(category_id=g["category"])
        if g.get("department"):
            qs = qs.filter(department_id=g["department"])
        if g.get("status"):
            qs = qs.filter(status=g["status"])
        if g.get("tag"):
            qs = qs.filter(tags__id=g["tag"])

        expiring = g.get("expiring_days")
        if expiring:
            try:
                days = int(expiring)
            except (TypeError, ValueError):
                days = 0
            if days > 0:
                today = timezone.localdate()
                qs = qs.filter(
                    retention_until__isnull=False,
                    retention_until__gte=today,
                    retention_until__lte=today + timedelta(days=days),
                )
        return qs.distinct()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["form"] = DocumentFilterForm(self.request.GET or None)
        ctx["all_columns"] = TOGGLEABLE_COLUMNS
        if "_cols" in self.request.GET or "cols" in self.request.GET:
            selected = set(self.request.GET.getlist("cols"))
        else:
            selected = set(DEFAULT_COLUMNS)
        ctx["selected_columns"] = selected & VALID_COLUMN_KEYS
        return ctx


class DocumentDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = Document
    template_name = "files/detail.html"
    context_object_name = "document"
    permission_required = "files.view_document"

    def get_queryset(self):
        return Document.objects.select_related(
            "category", "department", "uploaded_by", "updated_by",
            "previous_version", "deleted_by",
        ).prefetch_related("tags", "related_documents")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["versions"] = _build_version_chain(self.object)
        return ctx


class DocumentCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Document
    form_class = DocumentForm
    template_name = "files/create.html"
    permission_required = "files.add_document"

    def form_valid(self, form):
        if self.request.user.is_authenticated:
            form.instance.uploaded_by = self.request.user
        messages.success(self.request, "Файл успешно загружен.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("files:document_detail", kwargs={"pk": self.object.pk})


class DocumentUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Document
    form_class = DocumentForm
    template_name = "files/update.html"
    permission_required = "files.change_document"

    def form_valid(self, form):
        if self.request.user.is_authenticated:
            form.instance.updated_by = self.request.user
        messages.success(self.request, "Документ обновлён.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("files:document_detail", kwargs={"pk": self.object.pk})


class DocumentDeleteView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "files.delete_document"

    def post(self, request, pk):
        doc = get_object_or_404(Document, pk=pk)
        doc.is_deleted = True
        if request.user.is_authenticated:
            doc.deleted_by = request.user
        doc.deletion_reason = request.POST.get("reason", "")[:500]
        doc.save()
        messages.success(request, f"Документ «{doc.title}» перемещён в корзину.")
        return redirect("files:document_list")


class DocumentRestoreView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "files.change_document"

    def post(self, request, pk):
        doc = get_object_or_404(Document, pk=pk)
        doc.is_deleted = False
        doc.deletion_reason = ""
        doc.save()
        messages.success(request, f"Документ «{doc.title}» восстановлен.")
        return redirect("files:document_detail", pk=pk)


class DocumentTrashView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Document
    template_name = "files/trash.html"
    context_object_name = "documents"
    paginate_by = 25
    permission_required = "files.view_document"

    def get_queryset(self):
        return (
            Document.objects.filter(is_deleted=True)
            .select_related("deleted_by", "category", "department")
            .order_by("-deleted_at")
        )


class DocumentDownloadView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "files.view_document"

    def get(self, request, pk):
        doc = get_object_or_404(Document, pk=pk, is_deleted=False)
        if not doc.file:
            raise Http404("Файл отсутствует.")
        if (
            doc.confidentiality == Document.Confidentiality.SECRET
            and not (request.user.is_authenticated and request.user.is_staff)
        ):
            raise Http404("Файл недоступен.")
        as_attachment = request.GET.get("inline") != "1"
        return FileResponse(
            doc.file.open("rb"),
            as_attachment=as_attachment,
            filename=doc.original_filename or os.path.basename(doc.file.name),
        )


class DocumentVersionsView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = Document
    template_name = "files/versions.html"
    context_object_name = "document"
    permission_required = "files.view_document"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["versions"] = _build_version_chain(self.object)
        return ctx


class DocumentNewVersionView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "files.change_document"

    def post(self, request, pk):
        old = get_object_or_404(Document, pk=pk)
        new_file = request.FILES.get("file")
        if not new_file:
            messages.error(request, "Файл не выбран.")
            return redirect("files:document_detail", pk=pk)

        new_doc = Document(
            title=old.title, description=old.description,
            document_number=old.document_number, category=old.category,
            document_date=old.document_date, file=new_file,
            author=old.author, signed_by=old.signed_by,
            department=old.department, source=old.source,
            status=old.status, confidentiality=old.confidentiality,
            language=old.language, version=old.version + 1,
            previous_version=old, is_latest=True,
            retention_until=old.retention_until,
        )
        if request.user.is_authenticated:
            new_doc.uploaded_by = request.user
        new_doc.save()
        new_doc.tags.set(old.tags.all())
        old.is_latest = False
        old.save(update_fields=["is_latest"])
        messages.success(request, f"Создана версия v{new_doc.version}.")
        return redirect("files:document_detail", pk=new_doc.pk)


# --------------------------------------------------- УДАЛЕНИЕ

class DocumentBulkDeleteView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "files.delete_document"

    def post(self, request):
        ids_raw = request.POST.get("ids", "")
        reason = request.POST.get("reason", "").strip()[:500]
        ids = [x for x in ids_raw.split(",") if x.strip().isdigit()]
        if not ids:
            messages.error(request, "Не выбрано ни одного документа.")
            return redirect("files:document_list")

        qs = Document.objects.filter(pk__in=ids, is_deleted=False)
        now = timezone.now()
        count = 0
        for doc in qs:
            doc.is_deleted = True
            doc.deleted_at = now
            doc.deletion_reason = reason
            if request.user.is_authenticated:
                doc.deleted_by = request.user
            doc.save(update_fields=[
                "is_deleted", "deleted_at", "deleted_by", "deletion_reason",
            ])
            count += 1
        messages.success(request, f"Перемещено в корзину: {count}.")
        return redirect("files:document_list")


class DocumentHardDeleteView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "files.delete_document"

    def post(self, request, pk):
        doc = get_object_or_404(Document, pk=pk, is_deleted=True)
        title = doc.title
        if doc.file:
            try:
                doc.file.delete(save=False)
            except Exception:
                pass
        doc.delete()
        messages.success(request, f"Документ «{title}» удалён навсегда.")
        return redirect("files:document_trash")


class DocumentEmptyTrashView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "files.delete_document"

    def post(self, request):
        qs = Document.objects.filter(is_deleted=True)
        count = 0
        for doc in qs:
            if doc.file:
                try:
                    doc.file.delete(save=False)
                except Exception:
                    pass
            doc.delete()
            count += 1
        messages.success(request, f"Корзина очищена. Удалено файлов: {count}.")
        return redirect("files:document_trash")


# --------------------------------------------------- КАТЕГОРИИ ДОКУМЕНТОВ

class DocumentCategoryListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = DocumentCategory
    template_name = "files/category_list.html"
    context_object_name = "categories"
    permission_required = "files.view_documentcategory"

    def get_queryset(self):
        return DocumentCategory.objects.select_related("parent").order_by("name")


class DocumentCategoryCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = DocumentCategory
    form_class = DocumentCategoryForm
    template_name = "files/category_form.html"
    success_url = reverse_lazy("files:category_list")
    permission_required = "files.add_documentcategory"


class DocumentCategoryUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = DocumentCategory
    form_class = DocumentCategoryForm
    template_name = "files/category_form.html"
    success_url = reverse_lazy("files:category_list")
    permission_required = "files.change_documentcategory"


class DocumentCategoryDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = DocumentCategory
    template_name = "files/confirm_delete.html"
    success_url = reverse_lazy("files:category_list")
    permission_required = "files.delete_documentcategory"


# --------------------------------------------------- КАТЕГОРИИ ТЕГОВ

class TagCategoryListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = TagCategory
    template_name = "files/tagcategory_list.html"
    context_object_name = "categories"
    permission_required = "files.view_tagcategory"


class TagCategoryCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = TagCategory
    form_class = TagCategoryForm
    template_name = "files/tagcategory_form.html"
    success_url = reverse_lazy("files:tagcategory_list")
    permission_required = "files.add_tagcategory"


class TagCategoryUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = TagCategory
    form_class = TagCategoryForm
    template_name = "files/tagcategory_form.html"
    success_url = reverse_lazy("files:tagcategory_list")
    permission_required = "files.change_tagcategory"


class TagCategoryDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = TagCategory
    template_name = "files/confirm_delete.html"
    success_url = reverse_lazy("files:tagcategory_list")
    permission_required = "files.delete_tagcategory"


# --------------------------------------------------- ТЕГИ

class TagListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Tag
    template_name = "files/tag_list.html"
    context_object_name = "tags"
    permission_required = "files.view_tag"

    def get_queryset(self):
        return Tag.objects.select_related("category").order_by("name")


class TagCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Tag
    form_class = TagForm
    template_name = "files/tag_form.html"
    success_url = reverse_lazy("files:tag_list")
    permission_required = "files.add_tag"


class TagUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Tag
    form_class = TagForm
    template_name = "files/tag_form.html"
    success_url = reverse_lazy("files:tag_list")
    permission_required = "files.change_tag"


class TagDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Tag
    template_name = "files/confirm_delete.html"
    success_url = reverse_lazy("files:tag_list")
    permission_required = "files.delete_tag"


# --------------------------------------------------- ПОДРАЗДЕЛЕНИЯ

class DepartmentListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Department
    template_name = "files/department_list.html"
    context_object_name = "departments"
    permission_required = "files.view_department"

    def get_queryset(self):
        return Department.objects.select_related("parent").order_by("name")


class DepartmentCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Department
    form_class = DepartmentForm
    template_name = "files/department_form.html"
    success_url = reverse_lazy("files:department_list")
    permission_required = "files.add_department"


class DepartmentUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Department
    form_class = DepartmentForm
    template_name = "files/department_form.html"
    success_url = reverse_lazy("files:department_list")
    permission_required = "files.change_department"


class DepartmentDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Department
    template_name = "files/confirm_delete.html"
    success_url = reverse_lazy("files:department_list")
    permission_required = "files.delete_department"
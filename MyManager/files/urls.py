from django.urls import path

from . import views

app_name = "files"

urlpatterns = [
    # ----- Документы / файлы -----
    path("", views.DocumentListView.as_view(), name="document_list"),
    path("documents/new/", views.DocumentCreateView.as_view(), name="document_create"),
    path("documents/trash/", views.DocumentTrashView.as_view(), name="document_trash"),
    path("documents/bulk-delete/", views.DocumentBulkDeleteView.as_view(), name="document_bulk_delete"),
    path("documents/trash/empty/", views.DocumentEmptyTrashView.as_view(), name="document_empty_trash"),

    path("documents/<int:pk>/", views.DocumentDetailView.as_view(), name="document_detail"),
    path("documents/<int:pk>/edit/", views.DocumentUpdateView.as_view(), name="document_update"),
    path("documents/<int:pk>/delete/", views.DocumentDeleteView.as_view(), name="document_delete"),
    path("documents/<int:pk>/hard-delete/", views.DocumentHardDeleteView.as_view(), name="document_hard_delete"),
    path("documents/<int:pk>/restore/", views.DocumentRestoreView.as_view(), name="document_restore"),
    path("documents/<int:pk>/download/", views.DocumentDownloadView.as_view(), name="document_download"),
    path("documents/<int:pk>/versions/", views.DocumentVersionsView.as_view(), name="document_versions"),
    path("documents/<int:pk>/new-version/", views.DocumentNewVersionView.as_view(), name="document_new_version"),

    # ----- Категории документов -----
    path("categories/", views.DocumentCategoryListView.as_view(), name="category_list"),
    path("categories/new/", views.DocumentCategoryCreateView.as_view(), name="category_create"),
    path("categories/<int:pk>/edit/", views.DocumentCategoryUpdateView.as_view(), name="category_update"),
    path("categories/<int:pk>/delete/", views.DocumentCategoryDeleteView.as_view(), name="category_delete"),

    # ----- Категории тегов -----
    path("tag-categories/", views.TagCategoryListView.as_view(), name="tagcategory_list"),
    path("tag-categories/new/", views.TagCategoryCreateView.as_view(), name="tagcategory_create"),
    path("tag-categories/<int:pk>/edit/", views.TagCategoryUpdateView.as_view(), name="tagcategory_update"),
    path("tag-categories/<int:pk>/delete/", views.TagCategoryDeleteView.as_view(), name="tagcategory_delete"),

    # ----- Теги -----
    path("tags/", views.TagListView.as_view(), name="tag_list"),
    path("tags/new/", views.TagCreateView.as_view(), name="tag_create"),
    path("tags/<int:pk>/edit/", views.TagUpdateView.as_view(), name="tag_update"),
    path("tags/<int:pk>/delete/", views.TagDeleteView.as_view(), name="tag_delete"),

    # ----- Подразделения -----
    path("departments/", views.DepartmentListView.as_view(), name="department_list"),
    path("departments/new/", views.DepartmentCreateView.as_view(), name="department_create"),
    path("departments/<int:pk>/edit/", views.DepartmentUpdateView.as_view(), name="department_update"),
    path("departments/<int:pk>/delete/", views.DepartmentDeleteView.as_view(), name="department_delete"),
]
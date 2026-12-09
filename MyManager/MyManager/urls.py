from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("files/", include("files.urls", namespace="files")),
    path("", RedirectView.as_view(pattern_name="files:document_list", permanent=False)),
]
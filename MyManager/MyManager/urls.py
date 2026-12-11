from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("files/", include("files.urls", namespace="files")),
    path("metrics/", include("metrics.urls", namespace="metrics")),
    path("", RedirectView.as_view(pattern_name="files:document_list", permanent=False)),
]
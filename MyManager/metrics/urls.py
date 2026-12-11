from django.urls import path

from . import views

app_name = "metrics"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("stream/", views.MetricsStreamView.as_view(), name="stream"),
]
from django.urls import include, path
from django.views.generic import RedirectView
from users.views import UserLoginView, UserLogoutView

urlpatterns = [
    path("login/",  UserLoginView.as_view(),  name="login"),
    path("logout/", UserLogoutView.as_view(), name="logout"),
    path("users/",  include("users.urls", namespace="users")),

    path("files/", include("files.urls", namespace="files")),
    path("metrics/", include("metrics.urls", namespace="metrics")),
    path("", RedirectView.as_view(pattern_name="files:document_list", permanent=False)),
]
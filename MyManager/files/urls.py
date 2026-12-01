from django.urls import path

from . import views

urlpatterns = [
    path('create/', views.ListFilesView.as_view(), name='create-file'),
    path('list/', views.ListFilesView.as_view(), name='list-files'),
]
